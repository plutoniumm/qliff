//! Localised statistics decoding (Hillmann, Berent, Quintavalle, Eisert, Wille, Roffe, arXiv:2406.18655), as
//! ldpc's BpLsdDecoder runs it: clusters grow until valid, then each is solved by OSD-CS of `order`.
use super::{rank, xor, Graph, NONE};

#[derive(Default)]
struct Cluster {
    dets: Vec<u32>,
    cols: Vec<u32>,
    /// Basis rows in elimination order: a row is 0 at every earlier pivot.
    basis: Vec<u32>,
    free: Vec<u32>,
    /// Detectors that may still touch an outside column.
    edge: Vec<u32>,
    /// Fired detectors the basis leaves unexplained; 0 is valid.
    ones: u32,
    alive: bool,
    /// No outside column touches it: never valid (H rank deficient there).
    stuck: bool,
}

/// The owner tables are all NONE between shots.
#[derive(Default)]
pub(crate) struct Work {
    wd: usize,
    cl: Vec<Cluster>,
    det_of: Vec<u32>,
    col_of: Vec<u32>,
    /// Basis rows: image (`wd` words each), pivot detector, column, the earlier rows it was reduced by.
    img: Vec<u64>,
    piv: Vec<u32>,
    col: Vec<u32>,
    dep_ptr: Vec<u32>,
    dep: Vec<u32>,
    flag: Vec<bool>,
    /// The syndrome reduced by every cluster's basis, and the syndrome itself.
    res: Vec<u64>,
    syn: Vec<u64>,
    v: Vec<u64>,
    live: Vec<u32>,
    sol: Vec<u32>,
    best: Vec<u32>,
}

impl Work {
    pub(crate) fn new(m: usize, n: usize) -> Work {
        let wd = m.div_ceil(64);
        Work {
            wd,
            cl: Vec::new(),
            det_of: vec![NONE; m],
            col_of: vec![NONE; n],
            img: Vec::new(),
            piv: Vec::new(),
            col: Vec::new(),
            dep_ptr: Vec::new(),
            dep: Vec::new(),
            flag: vec![false; m],
            res: vec![0; wd],
            syn: vec![0; wd],
            v: vec![0; wd],
            live: Vec::new(),
            sol: Vec::new(),
            best: Vec::new(),
        }
    }
}

impl Work {
    #[cfg(test)]
    pub(crate) fn clean(&self) -> bool {
        self.det_of.iter().chain(&self.col_of).all(|&o| o == NONE) && self.flag.iter().all(|&f| !f)
    }
}

#[inline]
fn bit(v: &[u64], d: u32) -> bool {
    v[d as usize / 64] >> (d % 64) & 1 == 1
}

#[inline]
fn flip(v: &mut [u64], d: u32) {
    v[d as usize / 64] ^= 1 << (d % 64);
}

/// LSD of `fired` from BP's log-ratios (lower = more likely fired), into `dec`.
pub(crate) fn solve(g: &Graph, w: &mut Work, fired: &[u32], llr: &[f64], order: usize, dec: &mut [u8]) {
    (w.img.clear(), w.piv.clear(), w.col.clear(), w.dep.clear(), w.dep_ptr.clear());
    w.dep_ptr.push(0);
    w.res.fill(0);
    let k = fired.len();
    if w.cl.len() < k {
        w.cl.resize_with(k, Cluster::default);
    }
    for (i, &d) in fired.iter().enumerate() {
        let c = &mut w.cl[i];
        (c.cols.clear(), c.basis.clear(), c.free.clear(), c.dets.clear(), c.edge.clear());
        (c.dets.push(d), c.edge.push(d));
        (c.ones, c.alive, c.stuck) = (1, true, false);
        w.det_of[d as usize] = i as u32;
        flip(&mut w.res, d);
    }
    w.syn.copy_from_slice(&w.res);
    // grow every invalid cluster by one column a step, smallest first (ldpc's order)
    w.live.clear();
    w.live.extend(0..k as u32);
    while !w.live.is_empty() {
        for n in 0..w.live.len() {
            let i = w.live[n] as usize;
            if w.cl[i].alive && w.cl[i].ones > 0 && grow(g, w, i, llr).is_none() {
                w.cl[i].stuck = true;
            }
        }
        let cl = &w.cl;
        w.live.clear();
        w.live.extend((0..k as u32).filter(|&i| cl[i as usize].alive && cl[i as usize].ones > 0 && !cl[i as usize].stuck));
        w.live.sort_by_key(|&i| (cl[i as usize].cols.len(), i));
    }
    if order > 0 {
        // ldpc's apply_lsdw: grow until `order` non-pivot columns, at most `order` steps and no more than its columns
        for i in 0..k {
            let (mut i, mut step) = (i, 0);
            let start = w.cl[i].cols.len();
            while w.cl[i].alive && !w.cl[i].stuck && w.cl[i].free.len() < order && step < order && step <= start {
                match grow(g, w, i, llr) {
                    Some(j) => i = j,
                    None => break,
                }
                step += 1;
            }
        }
    }
    dec.fill(0);
    for i in 0..k {
        if !w.cl[i].alive {
            continue;
        }
        let mut best = local(g, w, i, &[]);
        w.best.clone_from(&w.sol);
        if order > 0 && !w.cl[i].free.is_empty() {
            let mut free = std::mem::take(&mut w.cl[i].free);
            free.sort_by(|&a, &b| rank(llr, a, b));
            let top = order.min(free.len());
            let pairs = (0..top).flat_map(|a| (a + 1..top).map(move |b| [a, b]));
            for pick in (0..free.len()).map(|a| [a, a]).chain(pairs) {
                let extra = if pick[0] == pick[1] { &[free[pick[0]]][..] } else { &[free[pick[0]], free[pick[1]]][..] };
                let cost = local(g, w, i, extra) + extra.iter().map(|&c| g.cost[c as usize]).sum::<f64>();
                if cost < best {
                    best = cost;
                    w.best.clone_from(&w.sol);
                    w.best.extend_from_slice(extra);
                }
            }
            w.cl[i].free = free;
        }
        w.best.iter().for_each(|&c| dec[c as usize] = 1);
    }
    for c in &w.cl[..k] {
        c.dets.iter().for_each(|&d| w.det_of[d as usize] = NONE);
        c.cols.iter().for_each(|&j| w.col_of[j as usize] = NONE);
    }
}

/// Cluster i's pivot columns with `extra` put in, into `w.sol`; returns their cost.
fn local(g: &Graph, w: &mut Work, i: usize, extra: &[u32]) -> f64 {
    let wd = w.wd;
    let c = &w.cl[i];
    w.v.fill(0);
    for &d in &c.dets {
        if bit(&w.syn, d) {
            flip(&mut w.v, d);
        }
    }
    for &e in extra {
        g.dem.dets(g.cols[e as usize] as usize).iter().for_each(|&d| flip(&mut w.v, d));
    }
    for &r in &c.basis {
        if bit(&w.v, w.piv[r as usize]) {
            xor(&mut w.v, &w.img[r as usize * wd..][..wd]);
            w.flag[r as usize] = true;
        }
    }
    // row r = column col[r] + rows dep[r]; deps come earlier, so a flag is final when reached
    w.sol.clear();
    let mut cost = 0.0;
    for &r in c.basis.iter().rev() {
        let r = r as usize;
        if std::mem::take(&mut w.flag[r]) {
            w.sol.push(w.col[r]);
            cost += g.cost[w.col[r] as usize];
            for &q in &w.dep[w.dep_ptr[r] as usize..w.dep_ptr[r + 1] as usize] {
                w.flag[q as usize] ^= true;
            }
        }
    }
    cost
}

/// Grow cluster i by its most likely boundary column (lower index on a tie); None when nothing outside touches it.
fn grow(g: &Graph, w: &mut Work, i: usize, llr: &[f64]) -> Option<usize> {
    let mut pick = NONE;
    let col_of = &w.col_of;
    // rescans the boundary each step, O(boundary x degree); a heap per cluster if big clusters cost
    w.cl[i].edge.retain(|&d| {
        let (lo, hi) = g.edges(d as usize);
        let mut open = false;
        for &j in &g.edge_col[lo..hi] {
            if col_of[j as usize] != i as u32 {
                open = true;
                if pick == NONE || rank(llr, j, pick).is_lt() {
                    pick = j;
                }
            }
        }
        open
    });
    (pick != NONE).then(|| add(g, w, i, pick as usize))
}

/// Returns the cluster column j ends in, after absorbing every cluster it touches.
fn add(g: &Graph, w: &mut Work, i: usize, j: usize) -> usize {
    let mut into = i;
    if w.col_of[j] != NONE {
        // already placed in another cluster: just merge
        return merge(w, into, w.col_of[j] as usize);
    }
    let dets = g.dem.dets(g.cols[j] as usize);
    for &d in dets {
        let o = w.det_of[d as usize];
        if o != NONE && o as usize != into {
            into = merge(w, into, o as usize);
        }
    }
    let c = &mut w.cl[into];
    for &d in dets {
        if w.det_of[d as usize] == NONE {
            w.det_of[d as usize] = into as u32;
            (c.dets.push(d), c.edge.push(d));
        }
    }
    w.col_of[j] = into as u32;
    c.cols.push(j as u32);
    let wd = w.wd;
    w.v.fill(0);
    dets.iter().for_each(|&d| flip(&mut w.v, d));
    let start = w.dep.len();
    for &r in &c.basis {
        if bit(&w.v, w.piv[r as usize]) {
            xor(&mut w.v, &w.img[r as usize * wd..][..wd]);
            w.dep.push(r);
        }
    }
    let Some(k) = (0..wd).find(|&k| w.v[k] != 0) else {
        w.dep.truncate(start);
        c.free.push(j as u32);
        return into;
    };
    let p = (k * 64) as u32 + w.v[k].trailing_zeros();
    let r = w.piv.len() as u32;
    (w.piv.push(p), w.col.push(j as u32), w.dep_ptr.push(w.dep.len() as u32));
    w.img.extend_from_slice(&w.v);
    c.basis.push(r);
    if bit(&w.res, p) {
        // the residual's bits on the row's support flip: set ones go out, clear ones come in
        let (mut gone, mut came) = (0, 0);
        for (x, &y) in w.res.iter_mut().zip(&w.v) {
            gone += (*x & y).count_ones();
            came += (!*x & y).count_ones();
            *x ^= y;
        }
        c.ones = c.ones + came - gone;
    }
    into
}

/// The smaller cluster goes into the other (b on a tie, as ldpc); bases concatenate as clusters own disjoint detectors.
fn merge(w: &mut Work, a: usize, b: usize) -> usize {
    let (big, small) = if w.cl[b].cols.len() > w.cl[a].cols.len() { (b, a) } else { (a, b) };
    let mut s = std::mem::take(&mut w.cl[small]);
    s.dets.iter().for_each(|&d| w.det_of[d as usize] = big as u32);
    s.cols.iter().for_each(|&j| w.col_of[j as usize] = big as u32);
    let c = &mut w.cl[big];
    c.dets.append(&mut s.dets);
    c.cols.append(&mut s.cols);
    c.basis.append(&mut s.basis);
    c.free.append(&mut s.free);
    c.edge.append(&mut s.edge);
    c.ones += s.ones;
    (s.alive, s.ones) = (false, 0);
    w.cl[small] = s;
    big
}
