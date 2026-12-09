//! The CUDA path: `Tn`'s sweep planned once per model and run two shots per plane of 32 threads.
//! f64 only, as f32's rounding changes the answers at bond 8 and WGSL has no f64.
mod kernels;

use std::panic::{catch_unwind, AssertUnwindSafe};
use std::sync::OnceLock;

use cubecl::cuda::CudaRuntime;
use cubecl::prelude::*;
use cubecl::server::Handle;
use cubecl::std::tensor::TensorHandle;
use cubecl::CubeElement;
use kernels::*;
use qliff_core::BitRows;

use crate::mps::{Op, Tn};

/// Bytes of GPU memory a batch may take.
const BUDGET: usize = 2 << 30;

/// The sweep as a program on numbered buffers, two per open site, each step writing the other.
pub(crate) struct Plan {
    prog: Vec<u32>,
    /// Per flip (p, 1 - p), after the kernel's three constants in fl[0..3].
    fl: Vec<f64>,
    nbuf: usize,
    cap: usize,
    /// The largest bond (the kernel holds up to K).
    dim: usize,
    /// Numbers per shot out: the scalar, then the sites left at the end.
    ow: usize,
    /// The sites left at the end: (l, r).
    fin: Vec<(usize, usize)>,
}

#[derive(Clone, Copy)]
struct S {
    slot: usize,
    l: usize,
    r: usize,
}

struct Planner {
    prog: Vec<u32>,
    fl: Vec<f64>,
    sites: Vec<S>,
    cur: Vec<u32>,
    free: Vec<usize>,
    cap: usize,
    dim: usize,
    chi: usize,
}

impl Planner {
    fn buf(&self, s: S) -> u32 {
        (2 * s.slot) as u32 + self.cur[s.slot]
    }

    fn swap(&mut self, i: usize) -> u32 {
        let s = self.sites[i].slot;
        self.cur[s] ^= 1;
        (2 * s) as u32 + self.cur[s]
    }

    fn size(&mut self, i: usize) {
        let s = self.sites[i];
        self.cap = self.cap.max(s.l * 2 * s.r);
        self.dim = self.dim.max(s.l).max(s.r);
    }

    fn right(&mut self, i: usize) {
        let (s, t) = (self.sites[i], self.sites[i + 1]);
        let k = (2 * s.l).min(s.r);
        let (ss, ts) = (self.buf(s), self.buf(t));
        let (sd, td) = (self.swap(i), self.swap(i + 1));
        self.prog.extend([RIGHT, ss, sd, ts, td, s.l as u32, s.r as u32, t.r as u32]);
        self.sites[i].r = k;
        self.sites[i + 1].l = k;
        self.size(i + 1);
    }

    fn left(&mut self, i: usize) {
        let (s, u) = (self.sites[i], self.sites[i - 1]);
        let k = s.l.min(2 * s.r);
        let (ss, us) = (self.buf(s), self.buf(u));
        let (sd, ud) = (self.swap(i), self.swap(i - 1));
        self.prog.extend([LEFT, ss, sd, us, ud, s.l as u32, s.r as u32, u.l as u32]);
        self.sites[i].l = k;
        self.sites[i - 1].r = k;
        self.size(i - 1);
    }

    fn cut(&mut self, i: usize) {
        let (s, u) = (self.sites[i], self.sites[i - 1]);
        let k = self.chi.min(s.l.min(2 * s.r));
        let (ss, us) = (self.buf(s), self.buf(u));
        let (sd, ud) = (self.swap(i), self.swap(i - 1));
        self.prog.extend([CUT, ss, sd, us, ud, s.l as u32, s.r as u32, u.l as u32, k as u32]);
        // a cut's columns are one thread each, 16 a shot
        self.dim = self.dim.max(2 * s.r);
        self.sites[i].l = k;
        self.sites[i - 1].r = k;
    }

    fn centre_to(&mut self, at: &mut usize, to: usize) {
        while *at < to {
            self.right(*at);
            *at += 1;
        }
        while *at > to {
            self.left(*at);
            *at -= 1;
        }
    }

    fn rescale(&mut self, at: Option<usize>) {
        match at {
            Some(i) => {
                let s = self.sites[i];
                let b = self.buf(s);
                self.prog.extend([RESCALE, b, (s.l * 2 * s.r) as u32]);
            }
            None => self.prog.extend([RESCALE, NONE, 1]),
        }
    }

    fn flip(&mut self, at: &mut usize, on: &[(usize, u32)], p: f64) {
        let (lo, hi) = (on[0].0, on[on.len() - 1].0);
        let fi = self.fl.len() as u32;
        self.fl.extend([p, 1.0 - p]);
        self.centre_to(at, lo);
        if lo == hi {
            let s = self.sites[lo];
            let b = self.buf(s);
            self.prog.extend([LOCAL, b, s.l as u32, s.r as u32, on[0].1, fi]);
            return;
        }
        let mut next = on.iter().peekable();
        for i in lo..=hi {
            let s = self.sites[i];
            let (f, det) = match next.next_if(|o| o.0 == i) {
                Some(o) => (1, o.1),
                None => (0, NONE),
            };
            let flags = (i == lo) as u32 | ((i == hi) as u32) << 1 | f << 2;
            let src = self.buf(s);
            let dst = self.swap(i);
            self.prog.extend([DOUBLE, src, dst, s.l as u32, s.r as u32, flags, det, fi]);
            self.sites[i].l = if i == lo { s.l } else { 2 * s.l };
            self.sites[i].r = if i == hi { s.r } else { 2 * s.r };
            self.size(i);
        }
        for i in lo..hi {
            self.right(i);
        }
        *at = hi;
        if let Some(j) = (lo..hi).find(|&j| self.sites[j].r > self.chi) {
            for i in (j + 1..=hi).rev() {
                if self.sites[i].l > self.chi {
                    self.cut(i);
                } else {
                    self.left(i);
                }
            }
            *at = j;
        }
    }
}

impl Plan {
    fn new(tn: &Tn) -> Plan {
        let mut p = Planner { prog: Vec::new(), fl: vec![0.0; 3], sites: Vec::new(), cur: Vec::new(), free: Vec::new(), cap: 1, dim: 1, chi: tn.max_bond as usize };
        let mut at = 0usize;
        for op in &tn.ops {
            match op {
                Op::Open(i) => {
                    let d = if *i > 0 { p.sites[*i - 1].r } else { p.sites.first().map_or(1, |s| s.l) };
                    let slot = p.free.pop().unwrap_or_else(|| {
                        p.cur.push(0);
                        p.cur.len() - 1
                    });
                    p.sites.insert(*i, S { slot, l: d, r: d });
                    let b = p.buf(p.sites[*i]);
                    p.prog.extend([OPEN, b, d as u32]);
                    p.size(*i);
                    if p.sites.len() > 1 && *i <= at {
                        at += 1;
                    }
                }
                Op::Flip(on, pr) => {
                    p.flip(&mut at, on, *pr);
                    p.rescale(Some(at));
                }
                Op::Pin(i, det) => {
                    p.centre_to(&mut at, *i);
                    let st = p.sites[*i];
                    let sb = p.buf(st);
                    p.sites.remove(*i);
                    p.free.push(st.slot);
                    let head = [PIN, sb, st.l as u32, st.r as u32, *det];
                    if *i > 0 {
                        let nb = p.sites[*i - 1];
                        let src = p.buf(nb);
                        let dst = p.swap(*i - 1);
                        p.prog.extend(head);
                        p.prog.extend([src, dst, 0, nb.l as u32]);
                        p.sites[*i - 1].r = st.r;
                        p.size(*i - 1);
                        at = *i - 1;
                    } else if let Some(&nb) = p.sites.first() {
                        let src = p.buf(nb);
                        let dst = p.swap(0);
                        p.prog.extend(head);
                        p.prog.extend([src, dst, 1, nb.r as u32]);
                        p.sites[0].l = st.l;
                        p.size(0);
                    } else {
                        // the scalar: the neighbour buffers are not read
                        p.prog.extend(head);
                        p.prog.extend([0, 0, 2, 0]);
                    }
                    p.rescale(if p.sites.is_empty() { None } else { Some(at) });
                }
            }
        }
        p.prog.extend([END, p.sites.len() as u32]);
        let fin: Vec<(usize, usize)> = p.sites.iter().map(|s| (s.l, s.r)).collect();
        for s in p.sites.clone() {
            let b = p.buf(s);
            p.prog.extend([b, (s.l * 2 * s.r) as u32]);
        }
        let ow = 1 + fin.iter().map(|&(l, r)| l * 2 * r).sum::<usize>();
        Plan { prog: p.prog, fl: p.fl, nbuf: 2 * p.cur.len().max(1), cap: p.cap, dim: p.dim, ow, fin }
    }
}

#[cfg_attr(not(feature = "py"), allow(dead_code))]
pub(crate) struct Gpu {
    client: ComputeClient<CudaRuntime>,
    pub(crate) name: String,
}

/// None: no CUDA device, or it failed a small sweep.
pub(crate) fn device() -> Option<&'static Gpu> {
    static GPU: OnceLock<Option<Gpu>> = OnceLock::new();
    GPU.get_or_init(|| {
        // a runtime that cannot start (no driver, no NVRTC) panics inside CubeCL: quiet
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
    // `qliff tune` saw a test launch fail on it
    .filter(|g| !qliff_core::device::skipped(&g.name))
}

/// Class weights and log2 scales `(w, e)`, shot-major, the weights w * 2^e; None: use the CPU.
pub(crate) fn weights(tn: &Tn, rows: BitRows<'_>) -> Option<(Vec<f64>, Vec<i64>)> {
    if !qliff_core::device::wanted() || tn.max_bond > 8 || rows.rows == 0 || rows.bits != tn.dead.len() {
        return None;
    }
    let gpu = device()?;
    // the device busy with another job (qliff_core::device `turn`): this sweep on the CPU
    let _turn = qliff_core::device::turn()?;
    let out = gpu.weights(tn, rows);
    let _ = catch_unwind(AssertUnwindSafe(|| gpu.client.memory_cleanup()));
    out
}

/// The device's float: f64. `WIN` is the window `rescale` holds the state in.
type F = f64;
const WIN: f64 = 3.402823669209385e38; // 2^128

fn arg<R: Runtime, T: CubeElement>(h: &Handle, len: usize) -> ArrayArg<R> {
    TensorHandle::<R>::new_contiguous([len], h.clone(), T::cube_type()).into_arg().into_array_arg()
}

impl Gpu {
    fn weights(&self, tn: &Tn, rows: BitRows<'_>) -> Option<(Vec<f64>, Vec<i64>)> {
        let plan = tn.gpu.get_or_init(|| Some(Plan::new(tn))).as_ref()?;
        self.run(tn, plan, rows)
    }

    fn run(&self, tn: &Tn, plan: &Plan, rows: BitRows<'_>) -> Option<(Vec<f64>, Vec<i64>)> {
        if plan.dim > K {
            return None;
        }
        catch_unwind(AssertUnwindSafe(|| On(&self.client).sweep(tn, plan, rows))).ok().flatten()
    }

    fn works(&self) -> bool {
        let dem = qliff_core::Dem::from_rows(
            4,
            1,
            vec![(vec![0], vec![0], 0.1), (vec![0, 1], vec![], 0.2), (vec![1, 2], vec![0], 0.05), (vec![2, 3], vec![], 0.15), (vec![3], vec![], 0.1), (vec![0, 3], vec![0], 0.07)],
        );
        let Ok(tn) = Tn::new(&dem, 8) else { return false };
        let mut syn = qliff_core::BitMat::zeros(16, 4);
        (0..16).for_each(|r| (0..4).for_each(|d| syn.set(r, d, r >> d & 1 == 1)));
        let Ok(cpu) = tn.weights(syn.as_rows()) else { return false };
        let Some((w, e)) = self.run(&tn, &Plan::new(&tn), syn.as_rows()) else { return false };
        let k = 1 << tn.n_obs;
        w.chunks(k).zip(&e).zip(cpu.chunks(k)).all(|((w, &e), c)| {
            let total: f64 = c.iter().sum();
            w.iter().zip(c).all(|(&x, &y)| (crate::unscale(x, e) - y).abs() <= 1e-4 * total)
        })
    }
}

struct On<'a, R: Runtime>(&'a ComputeClient<R>);

impl<R: Runtime> On<'_, R> {
    fn sweep(&self, tn: &Tn, plan: &Plan, rows: BitRows<'_>) -> Option<(Vec<f64>, Vec<i64>)> {
        let c = self.0;
        let (nd, fz, shots) = (tn.dead.len(), size_of::<F>(), rows.rows);
        let boost = &tn.boost;
        let mut fl = plan.fl.clone();
        fl[..3].copy_from_slice(&[WIN, 1.0 / WIN, f64::EPSILON]);
        let prog = c.create_from_slice(u32::as_bytes(&plan.prog));
        let flh = c.create_from_slice(F::as_bytes(&fl));
        let bh = c.create_from_slice(i32::as_bytes(boost));
        let state = plan.nbuf * plan.cap * fz;
        // even batches within BUDGET and one binding: a batch takes as long as its slowest shot
        let page = c.properties().memory.max_page_size.min(1 << 31) as usize;
        let most = (BUDGET / (state + nd * 4 + plan.ow * fz + 4)).min(page / state).max(SHOTS);
        let b = shots.div_ceil(shots.div_ceil(most));
        let k = 1usize << tn.n_obs;
        let (mut w, mut e) = (vec![0.0; shots * k], vec![0i64; shots]);
        let mut fired = Vec::new();
        for lo in (0..shots).step_by(b) {
            let bn = b.min(shots - lo);
            // two shots a plane: an odd batch gets a shot with no syndrome, not read back
            let bp = bn.div_ceil(SHOTS) * SHOTS;
            let mut syn = vec![0u32; bp * nd];
            let mut ok = vec![false; bn];
            for s in 0..bn {
                fired.clear();
                rows.ones(lo + s, &mut fired);
                ok[s] = fired.iter().all(|&f| !tn.dead[f as usize]);
                if ok[s] {
                    fired.iter().for_each(|&f| syn[s * nd + f as usize] = 1);
                }
            }
            let sh = c.create_from_slice(u32::as_bytes(&syn));
            let mem = c.empty(bp * state);
            let (out, oe) = (c.empty(bp * plan.ow * fz), c.empty(bp * 4));
            sweep::launch::<F, R>(
                c,
                CubeCount::Static((bp / SHOTS) as u32, 1, 1),
                CubeDim::new_1d((SHOTS * W) as u32),
                arg::<R, u32>(&prog, plan.prog.len()),
                arg::<R, F>(&flh, fl.len()),
                arg::<R, i32>(&bh, boost.len()),
                arg::<R, u32>(&sh, syn.len()),
                arg::<R, F>(&mem, bp * plan.nbuf * plan.cap),
                arg::<R, F>(&out, bp * plan.ow),
                arg::<R, i32>(&oe, bp),
                nd as u32,
                plan.nbuf as u32,
                plan.cap as u32,
                plan.ow as u32,
            );
            let out = F::from_bytes(&c.read_one(out).ok()?).to_vec();
            let oe = i32::from_bytes(&c.read_one(oe).ok()?).to_vec();
            for s in (0..bn).filter(|&s| ok[s]) {
                // what is left are the observables' sites, the first one the top bit of v's index
                let o = &out[s * plan.ow..(s + 1) * plan.ow];
                let (mut v, mut at) = (vec![o[0]], 1);
                for &(l, r) in &plan.fin {
                    let a = &o[at..at + l * 2 * r];
                    at += l * 2 * r;
                    let mut nv = vec![0.0; v.len() / l * 2 * r];
                    for (i, row) in nv.chunks_mut(2 * r).enumerate() {
                        for z in 0..l {
                            row.iter_mut().zip(&a[z * 2 * r..(z + 1) * 2 * r]).for_each(|(y, x)| *y += v[i * l + z] * x);
                        }
                    }
                    v = nv;
                }
                let kk = tn.out.len();
                for (t, &x) in v.iter().enumerate() {
                    w[(lo + s) * k + (0..kk).filter(|&i| t >> (kk - 1 - i) & 1 == 1).fold(0, |cl, i| cl | 1 << tn.out[i])] = x;
                }
                e[lo + s] = oe[s] as i64;
            }
        }
        Some((w, e))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::tests::{every_syndrome, random_dem};

    #[test]
    fn gpu_sweep_is_the_cpu_sweep() {
        let Some(gpu) = device() else {
            eprintln!("no GPU: skipped");
            return;
        };
        {
            let tol = 1e-10;
            for (seed, nd, m, bond) in [(1, 5, 10, 8), (2, 6, 16, 2), (3, 6, 16, 8), (4, 8, 24, 4), (5, 8, 30, 8)] {
                let dem = random_dem(seed, nd, 2, m);
                let tn = Tn::new(&dem, bond).unwrap();
                let mut syn = every_syndrome(nd as usize);
                syn = qliff_core::BitMat::concat(vec![syn.clone(), every_syndrome(nd as usize)], nd as usize);
                syn.rows = (1 << nd) + 1;
                syn.data.truncate(syn.rows * syn.width());
                let cpu = tn.weights(syn.as_rows()).unwrap();
                let (w, e) = gpu.run(&tn, &Plan::new(&tn), syn.as_rows()).expect("the GPU sweep");
                let k = 1 << tn.n_obs;
                for (r, ((w, &e), c)) in w.chunks(k).zip(&e).zip(cpu.chunks(k)).enumerate() {
                    let total: f64 = c.iter().sum();
                    let got: Vec<f64> = w.iter().map(|&x| crate::unscale(x, e)).collect();
                    assert!(got.iter().zip(c).all(|(x, y)| (x - y).abs() <= tol * total), "seed {seed} syndrome {r}: {got:?} against {c:?}");
                }
            }
        }
    }
}
