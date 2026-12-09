//! Product-sum BP on `L` shots at once, one per SIMD lane, with bits independent of machine, lane and neighbours.
//! Messages are tanh(m / 2) of ldpc's: x = tanh(c2b / 2), th = tanh(b2c / 2) = (D - N) / (D + N), with
//! N = p prod (1 - x) and D = (1 - p) prod (1 + x) over the column's other checks (N / D = e^-b2c).
//! A column of 19 or more checks can underflow N or D (1 - x >= 2^-53); circuit-level columns are far shorter.
use std::ops::{Add, BitAnd, BitOr, BitXor, Div, Mul, Sub};

use crate::Graph;

/// 8 doubles fill an AVX-512 register (two AVX2, four NEON).
pub(crate) const L: usize = 8;
const IDLE: usize = usize::MAX;
/// Message hashes kept per lane, direct-mapped by a hash's top 9 bits.
const SLOTS: usize = 512;

#[derive(Clone, Copy, Default)]
#[repr(C, align(64))]
struct F([f64; L]);
#[derive(Clone, Copy, Default)]
#[repr(C, align(64))]
struct U([u64; L]);

macro_rules! lanewise {
    ($t:ident, $op:ident, $f:ident, $e:expr) => {
        impl $op for $t {
            type Output = $t;
            #[inline(always)]
            fn $f(self, o: $t) -> $t {
                let mut r = self.0;
                for l in 0..L {
                    r[l] = $e(self.0[l], o.0[l]);
                }
                $t(r)
            }
        }
    };
}
lanewise!(F, Mul, mul, |a: f64, b: f64| a * b);
lanewise!(F, Div, div, |a: f64, b: f64| a / b);
lanewise!(F, Add, add, |a: f64, b: f64| a + b);
lanewise!(F, Sub, sub, |a: f64, b: f64| a - b);
lanewise!(U, Add, add, |a: u64, b: u64| a.wrapping_add(b));
lanewise!(U, BitXor, bitxor, |a: u64, b: u64| a ^ b);
lanewise!(U, BitOr, bitor, |a: u64, b: u64| a | b);
lanewise!(U, BitAnd, bitand, |a: u64, b: u64| a & b);

impl F {
    #[inline(always)]
    fn splat(x: f64) -> F {
        F([x; L])
    }

    #[inline(always)]
    fn bits(self) -> U {
        let mut r = [0; L];
        for l in 0..L {
            r[l] = self.0[l].to_bits();
        }
        U(r)
    }

    #[inline(always)]
    fn of(u: U) -> F {
        let mut r = [0.0; L];
        for l in 0..L {
            r[l] = f64::from_bits(u.0[l]);
        }
        F(r)
    }

    #[inline(always)]
    fn ge(self, o: F) -> U {
        let mut r = [0; L];
        for l in 0..L {
            r[l] = (self.0[l] >= o.0[l]) as u64;
        }
        U(r)
    }

    #[inline(always)]
    fn gt(self, o: F) -> U {
        let mut r = [0; L];
        for l in 0..L {
            r[l] = (self.0[l] > o.0[l]) as u64;
        }
        U(r)
    }
}

impl U {
    #[inline(always)]
    fn shl(self, s: u32) -> U {
        let mut r = self.0;
        for x in r.iter_mut() {
            *x <<= s;
        }
        U(r)
    }
}

#[derive(Clone)]
struct Lane {
    shot: usize,
    it: usize,
    skipped: bool,
    /// Hash and iteration at the last mark (iterations 15, 31, 63, ...: Brent's).
    mark: (u64, usize),
    /// (iteration at which to compare the messages with `snap`, period).
    pend: Option<(usize, usize)>,
    seen: Vec<(u64, usize)>,
}

#[derive(Default)]
pub(crate) struct Lanes {
    /// Per edge, row-major: the check's x, the column's th.
    x: Vec<F>,
    th: Vec<F>,
    snap: Vec<F>,
    /// A row's prefix products; a column's 1 - x, 1 + x and prefix products of each.
    pre: Vec<F>,
    col: [Vec<F>; 4],
    /// Per check: 1 in a lane whose syndrome bit is 1; the parity of the decision.
    odd: Vec<U>,
    par: Vec<U>,
    row: Vec<u32>,
    lane: Vec<Lane>,
}

impl Graph {
    pub(crate) fn lanes(&self) -> Lanes {
        let (nnz, n, m) = (self.edge_col.len(), self.cols.len(), self.m);
        let cdeg = (0..n).map(|j| self.col(j).len()).max().unwrap_or(0).max(1);
        let mut row = vec![0u32; nnz];
        for i in 0..m {
            let (lo, hi) = self.edges(i);
            row[lo..hi].fill(i as u32);
        }
        let idle = Lane { shot: IDLE, it: 0, skipped: false, mark: (0, IDLE), pend: None, seen: vec![(0, IDLE); SLOTS] };
        Lanes {
            x: vec![F::default(); nnz],
            th: vec![F::default(); nnz],
            snap: vec![F::default(); nnz],
            pre: vec![F::default(); self.degree.max(1)],
            col: std::array::from_fn(|_| vec![F::default(); cdeg]),
            odd: vec![U::default(); m],
            par: vec![U::default(); m],
            row,
            lane: vec![idle; L],
        }
    }

    /// Product-sum BP on shot k = `fired[ptr[k]..ptr[k + 1]]`, L at a time; a hashed cycle is confirmed before a skip.
    pub(crate) fn bp_lanes(&self, w: &mut Lanes, fired: &[u32], ptr: &[usize], stop: bool, mut done: impl FnMut(usize, bool, &Lanes, usize)) {
        let count = ptr.len() - 1;
        let mut next = 0;
        for l in 0..L {
            w.lane[l].shot = IDLE;
            if next < count {
                self.load(w, l, next, &fired[ptr[next]..ptr[next + 1]]);
                next += 1;
            }
        }
        while w.lane.iter().any(|x| x.shot != IDLE) {
            let (diff, hash) = self.checks(w);
            let bad = self.columns(w);
            for l in 0..L {
                if w.lane[l].shot == IDLE {
                    continue;
                }
                let ok = bad.0[l] == 0;
                if self.step(w, l, ok, diff.0[l] == 0, hash[l], stop) {
                    done(w.lane[l].shot, ok, w, l);
                    w.lane[l].shot = IDLE;
                    if next < count {
                        self.load(w, l, next, &fired[ptr[next]..ptr[next + 1]]);
                        next += 1;
                    }
                }
            }
        }
    }

    fn load(&self, w: &mut Lanes, l: usize, shot: usize, fired: &[u32]) {
        for (th, &j) in w.th.iter_mut().zip(&self.edge_col) {
            th.0[l] = self.th0[j as usize];
        }
        w.odd.iter_mut().for_each(|o| o.0[l] = 0);
        fired.iter().for_each(|&d| w.odd[d as usize].0[l] = 1);
        let x = &mut w.lane[l];
        (x.shot, x.it, x.skipped, x.mark, x.pend) = (shot, 0, false, (0, IDLE), None);
        x.seen.fill((0, IDLE));
    }

    /// Products in ldpc's order; per lane, nonzero when any message changed, and a hash of the messages.
    fn checks(&self, w: &mut Lanes) -> (U, [u64; L]) {
        let (mut diff, mut h1, mut h2) = (U::default(), U::default(), U::default());
        for i in 0..self.m {
            let (lo, hi) = self.edges(i);
            let sign = w.odd[i].shl(63);
            let (th, x, pre) = (&w.th[lo..hi], &mut w.x[lo..hi], &mut w.pre[..hi - lo]);
            let mut t = F::splat(1.0);
            for k in 0..th.len() {
                pre[k] = t;
                t = t * th[k];
            }
            let mut t = F::splat(1.0);
            for k in (0..th.len()).rev() {
                let bits = (pre[k] * t).bits() ^ sign;
                diff = diff | (bits ^ x[k].bits());
                h1 = h1 + bits;
                h2 = h2 + h1;
                x[k] = F::of(bits);
                t = t * th[k];
            }
        }
        let mut h = [0u64; L];
        for l in 0..L {
            h[l] = h2.0[l] ^ h1.0[l].rotate_left(32);
        }
        (diff, h)
    }

    /// Decision N >= D (llr <= 0; not when both are 0, where llr is NaN); per lane, nonzero on a syndrome miss.
    fn columns(&self, w: &mut Lanes) -> U {
        w.par.fill(U::default());
        let (one, zero) = (F::splat(1.0), F::splat(0.0));
        let Lanes { x, th, col: [a, b, pn, pd], par, row, odd, .. } = w;
        for j in 0..self.cols.len() {
            let edges = self.col(j);
            let (mut n, mut d) = (F::splat(self.p[j]), F::splat(1.0 - self.p[j]));
            for (k, &e) in edges.iter().enumerate() {
                pn[k] = n;
                pd[k] = d;
                a[k] = one - x[e as usize];
                b[k] = one + x[e as usize];
                n = n * a[k];
                d = d * b[k];
            }
            let dec = n.ge(d) & (n + d).gt(zero);
            let (mut sn, mut sd) = (one, one);
            for (k, &e) in edges.iter().enumerate().rev() {
                let r = &mut par[row[e as usize] as usize];
                *r = *r ^ dec;
                let (n, d) = (pn[k] * sn, pd[k] * sd);
                th[e as usize] = (d - n) / (d + n);
                sn = sn * a[k];
                sd = sd * b[k];
            }
        }
        par.iter().zip(odd.iter()).fold(U::default(), |acc, (&p, &o)| acc | (p ^ o))
    }

    /// True when lane `l` is done (`bp_min_sum`'s exits and cycle skip).
    fn step(&self, w: &mut Lanes, l: usize, ok: bool, same: bool, h: u64, stop: bool) -> bool {
        let Lanes { x: msg, snap, lane, .. } = w;
        let x = &mut lane[l];
        let it = x.it;
        if (ok && stop) || (same && it > 0) {
            return true;
        }
        if !x.skipped {
            match x.pend {
                Some((at, period)) if at == it => {
                    // the messages repeat those of `period` iterations ago: so does every later iteration
                    if msg.iter().zip(snap.iter()).all(|(a, b)| a.0[l].to_bits() == b.0[l].to_bits()) {
                        #[cfg(test)]
                        crate::SKIPS.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
                        x.it += (self.max_iter - 1 - it) / period * period;
                        x.skipped = true;
                    }
                    x.pend = None;
                }
                Some(_) => {}
                None => {
                    // a repeated hash may be a cycle: copy the messages, recheck a period later
                    let slot = (h >> 55) as usize;
                    let (sh, si) = x.seen[slot];
                    let back = if si != IDLE && sh == h { si } else if x.mark.1 != IDLE && x.mark.0 == h { x.mark.1 } else { IDLE };
                    if back != IDLE {
                        msg.iter().zip(snap.iter_mut()).for_each(|(a, b)| b.0[l] = a.0[l]);
                        x.pend = Some((2 * it - back, it - back));
                    }
                    x.seen[slot] = (h, it);
                }
            }
            if !x.skipped && it >= 15 && (it + 1).is_power_of_two() {
                x.mark = (h, it);
            }
        }
        x.it += 1;
        x.it >= self.max_iter
    }

    /// Log-ratios ln(D / N) and decisions from the last check messages, products in `columns`' order.
    pub(crate) fn read_lane(&self, w: &Lanes, l: usize, llr: &mut [f64], dec: &mut [u8]) {
        for j in 0..self.cols.len() {
            let (mut n, mut d) = (self.p[j], 1.0 - self.p[j]);
            for &e in self.col(j) {
                n *= 1.0 - w.x[e as usize].0[l];
                d *= 1.0 + w.x[e as usize].0[l];
            }
            llr[j] = -(n / d).ln();
            dec[j] = (n >= d && n + d > 0.0) as u8;
        }
    }
}
