//! BP on a Mac's GPU (wgpu on Metal) in f32: every message is an interval that holds the CPU's f64 value.
//! A shot whose decisions are certain at every iteration is the device's answer, bit for bit; the CPU takes the rest.
use std::collections::VecDeque;
use std::sync::{Condvar, Mutex};
use std::time::Instant;

use cubecl::prelude::*;
use cubecl::server::Handle;
use qliff_core::gpu::{self, arg, up, up_f32, Job};
use qliff_core::{BitMat, BitRows, Decoded};

use crate::{Graph, Post};

const DIM: usize = 256;
/// Each cube keeps its shot's intervals in device memory: four floats an edge, one a column.
const SLOTS: usize = 256;
/// By then most intervals have grown past the decisions, and the CPU is cheaper.
const CAP: usize = 24;

pub(crate) struct Tables {
    h: Vec<(Handle, usize)>,
    cdeg: usize,
}

impl Tables {
    fn new<R: Runtime>(c: &ComputeClient<R>, g: &Graph) -> Tables {
        // each prior as an f32 interval around its f64 value
        let (lo, hi): (Vec<f32>, Vec<f32>) = g.llr0.iter().map(|&x| ((x - x.abs() * 2f64.powi(-22)) as f32, (x + x.abs() * 2f64.powi(-22)) as f32)).unzip();
        let obs_col = if g.obs_col.is_empty() { vec![0] } else { g.obs_col.clone() };
        let mut h: Vec<(Handle, usize)> = [&g.row_ptr, &g.edge_col, &g.col_ptr, &g.col_edge, &g.obs_ptr, &obs_col].iter().map(|v| (up(c, v.as_slice()), v.len())).collect();
        h.extend([&lo, &hi].map(|v| (up_f32(c, v), v.len())));
        Tables { h, cdeg: (0..g.cols.len()).map(|j| g.col(j).len()).max().unwrap_or(1).max(1) }
    }
}

pub(crate) fn decode(g: &Graph, syndromes: BitRows<'_>, soft: bool) -> Option<Decoded> {
    // inside rayon's pool, the CPU: the rechecks need its workers while this one waits
    if g.min_sum || g.edge_col.is_empty() || g.dem.n_observables == 0 || syndromes.bits != g.m || syndromes.rows == 0 || rayon::current_thread_index().is_some() {
        return None;
    }
    if !gpu::take(gpu::Work::Bp { edges: g.edge_col.len(), shots: syndromes.rows, iters: g.max_iter }) {
        return None;
    }
    gpu::run(&mut Run { g, syndromes, soft })
}

struct Run<'a> {
    g: &'a Graph,
    syndromes: BitRows<'a>,
    soft: bool,
}

/// Measured kernel rate; a shot costs its edge count.
static PACE: gpu::Pace = gpu::Pace::new();

impl Job for Run<'_> {
    type Out = Decoded;

    fn run<R: Runtime>(&mut self, c: &ComputeClient<R>) -> Option<Decoded> {
        let (g, syn, soft) = (self.g, self.syndromes, self.soft);
        let (m, n, nnz, k) = (g.m, g.cols.len(), g.edge_col.len(), g.dem.n_observables as usize);
        let (mw, ow, shots) = (m.div_ceil(32), k.div_ceil(8), syn.rows);
        let t = g.dev.get_or_init(|| Tables::new(c, g));
        let cap = g.max_iter.min(CAP);
        // out of iterations is the CPU's answer too when the device ran them all and nothing follows BP
        let whole = (cap == g.max_iter && g.post == Post::None) as u32;
        let mut fired = Vec::new();
        let todo: Vec<u32> = (0..shots as u32)
            .filter(|&s| {
                fired.clear();
                syn.ones(s as usize, &mut fired);
                !g.none(&fired)
            })
            .collect();
        let room = todo.len().div_ceil(8).clamp(1, SLOTS);
        let scratch = [nnz, nnz, nnz, nnz, n].map(|len| c.empty(room * len * 4));
        let mut out = Decoded { predictions: BitMat::zeros(shots, k), logits: vec![0.0; if soft { shots * k } else { 0 }] };
        let share = Mutex::new(Share { lo: 0, hi: todo.len(), redo: Vec::new(), done: false });
        let wake = Condvar::new();
        let lock = || share.lock().unwrap_or_else(|e| e.into_inner());
        let fixed = std::thread::scope(|sc| {
            let cpu = sc.spawn(|| {
                let got = Mutex::new(Vec::new());
                rayon::broadcast(|_| {
                    let (mut s, mut fired, mut mine) = (g.scratch(), Vec::new(), Vec::new());
                    loop {
                        let mut sh = lock();
                        let id = loop {
                            if let Some(id) = sh.redo.pop() {
                                break Some(id);
                            }
                            if sh.lo < sh.hi {
                                sh.hi -= 1;
                                break Some(todo[sh.hi]);
                            }
                            if sh.done {
                                break None;
                            }
                            sh = wake.wait(sh).unwrap_or_else(|e| e.into_inner());
                        };
                        drop(sh);
                        let Some(id) = id else { break };
                        mine.push(solve(g, syn, soft, &mut s, &mut fired, id));
                    }
                    got.lock().unwrap_or_else(|e| e.into_inner()).append(&mut mine);
                });
                got.into_inner().unwrap_or_else(|e| e.into_inner())
            });
            let fed = (|| -> Option<()> {
                // two dispatches in flight: the next runs while the host reads this one
                let (mut busy, mut flight) = (Instant::now(), VecDeque::new());
                loop {
                    while flight.len() < 2 {
                        let (a, b) = {
                            let mut sh = lock();
                            let a = sh.lo;
                            sh.lo += PACE.items(0, nnz as f64).min(sh.hi - a);
                            (a, sh.lo)
                        };
                        if a == b {
                            break;
                        }
                        let (ids, ns) = (&todo[a..b], b - a);
                        let mut words = vec![0u32; ns * mw];
                        for (r, &s) in ids.iter().enumerate() {
                            fired.clear();
                            syn.ones(s as usize, &mut fired);
                            fired.iter().for_each(|&d| words[r * mw + d as usize / 32] |= 1 << (d % 32));
                        }
                        let sh = up(c, &words);
                        let outs = [c.empty(ns * 4), c.empty(ns * k * 4), c.empty(ns * k * 4)];
                        // at least 8 shots a cube, so a slow shot is one of several
                        let slots = ns.div_ceil(8).clamp(1, room);
                        let a = |i: usize| arg::<R, u32>(&t.h[i].0, t.h[i].1);
                        flood::launch::<R>(
                            c,
                            CubeCount::Static(slots as u32, 1, 1),
                            CubeDim::new_1d(DIM as u32),
                            a(0),
                            a(1),
                            a(2),
                            a(3),
                            a(4),
                            a(5),
                            arg::<R, f32>(&t.h[6].0, n),
                            arg::<R, f32>(&t.h[7].0, n),
                            arg::<R, u32>(&sh, ns * mw),
                            arg::<R, f32>(&scratch[0], room * nnz),
                            arg::<R, f32>(&scratch[1], room * nnz),
                            arg::<R, f32>(&scratch[2], room * nnz),
                            arg::<R, f32>(&scratch[3], room * nnz),
                            arg::<R, f32>(&scratch[4], room * n),
                            arg::<R, u32>(&outs[0], ns),
                            arg::<R, u32>(&outs[1], ns * k),
                            arg::<R, f32>(&outs[2], ns * k),
                            ns as u32,
                            slots as u32,
                            cap as u32,
                            whole,
                            k as u32,
                            mw as u32,
                            t.cdeg,
                        );
                        flight.push_back((ids, Instant::now(), c.read_async(outs.to_vec())));
                    }
                    let Some((ids, sent, back)) = flight.pop_front() else {
                        return Some(());
                    };
                    let back = gpu::watch(|| gpu::wait(back))?.ok()?;
                    // the dispatch ran from when it was sent or the previous one ended
                    PACE.seen(0, nnz as f64, ids.len() as f64, busy.max(sent).elapsed());
                    busy = Instant::now();
                    let (st, par, pp) = (u32::from_bytes(&back[0]), u32::from_bytes(&back[1]), f32::from_bytes(&back[2]));
                    let mut redo = Vec::new();
                    for (r, &s) in ids.iter().enumerate() {
                        let s = s as usize;
                        if st[r] != 0 {
                            redo.push(s as u32);
                            continue;
                        }
                        let row = &mut out.predictions.data[s * ow..][..ow];
                        for o in (0..k).filter(|&o| par[r * k + o] & 1 != 0) {
                            row[o >> 3] |= 1 << (o & 7);
                        }
                        if soft {
                            // logit = -+phi(P), P = sum of phi(|llr|): -2 atanh(prod tanh(llr / 2)) in the log domain
                            for o in 0..k {
                                let mag = (1.0 / (pp[r * k + o] as f64 / 2.0).tanh()).ln();
                                out.logits[s * k + o] = (if par[r * k + o] & 1 != 0 { mag } else { -mag }) as f32;
                            }
                        }
                    }
                    lock().redo.extend(redo);
                    wake.notify_all();
                }
            })();
            {
                let mut sh = lock();
                sh.done = true;
                if fed.is_none() {
                    // the CPU path redoes the whole call
                    sh.hi = sh.lo;
                    sh.redo.clear();
                }
            }
            wake.notify_all();
            let got = cpu.join().ok();
            fed.and(got)
        })?;
        for (s, pred, logit) in fixed {
            let s = s as usize;
            out.predictions.data[s * ow..][..ow].copy_from_slice(&pred);
            if soft {
                out.logits[s * k..][..k].copy_from_slice(&logit);
            }
        }
        Some(out)
    }
}

/// `todo[lo..hi]` is untaken: the device takes from the front, CPU threads from the back.
struct Share {
    lo: usize,
    hi: usize,
    redo: Vec<u32>,
    done: bool,
}

fn solve(g: &Graph, syn: BitRows<'_>, soft: bool, s: &mut crate::Scratch, fired: &mut Vec<u32>, id: u32) -> (u32, Vec<u8>, Vec<f32>) {
    let k = g.dem.n_observables as usize;
    fired.clear();
    syn.ones(id as usize, fired);
    let (mut pred, mut logit) = (vec![0u8; k.div_ceil(8)], vec![0f32; if soft { k } else { 0 }]);
    if g.solve(s, fired) {
        g.observables(&s.dec, &mut pred);
        if soft {
            g.logits(&s.llr, &mut logit);
        }
    }
    (id, pred, logit)
}

/// phi(x) = -ln(tanh(x / 2)) for x >= 0, its own inverse; a series where a log or difference would lose bits, within
/// 2^-15 under Metal's fast math. Clamped to [1e-30, phi(1e-30) = 69.8] so a sign stored on it survives.
#[cube]
fn phi(x: f32) -> f32 {
    let v = x.max(f32::new(1e-30));
    let y = (-v).exp();
    // 2 atanh(y) for y < 0.1
    let y2 = y * y;
    let mut out = f32::new(2.0) * y * (f32::new(1.0) + y2 * (f32::new(0.333_333_34) + y2 * (f32::new(0.2) + y2 * f32::new(0.142_857_15))));
    if v < f32::new(2.3) {
        // ln((2 - w) / w), w = 1 - e^-v by its series below 0.1
        let mut w = f32::new(1.0) - y;
        if v < f32::new(0.1) {
            w = v * (f32::new(1.0) - v * f32::new(0.5) * (f32::new(1.0) - v * f32::new(0.333_333_34) * (f32::new(1.0) - v * f32::new(0.25) * (f32::new(1.0) - v * f32::new(0.2)))));
        }
        out = ((f32::new(2.0) - w) / w).ln();
    }
    out.max(f32::new(1e-30))
}

/// Shots CUBE_POS, + slots, ... of the dispatch. Intervals: check-to-bit (clo, chi), bit-to-check (blo, bhi).
/// `stat` 0: decisions are the CPU's (converged, or out of iterations where `whole`); 1: the CPU's to solve.
#[cube(launch)]
#[allow(clippy::too_many_arguments)]
fn flood(
    row_ptr: &Array<u32>,
    edge_col: &Array<u32>,
    col_ptr: &Array<u32>,
    col_edge: &Array<u32>,
    obs_ptr: &Array<u32>,
    obs_col: &Array<u32>,
    l0lo: &Array<f32>,
    l0hi: &Array<f32>,
    syn: &Array<u32>,
    blo: &mut Array<f32>,
    bhi: &mut Array<f32>,
    clo: &mut Array<f32>,
    chi: &mut Array<f32>,
    lm: &mut Array<f32>,
    stat: &mut Array<u32>,
    par: &mut Array<u32>,
    pp: &mut Array<f32>,
    ns: u32,
    slots: u32,
    cap: u32,
    whole: u32,
    k: u32,
    mw: u32,
    #[comptime] cdeg: usize,
) {
    let me = UNIT_POS as usize;
    let m = row_ptr.len() - 1;
    let n = col_ptr.len() - 1;
    let nnz = edge_col.len();
    let eb = CUBE_POS * nnz;
    let nb = CUBE_POS * n;
    // [the misses of even t, of odd t, a close call]
    let mut fl = SharedMemory::<u32>::new(4usize);
    let mut ru = SharedMemory::<u32>::new(DIM);
    let mut rf = SharedMemory::<f32>::new(DIM);
    let mut xl = Array::<f32>::new(cdeg);
    let mut xh = Array::<f32>::new(cdeg);
    let mut s = CUBE_POS;
    while s < ns as usize {
        let sb = s * mw as usize;
        let mut e0 = me;
        while e0 < nnz {
            let j = edge_col[e0] as usize;
            blo[eb + e0] = l0lo[j];
            bhi[eb + e0] = l0hi[j];
            e0 += DIM;
        }
        if me == 0 {
            fl[0usize] = 0u32;
            fl[1usize] = 0u32;
            fl[2usize] = 0u32;
        }
        sync_cube();
        let mut t: u32 = 0u32;
        // 0 running, 1 converged, 2 out of iterations, 3 a close call
        let mut state: u32 = 0u32;
        while state == 0u32 {
            let mut i = me;
            while i < m {
                let lo = row_ptr[i] as usize;
                let hi = row_ptr[i + 1] as usize;
                let d = (hi - lo) as u32;
                let odd = (syn[sb + i / 32] >> (i % 32) as u32) & 1u32;
                let mut miss = odd;
                // phi(|b|) bounds summed, and each sum less its largest term (the edge that may dominate it)
                let mut slo = f32::new(0.0);
                let mut shi = f32::new(0.0);
                let mut slo_rest = f32::new(0.0);
                let mut shi_rest = f32::new(0.0);
                let mut amax_lo = f32::new(0.0);
                let mut amax_hi = f32::new(0.0);
                let mut klo = lo;
                let mut khi = lo;
                let mut nunc = 0u32;
                let mut nneg = 0u32;
                for e in lo..hi {
                    if t >= 1u32 {
                        miss ^= (lm[nb + edge_col[e] as usize] <= f32::new(0.0)) as u32;
                    }
                    let b_lo = blo[eb + e];
                    let b_hi = bhi[eb + e];
                    let pos = b_lo > f32::new(0.0);
                    let neg = b_hi < f32::new(0.0);
                    let unc = !pos && !neg;
                    // |b| bounds
                    let mut g_lo = f32::new(0.0);
                    let mut g_hi = b_hi.max(-b_lo);
                    if pos {
                        g_lo = b_lo;
                        g_hi = b_hi;
                    }
                    if neg {
                        g_lo = -b_hi;
                        g_hi = -b_lo;
                    }
                    let a_lo = phi(g_hi) * f32::new(0.999_969_5);
                    let a_hi = phi(g_lo) * f32::new(1.000_030_5);
                    // kept for the second pass, the input's sign on them: (+, +), (-, -), or (-, +) for either sign
                    let mut x = a_lo;
                    let mut y = a_hi;
                    if !pos {
                        x = -a_lo;
                    }
                    if neg {
                        y = -a_hi;
                    }
                    clo[eb + e] = x;
                    chi[eb + e] = y;
                    slo += a_lo;
                    shi += a_hi;
                    if a_lo > amax_lo {
                        slo_rest += amax_lo;
                        amax_lo = a_lo;
                        klo = e;
                    } else {
                        slo_rest += a_lo;
                    }
                    if a_hi > amax_hi {
                        shi_rest += amax_hi;
                        amax_hi = a_hi;
                        khi = e;
                    } else {
                        shi_rest += a_hi;
                    }
                    nunc += unc as u32;
                    nneg ^= neg as u32;
                }
                if t >= 1u32 && miss != 0u32 {
                    fl[(t & 1u32) as usize] = 1u32;
                }
                // the sums' f32 rounding, d terms; the CPU's own error past where its product of tanh nears 1
                let rel = f32::cast_from(d + 4u32) * f32::new(1.192_092_9e-7);
                let kap = f32::cast_from(d + 2u32) * f32::new(2.5e-16);
                for e in lo..hi {
                    let x = clo[eb + e];
                    let y = chi[eb + e];
                    let a_lo = x.abs();
                    let a_hi = y.abs();
                    let neg = x < f32::new(0.0) && y < f32::new(0.0);
                    let unc = x < f32::new(0.0) && y > f32::new(0.0);
                    let mut s_lo = slo - a_lo;
                    if e == klo {
                        s_lo = slo_rest;
                    }
                    let mut s_hi = shi - a_hi;
                    if e == khi {
                        s_hi = shi_rest;
                    }
                    let m_lo = phi(s_hi * (f32::new(1.0) + rel)) * f32::new(0.999_969_5);
                    let m_hi = phi(s_lo * (f32::new(1.0) - rel)) * f32::new(1.000_030_5);
                    // past 30 the CPU's message may be anything up to inf
                    let mut mh = f32::new(1e30);
                    if m_hi < f32::new(30.0) {
                        mh = m_hi + kap * m_hi.exp() + f32::new(1e-12);
                    }
                    let ml0 = m_lo.min(f32::new(30.0));
                    let ml = ml0 - kap * ml0.exp() - f32::new(1e-12);
                    let flip = (odd ^ nneg ^ neg as u32) != 0u32;
                    let either = nunc - unc as u32 > 0u32;
                    let mut lo_ = ml;
                    let mut hi_ = mh;
                    if flip {
                        lo_ = -mh;
                        hi_ = -ml;
                    }
                    if either {
                        lo_ = -mh;
                        hi_ = mh;
                    }
                    clo[eb + e] = lo_;
                    chi[eb + e] = hi_;
                }
                i += DIM;
            }
            sync_cube();
            if t >= 1u32 && fl[(t & 1u32) as usize] == 0u32 {
                state = 1u32;
            } else if t == cap {
                state = 2u32;
            } else {
                if me == 0 {
                    fl[((t + 1u32) & 1u32) as usize] = 0u32;
                }
                let mut j = me;
                while j < n {
                    let q0 = col_ptr[j] as usize;
                    let d = col_ptr[j + 1] as usize - q0;
                    let p_lo = l0lo[j];
                    let p_hi = l0hi[j];
                    let mut lo = p_lo;
                    let mut hi = p_hi;
                    let mut tl = p_lo.abs();
                    let mut th = p_hi.abs();
                    for q in 0..d {
                        let e = col_edge[q0 + q] as usize;
                        let x = clo[eb + e];
                        let y = chi[eb + e];
                        xl[q] = x;
                        xh[q] = y;
                        lo += x;
                        hi += y;
                        tl += x.abs();
                        th += y.abs();
                    }
                    // the f32 sums' rounding (and the CPU's), at most 2^-20 of the terms' sizes
                    lo -= tl * f32::new(9.536_743e-7);
                    hi += th * f32::new(9.536_743e-7);
                    lm[nb + j] = (lo + hi) * f32::new(0.5);
                    // sign uncertain (every bound is finite: no NaN)
                    if lo <= f32::new(0.0) && hi > f32::new(0.0) {
                        fl[2usize] = 1u32;
                    }
                    // each edge's bit-to-check message: the prior and every other edge's
                    for q in 0..d {
                        let mut b_lo = p_lo;
                        let mut b_hi = p_hi;
                        let mut ul = p_lo.abs();
                        let mut uh = p_hi.abs();
                        for r in 0..d {
                            if r != q {
                                b_lo += xl[r];
                                b_hi += xh[r];
                                ul += xl[r].abs();
                                uh += xh[r].abs();
                            }
                        }
                        let e = col_edge[q0 + q] as usize;
                        blo[eb + e] = b_lo - ul * f32::new(9.536_743e-7);
                        bhi[eb + e] = b_hi + uh * f32::new(9.536_743e-7);
                    }
                    j += DIM;
                }
                sync_cube();
                if fl[2usize] != 0u32 {
                    state = 3u32;
                }
                t += 1u32;
            }
        }
        let ok = state == 1u32 || (state == 2u32 && whole == 1u32);
        if ok {
            for o in 0..k as usize {
                let mut x = 0u32;
                let mut p = f32::new(0.0);
                let mut q = obs_ptr[o] as usize + me;
                while q < obs_ptr[o + 1] as usize {
                    let l = lm[nb + obs_col[q] as usize];
                    x ^= (l <= f32::new(0.0)) as u32;
                    p += phi(l.abs());
                    q += DIM;
                }
                ru[me] = x;
                rf[me] = p;
                sync_cube();
                if me == 0 {
                    let mut xx = 0u32;
                    let mut pt = f32::new(0.0);
                    for r in 0..DIM {
                        xx ^= ru[r];
                        pt += rf[r];
                    }
                    par[s * k as usize + o] = xx;
                    pp[s * k as usize + o] = pt;
                }
                sync_cube();
            }
        }
        if me == 0 {
            stat[s] = 1u32 - ok as u32;
        }
        sync_cube();
        s += slots as usize;
    }
}
