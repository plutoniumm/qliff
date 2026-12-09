//! qliff-uf: union-find decoding (Delfosse and Nickerson, arXiv 1709.06218) with weighted growth and
//! the peeling decoder.
//!
//! The smallest odd free clusters grow together, and time jumps straight to the next full edge.
use qliff_core::decode::per_shot;
use qliff_core::error::invalid;
use qliff_core::{BitMat, BitRows, Decoded, Decoder, Dem, Result};
use std::cmp::Reverse;
use std::collections::BinaryHeap;

#[cfg(feature = "py")]
pub mod py;

/// No node or edge; as an edge's far end, the boundary.
const NONE: u32 = u32::MAX;
const CLIP: f64 = 1e-12;
/// The heaviest edge's integer weight; growth jumps between full edges, so resolution is free.
const LEVELS: f64 = 65535.0;

/// Union-find (Delfosse-Nickerson) on a graphlike model.
pub struct Uf {
    n_detectors: usize,
    n_observables: usize,
    n_mechanisms: usize,
    /// Node n's edges are `adj[ptr[n]..ptr[n + 1]]` as (edge, far end or NONE, weight), the boundary last.
    ptr: Vec<u32>,
    adj: Vec<(u32, u32, u32)>,
    ends: Vec<(u32, u32)>,
    obs: Vec<u64>,
    mech: Vec<u32>,
    /// Unseen mechanisms likelier than not, and the observables they flip.
    flip_mech: Vec<u32>,
    flip_obs: u64,
}

impl Uf {
    pub fn new(dem: &Dem) -> Result<Self> {
        // observables ride in a u64 mask, as `edges` refuses more than 64
        // rows of one signature combine as p + q - 2pq; the first row's mechanism stands for them
        let rows = dem.edges("uf")?;
        let n = dem.n_detectors as usize;
        // same ends, different observables: the likelier edge stays, as in mwpm
        let mut edges: Vec<(u32, u32, u64, f64, u32)> = Vec::new();
        let (mut flip_mech, mut flip_obs) = (Vec::new(), 0u64);
        for (&(u, v, obs), &(p, m)) in &rows {
            if u == NONE {
                if p > 0.5 {
                    flip_obs ^= obs;
                    flip_mech.push(m);
                }
                continue;
            }
            match edges.last_mut().filter(|e| (e.0, e.1) == (u, v)) {
                Some(e) if p > e.3 => *e = (u, v, obs, p, m),
                Some(_) => {}
                None => edges.push((u, v, obs, p, m)),
            }
        }
        // p >= 1/2 clips to a free edge (weight 1); mwpm flips such edges instead
        let lw: Vec<f64> = edges
            .iter()
            .map(|e| {
                let p = e.3.clamp(CLIP, 0.5);
                ((1.0 - p) / p).ln()
            })
            .collect();
        let heaviest = lw.iter().fold(0.0f64, |a, &b| a.max(b));
        let scale = if heaviest > 0.0 { LEVELS / heaviest } else { 1.0 };
        let w: Vec<u32> = lw.iter().map(|&x| ((x * scale).round() as u32).max(1)).collect();
        let mut near = vec![Vec::new(); n];
        for (i, &(u, v, ..)) in edges.iter().enumerate() {
            near[u as usize].push((i as u32, v, w[i]));
            if v != NONE {
                near[v as usize].push((i as u32, u, w[i]));
            }
        }
        let (mut ptr, mut adj) = (vec![0u32], Vec::with_capacity(2 * edges.len()));
        for list in &near {
            adj.extend_from_slice(list);
            ptr.push(adj.len() as u32);
        }
        Ok(Uf {
            n_detectors: n,
            n_observables: dem.n_observables as usize,
            n_mechanisms: dem.len(),
            ptr,
            adj,
            ends: edges.iter().map(|e| (e.0, e.1)).collect(),
            obs: edges.iter().map(|e| e.2).collect(),
            mech: edges.iter().map(|e| e.4).collect(),
            flip_mech,
            flip_obs,
        })
    }

    /// The observables the correction crosses (its edges in `s.fix`); None when nothing explains the shot.
    fn shot(&self, s: &mut Scratch, fired: &[u32]) -> Option<u64> {
        s.fix.clear();
        for &d in fired {
            s.touch(d);
            s.node[d as usize].odd = true;
            s.defect[d as usize] = true;
        }
        let out = self.grow(s, fired).then(|| self.peel(s));
        s.reset();
        out
    }

    /// Equal clusters grow together, so the two defects of a pair meet halfway; false when one is stuck.
    fn grow(&self, s: &mut Scratch, fired: &[u32]) -> bool {
        let mut roots = std::mem::take(&mut s.roots);
        roots.clear();
        roots.extend_from_slice(fired);
        let mut first = true;
        while !roots.is_empty() {
            for &r in &roots {
                let n = &mut s.node[r as usize];
                (n.grow, n.since, n.near) = (true, 0, (0, 0));
            }
            s.cands.clear();
            // tick << 32 | root, sorted latest first
            for &r in &roots {
                match if first { self.first(s, r) } else { self.look(s, r, 0) } {
                    Some(t) if t != u32::MAX => s.due.push((t as u64) << 32 | r as u64),
                    // stuck: no live edge
                    _ => {
                        roots.iter().for_each(|&r| s.node[r as usize].grow = false);
                        s.due.clear();
                        s.roots = roots;
                        return false;
                    }
                }
            }
            s.due.sort_unstable_by(|a, b| b.cmp(a));
            first = false;
            roots.clear();
            let mut tick = 0;
            loop {
                let due = match (s.due.last(), s.late.peek()) {
                    (Some(&a), Some(&Reverse(b))) if b < a => s.late.pop().map(|b| b.0),
                    (Some(_), _) => s.due.pop(),
                    (None, _) => s.late.pop().map(|b| b.0),
                };
                let t = due.map_or(u32::MAX, |v| (v >> 32) as u32);
                if t != tick && !roots.is_empty() {
                    self.join(s, &roots);
                    roots.clear();
                }
                let Some(v) = due else { break };
                tick = t;
                let r = v as u32;
                match self.look(s, r, t) {
                    Some(next) => s.late.push(Reverse((next as u64) << 32 | r as u64)),
                    None => {
                        s.node[r as usize].grow = false;
                        roots.push(r);
                    }
                }
            }
            // skip stale entries: merged, grown or done since queued
            roots.clear();
            let mut size = 0;
            while let Some(&Reverse((k, r))) = s.heap.peek() {
                if !roots.is_empty() && k != size {
                    break;
                }
                s.heap.pop();
                let ru = r as usize;
                if s.node[ru].parent == r && s.node[ru].size == k && s.node[ru].odd && s.node[ru].bnd == NONE {
                    size = k;
                    roots.push(r);
                }
            }
            roots.dedup();
        }
        s.roots = roots;
        true
    }

    /// `look` at tick 0 of the first class: an edge to another fired detector fills from both ends.
    fn first(&self, s: &mut Scratch, x: u32) -> Option<u32> {
        let (lo, hi) = (self.ptr[x as usize], self.ptr[x as usize + 1]);
        let (mut next, start) = (u32::MAX, s.cands.len());
        for (k, &(_, y, w)) in (lo..hi).zip(&self.adj[lo as usize..hi as usize]) {
            let both = (y != NONE && s.defect[y as usize]) as u32;
            let at = (w + both) >> both;
            if at <= next {
                if at < next {
                    s.cands.truncate(start);
                    next = at;
                }
                s.cands.push((x, k));
            }
        }
        s.node[x as usize].near = (start as u32, (s.cands.len() - start) as u32);
        Some(next)
    }

    fn join(&self, s: &mut Scratch, stopped: &[u32]) {
        for k in 0..s.full.len() {
            let e = s.full[k];
            let (a, b) = self.ends[e as usize];
            if b == NONE {
                let ra = find(&mut s.node, a) as usize;
                if s.node[ra].bnd == NONE {
                    s.node[ra].bnd = e;
                }
                continue;
            }
            s.touch(a);
            s.touch(b);
            let (ra, rb) = (find(&mut s.node, a), find(&mut s.node, b));
            if ra != rb {
                s.union(ra, rb);
                s.link(a, e);
                s.link(b, e);
            }
        }
        s.full.clear();
        for &r in stopped {
            let r = find(&mut s.node, r);
            let ru = r as usize;
            if s.node[ru].odd && s.node[ru].bnd == NONE {
                s.heap.push(Reverse((s.node[ru].size, r)));
            }
        }
    }

    /// None when an edge of r is full at tick t (pushed to `s.full`); else the tick its nearest edge fills.
    fn look(&self, s: &mut Scratch, r: u32, t: u32) -> Option<u32> {
        let ru = r as usize;
        let mine = t - s.node[ru].since;
        s.node[ru].since = t;
        // if one of the last look's nearest edges is full, no other edge can be
        let (lo, n) = s.node[ru].near;
        let before = s.full.len();
        for i in lo as usize..(lo + n) as usize {
            let (x, k) = s.cands[i];
            let (e, y, w) = self.adj[k as usize];
            if far(&mut s.node, r, y, t).is_some_and(|(theirs, _)| s.node[x as usize].rad + mine + theirs >= w) {
                s.full.push(e);
            }
        }
        if s.full.len() > before {
            for &x in &s.border[ru] {
                s.node[x as usize].rad += mine;
            }
            return None;
        }
        let (mut next, mut full, start) = (u32::MAX, false, s.cands.len());
        let mut border = std::mem::take(&mut s.border[ru]);
        border.retain(|&x| {
            let xu = x as usize;
            s.node[xu].rad += mine;
            let ours = s.node[xu].rad;
            let (lo, hi) = (self.ptr[xu], self.ptr[xu + 1]);
            let mut live = false;
            for (k, &(e, y, w)) in (lo..hi).zip(&self.adj[lo as usize..hi as usize]) {
                let Some((theirs, growing)) = far(&mut s.node, r, y, t) else { continue };
                // the other end's grower may have pushed it already; joins wait for the tick's end
                if ours + theirs >= w {
                    full = true;
                    s.full.push(e);
                } else {
                    live = true;
                    let at = t + ((w - ours - theirs + growing as u32) >> growing as u32); // rounded up
                    if at <= next {
                        if at < next {
                            s.cands.truncate(start);
                            next = at;
                        }
                        s.cands.push((x, k));
                    }
                }
            }
            live
        });
        s.border[ru] = border;
        s.node[ru].near = (start as u32, (s.cands.len() - start) as u32);
        (!full).then_some(next)
    }

    fn peel(&self, s: &mut Scratch) -> u64 {
        let mut obs = self.flip_obs;
        for k in 0..s.nodes.len() {
            let r = s.nodes[k] as usize;
            if s.node[r].parent == r as u32 && s.node[r].bnd != NONE {
                s.link(self.ends[s.node[r].bnd as usize].0, s.node[r].bnd);
            }
        }
        let mut leaves = std::mem::take(&mut s.leaves);
        leaves.extend(s.nodes.iter().filter(|&&x| s.node[x as usize].deg == 1));
        while let Some(x) = leaves.pop() {
            let xu = x as usize;
            if s.node[xu].deg != 1 {
                continue; // the last of its tree, or the far end of a one-edge tree
            }
            let e = s.node[xu].xr;
            let (a, b) = self.ends[e as usize];
            let y = a ^ b ^ x; // NONE across the boundary edge
            s.cut(x, e);
            if s.defect[xu] {
                s.defect[xu] = false;
                obs ^= self.obs[e as usize];
                s.fix.push(e);
                if y != NONE {
                    s.defect[y as usize] ^= true;
                }
            }
            if y != NONE {
                s.cut(y, e);
                if s.node[y as usize].deg == 1 {
                    leaves.push(y);
                }
            }
        }
        s.leaves = leaves;
        debug_assert!(s.nodes.iter().all(|&x| !s.defect[x as usize]), "a tree left a defect");
        obs
    }

    /// Each shot's correction as a (shots, mechanisms) bit table; an empty row where none explains it.
    pub fn corrections(&self, syndromes: BitRows<'_>) -> Result<BitMat> {
        if syndromes.bits != self.n_detectors {
            return invalid("syndromes", &format!("have {} detectors", self.n_detectors), syndromes.bits);
        }
        let mut out = BitMat::zeros(syndromes.rows, self.n_mechanisms);
        let (mut s, mut fired) = (Scratch::new(self), Vec::new());
        for shot in 0..syndromes.rows {
            fired.clear();
            syndromes.ones(shot, &mut fired);
            if self.shot(&mut s, &fired).is_some() {
                for m in s.fix.iter().map(|&e| self.mech[e as usize]).chain(self.flip_mech.iter().copied()) {
                    out.set(shot, m as usize, true);
                }
            }
        }
        Ok(out)
    }
}

impl Decoder for Uf {
    fn n_detectors(&self) -> usize {
        self.n_detectors
    }

    fn n_observables(&self) -> usize {
        self.n_observables
    }

    fn decode(&self, syndromes: BitRows<'_>) -> Result<Decoded> {
        per_shot(syndromes, self.n_detectors, self.n_observables, false, || Scratch::new(self), |s, fired, prediction, _| {
            if let Some(obs) = self.shot(s, fired) {
                for (i, byte) in prediction.iter_mut().enumerate() {
                    *byte = (obs >> (8 * i)) as u8;
                }
            }
            Ok(())
        })
    }
}

/// The units y's side has given an edge of grower r at tick t, and whether it grows; None when y is in r.
#[inline]
fn far(node: &mut [Node], r: u32, y: u32, t: u32) -> Option<(u32, bool)> {
    if y == NONE {
        return Some((0, false));
    }
    let o = find(node, y);
    let (theirs, top) = (node[y as usize].rad, node[o as usize]);
    match (o == r, top.grow) {
        (true, _) => None,
        (false, true) => Some((theirs + t - top.since, true)),
        (false, false) => Some((theirs, false)),
    }
}

#[inline]
fn find(node: &mut [Node], mut x: u32) -> u32 {
    while node[x as usize].parent != x {
        let g = node[node[x as usize].parent as usize].parent;
        node[x as usize].parent = g;
        x = g;
    }
    x
}

#[derive(Clone, Copy)]
struct Node {
    parent: u32,
    /// Units its clusters have grown on its edges.
    rad: u32,
    /// As a root: the tick up to which its units are on its nodes.
    since: u32,
    grow: bool,
    odd: bool,
    on: bool,
    size: u32,
    bnd: u32,
    near: (u32, u32),
    deg: u32,
    /// XOR of its tree edges' numbers, so a leaf's is its one edge.
    xr: u32,
}

impl Node {
    fn new(x: u32) -> Self {
        Node { parent: x, rad: 0, since: 0, grow: false, odd: false, on: false, size: 1, bnd: NONE, near: (0, 0), deg: 0, xr: 0 }
    }
}

struct Scratch {
    node: Vec<Node>,
    /// Per root: its nodes that may still have edges to grow.
    border: Vec<Vec<u32>>,
    defect: Vec<bool>,
    nodes: Vec<u32>,
    cands: Vec<(u32, u32)>,
    heap: BinaryHeap<Reverse<(u32, u32)>>,
    due: Vec<u64>,
    late: BinaryHeap<Reverse<u64>>,
    roots: Vec<u32>,
    full: Vec<u32>,
    leaves: Vec<u32>,
    fix: Vec<u32>,
}

impl Scratch {
    fn new(uf: &Uf) -> Self {
        let n = uf.n_detectors;
        Scratch {
            node: (0..n as u32).map(Node::new).collect(),
            border: vec![Vec::new(); n],
            defect: vec![false; n],
            nodes: Vec::new(),
            cands: Vec::new(),
            heap: BinaryHeap::new(),
            due: Vec::new(),
            late: BinaryHeap::new(),
            roots: Vec::new(),
            full: Vec::new(),
            leaves: Vec::new(),
            fix: Vec::new(),
        }
    }

    #[inline]
    fn touch(&mut self, x: u32) {
        if !self.node[x as usize].on {
            self.node[x as usize].on = true;
            self.nodes.push(x);
            self.border[x as usize].push(x);
        }
    }

    #[inline]
    fn link(&mut self, x: u32, e: u32) {
        self.node[x as usize].deg += 1;
        self.node[x as usize].xr ^= e;
    }

    #[inline]
    fn cut(&mut self, x: u32, e: u32) {
        self.node[x as usize].deg -= 1;
        self.node[x as usize].xr ^= e;
    }

    fn union(&mut self, a: u32, b: u32) {
        let (a, b) = (a as usize, b as usize);
        let (big, small) = if self.node[a].size >= self.node[b].size { (a, b) } else { (b, a) };
        self.node[small].parent = big as u32;
        self.node[big].size += self.node[small].size;
        self.node[big].odd ^= self.node[small].odd;
        if self.node[big].bnd == NONE {
            self.node[big].bnd = self.node[small].bnd;
        }
        // the shorter border list goes into the longer, and the emptied one keeps its allocation
        let mut moved = std::mem::take(&mut self.border[small]);
        if moved.len() > self.border[big].len() {
            std::mem::swap(&mut moved, &mut self.border[big]);
        }
        self.border[big].extend_from_slice(&moved);
        moved.clear();
        self.border[small] = moved;
    }

    fn reset(&mut self) {
        for &x in &self.nodes {
            let x = x as usize;
            self.node[x] = Node::new(x as u32);
            self.border[x].clear();
            self.defect[x] = false;
        }
        self.nodes.clear();
        self.heap.clear();
        self.full.clear();
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use qliff_core::rng::Rng;
    use qliff_core::Error;

    /// The probability whose weight ln((1 - p) / p) is `w`.
    fn p(w: f64) -> f64 {
        1.0 / (1.0 + w.exp())
    }

    /// A model with 2 observables from (detectors, observables, weight) rows.
    fn model(n: u32, rows: &[(&[u32], &[u32], f64)]) -> Dem {
        Dem::from_rows(n, 2, rows.iter().map(|r| (r.0.to_vec(), r.1.to_vec(), p(r.2))).collect())
    }

    fn syndromes(n: usize, shots: &[&[usize]]) -> BitMat {
        let mut syn = BitMat::zeros(shots.len(), n);
        for (s, fired) in shots.iter().enumerate() {
            for &d in *fired {
                syn.set(s, d, true);
            }
        }
        syn
    }

    fn decode(dem: &Dem, shots: &[&[usize]]) -> Vec<u8> {
        let uf = Uf::new(dem).unwrap();
        let syn = syndromes(dem.n_detectors as usize, shots);
        let out = uf.decode(syn.as_rows()).unwrap();
        assert!(out.logits.is_empty() && out.predictions.rows == shots.len());
        valid(dem, &syn, &out.predictions, &uf.corrections(syn.as_rows()).unwrap());
        out.predictions.data
    }

    fn valid(dem: &Dem, syn: &BitMat, pred: &BitMat, fix: &BitMat) {
        for s in 0..syn.rows {
            let (mut dets, mut obs) = (vec![false; dem.n_detectors as usize], vec![false; dem.n_observables as usize]);
            for m in (0..dem.len()).filter(|&m| fix.get(s, m)) {
                dem.dets(m).iter().for_each(|&d| dets[d as usize] ^= true);
                dem.obss(m).iter().for_each(|&o| obs[o as usize] ^= true);
            }
            assert!((0..dets.len()).all(|d| dets[d] == syn.get(s, d)), "shot {s}: the correction does not give its syndrome");
            assert!((0..obs.len()).all(|o| obs[o] == pred.get(s, o)), "shot {s}: the prediction is not the correction's");
        }
    }

    // 0 -1- 1 -2- 2 -1- 3, boundary edges of weight 3; observable 0 on 1-2, 1 on 0's boundary edge
    fn path() -> Dem {
        model(5, &[(&[0, 1], &[], 1.0), (&[1, 2], &[0], 2.0), (&[2, 3], &[], 1.0), (&[0], &[1], 3.0), (&[3], &[], 3.0)])
    }

    #[test]
    fn one_and_two_defects_on_a_line() {
        let got = decode(&path(), &[&[], &[0], &[1], &[3], &[1, 2], &[0, 3], &[0, 2], &[0, 1, 2, 3]]);
        assert_eq!(got, vec![0, 2, 2, 0, 1, 1, 1, 0]);
    }

    #[test]
    fn clusters_reach_the_boundary() {
        let m = model(4, &[(&[0, 1], &[], 1.0), (&[1, 2], &[0], 9.0), (&[2, 3], &[], 1.0), (&[0], &[1], 3.0), (&[3], &[], 3.0)]);
        assert_eq!(decode(&m, &[&[0], &[1], &[3], &[0, 3], &[1, 2]]), vec![2, 2, 0, 2, 2]);
        let m = model(2, &[(&[0, 1], &[0], 4.0), (&[0], &[1], 1.0), (&[1], &[], 1.0)]);
        assert_eq!(decode(&m, &[&[0, 1]]), vec![2]);
        let m = model(2, &[(&[0, 1], &[0], 1.0), (&[0], &[1], 4.0), (&[1], &[], 4.0)]);
        assert_eq!(decode(&m, &[&[0, 1]]), vec![1]);
    }

    #[test]
    fn clusters_of_one_size_grow_together() {
        // alone, 0 takes 0-1 and 2 drags both to 0's boundary (18); together: 0-2, 1 to its boundary (13)
        let m = model(3, &[(&[0, 1], &[0], 4.0), (&[0, 2], &[], 8.0), (&[0], &[0], 6.0), (&[1], &[0], 5.0)]);
        assert_eq!(decode(&m, &[&[0, 1, 2]]), vec![1]);
        let fix = Uf::new(&m).unwrap().corrections(syndromes(3, &[&[0, 1, 2]]).as_rows()).unwrap();
        let used: Vec<&[u32]> = (0..m.len()).filter(|&k| fix.get(0, k)).map(|k| m.dets(k)).collect();
        assert_eq!(used, vec![&[0, 2][..], &[1][..]]);
    }

    #[test]
    fn no_explanation_predicts_no_flip() {
        let uf = Uf::new(&path()).unwrap();
        let syn = syndromes(5, &[&[4], &[0, 4]]);
        assert_eq!(uf.decode(syn.as_rows()).unwrap().predictions.data, vec![0, 0]);
        let uf = Uf::new(&model(3, &[(&[0, 1], &[0], 1.0), (&[1, 2], &[1], 1.0)])).unwrap();
        let syn = syndromes(3, &[&[0], &[0, 2]]);
        assert_eq!(uf.decode(syn.as_rows()).unwrap().predictions.data, vec![0, 3]);
    }

    /// The growth rule a step at a time on per-edge counters: each node's cluster as its smallest node.
    fn by_steps(uf: &Uf, fired: &[u32]) -> Option<Vec<u32>> {
        let n = uf.n_detectors;
        let mut w = vec![0; uf.ends.len()];
        uf.adj.iter().for_each(|&(e, _, x)| w[e as usize] = x);
        let (mut label, mut on, mut odd, mut bnd) = ((0..n).collect::<Vec<_>>(), vec![false; n], vec![false; n], vec![false; n]);
        let mut grown = vec![0u32; w.len()];
        fired.iter().for_each(|&d| (on[d as usize], odd[d as usize]) = (true, true));
        loop {
            let size = |c: usize| (0..n).filter(|&x| on[x] && label[x] == c).count();
            let free: Vec<usize> = (0..n).filter(|&c| label[c] == c && odd[c] && !bnd[c]).collect();
            let Some(k) = free.iter().map(|&c| size(c)).min() else { break };
            let mut rate = vec![0u32; w.len()];
            for c in free.into_iter().filter(|&c| size(c) == k) {
                let mut live = false;
                for x in (0..n).filter(|&x| on[x] && label[x] == c) {
                    for &(e, y, _) in &uf.adj[uf.ptr[x] as usize..uf.ptr[x + 1] as usize] {
                        if grown[e as usize] < w[e as usize] && (y == NONE || label[y as usize] != c) {
                            rate[e as usize] += 1;
                            live = true;
                        }
                    }
                }
                if !live {
                    return None;
                }
            }
            let step = (0..w.len()).filter(|&e| rate[e] > 0).map(|e| (w[e] - grown[e]).div_ceil(rate[e])).min().unwrap();
            for e in (0..w.len()).filter(|&e| rate[e] > 0) {
                grown[e] = (grown[e] + step * rate[e]).min(w[e]);
                if grown[e] < w[e] {
                    continue;
                }
                let (a, b) = (uf.ends[e].0 as usize, uf.ends[e].1);
                if b == NONE {
                    bnd[label[a]] = true;
                    continue;
                }
                let (b, la, lb) = (b as usize, label[a], label[b as usize]);
                (on[a], on[b]) = (true, true);
                if la != lb {
                    label.iter_mut().filter(|l| **l == lb).for_each(|l| *l = la);
                    (odd[la], bnd[la]) = (odd[la] ^ odd[lb], bnd[la] | bnd[lb]);
                }
            }
        }
        let mut least = vec![usize::MAX; n];
        (0..n).for_each(|x| least[label[x]] = least[label[x]].min(x));
        Some((0..n).map(|x| least[label[x]] as u32).collect())
    }

    #[test]
    fn queued_growth_makes_the_clusters_steps_do() {
        // weights from three values, so that edges often fill at the same tick
        let mut rng = Rng::new(11);
        for _ in 0..40 {
            let n = 2 + (rng.next_u64() % 30) as u32;
            let mut rows = Vec::new();
            let mut edge = |rng: &mut Rng, dets: Vec<u32>| rows.push((dets, vec![], [0.02, 0.05, 0.1][(rng.next_u64() % 3) as usize]));
            for v in 1..n {
                let u = (rng.next_u64() % v as u64) as u32;
                edge(&mut rng, vec![u, v]);
            }
            for _ in 0..n {
                let (u, v) = ((rng.next_u64() % n as u64) as u32, (rng.next_u64() % n as u64) as u32);
                if u != v {
                    edge(&mut rng, vec![u, v]);
                }
                if rng.next_f64() < 0.2 {
                    edge(&mut rng, vec![u]);
                }
            }
            edge(&mut rng, vec![0]);
            let uf = Uf::new(&Dem::from_rows(n, 1, rows)).unwrap();
            let mut s = Scratch::new(&uf);
            for _ in 0..100 {
                let fired: Vec<u32> = (0..n).filter(|_| rng.next_f64() < 0.3).collect();
                for &d in &fired {
                    s.touch(d);
                    s.node[d as usize].odd = true;
                    s.defect[d as usize] = true;
                }
                let got = uf.grow(&mut s, &fired).then(|| {
                    let root: Vec<u32> = (0..n).map(|x| find(&mut s.node, x)).collect();
                    let mut least = vec![u32::MAX; n as usize];
                    (0..n).for_each(|x| least[root[x as usize] as usize] = least[root[x as usize] as usize].min(x));
                    root.iter().map(|&r| least[r as usize]).collect::<Vec<_>>()
                });
                s.reset();
                assert_eq!(got, by_steps(&uf, &fired), "fired {fired:?}");
            }
        }
    }

    #[test]
    fn refuses_a_hyperedge() {
        let m = Dem::from_rows(3, 1, vec![(vec![0, 1, 2], vec![], 0.1)]);
        assert!(matches!(Uf::new(&m), Err(Error::Invalid(_))));
    }

    #[test]
    fn random_graphs_give_back_their_syndromes() {
        let mut rng = Rng::new(7);
        for _ in 0..50 {
            let n = 2 + (rng.next_u64() % 40) as u32;
            let mut rows = Vec::new();
            let mut edge = |rng: &mut Rng, dets: Vec<u32>| {
                let obs = (0..3).filter(|_| rng.next_f64() < 0.3).collect();
                rows.push((dets, obs, 1e-3 + 0.4 * rng.next_f64()));
            };
            for v in 1..n {
                let u = (rng.next_u64() % v as u64) as u32;
                edge(&mut rng, vec![u, v]);
            }
            for _ in 0..n {
                let (u, v) = ((rng.next_u64() % n as u64) as u32, (rng.next_u64() % n as u64) as u32);
                if u != v {
                    edge(&mut rng, vec![u, v]);
                }
                if rng.next_f64() < 0.2 {
                    edge(&mut rng, vec![u]);
                }
            }
            edge(&mut rng, vec![0]);
            let dem = Dem::from_rows(n, 3, rows);
            let uf = Uf::new(&dem).unwrap();
            let mut syn = BitMat::zeros(300, n as usize);
            for s in 0..300 {
                for d in 0..n as usize {
                    syn.set(s, d, rng.next_f64() < 0.25);
                }
            }
            let out = uf.decode(syn.as_rows()).unwrap();
            valid(&dem, &syn, &out.predictions, &uf.corrections(syn.as_rows()).unwrap());
            assert_eq!(out, uf.decode(syn.as_rows()).unwrap());
        }
    }
}
