//! BP's message passing on CUDA in f64 (ldpc's log domain), batched; OSD and LSD stay on the CPU (no faster here).
//! No device, `QLIFF_GPU=cpu`, or any failure: the CPU path.
mod kernels;

use std::panic::{catch_unwind, AssertUnwindSafe};
use std::sync::OnceLock;

use cubecl::cuda::CudaRuntime;
use cubecl::prelude::*;
use cubecl::server::Handle;
use cubecl::std::tensor::TensorHandle;
use cubecl::{calculate_cube_count_elemwise, CubeElement};
use kernels::*;
use qliff_core::{BitMat, BitRows, Decoded};
use rayon::prelude::*;

use crate::{Graph, Post};

pub(crate) struct Gpu {
    client: ComputeClient<CudaRuntime>,
    pub(crate) name: String,
}

pub(crate) fn device() -> Option<&'static Gpu> {
    static GPU: OnceLock<Option<Gpu>> = OnceLock::new();
    GPU.get_or_init(|| {
        // a runtime that cannot start (no driver, no NVRTC) panics inside CubeCL
        let hook = std::panic::take_hook();
        std::panic::set_hook(Box::new(|_| {}));
        let found = catch_unwind(|| CudaRuntime::client(&Default::default()))
            .ok()
            .map(|client| Gpu { client, name: "CUDA device 0".into() })
            .filter(Gpu::works);
        std::panic::set_hook(hook);
        found
    })
    .as_ref()
    // skipped when `qliff tune` saw a test launch fail on it
    .filter(|g| !qliff_core::device::skipped(&g.name))
}

pub(crate) fn decode(g: &Graph, syndromes: BitRows<'_>, soft: bool) -> Option<Decoded> {
    // only when `gpu` is forced: the CPU lanes measured 3.8x to 6x faster on 64 cores
    if !qliff_core::device::forced() || g.edge_col.is_empty() || g.dem.n_observables == 0 || syndromes.bits != g.m || syndromes.rows == 0 {
        return None;
    }
    let gpu = device()?;
    // device busy with another job: decode on the CPU
    let _turn = qliff_core::device::turn()?;
    let out = gpu.decode(g, syndromes, soft);
    let _ = catch_unwind(AssertUnwindSafe(|| gpu.client.memory_cleanup()));
    out
}

/// f64, so each message matches ldpc's log-domain BP step for step.
type F = f64;

fn arg<R: Runtime, T: CubeElement>(h: &Handle, len: usize) -> ArrayArg<R> {
    TensorHandle::<R>::new_contiguous([len], h.clone(), T::cube_type()).into_arg().into_array_arg()
}

impl Gpu {
    fn decode(&self, g: &Graph, syndromes: BitRows<'_>, soft: bool) -> Option<Decoded> {
        catch_unwind(AssertUnwindSafe(|| On(&self.client).decode(g, syndromes, soft))).ok().flatten()
    }

    fn works(&self) -> bool {
        let dem = qliff_core::Dem::from_rows(
            3,
            1,
            vec![(vec![0], vec![0], 0.1), (vec![0, 1], vec![], 0.2), (vec![1, 2], vec![0], 0.05), (vec![2], vec![], 0.15)],
        );
        let Ok(g) = Graph::new(&dem, 0, false, Post::Osd(2)) else { return false };
        let mut syn = BitMat::zeros(8, 3);
        (0..8).for_each(|r| (0..3).for_each(|d| syn.set(r, d, r >> d & 1 == 1)));
        let cpu = g.decode_cpu(syn.as_rows(), true).ok();
        let gpu = self.decode(&g, syn.as_rows(), true);
        matches!((cpu, gpu), (Some(a), Some(b)) if a.predictions.data == b.predictions.data)
    }
}

struct On<'a, R: Runtime>(&'a ComputeClient<R>);

impl<R: Runtime> On<'_, R> {
    fn up(&self, v: &[u32]) -> Handle {
        self.0.create_from_slice(u32::as_bytes(v))
    }

    fn read<T: CubeElement>(&self, h: &Handle) -> Option<Vec<T>> {
        Some(T::from_bytes(&self.0.read_one(h.clone()).ok()?).to_vec())
    }

    fn launch_size(&self, threads: usize) -> (CubeCount, CubeDim) {
        let dim = CubeDim::new_1d(256);
        (calculate_cube_count_elemwise(self.0, threads, dim), dim)
    }

    fn decode(&self, g: &Graph, syndromes: BitRows<'_>, soft: bool) -> Option<Decoded> {
        let c = self.0;
        let (m, n, nnz, k) = (g.m, g.cols.len(), g.edge_col.len(), g.dem.n_observables as usize);
        let (shots, fz) = (syndromes.rows, size_of::<F>());
        let t = Tables {
            row_ptr: self.up(&g.row_ptr),
            edge_col: self.up(&g.edge_col),
            col_ptr: self.up(&g.col_ptr),
            col_edge: self.up(&g.col_edge),
            obs_ptr: self.up(&g.obs_ptr),
            obs_col: self.up(&g.obs_col),
            llr0: c.create_from_slice(F::as_bytes(&g.llr0)),
        };
        // a fixed memory BUDGET: CubeCL 0.10 does not report the device memory
        let mem = BUDGET;
        let page = c.properties().memory.max_page_size.min(1 << 31) as usize;
        let per_shot = (3 * nnz + n + k) * fz + (m + k + ST) * 4;
        let b = shots.min(mem as usize / per_shot).min(page / (nnz.max(m) * fz.max(4))).max(1);
        let mut out = Decoded { predictions: BitMat::zeros(shots, k), logits: vec![0.0; if soft { shots * k } else { 0 }] };
        for lo in (0..shots).step_by(b) {
            self.batch(g, &t, syndromes, lo, b.min(shots - lo), soft, &mut out)?;
        }
        Some(out)
    }

    /// Running shots are repacked whenever a quarter have finished, so launches stay dense.
    #[allow(clippy::too_many_arguments)]
    fn batch(&self, g: &Graph, t: &Tables, syndromes: BitRows<'_>, lo: usize, bn: usize, soft: bool, out: &mut Decoded) -> Option<()> {
        let c = self.0;
        let (m, n, nnz, k) = (g.m, g.cols.len(), g.edge_col.len(), g.dem.n_observables as usize);
        let (fz, ow) = (size_of::<F>(), k.div_ceil(8));
        let post = g.post != Post::None;
        let cdeg = (0..n).map(|j| g.col(j).len()).max().unwrap_or(1).max(1);
        let (mut syn, mut st, mut act, mut fired) = (vec![0u32; m * bn], vec![0u32; bn * ST], Vec::new(), Vec::new());
        for s in 0..bn {
            fired.clear();
            syndromes.ones(lo + s, &mut fired);
            if g.none(&fired) {
                st[s * ST + DONE] = 3;
                continue;
            }
            fired.iter().for_each(|&d| syn[d as usize * bn + s] = 1);
            st[s * ST + MARK] = NONE;
            act.push(s as u32);
        }
        let (mut ids, mut w): (Vec<u32>, usize) = ((0..bn as u32).collect(), bn);
        let (mut syn, mut st_h) = (self.up(&syn), self.up(&st));
        let (mut b2c, mut c2b, mut snap) = (c.empty(nnz * w * fz), c.empty(nnz * w * fz), c.empty(nnz * w * fz));
        let (cc, cd) = self.launch_size(nnz * w);
        start::launch::<F, R>(c, cc, cd, arg::<R, u32>(&t.edge_col, nnz), arg::<R, F>(&t.llr0, n), arg::<R, F>(&b2c, nnz * w), w as u32);
        let (mut done, mut par, mut q, mut fail) = (vec![0u32; bn], vec![0u32; k * bn], vec![0.0; if soft { k * bn } else { 0 }], Vec::new());
        let mut every = 4;
        loop {
            let llr = c.empty(n * w * fz);
            while act.len() * 4 > w * 3 {
                let (na, a) = (act.len(), self.up(&act));
                let ((mc, md), (nc, nd), (sc, sd)) = (self.launch_size(m * na), self.launch_size(n * na), self.launch_size(na));
                for _ in 0..every {
                    checks::launch::<F, R>(
                        c,
                        mc.clone(),
                        md,
                        arg::<R, u32>(&t.row_ptr, m + 1),
                        arg::<R, F>(&b2c, nnz * w),
                        arg::<R, F>(&c2b, nnz * w),
                        arg::<R, F>(&snap, nnz * w),
                        arg::<R, u32>(&syn, m * w),
                        arg::<R, u32>(&a, na),
                        arg::<R, u32>(&st_h, w * ST),
                        na as u32,
                        w as u32,
                        g.degree.max(1),
                        g.min_sum,
                    );
                    bits::launch::<F, R>(
                        c,
                        nc.clone(),
                        nd,
                        arg::<R, u32>(&t.col_ptr, n + 1),
                        arg::<R, u32>(&t.col_edge, nnz),
                        arg::<R, F>(&t.llr0, n),
                        arg::<R, F>(&c2b, nnz * w),
                        arg::<R, F>(&b2c, nnz * w),
                        arg::<R, F>(&llr, n * w),
                        arg::<R, u32>(&a, na),
                        arg::<R, u32>(&st_h, w * ST),
                        na as u32,
                        w as u32,
                        cdeg,
                    );
                    verify::launch::<F, R>(
                        c,
                        mc.clone(),
                        md,
                        arg::<R, u32>(&t.row_ptr, m + 1),
                        arg::<R, u32>(&t.edge_col, nnz),
                        arg::<R, F>(&llr, n * w),
                        arg::<R, u32>(&syn, m * w),
                        arg::<R, u32>(&a, na),
                        arg::<R, u32>(&st_h, w * ST),
                        na as u32,
                        w as u32,
                    );
                    step::launch::<R>(c, sc.clone(), sd, arg::<R, u32>(&a, na), arg::<R, u32>(&st_h, w * ST), na as u32, g.max_iter as u32);
                }
                let now = self.read::<u32>(&st_h)?;
                act.retain(|&s| now[s as usize * ST + DONE] == 0);
                every = (every * 2).min(16);
            }
            let (pw, qw) = (c.empty(k * w * 4), c.empty(k * w * fz));
            let (oc, od) = self.launch_size(k * w);
            observe::launch::<F, R>(c, oc, od, arg::<R, u32>(&t.obs_ptr, k + 1), arg::<R, u32>(&t.obs_col, g.obs_col.len()), arg::<R, F>(&llr, n * w), arg::<R, u32>(&pw, k * w), arg::<R, F>(&qw, k * w), w as u32);
            let (now, pw) = (self.read::<u32>(&st_h)?, self.read::<u32>(&pw)?);
            let qw = if soft { self.read::<F>(&qw)? } else { Vec::new() };
            for (a, &s) in ids.iter().enumerate().filter(|&(a, _)| now[a * ST + DONE] != 0) {
                let s = s as usize;
                done[s] = now[a * ST + DONE];
                (0..k).for_each(|o| par[o * bn + s] = pw[o * w + a]);
                if soft {
                    (0..k).for_each(|o| q[o * bn + s] = qw[o * w + a]);
                }
            }
            let left: Vec<u32> = if post { (0..w as u32).filter(|&a| now[a as usize * ST + DONE] == 2).collect() } else { Vec::new() };
            if !left.is_empty() {
                let (pick, rows) = (self.up(&left), c.empty(left.len() * n * fz));
                let (gc, gd) = self.launch_size(left.len() * n);
                gather::launch::<F, R>(c, gc, gd, arg::<R, F>(&llr, n * w), arg::<R, u32>(&pick, left.len()), arg::<R, F>(&rows, left.len() * n), n as u32, w as u32);
                let rows = self.read::<F>(&rows)?;
                fail.extend(left.iter().zip(rows.chunks(n)).map(|(&a, r)| (ids[a as usize], r.to_vec())));
            }
            if act.is_empty() {
                break;
            }
            let (nw, pick) = (act.len(), self.up(&act));
            let pack = |src: &Handle, rows: usize, size: usize, u: bool| {
                let dst = c.empty(rows * nw * size);
                let (pc, pd) = self.launch_size(rows * nw);
                if u {
                    pack::launch::<u32, R>(c, pc, pd, arg::<R, u32>(src, rows * w), arg::<R, u32>(&pick, nw), arg::<R, u32>(&dst, rows * nw), w as u32);
                } else {
                    pack::launch::<F, R>(c, pc, pd, arg::<R, F>(src, rows * w), arg::<R, u32>(&pick, nw), arg::<R, F>(&dst, rows * nw), w as u32);
                }
                dst
            };
            (b2c, c2b, snap, syn) = (pack(&b2c, nnz, fz, false), pack(&c2b, nnz, fz, false), pack(&snap, nnz, fz, false), pack(&syn, m, 4, true));
            let packed: Vec<u32> = act.iter().flat_map(|&a| now[a as usize * ST..][..ST].to_vec()).collect();
            st_h = self.up(&packed);
            ids = act.iter().map(|&a| ids[a as usize]).collect();
            (act, w) = ((0..nw as u32).collect(), nw);
        }
        let fixed: Vec<(u32, Vec<u8>)> = fail
            .par_iter()
            .map_init(
                || (g.scratch(), Vec::new()),
                |(s, fired), (bs, row)| {
                    fired.clear();
                    syndromes.ones(lo + *bs as usize, fired);
                    s.llr.iter_mut().zip(row).for_each(|(a, &x)| *a = x);
                    g.post(s, fired);
                    let mut pred = vec![0u8; ow];
                    g.observables(&s.dec, &mut pred);
                    (*bs, pred)
                },
            )
            .collect();
        for s in 0..bn {
            let row = &mut out.predictions.data[(lo + s) * ow..][..ow];
            if done[s] == 3 {
                continue;
            }
            for o in (0..k).filter(|&o| par[o * bn + s] != 0) {
                row[o >> 3] |= 1 << (o & 7);
            }
            if soft {
                for o in 0..k {
                    // a device tanh may overshoot 1 by an ulp
                    let q = q[o * bn + s].clamp(-1.0, 1.0);
                    out.logits[(lo + s) * k + o] = if q.is_nan() { 0.0 } else { (-2.0 * q.atanh()) as f32 };
                }
            }
        }
        for (s, pred) in fixed {
            out.predictions.data[(lo + s as usize) * ow..][..ow].copy_from_slice(&pred);
        }
        Some(())
    }
}

const BUDGET: usize = 4 << 30;

struct Tables {
    row_ptr: Handle,
    edge_col: Handle,
    col_ptr: Handle,
    col_edge: Handle,
    obs_ptr: Handle,
    obs_col: Handle,
    llr0: Handle,
}
