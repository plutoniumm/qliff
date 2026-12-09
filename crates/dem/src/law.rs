//! A fit's law by source: per (row, source) pair the causes whose probabilities add up to what flips that row. The
//! join is held as indices alone (4 bytes a term where scipy's CSR reads 12), and every sum is taken in numpy's or
//! scipy's one-thread order from 0.0, so the bits are theirs.
use qliff_core::error::invalid;
use qliff_core::Result;
use rayon::prelude::*;

/// Terms a task sums (or values it fills): enough work to be worth a trip to the pool.
const GRAIN: usize = 1 << 14;

#[derive(Debug, Default)]
pub struct Law {
    /// Pair e's causes: `idx[ptr[e]..ptr[e + 1]]`, in the order given.
    ptr: Vec<u64>,
    idx: Vec<u32>,
    /// The transpose: cause c's pairs, ascending, `tidx[tptr[c]..tptr[c + 1]]`.
    tptr: Vec<u64>,
    tidx: Vec<u32>,
    /// Each pair's row, ascending, and row r's pairs `rptr[r]..rptr[r + 1]` (rows past its end have none).
    row: Vec<u32>,
    rptr: Vec<u64>,
    causes: usize,
}

impl Law {
    pub fn new(causes: usize) -> Law {
        Law { ptr: vec![0], rptr: vec![0], causes, ..Law::default() }
    }

    /// The next pairs: `counts[i]` causes each, `idx` all of them end to end.
    pub fn add(&mut self, idx: &[i32], counts: &[i64]) -> Result<()> {
        if counts.iter().any(|&c| c < 0) || counts.iter().sum::<i64>() as usize != idx.len() {
            return invalid("a block of the law", "have counts that add up to its causes", (counts.len(), idx.len()));
        }
        if idx.iter().any(|&c| c < 0 || c as usize >= self.causes) {
            return invalid("a cause of the law", &format!("be under {}", self.causes), idx.len());
        }
        let mut at = *self.ptr.last().unwrap_or(&0);
        for &c in counts {
            at += c as u64;
            self.ptr.push(at);
        }
        self.idx.extend(idx.iter().map(|&c| c as u32));
        Ok(())
    }

    pub fn close(&mut self, rows: &[i64]) -> Result<()> {
        let pairs = self.ptr.len() - 1;
        if rows.len() != pairs || rows.iter().any(|&r| r < 0 || r > u32::MAX as i64) || rows.windows(2).any(|w| w[0] > w[1]) {
            return invalid("the law's rows", &format!("be one row >= 0 per pair ({pairs}), ascending"), rows.len());
        }
        if pairs > u32::MAX as usize {
            return invalid("the law's pairs", "number under 2^32", pairs);
        }
        self.row = rows.iter().map(|&r| r as u32).collect();
        let mut rptr = vec![0u64; rows.last().map_or(0, |&r| r as usize + 1) + 1];
        rows.iter().for_each(|&r| rptr[r as usize + 1] += 1);
        for r in 1..rptr.len() {
            rptr[r] += rptr[r - 1];
        }
        self.rptr = rptr;
        let mut tptr = vec![0u64; self.causes + 1];
        self.idx.iter().for_each(|&c| tptr[c as usize + 1] += 1);
        for c in 0..self.causes {
            tptr[c + 1] += tptr[c];
        }
        let (mut at, mut tidx) = (tptr.clone(), vec![0u32; self.idx.len()]);
        for e in 0..pairs {
            for &c in &self.idx[self.ptr[e] as usize..self.ptr[e + 1] as usize] {
                tidx[at[c as usize] as usize] = e as u32;
                at[c as usize] += 1;
            }
        }
        (self.tptr, self.tidx) = (tptr, tidx);
        Ok(())
    }

    pub fn pairs(&self) -> usize {
        self.ptr.len() - 1
    }

    pub fn terms(&self) -> usize {
        self.idx.len()
    }

    pub fn parts(&self) -> (&[u64], &[u32], &[u32]) {
        (&self.ptr, &self.idx, &self.row)
    }

    /// Per pair, the sum of its causes' `q`: the join times q, into `out` (one value a pair).
    pub fn odd(&self, q: &[f64], out: &mut [f64]) -> Result<()> {
        if q.len() != self.causes || out.len() != self.pairs() {
            return invalid("q", &format!("hold one probability per cause ({})", self.causes), q.len());
        }
        sums(&self.ptr, &self.idx, |c| q[c as usize], out);
        Ok(())
    }

    /// r @ (the slope of the rows' -ln(1 - 2 odd) sums in each cause): per pair g = r[row] * 2 / (1 - 2 odd) (0 from
    /// odd = 0.499 on), summed per cause; a pair in `up` (past one half) reads 1 - odd with its slope turned.
    pub fn back(&self, odd: &[f64], r: &[f64], up: &[u8], out: &mut [f64]) -> Result<()> {
        if !up.is_empty() && up.len() != odd.len() {
            return invalid("up", &format!("hold one byte per pair ({}) or none", self.pairs()), up.len());
        }
        if odd.len() != self.pairs() || out.len() != self.causes {
            return invalid("odd", &format!("hold one value per pair ({})", self.pairs()), odd.len());
        }
        if self.row.iter().any(|&x| x as usize >= r.len()) {
            return invalid("r", "hold one value per row", r.len());
        }
        let mut g = vec![0.0; odd.len()];
        g.par_chunks_mut(GRAIN).enumerate().for_each(|(k, part)| {
            let from = k * GRAIN;
            for (i, x) in part.iter_mut().enumerate() {
                let turned = !up.is_empty() && up[from + i] != 0;
                let o = if turned { 1.0 - odd[from + i] } else { odd[from + i] };
                // as numpy took it: min(o, 0.499), times -2, plus 1, 2 over that; 0 where o is not under 0.499
                let lift = if o < 0.499 { 2.0 / (o.min(0.499) * -2.0 + 1.0) } else { 0.0 };
                *x = r[self.row[from + i] as usize] * if turned { -lift } else { lift };
            }
        });
        sums(&self.tptr, &self.tidx, |e| g[e as usize], out);
        Ok(())
    }

    /// `odd` at `q` and per row 0 - sum over its pairs of ln(1 + -2 min(o, 0.499)), in order from 0.0 (o = 1 - odd in `up`):
    /// `_Side.model`'s numpy, bit for bit.
    pub fn model(&self, q: &[f64], up: &[u8], odd: &mut [f64], left: &mut [f64]) -> Result<()> {
        if q.len() != self.causes || odd.len() != self.pairs() {
            return invalid("q", &format!("hold one probability per cause ({})", self.causes), q.len());
        }
        self.rows_ok(up, left.len())?;
        let (nr, mut cuts) = (self.rptr.len() - 1, vec![0]);
        while let Some(&c) = cuts.last().filter(|&&c| c < nr) {
            let mut r = c + 1;
            while r < nr && self.at(r) - self.at(c) < GRAIN {
                r += 1;
            }
            cuts.push(r);
        }
        if left.len() > nr {
            cuts.push(left.len());
        }
        let (mut o, mut l, mut tasks) = (odd, left, Vec::new());
        for w in cuts.windows(2) {
            let (oa, ob) = std::mem::take(&mut o).split_at_mut(self.at(w[1]) - self.at(w[0]));
            let (la, lb) = std::mem::take(&mut l).split_at_mut(w[1] - w[0]);
            tasks.push((w[0], oa, la));
            (o, l) = (ob, lb);
        }
        tasks.into_par_iter().for_each(|(r0, odd, left)| {
            let first = self.at(r0);
            for (i, y) in left.iter_mut().enumerate() {
                let mut s = 0.0;
                for e in self.at(r0 + i)..self.at(r0 + i + 1) {
                    let mut x = 0.0;
                    for &c in &self.idx[self.ptr[e] as usize..self.ptr[e + 1] as usize] {
                        x += q[c as usize];
                    }
                    odd[e - first] = x;
                    s += theta(x, !up.is_empty() && up[e] != 0);
                }
                *y = 0.0 - s;
            }
        });
        Ok(())
    }

    pub fn left(&self, odd: &[f64], up: &[u8], left: &mut [f64]) -> Result<()> {
        if odd.len() != self.pairs() {
            return invalid("odd", &format!("hold one value per pair ({})", self.pairs()), odd.len());
        }
        self.rows_ok(up, left.len())?;
        self.by_rows(left, |r| {
            let mut s = 0.0;
            for e in self.at(r)..self.at(r + 1) {
                s += theta(odd[e], !up.is_empty() && up[e] != 0);
            }
            0.0 - s
        });
        Ok(())
    }

    /// Per row in `coin`, the sign prod(1 - 2 o) over its pairs: exp of the sum of ln(max(|1 - 2 o|, 1e-300)), turned by
    /// the count of negative factors (`_Side.signed`'s numpy, bit for bit); 1 on every other row.
    pub fn signed(&self, odd: &[f64], up: &[u8], coin: &[u8], out: &mut [f64]) -> Result<()> {
        if odd.len() != self.pairs() || coin.len() != out.len() {
            return invalid("odd", &format!("hold one value per pair ({}), coin one byte per row", self.pairs()), odd.len());
        }
        self.rows_ok(up, out.len())?;
        self.by_rows(out, |r| {
            if coin[r] == 0 {
                return 1.0;
            }
            let (mut s, mut turned) = (0.0, false);
            for e in self.at(r)..self.at(r + 1) {
                let o = if !up.is_empty() && up[e] != 0 { 1.0 - odd[e] } else { odd[e] };
                let f = 1.0 - 2.0 * o;
                let a = f.abs();
                s += if a < 1e-300 { 1e-300 } else { a }.ln(); // numpy's maximum: NaN kept
                turned ^= f < 0.0;
            }
            s.exp() * if turned { -1.0 } else { 1.0 }
        });
        Ok(())
    }

    pub fn causes(&self) -> usize {
        self.causes
    }

    /// Row r's first pair (rows past the last pair's: the end).
    fn at(&self, r: usize) -> usize {
        self.rptr[r.min(self.rptr.len() - 1)] as usize
    }

    fn rows_ok(&self, up: &[u8], rows: usize) -> Result<()> {
        if !up.is_empty() && up.len() != self.pairs() {
            return invalid("up", &format!("hold one byte per pair ({}) or none", self.pairs()), up.len());
        }
        if rows < self.rptr.len() - 1 {
            return invalid("the rows", &format!("number at least the law's ({})", self.rptr.len() - 1), rows);
        }
        Ok(())
    }

    fn by_rows(&self, out: &mut [f64], f: impl Fn(usize) -> f64 + Sync) {
        let size = (GRAIN * out.len() / self.pairs().max(1)).clamp(1, out.len().max(1));
        out.par_chunks_mut(size).enumerate().for_each(|(k, part)| {
            for (i, y) in part.iter_mut().enumerate() {
                *y = f(k * size + i);
            }
        });
    }
}

/// What a pair adds to its row's sum: log1p(-2 min(o, 0.499)), NaN kept as numpy's minimum keeps it.
#[inline]
fn theta(x: f64, turned: bool) -> f64 {
    let o = if turned { 1.0 - x } else { x };
    ((if o > 0.499 { 0.499 } else { o }) * -2.0).ln_1p()
}

/// A CSR matrix as numpy holds one: (indptr, indices, data).
pub type Csr<'a> = (&'a [i64], &'a [i64], &'a [f64]);

/// The dense (a @ b) * k[:, None] of two CSR matrices, row-major, each entry summed in scipy's `csr_matmat` order.
/// On aarch64 a term is one fused multiply-add, as scipy's arm64 builds fuse `sums[k] += v * x` (checked on macOS
/// arm64); elsewhere a product and a sum, as x86-64's baseline builds take it.
pub fn dense(a: Csr, b: Csr, cols: usize, k: &[f64], out: &mut [f64]) -> Result<()> {
    let ((ap, aj, ax), (bp, bj, bx)) = (a, b);
    let (rows, inner) = (ap.len().saturating_sub(1), bp.len().saturating_sub(1));
    let csr = |p: &[i64], j: &[i64], x: &[f64], n: usize| p.first() == Some(&0) && p.windows(2).all(|w| w[0] <= w[1]) && p[p.len() - 1] as usize == j.len() && j.len() == x.len() && j.iter().all(|&c| c >= 0 && (c as usize) < n);
    if !csr(ap, aj, ax, inner) || !csr(bp, bj, bx, cols) {
        return invalid("a and b", &format!("be CSR matrices, a's columns b's rows ({inner}), b's columns {cols}"), (aj.len(), bj.len()));
    }
    if out.len() != rows * cols || !(k.is_empty() || k.len() == rows) {
        return invalid("out", &format!("hold a's rows ({rows}) x {cols} values, k one a row or none"), out.len());
    }
    if cols == 0 {
        return Ok(());
    }
    out.par_chunks_mut(cols).enumerate().for_each(|(r, row)| {
        row.fill(0.0);
        for t in ap[r] as usize..ap[r + 1] as usize {
            let (j, v) = (aj[t] as usize, ax[t]);
            for u in bp[j] as usize..bp[j + 1] as usize {
                let y = &mut row[bj[u] as usize];
                *y = if cfg!(target_arch = "aarch64") { v.mul_add(bx[u], *y) } else { *y + v * bx[u] };
            }
        }
        if !k.is_empty() {
            row.iter_mut().for_each(|y| *y *= k[r]);
        }
    });
    Ok(())
}

/// Per row of a CSR pattern (`ptr`, `idx`), the sum of `x(idx)` over its entries in order, from 0.0.
fn sums(ptr: &[u64], idx: &[u32], x: impl Fn(u32) -> f64 + Sync, out: &mut [f64]) {
    // rows a task by their terms: a cause of `back` holds thousands, a pair of `odd` a few
    let size = (GRAIN * out.len() / idx.len().max(1)).clamp(1, out.len().max(1));
    out.par_chunks_mut(size).enumerate().for_each(|(k, part)| {
        for (i, y) in part.iter_mut().enumerate() {
            let r = k * size + i;
            let mut s = 0.0;
            for &j in &idx[ptr[r] as usize..ptr[r + 1] as usize] {
                s += x(j);
            }
            *y = s;
        }
    });
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_products_are_the_sums_in_order() {
        let mut law = Law::new(4);
        law.add(&[0, 2], &[2]).unwrap();
        law.add(&[1, 2, 3, 0], &[3, 1]).unwrap();
        law.close(&[0, 0, 1]).unwrap();
        let q = [0.1, 0.2, 0.3, 0.4];
        let mut odd = [0.0; 3];
        law.odd(&q, &mut odd).unwrap();
        assert_eq!(odd, [0.1 + 0.3, 0.2 + 0.3 + 0.4, 0.1]);
        let odd = [0.2, 0.6, 0.1];
        let r = [2.0, -1.0];
        let g = [2.0 * (2.0 / (0.2 * -2.0 + 1.0)), 0.0, -1.0 * (2.0 / (0.1 * -2.0 + 1.0))];
        let mut back = [0.0; 4];
        law.back(&odd, &r, &[], &mut back).unwrap();
        assert_eq!(back, [g[0] + g[2], g[1], g[0] + g[1], g[1]]);
        assert!(law.odd(&q[..3], &mut [0.0; 3]).is_err());
        assert!(Law::new(2).add(&[0, 5], &[2]).is_err());
    }

    #[test]
    fn the_value_is_the_sums_in_order() {
        let (pairs, rows) = (5 * GRAIN + 3, 2 * GRAIN);
        let row: Vec<i64> = (0..pairs as i64).map(|e| e * rows as i64 / pairs as i64).collect();
        let mut law = Law::new(5);
        law.add(&(0..2 * pairs as i32).map(|t| (t * 7 + t / 3) % 5).collect::<Vec<_>>(), &vec![2; pairs]).unwrap();
        law.close(&row).unwrap();
        let q = [0.01, 0.2, 0.03, 0.3, 0.004];
        let up: Vec<u8> = (0..pairs).map(|e| (e % 11 == 0) as u8).collect();
        let (mut odd, mut left) = (vec![0.0; pairs], vec![1.0; rows + 3]);
        law.model(&q, &up, &mut odd, &mut left).unwrap();
        let mut want = vec![0.0; pairs];
        law.odd(&q, &mut want).unwrap();
        assert_eq!(odd, want);
        let (mut sum, mut sign) = (vec![0.0; rows + 3], vec![0.0; rows + 3]);
        let mut neg = vec![false; rows + 3];
        for e in 0..pairs {
            let o = if up[e] != 0 { 1.0 - odd[e] } else { odd[e] };
            sum[row[e] as usize] += (o.min(0.499) * -2.0).ln_1p();
            sign[row[e] as usize] += (1.0 - 2.0 * o).abs().max(1e-300).ln();
            neg[row[e] as usize] ^= 1.0 - 2.0 * o < 0.0;
        }
        assert_eq!(left, sum.iter().map(|s| 0.0 - s).collect::<Vec<_>>());
        let mut again = vec![0.0; rows + 3];
        law.left(&odd, &up, &mut again).unwrap();
        assert_eq!(again, left);
        let coin: Vec<u8> = (0..rows + 3).map(|r| (r % 3 == 0) as u8).collect();
        let mut got = vec![0.0; rows + 3];
        law.signed(&odd, &up, &coin, &mut got).unwrap();
        for r in 0..rows + 3 {
            let s = sign[r].exp() * if neg[r] { -1.0 } else { 1.0 };
            assert_eq!(got[r], if coin[r] != 0 { s } else { 1.0 }, "row {r}");
        }
        assert!(law.model(&q, &up, &mut odd, &mut left[..rows - 1]).is_err());
    }

    #[test]
    fn the_product_is_the_sums_in_order() {
        let (ap, aj, ax) = (vec![0i64, 3, 3, 5], vec![0i64, 2, 0, 1, 2], vec![0.3, -1.7, 2.1, 0.9, 1e-3]);
        let (bp, bj, bx) = (vec![0i64, 2, 3, 5], vec![1i64, 0, 1, 0, 1], vec![1.1, 0.7, -2.3, 0.5, 4.4]);
        let k = [2.0, -1.0, 0.5];
        let mut out = vec![9.0; 6];
        dense((&ap, &aj, &ax), (&bp, &bj, &bx), 2, &k, &mut out).unwrap();
        let mut want = vec![0.0; 6];
        for r in 0..3 {
            for t in ap[r] as usize..ap[r + 1] as usize {
                let j = aj[t] as usize;
                for u in bp[j] as usize..bp[j + 1] as usize {
                    let y = &mut want[r * 2 + bj[u] as usize];
                    *y = if cfg!(target_arch = "aarch64") { ax[t].mul_add(bx[u], *y) } else { *y + ax[t] * bx[u] };
                }
            }
            want[r * 2] *= k[r];
            want[r * 2 + 1] *= k[r];
        }
        assert_eq!(out, want);
        assert!(dense((&ap, &aj, &ax), (&bp, &bj, &bx), 1, &k, &mut out[..3]).is_err());
    }

    #[test]
    fn the_sums_do_not_depend_on_the_tasks() {
        let pairs = 3 * GRAIN + 7;
        let mut law = Law::new(3);
        law.add(&(0..pairs as i32).map(|e| e % 3).collect::<Vec<_>>(), &vec![1; pairs]).unwrap();
        law.close(&vec![0; pairs]).unwrap();
        let odd: Vec<f64> = (0..pairs).map(|e| (e % 97) as f64 / 400.0).collect();
        let mut back = [0.0; 3];
        law.back(&odd, &[1.0], &[], &mut back).unwrap();
        let mut want = [0.0; 3];
        for (e, o) in odd.iter().enumerate() {
            want[e % 3] += 2.0 / (o * -2.0 + 1.0);
        }
        assert_eq!(back, want);
    }
}
