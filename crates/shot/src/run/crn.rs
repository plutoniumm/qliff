//! Common random numbers, for fitting by simulation: the same seed at slightly other rates gives almost the same shots.
//!
//! A coin of probability p on n shots is a uniform U_s per shot, struck when U_s < p. The X_s = -ln(1 - U_s) are
//! unit exponentials, and in increasing order they are the partial sums of E_k / (n - k + 1) on a uniform random
//! order of the shots (Renyi 1953). `field` draws them in that order and stops at the first above -ln(1 - p): exactly
//! the shots with U_s < p, the same U_s at any p, so a larger p holds a smaller one's shots. A coin that differs from
//! shot to shot is drawn up to its largest and thinned.
use super::{Mode, Plan, Shot};
use crate::{lossy, mark, pack, parity, reference, Given, Only};
use qliff_core::error::invalid;
use qliff_core::rng::{splitmix_finalize, Rng, GOLDEN, UNIT};
use qliff_core::sample::{Raw, Want};
use qliff_core::tableau::Inv;
use qliff_core::{BitMat, Program, Result};
use rayon::prelude::*;

/// What a key names (`key`): the kinds of draw. Ids within a kind: a site ordinal, an op row, ...
pub const SITE: u64 = 1;
pub const READOUT: u64 = 2;
pub const FAIL: u64 = 3;
pub const CROSS: u64 = 4;
pub const START: u64 = 5;
pub const STEP: u64 = 6;
pub const CHUNK: u64 = 7;
pub const RAISED: u64 = 12;
/// Leakage draws in the coupled frame (crates/frame's crn).
pub const LWAY: u64 = 13;
pub const LPRE: u64 = 14;
pub const LPOST: u64 = 15;
pub const LREAD: u64 = 16;
pub const LCLEAR: u64 = 17;
const LEAKS: u64 = 8;
pub(crate) const COIN: u64 = 9;
pub(crate) const NOISE: u64 = 10;
pub(crate) const EVENT: u64 = 11;
pub(crate) const DRAW: u64 = 18;
/// `Shot::reseed`'s places beside the events: a record's readout, a leak candidate.
pub(crate) const RECORD: u64 = 1 << 40;
pub(crate) const LEAK: u64 = 2 << 40;

pub fn key(seed: u64, kind: u64, id: u64) -> u64 {
    splitmix_finalize(splitmix_finalize(seed ^ kind.wrapping_mul(GOLDEN)) ^ id.wrapping_mul(0xD1B5_4A32_D192_ED03))
}

/// Hands `visit` each of `n` shots whose uniform U is below 1 - exp(-lam), in increasing U, with X = -ln(1 - U).
pub fn field(key: u64, n: usize, lam: f64, taken: &mut Vec<u64>, exp: impl Fn(&mut Rng) -> f64, mut visit: impl FnMut(usize, f64, Rng)) {
    if n == 0 || lam.is_nan() || lam <= 0.0 {
        return;
    }
    let mut rng = Rng::new(key);
    // the least X is E / n
    let mut x = exp(&mut rng) / n as f64;
    if x >= lam {
        return;
    }
    taken.clear();
    taken.resize(n.div_ceil(64), 0);
    for k in 0..n {
        if k > 0 {
            x += exp(&mut rng) / (n - k) as f64;
            if x >= lam {
                return;
            }
        }
        // uniform among the shots not yet handed out, by rejection (a lazy Fisher-Yates is the upgrade near p = 1)
        let s = loop {
            let s = ((rng.next_u64() as u128 * n as u128) >> 64) as usize;
            if taken[s >> 6] >> (s & 63) & 1 == 0 {
                break s;
            }
        };
        taken[s >> 6] |= 1 << (s & 63);
        visit(s, x, Rng::new(rng.next_u64()));
    }
}

/// A unit exponential, -ln(1 - U).
pub fn unit(rng: &mut Rng) -> f64 {
    -(-rng.next_f64()).ln_1p()
}

/// -ln(1 - p): the `lam` of a coin of probability p (inf at p >= 1).
pub fn lam(p: f64) -> f64 {
    if p >= 1.0 {
        f64::INFINITY
    } else {
        -(-p).ln_1p()
    }
}

/// U = 1 - exp(-X).
pub fn uniform(x: f64) -> f64 {
    -(-x).exp_m1()
}

impl Shot {
    #[inline]
    pub(crate) fn reseed(&mut self, at: u64) {
        if let Some(k) = self.crn {
            self.rng = Rng::new(splitmix_finalize(k ^ at.wrapping_mul(GOLDEN)));
        }
    }
}

/// One unit's coupled draws, CSR by shot: the jumped sites' faults and the candidate leak sites.
struct Drawn {
    fptr: Vec<usize>,
    faults: Vec<[u32; 2]>,
    pptr: Vec<usize>,
    pins: Vec<u32>,
}

fn by_shot<T: Copy + Default>(n: usize, rows: &[(u32, T)]) -> (Vec<usize>, Vec<T>) {
    let mut ptr = vec![0usize; n + 1];
    rows.iter().for_each(|r| ptr[r.0 as usize + 1] += 1);
    for s in 0..n {
        ptr[s + 1] += ptr[s];
    }
    let (mut at, mut out) = (ptr.clone(), vec![T::default(); rows.len()]);
    for r in rows {
        out[at[r.0 as usize]] = r.1;
        at[r.0 as usize] += 1;
    }
    (ptr, out)
}

impl Plan {
    fn drawn(&self, p: &Program, seed: u64, c: usize, n: usize) -> Drawn {
        let cs = key(seed, CHUNK, c as u64);
        let (j, mut taken) = (&self.jump, Vec::new());
        let mut faults: Vec<(u32, [u32; 2])> = Vec::new();
        for k in 0..j.site.len() {
            let t = j.site[k][2] as usize;
            let (tb, r) = (&self.tabs[t], p.branches(t));
            // its branch by |weight|, as `strike` draws one
            field(key(cs, SITE, p.site_key(j.ord[k] as usize) as u64), n, j.ls[k] - j.ls[k + 1], &mut taken, unit, |s, _x, mut own| {
                let (thr, mut acc) = (own.next_f64() * tb.abs, 0.0);
                let b = r.clone().find(|&i| {
                    acc += p.branch_w[i].abs();
                    thr < acc
                });
                faults.push((s as u32, [j.ord[k], (b.unwrap_or(r.end - 1) - r.start) as u32]));
            });
        }
        let mut pins: Vec<(u32, u32)> = Vec::new();
        for (li, leak) in self.leaks.iter().enumerate().filter(|_| !self.ls.is_empty()) {
            let before = if li == 0 { 0.0 } else { self.ls[li - 1] };
            field(key(cs, LEAKS, leak.at as u64), n, before - self.ls[li], &mut taken, unit, |s, _x, _own| pins.push((s as u32, li as u32)));
        }
        let ((fptr, faults), (pptr, pins)) = (by_shot(n, &faults), by_shot(n, &pins));
        Drawn { fptr, faults, pptr, pins }
    }
}

struct Rows {
    tables: [BitMat; 3],
    lost: BitMat,
    weights: Vec<f64>,
}

/// (shot number, its row of the clock's states, its pinned faults, its leak candidates)
type Job<'a> = (usize, usize, &'a [[u32; 2]], Option<&'a [u32]>);

fn run(plan: &Plan, p: &Program, want: Want, given: Given, seed: u64, quiet: &[u8], jobs: &[Job]) -> Rows {
    let n = p.n_qubits as usize;
    let lossy = lossy(p);
    let groups: Vec<&[u32]> = (0..p.n_detectors()).map(|d| p.detector(d)).chain((0..p.n_observables()).map(|o| p.observable(o))).collect();
    let bits = [p.n_records(), p.n_detectors(), p.n_observables()];
    let asked = [want.records, want.detectors, want.observables];
    let mut tables = [0, 1, 2].map(|i| BitMat::zeros(if asked[i] { jobs.len() } else { 0 }, bits[i]));
    let mut lost = BitMat::zeros(if lossy { jobs.len() } else { 0 }, bits[0]);
    let mut weights = Vec::new();
    let mut st = Shot::new(n, 0, 0);
    for (i, &(shot, row, faults, coupled)) in jobs.iter().enumerate() {
        let s = shot as u64;
        (st.t, st.rng, st.crn) = (Inv::new(n, key(seed, COIN, s)), Rng::new(key(seed, NOISE, s)), Some(key(seed, EVENT, s)));
        st.reset();
        st.run(plan, p, Mode { candidates: false, faults: Some(faults), given: given.of(row), coupled });
        if asked[0] {
            pack(&st.rec, tables[0].row_mut(i));
        }
        if lossy {
            mark(&st.lost, lost.row_mut(i));
        }
        for (which, range) in [(1, 0..bits[1]), (2, bits[1]..groups.len())] {
            if asked[which] {
                let row = tables[which].row_mut(i);
                for (j, g) in range.enumerate() {
                    row[j >> 3] |= (quiet[g] ^ parity(groups[g], &st.rec)) << (j & 7);
                }
            }
        }
        if plan.signed {
            weights.push(st.weight);
        }
    }
    Rows { tables, lost, weights }
}

#[cfg(feature = "gpu")]
fn device<'a>(shot: usize, faults: &'a [[u32; 2]], pins: &'a [u32], given: Given<'a>, row: usize) -> super::gpu::Job<'a> {
    super::gpu::Job { id: shot as u32, faults, pins, given: given.of(row).map_or(&[], |g| g.1) }
}

fn quiet(p: &Program, want: Want) -> Vec<u8> {
    if !(want.detectors || want.observables) {
        return Vec::new();
    }
    let zero = reference(p);
    (0..p.n_detectors()).map(|d| p.detector(d)).chain((0..p.n_observables()).map(|o| p.observable(o))).map(|g| parity(g, &zero)).collect()
}

fn join(p: &Program, parts: Vec<Rows>) -> (Raw, BitMat) {
    let mut tables: [Vec<BitMat>; 3] = Default::default();
    let (mut lost, mut weights) = (Vec::new(), Vec::new());
    for part in parts {
        for (all, one) in tables.iter_mut().zip(part.tables) {
            all.push(one);
        }
        lost.push(part.lost);
        weights.extend(part.weights);
    }
    if weights.iter().all(|&w| w == 1.0) {
        weights.clear();
    }
    let [records, detectors, observables] = tables;
    let raw = Raw {
        records: BitMat::concat(records, p.n_records()),
        detectors: BitMat::concat(detectors, p.n_detectors()),
        observables: BitMat::concat(observables, p.n_observables()),
        weights,
        ..Raw::default()
    };
    (raw, BitMat::concat(lost, p.n_records()))
}

/// `shots` shots on common random numbers, each of `crate::sample`'s law; with `LeakCandidates` the third value lists those made.
pub fn sample_coupled(p: &Program, shots: usize, seed: u64, want: Want, only: Only, given: Given) -> Result<(Raw, BitMat, Vec<u32>)> {
    if want.truth {
        return invalid("truth", "be left out of coupled shots (they are for fitting by simulation)", true);
    }
    let plan = Plan::new(p)?;
    given.check(p, shots)?;
    let pick = only == Only::LeakCandidates;
    if pick && !plan.splits(p) {
        return invalid("a coupled split", "have leak rates no hidden chain moves (else every shot is a slow one)", shots);
    }
    let quiet = quiet(p, want);
    #[cfg(feature = "gpu")]
    if super::gpu::worth(&plan, p, shots, UNIT) {
        // the same draws and streams: in f64, the CPU's shots to the bit
        let draws: Vec<Drawn> = (0..shots.div_ceil(UNIT)).into_par_iter().map(|c| plan.drawn(p, seed, c, (shots - c * UNIT).min(UNIT))).collect();
        let (mut jobs, mut which) = (Vec::new(), Vec::new());
        for (c, d) in draws.iter().enumerate() {
            for s in 0..d.fptr.len() - 1 {
                if pick && d.pptr[s + 1] == d.pptr[s] {
                    continue;
                }
                let shot = c * UNIT + s;
                if pick {
                    which.push(shot as u32);
                }
                jobs.push(device(shot, &d.faults[d.fptr[s]..d.fptr[s + 1]], &d.pins[d.pptr[s]..d.pptr[s + 1]], given, shot));
            }
        }
        use super::kernel::{M_CRN, M_PINS};
        if let Some(r) = super::gpu::run(&plan, p, want, seed, M_PINS | M_CRN, &quiet, given.chains, &jobs) {
            let (raw, lost) = join(p, vec![Rows { tables: r.tables, lost: r.lost, weights: if plan.signed { r.weights } else { Vec::new() } }]);
            return Ok((raw, lost, which));
        }
    }
    // one task a unit: a shot here is a whole tableau run, so a unit is work enough
    let parts: Vec<(Rows, Vec<u32>)> = (0..shots.div_ceil(UNIT))
        .into_par_iter()
        .map(|c| {
            let n = (shots - c * UNIT).min(UNIT);
            let d = plan.drawn(p, seed, c, n);
            let jobs: Vec<Job> = (0..n)
                .filter(|&s| !pick || d.pptr[s + 1] > d.pptr[s])
                .map(|s| (c * UNIT + s, c * UNIT + s, &d.faults[d.fptr[s]..d.fptr[s + 1]], Some(&d.pins[d.pptr[s]..d.pptr[s + 1]])))
                .collect();
            let which = if pick { jobs.iter().map(|j| j.0 as u32).collect() } else { Vec::new() };
            (run(&plan, p, want, given, seed, &quiet, &jobs), which)
        })
        .collect();
    let (rows, which): (Vec<Rows>, Vec<Vec<u32>>) = parts.into_iter().unzip();
    let (raw, lost) = join(p, rows);
    Ok((raw, lost, which.concat()))
}

/// `crate::replay` on common random numbers: row i is shot `shots[i]` of a coupled run.
pub fn replay_coupled(p: &Program, shots: &[u32], fault_ptr: &[u64], faults: &[[u32; 2]], seed: u64, want: Want, given: Given) -> Result<(Raw, BitMat)> {
    if want.truth {
        return invalid("truth", "be left out of coupled shots (they are for fitting by simulation)", true);
    }
    if fault_ptr.len() != shots.len() + 1 || fault_ptr.last() != Some(&(faults.len() as u64)) || fault_ptr.windows(2).any(|w| w[0] > w[1]) {
        return invalid("fault_ptr", &format!("be a row pointer over {} faults, one row per shot", faults.len()), fault_ptr.len());
    }
    let plan = Plan::new(p)?;
    for w in fault_ptr.windows(2) {
        let rows = &faults[w[0] as usize..w[1] as usize];
        let known = |f: &[u32; 2]| plan.site_table.get(f[0] as usize).is_some_and(|&t| (f[1] as usize) < p.branches(t as usize).len());
        if !rows.iter().all(known) || rows.windows(2).any(|f| f[0][0] >= f[1][0]) {
            return invalid("the faults of a shot", "name branches of existing sites, one per site, in circuit order", rows);
        }
    }
    given.check(p, shots.len())?;
    let quiet = quiet(p, want);
    #[cfg(feature = "gpu")]
    if super::gpu::worth(&plan, p, shots.len(), qliff_core::rng::SHOT_CHUNK) {
        let jobs: Vec<_> = (0..shots.len()).map(|i| device(shots[i] as usize, &faults[fault_ptr[i] as usize..fault_ptr[i + 1] as usize], &[], given, i)).collect();
        use super::kernel::{M_CRN, M_REPLAY};
        if let Some(r) = super::gpu::run(&plan, p, want, seed, M_REPLAY | M_CRN, &quiet, given.chains, &jobs) {
            return Ok(join(p, vec![Rows { tables: r.tables, lost: r.lost, weights: if plan.signed { r.weights } else { Vec::new() } }]));
        }
    }
    let jobs: Vec<Job> = (0..shots.len()).map(|i| (shots[i] as usize, i, &faults[fault_ptr[i] as usize..fault_ptr[i + 1] as usize], None)).collect();
    let parts: Vec<Rows> = jobs.par_chunks(crate::grain(jobs.len())).map(|part| run(&plan, p, want, given, seed, &quiet, part)).collect();
    Ok(join(p, parts))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_field_is_its_coins_and_nests() {
        let (n, keys, p1, p2) = (1024usize, 4000u64, 0.003, 0.0045);
        let (mut taken, mut count, mut squares, mut hits) = (Vec::new(), 0.0, 0.0, vec![0usize; n]);
        for k in 0..keys {
            let (mut a, mut b) = (Vec::new(), Vec::new());
            field(k, n, lam(p1), &mut taken, unit, |s, x, _| a.push((s, x)));
            field(k, n, lam(p2), &mut taken, unit, |s, x, _| b.push((s, x)));
            assert!(b.len() >= a.len() && a[..] == b[..a.len()], "key {k}");
            assert!(a.iter().all(|&(_, x)| uniform(x) < p1) && b.iter().all(|&(_, x)| uniform(x) < p2));
            count += a.len() as f64;
            squares += (a.len() * a.len()) as f64;
            a.iter().for_each(|&(s, _)| hits[s] += 1);
        }
        let (mean, var) = (count / keys as f64, squares / keys as f64 - (count / keys as f64).powi(2));
        let (m, v) = (n as f64 * p1, n as f64 * p1 * (1.0 - p1));
        assert!((mean - m).abs() < 5.0 * (v / keys as f64).sqrt(), "mean {mean}, want {m}");
        assert!((var / v - 1.0).abs() < 0.15, "variance {var}, want {v}");
        let e = count / n as f64;
        let chi: f64 = hits.iter().map(|&h| (h as f64 - e).powi(2) / e).sum();
        assert!((chi - n as f64).abs() < 6.0 * (2.0 * n as f64).sqrt(), "chi-square {chi} over {n} places");
        let mut all = Vec::new();
        field(9, 100, lam(1.0), &mut taken, unit, |s, _, _| all.push(s));
        all.sort_unstable();
        assert_eq!(all, (0..100).collect::<Vec<_>>());
    }
}
