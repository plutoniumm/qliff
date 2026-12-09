use super::*;
use qliff_core::program::{op, Path, K_GATE, K_MARK, K_MEAS, K_NOISE, K_PEEK, K_STEP, LEAK_ANY, LEAK_LOSS, LEAK_ON_ONE, LEAK_PAIR_A, LEAK_PAIR_B, M, MR, NONE, R};
use qliff_core::tableau::{OP_CX, OP_CZ, OP_H, OP_RESET, OP_S, OP_X, OP_Y, OP_Z};

const SHOTS: usize = 20_000;
const RECORDS: Want = Want { records: true, detectors: false, observables: false, truth: false };
const TRUTH: Want = Want { records: true, detectors: false, observables: false, truth: true };
const EVERYTHING: Want = Want { records: true, detectors: true, observables: true, truth: true };

fn program(n: u32, ops: Vec<[u32; 4]>) -> Program {
    Program { n_qubits: n, ops, ..Program::default() }
}

fn g(opcode: u8, q: u32) -> [u32; 4] {
    op(K_GATE, opcode as u32, q, NONE, 0)
}

fn g2(opcode: u8, a: u32, b: u32) -> [u32; 4] {
    op(K_GATE, opcode as u32, a, b, 0)
}

fn when(opcode: u8, q: u32, rec: u32) -> [u32; 4] {
    op(K_GATE, opcode as u32, q, NONE, 1 + rec)
}

fn m(q: u32) -> [u32; 4] {
    op(K_MEAS, M, q, 0, 0)
}

fn site(q: u32, table: u32) -> [u32; 4] {
    op(K_NOISE, 0, q, NONE, table)
}

fn leak(how: u32, a: u32, b: u32, row: u32) -> [u32; 4] {
    op(K_LEAK, how, a, b, row)
}

fn table(p: &mut Program, branches: &[(f64, u8)]) -> u32 {
    if p.table_ptr.is_empty() {
        p.table_ptr.push(0);
        p.branch_ptr.push(0);
    }
    for &(w, opcode) in branches {
        p.branch_w.push(w);
        p.branch_ops.push([opcode as u32, 0]);
        p.branch_ptr.push(p.branch_ops.len() as u32);
    }
    p.table_ptr.push(p.branch_w.len() as u32);
    p.table_ptr.len() as u32 - 2
}

fn mix(p: &mut Program, branches: &[(f64, &[u8])]) -> u32 {
    if p.table_ptr.is_empty() {
        p.table_ptr.push(0);
        p.branch_ptr.push(0);
    }
    for &(w, opcodes) in branches {
        p.branch_w.push(w);
        p.branch_ops.extend(opcodes.iter().map(|&o| [o as u32, 0]));
        p.branch_ptr.push(p.branch_ops.len() as u32);
    }
    p.table_ptr.push(p.branch_w.len() as u32);
    p.table_ptr.len() as u32 - 2
}

fn chain(p: &mut Program, levels: &[f64], init: &[f64]) {
    if p.spec_ptr.is_empty() {
        p.spec_ptr.push(0);
    }
    p.chain_spec.push(p.spec_ptr.len() as u32 - 1);
    p.spec_level.extend_from_slice(levels);
    p.spec_init.extend_from_slice(init);
    p.spec_ptr.push(p.spec_level.len() as u32);
}

fn couple(p: &mut Program, chain: u32, gain: f64, fire: [u32; 2]) -> u32 {
    if p.mod_ptr.is_empty() {
        p.mod_ptr.push(0);
    }
    p.mod_chain.push(chain);
    p.mod_gain.push(gain);
    p.mod_fire.push(fire);
    p.mod_ptr.push(p.mod_chain.len() as u32);
    p.mod_ptr.len() as u32 - 1
}

fn leaky(n: u32, ops: Vec<[u32; 4]>, rules: [f64; 3], rates: &[f64]) -> Program {
    Program {
        n_qubits: n,
        ops,
        leak_q: vec![rules; n as usize],
        leak_kick: vec![[NONE, NONE]; n as usize],
        leak_rate: rates.to_vec(),
        ..Program::default()
    }
}

fn records(p: &Program, shots: usize, seed: u64) -> BitMat {
    sample(p, shots, seed, RECORDS, Only::All).unwrap().records
}

fn ones(m: &BitMat, j: usize) -> usize {
    (0..m.rows).filter(|&r| m.get(r, j)).count()
}

fn near(k: usize, n: usize, p: f64) {
    let sd = (n as f64 * p * (1.0 - p)).sqrt().max(1.0);
    assert!((k as f64 - n as f64 * p).abs() <= 5.0 * sd, "{k} of {n} is not {p}");
}

#[test]
fn branch_table_statistics_and_weights() {
    let mut p = program(1, vec![site(0, 0), m(0)]);
    table(&mut p, &[(0.3, OP_X), (0.1, OP_Y), (0.2, OP_Z)]);
    let raw = sample(&p, SHOTS, 1, TRUTH, Only::All).unwrap();
    near(ones(&raw.records, 0), SHOTS, 0.4);
    assert!(raw.weights.is_empty(), "a positive table leaves every weight at 1");
    let t = raw.truth.unwrap();
    for (b, want) in [0.3, 0.1, 0.2].into_iter().enumerate() {
        near(t.faults.iter().filter(|f| f[1] as usize == b).count(), SHOTS, want);
    }
    assert!(t.lost.is_empty() && t.faults.iter().all(|f| f[0] == 0));
    assert_eq!((t.fault_ptr.len(), t.fault_ptr[SHOTS] as usize), (SHOTS + 1, t.faults.len()));

    // a quasi-probability between two H: identity 1.2, Z -0.2, gamma = 1.4
    let mut p = program(1, vec![g(OP_H, 0), site(0, 0), g(OP_H, 0), m(0)]);
    table(&mut p, &[(-0.2, OP_Z)]);
    assert_eq!(p.path(), Path::Frame);
    let raw = sample(&p, SHOTS, 2, RECORDS, Only::All).unwrap();
    assert!(raw.weights.iter().all(|w| (w.abs() - 1.4).abs() < 1e-12));
    assert!((0..SHOTS).all(|s| raw.records.get(s, 0) == (raw.weights[s] < 0.0)));
    near(ones(&raw.records, 0), SHOTS, 0.2 / 1.4);
    // E[w] = 1.2 - 0.2 = 1, sd of the mean = sqrt(0.96 / shots) = 0.007
    let mean = raw.weights.iter().sum::<f64>() / SHOTS as f64;
    assert!((mean - 1.0).abs() < 0.035, "mean weight {mean}");
}

#[test]
fn faults_drawn_by_jumps_keep_each_sites_law() {
    let rates = [0.0, 0.02, 1.0, 0.5, 0.3, 0.0];
    let ops = vec![site(0, 0), site(1, 1), site(2, 2), g(OP_H, 3), site(3, 3), site(4, 4), g(OP_H, 3), site(0, 5), m(0), m(1), m(2), m(4)];
    let mut p = program(5, ops);
    table(&mut p, &[(0.0, OP_X)]);
    table(&mut p, &[(0.02, OP_X)]);
    table(&mut p, &[(1.0, OP_X)]);
    table(&mut p, &[(0.4, OP_X), (0.1, OP_Z)]);
    table(&mut p, &[(0.3, OP_X)]);
    table(&mut p, &[]);
    let raw = sample(&p, SHOTS, 41, TRUTH, Only::All).unwrap();
    let t = raw.truth.unwrap();
    let fired = |shot: usize, s: u32| t.faults[t.fault_ptr[shot] as usize..t.fault_ptr[shot + 1] as usize].iter().any(|f| f[0] == s);
    for (s, &rate) in rates.iter().enumerate() {
        near((0..SHOTS).filter(|&shot| fired(shot, s as u32)).count(), SHOTS, rate);
    }
    near(t.faults.iter().filter(|f| *f == &[3, 0]).count(), SHOTS, 0.4);
    near(t.faults.iter().filter(|f| *f == &[3, 1]).count(), SHOTS, 0.1);
    near((0..SHOTS).filter(|&shot| fired(shot, 3) && fired(shot, 4)).count(), SHOTS, 0.15);
    near((0..SHOTS).filter(|&shot| fired(shot, 1) && fired(shot, 4)).count(), SHOTS, 0.006);
    for (j, rate) in [0.0, 0.02, 1.0, 0.3].into_iter().enumerate() {
        near(ones(&raw.records, j), SHOTS, rate);
        assert!((0..SHOTS).all(|shot| raw.records.get(shot, j) == fired(shot, [0, 1, 2, 4][j])));
    }
    assert!(t.lost.is_empty());

    let (ptr, faults) = ([0u64, 0, 2, 3, 6], [[1u32, 0], [4, 0], [5, 0], [0, 0], [3, 1], [4, 0]]);
    let mut q = p.clone();
    q.branch_w.push(0.25);
    q.branch_ops.push([OP_X as u32, 0]);
    q.branch_ptr.push(q.branch_ops.len() as u32);
    *q.table_ptr.last_mut().unwrap() += 1;
    let again = replay(&q, &ptr, &faults, 42, TRUTH, None).unwrap().0;
    let rec = |shot: usize| (0..4).map(|j| again.records.get(shot, j)).collect::<Vec<_>>();
    assert_eq!([rec(0), rec(1), rec(2), rec(3)], [[false; 4].to_vec(), vec![false, true, false, true], vec![true, false, false, false], vec![true, false, false, true]]);
    let t = again.truth.unwrap();
    assert_eq!((t.fault_ptr, t.faults), (ptr.to_vec(), faults.to_vec()));
}

#[test]
fn sites_are_jumped_over_each_at_its_own_rate_and_place() {
    let ops = vec![g(OP_H, 0), site(0, 0), g(OP_H, 0), site(0, 1), g2(OP_CX, 0, 1), site(1, 1), m(0), m(1), site(0, 1), site(0, 2), site(1, 3), site(0, 4)];
    let mut p = program(2, ops);
    table(&mut p, &[(0.3, OP_Z)]);
    table(&mut p, &[(0.2, OP_X), (0.05, OP_X)]);
    table(&mut p, &[]);
    table(&mut p, &[(1.0, OP_Z)]);
    table(&mut p, &[(2e-3, OP_X)]);
    let shots = 200_000;
    let raw = sample(&p, shots, 91, TRUTH, Only::All).unwrap();
    let t = raw.truth.unwrap();
    let fired = |s: usize, site: u32| t.faults[t.fault_ptr[s] as usize..t.fault_ptr[s + 1] as usize].iter().any(|f| f[0] == site);
    for s in 0..shots {
        let (a, b, c) = (fired(s, 0), fired(s, 1), fired(s, 2));
        assert_eq!((raw.records.get(s, 0), raw.records.get(s, 1)), (a ^ b, a ^ b ^ c), "shot {s}");
        assert!(!fired(s, 4) && fired(s, 5), "shot {s}: an empty table never fires, a weight of 1 always");
    }
    for (site, rate) in [(0, 0.3), (1, 0.25), (2, 0.25), (3, 0.25), (6, 2e-3)] {
        near((0..shots).filter(|&s| fired(s, site)).count(), shots, rate);
    }
    for site in 1..4 {
        near(t.faults.iter().filter(|f| *f == &[site, 1]).count(), shots, 0.05);
    }
    for pattern in 0..16u32 {
        let want: f64 = (0..4).map(|i| if pattern >> i & 1 == 1 { [0.3, 0.25, 0.25, 0.25][i] } else { [0.7, 0.75, 0.75, 0.75][i] }).product();
        near((0..shots).filter(|&s| (0..4).all(|i| fired(s, i) == (pattern >> i & 1 == 1))).count(), shots, want);
    }
    let again = replay(&p, &t.fault_ptr, &t.faults, 5, RECORDS, None).unwrap().0;
    assert_eq!(again.records, raw.records);
}

#[test]
fn a_negative_identity_is_drawn_with_its_sign() {
    // identity -0.2, half turn 0.5, quarter turn 0.7, gamma 1.4: about Z on |+>, <X> = -0.7, <Y> = 0.7
    let turns: [(&[u8], &[u8], [u8; 2], f64); 2] = [(&[OP_Z], &[OP_S], [1, 0], 0.7), (&[OP_X], &[OP_H, OP_S, OP_H], [0, 1], -0.7)];
    for (seed, (half, quarter, axis, y)) in turns.into_iter().enumerate() {
        let seed = 43 + 2 * seed as u64;
        let mut p = program(1, if axis[0] == 1 { vec![g(OP_H, 0), site(0, 0)] } else { vec![site(0, 0)] });
        mix(&mut p, &[(0.5, half), (0.7, quarter)]);
        assert!(p.identity_weight(0) < -0.19);
        // every shot is +-1.4 or 0, half of them 0: the spread is sqrt(1.96 / 2 - 0.49) = 0.7
        for (x, z, want) in [(axis[0], axis[1], -0.7), (1, 1, y)] {
            let (mean, stderr) = estimate(&p, &[x], &[z], SHOTS, seed).unwrap();
            assert!((mean - want).abs() < 5.0 * stderr, "{axis:?}: <{x}{z}> = {mean} +- {stderr}, not {want}");
            assert!((stderr - 0.7 / (SHOTS as f64).sqrt()).abs() < 1e-3);
        }
        // the negative identity is drawn 0.2 / 1.4 of the time: E[w] = 1, sd of the mean sqrt(1.96 - 1) / sqrt(shots)
        let w = sample(&p, SHOTS, seed, RECORDS, Only::All).unwrap().weights;
        assert!(w.iter().all(|w| (w.abs() - 1.4).abs() < 1e-12));
        near(w.iter().filter(|&&w| w < 0.0).count(), SHOTS, 0.2 / 1.4);
        let mean = w.iter().sum::<f64>() / SHOTS as f64;
        assert!((mean - 1.0).abs() < 0.035, "mean weight {mean}");
    }
}

#[test]
fn a_coupled_site_needs_a_positive_table() {
    let mut p = program(1, vec![site(0, 0), m(0)]);
    table(&mut p, &[(0.7, OP_X), (0.5, OP_Z)]);
    assert!(sample(&p, 4, 47, RECORDS, Only::All).is_ok());
    chain(&mut p, &[1.0, 2.0], &[0.5, 0.5]);
    p.site_mod = vec![couple(&mut p, 0, 1.0, [NONE, 0])];
    assert!(sample(&p, 4, 47, RECORDS, Only::All).is_err());
}

#[test]
fn reset_and_clifford_branches() {
    let mut p = program(1, vec![g(OP_X, 0), site(0, 0), m(0)]);
    table(&mut p, &[(1.0, OP_RESET)]);
    let raw = sample(&p, 64, 3, TRUTH, Only::All).unwrap();
    assert_eq!((ones(&raw.records, 0), raw.truth.unwrap().lost.len()), (0, 64));
    let mut p = program(1, vec![site(0, 0), m(0)]);
    (p.table_ptr, p.branch_w, p.branch_ptr) = (vec![0, 1], vec![1.0], vec![0, 2]);
    p.branch_ops = vec![[OP_RESET as u32, 0], [OP_X as u32, 0]];
    assert_eq!(ones(&records(&p, 64, 4), 0), 64);
    let mut p = program(2, vec![op(K_NOISE, 0, 0, 1, 0), m(0), m(1)]);
    (p.table_ptr, p.branch_w, p.branch_ptr, p.branch_ops) = (vec![0, 1], vec![1.0], vec![0, 1], vec![[OP_X as u32, 1]]);
    let rec = records(&p, 64, 5);
    assert_eq!((ones(&rec, 0), ones(&rec, 1)), (0, 64));
    let mut p = program(1, vec![site(0, 0), m(0)]);
    table(&mut p, &[(1.0, OP_H)]);
    assert_eq!(p.path(), Path::Frame);
    near(ones(&records(&p, SHOTS, 6), 0), SHOTS, 0.5);
    table(&mut p, &[(0.5, OP_Z)]);
    p.twirl = vec![1, 1];
    assert_eq!(p.path(), Path::Shot);
}

#[test]
fn conditioned_clifford_follows_the_record() {
    let p = program(2, vec![g(OP_H, 0), m(0), when(OP_H, 1, 0), when(OP_S, 1, 0), when(OP_S, 1, 0), when(OP_H, 1, 0), m(1)]);
    assert_eq!(p.path(), Path::Shot);
    let rec = records(&p, 2000, 7);
    assert!((0..2000).all(|s| rec.get(s, 0) == rec.get(s, 1)));
    near(ones(&rec, 0), 2000, 0.5);
}

#[test]
fn readout_flips_by_the_outcome_and_conditions_read_the_record() {
    let mut p = program(2, vec![g(OP_X, 0), op(K_MEAS, M, 0, 1, 0), op(K_MEAS, M, 1, 1, 0)]);
    p.readouts = vec![[0.1, 0.3]];
    let rec = records(&p, SHOTS, 8);
    near(ones(&rec, 0), SHOTS, 0.7);
    near(ones(&rec, 1), SHOTS, 0.1);
    let mut p = program(2, vec![op(K_MEAS, M, 0, 1, 0), when(OP_X, 1, 0), m(1)]);
    p.readouts = vec![[1.0, 0.0]];
    let rec = records(&p, 64, 9);
    assert_eq!((ones(&rec, 0), ones(&rec, 1)), (64, 64));
}

#[test]
fn crosstalk_flips_by_the_other_outcome() {
    let ops = vec![g(OP_X, 1), g(OP_H, 2), m(0), op(K_MEAS, M, 1, 1, 0), m(2), m(3), when(OP_X, 4, 0), m(4)];
    let mut p = program(5, ops);
    p.readouts = vec![[0.0, 1.0]];
    (p.xtalk, p.xtalk_p) = (vec![[0, 1], [3, 2]], vec![[0.1, 0.4]; 2]);
    let rec = records(&p, SHOTS, 10);
    near(ones(&rec, 0), SHOTS, 0.4);
    assert_eq!(ones(&rec, 1), 0);
    near(ones(&rec, 3), SHOTS, 0.5 * 0.1 + 0.5 * 0.4);
    assert!((0..SHOTS).all(|s| rec.get(s, 4) == rec.get(s, 0)));
    near((0..SHOTS).filter(|&s| rec.get(s, 2) && rec.get(s, 3)).count(), SHOTS, 0.5 * 0.4);
}

#[test]
fn a_peek_reads_the_outcome_not_the_record() {
    for code in [M, MR] {
        let mut p = program(2, vec![g(OP_H, 0), op(K_MEAS, code, 0, 1, 0), op(K_PEEK, 0, 0, 0, 0), site(1, 0), m(1)]);
        p.readouts = vec![[0.25, 0.25]];
        table(&mut p, &[(1.0, OP_X)]);
        chain(&mut p, &[0.0, 1.0], &[1.0, 0.0]);
        p.site_mod = vec![couple(&mut p, 0, 1.0, [NONE, 0])];
        let rec = records(&p, SHOTS, 21);
        near(ones(&rec, 1), SHOTS, 0.5);
        near((0..SHOTS).filter(|&s| rec.get(s, 0) != rec.get(s, 1)).count(), SHOTS, 0.25);
    }
    let ops = vec![g(OP_H, 0), g(OP_H, 2), m(0), m(2), op(K_PEEK, 0, 0, 0, 0), op(K_PEEK, 1, 0, 2, 0), site(1, 0), m(1)];
    let mut p = program(3, ops);
    table(&mut p, &[(1.0, OP_X)]);
    chain(&mut p, &[0.0, 0.0, 0.0, 1.0], &[1.0, 0.0, 0.0, 0.0]);
    p.site_mod = vec![couple(&mut p, 0, 1.0, [NONE, 0])];
    let rec = records(&p, 4096, 22);
    assert!((0..4096).all(|s| rec.get(s, 2) == (rec.get(s, 0) && rec.get(s, 1))));
    near(ones(&rec, 2), 4096, 0.25);
}

#[test]
fn a_reset_fails_by_the_state_it_meets() {
    for in_x in [false, true] {
        let ops = [
            g(OP_X, 0),
            op(K_MEAS, R, 0, 0, 1),
            m(0),
            op(K_MEAS, R, 1, 0, 1),
            m(1),
            g(OP_H, 2),
            g2(OP_CX, 2, 3),
            op(K_MEAS, MR, 2, 0, 1),
            m(2),
            m(3),
        ];
        let mut all: Vec<[u32; 4]> = if in_x { (0..4).map(|q| g(OP_H, q)).collect() } else { Vec::new() };
        for o in ops {
            let qs: Vec<u32> = [o[1], o[2]].into_iter().take(1 + (qliff_core::program::kind(&o) == K_GATE) as usize).filter(|&q| in_x && q < 4).collect();
            all.extend(qs.iter().map(|&q| g(OP_H, q)));
            all.push(o);
            all.extend(qs.iter().map(|&q| g(OP_H, q)));
        }
        let mut p = program(4, all);
        p.resets = vec![[0.1, 0.3]];
        let raw = sample(&p, SHOTS, 21, TRUTH, Only::All).unwrap();
        let r = &raw.records;
        near(ones(r, 0), SHOTS, 0.3);
        near(ones(r, 1), SHOTS, 0.1);
        near(ones(r, 2), SHOTS, 0.5);
        assert!((0..SHOTS).all(|s| r.get(s, 2) == r.get(s, 4)));
        let met = ones(r, 2);
        near((0..SHOTS).filter(|&s| r.get(s, 2) && r.get(s, 3)).count(), met, 0.3);
        near((0..SHOTS).filter(|&s| !r.get(s, 2) && r.get(s, 3)).count(), SHOTS - met, 0.1);
        let failed: Vec<u32> = (0..SHOTS).filter(|&s| r.get(s, 0) || r.get(s, 1) || r.get(s, 3)).map(|s| s as u32).collect();
        assert_eq!(raw.truth.unwrap().lost, failed);
    }
}

#[test]
fn a_gate_conditioned_on_a_flipped_record_is_lost() {
    let mark = op(K_MARK, 0, 0, 0, 0);
    for ops in [
        vec![op(K_MEAS, M, 0, 1, 0), when(OP_X, 1, 0), mark, m(1)],
        vec![op(K_MEAS, M, 0, 1, 0), g(OP_H, 1), when(OP_Z, 1, 0), mark, g(OP_H, 1), m(1)],
    ] {
        let mut p = program(2, ops);
        p.readouts = vec![[1.0, 0.0]];
        let raw = sample(&p, 8, 49, TRUTH, Only::All).unwrap();
        assert_eq!((ones(&raw.records, 0), ones(&raw.records, 1)), (8, 8));
        let t = raw.truth.unwrap();
        assert_eq!(t.flips, (0..8u32).map(|s| [s, 0]).collect::<Vec<_>>());
        assert_eq!(t.lost, (0..8u32).collect::<Vec<_>>(), "the first gate after the flip");
    }
    let mut p = program(2, vec![g(OP_X, 0), op(K_MEAS, M, 0, 1, 0), when(OP_X, 1, 0), mark, m(1)]);
    p.readouts = vec![[0.0, 0.0]];
    let raw = sample(&p, 8, 49, TRUTH, Only::All).unwrap();
    let t = raw.truth.unwrap();
    assert_eq!((ones(&raw.records, 1), t.flips.len(), t.lost.len()), (8, 0, 0));
}

#[test]
fn detectors_fold_against_the_noiseless_run() {
    let mut p = program(1, vec![g(OP_X, 0), site(0, 0), m(0)]);
    table(&mut p, &[(0.25, OP_X)]);
    (p.det_ptr, p.det_rec, p.obs_ptr, p.obs_rec) = (vec![0, 1], vec![0], vec![0, 1], vec![0]);
    let raw = sample(&p, SHOTS, 10, EVERYTHING, Only::All).unwrap();
    near(ones(&raw.detectors, 0), SHOTS, 0.25);
    near(ones(&raw.records, 0), SHOTS, 0.75);
    assert_eq!(raw.detectors.data, raw.observables.data);
    let mut p = program(2, vec![g(OP_X, 0), op(K_MEAS, M, 0, 1, 0), when(OP_X, 1, 0), m(1)]);
    p.readouts = vec![[0.0, 0.25]];
    (p.det_ptr, p.det_rec) = (vec![0, 1], vec![1]);
    near(ones(&sample(&p, SHOTS, 11, EVERYTHING, Only::All).unwrap().detectors, 0), SHOTS, 0.25);
}

fn pair_leak(how: u32, gate: u8, excited: [bool; 2], rules: [f64; 3]) -> Program {
    let mut ops: Vec<[u32; 4]> = (0..2).filter(|&q| excited[q as usize]).map(|q| g(OP_X, q)).collect();
    ops.extend([leak(how, 0, 1, 0), g2(gate, 0, 1), m(0), m(1)]);
    leaky(2, ops, rules, &[1.0])
}

#[test]
fn a_pair_gate_leaks_from_11_only() {
    for (excited, want) in [([false, false], (0, 0)), ([true, false], (64, 0)), ([false, true], (0, 64)), ([true, true], (0, 0))] {
        for how in [LEAK_PAIR_B, LEAK_PAIR_A] {
            let raw = sample(&pair_leak(how, OP_CZ, excited, [0.0, 0.0, 1.0]), 64, 12, TRUTH, Only::All).unwrap();
            assert_eq!((ones(&raw.records, 0), ones(&raw.records, 1)), want, "{excited:?} {how}");
            let t = raw.truth.unwrap();
            assert_eq!(t.leaks.len(), if excited == [true, true] { 64 } else { 0 });
            assert_eq!(t.lost.len(), t.leaks.len());
            assert!(t.leaks.iter().all(|r| r[1] == (how == LEAK_PAIR_B) as u64 && r[2] == 2 && r[3] == u64::MAX));
        }
    }
}

#[test]
fn the_occupation_is_read_in_the_gate_basis() {
    let rules = [0.0, 0.0, 1.0];
    let ops = vec![g(OP_X, 0), g(OP_H, 1), leak(LEAK_PAIR_B, 0, 1, 0), g2(OP_CZ, 0, 1), m(0)];
    near(ones(&records(&leaky(2, ops, rules, &[1.0]), SHOTS, 13), 0), SHOTS, 0.5);
    for (minus, want) in [(true, 0.0), (false, 0.5)] {
        let mut ops = vec![g(OP_X, 0), g(OP_X, 1)];
        if minus {
            ops.push(g(OP_H, 1));
        }
        ops.extend([leak(LEAK_PAIR_B, 0, 1, 0), g2(OP_CX, 0, 1), m(0)]);
        near(ones(&records(&leaky(2, ops, rules, &[1.0]), SHOTS, 14), 0), SHOTS, want);
    }
    let ops = vec![g(OP_X, 0), g(OP_X, 1), g(OP_H, 1), leak(LEAK_PAIR_A, 0, 1, 0), g2(OP_CX, 0, 1), g(OP_H, 1), m(1)];
    assert_eq!(ones(&records(&leaky(2, ops, rules, &[1.0]), 64, 15), 0), 0);
}

#[test]
fn a_leaked_qubit_skips_gates_and_seeps_back_excited() {
    let ops = |pair: bool| {
        let mut ops = vec![leak(LEAK_ANY, 1, NONE, 0), g(OP_X, 1)];
        if pair {
            ops.push(g2(OP_CZ, 0, 1));
        }
        ops.push(m(1));
        ops
    };
    assert_eq!(ones(&records(&leaky(2, ops(true), [1.0, 0.0, 1.0], &[1.0]), 64, 16), 0), 64);
    assert_eq!(ones(&records(&leaky(2, ops(false), [1.0, 0.0, 1.0], &[1.0]), 64, 16), 0), 0);
    near(ones(&records(&leaky(2, ops(true), [0.3, 0.0, 1.0], &[1.0]), SHOTS, 17), 0), SHOTS, 0.3);
    let raw = sample(&pair_leak(LEAK_PAIR_B, OP_CZ, [true, true], [1.0, 0.0, 1.0]), 64, 18, TRUTH, Only::All).unwrap();
    assert_eq!((ones(&raw.records, 0), ones(&raw.records, 1)), (0, 64));
    assert!(raw.truth.unwrap().leaks.iter().all(|r| r[1..] == [1, 2, 3]));
}

#[test]
fn a_leaked_qubit_kicks_its_gate_partner() {
    for (pair, axis) in [(g2(OP_CX, 1, 0), 0), (g2(OP_CZ, 0, 1), 1), (g2(OP_CX, 0, 1), 1)] {
        for given in [0, 1] {
            let mut p = leaky(2, vec![leak(LEAK_ANY, 1, NONE, 0), pair, m(0)], [0.0, 0.0, 1.0], &[1.0]);
            let t = table(&mut p, &[(1.0, OP_X)]);
            p.leak_kick[1][given] = t;
            assert_eq!(ones(&records(&p, 64, 19), 0), if given == axis { 64 } else { 0 }, "{pair:?} {given}");
        }
    }
    for (gates, want) in [(1, 0), (2, 64)] {
        let mut ops = vec![g(OP_X, 0), g(OP_X, 1), leak(LEAK_PAIR_B, 0, 1, 0)];
        ops.extend(vec![g2(OP_CZ, 0, 1); gates]);
        ops.push(m(0));
        let mut p = leaky(2, ops, [0.0, 0.0, 1.0], &[1.0]);
        let t = table(&mut p, &[(1.0, OP_X)]);
        p.leak_kick[1][1] = t;
        assert_eq!(ones(&records(&p, 64, 20), 0), want);
    }
}

#[test]
fn a_kick_by_pair_turns_one_partner_and_not_the_other() {
    for op2 in [OP_CZ, OP_CX] {
        let ops = vec![leak(LEAK_ANY, 1, NONE, 0), g2(op2, 1, 0), g2(op2, 1, 2), m(0), m(2)];
        let mut p = leaky(3, ops, [0.0, 0.0, 1.0], &[1.0]);
        let t = table(&mut p, &[(1.0, OP_X)]);
        let axis = if op2 == OP_CX { 2 } else { 3 };
        let mut row = [1, 0, NONE, NONE];
        row[axis] = t;
        p.leak_kick_pair = vec![row];
        let rec = records(&p, 64, 26);
        assert_eq!((ones(&rec, 0), ones(&rec, 1)), (64, 0), "{op2}");
        p.leak_kick[1] = if op2 == OP_CX { [t, NONE] } else { [NONE, t] };
        p.leak_kick_pair = vec![[1, 2, NONE, NONE]];
        let rec = records(&p, 64, 27);
        assert_eq!((ones(&rec, 0), ones(&rec, 1)), (64, 0), "{op2}");
    }
}

#[test]
fn a_leaked_qubit_reads_a_coin_and_a_reset_may_return_it() {
    let p = leaky(1, vec![leak(LEAK_ANY, 0, NONE, 0), m(0)], [0.0, 0.7, 1.0], &[1.0]);
    near(ones(&records(&p, SHOTS, 21), 0), SHOTS, 0.7);
    for (clear, want) in [(1.0, 0.0), (0.0, 1.0), (0.5, 0.5)] {
        for reset in [MR, R] {
            let p = leaky(1, vec![leak(LEAK_ANY, 0, NONE, 0), op(K_MEAS, reset, 0, 0, 0), m(0)], [0.0, 1.0, clear], &[1.0]);
            let rec = records(&p, SHOTS, 22);
            near(ones(&rec, rec.bits - 1), SHOTS, want);
        }
    }
    for (clear, want) in [(1.0, 0), (0.0, 64)] {
        let mut p = leaky(1, vec![leak(LEAK_ANY, 0, NONE, 0), site(0, 0), m(0)], [0.0, 1.0, clear], &[1.0]);
        table(&mut p, &[(1.0, OP_RESET)]);
        assert_eq!(ones(&records(&p, 64, 23), 0), want);
    }
}

#[test]
fn a_measurement_that_reads_1_can_leave_the_qubit_out() {
    let run = |excited: bool, code: u32, rules: [f64; 3], rate: f64| {
        let mut ops = if excited { vec![g(OP_X, 0)] } else { vec![] };
        ops.extend([leak(LEAK_ON_ONE, 0, NONE, 0), op(K_MEAS, code, 0, 0, 0), m(0)]);
        records(&leaky(1, ops, rules, &[rate]), SHOTS, 24)
    };
    let rec = run(true, M, [0.0, 0.0, 1.0], 1.0);
    assert_eq!((ones(&rec, 0), ones(&rec, 1)), (SHOTS, 0));
    near(ones(&run(true, M, [0.0, 0.0, 1.0], 0.25), 1), SHOTS, 0.75);
    assert_eq!(ones(&run(false, M, [0.0, 1.0, 1.0], 1.0), 1), 0);
    assert_eq!(ones(&run(true, MR, [0.0, 1.0, 1.0], 1.0), 1), 0);
    assert_eq!(ones(&run(true, MR, [0.0, 1.0, 0.0], 1.0), 1), SHOTS);
}

#[test]
fn a_leak_rate_moves_with_its_chain() {
    let mut p = leaky(1, vec![leak(LEAK_ANY, 0, NONE, 0), m(0)], [0.0, 1.0, 1.0], &[1.0]);
    chain(&mut p, &[0.0, 1.0], &[0.5, 0.5]);
    p.leak_mod = vec![couple(&mut p, 0, 1.0, [NONE, 0])];
    near(ones(&records(&p, SHOTS, 25), 0), SHOTS, 0.5);
    assert_eq!(leak_candidate_probability(&p).unwrap(), 1.0);
    near(ones(&sample(&p, SHOTS, 26, RECORDS, Only::LeakCandidates).unwrap().records, 0), SHOTS, 0.5);
}

#[test]
fn the_candidate_law() {
    let rates = [0.1, 0.0, 0.3, 0.2];
    let ops: Vec<[u32; 4]> = (0..4).map(|q| leak(LEAK_ANY, q, NONE, q)).chain((0..4).map(m)).collect();
    let p = leaky(4, ops, [0.0, 1.0, 1.0], &rates);
    let q = 1.0 - 0.9 * 0.7 * 0.8;
    assert!((leak_candidate_probability(&p).unwrap() - q).abs() < 1e-12);
    let any = |rec: &BitMat, s: usize| (0..4).any(|j| rec.get(s, j));

    let all = records(&p, SHOTS, 27);
    for (j, &r) in rates.iter().enumerate() {
        near(ones(&all, j), SHOTS, r);
    }
    near((0..SHOTS).filter(|&s| any(&all, s)).count(), SHOTS, q);

    let rec = sample(&p, SHOTS, 28, RECORDS, Only::LeakCandidates).unwrap().records;
    assert!((0..SHOTS).all(|s| any(&rec, s)), "a shot with no candidate");
    let first: Vec<usize> = (0..SHOTS).map(|s| (0..4).position(|j| rec.get(s, j)).unwrap()).collect();
    for (j, want) in [0.1 / q, 0.0, 0.9 * 0.3 / q, 0.9 * 0.7 * 0.2 / q].into_iter().enumerate() {
        near(first.iter().filter(|&&f| f == j).count(), SHOTS, want);
    }
    let from0: Vec<usize> = (0..SHOTS).filter(|&s| first[s] == 0).collect();
    near(from0.iter().filter(|&&s| rec.get(s, 2)).count(), from0.len(), 0.3);
    near(from0.iter().filter(|&&s| rec.get(s, 3)).count(), from0.len(), 0.2);
    for (j, &r) in rates.iter().enumerate() {
        near(ones(&rec, j), SHOTS, r / q);
    }

    let bare = program(1, vec![m(0)]);
    assert!(sample(&bare, 5, 0, RECORDS, Only::LeakCandidates).is_err());
    assert_eq!(sample(&bare, 0, 0, RECORDS, Only::LeakCandidates).unwrap().records.rows, 0);
    assert_eq!(leak_candidate_probability(&bare).unwrap(), 0.0);
}

#[test]
fn chain_statistics() {
    let mut p = program(2, vec![op(K_MARK, 0, 0, 0, 0), site(0, 0), site(1, 0), m(0), m(1)]);
    table(&mut p, &[(0.25, OP_X)]);
    chain(&mut p, &[0.0, 2.0], &[0.5, 0.5]);
    let set = couple(&mut p, 0, 1.0, [NONE, 0]);
    p.site_mod = vec![set, set];
    let raw = sample(&p, SHOTS, 29, TRUTH, Only::All).unwrap();
    let (rec, t) = (raw.records, raw.truth.unwrap());
    near(ones(&rec, 0), SHOTS, 0.25);
    near(ones(&rec, 1), SHOTS, 0.25);
    near((0..SHOTS).filter(|&s| rec.get(s, 0) && rec.get(s, 1)).count(), SHOTS, 0.125);
    assert_eq!(t.states.len(), SHOTS);
    near(t.states.iter().filter(|&&s| s == 1).count(), SHOTS, 0.5);
    assert!((0..SHOTS).all(|s| t.states[s] == 1 || !(rec.get(s, 0) || rec.get(s, 1))));

    let mut p = program(1, vec![op(K_STEP, 0, 0, 1, 0), site(0, 0), m(0)]);
    table(&mut p, &[(0.1, OP_X)]);
    chain(&mut p, &[1.0, 3.0], &[1.0, 0.0]);
    (p.mat_ptr, p.mats) = (vec![0, 4], vec![0.5, 0.5, 0.0, 1.0]);
    p.site_mod = vec![couple(&mut p, 0, 1.0, [NONE, 0])];
    assert!((p.mean_multipliers()[0] - 2.0).abs() < 1e-12);
    near(ones(&records(&p, SHOTS, 30), 0), SHOTS, 0.2);

    let mut p = program(2, vec![site(0, 0), site(1, 0), m(0), m(1)]);
    table(&mut p, &[(0.5, OP_X)]);
    chain(&mut p, &[1.0, 2.0], &[1.0, 0.0]);
    p.site_mod = vec![couple(&mut p, 0, 0.0, [0, 1]), couple(&mut p, 0, 1.0, [NONE, 0])];
    let rec = records(&p, SHOTS, 31);
    let hot = ones(&rec, 0);
    near(hot, SHOTS, 0.5);
    assert_eq!((0..SHOTS).filter(|&s| rec.get(s, 0) && rec.get(s, 1)).count(), hot);
    near((0..SHOTS).filter(|&s| !rec.get(s, 0) && rec.get(s, 1)).count(), SHOTS - hot, 0.5);
}

#[test]
fn given_states_set_each_shot() {
    let mut p = program(1, vec![op(K_MARK, 0, 0, 0, 0), site(0, 0), m(0)]);
    table(&mut p, &[(0.25, OP_X)]);
    chain(&mut p, &[1.0, 1.0], &[0.5, 0.5]);
    chain(&mut p, &[0.0, 4.0, 1.0], &[0.0, 0.0, 1.0]);
    p.site_mod = vec![couple(&mut p, 1, 1.0, [NONE, 0])];
    let states: Vec<u8> = (0..SHOTS).map(|s| [0, 1, 2][(s % 7).min(2)]).collect();
    let (raw, _lost) = sample_given(&p, SHOTS, 33, TRUTH, Only::All, Given { chains: &[1], states: &states }).unwrap();
    let (rec, t) = (raw.records, raw.truth.unwrap());
    assert!((0..SHOTS).all(|s| t.states[2 * s + 1] == states[s]), "the truth shows the given state");
    assert!((0..SHOTS).all(|s| states[s] != 0 || !rec.get(s, 0)), "level 0 never fires");
    assert!((0..SHOTS).all(|s| states[s] != 1 || rec.get(s, 0)), "level 4 fires for sure (capped)");
    let rest: Vec<usize> = (0..SHOTS).filter(|&s| states[s] == 2).collect();
    near(rest.iter().filter(|&&s| rec.get(s, 0)).count(), rest.len(), 0.25);
    near(t.states.iter().step_by(2).filter(|&&s| s == 1).count(), SHOTS, 0.5);
    let again = replay_given(&p, &[0; 8], &[], 34, TRUTH, None, Given { chains: &[1], states: &states[..7] }).unwrap().0;
    assert_eq!(again.truth.unwrap().states.iter().skip(1).step_by(2).copied().collect::<Vec<_>>(), &states[..7]);
    for (chains, st) in [(&[2u32][..], &states[..]), (&[1], &states[1..]), (&[1, 1], &states[..])] {
        assert!(sample_given(&p, SHOTS / 2, 35, RECORDS, Only::All, Given { chains, states: st }).is_err());
    }
    assert!(sample_given(&p, 1, 36, RECORDS, Only::All, Given { chains: &[1], states: &[3] }).is_err(), "a state past the last");
}

#[test]
fn replay_fires_exactly_the_given_faults() {
    let mut p = program(2, vec![site(0, 0), site(1, 0), site(0, 1), m(0), m(1)]);
    table(&mut p, &[(0.3, OP_X)]);
    table(&mut p, &[(-0.2, OP_Z)]);
    (p.det_ptr, p.det_rec) = (vec![0, 2], vec![0, 1]);
    let (ptr, faults) = ([0u64, 0, 1, 3, 4], [[0u32, 0], [0, 0], [1, 0], [2, 0]]);
    let raw = replay(&p, &ptr, &faults, 32, EVERYTHING, None).unwrap().0;
    let rec: Vec<(bool, bool)> = (0..4).map(|s| (raw.records.get(s, 0), raw.records.get(s, 1))).collect();
    assert_eq!(rec, [(false, false), (true, false), (true, true), (false, false)]);
    assert_eq!((0..4).map(|s| raw.detectors.get(s, 0)).collect::<Vec<_>>(), [false, true, false, false]);
    assert_eq!((raw.observables.rows, raw.observables.bits), (4, 0));
    assert_eq!(raw.weights, [1.0, 1.0, 1.0, -1.0]);
    let t = raw.truth.unwrap();
    assert_eq!((t.fault_ptr, t.faults), (ptr.to_vec(), faults.to_vec()));
    assert_eq!(t.lost, [3], "a signed branch fired");

    for bad in [[[1u32, 0], [0, 0]], [[0, 0], [0, 0]], [[0, 1], [1, 0]], [[3, 0], [1, 0]]] {
        assert!(replay(&p, &[0, 2], &bad, 32, EVERYTHING, None).is_err(), "{bad:?}");
    }
    assert!(replay(&p, &[0, 3], &faults, 32, EVERYTHING, None).is_err());
    assert!(replay(&p, &[], &[], 32, EVERYTHING, None).is_err());
}

#[test]
fn a_replayed_shot_has_its_own_truth() {
    let mut p = program(2, vec![g(OP_H, 1), site(0, 0), g(OP_H, 1), op(K_MEAS, M, 0, 1, 0), op(K_MEAS, M, 1, 1, 0)]);
    table(&mut p, &[(0.5, OP_Z)]);
    p.readouts = vec![[0.5, 0.5]];
    (p.det_ptr, p.det_rec) = (vec![0, 1, 2], vec![0, 1]);
    let shots = 2000;
    let (ptr, faults): (Vec<u64>, Vec<[u32; 2]>) = ((0..=shots as u64).collect(), vec![[0, 0]; shots]);
    let raw = replay(&p, &ptr, &faults, 51, EVERYTHING, None).unwrap().0;
    let t = raw.truth.unwrap();
    assert_eq!((&t.fault_ptr, &t.faults), (&ptr, &faults));
    let mut flipped = BitMat::zeros(shots, 2);
    for f in &t.flips {
        flipped.set(f[0] as usize, f[1] as usize, true);
    }
    assert_eq!(flipped.data, raw.detectors.data);
    near(t.flips.len(), 2 * shots, 0.5);
}

#[test]
fn replay_reads_the_pauli_on_each_final_state() {
    let mut p = program(2, vec![g(OP_H, 0), g2(OP_CX, 0, 1), site(0, 0), site(0, 1), site(0, 2), site(0, 3)]);
    mix(&mut p, &[(0.5, &[OP_RESET])]);
    mix(&mut p, &[(0.5, &[OP_H, OP_RESET, OP_H])]);
    mix(&mut p, &[(-0.2, &[OP_Z])]);
    mix(&mut p, &[(0.5, &[OP_X])]);
    let (ptr, faults) = ([0u64, 0, 1, 2, 3, 4], [[0u32, 0], [1, 0], [2, 0], [3, 0]]);
    let read = |x: [u8; 2], z: [u8; 2]| replay(&p, &ptr, &faults, 53, Want::default(), Some((&x[..], &z[..]))).unwrap();
    let (raw, xx) = read([1, 1], [0, 0]);
    assert_eq!(raw.weights, [1.0, 1.0, 1.0, -1.0, 1.0]);
    assert_eq!((xx[0], xx[1], xx[2].abs(), xx[3], xx[4]), (1.0, 0.0, 1.0, 1.0, 1.0));
    let zz = read([0, 0], [1, 1]).1;
    assert_eq!((zz[0], zz[1].abs(), zz[2], zz[3], zz[4]), (1.0, 1.0, 0.0, -1.0, -1.0));
    assert!(replay(&p, &ptr, &faults, 53, Want::default(), None).unwrap().1.is_empty());
    assert!(replay(&p, &ptr, &faults, 53, Want::default(), Some((&[1][..], &[0][..]))).is_err());
}

#[test]
fn truth_frames_follow_the_gates() {
    let mark = op(K_MARK, 0, 0, 0, 0);
    let mut p = program(2, vec![site(0, 0), g2(OP_CX, 0, 1), mark, g(OP_H, 0), mark, op(K_MEAS, MR, 1, 0, 0), mark]);
    table(&mut p, &[(0.5, OP_X)]);
    let t = replay(&p, &[0, 1, 1], &[[0, 0]], 33, TRUTH, None).unwrap().0.truth.unwrap();
    let at = |m: &BitMat, row: usize| (m.get(row, 0), m.get(row, 1));
    assert_eq!((t.fx.rows, t.fx.bits, t.fz.rows), (6, 2, 6));
    assert_eq!([at(&t.fx, 0), at(&t.fz, 0)], [(true, true), (false, false)]);
    assert_eq!([at(&t.fx, 1), at(&t.fz, 1)], [(false, true), (true, false)]);
    assert_eq!([at(&t.fx, 2), at(&t.fz, 2)], [(false, false), (true, false)]);
    assert!((3..6).all(|row| at(&t.fx, row) == (false, false) && at(&t.fz, row) == (false, false)));
    assert!(t.lost.is_empty() && t.leaks.is_empty() && t.states.is_empty());
}

#[test]
fn same_arguments_same_bytes() {
    let mut p = program(2, vec![g(OP_H, 0), g2(OP_CX, 0, 1), site(0, 0), site(1, 0), m(0), m(1)]);
    table(&mut p, &[(0.2, OP_X), (0.1, OP_Z)]);
    (p.det_ptr, p.det_rec, p.obs_ptr, p.obs_rec) = (vec![0, 2], vec![0, 1], vec![0, 2], vec![0, 1]);
    let shots = 3 * SHOT_CHUNK + 7;
    let a = sample(&p, shots, 34, EVERYTHING, Only::All).unwrap();
    assert_eq!(a, sample(&p, shots, 34, EVERYTHING, Only::All).unwrap());
    assert_ne!(a.records, sample(&p, shots, 35, EVERYTHING, Only::All).unwrap().records);
    let b = sample(&p, SHOT_CHUNK + 1, 34, EVERYTHING, Only::All).unwrap();
    assert_eq!(b.records.data, a.records.data[..(SHOT_CHUNK + 1) * a.records.width()]);
    assert!((0..shots).all(|s| a.detectors.get(s, 0) == (a.records.get(s, 0) != a.records.get(s, 1))));
    assert_eq!(a.detectors.data, a.observables.data);
    near(ones(&a.detectors, 0), shots, 0.32);
    let none = sample(&p, 10, 34, Want::default(), Only::All).unwrap();
    assert_eq!((none.records.rows, none.detectors.rows, none.observables.rows, none.truth), (0, 0, 0, None));
}

#[test]
fn estimate_is_the_mean_of_weight_times_pauli() {
    let of = |p: &Program, x: [u8; 2], z: [u8; 2]| estimate(p, &x, &z, 2000, 36).unwrap();
    let bell = program(2, vec![g(OP_H, 0), g2(OP_CX, 0, 1)]);
    assert_eq!(of(&bell, [1, 1], [0, 0]), (1.0, 0.0));
    assert_eq!(of(&bell, [0, 0], [1, 1]), (1.0, 0.0));
    assert_eq!(of(&bell, [1, 1], [1, 1]), (-1.0, 0.0));
    assert_eq!(of(&bell, [1, 0], [0, 1]), (0.0, 0.0));
    assert_eq!(of(&program(2, vec![g(OP_H, 0), m(0), when(OP_X, 1, 0)]), [0, 0], [1, 1]), (1.0, 0.0));
    // qubit 0 depolarised at p = 0.3: <ZZ> = 1 - 4p/3 = 0.6, spread sqrt(1 - 0.36)
    let mut noisy = program(2, vec![g(OP_H, 0), g2(OP_CX, 0, 1), site(0, 0)]);
    table(&mut noisy, &[(0.1, OP_X), (0.1, OP_Y), (0.1, OP_Z)]);
    let (mean, stderr) = estimate(&noisy, &[0, 0], &[1, 1], SHOTS, 37).unwrap();
    assert!((mean - 0.6).abs() < 5.0 * stderr, "{mean} +- {stderr}");
    assert!((stderr - (0.64 / SHOTS as f64).sqrt()).abs() < 1e-3);
    // a quasi-probability, identity 1.2 and Z -0.2: <XX> = 1.2 + 0.2, the same in every shot
    let mut signed = program(2, vec![g(OP_H, 0), g2(OP_CX, 0, 1), site(0, 0)]);
    table(&mut signed, &[(-0.2, OP_Z)]);
    let (mean, stderr) = of(&signed, [1, 1], [0, 0]);
    assert!((mean - 1.4).abs() < 1e-9 && stderr < 1e-6, "{mean} +- {stderr}");

    assert!(estimate(&bell, &[1], &[0], 10, 0).is_err(), "a Pauli on one qubit of two");
    assert!(estimate(&bell, &[1, 1], &[0, 0], 0, 0).is_err(), "no shots");
}

#[test]
fn a_qubit_still_out_reads_as_its_record_does() {
    let p = leaky(2, vec![g(OP_X, 1), leak(LEAK_ANY, 0, NONE, 0)], [0.0, 0.9, 1.0], &[1.0]);
    let cases: [([u8; 2], [u8; 2], f64); 7] = [
        ([0, 0], [1, 0], -0.8),
        ([1, 0], [0, 0], -0.8),
        ([1, 0], [1, 0], -0.8),
        ([0, 0], [1, 1], 0.8),
        ([1, 0], [0, 1], 0.8),
        ([0, 0], [0, 1], -1.0),
        ([1, 1], [0, 0], 0.0),
    ];
    for (x, z, want) in cases {
        let (mean, stderr) = estimate(&p, &x, &z, 500, 55).unwrap();
        assert!((mean - want).abs() < 1e-12 && stderr < 1e-6, "x {x:?} z {z:?}: {mean} +- {stderr}, not {want}");
    }
    let half = leaky(1, vec![leak(LEAK_ANY, 0, NONE, 0), m(0)], [0.0, 1.0, 1.0], &[0.5]);
    near(ones(&records(&half, SHOTS, 57), 0), SHOTS, 0.5);
    let (mean, stderr) = estimate(&half, &[0], &[1], SHOTS, 57).unwrap();
    assert!(mean.abs() < 5.0 * stderr && (stderr - 1.0 / (SHOTS as f64).sqrt()).abs() < 1e-3, "{mean} +- {stderr}");
    let values = replay(&p, &[0, 0], &[], 59, Want::default(), Some((&[1, 0][..], &[0, 1][..]))).unwrap().1;
    assert!((values[0] - 0.8).abs() < 1e-12);
}

#[test]
fn sim_keeps_each_shot_between_pieces() {
    let (bell, read) = (program(2, vec![g(OP_H, 0), g2(OP_CX, 0, 1)]), program(2, vec![m(0), m(1)]));
    let all: Vec<u32> = (0..400).collect();
    let mut sim = SimState::new(2, 400, 38).unwrap();
    let none = sim.run(&bell, &all).unwrap();
    assert_eq!((sim.shots(), none.rows, none.bits, none.data.len()), (400, 400, 0, 0));
    let rec = sim.run(&read, &all).unwrap();
    assert!((0..400).all(|s| rec.get(s, 0) == rec.get(s, 1)));
    near(ones(&rec, 0), 400, 0.5);
    assert_eq!(sim.run(&read, &all).unwrap(), rec);
    let mut again = SimState::new(2, 400, 38).unwrap();
    again.run(&bell, &all).unwrap();
    assert_eq!(again.run(&read, &all).unwrap(), rec);

    let (flip, read) = (program(1, vec![g(OP_X, 0)]), program(1, vec![m(0)]));
    let mut sim = SimState::new(1, 8, 39).unwrap();
    assert_eq!(sim.run(&flip, &[1, 3]).unwrap().rows, 2);
    let rec = sim.run(&read, &[0, 1, 2, 3, 4, 5, 6, 7]).unwrap();
    assert_eq!((0..8).map(|s| rec.get(s, 0)).collect::<Vec<_>>(), [false, true, false, true, false, false, false, false]);
    assert_eq!(sim.run(&read, &[3, 4]).unwrap().data, [1, 0]);
    assert_eq!(sim.run(&read, &[3]).unwrap().data, [1]);
    assert!(sim.run(&flip, &[3]).unwrap().data.is_empty());
    assert_eq!(sim.run(&read, &[2, 3]).unwrap().data, [0, 0]);
    let none = sim.run(&read, &[]).unwrap();
    assert_eq!((none.rows, none.bits, none.data.len()), (0, 1, 0));
    for bad in [&[3u32, 1][..], &[1, 1][..], &[8][..]] {
        assert!(sim.run(&read, bad).is_err(), "{bad:?}");
    }
    assert!(sim.run(&program(2, vec![m(0)]), &[0]).is_err(), "a piece for another register");
}

#[test]
fn sim_keeps_leaks_and_chains() {
    let out = leaky(1, vec![leak(LEAK_ANY, 0, NONE, 0)], [0.0, 1.0, 1.0], &[1.0]);
    let read = leaky(1, vec![m(0)], [0.0, 1.0, 1.0], &[]);
    let all: Vec<u32> = (0..400).collect();
    let mut sim = SimState::new(1, 400, 40).unwrap();
    sim.run(&out, &all).unwrap();
    assert_eq!(ones(&sim.run(&read, &all).unwrap(), 0), 400);
    near(ones(&sim.run(&program(1, vec![m(0)]), &all).unwrap(), 0), 400, 0.5);
    assert_eq!(ones(&sim.run(&program(1, vec![op(K_MEAS, R, 0, 0, 0), m(0)]), &all).unwrap(), 0), 0);

    let mut piece = program(1, vec![site(0, 0), op(K_MEAS, MR, 0, 0, 0)]);
    table(&mut piece, &[(0.5, OP_X)]);
    chain(&mut piece, &[0.0, 2.0], &[0.5, 0.5]);
    piece.site_mod = vec![couple(&mut piece, 0, 1.0, [NONE, 0])];
    let mut sim = SimState::new(1, 400, 41).unwrap();
    let first = sim.run(&piece, &all).unwrap();
    near(ones(&first, 0), 400, 0.5);
    assert_eq!(sim.run(&piece, &all).unwrap(), first);

    let mut other = program(1, vec![m(0)]);
    chain(&mut other, &[1.0, 1.0, 1.0], &[1.0, 0.0, 0.0]);
    assert!(sim.run(&other, &all).is_err());
    for (levels, init) in [([0.0, 3.0], [0.5, 0.5]), ([0.0, 2.0], [1.0, 0.0])] {
        let mut other = program(1, vec![m(0)]);
        chain(&mut other, &levels, &init);
        assert!(sim.run(&other, &all).is_err(), "{levels:?} {init:?}");
    }
    let mut same = program(1, vec![op(K_MEAS, MR, 0, 0, 0)]);
    chain(&mut same, &[0.0, 2.0], &[0.5, 0.5]);
    assert_eq!(ones(&sim.run(&same, &all).unwrap(), 0), 0);
    assert_eq!(sim.run(&piece, &all).unwrap(), first);
    let mut signed = program(1, vec![site(0, 0), m(0)]);
    table(&mut signed, &[(-0.2, OP_Z)]);
    assert!(matches!(sim.run(&signed, &all), Err(Error::Unsupported(_))));
}

fn lossy_shots(p: &Program, shots: usize, seed: u64) -> (BitMat, BitMat) {
    let (raw, lost) = sample_lost(p, shots, seed, RECORDS, Only::All).unwrap();
    (raw.records, lost)
}

fn in_basis(x: bool, ops: &[[u32; 4]]) -> Vec<[u32; 4]> {
    let mut out = vec![g(OP_X, 0)];
    if x {
        out.push(g(OP_H, 0));
    }
    out.extend_from_slice(ops);
    if x {
        out.push(g(OP_H, 0));
    }
    out.push(m(0));
    out
}

#[test]
fn a_lost_qubit_reads_no_outcome() {
    for x in [false, true] {
        let p = leaky(1, in_basis(x, &[leak(LEAK_LOSS, 0, NONE, 0)]), [0.0, 0.5, 0.0], &[0.3]);
        let (rec, lost) = lossy_shots(&p, SHOTS, 60);
        assert_eq!((lost.rows, lost.bits), (SHOTS, 1));
        near(ones(&lost, 0), SHOTS, 0.3);
        assert!((0..SHOTS).all(|s| rec.get(s, 0) != lost.get(s, 0)), "x = {x}");
        let (raw, lost) = sample_lost(&p, 64, 61, Want::default(), Only::All).unwrap();
        assert_eq!((raw.records.rows, lost.rows), (0, 64));
        let any = leaky(1, in_basis(x, &[leak(LEAK_ANY, 0, NONE, 0)]), [0.0, 0.5, 0.0], &[0.3]);
        assert_eq!(sample_lost(&any, 64, 62, RECORDS, Only::All).unwrap().1.rows, 0);
        let (_, lost) = sample_lost(&p, 64, 63, RECORDS, Only::LeakCandidates).unwrap();
        assert_eq!(ones(&lost, 0), 64);
    }
}

#[test]
fn a_lost_qubit_stays_lost_until_a_reset_refills_it() {
    let r = op(K_MEAS, R, 0, 0, 0);
    let mr = op(K_MEAS, MR, 0, 0, 0);
    for x in [false, true] {
        let ops = |refill: f64| leaky(1, in_basis(x, &[leak(LEAK_LOSS, 0, NONE, 0), m(0), mr, m(0), r]), [0.0, 0.5, refill], &[1.0]);
        let (rec, lost) = lossy_shots(&ops(0.0), 64, 64);
        for j in 0..4 {
            assert_eq!((ones(&lost, j), ones(&rec, j)), (64, 0), "record {j}, x = {x}");
        }
        let (rec, lost) = lossy_shots(&ops(1.0), SHOTS, 65);
        assert_eq!([0, 1, 2, 3].map(|j| ones(&lost, j)), [SHOTS, SHOTS, 0, 0]);
        near(ones(&rec, 3), SHOTS, if x { 0.5 } else { 0.0 });
        let (_, lost) = lossy_shots(&ops(0.4), SHOTS, 66);
        near(ones(&lost, 2), SHOTS, 0.6);
        near(ones(&lost, 3), SHOTS, 0.36);
    }
}

#[test]
fn a_lost_qubit_gives_its_gate_partner_nothing() {
    for (pair, wrap) in [(g2(OP_CX, 1, 0), false), (g2(OP_CZ, 1, 0), true)] {
        for lose in [false, true] {
            let mut ops = vec![g(OP_X, 1)];
            if wrap {
                ops.push(g(OP_H, 0));
            }
            ops.extend([leak(LEAK_LOSS, 1, NONE, 0), pair]);
            if wrap {
                ops.push(g(OP_H, 0));
            }
            ops.extend([m(0), m(1)]);
            let (rec, lost) = lossy_shots(&leaky(2, ops, [0.0, 0.5, 0.0], &[lose as u32 as f64]), 64, 67);
            assert_eq!((ones(&rec, 0), ones(&lost, 1), ones(&lost, 0)), if lose { (0, 64, 0) } else { (64, 0, 0) });
        }
    }
    let ops = vec![g(OP_H, 0), g2(OP_CX, 0, 1), leak(LEAK_LOSS, 1, NONE, 0), m(0), m(1)];
    let (rec, lost) = lossy_shots(&leaky(2, ops, [0.0, 0.5, 0.0], &[1.0]), SHOTS, 68);
    near(ones(&rec, 0), SHOTS, 0.5);
    assert_eq!((ones(&lost, 1), ones(&rec, 1)), (SHOTS, 0));
}

#[test]
fn a_reset_branch_loads_no_trap() {
    for (how, flagged) in [(LEAK_LOSS, 64), (LEAK_ANY, 0)] {
        let mut p = leaky(1, vec![leak(how, 0, NONE, 0), site(0, 0), m(0)], [0.0, 0.0, 1.0], &[1.0]);
        table(&mut p, &[(1.0, OP_RESET)]);
        let (raw, lost) = sample_lost(&p, 64, 69, TRUTH, Only::All).unwrap();
        assert_eq!((ones(&lost, 0), lost.rows), (flagged, if how == LEAK_LOSS { 64 } else { 0 }));
        let back = if how == LEAK_LOSS { u64::MAX } else { 1 };
        assert!(raw.truth.unwrap().leaks.iter().all(|r| r[1..] == [0, 0, back]));
    }
}

#[test]
fn a_lossy_program_has_no_replay_and_reads_no_letter() {
    let p = leaky(1, vec![g(OP_X, 0), leak(LEAK_LOSS, 0, NONE, 0)], [0.0, 0.5, 0.0], &[0.25]);
    let (mean, err) = estimate(&p, &[0], &[1], SHOTS, 70).unwrap();
    assert!((mean + 0.75).abs() < 5.0 * err.max(1e-3), "{mean} +- {err}");
    assert!(matches!(replay(&p, &[0, 0], &[], 71, RECORDS, None), Err(Error::Unsupported(_))));
}

#[test]
fn sim_keeps_a_lost_qubit_and_says_so() {
    let all: Vec<u32> = (0..400).collect();
    let rules = [0.0, 0.5, 1.0];
    let mut sim = SimState::new(2, 400, 72).unwrap();
    let lose = leaky(2, vec![leak(LEAK_LOSS, 1, NONE, 0)], rules, &[1.0]);
    let (rec, lost) = sim.run_lost(&lose, &all[..200]).unwrap();
    assert_eq!((rec.rows, lost.rows, lost.data.len()), (200, 200, 0));
    for read in [leaky(2, vec![m(0), m(1)], rules, &[]), program(2, vec![m(0), m(1)])] {
        let (rec, lost) = sim.run_lost(&read, &all).unwrap();
        assert!((0..400).all(|s| lost.get(s, 1) == (s < 200) && !lost.get(s, 0) && !rec.get(s, 1)));
    }
    let reset = vec![op(K_MEAS, R, 1, 0, 0), m(1)];
    assert_eq!(ones(&sim.run_lost(&program(2, reset.clone()), &all).unwrap().1, 0), 200);
    assert_eq!(ones(&sim.run_lost(&leaky(2, reset, rules, &[]), &all).unwrap().1, 0), 0);
    let mut a = SimState::new(2, 8, 73).unwrap();
    let mut b = SimState::new(2, 8, 73).unwrap();
    let piece = leaky(2, vec![g(OP_H, 0), leak(LEAK_LOSS, 1, NONE, 0), m(0), m(1)], rules, &[0.5]);
    assert_eq!(a.run(&piece, &all[..8]).unwrap(), b.run_lost(&piece, &all[..8]).unwrap().0);
}

#[test]
fn loss_by_state_is_exact_with_its_tilt_and_reads_err_both_ways() {
    use qliff_core::program::{LEAK_FLAG, LEAK_LOSS_ONE, LEAK_LOSS_ONE_EXACT, LEAK_MISS};
    let (r, n) = (0.3, 4 * SHOTS);
    let rules = [0.0, 0.5, 0.0];
    // kept and read + with (1 - r/2 + sqrt(1 - r)) / 2 (signed weights), 1 - 3r/4 by the jump alone
    for (how, want) in [(LEAK_LOSS_ONE_EXACT, (1.0 - r / 2.0 + (1.0f64 - r).sqrt()) / 2.0), (LEAK_LOSS_ONE, 1.0 - 0.75 * r)] {
        let p = leaky(1, vec![g(OP_H, 0), leak(how, 0, NONE, 0), g(OP_H, 0), m(0)], rules, &[r]);
        let (raw, lost) = sample_lost(&p, n, 74, RECORDS, Only::All).unwrap();
        assert_eq!(raw.weights.is_empty(), how == LEAK_LOSS_ONE);
        let x: Vec<f64> =
            (0..n).map(|s| if lost.get(s, 0) || raw.records.get(s, 0) { 0.0 } else { raw.weights.get(s).copied().unwrap_or(1.0) }).collect();
        let mean = x.iter().sum::<f64>() / n as f64;
        let se = (x.iter().map(|v| (v - mean) * (v - mean)).sum::<f64>() / n as f64 / n as f64).sqrt();
        assert!((mean - want).abs() < 5.0 * se, "how {how}: {mean} +- {se}, want {want}");
    }
    for (x, p1) in [(true, r), (false, 0.0)] {
        let ops = if x { vec![g(OP_X, 0), leak(LEAK_LOSS_ONE_EXACT, 0, NONE, 0), m(0)] } else { vec![leak(LEAK_LOSS_ONE_EXACT, 0, NONE, 0), m(0)] };
        let (raw, lost) = sample_lost(&leaky(1, ops, rules, &[r]), SHOTS, 75, RECORDS, Only::All).unwrap();
        near(ones(&lost, 0), SHOTS, p1);
        assert!(raw.weights.is_empty());
    }
    let p = leaky(1, vec![g(OP_X, 0), leak(LEAK_FLAG, 0, NONE, 0), m(0), m(0)], rules, &[0.25]);
    let (rec, lost) = lossy_shots(&p, SHOTS, 76);
    near(ones(&lost, 0), SHOTS, 0.25);
    assert_eq!((ones(&lost, 1), ones(&rec, 1)), (0, SHOTS));
    assert!((0..SHOTS).all(|s| rec.get(s, 0) != lost.get(s, 0)));
    let ops = vec![leak(LEAK_LOSS, 0, NONE, 0), leak(LEAK_MISS, 0, NONE, 1), m(0), leak(LEAK_MISS, 0, NONE, 2), m(0)];
    let p = leaky(1, ops, [0.0, 1.0, 0.0], &[1.0, 0.4, 0.4]);
    let (rec, lost) = lossy_shots(&p, SHOTS, 77);
    for j in 0..2 {
        near(ones(&lost, j), SHOTS, 0.6);
        assert!((0..SHOTS).all(|s| rec.get(s, j) != lost.get(s, j)));
    }
    near((0..SHOTS).filter(|&s| lost.get(s, 0) && lost.get(s, 1)).count(), SHOTS, 0.36);
}

#[test]
fn a_falsely_flagged_read_is_still_an_outcome_to_a_crosstalk_row_and_a_peek() {
    use qliff_core::program::LEAK_FLAG;
    let ops = vec![g(OP_X, 0), leak(LEAK_FLAG, 0, NONE, 0), m(0), m(1), op(K_PEEK, 0, 0, 0, 0), site(2, 0), m(2)];
    let mut p = leaky(3, ops, [0.0, 0.5, 0.0], &[1.0]);
    (p.xtalk, p.xtalk_p) = (vec![[1, 0]], vec![[0.0, 1.0]]);
    table(&mut p, &[(1.0, OP_X)]);
    chain(&mut p, &[0.0, 1.0], &[1.0, 0.0]);
    p.site_mod = vec![couple(&mut p, 0, 1.0, [NONE, 0])];
    let (rec, lost) = lossy_shots(&p, 256, 78);
    assert_eq!((ones(&lost, 0), ones(&rec, 0)), (256, 0));
    assert_eq!((ones(&rec, 1), ones(&rec, 2)), (256, 256));
}
