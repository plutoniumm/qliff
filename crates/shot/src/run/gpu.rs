//! The shot sampler on a GPU: the plan packed into two blobs the kernel reads; truth, `Sim` and `estimate` stay on the CPU.
use super::kernel::*;
use super::crn::{key, COIN, DRAW, EVENT, NOISE};
use super::{Ev, Leak, Plan};
use qliff_core::gpu::{self, arg, launch_size, up};
use qliff_core::program::{code, kind, K_GATE, K_MEAS, K_NOISE};
use qliff_core::rng::{splitmix_finalize, Rng, GOLDEN};
use qliff_core::sample::Want;
use rayon::prelude::*;
use qliff_core::{BitMat, Program};

use cubecl::prelude::*;
use cubecl::CubeElement;

pub(crate) struct Job<'a> {
    pub id: u32,
    pub faults: &'a [[u32; 2]],
    pub pins: &'a [u32],
    pub given: &'a [u8],
}

pub(crate) struct Rows {
    pub tables: [BitMat; 3],
    pub lost: BitMat,
    pub weights: Vec<f64>,
}

/// Whether the GPU takes this call; without f64 (Metal) only unsigned programs, as f32 does not keep a product of gammas.
pub(crate) fn worth(plan: &Plan, p: &Program, shots: usize, chunk: usize) -> bool {
    let mut n = [0usize; 8];
    p.ops.iter().for_each(|o| n[(kind(o) as usize).min(7)] += 1);
    let work = gpu::Work::Shot { qubits: p.n_qubits as usize, gates: n[K_GATE as usize], sites: n[K_NOISE as usize], reads: n[K_MEAS as usize], shots, chunk };
    shots > 0 && gpu::take(work) && gpu::device().is_some_and(|g| g.name.starts_with("CUDA") || !plan.signed)
}

trait Prec: Float + CubeElement {
    fn of(x: f64) -> Self;
    fn back(self) -> f64;
}

impl Prec for f32 {
    fn of(x: f64) -> f32 {
        x as f32
    }
    fn back(self) -> f64 {
        self as f64
    }
}

impl Prec for f64 {
    fn of(x: f64) -> f64 {
        x
    }
    fn back(self) -> f64 {
        self
    }
}

fn sec(u: &mut Vec<u32>, slot: usize, data: impl IntoIterator<Item = u32>) {
    u[slot] = u.len() as u32;
    u.extend(data);
}

fn fsec(u: &mut [u32], f: &mut Vec<f64>, slot: usize, data: impl IntoIterator<Item = f64>) {
    u[slot] = f.len() as u32;
    f.extend(data);
}

fn leak10(l: &Leak) -> [u32; 10] {
    [l.how, l.class as u32, l.a, l.b, l.row, l.at, l.target, l.xq, l.ev, l.gate]
}

fn blob(plan: &Plan, p: &Program, quiet: &[u8]) -> (Vec<u32>, Vec<f64>) {
    let n = p.n_qubits as usize;
    let mut u = vec![0u32; HEAD];
    let mut f: Vec<f64> = Vec::new();
    u[H_N] = n as u32;
    u[H_W] = n.div_ceil(32).max(1) as u32;
    let mut lk: Vec<[u32; 10]> = plan.leaks.iter().map(leak10).collect();
    u[H_NLK] = lk.len() as u32;
    let mut ev = Vec::with_capacity(8 * plan.evs.len());
    for e in &plan.evs {
        let row: [u32; 8] = match *e {
            Ev::Run(lo, hi) => [0, lo, hi, 0, 0, 0, 0, 0],
            Ev::Cond(g, rec) => [1, g, rec, 0, 0, 0, 0, 0],
            Ev::Meas { code, q, at } => [2, code, q, at, 0, 0, 0, 0],
            Ev::Site { s, a, b, table, at } => [3, s, a, b, table, at, 0, 0],
            Ev::Step { first, count, mat, k } => [4, first, count, mat, k, 0, 0, 0],
            Ev::Leak(l) => {
                lk.push(leak10(&l));
                [5, lk.len() as u32 - 1, 0, 0, 0, 0, 0, 0]
            }
            Ev::Mark => [6, 0, 0, 0, 0, 0, 0, 0],
            Ev::Peek { chain, bit, q } => [7, chain, bit, q, 0, 0, 0, 0],
        };
        ev.extend(row);
    }
    u[H_NEV] = plan.evs.len() as u32;
    sec(&mut u, H_EV, ev);
    sec(&mut u, H_GATE, plan.gates.iter().flat_map(|g| [g.op as u32, g.a, g.b, g.at]));
    let j = &plan.jump;
    sec(&mut u, H_J, (0..j.site.len()).flat_map(|k| [j.site[k][0], j.site[k][1], j.site[k][2], j.site[k][3], j.ord[k], j.ev[k], j.gate[k], 0]));
    sec(&mut u, H_OF, j.of.iter().copied());
    sec(&mut u, H_LK, lk.into_iter().flatten());
    sec(&mut u, H_TF, plan.tabs.iter().flat_map(|t| [t.signed as u32, t.id_neg as u32]));
    fsec(&mut u, &mut f, H_F_TAB, plan.tabs.iter().flat_map(|t| [t.gamma, t.id, t.sum, t.abs]));
    sec(&mut u, H_TPTR, p.table_ptr.iter().copied());
    sec(&mut u, H_BPTR, p.branch_ptr.iter().copied());
    sec(&mut u, H_BOPS, p.branch_ops.iter().flatten().copied());
    fsec(&mut u, &mut f, H_F_BW, p.branch_w.iter().copied());
    sec(&mut u, H_RECRO, plan.rec_ro.iter().copied());
    sec(&mut u, H_XTPTR, plan.xt_ptr.iter().copied());
    sec(&mut u, H_XT, plan.xt.iter().copied());
    sec(&mut u, H_XTALK, p.xtalk.iter().flatten().copied());
    u[H_NRO] = p.readouts.len() as u32;
    u[H_NRS] = p.resets.len() as u32;
    let rows = p.readouts.iter().chain(&p.resets).chain(&p.xtalk_p).flatten().copied();
    fsec(&mut u, &mut f, H_F_RECROW, rows);
    u[H_NRECMOD] = p.rec_mod.len() as u32;
    sec(&mut u, H_RECMOD, p.rec_mod.iter().copied());
    u[H_NSITEMOD] = p.site_mod.len() as u32;
    sec(&mut u, H_SITEMOD, p.site_mod.iter().copied());
    sec(&mut u, H_MODPTR, p.mod_ptr.iter().copied());
    sec(&mut u, H_FACCH, plan.fac_chain.iter().copied());
    sec(&mut u, H_FACPTR, plan.fac_ptr.iter().copied());
    fsec(&mut u, &mut f, H_F_FAC, plan.fac.iter().copied());
    u[H_NMODFIRE] = p.mod_fire.len() as u32;
    sec(&mut u, H_MODFIRE, p.mod_fire.iter().flatten().copied());
    u[H_NLEAKMOD] = p.leak_mod.len() as u32;
    sec(&mut u, H_LEAKMOD, p.leak_mod.iter().copied());
    u[H_NKICK] = p.leak_kick.len() as u32;
    sec(&mut u, H_KICK, p.leak_kick.iter().flatten().copied());
    u[H_NKPAIR] = p.leak_kick_pair.len() as u32;
    sec(&mut u, H_KPAIR, p.leak_kick_pair.iter().flatten().copied());
    u[H_NHOPTO] = p.leak_hop_to.len() as u32;
    sec(&mut u, H_HOPTO, p.leak_hop_to.iter().copied());
    u[H_NLEAKQ] = p.leak_q.len() as u32;
    u[H_NCLS] = p.n_leak_classes() as u32;
    fsec(&mut u, &mut f, H_F_LQ, p.leak_q.iter().flatten().copied());
    u[H_NHOP] = p.leak_hop.len() as u32;
    fsec(&mut u, &mut f, H_F_HOP, p.leak_hop.iter().copied());
    u[H_NPICK] = p.leak_pick.len() as u32;
    fsec(&mut u, &mut f, H_F_PICK, p.leak_pick.iter().copied());
    u[H_NMCLEAR] = p.leak_mclear.len() as u32;
    fsec(&mut u, &mut f, H_F_MCLEAR, p.leak_mclear.iter().copied());
    fsec(&mut u, &mut f, H_F_LRATE, p.leak_rate.iter().copied());
    sec(&mut u, H_MATPTR, p.mat_ptr.iter().copied());
    fsec(&mut u, &mut f, H_F_MATS, p.mats.iter().copied());
    u[H_NCH] = p.n_chains() as u32;
    sec(&mut u, H_STATES, (0..p.n_chains()).flat_map(|k| [p.states(k).start as u32, p.states(k).end as u32]));
    sec(&mut u, H_SHOWN, (0..p.n_chains()).map(|k| p.shown(k) as u32));
    fsec(&mut u, &mut f, H_F_INIT, p.spec_init.iter().copied());
    u[H_NDET] = p.n_detectors() as u32;
    u[H_NOBS] = p.n_observables() as u32;
    sec(&mut u, H_DETPTR, p.det_ptr.iter().copied());
    sec(&mut u, H_DETREC, p.det_rec.iter().copied());
    sec(&mut u, H_OBSPTR, p.obs_ptr.iter().copied());
    sec(&mut u, H_OBSREC, p.obs_rec.iter().copied());
    sec(&mut u, H_QUIET, quiet.iter().map(|&b| b as u32));
    u[H_NREC] = p.n_records() as u32;
    sec(&mut u, H_OPC, p.ops.iter().flat_map(|o| [code(o), o[3]]));
    u[H_NLS] = plan.ls.len() as u32;
    fsec(&mut u, &mut f, H_F_LS, plan.ls.iter().copied());
    fsec(&mut u, &mut f, H_F_MISC, [j.weight, plan.ls.last().map_or(0.0, |l| l.exp_m1())]);
    u[H_FLAGS] = if plan.xt_ptr.is_empty() { 0 } else { F_XT } | if p.rec_mod.is_empty() { 0 } else { F_RECMOD } | if p.leak_pick.is_empty() { 0 } else { F_PICK };
    // the kernel reads a word past a section's end where a test of the index sits beside the read
    u.extend([0; 16]);
    f.extend([0.0; 16]);
    (u, f)
}

struct Launch<'a> {
    seed: u64,
    u: &'a [u32],
    f: &'a [f64],
    p: &'a Program,
    want: Want,
    lossy: bool,
    mode: u32,
    gids: &'a [u32],
    jobs: &'a [Job<'a>],
}

impl gpu::Job for Launch<'_> {
    type Out = Rows;

    fn run<R: Runtime>(&mut self, c: &ComputeClient<R>) -> Option<Rows> {
        if R::name(c) == "cuda" {
            self.go::<R, f64>(c)
        } else {
            self.go::<R, f32>(c)
        }
    }
}

impl Launch<'_> {
    fn go<R: Runtime, F: Prec>(&self, c: &ComputeClient<R>) -> Option<Rows> {
        let p = self.p;
        let (n, nrec) = (p.n_qubits as usize, p.n_records());
        let w = n.div_ceil(32).max(1);
        let rw = nrec.div_ceil(32).max(1);
        let xt = self.u[H_FLAGS] & F_XT != 0;
        // at most 16 armed ways in a shot (a pair gate's or a read's); past them the call runs on the CPU
        let cap = if p.has_leak() { 16 } else { 0 };
        // a shot's words, by section; four chains a word
        let sizes = [2 * n * 2 * w, 2 * n, rw, if xt { rw } else { 0 }, rw, n, p.n_chains().div_ceil(4), 2 * cap];
        let mut offs = [0usize; 8];
        for i in 1..8 {
            offs[i] = offs[i - 1] + sizes[i - 1];
        }
        let words = offs[7] + sizes[7];
        // the row of `out`: records, detectors, observables, lost, status (u32 words)
        let [dw, ow] = [p.n_detectors(), p.n_observables()].map(|b| b.div_ceil(32));
        let mut row = 0usize;
        let mut place = |on: bool, k: usize| {
            let at = if on { row as u32 } else { u32::MAX };
            row += if on { k } else { 0 };
            at
        };
        let orec = place(self.want.records, rw);
        let odet = place(self.want.detectors, dw);
        let oobs = place(self.want.observables, ow);
        let olost = place(self.lossy, rw);
        let ostat = place(true, 1);
        // global memory, tiles of 32 shots: shared memory (a thread a shot) measured 1-9x slower
        let page = c.properties().memory.max_page_size as usize;
        // a launch's last tile is whole: 32 shots of room under both caps
        let most = (page / (4 * row)).min(1 << 18).min(((1usize << 31) / words).min(page / (4 * words)).saturating_sub(32));
        if most == 0 {
            return None;
        }
        let display = R::name(c) != "cuda";
        let hu = up(c, self.u);
        let fv: Vec<F> = self.f.iter().map(|&x| F::of(x)).collect();
        let hf = c.create_from_slice(F::as_bytes(&fv));
        let hst = c.empty(4 * words * most.min(self.jobs.len()).div_ceil(32) * 32);
        let w2 = 2 * w;
        let mut out = Rows {
            tables: [(self.want.records, nrec), (self.want.detectors, p.n_detectors()), (self.want.observables, p.n_observables())]
                .map(|(on, bits)| BitMat::zeros(if on { self.jobs.len() } else { 0 }, bits)),
            lost: BitMat::zeros(if self.lossy { self.jobs.len() } else { 0 }, nrec),
            weights: Vec::with_capacity(self.jobs.len()),
        };
        let ng = self.gids.len();
        let ops = p.ops.len().max(1) as f64;
        let mut first = 0;
        while first < self.jobs.len() {
            let clock = std::time::Instant::now();
            // a display's GPU (Metal): each dispatch sized from the rate met so far, so the window server is not starved
            let take = if display { most.min(PACE.items(w as u64, ops)) } else { most };
            let jobs = &self.jobs[first..(first + take).min(self.jobs.len())];
            let s = jobs.len();
            let mut inp = vec![0u32; IHEAD];
            inp[I_S] = s as u32;
            inp[I_NJOB] = s as u32;
            inp[I_MODE] = self.mode;
            inp[I_CAP] = cap as u32;
            inp[I_WORDS] = words as u32;
            for (i, slot) in [I_XZ, I_E, I_REC, I_SEEN, I_LOST, I_Q, I_CH, I_ARM].into_iter().enumerate() {
                inp[slot] = offs[i] as u32;
            }
            (inp[I_ROW], inp[I_OREC], inp[I_ODET], inp[I_OOBS], inp[I_OLOST], inp[I_OSTAT]) = (row as u32, orec, odet, oobs, olost, ostat);
            inp[I_NG] = ng as u32;
            sec(&mut inp, I_GIDS, self.gids.iter().copied());
            for (i, kind) in [COIN, NOISE, EVENT].into_iter().enumerate() {
                let b = splitmix_finalize(self.seed ^ kind.wrapping_mul(GOLDEN));
                (inp[I_KEYS + 2 * i], inp[I_KEYS + 2 * i + 1]) = ((b >> 32) as u32, b as u32);
            }
            sec(&mut inp, I_SEED, jobs.iter().map(|j| j.id));
            let mut acc = 0u32;
            sec(&mut inp, I_FPTR, std::iter::once(0).chain(jobs.iter().map(|j| {
                acc += j.faults.len() as u32;
                acc
            })));
            sec(&mut inp, I_FAULTS, jobs.iter().flat_map(|j| j.faults.iter().flatten().copied()));
            let mut acc = 0u32;
            sec(&mut inp, I_PPTR, std::iter::once(0).chain(jobs.iter().map(|j| {
                acc += j.pins.len() as u32;
                acc
            })));
            sec(&mut inp, I_PINS, jobs.iter().flat_map(|j| j.pins.iter().copied()));
            sec(&mut inp, I_GIVEN, jobs.iter().flat_map(|j| j.given.iter().map(|&x| x as u32)));
            inp.extend([0; 16]);
            let hi = up(c, &inp);
            let ho = c.empty(4 * row * s);
            let hw = c.empty(std::mem::size_of::<F>() * s);
            let back = gpu::watch(|| {
                let (cc, cd) = launch_size(c, s);
                shots::launch::<F, R>(
                    c,
                    cc,
                    cd,
                    arg::<R, u32>(&hu, self.u.len()),
                    arg::<R, F>(&hf, fv.len()),
                    arg::<R, u32>(&hi, inp.len()),
                    arg::<R, u32>(&hst, words * s.div_ceil(32) * 32),
                    arg::<R, u32>(&ho, row * s),
                    arg::<R, F>(&hw, s),
                    w2,
                );
                gpu::wait(c.read_async(vec![ho, hw]))?.ok()
            })?;
            let t_run = clock.elapsed();
            if display {
                PACE.seen(w as u64, ops, s as f64, t_run);
            }
            let rows = u32::from_bytes(&back[0]);
            let ws = F::from_bytes(&back[1]);
            if (0..s).any(|i| rows[i * row + ostat as usize] != 0) {
                gpu::note(format!("a GPU shot armed more leak entries than its {cap} slots, so that call ran on the CPU"));
                return None;
            }
            // each table's bytes are the first of its words (little-endian): one copy a row, rows in parallel
            let bytes: &[u8] = &back[0];
            let [t0, t1, t2] = &mut out.tables;
            for (m, at) in [(t0, orec), (t1, odet), (t2, oobs), (&mut out.lost, olost)] {
                let wb = m.width();
                if at != u32::MAX && wb > 0 {
                    m.data[first * wb..(first + s) * wb].par_chunks_mut(wb).enumerate().for_each(|(i, d)| {
                        let o = 4 * (i * row + at as usize);
                        d.copy_from_slice(&bytes[o..o + wb]);
                    });
                }
            }
            out.weights.extend(ws[..s].iter().map(|&x| x.back()));
            if std::env::var_os("QLIFF_GPU_TIME").is_some() {
                eprintln!("shot gpu: {s} shots, {words} words a shot: run+back {t_run:?}, out {:?}", clock.elapsed() - t_run);
            }
            first += s;
        }
        Some(out)
    }
}

static PACE: gpu::Pace = gpu::Pace::new();

pub(crate) struct Drawn {
    fptr: Vec<usize>,
    faults: Vec<[u32; 2]>,
    pptr: Vec<usize>,
    pins: Vec<u32>,
}

impl Drawn {
    pub(crate) fn of(&self, s: usize) -> (&[[u32; 2]], &[u32]) {
        (&self.faults[self.fptr[s]..self.fptr[s + 1]], &self.pins[self.pptr[s]..self.pptr[s + 1]])
    }
}

pub(crate) fn draws(plan: &Plan, p: &Program, seed: u64, shots: usize, candidates: bool) -> Drawn {
    let chunks: Vec<Drawn> = (0..shots.div_ceil(4096))
        .into_par_iter()
        .map(|c| {
            let mut d = Drawn { fptr: vec![0], faults: Vec::new(), pptr: vec![0], pins: Vec::new() };
            for s in c * 4096..((c + 1) * 4096).min(shots) {
                let mut rng = Rng::new(key(seed, DRAW, s as u64));
                let (j, nj) = (&plan.jump, plan.jump.site.len());
                let mut from = 0;
                while from < nj {
                    let thr = j.ls[from] + (-rng.next_f64()).ln_1p();
                    let k = from + j.ls[from + 1..].partition_point(|&x| x >= thr);
                    if k >= nj {
                        break;
                    }
                    let t = j.site[k][2] as usize;
                    let r = p.branches(t);
                    let (thr, mut acc) = (rng.next_f64() * plan.tabs[t].abs, 0.0);
                    // the last one on round-off
                    let b = r.clone().find(|&i| {
                        acc += p.branch_w[i].abs();
                        thr < acc
                    });
                    d.faults.push([j.ord[k], (b.unwrap_or(r.end - 1) - r.start) as u32]);
                    from = k + 1;
                }
                let ls = &plan.ls;
                if let Some(&last) = ls.last() {
                    let mut li = if candidates {
                        // the first candidate, given there is one: the truncated geometric law
                        let thr = (rng.next_f64() * last.exp_m1()).ln_1p();
                        ls.partition_point(|&x| x >= thr).min(ls.len() - 1)
                    } else {
                        // the coin drawn once, outside the search
                        let thr = (-rng.next_f64()).ln_1p();
                        ls.partition_point(|&x| x >= thr)
                    };
                    while li < plan.leaks.len() {
                        d.pins.push(li as u32);
                        let thr = ls[li] + (-rng.next_f64()).ln_1p();
                        li = ls.partition_point(|&x| x >= thr);
                    }
                }
                d.fptr.push(d.faults.len());
                d.pptr.push(d.pins.len());
            }
            d
        })
        .collect();
    let mut all = Drawn { fptr: vec![0], faults: Vec::new(), pptr: vec![0], pins: Vec::new() };
    for d in chunks {
        let (f0, p0) = (all.faults.len(), all.pins.len());
        all.fptr.extend(d.fptr[1..].iter().map(|&x| f0 + x));
        all.pptr.extend(d.pptr[1..].iter().map(|&x| p0 + x));
        all.faults.extend(d.faults);
        all.pins.extend(d.pins);
    }
    all
}

/// `jobs` on the device, or None for the CPU path; `mode`: kernel.rs's `M_` bits.
pub(crate) fn run(plan: &Plan, p: &Program, want: Want, seed: u64, mode: u32, quiet: &[u8], gids: &[u32], jobs: &[Job]) -> Option<Rows> {
    // a replay's leak candidates are drawn in the kernel from log sums: f64 only (Metal has none)
    let f64 = gpu::device().is_some_and(|g| g.name.starts_with("CUDA"));
    if jobs.is_empty() || (!f64 && mode & M_PINS == 0 && !plan.ls.is_empty()) {
        return None;
    }
    let (u, f) = blob(plan, p, quiet);
    let lossy = crate::lossy(p);
    gpu::run(&mut Launch { seed, u: &u, f: &f, p, want, lossy, mode, gids, jobs })
}
