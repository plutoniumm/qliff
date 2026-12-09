//! GF(2) elimination, 64 columns a word: echelon form, nullspace, span tests, weight reduction, row-product parities.
//! `clifford`: Clifford tableaux, their re-synthesis and a one-for-one fault check.
use qliff_core::{BitMat, BitRows};

pub mod clifford;
#[cfg(feature = "py")]
pub mod py;

/// One row: bit j is bit j & 63 of word j >> 6.
pub type Row = Vec<u64>;

pub fn rows(t: BitRows) -> Vec<Row> {
    let w = t.bits.div_ceil(64);
    (0..t.rows)
        .map(|r| {
            let mut row = vec![0u64; w];
            for (x, chunk) in row.iter_mut().zip(t.row(r).chunks(8)) {
                let mut b = [0u8; 8];
                b[..chunk.len()].copy_from_slice(chunk);
                *x = u64::from_le_bytes(b);
            }
            row
        })
        .collect()
}

pub fn pack(rows: &[Row], bits: usize) -> BitMat {
    let mut out = BitMat::zeros(rows.len(), bits);
    let w = out.width();
    for (r, row) in rows.iter().enumerate() {
        let bytes: Vec<u8> = row.iter().flat_map(|x| x.to_le_bytes()).collect();
        out.row_mut(r).copy_from_slice(&bytes[..w]);
    }
    out
}

#[inline]
fn bit(r: &[u64], j: usize) -> bool {
    r[j >> 6] >> (j & 63) & 1 == 1
}

#[inline]
fn lead(r: &[u64]) -> Option<usize> {
    r.iter().rposition(|&x| x != 0).map(|i| i * 64 + 63 - r[i].leading_zeros() as usize)
}

#[inline]
fn xor(a: &mut [u64], b: &[u64]) {
    a.iter_mut().zip(b).for_each(|(x, y)| *x ^= y);
}

#[inline]
fn weight(r: &[u64]) -> u32 {
    r.iter().map(|x| x.count_ones()).sum()
}

/// Reduced row echelon form, highest pivot first; a pivot is its row's top bit, clear in every other row (so unique).
pub fn rref(mut rows: Vec<Row>, bits: usize) -> Vec<Row> {
    let mut rank = 0;
    for c in (0..bits).rev() {
        let Some(p) = (rank..rows.len()).find(|&r| bit(&rows[r], c)) else { continue };
        rows.swap(rank, p);
        let piv = rows[rank].clone();
        for (i, r) in rows.iter_mut().enumerate() {
            if i != rank && bit(r, c) {
                xor(r, &piv);
            }
        }
        rank += 1;
    }
    rows.truncate(rank);
    rows
}

/// A basis of {v : parity(v & r) = 0 for every row r}, one vector per free column, ascending.
pub fn nullspace(rows: Vec<Row>, bits: usize) -> Vec<Row> {
    let red = rref(rows, bits);
    let leads: Vec<usize> = red.iter().map(|r| lead(r).unwrap()).collect();
    let mut pivot = vec![false; bits];
    leads.iter().for_each(|&l| pivot[l] = true);
    (0..bits)
        .filter(|&f| !pivot[f])
        .map(|f| {
            let mut v = vec![0u64; bits.div_ceil(64)];
            v[f >> 6] |= 1 << (f & 63);
            for (r, &l) in red.iter().zip(&leads) {
                if bit(r, f) {
                    v[l >> 6] |= 1 << (l & 63);
                }
            }
            v
        })
        .collect()
}

/// Per row: outside the span of the rows before it (a zero row never is); the count of `true` is the rank.
pub fn new(rows: Vec<Row>, bits: usize) -> Vec<bool> {
    let mut piv: Vec<Option<Row>> = vec![None; bits];
    rows.into_iter()
        .map(|mut v| loop {
            let Some(l) = lead(&v) else { return false };
            match &piv[l] {
                Some(p) => xor(&mut v, p),
                None => {
                    piv[l] = Some(v);
                    return true;
                }
            }
        })
        .collect()
}

/// Each row times generators, greedily: passes multiply in every generator that lowers the weight until none does.
pub fn reduce_weight(vs: Vec<Row>, gens: &[Row]) -> Vec<Row> {
    vs.into_iter()
        .map(|mut v| {
            let mut w = weight(&v);
            loop {
                let mut improved = false;
                for g in gens {
                    let u: u32 = v.iter().zip(g).map(|(a, b)| (a ^ b).count_ones()).sum();
                    if u < w {
                        xor(&mut v, g);
                        w = u;
                        improved = true;
                    }
                }
                if !improved {
                    return v;
                }
            }
        })
        .collect()
}

/// Bit j of row i: the parity of a[i] AND b[j].
pub fn products(a: &[Row], b: &[Row]) -> BitMat {
    let mut out = BitMat::zeros(a.len(), b.len());
    for (i, x) in a.iter().enumerate() {
        for (j, y) in b.iter().enumerate() {
            if x.iter().zip(y).map(|(s, t)| (s & t).count_ones()).sum::<u32>() & 1 == 1 {
                out.set(i, j, true);
            }
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    fn r(v: u128, bits: usize) -> Row {
        (0..bits.div_ceil(64)).map(|i| (v >> (64 * i)) as u64).collect()
    }

    fn v(row: &Row) -> u128 {
        row.iter().enumerate().map(|(i, &x)| (x as u128) << (64 * i)).sum()
    }

    fn naive_rank(rows: &[u128]) -> usize {
        let mut piv = std::collections::HashMap::new();
        for &row in rows {
            let mut cur = row;
            while cur != 0 {
                let l = 127 - cur.leading_zeros();
                match piv.get(&l) {
                    Some(&p) => cur ^= p,
                    None => {
                        piv.insert(l, cur);
                        break;
                    }
                }
            }
        }
        piv.len()
    }

    fn random(seed: &mut u64, n: usize, bits: usize, density: u64) -> Vec<u128> {
        (0..n)
            .map(|_| {
                (0..bits).fold(0u128, |acc, j| {
                    *seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
                    acc | (((*seed >> 33) % density == 0) as u128) << j
                })
            })
            .collect()
    }

    #[test]
    fn rref_nullspace_and_spans_agree_with_the_definitions() {
        let mut seed = 7;
        for (n, bits, density) in [(5, 9, 2), (30, 70, 3), (70, 30, 4), (40, 127, 9), (0, 10, 2), (6, 1, 2)] {
            let m = random(&mut seed, n, bits, density);
            let rows: Vec<Row> = m.iter().map(|&x| r(x, bits)).collect();
            let red = rref(rows.clone(), bits);
            assert_eq!(red.len(), naive_rank(&m));
            let leads: Vec<usize> = red.iter().map(|x| lead(x).unwrap()).collect();
            assert!(leads.windows(2).all(|w| w[0] > w[1]));
            for (i, x) in red.iter().enumerate() {
                for (j, &l) in leads.iter().enumerate() {
                    assert_eq!(bit(x, l), i == j);
                }
            }
            let both: Vec<u128> = m.iter().copied().chain(red.iter().map(v)).collect();
            assert_eq!(naive_rank(&both), red.len());
            let null = nullspace(rows.clone(), bits);
            assert_eq!(null.len() + red.len(), bits);
            assert_eq!(naive_rank(&null.iter().map(v).collect::<Vec<_>>()), null.len());
            assert!(products(&rows, &null).data.iter().all(|&b| b == 0));
            let got = new(rows.clone(), bits);
            for (i, g) in got.iter().enumerate() {
                assert_eq!(*g, naive_rank(&m[..=i]) > naive_rank(&m[..i]));
            }
            assert_eq!(got.iter().filter(|&&g| g).count(), red.len());
        }
    }

    #[test]
    fn reduce_weight_is_the_greedy_pass() {
        let bits = 4;
        let out = reduce_weight(vec![r(0b1111, bits)], &[r(0b0011, bits), r(0b1100, bits)]);
        assert_eq!(v(&out[0]), 0);
        let out = reduce_weight(vec![r(0b0001, bits)], &[r(0b0110, bits)]);
        assert_eq!(v(&out[0]), 0b0001);
        let rows = vec![r(0b1011, bits), r(0b0100, bits)];
        let t = pack(&rows, bits);
        assert_eq!(super::rows(t.as_rows()), rows);
    }
}
