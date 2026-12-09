//! Belief propagation, BP+OSD and BP+LSD on a detector error model, as the ldpc package (Roffe) runs them.
use qliff_core::bits::ones;
use qliff_core::error::invalid;
use qliff_core::{BitMat, BitRows, Decoded, Decoder, Dem, Result};
use rayon::prelude::*;

#[cfg(all(feature = "gpu", not(target_os = "macos")))]
mod gpu;
mod lanes;
mod lsd;
#[cfg(all(feature = "gpu", target_os = "macos"))]
mod metal;
#[cfg(feature = "py")]
pub mod py;

const CLIP: f64 = 1e-12;
const NONE: u32 = u32::MAX;
/// Default `max_iter`: ldpc's 0 (one iteration per mechanism) takes minutes a shot on circuit-level models.
pub const MAX_ITER: u32 = 100;

/// Belief propagation; `max_iter` 0 means one per mechanism (ldpc); logits unclipped, 0 when messages contradict.
pub struct Bp(Graph);

impl Bp {
    pub fn new(dem: &Dem, max_iter: u32, min_sum: bool) -> Result<Self> {
        Graph::new(dem, max_iter, min_sum, Post::None).map(Bp)
    }
}

impl Decoder for Bp {
    fn n_detectors(&self) -> usize {
        self.0.m
    }

    fn n_observables(&self) -> usize {
        self.0.dem.n_observables as usize
    }

    fn decode(&self, syndromes: BitRows<'_>) -> Result<Decoded> {
        self.0.decode(syndromes, true)
    }
}

/// BP, then OSD-CS of order `osd_order` where BP misses the syndrome (ldpc BpOsdDecoder, osd_method="osd_cs").
pub struct BpOsd(Graph);

impl BpOsd {
    pub fn new(dem: &Dem, max_iter: u32, osd_order: u32) -> Result<Self> {
        Graph::new(dem, max_iter, false, Post::Osd(osd_order as usize)).map(BpOsd)
    }
}

/// BP, then localised statistics decoding of order `lsd_order` where BP misses the syndrome (ldpc BpLsdDecoder).
pub struct BpLsd(Graph);

impl BpLsd {
    pub fn new(dem: &Dem, max_iter: u32, lsd_order: u32) -> Result<Self> {
        Graph::new(dem, max_iter, false, Post::Lsd(lsd_order as usize)).map(BpLsd)
    }
}

macro_rules! hard_decoder {
    ($($t:ty),*) => {$(
        impl Decoder for $t {
            fn n_detectors(&self) -> usize {
                self.0.m
            }

            fn n_observables(&self) -> usize {
                self.0.dem.n_observables as usize
            }

            fn decode(&self, syndromes: BitRows<'_>) -> Result<Decoded> {
                self.0.decode(syndromes, false)
            }
        }
    )*};
}
hard_decoder!(BpOsd, BpLsd);

#[derive(Clone, Copy, PartialEq)]
enum Post {
    None,
    Osd(usize),
    Lsd(usize),
}

/// Tanner graph: checks are detectors, columns are the mechanisms with p > 0.
struct Graph {
    dem: Dem,
    m: usize,
    cols: Vec<u32>,
    /// Prior log((1 - p) / p) and OSD cost ln(1 / p), as ldpc scores candidates.
    llr0: Vec<f64>,
    cost: Vec<f64>,
    /// th0 = tanh(llr0 / 2).
    p: Vec<f64>,
    th0: Vec<f64>,
    /// Edges row-major: detector by detector, columns ascending (ldpc's row order).
    row_ptr: Vec<u32>,
    edge_col: Vec<u32>,
    /// Each column's edges, detectors ascending.
    col_ptr: Vec<u32>,
    col_edge: Vec<u32>,
    obs_ptr: Vec<u32>,
    obs_col: Vec<u32>,
    dead: Vec<bool>,
    degree: usize,
    max_iter: usize,
    min_sum: bool,
    post: Post,
    #[cfg(all(feature = "gpu", target_os = "macos"))]
    dev: std::sync::OnceLock<metal::Tables>,
}

#[derive(Default)]
struct Scratch {
    c2b: Vec<f64>,
    b2c: Vec<f64>,
    pre: Vec<f64>,
    llr: Vec<f64>,
    dec: Vec<u8>,
    syn: Vec<u8>,
    /// `c2b` at the last power-of-two iteration (Brent's cycle finding).
    snap: Vec<f64>,
    // OSD: T column-major, m columns of `wd` words
    t: Vec<u64>,
    piv: Vec<u64>,
    u: Vec<u64>,
    v: Vec<u64>,
    best: Vec<u64>,
    rowcol: Vec<u32>,
    order: Vec<u32>,
    rest: Vec<u32>,
    keys: Vec<u128>,
    tab: Vec<f64>,
    lsd: lsd::Work,
    lanes: lanes::Lanes,
}

/// Most likely fired first, lower index on a tie, NaN last: its sign (from inf - inf) differs between machines.
fn rank(llr: &[f64], a: u32, b: u32) -> std::cmp::Ordering {
    let (x, y) = (llr[a as usize], llr[b as usize]);
    x.partial_cmp(&y).unwrap_or_else(|| x.is_nan().cmp(&y.is_nan())).then(a.cmp(&b))
}

/// CSR transpose: per target below `len`, the j whose `lists[j]` names it, ascending.
fn transpose<'a>(len: usize, lists: impl Iterator<Item = &'a [u32]> + Clone) -> (Vec<u32>, Vec<u32>) {
    let mut ptr = vec![0u32; len + 1];
    for l in lists.clone() {
        for &t in l {
            ptr[t as usize + 1] += 1;
        }
    }
    for i in 0..len {
        ptr[i + 1] += ptr[i];
    }
    let mut fill = ptr.clone();
    let mut idx = vec![0u32; ptr[len] as usize];
    for (j, l) in lists.enumerate() {
        for &t in l {
            idx[fill[t as usize] as usize] = j as u32;
            fill[t as usize] += 1;
        }
    }
    (ptr, idx)
}

#[inline]
fn xor(a: &mut [u64], b: &[u64]) {
    for (x, y) in a.iter_mut().zip(b) {
        *x ^= y;
    }
}

impl Graph {
    fn new(dem: &Dem, max_iter: u32, min_sum: bool, post: Post) -> Result<Graph> {
        dem.check()?;
        let m = dem.n_detectors as usize;
        let cols: Vec<u32> = (0..dem.len()).filter(|&c| dem.p[c] > 0.0).map(|c| c as u32).collect();
        let (row_ptr, edge_col) = transpose(m, cols.iter().map(|&c| dem.dets(c as usize)));
        let (col_ptr, col_edge) = transpose(cols.len(), edge_col.iter().map(std::slice::from_ref));
        let (obs_ptr, obs_col) = transpose(dem.n_observables as usize, cols.iter().map(|&c| dem.obss(c as usize)));
        let p: Vec<f64> = cols.iter().map(|&c| dem.p[c as usize].clamp(CLIP, 1.0 - CLIP)).collect();
        Ok(Graph {
            m,
            th0: p.iter().map(|&p| ((1.0 - p) - p) / ((1.0 - p) + p)).collect(),
            p,
            llr0: cols.iter().map(|&c| dem.weight(c as usize, CLIP)).collect(),
            cost: cols.iter().map(|&c| (1.0 / dem.p[c as usize].clamp(CLIP, 1.0 - CLIP)).ln()).collect(),
            dead: (0..m).map(|i| row_ptr[i] == row_ptr[i + 1]).collect(),
            degree: (0..m).map(|i| (row_ptr[i + 1] - row_ptr[i]) as usize).max().unwrap_or(0),
            max_iter: if max_iter == 0 { cols.len() } else { max_iter as usize },
            dem: dem.clone(),
            cols,
            row_ptr,
            edge_col,
            col_ptr,
            col_edge,
            obs_ptr,
            obs_col,
            min_sum,
            post,
            #[cfg(all(feature = "gpu", target_os = "macos"))]
            dev: Default::default(),
        })
    }

    fn scratch(&self) -> Scratch {
        let (nnz, n, m) = (self.edge_col.len(), self.cols.len(), self.m);
        let mut s = Scratch {
            c2b: vec![0.0; nnz],
            b2c: vec![0.0; nnz],
            pre: vec![0.0; self.degree],
            llr: vec![0.0; n],
            dec: vec![0; n],
            syn: vec![0; m],
            snap: vec![0.0; nnz],
            ..Scratch::default()
        };
        if let Post::Lsd(_) = self.post {
            s.lsd = lsd::Work::new(m, n);
        }
        if !self.min_sum {
            s.lanes = self.lanes();
        }
        if let Post::Osd(_) = self.post {
            let wd = m.div_ceil(64);
            (s.t, s.piv, s.u, s.v, s.best) = (vec![0; m * wd], vec![0; wd], vec![0; wd], vec![0; wd], vec![0; wd]);
            (s.rowcol, s.order, s.rest) = (vec![NONE; m], Vec::with_capacity(n), Vec::with_capacity(n));
        }
        s
    }

    fn edges(&self, i: usize) -> (usize, usize) {
        (self.row_ptr[i] as usize, self.row_ptr[i + 1] as usize)
    }

    fn col(&self, j: usize) -> &[u32] {
        &self.col_edge[self.col_ptr[j] as usize..self.col_ptr[j + 1] as usize]
    }

    /// Min-sum check-to-bit messages (ldpc's, scaling 1); true when none changed.
    fn min_sum(&self, s: &mut Scratch) -> bool {
        let mut same = true;
        for i in 0..self.m {
            let (lo, hi) = self.edges(i);
            let (c2b, b2c, pre) = (&mut s.c2b[lo..hi], &s.b2c[lo..hi], &mut s.pre[..hi - lo]);
            let mut total = s.syn[i] as u32;
            let mut t = f64::MAX;
            for k in 0..c2b.len() {
                total += (b2c[k] <= 0.0) as u32;
                pre[k] = t;
                let a = b2c[k].abs();
                if a < t {
                    t = a;
                }
            }
            let mut t = f64::MAX;
            for k in (0..c2b.len()).rev() {
                let mag = if t < pre[k] { t } else { pre[k] };
                let msg = if (total + (b2c[k] <= 0.0) as u32) & 1 == 1 { -mag } else { mag };
                same &= msg.to_bits() == c2b[k].to_bits();
                c2b[k] = msg;
                let a = b2c[k].abs();
                if a < t {
                    t = a;
                }
            }
        }
        same
    }

    /// True when the decision reproduces the syndrome; ldpc's flooding schedule, stuck cycles skipped (same answer).
    fn bp(&self, s: &mut Scratch, stop: bool) -> bool {
        if self.min_sum {
            return self.bp_min_sum(s, stop);
        }
        let fired: Vec<u32> = (0..self.m as u32).filter(|&i| s.syn[i as usize] != 0).collect();
        let (mut ok, llr, dec) = (false, &mut s.llr, &mut s.dec);
        self.bp_lanes(&mut s.lanes, &fired, &[0, fired.len()], stop, |_, k, w, l| {
            ok = k;
            self.read_lane(w, l, llr, dec);
        });
        ok
    }

    /// ldpc's min-sum arithmetic in ldpc's order, bit for bit.
    fn bp_min_sum(&self, s: &mut Scratch, stop: bool) -> bool {
        let n = self.cols.len();
        for j in 0..n {
            for &e in self.col(j) {
                s.b2c[e as usize] = self.llr0[j];
            }
        }
        let mut ok = false;
        let (mut it, mut mark, mut skipped) = (0, None, false);
        while it < self.max_iter {
            let same = self.min_sum(s);
            for j in 0..n {
                let mut t = self.llr0[j];
                for &e in self.col(j) {
                    s.b2c[e as usize] = t;
                    t += s.c2b[e as usize];
                }
                s.llr[j] = t;
                s.dec[j] = (t <= 0.0) as u8;
            }
            ok = (0..self.m).all(|i| {
                let (lo, hi) = self.edges(i);
                self.edge_col[lo..hi].iter().fold(0u8, |a, &j| a ^ s.dec[j as usize]) == s.syn[i]
            });
            // identical check messages repeat forever, so ldpc's answer at max_iter is this one
            if (ok && stop) || (same && it > 0) {
                return ok;
            }
            // Brent's cycle finding: c2b equal to iteration `mark`'s cycles with period it - mark: skip whole periods
            if let (Some(m), false) = (mark, skipped) {
                if s.c2b.iter().zip(&s.snap).all(|(a, b)| a.to_bits() == b.to_bits()) {
                    let period = it - m;
                    #[cfg(test)]
                    SKIPS.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
                    it += (self.max_iter - 1 - it) / period * period;
                    skipped = true;
                }
            }
            if !skipped && it >= 15 && (it + 1).is_power_of_two() {
                s.snap.copy_from_slice(&s.c2b);
                mark = Some(it);
            }
            it += 1;
            for j in 0..n {
                let mut t = 0.0;
                for &e in self.col(j).iter().rev() {
                    s.b2c[e as usize] += t;
                    t += s.c2b[e as usize];
                }
            }
        }
        ok
    }

    /// XOR T h_c into `v`: column c of the check matrix in the current pivot coordinates.
    fn image(&self, t: &[u64], c: usize, v: &mut [u64]) {
        let wd = v.len();
        for &d in self.dem.dets(self.cols[c] as usize) {
            xor(v, &t[d as usize * wd..][..wd]);
        }
    }

    /// ldpc's osd_cs; a syndrome outside H's span is solved on the pivot rows' detectors only, as ldpc's LU solve.
    fn osd(&self, s: &mut Scratch, fired: &[u32], order: usize) {
        let wd = self.m.div_ceil(64);
        // `rank` as one integer key (monotone float bits, NaN last, index): sorts several times faster than floats
        s.keys.clear();
        s.keys.extend(s.llr.iter().enumerate().map(|(j, &x)| {
            let b = if x == 0.0 { 0 } else { x.to_bits() };
            let k = if x.is_nan() { u64::MAX } else if b >> 63 == 1 { !b } else { b | 1 << 63 };
            (k as u128) << 32 | j as u128
        }));
        s.keys.sort_unstable();
        s.order.clear();
        s.order.extend(s.keys.iter().map(|&k| k as u32));
        // Gauss-Jordan with the row operations kept as T (T h = h in pivot coordinates), column-major for sparse h
        s.t.fill(0);
        for j in 0..self.m {
            s.t[j * wd + j / 64] |= 1 << (j % 64);
        }
        s.piv.fill(0);
        s.rest.clear();
        let mut rank = 0;
        for i in 0..s.order.len() {
            if rank == self.m {
                s.rest.extend_from_slice(&s.order[i..]);
                break;
            }
            let c = s.order[i] as usize;
            s.v.fill(0);
            self.image(&s.t, c, &mut s.v);
            let Some(pw) = (0..wd).find(|&k| s.v[k] & !s.piv[k] != 0) else {
                s.rest.push(c as u32);
                continue;
            };
            let pb = 1u64 << (s.v[pw] & !s.piv[pw]).trailing_zeros();
            s.v[pw] ^= pb;
            for col in s.t.chunks_exact_mut(wd) {
                if col[pw] & pb != 0 {
                    xor(col, &s.v);
                }
            }
            s.piv[pw] |= pb;
            s.rowcol[pw * 64 + pb.trailing_zeros() as usize] = c as u32;
            rank += 1;
        }
        // u = T s is OSD-0 on the pivot rows; bits off them (no solution) are dropped
        s.u.fill(0);
        for &d in fired {
            xor(&mut s.u, &s.t[d as usize * wd..][..wd]);
        }
        for (u, &p) in s.u.iter_mut().zip(&s.piv) {
            *u &= p;
        }
        // tab[b][v]: cost of the pivot rows of byte b set in v, so a weight is 8 lookups a word
        s.tab.clear();
        s.tab.resize(wd * 8 * 256, 0.0);
        for (b, t) in s.tab.chunks_exact_mut(256).enumerate() {
            for v in 1..256usize {
                let r = 8 * b + v.trailing_zeros() as usize;
                let c = if s.piv[r / 64] >> (r % 64) & 1 == 1 { self.cost[s.rowcol[r] as usize] } else { 0.0 };
                t[v] = t[v & (v - 1)] + c;
            }
        }
        let tab = &s.tab;
        let weight = |v: &[u64]| -> f64 { v.iter().enumerate().map(|(k, &w)| (0..8).map(|b| tab[(8 * k + b) * 256 + (w >> (8 * b) & 255) as usize]).sum::<f64>()).sum() };
        s.best.copy_from_slice(&s.u);
        let (mut best, mut extra) = (weight(&s.u), [NONE; 2]);
        if order > 0 {
            let (k, top) = (s.rest.len(), order.min(s.rest.len()));
            let pairs = (0..top).flat_map(|a| (a + 1..top).map(move |b| [a, b]));
            for pick in (0..k).map(|a| [a, usize::MAX]).chain(pairs) {
                s.v.copy_from_slice(&s.u);
                let (mut w, mut cols) = (0.0, [NONE; 2]);
                for (slot, &a) in pick.iter().enumerate().filter(|&(_, &a)| a != usize::MAX) {
                    let c = s.rest[a] as usize;
                    self.image(&s.t, c, &mut s.v);
                    w += self.cost[c];
                    cols[slot] = c as u32;
                }
                let w = w + weight(&s.v);
                if w < best {
                    (best, extra) = (w, cols);
                    s.best.copy_from_slice(&s.v);
                }
            }
        }
        s.dec.fill(0);
        for r in ones(&s.best) {
            s.dec[s.rowcol[r as usize] as usize] = 1;
        }
        for c in extra.into_iter().filter(|&c| c != NONE) {
            s.dec[c as usize] = 1;
        }
    }

    /// False means no flip: a detector no mechanism explains, or BP+OSD/LSD's empty syndrome (as ldpc).
    fn solve(&self, s: &mut Scratch, fired: &[u32]) -> bool {
        if self.none(fired) {
            return false;
        }
        s.syn.fill(0);
        for &d in fired {
            s.syn[d as usize] = 1;
        }
        if !self.bp(s, true) {
            self.post(s, fired);
        }
        true
    }

    fn none(&self, fired: &[u32]) -> bool {
        (fired.is_empty() && self.post != Post::None) || fired.iter().any(|&d| self.dead[d as usize])
    }

    fn post(&self, s: &mut Scratch, fired: &[u32]) {
        match self.post {
            Post::Osd(order) => self.osd(s, fired, order),
            Post::Lsd(order) => lsd::solve(self, &mut s.lsd, fired, &s.llr, order, &mut s.dec),
            Post::None => {}
        }
    }

    fn observables(&self, x: &[u8], pred: &mut [u8]) {
        for (j, _) in x.iter().enumerate().filter(|&(_, &b)| b != 0) {
            for &o in self.dem.obss(self.cols[j] as usize) {
                pred[o as usize >> 3] ^= 1 << (o & 7);
            }
        }
    }

    /// Tanh rule: q = prod tanh(llr / 2), logit = ln((1 - q) / (1 + q)) = -2 atanh(q), unclipped; NaN gives 0.
    fn logits(&self, llr: &[f64], out: &mut [f32]) {
        for (o, slot) in out.iter_mut().enumerate() {
            let cols = &self.obs_col[self.obs_ptr[o] as usize..self.obs_ptr[o + 1] as usize];
            let q: f64 = cols.iter().map(|&j| (llr[j as usize] / 2.0).tanh()).product();
            *slot = if q.is_nan() { 0.0 } else { (-2.0 * q.atanh()) as f32 };
        }
    }

    fn decode(&self, syndromes: BitRows<'_>, soft: bool) -> Result<Decoded> {
        #[cfg(all(feature = "gpu", not(target_os = "macos")))]
        if let Some(out) = gpu::decode(self, syndromes, soft) {
            return Ok(out);
        }
        #[cfg(all(feature = "gpu", target_os = "macos"))]
        if let Some(out) = metal::decode(self, syndromes, soft) {
            return Ok(out);
        }
        self.decode_cpu(syndromes, soft)
    }

    fn decode_cpu(&self, syndromes: BitRows<'_>, soft: bool) -> Result<Decoded> {
        self.batches(syndromes, self.dem.n_observables as usize, soft, |s, pred, logits| {
            self.observables(&s.dec, pred);
            if soft {
                self.logits(&s.llr, logits);
            }
        })
    }

    /// `f(scratch, row, logits)` writes each answered shot's output; rows in shot order.
    fn batches(&self, syndromes: BitRows<'_>, bits: usize, soft: bool, f: impl Fn(&Scratch, &mut [u8], &mut [f32]) + Sync) -> Result<Decoded> {
        if syndromes.bits != self.m {
            return invalid("syndromes", &format!("have {} detectors", self.m), syndromes.bits);
        }
        let (shots, ow, nl) = (syndromes.rows, bits.div_ceil(8), if soft { bits } else { 0 });
        // ~512 chunks like `per_shot` (shots differ in cost), at least 4 lanes' worth each
        let size = (shots / 512).max(4 * lanes::L);
        let parts: Vec<(Vec<u8>, Vec<f32>)> = (0..shots.div_ceil(size))
            .into_par_iter()
            .map_init(
                || (self.scratch(), Vec::new(), Vec::new(), Vec::new()),
                |(s, fired, ptr, ids), c| {
                    let (lo, hi) = (c * size, ((c + 1) * size).min(shots));
                    let (mut pred, mut logit) = (vec![0u8; (hi - lo) * ow], vec![0f32; (hi - lo) * nl]);
                    fired.clear();
                    ids.clear();
                    *ptr = vec![0];
                    for shot in lo..hi {
                        let at = fired.len();
                        syndromes.ones(shot, fired);
                        if self.none(&fired[at..]) {
                            fired.truncate(at);
                        } else {
                            ids.push(shot - lo);
                            ptr.push(fired.len());
                        }
                    }
                    let mut out = |s: &Scratch, k: usize| {
                        let i = ids[k];
                        f(s, &mut pred[i * ow..][..ow], &mut logit[i * nl..][..nl]);
                    };
                    if self.min_sum {
                        for k in 0..ids.len() {
                            self.solve(s, &fired[ptr[k]..ptr[k + 1]]);
                            out(s, k);
                        }
                    } else {
                        let mut w = std::mem::take(&mut s.lanes);
                        self.bp_lanes(&mut w, fired, ptr, true, |k, ok, w, l| {
                            self.read_lane(w, l, &mut s.llr, &mut s.dec);
                            if !ok {
                                self.post(s, &fired[ptr[k]..ptr[k + 1]]);
                            }
                            out(s, k);
                        });
                        s.lanes = w;
                    }
                    (pred, logit)
                },
            )
            .collect();
        let mut out = Decoded { predictions: BitMat { data: Vec::with_capacity(shots * ow), rows: shots, bits }, logits: Vec::new() };
        for (pred, logit) in parts {
            out.predictions.data.extend_from_slice(&pred);
            out.logits.extend_from_slice(&logit);
        }
        Ok(out)
    }

    /// Each shot's correction as mechanism bits, (shots, mechanisms).
    #[cfg(any(test, feature = "py"))]
    fn corrections(&self, syndromes: BitRows<'_>) -> Result<BitMat> {
        let out = self.batches(syndromes, self.dem.len(), false, |s, row, _| {
            for (_, &c) in self.cols.iter().enumerate().filter(|&(j, _)| s.dec[j] != 0) {
                row[c as usize >> 3] |= 1 << (c & 7);
            }
        })?;
        Ok(out.predictions)
    }
}

#[cfg(test)]
static SKIPS: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);

#[cfg(test)]
mod tests {
    use super::*;
    use qliff_core::{rng::Rng, BitMat};

    fn tree() -> Dem {
        Dem::from_rows(
            4,
            1,
            vec![
                (vec![0], vec![0], 0.1),
                (vec![0, 1], vec![], 0.2),
                (vec![1, 2], vec![], 0.05),
                (vec![1, 3], vec![0], 0.3),
                (vec![2], vec![], 0.15),
                (vec![3], vec![], 0.25),
            ],
        )
    }

    // P(mechanism j fired | syndrome) for each j, by enumeration
    fn brute(dem: &Dem, syn: &[u8]) -> Vec<f64> {
        let n = dem.len();
        let (mut z, mut marg) = (0.0, vec![0.0; n]);
        for e in 0..1usize << n {
            let (mut s, mut pr) = (vec![0u8; syn.len()], 1.0);
            for j in 0..n {
                let on = e >> j & 1 == 1;
                pr *= if on { dem.p[j] } else { 1.0 - dem.p[j] };
                if on {
                    dem.dets(j).iter().for_each(|&d| s[d as usize] ^= 1);
                }
            }
            if s == syn {
                z += pr;
                (0..n).filter(|&j| e >> j & 1 == 1).for_each(|j| marg[j] += pr);
            }
        }
        marg.iter().map(|x| x / z).collect()
    }

    // one unit column per detector (full rank), then n random columns
    fn random(rng: &mut Rng, m: u32, n: usize) -> Dem {
        let mut rows: Vec<_> = (0..m).map(|d| (vec![d], vec![], 0.01 + 0.2 * rng.next_f64())).collect();
        for _ in 0..n {
            let mut dets: Vec<u32> = (0..1 + rng.next_u64() % 4).map(|_| (rng.next_u64() % m as u64) as u32).collect();
            dets.sort_unstable();
            dets.dedup();
            rows.push((dets, vec![(rng.next_u64() % 2) as u32], 0.01 + 0.2 * rng.next_f64()));
        }
        Dem::from_rows(m, 2, rows)
    }

    fn reproduces(g: &Graph, x: &[u8], syn: &[u8]) -> bool {
        (0..g.m).all(|i| {
            let (lo, hi) = g.edges(i);
            g.edge_col[lo..hi].iter().fold(0, |a, &j| a ^ x[j as usize]) == syn[i]
        })
    }

    fn cost(g: &Graph, x: &[u8]) -> f64 {
        (0..x.len()).filter(|&j| x[j] != 0).map(|j| g.cost[j]).sum()
    }

    #[test]
    fn bp_on_a_tree_is_exact() {
        let dem = tree();
        let g = Graph::new(&dem, 50, false, Post::None).unwrap();
        let mut s = g.scratch();
        for code in 0..16u32 {
            let syn: Vec<u8> = (0..4).map(|i| (code >> i & 1) as u8).collect();
            s.syn.copy_from_slice(&syn);
            g.bp(&mut s, false);
            let marg = brute(&dem, &syn);
            for (j, &q) in marg.iter().enumerate() {
                let want = ((1.0 - q) / q).ln();
                assert!((s.llr[j] - want).abs() < 1e-9, "syndrome {syn:?}, bit {j}: {} != {want}", s.llr[j]);
            }
            // the tanh rule over the marginals, not P(L0 flipped | syndrome): mechanisms 0 and 3 correlate
            let q: f64 = (0..dem.len()).filter(|&j| dem.obss(j).contains(&0)).map(|j| 1.0 - 2.0 * marg[j]).product();
            let mut logit = [0f32];
            g.logits(&s.llr, &mut logit);
            let want = ((1.0 - q) / (1.0 + q)).ln();
            assert!((logit[0] as f64 - want).abs() < 1e-4, "syndrome {syn:?}: {} != {want}", logit[0]);
        }
    }

    // lanes.rs's product-sum without cycle skip, on x = tanh(c2b / 2) and th = tanh(b2c / 2)
    fn plain_ratio(g: &Graph, syn: &[u8], max_iter: usize) -> (Vec<f64>, bool) {
        let (n, nnz) = (g.cols.len(), g.edge_col.len());
        let (mut x, mut th) = (vec![0.0; nnz], vec![0.0; nnz]);
        (0..n).for_each(|j| g.col(j).iter().for_each(|&e| th[e as usize] = g.th0[j]));
        let nd = |x: &[f64], j: usize, part: &[u32]| {
            let n = part.iter().fold(g.p[j], |t, &e| t * (1.0 - x[e as usize]));
            (n, part.iter().fold(1.0 - g.p[j], |t, &e| t * (1.0 + x[e as usize])))
        };
        let out = |x: &[f64]| -> (Vec<f64>, Vec<u8>) {
            (0..n).map(|j| nd(x, j, g.col(j))).map(|(n, d)| (-(n / d).ln(), (n >= d && n + d > 0.0) as u8)).unzip()
        };
        for _ in 0..max_iter {
            for i in 0..g.m {
                let (lo, hi) = g.edges(i);
                for e in lo..hi {
                    let pre = (lo..e).fold(1.0, |t, f| t * th[f]);
                    let q = pre * (e + 1..hi).rev().fold(1.0, |t, f| t * th[f]);
                    x[e] = if syn[i] != 0 { -q } else { q };
                }
            }
            for j in 0..n {
                let col = g.col(j);
                for (k, &e) in col.iter().enumerate() {
                    let ((n0, d0), rest) = (nd(&x, j, &col[..k]), &col[k + 1..]);
                    let n = n0 * rest.iter().rev().fold(1.0, |t, &f| t * (1.0 - x[f as usize]));
                    let d = d0 * rest.iter().rev().fold(1.0, |t, &f| t * (1.0 + x[f as usize]));
                    th[e as usize] = (d - n) / (d + n);
                }
            }
            let (llr, dec) = out(&x);
            if reproduces(g, &dec, syn) {
                return (llr, true);
            }
        }
        (out(&x).0, false)
    }

    fn plain_bp(g: &Graph, syn: &[u8], max_iter: usize, min_sum: bool) -> (Vec<f64>, bool) {
        let (n, nnz) = (g.cols.len(), g.edge_col.len());
        let (mut c2b, mut b2c, mut llr) = (vec![0.0; nnz], vec![0.0; nnz], vec![0.0; n]);
        (0..n).for_each(|j| g.col(j).iter().for_each(|&e| b2c[e as usize] = g.llr0[j]));
        for _ in 0..max_iter {
            for i in 0..g.m {
                let (lo, hi) = g.edges(i);
                for e in lo..hi {
                    c2b[e] = if min_sum {
                        let odd = syn[i] as usize + (lo..hi).filter(|&f| f != e && b2c[f] <= 0.0).count();
                        let mag = (lo..hi).filter(|&f| f != e).map(|f| b2c[f].abs()).fold(f64::MAX, |a, b| if b < a { b } else { a });
                        if odd & 1 == 1 { -mag } else { mag }
                    } else {
                        // ldpc's order: the product of the edges before e, then of those after it
                        let pre = (lo..e).fold(1.0, |t, f| t * (b2c[f] / 2.0).tanh());
                        let suf = (e + 1..hi).rev().fold(1.0, |t, f| t * (b2c[f] / 2.0).tanh());
                        let x = pre * suf;
                        (if syn[i] != 0 { -1.0 } else { 1.0 }) * ((1.0 + x) / (1.0 - x)).ln()
                    };
                }
            }
            for j in 0..n {
                let col = g.col(j);
                llr[j] = col.iter().fold(g.llr0[j], |a, &e| a + c2b[e as usize]);
                let mut t = g.llr0[j];
                for &e in col {
                    b2c[e as usize] = t;
                    t += c2b[e as usize];
                }
                let mut t = 0.0;
                for &e in col.iter().rev() {
                    b2c[e as usize] += t;
                    t += c2b[e as usize];
                }
            }
            if reproduces(g, &llr.iter().map(|&l| (l <= 0.0) as u8).collect::<Vec<_>>(), syn) {
                return (llr, true);
            }
        }
        (llr, false)
    }

    #[test]
    fn skipping_cycles_changes_no_bit() {
        let skips = SKIPS.load(std::sync::atomic::Ordering::Relaxed);
        let mut rng = Rng::new(5);
        for trial in 0..60 {
            let dem = random(&mut rng, 10, 30);
            let syn: Vec<u8> = (0..10).map(|_| rng.next_bool() as u8).collect();
            for (max_iter, min_sum) in [(3, false), (40, false), (333, false), (40, true), (333, true)] {
                let g = Graph::new(&dem, max_iter, min_sum, Post::None).unwrap();
                let mut s = g.scratch();
                s.syn.copy_from_slice(&syn);
                let ok = g.bp(&mut s, true);
                let (llr, want) = if min_sum { plain_bp(&g, &syn, max_iter as usize, true) } else { plain_ratio(&g, &syn, max_iter as usize) };
                let bits = |v: &[f64]| v.iter().map(|x| x.to_bits()).collect::<Vec<_>>();
                assert_eq!((ok, bits(&s.llr)), (want, bits(&llr)), "trial {trial}, max_iter {max_iter}, min_sum {min_sum}");
            }
        }
        assert!(SKIPS.load(std::sync::atomic::Ordering::Relaxed) > skips, "no case cycled: the test no longer covers the cycle skip");
    }

    #[test]
    fn lanes_answer_as_one_shot_alone() {
        let mut rng = Rng::new(9);
        for trial in 0..8 {
            let dem = random(&mut rng, 12, 40);
            let g = Graph::new(&dem, 200, false, Post::None).unwrap();
            let shots: Vec<Vec<u32>> = (0..37).map(|_| (0..12).filter(|_| rng.next_bool()).collect()).collect();
            let (fired, mut ptr) = (shots.concat(), vec![0]);
            shots.iter().for_each(|f| ptr.push(ptr.last().unwrap() + f.len()));
            let (mut w, mut got) = (g.lanes(), vec![None; shots.len()]);
            g.bp_lanes(&mut w, &fired, &ptr, true, |k, ok, w, l| {
                let (mut llr, mut dec) = (vec![0.0; g.cols.len()], vec![0; g.cols.len()]);
                g.read_lane(w, l, &mut llr, &mut dec);
                got[k] = Some((ok, llr.iter().map(|x| x.to_bits()).collect::<Vec<_>>()));
            });
            let mut s = g.scratch();
            for (k, f) in shots.iter().enumerate() {
                s.syn.fill(0);
                f.iter().for_each(|&d| s.syn[d as usize] = 1);
                let ok = g.bp(&mut s, true);
                assert_eq!(got[k], Some((ok, s.llr.iter().map(|x| x.to_bits()).collect())), "trial {trial}, shot {k}");
            }
        }
    }

    #[test]
    fn osd0_solves_a_full_rank_system() {
        let mut rng = Rng::new(7);
        for _ in 0..50 {
            let dem = random(&mut rng, 12, 40);
            let g = Graph::new(&dem, 0, false, Post::Osd(0)).unwrap();
            let mut s = g.scratch();
            s.llr.iter_mut().for_each(|l| *l = 10.0 * rng.next_f64() - 3.0);
            let syn: Vec<u8> = (0..12).map(|_| rng.next_bool() as u8).collect();
            let fired: Vec<u32> = (0..12).filter(|&d| syn[d as usize] == 1).collect();
            g.osd(&mut s, &fired, 0);
            assert!(reproduces(&g, &s.dec, &syn));
        }
    }

    #[test]
    fn combination_sweep_never_raises_the_weight() {
        let mut rng = Rng::new(11);
        for _ in 0..50 {
            let dem = random(&mut rng, 12, 40);
            let (g0, g7) = (Graph::new(&dem, 0, false, Post::Osd(0)).unwrap(), Graph::new(&dem, 0, false, Post::Osd(7)).unwrap());
            let (mut s0, mut s7) = (g0.scratch(), g7.scratch());
            s0.llr.iter_mut().for_each(|l| *l = 10.0 * rng.next_f64() - 3.0);
            s7.llr.copy_from_slice(&s0.llr);
            let syn: Vec<u8> = (0..12).map(|_| rng.next_bool() as u8).collect();
            let fired: Vec<u32> = (0..12).filter(|&d| syn[d as usize] == 1).collect();
            g0.osd(&mut s0, &fired, 0);
            g7.osd(&mut s7, &fired, 7);
            assert!(reproduces(&g7, &s7.dec, &syn));
            assert!(cost(&g7, &s7.dec) <= cost(&g0, &s0.dec) + 1e-12);
        }
        let dem = random(&mut rng, 12, 40);
        let g = Graph::new(&dem, 0, false, Post::Osd(7)).unwrap();
        let mut syn = BitMat::zeros(300, 12);
        (0..300).for_each(|r| (0..12).for_each(|d| syn.set(r, d, rng.next_u64().is_multiple_of(3))));
        let x = g.corrections(syn.as_rows()).unwrap();
        for r in 0..300 {
            let mut s = [false; 12];
            (0..dem.len()).filter(|&c| x.get(r, c)).for_each(|c| dem.dets(c).iter().for_each(|&d| s[d as usize] ^= true));
            assert!((0..12).all(|d| s[d] == syn.get(r, d)), "shot {r}");
        }
    }

    #[test]
    fn unexplained_detector_predicts_no_flip() {
        let dem = Dem::from_rows(3, 1, vec![(vec![0], vec![0], 0.1), (vec![0, 1], vec![], 0.2), (vec![2], vec![0], 0.0)]);
        let mut syn = BitMat::zeros(2, 3);
        syn.set(0, 0, true);
        syn.set(0, 2, true);
        syn.set(1, 0, true);
        let lsd = BpLsd::new(&dem, 0, 7).unwrap().decode(syn.as_rows());
        for out in [Bp::new(&dem, 0, false).unwrap().decode(syn.as_rows()), BpOsd::new(&dem, 0, 7).unwrap().decode(syn.as_rows()), lsd] {
            let out = out.unwrap();
            assert!(!out.predictions.get(0, 0) && out.predictions.get(1, 0));
        }
    }

    // a syndrome outside H's column space gives A +inf and -inf, so a NaN log-ratio
    fn contradiction(a_obs: Vec<u32>) -> Dem {
        Dem::from_rows(3, 1, vec![(vec![0, 1], a_obs, 0.1), (vec![2], vec![0], 0.2)])
    }

    #[test]
    fn contradicting_certainties_give_no_nan_and_no_clip() {
        let mut syn = BitMat::zeros(3, 3);
        [(0, 0), (1, 2), (2, 0), (2, 2)].into_iter().for_each(|(r, d)| syn.set(r, d, true));
        // the CPU's arithmetic: the GPU's f32 log domain stops at 37.4, never +inf
        let out = Bp::new(&contradiction(vec![0]), 0, false).unwrap().0.decode_cpu(syn.as_rows(), true).unwrap();
        assert_eq!((out.logits[0], out.predictions.get(0, 0)), (0.0, false));
        assert_eq!((out.logits[1], out.predictions.get(1, 0)), (f32::INFINITY, true));
        assert_eq!((out.logits[2], out.predictions.get(2, 0)), (0.0, true));
    }

    #[test]
    fn a_syndrome_with_no_solution_is_solved_on_the_pivot_rows() {
        let mut syn = BitMat::zeros(1, 3);
        syn.set(0, 0, true);
        syn.set(0, 2, true);
        let dem = contradiction(vec![]);
        for out in [BpOsd::new(&dem, 0, 7).unwrap().decode(syn.as_rows()), BpLsd::new(&dem, 0, 7).unwrap().decode(syn.as_rows())] {
            assert!(out.unwrap().predictions.get(0, 0));
        }
    }

    #[test]
    fn lsd_solves_every_syndrome() {
        let mut rng = Rng::new(13);
        for trial in 0..200 {
            let dem = random(&mut rng, 12, 40);
            let syn: Vec<u8> = (0..12).map(|_| rng.next_bool() as u8).collect();
            let fired: Vec<u32> = (0..12).filter(|&d| syn[d as usize] == 1).collect();
            let llr: Vec<f64> = (0..dem.len()).map(|_| if rng.next_u64() % 20 == 0 { f64::NAN } else { 10.0 * rng.next_f64() - 3.0 }).collect();
            for order in [0, 1, 7] {
                let g = Graph::new(&dem, 0, false, Post::Lsd(order)).unwrap();
                let mut s = g.scratch();
                lsd::solve(&g, &mut s.lsd, &fired, &llr, order, &mut s.dec);
                assert!(reproduces(&g, &s.dec, &syn), "trial {trial}, order {order}");
                assert!(s.lsd.clean(), "trial {trial}, order {order}");
            }
        }
        let dem = random(&mut rng, 12, 40);
        let g = Graph::new(&dem, 0, false, Post::Lsd(7)).unwrap();
        let mut syn = BitMat::zeros(300, 12);
        (0..300).for_each(|r| (0..12).for_each(|d| syn.set(r, d, rng.next_u64().is_multiple_of(3))));
        let x = g.corrections(syn.as_rows()).unwrap();
        for r in 0..300 {
            let mut s = [false; 12];
            (0..dem.len()).filter(|&c| x.get(r, c)).for_each(|c| dem.dets(c).iter().for_each(|&d| s[d as usize] ^= true));
            assert!((0..12).all(|d| s[d] == syn.get(r, d)), "shot {r}");
        }
    }

    #[test]
    fn nan_log_ratios_sort_last_whatever_their_sign() {
        // inf - inf is +NaN on aarch64 and -NaN on x86-64: the column order must not care
        let mut rng = Rng::new(3);
        let dem = random(&mut rng, 12, 40);
        let g = Graph::new(&dem, 0, false, Post::Osd(0)).unwrap();
        let mut s = g.scratch();
        s.llr.iter_mut().for_each(|l| *l = 10.0 * rng.next_f64() - 3.0);
        (s.llr[2], s.llr[5]) = (f64::NAN, -f64::NAN);
        g.osd(&mut s, &[], 0);
        let n = s.order.len();
        assert_eq!(&s.order[n - 2..], &[2, 5]);
        assert!(s.order[..n - 2].windows(2).all(|w| s.llr[w[0] as usize] <= s.llr[w[1] as usize]));
    }
}
