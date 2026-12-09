//! qliff-mwpm: minimum-weight perfect matching by sparse blossom (Higgott and Gidney, arXiv
//! 2303.15933; reference: PyMatching 2).
use qliff_core::bits::xor_sorted;
use qliff_core::decode::per_shot;
use qliff_core::error::invalid;
use qliff_core::rng::DECODE_CHUNK;
use qliff_core::{BitRows, Decoded, Decoder, Dem, Result};
use rayon::prelude::*;
use std::cmp::Reverse;
use std::collections::BinaryHeap;

#[cfg(feature = "py")]
pub mod py;

/// No node or region; as the far end of an edge, the boundary.
pub const NONE: u32 = u32::MAX;
const NEVER: i64 = i64::MAX;
/// Bit marking a queue id as a region's, not a node's.
const REGION: u32 = 1 << 31;
const CLIP: f64 = 1e-12;
/// PyMatching's NUM_DISTINGUISHABLE_WEIGHTS - 1: what the heaviest edge becomes, before doubling.
const LEVELS: f64 = ((1u32 << 24) - 1) as f64;

/// One end of an edge at its whole, even weight; 8 bytes for the scan, so observables sit in `Mwpm::obs`.
#[derive(Clone, Copy)]
struct Half {
    to: u32,
    w: i32,
}

/// Minimum-weight perfect matching on a graphlike model; reference: PyMatching 2.
pub struct Mwpm {
    n_detectors: usize,
    n_observables: usize,
    /// Node n's edges are `adj[ptr[n]..ptr[n + 1]]`: the boundary first, then neighbours ascending.
    ptr: Vec<u32>,
    adj: Vec<Half>,
    /// Observable mask per half-edge of `adj`.
    obs: Vec<u64>,
    /// Detectors toggled before matching: the ends of the rows likelier than not, taken as fired.
    flip: Vec<u32>,
    /// Observables toggled after it: those rows', and those of likely mechanisms no detector sees.
    flip_obs: u64,
    neg_sum: i64,
    /// Integer weight per unit of ln((1 - p) / p).
    unit: f64,
    /// Edges taken as fired, as (u, v) with u < v or (u, NONE), ascending.
    likely: Vec<(u32, u32)>,
    /// Per half-edge: the edge is itself a shortest path between its ends (filled by `with_paths`).
    direct: Vec<bool>,
}

/// (u, v, observables, ln((1 - p) / p)); `v == NONE`: the boundary.
type Row = (u32, u32, u64, f64);

impl Mwpm {
    pub fn new(dem: &Dem) -> Result<Self> {
        // rows of one signature are independent causes of one mechanism: p + q - 2pq
        let merged = dem.edges("mwpm")?;
        let n = dem.n_detectors as usize;
        // rows between one pair of ends come out contiguous, as a run
        let (mut rows, mut flip_obs): (Vec<Row>, u64) = (Vec::new(), 0);
        for (&(u, v, obs), &(p, _)) in &merged {
            if u == NONE {
                // no detector sees it: likelier than not, it flips its observables in every shot
                if p > 0.5 {
                    flip_obs ^= obs;
                }
                continue;
            }
            let p = p.clamp(CLIP, 1.0 - CLIP);
            rows.push((u, v, obs, ((1.0 - p) / p).ln()));
        }
        // a row with w < 0 is taken as fired and kept at |w|; all weights are then >= 0, so one row per pair of ends: the lightest by |w|
        let lightest = |run: &[Row]| run.iter().fold(run[0], |a, &b| if b.3.abs() < a.3.abs() { b } else { a });
        let runs = || rows.chunk_by(|a, b| (a.0, a.1) == (b.0, b.1));
        // PyMatching's integers so ties fall alike: heaviest edge = LEVELS, rounded, doubled so regions meet at whole times; all edges 0: the heaviest row sets the scale
        let top = |a: f64, r: Row| a.max(r.3.abs());
        let heaviest = [runs().map(lightest).fold(0.0, top), rows.iter().copied().fold(0.0, top)];
        let heaviest = if heaviest[0] > 0.0 { heaviest[0] } else { heaviest[1] };
        let scale = if rows.iter().all(|r| r.3.fract() == 0.0) { 1.0 } else { LEVELS / heaviest };
        // a row left out can outweigh the heaviest edge by any factor: saturate, never overflow
        let whole = |w: f64| ((w * scale).round() as i64).saturating_mul(2);
        let mut near = vec![Vec::new(); n];
        let (mut odd, mut neg_sum, mut likely) = (vec![false; n], 0i64, Vec::new());
        for run in runs() {
            let ((u, v, ..), kept) = (run[0], lightest(run));
            let mut fired = false;
            for &(_, _, obs, w) in run.iter().filter(|r| whole(r.3) < 0) {
                neg_sum = neg_sum.saturating_add(whole(w));
                flip_obs ^= obs;
                fired ^= true;
            }
            if fired {
                likely.push((u, v));
                odd[u as usize] ^= true;
                if v != NONE {
                    odd[v as usize] ^= true;
                }
            }
            let half = |to| (Half { to, w: whole(kept.3).unsigned_abs() as i32 }, kept.2);
            if v == NONE {
                near[u as usize].insert(0, half(NONE));
            } else {
                near[u as usize].push(half(v));
                near[v as usize].push(half(u));
            }
        }
        let (mut ptr, mut adj, mut obs) = (vec![0u32], Vec::with_capacity(2 * rows.len()), Vec::with_capacity(2 * rows.len()));
        for list in &near {
            adj.extend(list.iter().map(|h| h.0));
            obs.extend(list.iter().map(|h| h.1));
            ptr.push(adj.len() as u32);
        }
        Ok(Mwpm {
            n_detectors: n,
            n_observables: dem.n_observables as usize,
            ptr,
            adj,
            obs,
            flip: (0..n as u32).filter(|&d| odd[d as usize]).collect(),
            flip_obs,
            neg_sum,
            unit: 2.0 * scale,
            likely,
            direct: Vec::new(),
        })
    }

    /// Marks the edges that are a shortest path between their ends, for `shot`'s `used`.
    pub fn with_paths(mut self) -> Self {
        let n = self.n_detectors;
        let (mut far, mut reached, mut queue) = (vec![NEVER; n + 1], Vec::new(), Queue::default());
        let mut direct = vec![false; self.adj.len()];
        for u in 0..n as u32 {
            let (lo, edges) = (self.ptr[u as usize] as usize, self.edges(u));
            let reach = edges.iter().map(|e| e.w as i64).max().unwrap_or(0);
            queue.clear();
            (far[u as usize], reached) = (0, vec![u as usize]);
            queue.push(0, u);
            // the boundary (node n) is a sink; every node within `reach` is final
            while let Some((d, x)) = queue.pop() {
                if d > reach {
                    break;
                }
                if x as usize == n || d > far[x as usize] {
                    continue;
                }
                for e in self.edges(x) {
                    let (y, dy) = (if e.to == NONE { n } else { e.to as usize }, d + e.w as i64);
                    if dy < far[y] {
                        if far[y] == NEVER {
                            reached.push(y);
                        }
                        far[y] = dy;
                        queue.push(dy, y as u32);
                    }
                }
            }
            for (i, e) in edges.iter().enumerate() {
                direct[lo + i] = far[if e.to == NONE { n } else { e.to as usize }] == e.w as i64;
            }
            for &x in &reached {
                far[x] = NEVER;
            }
        }
        self.direct = direct;
        self
    }

    /// Edge (u, v)'s half-edges as (place in `adj`, weight) at probability p capped at 1/2; none if absent or taken as fired.
    pub fn lifts(&self, u: u32, v: u32, p: f64) -> impl Iterator<Item = (u32, i32)> + '_ {
        let p = p.clamp(CLIP, 0.5);
        // whole units, doubled; a weight past i32 lifts nothing, as no edge weighs more
        let w = (2 * (((1.0 - p) / p).ln() * self.unit / 2.0).round() as i64).min(i32::MAX as i64) as i32;
        let taken = self.likely.binary_search(&(u, v)).is_ok();
        [(u, v), (v, u)].into_iter().filter_map(move |(a, b)| self.slot(a, b).filter(|_| !taken).map(|i| (i as u32, w)))
    }

    /// A worker's scratch for `shot`, reused from shot to shot.
    pub fn scratch(&self) -> Scratch {
        Scratch::new(self.n_detectors)
    }

    /// Where node a's edge to b (NONE: the boundary) sits in `adj`.
    fn slot(&self, a: u32, b: u32) -> Option<usize> {
        if a as usize >= self.n_detectors {
            return None;
        }
        let (lo, edges) = (self.ptr[a as usize] as usize, self.edges(a));
        let skip = edges.first().is_some_and(|e| e.to == NONE) as usize;
        if b == NONE {
            return (skip == 1).then_some(lo);
        }
        edges[skip..].binary_search_by_key(&b, |e| e.to).ok().map(|i| lo + skip + i)
    }

    #[inline]
    fn edges(&self, n: u32) -> &[Half] {
        &self.adj[self.ptr[n as usize] as usize..self.ptr[n as usize + 1] as usize]
    }

    /// One shot: (observables, weight in whole units), or None without a matching. `lifted` lowers half-edges for this
    /// shot only; `used` gets the matching's edges ascending, those counted twice cancelling.
    pub fn shot(&self, scratch: &mut Scratch, fired: &[u32], lifted: impl IntoIterator<Item = (u32, i32)>, mut used: Option<&mut Vec<(u32, u32)>>) -> Option<(u64, i64)> {
        if let Some(used) = used.as_deref_mut() {
            used.clear();
        }
        if fired.last().is_some_and(|&d| d as usize >= self.n_detectors) {
            return None; // padding bits set: not a syndrome of this model
        }
        scratch.lift(self, lifted);
        let mut flipped = std::mem::take(&mut scratch.fired);
        let fired = if self.flip.is_empty() {
            fired
        } else {
            xor_sorted(fired, &self.flip, &mut flipped);
            &flipped[..]
        };
        let out = scratch.run(self, fired);
        scratch.fired = flipped;
        if let (Some(_), Some(used)) = (out, used) {
            scratch.paths(self, used);
        }
        scratch.settle();
        out.map(|(obs, weight)| (obs ^ self.flip_obs, weight + self.neg_sum))
    }

    /// Each shot's matching weight in units of ln((1 - p) / p), as PyMatching reports it; infinite without a matching.
    pub fn weights(&self, syndromes: BitRows<'_>) -> Result<Vec<f64>> {
        if syndromes.bits != self.n_detectors {
            return invalid("syndromes", &format!("have {} detectors", self.n_detectors), syndromes.bits);
        }
        let init = || (Scratch::new(self.n_detectors), Vec::new());
        Ok((0..syndromes.rows)
            .into_par_iter()
            .with_min_len(DECODE_CHUNK)
            .map_init(init, |(scratch, fired), shot| {
                fired.clear();
                syndromes.ones(shot, fired);
                self.shot(scratch, fired, [], None).map_or(f64::INFINITY, |(_, weight)| weight as f64 / self.unit)
            })
            .collect())
    }
}

impl Decoder for Mwpm {
    fn n_detectors(&self) -> usize {
        self.n_detectors
    }

    fn n_observables(&self) -> usize {
        self.n_observables
    }

    fn decode(&self, syndromes: BitRows<'_>) -> Result<Decoded> {
        let init = || Scratch::new(self.n_detectors);
        per_shot(syndromes, self.n_detectors, self.n_observables, false, init, |scratch, fired, prediction, _| {
            if let Some((obs, _)) = self.shot(scratch, fired, [], None) {
                for (i, byte) in prediction.iter_mut().enumerate() {
                    *byte = (obs >> (8 * i)) as u8;
                }
            }
            Ok(())
        })
    }
}

/// A path between two fired detectors (`to == NONE`: the boundary): its ends and observables.
#[derive(Clone, Copy, Default)]
struct Edge {
    from: u32,
    to: u32,
    obs: u64,
}

impl Edge {
    fn rev(self) -> Edge {
        Edge { from: self.to, to: self.from, obs: self.obs }
    }
}

/// A radius that grows (slope 1), stands still (0) or shrinks (-1): `y + slope * t` at time t.
#[derive(Clone, Copy, Default)]
struct Radius {
    y: i64,
    slope: i64,
}

impl Radius {
    fn at(self, t: i64) -> i64 {
        self.y + self.slope * t
    }

    fn turn(self, slope: i64, t: i64) -> Radius {
        Radius { y: self.at(t) - slope * t, slope }
    }
}

/// (time, id) pairs, lowest first, ties by lowest id; a radix heap, as neither search goes back in time.
struct Queue {
    last: i64,
    /// The ids due at `last`.
    now: BinaryHeap<Reverse<u32>>,
    /// Times before `last`, which neither search makes; popped first.
    past: BinaryHeap<Reverse<(i64, u32)>>,
    /// Bucket k: times above `last` whose highest bit apart from it is k; bit k of `full`: not empty.
    buckets: [Vec<(i64, u32)>; 64],
    full: u64,
}

impl Default for Queue {
    fn default() -> Self {
        Queue { last: 0, now: BinaryHeap::new(), past: BinaryHeap::new(), buckets: std::array::from_fn(|_| Vec::new()), full: 0 }
    }
}

impl Queue {
    #[inline]
    fn push(&mut self, t: i64, id: u32) {
        if t > self.last {
            let k = 63 - ((t ^ self.last) as u64).leading_zeros() as usize;
            self.buckets[k].push((t, id));
            self.full |= 1 << k;
        } else if t == self.last {
            self.now.push(Reverse(id));
        } else {
            self.past.push(Reverse((t, id)));
        }
    }

    fn pop(&mut self) -> Option<(i64, u32)> {
        if let Some(Reverse(e)) = self.past.pop() {
            return Some(e);
        }
        if self.now.is_empty() {
            if self.full == 0 {
                return None;
            }
            let k = self.full.trailing_zeros() as usize;
            self.full &= !(1 << k);
            let mut bucket = std::mem::take(&mut self.buckets[k]);
            self.last = bucket.iter().map(|e| e.0).min().unwrap_or(self.last);
            for &(t, id) in &bucket {
                self.push(t, id);
            }
            bucket.clear();
            self.buckets[k] = bucket;
        }
        self.now.pop().map(|Reverse(id)| (self.last, id))
    }

    fn clear(&mut self) {
        self.now.clear();
        self.past.clear();
        while self.full != 0 {
            let k = self.full.trailing_zeros() as usize;
            self.buckets[k].clear();
            self.full &= self.full - 1;
        }
        self.last = 0;
    }
}

/// A wanted look time and its queue entry; only the latest entry counts, a later wish reuses it.
#[derive(Clone, Copy, Default)]
struct Tracker {
    want: i64,
    queued: i64,
}

const IDLE: Tracker = Tracker { want: NEVER, queued: NEVER };

impl Tracker {
    #[inline]
    fn set(&mut self, t: i64, id: u32, queue: &mut Queue) {
        self.want = t;
        if self.queued > t {
            self.queued = t;
            queue.push(t, id);
        }
    }

    /// Whether a popped entry at `t` is the live one and still wanted.
    #[inline]
    fn fires(&mut self, t: i64, id: u32, queue: &mut Queue) -> bool {
        if t != self.queued {
            return false;
        }
        self.queued = NEVER;
        if self.want == NEVER {
            return false;
        }
        if self.want != t {
            self.queued = self.want;
            queue.push(self.want, id);
            return false;
        }
        self.want = NEVER;
        true
    }
}

#[derive(Clone, Copy)]
struct Node {
    /// The region whose shell holds it, and the outermost blossom around that region (the one that moves).
    region: u32,
    top: u32,
    /// How far past this node `top` reaches: `top`'s radius plus this.
    wrapped: i64,
}

// 16 bytes, what a scan reads; an empty node's top is region 0 (radius 0, still), so the scan needs no branch
const EMPTY: Node = Node { region: NONE, top: 0, wrapped: 0 };

#[derive(Default)]
struct Region {
    /// The blossom it is a child of (NONE: it is outermost) and, when outermost, its tree node.
    parent: u32,
    alt: u32,
    shrink: Tracker,
    /// Outside the trees: matched to `mate` along `match_edge` (`NONE`: the boundary); stale otherwise.
    mate: u32,
    match_edge: Edge,
    /// A blossom's cycle: each child with the edge to the next one round.
    children: Vec<(u32, Edge)>,
    /// The nodes it reached itself, in the order it reached them.
    shell: Vec<u32>,
}

/// An alternating-tree node: inner region (NONE at the root) and its matched outer; both edges start in the inner.
#[derive(Default)]
struct Alt {
    inner: u32,
    outer: u32,
    inner_to_outer: Edge,
    parent: u32,
    /// To the parent's outer region.
    parent_edge: Edge,
    children: Vec<u32>,
    mark: bool,
}

enum Event {
    Nothing,
    Boundary(u32, Edge),
    /// Two outermost regions touch, along an edge from the first to the second.
    Regions(u32, u32, Edge),
    Shatter(u32),
}

/// One worker's state, reused from shot to shot; only the nodes a shot touched are wiped.
#[derive(Default)]
pub struct Scratch {
    t: i64,
    nodes: Vec<Node>,
    /// Per node reached: the fired detector it was reached from, and the observables crossed on the way.
    came: Vec<(u32, u64)>,
    looks: Vec<Tracker>,
    regions: Vec<Region>,
    /// Each region's radius, apart from the rest of it: what a node's scan reads.
    radius: Vec<Radius>,
    n_regions: usize,
    alts: Vec<Alt>,
    n_alts: usize,
    queue: Queue,
    touched: Vec<u32>,
    area: Vec<u32>,
    stack: Vec<u32>,
    tree: Vec<u32>,
    walk: Vec<(u32, u32)>,
    fired: Vec<u32>,
    /// The last shot's matched pairs of fired detectors; (d, NONE): d with the boundary.
    pairs: Vec<(u32, u32)>,
    /// This shot's lifted weights (copied on the first lift) and what to restore: (place in `adj`, weight).
    adj: Vec<Half>,
    undo: Vec<(u32, i32)>,
    /// `paths`' search: distance and predecessor per node.
    far: Vec<i64>,
    back: Vec<u32>,
    reached: Vec<u32>,
}

impl Scratch {
    fn new(n: usize) -> Self {
        // one more node, always empty: the boundary, as a scan sees it
        Scratch { nodes: vec![EMPTY; n + 1], came: vec![(NONE, 0); n], looks: vec![IDLE; n], ..Default::default() }
    }

    fn region(&mut self, radius: Radius, alt: u32) -> u32 {
        if self.n_regions == self.regions.len() {
            self.regions.push(Region::default());
            self.radius.push(Radius::default());
        }
        self.radius[self.n_regions] = radius;
        let r = &mut self.regions[self.n_regions];
        (r.parent, r.alt, r.shrink, r.mate) = (NONE, alt, IDLE, NONE);
        r.children.clear();
        r.shell.clear();
        self.n_regions += 1;
        self.n_regions as u32 - 1
    }

    fn alt(&mut self, inner: u32, outer: u32, inner_to_outer: Edge, parent: u32, parent_edge: Edge) -> u32 {
        if self.n_alts == self.alts.len() {
            self.alts.push(Alt::default());
        }
        let a = &mut self.alts[self.n_alts];
        (a.inner, a.outer, a.inner_to_outer, a.parent, a.parent_edge, a.mark) = (inner, outer, inner_to_outer, parent, parent_edge, false);
        a.children.clear();
        self.n_alts += 1;
        self.n_alts as u32 - 1
    }

    fn run(&mut self, g: &Mwpm, fired: &[u32]) -> Option<(u64, i64)> {
        for &n in &self.touched {
            self.nodes[n as usize] = EMPTY;
            self.looks[n as usize] = IDLE;
        }
        self.touched.clear();
        self.queue.clear();
        self.pairs.clear();
        (self.t, self.n_regions, self.n_alts) = (0, 0, 0);
        self.region(Radius::default(), NONE); // region 0: where every empty node is
        for &d in fired {
            let a = self.n_alts as u32;
            let r = self.region(Radius { y: 0, slope: 1 }, a);
            self.alt(NONE, r, Edge::default(), NONE, Edge::default());
            self.regions[r as usize].shell.push(d);
            self.nodes[d as usize] = Node { region: r, top: r, wrapped: 0 };
            self.came[d as usize] = (d, 0);
            self.touched.push(d);
        }
        for &d in fired {
            self.reschedule(g, d);
        }
        while let Some((t, id)) = self.queue.pop() {
            self.t = t;
            let event = if id & REGION != 0 {
                if !self.regions[(id ^ REGION) as usize].shrink.fires(t, id, &mut self.queue) {
                    continue;
                }
                self.recede(g, id ^ REGION)
            } else {
                if !self.looks[id as usize].fires(t, id, &mut self.queue) {
                    continue;
                }
                self.look(g, id)
            };
            self.handle(g, event);
        }
        self.read()
    }

    /// Node n's edges at this shot's weights.
    #[inline(always)]
    fn edges<'a>(&'a self, g: &'a Mwpm, n: u32) -> &'a [Half] {
        if self.adj.is_empty() {
            g.edges(n)
        } else {
            &self.adj[g.ptr[n as usize] as usize..g.ptr[n as usize + 1] as usize]
        }
    }

    fn lift(&mut self, g: &Mwpm, lifted: impl IntoIterator<Item = (u32, i32)>) {
        for (i, w) in lifted {
            if self.adj.is_empty() {
                self.adj = g.adj.clone();
            }
            let half = &mut self.adj[i as usize];
            if w < half.w {
                self.undo.push((i, half.w));
                half.w = w;
            }
        }
    }

    /// Restores lifted weights, last first: an edge may have been lifted twice.
    fn settle(&mut self) {
        while let Some((i, w)) = self.undo.pop() {
            self.adj[i as usize].w = w;
        }
    }

    /// Fills `shot`'s `used`; the boundary is node `n_detectors`, a sink.
    fn paths(&mut self, g: &Mwpm, used: &mut Vec<(u32, u32)>) {
        let n = g.n_detectors as u32;
        if self.far.is_empty() {
            (self.far, self.back) = (vec![NEVER; n as usize + 1], vec![NONE; n as usize + 1]);
        }
        used.extend_from_slice(&g.likely);
        for k in 0..self.pairs.len() {
            let (from, to) = self.pairs[k];
            // at the graph's own weights a pair joined by a shortest edge is that edge
            if self.undo.is_empty() && g.slot(from, to).is_some_and(|i| g.direct.get(i) == Some(&true)) {
                used.push(if to == NONE { (from, NONE) } else { (from.min(to), from.max(to)) });
                continue;
            }
            let goal = if to == NONE { n } else { to };
            // Dijkstra from one end; PyMatching's bidirectional search visits about a quarter of the nodes
            self.queue.clear();
            self.far[from as usize] = 0;
            self.reached.push(from);
            self.queue.push(0, from);
            while let Some((d, x)) = self.queue.pop() {
                if x == goal {
                    break;
                }
                // the boundary is a sink: a path between two detectors runs over detectors only
                if x == n || d > self.far[x as usize] {
                    continue;
                }
                for i in g.ptr[x as usize] as usize..g.ptr[x as usize + 1] as usize {
                    let e = if self.adj.is_empty() { g.adj[i] } else { self.adj[i] };
                    let (y, dy) = (if e.to == NONE { n } else { e.to }, d + e.w as i64);
                    if dy < self.far[y as usize] {
                        if self.far[y as usize] == NEVER {
                            self.reached.push(y);
                        }
                        (self.far[y as usize], self.back[y as usize]) = (dy, x);
                        self.queue.push(dy, y);
                    }
                }
            }
            // a matched pair always has a path; without one there is nothing to walk
            let mut y = if self.far[goal as usize] == NEVER { from } else { goal };
            while y != from {
                let x = self.back[y as usize];
                used.push(if y == n { (x, NONE) } else { (x.min(y), x.max(y)) });
                y = x;
            }
            for &x in &self.reached {
                self.far[x as usize] = NEVER;
            }
            self.reached.clear();
        }
        self.queue.clear();
        used.sort_unstable();
        let (mut kept, mut i) = (0, 0);
        while i < used.len() {
            let run = used[i..].iter().take_while(|&&e| e == used[i]).count();
            if run % 2 == 1 {
                used[kept] = used[i];
                kept += 1;
            }
            i += run;
        }
        used.truncate(kept);
    }

    /// How far past node `n` its outermost region reaches, as a radius in time.
    #[inline]
    fn local(&self, n: u32) -> Radius {
        let node = &self.nodes[n as usize];
        let r = self.radius[node.top as usize];
        Radius { y: r.y + node.wrapped, slope: r.slope }
    }

    /// The neighbour `n` meets next, as (edge index, time), NEVER if none; ties go to the first edge.
    fn next(&self, g: &Mwpm, n: u32) -> (usize, i64) {
        let (me, top) = (self.local(n), self.nodes[n as usize].top);
        let mut best = (0, NEVER);
        if me.slope < 0 {
            return best; // a shrinking region meets nothing
        }
        // the hottest loop, kept branch-free: one loop per slope, every neighbour read alike
        let (edges, last) = (self.edges(g, n), self.nodes.len() - 1);
        let at = |e: &Half| {
            let it = self.nodes[(e.to as usize).min(last)];
            (e.w as i64 - me.y - it.wrapped, self.radius[it.top as usize], it.top)
        };
        if me.slope == 0 {
            // standing still, or empty: only a neighbour growing this way matters
            for (i, e) in edges.iter().enumerate() {
                let (gap, r, _) = at(e);
                let t = if r.slope == 1 { gap - r.y } else { NEVER };
                if t < best.1 {
                    best = (i, t);
                }
            }
            return best;
        }
        for (i, e) in edges.iter().enumerate() {
            let (gap, r, it) = at(e);
            // two growing regions close at twice the speed; weights are even and reach parity is time parity, so the half is whole
            // a region never meets itself, nor catches one shrinking away
            let t = if it == top || r.slope < 0 { NEVER } else { (gap - r.y) >> (r.slope & 1) };
            if t < best.1 {
                best = (i, t);
            }
        }
        best
    }

    fn reschedule(&mut self, g: &Mwpm, n: u32) {
        let (_, t) = self.next(g, n);
        let look = &mut self.looks[n as usize];
        if t == NEVER {
            look.want = NEVER;
        } else {
            look.set(t, n, &mut self.queue);
        }
    }

    /// Every node of region `r` and of the regions inside it, into `self.area`.
    fn collect(&mut self, r: u32) {
        self.area.clear();
        self.stack.clear();
        self.stack.push(r);
        while let Some(x) = self.stack.pop() {
            let region = &self.regions[x as usize];
            self.area.extend_from_slice(&region.shell);
            self.stack.extend(region.children.iter().map(|c| c.0));
        }
    }

    fn reschedule_area(&mut self, g: &Mwpm, r: u32) {
        self.collect(r);
        for i in 0..self.area.len() {
            let n = self.area[i];
            self.reschedule(g, n);
        }
    }

    fn grow(&mut self, g: &Mwpm, r: u32) {
        self.radius[r as usize] = self.radius[r as usize].turn(1, self.t);
        self.regions[r as usize].shrink.want = NEVER;
        self.reschedule_area(g, r);
    }

    fn freeze(&mut self, g: &Mwpm, r: u32) {
        let shrank = self.radius[r as usize].slope < 0;
        self.radius[r as usize] = self.radius[r as usize].turn(0, self.t);
        self.regions[r as usize].shrink.want = NEVER;
        // a stopped region leaves early queue times, which a look fixes; an unshrunk one can be met sooner than queued
        if shrank {
            self.reschedule_area(g, r);
        }
    }

    fn start_shrinking(&mut self, r: u32) {
        self.radius[r as usize] = self.radius[r as usize].turn(-1, self.t);
        self.plan_shrink(r);
        self.collect(r);
        for &n in &self.area {
            self.looks[n as usize].want = NEVER;
        }
    }

    fn plan_shrink(&mut self, r: u32) {
        let region = &self.regions[r as usize];
        let t = region.shell.last().map_or(self.radius[r as usize].y, |&n| self.local(n).y);
        self.regions[r as usize].shrink.set(t, r | REGION, &mut self.queue);
    }

    fn look(&mut self, g: &Mwpm, n: u32) -> Event {
        let (i, t) = self.next(g, n);
        if t > self.t {
            if t != NEVER {
                self.looks[n as usize].set(t, n, &mut self.queue);
            }
            return Event::Nothing;
        }
        debug_assert_eq!(t, self.t, "two regions overlap");
        // more than one neighbour may be due now: come back when this one is dealt with
        self.looks[n as usize].set(self.t, n, &mut self.queue);
        let (e, a, (sa, oa)) = (self.edges(g, n)[i], self.nodes[n as usize], self.came[n as usize]);
        let eo = g.obs[g.ptr[n as usize] as usize + i];
        if e.to == NONE {
            return Event::Boundary(a.top, Edge { from: sa, to: NONE, obs: oa ^ eo });
        }
        let b = self.nodes[e.to as usize];
        match (a.region != NONE, b.region != NONE) {
            (true, true) => {
                let (sb, ob) = self.came[e.to as usize];
                return Event::Regions(a.top, b.top, Edge { from: sa, to: sb, obs: oa ^ ob ^ eo });
            }
            (true, false) => self.arrive(g, a.top, e.to, n, eo),
            (false, true) => self.arrive(g, b.top, n, e.to, eo),
            (false, false) => {}
        }
        Event::Nothing
    }

    fn arrive(&mut self, g: &Mwpm, r: u32, n: u32, from: u32, edge_obs: u64) {
        let ((source, obs), radius) = (self.came[from as usize], self.radius[r as usize].at(self.t));
        self.nodes[n as usize] = Node { region: r, top: r, wrapped: -radius };
        self.came[n as usize] = (source, obs ^ edge_obs);
        self.regions[r as usize].shell.push(n);
        self.touched.push(n);
        self.reschedule(g, n);
    }

    fn recede(&mut self, g: &Mwpm, r: u32) -> Event {
        let region = &mut self.regions[r as usize];
        if region.shell.len() == 1 && region.children.is_empty() {
            // a lone detector shrunk to nothing: the tree regions on its two sides touch through it
            let a = &self.alts[region.alt as usize];
            let e = Edge { from: a.parent_edge.to, to: a.inner_to_outer.to, obs: a.parent_edge.obs ^ a.inner_to_outer.obs };
            return Event::Regions(self.alts[a.parent as usize].outer, a.outer, e);
        }
        let Some(n) = region.shell.pop() else {
            return Event::Shatter(r);
        };
        self.nodes[n as usize] = EMPTY;
        self.reschedule(g, n);
        self.plan_shrink(r);
        Event::Nothing
    }

    fn handle(&mut self, g: &Mwpm, event: Event) {
        match event {
            Event::Nothing => {}
            Event::Boundary(r, e) => {
                let a = self.regions[r as usize].alt;
                self.dissolve(g, a);
                self.pair(r, NONE, e);
                self.freeze(g, r);
            }
            Event::Regions(r1, r2, e) => {
                let (a1, a2) = (self.regions[r1 as usize].alt, self.regions[r2 as usize].alt);
                match (a1 != NONE, a2 != NONE) {
                    (true, true) => match self.ancestor(a1, a2) {
                        NONE => {
                            self.dissolve(g, a1);
                            self.dissolve(g, a2);
                            self.pair(r1, r2, e);
                            self.freeze(g, r1);
                            self.freeze(g, r2);
                        }
                        c => self.blossom(g, a1, a2, e, c),
                    },
                    (true, false) => self.hit_matched(g, r1, r2, e),
                    (false, true) => self.hit_matched(g, r2, r1, e.rev()),
                    // two regions outside the trees stand still and cannot have met
                    (false, false) => debug_assert!(false, "two matched regions met"),
                }
            }
            Event::Shatter(b) => self.shatter(g, b),
        }
    }

    fn pair(&mut self, r: u32, mate: u32, e: Edge) {
        let region = &mut self.regions[r as usize];
        (region.mate, region.match_edge) = (mate, e);
        if mate != NONE {
            let region = &mut self.regions[mate as usize];
            (region.mate, region.match_edge) = (r, e.rev());
        }
    }

    /// Tree region `r` ran into matched region `m`, along `e` from `r` to `m`.
    fn hit_matched(&mut self, g: &Mwpm, r: u32, m: u32, e: Edge) {
        let (a, mate, to_mate) = (self.regions[r as usize].alt, self.regions[m as usize].mate, self.regions[m as usize].match_edge);
        if mate == NONE {
            self.dissolve(g, a);
            self.pair(r, m, e);
            self.freeze(g, r);
        } else {
            self.child(g, a, m, mate, to_mate, e.rev());
        }
    }

    fn child(&mut self, g: &Mwpm, parent: u32, inner: u32, outer: u32, inner_to_outer: Edge, parent_edge: Edge) -> u32 {
        let x = self.alt(inner, outer, inner_to_outer, parent, parent_edge);
        self.alts[parent as usize].children.push(x);
        self.regions[inner as usize].alt = x;
        self.regions[outer as usize].alt = x;
        self.start_shrinking(inner);
        self.grow(g, outer);
        x
    }

    /// Re-roots a tree at `a`: up the path each node hands its inner region to its parent, which becomes its child.
    fn reroot(&mut self, a: u32) {
        let node = &mut self.alts[a as usize];
        let (mut child, mut inner, mut up, mut across, mut p) = (a, node.inner, node.parent_edge, node.inner_to_outer, node.parent);
        (node.inner, node.parent) = (NONE, NONE);
        while p != NONE {
            let node = &mut self.alts[p as usize];
            let next = (node.inner, node.parent_edge, node.inner_to_outer, node.parent);
            node.children.retain(|&c| c != child);
            (node.inner, node.inner_to_outer, node.parent, node.parent_edge) = (inner, up, child, across);
            self.regions[inner as usize].alt = p;
            self.alts[child as usize].children.push(p);
            child = p;
            (inner, up, across, p) = next;
        }
    }

    /// Re-roots at `a` and pairs every other node's inner and outer; `a`'s outer is left to the caller.
    fn dissolve(&mut self, g: &Mwpm, a: u32) {
        self.reroot(a);
        let root = &mut self.alts[a as usize];
        self.regions[root.outer as usize].alt = NONE;
        self.tree.clear();
        self.tree.append(&mut root.children);
        while let Some(x) = self.tree.pop() {
            let node = &mut self.alts[x as usize];
            self.tree.append(&mut node.children);
            let (inner, outer, e) = (node.inner, node.outer, node.inner_to_outer);
            self.regions[inner as usize].alt = NONE;
            self.regions[outer as usize].alt = NONE;
            self.pair(inner, outer, e);
            self.freeze(g, inner);
            self.freeze(g, outer);
        }
    }

    /// The deepest tree node above both, or NONE when they are in different trees.
    fn ancestor(&mut self, a1: u32, a2: u32) -> u32 {
        // marks a1's whole path; PyMatching climbs both sides in step, which pays only in deep trees
        let mut x = a1;
        while x != NONE {
            self.alts[x as usize].mark = true;
            x = self.alts[x as usize].parent;
        }
        let mut c = a2;
        while c != NONE && !self.alts[c as usize].mark {
            c = self.alts[c as usize].parent;
        }
        x = a1;
        while x != NONE {
            self.alts[x as usize].mark = false;
            x = self.alts[x as usize].parent;
        }
        c
    }

    /// Moves `x`'s children but `skip` under `c`; returns `x`'s parent.
    fn adopt(&mut self, x: u32, skip: u32, c: u32) -> u32 {
        let mut kids = std::mem::take(&mut self.alts[x as usize].children);
        for &k in kids.iter().filter(|&&k| k != skip) {
            self.alts[k as usize].parent = c;
            self.alts[c as usize].children.push(k);
        }
        kids.clear();
        self.alts[x as usize].children = kids;
        self.alts[x as usize].parent
    }

    /// `a1` and `a2`'s outer regions met along `e`: the odd cycle through ancestor `c` becomes one region in `c`'s place.
    fn blossom(&mut self, g: &Mwpm, a1: u32, a2: u32, e: Edge, c: u32) {
        let born = Radius { y: -self.t, slope: 1 };
        let b = self.region(born, c);
        let mut cycle = std::mem::take(&mut self.regions[b as usize].children);
        // from a1's outer region up to the ancestor's
        let (mut x, mut below) = (a1, NONE);
        while x != c {
            let node = &self.alts[x as usize];
            cycle.push((node.outer, node.inner_to_outer.rev()));
            cycle.push((node.inner, node.parent_edge));
            (below, x) = (x, self.adopt(x, below, c));
        }
        let (top1, middle) = (below, cycle.len());
        cycle.push((self.alts[c as usize].outer, e));
        // from a2's outer region up, each with the edge to the one before: reversed, the way down from the ancestor
        let mut link = e.rev();
        (x, below) = (a2, NONE);
        while x != c {
            let node = &self.alts[x as usize];
            cycle.push((node.outer, link));
            cycle.push((node.inner, node.inner_to_outer));
            link = node.parent_edge.rev();
            (below, x) = (x, self.adopt(x, below, c));
        }
        cycle[middle].1 = link;
        cycle[middle + 1..].reverse();
        self.alts[c as usize].children.retain(|&k| k != top1 && k != below);
        for &(r, _) in &cycle {
            let region = &mut self.regions[r as usize];
            (region.alt, region.parent, region.shrink.want) = (NONE, b, NEVER);
            self.radius[r as usize] = self.radius[r as usize].turn(0, self.t);
            let y = self.radius[r as usize].y;
            self.collect(r);
            for &n in &self.area {
                let node = &mut self.nodes[n as usize];
                (node.top, node.wrapped) = (b, node.wrapped + y);
            }
        }
        self.regions[b as usize].children = cycle;
        self.alts[c as usize].outer = b;
        self.reschedule_area(g, b);
    }

    /// Opens shrunk blossom `b`: the even way round its cycle takes its place in the tree, the odd way pairs up.
    fn shatter(&mut self, g: &Mwpm, b: u32) {
        let a = self.regions[b as usize].alt;
        let (p, mut up, out) = (self.alts[a as usize].parent, self.alts[a as usize].parent_edge, self.alts[a as usize].inner_to_outer);
        let mut cycle = std::mem::take(&mut self.regions[b as usize].children);
        for &(r, _) in &cycle {
            self.regions[r as usize].parent = NONE;
            let y = self.radius[r as usize].y;
            self.collect(r);
            for &n in &self.area {
                let node = &mut self.nodes[n as usize];
                (node.top, node.wrapped) = (r, node.wrapped - y);
            }
        }
        let n = cycle.len();
        let place = |node: u32| cycle.iter().position(|c| c.0 == self.nodes[node as usize].top).unwrap_or(0);
        let (enter, leave) = (place(up.from), place(out.from));
        let gap = (leave + n - enter) % n;
        // walk from `enter`: forwards when that way to `leave` is even, else backwards
        let (step, len) = if gap % 2 == 0 { (1, gap) } else { (n - 1, n - gap) };
        let at = |k: usize| (enter + k * step) % n;
        // the edge from the k-th region of the walk to the next
        let hop = |k: usize| if step == 1 { cycle[at(k)].1 } else { cycle[at(k + 1)].1.rev() };
        let mut cur = p;
        if len > 0 {
            self.alts[p as usize].children.retain(|&k| k != a);
        }
        for k in (0..len).step_by(2) {
            cur = self.child(g, cur, cycle[at(k)].0, cycle[at(k + 1)].0, hop(k), up);
            up = hop(k + 1).rev();
        }
        let last = cycle[leave].0;
        let node = &mut self.alts[a as usize];
        (node.inner, node.parent, node.parent_edge) = (last, cur, up);
        if len > 0 {
            self.alts[cur as usize].children.push(a);
        }
        self.regions[last as usize].alt = a;
        self.start_shrinking(last);
        for k in (len + 1..n).step_by(2) {
            let (r1, r2) = (cycle[at(k)].0, cycle[at(k + 1)].0);
            self.pair(r1, r2, hop(k));
            self.reschedule_area(g, r1);
            self.reschedule_area(g, r2);
        }
        cycle.clear();
        let dead = &mut self.regions[b as usize];
        (dead.children, dead.alt) = (cycle, NONE);
        self.radius[b as usize] = Radius::default();
    }

    /// Observables of the matched edges (opening blossoms) and weight = sum of radii; None if a region is still in a tree.
    fn read(&mut self) -> Option<(u64, i64)> {
        let (mut obs, mut weight) = (0u64, 0i64);
        self.walk.clear();
        for (r, region) in self.regions[..self.n_regions].iter().enumerate() {
            weight += self.radius[r].y;
            if region.parent != NONE || (region.shell.is_empty() && region.children.is_empty()) {
                continue; // inside a blossom (reached from its parent below), or a blossom that opened
            }
            if region.alt != NONE {
                return None;
            }
            if region.mate == NONE || (r as u32) < region.mate {
                obs ^= region.match_edge.obs;
                self.pairs.push((region.match_edge.from, region.match_edge.to));
            }
            self.walk.push((r as u32, region.match_edge.from));
        }
        // a blossom matched through `entry`: the child holding it keeps that edge, the rest pair up round the cycle
        while let Some((r, entry)) = self.walk.pop() {
            let cycle = &self.regions[r as usize].children;
            if cycle.is_empty() {
                continue;
            }
            let mut c = self.nodes[entry as usize].region;
            while self.regions[c as usize].parent != r {
                c = self.regions[c as usize].parent;
                if c == NONE {
                    return None;
                }
            }
            let k = cycle.iter().position(|x| x.0 == c).unwrap_or(0);
            self.walk.push((c, entry));
            for j in (k + 1..k + cycle.len()).step_by(2) {
                let (r1, e) = cycle[j % cycle.len()];
                obs ^= e.obs;
                self.pairs.push((e.from, e.to));
                self.walk.push((r1, e.from));
                self.walk.push((cycle[(j + 1) % cycle.len()].0, e.to));
            }
        }
        Some((obs, weight))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use qliff_core::rng::Rng;
    use qliff_core::BitMat;
    use std::cmp::Ordering;
    use std::collections::BTreeMap;

    /// The probability whose weight ln((1 - p) / p) is `w`.
    fn p(w: f64) -> f64 {
        1.0 / (1.0 + w.exp())
    }

    fn model(n: u32, rows: &[(&[u32], &[u32], f64)]) -> Mwpm {
        Mwpm::new(&Dem::from_rows(n, 2, rows.iter().map(|r| (r.0.to_vec(), r.1.to_vec(), p(r.2))).collect())).unwrap()
    }

    fn decode(m: &Mwpm, syndromes: &[&[usize]]) -> Vec<(u8, f64)> {
        let mut syn = BitMat::zeros(syndromes.len(), m.n_detectors);
        for (s, fired) in syndromes.iter().enumerate() {
            for &d in *fired {
                syn.set(s, d, true);
            }
        }
        let out = m.decode(syn.as_rows()).unwrap();
        assert!(out.logits.is_empty());
        out.predictions.data.iter().copied().zip(m.weights(syn.as_rows()).unwrap()).collect()
    }

    fn same(got: &[(u8, f64)], want: &[(u8, f64)]) {
        assert_eq!(got.len(), want.len());
        for (g, w) in got.iter().zip(want) {
            assert!(g.0 == w.0 && (g.1 == w.1 || (g.1 - w.1).abs() < 1e-6), "got {got:?}, want {want:?}");
        }
    }

    fn path() -> Mwpm {
        model(4, &[(&[0, 1], &[], 1.0), (&[1, 2], &[0], 2.0), (&[2, 3], &[], 1.0), (&[0], &[1], 3.0), (&[3], &[], 3.0)])
    }

    #[test]
    fn path_graph() {
        let got = decode(&path(), &[&[], &[1, 2], &[0, 3], &[0, 2], &[0, 1, 2, 3]]);
        same(&got, &[(0, 0.0), (1, 2.0), (1, 4.0), (1, 3.0), (0, 2.0)]);
    }

    #[test]
    fn boundary_matches() {
        let m = model(4, &[(&[0, 1], &[], 1.0), (&[1, 2], &[0], 9.0), (&[2, 3], &[], 1.0), (&[0], &[1], 3.0), (&[3], &[], 3.0)]);
        same(&decode(&m, &[&[0], &[1], &[3], &[0, 3], &[1, 2]]), &[(2, 3.0), (2, 4.0), (0, 3.0), (2, 6.0), (2, 8.0)]);
    }

    #[test]
    fn triangle_is_a_blossom() {
        let boundary: [(&[u32], &[u32], f64); 3] = [(&[0], &[], 5.0), (&[1], &[], 5.0), (&[2], &[1], 3.0)];
        let m = model(3, &[(&[0, 1], &[0], 2.0), (&[0, 2], &[], 2.0), (&[1, 2], &[], 2.0), boundary[0], boundary[1], boundary[2]]);
        same(&decode(&m, &[&[0, 1, 2], &[0, 1], &[2]]), &[(3, 5.0), (1, 2.0), (2, 3.0)]);
    }

    #[test]
    fn blossom_is_hit_and_shatters() {
        // blossom 0-1-2 at t=1, 3 meets it at t=3, it opens at t=5: 0-3, 1-4, 2-boundary
        let arms: [(&[u32], &[u32], f64); 3] = [(&[0, 3], &[0], 6.0), (&[1, 4], &[], 6.0), (&[2], &[1], 9.0)];
        let m = model(5, &[(&[0, 1], &[0], 2.0), (&[0, 2], &[0], 2.0), (&[1, 2], &[0], 2.0), arms[0], arms[1], arms[2]]);
        same(&decode(&m, &[&[0, 1, 2, 3, 4], &[0, 3], &[0, 1, 2, 3]]), &[(3, 21.0), (1, 6.0), (0, 8.0)]);
    }

    #[test]
    fn negative_weight() {
        let rows = vec![(vec![0, 1], vec![0], 0.9), (vec![0], vec![1], 0.1), (vec![1], vec![], 0.1)];
        let m = Mwpm::new(&Dem::from_rows(2, 2, rows)).unwrap();
        let w = 9f64.ln();
        same(&decode(&m, &[&[], &[0, 1], &[0], &[1]]), &[(0, 0.0), (1, -w), (1, 0.0), (3, 0.0)]);
        let m = Mwpm::new(&Dem::from_rows(1, 2, vec![(vec![], vec![1], 0.8), (vec![0], vec![0], 0.1)])).unwrap();
        same(&decode(&m, &[&[], &[0]]), &[(2, 0.0), (3, w)]);
    }

    #[test]
    fn isolated_detector() {
        let m = model(5, &[(&[0, 1], &[0], 1.0), (&[0], &[1], 1.0), (&[3, 4], &[0], 1.0)]);
        let inf = f64::INFINITY;
        let got = decode(&m, &[&[2], &[0, 1, 2], &[3], &[0, 1], &[0], &[3, 4], &[0, 1, 4]]);
        same(&got, &[(0, inf), (0, inf), (0, inf), (1, 1.0), (2, 1.0), (1, 1.0), (0, inf)]);
    }

    #[test]
    fn parallel_edges_and_hyperedges() {
        // one signature combines (0.1, 0.1 -> 0.18); across different observables the likelier (0.3) stays
        let rows = Dem {
            n_detectors: 2,
            n_observables: 2,
            p: vec![0.1, 0.1, 0.3, 0.2],
            det_ptr: vec![0, 2, 4, 6, 7],
            det: vec![0, 1, 0, 1, 0, 1, 0],
            obs_ptr: vec![0, 0, 0, 1, 1],
            obs: vec![0],
            origin: vec![0, 1, 2, 3],
        };
        let m = Mwpm::new(&rows).unwrap();
        same(&decode(&m, &[&[0, 1]]), &[(1, (0.7f64 / 0.3).ln())]);
        let mut alone = rows.clone();
        alone.p[2] = 0.0;
        same(&decode(&Mwpm::new(&alone).unwrap(), &[&[0, 1]]), &[(0, (0.82f64 / 0.18).ln())]);
        assert!(Mwpm::new(&Dem::from_rows(3, 0, vec![(vec![0, 1, 2], vec![], 0.1)])).is_err());
        // the likelier boundary row (0.10) is the edge; PyMatching merges both into 0.172 and predicts no flip
        let rows = vec![(vec![0], vec![], 0.10), (vec![0], vec![0], 0.09), (vec![0, 1], vec![], 0.42), (vec![1], vec![0], 0.20)];
        let m = Mwpm::new(&Dem::from_rows(2, 2, rows)).unwrap();
        same(&decode(&m, &[&[0]]), &[(1, (0.58f64 / 0.42).ln() + 4f64.ln())]);
    }

    #[test]
    fn parallel_rows_likelier_than_not() {
        // no defect: both rows, ln(.2/.8) + ln(.6/.4) < 0
        let rows = vec![(vec![0, 1], vec![0], 0.8), (vec![0, 1], vec![], 0.4), (vec![0], vec![], 0.01), (vec![1], vec![], 0.01)];
        let m = Mwpm::new(&Dem::from_rows(2, 2, rows)).unwrap();
        let (a, b, c) = ((0.2f64 / 0.8).ln(), (0.6f64 / 0.4).ln(), 99f64.ln());
        same(&decode(&m, &[&[], &[0, 1], &[0]]), &[(1, a + b), (1, a), (1, a + c)]);
        let mut s = m.scratch();
        assert!(one(&m, &mut s, &[], &[]).2.is_empty());
        assert_eq!(one(&m, &mut s, &[0, 1], &[]).2, [(0, 1)]);
        assert_eq!(one(&m, &mut s, &[0], &[]).2, [(0, 1), (1, NONE)]);
        let rows = vec![(vec![0, 1], vec![0], 0.8), (vec![0, 1], vec![1], 0.7), (vec![0], vec![], 0.1), (vec![1], vec![], 0.1)];
        let m = Mwpm::new(&Dem::from_rows(2, 2, rows)).unwrap();
        let (a, b, c) = ((0.2f64 / 0.8).ln(), (0.3f64 / 0.7).ln(), 9f64.ln());
        same(&decode(&m, &[&[], &[0, 1], &[0]]), &[(3, a + b), (1, a), (3, a + b + c)]);
        let mut s = m.scratch();
        assert!(one(&m, &mut s, &[], &[]).2.is_empty());
        assert_eq!(one(&m, &mut s, &[0, 1], &[]).2, [(0, 1)]);
    }

    fn one(m: &Mwpm, s: &mut Scratch, fired: &[u32], lifted: &[(u32, u32, f64)]) -> (u64, f64, Vec<(u32, u32)>) {
        let mut used = vec![(7, 7)];
        let lifted = lifted.iter().flat_map(|&(u, v, p)| m.lifts(u, v, p));
        let (obs, weight) = m.shot(s, fired, lifted, Some(&mut used)).map_or((0, f64::INFINITY), |(o, w)| (o, w as f64 / m.unit));
        (obs, (weight * 1e4).round() / 1e4, used)
    }

    #[test]
    fn the_edges_of_a_matching() {
        let b = NONE;
        let m = path();
        let mut s = m.scratch();
        assert_eq!(one(&m, &mut s, &[0, 3], &[]), (1, 4.0, vec![(0, 1), (1, 2), (2, 3)]));
        assert_eq!(one(&m, &mut s, &[0, 1, 2, 3], &[]), (0, 2.0, vec![(0, 1), (2, 3)]));
        assert_eq!(one(&m, &mut s, &[1], &[]), (2, 4.0, vec![(0, 1), (0, b)]));
        assert_eq!(one(&m, &mut s, &[], &[]), (0, 0.0, vec![]));
        let m = Mwpm::new(&Dem::from_rows(2, 1, vec![(vec![0], vec![], 0.2), (vec![0, 1], vec![0], 0.1)])).unwrap();
        let mut s = m.scratch();
        assert_eq!(one(&m, &mut s, &[0, 1], &[]).2, [(0, 1)]);
        assert_eq!(one(&m, &mut s, &[0], &[]).2, [(0, b)]);
        assert_eq!(one(&m, &mut s, &[1], &[]).2, [(0, 1), (0, b)]);
        for (near, far) in [(0, 1), (1, 0)] {
            let rows = vec![(vec![near], vec![0], 0.2), (vec![0, 1], vec![], 0.01), (vec![far], vec![], 1e-4)];
            let m = Mwpm::new(&Dem::from_rows(2, 1, rows)).unwrap();
            let mut s = m.scratch();
            assert_eq!(one(&m, &mut s, &[0, 1], &[]).2, [(0, 1)], "near {near}");
            assert_eq!(one(&m, &mut s, &[near], &[]).2, [(near, b)], "near {near}");
            assert_eq!(one(&m, &mut s, &[far], &[]).2, [(0, 1), (near, b)], "near {near}");
        }
        let rows = vec![(vec![0, 1], vec![0], 0.9), (vec![0], vec![1], 0.1), (vec![1], vec![], 0.1)];
        let m = Mwpm::new(&Dem::from_rows(2, 2, rows)).unwrap();
        let mut s = m.scratch();
        assert_eq!(one(&m, &mut s, &[], &[]), (0, 0.0, vec![]));
        assert_eq!(one(&m, &mut s, &[0, 1], &[]).2, [(0, 1)]);
        assert_eq!(one(&m, &mut s, &[0], &[]).2, [(0, 1), (1, b)]);
        assert_eq!(one(&m, &mut s, &[1], &[]).2, [(0, 1), (0, b)]);
        let m = model(3, &[(&[0, 1], &[0], 1.0), (&[0], &[1], 1.0)]);
        let mut s = m.scratch();
        assert_eq!(one(&m, &mut s, &[2], &[]), (0, f64::INFINITY, vec![]));
        assert_eq!(one(&m, &mut s, &[0, 3], &[]), (0, f64::INFINITY, vec![]));
        assert_eq!(one(&m, &mut s, &[0, 1], &[]), (1, 1.0, vec![(0, 1)]));
    }

    #[test]
    fn a_lifted_edge_is_cheaper_for_one_shot() {
        let (m, b) = (path(), NONE);
        let mut s = m.scratch();
        let plain = (1, 4.0, vec![(0, 1), (1, 2), (2, 3)]);
        assert_eq!(one(&m, &mut s, &[0, 3], &[]), plain);
        // boundary edges lifted to weights 0 and 1 (whole weights: unit 1)
        let lifted = (2, 1.0, vec![(0, b), (3, b)]);
        assert_eq!(one(&m, &mut s, &[0, 3], &[(0, b, 0.5), (3, b, p(1.0))]), lifted);
        assert_eq!(one(&m, &mut s, &[0, 3], &[]), plain);
        assert_eq!(one(&m, &mut s, &[0, 3], &[(0, b, p(2.0)), (3, b, p(1.0)), (0, b, 0.5)]), lifted);
        assert_eq!(one(&m, &mut s, &[0, 3], &[]), plain);
        assert_eq!(one(&m, &mut s, &[0, 3], &[(1, 2, 1e-9), (0, 2, 0.5), (9, 12, 0.5), (9, b, 0.5)]), plain);
        // p = 0.9 counts as 1/2: weight 0
        assert_eq!(one(&m, &mut s, &[0, 3], &[(1, 2, 0.9)]), (1, 2.0, plain.2.clone()));
        let rows = vec![(vec![0, 1], vec![0], 0.9), (vec![0], vec![1], 0.1), (vec![1], vec![], 0.1)];
        let m = Mwpm::new(&Dem::from_rows(2, 2, rows)).unwrap();
        assert_eq!(one(&m, &mut m.scratch(), &[], &[(0, 1, 0.5)]), (0, 0.0, vec![]));
    }

    #[test]
    fn the_edges_of_a_matching_explain_the_shot() {
        let mut rng = Rng::new(31);
        for trial in 0..40 {
            let n = 8 + (rng.next_u64() % 40) as u32;
            let mut rows = Vec::new();
            for u in 0..n {
                for v in u + 1..=n {
                    if rng.next_f64() > 6.0 / n as f64 {
                        continue;
                    }
                    let p = if rng.next_u64() % 10 == 0 { 0.55 + 0.4 * rng.next_f64() } else { 0.01 + 0.4 * rng.next_f64() };
                    rows.push((if v == n { vec![u] } else { vec![u, v] }, (0..2).filter(|_| rng.next_bool()).collect(), p));
                }
            }
            let dem = Dem::from_rows(n, 2, rows);
            let m = Mwpm::new(&dem).unwrap();
            let row = |k: usize| (2 * (dem.weight(k, CLIP) * m.unit / 2.0).round() as i64, dem.obs_mask(k).unwrap());
            let ends = |k: usize| (dem.dets(k)[0], dem.dets(k).get(1).copied().unwrap_or(NONE));
            let edge: BTreeMap<(u32, u32), (i64, u64)> = (0..dem.len()).map(|k| (ends(k), row(k))).collect();
            let (mut s, mut used) = (m.scratch(), Vec::new());
            for shot in 0..200 {
                let fired: Vec<u32> = (0..n).filter(|_| rng.next_u64() % 6 == 0).collect();
                let Some(answer) = m.shot(&mut s, &fired, [], Some(&mut used)) else {
                    assert!(used.is_empty(), "trial {trial}, shot {shot}");
                    continue;
                };
                let (mut odd, mut obs, mut weight) = (vec![false; n as usize], 0, 0);
                for e in &used {
                    odd[e.0 as usize] ^= true;
                    if e.1 != NONE {
                        odd[e.1 as usize] ^= true;
                    }
                    obs ^= edge[e].1;
                    weight += edge[e].0;
                }
                let odd: Vec<u32> = (0..n).filter(|&d| odd[d as usize]).collect();
                assert_eq!((odd, obs, weight), (fired, answer.0, answer.1), "trial {trial}, shot {shot}");
            }
        }
    }

    fn brute(m: &Mwpm, dem: &Dem) -> Vec<(i64, u8)> {
        let rows: Vec<(usize, u8, i64)> = (0..dem.len())
            .map(|k| {
                let syndrome = dem.dets(k).iter().fold(0, |s, &d| s | 1 << d);
                (syndrome, dem.obs_mask(k).unwrap() as u8, 2 * (dem.weight(k, CLIP) * m.unit / 2.0).round() as i64)
            })
            .collect();
        let mut best = vec![(i64::MAX, 0u8); 1 << dem.n_detectors];
        for set in 0..1usize << rows.len() {
            let (mut syndrome, mut obs, mut weight) = (0, 0u8, 0i64);
            for (k, row) in rows.iter().enumerate() {
                if set >> k & 1 == 1 {
                    syndrome ^= row.0;
                    obs ^= row.1;
                    weight += row.2;
                }
            }
            let slot = &mut best[syndrome];
            match weight.cmp(&slot.0) {
                Ordering::Less => *slot = (weight, 1 << obs),
                Ordering::Equal => slot.1 |= 1 << obs,
                Ordering::Greater => {}
            }
        }
        best
    }

    #[test]
    fn random_graphs_against_brute_force() {
        let mut rng = Rng::new(13);
        // repeats make ties; 0.5 weighs 0, 0.8 weighs < 0
        let palette = [0.05, 0.2, 0.2, 0.2, 0.35, 0.5, 0.8];
        for trial in 0..400 {
            let n = 2 + (rng.next_u64() % 9) as u32;
            let candidates = (n * (n + 1) / 2) as f64;
            let mut rows = Vec::new();
            for u in 0..n {
                for v in u + 1..=n {
                    if rng.next_f64() > 12.0 / candidates {
                        continue;
                    }
                    let first = rng.next_u64() % 4;
                    let masks = [first, first ^ (1 + rng.next_u64() % 3)];
                    for mask in &masks[..1 + (rng.next_u64() % 4 == 0) as usize] {
                        if rows.len() == 14 {
                            break;
                        }
                        let p = match trial % 2 {
                            0 => palette[(rng.next_u64() % 7) as usize],
                            _ if rng.next_u64() % 8 == 0 => 0.55 + 0.4 * rng.next_f64(),
                            _ => 0.02 + 0.45 * rng.next_f64(),
                        };
                        let obs = (0..2u32).filter(|o| mask >> o & 1 == 1).collect();
                        rows.push((if v == n { vec![u] } else { vec![u, v] }, obs, p));
                    }
                }
            }
            let dem = Dem::from_rows(n, 2, rows);
            let m = Mwpm::new(&dem).unwrap();
            let best = brute(&m, &dem);
            let sample = |_| (rng.next_u64() % (1 << n)) as usize;
            let syndromes: Vec<usize> = if n <= 8 { (0..1 << n).collect() } else { (0..256).map(sample).collect() };
            let mut syn = BitMat::zeros(syndromes.len(), n as usize);
            for (row, &s) in syndromes.iter().enumerate() {
                (0..n as usize).filter(|&d| s >> d & 1 == 1).for_each(|d| syn.set(row, d, true));
            }
            let (out, weights) = (m.decode(syn.as_rows()).unwrap(), m.weights(syn.as_rows()).unwrap());
            for (row, &s) in syndromes.iter().enumerate() {
                let (got, (want, masks)) = (out.predictions.data[row], best[s]);
                if want == i64::MAX {
                    assert!(weights[row].is_infinite() && got == 0, "trial {trial}, syndrome {s:b}: there is no matching");
                } else {
                    assert_eq!((weights[row] * m.unit).round() as i64, want, "trial {trial}, syndrome {s:b}: weight");
                    assert!(masks >> got & 1 == 1, "trial {trial}, syndrome {s:b}: observables {got:b} are not a cheapest matching's");
                }
            }
        }
    }
}
