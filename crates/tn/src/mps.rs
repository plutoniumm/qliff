//! `Tn`: the sweep with the state a mixed-canonical matrix product state, its bonds cut to `max_bond`.
//! A fired detector's parity-1 half is scaled by 2^boost (its prior log2 odds against firing), so the
//! cuts and rounding see the half the shot keeps at about the size of the half it drops.
use crate::{finish, position, pow2, rescale, unscale, Sweep};
use qliff_core::error::invalid;
use qliff_core::{BitMat, BitRows, Decoded, Decoder, Dem, Result};
use rayon::prelude::*;
use std::sync::{Arc, Mutex};

/// No detector: the site is an observable's.
pub(crate) const NONE: u32 = u32::MAX;
/// Most a boosted branch may rise over its source, log2: at most 2^26 ulps, half of f64's 52 bits.
const HEADROOM: f64 = 26.0;

pub(crate) enum Op {
    /// A site opens at this position, in state 0.
    Open(usize),
    /// (1 - p) + p X on these positions (ascending), each with its detector (NONE: an observable).
    Flip(Vec<(usize, u32)>, f64),
    /// The site at this position is detector `.1`, pinned to its syndrome bit.
    Pin(usize, u32),
}

/// One site: `a[(i * 2 + s) * r + j]`, left bond i < l, bit s, right bond j < r.
#[derive(Clone)]
pub(crate) struct Site {
    l: usize,
    r: usize,
    a: Vec<V>,
}

/// Approximate maximum likelihood, the state a matrix product state truncated at `max_bond`.
pub struct Tn {
    pub(crate) n_obs: usize,
    pub(crate) dead: Vec<bool>,
    /// Per detector: log2 of the scale on its parity-1 half in a shot that fires it.
    pub(crate) boost: Vec<i32>,
    pub(crate) ops: Vec<Op>,
    /// The observable on each site left at the end, left to right.
    pub(crate) out: Vec<u32>,
    /// Per detector its place in the order the sweep first reads bits (u32::MAX: never read).
    place: Vec<u32>,
    /// Per place, its detector and the op that first reads its bit.
    reads: Vec<(u32, usize)>,
    pub max_bond: u32,
    #[cfg(all(feature = "gpu", not(target_os = "macos")))]
    pub(crate) gpu: std::sync::OnceLock<Option<crate::gpu::Plan>>,
}

impl Tn {
    pub fn new(dem: &Dem, max_bond: u32) -> Result<Self> {
        if max_bond == 0 {
            return invalid("max_bond", "be at least 1", max_bond);
        }
        let s = Sweep::new(dem)?;
        let (no, n) = (s.n_obs, s.n_obs + s.dead.len());
        let mut inc = vec![Vec::new(); n];
        // per detector P(even) - P(odd) under the prior: the product of 1 - 2p over its mechanisms
        let mut bias = vec![1.0f64; s.dead.len()];
        for (t, st) in s.steps.iter().enumerate() {
            for &x in &st.items {
                inc[x as usize].push(t);
                if x as usize >= no {
                    bias[x as usize - no] *= 1.0 - 2.0 * st.p;
                }
            }
        }
        // prior log2 odds against firing, scaled so no mechanism lifts its branch past 2^HEADROOM
        let odds: Vec<f64> = bias
            .iter()
            .map(|&b| {
                let odd = (1.0 - b) / 2.0;
                if odd > 0.0 && odd < 0.5 {
                    ((1.0 - odd) / odd).log2()
                } else {
                    0.0
                }
            })
            .collect();
        let boost_at = |headroom: f64| -> Vec<i32> {
            let scale = s.steps.iter().fold(1.0f64, |a, st| {
                let lift: f64 = st.items.iter().filter(|&&x| x as usize >= no).map(|&x| odds[x as usize - no]).sum();
                if lift > 0.0 {
                    a.min((headroom - st.p.log2()) / lift)
                } else {
                    a
                }
            });
            // (1000: 2^k stays a normal f64)
            odds.iter().map(|&k| (k * scale).round().min(1000.0) as i32).collect()
        };
        let boost = boost_at(HEADROOM);
        let (mut sites, mut ops, mut pos) = (Vec::<u32>::new(), Vec::new(), vec![usize::MAX; n]);
        for st in &s.steps {
            for &x in &st.opens {
                // fewest open sites spanned by x's mechanisms (ties: leftmost): each is a bond doubled and cut
                sites.iter().enumerate().for_each(|(i, &y)| pos[y as usize] = i);
                let spans = |a: usize| -> usize {
                    inc[x as usize]
                        .iter()
                        .filter_map(|&m| {
                            let at = s.steps[m].items.iter().filter(|&&y| y != x && pos[y as usize] != usize::MAX);
                            let (lo, hi) = at.map(|&y| pos[y as usize] + (pos[y as usize] >= a) as usize).fold((a, a), |(l, h), q| (l.min(q), h.max(q)));
                            (hi > lo).then_some(hi - lo)
                        })
                        .sum()
                };
                let at = (0..=sites.len()).min_by_key(|&a| (spans(a), a)).unwrap_or(0);
                sites.insert(at, x);
                pos[x as usize] = 0;
                ops.push(Op::Open(at));
            }
            let mut at: Vec<(usize, u32)> =
                st.items.iter().map(|&x| (position(&sites, x), if (x as usize) < no { NONE } else { x - no as u32 })).collect();
            at.sort_unstable();
            ops.push(Op::Flip(at, st.p));
            for &x in &st.closes {
                let i = position(&sites, x);
                ops.push(Op::Pin(i, x - no as u32));
                sites.remove(i);
                pos[x as usize] = usize::MAX;
            }
        }
        // a detector's bit is first read by its first mechanism (the boost) or its pin
        let mut first = vec![usize::MAX; s.dead.len()];
        for (t, op) in ops.iter().enumerate() {
            let mut see = |d: u32| first[d as usize] = first[d as usize].min(t);
            match op {
                Op::Flip(on, _) => on.iter().filter(|o| o.1 != NONE).for_each(|o| see(o.1)),
                Op::Pin(_, d) => see(*d),
                Op::Open(_) => {}
            }
        }
        let mut by: Vec<u32> = (0..s.dead.len() as u32).filter(|&d| first[d as usize] != usize::MAX).collect();
        by.sort_by_key(|&d| (first[d as usize], d));
        let mut place = vec![u32::MAX; s.dead.len()];
        by.iter().enumerate().for_each(|(i, &d)| place[d as usize] = i as u32);
        let reads = by.iter().map(|&d| (d, first[d as usize])).collect();
        Ok(Tn {
            n_obs: no,
            dead: s.dead,
            boost,
            ops,
            out: sites,
            place,
            reads,
            max_bond,
            #[cfg(all(feature = "gpu", not(target_os = "macos")))]
            gpu: Default::default(),
        })
    }

    /// Every shot's class weights P(syndrome, class), shot-major, bit o of the class = observable o.
    pub fn weights(&self, rows: BitRows<'_>) -> Result<Vec<f64>> {
        if rows.bits != self.dead.len() {
            return invalid("syndromes", &format!("have {} detectors", self.dead.len()), rows.bits);
        }
        let k = 1usize << self.n_obs;
        let out = Mutex::new(vec![0.0; rows.rows * k]);
        self.each(rows, |r, w, e| {
            out.lock().unwrap()[r * k..(r + 1) * k].iter_mut().zip(w).for_each(|(o, &x)| *o = unscale(x, e));
        });
        Ok(out.into_inner().unwrap())
    }

    /// Per detector the op that first reads its bit (u32::MAX: none does), and the number of ops.
    pub fn reads(&self) -> (Vec<u32>, usize) {
        let first = self.place.iter().map(|&p| if p == u32::MAX { u32::MAX } else { self.reads[p as usize].1 as u32 }).collect();
        (first, self.ops.len())
    }
}

/// Shots swept in lockstep, one lane each (SIMD); bonds are zero-padded so lanes never part.
pub(crate) const B: usize = 8;
pub(crate) type V = [f64; B];
const ZERO: V = [0.0; B];

/// (1 - p) psi + p X psi on the sites `on` (position, detector); `boost(det)`: per shot log2 of the
/// scale on that detector's parity-1 half (X takes a 0 to a 1 times it, a 1 to a 0 over it).
fn flip(sites: &mut [Site], at: &mut usize, on: &[(usize, u32)], p: f64, chi: usize, boost: impl Fn(u32) -> [i32; B]) {
    let (lo, hi, q) = (on[0].0, on[on.len() - 1].0, 1.0 - p);
    let scale = |det: u32| {
        let k = boost(det);
        (k.map(pow2), k.map(|k| pow2(-k)))
    };
    centre_to(sites, at, lo);
    if lo == hi {
        let ((up, down), st) = (scale(on[0].1), &mut sites[lo]);
        for x in 0..st.l {
            for y in 0..st.r {
                let (i0, i1) = (x * 2 * st.r + y, (x * 2 + 1) * st.r + y);
                let (a0, a1) = (st.a[i0], st.a[i1]);
                for l in 0..B {
                    st.a[i0][l] = q * a0[l] + p * down[l] * a1[l];
                    st.a[i1][l] = q * a1[l] + p * up[l] * a0[l];
                }
            }
        }
        return;
    }
    let mut next = on.iter().peekable();
    for i in lo..=hi {
        let (l, r, a) = (sites[i].l, sites[i].r, &sites[i].a);
        let (f, up, down) = match next.next_if(|o| o.0 == i) {
            Some(o) => {
                let (u, d) = scale(o.1);
                (1, u, d)
            }
            None => (0, [1.0; B], [1.0; B]),
        };
        // first term in block (0, 0), second (X'd where it flips) in (1, 1); span ends one block wide outside
        let (nl, nr) = (if i == lo { l } else { 2 * l }, if i == hi { r } else { 2 * r });
        let (ol, or) = (nl - l, nr - r);
        let (w0, w1) = if i == lo { (q, p) } else { (1.0, 1.0) };
        let mut b = vec![ZERO; nl * 2 * nr];
        for x in 0..l {
            for s in 0..2 {
                let ws: V = if f == 0 { [w1; B] } else if s == 0 { up.map(|u| w1 * u) } else { down.map(|d| w1 * d) };
                for y in 0..r {
                    let v = a[(x * 2 + s) * r + y];
                    b[(x * 2 + s) * nr + y] = v.map(|v| w0 * v);
                    let o = &mut b[((ol + x) * 2 + (s ^ f)) * nr + or + y];
                    (0..B).for_each(|l| o[l] = ws[l] * v[l]);
                }
            }
        }
        sites[i] = Site { l: nl, r: nr, a: b };
    }
    for i in lo..hi {
        right(sites, i);
    }
    *at = hi;
    if let Some(j) = (lo..hi).find(|&j| sites[j].r > chi) {
        for i in (j + 1..=hi).rev() {
            if sites[i].l > chi {
                cut(sites, i, chi);
            } else {
                left(sites, i);
            }
        }
        *at = j;
    }
}

fn centre_to(sites: &mut [Site], at: &mut usize, to: usize) {
    while *at < to {
        right(sites, *at);
        *at += 1;
    }
    while *at > to {
        left(sites, *at);
        *at -= 1;
    }
}

/// The centre from site i to i + 1: site i (2l x r) = Q R, Q stays (left-orthonormal), R goes right.
fn right(sites: &mut [Site], i: usize) {
    let (m, n) = (2 * sites[i].l, sites[i].r);
    let a = &sites[i].a;
    let mut cols: Vec<V> = (0..n).flat_map(|j| (0..m).map(move |row| a[row * n + j])).collect();
    let (qt, r, k) = qr(m, n, &mut cols);
    let mut a = vec![ZERO; m * k];
    for (j, col) in qt.chunks(m).enumerate() {
        col.iter().enumerate().for_each(|(row, &x)| a[row * k + j] = x);
    }
    sites[i] = Site { l: m / 2, r: k, a };
    let (nr, a) = (sites[i + 1].r, mul(&r, &sites[i + 1].a, k, n, 2 * sites[i + 1].r));
    sites[i + 1] = Site { l: k, r: nr, a };
}

/// The centre from site i to i - 1: site i (l x 2r) = L Q, Q stays (right-orthonormal), L goes left.
fn left(sites: &mut [Site], i: usize) {
    let (m, n, r) = (sites[i].l, 2 * sites[i].r, sites[i].r);
    // its rows are the columns of its transpose, = Q R, so it is R^T Q^T
    let (qt, rr, k) = qr(n, m, &mut sites[i].a);
    sites[i] = Site { l: k, r, a: qt };
    let mut lt = vec![ZERO; m * k];
    for (j, row) in rr.chunks(m).enumerate() {
        row.iter().enumerate().for_each(|(c, &x)| lt[c * k + j] = x);
    }
    let (l, a) = (sites[i - 1].l, mul(&sites[i - 1].a, &lt, 2 * sites[i - 1].l, m, k));
    sites[i - 1] = Site { l, r: k, a };
}

/// The centre from site i to i - 1 by an SVD of site i (l x 2r) = U S V^T cut to `chi`: U S goes left.
fn cut(sites: &mut [Site], i: usize, chi: usize) {
    let (m, n, r) = (sites[i].l, 2 * sites[i].r, sites[i].r);
    let (vt, us, k) = trunc(m, n, &sites[i].a, chi);
    sites[i] = Site { l: k, r, a: vt };
    let (l, a) = (sites[i - 1].l, mul(&sites[i - 1].a, &us, 2 * sites[i - 1].l, m, k));
    sites[i - 1] = Site { l, r: k, a };
}

/// Householder QR of the len x n matrix with columns `v` (overwritten): `(qt, r, k)`, k = min(len, n),
/// `qt` Q's k columns one after another, `r` the k x n upper triangle.
fn qr(len: usize, n: usize, v: &mut [V]) -> (Vec<V>, Vec<V>, usize) {
    let k = len.min(n);
    let mut hs = vec![ZERO; k * len];
    for j in 0..k {
        let col = &v[j * len + j..(j + 1) * len];
        let (x0, norm) = (col[0], dot(col, col).map(f64::sqrt));
        let alpha: V = std::array::from_fn(|l| if x0[l] > 0.0 { -norm[l] } else { norm[l] });
        let h = &mut hs[j * len..(j + 1) * len];
        h[j..].copy_from_slice(col);
        (0..B).for_each(|l| h[j][l] -= alpha[l]);
        let hn = dot(&h[j..], &h[j..]);
        // nothing to rotate (a zero column): the reflection is the identity (h = 0)
        let inv = hn.map(|x| if x > 0.0 { 1.0 / x.sqrt() } else { 0.0 });
        h[j..].iter_mut().for_each(|x| (0..B).for_each(|l| x[l] *= inv[l]));
        v[j * len + j] = alpha;
        v[j * len + j + 1..(j + 1) * len].fill(ZERO);
        let h = &hs[j * len + j..(j + 1) * len];
        for col in v[(j + 1) * len..n * len].chunks_mut(len) {
            let d = dot(h, &col[j..]).map(|x| -2.0 * x);
            axpy(d, h, &mut col[j..]);
        }
    }
    let r = (0..k).flat_map(|j| (0..n).map(move |c| (j, c))).map(|(j, c)| if c >= j { v[c * len + j] } else { ZERO }).collect();
    // Q e_i = H_0 (H_1 (... H_i e_i)): H_j for j > i leaves e_i alone
    let mut qt = vec![ZERO; k * len];
    for (i, col) in qt.chunks_mut(len).enumerate() {
        col[i] = [1.0; B];
        for j in (0..=i).rev() {
            let h = &hs[j * len + j..(j + 1) * len];
            let d = dot(h, &col[j..]).map(|x| -2.0 * x);
            axpy(d, h, &mut col[j..]);
        }
    }
    (qt, r, k)
}

/// x . y, per lane; four running sums a lane, so the adds do not wait on each other.
fn dot(x: &[V], y: &[V]) -> V {
    let mut acc = [ZERO; 4];
    let (cx, cy) = (x.chunks_exact(4), y.chunks_exact(4));
    let (rx, ry) = (cx.remainder(), cy.remainder());
    for (a, b) in cx.zip(cy) {
        for t in 0..4 {
            (0..B).for_each(|l| acc[t][l] = mad(a[t][l], b[t][l], acc[t][l]));
        }
    }
    for (t, (a, b)) in rx.iter().zip(ry).enumerate() {
        (0..B).for_each(|l| acc[t][l] = mad(a[l], b[l], acc[t][l]));
    }
    std::array::from_fn(|l| (acc[0][l] + acc[2][l]) + (acc[1][l] + acc[3][l]))
}

fn axpy(s: V, x: &[V], y: &mut [V]) {
    for (y, x) in y.iter_mut().zip(x) {
        (0..B).for_each(|l| y[l] = mad(s[l], x[l], y[l]));
    }
}

/// Unfused, so every build gives the same weights (`mul_add` is a libm call on baseline x86-64).
#[inline(always)]
fn mad(a: f64, b: f64, c: f64) -> f64 {
    a * b + c
}

/// Row-major (m x k) times (k x n), per lane.
fn mul(a: &[V], b: &[V], m: usize, k: usize, n: usize) -> Vec<V> {
    let mut out = vec![ZERO; m * n];
    for (row, arow) in out.chunks_mut(n).zip(a.chunks(k)) {
        for (&x, brow) in arow.iter().zip(b.chunks(n)) {
            if x != ZERO {
                axpy(x, brow, row);
            }
        }
    }
    out
}

fn pair(x: &mut [V], len: usize, i: usize, j: usize) -> (&mut [V], &mut [V]) {
    let (lo, hi) = x.split_at_mut(j * len);
    (&mut lo[i * len..(i + 1) * len], &mut hi[..len])
}

/// Best rank-`chi` cut of each lane's row-major m x n `a` = U S V^T: `(vt, us, k)`, vt k x n rows of
/// V^T (descending), us = a V = U S, values below f64::EPSILON of the norm dropped.
/// Pivoted QR a Pi = Q R, then one-sided Jacobi on R's rows: J R = S Z^T, so V = Pi Z (Drmac and
/// Veselic, SIAM J. Matrix Anal. Appl. 29 (2008) 1322).
pub(crate) fn trunc(m: usize, n: usize, a: &[V], chi: usize) -> (Vec<V>, Vec<V>, usize) {
    // the columns of a, one after another
    let mut c: Vec<V> = (0..n).flat_map(|j| (0..m).map(move |i| a[i * n + j])).collect();
    let mut perm = vec![[0u32; B]; n];
    perm.iter_mut().enumerate().for_each(|(q, p)| *p = [q as u32; B]);
    let total = dot(a, a);
    let noise = total.map(|t| f64::EPSILON * f64::EPSILON * t);
    // R, row-major, one row per Householder step
    let kk = m.min(n);
    let mut r = vec![ZERO; kk * n];
    let mut h = vec![ZERO; m];
    let mut live = [true; B];
    let mut norms = vec![ZERO; n];
    for j in 0..kk {
        for q in j..n {
            norms[q] = dot(&c[q * m + j..(q + 1) * m], &c[q * m + j..(q + 1) * m]);
        }
        let mut big = ZERO;
        for l in 0..B {
            let (p, b) = (j..n).map(|q| (q, norms[q][l])).fold((j, -1.0), |b, x| if x.1 > b.1 { x } else { b });
            big[l] = b;
            live[l] &= b > noise[l];
            if live[l] && p != j {
                (0..m).for_each(|i| {
                    let t = c[j * m + i][l];
                    c[j * m + i][l] = c[p * m + i][l];
                    c[p * m + i][l] = t;
                });
                let t = perm[j][l];
                perm[j][l] = perm[p][l];
                perm[p][l] = t;
                r[..j * n].chunks_mut(n).for_each(|row| {
                    let t = row[j][l];
                    row[j][l] = row[p][l];
                    row[p][l] = t;
                });
            }
        }
        if live == [false; B] {
            break;
        }
        let x0 = c[j * m + j];
        let alpha: V = std::array::from_fn(|l| if !live[l] { 0.0 } else if x0[l] > 0.0 { -big[l].sqrt() } else { big[l].sqrt() });
        let hv = &mut h[j..];
        hv.copy_from_slice(&c[j * m + j..(j + 1) * m]);
        (0..B).for_each(|l| hv[0][l] -= alpha[l]);
        let hn = dot(hv, hv);
        let inv: V = std::array::from_fn(|l| if live[l] { 1.0 / hn[l].sqrt() } else { 0.0 });
        hv.iter_mut().for_each(|x| (0..B).for_each(|l| x[l] *= inv[l]));
        let row = j * n;
        r[row + j] = alpha;
        for q in j + 1..n {
            let col = &mut c[q * m + j..(q + 1) * m];
            let d = dot(hv, col).map(|x| -2.0 * x);
            axpy(d, hv, col);
            r[row + q] = std::array::from_fn(|l| if live[l] { col[0][l] } else { 0.0 });
        }
    }
    let tol2 = (n as f64) * f64::EPSILON * f64::EPSILON;
    let mut sq = vec![ZERO; kk];
    for _ in 0..60 {
        let mut done = true;
        // squared norms exact once a sweep, carried through the turns (Hestenes)
        r.chunks(n).zip(sq.iter_mut()).for_each(|(x, q)| *q = dot(x, x));
        for i in 0..kk {
            for j in i + 1..kk {
                let (al, be) = (sq[i], sq[j]);
                let (ri, rj) = pair(&mut r, n, i, j);
                let ga = dot(ri, rj);
                let turn: [bool; B] = std::array::from_fn(|l| al[l].min(be[l]) > noise[l] && ga[l] * ga[l] > tol2 * al[l] * be[l]);
                if turn == [false; B] {
                    continue;
                }
                done = false;
                // the turn that makes them orthogonal: tan = sign(d) g / u with u = |d| + rr, as
                // cos = u / w and sin = sign(d) g / w, w = sqrt(2 rr u); a lane not turning: (1, 0)
                let (mut cs, mut sn, mut tg) = ([1.0; B], ZERO, ZERO);
                for l in 0..B {
                    // every lane computes, one not turning keeps (1, 0): no branch, so it vectorises
                    let (d, g) = (be[l] - al[l], 2.0 * ga[l]);
                    let rr = (d * d + g * g).sqrt();
                    let u = rr + d.abs();
                    let w = 1.0 / (2.0 * rr * u).sqrt();
                    let sg = g * d.signum();
                    cs[l] = if turn[l] { u * w } else { 1.0 };
                    sn[l] = if turn[l] { sg * w } else { 0.0 };
                    tg[l] = if turn[l] { sg / u * ga[l] } else { 0.0 };
                }
                for (a, b) in ri.iter_mut().zip(rj.iter_mut()) {
                    for l in 0..B {
                        let (p, q) = (a[l], b[l]);
                        a[l] = mad(cs[l], p, -sn[l] * q);
                        b[l] = mad(sn[l], p, cs[l] * q);
                    }
                }
                // a turn moves tan * ga between the norms; reread one where that cancels most of it
                let ai: V = std::array::from_fn(|l| al[l] - tg[l]);
                let bj: V = std::array::from_fn(|l| be[l] + tg[l]);
                sq[i] = if (0..B).any(|l| ai[l] < 0.25 * al[l]) { std::array::from_fn(|l| if ai[l] < 0.25 * al[l] { dot1(ri, l) } else { ai[l] }) } else { ai };
                sq[j] = if (0..B).any(|l| bj[l] < 0.25 * be[l]) { std::array::from_fn(|l| if bj[l] < 0.25 * be[l] { dot1(rj, l) } else { bj[l] }) } else { bj };
            }
        }
        if done {
            break;
        }
    }
    let norm: Vec<V> = r.chunks(n).map(|x| dot(x, x).map(f64::sqrt)).collect();
    let mut orders = Vec::with_capacity(B);
    for l in 0..B {
        let mut order: Vec<usize> = (0..kk).collect();
        order.sort_by(|&x, &y| norm[y][l].total_cmp(&norm[x][l]));
        let tiny = total[l].sqrt() * f64::EPSILON;
        let k = order.iter().take_while(|&&x| norm[x][l] > tiny).count().clamp(1, chi);
        orders.push((order, k));
    }
    let keep = orders.iter().map(|o| o.1).max().unwrap();
    let mut vt = vec![ZERO; keep * n];
    for (l, (order, k)) in orders.into_iter().enumerate() {
        for (row, &x) in order.iter().take(k).enumerate() {
            let inv = if norm[x][l] > 0.0 { 1.0 / norm[x][l] } else { 0.0 };
            (0..n).for_each(|q| vt[row * n + perm[q][l] as usize][l] = r[x * n + q][l] * inv);
        }
        if norm[order[0]][l] == 0.0 {
            vt[0][l] = 1.0; // all zero: a unit row
        }
    }
    let mut us = vec![ZERO; m * keep];
    for (i, arow) in a.chunks(n).enumerate() {
        for (c, v) in vt.chunks(n).enumerate() {
            us[i * keep + c] = dot(arow, v);
        }
    }
    (vt, us, keep)
}

fn dot1(x: &[V], l: usize) -> f64 {
    x.iter().map(|v| v[l] * v[l]).sum()
}

/// `rescale` per lane.
fn rescale_lanes(a: &mut [V]) -> [i64; B] {
    let mut m = ZERO;
    a.iter().for_each(|v| (0..B).for_each(|l| m[l] = m[l].max(v[l].abs())));
    let mut e = [0i64; B];
    let mut f = [1.0; B];
    for l in 0..B {
        let mut one = [m[l]];
        e[l] = rescale(&mut one);
        f[l] = pow2(-e[l] as i32);
    }
    if e != [0; B] {
        a.iter_mut().for_each(|v| (0..B).for_each(|l| v[l] *= f[l]));
    }
    e
}

/// `c`: the scalar once no site is open; `e`: log2 of the scale taken out; `at`: the centre.
#[derive(Clone)]
struct State {
    sites: Vec<Site>,
    c: Vec<V>,
    e: [i64; B],
    at: usize,
}

impl State {
    fn new() -> State {
        State { sites: Vec::new(), c: vec![[1.0; B]], e: [0; B], at: 0 }
    }
}

impl Tn {
    /// `syn[d][lane]`: detector d fired in that lane's shot.
    fn step(&self, State { sites, c, e, at }: &mut State, op: &Op, syn: &[[bool; B]]) {
        let add = |e: &mut [i64; B], k: [i64; B]| (0..B).for_each(|l| e[l] += k[l]);
        let boost = |det: u32| -> [i32; B] {
            if det == NONE {
                return [0; B];
            }
            let b = self.boost[det as usize];
            syn[det as usize].map(|f| if f { b } else { 0 })
        };
        match op {
            Op::Open(i) => {
                let d = if *i > 0 { sites[*i - 1].r } else { sites.first().map_or(1, |s| s.l) };
                let mut a = vec![ZERO; d * 2 * d];
                (0..d).for_each(|x| a[x * 2 * d + x] = [1.0; B]);
                // orthonormal from both sides, so it keeps the form wherever it goes
                sites.insert(*i, Site { l: d, r: d, a });
                if sites.len() > 1 && *i <= *at {
                    *at += 1;
                }
            }
            Op::Flip(on, p) => {
                flip(sites, at, on, *p, self.max_bond as usize, boost);
                add(e, rescale_lanes(&mut sites[*at].a));
            }
            Op::Pin(i, det) => {
                centre_to(sites, at, *i);
                let (st, s) = (sites.remove(*i), &syn[*det as usize]);
                let k = self.boost[*det as usize] as i64;
                (0..B).for_each(|l| e[l] -= if s[l] { k } else { 0 });
                let b: Vec<V> = (0..st.l)
                    .flat_map(|x| (0..st.r).map(move |y| (x, y)))
                    .map(|(x, y)| {
                        let (a0, a1) = (st.a[x * 2 * st.r + y], st.a[(x * 2 + 1) * st.r + y]);
                        std::array::from_fn(|l| if s[l] { a1[l] } else { a0[l] })
                    })
                    .collect();
                if *i > 0 {
                    let left = &sites[*i - 1];
                    let (l, a) = (left.l, mul(&left.a, &b, 2 * left.l, st.l, st.r));
                    sites[*i - 1] = Site { l, r: st.r, a };
                    *at = *i - 1;
                } else if let Some(right) = sites.first() {
                    let (r, a) = (right.r, mul(&b, &right.a, st.l, st.r, 2 * right.r));
                    sites[0] = Site { l: st.l, r, a };
                } else {
                    (0..B).for_each(|l| c[0][l] *= b[0][l]);
                }
                add(e, if sites.is_empty() { rescale_lanes(c) } else { rescale_lanes(&mut sites[*at].a) });
            }
        }
    }

    /// P(syndrome, class) per lane as `(w, e)`, the weights w * 2^e.
    fn end(&self, st: &State, w: &mut Vec<V>) {
        // what is left are the observables' sites, the first one the top bit of `v`'s index
        let mut v = st.c.clone();
        for s in st.sites.iter() {
            v = mul(&v, &s.a, v.len() / s.l, s.l, 2 * s.r);
        }
        w.clear();
        w.resize(1 << self.n_obs, ZERO);
        let k = self.out.len();
        for (t, &x) in v.iter().enumerate() {
            w[(0..k).filter(|&i| t >> (k - 1 - i) & 1 == 1).fold(0, |cl, i| cl | 1 << self.out[i])] = x;
        }
    }

    /// `f(shot, weights, e)` per shot with an explanation, in any order.
    fn each<F: Fn(usize, &[f64], i64) + Sync>(&self, rows: BitRows<'_>, f: F) {
        let b = Batches::new(self, rows);
        if !b.shared.is_empty() {
            rayon::scope(|s| self.walk(s, &b, &f, 0, b.shared.len(), 0, Arc::new(State::new())));
        }
    }

    /// Batches lo..hi, which share the ops before t, from the state at t.
    #[allow(clippy::too_many_arguments)]
    fn walk<'s, F: Fn(usize, &[f64], i64) + Sync>(&'s self, s: &rayon::Scope<'s>, b: &'s Batches, f: &'s F, lo: usize, hi: usize, t: usize, from: Arc<State>) {
        let mut st = Arc::try_unwrap(from).unwrap_or_else(|a| (*a).clone());
        let mut syn = vec![[false; B]; self.dead.len()];
        for j in 0..B {
            b.lane(lo * B + j).iter().for_each(|&p| syn[self.reads[p as usize].0 as usize][j] = true);
        }
        let m = (lo + 1..hi).map(|g| b.shared[g]).min().unwrap_or(self.ops.len());
        self.ops[t..m].iter().for_each(|op| self.step(&mut st, op, &syn));
        if hi - lo > 1 {
            let st = Arc::new(st);
            let mut a = lo;
            for g in (lo + 1..hi).filter(|&g| b.shared[g] == m).chain([hi]) {
                let (from, a0) = (st.clone(), a);
                s.spawn(move |s| self.walk(s, b, f, a0, g, m, from));
                a = g;
            }
            return;
        }
        let mut v = Vec::new();
        self.end(&st, &mut v);
        let mut w = vec![0.0; 1 << self.n_obs];
        for j in 0..B.min(b.start.len() - 1 - lo * B) {
            let u = lo * B + j;
            w.iter_mut().zip(&v).for_each(|(o, x)| *o = x[j]);
            b.order[b.start[u]..b.start[u + 1]].iter().for_each(|&i| f(b.shots[i as usize], &w, st.e[j]));
        }
    }
}

struct Batches {
    /// Per shot with an explanation, the places of its fired detectors, ascending: `keys[at[i]..at[i + 1]]`.
    keys: Vec<u32>,
    at: Vec<usize>,
    shots: Vec<usize>,
    /// Those shots sorted, and where each distinct syndrome starts in that order.
    order: Vec<u32>,
    start: Vec<usize>,
    /// Per batch, the ops it shares with the batch before.
    shared: Vec<usize>,
}

impl Batches {
    fn new(tn: &Tn, rows: BitRows<'_>) -> Batches {
        let (mut keys, mut at, mut shots, mut fired) = (Vec::new(), vec![0usize], Vec::new(), Vec::new());
        for r in 0..rows.rows {
            fired.clear();
            rows.ones(r, &mut fired);
            if fired.iter().all(|&d| !tn.dead[d as usize]) {
                let k = keys.len();
                keys.extend(fired.iter().map(|&d| tn.place[d as usize]));
                keys[k..].sort_unstable();
                at.push(keys.len());
                shots.push(r);
            }
        }
        let mut b = Batches { keys, at, shots, order: Vec::new(), start: Vec::new(), shared: Vec::new() };
        // no fire at the first differing place goes first: the tree of prefixes in walk order
        let mut order: Vec<u32> = (0..b.shots.len() as u32).collect();
        order.par_sort_unstable_by(|&x, &y| b.key(x).cmp(b.key(y)));
        b.start = (0..order.len()).filter(|&i| i == 0 || b.key(order[i]) != b.key(order[i - 1])).chain([order.len()]).collect();
        b.order = order;
        // batches share ops up to the first read of a bit where a lane differs
        let split = |x: &[u32], y: &[u32]| -> usize {
            let i = x.iter().zip(y).take_while(|(a, b)| a == b).count();
            match (x.get(i), y.get(i)) {
                (Some(&a), Some(&c)) => tn.reads[a.min(c) as usize].1,
                (Some(&a), None) | (None, Some(&a)) => tn.reads[a as usize].1,
                (None, None) => tn.ops.len(),
            }
        };
        b.shared = (0..(b.start.len() - 1).div_ceil(B))
            .map(|g| if g == 0 { 0 } else { (0..B).map(|j| split(b.lane((g - 1) * B + j), b.lane(g * B + j))).min().unwrap() })
            .collect();
        b
    }

    fn key(&self, i: u32) -> &[u32] {
        &self.keys[self.at[i as usize]..self.at[i as usize + 1]]
    }

    /// Distinct syndrome u's places, none past the last (a batch's spare lanes fire nothing).
    fn lane(&self, u: usize) -> &[u32] {
        if u + 1 < self.start.len() {
            self.key(self.order[self.start[u]])
        } else {
            &[]
        }
    }
}

impl Decoder for Tn {
    fn n_detectors(&self) -> usize {
        self.dead.len()
    }

    fn n_observables(&self) -> usize {
        self.n_obs
    }

    fn decode(&self, rows: BitRows<'_>) -> Result<Decoded> {
        if rows.bits != self.dead.len() {
            return invalid("syndromes", &format!("have {} detectors", self.dead.len()), rows.bits);
        }
        let (no, ow) = (self.n_obs, self.n_obs.div_ceil(8));
        #[cfg(all(feature = "gpu", not(target_os = "macos")))]
        if let Some((w, _)) = crate::gpu::weights(self, rows) {
            let (mut data, mut logits) = (vec![0u8; rows.rows * ow], vec![0f32; rows.rows * no]);
            for (r, w) in w.chunks(1 << no).enumerate() {
                finish(w, &mut data[r * ow..(r + 1) * ow], &mut logits[r * no..(r + 1) * no]);
            }
            return Ok(Decoded { predictions: BitMat { data, rows: rows.rows, bits: no }, logits });
        }
        let out = Mutex::new((vec![0u8; rows.rows * ow], vec![0f32; rows.rows * no]));
        self.each(rows, |r, w, _| {
            let (mut pred, mut logit) = (vec![0u8; ow], vec![0f32; no]);
            finish(w, &mut pred, &mut logit);
            let mut o = out.lock().unwrap();
            o.0[r * ow..(r + 1) * ow].copy_from_slice(&pred);
            o.1[r * no..(r + 1) * no].copy_from_slice(&logit);
        });
        let (data, logits) = out.into_inner().unwrap();
        Ok(Decoded { predictions: BitMat { data, rows: rows.rows, bits: no }, logits })
    }
}


#[cfg(test)]
mod tests {
    use super::*;
    use crate::tests::{brute, close, every_syndrome, random_dem};
    use crate::Mld;
    use qliff_core::rng::Rng;
    use qliff_core::BitMat;

    #[test]
    fn trunc_is_the_best_cut() {
        let mut rng = Rng::new(3);
        for (m, n, rank) in [(5, 3, 3), (3, 5, 3), (6, 6, 2), (4, 1, 1), (1, 4, 1), (7, 4, 0), (12, 9, 9), (32, 32, 32)] {
            let mut a = vec![ZERO; m * n];
            for l in 0..B {
                let rk = if rank == 0 && l > 0 { 1 } else { rank };
                for t in 0..rk {
                    let x: Vec<f64> = (0..m).map(|_| (rng.next_f64() - 0.5) * 0.7f64.powi(t as i32)).collect();
                    let y: Vec<f64> = (0..n).map(|_| rng.next_f64() - 0.5).collect();
                    (0..m * n).for_each(|e| a[e][l] += x[e / n] * y[e % n]);
                }
            }
            let lane = |v: &[V], l: usize| -> Vec<f64> { v.iter().map(|x| x[l]).collect() };
            // a = (a V) V^T, values (us's column norms) descending, nonzero V^T rows orthonormal
            let (vt, us, k) = trunc(m, n, &a, m.min(n));
            for l in 0..B {
                let rk = if rank == 0 && l > 0 { 1 } else { rank };
                let (al, vl, ul) = (lane(&a, l), lane(&vt, l), lane(&us, l));
                let norm = al.iter().map(|x| x * x).sum::<f64>().sqrt().max(1.0);
                let s: Vec<f64> = (0..k).map(|c| (0..m).map(|i| ul[i * k + c].powi(2)).sum::<f64>().sqrt()).collect();
                assert!(s.windows(2).all(|w| w[0] >= w[1] - 1e-12), "{m}x{n}: {s:?}");
                assert_eq!(s.iter().filter(|&&x| x > 1e-12).count(), rk, "{m}x{n} lane {l}: {s:?}");
                let back: Vec<f64> = (0..m * n).map(|e| (0..k).map(|c| ul[(e / n) * k + c] * vl[c * n + e % n]).sum()).collect();
                assert!(close(&back, &al, 1e-12 * norm), "{m}x{n} does not reconstruct");
                for c in 0..k {
                    for e in 0..k {
                        let vv: f64 = (0..n).map(|j| vl[c * n + j] * vl[e * n + j]).sum();
                        let want = if c == e && (s[c] > 1e-12 || c == 0) { 1.0 } else { 0.0 };
                        assert!((vv - want).abs() < 1e-12, "{m}x{n}");
                    }
                }
                // a cut to chi misses a by the norm of the values past chi
                for chi in 1..rk {
                    let (vc, uc, kc) = trunc(m, n, &a, chi);
                    let (vc, uc) = (lane(&vc, l), lane(&uc, l));
                    let sc: Vec<f64> = (0..kc).map(|c| (0..m).map(|i| uc[i * kc + c].powi(2)).sum::<f64>().sqrt()).collect();
                    assert!(kc == chi && close(&sc, &s[..chi], 1e-12 * norm), "{m}x{n} at {chi}");
                    let miss: f64 = (0..m * n).map(|e| al[e] - (0..chi).map(|c| uc[(e / n) * chi + c] * vc[c * n + e % n]).sum::<f64>()).map(|x| x * x).sum();
                    let rest: f64 = s[chi..].iter().map(|x| x * x).sum();
                    assert!((miss.sqrt() - rest.sqrt()).abs() < 1e-12 * norm, "{m}x{n} at {chi}: {miss} against {rest}");
                }
            }
        }
    }

    #[test]
    fn tn_equals_brute_force_when_nothing_is_cut() {
        // 7 sites at most: no exact bond above 2^3
        for seed in 0..20 {
            let dem = random_dem(seed, 5, 2, 10);
            let got = Tn::new(&dem, 8).unwrap().weights(every_syndrome(5).as_rows()).unwrap();
            assert!(close(&got, &brute(&dem), 1e-12), "seed {seed}");
        }
    }

    #[test]
    fn rare_faults_keep_their_weight() {
        let mut rng = Rng::new(5);
        for seed in 0..40 {
            let mut dem = random_dem(seed, 5, 2, 10);
            dem.p.iter_mut().for_each(|p| *p = 1e-8 * 100f64.powf(rng.next_f64()));
            let syn = every_syndrome(5);
            let exact = Mld::new(&dem).unwrap().weights(syn.as_rows()).unwrap();
            let tn = Tn::new(&dem, 8).unwrap();
            let (got, out) = (tn.weights(syn.as_rows()).unwrap(), tn.decode(syn.as_rows()).unwrap());
            for (r, (w, x)) in got.chunks(4).zip(exact.chunks(4)).enumerate() {
                let total: f64 = x.iter().sum();
                if total < 1e-15 {
                    continue;
                }
                assert!(close(w, x, 1e-4 * total), "seed {seed}, syndrome {r}: {w:?} against {x:?}");
                let class = out.predictions.get(r, 0) as usize | (out.predictions.get(r, 1) as usize) << 1;
                assert!(x[class] >= x.iter().fold(0.0, |a: f64, &b| a.max(b)) * (1.0 - 1e-9), "seed {seed}, syndrome {r}");
            }
        }
    }

    #[test]
    fn a_shared_batch_is_the_bytes_of_that_batch_alone() {
        let mut rng = Rng::new(9);
        for seed in 0..10 {
            let dem = random_dem(seed, 10, 2, 30);
            let tn = Tn::new(&dem, 2).unwrap();
            let mut syn = BitMat::zeros(400, 10);
            for r in 0..400 {
                let copy = r > 0 && rng.next_f64() < 0.3;
                let from = (rng.next_u64() % r.max(1) as u64) as usize;
                (0..10).for_each(|d| syn.set(r, d, if copy { syn.get(from, d) } else { rng.next_f64() < 0.15 }));
            }
            let all = tn.weights(syn.as_rows()).unwrap();
            let fired = |r: usize| -> Vec<u32> {
                let mut k: Vec<u32> = (0..10).filter(|&d| syn.get(r, d)).map(|d| tn.place[d]).collect();
                k.sort_unstable();
                k
            };
            let mut keys: Vec<Vec<u32>> = (0..400).map(fired).filter(|k| k.iter().all(|&p| p != u32::MAX)).collect();
            keys.sort();
            keys.dedup();
            for batch in keys.chunks(B) {
                let mut one = BitMat::zeros(batch.len(), 10);
                for (r, k) in batch.iter().enumerate() {
                    k.iter().for_each(|&p| one.set(r, tn.reads[p as usize].0 as usize, true));
                }
                let alone = tn.weights(one.as_rows()).unwrap();
                for (r, k) in batch.iter().enumerate() {
                    for s in (0..400).filter(|&s| &fired(s) == k) {
                        let (x, y) = (&all[s * 4..s * 4 + 4], &alone[r * 4..r * 4 + 4]);
                        assert!(x.iter().zip(y).all(|(a, b)| a.to_bits() == b.to_bits()), "seed {seed}, shot {s}: {x:?} against {y:?}");
                    }
                }
            }
        }
    }

    #[test]
    fn tn_approaches_mld_as_max_bond_grows() {
        // 7 sites at most: bond 8 is exact
        let dem = random_dem(11, 6, 1, 16);
        let syn = every_syndrome(6);
        let exact = Mld::new(&dem).unwrap().weights(syn.as_rows()).unwrap();
        let err = |b: u32| -> f64 {
            let w = Tn::new(&dem, b).unwrap().weights(syn.as_rows()).unwrap();
            w.iter().zip(&exact).map(|(x, y)| (x - y).abs()).sum()
        };
        let errs = [err(1), err(2), err(8)];
        assert!(errs[2] < 1e-12 && errs[0] > 1e-6 && errs[0] >= errs[1], "{errs:?}");
        let out = Tn::new(&dem, 1).unwrap().decode(syn.as_rows()).unwrap();
        assert!(out.predictions.rows == 64 && out.logits.len() == 64 && out.logits.iter().all(|x| !x.is_nan()));
        assert!(Tn::new(&dem, 0).is_err());
    }
}
