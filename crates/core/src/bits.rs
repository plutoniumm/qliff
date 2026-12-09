//! Bit tables, shot-major and packed: row `r` is bytes `[r * width, (r + 1) * width)`, bit `j` is bit `j & 7` of byte
//! `j >> 3` (numpy `packbits(bitorder="little")`); padding bits above `bits` are zero.
use crate::error::{invalid, Result};

#[derive(Clone, Copy, Debug)]
pub struct BitRows<'a> {
    pub data: &'a [u8],
    pub rows: usize,
    pub bits: usize,
}

#[derive(Clone, Debug, Default, PartialEq)]
pub struct BitMat {
    pub data: Vec<u8>,
    pub rows: usize,
    pub bits: usize,
}

#[inline]
pub fn width(bits: usize) -> usize {
    bits.div_ceil(8)
}

/// The set bits of packed words (bit i is bit i & 63 of word i >> 6), ascending.
#[inline]
pub fn ones(words: &[u64]) -> impl Iterator<Item = u32> + '_ {
    words.iter().enumerate().flat_map(|(k, &word)| {
        let mut bits = word;
        std::iter::from_fn(move || {
            (bits != 0).then(|| {
                let i = (k * 64) as u32 + bits.trailing_zeros();
                bits &= bits - 1;
                i
            })
        })
    })
}

#[inline]
pub fn xor_sorted(a: &[u32], b: &[u32], out: &mut Vec<u32>) {
    out.clear();
    let (mut i, mut j) = (0, 0);
    while i < a.len() && j < b.len() {
        match a[i].cmp(&b[j]) {
            std::cmp::Ordering::Less => {
                out.push(a[i]);
                i += 1;
            }
            std::cmp::Ordering::Greater => {
                out.push(b[j]);
                j += 1;
            }
            std::cmp::Ordering::Equal => {
                i += 1;
                j += 1;
            }
        }
    }
    out.extend_from_slice(&a[i..]);
    out.extend_from_slice(&b[j..]);
}

impl<'a> BitRows<'a> {
    /// Bytes from Python: the shape must fit and padding must be zero, since a decoder indexes by what `ones` yields.
    pub fn new(data: &'a [u8], rows: usize, bits: usize) -> Result<Self> {
        let w = width(bits);
        if rows.checked_mul(w) != Some(data.len()) {
            return invalid("bit table", &format!("hold {rows} rows of {bits} bits"), data.len());
        }
        let pad = !0u8 << (bits & 7);
        if bits & 7 != 0 {
            if let Some(r) = data.chunks_exact(w).position(|row| row[w - 1] & pad != 0) {
                return invalid("bit table", &format!("have zero padding above its {bits} bits"), format!("row {r}"));
            }
        }
        Ok(BitRows { data, rows, bits })
    }

    #[inline]
    pub fn width(&self) -> usize {
        width(self.bits)
    }

    #[inline]
    pub fn row(&self, r: usize) -> &'a [u8] {
        let w = self.width();
        &self.data[r * w..(r + 1) * w]
    }

    #[inline]
    pub fn get(&self, r: usize, j: usize) -> bool {
        (self.data[r * self.width() + (j >> 3)] >> (j & 7)) & 1 == 1
    }

    pub fn ones(&self, r: usize, out: &mut Vec<u32>) {
        // a word at a time: a wide row of few ones is mostly zero words
        let row = self.row(r);
        let words = row.chunks_exact(8);
        let (tail, base) = (words.remainder(), row.len() / 8 * 64);
        for (k, word) in words.enumerate() {
            let mut w = u64::from_le_bytes(word.try_into().unwrap());
            while w != 0 {
                out.push((k * 64) as u32 + w.trailing_zeros());
                w &= w - 1;
            }
        }
        for (i, &byte) in tail.iter().enumerate() {
            let mut b = byte;
            while b != 0 {
                out.push((base + i * 8) as u32 + b.trailing_zeros());
                b &= b - 1;
            }
        }
    }
}

impl BitMat {
    pub fn zeros(rows: usize, bits: usize) -> Self {
        BitMat { data: vec![0u8; rows * width(bits)], rows, bits }
    }

    #[inline]
    pub fn width(&self) -> usize {
        width(self.bits)
    }

    pub fn as_rows(&self) -> BitRows<'_> {
        BitRows { data: &self.data, rows: self.rows, bits: self.bits }
    }

    #[inline]
    pub fn row_mut(&mut self, r: usize) -> &mut [u8] {
        let w = self.width();
        &mut self.data[r * w..(r + 1) * w]
    }

    #[inline]
    pub fn get(&self, r: usize, j: usize) -> bool {
        self.as_rows().get(r, j)
    }

    #[inline]
    pub fn set(&mut self, r: usize, j: usize, v: bool) {
        let i = r * self.width() + (j >> 3);
        self.data[i] = (self.data[i] & !(1 << (j & 7))) | ((v as u8) << (j & 7));
    }

    pub fn concat(parts: Vec<BitMat>, bits: usize) -> Self {
        let rows = parts.iter().map(|p| p.rows).sum();
        let mut data = Vec::with_capacity(rows * width(bits));
        for p in parts {
            debug_assert_eq!(p.bits, bits);
            data.extend_from_slice(&p.data);
        }
        BitMat { data, rows, bits }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn set_get_ones_and_shape() {
        let mut m = BitMat::zeros(3, 11);
        assert_eq!(m.data.len(), 6);
        for &(r, j) in &[(0, 0), (0, 10), (2, 7), (2, 8)] {
            m.set(r, j, true);
        }
        m.set(0, 0, false);
        let mut fired = Vec::new();
        m.as_rows().ones(2, &mut fired);
        assert_eq!(fired, vec![7, 8]);
        assert!(m.get(0, 10) && !m.get(0, 0) && !m.get(1, 3));
        assert!(BitRows::new(&m.data, 3, 12).is_ok() && BitRows::new(&m.data, 4, 11).is_err());
        assert!(BitRows::new(&m.data, usize::MAX, 11).is_err(), "a row count that overflows is refused, no panic");
    }

    #[test]
    fn padding_bits_must_be_zero() {
        for bits in [1usize, 3, 7, 9, 11, 15] {
            let mut m = BitMat::zeros(3, bits);
            m.set(1, bits - 1, true);
            assert!(BitRows::new(&m.data, 3, bits).is_ok(), "the last real bit of {bits}");
            let w = m.width();
            m.data[2 * w - 1] |= 1 << (bits & 7);
            let err = BitRows::new(&m.data, 3, bits).unwrap_err().to_string();
            assert!(err.contains("padding") && err.contains("row 1"), "{err}");
        }
        assert!(BitRows::new(&[0xFF, 0xFF], 2, 8).is_ok() && BitRows::new(&[], 5, 0).is_ok());
    }
}
