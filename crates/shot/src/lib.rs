//! qliff-shot: one tableau per shot, with signed weights, leakage and hidden chains; `SimState` keeps shots between circuit pieces.
use qliff_core::error::invalid;
use qliff_core::program::{code, kind, K_LEAK, LEAK_FLAG, LEAK_LOSS, LEAK_LOSS_ONE, LEAK_LOSS_ONE_EXACT, LEAK_MISS};
use qliff_core::rng::{unit_seeds, SHOT_CHUNK};
use qliff_core::sample::{Raw, Truth, Want};
use qliff_core::tableau::Inv;
use qliff_core::{BitMat, Error, Program, Result};
use rayon::prelude::*;
use run::{Log, Mode, Plan, Shot};

/// Common random numbers, for fitting by simulation.
pub use run::crn;

#[cfg(feature = "py")]
pub mod py;
mod run;
#[cfg(test)]
mod tests;

/// Chain states each shot is given rather than drawn (the shot clock); `states` is shots x k, shot-major.
#[derive(Clone, Copy, Debug, Default)]
pub struct Given<'a> {
    pub chains: &'a [u32],
    pub states: &'a [u8],
}

impl<'a> Given<'a> {
    pub fn check(&self, p: &Program, shots: usize) -> Result<()> {
        let k = self.chains.len();
        if self.states.len() != shots * k {
            return invalid("the given chain states", &format!("be {shots} shots x {k} chains"), self.states.len());
        }
        for (j, &c) in self.chains.iter().enumerate() {
            let c = c as usize;
            if c >= p.n_chains() || p.shown(c) != c || self.chains[..j].contains(&(c as u32)) {
                return invalid("a given chain", &format!("be one of the program's {} chains, no view, named once", p.n_chains()), c);
            }
            let n = p.states(c).len();
            if let Some(&s) = self.states.iter().skip(j).step_by(k).find(|&&s| s as usize >= n) {
                return invalid(&format!("a given state of chain {c}"), &format!("be below its {n} states"), s);
            }
        }
        Ok(())
    }

    /// From the wire, both or neither: `chains` uint32[k] (unpacked into `ids`), `states` uint8[shots, k].
    pub fn parse(ids: &'a mut Vec<u32>, chains: Option<&[u8]>, states: Option<&'a [u8]>) -> Result<Given<'a>> {
        match (chains, states) {
            (None, None) => Ok(Given::default()),
            (Some(c), Some(states)) => {
                *ids = qliff_core::wire::unpack("given_chains", c)?;
                let ids: &'a Vec<u32> = ids;
                Ok(Given { chains: ids, states })
            }
            _ => invalid("given_chains and given_states", "be given together", (chains.is_some(), states.is_some())),
        }
    }

    pub fn of(&self, s: usize) -> Option<(&'a [u32], &'a [u8])> {
        let k = self.chains.len();
        (k > 0).then(|| (self.chains, &self.states[s * k..(s + 1) * k]))
    }

    pub fn rows(&self, from: usize, n: usize) -> Given<'a> {
        let k = self.chains.len();
        Given { chains: self.chains, states: &self.states[from * k..(from + n) * k] }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Only {
    All,
    /// Shots given that at least one leak candidate fired.
    LeakCandidates,
}

// the noiseless records that parities are taken against
fn reference(p: &Program) -> Vec<u8> {
    let mut rec = Vec::new();
    Inv::new(p.n_qubits as usize, 0).run_ops(&p.ops, &mut rec);
    rec.into_iter().map(u8::from).collect()
}

fn parity(group: &[u32], rec: &[u8]) -> u8 {
    group.iter().fold(0, |b, &r| b ^ rec[r as usize])
}

fn pack(rec: &[u8], row: &mut [u8]) {
    for (j, &b) in rec.iter().enumerate() {
        row[j >> 3] |= b << (j & 7);
    }
}

// atom loss: the leak codes that mark a qubit lost
fn lossy(p: &Program) -> bool {
    p.ops.iter().any(|o| kind(o) == K_LEAK && matches!(code(o), LEAK_LOSS | LEAK_LOSS_ONE | LEAK_LOSS_ONE_EXACT | LEAK_FLAG | LEAK_MISS))
}

fn mark(lost: &[u32], row: &mut [u8]) {
    for &r in lost {
        row[r as usize >> 3] |= 1 << (r & 7);
    }
}

fn on_qubits(p: &Program, px: &[u8], pz: &[u8]) -> Result<()> {
    let n = p.n_qubits as usize;
    if px.len() != n || pz.len() != n {
        return invalid("the Pauli", &format!("have one byte per qubit ({n}) in px and in pz"), (px.len(), pz.len()));
    }
    Ok(())
}

/// About four tasks a thread, at least 8; the bits do not depend on it.
pub(crate) fn grain(shots: usize) -> usize {
    (shots / (4 * rayon::current_num_threads())).clamp(8, SHOT_CHUNK)
}

struct Part {
    tables: [BitMat; 3],
    lost: BitMat,
    weights: Vec<f64>,
    values: Vec<f64>,
    log: Option<Log>,
}

// -> (shots, weight * <P> per shot when `pauli` is given, the lost mask)
#[allow(clippy::too_many_arguments)]
fn batch(
    plan: &Plan,
    p: &Program,
    shots: usize,
    seed: u64,
    want: Want,
    candidates: bool,
    faults: Option<(&[u64], &[[u32; 2]])>,
    pauli: Option<(&[u8], &[u8])>,
    given: Given,
) -> (Raw, Vec<f64>, BitMat) {
    let n = p.n_qubits as usize;
    let lossy = lossy(p);
    let groups: Vec<&[u32]> = (0..p.n_detectors()).map(|d| p.detector(d)).chain((0..p.n_observables()).map(|o| p.observable(o))).collect();
    let quiet: Vec<u8> = if want.detectors || want.observables {
        let zero = reference(p);
        groups.iter().map(|g| parity(g, &zero)).collect()
    } else {
        Vec::new()
    };
    // records, detectors, observables
    let bits = [p.n_records(), p.n_detectors(), p.n_observables()];
    let asked = [want.records, want.detectors, want.observables];

    #[cfg(feature = "gpu")]
    if !want.truth && pauli.is_none() && run::gpu::worth(plan, p, shots, SHOT_CHUNK) {
        use run::kernel::{M_PINS, M_REPLAY};
        // a plain shot's jumps are drawn here in f64, so the kernel runs them pinned on any device
        let drawn = faults.is_none().then(|| run::gpu::draws(plan, p, seed, shots, candidates));
        let jobs: Vec<run::gpu::Job> = (0..shots)
            .map(|s| {
                let (f, pins): (&[[u32; 2]], &[u32]) = match (&drawn, faults) {
                    (Some(d), _) => d.of(s),
                    (None, Some((ptr, rows))) => (&rows[ptr[s] as usize..ptr[s + 1] as usize], &[]),
                    (None, None) => (&[], &[]),
                };
                run::gpu::Job { id: s as u32, faults: f, pins, given: given.of(s).map_or(&[], |g| g.1) }
            })
            .collect();
        let mode = if faults.is_some() { M_REPLAY } else { M_PINS };
        if let Some(r) = run::gpu::run(plan, p, want, seed, mode, &quiet, given.chains, &jobs) {
            let [records, detectors, observables] = r.tables;
            let mut weights = if plan.signed { r.weights } else { Vec::new() };
            if weights.iter().all(|&w| w == 1.0) {
                weights.clear();
            }
            return (Raw { records, detectors, observables, weights, ..Raw::default() }, Vec::new(), r.lost);
        }
    }
    let size = grain(shots);
    let parts: Vec<Part> = (0..shots.div_ceil(size))
        .into_par_iter()
        .map(|c| {
            let count = (shots - c * size).min(size);
            let mut st = Shot::new(n, 0, 0);
            st.log = want.truth.then(|| Log::new(count, p));
            let mut tables = [0, 1, 2].map(|i| BitMat::zeros(if asked[i] { count } else { 0 }, bits[i]));
            let mut lost = BitMat::zeros(if lossy { count } else { 0 }, bits[0]);
            let (mut weights, mut values) = (Vec::new(), Vec::new());
            for i in 0..count {
                let shot = c * size + i;
                st.seed(seed, shot);
                st.reset();
                if let Some(l) = &mut st.log {
                    l.begin(i);
                }
                let faults = faults.map(|(ptr, rows)| &rows[ptr[shot] as usize..ptr[shot + 1] as usize]);
                st.run(plan, p, Mode { candidates, faults, given: given.of(shot), coupled: None });
                if let Some(l) = &mut st.log {
                    l.end();
                }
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
                if let Some((px, pz)) = pauli {
                    values.push(st.weight * st.expect(p, px, pz));
                }
            }
            Part { tables, lost, weights, values, log: st.log.take() }
        })
        .collect();

    let mut raw = Raw { truth: want.truth.then(|| Truth { fault_ptr: vec![0], ..Truth::default() }), ..Raw::default() };
    let mut tables: [Vec<BitMat>; 3] = Default::default();
    let (mut fx, mut fz, mut values, mut lost) = (Vec::new(), Vec::new(), Vec::new(), Vec::new());
    for (c, part) in parts.into_iter().enumerate() {
        lost.push(part.lost);
        for (all, one) in tables.iter_mut().zip(part.tables) {
            all.push(one);
        }
        raw.weights.extend(part.weights);
        values.extend(part.values);
        if let (Some(t), Some(l)) = (&mut raw.truth, part.log) {
            // the chunk counted its faults and its shots from 0
            let (base, first) = (t.faults.len() as u64, (c * size) as u64);
            t.fault_ptr.extend(l.fault_ptr.iter().map(|&end| base + end));
            t.faults.extend(l.faults);
            t.leaks.extend(l.leaks.iter().map(|r| [first + r[0], r[1], r[2], r[3]]));
            t.states.extend(l.states);
            t.lost.extend(l.lost.iter().map(|&s| first as u32 + s));
            t.flips.extend(l.flips.iter().map(|f| [first as u32 + f[0], f[1]]));
            fx.push(l.fx);
            fz.push(l.fz);
        }
    }
    let [records, detectors, observables] = tables;
    raw.records = BitMat::concat(records, bits[0]);
    raw.detectors = BitMat::concat(detectors, bits[1]);
    raw.observables = BitMat::concat(observables, bits[2]);
    if raw.weights.iter().all(|&w| w == 1.0) {
        raw.weights.clear();
    }
    if let Some(t) = &mut raw.truth {
        t.fx = BitMat::concat(fx, n);
        t.fz = BitMat::concat(fz, n);
    }
    (raw, values, BitMat::concat(lost, bits[0]))
}

/// `shots` shots of `program`: same arguments, same bytes, on any machine.
pub fn sample(program: &Program, shots: usize, seed: u64, want: Want, only: Only) -> Result<Raw> {
    Ok(sample_lost(program, shots, seed, want, only)?.0)
}

/// `sample` and the lost mask (shots, n_records): bit r is set when record r was read from a lost qubit (it reads 0).
// the mask rides beside `Raw`, not in it; moving it in means changing qliff-core and crates/frame
pub fn sample_lost(program: &Program, shots: usize, seed: u64, want: Want, only: Only) -> Result<(Raw, BitMat)> {
    sample_given(program, shots, seed, want, only, Given::default())
}

pub fn sample_given(program: &Program, shots: usize, seed: u64, want: Want, only: Only, given: Given) -> Result<(Raw, BitMat)> {
    let plan = Plan::new(program)?;
    given.check(program, shots)?;
    let candidates = only == Only::LeakCandidates && plan.splits(program);
    if candidates && shots > 0 && plan.candidate_probability() <= 0.0 {
        return invalid("a program sampled given a leak candidate", "have a leak site with a rate above 0", shots);
    }
    let (raw, _values, lost) = batch(&plan, program, shots, seed, want, candidates, None, None, given);
    Ok((raw, lost))
}

/// P(a shot has a leak candidate); 1.0 when a chain modulates a leak rate.
pub fn leak_candidate_probability(program: &Program) -> Result<f64> {
    program.check()?;
    let rows = || program.ops.iter().filter(|o| kind(o) == K_LEAK).map(|o| o[3] as usize);
    if rows().any(|row| program.leak_mod.get(row).is_some_and(|&m| m != 0)) {
        return Ok(1.0);
    }
    // 1 - prod(1 - rate), kept exact for small rates
    let rate = |row: usize| if program.leak_rate[row] > 0.0 { program.leak_rate[row].min(1.0) } else { 0.0 };
    Ok(-rows().map(|row| (-rate(row)).ln_1p()).sum::<f64>().exp_m1())
}

/// One shot per row of `fault_ptr` with exactly the given `[site ordinal, branch]` faults fired; all else is drawn.
/// With `pauli` (one byte per qubit) also each shot's weight * <P> on its final state.
pub fn replay(
    program: &Program,
    fault_ptr: &[u64],
    faults: &[[u32; 2]],
    seed: u64,
    want: Want,
    pauli: Option<(&[u8], &[u8])>,
) -> Result<(Raw, Vec<f64>)> {
    replay_given(program, fault_ptr, faults, seed, want, pauli, Given::default())
}

pub fn replay_given(
    program: &Program,
    fault_ptr: &[u64],
    faults: &[[u32; 2]],
    seed: u64,
    want: Want,
    pauli: Option<(&[u8], &[u8])>,
    given: Given,
) -> Result<(Raw, Vec<f64>)> {
    if let Some((px, pz)) = pauli {
        on_qubits(program, px, pz)?;
    }
    if lossy(program) {
        // a replay returns no lost mask; loss needs one carried through the rare-event estimators
        return Err(Error::Unsupported(
            "a replay has no place for a lost record yet (atom loss: Loss), so the stratified and splitting estimators cannot run this noise. Sample it, or drop the piece: noise.without(\"loss\").".into(),
        ));
    }
    let plan = Plan::new(program)?;
    let whole = fault_ptr.first() == Some(&0) && fault_ptr.last() == Some(&(faults.len() as u64)) && fault_ptr.windows(2).all(|w| w[0] <= w[1]);
    if !whole {
        return invalid("fault_ptr", &format!("be a row pointer over {} faults", faults.len()), fault_ptr.len());
    }
    for w in fault_ptr.windows(2) {
        let rows = &faults[w[0] as usize..w[1] as usize];
        let known = |f: &[u32; 2]| plan.site_table.get(f[0] as usize).is_some_and(|&t| (f[1] as usize) < program.branches(t as usize).len());
        if !rows.iter().all(known) || rows.windows(2).any(|f| f[0][0] >= f[1][0]) {
            return invalid("the faults of a shot", "name branches of existing sites, one per site, in circuit order", rows);
        }
    }
    given.check(program, fault_ptr.len() - 1)?;
    let (raw, values, _lost) = batch(&plan, program, fault_ptr.len() - 1, seed, want, false, Some((fault_ptr, faults)), pauli, given);
    Ok((raw, values))
}

/// (mean, standard error) of weight * <P> on the final state; unbiased for signed branches. A leaked qubit of P
/// gives 1 - 2 * read1, a lost one 0; where a pair gate meets |11> in superposition the leakage rules are not a channel.
pub fn estimate(program: &Program, px: &[u8], pz: &[u8], shots: usize, seed: u64) -> Result<(f64, f64)> {
    let n = program.n_qubits as usize;
    on_qubits(program, px, pz)?;
    if shots == 0 {
        return invalid("shots", "be at least 1", shots);
    }
    let plan = Plan::new(program)?;
    let size = grain(shots);
    let sums: Vec<(f64, f64)> = (0..shots.div_ceil(size)).into_par_iter().map(|c| {
        let mut st = Shot::new(n, 0, 0);
        (c * size..(shots.min((c + 1) * size))).fold((0.0, 0.0), |(sum, squares), shot| {
            st.seed(seed, shot);
            st.reset();
            st.run(&plan, program, Mode::default());
            let v = st.weight * st.expect(program, px, pz);
            (sum + v, squares + v * v)
        })
    }).collect();
    let (sum, squares) = sums.iter().fold((0.0, 0.0), |a, b| (a.0 + b.0, a.1 + b.1));
    let k = shots as f64;
    let mean = sum / k;
    // one shot says nothing about its own spread
    let stderr = if shots < 2 { f64::INFINITY } else { ((squares / k - mean * mean).max(0.0) / (k - 1.0)).sqrt() };
    Ok((mean, stderr))
}

/// `shots` trajectories that keep their state across calls.
// one full tableau per shot (about n^2 / 2 bytes), unguarded; sharing the Clifford part is the upgrade
pub struct SimState {
    n_qubits: u32,
    shots: Vec<Shot>,
    /// (levels, start) of each hidden chain met so far: a later piece must mean the same chain by an id
    chains: Vec<(Vec<f64>, Vec<f64>)>,
}

impl SimState {
    pub fn new(n_qubits: u32, shots: usize, seed: u64) -> Result<Self> {
        let shots = (0..shots).into_par_iter().map(|s| {
            let (coin, noise) = unit_seeds(seed, s);
            Shot::new(n_qubits as usize, coin, noise)
        }).collect();
        Ok(SimState { n_qubits, shots, chains: Vec::new() })
    }

    pub fn n_qubits(&self) -> u32 {
        self.n_qubits
    }

    pub fn shots(&self) -> usize {
        self.shots.len()
    }

    /// Run `program` on the shots in `on` (ascending) from where each left off; -> their records in `on`'s order.
    pub fn run(&mut self, program: &Program, on: &[u32]) -> Result<BitMat> {
        Ok(self.run_lost(program, on)?.0)
    }

    /// `run`, and which records were read from a lost qubit (they read 0).
    pub fn run_lost(&mut self, program: &Program, on: &[u32]) -> Result<(BitMat, BitMat)> {
        if program.n_qubits != self.n_qubits {
            return invalid("a piece of circuit", &format!("be compiled for the {} qubits of its Sim", self.n_qubits), program.n_qubits);
        }
        if on.windows(2).any(|w| w[0] >= w[1]) || on.last().is_some_and(|&s| s as usize >= self.shots.len()) {
            return invalid("on", &format!("list shots below {} once each, ascending", self.shots.len()), on.len());
        }
        let plan = Plan::new(program)?;
        if plan.signed {
            // records alone would drop the weights, and with them the statistics
            return Err(Error::Unsupported(
                "Sim returns plain records, and this noise needs signed weights. Attach noise.positive() instead.".into(),
            ));
        }
        // a shot knows a chain only by its id, so an id must keep its levels and start
        let spec = |k: usize| {
            let states = program.states(k);
            (&program.spec_level[states.clone()], &program.spec_init[states])
        };
        for (k, known) in self.chains.iter().enumerate().take(program.n_chains()) {
            let (levels, init) = spec(k);
            if known.0 != levels || known.1 != init {
                let rule = format!("keep its {} states, their levels and their start from piece to piece (attach the same noise to each)", known.0.len());
                return invalid(&format!("hidden chain {k}"), &rule, (levels, init));
            }
        }
        for k in self.chains.len()..program.n_chains() {
            let (levels, init) = spec(k);
            self.chains.push((levels.to_vec(), init.to_vec()));
        }
        // `on` is ascending, so its shots split off in one pass
        let mut picked: Vec<&mut Shot> = Vec::with_capacity(on.len());
        let (mut rest, mut base) = (&mut self.shots[..], 0);
        for &s in on {
            let tail = std::mem::take(&mut rest);
            let (one, tail) = tail[s as usize - base..].split_first_mut().expect("on was checked against the shot count");
            picked.push(one);
            (rest, base) = (tail, s as usize + 1);
        }
        let bits = program.n_records();
        // a piece that measures nothing still runs its shots: one byte each to zip with, dropped below
        let width = bits.div_ceil(8);
        let step = width.max(1);
        let mut data = vec![0u8; on.len() * step];
        let mut lost = vec![0u8; on.len() * step];
        let run = |((st, row), gone): ((&mut Shot, &mut [u8]), &mut [u8])| {
            st.run(&plan, program, Mode::default());
            pack(&st.rec, row);
            mark(&st.lost, gone);
        };
        if on.len() == 1 {
            picked.into_iter().zip(data.chunks_mut(step)).zip(lost.chunks_mut(step)).for_each(run);
        } else {
            picked.into_par_iter().zip(data.par_chunks_mut(step)).zip(lost.par_chunks_mut(step)).for_each(run);
        }
        data.truncate(on.len() * width);
        lost.truncate(on.len() * width);
        Ok((BitMat { data, rows: on.len(), bits }, BitMat { data: lost, rows: on.len(), bits }))
    }
}
