//! qliff-trellis: the trellis (beam) decoder of Google's tesseract-decoder
//! (https://github.com/quantumlib/tesseract-decoder, `src/tesseract_trellis.cc`; Copyright Google
//! LLC, Apache License 2.0), its wide kernel ranking "future-detcost" at scale 2.
//!
//! Where it differs from the library:
//! * any number of observables: one pair of masses per observable (its marginal);
//! * a rate is clipped to [1e-12, 1 - 1e-12] (the library drops a branch of probability 0);
//! * detectors are renumbered breadth first when that needs fewer words of frontier.
use qliff_core::decode::per_shot;
use qliff_core::error::invalid;
use qliff_core::{BitRows, Decoded, Decoder, Dem, Error, Result};
use std::cmp::Ordering;
use std::f64::consts::LN_2;

#[cfg(feature = "py")]
pub mod py;

/// The |logit| ceiling: a class with no mass counts as this much less likely than the other.
pub const CLIP: f64 = 60.0;
const INF: f64 = f64::INFINITY;
const NONE: u32 = u32::MAX;
const P_CLIP: f64 = 1e-12;
// a key is at most 8 words (512 open detectors); a wider key is one more arm of `by_width`
const WORDS: usize = 8;
/// ln(mass) is at most this above `coarse(mass)`: max(log2(1 + f) - f) ln 2 = 0.05966, plus rounding.
const BAND: f64 = 0.06;

/// The open detectors' parities, a bit each.
type Key<const W: usize> = [u64; W];

struct Term {
    /// Its bit in word `word` of the frontier before this mechanism; 0: this mechanism opens it.
    mask: u64,
    word: u8,
    det: u32,
    /// Future detcost while the detector disagrees with the shot: twice the least share (cost /
    /// detectors) among the mechanisms from this one on (`now`) or after it (`next`).
    now: f64,
    next: f64,
}

/// `len` bits from bit `sh` of word `src` of a frontier are bits `dst..` of the next one.
struct Run {
    src: u8,
    sh: u8,
    len: u8,
    dst: u16,
}

struct Layer {
    q: f64,
    p: f64,
    obs: Vec<u32>,
    /// The `stay` detectors a later mechanism still touches come first, then those it closes.
    terms: Vec<Term>,
    stay: usize,
    /// Frontier after from frontier before; empty when it closes nothing.
    runs: Vec<Run>,
    /// Its detectors that stay open, as bits of the frontier after it.
    flip: [u64; WORDS],
}

/// Trellis beam decoder: sums probability per logical class, with soft output.
pub struct Trellis {
    n_detectors: usize,
    n_observables: usize,
    beam: u32,
    layers: Vec<Layer>,
    /// Detectors some mechanism can flip; a shot that fires another has no explanation.
    live: Vec<bool>,
    /// Words of a state's key, 64 detectors each.
    words: usize,
}

/// The two children that differ by a layer's mechanism, keyed by the smaller state.
#[derive(Clone, Copy)]
struct Bucket<const W: usize> {
    key: Key<W>,
    pen: [f64; 2],
    used: u8,
}

#[derive(Clone, Copy, Default)]
struct Slot {
    stamp: u32,
    id: u32,
}

#[derive(Default)]
struct Scratch<const W: usize> {
    syn: Vec<u64>,
    /// `bit`: per term, its detector fired; `swap`: per observable, the layer's mechanism flips it.
    bit: Vec<bool>,
    swap: Vec<bool>,
    /// The kept children (2 * bucket + slot), read in place from the last layer's `pbuck`, `pmass`.
    par: Vec<u32>,
    pbuck: Vec<Bucket<W>>,
    pmass: Vec<f64>,
    /// Slot 0 is the smaller state; masses per child per observable (not flipped, flipped).
    buck: Vec<Bucket<W>>,
    bmass: Vec<f64>,
    /// Open addressing, key -> bucket; a slot stamped by another layer is empty.
    table: Vec<Slot>,
    stamp: u32,
    child: Vec<u32>,
    total: Vec<f64>,
    cpen: Vec<f64>,
    score: Vec<f64>,
    mt: Vec<(f64, u32)>,
    band: Vec<(f64, u32)>,
    ties: Vec<u32>,
    keep: Vec<bool>,
    mass: Vec<f64>,
}

#[inline(always)]
fn on(syn: &[u64], det: u32) -> bool {
    syn[det as usize >> 6] >> (det & 63) & 1 == 1
}

/// States in order: as numbers, the last word the most significant (the library's order).
#[inline(always)]
fn order<const W: usize>(a: &Key<W>, b: &Key<W>) -> Ordering {
    a.iter().rev().cmp(b.iter().rev())
}

/// `order(a, b) == Less` without a branch: half the time it is, at random.
#[inline(always)]
fn less<const W: usize>(a: &Key<W>, b: &Key<W>) -> bool {
    let (mut lt, mut eq) = (false, true);
    for (x, y) in a.iter().zip(b).rev() {
        lt |= eq & (x < y);
        eq &= x == y;
    }
    lt
}

/// A slot from the top bits of a product, which see every bit of the key (the low bits do not).
#[inline(always)]
fn hash<const W: usize>(key: &Key<W>, shift: u32) -> usize {
    let mut h = key[0].wrapping_mul(0x9E37_79B9_7F4A_7C15);
    for &w in &key[1..] {
        h = (h ^ w).wrapping_mul(0xBF58_476D_1CE4_E5B9);
    }
    (h >> shift) as usize
}

/// The state of child `c`: its bucket's key, with the mechanism's bits for slot 1.
#[inline(always)]
fn state<const W: usize>(buck: &[Bucket<W>], flip: &Key<W>, c: u32) -> Key<W> {
    let mut key = buck[c as usize >> 1].key;
    let m = (c as u64 & 1).wrapping_neg();
    key.iter_mut().zip(flip).for_each(|(a, b)| *a ^= b & m);
    key
}

/// Child masses: the parent's `src` times `r * w`, swapped where `flips`; `fresh` writes, else adds.
#[inline(always)]
fn pour(dst: &mut [f64], src: &[f64], flips: Option<&[bool]>, r: f64, w: f64, fresh: bool) {
    let put = |to: &mut f64, x: f64| if fresh { *to = x } else { *to += x };
    // one observable, the common case, without a loop
    if let ([a, b], &[m0, m1]) = (&mut *dst, src) {
        let (x, y) = if flips.is_some_and(|f| f[0]) { (m1, m0) } else { (m0, m1) };
        put(a, x * r * w);
        put(b, y * r * w);
        return;
    }
    match flips {
        None => dst.iter_mut().zip(src).for_each(|(to, &m)| put(to, m * r * w)),
        Some(flips) => {
            for ((to, m), &f) in dst.chunks_exact_mut(2).zip(src.chunks_exact(2)).zip(flips) {
                let (a, b) = if f { (m[1], m[0]) } else { (m[0], m[1]) };
                put(&mut to[0], a * r * w);
                put(&mut to[1], b * r * w);
            }
        }
    }
}

/// Mitchell's logarithm: the float's bits read as a number. ln(mass) is in [this, this + BAND].
#[inline(always)]
fn coarse(mass: f64) -> f64 {
    if mass >= f64::MIN_POSITIVE {
        (mass.to_bits() as f64 * (1.0 / (1u64 << 52) as f64) - 1023.0) * LN_2
    } else {
        -INF
    }
}

fn widest(dem: &Dem, order: &[usize]) -> usize {
    let mut last = vec![usize::MAX; dem.n_detectors as usize];
    for (i, &m) in order.iter().enumerate() {
        dem.dets(m).iter().for_each(|&d| last[d as usize] = i);
    }
    let (mut seen, mut open, mut most) = (vec![false; last.len()], 0usize, 0);
    for (i, &m) in order.iter().enumerate() {
        for &d in dem.dets(m) {
            open += !std::mem::replace(&mut seen[d as usize], true) as usize;
        }
        most = most.max(open);
        open -= dem.dets(m).iter().filter(|&&d| last[d as usize] == i).count();
    }
    most
}

/// The model's own order, or breadth-first numbering from a far detector when that needs fewer words;
/// only then, so a circuit's model is swept as the library sweeps it.
fn sweep(dem: &Dem, model: Vec<usize>) -> Vec<usize> {
    let nd = dem.n_detectors as usize;

    let mut near: Vec<Vec<u32>> = vec![Vec::new(); nd];
    for &m in &model {
        let dets = dem.dets(m);
        dets.iter().for_each(|&a| near[a as usize].extend(dets.iter().filter(|&&b| b != a)));
    }
    near.iter_mut().for_each(|n| {
        n.sort_unstable();
        n.dedup();
    });
    // a detector stamped `gen` is reached
    let (mut mark, mut gen, mut out, mut walk) = (vec![0u32; nd], 0u32, Vec::with_capacity(nd), Vec::new());
    let mut bfs = |from: u32, out: &mut Vec<u32>, gen: u32| {
        let at = out.len();
        mark[from as usize] = gen;
        out.push(from);
        let mut i = at;
        while i < out.len() {
            for &b in &near[out[i] as usize] {
                if mark[b as usize] != gen {
                    mark[b as usize] = gen;
                    out.push(b);
                }
            }
            i += 1;
        }
    };
    let mut done = vec![false; nd];
    for d in 0..nd as u32 {
        if done[d as usize] {
            continue;
        }
        // a far detector of d's component: the last one reached, three walks on
        let mut from = d;
        for _ in 0..3 {
            gen += 1;
            walk.clear();
            bfs(from, &mut walk, gen);
            from = walk[walk.len() - 1];
        }
        gen += 1;
        let at = out.len();
        bfs(from, &mut out, gen);
        out[at..].iter().for_each(|&x| done[x as usize] = true);
    }
    let mut pos = vec![0u32; nd];
    out.iter().enumerate().for_each(|(i, &d)| pos[d as usize] = i as u32);
    let mut bfs_order = model.clone();
    bfs_order.sort_by_cached_key(|&m| {
        let mut k: Vec<u32> = dem.dets(m).iter().map(|&d| pos[d as usize]).collect();
        k.sort_unstable();
        k
    });

    if widest(dem, &bfs_order).div_ceil(64) < widest(dem, &model).div_ceil(64) {
        bfs_order
    } else {
        model
    }
}

macro_rules! by_width {
    ($t:ident.$f:ident($($a:expr),*)) => {
        match $t.words {
            1 => $t.$f::<1>($($a),*),
            2 => $t.$f::<2>($($a),*),
            3 => $t.$f::<3>($($a),*),
            4 => $t.$f::<4>($($a),*),
            5 => $t.$f::<5>($($a),*),
            6 => $t.$f::<6>($($a),*),
            7 => $t.$f::<7>($($a),*),
            _ => $t.$f::<8>($($a),*),
        }
    };
}

impl Trellis {
    pub fn new(dem: &Dem, beam: u32) -> Result<Self> {
        dem.check()?;
        if beam == 0 {
            return invalid("beam", "be at least 1", beam);
        }
        // the sum over subsets takes every row as independent
        dem.independent("the model trellis decodes")?;
        Self::sweeping(dem, beam, sweep(dem, (0..dem.len()).filter(|&m| dem.p[m] > 0.0).collect()))
    }

    fn sweeping(dem: &Dem, beam: u32, mechs: Vec<usize>) -> Result<Self> {
        let nd = dem.n_detectors as usize;
        let mut last = vec![usize::MAX; nd];
        for (i, &m) in mechs.iter().enumerate() {
            dem.dets(m).iter().for_each(|&d| last[d as usize] = i);
        }

        let mut row = vec![INF; nd];
        let mut layers: Vec<Layer> = Vec::with_capacity(mechs.len());
        for &m in mechs.iter().rev() {
            let dets = dem.dets(m);
            let share = dem.weight(m, P_CLIP) / dets.len() as f64;
            let terms = dets
                .iter()
                .map(|&d| {
                    let next = row[d as usize];
                    let now = share.min(next);
                    row[d as usize] = now;
                    Term { mask: 0, word: 0, det: d, now: 2.0 * now, next: 2.0 * next }
                })
                .collect();
            let p = dem.p[m].clamp(P_CLIP, 1.0 - P_CLIP);
            layers.push(Layer { q: 1.0 - p, p, obs: dem.obss(m).to_vec(), terms, stay: 0, runs: Vec::new(), flip: [0; WORDS] });
        }
        layers.reverse();

        // `open`: bit -> detector, `at`: detector -> bit
        let (mut open, mut at) = (Vec::<u32>::new(), vec![NONE; nd]);
        let mut width = 0;
        for (i, y) in layers.iter_mut().enumerate() {
            for t in &mut y.terms {
                let bit = at[t.det as usize];
                if bit == NONE {
                    at[t.det as usize] = open.len() as u32;
                    open.push(t.det);
                } else {
                    (t.mask, t.word) = (1 << (bit & 63), (bit >> 6) as u8);
                }
            }
            width = width.max(open.len());
            if width > 64 * WORDS {
                return Err(Error::Unsupported(format!(
                    "The trellis decoder holds at most {} open detectors at once and this model needs more. \
                     Number the detectors in time order, or use another decoder.",
                    64 * WORDS
                )));
            }
            let (mut next, mut prev) = (0, usize::MAX);
            for bit in 0..open.len() {
                let det = open[bit];
                if last[det as usize] == i {
                    at[det as usize] = NONE;
                    continue;
                }
                match y.runs.last_mut() {
                    Some(r) if bit > 0 && prev == bit - 1 && bit & 63 != 0 => r.len += 1,
                    _ => y.runs.push(Run { src: (bit >> 6) as u8, sh: (bit & 63) as u8, len: 1, dst: next as u16 }),
                }
                prev = bit;
                at[det as usize] = next as u32;
                open[next] = det;
                next += 1;
            }
            if next == open.len() {
                y.runs.clear();
            }
            open.truncate(next);
            for t in &y.terms {
                let bit = at[t.det as usize];
                if bit != NONE {
                    y.flip[bit as usize >> 6] |= 1 << (bit & 63);
                }
            }
            // stable: each half keeps the mechanism's own order, so penalties add up as the library's
            y.terms.sort_by_key(|t| at[t.det as usize] == NONE);
            y.stay = y.terms.iter().filter(|t| at[t.det as usize] != NONE).count();
        }

        Ok(Trellis {
            n_detectors: nd,
            n_observables: dem.n_observables as usize,
            beam,
            layers,
            live: last.iter().map(|&i| i != usize::MAX).collect(),
            words: width.div_ceil(64).max(1),
        })
    }

    /// Leaves the final masses in `s.mass` (summing to 1) and returns ln z, mass * z being
    /// P(syndrome, class); None: no explanation.
    fn shot<const W: usize>(&self, s: &mut Scratch<W>, fired: &[u32]) -> Option<f64> {
        debug_assert_eq!(W, self.words);
        let k2 = 2 * self.n_observables.max(1);
        let beam = self.beam as usize;
        let Scratch { syn, bit, swap, par, pbuck, pmass, buck, bmass, table, stamp, child, total, cpen, score, mt, band, ties, keep, mass } = s;
        syn.clear();
        syn.resize(self.n_detectors.div_ceil(64), 0);
        for &d in fired {
            if !self.live[d as usize] {
                return None;
            }
            syn[d as usize >> 6] |= 1 << (d & 63);
        }
        let syn: &[u64] = syn;
        // the library's starting penalty: the same for every state, so only a score's rounding sees it
        let start = self.layers.first().map_or(0.0, |y| y.terms.iter().filter(|t| on(syn, t.det)).map(|t| t.now).sum::<f64>());
        par.clear();
        par.push(0);
        pbuck.clear();
        pbuck.push(Bucket { key: [0; W], pen: [start, 0.0], used: 1 });
        pmass.clear();
        pmass.extend((0..k2).map(|j| (j & 1 == 0) as u8 as f64));
        swap.clear();
        swap.resize(k2 / 2, false);
        // `r`: the last layer's 1 / tot, applied as read; `tprev`, `dw`: the last cut and bracket half-width
        let (mut pflip, mut r, mut ln_z, mut tprev, mut dw) = ([0u64; W], 1.0, 0.0, 0.0, 1.0);

        for y in &self.layers {
            bit.clear();
            bit.extend(y.terms.iter().map(|t| on(syn, t.det)));
            y.obs.iter().for_each(|&o| swap[o as usize] = true);
            let mut flip = [0u64; W];
            flip.copy_from_slice(&y.flip[..W]);
            let quiet = flip == [0u64; W];
            let (stay, go) = y.terms.split_at(y.stay);

            let cap = (4 * par.len()).next_power_of_two().max(16);
            if table.len() < cap {
                table.clear();
                table.resize(cap, Slot::default());
            }
            *stamp = stamp.wrapping_add(1);
            if *stamp == 0 {
                table.fill(Slot::default());
                *stamp = 1;
            }
            let (stamp, mask, shift) = (*stamp, cap - 1, 64 - cap.trailing_zeros());
            buck.clear();
            // a layer makes at most a bucket a state; a new bucket's slots are written, not added to
            if bmass.len() < 2 * k2 * par.len() {
                bmass.resize(2 * k2 * par.len(), 0.0);
            }

            for &c in par.iter() {
                let st = state(pbuck, &pflip, c);
                // the penalty without the mechanism (ap) and with it (pp)
                let pen = pbuck[c as usize >> 1].pen[c as usize & 1];
                let (mut ap, mut pp) = (pen, pen);
                for (t, &b) in stay.iter().zip(bit.iter()) {
                    let mis = (st[t.word as usize] & t.mask != 0) != b;
                    let prev = if mis && t.mask != 0 { t.now } else { 0.0 };
                    let next = if mis { t.next } else { 0.0 };
                    ap += next - prev;
                    pp += (t.next - next) - prev;
                }
                // a detector that closes here must agree with the shot: without the mechanism, or with it
                let (mut av, mut pv, mut pr) = (true, true, st);
                if !go.is_empty() {
                    for (t, &b) in go.iter().zip(&bit[y.stay..]) {
                        let mis = (st[t.word as usize] & t.mask != 0) != b;
                        av &= !mis;
                        pv &= mis;
                        let prev = if mis && t.mask != 0 { t.now } else { 0.0 };
                        ap -= prev;
                        pp -= prev;
                    }
                    if !av && !pv {
                        continue;
                    }
                    pr = [0; W];
                    for r in &y.runs {
                        let v = (st[r.src as usize] >> r.sh) & (u64::MAX >> (64 - r.len));
                        let (w, o) = (r.dst as usize >> 6, r.dst & 63);
                        pr[w] |= v << o;
                        if o + r.len as u16 > 64 {
                            pr[w + 1] |= v >> (64 - o);
                        }
                    }
                }
                // the two children share a bucket, keyed by the smaller: one probe for both
                let mut tg = pr;
                tg.iter_mut().zip(&flip).for_each(|(a, b)| *a ^= b);
                let low = !less(&tg, &pr);
                let m = (low as u64).wrapping_neg();
                let key: Key<W> = std::array::from_fn(|w| (pr[w] & m) | (tg[w] & !m));
                let (sa, sp) = (!low as usize, (low && !quiet) as usize);
                let mut i = hash(&key, shift);
                let (b, new) = loop {
                    let slot = &mut table[i];
                    if slot.stamp != stamp {
                        *slot = Slot { stamp, id: buck.len() as u32 };
                        buck.push(Bucket { key, pen: [0.0; 2], used: 0 });
                        break (buck.len() - 1, true);
                    }
                    if buck[slot.id as usize].key == key {
                        break (slot.id as usize, false);
                    }
                    i = (i + 1) & mask;
                };
                // the first penalty stays (equal up to rounding); branch-free, as the survivor is a coin toss
                let (wa, wp) = (if av { y.q } else { 0.0 }, if pv { y.p } else { 0.0 });
                let u = &mut buck[b];
                u.pen[sa] = if av && u.used >> sa & 1 == 0 { ap } else { u.pen[sa] };
                u.used |= (av as u8) << sa;
                u.pen[sp] = if pv && u.used >> sp & 1 == 0 { pp } else { u.pen[sp] };
                u.used |= (pv as u8) << sp;
                // a quiet layer's other slot is never reached nor read
                let src = &pmass[c as usize * k2..][..k2];
                pour(&mut bmass[(2 * b + sa) * k2..][..k2], src, None, r, wa, new);
                let flips = (!y.obs.is_empty()).then_some(&swap[..]);
                pour(&mut bmass[(2 * b + sp) * k2..][..k2], src, flips, r, wp, new && sp != sa);
            }
            y.obs.iter().for_each(|&o| swap[o as usize] = false);

            // Bucket by bucket, the library's order of adding masses. The exact score is in [c, c + BAND]
            // for coarse c: with tc the beam-th largest c, over tc + BAND is in, under tc - BAND out, and
            // only the band takes a real logarithm. tc moves little, so select in the narrowest of four
            // brackets around the last one that holds the beam-th.
            let nb = buck.len();
            child.resize(2 * nb, 0);
            total.resize(2 * nb, 0.0);
            cpen.resize(2 * nb, 0.0);
            score.resize(2 * nb, 0.0);
            let th = [tprev - 4.0 * dw, tprev - dw, tprev + dw, tprev + 4.0 * dw];
            let (mut n, mut over) = (0, [0usize; 4]);
            for (b, u) in buck.iter().enumerate() {
                for slot in 0..2 {
                    let c = 2 * b + slot;
                    let (m, pen, on) = (bmass[c * k2] + bmass[c * k2 + 1], u.pen[slot], (u.used >> slot & 1) as usize);
                    let v = coarse(m) - pen;
                    (child[n], total[n], cpen[n], score[n]) = (c as u32, m, pen, v);
                    over.iter_mut().zip(&th).for_each(|(k, &t)| *k += on & (v > t) as usize);
                    n += on;
                }
            }
            let (child, total, cpen, score) = (&child[..n], &total[..n], &cpen[..n], &score[..n]);
            par.clear();
            let mut tot = 0.0;
            if n <= beam {
                par.extend_from_slice(child);
                tot = total.iter().fold(0.0, |a, &m| a + m);
            } else {
                let a = (0..4).rev().find(|&k| over[k] >= beam);
                let (lo, hi, up) = match a {
                    None => (-INF, th[0], over[0]),
                    Some(3) => (th[3], INF, 0),
                    Some(k) => (th[k], th[k + 1], over[k + 1]),
                };
                mt.resize(n, (0.0, 0));
                let mut mid = 0;
                for (j, &v) in score.iter().enumerate() {
                    mt[mid] = (v, j as u32);
                    mid += ((a.is_none() || v > lo) && v <= hi) as usize;
                }
                dw = match a {
                    Some(1) => (dw * if mid > 192 { 0.7 } else if mid < 48 { 1.4 } else { 1.0 }).max(0.13),
                    _ => (dw * 2.0).min(1e3),
                };
                let tc = mt[..mid].select_nth_unstable_by(beam - 1 - up, |a, b| b.0.total_cmp(&a.0)).1 .0;
                tprev = tc;
                // search inside the bracket when it holds [tc - BAND, tc + BAND], else all children
                let (sure, edge) = (tc + BAND, tc - BAND);
                let inside = lo < edge && sure <= hi;
                let mut kept = if inside { up } else { 0 };
                band.resize(n, (0.0, 0));
                let mut nband = 0;
                let mut take = |v: f64, j: u32| {
                    kept += (v > sure) as usize;
                    band[nband] = (0.0, j);
                    nband += (v >= edge && v <= sure) as usize;
                };
                if inside {
                    mt[..mid].iter().for_each(|&(v, j)| take(v, j));
                } else {
                    score.iter().enumerate().for_each(|(j, &v)| take(v, j as u32));
                }
                let band = &mut band[..nband];
                for x in band.iter_mut() {
                    let m = total[x.1 as usize];
                    x.0 = if m >= f64::MIN_POSITIVE { m.ln() - cpen[x.1 as usize] } else { -INF };
                }
                // fewer than `beam` are over tc + BAND and at least `beam` are at or over tc - BAND
                let need = beam - kept;
                let tau = band.select_nth_unstable_by(need - 1, |a, b| b.0.total_cmp(&a.0)).1 .0;
                keep.clear();
                keep.resize(n, false);
                ties.clear();
                for &(v, j) in band.iter() {
                    if v > tau {
                        keep[j as usize] = true;
                        kept += 1;
                    } else if v == tau {
                        ties.push(j);
                    }
                }
                let bk: &[Bucket<W>] = buck;
                ties.sort_unstable_by(|&a, &b| order(&state(bk, &flip, child[a as usize]), &state(bk, &flip, child[b as usize])));
                for &j in ties.iter().take(beam - kept) {
                    keep[j as usize] = true;
                }
                par.resize(n, 0);
                let mut k = 0;
                for j in 0..n {
                    let kj = score[j] > sure || keep[j];
                    par[k] = child[j];
                    tot += if kj { total[j] } else { 0.0 };
                    k += kj as usize;
                }
                par.truncate(k);
            }
            std::mem::swap(pbuck, buck);
            std::mem::swap(pmass, bmass);
            pflip = flip;
            if par.is_empty() {
                return None;
            }
            // masses stay near 1 however long the sweep (times 1 / tot, as the library does)
            r = 1.0;
            if tot != 0.0 {
                r = 1.0 / tot;
                ln_z += tot.ln();
                tprev -= tot.ln();
            }
        }
        mass.clear();
        for &c in par.iter() {
            mass.extend(pmass[c as usize * k2..][..k2].iter().map(|m| m * r));
        }
        Some(ln_z)
    }

    /// One shot's logit per observable, ln(mass flipped / mass not), clipped. 0: no explanation.
    fn soft<const W: usize>(&self, s: &mut Scratch<W>, fired: &[u32], out: &mut [f64]) -> Result<()> {
        // a bit table's padding bits are zero
        if let Some(&det) = fired.last().filter(|&&det| det as usize >= self.n_detectors) {
            return invalid("syndromes", "have zero padding bits", det);
        }
        out.fill(0.0);
        if out.is_empty() || self.shot(s, fired).is_none() {
            return Ok(());
        }
        for (z, m) in out.iter_mut().zip(s.mass.chunks_exact(2)) {
            if m[0] + m[1] > 0.0 {
                *z = (m[1] / m[0]).ln().clamp(-CLIP, CLIP);
            }
        }
        Ok(())
    }

    fn run<const W: usize>(&self, syndromes: BitRows<'_>) -> Result<Decoded> {
        let no = self.n_observables;
        let init = || (Scratch::<W>::default(), vec![0.0f64; no]);
        per_shot(syndromes, self.n_detectors, no, true, init, |(s, soft), fired, pred, logit| {
            self.soft(s, fired, soft)?;
            for (o, (l, &z)) in logit.iter_mut().zip(soft.iter()).enumerate() {
                *l = z as f32;
                // predict from the f32 logit handed back, so the two agree
                pred[o >> 3] |= ((*l > 0.0) as u8) << (o & 7);
            }
            Ok(())
        })
    }

    fn wide<const W: usize>(&self, syndromes: BitRows<'_>) -> Result<Vec<f64>> {
        if syndromes.bits != self.n_detectors {
            return invalid("syndromes", &format!("have {} detectors", self.n_detectors), syndromes.bits);
        }
        let no = self.n_observables;
        let (mut s, mut fired, mut out) = (Scratch::<W>::default(), Vec::new(), vec![0.0; syndromes.rows * no]);
        for r in 0..syndromes.rows {
            fired.clear();
            syndromes.ones(r, &mut fired);
            self.soft(&mut s, &fired, &mut out[r * no..(r + 1) * no])?;
        }
        Ok(out)
    }

    /// The logits in f64, shot-major, before `decode` rounds them to f32 (one core: it is for tests).
    pub fn logits(&self, syndromes: BitRows<'_>) -> Result<Vec<f64>> {
        by_width!(self.wide(syndromes))
    }
}

impl Decoder for Trellis {
    fn n_detectors(&self) -> usize {
        self.n_detectors
    }

    fn n_observables(&self) -> usize {
        self.n_observables
    }

    fn decode(&self, syndromes: BitRows<'_>) -> Result<Decoded> {
        by_width!(self.run(syndromes))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use qliff_core::rng::Rng;
    use qliff_core::BitMat;
    use std::collections::HashSet;

    /// A beam nothing here fills: the sweep is exact.
    const UNCUT: u32 = u32::MAX;

    fn rows(nd: usize, shots: &[Vec<u32>]) -> BitMat {
        let mut m = BitMat::zeros(shots.len(), nd);
        for (r, fired) in shots.iter().enumerate() {
            fired.iter().for_each(|&d| m.set(r, d as usize, true));
        }
        m
    }

    fn fired_of(syn: usize) -> Vec<u32> {
        (0..usize::BITS).filter(|&d| syn >> d & 1 == 1).collect()
    }

    /// A model has no basis; tests/algo/test_decoders.py runs the decoder on codes in X and in Z.
    fn random_dem(rng: &mut Rng, no: u32) -> Dem {
        let nd = 3 + (rng.next_u64() % 7) as u32;
        let ne = 4 + rng.next_u64() % 11;
        let mut out = Vec::new();
        for _ in 0..ne {
            let dets: Vec<u32> = (0..nd).filter(|_| rng.next_u64() % 3 == 0).collect();
            let obs: Vec<u32> = (0..no).filter(|_| rng.next_bool()).collect();
            let p = if rng.next_u64() % 8 == 0 { 0.0 } else { (1 + rng.next_u64() % 900_000) as f64 / 1e6 };
            out.push((dets, obs, p));
        }
        Dem::from_rows(nd, no, out)
    }

    /// mass[syndrome][observable][class] by summing every set of mechanisms.
    fn brute(dem: &Dem) -> Vec<Vec<[f64; 2]>> {
        let mut mass = vec![vec![[0.0; 2]; dem.n_observables as usize]; 1 << dem.n_detectors];
        for set in 0u32..1 << dem.len() {
            let (mut syn, mut flips, mut w) = (0usize, 0u32, 1.0);
            for m in 0..dem.len() {
                if set >> m & 1 == 1 {
                    dem.dets(m).iter().for_each(|&d| syn ^= 1 << d);
                    dem.obss(m).iter().for_each(|&o| flips ^= 1 << o);
                    w *= dem.p[m];
                } else {
                    w *= 1.0 - dem.p[m];
                }
            }
            for (o, pair) in mass[syn].iter_mut().enumerate() {
                pair[(flips >> o & 1) as usize] += w;
            }
        }
        mass
    }

    /// The decoder's mass[observable][class] of a shot, not normalised.
    fn masses<const W: usize>(t: &Trellis, fired: &[u32]) -> Option<Vec<[f64; 2]>> {
        assert_eq!(t.words, W);
        let mut s = Scratch::<W>::default();
        let z = t.shot(&mut s, fired)?.exp();
        Some(s.mass.chunks_exact(2).take(t.n_observables).map(|m| [m[0] * z, m[1] * z]).collect())
    }

    fn close(a: f64, b: f64) -> bool {
        (a - b).abs() <= 1e-10 * a.abs().max(b.abs())
    }

    fn logit(pair: [f64; 2]) -> f64 {
        if pair[0] + pair[1] > 0.0 {
            (pair[1] / pair[0]).ln().clamp(-CLIP, CLIP)
        } else {
            0.0
        }
    }

    #[test]
    fn repetition_code_by_hand() {
        // ends 0 (flips the observable) and 1, middle 0-1; detector 2 touched by nothing
        let rep = |end: f64, mid: f64| Dem::from_rows(3, 1, vec![(vec![0], vec![0], end), (vec![0, 1], vec![], mid), (vec![1], vec![], end)]);
        let shots = rows(3, &[vec![], vec![0], vec![1], vec![0, 1], vec![2], vec![0, 2]]);
        let flips = |out: &Decoded| (0..6).map(|r| out.predictions.get(r, 0) as u8).collect::<Vec<_>>();

        // odds of a flip: none 0.1^3 / 0.9^3; 0: 9; 1: 1/9; both: 1/9; detector 2: no explanation
        let t = Trellis::new(&rep(0.1, 0.1), 1024).unwrap();
        let out = t.decode(shots.as_rows()).unwrap();
        let want = [(1.0f64 / 729.0).ln(), 9.0f64.ln(), (1.0f64 / 9.0).ln(), (1.0f64 / 9.0).ln(), 0.0, 0.0];
        assert_eq!(flips(&out), [0, 1, 0, 0, 0, 0]);
        for ((got, rounded), want) in t.logits(shots.as_rows()).unwrap().iter().zip(&out.logits).zip(want) {
            assert!((got - want).abs() < 1e-12, "{got} is not {want}");
            assert_eq!(*rounded, *got as f32);
        }
        assert_eq!(flips(&Trellis::new(&rep(0.2, 0.001), 1024).unwrap().decode(shots.as_rows()).unwrap()), [0, 1, 0, 1, 0, 0]);

        assert!(Trellis::new(&rep(0.1, 0.1), 0).is_err());
        assert!(t.decode(rows(4, &[vec![3]]).as_rows()).is_err());
        let blind = Trellis::new(&Dem::from_rows(2, 0, vec![(vec![0, 1], vec![], 0.1)]), 1024).unwrap();
        let out = blind.decode(rows(2, &[vec![0, 1], vec![0]]).as_rows()).unwrap();
        assert_eq!((out.predictions.rows, out.predictions.bits, out.logits.len()), (2, 0, 0));
    }

    #[test]
    fn an_uncut_beam_is_brute_force() {
        let mut rng = Rng::new(18);
        for trial in 0..60 {
            let dem = random_dem(&mut rng, 1 + trial % 3);
            let (t, exact) = (Trellis::new(&dem, UNCUT).unwrap(), brute(&dem));
            for (syn, want) in exact.iter().enumerate() {
                match masses::<1>(&t, &fired_of(syn)) {
                    Some(got) => {
                        for (g, w) in got.iter().zip(want) {
                            assert!(close(g[0], w[0]) && close(g[1], w[1]), "trial {trial}, syndrome {syn}: {g:?} is not {w:?}");
                        }
                    }
                    None => assert!(want.iter().all(|w| w[0] + w[1] == 0.0), "trial {trial}, syndrome {syn}: lost"),
                }
            }
            let all = rows(dem.n_detectors as usize, &(0..exact.len()).map(fired_of).collect::<Vec<_>>());
            let (soft, out) = (t.logits(all.as_rows()).unwrap(), t.decode(all.as_rows()).unwrap());
            let no = dem.n_observables as usize;
            for (syn, want) in exact.iter().enumerate() {
                for o in 0..no {
                    let z = soft[syn * no + o];
                    assert!((z - logit(want[o])).abs() < 1e-9, "trial {trial}, syndrome {syn}: logit {z}");
                    assert_eq!(out.logits[syn * no + o], z as f32);
                    assert_eq!(out.predictions.get(syn, o), z as f32 > 0.0);
                }
            }
        }
    }

    #[test]
    fn a_cut_beam_stays_below_exact() {
        let (mut rng, mut lost) = (Rng::new(19), 0);
        for trial in 0..60 {
            let dem = random_dem(&mut rng, 1 + trial % 3);
            let exact = brute(&dem);
            let all = rows(dem.n_detectors as usize, &(0..exact.len()).map(fired_of).collect::<Vec<_>>());
            for beam in [1, 2, 3, 5] {
                let t = Trellis::new(&dem, beam).unwrap();
                for (syn, want) in exact.iter().enumerate() {
                    // a cut only loses mass
                    for (g, w) in masses::<1>(&t, &fired_of(syn)).unwrap_or_default().iter().zip(want) {
                        assert!(g[0] <= w[0] * (1.0 + 1e-9) && g[1] <= w[1] * (1.0 + 1e-9), "trial {trial}, beam {beam}, syndrome {syn}: {g:?} over {w:?}");
                        lost += (g[0] + g[1] < (w[0] + w[1]) * 0.999) as usize;
                    }
                }
                let out = t.decode(all.as_rows()).unwrap();
                assert!(out.logits.iter().all(|z| z.abs() <= CLIP as f32));
            }
        }
        assert!(lost > 0, "no beam ever cut: the test tested nothing");
    }

    #[test]
    fn a_frontier_wider_than_a_word() {
        // detector 100 + j opens with {j, 100 + j} and closes with {100 + j}: the masses are the small
        // model's times the probability of the 70 answers, its bits crossing the word boundary
        let mut rng = Rng::new(20);
        let rate = |j: u32| (0.01 + 0.002 * j as f64, 0.3 - 0.003 * j as f64);
        for trial in 0..12 {
            let small = random_dem(&mut rng, 1 + trial % 2);
            let mut mechs: Vec<(Vec<u32>, Vec<u32>, f64)> =
                (0..small.len()).map(|m| (small.dets(m).iter().map(|d| d + 80).collect(), small.obss(m).to_vec(), small.p[m])).collect();
            for j in 0..70 {
                mechs.push((vec![j, 100 + j], vec![], rate(j).0));
                mechs.push((vec![100 + j], vec![], rate(j).1));
            }
            // in the model's order: 70 open; breadth first, two
            let t = in_model_order(&Dem::from_rows(170, small.n_observables, mechs), UNCUT).unwrap();
            for (syn, want) in brute(&small).iter().enumerate() {
                let (mut low, mut high, mut scale) = (Vec::new(), Vec::new(), 1.0);
                for j in 0..70 {
                    let (first, both) = (rng.next_bool(), rng.next_bool());
                    if first {
                        low.push(j);
                    }
                    if both {
                        high.push(100 + j);
                    }
                    let (a, b) = rate(j);
                    scale *= (if first { a } else { 1.0 - a }) * (if first != both { b } else { 1.0 - b });
                }
                let fired: Vec<u32> = low.into_iter().chain(fired_of(syn).iter().map(|d| d + 80)).chain(high).collect();
                match masses::<2>(&t, &fired) {
                    Some(got) => {
                        for (g, w) in got.iter().zip(want) {
                            assert!(close(g[0], w[0] * scale) && close(g[1], w[1] * scale), "trial {trial}, syndrome {syn}: {g:?} is not {scale} x {w:?}");
                        }
                    }
                    None => assert!(want.iter().all(|w| w[0] + w[1] == 0.0), "trial {trial}, syndrome {syn}: lost"),
                }
            }
        }
    }

    #[test]
    fn a_split_model_is_refused() {
        let mut dem = Dem::from_rows(3, 1, vec![(vec![0], vec![0], 0.1), (vec![0, 1], vec![], 0.2), (vec![1, 2], vec![], 0.05)]);
        let plain = dem.clone();
        // rows 0 and 1 are the parts of one parent (dem.graphlike()): they fire together
        dem.origin = vec![0, 0, 1];
        assert!(matches!(Trellis::new(&dem, 8), Err(Error::Invalid(m)) if m.contains("graphlike")));
        dem.origin = vec![0, 1, 2];
        let shots = rows(3, &(0..8).map(fired_of).collect::<Vec<_>>());
        let logits = |m: &Dem| Trellis::new(m, UNCUT).unwrap().logits(shots.as_rows()).unwrap();
        assert_eq!(logits(&dem), logits(&plain));
    }

    /// Distinct first slots, in a table of 4096, of 1000 keys that differ only in the top 20
    /// bits of word `word`: about 890 for a hash that sees those bits.
    fn spread<const W: usize>(rng: &mut Rng, word: usize) -> usize {
        let base: Key<W> = std::array::from_fn(|_| rng.next_u64());
        let slot = |top: u64| {
            let mut key = base;
            key[word] = (key[word] & u64::MAX >> 20) | top << 44;
            hash(&key, 64 - 12)
        };
        (0..1000).map(|_| slot(rng.next_u64() >> 44)).collect::<HashSet<_>>().len()
    }

    #[test]
    fn states_that_differ_in_the_newest_detectors_spread() {
        let mut rng = Rng::new(21);
        for (w, n) in [(1, spread::<1>(&mut rng, 0)), (2, spread::<2>(&mut rng, 0)), (2, spread::<2>(&mut rng, 1))] {
            assert!(n > 800, "{w}-word keys: {n} slots of 1000");
        }
    }

    #[test]
    fn too_wide_a_frontier_is_refused() {
        // 600 open at once in the model's order, two breadth first
        let mechs = (0..600).flat_map(|j| [(vec![j, 1000 + j], vec![], 0.1), (vec![1000 + j], vec![0], 0.1)]).collect();
        let dem = Dem::from_rows(1600, 1, mechs);
        assert!(matches!(in_model_order(&dem, 8), Err(Error::Unsupported(_))));
        assert_eq!(Trellis::new(&dem, 8).unwrap().words, 1);
    }

    fn in_model_order(dem: &Dem, beam: u32) -> Result<Trellis> {
        Trellis::sweeping(dem, beam, (0..dem.len()).filter(|&m| dem.p[m] > 0.0).collect())
    }

    #[test]
    fn a_model_numbered_out_of_order_is_swept_in_order() {
        // 300 checks numbered at random: a quarter open at once in the model's order, two breadth first
        let (mut rng, n) = (Rng::new(22), 300u32);
        let mut label: Vec<u32> = (0..n).collect();
        for i in (1..n as usize).rev() {
            label.swap(i, (rng.next_u64() % (i as u64 + 1)) as usize);
        }
        let chain = |at: &dyn Fn(u32) -> u32| {
            let mut rows: Vec<(Vec<u32>, Vec<u32>, f64)> = (0..n - 1).map(|i| (vec![at(i), at(i + 1)], vec![], 0.01 + 0.001 * (i % 7) as f64)).collect();
            rows.push((vec![at(0)], vec![0], 0.02));
            rows.push((vec![at(n - 1)], vec![], 0.03));
            rows.iter_mut().for_each(|r| r.0.sort_unstable());
            Dem::from_rows(n, 1, rows)
        };
        let (plain, scrambled) = (chain(&|i| i), chain(&|i| label[i as usize]));
        assert!(in_model_order(&scrambled, 8).unwrap().words > 1, "the numbering is not out of order: the test tests nothing");
        let t = Trellis::new(&scrambled, UNCUT).unwrap();
        assert_eq!(t.words, 1);
        let shots: Vec<Vec<u32>> = (0..20).map(|_| (0..n).filter(|_| rng.next_u64().is_multiple_of(9)).collect()).collect();
        let relabelled: Vec<Vec<u32>> = shots.iter().map(|f| f.iter().map(|&i| label[i as usize]).collect()).collect();
        let want = Trellis::new(&plain, UNCUT).unwrap().logits(rows(n as usize, &shots).as_rows()).unwrap();
        let got = t.logits(rows(n as usize, &relabelled).as_rows()).unwrap();
        for (g, w) in got.iter().zip(&want) {
            assert!((g - w).abs() < 1e-9, "{g} is not {w}");
        }
    }
}
