//! Leakage and atom loss inside the frame, exact on a shot that is the reference projected on its
//! constraints (`cons`). A leaked qubit stays in the frame, disentangled, and is parked: before each pair
//! gate it is measured in the shot alone in the basis the gate leaves alone (Z as a control or CZ partner,
//! X as a CX target), so the gate acts on the partner as Z^v or X^v, which the frame takes back. A SWAP is
//! undone in the shot by three quarter turns, about XX, YY and ZZ. A kick is a projection on U g0 U^dag
//! (`Cons::kick`), and every new constraint takes a gauge coin, so a later death is a fair coin.
//!
//! Refused (`check`): truth, peeks, gates that fail, a pair's own kick.
use crate::cons::Verdict;
use crate::{Plane, Run};
use qliff_shot::crn::{LCLEAR, LPOST, LPRE, LREAD};
use qliff_core::bits::ones;
use qliff_core::error::{invalid, Error};
use qliff_core::program::{LEAK_ANY, LEAK_FLAG, LEAK_LOSS, LEAK_MISS, LEAK_LOSS_ONE, LEAK_LOSS_ONE_EXACT, LEAK_ON_ONE, LEAK_PAIR_A, LEAK_UNSEEN, NONE};
use qliff_core::sample::Want;
use qliff_core::tableau::{inv_mul, OP_CX, OP_H, OP_S, OP_S_DAG, OP_SWAP, OP_X, OP_Z};
use qliff_core::{Program, Result};
use std::sync::atomic::{AtomicU64, Ordering::Relaxed};

/// Counters by index: candidates, leaks, kicks, constraints added, seeps, |11> projections unsteered (none
/// expected), steered, kicks on a fixed axis, hops, leaks at a measurement, records flagged lost, SWAPs undone.
pub static STATS: [AtomicU64; 12] = [const { AtomicU64::new(0) }; 12];

fn count(i: usize) {
    STATS[i].fetch_add(1, Relaxed);
}

pub(crate) struct Way {
    /// `LEAK_*` code, and the stay class it leads to.
    pub how: u32,
    pub class: u8,
    /// `top`: `coin` of the rate at the top multiplier of its hidden level, where candidates are drawn before thinning.
    pub rate: f64,
    pub top: [f64; 2],
    pub modset: u32,
    pub a: u32,
    pub b: u32,
    /// A pair way's gate (`Plan::lgates`); a way at a measurement's op (`NONE`: none).
    pub gate: u32,
    pub meas: u32,
    /// X and Z planes of a, then of b.
    pub pl: [u32; 4],
    /// A pair way: E_a, E_b, E_a E_b over the basis; else Z_a (`Reference::way`).
    pub rows: [u32; 3],
    /// E is X (a CX target), for a and for b.
    pub x: [bool; 2],
    pub pos: u32,
}

pub(crate) struct Gate {
    pub op: u8,
    pub a: u32,
    pub b: u32,
    /// Planes of a and b before it and after it (a SWAP trades them).
    pub pl: [u32; 4],
    pub post: [u32; 4],
    /// Z_a, X_a, Z_b, X_b before it, Z_a, Z_b after (`Reference::gate`).
    pub rows: [u32; 6],
    pub pos: u32,
}

/// A kick branch: about X (else Z); kind 0 none, 1 the axis Pauli, 2 the quarter turn (S, H S H), 3 its inverse.
#[derive(Clone, Copy, Default)]
pub(crate) struct Turn {
    pub x: bool,
    pub kind: u8,
}

/// Returns the kick branches as `Turn`s, and whether shots carry weights.
pub(crate) fn check(p: &Program, want: Want, cliff: bool, peeks: bool) -> Result<(Vec<Turn>, bool)> {
    if want.truth || peeks || cliff {
        return Err(Error::Unsupported("leakage in the frame: no truth, peeks or gates that fail".into()));
    }
    // a pair's own kick runs on the per-shot path; running it here needs `turns` per pair
    if !p.leak_kick_pair.is_empty() {
        return Err(Error::Unsupported("leakage in the frame: a pair's own kick (leak_kick_pair)".into()));
    }
    let mut turns = vec![Turn::default(); p.branch_w.len()];
    let mut signed = p.ops.iter().any(|o| qliff_core::program::kind(o) == qliff_core::program::K_LEAK && qliff_core::program::code(o) == LEAK_LOSS_ONE_EXACT);
    let n = p.n_qubits as usize;
    for (row, k) in p.leak_kick.iter().enumerate() {
        for (slot, &t) in k.iter().enumerate().filter(|x| *x.1 != NONE) {
            signed |= p.signed(t as usize);
            for b in p.branches(t as usize) {
                let ops: Vec<u8> = p.branch(b).iter().map(|o| o[0] as u8).collect();
                let turn = match ops.as_slice() {
                    [] => Turn { x: slot == 0, kind: 0 },
                    [OP_Z] => Turn { x: false, kind: 1 },
                    [OP_S] => Turn { x: false, kind: 2 },
                    [OP_S_DAG] => Turn { x: false, kind: 3 },
                    [OP_X] | [OP_H, OP_Z, OP_H] => Turn { x: true, kind: 1 },
                    [OP_H, OP_S, OP_H] => Turn { x: true, kind: 2 },
                    [OP_H, OP_S_DAG, OP_H] => Turn { x: true, kind: 3 },
                    _ => return invalid(&format!("leak_kick row {}", row % n.max(1)), "be quarter turns or Paulis about its axis", ops),
                };
                if p.branch(b).iter().any(|o| o[1] != 0) || (turn.kind != 0 && turn.x != (slot == 0)) {
                    return Err(Error::Unsupported("leakage in the frame: a kick about its own axis, on its one qubit".into()));
                }
                turns[b] = turn;
            }
        }
    }
    Ok((turns, signed))
}

/// E: X on the target of the CX each pair way waits for, else Z.
pub(crate) fn finish(mut ways: Vec<Way>, gates: &[Gate]) -> Vec<Way> {
    for w in ways.iter_mut().filter(|w| w.how <= LEAK_PAIR_A && w.gate != NONE) {
        let g = &gates[w.gate as usize];
        w.x = [g.op == OP_CX && g.b == w.a, g.op == OP_CX && g.b == w.b];
    }
    ways
}

// a dense row (b then a) and its power of i
fn dense(z: crate::reference::Z, w: usize) -> (Vec<u64>, u8) {
    let mut v = vec![0u64; 2 * w];
    for (half, idx) in [(0, z.b), (w, z.a)] {
        for &i in idx {
            v[half + (i >> 6) as usize] |= 1u64 << (i & 63);
        }
    }
    (v, z.e)
}

fn times((mut a, ea): (Vec<u64>, u8), (b, eb): &(Vec<u64>, u8)) -> (Vec<u64>, u8) {
    let w = a.len() / 2;
    let sign = inv_mul(&mut a, b, w);
    (a, (ea + eb + 2 * sign) & 3)
}

impl<const W: usize> Run<'_, W> {
    #[inline]
    fn on(&self, plane: u32, s: usize) -> bool {
        (self.f[plane as usize][s >> 6] >> (s & 63)) & 1 == 1
    }

    #[inline]
    fn flip(&mut self, plane: u32, s: usize) {
        self.f[plane as usize][s >> 6] ^= 1u64 << (s & 63);
    }

    #[inline]
    fn out(&self, q: usize, s: usize) -> bool {
        (self.lk[q][s >> 6] >> (s & 63)) & 1 == 1
    }

    // qubit q's row in the per-class tables
    #[inline]
    fn crow(&self, q: usize, s: usize) -> usize {
        self.lclass[q * self.shots + s] as usize * self.plan.p.n_qubits as usize + q
    }

    // [seep, read1, reset_clear] of qubit q, out in shot s
    fn rules(&self, q: usize, s: usize) -> [f64; 3] {
        self.plan.p.leak_q[self.crow(q, s)]
    }

    fn stay(&mut self, class: u8, s: usize) -> u8 {
        let p = &*self.plan.p;
        if p.leak_pick.is_empty() {
            return class;
        }
        let k = p.n_leak_classes();
        let (u, mut acc) = (self.noise[s >> 6].next_f64(), 0.0);
        for (j, &x) in p.leak_pick[class as usize * k..][..k].iter().enumerate() {
            acc += x;
            if u < acc {
                return j as u8;
            }
        }
        k as u8 - 1
    }

    // `gone`: 1 lost and flagged, 2 lost unseen
    fn goes(&mut self, q: usize, s: usize, class: u8, gone: u8, modset: u32) {
        self.lk[q][s >> 6] |= 1u64 << (s & 63);
        self.lclass[q * self.shots + s] = class;
        self.lgone[q * self.shots + s] = gone;
        if modset != NONE {
            let [k, to] = self.plan.mods[modset as usize].fire;
            if k != NONE {
                self.put(k as usize, s, to as u8);
            }
        }
        count(1);
    }

    #[inline]
    fn back(&mut self, q: usize, s: usize) {
        self.lk[q][s >> 6] &= !(1u64 << (s & 63));
        self.lgone[q * self.shots + s] = 0;
    }

    // the shot's value of row r: false +1, true -1, None a coin (`fa`: the frame anticommutes with it)
    fn value(&mut self, s: usize, r: u32, fa: bool) -> Option<bool> {
        let z = self.plan.zs.z(r);
        let v = if self.cons.holds(s) {
            self.cons.read(s, z)
        } else if z.b.is_empty() {
            Verdict::Fixed
        } else {
            Verdict::Free
        };
        match v {
            Verdict::Fixed => Some((z.e & 2 != 0) ^ fa),
            Verdict::Forced(x) => Some(x ^ fa),
            Verdict::Free => None,
        }
    }

    // a coin outcome becomes `want` and a constraint, with its gauge coin on plane `gauge`
    fn project(&mut self, s: usize, r: u32, fa: bool, want: bool, gauge: u32) -> bool {
        let z = self.plan.zs.z(r);
        match self.cons.meet(s, z, false) {
            Verdict::Fixed => (z.e & 2 != 0) ^ fa,
            Verdict::Forced(x) => x ^ fa,
            Verdict::Free => {
                count(3);
                self.cons.add(s, z, want ^ fa);
                if self.noise[s >> 6].next_bool() {
                    self.flip(gauge, s);
                }
                want
            }
        }
    }

    fn collapse(&mut self, s: usize, r: u32, fa: bool, gauge: u32) -> bool {
        let want = self.noise[s >> 6].next_bool();
        self.project(s, r, fa, want, gauge)
    }

    // where a constraint's death would decide it the other way, put its qubit form on the frame first
    fn steer(&mut self, s: usize, r: u32, fa: bool, want: bool, pos: u32) {
        let plan = self.plan;
        if let Some(row) = self.cons.steer(s, plan.zs.z(r), fa, want) {
            count(6);
            let pos = pos as usize;
            let (mut px, mut pz) = plan.snap_pl[pos / crate::reference::SNAP].clone();
            for o in &plan.p.ops[pos / crate::reference::SNAP * crate::reference::SNAP..pos] {
                if qliff_core::program::kind(o) == qliff_core::program::K_GATE {
                    match qliff_core::program::code(o) as u8 {
                        OP_H => std::mem::swap(&mut px[o[1] as usize], &mut pz[o[1] as usize]),
                        OP_SWAP => {
                            px.swap(o[1] as usize, o[2] as usize);
                            pz.swap(o[1] as usize, o[2] as usize);
                        }
                        _ => {}
                    }
                }
            }
            for (q, x, z) in crate::reference::form(&plan.p, &plan.snaps, &plan.bits, pos, &row) {
                if x {
                    self.flip(px[q as usize], s);
                }
                if z {
                    self.flip(pz[q as usize], s);
                }
            }
        }
    }

    fn force(&mut self, s: usize, r: u32, fa_plane: u32, want: bool, gauge: u32, pos: u32) -> bool {
        self.steer(s, r, self.on(fa_plane, s), want, pos);
        let got = self.project(s, r, self.on(fa_plane, s), want, gauge);
        if got != want {
            count(5);
        }
        got
    }

    pub(crate) fn way(&mut self, k: usize) {
        let plan = self.plan;
        let w = &plan.lways[k];
        if w.top[0] <= 0.0 {
            return;
        }
        self.strikes(plan.way_bucket[k], |run, _, s| {
            let rate = if w.modset == NONE { w.rate } else { w.rate * run.multiplier(w.modset as usize, s) };
            if w.modset == NONE || run.noise[s >> 6].next_f64() * w.top[0] < rate.min(1.0) {
                run.candidate(w, s, rate.min(1.0));
            }
        });
    }

    pub(crate) fn candidate(&mut self, w: &Way, s: usize, rate: f64) {
        count(0);
        let (a, b) = (w.a as usize, w.b as usize);
        let [pxa, pza, pxb, pzb] = w.pl;
        match w.how {
            LEAK_ON_ONE | LEAK_FLAG | LEAK_MISS => {
                // armed for its measurement; the first of a kind keeps it
                let armed = self.armed.iter().any(|x| x[0] == w.meas && x[1] == s as u32 && x[2] == w.how);
                if w.meas != NONE && !armed && (w.how != LEAK_ON_ONE || !self.out(a, s)) {
                    let class = if w.how == LEAK_ON_ONE { self.stay(w.class, s) } else { 0 };
                    self.armed.push([w.meas, s as u32, w.how, class as u32 | w.modset << 8]);
                }
            }
            LEAK_LOSS_ONE | LEAK_LOSS_ONE_EXACT => {
                if self.out(a, s) {
                    return;
                }
                // exact: where Z_a is a coin, the no-loss tilt
                if w.how == LEAK_LOSS_ONE_EXACT && self.value(s, w.rows[0], self.on(pxa, s)).is_none() && self.tilted(s, rate, pza) {
                    return;
                }
                // the jump: a hidden Z readout, lost on 1
                if self.collapse(s, w.rows[0], self.on(pxa, s), pza) {
                    let class = self.stay(w.class, s);
                    self.goes(a, s, class, 1, w.modset);
                }
            }
            LEAK_ANY | LEAK_LOSS | LEAK_UNSEEN => {
                if !self.out(a, s) {
                    // out: a measurement of Z whose outcome nobody keeps
                    self.collapse(s, w.rows[0], self.on(pxa, s), pza);
                    let class = self.stay(w.class, s);
                    let gone = match w.how {
                        LEAK_LOSS => 1,
                        LEAK_UNSEEN => 2,
                        _ => 0,
                    };
                    self.goes(a, s, class, gone, w.modset);
                }
            }
            _ => {
                if self.out(a, s) || self.out(b, s) {
                    return;
                }
                // the frame anticommutes with Z through its X part, with X through its Z part
                let (fpa, fpb) = (if w.x[0] { pza } else { pxa }, if w.x[1] { pzb } else { pxb });
                let (fa, fb) = (self.on(fpa, s), self.on(fpb, s));
                let ev = |v: Option<bool>| v.map_or(0.0, |one| if one { -1.0 } else { 1.0 });
                let (ea, eb, eab) = (ev(self.value(s, w.rows[0], fa)), ev(self.value(s, w.rows[1], fb)), ev(self.value(s, w.rows[2], fa ^ fb)));
                if self.noise[s >> 6].next_f64() >= (1.0 - ea - eb + eab) / 4.0 {
                    return;
                }
                self.force(s, w.rows[0], fpa, true, if w.x[0] { pxa } else { pza }, w.pos);
                self.force(s, w.rows[1], fpb, true, if w.x[1] { pxb } else { pzb }, w.pos);
                // the other falls: X takes |1> to |0>, Z takes |-> to |+> (a CX target)
                let (out, fall) = if w.how == LEAK_PAIR_A { (a, fpb) } else { (b, fpa) };
                self.flip(fall, s);
                let class = self.stay(w.class, s);
                self.goes(out, s, class, 0, w.modset);
                if w.gate != NONE {
                    self.fresh.push([w.gate, s as u32]);
                }
            }
        }
    }

    // exact loss by state: the identity with t / (1 + 2 t), a Z (plane `pz`) with as much, each at weight
    // 1 + 2 t and the Z's sign; else the jump. Returns whether a tilt branch was taken.
    fn tilted(&mut self, s: usize, rate: f64, pz: u32) -> bool {
        let t = if rate > 0.0 && rate < 1.0 { (1.0 - rate).sqrt() / (2.0 * (1.0 + (1.0 - rate).sqrt())) } else { 0.0 };
        if t == 0.0 {
            return false;
        }
        let u = self.noise[s >> 6].next_f64() * (1.0 + 2.0 * t);
        self.wt[s] *= 1.0 + 2.0 * t;
        if u < 1.0 {
            return false;
        }
        if u >= 1.0 + t {
            self.wt[s] = -self.wt[s];
            self.flip(pz, s);
        }
        true
    }

    /// Before a pair gate's XORs, for shots with a qubit out: the partner's hop or kick, then the gate skipped.
    pub(crate) fn pre(&mut self, g: usize) {
        let plan = self.plan;
        let gt = &plan.lgates[g];
        let (a, b) = (gt.a as usize, gt.b as usize);
        let mut mask: Plane<W> = [0; W];
        let mut any = 0;
        for w in 0..W {
            mask[w] = self.lk[a][w] | self.lk[b][w];
            any |= mask[w];
        }
        if any == 0 {
            if !self.fresh.is_empty() {
                self.fresh.retain(|f| f[0] as usize > g);
            }
            return;
        }
        let (cx, swap) = (gt.op == OP_CX, gt.op == OP_SWAP);
        let [pxa, pza, pxb, pzb] = gt.pl;
        let [za, xa, zb, xb, _, _] = gt.rows;
        for s in ones(&mask) {
            let s = s as usize;
            self.event(LPRE, g as u64, s);
            let fresh = match self.fresh.iter().position(|f| f[0] == g as u32 && f[1] == s as u32) {
                Some(i) => {
                    self.fresh.swap_remove(i);
                    true
                }
                None => false,
            };
            let (la, lb) = (self.out(a, s), self.out(b, s));
            if la && lb {
                // both out: they stay apart from the rest whatever the gate does
                continue;
            }
            let (out, p, ([pxo, pzo, pxp, pzp], [zo, xo, zp, xp])) = if la { (a, b, ([pxa, pza, pxb, pzb], [za, xa, zb, xb])) } else { (b, a, ([pxb, pzb, pxa, pza], [zb, xb, za, xa])) };
            // E: X for a CX target
            let (ex_p, ex_o) = (cx && la, cx && lb);
            if !fresh {
                let row = self.crow(out, s);
                let hop = plan.p.leak_hop.get(row).copied().unwrap_or(0.0);
                if hop > 0.0 && self.noise[s >> 6].next_f64() < hop && self.hops(s, (out, p), (ex_o, ex_p), [pxo, pzo, pxp, pzp], [zo, xo, zp, xp], gt.pos) {
                    // the leak moved: this gate was the exchange and kicks nobody
                    continue;
                }
                let t = plan.p.leak_kick.get(row).map_or(NONE, |k| k[if ex_p { 0 } else { 1 }]);
                if t != NONE {
                    self.turn(s, t as usize, ex_p, if ex_p { xp } else { zp }, pxp, pzp);
                }
            }
            if swap {
                self.unswap(s, gt);
                continue;
            }
            // parked: X as the CX target, else Z; value v. The gate is then X^v on the target (a
            // control in |1>) or Z^v on the other qubit (a target in |->, a CZ partner in |1>)
            let v = if ex_o { self.project(s, xo, self.on(pzo, s), false, pxo) } else { self.project(s, zo, self.on(pxo, s), false, pzo) };
            if v {
                self.flip(if cx && la { pxp } else { pzp }, s);
            }
        }
        if !self.fresh.is_empty() {
            self.fresh.retain(|f| f[0] as usize > g);
        }
    }

    // the hop's second coin, P(partner excited); if it fires the partner goes out and `out` comes back excited.
    // Returns whether the leak moved.
    fn hops(&mut self, s: usize, (out, p): (usize, usize), (ex_o, ex_p): (bool, bool), [pxo, pzo, pxp, pzp]: [u32; 4], [zo, xo, zp, xp]: [u32; 4], pos: u32) -> bool {
        let (rp, fp) = if ex_p { (xp, pzp) } else { (zp, pxp) };
        let v = self.value(s, rp, self.on(fp, s));
        let excited = v.map_or(0.5, |one| if one { 1.0 } else { 0.0 });
        if self.noise[s >> 6].next_f64() >= excited {
            return false;
        }
        count(8);
        self.force(s, rp, fp, true, if ex_p { pxp } else { pzp }, pos);
        let c = self.lclass[out * self.shots + s];
        let to = self.plan.p.leak_hop_to.get(c as usize).map_or(c, |&t| t as u8);
        let gone = self.lgone[out * self.shots + s];
        self.goes(p, s, to, gone, NONE);
        STATS[1].fetch_sub(1, Relaxed);
        // out: disentangled, so prepared, not steered
        let (ro, fo) = if ex_o { (xo, pzo) } else { (zo, pxo) };
        if !self.project(s, ro, self.on(fo, s), true, if ex_o { pxo } else { pzo }) {
            self.flip(if ex_o { pzo } else { pxo }, s);
        }
        self.back(out, s);
        true
    }

    // the reference applies the SWAP, so the shot takes exp(i pi/4 (XX + YY + ZZ)): three commuting quarter turns
    fn unswap(&mut self, s: usize, gt: &Gate) {
        count(11);
        let w = self.cons_w();
        let zs = &self.plan.zs;
        let [za, xa, zb, xb] = [0, 1, 2, 3].map(|k| dense(zs.z(gt.rows[k]), w));
        // Y = i X Z
        let y = |x: &(Vec<u64>, u8), z: &(Vec<u64>, u8)| {
            let (v, e) = times(x.clone(), z);
            (v, (e + 1) & 3)
        };
        let (ya, yb) = (y(&xa, &za), y(&xb, &zb));
        let [pxa, pza, pxb, pzb] = gt.pl;
        let xx = times(xa, &xb);
        let yy = times(ya, &yb);
        let zz = times(za, &zb);
        self.quarter(s, xx, &[pxa, pxb], [pza, pzb]);
        self.quarter(s, yy, &[pxa, pza, pxb, pzb], [NONE, NONE]);
        self.quarter(s, zz, &[pza, pzb], [pxa, pxb]);
    }

    fn cons_w(&self) -> usize {
        (self.plan.p.n_qubits as usize).div_ceil(64).max(1)
    }

    // exp(i pi/4 P) in shot s alone; `anti`: the planes saying the frame anticommutes with P (`NONE`: P is YY,
    // anticommuting on an odd count of the planes' bits)
    fn quarter(&mut self, s: usize, (v, e): (Vec<u64>, u8), planes: &[u32], anti: [u32; 2]) {
        let fa = if anti[0] == NONE { planes.iter().fold(false, |p, &x| p ^ self.on(x, s)) } else { self.on(anti[0], s) ^ self.on(anti[1], s) };
        if fa {
            for &x in planes {
                self.flip(x, s);
            }
        }
        let w = v.len() / 2;
        let (hb, ha): (Vec<u32>, Vec<u32>) = (ones(&v[..w]).collect(), ones(&v[w..]).collect());
        let gauge = self.noise[s >> 6].next_bool();
        if self.cons.kick(s, crate::reference::Z { b: &hb, a: &ha, e }, 1, gauge) == Some(true) {
            for &x in planes {
                self.flip(x, s);
            }
        }
    }

    // a kick from table t on the partner: a branch by weight, a signed table by |weight| with sign * gamma
    fn turn(&mut self, s: usize, t: usize, x: bool, row: u32, px: u32, pz: u32) {
        let plan = self.plan;
        let p = &*plan.p;
        let mut kind = 0;
        if p.signed(t) {
            let gamma = p.gamma(t);
            let (u, id) = (self.noise[s >> 6].next_f64() * gamma, p.identity_weight(t));
            let mut acc = id.abs();
            if u < acc {
                self.wt[s] *= if id < 0.0 { -gamma } else { gamma };
            } else {
                for b in p.branches(t) {
                    acc += p.branch_w[b].abs();
                    if u < acc || b + 1 == p.branches(t).end {
                        kind = plan.turns[b].kind;
                        self.wt[s] *= if p.branch_w[b] < 0.0 { -gamma } else { gamma };
                        break;
                    }
                }
            }
        } else {
            let (u, mut acc) = (self.noise[s >> 6].next_f64(), 0.0);
            for b in p.branches(t) {
                acc += p.branch_w[b];
                if u < acc {
                    kind = plan.turns[b].kind;
                    break;
                }
            }
        }
        let axis = if x { px } else { pz };
        match kind {
            1 => self.flip(axis, s),
            2 | 3 => {
                // the frame through the turn: S takes X to Y, H S H takes Z to Y
                let (from, to) = if x { (pz, px) } else { (px, pz) };
                if self.on(from, s) {
                    self.flip(to, s);
                }
                let gauge = self.noise[s >> 6].next_bool();
                match self.cons.kick(s, plan.zs.z(row), if kind == 2 { 3 } else { 1 }, gauge) {
                    Some(on) => {
                        count(2);
                        if on {
                            self.flip(axis, s);
                        }
                    }
                    None => count(7),
                }
            }
            _ => {}
        }
    }

    /// After a pair gate's XORs, each out qubit seeps back in |1> with `seep`.
    pub(crate) fn post(&mut self, g: usize) {
        let plan = self.plan;
        let gt = &plan.lgates[g];
        let [pxa, pza, pxb, pzb] = gt.post;
        for (k, (q, px, pz, z)) in [(gt.a as usize, pxa, pza, gt.rows[4]), (gt.b as usize, pxb, pzb, gt.rows[5])].into_iter().enumerate() {
            let mask = self.lk[q];
            for s in ones(&mask) {
                let s = s as usize;
                self.event(LPOST, (g as u64) << 1 | k as u64, s);
                let seep = self.rules(q, s)[0];
                if seep > 0.0 && self.noise[s >> 6].next_f64() < seep {
                    count(4);
                    if !self.project(s, z, self.on(px, s), true, pz) {
                        self.flip(px, s);
                    }
                    self.back(q, s);
                }
            }
        }
    }

    /// Returns the shots q is out in, those whose record is flagged lost, and what the rest read instead of
    /// the frame. `taken`: the shots whose way in here fired, with class and level.
    pub(crate) fn reads(&mut self, q: usize, code: u32, pos: u32, taken: &mut Vec<[u32; 3]>) -> (Plane<W>, Plane<W>, Plane<W>) {
        let (out, mut read, mut flag) = (self.lk[q], [0; W], [0; W]);
        let (mut flags, mut misses): (Plane<W>, Plane<W>) = ([0; W], [0; W]);
        taken.clear();
        if !self.armed.is_empty() {
            let mut i = 0;
            while i < self.armed.len() {
                let x = self.armed[i];
                if x[0] == pos {
                    self.armed.swap_remove(i);
                    if code != qliff_core::program::R {
                        if x[2] == LEAK_FLAG {
                            flags[x[1] as usize >> 6] |= 1u64 << (x[1] & 63);
                        } else if x[2] == LEAK_MISS {
                            misses[x[1] as usize >> 6] |= 1u64 << (x[1] & 63);
                        } else {
                            taken.push([x[1], x[3] & 0xFF, x[3] >> 8]);
                        }
                    }
                } else {
                    i += 1;
                }
            }
        }
        for s in ones(&out) {
            let s = s as usize;
            let (w, bit) = (s >> 6, 1u64 << (s & 63));
            if code == qliff_core::program::R {
                continue;
            }
            self.event(LREAD, pos as u64, s);
            let flagged = if self.lgone[q * self.shots + s] == 1 {
                misses[w] & bit == 0
            } else {
                flags[w] & bit != 0
            };
            if flagged {
                flag[w] |= bit;
            } else if self.noise[s >> 6].next_f64() < self.rules(q, s)[1] {
                read[w] |= bit;
            }
        }
        for w in 0..W {
            // a false flag on a qubit that is there: flagged, read 0
            flag[w] |= flags[w] & !out[w];
        }
        STATS[10].fetch_add(flag.iter().map(|x| x.count_ones() as u64).sum(), Relaxed);
        (out, read, flag)
    }

    /// Shots whose way in at this measurement fired and that read 1 go out, keeping the 1; an MR brings them back.
    pub(crate) fn measured(&mut self, q: usize, code: u32, pos: u32, met: &Plane<W>, taken: &[[u32; 3]]) -> Plane<W> {
        let mut gone: Plane<W> = [0; W];
        for &[s, class, modset] in taken {
            let s = s as usize;
            if self.out(q, s) || (met[s >> 6] >> (s & 63)) & 1 == 0 {
                continue;
            }
            count(9);
            self.goes(q, s, class as u8, 0, if modset == 0xFFFFFF { NONE } else { modset });
            gone[s >> 6] |= 1u64 << (s & 63);
        }
        if code == qliff_core::program::MR {
            self.clears(q, &gone, false, (pos as u64) << 2 | 1);
        }
        gone
    }

    /// An M brings out qubits back in |0> with `leak_mclear`; where it met 1, plane `x` flips.
    pub(crate) fn mclears(&mut self, q: usize, mask: &Plane<W>, met: &Plane<W>, x: usize, pos: u32) {
        for s in ones(mask) {
            let s = s as usize;
            self.event(LCLEAR, (pos as u64) << 2, s);
            let c = self.plan.p.leak_mclear[self.crow(q, s)];
            if c >= 1.0 || (c > 0.0 && self.noise[s >> 6].next_f64() < c) {
                self.back(q, s);
                if (met[s >> 6] >> (s & 63)) & 1 == 1 {
                    self.flip(x as u32, s);
                }
            }
        }
    }

    /// A reset brings out qubits back in |0> with `reset_clear`; a reset branch leaves a lost atom lost.
    /// `at`: the event its coupled draws are keyed by.
    pub(crate) fn clears(&mut self, q: usize, mask: &Plane<W>, branch: bool, at: u64) {
        for s in ones(mask) {
            let s = s as usize;
            if branch && self.lgone[q * self.shots + s] != 0 {
                continue;
            }
            if !branch {
                self.event(LCLEAR, at, s);
            }
            let c = self.rules(q, s)[2];
            if c >= 1.0 || (c > 0.0 && self.noise[s >> 6].next_f64() < c) {
                self.back(q, s);
            }
        }
    }
}
