//! The per-shot interpreter: a `Program` cut into a `Plan`, and the `Shot` that runs it.
//! The leakage rules follow the table in `qliff/noise/leakage.py`.
use qliff_core::error::invalid;
use qliff_core::program::{code, kind, leak_class, K_GATE, K_LEAK, K_MARK, K_MEAS, K_NOISE, K_PEEK, K_STEP, NONE};
use qliff_core::program::{LEAK_FLAG, LEAK_MISS, LEAK_LOSS, LEAK_LOSS_ONE, LEAK_LOSS_ONE_EXACT, LEAK_ON_ONE, LEAK_PAIR_A, LEAK_PAIR_B, LEAK_UNSEEN, M, MR, R};
use qliff_core::rng::Rng;
use qliff_core::tableau::{Inv, OP_CX, OP_CZ, OP_H, OP_RESET, OP_S, OP_S_DAG, OP_SWAP, OP_X, OP_Y, OP_Z};
use qliff_core::{BitMat, Program, Result};

pub mod crn;
#[cfg(feature = "gpu")]
pub(crate) mod gpu;
#[cfg(feature = "gpu")]
pub(crate) mod kernel;

/// [seep, read1, reset_clear] when the program says nothing of leakage: `Leakage`'s defaults.
const RULES: [f64; 3] = [0.0, 0.5, 1.0];
const GONE: [f64; 3] = [0.0, 0.5, 0.0];

#[derive(Clone, Copy)]
struct Gate {
    op: u8,
    a: u32,
    b: u32,
    at: u32,
}

enum Ev {
    /// `gates[lo..hi]`, none conditioned: one kernel sweep.
    Run(u32, u32),
    /// Gate `g`, applied iff record `rec` is 1.
    Cond(u32, u32),
    Meas { code: u32, q: u32, at: u32 },
    Site { s: u32, a: u32, b: u32, table: u32, at: u32 },
    Step { first: u32, count: u32, mat: u32, k: u32 },
    Leak(Leak),
    Mark,
    Peek { chain: u32, bit: u32, q: u32 },
}

/// `target`: the op it waits for, `xq`: a CX target, whose excited state is |->, or `NONE`.
#[derive(Clone, Copy)]
struct Leak {
    how: u32,
    class: u8,
    a: u32,
    b: u32,
    row: u32,
    at: u32,
    target: u32,
    xq: u32,
    ev: u32,
    gate: u32,
}

struct Tab {
    /// sum of |weight| over all branches; exactly 1 for a positive table
    gamma: f64,
    id: f64,
    sum: f64,
    abs: f64,
    signed: bool,
    id_neg: bool,
}

#[derive(Default)]
struct Jump {
    /// log P(no fault at sites 0..k): `[sites + 1]`, never rising
    ls: Vec<f64>,
    /// `[a, b, table, its row of program.ops]`
    site: Vec<[u32; 4]>,
    ord: Vec<u32>,
    /// fires on reaching event `ev`, after the gates below `gate` (`evs.len()`: after the last event)
    ev: Vec<u32>,
    gate: Vec<u32>,
    of: Vec<u32>,
    site_ev: Vec<u32>,
    /// a shot's weight before any of these fires: the product of +-gamma of their signed identities
    weight: f64,
}

/// A program cut into stretches of plain gates and the events that need a shot's own decision.
// shots part within the first 8% of a circuit under damping, so every shot runs every gate
pub struct Plan {
    evs: Vec<Ev>,
    gates: Vec<Gate>,
    tabs: Vec<Tab>,
    /// 1 + the readout row of each record, or 0
    rec_ro: Vec<u32>,
    /// the readout crosstalk rows each record completes (CSR over records)
    xt_ptr: Vec<u32>,
    xt: Vec<u32>,
    pub site_table: Vec<u32>,
    jump: Jump,
    /// leak sites with their own rates, in op order: no events, a shot jumps from one candidate to the next
    leaks: Vec<Leak>,
    /// log P(no candidate at leak sites 0..=j); empty when a chain moves a leak rate
    ls: Vec<f64>,
    pub signed: bool,
    /// per modset coupling: its chain, and from `fac_ptr` its factor 1 + gain (level - 1) in each state
    fac_chain: Vec<u32>,
    fac_ptr: Vec<u32>,
    fac: Vec<f64>,
}

// -> (the op a way into leakage waits for, the CX target or NONE)
fn target(p: &Program, i: usize) -> (u32, u32) {
    let o = &p.ops[i];
    let pair = code(o) <= LEAK_PAIR_A;
    let hits = |q: u32| q == o[1] || (pair && q == o[2]);
    for (j, n) in p.ops.iter().enumerate().skip(i + 1) {
        match kind(n) {
            K_GATE if hits(n[1]) || (n[2] != NONE && hits(n[2])) => {
                if !(pair && n[2] != NONE && hits(n[1]) && hits(n[2])) {
                    return (NONE, NONE);
                }
                return (j as u32, if code(n) == OP_CX as u32 { n[2] } else { NONE });
            }
            K_MEAS if hits(n[1]) => return (if !pair && code(n) != R { j as u32 } else { NONE }, NONE),
            _ => {}
        }
    }
    (NONE, NONE)
}

/// Loss by state, exact (`LEAK_LOSS_ONE_EXACT`): the channel at rate r is (1 - r - z) rho + z Z rho Z
/// + r J(rho), J the jump (a Z readout: lost on 1, left in |0> on 0), z = (1 - r - sqrt(1 - r)) / 2,
/// so its coherence is sqrt(1 - r) where J alone leaves 1 - r. Given a candidate (probability r):
/// J with weight 1, the identity with t and a Z with -t, t = -z / r = sqrt(1 - r) / (2 (1 + sqrt(1 - r))).
fn tilt(r: f64) -> f64 {
    if r > 0.0 && r < 1.0 {
        let s = (1.0 - r).sqrt();
        s / (2.0 * (1.0 + s))
    } else {
        0.0
    }
}

impl Plan {
    pub fn new(p: &Program) -> Result<Plan> {
        p.check()?;
        if (0..p.n_chains()).any(|k| !(1..=256).contains(&p.states(k).len())) {
            return invalid("a hidden chain", "have 1 to 256 states", p.n_chains());
        }
        let tabs: Vec<Tab> = (0..p.n_tables())
            .map(|t| {
                let w = &p.branch_w[p.branches(t)];
                let idw = p.identity_weight(t);
                let signed = idw < -1e-12 || w.iter().any(|&x| x < 0.0);
                Tab {
                    gamma: if signed { p.gamma(t) } else { 1.0 },
                    id: if signed { idw.abs() } else { idw.max(0.0) },
                    sum: w.iter().sum(),
                    abs: w.iter().map(|x| x.abs()).sum(),
                    signed,
                    id_neg: signed && idw < 0.0,
                }
            })
            .collect();
        let modulated = |o: &[u32; 4]| p.leak_mod.get(o[3] as usize).is_some_and(|&m| m != 0);
        let dynamic = p.ops.iter().any(|o| kind(o) == K_LEAK && modulated(o));
        // a table no site and no kick uses (a twirl the DEM reads) never touches a weight
        let sites = p.ops.iter().filter(|o| kind(o) == K_NOISE).map(|o| o[3]);
        let kicks = p.leak_kick.iter().flatten().chain(p.leak_kick_pair.iter().flat_map(|r| &r[2..])).copied();
        let signed = sites.chain(kicks).any(|t| t != NONE && tabs[t as usize].signed)
            || p.ops.iter().any(|o| kind(o) == K_LEAK && code(o) == LEAK_LOSS_ONE_EXACT && p.leak_rate[o[3] as usize] > 0.0);
        let jump = Jump { ls: vec![0.0], weight: 1.0, ..Jump::default() };
        let (mut xt_ptr, mut xt) = (Vec::new(), Vec::new());
        if !p.xtalk.is_empty() {
            let at = |k: usize| p.xtalk[k][0].max(p.xtalk[k][1]) as usize;
            xt = (0..p.xtalk.len() as u32).collect();
            xt.sort_by_key(|&k| at(k as usize));
            xt_ptr = vec![0u32; p.n_records() + 1];
            for &k in &xt {
                xt_ptr[at(k as usize) + 1] += 1;
            }
            for r in 0..p.n_records() {
                xt_ptr[r + 1] += xt_ptr[r];
            }
        }
        let (mut fac_chain, mut fac_ptr, mut fac) = (Vec::with_capacity(p.mod_chain.len()), vec![0u32], Vec::new());
        for (c, &k) in p.mod_chain.iter().enumerate() {
            let k = k as usize;
            fac_chain.push(p.shown(k) as u32);
            fac.extend(p.spec_level[p.states(k)].iter().map(|&l| 1.0 + p.mod_gain[c] * (l - 1.0)));
            fac_ptr.push(fac.len() as u32);
        }
        let mut plan = Plan { evs: Vec::new(), gates: Vec::new(), tabs, rec_ro: Vec::new(), xt_ptr, xt, site_table: Vec::new(), jump, leaks: Vec::new(), ls: Vec::new(), signed, fac_chain, fac_ptr, fac };
        let mut survive = 0.0;
        for (i, o) in p.ops.iter().enumerate() {
            let at = i as u32;
            match kind(o) {
                K_GATE => {
                    let op = code(o) as u8;
                    if op >= OP_CX && o[2] == NONE {
                        return invalid(&format!("op {i}"), "give a two-qubit gate its second qubit", o);
                    }
                    let g = plan.gates.len() as u32;
                    plan.gates.push(Gate { op, a: o[1], b: o[2], at });
                    if o[3] != 0 {
                        plan.evs.push(Ev::Cond(g, o[3] - 1));
                    } else if let Some(Ev::Run(_, hi)) = plan.evs.last_mut() {
                        *hi += 1;
                    } else {
                        plan.evs.push(Ev::Run(g, g + 1));
                    }
                }
                K_MEAS => {
                    if code(o) != R {
                        plan.rec_ro.push(o[2]);
                    }
                    plan.evs.push(Ev::Meas { code: code(o), q: o[1], at });
                }
                K_NOISE => {
                    // check() refuses a negative branch here; a negative identity is signed too
                    if p.site_modset(plan.site_table.len()).is_some_and(|m| !p.switch(m)) && plan.tabs[o[3] as usize].signed {
                        return invalid(&format!("op {i}"), "have weights >= 0, the identity's too, to be coupled to a hidden chain", o);
                    }
                    let s = plan.site_table.len() as u32;
                    plan.site_table.push(o[3]);
                    let tb = &plan.tabs[o[3] as usize];
                    // P(a fault), of the table's own weights (1 - id would lose the small ones)
                    let fire = if tb.id > 0.0 { tb.abs / tb.gamma } else { 1.0 };
                    let j = &mut plan.jump;
                    let own = p.site_modset(s as usize).is_none() && fire < 1.0;
                    if !own {
                        j.of.push(NONE);
                        plan.evs.push(Ev::Site { s, a: o[1], b: o[2], table: o[3], at });
                        continue;
                    }
                    j.of.push(j.site.len() as u32);
                    j.ls.push(j.ls[j.site.len()] + (-fire).ln_1p());
                    j.site.push([o[1], o[2], o[3], at]);
                    j.ord.push(s);
                    let open = matches!(plan.evs.last(), Some(Ev::Run(..)));
                    j.ev.push((plan.evs.len() - open as usize) as u32);
                    j.gate.push(plan.gates.len() as u32);
                    if tb.signed {
                        j.weight *= if tb.id_neg { -tb.gamma } else { tb.gamma };
                    }
                }
                K_STEP => {
                    // check() made the matrix K x K for these chains
                    let size = p.mat_ptr[o[3] as usize + 1] - p.mat_ptr[o[3] as usize];
                    plan.evs.push(Ev::Step { first: o[1], count: o[2], mat: o[3], k: (size as f64).sqrt().round() as u32 });
                }
                K_LEAK => {
                    if !dynamic {
                        // a rate of 1 is kept a hair under it, so the sum stays finite
                        let r = p.leak_rate[o[3] as usize];
                        survive += (-if r > 0.0 { r.min(1.0 - f64::EPSILON / 2.0) } else { 0.0 }).ln_1p();
                        plan.ls.push(survive);
                    }
                    let (target, xq) = if code(o) <= LEAK_ON_ONE || code(o) >= LEAK_FLAG { target(p, i) } else { (NONE, NONE) };
                    let open = matches!(plan.evs.last(), Some(Ev::Run(..)));
                    let (ev, gate) = ((plan.evs.len() - open as usize) as u32, plan.gates.len() as u32);
                    let leak = Leak { how: code(o), class: leak_class(o) as u8, a: o[1], b: o[2], row: o[3], at, target, xq, ev, gate };
                    if dynamic {
                        plan.evs.push(Ev::Leak(leak));
                    } else {
                        plan.leaks.push(leak);
                    }
                }
                K_MARK => plan.evs.push(Ev::Mark),
                K_PEEK => plan.evs.push(Ev::Peek { chain: o[1], bit: code(o), q: o[2] }),
                _ => {}
            }
        }
        if !p.site_key.is_empty() {
            let mut at = vec![u32::MAX; p.n_sites()];
            for (i, ev) in plan.evs.iter().enumerate() {
                if let Ev::Site { s, .. } = *ev {
                    at[s as usize] = i as u32;
                }
            }
            plan.jump.site_ev = at;
            // a key that is no event of its own (a jumped site) would read no uniform here
            if p.site_key.iter().enumerate().any(|(s, &k)| k as usize != s && plan.jump.site_ev[k as usize] == u32::MAX) {
                return invalid("site_key", "name a site a chain moves (a twin's key is behind a switch too)", p.site_key.len());
            }
        }
        Ok(plan)
    }

    /// Whether shots can be drawn given a leak candidate: not when a chain moves a leak rate.
    pub fn splits(&self, p: &Program) -> bool {
        !(self.ls.is_empty() && p.has_leak())
    }

    pub fn candidate_probability(&self) -> f64 {
        self.ls.last().map_or(0.0, |&l| -l.exp_m1())
    }
}

#[inline]
fn bit(v: &[u8], q: usize) -> bool {
    (v[q >> 3] >> (q & 7)) & 1 == 1
}

#[inline]
fn flip(v: &mut [u8], q: usize, on: bool) {
    v[q >> 3] ^= (on as u8) << (q & 7);
}

/// What really happened, for the shots of one chunk.
pub struct Log {
    n_marks: usize,
    shot: usize,
    mark: usize,
    lossy: bool,
    dirty: bool,
    // the frame now: the shot's fired Paulis pushed through the gates so far
    x: Vec<u8>,
    z: Vec<u8>,
    pub fx: BitMat,
    pub fz: BitMat,
    pub fault_ptr: Vec<u64>,
    pub faults: Vec<[u32; 2]>,
    pub leaks: Vec<[u64; 4]>,
    pub states: Vec<u8>,
    pub lost: Vec<u32>,
    /// `[shot of the chunk, record]` of every record flip that fired
    pub flips: Vec<[u32; 2]>,
}

impl Log {
    pub fn new(shots: usize, p: &Program) -> Log {
        let (n, marks) = (p.n_qubits as usize, p.n_marks());
        Log {
            n_marks: marks,
            shot: 0,
            mark: 0,
            lossy: false,
            dirty: false,
            x: vec![0; n.div_ceil(8)],
            z: vec![0; n.div_ceil(8)],
            fx: BitMat::zeros(shots * marks, n),
            fz: BitMat::zeros(shots * marks, n),
            fault_ptr: Vec::with_capacity(shots),
            faults: Vec::new(),
            leaks: Vec::new(),
            states: Vec::with_capacity(shots * marks * p.n_chains()),
            lost: Vec::new(),
            flips: Vec::new(),
        }
    }

    pub fn begin(&mut self, shot: usize) {
        (self.shot, self.mark, self.lossy, self.dirty) = (shot, 0, false, false);
        self.x.fill(0);
        self.z.fill(0);
    }

    pub fn end(&mut self) {
        // the shot's record flips in record order (a crosstalk flip is drawn after its record)
        let first = self.flips.iter().rposition(|f| f[0] != self.shot as u32).map_or(0, |i| i + 1);
        self.flips[first..].sort_unstable();
        self.fault_ptr.push(self.faults.len() as u64);
        if self.lossy {
            self.lost.push(self.shot as u32);
        }
    }

    fn gate(&mut self, op: u8, a: usize, b: usize) {
        let (x, z) = (&mut self.x, &mut self.z);
        match op {
            OP_H => {
                let d = bit(x, a) != bit(z, a);
                flip(x, a, d);
                flip(z, a, d);
            }
            OP_S | OP_S_DAG => {
                let d = bit(x, a);
                flip(z, a, d);
            }
            OP_CX => {
                let (xa, zb) = (bit(x, a), bit(z, b));
                flip(x, b, xa);
                flip(z, a, zb);
            }
            OP_CZ => {
                let (xa, xb) = (bit(x, a), bit(x, b));
                flip(z, a, xb);
                flip(z, b, xa);
            }
            OP_SWAP => {
                for v in [x, z] {
                    let d = bit(v, a) != bit(v, b);
                    flip(v, a, d);
                    flip(v, b, d);
                }
            }
            _ => {}
        }
    }

    fn fault(&mut self, op: u8, a: usize, b: usize) {
        match op {
            OP_X | OP_Y | OP_Z => {
                flip(&mut self.x, a, op != OP_Z);
                flip(&mut self.z, a, op != OP_X);
            }
            _ => self.gate(op, a, b),
        }
    }

    fn clear(&mut self, q: usize) {
        let (x, z) = (bit(&self.x, q), bit(&self.z, q));
        flip(&mut self.x, q, x);
        flip(&mut self.z, q, z);
    }

    fn mark(&mut self, chains: &[u8]) {
        let r = self.shot * self.n_marks + self.mark;
        self.fx.row_mut(r).copy_from_slice(&self.x);
        self.fz.row_mut(r).copy_from_slice(&self.z);
        self.states.extend_from_slice(chains);
        self.mark += 1;
    }
}

#[derive(Clone, Copy, Default)]
pub struct Mode<'a> {
    /// Given at least one leak candidate: the first from the truncated law, the rest independent.
    pub candidates: bool,
    /// Replay: exactly these `[site, branch]` rows fire (ascending sites), the identity elsewhere.
    pub faults: Option<&'a [[u32; 2]]>,
    /// The shot clock: (chain ids, this shot's state of each).
    pub given: Option<(&'a [u32], &'a [u8])>,
    /// Coupled sampling: `faults` holds only the jumped sites' faults, and these are the candidate leak sites.
    pub coupled: Option<&'a [u32]>,
}

pub struct Shot {
    t: Inv,
    rng: Rng,
    /// the outcomes measured since the last `sync`, before their readout flips
    raw: Vec<bool>,
    seen: Vec<bool>,
    leaked: Vec<bool>,
    n_leaked: usize,
    /// 1: lost (`LEAK_LOSS`), 2: unseen (`LEAK_UNSEEN`), 0: leaked, not lost
    gone: Vec<u8>,
    class: Vec<u8>,
    pub lost: Vec<u32>,
    pub chains: Vec<u8>,
    last: Vec<bool>,
    /// `[op, the K_LEAK op that armed it]`
    armed: Vec<[u32; 2]>,
    next: u32,
    next_ev: u32,
    hit: u32,
    hit_ev: u32,
    /// the records of the piece just run, after readout flips
    pub rec: Vec<u8>,
    /// product of sign * gamma over the signed branches drawn
    pub weight: f64,
    px: Vec<u8>,
    pz: Vec<u8>,
    pub log: Option<Log>,
    /// common random numbers: each event's draws come from a stream of this key and the event
    crn: Option<u64>,
    /// per modset: M and the `ver` it was read at, so M is read once between two moves of the chains
    kept: Vec<(u64, f64)>,
    ver: u64,
}

impl Shot {
    pub fn new(n: usize, coin: u64, noise: u64) -> Shot {
        Shot {
            t: Inv::new(n, coin),
            rng: Rng::new(noise),
            raw: Vec::new(),
            seen: Vec::new(),
            leaked: vec![false; n],
            n_leaked: 0,
            gone: vec![0; n],
            class: vec![0; n],
            lost: Vec::new(),
            chains: Vec::new(),
            last: vec![false; n],
            armed: Vec::new(),
            next: NONE,
            next_ev: NONE,
            hit: NONE,
            hit_ev: NONE,
            rec: Vec::new(),
            weight: 1.0,
            px: vec![0; n],
            pz: vec![0; n],
            log: None,
            crn: None,
            kept: Vec::new(),
            ver: 1,
        }
    }

    /// The next shot on the streams of shot `shot`: the same bits however shots are cut into tasks.
    pub fn seed(&mut self, seed: u64, shot: usize) {
        let (coin, noise) = qliff_core::rng::unit_seeds(seed, shot);
        self.t.seed(coin);
        self.rng = Rng::new(noise);
    }

    pub fn reset(&mut self) {
        self.t.reset_to_zero();
        self.leaked.fill(false);
        self.n_leaked = 0;
        self.gone.fill(0);
        self.chains.clear();
        self.moved();
        self.last.fill(false);
    }

    #[inline]
    fn row(&self, p: &Program, q: usize) -> usize {
        self.class[q] as usize * p.n_qubits as usize + q
    }

    #[inline]
    fn rules(&self, p: &Program, q: usize) -> [f64; 3] {
        *p.leak_q.get(self.row(p, q)).unwrap_or(if self.gone[q] != 0 { &GONE } else { &RULES })
    }

    fn stay(&mut self, p: &Program, class: u8) -> u8 {
        if p.leak_pick.is_empty() {
            return class;
        }
        let k = p.n_leak_classes();
        let c = class as usize;
        self.pick(&p.leak_pick[c * k..(c + 1) * k]) as u8
    }

    // the last one on round-off
    fn pick(&mut self, dist: &[f64]) -> usize {
        let u = self.rng.next_f64();
        let mut acc = 0.0;
        for (j, &x) in dist.iter().enumerate() {
            acc += x;
            if u < acc {
                return j;
            }
        }
        dist.len().saturating_sub(1)
    }

    fn chance(&self, plan: &Plan, p: &Program, i: usize, dir: usize) -> f64 {
        let own = p.rec_row(i)[dir];
        p.rec_modset_dir(i, dir).map_or(own, |m| (own * self.mult(plan, p, m)).min(1.0))
    }

    // M of modset `m` now: prod (1 + gain (level[state] - 1)) over its couplings
    fn mult(&self, plan: &Plan, p: &Program, m: usize) -> f64 {
        p.modset(m).map(|c| plan.fac[plan.fac_ptr[c] as usize + self.chains[plan.fac_chain[c] as usize] as usize]).product()
    }

    #[inline]
    fn mult_kept(&mut self, plan: &Plan, p: &Program, m: usize) -> f64 {
        match self.kept.get(m) {
            Some(&(v, x)) if v == self.ver => x,
            _ => {
                let x = self.mult(plan, p, m);
                if self.kept.len() <= m {
                    self.kept.resize(p.mod_ptr.len().max(m + 1), (0, 0.0));
                }
                self.kept[m] = (self.ver, x);
                x
            }
        }
    }

    #[inline]
    fn moved(&mut self) {
        self.ver += 1;
    }

    fn pushed(&mut self, p: &Program, way: u32) {
        let m = p.leak_mod.get(p.ops[way as usize][3] as usize).map_or(0, |&m| m as usize);
        if let Some(&[chain, state]) = m.checked_sub(1).and_then(|m| p.mod_fire.get(m)) {
            if chain != NONE {
                self.chains[chain as usize] = state as u8;
                self.moved();
            }
        }
    }

    // None is the identity, first; a signed table multiplies the weight by sign * gamma
    fn draw(&mut self, plan: &Plan, p: &Program, t: usize, m: f64) -> Option<usize> {
        let tb = &plan.tabs[t];
        let thr = self.rng.next_f64() * tb.gamma;
        // a positive table saturates at a fault for sure (M capped at 1 / sum); a signed one is never coupled
        let m = if !tb.signed && m * tb.sum > 1.0 { 1.0 / tb.sum } else { m };
        let mut acc = if m == 1.0 { tb.id } else { 1.0 - m * tb.sum };
        if thr < acc {
            if tb.signed {
                self.weight *= if tb.id_neg { -tb.gamma } else { tb.gamma };
            }
            return None;
        }
        let r = p.branches(t);
        for b in r.clone() {
            let w = p.branch_w[b];
            acc += w.abs() * m;
            if thr < acc || b + 1 == r.end {
                if tb.signed {
                    self.weight *= if w < 0.0 { -tb.gamma } else { tb.gamma };
                }
                return Some(b);
            }
        }
        None
    }

    // a leaked qubit takes no gate; a reset is the R rule
    fn apply(&mut self, p: &Program, bi: usize, q0: u32, q1: u32, at: u32) {
        for o in p.branch(bi) {
            let (a, c) = if o[1] == 0 { (q0, q1) } else { (q1, q0) };
            let op = o[0] as u8;
            let pair = (OP_CX..OP_RESET).contains(&op);
            if a == NONE || (pair && c == NONE) {
                continue;
            }
            let (a, c) = (a as usize, c as usize);
            if op == OP_RESET {
                if !self.leaked[a] {
                    self.t.reset(a);
                } else if self.gone[a] == 0 && self.clears(self.rules(p, a)[2]) {
                    // a lost atom stays lost: a reset branch is damping, not a fresh atom
                    self.unleak(a, false, at);
                }
                if let Some(l) = &mut self.log {
                    l.clear(a);
                }
            } else if !(self.leaked[a] || (pair && self.leaked[c])) {
                self.t.gate(op, a, c);
                if let Some(l) = &mut self.log {
                    l.fault(op, a, c);
                }
            }
        }
    }

    // out of the computational states: reset in the tableau, where it waits in |0>
    fn leak(&mut self, q: usize, at: u32) {
        self.leaked[q] = true;
        self.n_leaked += 1;
        self.t.reset(q);
        if let Some(l) = &mut self.log {
            l.leaks.push([l.shot as u64, q as u64, at as u64, u64::MAX]);
            l.lossy = true;
        }
    }

    // back in: in |1> when it seeped (|2> -> |1>), in |0> when a reset returned it
    fn unleak(&mut self, q: usize, excited: bool, at: u32) {
        self.leaked[q] = false;
        self.gone[q] = 0;
        self.n_leaked -= 1;
        if excited {
            self.t.gate(OP_X, q, 0);
        }
        if let Some(l) = &mut self.log {
            let shot = l.shot as u64;
            if let Some(row) = l.leaks.iter_mut().rev().find(|r| r[0] == shot && r[1] == q as u64 && r[3] == u64::MAX) {
                row[3] = at as u64;
            }
        }
    }

    fn clears(&mut self, reset_clear: f64) -> bool {
        reset_clear >= 1.0 || (reset_clear > 0.0 && self.rng.next_f64() < reset_clear)
    }

    // <P>, or P forced to -1, for P = Z (X where the flag says) on the listed qubits
    fn pauli(&mut self, terms: &[(usize, bool)], force: bool) -> i32 {
        let set = |px: &mut [u8], pz: &mut [u8], v: u8| {
            for &(q, x) in terms {
                if x {
                    px[q] = v;
                } else {
                    pz[q] = v;
                }
            }
        };
        set(&mut self.px, &mut self.pz, 1);
        let out = if force {
            self.t.measure_pauli(&self.px, &self.pz, Some(true));
            0
        } else {
            self.t.expectation(&self.px, &self.pz) as i32
        };
        set(&mut self.px, &mut self.pz, 0);
        out
    }

    /// <P> on the state now; a leaked qubit's letter reads 1 - 2 * read1, as its record would.
    pub fn expect(&mut self, p: &Program, px: &[u8], pz: &[u8]) -> f64 {
        if self.n_leaked == 0 {
            return self.t.expectation(px, pz) as f64;
        }
        let mut out = 1.0;
        for q in 0..px.len() {
            if (px[q] | pz[q]) != 0 && self.leaked[q] {
                out *= 1.0 - 2.0 * self.rules(p, q)[1];
            } else {
                (self.px[q], self.pz[q]) = (px[q], pz[q]);
            }
        }
        out *= self.t.expectation(&self.px, &self.pz) as f64;
        self.px.fill(0);
        self.pz.fill(0);
        out
    }

    fn candidate(&mut self, p: &Program, Leak { how, class, a, b, at, target, xq, .. }: Leak, rate: f64) {
        let (a, b) = (a as usize, b as usize);
        match how {
            LEAK_PAIR_B | LEAK_PAIR_A => {
                if self.leaked[a] || self.leaked[b] {
                    return;
                }
                // thinned: only now the |11> occupation, (1 - <Pa> - <Pb> + <Pa Pb>) / 4, P = Z (X on a
                // CX target)
                let (ta, tb) = ((a, a as u32 == xq), (b, b as u32 == xq));
                let p11 = (1 - self.pauli(&[ta], false) - self.pauli(&[tb], false) + self.pauli(&[ta, tb], false)) as f64 / 4.0;
                if self.rng.next_f64() >= p11 {
                    return;
                }
                // project onto |11>; one qubit leaks, the other falls to ground (X takes |1> to
                // |0>, Z takes |-> to |+>)
                self.pauli(&[ta], true);
                self.pauli(&[tb], true);
                let (out, falls) = if how == LEAK_PAIR_A { (a, tb) } else { (b, ta) };
                self.t.gate(if falls.1 { OP_Z } else { OP_X }, falls.0, 0);
                self.leak(out, at);
                self.class[out] = self.stay(p, class);
                self.pushed(p, at);
                if target != NONE {
                    self.armed.push([target, at]);
                }
            }
            LEAK_ON_ONE | LEAK_FLAG | LEAK_MISS => {
                // the first way in armed for a measurement keeps it; a false or missed flag is armed beside it
                let armed = |x: &[u32; 2]| x[0] == target && code(&p.ops[x[1] as usize]) == how;
                if how != LEAK_ON_ONE {
                    if target != NONE && !self.armed.iter().any(armed) {
                        self.armed.push([target, at]);
                    }
                } else if target != NONE && !self.leaked[a] && !self.armed.iter().any(armed) {
                    self.class[a] = self.stay(p, class);
                    self.armed.push([target, at]);
                }
            }
            LEAK_LOSS_ONE | LEAK_LOSS_ONE_EXACT => {
                if self.leaked[a] {
                    return;
                }
                // the exact tilt only where Z is not fixed: on a stabiliser Z rho Z = rho and its two branches cancel
                let z = self.pauli(&[(a, false)], false);
                if how == LEAK_LOSS_ONE_EXACT && z == 0 && self.tilted(rate, a) {
                    return;
                }
                let lost = self.rng.next_f64() < (1 - z) as f64 / 2.0;
                self.pz[a] = 1;
                self.t.measure_pauli(&self.px, &self.pz, Some(lost));
                self.pz[a] = 0;
                if lost {
                    self.leak(a, at);
                    self.class[a] = self.stay(p, class);
                    self.pushed(p, at);
                    self.gone[a] = 1;
                } else if let Some(l) = &mut self.log {
                    // left in |0> by a readout no site names: its frame is not the whole story
                    l.lossy = true;
                }
            }
            _ => {
                if !self.leaked[a] {
                    self.leak(a, at);
                    self.class[a] = self.stay(p, class);
                    self.pushed(p, at);
                    self.gone[a] = match how {
                        LEAK_LOSS => 1,
                        LEAK_UNSEEN => 2,
                        _ => 0,
                    };
                }
            }
        }
    }

    // the no-loss tilt of exact loss (`tilt`): the identity and a Z each with probability t / (1 + 2 t),
    // else the jump; all at gamma = 1 + 2 t, the Z with sign -1. -> whether a tilt branch was drawn
    fn tilted(&mut self, rate: f64, a: usize) -> bool {
        let t = tilt(rate);
        if t == 0.0 {
            return false;
        }
        let u = self.rng.next_f64() * (1.0 + 2.0 * t);
        self.weight *= 1.0 + 2.0 * t;
        if u < 1.0 {
            return false;
        }
        if u >= 1.0 + t {
            self.weight = -self.weight;
            self.t.gate(OP_Z, a, 0);
            if let Some(l) = &mut self.log {
                l.fault(OP_Z, a, 0);
                (l.lossy, l.dirty) = (true, true);
            }
        }
        true
    }

    // transport: `out`'s leak moves to `partner` if the partner is excited (|2, 1> -> |1, 2>, driven by the gate's
    // CZ core); excited is |-> on a CX target (`x` for the partner, `xo` for `out`)
    fn hops(&mut self, p: &Program, out: usize, partner: usize, (x, xo): (bool, bool), at: u32) -> bool {
        let term = [(partner, x)];
        let excited = (1 - self.pauli(&term, false)) as f64 / 2.0;
        if self.rng.next_f64() >= excited {
            return false;
        }
        self.pauli(&term, true);
        self.leak(partner, at);
        let c = self.class[out];
        (self.class[partner], self.gone[partner]) = (p.leak_hop_to.get(c as usize).map_or(c, |&to| to as u8), self.gone[out]);
        self.unleak(out, true, at);
        if xo {
            self.t.gate(OP_H, out, 0);
        }
        true
    }

    fn disarm(&mut self, at: u32) -> Option<u32> {
        let i = self.armed.iter().position(|x| x[0] == at)?;
        Some(self.armed.swap_remove(i)[1])
    }

    fn disarm_as(&mut self, p: &Program, at: u32, how: u32) -> Option<u32> {
        let i = self.armed.iter().position(|x| x[0] == at && code(&p.ops[x[1] as usize]) == how)?;
        Some(self.armed.swap_remove(i)[1])
    }

    fn gate(&mut self, plan: &Plan, p: &Program, g: Gate) {
        let (a, b) = (g.a as usize, g.b as usize);
        if g.op < OP_CX {
            if !self.leaked[a] {
                self.t.gate(g.op, a, 0);
                if let Some(l) = &mut self.log {
                    l.gate(g.op, a, 0);
                }
            }
            return;
        }
        let (la, lb) = (self.leaked[a], self.leaked[b]);
        // the gate whose own transition just leaked one of its qubits kicks nobody
        let fresh = self.disarm(g.at).is_some();
        if !(la || lb) {
            self.t.gate(g.op, a, b);
            if let Some(l) = &mut self.log {
                l.gate(g.op, a, b);
            }
        } else if la != lb && !fresh {
            // the partner of a leaked qubit takes its kick: about X for a CX target, about Z otherwise
            let (out, partner) = if la { (a, b) } else { (b, a) };
            let x = g.op == OP_CX && partner == b;
            let row = self.row(p, out);
            let hop = p.leak_hop.get(row).copied().unwrap_or(0.0);
            let xo = g.op == OP_CX && out == b;
            if hop > 0.0 && self.rng.next_f64() < hop && self.hops(p, out, partner, (x, xo), g.at) {
                // the leak moved: this gate was the exchange, it kicks nobody
            } else {
                let key = (row as u32, partner as u32);
                let t = match p.leak_kick_pair.binary_search_by(|r| (r[0], r[1]).cmp(&key)) {
                    Ok(i) => p.leak_kick_pair[i][3 - x as usize],
                    Err(_) => p.leak_kick.get(row).map_or(NONE, |k| k[1 - x as usize]),
                };
                if t != NONE {
                    if let Some(bi) = self.draw(plan, p, t as usize, 1.0) {
                        self.apply(p, bi, partner as u32, NONE, g.at);
                    }
                }
            }
        }
        for q in [a, b] {
            if self.leaked[q] {
                let seep = self.rules(p, q)[0];
                if seep > 0.0 && self.rng.next_f64() < seep {
                    self.unleak(q, true, g.at);
                }
            }
        }
    }

    fn sync(&mut self, plan: &Plan, p: &Program) {
        for i in 0..self.raw.len() {
            self.reseed(crn::RECORD + self.rec.len() as u64);
            let mut one = self.raw[i];
            let ro = plan.rec_ro[self.rec.len()] as usize;
            if ro != 0 {
                let f = self.chance(plan, p, ro - 1, one as usize);
                if f > 0.0 && self.rng.next_f64() < f {
                    one = !one;
                    let record = self.rec.len() as u32;
                    if let Some(l) = &mut self.log {
                        l.flips.push([l.shot as u32, record]);
                        l.dirty = true;
                    }
                }
            }
            self.rec.push(one as u8);
            if !plan.xt_ptr.is_empty() {
                self.cross(plan, p, self.raw[i]);
            }
        }
        self.raw.clear();
    }

    // record a flips with the probability b's outcome picks
    #[inline(never)]
    fn cross(&mut self, plan: &Plan, p: &Program, met: bool) {
        self.seen.push(met);
        let r = self.rec.len() - 1;
        for &k in &plan.xt[plan.xt_ptr[r] as usize..plan.xt_ptr[r + 1] as usize] {
            let [a, b] = p.xtalk[k as usize];
            let f = self.chance(plan, p, p.readouts.len() + p.resets.len() + k as usize, self.seen[b as usize] as usize);
            if f > 0.0 && self.rng.next_f64() < f {
                self.rec[a as usize] ^= 1;
                if let Some(l) = &mut self.log {
                    l.flips.push([l.shot as u32, a]);
                    l.dirty = true;
                }
            }
        }
    }

    #[inline]
    fn measure(&mut self, plan: &Plan, p: &Program, code: u32, q: usize, at: u32) {
        // a reset is a measurement and a flip on it (`Inv::reset`)
        let one = if code == M { self.t.measure(q, None) } else { self.t.mr(q) };
        if code != R {
            self.raw.push(one);
            self.last[q] = one;
        }
        self.fail(plan, p, q, at, one);
    }

    // a reset that fails by state: its hidden readout met `one`, and it leaves |1> with that direction's probability
    #[inline]
    fn fail(&mut self, plan: &Plan, p: &Program, q: usize, at: u32, one: bool) {
        let row = p.ops[at as usize][3] as usize;
        if row != 0 && self.rng.next_f64() < self.chance(plan, p, p.readouts.len() + row - 1, one as usize) {
            self.t.gate(OP_X, q, 0);
            if let Some(l) = &mut self.log {
                l.fault(OP_X, q, 0);
                (l.lossy, l.dirty) = (true, true);
            }
        }
    }

    #[inline]
    fn read(&mut self, plan: &Plan, p: &Program, code: u32, q: usize, at: u32) {
        if code != M {
            if let Some(l) = &mut self.log {
                l.clear(q);
            }
        }
        if self.n_leaked == 0 && self.armed.is_empty() {
            return self.measure(plan, p, code, q, at);
        }
        // a false flag armed for this read (`LEAK_FLAG`): an atom that is there is reported lost
        let flag = code != R && self.disarm_as(p, at, LEAK_FLAG).is_some();
        // a missed flag armed for it (`LEAK_MISS`): a lost atom is reported present
        let miss = code != R && self.disarm_as(p, at, LEAK_MISS).is_some();
        let way = self.disarm_as(p, at, LEAK_ON_ONE);
        if self.leaked[q] {
            let [_, read1, clear] = self.rules(p, q);
            if code != R {
                self.sync(plan, p);
                // a lost atom's record is flagged and reads 0 unless the read misses it; one that is there only by a false flag
                let flagged = if self.gone[q] == 1 { !miss } else { flag };
                let one = if flagged {
                    self.lost.push(self.rec.len() as u32);
                    false
                } else {
                    self.rng.next_f64() < read1
                };
                self.rec.push(one as u8);
                if !plan.xt_ptr.is_empty() {
                    // what a leaked qubit reads is its outcome to a crosstalk flip too
                    self.cross(plan, p, one);
                }
                self.last[q] = one;
            }
            // an M returns it with `leak_mclear` (none when empty), an MR or R with `reset_clear`
            let back = if code == M { p.leak_mclear.get(self.row(p, q)).copied().unwrap_or(0.0) } else { clear };
            if self.clears(back) {
                self.unleak(q, false, at);
            }
        } else if let (Some(way), true) = (way, code != R) {
            // measurement-induced: the coin fired, and the qubit is left out if it reads 1
            self.sync(plan, p);
            let one = if code == MR { self.t.mr(q) } else { self.t.measure(q, None) };
            self.record(plan, p, q, one, flag);
            if one {
                self.leak(q, way);
                self.pushed(p, way);
                if code == MR && self.clears(self.rules(p, q)[2]) {
                    self.unleak(q, false, at);
                }
            } else if code == MR {
                self.fail(plan, p, q, at, false);
            }
        } else if flag {
            self.sync(plan, p);
            let one = if code == M { self.t.measure(q, None) } else { self.t.mr(q) };
            self.record(plan, p, q, one, true);
            self.fail(plan, p, q, at, one);
        } else {
            self.measure(plan, p, code, q, at);
        }
    }

    fn record(&mut self, plan: &Plan, p: &Program, q: usize, one: bool, flagged: bool) {
        self.last[q] = one;
        if flagged {
            self.lost.push(self.rec.len() as u32);
            self.rec.push(0);
            if !plan.xt_ptr.is_empty() {
                self.cross(plan, p, one);
            }
        } else {
            self.raw.push(one);
            self.sync(plan, p);
        }
    }

    fn jump(&mut self, plan: &Plan, base: f64) {
        let thr = base + (-self.rng.next_f64()).ln_1p();
        self.wait(plan, plan.ls.partition_point(|&x| x >= thr));
    }

    fn wait(&mut self, plan: &Plan, li: usize) {
        (self.next, self.next_ev) = plan.leaks.get(li).map_or((NONE, NONE), |l| (li as u32, l.ev));
    }

    // -> (the gates before what is due at event `i`, whether it is the leak)
    #[inline]
    fn due(&self, plan: &Plan, i: u32) -> Option<(usize, bool)> {
        let site = (self.hit_ev == i).then(|| (plan.jump.site[self.hit as usize][3], plan.jump.gate[self.hit as usize]));
        let leak = (self.next_ev == i).then(|| (plan.leaks[self.next as usize].at, plan.leaks[self.next as usize].gate));
        match (site, leak) {
            (None, None) => None,
            (Some(s), Some(l)) if l.0 < s.0 => Some((l.1 as usize, true)),
            (Some(s), _) => Some((s.1 as usize, false)),
            (None, Some(l)) => Some((l.1 as usize, true)),
        }
    }

    fn meet(&mut self, plan: &Plan, p: &Program, mode: Mode, fi: &mut usize, leak: bool) {
        if !leak {
            return self.strike(plan, p, mode, fi);
        }
        let li = self.next as usize;
        match mode.coupled {
            Some(pins) => self.wait(plan, pins.get(pins.partition_point(|&x| x as usize <= li)).map_or(usize::MAX, |&x| x as usize)),
            None => self.jump(plan, plan.ls[li]),
        }
        let leak = plan.leaks[li];
        self.reseed(crn::LEAK + leak.at as u64);
        self.candidate(p, leak, p.leak_rate[leak.row as usize]);
    }

    #[inline]
    fn gates(&mut self, plan: &Plan, p: &Program, lo: usize, hi: usize) {
        let gates = &plan.gates[lo..hi];
        if self.n_leaked > 0 {
            // cut at a gate on a leaked qubit, which may seep it back or hop the leak
            let mut from = 0;
            for (i, &g) in gates.iter().enumerate() {
                if self.leaked[g.a as usize] || (g.b != NONE && self.leaked[g.b as usize]) {
                    self.batch(&gates[from..i]);
                    self.gate(plan, p, g);
                    from = i + 1;
                }
            }
            return self.batch(&gates[from..]);
        }
        self.batch(gates);
    }

    fn batch(&mut self, gates: &[Gate]) {
        self.t.run(gates.iter().map(|g| (g.op, g.a as usize, g.b as usize)));
        // the frame follows on its own, and only once a fault has put something in it
        if let Some(l) = self.log.as_mut().filter(|l| l.x.iter().chain(&l.z).any(|&b| b != 0)) {
            for g in gates {
                l.gate(g.op, g.a as usize, g.b as usize);
            }
        }
    }

    fn aim(&mut self, plan: &Plan, mode: Mode, from: usize, fi: usize) {
        let j = &plan.jump;
        self.hit = match mode.faults {
            None if from < j.site.len() => {
                let thr = j.ls[from] + (-self.rng.next_f64()).ln_1p();
                let k = from + j.ls[from + 1..].partition_point(|&x| x >= thr);
                if k < j.site.len() { k as u32 } else { NONE }
            }
            None => NONE,
            Some(f) => f.get(fi).map_or(NONE, |row| j.of[row[0] as usize]),
        };
        self.hit_ev = j.ev.get(self.hit as usize).map_or(NONE, |&e| e);
    }

    fn fired(&mut self, plan: &Plan, p: &Program, s: u32, t: usize, bi: usize, [a, b, at]: [u32; 3]) {
        self.apply(p, bi, a, b, at);
        if let Some(l) = &mut self.log {
            l.faults.push([s, (bi - p.branches(t).start) as u32]);
            l.dirty = true;
            l.lossy |= plan.tabs[t].signed || p.branch(bi).iter().any(|o| !(OP_X..=OP_Z).contains(&(o[0] as u8)));
        }
    }

    fn strike(&mut self, plan: &Plan, p: &Program, mode: Mode, fi: &mut usize) {
        let k = self.hit as usize;
        let [a, b, table, at] = plan.jump.site[k];
        let (t, mut r) = (table as usize, p.branches(table as usize));
        let tb = &plan.tabs[t];
        let bi = match mode.faults {
            None => {
                let (thr, last) = (self.rng.next_f64() * tb.abs, r.end - 1);
                let mut acc = 0.0;
                // the last one on round-off
                r.find(|&i| {
                    acc += p.branch_w[i].abs();
                    thr < acc
                })
                .unwrap_or(last)
            }
            Some(f) => {
                *fi += 1;
                r.start + f[*fi - 1][1] as usize
            }
        };
        // the identity's sign is in the weight already
        if tb.signed && (p.branch_w[bi] < 0.0) != tb.id_neg {
            self.weight = -self.weight;
        }
        self.aim(plan, mode, k + 1, *fi);
        self.fired(plan, p, plan.jump.ord[k], t, bi, [a, b, at]);
    }

    /// Run the program from where this shot stands; state, leaked flags and chains stay for the next piece.
    pub fn run(&mut self, plan: &Plan, p: &Program, mode: Mode) {
        self.rec.clear();
        self.seen.clear();
        self.lost.clear();
        self.armed.clear();
        // a replay carries the signs alone, never gamma
        self.weight = if mode.faults.is_none() || mode.coupled.is_some() { plan.jump.weight } else { plan.jump.weight.signum() };
        for k in self.chains.len()..p.n_chains() {
            // a view has no state of its own; it is kept in step at the marks for the truth
            let given = mode.given.and_then(|(ids, st)| ids.iter().position(|&c| c as usize == k).map(|j| st[j] as usize));
            let s = if p.shown(k) != k {
                self.chains[p.shown(k)] as usize
            } else if let Some(s) = given {
                s
            } else {
                self.pick(&p.spec_init[p.states(k)])
            };
            self.chains.push(s as u8);
        }
        self.moved();
        (self.next, self.next_ev) = (NONE, NONE);
        match plan.ls.last() {
            None => {}
            Some(_) if mode.coupled.is_some() => self.wait(plan, mode.coupled.and_then(|c| c.first()).map_or(usize::MAX, |&x| x as usize)),
            Some(&last) if mode.candidates => {
                // the first candidate, given there is one: the truncated geometric law
                let thr = (self.rng.next_f64() * last.exp_m1()).ln_1p();
                self.wait(plan, plan.ls.partition_point(|&x| x >= thr).min(plan.ls.len() - 1));
            }
            Some(_) => self.jump(plan, 0.0),
        }
        let mut fi = 0;
        self.aim(plan, mode, 0, fi);
        for (i, ev) in plan.evs.iter().enumerate() {
            match *ev {
                // a twin draws its key's uniform (`Program::site_key`): the two are never on together
                Ev::Site { s, .. } if !plan.jump.site_ev.is_empty() => self.reseed(plan.jump.site_ev[p.site_key(s as usize)] as u64),
                _ => self.reseed(i as u64),
            }
            if let Ev::Run(lo, hi) = *ev {
                let mut g = lo as usize;
                while let Some((stop, leak)) = self.due(plan, i as u32) {
                    self.gates(plan, p, g, stop);
                    g = stop;
                    self.meet(plan, p, mode, &mut fi, leak);
                }
                self.gates(plan, p, g, hi as usize);
                continue;
            }
            while let Some((_, leak)) = self.due(plan, i as u32) {
                self.meet(plan, p, mode, &mut fi, leak);
            }
            match *ev {
                Ev::Run(..) => {}
                Ev::Cond(g, rec) => {
                    // the truth frame misses a correction a flipped record set off, so such a shot is `lost`
                    if rec as usize >= self.rec.len() {
                        self.sync(plan, p);
                    }
                    // after the sync: it is where the flip of the record read here is drawn
                    if let Some(l) = &mut self.log {
                        l.lossy |= l.dirty;
                    }
                    if self.rec[rec as usize] == 1 {
                        self.gate(plan, p, plan.gates[g as usize]);
                    }
                }
                Ev::Meas { code, q, at } => {
                    self.read(plan, p, code, q as usize, at);
                    if p.rec_moves() {
                        // a record row a chain moves takes M where it is read: its flips are drawn now
                        self.sync(plan, p);
                    }
                }
                Ev::Site { s, a, b, table, at } => {
                    let t = table as usize;
                    let set = p.site_modset(s as usize);
                    // a signed table sits behind a switch only: off, no draw, no sign and no gamma
                    let off = plan.tabs[t].signed && set.is_some_and(|m| self.mult_kept(plan, p, m) == 0.0);
                    let hit = match mode.faults.filter(|_| mode.coupled.is_none()) {
                        None if off => None,
                        // one coin per site whose rate a chain moves; a jump per stretch between chain steps is the upgrade
                        None => {
                            let m = set.map_or(1.0, |m| self.mult_kept(plan, p, m));
                            self.draw(plan, p, t, m)
                        }
                        Some(f) => {
                            let hit = (fi < f.len() && f[fi][0] == s).then(|| p.branches(t).start + f[fi][1] as usize);
                            // a negative branch gives its sign, the identity too
                            let tb = &plan.tabs[t];
                            if tb.signed && hit.map_or(tb.id_neg && !off, |b| p.branch_w[b] < 0.0) {
                                self.weight = -self.weight;
                            }
                            if hit.is_some() {
                                fi += 1;
                                self.aim(plan, mode, 0, fi);
                            }
                            hit
                        }
                    };
                    let Some(bi) = hit else { continue };
                    self.fired(plan, p, s, t, bi, [a, b, at]);
                    if let Some(&[chain, state]) = set.and_then(|m| p.mod_fire.get(m)) {
                        if chain != NONE {
                            // NONE: the state is 1 + the branch that fired
                            self.chains[chain as usize] = if state == NONE { (bi - p.branches(t).start) as u8 + 1 } else { state as u8 };
                            self.moved();
                        }
                    }
                }
                Ev::Step { first, count, mat, k } => {
                    let (m, k) = (&p.mats[p.mat_ptr[mat as usize] as usize..], k as usize);
                    for c in first as usize..(first + count) as usize {
                        let s = self.chains[c] as usize;
                        self.chains[c] = self.pick(&m[s * k..(s + 1) * k]) as u8;
                    }
                    self.moved();
                }
                Ev::Leak(leak) => {
                    let m = p.leak_mod.get(leak.row as usize).map_or(0, |&m| m as usize);
                    let rate = p.leak_rate[leak.row as usize] * if m != 0 { self.mult_kept(plan, p, m - 1) } else { 1.0 };
                    if self.rng.next_f64() < rate {
                        self.candidate(p, leak, rate.min(1.0));
                    }
                }
                Ev::Peek { chain, bit, q } => {
                    let c = &mut self.chains[chain as usize];
                    *c = (*c & !(1u8 << bit)) | ((self.last[q as usize] as u8) << bit);
                    self.moved();
                }
                Ev::Mark => {
                    if let Some(l) = &mut self.log {
                        for k in 0..p.chain_view.len().min(self.chains.len()) {
                            self.chains[k] = self.chains[p.shown(k)];
                        }
                        self.ver += 1; // `moved`
                        l.mark(&self.chains);
                    }
                }
            }
        }
        while let Some((_, leak)) = self.due(plan, plan.evs.len() as u32) {
            self.meet(plan, p, mode, &mut fi, leak);
        }
        self.sync(plan, p);
    }
}
