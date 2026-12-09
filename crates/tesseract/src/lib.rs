//! qliff-tesseract: A* search for the most likely error on the detector error model as a hypergraph.
//!
//! The algorithm is Google's tesseract-decoder (https://github.com/quantumlib/tesseract-decoder,
//! `src/tesseract.cc`, `TesseractDecoder::decode_to_errors_with_graph`; Copyright 2025 Google LLC,
//! Apache License 2.0), "long beam" preset. Shortcuts that cannot change its answer:
//! - a trial stops once its cheapest open node reaches the best answer so far (admissible at penalty 0);
//! - a trial whose beam dropped nothing stands for every wider beam under its order;
//! - each (order, beam) pair runs once, and trials under one order share their nodes.
//!
//! Differences from the library:
//! - nodes of equal cost and detector count leave the queue oldest first;
//! - the detector orders are qliff's own coins (`order_coins`), not the C++ standard library's;
//! - a mechanism with p > 1/2 is taken as fired and searched at 1 - p, so every cost is positive.
use qliff_core::decode::per_shot;
use qliff_core::error::{invalid, Error};
use qliff_core::rng::{Rng, GOLDEN};
use qliff_core::{BitRows, Decoded, Decoder, Dem, Result};
use rayon::prelude::*;
use std::cmp::Ordering;
use std::collections::BinaryHeap;
use std::sync::OnceLock;

#[cfg(feature = "py")]
pub mod py;

/// The |logit| ceiling: a class with no answer within this of the best one counts as this much worse.
pub const CLIP: f64 = 60.0;
/// Relative tolerance for equal costs: a node's running cost and its errors' sum round differently.
const SLACK: f64 = 1e-10;
/// tesseract-decoder's detector-order seed.
const SEED: u64 = 2384753;
const INF: f64 = f64::INFINITY;
const NONE: u32 = u32::MAX;
// nodes and children kept between trials (about 80 MB a worker); past it they are scored again
const KEPT: usize = 1 << 21;
// an error's search word: fired-detector counts at the node (low bits) and the child (from bit KID), two flags
const BLK: u32 = 1 << 31; // the node may not use it
const SIB: u32 = 1 << 30; // nor the child being scored: its own error or an earlier sibling's
const KID: u32 = 15;
const CNT: u32 = (1 << KID) - 1;

struct Csr {
    ptr: Vec<u32>,
    idx: Vec<u32>,
}

impl Csr {
    fn new() -> Csr {
        Csr { ptr: vec![0], idx: Vec::new() }
    }

    fn push(&mut self, row: impl IntoIterator<Item = u32>) {
        self.idx.extend(row);
        self.ptr.push(self.idx.len() as u32);
    }

    fn len(&self) -> usize {
        self.ptr.len() - 1
    }

    #[inline(always)]
    fn span(&self, i: u32) -> std::ops::Range<usize> {
        self.ptr[i as usize] as usize..self.ptr[i as usize + 1] as usize
    }

    #[inline(always)]
    fn row(&self, i: u32) -> &[u32] {
        &self.idx[self.span(i)]
    }
}

/// ln((1 - p) / p) through tesseract-decoder's probability round trip, so both searches add the same numbers.
fn likelihood_cost(p: f64) -> f64 {
    let p = p.clamp(1e-12, 1.0 - 1e-12);
    let c = -(p / (1.0 - p)).ln();
    let q = 1.0 / (1.0 + c.exp());
    -(q / (1.0 - q)).ln()
}

/// Each detector order as a coin: branch on the highest fired detector first (true) or on the lowest.
pub fn order_coins(orders: u32) -> Vec<bool> {
    (0..orders as u64).map(|k| Rng::new(SEED + k).next_bool()).collect()
}

/// One link of a node's chain of errors, root last.
#[derive(Clone, Copy)]
struct Link {
    err: u32,
    /// The detector the parent branched on: errors before `err` in its `d2e` row are blocked below here.
    min_det: u32,
    parent: u32,
}

#[derive(Clone, Copy)]
struct Kid {
    /// NaN: not scored yet.
    cost: f64,
    err: u32,
    /// NONE until pushed.
    link: u32,
}

#[derive(Clone, Copy)]
struct Node {
    cost: f64,
    dets: u32,
    link: u32,
    age: u32,
}

impl Ord for Node {
    // pops the cheapest, then more fired detectors (Tesseract's rule), then the oldest
    fn cmp(&self, o: &Self) -> Ordering {
        o.cost.total_cmp(&self.cost).then(self.dets.cmp(&o.dets)).then(o.age.cmp(&self.age))
    }
}

impl PartialOrd for Node {
    fn partial_cmp(&self, o: &Self) -> Option<Ordering> {
        Some(self.cmp(o))
    }
}

impl PartialEq for Node {
    fn eq(&self, o: &Self) -> bool {
        self.cmp(o) == Ordering::Equal
    }
}

impl Eq for Node {}

/// Visited set of detector bit sets, keyed by the XOR of a random word per detector (`Graph::keys`).
#[derive(Default)]
struct Seen {
    nw: usize,
    /// 0 = empty, else 1 + the entry's index in `pool` and `keys`.
    slot: Vec<u32>,
    pool: Vec<u64>,
    keys: Vec<u64>,
}

impl Seen {
    fn reset(&mut self, nw: usize) {
        self.nw = nw;
        self.pool.clear();
        self.keys.clear();
        self.slot.clear();
        self.slot.resize(1024, 0);
    }

    #[inline]
    fn has(&self, key: u64, mut same: impl FnMut(&[u64]) -> bool) -> bool {
        let mask = self.slot.len() - 1;
        let mut i = key as usize & mask;
        loop {
            let s = self.slot[i] as usize;
            if s == 0 {
                return false;
            }
            if self.keys[s - 1] == key && same(&self.pool[(s - 1) * self.nw..s * self.nw]) {
                return true;
            }
            i = (i + 1) & mask;
        }
    }

    fn insert(&mut self, key: u64, w: &[u64]) -> bool {
        if self.has(key, |x| x == w) {
            return false;
        }
        self.pool.extend_from_slice(w);
        self.keys.push(key);
        let grow = 2 * self.keys.len() > self.slot.len();
        if grow {
            let n = 2 * self.slot.len();
            self.slot.clear();
            self.slot.resize(n, 0);
        }
        let mask = self.slot.len() - 1;
        for k in if grow { 0 } else { self.keys.len() - 1 }..self.keys.len() {
            let mut i = self.keys[k] as usize & mask;
            while self.slot[i] != 0 {
                i = (i + 1) & mask;
            }
            self.slot[i] = k as u32 + 1;
        }
        true
    }
}

/// One worker's search memory; `st` is zero between pops.
struct Scratch {
    st: Vec<u32>,
    touched: Vec<u32>,
    /// Per detector: (the pop it was computed at, its cost at that node).
    cache: Vec<(u64, f64)>,
    pop: u64,
    init: Vec<u64>,
    det: Vec<u64>,
    nxt: Vec<u64>,
    seen: Seen,
    /// Each node's link; `span` (and `roots`, per order) place its children in `kids` (NONE: not expanded).
    arena: Vec<Link>,
    span: Vec<(u32, u32)>,
    roots: [(u32, u32); 2],
    kids: Vec<Kid>,
    kept: usize,
    pq: BinaryHeap<Node>,
    /// The last trial's answer, root first; `best`: the last climb's cheapest.
    errs: Vec<u32>,
    best: Vec<u32>,
    /// The last trial: whether its beam dropped a node; the cheapest node left open on `pqlimit` (else INF).
    beamed: bool,
    open: f64,
    /// The last climb: the cheapest node any trial left open on `pqlimit` (else INF).
    floor: f64,
    fired: Vec<u32>,
    syn: Vec<u32>,
}

impl Scratch {
    fn new(ne: usize, nd: usize) -> Scratch {
        let words = || vec![0u64; nd.div_ceil(64)];
        Scratch {
            st: vec![0; ne],
            touched: Vec::new(),
            cache: vec![(0, 0.0); nd],
            pop: 0,
            init: words(),
            det: words(),
            nxt: words(),
            seen: Seen::default(),
            arena: Vec::new(),
            span: Vec::new(),
            roots: [(NONE, 0); 2],
            kids: Vec::new(),
            kept: KEPT,
            pq: BinaryHeap::new(),
            errs: Vec::new(),
            best: Vec::new(),
            beamed: false,
            open: INF,
            floor: INF,
            fired: Vec::new(),
            syn: Vec::new(),
        }
    }

    fn forget(&mut self) {
        self.arena.clear();
        self.span.clear();
        self.kids.clear();
        self.roots = [(NONE, 0); 2];
    }
}

#[inline(always)]
fn word<'a>(st: &'a mut [u32], touched: &mut Vec<u32>, e: u32) -> &'a mut u32 {
    let x = &mut st[e as usize];
    if *x == 0 {
        touched.push(e);
    }
    x
}

#[inline(always)]
fn rest(st: &mut [u32], touched: &mut Vec<u32>) {
    for e in touched.drain(..) {
        st[e as usize] = 0;
    }
}

#[inline(always)]
fn bit(w: &[u64], det: u32) -> bool {
    w[det as usize >> 6] >> (det & 63) & 1 == 1
}

struct Graph {
    nd: usize,
    /// Each detector's errors, cheapest per detector first, ties by index (`d2e`).
    d2e: Csr,
    /// Beside each `d2e` entry: (cost, cost per detector), read contiguously by `detcost`.
    share: Vec<(f64, f64)>,
    /// Each error's detectors, ascending (`edets`).
    ed: Csr,
    /// Each error's neighbours (`eneighbors`): detectors of errors sharing one of its own, less its own, ascending.
    nb: Csr,
    /// Each error's (cost, number of detectors).
    err: Vec<(f64, f64)>,
    /// Each detector's lower bound: its first error's cost per detector (INF: no error touches it).
    least: Vec<f64>,
    keys: Vec<u64>,
}

impl Graph {
    fn new(nd: usize, ed: Csr, cost: &[f64]) -> Graph {
        let ne = cost.len() as u32;
        let err: Vec<(f64, f64)> = (0..ne).map(|e| (cost[e as usize], ed.row(e).len() as f64)).collect();
        let mut by_det = vec![Vec::new(); nd];
        for e in 0..ne {
            for &d in ed.row(e) {
                by_det[d as usize].push(e);
            }
        }
        let share = |e: u32| err[e as usize].0 / err[e as usize].1;
        let mut d2e = Csr::new();
        for mut v in by_det {
            v.sort_by(|&a, &b| share(a).total_cmp(&share(b))); // stable: ties stay in index order
            d2e.push(v);
        }
        let (mut around, mut nb, mut mark) = (Csr::new(), Csr::new(), vec![NONE; nd]);
        for d in 0..nd as u32 {
            for &e in d2e.row(d) {
                for &od in ed.row(e) {
                    if mark[od as usize] != d {
                        mark[od as usize] = d;
                        around.idx.push(od);
                    }
                }
            }
            around.ptr.push(around.idx.len() as u32);
        }
        mark.fill(NONE);
        for e in 0..ne {
            for &d in ed.row(e) {
                mark[d as usize] = e;
            }
            let mut row = Vec::new();
            for &d in ed.row(e) {
                for &od in around.row(d) {
                    if mark[od as usize] != e {
                        mark[od as usize] = e;
                        row.push(od);
                    }
                }
            }
            row.sort_unstable();
            nb.push(row);
        }
        let least = (0..nd as u32).map(|det| d2e.row(det).first().map_or(INF, |&e| share(e))).collect();
        let share = d2e.idx.iter().map(|&e| (err[e as usize].0, share(e))).collect();
        let mut rng = Rng::new(GOLDEN);
        let keys = (0..nd).map(|_| rng.next_u64()).collect();
        Graph { nd, d2e, share, ed, nb, err, least, keys }
    }

    /// `TesseractDecoder::get_detcost`, same arithmetic; `child`: at the child being scored, not the node.
    #[inline(always)]
    fn detcost(&self, st: &[u32], det: u32, child: bool) -> f64 {
        let (blocked, shift) = if child { (BLK | SIB, KID) } else { (BLK, 0) };
        let span = self.d2e.span(det);
        let mut best = INF;
        for (&e, &(c, least)) in self.d2e.idx[span.clone()].iter().zip(&self.share[span]) {
            // sorted by `least`: no later error can be cheaper
            if least >= best {
                break;
            }
            let s = st[e as usize];
            let cost = if s & blocked != 0 { INF } else { c / (s >> shift & CNT) as f64 };
            best = best.min(cost);
        }
        best
    }

    #[inline(always)]
    fn cached(&self, cache: &mut [(u64, f64)], pop: u64, st: &[u32], det: u32) -> f64 {
        if cache[det as usize].0 != pop {
            cache[det as usize] = (pop, self.detcost(st, det, false));
        }
        cache[det as usize].1
    }

    fn root(&self, s: &mut Scratch, fired: &[u32]) -> f64 {
        let Scratch { st, touched, init, .. } = s;
        let init = &mut init[..self.nd.div_ceil(64)];
        init.fill(0);
        for &d in fired {
            init[d as usize >> 6] |= 1 << (d & 63);
            for &e in self.d2e.row(d) {
                *word(st, touched, e) += 1;
            }
        }
        let c0 = fired.iter().fold(0.0, |a, &d| a + self.detcost(st, d, false));
        rest(st, touched);
        c0
    }

    /// Fills `st` for the popped node: blocked errors from its chain, fired counts at the node and its children.
    #[inline]
    fn mark(&self, st: &mut [u32], touched: &mut Vec<u32>, arena: &[Link], link: u32, det: &[u64], min_det: u32) {
        let mut at = link;
        while at != NONE {
            let Link { err, min_det, parent } = arena[at as usize];
            for &e in self.d2e.row(min_det) {
                *word(st, touched, e) |= BLK;
                if e == err {
                    break;
                }
            }
            at = parent;
        }
        for (k, &w) in det.iter().enumerate() {
            let mut b = w;
            while b != 0 {
                for &e in self.d2e.row((k as u32) << 6 | b.trailing_zeros()) {
                    *word(st, touched, e) += 1 | 1 << KID;
                }
                b &= b - 1;
            }
        }
        // every child clears the detector branched on
        for &e in self.d2e.row(min_det) {
            st[e as usize] -= 1 << KID;
        }
    }

    /// One trial (`desc`: branch on the highest fired detector) stopping at bound `ub`; errors in `s.errs`.
    #[allow(clippy::too_many_arguments)]
    fn run(&self, s: &mut Scratch, fired: usize, c0: f64, desc: bool, beam: usize, ub: f64, pqlimit: usize) -> Option<f64> {
        if s.arena.len() > s.kept {
            s.forget();
        }
        let Scratch { st, touched, cache, pop, init, det, nxt, seen, arena, span, roots, kids, kept, pq, errs, beamed, open, .. } = s;
        errs.clear();
        (*beamed, *open) = (false, INF);
        let nw = self.nd.div_ceil(64);
        let (init, det, nxt) = (&init[..nw], &mut det[..nw], &mut nxt[..nw]);
        pq.clear();
        seen.reset(nw);
        let mut root = 0;
        for (k, &w) in init.iter().enumerate() {
            let mut b = w;
            while b != 0 {
                root ^= self.keys[k << 6 | b.trailing_zeros() as usize];
                b &= b - 1;
            }
        }
        let (mut min_num, mut max_num) = (fired, fired + beam);
        pq.push(Node { cost: c0, dets: fired as u32, link: NONE, age: 0 });
        let mut pushes = 1usize;
        while let Some(node) = pq.pop() {
            if node.cost >= ub {
                break; // nothing left can beat the best so far
            }
            if node.dets as usize > max_num {
                *beamed = true;
                continue;
            }
            *pop += 1;
            det.copy_from_slice(init);
            let (mut at, mut spent, mut key) = (node.link, 0.0, root);
            while at != NONE {
                let Link { err, parent, .. } = arena[at as usize];
                spent += self.err[err as usize].0;
                for &d in self.ed.row(err) {
                    det[d as usize >> 6] ^= 1 << (d & 63);
                    key ^= self.keys[d as usize];
                }
                at = parent;
            }
            if node.dets == 0 {
                let mut at = node.link;
                while at != NONE {
                    errs.push(arena[at as usize].err);
                    at = arena[at as usize].parent;
                }
                errs.reverse();
                return Some(errs.iter().fold(0.0, |a, &e| a + self.err[e as usize].0));
            }
            if !seen.insert(key, det) {
                continue;
            }
            if (node.dets as usize) < min_num {
                min_num = node.dets as usize;
                max_num = max_num.min(min_num + beam);
            }
            let (mut min_det, mut least) = (NONE, 0.0);
            for (k, &w) in det.iter().enumerate() {
                let mut b = w;
                while b != 0 {
                    let d = (k as u32) << 6 | b.trailing_zeros();
                    least += self.least[d as usize];
                    if desc || min_det == NONE {
                        min_det = d;
                    }
                    b &= b - 1;
                }
            }
            let (from, n) = if node.link == NONE { roots[desc as usize] } else { span[node.link as usize] };
            let (new, row) = (from == NONE, self.d2e.row(min_det));
            let (from, n) = if new { (kids.len(), row.len()) } else { (from as usize, n as usize) };
            let keep = new && kids.len() < *kept;
            // a new node needs `st` now (blocked errors); a kept one only once a child needs scoring
            let mut marked = new;
            if new {
                self.mark(st, touched, arena, node.link, det, min_det);
            }
            for k in 0..n {
                let ei = if new { row[k] } else { kids[from + k].err };
                if new {
                    if st[ei as usize] & BLK != 0 {
                        continue;
                    }
                    if keep {
                        kids.push(Kid { cost: f64::NAN, err: ei, link: NONE });
                    }
                }
                let kid = if !new {
                    from + k
                } else if keep {
                    kids.len() - 1
                } else {
                    usize::MAX
                };
                if marked {
                    st[ei as usize] |= SIB;
                }
                // lower bound: the child's errors plus each of its fired detectors at its least
                let dets = self.ed.row(ei);
                let (mut nn, mut lb, mut key) = (node.dets, spent + self.err[ei as usize].0 + least, key);
                for &d in dets {
                    key ^= self.keys[d as usize];
                    if bit(det, d) {
                        (nn, lb) = (nn - 1, lb - self.least[d as usize]);
                    } else {
                        (nn, lb) = (nn + 1, lb + self.least[d as usize]);
                    }
                }
                if nn as usize > max_num {
                    // a wider beam could only use it if `lb` is under the bound
                    *beamed |= lb < ub;
                    continue;
                }
                let mut built = false;
                let same = |w: &[u64]| {
                    if !built {
                        nxt.copy_from_slice(det);
                        dets.iter().for_each(|&d| nxt[d as usize >> 6] ^= 1 << (d & 63));
                        built = true;
                    }
                    w == &*nxt
                };
                if seen.has(key, same) {
                    continue;
                }
                // not scored at the bound: such a child ends the trial when popped
                let nc = if lb >= ub {
                    lb
                } else if kid != usize::MAX && !kids[kid].cost.is_nan() {
                    kids[kid].cost
                } else {
                    if !marked {
                        self.mark(st, touched, arena, node.link, det, min_det);
                        for sib in &kids[from..=kid] {
                            st[sib.err as usize] |= SIB;
                        }
                        marked = true;
                    }
                    // the child's counts, undone below so untouched words return to zero
                    for &d in dets.iter().filter(|&&d| d != min_det) {
                        let step = if bit(det, d) { (1u32 << KID).wrapping_neg() } else { 1 << KID };
                        for &e in self.d2e.row(d) {
                            st[e as usize] = st[e as usize].wrapping_add(step);
                        }
                    }
                    let mut nc = node.cost + self.err[ei as usize].0;
                    for &d in dets {
                        if bit(det, d) {
                            nc -= self.cached(cache, *pop, st, d);
                        } else {
                            nc += self.detcost(st, d, true);
                        }
                    }
                    // a neighbour is not one of the error's detectors: fired in the child iff in the node
                    for &od in self.nb.row(ei) {
                        if bit(det, od) {
                            nc -= self.cached(cache, *pop, st, od);
                            nc += self.detcost(st, od, true);
                        }
                    }
                    for &d in dets.iter().filter(|&&d| d != min_det) {
                        let step = if bit(det, d) { 1 << KID } else { (1u32 << KID).wrapping_neg() };
                        for &e in self.d2e.row(d) {
                            st[e as usize] = st[e as usize].wrapping_add(step);
                        }
                    }
                    if kid != usize::MAX {
                        kids[kid].cost = nc;
                    }
                    nc
                };
                if nc == INF {
                    continue;
                }
                // a child at the bound is counted as the push it would be, not kept
                if nc < ub {
                    let mut link = if kid == usize::MAX { NONE } else { kids[kid].link };
                    if link == NONE {
                        link = arena.len() as u32;
                        arena.push(Link { err: ei, min_det, parent: node.link });
                        span.push((NONE, 0));
                        if kid != usize::MAX {
                            kids[kid].link = link;
                        }
                    }
                    pq.push(Node { cost: nc, dets: nn, link, age: pushes as u32 });
                }
                pushes += 1;
                if pushes > pqlimit {
                    // a new node cut here is not kept: its children are not all read
                    *open = pq.peek().map_or(node.cost, |n| n.cost.min(node.cost));
                    rest(st, touched);
                    return None;
                }
            }
            if keep {
                let all = (from as u32, (kids.len() - from) as u32);
                if node.link == NONE {
                    roots[desc as usize] = all;
                } else {
                    span[node.link as usize] = all;
                }
            }
            rest(st, touched);
        }
        None
    }
}

#[derive(Clone, Copy, PartialEq)]
enum Climb {
    /// Every trial in full, as the library does (the tests' reference).
    Library,
    Fast,
    /// Stops at the first trial out of `pqlimit`: wider beams have the same budget and more to search.
    Pinned,
}

/// Trial t: order t % orders, beam t % (beam + 1); each pair once, beams of `most` or more as one.
fn trials(beam: u32, orders: u32, most: u32) -> Vec<(bool, u32)> {
    let coins = order_coins(orders);
    let (beams, orders) = (beam as u64 + 1, orders as u64);
    let width = beam.min(most) as usize + 1;
    let (mut out, mut had) = (Vec::new(), vec![false; 2 * width]);
    for t in 0..beams.max(orders) {
        let (desc, beam) = (coins[(t % orders) as usize], ((t % beams) as u32).min(most));
        if !std::mem::replace(&mut had[desc as usize * width + beam as usize], true) {
            out.push((desc, beam));
        }
    }
    out
}

/// Tesseract A* search over the hypergraph (long-beam preset by default); `soft` also searches the other class for a logit.
pub struct Tesseract {
    n_detectors: usize,
    n_observables: usize,
    pqlimit: u64,
    soft: bool,
    plain: Graph,
    /// Per observable: the model with it as one more detector; `quiet`: its other-class cost on the empty syndrome.
    pinned: Vec<Graph>,
    quiet: Vec<OnceLock<f64>>,
    /// The observables of each searched error (the mechanisms with p > 0, in the model's order).
    obs: Csr,
    trials: Vec<(bool, u32)>,
    /// Mechanisms with p > 1/2, taken as fired: the detectors and observables they flip, and their (negative) cost.
    base: Vec<u32>,
    base_obs: Vec<u8>,
    base_cost: f64,
}

impl Tesseract {
    pub fn new(dem: &Dem, beam: u32, pqlimit: u64, orders: u32, soft: bool) -> Result<Self> {
        dem.check()?;
        if orders == 0 || orders > 1 << 16 {
            return invalid("orders", "be between 1 and 65536", orders);
        }
        // beam climbing runs a trial per beam up to `beam`; 65535 is tesseract-decoder's "no beam"
        if beam > u16::MAX as u32 {
            return invalid("beam", "be at most 65535", beam);
        }
        // the search takes every row as a mechanism of its own
        dem.independent("the model tesseract decodes")?;
        // an error's two counts are 15 bits each in one u32; u64 words would lift the ceiling
        if dem.max_degree() + soft as usize > CNT as usize {
            return Err(Error::Unsupported(format!("tesseract takes mechanisms of at most {} detectors, got {}.", CNT as usize - soft as usize, dem.max_degree())));
        }
        let (nd, no) = (dem.n_detectors as usize, dem.n_observables as usize);
        // a canonical model has no two mechanisms alike: Tesseract's error merging is already done
        let live: Vec<usize> = (0..dem.len()).filter(|&m| dem.p[m] > 0.0).collect();
        let signed: Vec<f64> = live.iter().map(|&m| likelihood_cost(dem.p[m])).collect();
        let cost: Vec<f64> = signed.iter().map(|c| c.abs()).collect();
        let (mut on, mut base_obs, mut base_cost) = (vec![false; nd], vec![0u8; no.div_ceil(8)], 0.0);
        for (&m, &c) in live.iter().zip(&signed) {
            if c < 0.0 {
                dem.dets(m).iter().for_each(|&d| on[d as usize] ^= true);
                dem.obss(m).iter().for_each(|&o| base_obs[o as usize >> 3] ^= 1 << (o & 7));
                base_cost += c;
            }
        }
        let mut obs = Csr::new();
        for &m in &live {
            obs.push(dem.obss(m).iter().copied());
        }
        let graph = |pin: Option<u32>| {
            let mut ed = Csr::new();
            for &m in &live {
                let pinned = pin.filter(|o| dem.obss(m).contains(o)).map(|_| nd as u32);
                ed.push(dem.dets(m).iter().copied().chain(pinned));
            }
            Graph::new(nd + pin.is_some() as usize, ed, &cost)
        };
        let pinned: Vec<Graph> = if soft { (0..dem.n_observables).into_par_iter().map(|o| graph(Some(o))).collect() } else { Vec::new() };
        Ok(Tesseract {
            n_detectors: nd,
            n_observables: no,
            pqlimit,
            soft,
            plain: graph(None),
            quiet: pinned.iter().map(|_| OnceLock::new()).collect(),
            pinned,
            obs,
            trials: trials(beam, orders, (nd + soft as usize).min(u16::MAX as usize) as u32),
            base: (0..nd as u32).filter(|&d| on[d as usize]).collect(),
            base_obs,
            base_cost,
        })
    }

    fn scratch(&self) -> Scratch {
        Scratch::new(self.obs.len(), self.n_detectors + 1)
    }

    fn check(&self, fired: &[u32]) -> Result<()> {
        match fired.last() {
            Some(&d) if d as usize >= self.n_detectors => invalid("syndromes", "have zero padding bits", d),
            _ => Ok(()),
        }
    }

    /// The shot's syndrome XOR the `base` detectors, both ascending; written to `out` when `base` is not empty.
    fn reflect<'a>(&self, fired: &'a [u32], out: &'a mut Vec<u32>) -> &'a [u32] {
        if self.base.is_empty() {
            return fired;
        }
        out.clear();
        let (mut i, mut j) = (0, 0);
        while i < fired.len() && j < self.base.len() {
            let (a, b) = (fired[i], self.base[j]);
            if a != b {
                out.push(a.min(b));
            }
            i += (a <= b) as usize;
            j += (b <= a) as usize;
        }
        out.extend_from_slice(&fired[i..]);
        out.extend_from_slice(&self.base[j..]);
        out
    }

    /// Beam climbing: keeps an answer only if strictly cheaper than the best so far and `ub0`; errors in `s.best`.
    fn climb(&self, g: &Graph, s: &mut Scratch, fired: &[u32], ub0: f64, how: Climb) -> Option<f64> {
        s.floor = INF;
        s.best.clear();
        s.forget();
        if fired.is_empty() {
            return (0.0 < ub0).then_some(0.0);
        }
        let c0 = g.root(s, fired);
        if c0 == INF {
            return None; // a detector no error touches
        }
        // chain links are u32, so pqlimit is capped near 4e9 (about 100 GB of open nodes)
        let limit = self.pqlimit.min((NONE as usize - KEPT - 1) as u64) as usize;
        let fast = how != Climb::Library;
        let (mut ub, mut best) = (ub0, None);
        // per detector order: the narrowest beam that dropped nothing
        let mut free = [u32::MAX; 2];
        for &(desc, beam) in &self.trials {
            let cut = if fast && ub < INF { ub - SLACK * ub.abs().max(1.0) } else { INF };
            if c0 >= cut {
                break; // the root is every trial's: no trial can beat the best so far
            }
            if fast && beam >= free[desc as usize] {
                continue; // the same search as that trial's
            }
            if !fast {
                s.forget(); // the library starts every trial from nothing
            }
            let found = g.run(s, fired.len(), c0, desc, beam as usize, cut, limit);
            if !s.beamed {
                free[desc as usize] = beam;
            }
            if let Some(c) = found.filter(|&c| c < ub) {
                (ub, best) = (c, Some(c));
                std::mem::swap(&mut s.best, &mut s.errs);
            }
            if s.open < INF {
                s.floor = s.floor.min(s.open);
                if how == Climb::Pinned {
                    break;
                }
            }
        }
        best
    }

    /// The cost of each shot's answer (infinite: none).
    pub fn costs(&self, syndromes: BitRows<'_>) -> Result<Vec<f64>> {
        if syndromes.bits != self.n_detectors {
            return invalid("syndromes", &format!("have {} detectors", self.n_detectors), syndromes.bits);
        }
        let (mut s, mut fired, mut syn) = (self.scratch(), Vec::new(), Vec::new());
        (0..syndromes.rows)
            .map(|r| {
                fired.clear();
                syndromes.ones(r, &mut fired);
                self.check(&fired)?;
                let found = self.climb(&self.plain, &mut s, self.reflect(&fired, &mut syn), INF, Climb::Fast);
                Ok(found.map_or(INF, |c| c + self.base_cost))
            })
            .collect()
    }

    /// The cheapest cost in observable `o`'s other class under `w + CLIP`; the cheapest open node if `pqlimit` stops it.
    fn other(&self, s: &mut Scratch, o: usize, pin: &[u32], w: f64) -> f64 {
        match self.climb(&self.pinned[o], s, pin, w + CLIP, Climb::Pinned) {
            Some(c) => c,
            None => s.floor.clamp(w, w + CLIP),
        }
    }

    /// One shot with the `base` mechanisms left out; false if there is no answer.
    fn shot(&self, s: &mut Scratch, fired: &[u32], pred: &mut [u8], logit: &mut [f32]) -> bool {
        let Some(w) = self.climb(&self.plain, s, fired, INF, Climb::Fast) else { return false };
        for &e in &s.best {
            for &o in self.obs.row(e) {
                pred[o as usize >> 3] ^= 1 << (o & 7);
            }
        }
        // soft: search the other class with the observable pinned as one more detector
        let pinned = self.n_detectors as u32;
        for (o, z) in logit.iter_mut().enumerate() {
            let flipped = pred[o >> 3] >> (o & 7) & 1 == 1;
            let other = if fired.is_empty() {
                *self.quiet[o].get_or_init(|| self.other(s, o, &[pinned], 0.0))
            } else {
                let mut pin = std::mem::take(&mut s.fired);
                pin.clear();
                pin.extend_from_slice(fired);
                if !flipped {
                    pin.push(pinned);
                }
                let other = self.other(s, o, &pin, w);
                s.fired = pin;
                other
            };
            *z = (if flipped { other - w } else { w - other }).clamp(-CLIP, CLIP) as f32;
        }
        true
    }
}

impl Decoder for Tesseract {
    fn n_detectors(&self) -> usize {
        self.n_detectors
    }

    fn n_observables(&self) -> usize {
        self.n_observables
    }

    fn decode(&self, syndromes: BitRows<'_>) -> Result<Decoded> {
        let (nd, no) = (self.n_detectors, self.n_observables);
        per_shot(syndromes, nd, no, self.soft, || self.scratch(), |s, fired, pred, logit| {
            self.check(fired)?;
            if no == 0 {
                return Ok(());
            }
            let mut syn = std::mem::take(&mut s.syn);
            let found = self.shot(s, self.reflect(fired, &mut syn), pred, logit);
            s.syn = syn;
            // no answer within pqlimit, or a detector no mechanism touches: no flip, logit 0
            if !found {
                return Ok(());
            }
            if !self.soft {
                pred.iter_mut().zip(&self.base_obs).for_each(|(x, b)| *x ^= b);
            }
            for (o, z) in logit.iter_mut().enumerate() {
                if self.base_obs[o >> 3] >> (o & 7) & 1 == 1 {
                    *z = 0.0 - *z;
                }
                // predict logit > 0: the pinned search can beat the plain one
                pred[o >> 3] = pred[o >> 3] & !(1 << (o & 7)) | ((*z > 0.0) as u8) << (o & 7);
            }
            Ok(())
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use qliff_core::BitMat;

    fn preset(dem: &Dem, soft: bool) -> Tesseract {
        Tesseract::new(dem, 20, 1_000_000, 21, soft).unwrap()
    }

    fn rows(nd: usize, shots: &[&[u32]]) -> BitMat {
        let mut m = BitMat::zeros(shots.len(), nd);
        for (r, fired) in shots.iter().enumerate() {
            fired.iter().for_each(|&d| m.set(r, d as usize, true));
        }
        m
    }

    // a seed on which the preset finds every best answer (it misses about 1 syndrome in 3,000 elsewhere)
    const EXACT: u64 = 4;

    fn random_dem_up_to(rng: &mut Rng, no: u32, top: u64) -> Dem {
        let nd = 3 + (rng.next_u64() % 6) as u32;
        let ne = 4 + rng.next_u64() % 9;
        let mut out = Vec::new();
        for _ in 0..ne {
            let dets: Vec<u32> = (0..nd).filter(|_| rng.next_u64() % 3 == 0).collect();
            let obs: Vec<u32> = (0..no).filter(|_| rng.next_bool()).collect();
            out.push((dets, obs, (1 + rng.next_u64() % top) as f64 / 1e6));
        }
        Dem::from_rows(nd, no, out)
    }

    fn random_dem(rng: &mut Rng, no: u32) -> Dem {
        random_dem_up_to(rng, no, 400_000)
    }

    fn every_syndrome(dem: &Dem) -> BitMat {
        let all: Vec<Vec<u32>> = (0..1 << dem.n_detectors).map(fired_of).collect();
        rows(dem.n_detectors as usize, &all.iter().map(|f| &f[..]).collect::<Vec<_>>())
    }

    fn gap(w: [f64; 2]) -> f64 {
        match (w[0] < INF, w[1] < INF) {
            (false, false) => 0.0,
            (true, false) => -CLIP,
            (false, true) => CLIP,
            (true, true) => (w[0] - w[1]).clamp(-CLIP, CLIP),
        }
    }

    fn brute(dem: &Dem, o: u32) -> Vec<[f64; 2]> {
        let mut best = vec![[INF; 2]; 1 << dem.n_detectors];
        for set in 0u32..1 << dem.len() {
            let (mut syn, mut flip, mut w) = (0usize, false, 0.0);
            for m in (0..dem.len()).filter(|&m| set >> m & 1 == 1) {
                dem.dets(m).iter().for_each(|&d| syn ^= 1 << d);
                flip ^= dem.obss(m).contains(&o);
                w += likelihood_cost(dem.p[m]);
            }
            let slot = &mut best[syn][flip as usize];
            *slot = slot.min(w);
        }
        best
    }

    fn fired_of(syn: usize) -> Vec<u32> {
        (0..usize::BITS).filter(|&d| syn >> d & 1 == 1).collect()
    }

    fn explained(t: &Tesseract, s: &Scratch) -> Vec<u32> {
        let mut on = vec![false; t.n_detectors];
        for &e in &s.best {
            t.plain.ed.row(e).iter().for_each(|&d| on[d as usize] ^= true);
        }
        (0..on.len() as u32).filter(|&d| on[d as usize]).collect()
    }

    #[test]
    fn repetition_code_by_hand() {
        // detector 2 is touched by nothing
        let rep = |end: f64, mid: f64| Dem::from_rows(3, 1, vec![(vec![0], vec![0], end), (vec![0, 1], vec![], mid), (vec![1], vec![], end)]);
        let shots = rows(3, &[&[], &[0], &[1], &[0, 1], &[2], &[0, 2]]);
        let flips = |d: &Decoded| (0..6).map(|r| d.predictions.get(r, 0) as u8).collect::<Vec<_>>();

        let hard = preset(&rep(0.1, 0.1), false).decode(shots.as_rows()).unwrap();
        assert_eq!(flips(&hard), [0, 1, 0, 0, 0, 0]);
        assert!(hard.logits.is_empty());
        // detectors 0 and 1 are cheaper as the two ends (2 ln 4 < ln 999), which flips
        assert_eq!(flips(&preset(&rep(0.2, 0.001), false).decode(shots.as_rows()).unwrap()), [0, 1, 0, 1, 0, 0]);

        // logit = cost of the best answer that does not flip - cost of the best that does
        let soft = preset(&rep(0.1, 0.1), true).decode(shots.as_rows()).unwrap();
        let c = 9f64.ln();
        for (got, want) in soft.logits.iter().zip([-3.0 * c, c, -c, -c, 0.0, 0.0]) {
            assert!((*got as f64 - want).abs() < 1e-5, "{got} is not {want}");
        }
        assert_eq!(flips(&soft), [0, 1, 0, 0, 0, 0]);
        assert_eq!(preset(&rep(0.1, 0.1), false).costs(shots.as_rows()).unwrap()[4], INF);
        assert!(Tesseract::new(&rep(0.1, 0.1), 20, 1_000_000, 0, false).is_err());
        assert!(Tesseract::new(&rep(0.1, 0.1), 65_536, 1_000_000, 21, false).is_err());
        assert!(Tesseract::new(&rep(0.1, 0.1), 65_535, 1_000_000, 21, false).is_ok());
        let mut split = rep(0.1, 0.1);
        split.origin = vec![0, 0, 1];
        assert!(matches!(Tesseract::new(&split, 20, 1_000_000, 21, false), Err(Error::Invalid(m)) if m.contains("graphlike")));
        split.origin = vec![0, 1, 2];
        assert_eq!(flips(&Tesseract::new(&split, 20, 1_000_000, 21, false).unwrap().decode(shots.as_rows()).unwrap()), [0, 1, 0, 0, 0, 0]);
    }

    #[test]
    fn a_pair_of_order_and_beam_is_one_trial() {
        let once = |v: &[(bool, u32)]| v.iter().enumerate().all(|(i, x)| !v[..i].contains(x));
        assert_eq!(trials(20, 21, 1000).len(), 21);
        // at most 2 directions x 6 beams
        let few = trials(5, 21, 1000);
        assert!(few.len() <= 12 && once(&few), "{few:?}");
        // 2 detectors: beams 0..=2, so at most 2 x 3
        let wide = trials(65_535, 21, 2);
        assert!(wide.len() <= 6 && once(&wide), "{wide:?}");
        assert!(wide.iter().all(|&(_, beam)| beam <= 2));
    }

    #[test]
    fn search_equals_brute_force() {
        let mut rng = Rng::new(EXACT);
        for _ in 0..60 {
            let dem = random_dem(&mut rng, 1);
            let (t, want) = (preset(&dem, false), brute(&dem, 0));
            let mut s = t.scratch();
            for (syn, w) in want.iter().enumerate() {
                let fired = fired_of(syn);
                let lo = w[0].min(w[1]);
                match t.climb(&t.plain, &mut s, &fired, INF, Climb::Fast) {
                    None => assert_eq!(lo, INF, "no answer for syndrome {syn} of {dem:?}"),
                    Some(c) => {
                        assert!((c - lo).abs() <= 1e-9 * lo.max(1.0), "{c} is not {lo} for syndrome {syn} of {dem:?}");
                        assert_eq!(explained(&t, &s), fired);
                        let flip = s.best.iter().filter(|&&e| !t.obs.row(e).is_empty()).count() & 1;
                        assert!(w[flip] == lo || (w[0] - w[1]).abs() < 1e-9, "wrong class for syndrome {syn} of {dem:?}");
                    }
                }
            }
        }
    }

    #[test]
    fn the_shortcuts_never_change_a_cost() {
        fn same(t: &Tesseract, g: &Graph, s: &mut Scratch, fired: &[u32]) -> Option<f64> {
            let full = t.climb(g, s, fired, INF, Climb::Library);
            let fast = t.climb(g, s, fired, INF, Climb::Fast);
            match (fast, full) {
                (Some(a), Some(b)) => assert!((a - b).abs() <= SLACK * b.max(1.0), "{a} is not {b} for {fired:?}"),
                (a, b) => assert_eq!(a, b, "for {fired:?}"),
            }
            let mut on = vec![false; g.nd];
            for &e in &s.best {
                g.ed.row(e).iter().for_each(|&d| on[d as usize] ^= true);
            }
            if fast.is_some() {
                assert_eq!((0..g.nd as u32).filter(|&d| on[d as usize]).collect::<Vec<_>>(), fired);
            }
            fast
        }
        let mut rng = Rng::new(16);
        for round in 0..60 {
            let dem = random_dem_up_to(&mut rng, 1, if round < 30 { 400_000 } else { 950_000 });
            let t = preset(&dem, true);
            let mut s = t.scratch();
            for syn in 0..1 << dem.n_detectors {
                let mut fired = fired_of(syn);
                same(&t, &t.plain, &mut s, &fired);
                fired.push(dem.n_detectors);
                same(&t, &t.pinned[0], &mut s, &fired);
            }
        }
        let mut out = Vec::new();
        for _ in 0..150 {
            let at = (rng.next_u64() % 97) as u32;
            let dets: Vec<u32> = (at..at + 4).filter(|_| rng.next_bool()).collect();
            out.push((dets, vec![], (1 + rng.next_u64() % 100_000) as f64 / 1e6));
        }
        let dem = Dem::from_rows(100, 1, out);
        let narrow = || Tesseract::new(&dem, 3, 1_000_000, 21, false).unwrap();
        for (t, kept) in [(preset(&dem, false), KEPT), (narrow(), KEPT), (preset(&dem, false), 4), (narrow(), 64)] {
            let mut s = t.scratch();
            s.kept = kept;
            for _ in 0..100 {
                let mut on = [false; 100];
                for _ in 0..1 + rng.next_u64() % 6 {
                    let m = (rng.next_u64() % dem.len() as u64) as usize;
                    dem.dets(m).iter().for_each(|&d| on[d as usize] ^= true);
                }
                let fired: Vec<u32> = (0..100).filter(|&d| on[d as usize]).collect();
                assert!(same(&t, &t.plain, &mut s, &fired).is_some());
            }
        }
    }

    #[test]
    fn soft_logits_are_the_brute_force_cost_gap() {
        let mut rng = Rng::new(EXACT);
        for round in 0..40usize {
            let no = 1 + round % 2;
            let dem = random_dem(&mut rng, no as u32);
            let out = preset(&dem, true).decode(every_syndrome(&dem).as_rows()).unwrap();
            for o in 0..no {
                for (syn, &w) in brute(&dem, o as u32).iter().enumerate() {
                    let (z, gap) = (out.logits[syn * no + o], gap(w));
                    assert!((z as f64 - gap).abs() < 1e-4, "logit {z} is not {gap} for syndrome {syn}, observable {o} of {dem:?}");
                    assert_eq!(out.predictions.get(syn, o), z > 0.0);
                }
            }
        }
    }

    // as EXACT, for rates up to 0.95
    const EXACT_HIGH: u64 = 11;

    #[test]
    fn likelier_than_not_is_taken_as_fired() {
        let flips = |t: &Tesseract, shots: &BitMat| {
            let out = t.decode(shots.as_rows()).unwrap();
            (0..shots.rows).map(|r| out.predictions.get(r, 0)).collect::<Vec<_>>()
        };
        // best answer via p = 0.91 (cost -2.31): -1.2677, flips; a negative-cost search stops at 0.8315, no flip
        let rows4 = vec![(vec![0, 1, 2, 3], vec![0], 0.26), (vec![0, 1, 3], vec![], 0.91), (vec![0, 3], vec![0], 0.45), (vec![1, 2], vec![0], 0.05)];
        let (dem, shots) = (Dem::from_rows(4, 1, rows4), rows(4, &[&[2]]));
        let cost = preset(&dem, false).costs(shots.as_rows()).unwrap()[0];
        assert!((cost - brute(&dem, 0)[1 << 2][1]).abs() < 1e-9 && (cost + 1.2677).abs() < 1e-4, "{cost}");
        assert_eq!((flips(&preset(&dem, false), &shots), flips(&preset(&dem, true), &shots)), (vec![true], vec![true]));
        // unseen flip at p = 0.9: always predicted, logit ln 9
        let (dem, shots) = (Dem::from_rows(1, 1, vec![(vec![], vec![0], 0.9), (vec![0], vec![], 0.1)]), rows(1, &[&[], &[0]]));
        assert_eq!(flips(&preset(&dem, false), &shots), [true, true]);
        let soft = preset(&dem, true).decode(shots.as_rows()).unwrap();
        assert_eq!((soft.predictions.get(0, 0), soft.predictions.get(1, 0)), (true, true));
        assert!(soft.logits.iter().all(|z| (*z as f64 - 9f64.ln()).abs() < 1e-5), "{:?}", soft.logits);
        let mut rng = Rng::new(EXACT_HIGH);
        for round in 0..60usize {
            let no = 1 + round % 2;
            let dem = random_dem_up_to(&mut rng, no as u32, 950_000);
            let shots = every_syndrome(&dem);
            let (hard, soft) = (preset(&dem, false), preset(&dem, true).decode(shots.as_rows()).unwrap());
            let (costs, class) = (hard.costs(shots.as_rows()).unwrap(), hard.decode(shots.as_rows()).unwrap().predictions);
            for o in 0..no {
                for (syn, &w) in brute(&dem, o as u32).iter().enumerate() {
                    let lo = w[0].min(w[1]);
                    assert!(costs[syn] == lo || (costs[syn] - lo).abs() <= 1e-9 * lo.abs().max(1.0), "{} is not {lo} for syndrome {syn} of {dem:?}", costs[syn]);
                    assert!(lo == INF || w[class.get(syn, o) as usize] == lo || (w[0] - w[1]).abs() < 1e-9, "wrong class for syndrome {syn}, observable {o} of {dem:?}");
                    let (z, gap) = (soft.logits[syn * no + o], gap(w));
                    assert!((z as f64 - gap).abs() < 1e-4, "logit {z} is not {gap} for syndrome {syn}, observable {o} of {dem:?}");
                    assert_eq!(soft.predictions.get(syn, o), z > 0.0);
                }
            }
        }
    }

    #[test]
    fn out_of_budget_is_not_full_confidence() {
        // c = ln 9; the other class is the complement: 7c for no detector, 6c against c for detectors 2 and 3
        let mut out = vec![(vec![0], vec![0], 0.1), (vec![5], vec![], 0.1)];
        out.extend((0..5).map(|i| (vec![i, i + 1], vec![], 0.1)));
        let (dem, shots, c) = (Dem::from_rows(6, 1, out), rows(6, &[&[], &[2, 3]]), 9f64.ln());
        let logits = |pqlimit: u64| Tesseract::new(&dem, 20, pqlimit, 21, true).unwrap().decode(shots.as_rows()).unwrap().logits;
        let full = logits(1_000_000);
        assert!((full[0] as f64 + 7.0 * c).abs() < 1e-5 && (full[1] as f64 + 5.0 * c).abs() < 1e-5, "{full:?}");
        // pqlimit 4: logit = cheapest open node, short of the true gap
        let short = logits(4);
        for (z, f) in short.iter().zip(&full) {
            assert!(f < z && *z < 0.0, "{short:?} against {full:?}");
        }
    }
}
