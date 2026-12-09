//! The frame path on a GPU the CPU's way: a thread owns a word of shots (u64 on CUDA, u32 on wgpu, whose
//! WGSL has no u64) and walks the op stream, so records come out with the detectors and observables. Each
//! jump is drawn fresh where the CPU carries it on (a jump is memoryless). Pauli faults only, no feed-forward.
use qliff_core::bits::width;
use qliff_core::gpu::{self, arg, launch_size, up, up_f32, Job};
use qliff_core::program::NONE;

use cubecl::prelude::*;
use cubecl::CubeElement;
use rayon::prelude::*;

use super::{gap, mix, next, Head};
use crate::{Op, Plan};

/// Runs that keep records go here: never for `cpu`, always for `gpu`, for `auto` from `RECORDS_FROM` shots.
pub(crate) fn takes(shots: usize) -> bool {
    gpu::wanted() && (gpu::forced() || shots >= crate::RECORDS_FROM) && gpu::device().is_some()
}

const T_XOR: u32 = 0;
const T_MEAS: u32 = 1;
const T_SITES: u32 = 2;

pub(crate) struct Walk {
    code: Vec<u32>,
    fl: Vec<f32>,
    np: u32,
    ndet: u32,
    nobs: u32,
    nrec: u32,
}

/// A jump scale for the kernel: -1 / ln(1 - p) for p > 0, -1 for never.
fn scale(p: f64) -> f32 {
    if p > 0.0 {
        (-1.0 / (-p).ln_1p()) as f32
    } else {
        -1.0
    }
}

impl Walk {
    pub(crate) fn new(plan: &Plan) -> Option<Walk> {
        let p = &*plan.p;
        if plan.want.truth || plan.leaky || plan.signed || plan.lossy || plan.cliff || plan.peeks || plan.fed || !plan.chains.is_empty() || !plan.cross.is_empty() {
            return None;
        }
        let (mut code, mut fl) = (Vec::new(), Vec::new());
        // one T_SITES op: [tag, its first in fl (the scale, then each branch's summed weight over f), branches,
        // sites, each branch's mask of the four planes it flips, each site's four planes]
        let sites = |ri: u32, sites: &[crate::Site], code: &mut Vec<u32>, fl: &mut Vec<f32>| -> Option<()> {
            let r = &plan.rates[ri as usize];
            let t = &plan.tables[r.table as usize];
            if !t.plain || t.signed || r.modset != NONE || r.span != 0.0 {
                return None;
            }
            if r.base[0] <= 0.0 || sites.is_empty() {
                return Some(());
            }
            code.extend([T_SITES, fl.len() as u32, t.n as u32, sites.len() as u32]);
            fl.push(scale(r.base[0]));
            fl.extend(plan.cum[t.first..t.first + t.n].iter().map(|&c| (c / t.f) as f32));
            code.extend(plan.hits[t.first..t.first + t.n].iter().map(|h| (0..4).filter(|&k| h[k] != 0).map(|k| 1u32 << k).sum::<u32>()));
            for o in sites {
                code.extend(o.pl);
            }
            Some(())
        };
        let mut starts = vec![0u32; plan.flush.len()];
        let mut last = vec![0u32; plan.rates.len()];
        for (e, &[ri, end]) in plan.flush.iter().enumerate() {
            starts[e] = last[ri as usize];
            last[ri as usize] = end;
        }
        for op in &plan.ops {
            match *op {
                Op::Xor(first, count) => {
                    code.extend([T_XOR, count]);
                    code.extend(plan.xors[first as usize..(first + count) as usize].iter().flatten());
                }
                Op::Meas(m) => {
                    let m = &plan.meas[m as usize];
                    if m.see != NONE || m.keep != NONE || m.cross[1] != 0 || m.fed || (plan.want.records && m.rec != NONE && m.slot == NONE) {
                        return None;
                    }
                    // a record row's two directions (outcome met 0, met 1) as two scales
                    let rows = |i: usize, fl: &mut Vec<f32>| -> Option<u32> {
                        if p.rec_modset(i).is_some() {
                            return None;
                        }
                        let at = fl.len() as u32;
                        fl.extend([0, 1].map(|d| if plan.rhi[i][d] > 0.0 { crate::coin(plan.rhi[i][d])[1] as f32 } else { -1.0 }));
                        Some(at)
                    };
                    let ro = if m.readout != 0 && m.slot != NONE { rows(m.readout as usize - 1, &mut fl)? } else { NONE };
                    let fa = if m.fail != 0 { rows(p.readouts.len() + m.fail as usize - 1, &mut fl)? } else { NONE };
                    let keep = plan.want.records && m.slot != NONE;
                    let flags = m.clear as u32 | (m.one as u32) << 1 | (keep as u32) << 2 | ((keep && plan.bits[m.slot as usize]) as u32) << 3;
                    let kicks: &[u32] = if m.kick != NONE { &plan.kicks[m.kick as usize] } else { &[] };
                    let feeds = if m.slot != NONE { &plan.feeds[m.feed[0] as usize..(m.feed[0] + m.feed[1]) as usize] } else { &[] };
                    code.extend([T_MEAS, m.x, m.z, flags, m.slot, kicks.len() as u32, feeds.len() as u32, ro, fa]);
                    code.extend(kicks);
                    code.extend(feeds);
                }
                Op::Noise(o) => sites(o.rate, &[o], &mut code, &mut fl)?,
                Op::Flush(k) => {
                    for e in plan.flush_ptr[k as usize] as usize..plan.flush_ptr[k as usize + 1] as usize {
                        let [ri, end] = plan.flush[e];
                        let first = plan.rates[ri as usize].first as usize;
                        sites(ri, &plan.batch[first + starts[e] as usize..first + end as usize], &mut code, &mut fl)?;
                    }
                }
                _ => return None,
            }
        }
        // no array goes to the device empty
        if fl.is_empty() {
            fl.push(0.0);
        }
        if code.is_empty() {
            code.extend([T_XOR, 0]);
        }
        let nrec = if plan.want.records { plan.bits.len() } else { 0 };
        Some(Walk { code, fl, np: 2 * p.n_qubits, ndet: plan.n_det as u32, nobs: plan.n_obs as u32, nrec: nrec as u32 })
    }
}

pub(crate) fn sample_owned(plan: &Plan, shots: usize, seed: u64) -> Option<[crate::Owned; 3]> {
    let w = plan.walk.get_or_init(|| Walk::new(plan)).as_ref()?;
    let (p, want) = (&*plan.p, plan.want);
    let widths = [(want.detectors, p.n_detectors()), (want.observables, p.n_observables()), (want.records, plan.bits.len())].map(|(on, n)| if on { width(n) } else { 0 });
    gpu::run(&mut Go { w, shots, seed, widths })
}

struct Go<'a> {
    w: &'a Walk,
    shots: usize,
    seed: u64,
    widths: [usize; 3],
}

impl Job for Go<'_> {
    type Out = [crate::Owned; 3];

    fn run<R: Runtime>(&mut self, c: &ComputeClient<R>) -> Option<[crate::Owned; 3]> {
        // u64 where the backend has it; WGSL has none
        if R::name(c) == "cuda" {
            self.go::<u64, R>(c, 64)
        } else {
            self.go::<u32, R>(c, 32)
        }
    }
}

static PACE: gpu::Pace = gpu::Pace::new();

impl Go<'_> {
    fn go<L: Int + CubeElement, R: Runtime>(&self, c: &ComputeClient<R>, lanes: usize) -> Option<[crate::Owned; 3]> {
        let (w, [wd, wo, wr]) = (self.w, self.widths);
        let cols = [w.np, w.ndet + w.nobs, w.nrec].map(|n| n as usize);
        // a launch: each buffer within a page and an index of u32, all of them within a budget
        let page = (c.properties().memory.max_page_size as usize).min(u32::MAX as usize);
        let budget: usize = if R::name(c) == "cuda" { 8 << 30 } else { 1 << 30 };
        let per = cols.iter().sum::<usize>().div_ceil(8) + wd + wo + wr;
        let bn = [budget / per.max(1), page / wd.max(wo).max(wr).max(1), page * 8 / cols.iter().max().copied().unwrap_or(1).max(1)].into_iter().min()? / (32 * lanes) * (32 * lanes);
        if bn == 0 {
            return None;
        }
        let (code, fl) = ((up(c, &w.code), w.code.len()), (up_f32(c, &w.fl), w.fl.len()));
        // each thread's planes in tiles of 32 threads: plane k of thread t at ((t / 32) * n + k) * 32 + t % 32
        let tiles = bn / lanes;
        let scratch = cols.map(|n| (c.empty((tiles * n).max(1) * std::mem::size_of::<L>()), (tiles * n).max(1)));
        let mut got: [Vec<cubecl::bytes::Bytes>; 3] = Default::default();
        let (display, unit) = (R::name(c) != "cuda", w.code.len() as f64);
        let (mut lo, mut sizes) = (0, Vec::new());
        while lo < self.shots {
            let mut n = bn.min(self.shots - lo);
            if display {
                n = n.min((PACE.items(0, unit) / lanes).max(1) * lanes);
            }
            let clock = std::time::Instant::now();
            let words = [wd, wo, wr].map(|w| (n * w).div_ceil(4).max(1));
            let rows = words.map(|k| c.empty(4 * k));
            let (cc, cd) = launch_size(c, n.div_ceil(lanes));
            let back = gpu::watch(|| {
                walk::launch::<L, R>(
                    c,
                    cc,
                    cd,
                    arg::<R, u32>(&code.0, code.1),
                    arg::<R, f32>(&fl.0, fl.1),
                    arg::<R, L>(&scratch[0].0, scratch[0].1),
                    arg::<R, L>(&scratch[1].0, scratch[1].1),
                    arg::<R, L>(&scratch[2].0, scratch[2].1),
                    arg::<R, u32>(&rows[0], words[0]),
                    arg::<R, u32>(&rows[1], words[1]),
                    arg::<R, u32>(&rows[2], words[2]),
                    code.1 as u32,
                    w.np,
                    w.ndet,
                    w.nobs,
                    w.nrec,
                    wd as u32,
                    wo as u32,
                    wr as u32,
                    n as u32,
                    lanes as u32,
                    self.seed as u32,
                    (self.seed >> 32) as u32,
                    (lo / lanes) as u32,
                );
                gpu::wait(c.read_async(rows.to_vec()))?.ok()
            });
            let back = back?;
            if display {
                PACE.seen(0, unit, n as f64, clock.elapsed());
            }
            for (g, b) in got.iter_mut().zip(back) {
                g.push(b);
            }
            sizes.push(n);
            lo += n;
        }
        let shots = self.shots;
        Some([0, 1, 2].map(|t| -> crate::Owned {
            let w = self.widths[t];
            let parts = std::mem::take(&mut got[t]);
            if w == 0 {
                return Box::new(Vec::<u8>::new());
            }
            if parts.len() == 1 {
                return Box::new(Head(parts.into_iter().next().expect("one launch"), shots * w));
            }
            // the launches' rows end to end; one buffer per table (not in CubeCL 0.10) would remove this copy
            let mut out = vec![0u8; shots * w];
            let mut rest = &mut out[..];
            let mut jobs = Vec::new();
            for (p, &n) in parts.iter().zip(&sizes) {
                let (to, tail) = rest.split_at_mut(n * w);
                jobs.extend(to.chunks_mut(1 << 20).zip(p[..n * w].chunks(1 << 20)));
                rest = tail;
            }
            jobs.into_par_iter().for_each(|(o, t)| o.copy_from_slice(t));
            Box::new(out)
        }))
    }
}

/// The lanes of `met` whose outcome is d (0 or 1), each struck by the coin of scale `fl[at + d]` (below 0: never).
#[cube]
fn strike<L: Int>(st: &mut Array<u32>, fl: &Array<f32>, at: u32, met: L, ns: u32) -> L {
    let mut out = L::new(0);
    for d in 0u32..2u32 {
        let sc = fl[(at + d) as usize];
        if sc >= f32::new(0.0) {
            let mut hit = L::new(0);
            let mut s = gap(st, sc);
            while s < ns {
                hit |= L::new(1) << L::cast_from(s);
                let k = gap(st, sc);
                if k >= ns - s {
                    s = ns;
                } else {
                    s += k + 1u32;
                }
            }
            let mut want = met;
            if d == 0u32 {
                want = !met;
            }
            out |= hit & want;
        }
    }
    out
}

/// 32 x 32 bit transpose in place (bit i of word c to bit c of word i), unrolled to stay in registers.
#[cube]
fn transpose(a: &mut Array<u32>) {
    #[unroll]
    for st in 0u32..5u32 {
        let j = 16u32 >> st;
        // 0x0000ffff, 0x00ff00ff, 0x0f0f0f0f, 0x33333333, 0x55555555: the bits whose place has bit j clear
        let m = 0xffff_ffffu32 / ((1u32 << j) + 1u32);
        #[unroll]
        for i in 0u32..16u32 {
            let k = (i / j) * 2u32 * j + i % j;
            let t = ((a[k as usize] >> j) ^ a[(k + j) as usize]) & m;
            a[(k + j) as usize] ^= t;
            a[k as usize] ^= t << j;
        }
    }
}

/// Columns `c0 .. c0 + n` of this thread's planes as rows `first .. first + ns` of a packed table of `w`
/// bytes a row; a shot's 32 columns may straddle two words.
#[cube]
#[allow(clippy::too_many_arguments)]
fn pack<L: Int>(src: &Array<L>, base: u32, c0: u32, n: u32, out: &mut Array<u32>, w: u32, first: u32, ns: u32, lanes: u32, a: &mut Array<u32>) {
    if w > 0u32 {
        for j in (first * w / 4u32)..((first + ns) * w).div_ceil(4u32) {
            out[j as usize] = 0u32;
        }
        for g in 0u32..n.div_ceil(32u32) {
            for h in 0u32..lanes / 32u32 {
                #[unroll]
                for k in 0u32..32u32 {
                    let col = g * 32u32 + k;
                    let mut v = 0u32;
                    if col < n {
                        v = u32::cast_from((src[(base + (c0 + col) * 32u32) as usize] >> L::cast_from(32u32 * h)) & L::cast_from(0xffff_ffffu32));
                    }
                    a[k as usize] = v;
                }
                transpose(a);
                #[unroll]
                for j in 0u32..32u32 {
                    let s = h * 32u32 + j;
                    if s < ns {
                        let o = (first + s) * w + 4u32 * g;
                        let sh = (o % 4u32) * 8u32;
                        let v = a[j as usize];
                        out[(o / 4u32) as usize] |= v << sh;
                        if sh != 0u32 {
                            // the bytes past the row are zero (columns past n), so nothing lands in another thread's word
                            let hi = v >> (32u32 - sh);
                            if hi != 0u32 {
                                out[(o / 4u32 + 1u32) as usize] |= hi;
                            }
                        }
                    }
                }
            }
        }
    }
}

/// One thread: shots `first .. first + lanes`, seeded by `t0 + ABSOLUTE_POS`.
#[cube(launch)]
#[allow(clippy::too_many_arguments)]
fn walk<L: Int>(
    code: &Array<u32>,
    fl: &Array<f32>,
    fr: &mut Array<L>,
    par: &mut Array<L>,
    rec: &mut Array<L>,
    od: &mut Array<u32>,
    oo: &mut Array<u32>,
    or: &mut Array<u32>,
    end: u32,
    np: u32,
    ndet: u32,
    nobs: u32,
    nrec: u32,
    wd: u32,
    wo: u32,
    wr: u32,
    shots: u32,
    lanes: u32,
    seed0: u32,
    seed1: u32,
    t0: u32,
) {
    let t = ABSOLUTE_POS as u32;
    let first = t * lanes;
    if first >= shots {
        terminate!();
    }
    let mut ns = shots - first;
    if ns > lanes {
        ns = lanes;
    }
    let mut st = Array::<u32>::new(4usize);
    let a = mix((t0 + t) ^ seed0);
    let b = mix(a ^ seed1);
    let c = mix(b ^ 0x2545_f491u32);
    st[0usize] = a;
    st[1usize] = b;
    st[2usize] = c;
    st[3usize] = mix(c ^ 0x6a09_e667u32) | 1u32;
    let npar = ndet + nobs;
    let lane = t & 31u32;
    let bf = (t >> 5u32) * np * 32u32 + lane;
    let bp = (t >> 5u32) * npar * 32u32 + lane;
    let br = (t >> 5u32) * nrec * 32u32 + lane;
    for k in 0u32..np {
        fr[(bf + k * 32u32) as usize] = L::new(0);
    }
    for k in 0u32..npar {
        par[(bp + k * 32u32) as usize] = L::new(0);
    }
    let mut pc = 0u32;
    while pc < end {
        let tag = code[pc as usize];
        if tag == 0u32 {
            let n = code[(pc + 1u32) as usize];
            for i in 0u32..n {
                let to = code[(pc + 2u32 + 2u32 * i) as usize];
                let from = code[(pc + 3u32 + 2u32 * i) as usize];
                let v = fr[(bf + from * 32u32) as usize];
                fr[(bf + to * 32u32) as usize] ^= v;
            }
            pc += 2u32 + 2u32 * n;
        } else if tag == 1u32 {
            let x = code[(pc + 1u32) as usize];
            let z = code[(pc + 2u32) as usize];
            let flags = code[(pc + 3u32) as usize];
            let slot = code[(pc + 4u32) as usize];
            let nk = code[(pc + 5u32) as usize];
            let nf = code[(pc + 6u32) as usize];
            let ro = code[(pc + 7u32) as usize];
            let fa = code[(pc + 8u32) as usize];
            let k0 = pc + 9u32;
            if nk > 0u32 {
                // a random outcome: the stabiliser it anticommuted with, times a fresh coin per shot
                let mut coin = L::new(0);
                for i in 0u32..lanes / 32u32 {
                    coin |= L::cast_from(next(&mut st)) << L::cast_from(32u32 * i);
                }
                for i in 0u32..nk {
                    let k = code[(k0 + i) as usize];
                    fr[(bf + k * 32u32) as usize] ^= coin;
                }
            }
            let fx = fr[(bf + x * 32u32) as usize];
            let mut one = L::new(0);
            if (flags & 2u32) != 0u32 {
                one = !L::new(0);
            }
            let met = fx ^ one;
            if slot != 0xffff_ffffu32 {
                let mut r = fx;
                if ro != 0xffff_ffffu32 {
                    r ^= strike::<L>(&mut st, fl, ro, met, ns);
                }
                for i in 0u32..nf {
                    let to = code[(k0 + nk + i) as usize];
                    par[(bp + to * 32u32) as usize] ^= r;
                }
                if (flags & 4u32) != 0u32 {
                    let mut inv = L::new(0);
                    if (flags & 8u32) != 0u32 {
                        inv = !L::new(0);
                    }
                    rec[(br + slot * 32u32) as usize] = r ^ inv;
                }
            }
            if (flags & 1u32) != 0u32 {
                let mut upm = L::new(0);
                if fa != 0xffff_ffffu32 {
                    upm = strike::<L>(&mut st, fl, fa, met, ns);
                }
                fr[(bf + x * 32u32) as usize] = upm;
                fr[(bf + z * 32u32) as usize] = L::new(0);
            }
            pc = k0 + nk + nf;
        } else {
            let at = code[(pc + 1u32) as usize];
            let tn = code[(pc + 2u32) as usize];
            let nsites = code[(pc + 3u32) as usize];
            let h0 = pc + 4u32;
            let s0 = h0 + tn;
            let sc = fl[at as usize];
            // one jump over (site, shot) of the word
            let n = nsites * ns;
            let mut j = gap(&mut st, sc);
            while j < n {
                let i = j / ns;
                let s = j % ns;
                let mut br_ = 0u32;
                if tn > 1u32 {
                    let u = f32::cast_from(next(&mut st) >> 8u32) * f32::new(5.960_464_5e-8);
                    while br_ + 1u32 < tn && u >= fl[(at + 1u32 + br_) as usize] {
                        br_ += 1u32;
                    }
                }
                let hm = code[(h0 + br_) as usize];
                let bit = L::new(1) << L::cast_from(s);
                for k in 0u32..4u32 {
                    if ((hm >> k) & 1u32) != 0u32 {
                        let pl = code[(s0 + 4u32 * i + k) as usize];
                        fr[(bf + pl * 32u32) as usize] ^= bit;
                    }
                }
                let g = gap(&mut st, sc);
                if g >= n - j {
                    j = n;
                } else {
                    j += g + 1u32;
                }
            }
            pc = s0 + 4u32 * nsites;
        }
    }
    let mut buf = Array::<u32>::new(32usize);
    pack::<L>(par, bp, 0u32, ndet, od, wd, first, ns, lanes, &mut buf);
    pack::<L>(par, bp, ndet, nobs, oo, wo, first, ns, lanes, &mut buf);
    pack::<L>(rec, br, 0u32, nrec, or, wr, first, ns, lanes, &mut buf);
}
