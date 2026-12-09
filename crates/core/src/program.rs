//! `Program`: a circuit with its noise, lowered to flat arrays (the field names are the wire names).
use crate::error::{invalid, Error, Result};
use crate::tableau::{OP_CX, OP_RESET, OP_X, OP_Y, OP_Z};
use std::ops::Range;

/// "no qubit" / "no chain" in a `u32` slot.
pub const NONE: u32 = u32::MAX;

// Op kinds: `op[0] & 0xFF`, where `op = [kind | code << 8, a, b, c]`.
/// `code` = opcode, `a`, `b` = qubits (`b = NONE` for one), `c` = 0 or 1 + the record it is conditioned on.
pub const K_GATE: u32 = 0;
/// `code` = `M` / `MR` / `R`, `a` = qubit, `b` = 0 or 1 + `readouts` row, `c` = 0 or 1 + `resets` row.
pub const K_MEAS: u32 = 1;
/// A noise site: a branch of table `c` on `a` (slot 0) and `b` (slot 1 or `NONE`); the n-th is site ordinal n.
pub const K_NOISE: u32 = 2;
/// Hidden chains `a .. a + b` each take one step of transition matrix `c`.
pub const K_STEP: u32 = 3;
/// Into leakage: `code` = `LEAK_*`, `a`, `b` = qubits, `c` = `leak_rate` row; bits 16..24 of `op[0]` = stay class.
pub const K_LEAK: u32 = 4;
/// Truth mark `a`: the frame and the chain states are recorded here.
pub const K_MARK: u32 = 5;
/// Bit `code` of chain `a` (2^k states, not a view) takes qubit `b`'s last M or MR outcome, before its readout flip.
pub const K_PEEK: u32 = 6;

pub const M: u32 = 0;
pub const MR: u32 = 1;
pub const R: u32 = 2;

/// The pair gate that follows leaks `b` with the rate, given the pair is in |11> (`a` falls to |0>).
pub const LEAK_PAIR_B: u32 = 0;
/// The same, `a` leaks.
pub const LEAK_PAIR_A: u32 = 1;
/// The measurement of `a` that follows leaves it leaked with the rate, given it read 1.
pub const LEAK_ON_ONE: u32 = 2;
/// `a` leaks with the rate, whatever its state.
pub const LEAK_ANY: u32 = 3;
/// `a` is lost with the rate (an atom gone): as `LEAK_ANY`, and records read from it are flagged.
pub const LEAK_LOSS: u32 = 4;
/// As `LEAK_LOSS`, and no measurement reports it: its record is a coin of the class's `read1`.
pub const LEAK_UNSEEN: u32 = 5;
/// Loss given |1>: a hidden Z readout of `a`, lost on 1, else left in |0> (it dephases more than the channel).
pub const LEAK_LOSS_ONE: u32 = 6;
/// As `LEAK_LOSS_ONE`, and exact: a candidate also carries the no-loss tilt, a signed weight.
pub const LEAK_LOSS_ONE_EXACT: u32 = 7;
/// The next measurement of `a` reports a present atom lost (a false flag): its record is flagged and reads 0.
pub const LEAK_FLAG: u32 = 8;
/// The next measurement of `a` reports a lost atom present (a missed flag): its record is a coin of `read1`.
pub const LEAK_MISS: u32 = 9;

#[inline]
pub fn kind(op: &[u32; 4]) -> u32 {
    op[0] & 0xFF
}

#[inline]
pub fn code(op: &[u32; 4]) -> u32 {
    (op[0] >> 8) & 0xFF
}

/// The stay class of a `K_LEAK` op: its block of `leak_q` / `leak_kick` / `leak_hop` rows.
#[inline]
pub fn leak_class(op: &[u32; 4]) -> usize {
    ((op[0] >> 16) & 0xFF) as usize
}

#[inline]
pub fn op(kind: u32, code: u32, a: u32, b: u32, c: u32) -> [u32; 4] {
    [kind | code << 8, a, b, c]
}

/// Which sampler a program runs on; a function of the program alone.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Path {
    /// Pauli frames, 64 shots a word (crates/frame).
    Frame,
    /// One tableau per shot (crates/shot): signed weights, conditioned Cliffords, leakage.
    Shot,
}

#[derive(Clone, Debug, Default, PartialEq)]
pub struct Program {
    pub n_qubits: u32,
    /// In time order (`K_*`).
    pub ops: Vec<[u32; 4]>,

    // Branch tables name slot 0 / slot 1 of their site; the identity branch is implicit, weight 1 - sum(others).
    /// Branch range of each table: `[n_tables + 1]`.
    pub table_ptr: Vec<u32>,
    /// Signed weight of each non-identity branch.
    pub branch_w: Vec<f64>,
    /// Op range of each branch: `[n_branches + 1]`.
    pub branch_ptr: Vec<u32>,
    /// `[opcode, slot]`: a Pauli, `OP_RESET` or a Clifford (signed only); a two-qubit opcode acts on (slot, other).
    pub branch_ops: Vec<[u32; 2]>,
    /// The Pauli twirl of each table (empty: itself), read by the DEM where Z is not fixed.
    pub twirl: Vec<u32>,

    /// Record flips at measurement: `[P(record 1 | outcome 0), P(record 0 | outcome 1)]`.
    pub readouts: Vec<[f64; 2]>,
    /// A reset that fails by state: `[P(left |1> | met |0>), P(left |1> | met |1>)]`; no record is touched.
    pub resets: Vec<[f64; 2]>,
    /// Crosstalk `[a, b]`: a's record flips with `xtalk_p` `[P(.. | b met 0), P(.. | b met 1)]`.
    pub xtalk: Vec<[u32; 2]>,
    pub xtalk_p: Vec<[f64; 2]>,
    /// Per record row (`readouts`, `resets`, `xtalk_p`): 0 or 1 + the modset scaling both its chances, capped at 1.
    pub rec_mod: Vec<u32>,
    /// Per record row, in place of `rec_mod`: 0 or 1 + the modset scaling each chance alone.
    pub rec_side: Vec<[u32; 2]>,

    // CSR record lists; a detection event is their parity XOR the noiseless parity.
    pub det_ptr: Vec<u32>,
    pub det_rec: Vec<u32>,
    pub obs_ptr: Vec<u32>,
    pub obs_rec: Vec<u32>,

    // Hidden chains, one state per shot; a site's weights are multiplied by
    //     M = prod over its modset's (chain, gain) of (1 + gain * (level[state] - 1)).
    /// Spec of each chain: `[n_chains]`.
    pub chain_spec: Vec<u32>,
    /// State range of each spec: `[n_specs + 1]`.
    pub spec_ptr: Vec<u32>,
    /// Rate multiplier of each state.
    pub spec_level: Vec<f64>,
    /// Initial distribution over each spec's states.
    pub spec_init: Vec<f64>,
    /// Per chain: `NONE`, or the chain it views through levels of its own (a view has no state).
    pub chain_view: Vec<u32>,
    /// Range of each transition matrix in `mats`: `[n_mats + 1]`; row-major K x K, rows sum to 1.
    pub mat_ptr: Vec<u32>,
    pub mats: Vec<f64>,
    /// Per site ordinal: 0 = static, else 1 + its modset. Empty = every site static.
    pub site_mod: Vec<u32>,
    /// Per site ordinal: the site whose uniforms it shares (common random numbers). Empty = each its own.
    pub site_key: Vec<u32>,
    /// Coupling range of each modset: `[n_modsets + 1]`.
    pub mod_ptr: Vec<u32>,
    pub mod_chain: Vec<u32>,
    pub mod_gain: Vec<f64>,
    /// Per modset `[chain, state]`: a fault at one of its sites puts that chain in that state (`NONE`: none).
    pub mod_fire: Vec<[u32; 2]>,

    /// Rate of each `K_LEAK` site.
    pub leak_rate: Vec<f64>,
    /// 0 = static, else 1 + the modset multiplying that rate. Empty = all static.
    pub leak_mod: Vec<u32>,
    /// Row `class * n_qubits + qubit`: `[P(to |1>) per pair gate, P(reads 1), P(a reset clears it)]`.
    pub leak_q: Vec<[f64; 3]>,
    /// Rows as `leak_q`: `[x table, z table]` for the partner while out, by its axis (X: CX target); `NONE`: no kick.
    pub leak_kick: Vec<[u32; 2]>,
    /// A kick by pair `[leak_q row, partner, x table, z table]`, sorted and unique, in place of that row's `leak_kick`.
    pub leak_kick_pair: Vec<[u32; 4]>,
    /// Rows as `leak_q`: P(the leak moves to an excited pair-gate partner), per pair gate.
    pub leak_hop: Vec<f64>,
    /// Per stay class, a row over classes: P(a stay is of class k), drawn once per stay.
    pub leak_pick: Vec<f64>,
    /// Per stay class: the class it takes when it hops. Empty = it keeps its class.
    pub leak_hop_to: Vec<u32>,
    /// Rows as `leak_q`: P(an M returns it to |0>).
    pub leak_mclear: Vec<f64>,
}

fn csr_ok(name: &str, ptr: &[u32], len: usize) -> Result<()> {
    let ok = !ptr.is_empty()
        && ptr[0] == 0
        && ptr.windows(2).all(|w| w[0] <= w[1])
        && *ptr.last().unwrap() as usize == len;
    if ok {
        Ok(())
    } else {
        invalid(name, &format!("be a row pointer over {len} entries"), ptr.len())
    }
}

/// A row pointer of zero rows may be passed empty.
fn rows(ptr: &[u32]) -> usize {
    ptr.len().saturating_sub(1)
}

impl Program {
    pub fn n_tables(&self) -> usize {
        rows(&self.table_ptr)
    }

    pub fn n_chains(&self) -> usize {
        self.chain_spec.len()
    }

    pub fn n_detectors(&self) -> usize {
        rows(&self.det_ptr)
    }

    pub fn n_observables(&self) -> usize {
        rows(&self.obs_ptr)
    }

    fn count(&self, k: u32) -> usize {
        self.ops.iter().filter(|o| kind(o) == k).count()
    }

    /// Measurement records a shot produces (`M` and `MR`; `R` records nothing).
    pub fn n_records(&self) -> usize {
        self.ops.iter().filter(|o| kind(o) == K_MEAS && code(o) != R).count()
    }

    pub fn n_sites(&self) -> usize {
        self.count(K_NOISE)
    }

    pub fn n_marks(&self) -> usize {
        self.count(K_MARK)
    }

    /// The non-identity branches of table `t`, as indices into `branch_w` / `branch_ptr`.
    #[inline]
    pub fn branches(&self, t: usize) -> Range<usize> {
        self.table_ptr[t] as usize..self.table_ptr[t + 1] as usize
    }

    #[inline]
    pub fn branch(&self, b: usize) -> &[[u32; 2]] {
        &self.branch_ops[self.branch_ptr[b] as usize..self.branch_ptr[b + 1] as usize]
    }

    pub fn identity_weight(&self, t: usize) -> f64 {
        1.0 - self.branch_w[self.branches(t)].iter().sum::<f64>()
    }

    /// Sampling overhead of table `t`: sum of |weight| over all its branches (1 for a positive table).
    pub fn gamma(&self, t: usize) -> f64 {
        self.identity_weight(t).abs() + self.branch_w[self.branches(t)].iter().map(|w| w.abs()).sum::<f64>()
    }

    /// Table `t` has a negative weight, its identity's included.
    pub fn signed(&self, t: usize) -> bool {
        self.identity_weight(t) < -1e-12 || self.branch_w[self.branches(t)].iter().any(|&w| w < 0.0)
    }

    /// Table `t` needs both qubits: a branch op on slot 1, or a two-qubit Clifford.
    pub fn pair_table(&self, t: usize) -> bool {
        let pair = |o: &[u32; 2]| o[1] == 1 || (OP_CX as u32..OP_RESET as u32).contains(&o[0]);
        self.branches(t).any(|b| self.branch(b).iter().any(pair))
    }

    /// The Pauli twirl of table `t` (itself when none).
    pub fn twirl_of(&self, t: usize) -> usize {
        self.twirl.get(t).map_or(t, |&x| x as usize)
    }

    #[inline]
    pub fn detector(&self, d: usize) -> &[u32] {
        &self.det_rec[self.det_ptr[d] as usize..self.det_ptr[d + 1] as usize]
    }

    #[inline]
    pub fn observable(&self, o: usize) -> &[u32] {
        &self.obs_rec[self.obs_ptr[o] as usize..self.obs_ptr[o + 1] as usize]
    }

    /// The states of chain `k`, as a range into `spec_level` / `spec_init`.
    #[inline]
    pub fn states(&self, k: usize) -> Range<usize> {
        let s = self.chain_spec[k] as usize;
        self.spec_ptr[s] as usize..self.spec_ptr[s + 1] as usize
    }

    /// The chain whose state chain `k` has: itself, unless it is a view.
    #[inline]
    pub fn shown(&self, k: usize) -> usize {
        match self.chain_view.get(k) {
            Some(&v) if v != NONE => v as usize,
            _ => k,
        }
    }

    /// Modset `m` is a switch: every multiplier is 0 or 1 (gain 1, levels 0 or 1).
    pub fn switch(&self, m: usize) -> bool {
        self.modset(m).all(|c| {
            let k = self.mod_chain[c] as usize;
            self.mod_gain[c] == 1.0 && self.spec_level[self.states(k)].iter().all(|&l| l == 0.0 || l == 1.0)
        })
    }

    /// The (chain, gain) couplings of modset `m`.
    #[inline]
    pub fn modset(&self, m: usize) -> Range<usize> {
        self.mod_ptr[m] as usize..self.mod_ptr[m + 1] as usize
    }

    /// The site whose coins site ordinal `s` draws (`site_key`): itself unless it is a twin.
    #[inline]
    pub fn site_key(&self, s: usize) -> usize {
        self.site_key.get(s).map_or(s, |&k| k as usize)
    }

    #[inline]
    pub fn site_modset(&self, s: usize) -> Option<usize> {
        match self.site_mod.get(s) {
            Some(&m) if m != 0 => Some(m as usize - 1),
            _ => None,
        }
    }

    /// Stay classes: blocks of `n_qubits` rule rows in `leak_q`.
    pub fn n_leak_classes(&self) -> usize {
        self.leak_q.len() / (self.n_qubits as usize).max(1)
    }

    pub fn has_leak(&self) -> bool {
        self.ops.iter().any(|o| kind(o) == K_LEAK)
    }

    /// Some site draws from a signed table: its shots carry signed weights.
    pub fn has_signed(&self) -> bool {
        self.ops.iter().any(|o| kind(o) == K_NOISE && (o[3] as usize) < self.n_tables() && self.signed(o[3] as usize))
    }

    /// Which sampler runs this program; only the tables a site draws from count.
    pub fn path(&self) -> Path {
        self.facts().0
    }

    /// `path` and `has_leak` in one pass over the ops.
    pub fn facts(&self) -> (Path, bool) {
        let pauli = |c: u32| c == OP_X as u32 || c == OP_Y as u32 || c == OP_Z as u32;
        let nt = self.n_tables();
        let sig: Vec<bool> = (0..nt).map(|t| self.signed(t)).collect();
        let (mut used, mut site) = (vec![false; nt], 0);
        // a signed table at a site; one behind a switch; a gate conditioned on a record; a leak
        let (mut signed_site, mut switched, mut conditioned, mut leak) = (false, false, false, false);
        for o in &self.ops {
            match kind(o) {
                K_NOISE => {
                    let t = o[3] as usize;
                    if t < nt {
                        used[t] = true;
                        signed_site |= sig[t];
                        // The frame path signs only static sites, with no gate that fails (its replays carry no signs).
                        switched |= sig[t] && self.site_modset(site).is_some();
                    }
                    site += 1;
                }
                K_GATE => conditioned |= o[3] != 0 && !pauli(code(o)),
                K_LEAK => leak = true,
                _ => {}
            }
        }
        let tables = || (0..nt).filter(|&t| used[t]);
        let clifford = |t: usize| self.branches(t).flat_map(|b| self.branch(b)).any(|o| !pauli(o[0]) && o[0] != OP_RESET as u32);
        let signed = signed_site && (tables().any(clifford) || switched);
        let clifford_branch = tables().any(|t| {
            self.twirl_of(t) != t && self.branches(t).flat_map(|b| self.branch(b)).any(|o| !pauli(o[0]) && o[0] != OP_RESET as u32)
        });
        // a Clifford table with a reset beside it has no replay rule here
        let mixed = tables().any(|t| {
            let ops = || self.branches(t).flat_map(|b| self.branch(b));
            ops().any(|o| o[0] == OP_RESET as u32) && ops().any(|o| !pauli(o[0]) && o[0] != OP_RESET as u32)
        });
        let path = if signed || clifford_branch || mixed || conditioned || leak { Path::Shot } else { Path::Frame };
        (path, leak)
    }

    /// Same ops, detectors and observables, numbers aside (a site may use another table of the same branch ops).
    pub fn alike(&self, other: &Program) -> bool {
        fn lists(p: &Program) -> [&[u32]; 4] {
            [&p.det_ptr, &p.det_rec, &p.obs_ptr, &p.obs_rec]
        }
        if self.n_qubits != other.n_qubits || self.ops.len() != other.ops.len() || lists(self) != lists(other) || self.xtalk != other.xtalk {
            return false;
        }
        // Per table, the other's tables it met: one or two, as a recompile keeps table sharing.
        let mut met: Vec<Vec<(u32, bool)>> = vec![Vec::new(); self.n_tables()];
        self.ops.iter().zip(&other.ops).all(|(a, b)| {
            if kind(a) != K_NOISE {
                return a == b;
            }
            let (t, u) = (a[3] as usize, b[3] as usize);
            if a[..3] != b[..3] || t >= met.len() || u >= other.n_tables() {
                return false;
            }
            if let Some(known) = met[t].iter().find(|m| m.0 == b[3]) {
                return known.1;
            }
            let same = self.branches(t).map(|x| self.branch(x)).eq(other.branches(u).map(|x| other.branch(x)));
            met[t].push((b[3], same));
            same
        })
    }

    /// The same program with every way into leakage removed. Site ordinals do not move.
    pub fn without_leak(&self) -> Program {
        let mut out = self.clone();
        out.ops.retain(|o| kind(o) != K_LEAK);
        out.leak_rate.clear();
        out.leak_mod.clear();
        out.leak_q.clear();
        out.leak_kick.clear();
        out.leak_kick_pair.clear();
        out.leak_hop.clear();
        out.leak_pick.clear();
        out.leak_hop_to.clear();
        out.leak_mclear.clear();
        out
    }

    /// Modset of record row `i`, if any (under `rec_side`, either chance's).
    #[inline]
    pub fn rec_modset(&self, i: usize) -> Option<usize> {
        match self.rec_side.get(i) {
            Some(&side) => side.into_iter().find(|&m| m != 0).map(|m| m as usize - 1),
            None => match self.rec_mod.get(i) {
                Some(&m) if m != 0 => Some(m as usize - 1),
                _ => None,
            },
        }
    }

    /// Modset of record row `i`'s chance in direction `dir` (the outcome met), if one moves it.
    #[inline]
    pub fn rec_modset_dir(&self, i: usize, dir: usize) -> Option<usize> {
        match self.rec_side.get(i) {
            Some(&side) if side[dir] != 0 => Some(side[dir] as usize - 1),
            Some(_) => None,
            None => self.rec_modset(i),
        }
    }

    /// Does a chain move some record row (`rec_mod` or `rec_side`)?
    #[inline]
    pub fn rec_moves(&self) -> bool {
        !self.rec_mod.is_empty() || !self.rec_side.is_empty()
    }

    /// Record row `i`'s two chances (`rec_mod`'s order: readouts, resets, crosstalk rows).
    #[inline]
    pub fn rec_row(&self, i: usize) -> [f64; 2] {
        let (a, b) = (self.readouts.len(), self.resets.len());
        if i < a {
            self.readouts[i]
        } else if i < a + b {
            self.resets[i - a]
        } else {
            self.xtalk_p[i - a - b]
        }
    }

    /// Each record row's chances as a map prices them: E[min(p M, 1)] per direction.
    pub fn mean_record_rates(&self) -> Vec<[f64; 2]> {
        self.means().1
    }

    /// E[M] of every site, chains independent and `mod_fire` left out; M is capped at 1 / sum(weights).
    pub fn mean_multipliers(&self) -> Vec<f64> {
        self.means().0
    }

    pub fn means(&self) -> (Vec<f64>, Vec<[f64; 2]>) {
        let rows: Vec<[f64; 2]> = self.readouts.iter().chain(&self.resets).chain(&self.xtalk_p).copied().collect();
        let mut out = vec![1.0; self.n_sites()];
        let mut rec_out = rows.clone();
        if self.site_mod.is_empty() && !self.rec_moves() {
            return (out, rec_out);
        }
        // the crosstalk rows by the record that completes them (the later of their two)
        let mut done: Vec<Vec<usize>> = vec![Vec::new(); if self.rec_moves() { self.n_records() } else { 0 }];
        for (k, &[a, b]) in self.xtalk.iter().enumerate() {
            if let Some(d) = done.get_mut(a.max(b) as usize) {
                d.push(self.readouts.len() + self.resets.len() + k);
            }
        }
        let mut rec = 0usize;
        let mut dist: Vec<Vec<f64>> =
            (0..self.n_chains()).map(|k| self.spec_init[self.states(k)].to_vec()).collect();
        let mean = |k: usize, d: &[f64]| -> f64 {
            d.iter().zip(&self.spec_level[self.states(k)]).map(|(p, l)| p * l).sum()
        };
        // a signed table is only ever behind a switch: priced at its own weights times P(on)
        let signed: Vec<bool> = (0..self.n_tables()).map(|t| self.signed(t)).collect();
        // E[min(M, cap)] of modset m, exact for one chain; `kept` holds several chains' product per step (`epoch`).
        let capped = |m: usize, cap: f64, dist: &[Vec<f64>], kept: &mut [(u64, f64)], epoch: u64| -> f64 {
            let set = self.modset(m);
            if set.len() == 1 {
                let (k, g) = (self.mod_chain[set.start] as usize, self.mod_gain[set.start]);
                let levels = &self.spec_level[self.states(k)];
                dist[self.shown(k)].iter().zip(levels).map(|(p, l)| p * (1.0 + g * (l - 1.0)).min(cap)).sum()
            } else {
                // Chain means, then the cap: too high if chains saturate together, wrong for two views of one chain.
                if kept[m].0 != epoch {
                    let x = set
                        .map(|c| {
                            let k = self.mod_chain[c] as usize;
                            1.0 + self.mod_gain[c] * (mean(k, &dist[self.shown(k)]) - 1.0)
                        })
                        .product::<f64>();
                    kept[m] = (epoch, x);
                }
                kept[m].1.min(cap)
            }
        };
        let (mut kept, mut epoch) = (vec![(0u64, 0.0f64); self.mod_ptr.len().saturating_sub(1)], 1u64);
        let mut price = |i: usize, dist: &[Vec<f64>], kept: &mut [(u64, f64)], epoch: u64| {
            for dir in 0..2 {
                if let Some(m) = self.rec_modset_dir(i, dir) {
                    let p = rows[i][dir];
                    rec_out[i][dir] = if p > 0.0 { p * capped(m, 1.0 / p, dist, kept, epoch) } else { 0.0 };
                }
            }
        };
        let mut site = 0;
        for o in &self.ops {
            match kind(o) {
                K_MEAS if self.rec_moves() => {
                    if o[2] != 0 {
                        price(o[2] as usize - 1, &dist, &mut kept, epoch);
                    }
                    if o[3] != 0 {
                        price(self.readouts.len() + o[3] as usize - 1, &dist, &mut kept, epoch);
                    }
                    if code(o) != R {
                        for &i in &done[rec] {
                            price(i, &dist, &mut kept, epoch);
                        }
                        rec += 1;
                    }
                }
                K_STEP => {
                    let t = &self.mats[self.mat_ptr[o[3] as usize] as usize..self.mat_ptr[o[3] as usize + 1] as usize];
                    for d in &mut dist[o[1] as usize..(o[1] + o[2]) as usize] {
                        let k = d.len();
                        let next: Vec<f64> =
                            (0..k).map(|j| (0..k).map(|i| d[i] * t[i * k + j]).sum()).collect();
                        *d = next;
                    }
                    epoch += 1;
                }
                K_NOISE => {
                    if let Some(m) = self.site_modset(site) {
                        let total: f64 = self.branch_w[self.branches(o[3] as usize)].iter().sum();
                        let cap = if total > 0.0 && !signed[o[3] as usize] { 1.0 / total } else { f64::INFINITY };
                        out[site] = capped(m, cap, &dist, &mut kept, epoch);
                    }
                    site += 1;
                }
                _ => {}
            }
        }
        (out, rec_out)
    }

    /// Largest M at modset `m`, before a site's cap at 1 / sum(weights).
    pub fn max_multiplier(&self, m: usize) -> f64 {
        self.modset(m)
            .map(|c| {
                let levels = &self.spec_level[self.states(self.mod_chain[c] as usize)];
                let top = levels.iter().cloned().fold(0.0, f64::max);
                (1.0 + self.mod_gain[c] * (top - 1.0)).max(1.0)
            })
            .product()
    }

    /// Every index in range, every table well formed.
    pub fn check(&self) -> Result<()> {
        let n = self.n_qubits;
        let (nt, nc) = (self.n_tables(), self.n_chains());
        if nt > 0 || !self.branch_w.is_empty() {
            csr_ok("table_ptr", &self.table_ptr, self.branch_w.len())?;
            csr_ok("branch_ptr", &self.branch_ptr, self.branch_ops.len())?;
            if rows(&self.branch_ptr) != self.branch_w.len() {
                return invalid("branch_ptr", &format!("have a row per branch weight ({})", self.branch_w.len()), rows(&self.branch_ptr));
            }
        }
        if !self.twirl.is_empty() && (self.twirl.len() != nt || self.twirl.iter().any(|&t| t as usize >= nt)) {
            return invalid("twirl", "name a table for every table", self.twirl.len());
        }
        if self.branch_ops.iter().any(|o| o[0] > OP_RESET as u32 || o[1] > 1) {
            return invalid("branch_ops", "be [opcode <= 9, slot 0 or 1]", self.branch_ops.len());
        }
        for (name, ptr, len) in [
            ("det_ptr", &self.det_ptr, self.det_rec.len()),
            ("obs_ptr", &self.obs_ptr, self.obs_rec.len()),
            ("spec_ptr", &self.spec_ptr, self.spec_level.len()),
            ("mat_ptr", &self.mat_ptr, self.mats.len()),
            ("mod_ptr", &self.mod_ptr, self.mod_chain.len()),
        ] {
            if !ptr.is_empty() || len > 0 {
                csr_ok(name, ptr, len)?;
            }
        }
        // a probability each: the two samplers read anything else differently
        if self.resets.iter().flatten().any(|p| !(0.0..=1.0).contains(p)) {
            return invalid("resets", "be rows of two probabilities", self.resets.len());
        }
        let n_rec = if self.xtalk.is_empty() { 0 } else { self.n_records() as u32 };
        if self.xtalk.len() != self.xtalk_p.len()
            || self.xtalk.iter().any(|&[a, b]| a >= n_rec || b >= n_rec || a == b)
            || self.xtalk_p.iter().flatten().any(|p| !(0.0..=1.0).contains(p))
        {
            return invalid("xtalk", "pair two records of the circuit, each row with two probabilities", self.xtalk.len());
        }
        // `late`: per record, 1 + the last record its crosstalk flips wait for; no gate may read it before.
        let mut late = vec![0u32; if self.xtalk.is_empty() { 0 } else { n_rec as usize }];
        for &[a, b] in self.xtalk.iter().filter(|r| r[1] > r[0]) {
            late[a as usize] = late[a as usize].max(b + 1);
        }
        if self.spec_init.len() != self.spec_level.len() || self.chain_spec.iter().any(|&s| s as usize >= rows(&self.spec_ptr)) {
            return invalid("chain specs", "have one init per level and exist", self.chain_spec.len());
        }
        if self.spec_level.iter().any(|&l| !(l >= 0.0)) {
            return invalid("chain levels", "be >= 0", self.spec_level.len());
        }
        // The samplers read `init` differently, so only a distribution means the same to both.
        for w in self.spec_ptr.windows(2) {
            let init = &self.spec_init[w[0] as usize..w[1] as usize];
            if init.iter().any(|&p| !(p >= 0.0)) || (init.iter().sum::<f64>() - 1.0).abs() > 1e-9 {
                return invalid("a chain's init", "be a distribution over its states (>= 0, summing to 1)", init);
            }
        }
        // a state is a byte in `Truth.states`
        if (0..nc).any(|k| !(1..=256).contains(&self.states(k).len())) {
            return invalid("a hidden chain", "have 1 to 256 states", nc);
        }
        if !self.chain_view.is_empty() && self.chain_view.len() != nc {
            return invalid("chain_view", &format!("have one entry per chain ({nc})"), self.chain_view.len());
        }
        for (k, &v) in self.chain_view.iter().enumerate() {
            let v = v as usize;
            if v as u32 != NONE && (v >= k || self.chain_view[v] != NONE || self.states(v).len() != self.states(k).len()) {
                return invalid(&format!("chain {k}"), "be a view of an earlier chain of as many states that is no view", v);
            }
        }
        let n_mod = rows(&self.mod_ptr);
        if self.mod_gain.len() != self.mod_chain.len()
            || self.mod_chain.iter().any(|&k| k as usize >= nc)
            || self.mod_gain.iter().any(|&g| !(0.0..=1.0).contains(&g))
            || (!self.mod_fire.is_empty() && self.mod_fire.len() != n_mod)
        {
            return invalid("modsets", "couple existing chains with gains in [0, 1]", n_mod);
        }
        for f in &self.mod_fire {
            if f[0] != NONE && (f[0] as usize >= nc || (f[1] != NONE && f[1] as usize >= self.states(f[0] as usize).len()) || self.shown(f[0] as usize) != f[0] as usize) {
                return invalid("mod_fire", "name a state of an existing chain that is no view", f);
            }
        }
        let n_sites = self.n_sites();
        if !self.site_mod.is_empty() && (self.site_mod.len() != n_sites || self.site_mod.iter().any(|&m| m as usize > n_mod)) {
            return invalid("site_mod", &format!("have one entry per site ({n_sites})"), self.site_mod.len());
        }
        if !self.site_key.is_empty() && (self.site_key.len() != n_sites || self.site_key.iter().any(|&k| k as usize >= n_sites)) {
            return invalid("site_key", &format!("name one of the {n_sites} sites per site"), self.site_key.len());
        }
        let n_rows = self.readouts.len() + self.resets.len() + self.xtalk_p.len();
        if !self.rec_mod.is_empty() && (self.rec_mod.len() != n_rows || self.rec_mod.iter().any(|&m| m as usize > n_mod)) {
            return invalid("rec_mod", &format!("have one entry per record row ({n_rows})"), self.rec_mod.len());
        }
        if !self.rec_side.is_empty()
            && (!self.rec_mod.is_empty() || self.rec_side.len() != n_rows || self.rec_side.iter().flatten().any(|&m| m as usize > n_mod))
        {
            return invalid("rec_side", &format!("have one pair per record row ({n_rows}), in place of rec_mod"), self.rec_side.len());
        }
        if !self.leak_mod.is_empty() && (self.leak_mod.len() != self.leak_rate.len() || self.leak_mod.iter().any(|&m| m as usize > n_mod)) {
            return invalid("leak_mod", "have one entry per leak rate", self.leak_mod.len());
        }
        let rules = self.leak_q.len();
        if self.has_leak() && (rules == 0 || rules % n as usize != 0 || rules > 256 * n as usize || self.leak_kick.len() != rules) {
            return invalid("leak_q and leak_kick", &format!("have one row per qubit ({n}) for each of 1 to 256 stay classes"), rules);
        }
        if !self.leak_hop.is_empty() && (self.leak_hop.len() != rules || self.leak_hop.iter().any(|h| !(0.0..=1.0).contains(h))) {
            return invalid("leak_hop", &format!("be a probability for every row of leak_q ({rules})"), self.leak_hop.len());
        }
        let k = self.n_leak_classes();
        if !self.leak_pick.is_empty()
            && (self.leak_pick.len() != k * k
                || self.leak_pick.iter().any(|w| !(0.0..=1.0).contains(w))
                || self.leak_pick.chunks(k.max(1)).any(|row| (row.iter().sum::<f64>() - 1.0).abs() > 1e-9))
        {
            return invalid("leak_pick", &format!("be a distribution over the {k} stay classes for each of them"), self.leak_pick.len());
        }
        if !self.leak_hop_to.is_empty() && (self.leak_hop_to.len() != k || self.leak_hop_to.iter().any(|&c| c as usize >= k)) {
            return invalid("leak_hop_to", &format!("name one of the {k} stay classes for each of them"), self.leak_hop_to.len());
        }
        if !self.leak_mclear.is_empty() && (self.leak_mclear.len() != rules || self.leak_mclear.iter().any(|h| !(0.0..=1.0).contains(h))) {
            return invalid("leak_mclear", &format!("be a probability for every row of leak_q ({rules})"), self.leak_mclear.len());
        }
        let signed: Vec<bool> = (0..nt).map(|t| self.signed(t)).collect();
        let two: Vec<bool> = (0..nt).map(|t| self.pair_table(t) || self.pair_table(self.twirl_of(t))).collect();
        // a kick lands on the one partner of a leaked qubit
        if self.leak_kick.iter().flatten().any(|&t| t != NONE && (t as usize >= nt || two[t as usize])) {
            return invalid("leak_kick", "name existing one-qubit tables", nt);
        }
        let by_pair = &self.leak_kick_pair;
        if by_pair.iter().any(|r| r[0] as usize >= rules || r[1] >= n || r[1] == r[0] % n || r[2..].iter().any(|&t| t != NONE && (t as usize >= nt || two[t as usize])))
            || by_pair.windows(2).any(|w| (w[0][0], w[0][1]) >= (w[1][0], w[1][1]))
        {
            return invalid("leak_kick_pair", "be rows [leak_q row, another qubit, one-qubit table or NONE x 2], sorted and unique", by_pair.len());
        }

        let q_ok = |q: u32| q < n;
        let (mut rec, mut site) = (0u32, 0usize);
        let mut read = vec![false; n as usize];
        for (i, o) in self.ops.iter().enumerate() {
            let bad = |why: &str| -> Result<()> { invalid(&format!("op {i}"), why, o) };
            match kind(o) {
                K_GATE => {
                    let pair = code(o) >= OP_CX as u32;
                    if code(o) >= OP_RESET as u32 || !q_ok(o[1]) || pair != (o[2] != NONE) || (pair && (!q_ok(o[2]) || o[2] == o[1])) {
                        return bad("be a gate on qubits of the circuit, two of them for a two-qubit gate");
                    }
                    if o[3] > rec {
                        return bad("be conditioned on an earlier record");
                    }
                    if o[3] != 0 && late.get(o[3] as usize - 1).is_some_and(|&b| b > rec) {
                        return bad("read a record after the record its crosstalk flip depends on (xtalk) is made");
                    }
                }
                K_MEAS => {
                    if code(o) > R || !q_ok(o[1]) || o[2] as usize > self.readouts.len() {
                        return bad("be M, MR or R on a qubit, with an existing readout row");
                    }
                    if o[3] as usize > self.resets.len() || (o[3] != 0 && code(o) == M) {
                        return bad("name an existing row of resets, on an MR or an R");
                    }
                    rec += (code(o) != R) as u32;
                    read[o[1] as usize] |= code(o) != R;
                }
                K_NOISE => {
                    let t = o[3] as usize;
                    if t >= nt || !q_ok(o[1]) || !(o[2] == NONE || (q_ok(o[2]) && o[2] != o[1])) {
                        return bad("name a table and one or two qubits");
                    }
                    // The DEM reads the twirl table on the same qubits.
                    if two[t] && o[2] == NONE {
                        return bad("give a second qubit to a two-qubit table (or to a table whose twirl is one)");
                    }
                    // A signed table cannot be modulated (the cap breaks it); behind a switch it is exact.
                    if signed[t] && self.site_modset(site).is_some_and(|m| !self.switch(m)) {
                        return bad("have weights >= 0, the identity's too, to be coupled to a hidden chain (or the chain be a switch: gain 1, levels 0 or 1)");
                    }
                    site += 1;
                }
                K_STEP => {
                    let (a, b, c) = (o[1] as usize, o[2] as usize, o[3] as usize);
                    if a + b > nc || c >= rows(&self.mat_ptr) {
                        return bad("step existing chains with an existing matrix");
                    }
                    let size = (self.mat_ptr[c + 1] - self.mat_ptr[c]) as usize;
                    if (a..a + b).any(|k| self.states(k).len().pow(2) != size) {
                        return bad("use a K x K matrix for chains of K states");
                    }
                    if (a..a + b).any(|k| self.shown(k) != k) {
                        return bad("step chains with a state of their own, not views");
                    }
                }
                K_LEAK => {
                    let pair = code(o) <= LEAK_PAIR_A;
                    if code(o) > LEAK_MISS || o[3] as usize >= self.leak_rate.len() || !q_ok(o[1]) || (pair && !q_ok(o[2])) {
                        return bad("be a leak site on qubits of the circuit with a rate");
                    }
                    if leak_class(o) >= self.n_leak_classes() {
                        return bad("lead to a stay class that has rule rows in leak_q");
                    }
                }
                K_MARK => {}
                K_PEEK => {
                    let (k, q, bit) = (o[1] as usize, o[2], code(o));
                    let ok = k < nc && self.shown(k) == k && bit < 8 && q_ok(q) && read[q as usize];
                    if !ok || !self.states(k).len().is_power_of_two() || self.states(k).len() < 2 << bit {
                        return bad("peek a qubit an M or MR read before into a bit of a chain of its own, of 2^k states");
                    }
                }
                _ => return bad("have a known kind"),
            }
        }
        if self.det_rec.iter().chain(&self.obs_rec).any(|&r| r >= rec) {
            return invalid("detector and observable records", &format!("be below {rec}"), rec);
        }
        for c in 0..rows(&self.mat_ptr) {
            let t = &self.mats[self.mat_ptr[c] as usize..self.mat_ptr[c + 1] as usize];
            let k = (t.len() as f64).sqrt() as usize;
            if k * k != t.len() || t.chunks(k.max(1)).any(|r| (r.iter().sum::<f64>() - 1.0).abs() > 1e-9) {
                return Err(Error::Invalid(format!("transition matrix {c} must be square with rows summing to 1.")));
            }
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::tableau::OP_H;

    // H 0; CX 0 1; depolarize-like X on 0 (p = 0.1, wandering between x1 and x3); M 0; M 1
    fn bell() -> Program {
        Program {
            n_qubits: 2,
            ops: vec![
                op(K_GATE, OP_H as u32, 0, NONE, 0),
                op(K_GATE, OP_CX as u32, 0, 1, 0),
                op(K_STEP, 0, 0, 1, 0),
                op(K_NOISE, 0, 0, NONE, 0),
                op(K_MEAS, M, 0, 0, 0),
                op(K_MEAS, M, 1, 0, 0),
            ],
            table_ptr: vec![0, 1],
            branch_w: vec![0.1],
            branch_ptr: vec![0, 1],
            branch_ops: vec![[OP_X as u32, 0]],
            det_ptr: vec![0, 2],
            det_rec: vec![0, 1],
            obs_ptr: vec![0],
            chain_spec: vec![0],
            spec_ptr: vec![0, 2],
            spec_level: vec![1.0, 3.0],
            spec_init: vec![1.0, 0.0],
            mat_ptr: vec![0, 4],
            mats: vec![0.5, 0.5, 0.0, 1.0],
            site_mod: vec![1],
            mod_ptr: vec![0, 1],
            mod_chain: vec![0],
            mod_gain: vec![1.0],
            ..Program::default()
        }
    }

    #[test]
    fn crosstalk_rows_are_checked() {
        let mut p = bell();
        (p.xtalk, p.xtalk_p) = (vec![[0, 1]], vec![[0.1, 0.2]]);
        assert!(p.check().is_ok());
        for (rows, probs) in [(vec![[0, 2]], vec![[0.1, 0.2]]), (vec![[1, 1]], vec![[0.1, 0.2]]), (vec![[0, 1]], vec![[0.1, 1.2]]), (vec![[0, 1]], vec![])] {
            (p.xtalk, p.xtalk_p) = (rows, probs);
            assert!(p.check().is_err());
        }
        (p.xtalk, p.xtalk_p) = (vec![[0, 1]], vec![[0.1, 0.2]]);
        p.ops.insert(5, op(K_GATE, OP_X as u32, 1, NONE, 1));
        assert!(p.check().is_err(), "record 0 is read before its flip is drawn");
        p.xtalk = vec![[1, 0]];
        assert!(p.check().is_ok(), "record 0's own flips are drawn when it is read");
    }

    #[test]
    fn alike_is_the_ops_and_the_table_shapes() {
        let p = bell();
        let mut q = bell();
        (q.table_ptr, q.branch_w, q.branch_ptr) = (vec![0, 1, 2], vec![0.3, 0.2], vec![0, 1, 2]);
        q.branch_ops = vec![[OP_X as u32, 0], [OP_X as u32, 0]];
        q.ops[3][3] = 1;
        q.spec_level = vec![1.0, 2.0];
        assert!(p.alike(&q) && q.alike(&p));
        let mut z = q.clone();
        z.branch_ops[1] = [OP_Z as u32, 0];
        assert!(!p.alike(&z));
        let mut g = bell();
        g.ops[0] = op(K_GATE, OP_H as u32, 1, NONE, 0);
        assert!(!p.alike(&g));
        let mut d = bell();
        d.det_rec = vec![0, 0];
        assert!(!p.alike(&d));
    }

    #[test]
    fn counts_path_and_check() {
        let p = bell();
        p.check().unwrap();
        assert_eq!((p.n_records(), p.n_sites(), p.n_detectors(), p.n_observables()), (2, 1, 1, 0));
        assert_eq!(p.path(), Path::Frame);
        assert!((p.identity_weight(0) - 0.9).abs() < 1e-12 && (p.gamma(0) - 1.0).abs() < 1e-12);
        // after one step the chain is at x1 or x3 with equal odds: E[M] = 2
        assert!((p.mean_multipliers()[0] - 2.0).abs() < 1e-12);
        // at weight 0.5 the x3 level saturates at x2 (a fault for sure): E[M] = (1 + 2) / 2
        let mut hot = p.clone();
        hot.branch_w[0] = 0.5;
        assert!((hot.mean_multipliers()[0] - 1.5).abs() < 1e-12);
        assert!((p.max_multiplier(0) - 3.0).abs() < 1e-12);
    }

    #[test]
    fn check_refuses_bad_programs() {
        let mut p = bell();
        p.ops[1][2] = 7;
        assert!(p.check().is_err(), "a qubit outside the circuit");
        let mut p = bell();
        p.branch_w[0] = 0.5;
        assert!(p.check().is_ok(), "0.5 * 3 > 1 saturates at a fault for sure");
        let mut p = bell();
        p.branch_w[0] = -0.1;
        assert!(p.check().is_err(), "a signed table cannot be coupled to a chain");
        assert_eq!(p.path(), Path::Shot);
        let mut p = bell();
        p.ops[1][2] = NONE;
        assert!(p.check().is_err(), "a two-qubit gate with one qubit");
        let mut p = bell();
        p.table_ptr.push(2);
        p.branch_w.push(-0.2);
        p.branch_ptr.push(2);
        p.branch_ops.push([OP_H as u32, 0]);
        p.check().unwrap();
        assert_eq!(p.path(), Path::Frame);
    }

    #[test]
    fn a_peek_reads_a_measured_qubit_into_a_chain_of_its_own() {
        let peek = |bit: u32, chain: u32, q: u32| op(K_PEEK, bit, chain, q, 0);
        let mut p = bell();
        p.ops.push(peek(0, 0, 0));
        p.check().unwrap();
        assert_eq!(p.path(), Path::Frame);
        let mut p = bell();
        p.ops.insert(4, peek(0, 0, 0));
        assert!(p.check().is_err(), "before any M or MR of its qubit");
        let mut p = bell();
        p.ops.push(peek(1, 0, 0));
        assert!(p.check().is_err(), "bit 1 of a chain of 2 states");
        let mut p = bell();
        p.ops.push(peek(0, 1, 0));
        assert!(p.check().is_err(), "a chain that does not exist");
        let mut p = bell();
        (p.chain_spec, p.chain_view) = (vec![0, 0], vec![NONE, 0]);
        p.ops.push(peek(0, 1, 0));
        assert!(p.check().is_err(), "a view");
        let mut p = bell();
        (p.spec_ptr, p.spec_level, p.spec_init) = (vec![0, 3], vec![1.0, 3.0, 2.0], vec![1.0, 0.0, 0.0]);
        (p.ops[2], p.mats) = (op(K_MARK, 0, 0, 0, 0), vec![]);
        p.mat_ptr.clear();
        p.ops.push(peek(0, 0, 0));
        assert!(p.check().is_err(), "a chain of 3 states");
    }

    fn with_table(letter: u8, w: &[f64]) -> Program {
        let mut p = bell();
        p.table_ptr = vec![0, w.len() as u32];
        p.branch_w = w.to_vec();
        p.branch_ptr = (0..=w.len() as u32).collect();
        p.branch_ops = vec![[letter as u32, 0]; w.len()];
        p
    }

    #[test]
    fn check_refuses_what_the_samplers_read_two_ways() {
        for init in [[2.0, 2.0], [0.25, 0.25], [1.5, -0.5], [f64::NAN, 1.0]] {
            let mut p = bell();
            p.spec_init = init.to_vec();
            let err = p.check().unwrap_err().to_string();
            assert!(err.contains("init"), "{init:?}: {err}");
        }
        let mut p = bell();
        p.spec_init = vec![0.25, 0.75];
        p.check().unwrap();
        p.spec_ptr.push(3);
        p.spec_level.push(1.0);
        p.spec_init.push(0.5);
        assert!(p.check().is_err());

        for letter in [OP_X, OP_Z] {
            with_table(letter, &[0.3, 0.3]).check().unwrap();
            for w in [&[0.6, 0.6][..], &[1.2], &[0.5, -0.1]] {
                let mut p = with_table(letter, w);
                assert!(p.signed(0) && p.path() == Path::Shot);
                let err = p.check().unwrap_err().to_string();
                assert!(err.contains("coupled to a hidden chain"), "{w:?}: {err}");
                p.site_mod = vec![0];
                p.check().unwrap();
                assert_eq!(p.path(), Path::Frame);
            }
        }
    }

    #[test]
    fn a_reset_row_sits_on_a_reset() {
        let mut p = bell();
        p.ops.insert(4, op(K_MEAS, R, 0, 0, 1));
        assert!(p.check().is_err(), "no such row");
        p.resets = vec![[0.01, 0.2]];
        p.check().unwrap();
        assert_eq!((p.path(), p.n_records()), (Path::Frame, 2));
        p.ops[5][3] = 1;
        assert!(p.check().is_err(), "an M resets nothing");
        p.ops[5] = op(K_MEAS, MR, 0, 0, 1);
        p.check().unwrap();
        p.resets[0][1] = 1.5;
        assert!(p.check().is_err(), "not a probability");
    }

    #[test]
    fn check_refuses_tables_that_do_not_fit() {
        let mut p = bell();
        p.table_ptr = vec![0, 2];
        p.branch_w = vec![0.1, 0.1];
        let err = p.check().unwrap_err().to_string();
        assert!(err.contains("branch_ptr"), "{err}");
        p.branch_ptr = vec![0, 1, 1];
        p.check().unwrap();

        let mut p = bell();
        p.table_ptr.push(2);
        p.branch_w.push(0.1);
        p.branch_ptr.push(2);
        p.branch_ops.push([OP_Z as u32, 1]);
        p.check().unwrap();
        assert!(!p.pair_table(0) && p.pair_table(1));
        p.twirl = vec![1, 1];
        let err = p.check().unwrap_err().to_string();
        assert!(err.contains("second qubit"), "{err}");
        p.ops[3][2] = 1;
        p.check().unwrap();

        let mut p = bell();
        p.branch_ops[0] = [OP_CX as u32, 0];
        assert!(p.pair_table(0) && p.check().is_err());
        p.ops[3][2] = 1;
        p.check().unwrap();

        let mut p = bell();
        p.table_ptr.push(2);
        p.branch_w.push(0.1);
        p.branch_ptr.push(2);
        p.branch_ops.push([OP_Z as u32, 1]);
        p.leak_kick = vec![[NONE, 0], [NONE, NONE]];
        p.check().unwrap();
        p.leak_kick[1] = [1, NONE];
        let err = p.check().unwrap_err().to_string();
        assert!(err.contains("one-qubit"), "{err}");
        p.leak_kick[1] = [NONE, NONE];
        p.leak_q = vec![[0.0, 0.5, 1.0]; 2];
        p.leak_kick_pair = vec![[0, 1, NONE, 0], [1, 0, 0, NONE]];
        p.check().unwrap();
        for bad in [vec![[1, 0, 0, NONE], [0, 1, NONE, 0]], vec![[0, 0, 0, NONE]], vec![[2, 0, 0, NONE]], vec![[0, 1, 1, NONE]]] {
            p.leak_kick_pair = bad;
            assert!(p.check().unwrap_err().to_string().contains("leak_kick_pair"));
        }
    }
}
