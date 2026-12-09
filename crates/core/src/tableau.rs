//! CHP tableau engines (Aaronson and Gottesman, arXiv:quant-ph/0406196) and the inverse tableau `Inv`.
use crate::program::{code, kind, K_GATE, K_MEAS, M, MR};
use crate::rng::{entropy_seed, Rng};

// Gate opcodes: an ABI shared with qliff.simulator.GATE_OPCODE, never renumber. OP_RESET is for noise branches only.
pub const OP_H: u8 = 0;
pub const OP_S: u8 = 1;
pub const OP_S_DAG: u8 = 2;
pub const OP_X: u8 = 3;
pub const OP_Y: u8 = 4;
pub const OP_Z: u8 = 5;
pub const OP_CX: u8 = 6;
pub const OP_CZ: u8 = 7;
pub const OP_SWAP: u8 = 8;
pub const OP_RESET: u8 = 9;

// (kind, x, y, z): 0 = gate x on y, z; 1 = measurement of y (x: 0 M, 1 MR, 2 R); 2 = noise site of table x.
pub type Instr = (u8, u32, u32, u32);
// row h *= row i (i != h): h's sign from 2 r_h + 2 r_i + sum_j g, g = +1 on (X,Y)(Z,X)(Y,Z), -1 on (X,Z)(Z,Y)(Y,X).
// The phase and XOR loops stay apart so the compiler does not assume the rows alias.
#[multiversion::multiversion(targets(
    "x86_64+avx2+popcnt",
    "x86_64+popcnt",
    "x86_64+sse4.2",
    "aarch64+neon"
))]
pub fn rowsum_words(xs: &mut [u64], zs: &mut [u64], signs: &mut [u8], w: usize, h: usize, i: usize) {
    let (hb, ib) = (h * w, i * w);
    let mut plus_pc: i64 = 0;
    let mut minus_pc: i64 = 0;
    for k in 0..w {
        let (xi, zi, xh, zh) = (xs[ib + k], zs[ib + k], xs[hb + k], zs[hb + k]);
        let plus = (xi & !zi & xh & zh) | (!xi & zi & xh & !zh) | (xi & zi & !xh & zh);
        let minus = (xi & !zi & !xh & zh) | (!xi & zi & xh & zh) | (xi & zi & xh & !zh);
        plus_pc += plus.count_ones() as i64;
        minus_pc += minus.count_ones() as i64;
    }
    for k in 0..w {
        xs[hb + k] ^= xs[ib + k];
        zs[hb + k] ^= zs[ib + k];
    }
    let sum = 2 * (signs[h] as i64 + signs[i] as i64) + plus_pc - minus_pc;
    signs[h] = (sum.rem_euclid(4) != 0) as u8;
}

#[inline]
pub fn lowest_bit(m: &[u64], r: usize, w: usize) -> Option<usize> {
    m[r * w..(r + 1) * w]
        .iter()
        .enumerate()
        .find(|(_, &word)| word != 0)
        .map(|(k, &word)| (k << 6) + word.trailing_zeros() as usize)
}

// (support size capped at 3, first qubit, second qubit) of a packed row.
#[inline]
pub fn zrow_support2(wz: &[u64], r: usize, w: usize) -> (u8, usize, usize) {
    let base = r * w;
    let mut cnt: u8 = 0;
    let (mut q0, mut q1) = (0usize, 0usize);
    for k in 0..w {
        let mut word = wz[base + k];
        while word != 0 {
            let q = (k << 6) + word.trailing_zeros() as usize;
            word &= word - 1;
            match cnt {
                0 => q0 = q,
                1 => q1 = q,
                _ => return (3, q0, q1),
            }
            cnt += 1;
        }
    }
    (cnt, q0, q1)
}

// Rows 0..n destabilizers, n..2n stabilizers, 2n scratch; qubit j of row r is bit j & 63 of word r * w + (j >> 6).
#[derive(Clone)]
pub struct RowTableau {
    pub nq: usize,
    pub w: usize,
    pub xs: Vec<u64>,
    pub zs: Vec<u64>,
    pub signs: Vec<u8>,
    pub record: Vec<bool>,
    pub rng: Rng,
}

// A Pauli digested for scanning many rows: support lists when its weight is at most the row width in words.
pub enum PauliScan {
    Sparse { px: Vec<u32>, pz: Vec<u32> },
    Packed { px: Vec<u64>, pz: Vec<u64> },
}

impl PauliScan {
    pub fn sparse(px: &[u8], pz: &[u8], nq: usize) -> Self {
        PauliScan::Sparse {
            px: (0..nq).filter(|&j| px[j] != 0).map(|j| j as u32).collect(),
            pz: (0..nq).filter(|&j| pz[j] != 0).map(|j| j as u32).collect(),
        }
    }

    pub fn packed(px: &[u8], pz: &[u8], nq: usize, w: usize) -> Self {
        let mut xw = vec![0u64; w];
        let mut zw = vec![0u64; w];
        for j in 0..nq {
            xw[j >> 6] |= ((px[j] != 0) as u64) << (j & 63);
            zw[j >> 6] |= ((pz[j] != 0) as u64) << (j & 63);
        }

        PauliScan::Packed { px: xw, pz: zw }
    }

    pub fn new(px: &[u8], pz: &[u8], nq: usize, w: usize) -> Self {
        let weight = px[..nq].iter().chain(&pz[..nq]).filter(|&&b| b != 0).count();
        if weight <= w {
            return PauliScan::sparse(px, pz, nq);
        }

        PauliScan::packed(px, pz, nq, w)
    }
}

impl RowTableau {
    pub fn new(n: usize, seed: Option<u64>) -> Self {
        let w = n.div_ceil(64);
        let rows = 2 * n + 1;
        let seed = seed.unwrap_or_else(entropy_seed);
        let mut t = RowTableau {
            nq: n,
            w,
            xs: vec![0u64; rows * w],
            zs: vec![0u64; rows * w],
            signs: vec![0u8; rows],
            record: Vec::new(),
            rng: Rng::new(seed),
        };
        t.reset_to_zero();
        t
    }

    #[inline]
    pub fn get_x(&self, i: usize, j: usize) -> bool {
        (self.xs[i * self.w + (j >> 6)] >> (j & 63)) & 1 == 1
    }

    #[inline]
    pub fn get_z(&self, i: usize, j: usize) -> bool {
        (self.zs[i * self.w + (j >> 6)] >> (j & 63)) & 1 == 1
    }

    pub fn zero_row(&mut self, r: usize) {
        let w = self.w;
        self.xs[r * w..(r + 1) * w].fill(0);
        self.zs[r * w..(r + 1) * w].fill(0);
        self.signs[r] = 0;
    }

    pub fn copy_row(&mut self, dst: usize, src: usize) {
        let w = self.w;
        self.xs.copy_within(src * w..(src + 1) * w, dst * w);
        self.zs.copy_within(src * w..(src + 1) * w, dst * w);
        self.signs[dst] = self.signs[src];
    }

    // |0...0> (destabilizer i = X_i, stabilizer i = Z_i); rng and record untouched.
    pub fn reset_to_zero(&mut self) {
        self.xs.fill(0);
        self.zs.fill(0);
        self.signs.fill(0);
        let (n, w) = (self.nq, self.w);
        for i in 0..n {
            self.xs[i * w + (i >> 6)] |= 1u64 << (i & 63);
            self.zs[(n + i) * w + (i >> 6)] |= 1u64 << (i & 63);
        }
    }

    // symplectic product of row r with a digested Pauli; true => they anticommute.
    #[inline]
    pub fn scan_row(&self, r: usize, p: &PauliScan) -> bool {
        match p {
            PauliScan::Sparse { px, pz } => {
                let mut sp = false;
                for &j in px {
                    sp ^= self.get_z(r, j as usize);
                }
                for &j in pz {
                    sp ^= self.get_x(r, j as usize);
                }

                sp
            }
            // parity is additive under XOR: fold the words, then one popcount
            PauliScan::Packed { px, pz } => {
                let b = r * self.w;
                let mut acc = 0u64;
                for k in 0..self.w {
                    acc ^= (px[k] & self.zs[b + k]) ^ (pz[k] & self.xs[b + k]);
                }

                acc.count_ones() & 1 == 1
            }
        }
    }

    // Sign of the product of stabilizers n + k over the k with anti(k): a deterministic outcome.
    pub fn scratch_sign(&mut self, anti: impl Fn(&Self, usize) -> bool) -> bool {
        let (n, sc) = (self.nq, 2 * self.nq);
        self.zero_row(sc);
        for k in 0..n {
            if anti(self, k) {
                rowsum_words(&mut self.xs, &mut self.zs, &mut self.signs, self.w, sc, k + n);
            }
        }

        self.signs[sc] != 0
    }

    // Measures the Pauli that anticommutes with row r iff anti(r) -> (outcome, pivot); a pivot means it was random.
    pub fn measure_by(
        &mut self,
        anti: impl Fn(&Self, usize) -> bool,
        set: impl FnOnce(&mut Self, usize),
        force: Option<bool>,
    ) -> (bool, Option<usize>) {
        let n = self.nq;
        let Some(p) = (n..2 * n).find(|&k| anti(self, k)) else {
            return (self.scratch_sign(anti), None);
        };
        for r in 0..2 * n {
            if r != p && anti(self, r) {
                rowsum_words(&mut self.xs, &mut self.zs, &mut self.signs, self.w, r, p);
            }
        }
        self.copy_row(p - n, p);
        self.zero_row(p);
        set(self, p);
        let bit = force.unwrap_or_else(|| self.rng.next_bool());
        self.signs[p] = bit as u8;

        (bit, Some(p))
    }

    pub fn do_measure(&mut self, a: usize, force: Option<bool>) -> (bool, Option<usize>) {
        self.measure_by(
            |t, r| t.get_x(r, a),
            |t, p| t.zs[p * t.w + (a >> 6)] |= 1u64 << (a & 63),
            force,
        )
    }

    // the only gate the row engine applies: mr/reset flip a measured 1 back to 0.
    pub fn x(&mut self, a: usize) {
        for i in 0..2 * self.nq {
            self.signs[i] ^= ((self.zs[i * self.w + (a >> 6)] >> (a & 63)) & 1) as u8;
        }
    }

    pub fn measure(&mut self, a: usize, force: Option<bool>) -> bool {
        let bit = self.do_measure(a, force).0;
        self.record.push(bit);
        bit
    }

    pub fn mr(&mut self, a: usize) -> bool {
        let bit = self.measure(a, None);
        if bit {
            self.x(a);
        }
        bit
    }

    // collapse (a coin when random), then flip a 1 to 0; no record.
    pub fn reset(&mut self, a: usize) {
        if self.do_measure(a, None).0 {
            self.x(a);
        }
    }

    // <P> in {-1, 0, +1}: 0 when P anticommutes with a stabilizer.
    pub fn expectation(&mut self, px: &[u8], pz: &[u8]) -> i8 {
        let n = self.nq;
        let p = PauliScan::new(px, pz, n, self.w);
        if (n..2 * n).any(|k| self.scan_row(k, &p)) {
            return 0;
        }

        if self.scratch_sign(|t, k| t.scan_row(k, &p)) {
            -1
        } else {
            1
        }
    }

    pub fn measure_pauli(&mut self, px: &[u8], pz: &[u8], force: Option<bool>) -> (bool, bool) {
        let (n, w) = (self.nq, self.w);
        let scan = PauliScan::new(px, pz, n, w);
        let (bit, pivot) = self.measure_by(
            |t, r| t.scan_row(r, &scan),
            |t, p| {
                for j in 0..n {
                    t.xs[p * w + (j >> 6)] |= ((px[j] != 0) as u64) << (j & 63);
                    t.zs[p * w + (j >> 6)] |= ((pz[j] != 0) as u64) << (j & 63);
                }
            },
            force,
        );

        (bit, pivot.is_some())
    }
}

/// In-place 64x64 bit transpose (Hacker's Delight): bit j of word i becomes bit i of word j.
/// The rounds are unrolled, twice as fast as one loop.
#[inline]
pub fn transpose64(a: &mut [u64; 64]) {
    trade::<32>(a, 0x0000_0000_FFFF_FFFF);
    trade::<16>(a, 0x0000_FFFF_0000_FFFF);
    trade::<8>(a, 0x00FF_00FF_00FF_00FF);
    trade::<4>(a, 0x0F0F_0F0F_0F0F_0F0F);
    trade::<2>(a, 0x3333_3333_3333_3333);
    trade::<1>(a, 0x5555_5555_5555_5555);
}

// One round: words k and k + J (bit J of k clear) trade the bits `m` picks; runs of J words vectorise.
#[inline(always)]
fn trade<const J: usize>(a: &mut [u64; 64], m: u64) {
    for pair in a.chunks_exact_mut(2 * J) {
        let (lo, hi) = pair.split_at_mut(J);
        for (x, y) in lo.iter_mut().zip(hi) {
            let t = ((*x >> J) ^ *y) & m;
            *x ^= t << J;
            *y ^= t;
        }
    }
}

// Bit j of line i in `src` becomes bit i of line j in `dst`.
pub fn transpose_bits(src: &[u64], sn: usize, sw: usize, dst: &mut [u64], dn: usize, dw: usize) {
    for i0 in (0..sn).step_by(64) {
        for j0 in (0..dn).step_by(64) {
            let mut blk = [0u64; 64];
            for k in 0..(sn - i0).min(64) {
                blk[k] = src[(i0 + k) * sw + (j0 >> 6)];
            }
            transpose64(&mut blk);
            for k in 0..(dn - j0).min(64) {
                dst[(j0 + k) * dw + (i0 >> 6)] = blk[k];
            }
        }
    }
}

// the rows lo..hi (lo < hi) whose bit is set in a column plane, ascending.
fn rows_in(plane: &[u64], lo: usize, hi: usize) -> impl Iterator<Item = usize> + '_ {
    (lo >> 6..=(hi - 1) >> 6).flat_map(move |k| {
        let mut word = plane[k];
        if k == lo >> 6 {
            word &= !0u64 << (lo & 63);
        }
        if k == (hi - 1) >> 6 {
            word &= !0u64 >> (63 - ((hi - 1) & 63));
        }
        std::iter::from_fn(move || {
            (word != 0).then(|| {
                let r = (k << 6) + word.trailing_zeros() as usize;
                word &= word - 1;
                r
            })
        })
    })
}

// two disjoint plane slices (p, q order, p != q); split_at_mut keeps kernels check-free.
#[inline(always)]
pub fn planes_mut(v: &mut [u64], p: usize, q: usize, rw: usize) -> (&mut [u64], &mut [u64]) {
    if p < q {
        let (lo, hi) = v.split_at_mut(q * rw);
        (&mut lo[p * rw..p * rw + rw], &mut hi[..rw])
    } else {
        let (lo, hi) = v.split_at_mut(p * rw);
        (&mut hi[..rw], &mut lo[q * rw..q * rw + rw])
    }
}

#[inline]
pub fn k_h(sign: &mut [u64], x: &mut [u64], z: &mut [u64]) {
    for ((s, xa), za) in sign.iter_mut().zip(x.iter_mut()).zip(z.iter_mut()) {
        let (xv, zv) = (*xa, *za);
        *s ^= xv & zv;
        *xa = zv;
        *za = xv;
    }
}

#[inline]
pub fn k_s(sign: &mut [u64], x: &[u64], z: &mut [u64]) {
    for ((s, &xv), za) in sign.iter_mut().zip(x.iter()).zip(z.iter_mut()) {
        *s ^= xv & *za;
        *za ^= xv;
    }
}

#[inline]
pub fn k_sdag(sign: &mut [u64], x: &[u64], z: &mut [u64]) {
    for ((s, &xv), za) in sign.iter_mut().zip(x.iter()).zip(z.iter_mut()) {
        *s ^= xv & !*za;
        *za ^= xv;
    }
}

#[inline]
pub fn k_x(sign: &mut [u64], z: &[u64]) {
    for (s, &zv) in sign.iter_mut().zip(z.iter()) {
        *s ^= zv;
    }
}

#[inline]
pub fn k_y(sign: &mut [u64], x: &[u64], z: &[u64]) {
    for ((s, &xv), &zv) in sign.iter_mut().zip(x.iter()).zip(z.iter()) {
        *s ^= xv ^ zv;
    }
}

#[inline]
pub fn k_z(sign: &mut [u64], x: &[u64]) {
    for (s, &xv) in sign.iter_mut().zip(x.iter()) {
        *s ^= xv;
    }
}

// the sign term reads the OLD x_b and z_a, so it runs before the XORs.
#[inline]
pub fn k_cx(sign: &mut [u64], xa: &[u64], za: &mut [u64], xb: &mut [u64], zb: &[u64]) {
    for ((((s, &xav), zav), xbv), &zbv) in sign
        .iter_mut()
        .zip(xa.iter())
        .zip(za.iter_mut())
        .zip(xb.iter_mut())
        .zip(zb.iter())
    {
        *s ^= xav & zbv & (*xbv ^ *zav ^ !0u64);
        *xbv ^= xav;
        *zav ^= zbv;
    }
}

#[inline]
pub fn k_cz(sign: &mut [u64], xa: &[u64], za: &mut [u64], xb: &[u64], zb: &mut [u64]) {
    for ((((s, &xav), zav), &xbv), zbv) in sign
        .iter_mut()
        .zip(xa.iter())
        .zip(za.iter_mut())
        .zip(xb.iter())
        .zip(zb.iter_mut())
    {
        *s ^= xav & xbv & (*zav ^ *zbv);
        *zav ^= xbv;
        *zbv ^= xav;
    }
}

#[derive(Clone, Copy, PartialEq)]
pub enum Layout {
    Row,
    Col,
}

// A bit-plane per qubit for gates, `inner` the row-major copy for measurement; `layout` marks the current one.
#[derive(Clone)]
pub struct ColTableau {
    pub nq: usize,
    // 2n + 1
    pub rows: usize,
    // words per row-major row
    pub w: usize,
    // words per column plane
    pub rw: usize,
    pub xc: Vec<u64>,
    pub zc: Vec<u64>,
    pub signc: Vec<u64>,
    pub layout: Layout,
    // Buffered (qubit, 0 M / 1 MR / 2 R): they commute with the gates between, so one transpose flushes them.
    pub pend: Vec<(usize, u8)>,
    pub pmask: Vec<bool>,
    pub inner: RowTableau,
}

impl ColTableau {
    pub fn to_row(&mut self) {
        if self.layout == Layout::Row {
            return;
        }
        let (rows, n) = (self.rows, self.nq);
        transpose_bits(&self.xc, n, self.rw, &mut self.inner.xs, rows, self.w);
        transpose_bits(&self.zc, n, self.rw, &mut self.inner.zs, rows, self.w);
        for r in 0..rows {
            self.inner.signs[r] = ((self.signc[r >> 6] >> (r & 63)) & 1) as u8;
        }
        self.layout = Layout::Row;
    }

    pub fn to_col(&mut self) {
        if self.layout == Layout::Col {
            return;
        }
        let (rows, n) = (self.rows, self.nq);
        transpose_bits(&self.inner.xs, rows, self.w, &mut self.xc, n, self.rw);
        transpose_bits(&self.inner.zs, rows, self.w, &mut self.zc, n, self.rw);
        self.signc.fill(0);
        for r in 0..rows {
            self.signc[r >> 6] |= (self.inner.signs[r] as u64) << (r & 63);
        }
        self.layout = Layout::Col;
    }

    pub fn engine(&mut self) -> &mut RowTableau {
        self.flush_rows();
        self.to_row();
        &mut self.inner
    }

    // requires Col layout; b is unused for 1-qubit ops.
    #[inline]
    pub fn kernel(&mut self, op: u8, a: usize, b: usize) {
        let rw = self.rw;
        let pa = a * rw;
        let sign = &mut self.signc[..rw];
        match op {
            OP_H => k_h(sign, &mut self.xc[pa..pa + rw], &mut self.zc[pa..pa + rw]),
            OP_S => k_s(sign, &self.xc[pa..pa + rw], &mut self.zc[pa..pa + rw]),
            OP_S_DAG => k_sdag(sign, &self.xc[pa..pa + rw], &mut self.zc[pa..pa + rw]),
            OP_X => k_x(sign, &self.zc[pa..pa + rw]),
            OP_Y => k_y(sign, &self.xc[pa..pa + rw], &self.zc[pa..pa + rw]),
            OP_Z => k_z(sign, &self.xc[pa..pa + rw]),
            OP_CX => {
                let (xa, xb) = planes_mut(&mut self.xc, a, b, rw);
                let (za, zb) = planes_mut(&mut self.zc, a, b, rw);
                k_cx(sign, xa, za, xb, zb);
            }
            OP_CZ => {
                let (xa, xb) = planes_mut(&mut self.xc, a, b, rw);
                let (za, zb) = planes_mut(&mut self.zc, a, b, rw);
                k_cz(sign, xa, za, xb, zb);
            }
            OP_SWAP => {
                self.kernel(OP_CX, a, b);
                self.kernel(OP_CX, b, a);
                self.kernel(OP_CX, a, b);
            }
            _ => {}
        }
    }

    pub fn defer_meas(&mut self, a: usize, kind: u8) {
        self.pend.push((a, kind));
        self.pmask[a] = true;
    }

    pub fn flush_pending(&mut self) {
        if self.flush_rows() {
            // the planes kept step with the rows: the way back is the signs alone, no transpose
            self.signc.fill(0);
            for r in 0..self.rows {
                self.signc[r >> 6] |= (self.inner.signs[r] as u64) << (r & 63);
            }
            self.layout = Layout::Col;
        }
    }

    // Runs the buffered measurements, rows current after; true when the planes are too (then they pick the row sums).
    fn flush_rows(&mut self) -> bool {
        if self.pend.is_empty() {
            return false;
        }
        let planes = self.layout == Layout::Col;
        self.to_row();
        // By index, then clear: `pend` keeps its buffer from flush to flush.
        for i in 0..self.pend.len() {
            let (a, kind) = self.pend[i];
            self.pmask[a] = false;
            if !planes {
                match kind {
                    0 => {
                        self.inner.measure(a, None);
                    }
                    1 => {
                        self.inner.mr(a);
                    }
                    _ => self.inner.reset(a),
                }
                continue;
            }
            let one = match self.fixed(a) {
                Some(one) => one,
                None => self.collapse(a),
            };
            if kind != 2 {
                self.inner.record.push(one);
            }
            if kind != 0 && one {
                // back to |0>: X on `a` flips the sign of every row with a Z there
                for r in rows_in(&self.zc[a * self.rw..(a + 1) * self.rw], 0, 2 * self.nq) {
                    self.inner.signs[r] ^= 1;
                }
            }
        }
        self.pend.clear();
        planes
    }

    // Z_a measured when a stabilizer anticommutes with it, as `RowTableau::measure_by`; both layouts must be current.
    fn collapse(&mut self, a: usize) -> bool {
        let (n, w, rw) = (self.nq, self.w, self.rw);
        let p = rows_in(&self.xc[a * rw..(a + 1) * rw], n, 2 * n).next().expect("a stabilizer anticommutes with Z_a");
        let bit = |r: usize| 1u64 << (r & 63);
        let mut m = self.xc[a * rw..(a + 1) * rw].to_vec();
        m[p >> 6] &= !bit(p);
        m[(2 * n) >> 6] &= !bit(2 * n);
        let t = &mut self.inner;
        for r in rows_in(&m, 0, 2 * n) {
            rowsum_words(&mut t.xs, &mut t.zs, &mut t.signs, w, r, p);
        }
        // Those rows take row p's letters; row p moves to its destabilizer d and is cleared.
        let d = p - n;
        for k in 0..w {
            let mut gone = t.xs[d * w + k] | t.zs[d * w + k];
            while gone != 0 {
                let j = (k << 6) + gone.trailing_zeros() as usize;
                gone &= gone - 1;
                self.xc[j * rw + (d >> 6)] &= !bit(d);
                self.zc[j * rw + (d >> 6)] &= !bit(d);
            }
            let (xw, zw) = (t.xs[p * w + k], t.zs[p * w + k]);
            let mut both = xw | zw;
            while both != 0 {
                let j = (k << 6) + both.trailing_zeros() as usize;
                both &= both - 1;
                let (xi, zi) = ((xw >> (j & 63)) & 1, (zw >> (j & 63)) & 1);
                let (x, z) = (&mut self.xc[j * rw..(j + 1) * rw], &mut self.zc[j * rw..(j + 1) * rw]);
                for q in 0..rw {
                    x[q] ^= m[q] & xi.wrapping_neg();
                    z[q] ^= m[q] & zi.wrapping_neg();
                }
                x[d >> 6] = (x[d >> 6] & !bit(d)) | (xi << (d & 63));
                z[d >> 6] = (z[d >> 6] & !bit(d)) | (zi << (d & 63));
                x[p >> 6] &= !bit(p);
                z[p >> 6] &= !bit(p);
            }
        }
        t.copy_row(d, p);
        t.zero_row(p);
        t.zs[p * w + (a >> 6)] |= 1u64 << (a & 63);
        self.zc[a * rw + (p >> 6)] |= bit(p);
        let one = t.rng.next_bool();
        t.signs[p] = one as u8;
        one
    }

    // The fixed outcome of Z_a, as `RowTableau::scratch_sign` builds it; None when random. Reads the X plane of `a`.
    fn fixed(&mut self, a: usize) -> Option<bool> {
        let (n, w) = (self.nq, self.w);
        let plane = &self.xc[a * self.rw..(a + 1) * self.rw];
        if rows_in(plane, n, 2 * n).next().is_some() {
            return None;
        }
        let t = &mut self.inner;
        t.zero_row(2 * n);
        for k in rows_in(plane, 0, n) {
            rowsum_words(&mut t.xs, &mut t.zs, &mut t.signs, w, 2 * n, k + n);
        }
        Some(t.signs[2 * n] != 0)
    }

    /// Reset `a` to |0> now, ahead of other qubits' buffered measurements (they commute), without a transpose.
    pub fn reset_now(&mut self, a: usize) {
        if self.pmask[a] {
            self.flush_pending();
        }
        if self.layout == Layout::Row {
            return self.inner.reset(a);
        }
        if !self.collapse_col(a) && self.fixed_col(a) {
            // it read 1 for sure: X on `a`
            k_x(&mut self.signc, &self.zc[a * self.rw..(a + 1) * self.rw]);
        }
    }

    // The fixed outcome of Z_a on the planes (`RowTableau::scratch_sign`), the power of i counted qubit by qubit.
    // Reads every qubit's planes: fine for a lone reset between gates.
    fn fixed_col(&self, a: usize) -> bool {
        let (n, rw) = (self.nq, self.rw);
        let rows: Vec<usize> = rows_in(&self.xc[a * rw..(a + 1) * rw], 0, n).map(|k| k + n).collect();
        let mut mask = vec![0u64; rw];
        for &r in &rows {
            mask[r >> 6] |= 1u64 << (r & 63);
        }
        let on = |v: &[u64], r: usize| (v[r >> 6] >> (r & 63)) & 1 == 1;
        // 2 for each minus sign among them
        let mut power = 2 * (0..rw).map(|k| (self.signc[k] & mask[k]).count_ones() as i64).sum::<i64>();
        for j in 0..n {
            let (x, z) = (&self.xc[j * rw..(j + 1) * rw], &self.zc[j * rw..(j + 1) * rw]);
            if (0..rw).all(|k| (x[k] | z[k]) & mask[k] == 0) {
                continue;
            }
            // (xh, zh): the product so far on this qubit; rowsum_words' g against each next letter
            let (mut xh, mut zh) = (false, false);
            for &r in &rows {
                let (xi, zi) = (on(x, r), on(z, r));
                power += match (xi, zi, xh, zh) {
                    (true, false, true, true) | (false, true, true, false) | (true, true, false, true) => 1,
                    (true, false, false, true) | (false, true, true, true) | (true, true, true, false) => -1,
                    _ => 0,
                };
                (xh, zh) = (xh ^ xi, zh ^ zi);
            }
        }
        power.rem_euclid(4) != 0
    }

    // `RowTableau::reset(a)` on the planes when Z_a is random (same rows, signs and coin); else false, doing nothing.
    fn collapse_col(&mut self, a: usize) -> bool {
        let (n, rw) = (self.nq, self.rw);
        let on = |v: &[u64], r: usize| (v[r >> 6] >> (r & 63)) & 1;
        let Some(p) = (n..2 * n).find(|&r| on(&self.xc[a * rw..], r) == 1) else {
            return false;
        };
        // m: rows with an X on `a`; c0, c1: the power of i each picks up, mod 4, as two bit planes over the rows.
        let mut scratch = vec![0u64; 3 * rw];
        let (m, count) = scratch.split_at_mut(rw);
        let (c0, c1) = count.split_at_mut(rw);
        m.copy_from_slice(&self.xc[a * rw..(a + 1) * rw]);
        m[p >> 6] &= !(1u64 << (p & 63));
        m[(2 * n) >> 6] &= !(1u64 << ((2 * n) & 63));
        let (pw, pb, dw, db) = (p >> 6, p & 63, (p - n) >> 6, (p - n) & 63);
        for j in 0..n {
            let x = &mut self.xc[j * rw..(j + 1) * rw];
            let z = &mut self.zc[j * rw..(j + 1) * rw];
            let (xi, zi) = ((x[pw] >> pb) & 1, (z[pw] >> pb) & 1);
            if xi | zi != 0 {
                let (xs, zs) = (xi.wrapping_neg(), zi.wrapping_neg());
                for k in 0..rw {
                    let (xh, zh) = (x[k], z[k]);
                    // rowsum_words' g with row p's letter here: +1 on (X,Y)(Z,X)(Y,Z), -1 on (X,Z)(Z,Y)(Y,X)
                    let plus = m[k] & ((xs & !zs & xh & zh) | (!xs & zs & xh & !zh) | (xs & zs & !xh & zh));
                    let minus = m[k] & ((xs & !zs & !xh & zh) | (!xs & zs & xh & zh) | (xs & zs & xh & !zh));
                    c1[k] ^= c0[k] & plus;
                    c0[k] ^= plus;
                    c1[k] ^= !c0[k] & minus;
                    c0[k] ^= minus;
                    x[k] ^= m[k] & xs;
                    z[k] ^= m[k] & zs;
                }
            }
            // row p moves to its destabilizer p - n, and is cleared
            x[dw] = (x[dw] & !(1u64 << db)) | (xi << db);
            z[dw] = (z[dw] & !(1u64 << db)) | (zi << db);
            x[pw] &= !(1u64 << pb);
            z[pw] &= !(1u64 << pb);
        }
        // a multiplied row's sign: 2 (r_h + r_p) + its power of i, nonzero mod 4
        let rp = on(&self.signc, p);
        for k in 0..rw {
            let s = self.signc[k];
            self.signc[k] = (s & !m[k]) | ((c0[k] | (c1[k] ^ s ^ rp.wrapping_neg())) & m[k]);
        }
        self.signc[dw] = (self.signc[dw] & !(1u64 << db)) | (rp << db);
        // row p is now +-Z_a by a coin; a 1 is flipped back, which is X on `a`
        let one = self.inner.rng.next_bool();
        self.signc[pw] = (self.signc[pw] & !(1u64 << pb)) | ((one as u64) << pb);
        self.zc[a * rw + pw] |= 1u64 << pb;
        if one {
            k_x(&mut self.signc, &self.zc[a * rw..(a + 1) * rw]);
        }
        true
    }
}

impl ColTableau {
    pub fn new(n: usize, seed: Option<u64>) -> Self {
        let rows = 2 * n + 1;
        let rw = rows.div_ceil(64);
        let mut t = ColTableau {
            nq: n,
            rows,
            w: n.div_ceil(64),
            rw,
            xc: vec![0u64; n * rw],
            zc: vec![0u64; n * rw],
            signc: vec![0u64; rw],
            // start col-major so a pure-gate run never transposes
            layout: Layout::Col,
            pend: Vec::new(),
            pmask: vec![false; n],
            inner: RowTableau::new(n, seed),
        };
        // |0...0>: destabilizer j = X_j (row j), stabilizer j = Z_j (row n + j)
        for j in 0..n {
            t.xc[j * rw + (j >> 6)] |= 1u64 << (j & 63);
            let s = n + j;
            t.zc[j * rw + (s >> 6)] |= 1u64 << (s & 63);
        }
        t
    }

    pub fn n(&self) -> usize {
        self.nq
    }

    // One gate, flushing buffered measurements on its qubits first.
    pub fn gate(&mut self, op: u8, a: usize, b: usize) {
        if self.pmask[a] || (matches!(op, OP_CX | OP_CZ | OP_SWAP) && self.pmask[b]) {
            self.flush_pending();
        }
        self.to_col();
        self.kernel(op, a, b);
    }

    pub fn run(&mut self, ops: Vec<(u8, u32, u32)>) {
        self.flush_pending();
        self.to_col();
        for (op, a, b) in ops {
            self.kernel(op, a as usize, b as usize);
        }
    }


    pub fn measure(&mut self, a: usize, force: Option<bool>) -> bool {
        self.engine().measure(a, force)
    }

    pub fn mr(&mut self, a: usize) -> bool {
        self.engine().mr(a)
    }

    pub fn reset(&mut self, a: usize) {
        self.engine().reset(a)
    }

    pub fn record(&self) -> Vec<bool> {
        self.inner.record.to_vec()
    }

    pub fn clear_record(&mut self) {
        self.inner.record.clear();
    }

    // (sign, x, z) per stabilizer generator
    pub fn stabilizers(&mut self) -> Vec<(bool, Vec<u8>, Vec<u8>)> {
        let t: &RowTableau = self.engine();
        let bits = |r: usize, get: fn(&RowTableau, usize, usize) -> bool| -> Vec<u8> {
            (0..t.nq).map(|j| get(t, r, j) as u8).collect()
        };
        (t.nq..2 * t.nq)
            .map(|r| (t.signs[r] != 0, bits(r, RowTableau::get_x), bits(r, RowTableau::get_z)))
            .collect()
    }

    pub fn expectation(&mut self, px: Vec<u8>, pz: Vec<u8>) -> i8 {
        self.engine().expectation(&px, &pz)
    }

    // -> (outcome bit, random)
    pub fn measure_pauli(&mut self, px: Vec<u8>, pz: Vec<u8>, force: Option<bool>) -> (bool, bool) {
        self.engine().measure_pauli(&px, &pz, force)
    }
}

// row `dst` *= row `src` (2w words each, X part then Z part); the sign bit the product adds:
// Z^zd X^xs = (-1)^(zd . xs) X^xs Z^zd.
#[inline(always)]
pub fn inv_mul(dst: &mut [u64], src: &[u64], w: usize) -> u8 {
    let (dst, src) = (&mut dst[..2 * w], &src[..2 * w]);
    let mut cross = 0;
    for k in 0..w {
        cross ^= dst[w + k] & src[k];
    }
    for k in 0..2 * w {
        dst[k] ^= src[k];
    }
    parity(cross)
}

#[inline]
fn parity(x: u64) -> u8 {
    (x.count_ones() & 1) as u8
}

/// The inverse tableau, as stim's TableauSimulator keeps it: row 2q = U^-1 X_q U, row 2q + 1 = U^-1 Z_q U, each
/// i^e prod_j X_j^x Z_j^z. A fixed outcome is one row read (Z_a is fixed iff its row has no X part).
#[derive(Clone)]
pub struct Inv {
    n: usize,
    // words in half a row
    w: usize,
    // row r at `[r * 2w ..][.. 2w]`: its X part, then its Z part. A qubit's two rows are neighbours.
    xz: Vec<u64>,
    // power of i of each row
    e: Vec<u8>,
    // the measurement coins
    rng: Rng,
    // collapse: the measured row, and the rows that anticommute with it
    row: Vec<u64>,
    anti: Vec<u32>,
    // From SPARSE words a half row: `occ` (per word, its nonzero rows) and `nz` (per row, its nonzero words).
    occ: Vec<u64>,
    nz: Vec<u64>,
    ow: usize,
    mw: usize,
    // scratch: the rows a collapse visits, and the words the measured row has
    seen: Vec<u32>,
    ks: Vec<u32>,
}

/// Half-row words from which `Inv` keeps occupancy. Kept/swept time on a surface memory with leakage, one thread,
/// M4 Max (128 KB L1), Xeon 6542Y (48 KB L1): 5 words 1.15, 1.09; 6: 1.05, 0.93; 7: 0.95, 0.81; 8: 0.85, 0.65.
// One cut for every L1; a smaller L1 wants 6 words. Read the L1 size at load if that matters.
const SPARSE: usize = 7;

impl Inv {
    /// |0...0>; `coin` seeds the random outcomes.
    pub fn new(n: usize, coin: u64) -> Inv {
        Inv::sparse_from(n, coin, SPARSE)
    }

    /// The random outcomes from here on come from a stream seeded `coin`.
    pub fn seed(&mut self, coin: u64) {
        self.rng = Rng::new(coin);
    }

    // `new`, keeping the rows' occupancy from `sparse` words a half row (the tests lower it)
    fn sparse_from(n: usize, coin: u64, sparse: usize) -> Inv {
        let w = n.div_ceil(64).max(1);
        let (ow, mw) = if w >= sparse { ((2 * n).div_ceil(64), (2 * w).div_ceil(64)) } else { (0, 0) };
        let mut t = Inv {
            n,
            w,
            xz: vec![0; 4 * n * w],
            e: vec![0; 2 * n],
            rng: Rng::new(coin),
            row: vec![0; 2 * w],
            anti: Vec::new(),
            occ: vec![0; 2 * w * ow],
            nz: vec![0; 2 * n * mw],
            ow,
            mw,
            seen: Vec::new(),
            ks: Vec::new(),
        };
        t.reset_to_zero();
        t
    }

    pub fn n(&self) -> usize {
        self.n
    }

    /// Back to |0...0>. The coins go on from where they are.
    pub fn reset_to_zero(&mut self) {
        let w = self.w;
        self.xz.fill(0);
        self.e.fill(0);
        for q in 0..self.n {
            self.xz[q * 4 * w + (q >> 6)] = 1 << (q & 63);
            self.xz[q * 4 * w + 3 * w + (q >> 6)] = 1 << (q & 63);
        }
        if self.ow != 0 {
            self.occ.fill(0);
            self.nz.fill(0);
            // row 2q is X_q, row 2q + 1 is Z_q: one word each
            for r in 0..2 * self.n {
                self.flip_nz(r, w * (r & 1) + ((r / 2) >> 6));
            }
        }
    }

    #[inline(always)]
    fn flip_nz(&mut self, r: usize, k: usize) {
        self.nz[r * self.mw + (k >> 6)] ^= 1 << (k & 63);
        self.occ[k * self.ow + (r >> 6)] ^= 1 << (r & 63);
    }

    #[inline(always)]
    fn mark(&mut self, r: usize, k: usize) {
        // branch-free: a row's words turn to and from 0 too often to guess
        let at = r * self.mw + (k >> 6);
        let changed = ((self.xz[r * 2 * self.w + k] != 0) as u64) ^ ((self.nz[at] >> (k & 63)) & 1);
        self.nz[at] ^= changed << (k & 63);
        self.occ[k * self.ow + (r >> 6)] ^= changed << (r & 63);
    }

    // `inv_mul` over the words `src` has, occupancy kept.
    #[inline]
    fn mul_rows(&mut self, dst: usize, src: usize) -> u8 {
        debug_assert_ne!(dst, src, "a two-qubit gate on one qubit");
        let (w, mw) = (self.w, self.mw);
        let (d, s) = (dst * 2 * w, src * 2 * w);
        let mut cross = 0;
        for j in 0..mw {
            let mut m = self.nz[src * mw + j];
            while m != 0 {
                let k = j * 64 + m.trailing_zeros() as usize;
                m &= m - 1;
                let x = self.xz[s + k];
                // ascending: the X word k meets the destination's Z word k before that one moves
                if k < w {
                    cross ^= self.xz[d + w + k] & x;
                }
                self.xz[d + k] ^= x;
                self.mark(dst, k);
            }
        }
        parity(cross)
    }

    fn swap_rows(&mut self, r1: usize, r2: usize) {
        let w2 = 2 * self.w;
        let (lo, hi) = (r1.min(r2), r1.max(r2));
        let (a, b) = self.xz.split_at_mut(hi * w2);
        a[lo * w2..(lo + 1) * w2].swap_with_slice(&mut b[..w2]);
        self.e.swap(r1, r2);
        for j in 0..self.mw {
            let mut m = self.nz[r1 * self.mw + j] ^ self.nz[r2 * self.mw + j];
            while m != 0 {
                let k = j * 64 + m.trailing_zeros() as usize;
                m &= m - 1;
                self.flip_nz(r1, k);
                self.flip_nz(r2, k);
            }
        }
    }

    fn gate_sparse(&mut self, op: u8, a: usize, b: usize) {
        let (xa, za) = (2 * a, 2 * a + 1);
        let (xb, zb) = (2 * b, 2 * b + 1);
        match op {
            OP_H => self.swap_rows(xa, za),
            OP_S | OP_S_DAG => {
                let turn = if op == OP_S { 3 } else { 1 };
                let sign = self.mul_rows(xa, za);
                self.e[xa] = (self.e[xa] + self.e[za] + 2 * sign + turn) & 3;
            }
            OP_X => self.e[za] ^= 2,
            OP_Y => {
                self.e[xa] ^= 2;
                self.e[za] ^= 2;
            }
            OP_Z => self.e[xa] ^= 2,
            OP_CX => {
                let sign = self.mul_rows(xa, xb);
                self.e[xa] = (self.e[xa] + self.e[xb] + 2 * sign) & 3;
                let sign = self.mul_rows(zb, za);
                self.e[zb] = (self.e[zb] + self.e[za] + 2 * sign) & 3;
            }
            OP_CZ => {
                let sign = self.mul_rows(xa, zb);
                self.e[xa] = (self.e[xa] + self.e[zb] + 2 * sign) & 3;
                let sign = self.mul_rows(xb, za);
                self.e[xb] = (self.e[xb] + self.e[za] + 2 * sign) & 3;
            }
            OP_SWAP => {
                self.swap_rows(xa, xb);
                self.swap_rows(za, zb);
            }
            _ => {}
        }
    }

    // one gate, `w` a constant where the caller knows it: G after U is U^-1 (G^-1 Q G) U on every row
    #[inline(always)]
    fn gate_w(&mut self, w: usize, op: u8, a: usize, b: usize) {
        let e = &mut self.e;
        let (xa, za) = (2 * a, 2 * a + 1);
        match op {
            OP_H | OP_S | OP_S_DAG => {
                let (x, z) = self.xz[a * 4 * w..(a + 1) * 4 * w].split_at_mut(2 * w);
                if op == OP_H {
                    x.swap_with_slice(z);
                    e.swap(xa, za);
                } else {
                    // S^-1 X S = -Y = -i X Z, S X S^-1 = Y = i X Z
                    let turn = if op == OP_S { 3 } else { 1 };
                    e[xa] = (e[xa] + e[za] + 2 * inv_mul(x, z, w) + turn) & 3;
                }
            }
            OP_X => e[za] ^= 2,
            OP_Y => {
                e[xa] ^= 2;
                e[za] ^= 2;
            }
            OP_Z => e[xa] ^= 2,
            OP_CX | OP_CZ | OP_SWAP => {
                let (xb, zb) = (2 * b, 2 * b + 1);
                let (qa, qb) = planes_mut(&mut self.xz, a, b, 4 * w);
                match op {
                    // X_a -> X_a X_b, Z_b -> Z_a Z_b
                    OP_CX => {
                        e[xa] = (e[xa] + e[xb] + 2 * inv_mul(&mut qa[..2 * w], &qb[..2 * w], w)) & 3;
                        e[zb] = (e[zb] + e[za] + 2 * inv_mul(&mut qb[2 * w..], &qa[2 * w..], w)) & 3;
                    }
                    // X_a -> X_a Z_b, X_b -> X_b Z_a
                    OP_CZ => {
                        e[xa] = (e[xa] + e[zb] + 2 * inv_mul(&mut qa[..2 * w], &qb[2 * w..], w)) & 3;
                        e[xb] = (e[xb] + e[za] + 2 * inv_mul(&mut qb[..2 * w], &qa[2 * w..], w)) & 3;
                    }
                    _ => {
                        qa.swap_with_slice(qb);
                        e.swap(xa, xb);
                        e.swap(za, zb);
                    }
                }
            }
            _ => {}
        }
    }

    /// A stretch of gates `(opcode, a, b)`, `b` unused by a one-qubit gate.
    #[inline]
    pub fn run(&mut self, gates: impl Iterator<Item = (u8, usize, usize)>) {
        // the row width is a constant in the two loops that matter (up to 64 and up to 128 qubits)
        match self.w {
            1 => gates.for_each(|(op, a, b)| self.gate_w(1, op, a, b)),
            2 => gates.for_each(|(op, a, b)| self.gate_w(2, op, a, b)),
            w if self.ow == 0 => gates.for_each(|(op, a, b)| self.gate_w(w, op, a, b)),
            _ => gates.for_each(|(op, a, b)| self.gate_sparse(op, a, b)),
        }
    }

    #[inline]
    pub fn gate(&mut self, op: u8, a: usize, b: usize) {
        self.run(std::iter::once((op, a, b)));
    }

    /// A `Program`'s gates and measurements without noise, M and MR outcomes into `record`; conditioned gates need a 1.
    pub fn run_ops(&mut self, ops: &[[u32; 4]], record: &mut Vec<bool>) {
        for o in ops {
            let (a, b, c) = (o[1] as usize, o[2] as usize, o[3] as usize);
            match (kind(o), code(o)) {
                (K_GATE, g) => {
                    if c == 0 || record[c - 1] {
                        self.gate(g as u8, a, b)
                    }
                }
                (K_MEAS, M) => record.push(self.measure(a, None)),
                (K_MEAS, MR) => record.push(self.mr(a)),
                (K_MEAS, _) => self.reset(a),
                _ => {}
            }
        }
    }

    /// Row `r` (2q: U^-1 X_q U, 2q + 1: U^-1 Z_q U): its X part then its Z part, and its power of i.
    #[inline]
    pub fn row(&self, r: usize) -> (&[u64], u8) {
        (&self.xz[r * 2 * self.w..(r + 1) * 2 * self.w], self.e[r])
    }

    /// Measure Z on `a`: a fixed outcome is read off its row, a random one is `force` or a coin.
    #[inline(always)]
    pub fn measure(&mut self, a: usize, force: Option<bool>) -> bool {
        let (w, r) = (self.w, 2 * a + 1);
        let row = &self.xz[r * 2 * w..(r + 1) * 2 * w];
        if row[..w].iter().all(|&x| x == 0) {
            return self.e[r] & 2 != 0;
        }
        let bit = force.unwrap_or_else(|| self.rng.next_bool());
        self.row.copy_from_slice(row);
        self.anti.clear();
        self.anti.push(2 * a as u32);
        self.collapse(self.e[r], bit);
        bit
    }

    /// Measure, then flip a 1 back to 0.
    #[inline(always)]
    pub fn mr(&mut self, a: usize) -> bool {
        let bit = self.measure(a, None);
        self.e[2 * a + 1] ^= (bit as u8) << 1;
        bit
    }

    /// Collapse (a coin when random), then flip a 1 to 0.
    #[inline(always)]
    pub fn reset(&mut self, a: usize) {
        self.mr(a);
    }

    // `self.row` = U^-1 P U (Y = i X Z), its power of i returned; `self.anti` = the rows that anticommute with it.
    fn pull(&mut self, px: &[u8], pz: &[u8]) -> u8 {
        let w = self.w;
        self.row.fill(0);
        self.anti.clear();
        let mut e = 0;
        for q in 0..self.n {
            let (x, z) = (px[q] != 0, pz[q] != 0);
            e += (x && z) as u8;
            // X on q: its X row goes in, and its Z row anticommutes; Z likewise
            for (on, r) in [(x, 2 * q), (z, 2 * q + 1)] {
                if on {
                    e = (e + self.e[r] + 2 * inv_mul(&mut self.row, &self.xz[r * 2 * w..], w)) & 3;
                    self.anti.push(r as u32 ^ 1);
                }
            }
        }
        e & 3
    }

    /// <P> in {-1, 0, +1}: 0 when the outcome of P would be a coin.
    pub fn expectation(&mut self, px: &[u8], pz: &[u8]) -> i8 {
        let e = self.pull(px, pz);
        if self.row[..self.w].iter().any(|&x| x != 0) {
            0
        } else if e & 2 != 0 {
            -1
        } else {
            1
        }
    }

    /// Measures the Hermitian Pauli P -> (bit, random); `force` pins a random outcome without a coin.
    pub fn measure_pauli(&mut self, px: &[u8], pz: &[u8], force: Option<bool>) -> (bool, bool) {
        let e = self.pull(px, pz);
        if self.row[..self.w].iter().all(|&x| x == 0) {
            return (e & 2 != 0, false);
        }
        let bit = force.unwrap_or_else(|| self.rng.next_bool());
        self.collapse(e, bit);
        (bit, true)
    }

    /// (sign, x, z) of generator k = U Z_k U^-1: its letter on j anticommutes with Z_j (X_j) iff
    /// U^-1 Z_j U (U^-1 X_j U) has an X on k; its sign makes U^-1 g U = +Z_k. O(n^2 w).
    pub fn stabilizers(&mut self) -> Vec<(bool, Vec<u8>, Vec<u8>)> {
        let (n, w) = (self.n, self.w);
        let mut out = Vec::with_capacity(n);
        for k in 0..n {
            let bit = |r: usize| ((self.xz[r * 2 * w + (k >> 6)] >> (k & 63)) & 1) as u8;
            let x: Vec<u8> = (0..n).map(|j| bit(2 * j + 1)).collect();
            let z: Vec<u8> = (0..n).map(|j| bit(2 * j)).collect();
            let e = self.pull(&x, &z);
            debug_assert!(self.row[..w].iter().all(|&v| v == 0), "generator {k} maps to a Z-type row");
            out.push((e & 2 != 0, x, z));
        }
        out
    }

    #[inline(never)]
    fn collapse(&mut self, e: u8, bit: bool) {
        match self.w {
            1 => self.collapse_w(1, e, bit),
            2 => self.collapse_w(2, e, bit),
            w if self.ow == 0 => self.collapse_w(w, e, bit),
            _ => self.collapse_sparse(e, bit),
        }
    }

    // The state after `self.row` (power of i `e`, X part not empty) was measured with outcome `bit`;
    // `self.anti` lists the rows that anticommute. With p the first qubit of the X part,
    // W = H_p S_p^s prod CZ(p, j) prod CX(p -> i) takes the row to +-Z_p and the state to U W^-1 X_p^c |0...0>:
    // per row CX adds no sign, CZ(p, j) gives (-1)^(x_p x_j), S gives i^x_p, H gives (-1)^(x_p z_p).
    // A row without X on p only moves bit p. Every row is scanned for bit p; columns would cost a write per gate.
    #[inline(always)]
    fn collapse_w(&mut self, w: usize, e: u8, bit: bool) {
        let (a, b) = self.row.split_at_mut(w);
        let (a, b) = (&mut a[..w], &mut b[..w]);
        // a row with no X part is a fixed outcome: the callers looked, and there is nothing to do
        let Some((pw, pb)) = a.iter().enumerate().find(|(_, &x)| x != 0).map(|(k, &x)| (k, x.trailing_zeros())) else { return };
        let pm = 1u64 << pb;
        // the measured row itself, through W: Z on p after the CXs means it is +-Y there
        a[pw] &= !pm;
        let s = ((b[pw] >> pb) as u8 & 1) ^ parity(a.iter().zip(b.iter()).fold(0, |acc, (x, z)| acc ^ (x & z)));
        b[pw] &= !pm;
        // it lands on (-1)^((e + s) / 2) Z_p; X_p^c makes that (-1)^bit
        let c = (((e + s) >> 1) & 1) ^ bit as u8;
        // rows without X on p that anticommute: named before the sweep moves bit p
        self.anti.retain(|&r| self.xz[r as usize * 2 * w + pw] & pm == 0);
        for (row, er) in self.xz.chunks_exact_mut(2 * w).zip(&mut self.e) {
            if row[pw] & pm == 0 {
                row[w + pw] &= !pm;
                continue;
            }
            let zp = (row[w + pw] >> pb) as u8 & 1;
            let (mut za, mut xb) = (0, 0);
            for k in 0..w {
                za ^= row[w + k] & a[k];
                row[k] ^= a[k];
                xb ^= row[k] & b[k];
                row[w + k] ^= b[k];
            }
            let q = parity(xb);
            // z_p after the CXs, the CZs and S
            let zp = zp ^ parity(za) ^ q ^ s;
            *er = (*er + 2 * q + s + 2 * zp + 2 * c) & 3;
            // H swaps the two bits on p: x_p was 1
            row[pw] = (row[pw] & !pm) | ((zp as u64) << pb);
            row[w + pw] |= pm;
        }
        for &r in &self.anti {
            self.xz[r as usize * 2 * w + pw] |= pm;
        }
    }

    // `collapse_w` over the rows holding bit p's word; the others keep it clear.
    fn collapse_sparse(&mut self, e: u8, bit: bool) {
        let (w, ow) = (self.w, self.ow);
        let (a, b) = self.row.split_at_mut(w);
        let Some((pw, pb)) = a.iter().enumerate().find(|(_, &x)| x != 0).map(|(k, &x)| (k, x.trailing_zeros())) else { return };
        let pm = 1u64 << pb;
        a[pw] &= !pm;
        let s = ((b[pw] >> pb) as u8 & 1) ^ parity(a.iter().zip(b.iter()).fold(0, |acc, (x, z)| acc ^ (x & z)));
        b[pw] &= !pm;
        let c = (((e + s) >> 1) & 1) ^ bit as u8;
        self.ks.clear();
        self.ks.extend((0..w as u32).filter(|&k| (a[k as usize] | b[k as usize]) != 0));
        self.anti.retain(|&r| self.xz[r as usize * 2 * w + pw] & pm == 0);
        self.seen.clear();
        for j in 0..ow {
            let mut m = self.occ[pw * ow + j] | self.occ[(w + pw) * ow + j];
            while m != 0 {
                self.seen.push((j * 64) as u32 + m.trailing_zeros());
                m &= m - 1;
            }
        }
        for i in 0..self.seen.len() {
            let r = self.seen[i] as usize;
            let at = r * 2 * w;
            if self.xz[at + pw] & pm == 0 {
                if self.xz[at + w + pw] & pm != 0 {
                    self.xz[at + w + pw] &= !pm;
                    self.mark(r, w + pw);
                }
                continue;
            }
            let zp = (self.xz[at + w + pw] >> pb) as u8 & 1;
            let (mut za, mut xb) = (0, 0);
            for i in 0..self.ks.len() {
                let k = self.ks[i] as usize;
                let (x, z) = (self.row[k], self.row[w + k]);
                za ^= self.xz[at + w + k] & x;
                self.xz[at + k] ^= x;
                xb ^= self.xz[at + k] & z;
                self.xz[at + w + k] ^= z;
                self.mark(r, k);
                self.mark(r, w + k);
            }
            let q = parity(xb);
            let zp = zp ^ parity(za) ^ q ^ s;
            self.e[r] = (self.e[r] + 2 * q + s + 2 * zp + 2 * c) & 3;
            self.xz[at + pw] = (self.xz[at + pw] & !pm) | ((zp as u64) << pb);
            self.xz[at + w + pw] |= pm;
            self.mark(r, pw);
            self.mark(r, w + pw);
        }
        for i in 0..self.anti.len() {
            let r = self.anti[i] as usize;
            self.xz[r * 2 * w + pw] |= pm;
            self.mark(r, pw);
        }
    }

    /// Every row's word occupancy as its words say (a test's check of the sparse rows).
    #[cfg(test)]
    fn occupancy_holds(&self) -> bool {
        let w = self.w;
        self.ow == 0
            || (0..2 * self.n).all(|r| {
                (0..2 * w).all(|k| {
                    let on = self.xz[r * 2 * w + k] != 0;
                    on == ((self.nz[r * self.mw + (k >> 6)] >> (k & 63)) & 1 == 1) && on == ((self.occ[k * self.ow + (r >> 6)] >> (r & 63)) & 1 == 1)
                })
            })
    }
}

#[cfg(test)]
mod tests {
    use super::{ColTableau, Inv, PauliScan, RowTableau, OP_CX, OP_CZ, OP_H, OP_S, OP_S_DAG, OP_SWAP, OP_X, OP_Y, OP_Z, SPARSE};
    use crate::program::{op, K_GATE, K_MEAS, K_NOISE, M, MR, R};
    use crate::rng::Rng;

    // scalar power of i in (x1,z1)*(x2,z2); I=(0,0) X=(1,0) Z=(0,1) Y=(1,1).
    fn g(x1: bool, z1: bool, x2: bool, z2: bool) -> i32 {
        match (x1, z1) {
            (false, false) => 0,
            (true, false) => (z2 as i32) * (2 * (x2 as i32) - 1),
            (false, true) => (x2 as i32) * (1 - 2 * (z2 as i32)),
            (true, true) => (z2 as i32) - (x2 as i32),
        }
    }

    fn xorshift(seed: u64) -> impl FnMut() -> u64 {
        let mut st = seed;

        move || {
            st ^= st << 13;
            st ^= st >> 7;
            st ^= st << 17;
            st
        }
    }

    fn ref_anti(t: &RowTableau, r: usize, px: &[u8], pz: &[u8]) -> bool {
        let mut sp = 0u8;
        for j in 0..t.nq {
            sp ^= (px[j] & t.get_z(r, j) as u8) ^ (pz[j] & t.get_x(r, j) as u8);
        }

        sp & 1 == 1
    }

    fn ref_expect(t: &RowTableau, px: &[u8], pz: &[u8]) -> i8 {
        let n = t.nq;
        if (n..2 * n).any(|k| ref_anti(t, k, px, pz)) {
            return 0;
        }

        let mut sx = vec![false; n];
        let mut sz = vec![false; n];
        let mut ssign: i64 = 0;
        for k in (0..n).filter(|&k| ref_anti(t, k, px, pz)) {
            let st = n + k;
            let mut sum: i64 = 2 * ssign + 2 * (t.signs[st] as i64);
            for j in 0..n {
                sum += g(t.get_x(st, j), t.get_z(st, j), sx[j], sz[j]) as i64;
                sx[j] ^= t.get_x(st, j);
                sz[j] ^= t.get_z(st, j);
            }
            ssign = (sum.rem_euclid(4) != 0) as i64;
        }

        1 - 2 * ssign as i8
    }

    fn rand_pauli(nq: usize, wt: usize, rand: &mut impl FnMut() -> u64) -> (Vec<u8>, Vec<u8>) {
        let mut px = vec![0u8; nq];
        let mut pz = vec![0u8; nq];
        let mut placed = 0;
        while placed < wt {
            let j = (rand() % nq as u64) as usize;
            if px[j] == 0 && pz[j] == 0 {
                let k = rand() % 3;
                px[j] = (k != 1) as u8;
                pz[j] = (k != 0) as u8;
                placed += 1;
            }
        }

        (px, pz)
    }

    fn group_pauli(t: &RowTableau, k: usize, rand: &mut impl FnMut() -> u64) -> (Vec<u8>, Vec<u8>) {
        let n = t.nq;
        let mut px = vec![0u8; n];
        let mut pz = vec![0u8; n];
        for _ in 0..k {
            let r = n + (rand() % n as u64) as usize;
            for j in 0..n {
                px[j] ^= t.get_x(r, j) as u8;
                pz[j] ^= t.get_z(r, j) as u8;
            }
        }

        (px, pz)
    }

    #[test]
    fn reset_now_is_the_row_engines_reset() {
        for (n, seed) in [(1usize, 1u64), (2, 2), (5, 3), (31, 4), (32, 5), (33, 6), (64, 7), (65, 8), (97, 9), (130, 10)] {
            let mut rand = xorshift(seed.wrapping_mul(0x9E37_79B9_7F4A_7C15) | 1);
            let (mut fast, mut slow) = (ColTableau::new(n, Some(seed)), ColTableau::new(n, Some(seed)));
            let (mut coins, mut fixed) = (0, 0);
            for step in 0..40 * n + 40 {
                let (a, b) = ((rand() % n as u64) as usize, (rand() % n as u64) as usize);
                let op = [OP_H, OP_S, OP_X, OP_Z, OP_CX, OP_CZ][(rand() % 6) as usize];
                if op < OP_CX || a != b {
                    fast.gate(op, a, b);
                    slow.gate(op, a, b);
                }
                if rand() % 4 != 0 {
                    continue;
                }
                let q = (rand() % n as u64) as usize;
                if rand() % 8 == 0 {
                    fast.defer_meas(q, 0);
                    slow.defer_meas(q, 0);
                }
                let before = slow.inner.rng.clone().next_u64();
                fast.reset_now(q);
                slow.reset(q);
                if slow.inner.rng.clone().next_u64() == before { fixed += 1 } else { coins += 1 };
                assert_eq!(fast.record(), slow.record(), "n = {n}, step {step}");
                let (mut f, mut s) = (fast.clone(), slow.clone());
                f.to_row();
                s.to_row();
                let live = 2 * n * f.w;
                assert_eq!((&f.inner.xs[..live], &f.inner.zs[..live]), (&s.inner.xs[..live], &s.inner.zs[..live]), "n = {n}, step {step}");
                assert_eq!(f.inner.signs[..2 * n], s.inner.signs[..2 * n], "n = {n}, step {step}");
                assert_eq!(fast.inner.rng.clone().next_u64(), slow.inner.rng.clone().next_u64(), "n = {n}, step {step}");
                assert_eq!(fast.expectation(vec![0; n], (0..n).map(|j| (j == q) as u8).collect()), 1, "qubit {q} is |0>");
            }
            assert!(coins.min(fixed) > if n == 1 { 0 } else { 5 }, "n = {n}: {coins} coins, {fixed} fixed");
        }
    }

    #[test]
    fn a_flush_is_the_row_engine_one_by_one() {
        for (n, seed) in [(1usize, 11u64), (2, 12), (7, 13), (32, 14), (33, 15), (64, 16), (65, 17), (97, 18), (130, 19)] {
            let mut rand = xorshift(seed.wrapping_mul(0x9E37_79B9_7F4A_7C15) | 1);
            let (mut fast, mut slow) = (ColTableau::new(n, Some(seed)), ColTableau::new(n, Some(seed)));
            let (mut fixed, mut coins) = (0, 0);
            for step in 0..60 {
                for _ in 0..(rand() % (n as u64 / 4 + 2)) {
                    let (a, b) = ((rand() % n as u64) as usize, (rand() % n as u64) as usize);
                    let op = [OP_H, OP_S, OP_X, OP_Z, OP_CX, OP_CZ][(rand() % 6) as usize];
                    if op < OP_CX || a != b {
                        fast.gate(op, a, b);
                        slow.gate(op, a, b);
                    }
                }
                for _ in 0..1 + rand() % 6 {
                    let (q, kind) = ((rand() % n as u64) as usize, (rand() % 3) as u8);
                    fast.defer_meas(q, kind);
                    slow.to_row();
                    let before = slow.inner.rng.clone().next_u64();
                    match kind {
                        0 => {
                            slow.inner.measure(q, None);
                        }
                        1 => {
                            slow.inner.mr(q);
                        }
                        _ => slow.inner.reset(q),
                    }
                    if slow.inner.rng.clone().next_u64() == before { fixed += 1 } else { coins += 1 };
                }
                fast.flush_pending();
                assert_eq!(fast.record(), slow.record(), "n = {n}, step {step}");
                let live = 2 * n * fast.w;
                assert_eq!((&fast.inner.xs[..live], &fast.inner.zs[..live]), (&slow.inner.xs[..live], &slow.inner.zs[..live]), "n = {n}, step {step}");
                assert_eq!(fast.inner.signs[..2 * n], slow.inner.signs[..2 * n], "n = {n}, step {step}");
                assert_eq!(fast.inner.rng.clone().next_u64(), slow.inner.rng.clone().next_u64(), "n = {n}, step {step}");
            }
            assert!(fixed > 3 && coins > 3, "n = {n}: {fixed} fixed outcomes, {coins} coins");
        }
    }

    #[test]
    fn deferred_measurements_flush_in_order() {
        for x_basis in [false, true] {
            let turn = |t: &mut ColTableau| {
                if x_basis {
                    t.gate(OP_H, 0, 0);
                    t.gate(OP_H, 1, 1);
                }
            };
            let mut t = ColTableau::new(2, Some(5));
            t.gate(OP_X, 0, 0);
            turn(&mut t);
            for round in 0..3 {
                turn(&mut t);
                t.defer_meas(0, 1);
                t.defer_meas(1, 0);
                t.defer_meas(1, 2);
                t.defer_meas(0, 0);
                assert_eq!(t.pend.len(), 4);
                t.gate(OP_CX, 0, 1);
                assert!(t.pend.is_empty() && t.pend.capacity() >= 4 && !t.pmask[0] && !t.pmask[1]);
                assert_eq!(t.record(), [round == 0, false, false], "round {round}, x_basis = {x_basis}");
                t.clear_record();
                turn(&mut t);
            }
        }
    }

    #[test]
    fn scan_row_matches_scalar() {
        let mut rand = xorshift(0x2545_F491_4F6C_DD1D);
        for &nq in &[1usize, 63, 64, 65, 100, 127, 128, 129] {
            let mut t = RowTableau::new(nq, Some(7));
            for i in 0..t.xs.len() {
                t.xs[i] = rand();
                t.zs[i] = rand();
            }
            for &wt in [0usize, 1, 2, nq / 2, nq].iter().filter(|&&wt| wt <= nq) {
                let (px, pz) = rand_pauli(nq, wt, &mut rand);
                let sp = PauliScan::sparse(&px, &pz, nq);
                let pk = PauliScan::packed(&px, &pz, nq, t.w);
                for r in 0..2 * nq + 1 {
                    let want = ref_anti(&t, r, &px, &pz);
                    assert_eq!(t.scan_row(r, &sp), want, "sparse nq={nq} wt={wt} r={r}");
                    assert_eq!(t.scan_row(r, &pk), want, "packed nq={nq} wt={wt} r={r}");
                }
            }
        }
    }

    #[test]
    fn expectation_matches_scalar() {
        let mut rand = xorshift(0x9E37_79B9_7F4A_7C15);
        for &nq in &[1usize, 63, 64, 65, 100, 127, 128, 129] {
            let mut t = ColTableau::new(nq, Some(11));
            for _ in 0..3 * nq {
                let a = (rand() % nq as u64) as usize;
                let op = (rand() % 8) as u8;
                if (op == OP_CX || op == OP_CZ) && nq > 1 {
                    let b = (a + 1 + (rand() % (nq as u64 - 1)) as usize) % nq;
                    t.gate(op, a, b);
                } else if op != OP_CX && op != OP_CZ {
                    t.gate(op, a, a);
                }
            }
            for _ in 0..nq / 4 {
                t.measure((rand() % nq as u64) as usize, None);
            }
            t.to_row();
            for &wt in [0usize, 1, 2, nq / 2, nq].iter().filter(|&&wt| wt <= nq) {
                let (px, pz) = rand_pauli(nq, wt, &mut rand);
                let want = ref_expect(&t.inner, &px, &pz);
                assert_eq!(t.inner.expectation(&px, &pz), want, "random nq={nq} wt={wt}");
            }

            for &k in &[1usize, 2, nq / 2, nq] {
                let (px, pz) = group_pauli(&t.inner, k.max(1), &mut rand);
                let want = ref_expect(&t.inner, &px, &pz);
                assert_ne!(want, 0, "in-group Pauli must be +-1, nq={nq} k={k}");
                assert_eq!(t.inner.expectation(&px, &pz), want, "in-group nq={nq} k={k}");
            }

            let mut d = ColTableau::new(nq, Some(29));
            for _ in 0..2 * nq {
                let a = (rand() % nq as u64) as usize;
                d.gate([OP_X, OP_Z, OP_S][(rand() % 3) as usize], a, a);
            }
            d.to_row();
            for &k in &[1usize, 2] {
                let (px, pz) = group_pauli(&d.inner, k, &mut rand);
                let want = ref_expect(&d.inner, &px, &pz);
                assert_ne!(want, 0, "in-group Pauli must be +-1, nq={nq} k={k}");
                assert_eq!(d.inner.expectation(&px, &pz), want, "diagonal nq={nq} k={k}");
            }
        }
    }

    #[test]
    fn inv_is_the_forward_tableau() {
        for (n, seed, sparse) in [(1usize, 1u64, SPARSE), (2, 2, SPARSE), (5, 3, SPARSE), (17, 4, SPARSE), (64, 5, SPARSE), (65, 6, SPARSE), (130, 7, SPARSE), (130, 8, 1), (200, 9, 3), (450, 10, SPARSE), (650, 11, SPARSE)] {
            let mut rng = Rng::new(seed);
            let (mut old, mut new, mut rec) = (ColTableau::new(n, Some(seed ^ 99)), Inv::sparse_from(n, seed ^ 99, sparse), Vec::new());
            let mut pick = |k: usize| (rng.next_u64() % k as u64) as usize;
            let mut gates_only = true;
            for step in 0..40 * n + 200 {
                let (a, kind) = (pick(n), pick(100));
                let b = (a + 1 + pick(n.max(2) - 1)) % n;
                let what = format!("n {n} step {step} kind {kind} on {a}, {b}");
                if kind >= 55 {
                    if gates_only {
                        assert_eq!(old.stabilizers(), new.stabilizers(), "{what}: gates alone, the same generators");
                    }
                    gates_only = false;
                }
                match kind {
                    0..=54 => {
                        let op = [OP_H, OP_S, OP_S_DAG, OP_X, OP_Y, OP_Z, OP_CX, OP_CZ, OP_SWAP][pick(9)];
                        if op < OP_CX || a != b {
                            old.gate(op, a, b);
                            new.gate(op, a, b);
                        }
                    }
                    55..=64 => {
                        rec.push(new.measure(a, None));
                        assert_eq!(old.measure(a, None), rec[rec.len() - 1], "{what}");
                    }
                    65..=69 => {
                        let f = Some(pick(2) == 1);
                        rec.push(new.measure(a, f));
                        assert_eq!(old.measure(a, f), rec[rec.len() - 1], "{what}");
                    }
                    70..=79 => {
                        rec.push(new.mr(a));
                        assert_eq!(old.mr(a), rec[rec.len() - 1], "{what}");
                    }
                    80..=84 => {
                        old.reset(a);
                        new.reset(a);
                    }
                    _ => {
                        let (mut px, mut pz) = (vec![0u8; n], vec![0u8; n]);
                        for _ in 0..1 + pick(3) {
                            let (q, letter) = (pick(n), 1 + pick(3));
                            (px[q], pz[q]) = ((letter & 1) as u8, (letter >> 1) as u8);
                        }
                        match kind {
                            85..=91 => assert_eq!(old.expectation(px.clone(), pz.clone()), new.expectation(&px, &pz), "{what}"),
                            92..=95 => assert_eq!(old.measure_pauli(px.clone(), pz.clone(), None), new.measure_pauli(&px, &pz, None), "{what}"),
                            _ => {
                                let f = Some(pick(2) == 1);
                                assert_eq!(old.measure_pauli(px.clone(), pz.clone(), f), new.measure_pauli(&px, &pz, f), "{what}");
                            }
                        }
                    }
                }
                assert_eq!(old.record(), rec, "{what}");
                assert!(step % 7 != 0 || new.occupancy_holds(), "{what}: the sparse rows' occupancy");
            }
            for q in 0..n {
                for letter in 1..4u8 {
                    let (mut px, mut pz) = (vec![0u8; n], vec![0u8; n]);
                    (px[q], pz[q]) = (letter & 1, letter >> 1);
                    assert_eq!(old.expectation(px.clone(), pz.clone()), new.expectation(&px, &pz), "n {n} qubit {q} letter {letter}");
                }
            }
            let sign = |s: bool| if s { -1 } else { 1 };
            for (s, px, pz) in old.stabilizers() {
                assert_eq!(new.expectation(&px, &pz), sign(s), "n {n}: a generator of the forward state");
            }
            for (s, px, pz) in new.stabilizers() {
                assert_eq!(old.expectation(px.clone(), pz.clone()), sign(s), "n {n}: a generator of the inverse state");
            }
            assert_eq!(old.inner.rng.next_u64(), new.rng.next_u64(), "n {n}: the same coins taken");
        }
    }

    #[test]
    fn transpose64_is_the_transpose() {
        let mut rng = Rng::new(9);
        for _ in 0..200 {
            let a: [u64; 64] = std::array::from_fn(|_| rng.next_u64());
            let mut t = a;
            super::transpose64(&mut t);
            assert!((0..64).all(|i| (0..64).all(|j| (t[j] >> i & 1) == (a[i] >> j & 1))));
        }
    }

    #[test]
    fn run_ops_is_the_calls_one_by_one() {
        for x_basis in [false, true] {
            let (h, g) = (op(K_GATE, OP_H as u32, 0, u32::MAX, 0), |c: u8, a: u32, b: u32, when: u32| op(K_GATE, c as u32, a, b, when));
            let turn: Vec<[u32; 4]> = if x_basis { vec![h, op(K_GATE, OP_H as u32, 1, u32::MAX, 0)] } else { vec![] };
            let mut ops = vec![h, g(OP_CX, 0, 1, 0), op(K_NOISE, 0, 0, u32::MAX, 0)];
            ops.extend(&turn);
            ops.extend([op(K_MEAS, M, 0, 0, 0), op(K_MEAS, MR, 1, 0, 0), g(OP_X, 2, u32::MAX, 1), op(K_MEAS, M, 2, 0, 0), op(K_MEAS, R, 0, 0, 0), op(K_MEAS, M, 0, 0, 0)]);
            let (mut ones, mut zeros) = (0, 0);
            for seed in 0..64 {
                let mut r = Vec::new();
                Inv::new(3, seed).run_ops(&ops, &mut r);
                assert_eq!((r.len(), r[0], r[2], r[3]), (4, r[1], r[0], false), "seed {seed}, x_basis {x_basis}: {r:?}");
                if r[0] { ones += 1 } else { zeros += 1 }
                let mut f = ColTableau::new(3, Some(seed));
                f.gate(OP_H, 0, 0);
                f.gate(OP_CX, 0, 1);
                if x_basis {
                    f.gate(OP_H, 0, 0);
                    f.gate(OP_H, 1, 1);
                }
                f.measure(0, None);
                f.mr(1);
                if f.record()[0] {
                    f.gate(OP_X, 2, 0);
                }
                f.measure(2, None);
                f.reset(0);
                f.measure(0, None);
                assert_eq!(f.record(), r, "seed {seed}");
            }
            assert!(ones > 10 && zeros > 10, "{ones} ones, {zeros} zeros");
        }
    }
}
