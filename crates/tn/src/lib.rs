//! Maximum-likelihood decoders that contract a detector error model one mechanism at a time in
//! Cuthill-McKee order: `Mld` exactly, `Tn` as a matrix product state truncated at `max_bond`.
use qliff_core::decode::per_shot;
use qliff_core::error::{invalid, Error};
use qliff_core::{BitRows, Decoded, Decoder, Dem, Result};

mod mps;
#[cfg(all(feature = "gpu", not(target_os = "macos")))]
mod gpu;
#[cfg(feature = "py")]
pub mod py;

pub use mps::Tn;

/// Largest rank `Mld` holds (2^24 weights, 128 MB a thread), and the most observables either decoder takes.
pub const MAX_RANK: usize = 24;

/// Live mechanisms in sweep order; item o is observable o, item n_obs + d is detector d.
struct Sweep {
    n_obs: usize,
    dead: Vec<bool>,
    steps: Vec<Step>,
}

struct Step {
    p: f64,
    items: Vec<u32>,
    opens: Vec<u32>,
    closes: Vec<u32>,
}

impl Sweep {
    fn new(dem: &Dem) -> Result<Sweep> {
        dem.check()?;
        // the sum over error sets takes every row as independent
        dem.independent("the model mld and tn decode")?;
        let (nd, no) = (dem.n_detectors as usize, dem.n_observables as usize);
        if no > MAX_RANK {
            return Err(Error::Unsupported(format!(
                "mld and tn return 2^observables class weights, at most 2^{MAX_RANK}; this model has {no} observables."
            )));
        }
        let mut live = Vec::new();
        for m in 0..dem.len() {
            let items: Vec<u32> = dem.obss(m).iter().copied().chain(dem.dets(m).iter().map(|&d| d + no as u32)).collect();
            if dem.p[m] > 0.0 && !items.is_empty() {
                live.push((dem.p[m], items));
            }
        }
        // mechanisms sorted by their last detector in Cuthill-McKee order: few detectors open at once
        let rank = cuthill_mckee(nd, (0..dem.len()).map(|m| dem.dets(m)));
        live.sort_by_cached_key(|(_, items)| {
            let mut r: Vec<u32> = items.iter().filter(|&&x| x as usize >= no).map(|&x| rank[x as usize - no]).collect();
            r.sort_unstable();
            (r.last().copied(), r)
        });
        let (mut first, mut last) = (vec![usize::MAX; no + nd], vec![0; no + nd]);
        for (t, (_, items)) in live.iter().enumerate() {
            for &x in items {
                let x = x as usize;
                first[x] = first[x].min(t);
                last[x] = t;
            }
        }
        let steps = live
            .into_iter()
            .enumerate()
            .map(|(t, (p, items))| Step {
                p,
                opens: items.iter().copied().filter(|&x| first[x as usize] == t).collect(),
                closes: items.iter().copied().filter(|&x| x as usize >= no && last[x as usize] == t).collect(),
                items,
            })
            .collect();
        Ok(Sweep { n_obs: no, dead: (0..nd).map(|d| first[no + d] == usize::MAX).collect(), steps })
    }
}

fn cuthill_mckee<'a>(nd: usize, mechanisms: impl Iterator<Item = &'a [u32]>) -> Vec<u32> {
    let mut adj = vec![Vec::new(); nd];
    for dets in mechanisms {
        for &a in dets {
            adj[a as usize].extend(dets.iter().map(|&b| b as usize).filter(|&b| b != a as usize));
        }
    }
    adj.iter_mut().for_each(|a| {
        a.sort_unstable();
        a.dedup();
    });
    let bfs = |s: usize, seen: &mut [bool]| {
        let (mut out, mut i) = (vec![s], 0);
        seen[s] = true;
        while i < out.len() {
            let mut next: Vec<usize> = adj[out[i]].iter().copied().filter(|&y| !seen[y]).collect();
            next.sort_by_key(|&y| (adj[y].len(), y));
            next.iter().for_each(|&y| seen[y] = true);
            out.extend(next);
            i += 1;
        }
        out
    };
    let (mut seen, mut order) = (vec![false; nd], Vec::with_capacity(nd));
    while let Some(mut s) = (0..nd).filter(|&d| !seen[d]).min_by_key(|&d| (adj[d].len(), d)) {
        for _ in 0..4 {
            s = *bfs(s, &mut seen.clone()).last().unwrap();
        }
        order.extend(bfs(s, &mut seen));
    }
    let mut rank = vec![0; nd];
    order.iter().enumerate().for_each(|(i, &d)| rank[d] = i as u32);
    rank
}

fn position(items: &[u32], x: u32) -> usize {
    items.iter().position(|&y| y == x).expect("an open item")
}

trait Sweeper: Sync {
    type Scratch;
    fn dead(&self) -> &[bool];
    fn n_obs(&self) -> usize;
    fn scratch(&self) -> Self::Scratch;
    /// P(syndrome, class) per class (bit o = observable o) as `(w, e)`, the weights w * 2^e.
    // one scale for the whole state: a class past f64's range below the heaviest reads 0
    fn run<'a>(&self, s: &'a mut Self::Scratch, syn: &[bool]) -> (&'a [f64], i64);
}

/// Scales the largest entry into 2^-128..2^128 by an exact power of two; returns its log2.
pub(crate) fn rescale(a: &mut [f64]) -> i64 {
    let m = a.iter().fold(0.0f64, |m, x| m.max(x.abs()));
    if m == 0.0 || !m.is_finite() || (1.0 / BIG..=BIG).contains(&m) {
        return 0;
    }
    let k = (m.log2().round() as i32).clamp(-1000, 1000);
    let f = pow2(-k);
    a.iter_mut().for_each(|x| *x *= f);
    k as i64
}

const BIG: f64 = (1u128 << 127) as f64 * 2.0; // 2^128

/// 2^k, exact, for |k| <= 1022.
pub(crate) fn pow2(k: i32) -> f64 {
    f64::from_bits(((1023 + k) as u64) << 52)
}

/// x * 2^e, in steps `pow2` can take.
fn unscale(mut x: f64, mut e: i64) -> f64 {
    while e != 0 && x != 0.0 && x.is_finite() {
        let k = e.clamp(-1000, 1000);
        x *= pow2(k as i32);
        e -= k;
    }
    x
}

fn decode_all<D: Sweeper>(dec: &D, rows: BitRows<'_>) -> Result<Decoded> {
    let dead = dec.dead();
    per_shot(rows, dead.len(), dec.n_obs(), true, || (vec![false; dead.len()], dec.scratch()), |(syn, s), fired, pred, logits| {
        if fired.iter().all(|&f| !dead[f as usize]) {
            fired.iter().for_each(|&f| syn[f as usize] = true);
            finish(dec.run(s, syn).0, pred, logits);
            fired.iter().for_each(|&f| syn[f as usize] = false);
        }
        Ok(())
    })
}

/// Every shot's class weights, shot-major (`shots * 2^n_obs`).
fn weights_all<D: Sweeper>(dec: &D, rows: BitRows<'_>) -> Result<Vec<f64>> {
    let (dead, k) = (dec.dead(), 1usize << dec.n_obs());
    if rows.bits != dead.len() {
        return invalid("syndromes", &format!("have {} detectors", dead.len()), rows.bits);
    }
    let (mut syn, mut s, mut fired) = (vec![false; dead.len()], dec.scratch(), Vec::new());
    let mut out = vec![0.0; rows.rows * k];
    for r in 0..rows.rows {
        fired.clear();
        rows.ones(r, &mut fired);
        if fired.iter().all(|&f| !dead[f as usize]) {
            fired.iter().for_each(|&f| syn[f as usize] = true);
            let (w, e) = dec.run(&mut s, &syn);
            out[r * k..(r + 1) * k].iter_mut().zip(w).for_each(|(o, &x)| *o = unscale(x, e));
            fired.iter().for_each(|&f| syn[f as usize] = false);
        }
    }
    Ok(out)
}

/// The heaviest class (ties to the lower) and marginal logits; truncation's negative weights count as 0.
fn finish(w: &[f64], pred: &mut [u8], logits: &mut [f32]) {
    let pos = |c: usize| w[c].max(0.0);
    let total: f64 = (0..w.len()).map(pos).sum();
    if total <= 0.0 {
        return;
    }
    let best = (1..w.len()).fold(0, |b, c| if pos(c) > pos(b) { c } else { b });
    for (o, logit) in logits.iter_mut().enumerate() {
        let (mut on, mut off) = (0.0, 0.0);
        for c in 0..w.len() {
            if c >> o & 1 == 1 {
                on += pos(c);
            } else {
                off += pos(c);
            }
        }
        *logit = (on.ln() - off.ln()) as f32;
    }
    for o in 0..w.len().trailing_zeros() as usize {
        if best >> o & 1 == 1 {
            pred[o >> 3] |= 1 << (o & 7);
        }
    }
}

enum Op {
    /// One more bit, at the top, parity 0.
    Grow,
    /// The mechanism: (1 - p) v[x] + p v[x ^ mask].
    Flip(usize, f64),
    /// Keep the half where bit `.0` equals detector `.1`'s syndrome bit, drop the bit.
    Pin(u32, u32),
}

/// Exact maximum likelihood, the state a dense vector over the open parities.
pub struct Mld {
    n_obs: usize,
    dead: Vec<bool>,
    ops: Vec<Op>,
}

impl Mld {
    pub fn new(dem: &Dem) -> Result<Self> {
        let s = Sweep::new(dem)?;
        let no = s.n_obs;
        let (mut rank, mut peak) = (no, no);
        for st in &s.steps {
            rank += st.opens.iter().filter(|&&x| x as usize >= no).count();
            peak = peak.max(rank);
            rank -= st.closes.len();
        }
        if peak > MAX_RANK {
            return Err(Error::Unsupported(format!(
                "mld holds 2^rank weights a shot, rank at most {MAX_RANK}; this model peaks at rank {peak}. \
                 Decode it with tn(dem, max_bond)."
            )));
        }
        // bits[i]: the item on bit i of the state; the observables sit on the low bits throughout
        let mut bits: Vec<u32> = (0..no as u32).collect();
        let mut ops = Vec::new();
        for st in &s.steps {
            for &x in st.opens.iter().filter(|&&x| x as usize >= no) {
                ops.push(Op::Grow);
                bits.push(x);
            }
            ops.push(Op::Flip(st.items.iter().fold(0, |m, &x| m | 1 << position(&bits, x)), st.p));
            for &x in &st.closes {
                let b = position(&bits, x);
                ops.push(Op::Pin(b as u32, x - no as u32));
                bits.remove(b);
            }
        }
        Ok(Mld { n_obs: no, dead: s.dead, ops })
    }

    /// Every shot's class weights P(syndrome, class), shot-major, bit o of the class = observable o.
    pub fn weights(&self, syndromes: BitRows<'_>) -> Result<Vec<f64>> {
        weights_all(self, syndromes)
    }
}

impl Sweeper for Mld {
    type Scratch = Vec<f64>;

    fn dead(&self) -> &[bool] {
        &self.dead
    }

    fn n_obs(&self) -> usize {
        self.n_obs
    }

    fn scratch(&self) -> Vec<f64> {
        Vec::new()
    }

    fn run<'a>(&self, v: &'a mut Vec<f64>, syn: &[bool]) -> (&'a [f64], i64) {
        v.clear();
        v.resize(1 << self.n_obs, 0.0);
        v[0] = 1.0;
        let mut e = 0;
        for op in &self.ops {
            match *op {
                Op::Grow => {
                    let n = v.len();
                    v.resize(2 * n, 0.0);
                }
                Op::Flip(mask, p) => {
                    // pairs (x, x ^ mask), x with the mask's top bit clear
                    let (h, q) = (1usize << (usize::BITS - 1 - mask.leading_zeros()), 1.0 - p);
                    for base in (0..v.len()).step_by(2 * h) {
                        for x in base..base + h {
                            let (a, b) = (v[x], v[x ^ mask]);
                            v[x] = q * a + p * b;
                            v[x ^ mask] = q * b + p * a;
                        }
                    }
                }
                Op::Pin(bit, det) => {
                    let (w, s, half) = (1usize << bit, syn[det as usize] as usize, v.len() / 2);
                    for b in 0..half / w {
                        v.copy_within((2 * b + s) * w..(2 * b + s + 1) * w, b * w);
                    }
                    v.truncate(half);
                    e += rescale(v);
                }
            }
        }
        (v, e)
    }
}

impl Decoder for Mld {
    fn n_detectors(&self) -> usize {
        self.dead.len()
    }

    fn n_observables(&self) -> usize {
        self.n_obs
    }

    fn decode(&self, syndromes: BitRows<'_>) -> Result<Decoded> {
        decode_all(self, syndromes)
    }
}

#[cfg(test)]
pub(crate) mod tests {
    use super::*;
    use qliff_core::rng::Rng;
    use qliff_core::BitMat;

    pub(crate) fn random_dem(seed: u64, nd: u32, no: u32, m: usize) -> Dem {
        let mut rng = Rng::new(seed);
        let rows = (0..m)
            .map(|_| {
                let k = 1 + (rng.next_u64() % 3) as usize;
                let mut dets: Vec<u32> = (0..k).map(|_| (rng.next_u64() % nd as u64) as u32).collect();
                dets.sort_unstable();
                dets.dedup();
                let obs = (0..no).filter(|_| rng.next_f64() < 0.3).collect();
                (dets, obs, 0.01 + 0.3 * rng.next_f64())
            })
            .collect();
        Dem::from_rows(nd, no, rows)
    }

    #[test]
    fn a_split_model_is_refused() {
        let mut dem = Dem::from_rows(3, 1, vec![(vec![0], vec![0], 0.1), (vec![0, 1], vec![], 0.2), (vec![1, 2], vec![], 0.05)]);
        dem.origin = vec![0, 0, 1];
        assert!(matches!(Mld::new(&dem), Err(Error::Invalid(m)) if m.contains("graphlike")));
        assert!(matches!(Tn::new(&dem, 16), Err(Error::Invalid(m)) if m.contains("graphlike")));
        dem.origin = vec![0, 1, 2];
        assert!(Mld::new(&dem).is_ok() && Tn::new(&dem, 16).is_ok());
    }

    /// P(syndrome, class) over all 2^m fault sets, at `[syndrome * 2^no + class]`.
    pub(crate) fn brute(dem: &Dem) -> Vec<f64> {
        let (nd, no) = (dem.n_detectors, dem.n_observables);
        let mut w = vec![0.0; 1 << (nd + no)];
        for set in 0..1u64 << dem.len() {
            let (mut s, mut c, mut pr) = (0usize, 0usize, 1.0);
            for m in 0..dem.len() {
                if set >> m & 1 == 1 {
                    pr *= dem.p[m];
                    dem.dets(m).iter().for_each(|&d| s ^= 1 << d);
                    dem.obss(m).iter().for_each(|&o| c ^= 1 << o);
                } else {
                    pr *= 1.0 - dem.p[m];
                }
            }
            w[(s << no) | c] += pr;
        }
        w
    }

    /// Row r is syndrome r's bits.
    pub(crate) fn every_syndrome(nd: usize) -> BitMat {
        let mut syn = BitMat::zeros(1 << nd, nd);
        for r in 0..1 << nd {
            (0..nd).for_each(|j| syn.set(r, j, r >> j & 1 == 1));
        }
        syn
    }

    pub(crate) fn close(a: &[f64], b: &[f64], tol: f64) -> bool {
        a.len() == b.len() && a.iter().zip(b).all(|(x, y)| (x - y).abs() <= tol)
    }

    #[test]
    fn mld_equals_brute_force() {
        for seed in 0..20 {
            let dem = random_dem(seed, 5, 2, 10);
            let got = Mld::new(&dem).unwrap().weights(every_syndrome(5).as_rows()).unwrap();
            assert!(close(&got, &brute(&dem), 1e-14), "seed {seed}");
        }
    }

    #[test]
    fn decode_is_the_heaviest_class_with_marginal_logits() {
        let dem = random_dem(7, 5, 2, 10);
        let (syn, w) = (every_syndrome(5), brute(&dem));
        let out = Mld::new(&dem).unwrap().decode(syn.as_rows()).unwrap();
        for s in 0..32 {
            let c = &w[s * 4..s * 4 + 4];
            let total: f64 = c.iter().sum();
            let best = (1..4).fold(0, |b, k| if c[k] > c[b] { k } else { b });
            let want = if total > 0.0 { best } else { 0 };
            let got = out.predictions.get(s, 0) as usize | (out.predictions.get(s, 1) as usize) << 1;
            assert_eq!(got, want, "syndrome {s}");
            if total > 0.0 {
                let l0 = ((c[1] + c[3]).ln() - (c[0] + c[2]).ln()) as f32;
                let l = out.logits[s * 2];
                assert!(l == l0 || (l - l0).abs() <= 1e-4 * l0.abs().max(1.0), "syndrome {s}: {l} vs {l0}");
            }
        }
    }

    #[test]
    fn unexplained_syndrome_predicts_no_flip() {
        let dem = Dem::from_rows(3, 1, vec![(vec![0], vec![0], 0.4), (vec![0, 1], vec![], 0.1)]);
        let mut syn = BitMat::zeros(2, 3);
        syn.set(0, 0, true);
        syn.set(1, 0, true);
        syn.set(1, 2, true);
        let out = Mld::new(&dem).unwrap().decode(syn.as_rows()).unwrap();
        assert!(out.predictions.get(0, 0) && out.logits[0] > 0.0);
        assert!(!out.predictions.get(1, 0) && out.logits[1] == 0.0);
        let none = Dem::from_rows(2, 0, vec![(vec![0, 1], vec![], 0.1)]);
        let out = Mld::new(&none).unwrap().decode(every_syndrome(2).as_rows()).unwrap();
        assert!(out.predictions.data.is_empty() && out.logits.is_empty() && out.predictions.rows == 4);
    }

    fn line(first: u32, n: u32, p: f64, obs: bool) -> Vec<(Vec<u32>, Vec<u32>, f64)> {
        let mut rows: Vec<(Vec<u32>, Vec<u32>, f64)> = (first..first + n - 1).map(|j| (vec![j, j + 1], vec![], p)).collect();
        rows.push((vec![first], if obs { vec![0] } else { vec![] }, p));
        rows.push((vec![first + n - 1], vec![], p));
        rows
    }

    #[test]
    fn long_models_do_not_underflow() {
        // a defect at i on the 3-detector line has logit (2i - 2) ln(p / (1 - p))
        let p = 0.3;
        let mut rows = line(0, 3000, p, false);
        rows.extend(line(3000, 3, p, true));
        let dem = Dem::from_rows(3003, 1, rows);
        let mut syn = BitMat::zeros(2, 3003);
        syn.set(0, 3000, true);
        syn.set(1, 3002, true);
        let want = -2.0 * (p / (1.0 - p)).ln() as f32;
        let far = Dem::from_rows(3001, 1, line(0, 3001, p, true));
        let mut ends = BitMat::zeros(2, 3001);
        ends.set(0, 0, true);
        ends.set(1, 3000, true);
        for (name, dec, edge) in [
            ("mld", Box::new(Mld::new(&dem).unwrap()) as Box<dyn Decoder>, Box::new(Mld::new(&far).unwrap()) as Box<dyn Decoder>),
            ("tn", Box::new(crate::Tn::new(&dem, 4).unwrap()), Box::new(crate::Tn::new(&far, 4).unwrap())),
        ] {
            let out = dec.decode(syn.as_rows()).unwrap();
            assert!(out.predictions.get(0, 0) && !out.predictions.get(1, 0), "{name}");
            assert!((out.logits[0] - want).abs() < 1e-4 && (out.logits[1] + want).abs() < 1e-4, "{name}: {:?} against +-{want}", out.logits);
            let out = edge.decode(ends.as_rows()).unwrap();
            assert!(out.predictions.get(0, 0) && !out.predictions.get(1, 0) && out.logits[0] > 0.0 && out.logits[1] < 0.0, "{name}: {:?}", out.logits);
        }
    }

    #[test]
    fn too_big_is_unsupported_with_its_rank() {
        // all 30 detectors open at once, plus one observable: rank 31
        let rows = (0..30u32).flat_map(|a| (a + 1..30).map(move |b| (vec![a, b], vec![], 0.01))).collect();
        match Mld::new(&Dem::from_rows(30, 1, rows)) {
            Err(Error::Unsupported(m)) => assert!(m.contains("rank 31"), "{m}"),
            _ => panic!("a rank-31 model must be refused"),
        }
    }
}
