//! The compiler's loops over every site (`qliff._lower`), which numpy can only run as sorts.
use crate::error::{invalid, Result};
use crate::program::{K_GATE, K_MEAS, NONE};
use std::collections::HashMap;
use std::hash::{BuildHasherDefault, Hash, Hasher};

/// Distinct rows in little-endian byte order, as `np.unique`: `first[k]` is the k-th's first row, `inv[i]` row i's.
pub fn unique_rows(rows: &[u64], cols: usize) -> (Vec<i64>, Vec<i64>) {
    let n = rows.len().checked_div(cols).unwrap_or(0);
    let row = |i: usize| &rows[i * cols..(i + 1) * cols];
    let mut seen: HashMap<Row, i64, BuildHasherDefault<Pass>> = HashMap::default();
    let (mut first, mut inv) = (Vec::new(), Vec::with_capacity(n));
    let (mut prev, mut k): (&[u64], i64) = (&[], -1);
    for (i, r) in rows.chunks_exact(cols.max(1)).take(n).enumerate() {
        // A block of sites at one rate is a run of equal rows: no hash for those.
        if k < 0 || !same(r, prev) {
            let next = first.len() as i64;
            k = *seen.entry(Row(r)).or_insert(next);
            if k == next {
                first.push(i as i64);
            }
            prev = r;
        }
        inv.push(k);
    }
    // little-endian bytes compare as the words read big-endian
    let bytes = |k: usize| row(first[k] as usize).iter().map(|x| u64::from_be_bytes(x.to_le_bytes()));
    let mut order: Vec<usize> = (0..first.len()).collect();
    order.sort_unstable_by(|&a, &b| bytes(a).cmp(bytes(b)));
    let mut rank = vec![0i64; first.len()];
    for (r, &k) in order.iter().enumerate() {
        rank[k] = r as i64;
    }
    (order.iter().map(|&k| first[k]).collect(), inv.iter().map(|&k| rank[k as usize]).collect())
}

/// Word by word: a slice `==` calls memcmp, slow for a few words.
fn same(a: &[u64], b: &[u64]) -> bool {
    a.len() == b.len() && a.iter().zip(b).all(|(x, y)| x == y)
}

/// A row of `unique_rows`, hashed as one word: rustc's FxHash fold (SipHash would dominate the time).
struct Row<'a>(&'a [u64]);

impl PartialEq for Row<'_> {
    fn eq(&self, other: &Self) -> bool {
        same(self.0, other.0)
    }
}

impl Eq for Row<'_> {}

impl Hash for Row<'_> {
    fn hash<H: Hasher>(&self, h: &mut H) {
        let x = self.0.iter().fold(0u64, |a, &w| (a.rotate_left(5) ^ w).wrapping_mul(0x517c_c1b7_2722_0a95));
        h.write_u64(x ^ (x >> 29));
    }
}

#[derive(Default)]
struct Pass(u64);

impl Hasher for Pass {
    fn finish(&self) -> u64 {
        self.0
    }

    fn write(&mut self, bytes: &[u8]) {
        self.0 = bytes.iter().fold(self.0, |a, &b| (a.rotate_left(5) ^ b as u64).wrapping_mul(0x517c_c1b7_2722_0a95));
    }

    fn write_u64(&mut self, x: u64) {
        self.0 = x;
    }
}

/// `np.lexsort((minor, major))` by two stable counting sorts: the keys span a few hundred thousand values at most.
pub fn pair_order(major: &[i64], minor: &[i64]) -> Vec<i64> {
    if major.len() >= u32::MAX as usize {
        // Past 2^32 ops the counting sorts' u32 slots overflow: a comparison sort.
        let mut order: Vec<i64> = (0..major.len() as i64).collect();
        order.sort_by_key(|&i| (major[i as usize], minor[i as usize]));
        return order;
    }
    let by_minor = counting(minor, None);
    counting(major, Some(&by_minor)).into_iter().map(i64::from).collect()
}

/// `order` (default 0, 1, ..) stably sorted by `key[order[j]]`.
fn counting(key: &[i64], order: Option<&[u32]>) -> Vec<u32> {
    let (lo, hi) = key.iter().fold((i64::MAX, i64::MIN), |(l, h), &k| (l.min(k), h.max(k)));
    if key.is_empty() || hi.abs_diff(lo) > (4 * key.len() + (1 << 20)) as u64 {
        // A key too wide for a table of counts: a comparison sort (n log n).
        let mut order = order.map_or_else(|| (0..key.len() as u32).collect(), <[u32]>::to_vec);
        order.sort_by_key(|&i| key[i as usize]);
        return order;
    }
    let rel: Vec<u32> = key.iter().map(|&k| (k - lo) as u32).collect();
    let mut at = vec![0u32; (hi - lo) as usize + 1];
    for &r in &rel {
        at[r as usize] += 1;
    }
    let mut sum = 0;
    for c in &mut at {
        (*c, sum) = (sum, sum + *c);
    }
    let mut out = vec![0u32; key.len()];
    let mut put = |i: u32| {
        let slot = &mut at[rel[i as usize] as usize];
        out[*slot as usize] = i;
        *slot += 1;
    };
    match order {
        Some(order) => order.iter().for_each(|&i| put(i)),
        None => (0..key.len() as u32).for_each(put),
    }
    out
}

/// Lays out a circuit's instructions as ops (`qliff._lower._build`). `instrs[j]` = [first `prims` row, w ops a target,
/// step targets an op, first target in `flat`, op count, 1 + the record read or 0, circuit row]; op i is
/// `prims[row + i % w]` ([measures, code, records]) on `flat[first + step * (i / w)..][..step]`. `events`: `[0, k, r]`
/// the next instruction's k ops after record r (-1: none), `[1, 0, 0]` a tick, `[2, 0, 0]` a tick with a wait. Writes
/// `cols` (field blocks: u32 a, b, cond, row, layer; u8 kind, code) and `rows` ([kind | code << 8, a, b, cond]);
/// returns each tick's first layer and the last.
pub fn ops_into(n_qubits: usize, prims: &[[i64; 3]], flat: &[u32], instrs: &[[i64; 7]], events: &[[i64; 3]], cols: &mut [u8], rows: &mut [u8]) -> Result<(Vec<i64>, i64)> {
    let n = op_count(instrs);
    if cols.len() != 22 * n || rows.len() != 16 * n {
        return invalid("the op tables", &format!("hold 22 and 16 bytes an op ({n} ops)"), (cols.len(), rows.len()));
    }
    let (wide, narrow) = cols.split_at_mut(20 * n);
    let mut wide: Vec<&mut [u8]> = wide.chunks_exact_mut((4 * n).max(1)).collect();
    let (kinds, codes) = narrow.split_at_mut(n);
    let qubit = |t: usize| match flat.get(t) {
        Some(&q) if (q as usize) < n_qubits => Ok(q),
        q => invalid("a qubit", &format!("be below {n_qubits}"), q),
    };
    let (mut last, mut floors, mut read) = (vec![-1i64; n_qubits], Vec::new(), Vec::new());
    let (mut floor, mut top, mut at, mut next) = (0i64, -1i64, 0usize, instrs.iter());
    for e in events {
        if e[0] != 0 {
            floor = top + 1;
            floors.push(floor);
            if e[0] == 2 {
                (top, floor) = (floor, floor + 1);
            }
            continue;
        }
        let Some(&[row, w, step, first, count, cond, line]) = next.next().filter(|j| j[4] == e[1]) else {
            return invalid("the ops of the lay-out", "be one event per instruction, with its op count", e);
        };
        if w < 1 || !(1..=2).contains(&step) || first < 0 || row < 0 || row + w > prims.len() as i64 {
            return invalid("an instruction's ops", "name rows of the primitives and targets", [row, w, step, first]);
        }
        // Feed-forward waits for the measurement it reads.
        let after = match e[2] {
            -1 => floor,
            r => match read.get(r as usize) {
                Some(&l) => floor.max(l + 1),
                None => return invalid("a conditioned gate", &format!("read one of the {} earlier records", read.len()), r),
            },
        };
        for i in 0..count {
            let [meas, code, rec] = prims[(row + i % w) as usize];
            let t = (first + step * (i / w)) as usize;
            let (a, b) = (qubit(t)?, if step == 2 { qubit(t + 1)? } else { NONE });
            let mut here = (last[a as usize] + 1).max(after);
            if b != NONE {
                here = here.max(last[b as usize] + 1);
                last[b as usize] = here;
            }
            last[a as usize] = here;
            top = top.max(here);
            if rec != 0 {
                read.push(here);
            }
            let kind = if meas != 0 { K_MEAS } else { K_GATE };
            for (col, v) in wide.iter_mut().zip([a, b, cond as u32, line as u32, here as u32]) {
                col[4 * at..4 * at + 4].copy_from_slice(&v.to_le_bytes());
            }
            (kinds[at], codes[at]) = (kind as u8, code as u8);
            let r = if meas != 0 { [kind | (code as u32) << 8, a, 0, 0] } else { [kind | (code as u32) << 8, a, b, cond as u32] };
            for (k, v) in r.into_iter().enumerate() {
                rows[16 * at + 4 * k..16 * at + 4 * k + 4].copy_from_slice(&v.to_le_bytes());
            }
            at += 1;
        }
    }
    if at != n {
        return invalid("the ops of the lay-out", "be all in events", at);
    }
    Ok((floors, top))
}

pub fn op_count(instrs: &[[i64; 7]]) -> usize {
    instrs.iter().map(|j| j[4].max(0) as usize).sum()
}

/// Where a one-qubit Pauli due after op `r[j]` on qubit `q[j]` may sit and act the same (`Crosstalk`): lo = the last op
/// at or before `r[j]` that `letter[j]` does not pass (-1: none), hi = the first after (`a.len()`: none);
/// `stop[i][4 * slot + l]` is 1 where letter l does not pass op i on that slot (slot 0 `a[i]`, slot 1 `b[i]`).
pub fn windows(a: &[u32], b: &[u32], stop: &[[u8; 8]], q: &[i64], r: &[i64], letter: &[i64]) -> Result<(Vec<i64>, Vec<i64>)> {
    let n = a.len();
    if b.len() != n || stop.len() != n || r.len() != q.len() || letter.len() != q.len() {
        return invalid("the ops and queries of a window", "be one a, b and stop row per op, one r and letter per q", (n, q.len()));
    }
    let nq = a.iter().chain(b).filter(|&&x| x != NONE).max().map_or(0, |&x| x as usize + 1);
    let slot = |j: usize| -> Result<usize> {
        let (x, i) = (q[j], r[j]);
        match usize::try_from(i).ok().filter(|&i| i < n) {
            Some(i) if letter[j] >= 0 && letter[j] < 4 && a[i] as i64 == x => Ok(2 * i),
            Some(i) if letter[j] >= 0 && letter[j] < 4 && b[i] != NONE && b[i] as i64 == x => Ok(2 * i + 1),
            _ => invalid("a window's query", "name a qubit of its op and a letter 0..3", (x, i, letter[j])),
        }
    };
    // Per incidence (op, slot) and letter: the last stop at or before it, the first after it.
    let (mut lo, mut hi) = (vec![[-1i64; 4]; 2 * n], vec![[n as i64; 4]; 2 * n]);
    let mut last = vec![[-1i64; 4]; nq];
    for i in 0..n {
        for (s, x) in [(0, a[i]), (1, b[i])] {
            if x != NONE {
                for l in 0..4 {
                    if stop[i][4 * s + l] != 0 {
                        last[x as usize][l] = i as i64;
                    }
                }
                lo[2 * i + s] = last[x as usize];
            }
        }
    }
    let mut next = vec![[n as i64; 4]; nq];
    for i in (0..n).rev() {
        for (s, x) in [(1, b[i]), (0, a[i])] {
            if x != NONE {
                hi[2 * i + s] = next[x as usize];
                for l in 0..4 {
                    if stop[i][4 * s + l] != 0 {
                        next[x as usize][l] = i as i64;
                    }
                }
            }
        }
    }
    let (mut out_lo, mut out_hi) = (Vec::with_capacity(q.len()), Vec::with_capacity(q.len()));
    for (j, &l) in letter.iter().enumerate() {
        let k = slot(j)?;
        out_lo.push(lo[k][l as usize]);
        out_hi.push(hi[k][l as usize]);
    }
    Ok((out_lo, out_hi))
}

/// Couplers on the shortest path between every two qubits (`inf`: none), row-major (n, n).
pub fn hops(n: usize, edges: &[[u32; 2]]) -> Vec<f64> {
    let mut near = vec![Vec::new(); n];
    for &[a, b] in edges {
        near[a as usize].push(b as usize);
        near[b as usize].push(a as usize);
    }
    let mut dist = vec![f64::INFINITY; n * n];
    let mut queue = Vec::with_capacity(n);
    for s in 0..n {
        let row = &mut dist[s * n..(s + 1) * n];
        row[s] = 0.0;
        queue.clear();
        queue.push(s);
        let mut head = 0;
        while head < queue.len() {
            let q = queue[head];
            head += 1;
            for &x in &near[q] {
                if row[x] == f64::INFINITY {
                    row[x] = row[q] + 1.0;
                    queue.push(x);
                }
            }
        }
    }
    dist
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rows_in_byte_order_and_keys_stably() {
        // The seventh little-endian byte decides (2.0 = 0x40.., 0.5 = 0x3fe.., 1.0 = 0x3ff..): 2.0 < 0.5 < 1.0.
        let r = |x: f64| x.to_bits();
        let rows = [r(1.0), r(2.0), r(2.0), r(1.0), r(0.5), r(2.0), r(1.0), r(2.0)];
        let (first, inv) = unique_rows(&rows, 2);
        assert_eq!((first, inv), (vec![1, 2, 0], vec![2, 0, 1, 2]));
        let (first, inv) = unique_rows(&rows, 1);
        let bytes = |i: i64| rows[i as usize].to_le_bytes();
        assert!(first.windows(2).all(|w| bytes(w[0]) < bytes(w[1])));
        assert!(inv.iter().enumerate().all(|(i, &k)| rows[i] == rows[first[k as usize] as usize]));
        assert_eq!(unique_rows(&[], 3), (vec![], vec![]));
        assert_eq!(pair_order(&[3, 1, 3, 0, 1], &[0, 5, -2, 0, 5]), vec![3, 1, 4, 2, 0]);
        assert_eq!(pair_order(&[i64::MAX, 1, i64::MIN, 1], &[0, 1, 0, 0]), vec![2, 3, 1, 0]);
    }

    fn laid(n: usize, prims: &[[i64; 3]], flat: &[u32], instrs: &[[i64; 7]], events: &[[i64; 3]]) -> Result<(Vec<Vec<u32>>, Vec<u8>, Vec<u8>, Vec<[u32; 4]>, Vec<i64>, i64)> {
        let k = op_count(instrs);
        let (mut cols, mut rows) = (vec![0u8; 22 * k], vec![0u8; 16 * k]);
        let (floors, top) = ops_into(n, prims, flat, instrs, events, &mut cols, &mut rows)?;
        let u32s = |b: &[u8]| b.chunks_exact(4).map(|c| u32::from_le_bytes(c.try_into().unwrap())).collect::<Vec<u32>>();
        let wide = cols[..20 * k].chunks_exact(4 * k.max(1)).map(u32s).collect();
        let r = u32s(&rows).chunks_exact(4).map(|c| [c[0], c[1], c[2], c[3]]).collect();
        Ok((wide, cols[20 * k..21 * k].to_vec(), cols[21 * k..].to_vec(), r, floors, top))
    }

    #[test]
    fn layers_as_soon_as_free() {
        let prims = [[0, 0, 0], [0, 6, 0], [1, 0, 1], [0, 3, 0]];
        let instrs = [[0, 1, 1, 0, 1, 0, 0], [1, 1, 2, 1, 1, 0, 1], [2, 1, 1, 3, 1, 0, 2], [3, 1, 1, 4, 1, 1, 4], [0, 1, 1, 5, 1, 0, 5]];
        let flat = [0, 0, 1, 1, 2, 0];
        let events = [[0, 1, -1], [0, 1, -1], [0, 1, -1], [2, 0, 0], [0, 1, 0], [0, 1, -1]];
        let (wide, ..,  floors, top) = laid(3, &prims, &flat, &instrs, &events).unwrap();
        assert_eq!((wide[4].clone(), floors, top), (vec![0, 1, 2, 4, 4], vec![3], 4));
        let one = [[0, 1, 1, 0, 1, 0, 0], [0, 1, 1, 1, 1, 0, 1], [0, 1, 1, 2, 1, 0, 2]];
        let (wide, .., floors, _) = laid(2, &prims, &[0, 0, 1], &one, &[[0, 1, -1], [0, 1, -1], [1, 0, 0], [0, 1, -1]]).unwrap();
        assert_eq!((wide[4].clone(), floors), (vec![0, 1, 2], vec![2]));
        assert!(laid(2, &prims, &[2], &one[..1], &[[0, 1, -1]]).is_err());
        assert!(laid(2, &prims, &[0], &one[..1], &[[0, 1, 0]]).is_err());
    }

    #[test]
    fn ops_of_instructions() {
        let prims = [[0, 1, 0], [0, 7, 0], [1, 0, 1]];
        let flat = [0, 2, 0, 1, 2, 3, 3];
        let instrs = [[0, 1, 1, 0, 2, 0, 0], [1, 1, 2, 2, 2, 1, 1], [2, 1, 1, 6, 1, 0, 2]];
        let (wide, kind, code, rows, ..) = laid(4, &prims, &flat, &instrs, &[[0, 2, -1], [0, 2, -1], [0, 1, -1]]).unwrap();
        assert_eq!((wide[0].clone(), wide[1].clone()), (vec![0, 2, 0, 2, 3], vec![NONE, NONE, 1, 3, NONE]));
        assert_eq!((kind, code, wide[3].clone()), (vec![0, 0, 0, 0, 1], vec![1, 1, 7, 7, 0], vec![0, 0, 1, 1, 2]));
        assert_eq!((rows[2], rows[4]), ([7 << 8, 0, 1, 1], [1, 3, 0, 0]));
        assert!(laid(3, &prims, &flat, &instrs[2..], &[[0, 1, -1]]).is_err());
        assert_eq!(laid(2, &prims, &[], &[], &[[1, 0, 0]]).unwrap().4, vec![0]);
    }

    #[test]
    fn windows_stop_at_the_ops_a_letter_does_not_pass() {
        let (a, b) = ([0, 0, 0, 1], [NONE, 1, NONE, NONE]);
        let mut stop = [[0u8; 8]; 4];
        stop[0] = [1, 0, 1, 1, 0, 0, 0, 0];
        stop[1] = [1, 1, 0, 1, 0, 1, 1, 1];
        stop[2] = [1, 1, 0, 1, 1, 1, 0, 1];
        let (lo, hi) = windows(&a, &b, &stop, &[0, 1, 0, 1], &[1, 1, 1, 1], &[2, 2, 0, 0]).unwrap();
        assert_eq!((lo, hi), (vec![0, 1, 1, -1], vec![4, 4, 2, 4]));
        assert!(windows(&a, &b, &stop, &[1], &[0], &[0]).is_err(), "qubit 1 is not in op 0");
    }

    #[test]
    fn hops_on_a_path_and_an_island() {
        let inf = f64::INFINITY;
        let d = hops(4, &[[1, 0], [1, 2]]);
        assert_eq!(d, vec![0.0, 1.0, 2.0, inf, 1.0, 0.0, 1.0, inf, 2.0, 1.0, 0.0, inf, inf, inf, inf, 0.0]);
    }
}
