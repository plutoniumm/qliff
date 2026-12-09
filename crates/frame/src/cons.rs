//! Constraints that make a reset branch exact inside the frame. After a reset fires where `<Z>` is random
//! in the reference, the shot knows Z and the reference does not: the shot keeps it as a constraint, its
//! state being the reference projected on its constraints under its frame. A constraint is written over the
//! reference's stabilisers s_i and destabilisers d_i as `i^e prod_i d_i^b_i s_i^a_i`, a basis that moves
//! with the gates, so no gate touches a constraint.
use crate::reference::Z;
use crate::Plane;
use qliff_core::bits::ones;
use qliff_core::tableau::inv_mul as mul;

/// What a shot's constraints say of a Z about to be measured.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) enum Verdict {
    /// Z is a reference stabiliser: the reference's value.
    Fixed,
    /// Z is a product of live constraints and a reference stabiliser: this bit.
    Forced(bool),
    Free,
}

#[derive(Default)]
pub(crate) struct Cons {
    /// Words of half a row.
    w: usize,
    /// Slot c at `[c * 2w ..][.. 2w]`: its `b`, then its `a`.
    rows: Vec<u64>,
    /// Each slot's power of i.
    e: Vec<u8>,
    shot: Vec<u32>,
    free: Vec<u32>,
    held: Vec<Vec<u32>>,
    pub live: usize,
    /// Per index, the slots with it in their `b` (`pb`) and in their `a` (`pa`): `kw` words each.
    kw: usize,
    pb: Vec<u64>,
    pa: Vec<u64>,
    /// Its pivot: an index of its `b` that no other constraint of its shot holds, so `reduce` needs no
    /// echelon form.
    pv: Vec<u32>,
    // scratch
    v: Vec<u64>,
    t: Vec<u64>,
    hit: Vec<u32>,
    acc: Vec<u64>,
}

#[inline]
fn bit(words: &[u64], i: u32) -> bool {
    (words[(i >> 6) as usize] >> (i & 63)) & 1 == 1
}

impl Cons {
    pub fn start(&mut self, n: usize, shots: usize) {
        self.w = n.div_ceil(64).max(1);
        self.kw = self.kw.max(1);
        self.rows.clear();
        self.e.clear();
        self.pv.clear();
        self.shot.clear();
        self.free.clear();
        self.held.resize_with(shots.max(self.held.len()), Vec::new);
        self.held.iter_mut().for_each(Vec::clear);
        self.live = 0;
        for planes in [&mut self.pb, &mut self.pa] {
            planes.clear();
            planes.resize(n * self.kw, 0);
        }
        self.v.resize(2 * self.w, 0);
        self.t.resize(2 * self.w, 0);
    }

    #[inline]
    pub fn holds(&self, s: usize) -> bool {
        !self.held[s].is_empty()
    }

    /// No live constraint of shot `s` anticommutes with `z`, so a reference stabiliser `z` keeps its value.
    pub fn quiet(&self, s: usize, z: Z) -> bool {
        self.held.get(s).is_none_or(|list| list.iter().all(|&c| !self.anti(c, z)))
    }

    fn row(&self, c: u32) -> &[u64] {
        &self.rows[c as usize * 2 * self.w..][..2 * self.w]
    }

    #[inline]
    fn anti(&self, c: u32, z: Z) -> bool {
        let (b, a) = self.row(c).split_at(self.w);
        z.a.iter().fold(false, |p, &i| p ^ bit(b, i)) ^ z.b.iter().fold(false, |p, &i| p ^ bit(a, i))
    }

    fn flip(&mut self, c: u32, row: &[u64]) {
        let (w, kw, at, bit) = (self.w, self.kw, (c >> 6) as usize, 1u64 << (c & 63));
        for (planes, half) in [(&mut self.pb, &row[..w]), (&mut self.pa, &row[w..])] {
            for i in ones(half) {
                planes[i as usize * kw + at] ^= bit;
            }
        }
    }

    fn times(&mut self, c: u32, src: &[u64], e: u8) {
        let w = self.w;
        let sign = mul(&mut self.rows[c as usize * 2 * w..][..2 * w], src, w);
        self.e[c as usize] = (self.e[c as usize] + e + 2 * sign) & 3;
        self.flip(c, src);
    }

    fn load(&mut self, z: Z) {
        self.v.fill(0);
        for (half, idx) in [(0, z.b), (self.w, z.a)] {
            for &i in idx {
                self.v[half + (i >> 6) as usize] |= 1u64 << (i & 63);
            }
        }
    }

    /// Shot `s`'s reset fired where Z was random; `x` is the frame's X bit after it, so `(-1)^x Z` holds
    /// on the reference under the frame.
    pub fn add(&mut self, s: usize, z: Z, x: bool) {
        let (w, n) = (self.w, self.pb.len() / self.kw);
        let c = self.free.pop().unwrap_or(self.e.len() as u32);
        if c as usize == self.e.len() {
            self.rows.resize(self.rows.len() + 2 * w, 0);
            self.e.push(0);
            self.pv.push(0);
            self.shot.push(0);
            if c as usize == self.kw * 64 {
                for planes in [&mut self.pb, &mut self.pa] {
                    let old = std::mem::replace(planes, vec![0; 2 * n * self.kw]);
                    for (to, from) in planes.chunks_exact_mut(2 * self.kw).zip(old.chunks_exact(self.kw)) {
                        to[..self.kw].copy_from_slice(from);
                    }
                }
                self.kw *= 2;
            }
        }
        // kept reduced: times the constraints whose pivots it holds, then its pivot cleared from the others
        let mut list = std::mem::take(&mut self.held[s]);
        let (_, e) = self.reduce(&list, z);
        let (v, e) = (std::mem::take(&mut self.v), (e + 2 * x as u8) & 3);
        let p = ones(&v[..w]).next().expect("a new constraint is independent of its shot's");
        for &o in &list {
            if bit(self.row(o), p) {
                self.times(o, &v, e);
            }
        }
        self.rows[c as usize * 2 * w..][..2 * w].copy_from_slice(&v);
        self.flip(c, &v);
        self.v = v;
        (self.e[c as usize], self.pv[c as usize], self.shot[c as usize]) = (e, p, s as u32);
        list.push(c);
        self.held[s] = list;
        self.live += 1;
    }

    fn end(&mut self, c: u32) {
        let w = self.w;
        self.t.copy_from_slice(&self.rows[c as usize * 2 * w..][..2 * w]);
        let t = std::mem::take(&mut self.t);
        self.flip(c, &t);
        self.t = t;
        self.free.push(c);
        self.live -= 1;
    }

    /// A reference stabiliser commuting with every constraint of `list` but not with a `b` whose reduction
    /// left index `i`: s_i times the pivots' stabilisers of the constraints holding `i`.
    fn star(&self, list: &[u32], i: u32, g: &mut [u64]) {
        let w = self.w;
        g.fill(0);
        g[w + (i >> 6) as usize] |= 1u64 << (i & 63);
        for &c in list {
            if bit(self.row(c), i) {
                let p = self.pv[c as usize];
                g[w + (p >> 6) as usize] ^= 1u64 << (p & 63);
            }
        }
    }

    /// Gauss-Jordan over shot `s`'s constraints after `turn` changed some `b`.
    fn rereduce(&mut self, s: usize) {
        let w = self.w;
        let list = std::mem::take(&mut self.held[s]);
        let mut r = std::mem::take(&mut self.t);
        for (j, &c) in list.iter().enumerate() {
            for &o in &list[..j] {
                if bit(self.row(c), self.pv[o as usize]) {
                    r.copy_from_slice(self.row(o));
                    self.times(c, &r, self.e[o as usize]);
                }
            }
            let p = ones(&self.row(c)[..w]).next().expect("the constraints of a shot are independent");
            self.pv[c as usize] = p;
            for &o in &list[..j] {
                if bit(self.row(o), p) {
                    r.copy_from_slice(self.row(c));
                    self.times(o, &r, self.e[c as usize]);
                }
            }
        }
        self.t = r;
        self.held[s] = list;
    }

    /// What shot `s`'s constraints say of measuring `z`, by the circuit (`measured`) or by a reset; the
    /// constraints stay over the basis before it.
    pub fn meet(&mut self, s: usize, z: Z, measured: bool) -> Verdict {
        let mut list = std::mem::take(&mut self.held[s]);
        let mut hit = std::mem::take(&mut self.hit);
        hit.clear();
        hit.extend((0..list.len() as u32).filter(|&j| self.anti(list[j as usize], z)));
        let mut verdict = Verdict::Fixed;
        // random in the reference; a coin in the shot too unless `b` is a sum of the constraints' `b`,
        // never so when one of its indices is in none of them
        let far = |me: &Self| z.b.iter().any(|&i| !list.iter().any(|&c| bit(me.row(c), i)));
        if !z.b.is_empty() {
            verdict = Verdict::Free;
            if !far(self) || !hit.is_empty() {
                let (left, e) = self.reduce(&list, z);
                if let Some(i) = left {
                    // no relation: the constraints in the way are moved off Z by a stabiliser commuting with all (`star`)
                    if !hit.is_empty() {
                        let mut star = std::mem::take(&mut self.t);
                        self.star(&list, i, &mut star);
                        for &j in &hit {
                            self.times(list[j as usize], &star, 0);
                        }
                        self.t = star;
                    }
                    (self.held[s], self.hit) = (list, hit);
                    return Verdict::Free;
                }
                // Z = (those constraints) * (a reference stabiliser of sign e / 2) if they commute with it; else one dies below
                if e & 1 == 0 {
                    verdict = Verdict::Forced(e & 2 != 0);
                }
            }
        }
        if let Some((&first, rest)) = hit.split_first() {
            // random in the shot: one constraint in the way dies, with no coin, as the frame holds its reset's Z coin
            let c = list.remove(first as usize);
            let mut t = std::mem::take(&mut self.t);
            t.copy_from_slice(self.row(c));
            for &j in rest {
                self.times(list[j as usize - 1], &t, self.e[c as usize]);
            }
            self.t = t;
            self.end(c);
        }
        if measured && matches!(verdict, Verdict::Forced(_)) {
            // Z is now a reference stabiliser, so one constraint that made it is redundant
            self.load(z);
            let j = list.iter().position(|&c| bit(&self.v, self.pv[c as usize])).expect("a forced measurement leaves the constraints that made it");
            let c = list.remove(j);
            self.end(c);
        }
        (self.held[s], self.hit) = (list, hit);
        verdict
    }

    /// `z` times the constraints whose pivots it holds, in `self.v`: the first `b` index left (None: `z` is
    /// those constraints times a reference stabiliser) and the power of i.
    fn reduce(&mut self, list: &[u32], z: Z) -> (Option<u32>, u8) {
        let w = self.w;
        self.load(z);
        let (mut v, mut e) = (std::mem::take(&mut self.v), z.e);
        for &c in list {
            if bit(&v, self.pv[c as usize]) {
                e = (e + self.e[c as usize] + 2 * mul(&mut v, &self.rows[c as usize * 2 * w..][..2 * w], w)) & 3;
            }
        }
        let left = ones(&v[..w]).next();
        self.v = v;
        (left, e)
    }

    /// As `meet`, touching nothing.
    pub fn read(&mut self, s: usize, z: Z) -> Verdict {
        let list = std::mem::take(&mut self.held[s]);
        let out = if list.iter().any(|&c| self.anti(c, z)) {
            Verdict::Free
        } else if z.b.is_empty() {
            Verdict::Fixed
        } else if list.is_empty() || z.b.iter().any(|&i| !list.iter().any(|&c| bit(self.row(c), i))) {
            Verdict::Free
        } else {
            match self.reduce(&list, z) {
                (Some(_), _) => Verdict::Free,
                (None, e) => Verdict::Forced(e & 2 != 0),
            }
        };
        self.held[s] = list;
        out
    }

    /// A quarter turn U about `z` = P in shot `s` alone: U Q U^dag = i^turn P Q for Q anticommuting with P
    /// (turn 3: S, or H S H about X; turn 1: their inverses). The shot goes onto h = i^turn P g0 = U g0 U^dag,
    /// g0 a shot stabiliser anticommuting with P; with none, P is fixed and the turn is a phase. Since
    /// P sigma P = h sigma h, (F P, -h) is (F, h). Returns whether the caller puts P on the frame.
    pub fn kick(&mut self, s: usize, z: Z, turn: u8, gauge: bool) -> Option<bool> {
        let w = self.w;
        let list = std::mem::take(&mut self.held[s]);
        let mut g = vec![0u64; 2 * w];
        let ge;
        let hit = list.iter().find(|&&c| self.anti(c, z)).copied();
        let list_hit = hit.is_some();
        if let Some(c) = hit {
            g.copy_from_slice(self.row(c));
            ge = self.e[c as usize];
        } else {
            if z.b.is_empty() {
                self.held[s] = list;
                return None;
            }
            let i = match self.reduce(&list, z) {
                (Some(i), _) => i,
                (None, _) => {
                    self.held[s] = list;
                    return None;
                }
            };
            self.star(&list, i, &mut g);
            ge = 0;
        }
        self.held[s] = list;
        self.load(z);
        let mut v = std::mem::take(&mut self.v);
        let e = (z.e + ge + 2 * mul(&mut v, &g, w) + turn) & 3;
        let (hb, ha): (Vec<u32>, Vec<u32>) = (ones(&v[..w]).collect(), ones(&v[w..]).collect());
        self.v = v;
        let h = Z { b: &hb, a: &ha, e };
        if ge == 0 && !list_hit {
            // g0 a reference stabiliser: h is hit by nothing and its `b` leaves index i, so `meet` would say Free
            self.add(s, h, gauge);
            return Some(gauge);
        }
        match self.meet(s, h, false) {
            Verdict::Free => {
                self.add(s, h, gauge);
                Some(gauge)
            }
            Verdict::Fixed => Some(h.e & 2 != 0),
            Verdict::Forced(one) => Some(one),
        }
    }

    /// Before projecting shot `s` on `z` with outcome `want`: if a constraint in the way would die and fix `z`
    /// at the other value, its row, for the caller to put on the frame first (the same state).
    pub fn steer(&mut self, s: usize, z: Z, fa: bool, want: bool) -> Option<Vec<u64>> {
        let list = std::mem::take(&mut self.held[s]);
        let first = list.iter().position(|&c| self.anti(c, z));
        let v = match first {
            None => None,
            Some(_) if z.b.is_empty() => Some(z.e & 2 != 0),
            Some(_) => match self.reduce(&list, z) {
                (None, e) if e & 1 == 0 => Some(e & 2 != 0),
                _ => None,
            },
        };
        let out = match (v, first) {
            (Some(v), Some(h)) if v ^ fa != want => Some(self.row(list[h]).to_vec()),
            _ => None,
        };
        self.held[s] = list;
        out
    }

    /// Shots with a constraint a measurement of `z` may touch: one anticommuting with it, or, for an outcome
    /// random in the reference, one holding `pivot` in its `b`.
    pub fn touched(&mut self, z: Z, pivot: Option<u32>, out: &mut Vec<u32>) {
        let (kw, used) = (self.kw, self.e.len().div_ceil(64));
        self.acc.clear();
        self.acc.resize(used, 0);
        for (planes, idx) in [(&self.pb, z.a), (&self.pa, z.b)] {
            for &i in idx {
                self.acc.iter_mut().zip(&planes[i as usize * kw..]).for_each(|(x, &y)| *x ^= y);
            }
        }
        if let Some(p) = pivot {
            self.acc.iter_mut().zip(&self.pb[p as usize * kw..]).for_each(|(x, &y)| *x |= y);
        }
        out.clear();
        out.extend(ones(&self.acc).map(|c| self.shot[c as usize]));
        out.sort_unstable();
        out.dedup();
    }

    /// The circuit measured `z` with random outcome `one`, replacing stabiliser `pivot`: a constraint holding
    /// `pivot` in its `b` is multiplied by Z, its sign turned in the shots whose `coin` kicked.
    pub fn turn<const W: usize>(&mut self, z: Z, pivot: u32, one: bool, coin: &Plane<W>) {
        let used = self.e.len().div_ceil(64);
        self.acc.clear();
        self.acc.extend_from_slice(&self.pb[pivot as usize * self.kw..][..used]);
        if self.acc.iter().all(|&x| x == 0) {
            return;
        }
        self.load(z);
        let (v, acc) = (std::mem::take(&mut self.v), std::mem::take(&mut self.acc));
        let mut shots = Vec::new();
        for c in ones(&acc) {
            let s = self.shot[c as usize] as usize;
            let kick = (coin[s >> 6] >> (s & 63)) as u8 & 1;
            self.times(c, &v, z.e + 2 * (one as u8 + kick));
            shots.push(s);
        }
        (self.v, self.acc) = (v, acc);
        shots.sort_unstable();
        shots.dedup();
        for s in shots {
            self.rereduce(s);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn z<'a>(b: &'a [u32], a: &'a [u32], e: u8) -> Z<'a> {
        Z { b, a, e }
    }

    fn cons(n: usize) -> Cons {
        let mut c = Cons::default();
        c.start(n, 4);
        c
    }

    // Two qubits in |+>|+>: the stabilisers are s_0 = X_0, s_1 = X_1, their destabilisers d_i = Z_i,
    // so Z_q is the row (b = {q}, a = {}).
    #[test]
    fn a_second_reset_of_the_same_z_is_forced() {
        let mut c = cons(2);
        // +Z_0 under an X bit of 1 is -Z_0
        c.add(0, z(&[0], &[], 0), true);
        assert!(c.holds(0) && c.live == 1);
        assert_eq!(c.meet(0, z(&[0], &[], 0), false), Verdict::Forced(true));
        assert_eq!(c.meet(0, z(&[1], &[], 0), false), Verdict::Free);
        assert!(!c.holds(1));
        assert_eq!(c.live, 1);
    }

    #[test]
    fn a_measurement_that_anticommutes_ends_a_constraint() {
        let mut c = cons(2);
        c.add(0, z(&[0], &[], 0), false);
        let mut shots = Vec::new();
        // X_0 = s_0: fixed in the reference, anticommutes with the constraint
        c.touched(z(&[], &[0], 0), None, &mut shots);
        assert_eq!(shots, [0]);
        assert_eq!(c.meet(0, z(&[], &[0], 0), true), Verdict::Fixed);
        assert!(!c.holds(0) && c.live == 0);
        c.touched(z(&[], &[0], 0), None, &mut shots);
        assert!(shots.is_empty());
    }

    #[test]
    fn two_constraints_force_their_product() {
        let mut c = cons(3);
        // -Z_0 and +Z_1 held; Z_0 Z_1 s_2 = the row (b = {0, 1}, a = {2}) reads -1
        c.add(0, z(&[0], &[], 0), true);
        c.add(0, z(&[1], &[], 0), false);
        assert_eq!(c.meet(0, z(&[0, 1], &[2], 0), false), Verdict::Forced(true));
        assert_eq!(c.meet(0, z(&[0, 1], &[2], 2), false), Verdict::Forced(false));
        let mut shots = Vec::new();
        c.touched(z(&[0, 1], &[2], 0), Some(0), &mut shots);
        assert_eq!(shots, [0]);
        assert_eq!(c.meet(0, z(&[0, 1], &[2], 0), true), Verdict::Forced(true));
        assert_eq!(c.live, 1);
    }

    // Z_0, Z_1 known, X_0 X_1 measured: each alone is forgotten, their product is not (rare in random circuits)
    #[test]
    fn a_joint_death_leaves_the_product() {
        let mut c = cons(2);
        c.add(0, z(&[0], &[], 0), true);
        c.add(0, z(&[1], &[], 0), false);
        let mut shots = Vec::new();
        c.touched(z(&[], &[0, 1], 0), None, &mut shots);
        assert_eq!(shots, [0]);
        assert_eq!(c.meet(0, z(&[], &[0, 1], 0), true), Verdict::Fixed);
        assert_eq!(c.live, 1);
        // -Z_0 times +Z_1 reads -1; Z_0 and Z_1 alone are coins
        assert_eq!(c.meet(0, z(&[0, 1], &[], 0), false), Verdict::Forced(true));
        assert_eq!(c.meet(0, z(&[0], &[], 0), false), Verdict::Free);
    }

    #[test]
    fn a_constraint_in_the_way_of_a_free_z_is_moved_off_it() {
        let mut c = cons(2);
        // constraint X_1 Z_0 = (b = {0}, a = {1}); Z_1 anticommutes with it and is free, and s_1 moves it to Z_0
        c.add(0, z(&[0], &[1], 0), false);
        assert_eq!(c.meet(0, z(&[1], &[], 0), false), Verdict::Free);
        assert_eq!(c.live, 1);
        assert_eq!(c.meet(0, z(&[0], &[], 0), false), Verdict::Forced(false));
    }

    #[test]
    fn a_kick_turns_the_sign_and_the_basis() {
        let mut c = cons(2);
        // +Z_0 in shots 0 and 1; the circuit measures b = {0, 1} (pivot 0, the reference reads 1); shot 1 is kicked
        for s in 0..2 {
            c.add(s, z(&[0], &[], 0), false);
        }
        let m = z(&[0, 1], &[], 0);
        let mut shots = Vec::new();
        c.touched(m, Some(0), &mut shots);
        assert_eq!(shots, [0, 1]);
        for s in 0..2 {
            assert_eq!(c.meet(s, m, true), Verdict::Free);
        }
        let mut coin = [0u64; 16];
        coin[0] = 0b10;
        c.turn(m, 0, true, &coin);
        // over the new basis the constraint is b = {1}, sign -1 (the outcome) or +1 (the outcome and the kick)
        assert_eq!(c.meet(0, z(&[1], &[], 0), false), Verdict::Forced(true));
        assert_eq!(c.meet(1, z(&[1], &[], 0), false), Verdict::Forced(false));
    }

    #[test]
    fn slots_are_used_again_and_the_planes_grow() {
        let mut c = cons(70);
        let mut shots = Vec::new();
        for round in 0..3 {
            for s in 0..4 {
                for i in 0..40u32 {
                    c.add(s, z(&[i + 30 * (s as u32 & 1)], &[], 0), false);
                }
            }
            assert_eq!(c.live, 160);
            assert!(c.e.len() == 160 && c.kw >= 3, "round {round}");
            // index 69 is in shots 1 and 3 only; s_69 measured ends it there
            c.touched(z(&[], &[69], 0), None, &mut shots);
            assert_eq!(shots, [1, 3]);
            for s in 0..4 {
                for i in 0..40u32 {
                    assert_eq!(c.meet(s, z(&[], &[i + 30 * (s as u32 & 1)], 0), true), Verdict::Fixed);
                }
            }
            assert_eq!(c.live, 0);
            assert!(c.pb.iter().chain(&c.pa).all(|&x| x == 0));
        }
    }
}
