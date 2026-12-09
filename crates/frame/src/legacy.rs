//! The reference's fast path for circuits measured only at the end (`terminal_of`).
use qliff_core::tableau::{
    lowest_bit, planes_mut, transpose_bits, zrow_support2, Instr, OP_CX, OP_CZ, OP_H, OP_S, OP_SWAP,
    OP_S_DAG, OP_X, OP_Y, OP_Z,
};

/// A random outcome's kick: (op position, X support, Z support).
pub type Kick = (u32, Vec<u32>, Vec<u32>);
pub type Reference = (Vec<bool>, Vec<Kick>);

fn uf_find(parent: &mut [usize], par: &mut [bool], x: usize) -> (usize, bool) {
    let mut root = x;
    let mut p_xr = false;
    while parent[root] != root {
        p_xr ^= par[root];
        root = parent[root];
    }
    // path compression; par[cur] becomes the parity cur -> root
    let mut cur = x;
    let mut p_xc = false;
    while parent[cur] != root {
        let next = parent[cur];
        let edge = par[cur];
        parent[cur] = root;
        par[cur] = p_xr ^ p_xc;
        p_xc ^= edge;
        cur = next;
    }
    (root, p_xr)
}

// impose m_a ^ m_b = s, union by rank, carrying a pin from the absorbed root.
fn uf_union(
    parent: &mut [usize],
    par: &mut [bool],
    rank: &mut [u32],
    pinned: &mut [bool],
    pinval: &mut [bool],
    a: usize,
    b: usize,
    s: bool,
) {
    let (ra, pa) = uf_find(parent, par, a);
    let (rb, pb) = uf_find(parent, par, b);
    if ra == rb {
        return;
    }
    let rel = s ^ pa ^ pb;
    let (child, root) = if rank[ra] < rank[rb] { (ra, rb) } else { (rb, ra) };
    parent[child] = root;
    par[child] = rel;
    if rank[root] == rank[child] {
        rank[root] += 1;
    }
    if pinned[child] && !pinned[root] {
        pinned[root] = true;
        pinval[root] = pinval[child] ^ rel;
    }
}

// impose m_a = v
fn uf_pin(
    parent: &mut [usize],
    par: &mut [bool],
    pinned: &mut [bool],
    pinval: &mut [bool],
    a: usize,
    v: bool,
) {
    let (r, p) = uf_find(parent, par, a);
    if !pinned[r] {
        pinned[r] = true;
        pinval[r] = v ^ p;
    }
}

/// A one-qubit Clifford on a column: x' = a x ^ b z, z' = c x ^ d z, sign ^= p x ^ q z ^ r x z
/// (`m` = [a, b, c, d], `g` = [p, q, r], read before the gate); a run of them is one sweep.
#[derive(Clone, Copy, PartialEq)]
struct One {
    m: [bool; 4],
    g: [bool; 3],
}

const ONE_ID: One = One { m: [true, false, false, true], g: [false; 3] };

impl One {
    fn of(op: u8) -> Option<One> {
        // the maps and sign terms of `ColTableau`'s kernels k_h .. k_z
        let (m, g) = match op {
            OP_H => ([false, true, true, false], [false, false, true]),
            OP_S => ([true, false, true, true], [false, false, true]),
            OP_S_DAG => ([true, false, true, true], [true, false, true]),
            OP_X => (ONE_ID.m, [false, true, false]),
            OP_Y => (ONE_ID.m, [true, true, false]),
            OP_Z => (ONE_ID.m, [true, false, false]),
            _ => return None,
        };
        Some(One { m, g })
    }

    /// [a, b, c, d, p, q, r] as the bits of a byte
    fn code(self) -> u8 {
        self.m.iter().chain(&self.g).enumerate().fold(0, |c, (i, &b)| c | (b as u8) << i)
    }

    fn from_code(c: u8) -> One {
        let b = |i: u8| (c >> i) & 1 == 1;
        One { m: [b(0), b(1), b(2), b(3)], g: [b(4), b(5), b(6)] }
    }

    /// [a, b, c, d, p, q, r] as words of 0 or !0
    fn masks(self) -> [u64; 7] {
        let k = |b: bool| if b { !0u64 } else { 0 };
        [k(self.m[0]), k(self.m[1]), k(self.m[2]), k(self.m[3]), k(self.g[0]), k(self.g[1]), k(self.g[2])]
    }

    /// `self`, then `next`: next's terms read the bits `self` left, so they are put back in self's
    /// inputs (x1 z1 = ac x ^ bd z ^ (ad ^ bc) x z, and ad ^ bc = 1 for an invertible map).
    fn then(self, next: One) -> One {
        let ([a, b, c, d], [p, q, r, t]) = (self.m, next.m);
        let [g0, g1, g2] = next.g;
        One {
            m: [p & a ^ q & c, p & b ^ q & d, r & a ^ t & c, r & b ^ t & d],
            g: [self.g[0] ^ g0 & a ^ g1 & c ^ g2 & a & c, self.g[1] ^ g0 & b ^ g1 & d ^ g2 & b & d, self.g[2] ^ g2],
        }
    }
}

#[inline(always)]
fn turn(m: &[u64; 7], x: u64, z: u64, s: &mut u64) -> (u64, u64) {
    *s ^= x & m[4] ^ z & m[5] ^ x & z & m[6];
    (x & m[0] ^ z & m[1], x & m[2] ^ z & m[3])
}

/// Stabiliser half of a column tableau: row r starts as Z_r, qubit q's bits at `x[q * rw ..]`, `z[q * rw ..]`.
/// One-qubit gates wait per qubit as one `One` until a pair gate or the end needs it.
struct Stab {
    rw: usize,
    x: Vec<u64>,
    z: Vec<u64>,
    s: Vec<u64>,
    // each qubit's waiting `One` by code; `then` and `masks` are indexed by code
    wait: Vec<u8>,
    // per qubit, the words its light cone reached; zeros stay zeros, so a gate sweeps only those
    span: Vec<[usize; 2]>,
    then: Vec<[u8; 6]>,
    masks: Vec<[u64; 7]>,
}

impl Stab {
    fn new(n: usize) -> Stab {
        let rw = n.div_ceil(64).max(1);
        let mut z = vec![0u64; n * rw];
        for q in 0..n {
            z[q * rw + (q >> 6)] = 1 << (q & 63);
        }
        // a gate is one lookup: the 24 one-qubit Cliffords sit among 128 codes
        let then = (0..128u8).map(|c| std::array::from_fn(|op| One::from_code(c).then(One::of(op as u8).expect("H .. Z")).code())).collect();
        let masks = (0..128u8).map(|c| One::from_code(c).masks()).collect();
        let span = (0..n).map(|q| [q >> 6, (q >> 6) + 1]).collect();
        Stab { rw, x: vec![0; n * rw], z, s: vec![0; rw], wait: vec![ONE_ID.code(); n], span, then, masks }
    }

    fn gate(&mut self, op: u8, a: usize, b: usize) {
        if op <= OP_Z {
            self.wait[a] = self.then[self.wait[a] as usize][op as usize];
            return;
        }
        match op {
            // the gates waiting on both qubits, then the pair gate, in one sweep of the four columns
            OP_CX => self.pair::<false>(a, b),
            OP_CZ => self.pair::<true>(a, b),
            OP_SWAP => {
                self.flush(a);
                self.flush(b);
                let rw = self.rw;
                self.span.swap(a, b);
                // a SWAP turns no sign
                let (xa, xb) = planes_mut(&mut self.x, a, b, rw);
                xa.swap_with_slice(xb);
                let (za, zb) = planes_mut(&mut self.z, a, b, rw);
                za.swap_with_slice(zb);
            }
            _ => {} // no other gate acts, as in ColTableau::kernel
        }
    }

    fn pair<const CZ: bool>(&mut self, a: usize, b: usize) {
        let id = ONE_ID.code();
        let (ma, mb) = (self.masks[std::mem::replace(&mut self.wait[a], id) as usize], self.masks[std::mem::replace(&mut self.wait[b], id) as usize]);
        let rw = self.rw;
        // each column takes the other's bits: both reach the rows either reached
        let [lo, hi] = [self.span[a][0].min(self.span[b][0]), self.span[a][1].max(self.span[b][1])];
        (self.span[a], self.span[b]) = ([lo, hi], [lo, hi]);
        let (xa, xb) = planes_mut(&mut self.x, a, b, rw);
        let (za, zb) = planes_mut(&mut self.z, a, b, rw);
        let (xa, za, xb, zb) = (&mut xa[lo..hi], &mut za[lo..hi], &mut xb[lo..hi], &mut zb[lo..hi]);
        for ((((s, xa), za), xb), zb) in self.s[lo..hi].iter_mut().zip(xa).zip(za).zip(xb).zip(zb) {
            let (x1, z1) = turn(&ma, *xa, *za, s);
            let (x2, z2) = turn(&mb, *xb, *zb, s);
            if CZ {
                *s ^= x1 & x2 & (z1 ^ z2);
                (*xa, *za, *xb, *zb) = (x1, z1 ^ x2, x2, z2 ^ x1);
            } else {
                *s ^= x1 & z2 & !(x2 ^ z1);
                (*xa, *za, *xb, *zb) = (x1, z1 ^ z2, x2 ^ x1, z2);
            }
        }
    }

    fn flush(&mut self, q: usize) {
        let c = std::mem::replace(&mut self.wait[q], ONE_ID.code());
        if c == ONE_ID.code() {
            return;
        }
        let m = self.masks[c as usize];
        let [lo, hi] = self.span[q];
        let at = q * self.rw + lo..q * self.rw + hi;
        for ((s, x), z) in self.s[lo..hi].iter_mut().zip(&mut self.x[at.clone()]).zip(&mut self.z[at]) {
            (*x, *z) = turn(&m, *x, *z, s);
        }
    }

    fn flush_all(&mut self) {
        (0..self.wait.len()).for_each(|q| self.flush(q));
    }
}

/// As `rowsum_words`, with the phase counted mod 4 in two words per bit position, as Stim does.
fn mul_row(xs: &mut [u64], zs: &mut [u64], signs: &mut [u8], w: usize, h: usize, i: usize) {
    let ((xh, xi), (zh, zi)) = (planes_mut(xs, h, i, w), planes_mut(zs, h, i, w));
    let (mut c1, mut c2) = (0u64, 0u64);
    for (((x2, z2), &mut x1), &mut z1) in xh.iter_mut().zip(zh).zip(xi).zip(zi) {
        let (nx, nz, x1z2) = (x1 ^ *x2, z1 ^ *z2, x1 & *z2);
        let anti = (*x2 & z1) ^ x1z2;
        c2 ^= (c1 ^ nx ^ nz ^ x1z2) & anti;
        c1 ^= anti;
        (*x2, *z2) = (nx, nz);
    }
    let sum = 2 * (signs[h] as u32 + signs[i] as u32) + c1.count_ones() + 2 * c2.count_ones();
    signs[h] = (sum % 4 != 0) as u8;
}

/// Outcomes when a pure-Z stabiliser has weight >= 3: an affine space over GF(2), eliminated on the Z rows
/// with unmeasured qubits first, then measured ones last-measured first. A pivot's record is its row's
/// sign; a free record kicks itself and the later pivots whose rows hold it.
fn affine(n: usize, meas: &[(usize, usize)], zrows: &[usize], wz: &[u64], ws: &[u8], w: usize) -> Reference {
    let measured: Vec<bool> = (0..n).map(|q| meas.iter().any(|m| m.1 == q)).collect();
    let order = (0..n).filter(|&q| !measured[q]).chain(meas.iter().rev().map(|m| m.1));
    let bit = |v: &[u64], q: usize| (v[q >> 6] >> (q & 63)) & 1 == 1;
    let mut rows: Vec<(Vec<u64>, bool)> = zrows.iter().map(|&r| (wz[r * w..(r + 1) * w].to_vec(), ws[r] != 0)).collect();
    let (mut pivot, mut done) = (vec![usize::MAX; n], 0);
    for q in order {
        let Some(k) = (done..rows.len()).find(|&k| bit(&rows[k].0, q)) else { continue };
        rows.swap(done, k);
        let (pv, ps) = rows[done].clone();
        for (j, (v, s)) in rows.iter_mut().enumerate() {
            if j != done && bit(v, q) {
                v.iter_mut().zip(&pv).for_each(|(a, b)| *a ^= b);
                *s ^= ps;
            }
        }
        (pivot[q], done) = (done, done + 1);
    }
    let held: Vec<(usize, usize)> = meas.iter().filter(|m| pivot[m.1] != usize::MAX).map(|m| (m.1, pivot[m.1])).collect();
    let (mut bits, mut kicks) = (Vec::with_capacity(meas.len()), Vec::new());
    for &(pos, q) in meas {
        if pivot[q] != usize::MAX {
            bits.push(rows[pivot[q]].1);
            continue;
        }
        bits.push(false);
        let x = std::iter::once(q as u32).chain(held.iter().filter(|&&(_, r)| bit(&rows[r].0, q)).map(|&(p, _)| p as u32));
        kicks.push((pos as u32, x.collect(), Vec::new()));
    }
    (bits, kicks)
}

/// Gates and noise, then plain M on distinct qubits: a union-find instead of O(n^3) collapses; None otherwise.
/// Returns the bits, the kicks, and the measured qubits in record order.
pub(crate) fn terminal_of(n: usize, instrs: impl Iterator<Item = (u32, Instr)> + Clone) -> Option<(Vec<bool>, Vec<Kick>, Vec<usize>)> {
    // (instruction position, qubit)
    let mut meas: Vec<(usize, usize)> = Vec::new();
    let mut used = vec![false; n];
    for (pos, (kind, x, y, _)) in instrs.clone() {
        let pos = pos as usize;
        match kind {
            1 if x == 0 && !used[y as usize] => {
                used[y as usize] = true;
                meas.push((pos, y as usize));
            }
            0 | 2 if meas.is_empty() => {}
            _ => return None,
        }
    }
    if meas.is_empty() {
        return None;
    }

    // stabiliser rows only, as the destabilisers are never read here
    let mut st = Stab::new(n);
    for (_, (kind, x, y, z)) in instrs {
        if kind == 0 {
            st.gate(x as u8, y as usize, z as usize);
        }
    }
    st.flush_all();
    let w = st.rw;
    let mut wx = vec![0u64; n * w];
    let mut wz = vec![0u64; n * w];
    transpose_bits(&st.x, n, w, &mut wx, n, w);
    transpose_bits(&st.z, n, w, &mut wz, n, w);
    let mut ws: Vec<u8> = (0..n).map(|r| ((st.s[r >> 6] >> (r & 63)) & 1) as u8).collect();

    // eliminate X parts: rows left pure Z are the couplings; rows with an X pivot constrain nothing
    let mut xpiv = vec![usize::MAX; n];
    let mut zrows: Vec<usize> = Vec::new();
    for r in 0..n {
        loop {
            let Some(q) = lowest_bit(&wx, r, w) else {
                zrows.push(r);
                break;
            };
            if xpiv[q] == usize::MAX {
                xpiv[q] = r;
                break;
            }
            mul_row(&mut wx, &mut wz, &mut ws, w, r, xpiv[q]);
        }
    }

    let mut parent: Vec<usize> = (0..n).collect();
    let mut par = vec![false; n];
    let mut rank = vec![0u32; n];
    let mut pinned = vec![false; n];
    let mut pinval = vec![false; n];
    for &r in &zrows {
        let (cnt, a, b) = zrow_support2(&wz, r, w);
        match cnt {
            0 => {}
            1 => uf_pin(&mut parent, &mut par, &mut pinned, &mut pinval, a, ws[r] != 0),
            2 => uf_union(
                &mut parent, &mut par, &mut rank, &mut pinned, &mut pinval, a, b, ws[r] != 0,
            ),
            // weight >= 3: not a graph state, the outcomes are a general affine space
            _ => {
                let (bits, kicks) = affine(n, &meas, &zrows, &wz, &ws, w);
                return Some((bits, kicks, meas.iter().map(|m| m.1).collect()));
            }
        }
    }

    // a pinned component is fixed; a free one shares one coin, kicked by its first measured qubit
    let roots: Vec<(usize, bool)> = meas
        .iter()
        .map(|&(_, q)| uf_find(&mut parent, &mut par, q))
        .collect();
    let mut group: Vec<Vec<u32>> = vec![Vec::new(); n];
    for (&(_, q), &(root, _)) in meas.iter().zip(&roots) {
        if !pinned[root] {
            group[root].push(q as u32);
        }
    }
    let mut ref_bits = Vec::with_capacity(meas.len());
    let mut kicks: Vec<Kick> = Vec::new();
    for (&(pos, _), &(root, p)) in meas.iter().zip(&roots) {
        if pinned[root] {
            ref_bits.push(pinval[root] ^ p);
            continue;
        }
        ref_bits.push(p);
        if !group[root].is_empty() {
            kicks.push((pos as u32, std::mem::take(&mut group[root]), Vec::new()));
        }
    }

    Some((ref_bits, kicks, meas.iter().map(|m| m.1).collect()))
}

#[cfg(test)]
mod tests {
    use super::*;
    use qliff_core::rng::Rng;
    use qliff_core::tableau::ColTableau;

    #[test]
    fn affine_is_the_state_outcomes() {
        let n = 6;
        let mut rng = Rng::new(3);
        for case in 0..60 {
            let mut instrs: Vec<Instr> = Vec::new();
            if case == 0 {
                // H 0 1, CX 0 2, CX 1 2: Z0 Z1 Z2 is its one pure-Z stabiliser, of weight 3
                instrs.extend([(0, OP_H as u32, 0, 0), (0, OP_H as u32, 1, 0), (0, OP_CX as u32, 0, 2), (0, OP_CX as u32, 1, 2)]);
            }
            for _ in 0..if case == 0 { 0 } else { 40 } {
                let (op, a) = ((rng.next_u64() % 8) as u32, (rng.next_u64() % n as u64) as u32);
                let b = (a + 1 + (rng.next_u64() % (n as u64 - 1)) as u32) % n as u32;
                instrs.push((0, if op < 6 { op } else { op - 6 + OP_CX as u32 }, a, b));
            }
            instrs.extend((0..n as u32).rev().map(|q| (1, 0, q, 0)));
            let (bits, kicks, _) = terminal_of(n, instrs.iter().enumerate().map(|(i, &x)| (i as u32, x))).expect("measured at the end");
            let gates = instrs.iter().filter(|i| i.0 == 0).count();
            let rec = |q: u32| (0..n).find(|&k| instrs[gates + k].2 == q).unwrap();
            let mut space = std::collections::BTreeSet::new();
            for c in 0..1u32 << kicks.len() {
                let mut m = bits.clone();
                for (k, (_, x, _)) in kicks.iter().enumerate().filter(|(k, _)| c >> k & 1 == 1) {
                    x.iter().for_each(|&q| m[rec(q)] ^= true);
                }
                space.insert(m);
            }
            let mut met = std::collections::BTreeSet::new();
            for seed in 0..1500 {
                let mut t = ColTableau::new(n, Some(seed));
                instrs[..gates].iter().for_each(|&(_, g, a, b)| t.gate(g as u8, a as usize, b as usize));
                met.insert(instrs[gates..].iter().map(|i| t.measure(i.2 as usize, None)).collect::<Vec<bool>>());
            }
            assert_eq!(space, met, "case {case}");
        }
    }

    #[test]
    fn mul_row_is_rowsum_words() {
        let (n, w) = (6, 3);
        let mut rng = Rng::new(9);
        let mut v = || (0..n * w).map(|_| rng.next_u64()).collect::<Vec<u64>>();
        let (xs, zs) = (v(), v());
        let signs: Vec<u8> = (0..n as u8).map(|k| k & 1).collect();
        for (h, i) in [(0, 1), (3, 2), (5, 0), (2, 4)] {
            let (mut a, mut b) = ((xs.clone(), zs.clone(), signs.clone()), (xs.clone(), zs.clone(), signs.clone()));
            qliff_core::tableau::rowsum_words(&mut a.0, &mut a.1, &mut a.2, w, h, i);
            mul_row(&mut b.0, &mut b.1, &mut b.2, w, h, i);
            assert!(a == b, "rows {h} {i}");
        }
    }

    #[test]
    fn stab_is_the_column_tableau_stabilisers() {
        // n = 70 crosses a word boundary
        let n = 70;
        let mut rng = Rng::new(5);
        let (mut st, mut col) = (Stab::new(n), ColTableau::new(n, Some(0)));
        for _ in 0..4000 {
            let op = (rng.next_u64() % 9) as u8;
            let a = (rng.next_u64() % n as u64) as usize;
            let b = (a + 1 + (rng.next_u64() % (n as u64 - 1)) as usize) % n;
            st.gate(op, a, b);
            col.gate(op, a, b);
        }
        st.flush_all();
        col.to_col();
        let bit = |v: &[u64], w: usize, q: usize, r: usize| (v[q * w + (r >> 6)] >> (r & 63)) & 1;
        for q in 0..n {
            for r in 0..n {
                assert_eq!(bit(&st.x, st.rw, q, r), bit(&col.xc, col.rw, q, n + r), "x {q} {r}");
                assert_eq!(bit(&st.z, st.rw, q, r), bit(&col.zc, col.rw, q, n + r), "z {q} {r}");
            }
        }
        for r in 0..n {
            assert_eq!(bit(&st.s, 0, 0, r), bit(&col.signc, 0, 0, n + r), "sign {r}");
        }
    }


}
