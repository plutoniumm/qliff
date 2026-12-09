//! `Shot::run` as one CubeCL kernel, a thread a shot, rule for rule as run.rs (a function here is the one of the same name
//! there). The coins are splitmix64 on two u32 halves, the CPU's streams to the bit: in f64 (CUDA) a shot is the CPU's,
//! f32 (Metal) keeps the law. Past about 100 qubits a many-core CPU wins, as a gate moves 4 rows of a shot through memory;
//! a tableau in shared memory, a warp a shot, is the upgrade.
// the if-else form CubeCL wants: a runtime variable set first, then on each side
#![allow(unused_assignments)]
use cubecl::prelude::*;

// the program blob `u` (u32): its header slots (gpu.rs `blob` writes it)
pub const H_N: usize = 0;
pub const H_W: usize = 1;
pub const H_NEV: usize = 2;
pub const H_EV: usize = 3;
pub const H_GATE: usize = 4;
// 5: free
pub const H_J: usize = 6;
pub const H_OF: usize = 7;
pub const H_NLK: usize = 8;
pub const H_LK: usize = 9;
pub const H_TF: usize = 10;
pub const H_TPTR: usize = 11;
pub const H_BPTR: usize = 12;
pub const H_BOPS: usize = 13;
pub const H_RECRO: usize = 14;
pub const H_XTPTR: usize = 15;
pub const H_XT: usize = 16;
pub const H_XTALK: usize = 17;
pub const H_NRO: usize = 18;
pub const H_NRS: usize = 19;
pub const H_RECMOD: usize = 20;
pub const H_NRECMOD: usize = 21;
pub const H_SITEMOD: usize = 22;
pub const H_NSITEMOD: usize = 23;
pub const H_MODPTR: usize = 24;
pub const H_FACCH: usize = 25;
pub const H_FACPTR: usize = 26;
pub const H_MODFIRE: usize = 27;
pub const H_NMODFIRE: usize = 28;
pub const H_LEAKMOD: usize = 29;
pub const H_NLEAKMOD: usize = 30;
pub const H_KICK: usize = 31;
pub const H_NKICK: usize = 32;
pub const H_KPAIR: usize = 33;
pub const H_NKPAIR: usize = 34;
pub const H_HOPTO: usize = 35;
pub const H_NHOPTO: usize = 36;
pub const H_NLEAKQ: usize = 37;
pub const H_NCLS: usize = 38;
pub const H_NPICK: usize = 39;
pub const H_MATPTR: usize = 40;
pub const H_STATES: usize = 41;
pub const H_SHOWN: usize = 42;
pub const H_NCH: usize = 43;
pub const H_DETPTR: usize = 44;
pub const H_DETREC: usize = 45;
pub const H_NDET: usize = 46;
pub const H_OBSPTR: usize = 47;
pub const H_OBSREC: usize = 48;
pub const H_NOBS: usize = 49;
pub const H_QUIET: usize = 50;
pub const H_NREC: usize = 51;
pub const H_OPC: usize = 52;
pub const H_FLAGS: usize = 53;
pub const H_NLS: usize = 54;
pub const H_NHOP: usize = 55;
pub const H_NMCLEAR: usize = 56;
// offsets into the number blob `f`
pub const H_F_TAB: usize = 57;
pub const H_F_BW: usize = 58;
pub const H_F_RECROW: usize = 59;
pub const H_F_FAC: usize = 60;
pub const H_F_LRATE: usize = 61;
pub const H_F_LQ: usize = 62;
pub const H_F_HOP: usize = 63;
pub const H_F_PICK: usize = 64;
pub const H_F_MCLEAR: usize = 65;
pub const H_F_MATS: usize = 66;
pub const H_F_INIT: usize = 67;
// 68: free
pub const H_F_LS: usize = 69;
pub const H_F_MISC: usize = 70;
pub const HEAD: usize = 72;

pub const F_XT: u32 = 1;
pub const F_RECMOD: u32 = 4;
pub const F_PICK: u32 = 8;

// the launch blob `inp` (u32)
pub const I_S: usize = 0;
/// Per shot the number its streams are keyed by.
pub const I_SEED: usize = 1;
pub const I_KEYS: usize = 32;
pub const I_FPTR: usize = 2;
pub const I_FAULTS: usize = 3;
pub const I_PPTR: usize = 4;
pub const I_PINS: usize = 5;
pub const I_GIVEN: usize = 6;
pub const I_NG: usize = 7;
pub const I_GIDS: usize = 8;
pub const I_MODE: usize = 9;
pub const I_CAP: usize = 10;
pub const I_XZ: usize = 11;
pub const I_E: usize = 12;
pub const I_REC: usize = 13;
pub const I_SEEN: usize = 14;
pub const I_LOST: usize = 15;
pub const I_Q: usize = 16;
pub const I_CH: usize = 17;
pub const I_ARM: usize = 18;
pub const I_ROW: usize = 19;
pub const I_OREC: usize = 20;
pub const I_ODET: usize = 21;
pub const I_OOBS: usize = 22;
pub const I_OLOST: usize = 23;
pub const I_OSTAT: usize = 24;
pub const I_NJOB: usize = 25;
pub const I_WORDS: usize = 26;
/// I_KEYS .. I_KEYS + 6: three (hi, lo) bases
pub const IHEAD: usize = 40;
// the launch header's slots must not overlap
const _: () = assert!(I_WORDS < I_KEYS && I_KEYS + 6 <= IHEAD);

/// Mode bits: a replay pins every site, `M_PINS` the leak candidates too, `M_CRN` common random numbers.
pub const M_REPLAY: u32 = 1;
pub const M_PINS: u32 = 4;
pub const M_CRN: u32 = 16;

// a thread's registers `r`
const SHOT: usize = 0;
/// the step between two words of the shot's slice: 32 in global tiles, its block's shots in shared memory
const STRIDE: usize = 1;
const CH: usize = 2;
const NH: usize = 4;
const KH: usize = 6;
const KL: usize = 7;
const MODE: usize = 8;
const NLEAK: usize = 9;
const NREC: usize = 10;
const NRAW: usize = 11;
const FI: usize = 12;
const FE: usize = 13;
const PI: usize = 14;
const PE: usize = 15;
const NEXT: usize = 16;
const NEXTEV: usize = 17;
const HIT: usize = 18;
const HITEV: usize = 19;
const NARM: usize = 20;
const FAIL: usize = 21;
const OH: usize = 22;
const OL: usize = 23;
const WW: usize = 24;
const OXZ: usize = 25;
const OE: usize = 26;
const OREC: usize = 27;
const OSEEN: usize = 28;
const OLOST: usize = 29;
const OQ: usize = 30;
const OCH: usize = 31;
const OARM: usize = 32;
const CAP: usize = 33;
const NQ: usize = 34;
const DUE: usize = 35;
const DUEG: usize = 36;
const DUEL: usize = 37;
// work a step leaves for the loop's one site of each (NONE: none): a gate, a fired branch on (PA, PB), a leak candidate
const PG: usize = 38;
const PGF: usize = 39;
const PAP: usize = 40;
const PA: usize = 41;
const PB: usize = 42;
const PCA: usize = 43;
const REGS: usize = 48;

const NONE: u32 = u32::MAX;
const G_H: u32 = 0;
const G_S: u32 = 1;
const G_SD: u32 = 2;
const G_X: u32 = 3;
const G_Y: u32 = 4;
const G_Z: u32 = 5;
const G_CX: u32 = 6;
const G_CZ: u32 = 7;
const G_SWAP: u32 = 8;
const G_RESET: u32 = 9;
const C_M: u32 = 0;
const C_MR: u32 = 1;
const C_R: u32 = 2;
const L_PAIR_B: u32 = 0;
const L_PAIR_A: u32 = 1;
const L_ON_ONE: u32 = 2;
const L_LOSS: u32 = 4;
const L_UNSEEN: u32 = 5;
const L_LOSS_ONE: u32 = 6;
const L_LOSS_EXACT: u32 = 7;
const L_FLAG: u32 = 8;
const L_MISS: u32 = 9;

// splitmix64 (qliff_core::rng) on (hi, lo) halves
const GH: u32 = 0x9E37_79B9;
const GL: u32 = 0x7F4A_7C15;

#[cube]
fn ix(r: &Array<u32>, i: u32) -> usize {
    (i * r[STRIDE]) as usize
}

#[cube]
fn fin(r: &mut Array<u32>, hi: u32, lo: u32) {
    let l = lo ^ ((lo >> 30u32) | (hi << 2u32));
    let h = hi ^ (hi >> 30u32);
    let l2 = l * 0x1CE4_E5B9u32;
    let h2 = l.mul_hi(0x1CE4_E5B9u32) + l * 0xBF58_476Du32 + h * 0x1CE4_E5B9u32;
    let l3 = l2 ^ ((l2 >> 27u32) | (h2 << 5u32));
    let h3 = h2 ^ (h2 >> 27u32);
    let l4 = l3 * 0x1331_11EBu32;
    let h4 = l3.mul_hi(0x1331_11EBu32) + l3 * 0x94D0_49BBu32 + h3 * 0x1331_11EBu32;
    r[OL] = l4 ^ ((l4 >> 31u32) | (h4 << 1u32));
    r[OH] = h4 ^ (h4 >> 31u32);
}

#[cube]
fn next64(r: &mut Array<u32>, base: usize) {
    let lo = r[base + 1];
    let nlo = lo + GL;
    let carry = (nlo < lo) as u32;
    let nhi = r[base] + GH + carry;
    r[base] = nhi;
    r[base + 1] = nlo;
    fin(r, nhi, nlo);
}

/// `Rng::next_f64` of the noise stream: its top 53 bits over 2^53.
#[cube]
fn unif<F: Float>(r: &mut Array<u32>) -> F {
    next64(r, NH);
    // 2^-32 and 2^-21: f32 literals that are exact, so the sum is the CPU's to the bit in f64
    F::cast_from(r[OH]) * F::new(2.328_306_4e-10) + F::cast_from(r[OL] >> 11u32) * F::new(2.328_306_4e-10) * F::new(4.768_371_6e-7)
}

#[cube]
fn reseed(r: &mut Array<u32>, ahi: u32, alo: u32) {
    if (r[MODE] & M_CRN) != 0 {
        let pl = alo * GL;
        let ph = alo.mul_hi(GL) + alo * GH + ahi * GL;
        let kh = r[KH] ^ ph;
        let kl = r[KL] ^ pl;
        fin(r, kh, kl);
        r[NH] = r[OH];
        r[NH + 1] = r[OL];
    }
}

#[cube]
fn xzi(r: &Array<u32>, row: u32, k: u32) -> usize {
    ix(r, r[OXZ] + row * 2 * r[WW] + k)
}

#[cube]
fn ei(r: &Array<u32>, row: u32) -> usize {
    ix(r, r[OE] + row)
}

/// `inv_mul`: row `dst` *= row `src`, the sign bit of the product.
#[cube]
fn rowmul(st: &mut Slice<u32, ReadWrite>, r: &Array<u32>, dst: u32, src: u32) -> u32 {
    // one pass: word k's sign term reads the destination's Z word before it moves, as inv_mul's two loops do
    let w = r[WW];
    let mut cross = 0u32;
    for k in 0..w {
        let dx = xzi(r, dst, k);
        let dz = xzi(r, dst, w + k);
        let x = st[xzi(r, src, k)];
        let z = st[xzi(r, src, w + k)];
        let old = st[dz];
        cross ^= old & x;
        st[dx] = st[dx] ^ x;
        st[dz] = old ^ z;
    }
    cross.count_ones() & 1u32
}

#[cube]
fn swaprows(st: &mut Slice<u32, ReadWrite>, r: &Array<u32>, r1: u32, r2: u32) {
    for k in 0..2 * r[WW] {
        let a = xzi(r, r1, k);
        let b = xzi(r, r2, k);
        let t = st[a];
        st[a] = st[b];
        st[b] = t;
    }
    let a = ei(r, r1);
    let b = ei(r, r2);
    let t = st[a];
    st[a] = st[b];
    st[b] = t;
}

/// `Inv::gate_w`.
#[cube]
fn tgate(st: &mut Slice<u32, ReadWrite>, r: &Array<u32>, op: u32, a: u32, b: u32) {
    // as two row steps and a Pauli's sign flips, so one copy of the row loops serves every gate
    let xa = 2 * a;
    let za = 2 * a + 1;
    let xb = 2 * b;
    let zb = 2 * b + 1;
    let mut k1: u32 = 0u32;
    let mut d1: u32 = 0u32;
    let mut s1: u32 = 0u32;
    let mut k2: u32 = 0u32;
    let mut d2: u32 = 0u32;
    let mut s2: u32 = 0u32;
    let mut turn: u32 = 0u32;
    if op == G_H {
        k1 = 2u32;
        d1 = xa;
        s1 = za;
    } else if op == G_S || op == G_SD {
        k1 = 1u32;
        d1 = xa;
        s1 = za;
        turn = 1u32;
        if op == G_S {
            turn = 3u32;
        }
    } else if op == G_CX {
        k1 = 1u32;
        d1 = xa;
        s1 = xb;
        k2 = 1u32;
        d2 = zb;
        s2 = za;
    } else if op == G_CZ {
        k1 = 1u32;
        d1 = xa;
        s1 = zb;
        k2 = 1u32;
        d2 = xb;
        s2 = za;
    } else if op == G_SWAP {
        k1 = 2u32;
        d1 = xa;
        s1 = xb;
        k2 = 2u32;
        d2 = za;
        s2 = zb;
    } else if op == G_X || op == G_Y || op == G_Z {
        if op != G_Z {
            let i = ei(r, za);
            st[i] = st[i] ^ 2u32;
        }
        if op != G_X {
            let i = ei(r, xa);
            st[i] = st[i] ^ 2u32;
        }
    }
    for t in 0..2u32 {
        let mut k = k1;
        let mut d = d1;
        let mut sr = s1;
        if t == 1 {
            k = k2;
            d = d2;
            sr = s2;
        }
        if k == 1 {
            let sg = rowmul(st, r, d, sr);
            let i = ei(r, d);
            st[i] = (st[i] + st[ei(r, sr)] + 2 * sg + turn) & 3u32;
        } else if k == 2 {
            swaprows(st, r, d, sr);
        }
    }
}

#[cube]
fn pauli(st: &mut Slice<u32, ReadWrite>, r: &Array<u32>, a: u32, z: bool) {
    let mut row = 2 * a + 1;
    if z {
        row = 2 * a;
    }
    let i = ei(r, row);
    st[i] = st[i] ^ 2u32;
}

/// `Inv::collapse_w`: the state after the row in `bf` (its power of i `e0`, X part not empty) was measured
/// with outcome `bit`; the rows that anticommute with it listed at bf[w2 ..].
#[cube]
fn collapse(st: &mut Slice<u32, ReadWrite>, r: &Array<u32>, bf: &mut Array<u32>, e0: u32, bit: u32, #[comptime] w2: usize) {
    let w = r[WW];
    let mut pw = w;
    for k in 0..w {
        if pw == w && bf[k as usize] != 0 {
            pw = k;
        }
    }
    if pw < w {
        let pb = bf[pw as usize].trailing_zeros();
        let pm = 1u32 << pb;
        bf[pw as usize] = bf[pw as usize] & !pm;
        let mut sx = 0u32;
        for k in 0..w {
            sx ^= bf[k as usize] & bf[(w + k) as usize];
        }
        let s = ((bf[(w + pw) as usize] >> pb) & 1u32) ^ (sx.count_ones() & 1u32);
        bf[(w + pw) as usize] = bf[(w + pw) as usize] & !pm;
        let c = (((e0 + s) >> 1u32) & 1u32) ^ bit;
        let na = bf[w2];
        let mut keep = 0u32;
        for j in 0..na {
            let rr = bf[w2 + 1 + j as usize];
            if (st[xzi(r, rr, pw)] & pm) == 0 {
                bf[w2 + 1 + keep as usize] = rr;
                keep += 1;
            }
        }
        bf[w2] = keep;
        for row in 0..2 * r[NQ] {
            let i0 = xzi(r, row, pw);
            let iz = xzi(r, row, w + pw);
            if (st[i0] & pm) == 0 {
                st[iz] = st[iz] & !pm;
            } else {
                let zp0 = (st[iz] >> pb) & 1u32;
                let mut za = 0u32;
                let mut xb = 0u32;
                for k in 0..w {
                    let ik = xzi(r, row, k);
                    let jk = xzi(r, row, w + k);
                    za ^= st[jk] & bf[k as usize];
                    let nx = st[ik] ^ bf[k as usize];
                    st[ik] = nx;
                    xb ^= nx & bf[(w + k) as usize];
                    st[jk] = st[jk] ^ bf[(w + k) as usize];
                }
                let q = xb.count_ones() & 1u32;
                let zp = zp0 ^ (za.count_ones() & 1u32) ^ q ^ s;
                let ie = ei(r, row);
                st[ie] = (st[ie] + 2 * q + s + 2 * zp + 2 * c) & 3u32;
                st[i0] = (st[i0] & !pm) | (zp << pb);
                st[iz] = st[iz] | pm;
            }
        }
        for j in 0..bf[w2] {
            let i = xzi(r, bf[w2 + 1 + j as usize], pw);
            st[i] = st[i] | pm;
        }
    }
}

/// `Inv::measure` (a coin of the tableau's stream when random).
#[cube]
fn tmeasure(st: &mut Slice<u32, ReadWrite>, r: &mut Array<u32>, bf: &mut Array<u32>, a: u32, #[comptime] w2: usize) -> u32 {
    let w = r[WW];
    let zr = 2 * a + 1;
    let mut any = 0u32;
    for k in 0..w {
        any |= st[xzi(r, zr, k)];
    }
    let e0 = st[ei(r, zr)];
    let mut out = (e0 >> 1u32) & 1u32;
    if any != 0 {
        next64(r, CH);
        let bit = r[OH] >> 31u32;
        for k in 0..2 * w {
            bf[k as usize] = st[xzi(r, zr, k)];
        }
        bf[w2] = 1;
        bf[w2 + 1] = 2 * a;
        collapse(st, r, bf, e0, bit, w2);
        out = bit;
    }
    out
}

/// `Inv::mr` (and `reset`).
#[cube]
fn tmr(st: &mut Slice<u32, ReadWrite>, r: &mut Array<u32>, bf: &mut Array<u32>, a: u32, #[comptime] w2: usize) -> u32 {
    let bit = tmeasure(st, r, bf, a, w2);
    let i = ei(r, 2 * a + 1);
    st[i] = st[i] ^ (bit << 1u32);
    bit
}

/// `Inv::pull` for one or two letters (X on q where x, else Z): the row into bf, its power of i returned.
#[cube]
fn pull(st: &Slice<u32, ReadWrite>, r: &Array<u32>, bf: &mut Array<u32>, q1: u32, x1: bool, q2: u32, x2: bool, two: bool, #[comptime] w2: usize) -> u32 {
    let w = r[WW];
    for k in 0..2 * w {
        bf[k as usize] = 0;
    }
    bf[w2] = 0;
    let mut e = 0u32;
    let mut n = 1u32;
    if two {
        n = 2u32;
    }
    for t in 0..n {
        let mut q = q1;
        let mut x = x1;
        if t == 1 {
            q = q2;
            x = x2;
        }
        let mut rr = 2 * q + 1;
        if x {
            rr = 2 * q;
        }
        let mut cross = 0u32;
        for k in 0..w {
            cross ^= bf[(w + k) as usize] & st[xzi(r, rr, k)];
        }
        for k in 0..2 * w {
            bf[k as usize] = bf[k as usize] ^ st[xzi(r, rr, k)];
        }
        e = (e + st[ei(r, rr)] + 2 * (cross.count_ones() & 1u32)) & 3u32;
        let na = bf[w2];
        bf[w2 + 1 + na as usize] = rr ^ 1u32;
        bf[w2] = na + 1;
    }
    e
}

/// <P> + 1 in {0, 1, 2} for the letters of `pull` (1: its outcome would be a coin).
#[cube]
fn expect(st: &Slice<u32, ReadWrite>, r: &Array<u32>, bf: &mut Array<u32>, q1: u32, x1: bool, q2: u32, x2: bool, two: bool, #[comptime] w2: usize) -> u32 {
    let e = pull(st, r, bf, q1, x1, q2, x2, two, w2);
    let mut any = 0u32;
    for k in 0..r[WW] {
        any |= bf[k as usize];
    }
    let mut out = 1u32;
    if any == 0 {
        out = 2u32;
        if (e & 2u32) != 0 {
            out = 0u32;
        }
    }
    out
}

/// `Inv::measure_pauli` of one letter with its outcome forced to `bit` (no coin).
#[cube]
fn force(st: &mut Slice<u32, ReadWrite>, r: &Array<u32>, bf: &mut Array<u32>, q: u32, x: bool, bit: u32, #[comptime] w2: usize) {
    let e = pull(st, r, bf, q, x, 0u32, false, false, w2);
    let mut any = 0u32;
    for k in 0..r[WW] {
        any |= bf[k as usize];
    }
    if any != 0 {
        collapse(st, r, bf, e, bit, w2);
    }
}

// per-qubit flags: bit 0 leaked, 1-2 gone, 3 last outcome, 8-15 class
#[cube]
fn qi(r: &Array<u32>, q: u32) -> usize {
    ix(r, r[OQ] + q)
}

#[cube]
fn leaked(st: &Slice<u32, ReadWrite>, r: &Array<u32>, q: u32) -> bool {
    (st[qi(r, q)] & 1u32) != 0
}

#[cube]
fn gone(st: &Slice<u32, ReadWrite>, r: &Array<u32>, q: u32) -> u32 {
    (st[qi(r, q)] >> 1u32) & 3u32
}

#[cube]
fn set_gone(st: &mut Slice<u32, ReadWrite>, r: &Array<u32>, q: u32, g: u32) {
    let i = qi(r, q);
    st[i] = (st[i] & !6u32) | (g << 1u32);
}

#[cube]
fn set_last(st: &mut Slice<u32, ReadWrite>, r: &Array<u32>, q: u32, v: u32) {
    let i = qi(r, q);
    st[i] = (st[i] & !8u32) | (v << 3u32);
}

#[cube]
fn class(st: &Slice<u32, ReadWrite>, r: &Array<u32>, q: u32) -> u32 {
    (st[qi(r, q)] >> 8u32) & 255u32
}

#[cube]
fn set_class(st: &mut Slice<u32, ReadWrite>, r: &Array<u32>, q: u32, c: u32) {
    let i = qi(r, q);
    st[i] = (st[i] & !0xFF00u32) | (c << 8u32);
}

#[cube]
fn chi(r: &Array<u32>, k: u32) -> usize {
    ix(r, r[OCH] + k)
}

/// The state of chain `k` (four chains a word: a chain has at most 256 states).
#[cube]
fn chain_of(st: &Slice<u32, ReadWrite>, r: &Array<u32>, k: u32) -> u32 {
    (st[chi(r, k / 4)] >> (8 * (k % 4))) & 255u32
}

#[cube]
fn set_chain(st: &mut Slice<u32, ReadWrite>, r: &Array<u32>, k: u32, v: u32) {
    let i = chi(r, k / 4);
    let sh = 8 * (k % 4);
    st[i] = (st[i] & !(255u32 << sh)) | (v << sh);
}

// records: bit i of the shot's record, pending outcomes after the synced ones
#[cube]
fn bit_of(st: &Slice<u32, ReadWrite>, r: &Array<u32>, off: u32, i: u32) -> u32 {
    (st[ix(r, off + i / 32)] >> (i % 32)) & 1u32
}

#[cube]
fn put_bit(st: &mut Slice<u32, ReadWrite>, r: &Array<u32>, off: u32, i: u32, v: u32) {
    let k = ix(r, off + i / 32);
    let m = 1u32 << (i % 32);
    st[k] = (st[k] & !m) | (v << (i % 32));
}

#[cube]
fn lrow(u: &Array<u32>, st: &Slice<u32, ReadWrite>, r: &Array<u32>, q: u32) -> u32 {
    class(st, r, q) * u[H_N] + q
}

/// `Shot::rules` entry `j` (0 seep, 1 read1, 2 reset_clear).
#[cube]
fn rule<F: Float>(u: &Array<u32>, f: &Array<F>, st: &Slice<u32, ReadWrite>, r: &Array<u32>, q: u32, j: u32) -> F {
    let row = lrow(u, st, r, q);
    let mut v = F::new(0.0);
    if row < u[H_NLEAKQ] {
        v = f[(u[H_F_LQ] + 3 * row + j) as usize];
    } else if j == 1 {
        v = F::new(0.5);
    } else if j == 2 && gone(st, r, q) == 0 {
        v = F::new(1.0);
    }
    v
}

#[cube]
fn mult<F: Float>(u: &Array<u32>, f: &Array<F>, st: &Slice<u32, ReadWrite>, r: &Array<u32>, m: u32) -> F {
    let mut x = F::new(1.0);
    for c in u[(u[H_MODPTR] + m) as usize]..u[(u[H_MODPTR] + m + 1) as usize] {
        let s = chain_of(st, r, u[(u[H_FACCH] + c) as usize]);
        x *= f[(u[H_F_FAC] + u[(u[H_FACPTR] + c) as usize] + s) as usize];
    }
    x
}

#[cube]
fn chance<F: Float>(u: &Array<u32>, f: &Array<F>, st: &Slice<u32, ReadWrite>, r: &Array<u32>, i: u32, dir: u32) -> F {
    let own = f[(u[H_F_RECROW] + 2 * i + dir) as usize];
    let mut out = own;
    if i < u[H_NRECMOD] {
        let m = u[(u[H_RECMOD] + i) as usize];
        if m != 0 {
            out = F::min(own * mult(u, f, st, r, m - 1), F::new(1.0));
        }
    }
    out
}

#[cube]
fn pick<F: Float>(f: &Array<F>, r: &mut Array<u32>, lo: u32, hi: u32) -> u32 {
    let uu = unif::<F>(r);
    let mut acc = F::new(0.0);
    let mut out = 0xFFFF_FFFFu32;
    for j in lo..hi {
        acc += f[j as usize];
        if out == NONE && uu < acc {
            out = j - lo;
        }
    }
    if out == NONE {
        out = 0u32;
        if hi > lo {
            out = hi - lo - 1;
        }
    }
    out
}

#[cube]
fn stay<F: Float>(u: &Array<u32>, f: &Array<F>, r: &mut Array<u32>, c: u32) -> u32 {
    let mut out = c;
    if (u[H_FLAGS] & F_PICK) != 0 {
        let k = u[H_NCLS];
        out = pick::<F>(f, r, u[H_F_PICK] + c * k, u[H_F_PICK] + (c + 1) * k);
    }
    out
}

#[cube]
fn draw<F: Float>(u: &Array<u32>, f: &Array<F>, r: &mut Array<u32>, x: &mut Array<F>, t: u32, m: F) -> u32 {
    let tf = u[H_F_TAB] + 4 * t;
    let gamma = f[tf as usize];
    let id = f[(tf + 1) as usize];
    let sum = f[(tf + 2) as usize];
    let signed = u[(u[H_TF] + 2 * t) as usize] != 0;
    let id_neg = u[(u[H_TF] + 2 * t + 1) as usize] != 0;
    let thr = unif::<F>(r) * gamma;
    let mut mm = m;
    if !signed && m * sum > F::new(1.0) {
        mm = F::new(1.0) / sum;
    }
    let mut acc = F::new(1.0) - mm * sum;
    if mm == F::new(1.0) {
        acc = id;
    }
    let mut out = 0xFFFF_FFFFu32;
    if thr < acc {
        if signed {
            if id_neg {
                x[0] = -x[0] * gamma;
            } else {
                x[0] = x[0] * gamma;
            }
        }
    } else {
        let lo = u[(u[H_TPTR] + t) as usize];
        let hi = u[(u[H_TPTR] + t + 1) as usize];
        let mut found = false;
        for b in lo..hi {
            if !found {
                let wb = f[(u[H_F_BW] + b) as usize];
                acc += F::abs(wb) * mm;
                if thr < acc || b + 1 == hi {
                    found = true;
                    out = b;
                    if signed {
                        if wb < F::new(0.0) {
                            x[0] = -x[0] * gamma;
                        } else {
                            x[0] = x[0] * gamma;
                        }
                    }
                }
            }
        }
    }
    out
}

#[cube]
fn leak(st: &mut Slice<u32, ReadWrite>, r: &mut Array<u32>, bf: &mut Array<u32>, q: u32, #[comptime] w2: usize) {
    let i = qi(r, q);
    st[i] = st[i] | 1u32;
    r[NLEAK] += 1;
    tmr(st, r, bf, q, w2);
}

#[cube]
fn unleak(st: &mut Slice<u32, ReadWrite>, r: &mut Array<u32>, q: u32, excited: bool) {
    let i = qi(r, q);
    st[i] = st[i] & !7u32;
    r[NLEAK] -= 1;
    if excited {
        pauli(st, r, q, false);
    }
}

#[cube]
fn clears<F: Float>(r: &mut Array<u32>, rc: F) -> bool {
    let mut out = rc >= F::new(1.0);
    if !out && rc > F::new(0.0) {
        out = unif::<F>(r) < rc;
    }
    out
}

#[cube]
fn pushed(u: &Array<u32>, st: &mut Slice<u32, ReadWrite>, r: &Array<u32>, way: u32) {
    let row = u[(u[H_OPC] + 2 * way + 1) as usize];
    let mut m = 0u32;
    if row < u[H_NLEAKMOD] {
        m = u[(u[H_LEAKMOD] + row) as usize];
    }
    if m != 0 && m - 1 < u[H_NMODFIRE] {
        let chain = u[(u[H_MODFIRE] + 2 * (m - 1)) as usize];
        if chain != NONE {
            set_chain(st, r, chain, u[(u[H_MODFIRE] + 2 * (m - 1) + 1) as usize]);
        }
    }
}

#[cube]
fn apply<F: Float>(u: &Array<u32>, f: &Array<F>, st: &mut Slice<u32, ReadWrite>, r: &mut Array<u32>, bf: &mut Array<u32>, bi: u32, q0: u32, q1: u32, #[comptime] w2: usize) {
    for oi in u[(u[H_BPTR] + bi) as usize]..u[(u[H_BPTR] + bi + 1) as usize] {
        let op = u[(u[H_BOPS] + 2 * oi) as usize];
        let mut a = q0;
        let mut c = q1;
        if u[(u[H_BOPS] + 2 * oi + 1) as usize] != 0 {
            a = q1;
            c = q0;
        }
        let pair = op >= G_CX && op < G_RESET;
        if a != NONE && !(pair && c == NONE) {
            if op == G_RESET {
                if !leaked(st, r, a) {
                    tmr(st, r, bf, a, w2);
                } else if gone(st, r, a) == 0 {
                    if clears::<F>(r, rule::<F>(u, f, st, r, a, 2u32)) {
                        unleak(st, r, a, false);
                    }
                }
            } else {
                let mut lc = false;
                if pair {
                    lc = leaked(st, r, c);
                }
                if !(leaked(st, r, a) || lc) {
                    tgate(st, r, op, a, c);
                }
            }
        }
    }
}

#[cube]
fn armed_push(st: &mut Slice<u32, ReadWrite>, r: &mut Array<u32>, target: u32, at: u32) {
    let n = r[NARM];
    if n >= r[CAP] {
        r[FAIL] = 1;
    } else {
        let o = r[OARM] + 2 * n;
        let i0 = ix(r, o);
        let i1 = ix(r, o + 1);
        st[i0] = target;
        st[i1] = at;
        r[NARM] = n + 1;
    }
}

#[cube]
fn disarm(u: &Array<u32>, st: &mut Slice<u32, ReadWrite>, r: &mut Array<u32>, at: u32, how: u32) -> u32 {
    let n = r[NARM];
    let mut pos = 0xFFFF_FFFFu32;
    let oa = r[OARM];
    for i in 0..n {
        let i0 = ix(r, oa + 2 * i);
        let i1 = ix(r, oa + 2 * i + 1);
        if pos == NONE && st[i0] == at {
            let way = st[i1];
            if how == NONE || u[(u[H_OPC] + 2 * way) as usize] == how {
                pos = i;
            }
        }
    }
    let mut out = 0xFFFF_FFFFu32;
    if pos != NONE {
        let a = ix(r, oa + 2 * pos);
        let b = ix(r, oa + 2 * pos + 1);
        let la = ix(r, oa + 2 * (n - 1));
        let lb = ix(r, oa + 2 * (n - 1) + 1);
        out = st[b];
        st[a] = st[la];
        st[b] = st[lb];
        r[NARM] = n - 1;
    }
    out
}

#[cube]
fn is_armed(u: &Array<u32>, st: &Slice<u32, ReadWrite>, r: &Array<u32>, target: u32, how: u32) -> bool {
    let mut found = false;
    let oa = r[OARM];
    for i in 0..r[NARM] {
        let i0 = ix(r, oa + 2 * i);
        let i1 = ix(r, oa + 2 * i + 1);
        if st[i0] == target && u[(u[H_OPC] + 2 * st[i1]) as usize] == how {
            found = true;
        }
    }
    found
}

#[cube]
fn tilt<F: Float>(rate: F) -> F {
    let mut t = F::new(0.0);
    if rate > F::new(0.0) && rate < F::new(1.0) {
        let s = F::sqrt(F::new(1.0) - rate);
        t = s / (F::new(2.0) * (F::new(1.0) + s));
    }
    t
}

#[cube]
fn tilted<F: Float>(st: &mut Slice<u32, ReadWrite>, r: &mut Array<u32>, x: &mut Array<F>, rate: F, a: u32) -> bool {
    let t = tilt::<F>(rate);
    let mut out = false;
    if t != F::new(0.0) {
        let uu = unif::<F>(r) * (F::new(1.0) + F::new(2.0) * t);
        x[0] = x[0] * (F::new(1.0) + F::new(2.0) * t);
        if uu >= F::new(1.0) {
            out = true;
            if uu >= F::new(1.0) + t {
                x[0] = -x[0];
                pauli(st, r, a, true);
            }
        }
    }
    out
}

#[cube]
fn candidate<F: Float>(u: &Array<u32>, f: &Array<F>, st: &mut Slice<u32, ReadWrite>, r: &mut Array<u32>, x: &mut Array<F>, bf: &mut Array<u32>, li: u32, rate: F, #[comptime] w2: usize) {
    // the draws first, in the CPU's order, then one force loop and one leak (each inlined once)
    let lb = (u[H_LK] + 10 * li) as usize;
    let how = u[lb];
    let cls = u[lb + 1];
    let a = u[lb + 2];
    let b = u[lb + 3];
    let at = u[lb + 5];
    let target = u[lb + 6];
    let xq = u[lb + 7];
    let xa = a == xq;
    let xb = b == xq;
    // forced letters (up to two), a Pauli on the qubit that falls (2: none), who leaks, its gone, arm after
    let mut nf: u32 = 0u32;
    let mut fbit: u32 = 1u32;
    let mut fall: u32 = 2u32;
    let mut fq = a;
    let mut out = 0xFFFF_FFFFu32;
    let mut g: u32 = 0u32;
    let mut arm = false;
    if how == L_PAIR_B || how == L_PAIR_A {
        if !(leaked(st, r, a) || leaked(st, r, b)) {
            let ea = expect(st, r, bf, a, xa, 0u32, false, false, w2);
            let eb = expect(st, r, bf, b, xb, 0u32, false, false, w2);
            let eab = expect(st, r, bf, a, xa, b, xb, true, w2);
            // (1 - <a> - <b> + <ab>) / 4, each <.> here + 1
            let p11 = F::cast_from(i32::cast_from(2u32 + eab) - i32::cast_from(ea + eb)) / F::new(4.0);
            if unif::<F>(r) < p11 {
                nf = 2u32;
                out = b;
                fq = a;
                fall = xa as u32;
                if how == L_PAIR_A {
                    out = a;
                    fq = b;
                    fall = xb as u32;
                }
                arm = target != NONE;
            }
        }
    } else if how == L_ON_ONE || how == L_FLAG || how == L_MISS {
        if how != L_ON_ONE {
            if target != NONE && !is_armed(u, st, r, target, how) {
                armed_push(st, r, target, at);
            }
        } else if target != NONE && !leaked(st, r, a) && !is_armed(u, st, r, target, how) {
            let c = stay::<F>(u, f, r, cls);
            set_class(st, r, a, c);
            armed_push(st, r, target, at);
        }
    } else if how == L_LOSS_ONE || how == L_LOSS_EXACT {
        if !leaked(st, r, a) {
            let z = expect(st, r, bf, a, false, 0u32, false, false, w2);
            let mut skip = false;
            if how == L_LOSS_EXACT && z == 1 {
                skip = tilted::<F>(st, r, x, rate, a);
            }
            if !skip {
                // (1 - <Z>) / 2 = (2 - z) / 2 with the offset
                let lost = unif::<F>(r) < F::cast_from(2u32 - z) / F::new(2.0);
                nf = 1u32;
                fbit = lost as u32;
                if lost {
                    out = a;
                    g = 1u32;
                }
            }
        }
    } else if !leaked(st, r, a) {
        out = a;
        if how == L_LOSS {
            g = 1u32;
        } else if how == L_UNSEEN {
            g = 2u32;
        }
    }
    for t in 0..nf {
        let mut q = a;
        let mut xl = xa;
        if nf == 1 {
            xl = false;
        }
        if t == 1 {
            q = b;
            xl = xb;
        }
        force(st, r, bf, q, xl, fbit, w2);
    }
    if fall != 2 {
        // one qubit leaks, the other falls to ground (X takes |1> to |0>, Z takes |-> to |+>)
        pauli(st, r, fq, fall == 1);
    }
    if out != NONE {
        leak(st, r, bf, out, w2);
        let c = stay::<F>(u, f, r, cls);
        set_class(st, r, out, c);
        pushed(u, st, r, at);
        if how != L_PAIR_A && how != L_PAIR_B {
            set_gone(st, r, out, g);
        }
        if arm {
            armed_push(st, r, target, at);
        }
    }
}

#[cube]
fn hops<F: Float>(u: &Array<u32>, st: &mut Slice<u32, ReadWrite>, r: &mut Array<u32>, bf: &mut Array<u32>, out: u32, partner: u32, xp: bool, xo: bool, #[comptime] w2: usize) -> bool {
    let e = expect(st, r, bf, partner, xp, 0u32, false, false, w2);
    let excited = F::cast_from(2u32 - e) / F::new(2.0);
    let mut moved = false;
    if unif::<F>(r) < excited {
        moved = true;
        force(st, r, bf, partner, xp, 1u32, w2);
        leak(st, r, bf, partner, w2);
        let c = class(st, r, out);
        let mut to = c;
        if c < u[H_NHOPTO] {
            to = u[(u[H_HOPTO] + c) as usize];
        }
        set_class(st, r, partner, to);
        set_gone(st, r, partner, gone(st, r, out));
        unleak(st, r, out, true);
        if xo {
            tgate(st, r, G_H, out, 0u32);
        }
    }
    moved
}

#[cube]
fn lgate<F: Float>(u: &Array<u32>, f: &Array<F>, st: &mut Slice<u32, ReadWrite>, r: &mut Array<u32>, x: &mut Array<F>, bf: &mut Array<u32>, g: u32, #[comptime] w2: usize) {
    let gb = (u[H_GATE] + 4 * g) as usize;
    let op = u[gb];
    let a = u[gb + 1];
    let b = u[gb + 2];
    let at = u[gb + 3];
    let two = op >= G_CX;
    let mut doit = !leaked(st, r, a);
    if two {
        let la = leaked(st, r, a);
        let lb = leaked(st, r, b);
        let fresh = disarm(u, st, r, at, NONE) != NONE;
        doit = !(la || lb);
        if !doit && la != lb && !fresh {
            let mut out = b;
            let mut partner = a;
            if la {
                out = a;
                partner = b;
            }
            let xp = op == G_CX && partner == b;
            let row = lrow(u, st, r, out);
            let mut hop = F::new(0.0);
            if row < u[H_NHOP] {
                hop = f[(u[H_F_HOP] + row) as usize];
            }
            let xo = op == G_CX && out == b;
            let mut moved = false;
            if hop > F::new(0.0) {
                if unif::<F>(r) < hop {
                    moved = hops::<F>(u, st, r, bf, out, partner, xp, xo, w2);
                }
            }
            if !moved {
                // the pair's own kick (sorted by (row, partner)), else the leaked qubit's
                let mut t = 0xFFFF_FFFFu32;
                let mut lo = 0u32;
                let mut hi = u[H_NKPAIR];
                while lo < hi {
                    let mid = (lo + hi) / 2;
                    let kb = (u[H_KPAIR] + 4 * mid) as usize;
                    if u[kb] < row || (u[kb] == row && u[kb + 1] < partner) {
                        lo = mid + 1;
                    } else {
                        hi = mid;
                    }
                }
                let kb = (u[H_KPAIR] + 4 * lo) as usize;
                if lo < u[H_NKPAIR] && u[kb] == row && u[kb + 1] == partner {
                    t = u[kb + 3 - xp as usize];
                } else if row < u[H_NKICK] {
                    t = u[(u[H_KICK] + 2 * row + 1 - xp as u32) as usize];
                }
                if t != NONE {
                    let bi = draw::<F>(u, f, r, x, t, F::new(1.0));
                    if bi != NONE {
                        apply::<F>(u, f, st, r, bf, bi, partner, NONE, w2);
                    }
                }
            }
        }
    }
    if doit {
        tgate(st, r, op, a, b);
    }
    if two {
        for k in 0..2u32 {
            let mut q = a;
            if k == 1 {
                q = b;
            }
            if leaked(st, r, q) {
                let seep = rule::<F>(u, f, st, r, q, 0u32);
                if seep > F::new(0.0) {
                    if unif::<F>(r) < seep {
                        unleak(st, r, q, true);
                    }
                }
            }
        }
    }
}

#[cube]
fn cross<F: Float>(u: &Array<u32>, f: &Array<F>, st: &mut Slice<u32, ReadWrite>, r: &mut Array<u32>, met: u32) {
    let rr = r[NREC] - 1;
    let oseen = r[OSEEN];
    let orec = r[OREC];
    put_bit(st, r, oseen, rr, met);
    for j in u[(u[H_XTPTR] + rr) as usize]..u[(u[H_XTPTR] + rr + 1) as usize] {
        let k = u[(u[H_XT] + j) as usize];
        let a = u[(u[H_XTALK] + 2 * k) as usize];
        let b = u[(u[H_XTALK] + 2 * k + 1) as usize];
        let seen = bit_of(st, r, oseen, b);
        let fl = chance::<F>(u, f, st, r, u[H_NRO] + u[H_NRS] + k, seen);
        if fl > F::new(0.0) {
            if unif::<F>(r) < fl {
                let v = bit_of(st, r, orec, a) ^ 1u32;
                put_bit(st, r, orec, a, v);
            }
        }
    }
}

#[cube]
fn sync<F: Float>(u: &Array<u32>, f: &Array<F>, st: &mut Slice<u32, ReadWrite>, r: &mut Array<u32>) {
    for _i in 0..r[NRAW] {
        let idx = r[NREC];
        reseed(r, 256u32, idx);
        let orec = r[OREC];
        let met = bit_of(st, r, orec, idx);
        let mut one = met;
        let ro = u[(u[H_RECRO] + idx) as usize];
        if ro != 0 {
            let fl = chance::<F>(u, f, st, r, ro - 1, one);
            if fl > F::new(0.0) {
                if unif::<F>(r) < fl {
                    one = one ^ 1u32;
                }
            }
        }
        put_bit(st, r, orec, idx, one);
        r[NREC] = idx + 1;
        if (u[H_FLAGS] & F_XT) != 0 {
            cross::<F>(u, f, st, r, met);
        }
    }
    r[NRAW] = 0;
}

#[cube]
fn push_rec(st: &mut Slice<u32, ReadWrite>, r: &mut Array<u32>, v: u32) {
    let orec = r[OREC];
    let i = r[NREC];
    put_bit(st, r, orec, i, v);
    r[NREC] += 1;
}

#[cube]
fn push_raw(st: &mut Slice<u32, ReadWrite>, r: &mut Array<u32>, v: u32) {
    let orec = r[OREC];
    let i = r[NREC] + r[NRAW];
    put_bit(st, r, orec, i, v);
    r[NRAW] += 1;
}

#[cube]
fn fail<F: Float>(u: &Array<u32>, f: &Array<F>, st: &mut Slice<u32, ReadWrite>, r: &mut Array<u32>, q: u32, at: u32, one: u32) {
    let row = u[(u[H_OPC] + 2 * at + 1) as usize];
    if row != 0 {
        let uu = unif::<F>(r);
        if uu < chance::<F>(u, f, st, r, u[H_NRO] + row - 1, one) {
            pauli(st, r, q, false);
        }
    }
}


#[cube]
fn record<F: Float>(u: &Array<u32>, f: &Array<F>, st: &mut Slice<u32, ReadWrite>, r: &mut Array<u32>, q: u32, one: u32, flagged: bool) {
    set_last(st, r, q, one);
    if flagged {
        let ol = r[OLOST];
        let i = r[NREC];
        put_bit(st, r, ol, i, 1u32);
        push_rec(st, r, 0u32);
        if (u[H_FLAGS] & F_XT) != 0 {
            cross::<F>(u, f, st, r, one);
        }
    } else {
        push_raw(st, r, one);
        sync::<F>(u, f, st, r);
    }
}

#[cube]
fn read<F: Float>(u: &Array<u32>, f: &Array<F>, st: &mut Slice<u32, ReadWrite>, r: &mut Array<u32>, bf: &mut Array<u32>, code: u32, q: u32, at: u32, #[comptime] w2: usize) {
    // the path: 0 plain, 1 a leaked qubit, 2 a measurement-induced leak armed, 3 a false flag
    let mut path: u32 = 0u32;
    let mut flag = false;
    let mut miss = false;
    let mut way = 0xFFFF_FFFFu32;
    if r[NLEAK] != 0 || r[NARM] != 0 {
        if code != C_R {
            flag = disarm(u, st, r, at, L_FLAG) != NONE;
            miss = disarm(u, st, r, at, L_MISS) != NONE;
        }
        way = disarm(u, st, r, at, L_ON_ONE);
        if leaked(st, r, q) {
            path = 1u32;
        } else if way != NONE && code != C_R {
            path = 2u32;
        } else if flag {
            path = 3u32;
        }
    }
    if path == 1 {
        let read1 = rule::<F>(u, f, st, r, q, 1u32);
        let clear = rule::<F>(u, f, st, r, q, 2u32);
        if code != C_R {
            sync::<F>(u, f, st, r);
            let mut flagged = flag;
            if gone(st, r, q) == 1 {
                flagged = !miss;
            }
            let mut one = 0u32;
            if flagged {
                let ol = r[OLOST];
                let i = r[NREC];
                put_bit(st, r, ol, i, 1u32);
            } else {
                one = (unif::<F>(r) < read1) as u32;
            }
            push_rec(st, r, one);
            if (u[H_FLAGS] & F_XT) != 0 {
                cross::<F>(u, f, st, r, one);
            }
            set_last(st, r, q, one);
        }
        let mut back = clear;
        if code == C_M {
            back = F::new(0.0);
            let row = lrow(u, st, r, q);
            if row < u[H_NMCLEAR] {
                back = f[(u[H_F_MCLEAR] + row) as usize];
            }
        }
        if clears::<F>(r, back) {
            unleak(st, r, q, false);
        }
    } else {
        if path != 0 {
            sync::<F>(u, f, st, r);
        }
        // M measures, MR and R measure then flip a 1 back (`Inv::mr`): the same in every path
        let one = tmeasure(st, r, bf, q, w2);
        if code != C_M {
            let i = ei(r, 2 * q + 1);
            st[i] = st[i] ^ (one << 1u32);
        }
        if path == 0 {
            if code != C_R {
                push_raw(st, r, one);
                set_last(st, r, q, one);
            }
            fail::<F>(u, f, st, r, q, at, one);
        } else if path == 2 {
            record::<F>(u, f, st, r, q, one, flag);
            if one == 1 {
                leak(st, r, bf, q, w2);
                pushed(u, st, r, way);
                if code == C_MR {
                    if clears::<F>(r, rule::<F>(u, f, st, r, q, 2u32)) {
                        unleak(st, r, q, false);
                    }
                }
            } else if code == C_MR {
                fail::<F>(u, f, st, r, q, at, 0u32);
            }
        } else {
            record::<F>(u, f, st, r, q, one, true);
            fail::<F>(u, f, st, r, q, at, one);
        }
    }
}

#[cube]
fn wait(u: &Array<u32>, r: &mut Array<u32>, li: u32) {
    if li < u[H_NLK] {
        r[NEXT] = li;
        r[NEXTEV] = u[(u[H_LK] + 10 * li + 8) as usize];
    } else {
        r[NEXT] = NONE;
        r[NEXTEV] = NONE;
    }
}

/// The first place in f[lo .. hi] (non-increasing) below `thr`: `partition_point(x >= thr)`.
#[cube]
fn below<F: Float>(f: &Array<F>, base: u32, lo: u32, hi: u32, thr: F) -> u32 {
    let mut a = lo;
    let mut b = hi;
    while a < b {
        let mid = (a + b) / 2;
        if f[(base + mid) as usize] >= thr {
            a = mid + 1;
        } else {
            b = mid;
        }
    }
    a
}

#[cube]
fn jump<F: Float>(u: &Array<u32>, f: &Array<F>, r: &mut Array<u32>, base: F) {
    let thr = base + F::ln(F::new(1.0) - unif::<F>(r));
    let li = below::<F>(f, u[H_F_LS], 0u32, u[H_NLS], thr);
    wait(u, r, li);
}

#[cube]
fn aim(u: &Array<u32>, inp: &Array<u32>, r: &mut Array<u32>) {
    let mut hit = 0xFFFF_FFFFu32;
    if r[FI] < r[FE] {
        hit = u[(u[H_OF] + inp[(inp[I_FAULTS] + 2 * r[FI]) as usize]) as usize];
    }
    r[HIT] = hit;
    r[HITEV] = NONE;
    if hit != NONE {
        r[HITEV] = u[(u[H_J] + 8 * hit + 5) as usize];
    }
}

/// `Shot::due`: what stands at event `i` -> r[DUE] (1: something), r[DUEG] its gate, r[DUEL] is it the leak.
#[cube]
fn due(u: &Array<u32>, r: &mut Array<u32>, i: u32) {
    let site = r[HITEV] == i;
    let lk = r[NEXTEV] == i;
    r[DUE] = (site || lk) as u32;
    if site && lk {
        let sat = u[(u[H_J] + 8 * r[HIT] + 3) as usize];
        let lat = u[(u[H_LK] + 10 * r[NEXT] + 5) as usize];
        r[DUEL] = (lat < sat) as u32;
    } else {
        r[DUEL] = lk as u32;
    }
    if r[DUEL] == 1 {
        r[DUEG] = u[(u[H_LK] + 10 * r[NEXT] + 9) as usize];
    } else if site {
        r[DUEG] = u[(u[H_J] + 8 * r[HIT] + 6) as usize];
    }
}

#[cube]
fn strike<F: Float>(u: &Array<u32>, f: &Array<F>, inp: &Array<u32>, r: &mut Array<u32>, x: &mut Array<F>) {
    let k = r[HIT];
    let jb = (u[H_J] + 8 * k) as usize;
    let a = u[jb];
    let b = u[jb + 1];
    let t = u[jb + 2];
    let lo = u[(u[H_TPTR] + t) as usize];
    let bi = lo + inp[(inp[I_FAULTS] + 2 * r[FI] + 1) as usize];
    r[FI] += 1;
    let signed = u[(u[H_TF] + 2 * t) as usize] != 0;
    let id_neg = u[(u[H_TF] + 2 * t + 1) as usize] != 0;
    if signed && ((f[(u[H_F_BW] + bi) as usize] < F::new(0.0)) != id_neg) {
        x[0] = -x[0];
    }
    aim(u, inp, r);
    r[PAP] = bi;
    r[PA] = a;
    r[PB] = b;
}

#[cube]
fn meet<F: Float>(u: &Array<u32>, f: &Array<F>, inp: &Array<u32>, r: &mut Array<u32>, x: &mut Array<F>) {
    if r[DUEL] == 0 {
        strike::<F>(u, f, inp, r, x);
    } else {
        let li = r[NEXT];
        if (r[MODE] & M_PINS) != 0 {
            r[PI] += 1;
            let mut nx = 0xFFFF_FFFFu32;
            if r[PI] < r[PE] {
                nx = inp[(inp[I_PINS] + r[PI]) as usize];
            }
            wait(u, r, nx);
        } else {
            jump::<F>(u, f, r, f[(u[H_F_LS] + li) as usize]);
        }
        let lb = (u[H_LK] + 10 * li) as usize;
        reseed(r, 512u32, u[lb + 5]);
        r[PCA] = li;
        x[1] = f[(u[H_F_LRATE] + u[lb + 4]) as usize];
    }
}


/// One shot per thread through the event list over `st` (`stride` between two words); its row into `out`, its weight into `wout`.
#[cube]
fn body<F: Float>(u: &Array<u32>, f: &Array<F>, inp: &Array<u32>, st: &mut Slice<u32, ReadWrite>, out: &mut Array<u32>, wout: &mut Array<F>, s: u32, stride: u32, #[comptime] w2: usize) {
    let mut r = Array::<u32>::new(REGS);
    let mut x = Array::<F>::new(2usize);
    let mut bf = Array::<u32>::new(comptime!(w2 + 8));
    for i in 0..REGS {
        r[i] = 0u32;
    }
    r[SHOT] = s;
    r[STRIDE] = stride;
    // `crn::key(seed, kind, id)`: the bases are the host's, the shot's number mixed in here
    let id = inp[(inp[I_SEED] + s) as usize];
    let ml = id * 0xD192_ED03u32;
    let mh = id.mul_hi(0xD192_ED03u32) + id * 0xD1B5_4A32u32;
    fin(&mut r, inp[I_KEYS] ^ mh, inp[I_KEYS + 1] ^ ml);
    r[CH] = r[OH];
    r[CH + 1] = r[OL];
    fin(&mut r, inp[I_KEYS + 2] ^ mh, inp[I_KEYS + 3] ^ ml);
    r[NH] = r[OH];
    r[NH + 1] = r[OL];
    fin(&mut r, inp[I_KEYS + 4] ^ mh, inp[I_KEYS + 5] ^ ml);
    r[KH] = r[OH];
    r[KL] = r[OL];
    r[MODE] = inp[I_MODE];
    r[WW] = u[H_W];
    r[NQ] = u[H_N];
    r[OXZ] = inp[I_XZ];
    r[OE] = inp[I_E];
    r[OREC] = inp[I_REC];
    r[OSEEN] = inp[I_SEEN];
    r[OLOST] = inp[I_LOST];
    r[OQ] = inp[I_Q];
    r[OCH] = inp[I_CH];
    r[OARM] = inp[I_ARM];
    r[CAP] = inp[I_CAP];
    r[FI] = inp[(inp[I_FPTR] + s) as usize];
    r[FE] = inp[(inp[I_FPTR] + s + 1) as usize];
    r[PI] = inp[(inp[I_PPTR] + s) as usize];
    r[PE] = inp[(inp[I_PPTR] + s + 1) as usize];
    for i in 0..inp[I_WORDS] {
        st[ix(&r, i)] = 0u32;
    }
    let n = u[H_N];
    let w = u[H_W];
    for q in 0..n {
        st[xzi(&r, 2 * q, q / 32)] = 1u32 << (q % 32);
        st[xzi(&r, 2 * q + 1, w + q / 32)] = 1u32 << (q % 32);
    }
    // a replay carries the signs alone, never gamma
    let jw = f[u[H_F_MISC] as usize];
    x[0] = jw;
    if (r[MODE] & M_REPLAY) != 0 {
        x[0] = F::new(1.0);
        if jw < F::new(0.0) {
            x[0] = F::new(-1.0);
        }
    }
    // the chains' starts: a view's is its chain's, a given one is the shot's
    for k in 0..u[H_NCH] {
        let sh = u[(u[H_SHOWN] + k) as usize];
        let mut v = 0u32;
        if sh != k {
            v = chain_of(st, &r, sh);
        } else {
            let mut gj = 0xFFFF_FFFFu32;
            for j in 0..inp[I_NG] {
                if inp[(inp[I_GIDS] + j) as usize] == k {
                    gj = j;
                }
            }
            if gj != NONE {
                v = inp[(inp[I_GIVEN] + s * inp[I_NG] + gj) as usize];
            } else {
                let lo = u[(u[H_STATES] + 2 * k) as usize];
                let hi = u[(u[H_STATES] + 2 * k + 1) as usize];
                v = pick::<F>(f, &mut r, u[H_F_INIT] + lo, u[H_F_INIT] + hi);
            }
        }
        set_chain(st, &r, k, v);
    }
    r[NEXT] = NONE;
    r[NEXTEV] = NONE;
    if u[H_NLS] > 0 {
        if (r[MODE] & M_PINS) != 0 {
            let mut first = 0xFFFF_FFFFu32;
            if r[PI] < r[PE] {
                first = inp[(inp[I_PINS] + r[PI]) as usize];
            }
            wait(u, &mut r, first);
        } else {
            jump::<F>(u, f, &mut r, F::new(0.0));
        }
    }
    aim(u, inp, &mut r);
    let nev = u[H_NEV];
    // One step at a time: what is due at event i, else the stretch's next gate, else the event. Each kind of work has one
    // site below, as CubeCL inlines every call (a copy per call site measured 4.1 MB of CUDA source and a 65 s compile).
    r[PG] = NONE;
    r[PAP] = NONE;
    r[PCA] = NONE;
    let mut i = 0u32;
    let mut g = 0xFFFF_FFFFu32;
    while i <= nev {
        let eb = (u[H_EV] + 8 * i) as usize;
        let mut kind = 6u32;
        if i < nev {
            kind = u[eb];
        }
        if g == NONE {
            if i < nev {
                reseed(&mut r, 0u32, i);
            }
            g = 0u32;
            if kind == 0 {
                g = u[eb + 1];
            }
        }
        due(u, &mut r, i);
        if r[DUE] == 1 && (kind != 0 || r[DUEG] == g) {
            meet::<F>(u, f, inp, &mut r, &mut x);
        } else if kind == 0 && g < u[eb + 2] {
            r[PG] = g;
            r[PGF] = 0u32;
            g += 1;
        } else {
            if kind == 1 {
                let rec = u[eb + 2];
                if rec >= r[NREC] {
                    sync::<F>(u, f, st, &mut r);
                }
                if bit_of(st, &r, r[OREC], rec) == 1 {
                    r[PG] = u[eb + 1];
                    r[PGF] = 1u32;
                }
            } else if kind == 2 {
                read::<F>(u, f, st, &mut r, &mut bf, u[eb + 1], u[eb + 2], u[eb + 3], w2);
                if (u[H_FLAGS] & F_RECMOD) != 0 {
                    sync::<F>(u, f, st, &mut r);
                }
                    } else if kind == 3 {
                    let site = u[eb + 1];
                    let t = u[eb + 4];
                    let mut set = 0u32;
                    if site < u[H_NSITEMOD] {
                        set = u[(u[H_SITEMOD] + site) as usize];
                    }
                    let signed = u[(u[H_TF] + 2 * t) as usize] != 0;
                    let mut off = false;
                    if signed && set != 0 {
                        off = mult::<F>(u, f, st, &r, set - 1) == F::new(0.0);
                    }
                    let mut hit = 0xFFFF_FFFFu32;
                    let lo = u[(u[H_TPTR] + t) as usize];
                    if (r[MODE] & M_REPLAY) != 0 {
                        if r[FI] < r[FE] {
                            if inp[(inp[I_FAULTS] + 2 * r[FI]) as usize] == site {
                                hit = lo + inp[(inp[I_FAULTS] + 2 * r[FI] + 1) as usize];
                            }
                        }
                        if signed {
                            let mut neg = u[(u[H_TF] + 2 * t + 1) as usize] != 0 && !off;
                            if hit != NONE {
                                neg = f[(u[H_F_BW] + hit) as usize] < F::new(0.0);
                            }
                            if neg {
                                x[0] = -x[0];
                            }
                        }
                        if hit != NONE {
                            r[FI] += 1;
                            aim(u, inp, &mut r);
                        }
                    } else if !off {
                        let mut m = F::new(1.0);
                        if set != 0 {
                            m = mult::<F>(u, f, st, &r, set - 1);
                        }
                        hit = draw::<F>(u, f, &mut r, &mut x, t, m);
                    }
                    if hit != NONE {
                        // (a chain the site sets is read by nothing its branch does: set before the branch runs)
                        r[PAP] = hit;
                        r[PA] = u[eb + 2];
                        r[PB] = u[eb + 3];
                        if set != 0 && set - 1 < u[H_NMODFIRE] {
                            let chain = u[(u[H_MODFIRE] + 2 * (set - 1)) as usize];
                            if chain != NONE {
                                let state = u[(u[H_MODFIRE] + 2 * (set - 1) + 1) as usize];
                                let mut v = state;
                                if state == NONE {
                                    v = hit - lo + 1;
                                }
                                set_chain(st, &r, chain, v);
                            }
                        }
                    }
                } else if kind == 4 {
                    let k = u[eb + 4];
                    let base = u[H_F_MATS] + u[(u[H_MATPTR] + u[eb + 3]) as usize];
                    for c in u[eb + 1]..u[eb + 1] + u[eb + 2] {
                        let sv = chain_of(st, &r, c);
                        let v = pick::<F>(f, &mut r, base + sv * k, base + (sv + 1) * k);
                        set_chain(st, &r, c, v);
                    }
                } else if kind == 5 {
                    let li = u[eb + 1];
                    let row = u[(u[H_LK] + 10 * li + 4) as usize];
                    let mut rate = f[(u[H_F_LRATE] + row) as usize];
                    if row < u[H_NLEAKMOD] {
                        let m = u[(u[H_LEAKMOD] + row) as usize];
                        if m != 0 {
                            rate = rate * mult::<F>(u, f, st, &r, m - 1);
                        }
                    }
                    if unif::<F>(&mut r) < rate {
                        r[PCA] = li;
                        x[1] = F::min(rate, F::new(1.0));
                    }
                } else if kind == 7 {
                    let ch = u[eb + 1];
                    let bitn = u[eb + 2];
                    let last = (st[qi(&r, u[eb + 3])] >> 3u32) & 1u32;
                    let cv = chain_of(st, &r, ch);
                    set_chain(st, &r, ch, (cv & !(1u32 << bitn)) | (last << bitn));
                }
            i += 1;
            g = 0xFFFF_FFFFu32;
        }
        // the one gate site: under the leakage rules when a qubit of it is out (or a conditioned gate)
        if r[PG] != NONE {
            let gi = r[PG];
            r[PG] = NONE;
            let gb = (u[H_GATE] + 4 * gi) as usize;
            let ga = u[gb + 1];
            let gq = u[gb + 2];
            let mut rules = r[PGF] == 1;
            if r[NLEAK] > 0 {
                rules = rules || leaked(st, &r, ga);
                if gq != NONE {
                    rules = rules || leaked(st, &r, gq);
                }
            }
            if rules {
                lgate::<F>(u, f, st, &mut r, &mut x, &mut bf, gi, w2);
            } else {
                tgate(st, &r, u[gb], ga, gq);
            }
        }
        if r[PAP] != NONE {
            let bi = r[PAP];
            r[PAP] = NONE;
            let qa = r[PA];
            let qb = r[PB];
            apply::<F>(u, f, st, &mut r, &mut bf, bi, qa, qb, w2);
        }
        if r[PCA] != NONE {
            let li = r[PCA];
            r[PCA] = NONE;
            let rate = x[1];
            candidate::<F>(u, f, st, &mut r, &mut x, &mut bf, li, rate, w2);
        }
    }
    sync::<F>(u, f, st, &mut r);
    // the row: records, detectors, observables, lost, status
    let row = inp[I_ROW];
    let ob = s * row;
    for j in 0..row {
        out[(ob + j) as usize] = 0u32;
    }
    let nrw = (u[H_NREC] + 31) / 32;
    if inp[I_OREC] != NONE {
        for j in 0..nrw {
            let k = (ob + inp[I_OREC] + j) as usize;
            let v = st[ix(&r, r[OREC] + j)];
            out[k] = v;
        }
    }
    if inp[I_OLOST] != NONE {
        for j in 0..nrw {
            let k = (ob + inp[I_OLOST] + j) as usize;
            let v = st[ix(&r, r[OLOST] + j)];
            out[k] = v;
        }
    }
    for t in 0..2u32 {
        let mut ng = u[H_NDET];
        let mut ptr = u[H_DETPTR];
        let mut recs = u[H_DETREC];
        let mut o = inp[I_ODET];
        let mut first = 0u32;
        if t == 1 {
            ng = u[H_NOBS];
            ptr = u[H_OBSPTR];
            recs = u[H_OBSREC];
            o = inp[I_OOBS];
            first = u[H_NDET];
        }
        if o != NONE {
            for g in 0..ng {
                let mut par = u[(u[H_QUIET] + first + g) as usize];
                for e in u[(ptr + g) as usize]..u[(ptr + g + 1) as usize] {
                    par ^= bit_of(st, &r, r[OREC], u[(recs + e) as usize]);
                }
                let k = (ob + o + g / 32) as usize;
                out[k] = out[k] | (par << (g % 32));
            }
        }
    }
    let k = (ob + inp[I_OSTAT]) as usize;
    out[k] = r[FAIL];
    wout[s as usize] = x[0];
}

/// Shot `ABSOLUTE_POS` of the launch, its state in global memory: tiles of 32 shots, word i of shot s at
/// ((s / 32) * words + i) * 32 + s % 32, so a warp reads one line a word.
#[cube(launch)]
pub fn shots<F: Float>(u: &Array<u32>, f: &Array<F>, inp: &Array<u32>, st: &mut Array<u32>, out: &mut Array<u32>, wout: &mut Array<F>, #[comptime] w2: usize) {
    let s = ABSOLUTE_POS as u32;
    if s >= inp[I_NJOB] {
        terminate!();
    }
    let words = inp[I_WORDS];
    let lo = ((s >> 5u32) * words * 32u32 + (s & 31u32)) as usize;
    let mut sl = st.slice_mut(lo, lo + ((words - 1) * 32u32 + 1) as usize);
    body::<F>(u, f, inp, &mut sl, out, wout, s, 32u32, w2);
}
