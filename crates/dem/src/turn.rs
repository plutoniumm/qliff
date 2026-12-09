//! The add-up walk of `qliff.noise.Turn`: which coherent turns are one rotation, where each sum's site goes, and which
//! sets of sites interfere; the rates stay in Python.
//!
//! Purified form: a read is a CNOT onto a fresh record qubit, a reset a SWAP with a fresh |0>, so the circuit is one
//! Clifford V on N qubits from |0...0>. A Pauli P at a place pulls back to beta = V_<^dag P V_<; its X part sigma is the
//! error's full syndrome: two errors give the same state iff their sigma are equal, and then beta_2 = e beta_1 on
//! |0...0>, e = +-1.
//!
//! 1. A turn joins every open sum whose weighted elements each have the sigma of one of the turn's local Paulis and
//!    that holds one the turn turns about; the sum is mapped into the turn's frame. A sum only some of whose elements
//!    match goes apart, a part per element. An element with sigma 0 is a phase.
//! 2. A sum's site is at its last turn: its branches are its weighted elements that flip a record or change the final state.
//! 3. Relations: up to four elements of different sites whose sigma XOR to 0. Each split into a ket and a bra error set
//!    (`combos`) is a cross term the sites leave out, with phase <0| beta_B^dag beta_A |0>.
//!
//! Element index e = 4 a + b, a and b in I, X, Y, Z (0..3) on the turn's first and second qubit; a one-qubit turn uses b
//! only (e = 1, 2, 3: the quaternion's X, Y, Z).
use qliff_core::error::invalid;
use qliff_core::program::NONE;
use qliff_core::rng::{splitmix_finalize, GOLDEN};
use qliff_core::Result;
use std::collections::HashMap;

/// A Pauli i^k X^x Z^z on the purified qubits, as sorted coordinate lists.
#[derive(Clone, Default, Debug)]
pub struct Pauli {
    pub x: Vec<u32>,
    pub z: Vec<u32>,
    pub k: u8,
}

fn xor(a: &[u32], b: &[u32]) -> Vec<u32> {
    let (mut i, mut j, mut out) = (0, 0, Vec::with_capacity(a.len() + b.len()));
    while i < a.len() && j < b.len() {
        match a[i].cmp(&b[j]) {
            std::cmp::Ordering::Less => {
                out.push(a[i]);
                i += 1
            }
            std::cmp::Ordering::Greater => {
                out.push(b[j]);
                j += 1
            }
            std::cmp::Ordering::Equal => {
                i += 1;
                j += 1
            }
        }
    }
    out.extend_from_slice(&a[i..]);
    out.extend_from_slice(&b[j..]);
    out
}

fn meet(a: &[u32], b: &[u32]) -> usize {
    let (mut i, mut j, mut n) = (0, 0, 0);
    while i < a.len() && j < b.len() {
        match a[i].cmp(&b[j]) {
            std::cmp::Ordering::Less => i += 1,
            std::cmp::Ordering::Greater => j += 1,
            std::cmp::Ordering::Equal => {
                n += 1;
                i += 1;
                j += 1
            }
        }
    }
    n
}

/// P1 P2 = i^(k1 + k2 + 2 |z1 & x2|) X^(x1 ^ x2) Z^(z1 ^ z2)
pub fn mul(a: &Pauli, b: &Pauli) -> Pauli {
    Pauli { x: xor(&a.x, &b.x), z: xor(&a.z, &b.z), k: ((a.k as usize + b.k as usize + 2 * meet(&a.z, &b.x)) % 4) as u8 }
}

const BITS: [(u8, u8); 4] = [(0, 0), (1, 0), (1, 1), (0, 1)];
fn index(x: u8, z: u8) -> u8 {
    match (x, z) {
        (0, 0) => 0,
        (1, 0) => 1,
        (1, 1) => 2,
        _ => 3,
    }
}
/// The element P Q (up to phase) of two elements of one frame.
pub fn times(p: u8, q: u8) -> u8 {
    let (pa, pb, qa, qb) = (BITS[(p >> 2) as usize], BITS[(p & 3) as usize], BITS[(q >> 2) as usize], BITS[(q & 3) as usize]);
    (index(pa.0 ^ qa.0, pa.1 ^ qa.1) << 2) | index(pb.0 ^ qb.0, pb.1 ^ qb.1)
}

pub struct Input<'a> {
    pub n: usize,
    pub kind: &'a [u8],
    pub code: &'a [u8],
    pub a: &'a [u32],
    pub b: &'a [u32],
    pub cond: &'a [u32],
    /// per turn: its place (3 op + 2 after), its qubits (q1 = NONE for one), the elements it turns about (bit e - 1)
    pub key: &'a [i64],
    pub q0: &'a [u32],
    pub q1: &'a [u32],
    pub sup: &'a [u16],
    pub det_ptr: &'a [u32],
    pub det_rec: &'a [u32],
    /// largest relation (0: none) and largest order of a cross term in the amplitudes
    pub max_size: usize,
    pub max_order: usize,
}

/// Nodes: kind 0 a turn, 1 part `b` of node `a`, 2 node `a` (map `ma`) after node `b` (map `mb`); a map sends element e
/// to sign x element |m_e| of the frame (0: none; several add). Sites: one per sum, at its last turn.
#[derive(Default)]
pub struct Walk {
    pub kind: Vec<u8>,
    pub na: Vec<u32>,
    pub nb: Vec<u32>,
    pub ma: Vec<u32>,
    pub mb: Vec<u32>,
    pub maps: Vec<[i8; 16]>,
    pub site_turn: Vec<u32>,
    pub site_node: Vec<u32>,
    /// the weighted elements that flip a record or change the final state (the branches), and all weighted ones
    pub site_mask: Vec<u16>,
    pub site_all: Vec<u16>,
    /// per site and element: the branch its amplitude adds to (0: a phase) and m, beta_e = i^m beta_rep on the state
    pub site_rep: Vec<u8>,
    pub site_phase: Vec<u8>,
    /// relations: members (site, element tau) in CSR; combos: relation, per member (P, Q), phase m (i^m)
    pub rel_ptr: Vec<u32>,
    pub rel_site: Vec<u32>,
    pub rel_tau: Vec<u8>,
    pub combo_rel: Vec<u32>,
    pub combo_pq: Vec<u8>,
    pub combo_m: Vec<u8>,
    /// the ket's set flips no record and leaves the final state (its footprint is empty)
    pub combo_empty: Vec<u8>,
}

struct Planes {
    w: usize,
    x: Vec<u64>,
    z: Vec<u64>,
    k0: Vec<u64>,
    k1: Vec<u64>,
}

impl Planes {
    fn new(cols: usize, frames: usize) -> Self {
        let w = frames.div_ceil(64).max(1);
        Planes { w, x: vec![0; cols * w], z: vec![0; cols * w], k0: vec![0; w], k1: vec![0; w] }
    }
    fn col(&self, c: usize) -> std::ops::Range<usize> {
        c * self.w..(c + 1) * self.w
    }
    fn swap(&mut self, a: usize, b: usize) {
        for i in 0..self.w {
            self.x.swap(a * self.w + i, b * self.w + i);
            self.z.swap(a * self.w + i, b * self.w + i);
        }
    }
    // k += v (v a plane of 0 / 1), k += 2 v
    fn add1(&mut self, v: &[u64]) {
        for i in 0..self.w {
            self.k1[i] ^= self.k0[i] & v[i];
            self.k0[i] ^= v[i];
        }
    }
    fn add2(&mut self, v: &[u64]) {
        for i in 0..self.w {
            self.k1[i] ^= v[i];
        }
    }
    /// forward conjugation U P U^dag of every frame by gate `code` on columns a, b
    fn conj(&mut self, code: u8, a: usize, b: usize) -> Result<()> {
        let w = self.w;
        // b's columns only for a two-qubit gate: a one-qubit gate's b is a sentinel, and (b + 1) * w overflows on wasm
        let ra = self.col(a);
        match code {
            0 => {
                let t: Vec<u64> = (0..w).map(|i| self.x[ra.start + i] & self.z[ra.start + i]).collect();
                self.add2(&t);
                for i in 0..w {
                    let (xa, za) = (self.x[ra.start + i], self.z[ra.start + i]);
                    self.x[ra.start + i] = za;
                    self.z[ra.start + i] = xa;
                }
            }
            1 | 2 => {
                let v: Vec<u64> = self.x[ra.clone()].to_vec();
                self.add1(&v);
                if code == 2 {
                    self.add2(&v);
                }
                for i in 0..w {
                    self.z[ra.start + i] ^= self.x[ra.start + i];
                }
            }
            3 => {
                let v: Vec<u64> = self.z[ra.clone()].to_vec();
                self.add2(&v)
            }
            4 => {
                let v: Vec<u64> = (0..w).map(|i| self.x[ra.start + i] ^ self.z[ra.start + i]).collect();
                self.add2(&v)
            }
            5 => {
                let v: Vec<u64> = self.x[ra.clone()].to_vec();
                self.add2(&v)
            }
            6 => {
                let rb = self.col(b);
                for i in 0..w {
                    self.x[rb.start + i] ^= self.x[ra.start + i];
                    self.z[ra.start + i] ^= self.z[rb.start + i];
                }
            }
            7 => {
                let rb = self.col(b);
                let t: Vec<u64> = (0..w).map(|i| self.x[ra.start + i] & self.x[rb.start + i]).collect();
                self.add2(&t);
                for i in 0..w {
                    let (xa, xb) = (self.x[ra.start + i], self.x[rb.start + i]);
                    self.z[ra.start + i] ^= xb;
                    self.z[rb.start + i] ^= xa;
                }
            }
            8 => self.swap(a, b),
            _ => return invalid("a gate under Turn", "be one of H S S_DAG X Y Z CX CZ SWAP", code),
        }
        Ok(())
    }
    fn set(&mut self, c: usize, g: usize, x: bool, z: bool) {
        let (i, bit) = (c * self.w + g / 64, 1u64 << (g % 64));
        if x {
            self.x[i] |= bit;
        }
        if z {
            self.z[i] |= bit;
        }
    }
    fn ones(&self, c: usize, xs: bool) -> impl Iterator<Item = usize> + '_ {
        let p = if xs { &self.x } else { &self.z };
        p[self.col(c)].iter().enumerate().flat_map(|(wi, &word)| {
            let mut v = word;
            std::iter::from_fn(move || {
                if v == 0 {
                    return None;
                }
                let t = v.trailing_zeros() as usize;
                v &= v - 1;
                Some(wi * 64 + t)
            })
        })
    }
}

/// Inverse gate (pullback = forward conjugation by the inverse).
fn inverse(code: u8) -> u8 {
    match code {
        1 => 2,
        2 => 1,
        c => c,
    }
}

const K_MEAS: u8 = 1;
const M: u8 = 0;
const R: u8 = 2;

struct Gens {
    pauli: Vec<Pauli>,
    flips: Vec<Vec<u32>>,
}

fn generators(inp: &Input, order: &[usize], gstart: &[usize], ng: usize) -> Result<Gens> {
    let (n, ops) = (inp.n, inp.kind.len());
    // purified layout: a record qubit per read, a fresh qubit per reset
    let (mut rec, mut fresh, mut nr, mut nf) = (vec![NONE; ops], vec![NONE; ops], 0u32, 0u32);
    let mut recs = Vec::new();
    for i in 0..ops {
        if inp.kind[i] == K_MEAS {
            if inp.code[i] != R {
                rec[i] = nr;
                recs.push(i);
                nr += 1;
            }
            if inp.code[i] != M {
                fresh[i] = nf;
                nf += 1;
            }
        }
    }
    let cols = n + nr as usize + nf as usize;
    let (recq, freshq) = (|i: usize| n + rec[i] as usize, |i: usize| n + nr as usize + fresh[i] as usize);
    let mut at: HashMap<i64, Vec<usize>> = HashMap::new();
    for &t in order {
        at.entry(inp.key[t]).or_default().push(t);
    }
    let put = |p: &mut Planes, t: usize| {
        let qs = if inp.q1[t] == NONE { vec![inp.q0[t]] } else { vec![inp.q0[t], inp.q1[t]] };
        for (s, &q) in qs.iter().enumerate() {
            p.set(q as usize, gstart[t] + 2 * s, true, false);
            p.set(q as usize, gstart[t] + 2 * s + 1, false, true);
        }
    };
    let mut p = Planes::new(cols, ng);
    for i in (0..ops).rev() {
        if let Some(ts) = at.get(&(3 * i as i64 + 2)) {
            for &t in ts {
                put(&mut p, t);
            }
        }
        let (a, b) = (inp.a[i] as usize, inp.b[i] as usize);
        if inp.kind[i] == K_MEAS {
            if inp.code[i] != M {
                p.swap(a, freshq(i));
            }
            if inp.code[i] != R {
                p.conj(6, a, recq(i))?;
            }
        } else if inp.cond[i] != 0 {
            let r = recq(recs[inp.cond[i] as usize - 1]);
            match inp.code[i] {
                3 => p.conj(6, r, a)?,
                5 => p.conj(7, r, a)?,
                4 => {
                    p.conj(2, a, 0)?;
                    p.conj(6, r, a)?;
                    p.conj(1, a, 0)?
                }
                c => return invalid("a conditioned gate under Turn", "be a Pauli (X, Y or Z)", c),
            }
        } else {
            p.conj(inverse(inp.code[i]), a, b)?;
        }
        if let Some(ts) = at.get(&(3 * i as i64)) {
            for &t in ts {
                put(&mut p, t);
            }
        }
    }
    let mut pauli = vec![Pauli::default(); ng];
    for c in 0..cols {
        for g in p.ones(c, true).collect::<Vec<_>>() {
            pauli[g].x.push(c as u32);
        }
        for g in p.ones(c, false).collect::<Vec<_>>() {
            pauli[g].z.push(c as u32);
        }
    }
    for (g, pl) in pauli.iter_mut().enumerate() {
        pl.k = (((p.k0[g / 64] >> (g % 64)) & 1) | (((p.k1[g / 64] >> (g % 64)) & 1) << 1)) as u8;
    }
    // forward: the records each flips (frames, no phases)
    let mut f = Planes::new(n, ng);
    let mut flips = vec![Vec::new(); ng];
    // a qubit whose Z the state holds (read or reset, and since then only gates that keep its Z)
    let mut settled = vec![false; n];
    for i in 0..ops {
        if let Some(ts) = at.get(&(3 * i as i64)) {
            for &t in ts {
                put(&mut f, t);
            }
        }
        let (a, b) = (inp.a[i] as usize, inp.b[i] as usize);
        if inp.kind[i] == K_MEAS {
            if inp.code[i] != R {
                for g in f.ones(a, true).collect::<Vec<_>>() {
                    flips[g].push(rec[i]);
                }
            }
            if inp.code[i] != M {
                let r = f.col(a);
                f.x[r.clone()].fill(0);
                f.z[r].fill(0);
            }
            settled[a] = true;
        } else if inp.cond[i] == 0 {
            f.conj(inp.code[i], a, b)?;
            match inp.code[i] {
                0 => settled[a] = false,
                6 => settled[b] = false,
                8 => settled.swap(a, b),
                _ => {}
            }
        }
        if let Some(ts) = at.get(&(3 * i as i64 + 2)) {
            for &t in ts {
                put(&mut f, t);
            }
        }
    }
    // the final state is read too: what each leaves at the end, as flips past the records (nr + 2 q its X on q, + 1 its Z);
    // a Z on a settled qubit is a phase there
    for q in 0..n {
        for g in f.ones(q, true).collect::<Vec<_>>() {
            flips[g].push(nr + 2 * q as u32);
        }
        if !settled[q] {
            for g in f.ones(q, false).collect::<Vec<_>>() {
                flips[g].push(nr + 2 * q as u32 + 1);
            }
        }
    }
    Ok(Gens { pauli, flips })
}

struct Elem {
    p: Pauli,
    h: u64,
    flips: Vec<u32>,
}

fn salt(c: u32) -> u64 {
    splitmix_finalize((c as u64 + 1).wrapping_mul(GOLDEN))
}

fn elements(inp: &Input, gens: &Gens, gstart: &[usize]) -> Vec<Vec<Elem>> {
    let one = |g0: usize, d: u8| -> (Pauli, Vec<u32>) {
        let (px, pz) = (&gens.pauli[g0], &gens.pauli[g0 + 1]);
        match d {
            0 => (Pauli::default(), Vec::new()),
            1 => (px.clone(), gens.flips[g0].clone()),
            3 => (pz.clone(), gens.flips[g0 + 1].clone()),
            _ => {
                let mut y = mul(px, pz);
                y.k = (y.k + 1) % 4; // Y = i X Z
                (y, xor(&gens.flips[g0], &gens.flips[g0 + 1]))
            }
        }
    };
    (0..inp.key.len())
        .map(|t| {
            let two = inp.q1[t] != NONE;
            (1..if two { 16 } else { 4 })
                .map(|e: u8| {
                    let (lo, lf) = one(gstart[t] + if two { 2 } else { 0 }, e & 3);
                    let (p, flips) = if two {
                        let (hi, hf) = one(gstart[t], e >> 2);
                        (mul(&hi, &lo), xor(&hf, &lf))
                    } else {
                        (lo, lf)
                    };
                    let h = p.x.iter().fold(0u64, |h, &c| h ^ salt(c));
                    Elem { p, h, flips }
                })
                .collect()
        })
        .collect()
}

#[derive(Clone)]
struct Sum {
    frame: usize,
    mask: u16,
    node: u32,
    alive: bool,
}

/// The sign e of beta_t |0...0> = e beta_r |0...0> for equal sigma, e = i^(kt - kr); None when that is +-i (the two
/// anticommute: a phase that adds as a probability, never as an amplitude).
fn sign(r: &Pauli, t: &Pauli) -> Option<i8> {
    match (4 + t.k as i32 - r.k as i32) % 4 {
        0 => Some(1),
        2 => Some(-1),
        _ => None,
    }
}

fn closure(mut m: u16) -> u16 {
    loop {
        let mut more = m;
        for p in 1..16u8 {
            for q in 1..16u8 {
                if m >> (p - 1) & 1 == 1 && m >> (q - 1) & 1 == 1 && p != q {
                    more |= 1 << (times(p, q) - 1);
                }
            }
        }
        if more == m {
            return m;
        }
        m = more;
    }
}

pub fn walk(inp: &Input) -> Result<Walk> {
    let nt = inp.key.len();
    if inp.q0.len() != nt || inp.q1.len() != nt || inp.sup.len() != nt {
        return invalid("Turn's places", "give a key, qubits and support per turn", nt);
    }
    let mut order: Vec<usize> = (0..nt).collect();
    order.sort_by_key(|&t| inp.key[t]);
    let mut gstart = vec![0usize; nt];
    let mut ng = 0;
    for t in 0..nt {
        gstart[t] = ng;
        ng += if inp.q1[t] == NONE { 2 } else { 4 };
    }
    let gens = generators(inp, &order, &gstart, ng)?;
    let el = elements(inp, &gens, &gstart);
    let mut w = Walk::default();
    let mut maps: HashMap<[i8; 16], u32> = HashMap::new();
    let mut mapid = |m: [i8; 16], w: &mut Walk| -> u32 {
        *maps.entry(m).or_insert_with(|| {
            w.maps.push(m);
            (w.maps.len() - 1) as u32
        })
    };
    let ident: [i8; 16] = std::array::from_fn(|e| e as i8);
    mapid(ident, &mut w);
    let make = |w: &mut Walk, k: u8, a: u32, b: u32, ma: u32, mb: u32| -> u32 {
        w.kind.push(k);
        w.na.push(a);
        w.nb.push(b);
        w.ma.push(ma);
        w.mb.push(mb);
        (w.kind.len() - 1) as u32
    };
    let mut sums: Vec<Sum> = Vec::new();
    let mut table: HashMap<u64, Vec<(u32, u8)>> = HashMap::new();
    let elem = |s: &Sum, e: u8| -> &Elem { &el[s.frame][e as usize - 1] };
    let index_sum = |sums: &Vec<Sum>, table: &mut HashMap<u64, Vec<(u32, u8)>>, r: usize| {
        let s = &sums[r];
        for e in 1..16u8 {
            if s.mask >> (e - 1) & 1 == 1 && !el[s.frame][e as usize - 1].p.x.is_empty() {
                table.entry(el[s.frame][e as usize - 1].h).or_default().push((r as u32, e));
            }
        }
    };
    for &t in &order {
        let ne = el[t].len() as u8;
        let sup = inp.sup[t] & ((1u16 << ne) - 1);
        if sup == 0 {
            continue;
        }
        // candidates: sums with a weighted element of sigma != 0 equal to one of this turn's
        let mut by: Vec<(u32, Vec<(u8, u8, i8)>)> = Vec::new();
        let mut seen: HashMap<u32, usize> = HashMap::new();
        for et in 1..=ne {
            let te = &el[t][et as usize - 1];
            if te.p.x.is_empty() {
                continue;
            }
            if let Some(v) = table.get(&te.h) {
                for &(r, er) in v {
                    let s = &sums[r as usize];
                    if !s.alive || s.mask >> (er - 1) & 1 == 0 || elem(s, er).p.x != te.p.x {
                        continue;
                    }
                    let Some(sg) = sign(&elem(s, er).p, &te.p) else { continue };
                    let i = *seen.entry(r).or_insert_with(|| {
                        by.push((r, Vec::new()));
                        by.len() - 1
                    });
                    // several elements may share this sigma (they differ by a stabiliser): the element itself first, then one the turn turns about
                    let rank = |e: u8| (el[t][e as usize - 1].p.z == elem(s, er).p.z, sup >> (e - 1) & 1 == 1);
                    match by[i].1.iter().position(|m| m.0 == er) {
                        None => by[i].1.push((er, et, sg)),
                        Some(j) if rank(et) > rank(by[i].1[j].1) => by[i].1[j] = (er, et, sg),
                        _ => {}
                    }
                }
            }
        }
        by.sort_by_key(|b| b.0);
        let zero: Vec<u8> = (1..=ne).filter(|&e| el[t][e as usize - 1].p.x.is_empty()).collect();
        let mut hits: Vec<(u32, Vec<(u8, u8, i8)>)> = Vec::new();
        for (r, mut m) in by {
            let s = sums[r as usize].clone();
            // weighted elements with sigma 0 match the turn's sigma-0 element (a phase on both)
            for er in 1..16u8 {
                if s.mask >> (er - 1) & 1 == 1 && elem(&s, er).p.x.is_empty() {
                    let fit = |&&et: &&u8| sign(&elem(&s, er).p, &el[t][et as usize - 1].p).is_some();
                    let pick = zero.iter().filter(fit).find(|&&et| el[t][et as usize - 1].p.z == elem(&s, er).p.z).or(zero.iter().find(fit));
                    if let Some(&et) = pick {
                        m.push((er, et, sign(&elem(&s, er).p, &el[t][et as usize - 1].p).unwrap()));
                    }
                }
            }
            let over = m.iter().any(|&(er, et, _)| sup >> (et - 1) & 1 == 1 && !elem(&s, er).p.x.is_empty());
            if m.len() == s.mask.count_ones() as usize {
                let own = m.iter().all(|&(er, et, _)| elem(&s, er).p.z == el[t][et as usize - 1].p.z);
                if over || own {
                    hits.push((r, m));
                }
            } else if over {
                // it goes apart: a part per weighted element (a phase part is dropped); the parts that match join
                sums[r as usize].alive = false;
                for er in 1..16u8 {
                    if s.mask >> (er - 1) & 1 == 0 || elem(&s, er).p.x.is_empty() {
                        continue;
                    }
                    let node = make(&mut w, 1, s.node, er as u32, 0, 0);
                    sums.push(Sum { frame: s.frame, mask: 1 << (er - 1), node, alive: true });
                    let r2 = (sums.len() - 1) as u32;
                    if let Some(&mm) = m.iter().find(|x| x.0 == er) {
                        hits.push((r2, vec![mm]));
                    } else {
                        index_sum(&sums, &mut table, r2 as usize);
                    }
                }
            }
        }
        let live = (1..=ne).any(|e| sup >> (e - 1) & 1 == 1 && !el[t][e as usize - 1].p.x.is_empty());
        if hits.is_empty() && !live {
            continue; // a turn about Paulis that are phases on the state, alone
        }
        let c = make(&mut w, 0, t as u32, 0, 0, 0);
        let mut keep = sup;
        let mut cur: Option<(u32, u32)> = None;
        for (r, m) in hits {
            let mut mm = [0i8; 16];
            for (er, et, sg) in m {
                mm[er as usize] = sg * et as i8; // element er of the sum is sg x element et of the turn's frame
                keep |= 1 << (et - 1);
            }
            let op = (sums[r as usize].node, mapid(mm, &mut w));
            cur = Some(match cur {
                None => op,
                Some(cu) => (make(&mut w, 2, cu.0, op.0, cu.1, op.1), 0),
            });
            sums[r as usize].alive = false;
        }
        let node = match cur {
            None => c,
            Some(cu) => make(&mut w, 2, c, cu.0, 0, cu.1),
        };
        sums.push(Sum { frame: t, mask: closure(keep), node, alive: true });
        index_sum(&sums, &mut table, sums.len() - 1);
    }
    for s in sums.iter().filter(|s| s.alive) {
        let mut branch = 0u16;
        for e in 1..16u8 {
            if s.mask >> (e - 1) & 1 == 1 && !elem(s, e).flips.is_empty() {
                branch |= 1 << (e - 1);
            }
        }
        if branch == 0 {
            continue;
        }
        // elements with one sigma are one branch, their amplitudes added (i^m each)
        let (mut rep, mut ph) = ([0u8; 16], [0u8; 16]);
        let mut bmask = 0u16;
        for e in 1..16u8 {
            if s.mask >> (e - 1) & 1 == 0 {
                continue;
            }
            let pe = &elem(s, e).p;
            let into = if pe.x.is_empty() { None } else { (1..e).find(|&f| s.mask >> (f - 1) & 1 == 1 && elem(s, f).p.x == pe.x) };
            let (r_, base) = match into {
                Some(f) => (rep[f as usize], f),
                None if pe.x.is_empty() => (0, 0),
                None => (e, e),
            };
            rep[e as usize] = r_;
            if r_ == 0 {
                ph[e as usize] = pe.k; // a phase: beta_e = i^k on the state
            } else if base != e {
                // beta_e |0> = i^(ke - kb) beta_base |0>
                let pr = &elem(s, base).p;
                ph[e as usize] = ((4 + pe.k as i32 - pr.k as i32 + ph[base as usize] as i32) % 4) as u8;
            }
            if r_ == e && !elem(s, e).flips.is_empty() {
                bmask |= 1 << (e - 1);
            }
        }
        w.site_rep.extend_from_slice(&rep);
        w.site_phase.extend_from_slice(&ph);
        let branch = bmask;
        w.site_turn.push(s.frame as u32);
        w.site_node.push(s.node);
        w.site_mask.push(branch);
        w.site_all.push(s.mask);
    }
    if inp.max_size > 0 {
        relations(inp, &el, &mut w)?;
    }
    Ok(w)
}

/// The pair options (P, Q, order) of a site for sigma class `h`: P Q has that sigma, P and Q the site's branch
/// representatives (0 the identity); order 1 for (I, R) and (R, I), 2 for two branches.
fn options(reps: &[(u8, u64)], h: u64) -> Vec<(u8, u8, u8)> {
    let mut out = Vec::new();
    for &(r, hr) in reps {
        if hr == h {
            out.push((0, r, 1));
            out.push((r, 0, 1));
        }
    }
    for &(p, hp) in reps {
        for &(q, hq) in reps {
            if p != q && hp ^ hq == h {
                out.push((p, q, 2));
            }
        }
    }
    out
}

fn relations(inp: &Input, el: &[Vec<Elem>], w: &mut Walk) -> Result<()> {
    let ns = w.site_turn.len();
    let nd = inp.det_ptr.len().saturating_sub(1);
    let mut by_rec: HashMap<u32, Vec<u32>> = HashMap::new();
    for d in 0..nd {
        for &r in &inp.det_rec[inp.det_ptr[d] as usize..inp.det_ptr[d + 1] as usize] {
            by_rec.entry(r).or_default().push(d as u32);
        }
    }
    let foot = |flips: &[u32]| -> Vec<u32> {
        let mut f: Vec<u32> = Vec::new();
        for r in flips {
            if let Some(ds) = by_rec.get(r) {
                f = xor(&f, &{
                    let mut v = ds.clone();
                    v.sort_unstable();
                    v
                });
            }
        }
        f
    };
    // the candidates: (site, sigma class tau) with some pair option; tau names an element of the class
    struct Cand {
        site: u32,
        tau: u8,
        h: u64,
        foot: Vec<u32>,
        /// a branch's own class (an option of order 1); else only two branches' product
        one: bool,
    }
    let mut cands = Vec::new();
    let mut reps_of: Vec<Vec<(u8, u64)>> = Vec::with_capacity(ns);
    for s in 0..ns {
        let t = w.site_turn[s] as usize;
        let reps: Vec<(u8, u64)> = (1..16u8)
            .filter(|&e| w.site_all[s] >> (e - 1) & 1 == 1 && w.site_rep[16 * s + e as usize] == e)
            .map(|e| (e, el[t][e as usize - 1].h))
            .collect();
        let mut seen: std::collections::HashSet<u64> = std::collections::HashSet::new();
        let mut add = |tau: u8, flips: Vec<u32>, h: u64, one: bool| {
            if h != 0 && seen.insert(h) {
                cands.push(Cand { site: s as u32, tau, h, foot: foot(&flips), one });
            }
        };
        for &(r, h) in &reps {
            add(r, el[t][r as usize - 1].flips.clone(), h, true);
        }
        for &(p, hp) in &reps {
            for &(q, hq) in &reps {
                if p < q {
                    add(times(p, q), xor(&el[t][p as usize - 1].flips, &el[t][q as usize - 1].flips), hp ^ hq, false);
                }
            }
        }
        reps_of.push(reps);
    }
    let mut found: Vec<Vec<usize>> = Vec::new();
    let mut by_h: HashMap<u64, Vec<usize>> = HashMap::new();
    for (i, c) in cands.iter().enumerate() {
        if c.h != 0 {
            by_h.entry(c.h).or_default().push(i);
        }
    }
    if inp.max_size >= 2 {
        for v in by_h.values() {
            for (x, &i) in v.iter().enumerate() {
                for &j in &v[x + 1..] {
                    if cands[i].site != cands[j].site {
                        found.push(vec![i, j]);
                    }
                }
            }
        }
    }
    if inp.max_size >= 3 {
        // touching pairs share a detector or observable, built from branches' own classes (a product of two branches is
        // found as the third of a pair); a relation of two products of two is eighth order
        let mut by_d: HashMap<u32, Vec<usize>> = HashMap::new();
        for (i, c) in cands.iter().enumerate() {
            if c.h != 0 && c.one {
                for &d in &c.foot {
                    by_d.entry(d).or_default().push(i);
                }
            }
        }
        let mut pairs: HashMap<u64, Vec<(usize, usize)>> = HashMap::new();
        let mut done: std::collections::HashSet<(usize, usize)> = std::collections::HashSet::new();
        for v in by_d.values() {
            for (x, &i) in v.iter().enumerate() {
                for &j in &v[x + 1..] {
                    let (i, j) = (i.min(j), i.max(j));
                    if cands[i].site == cands[j].site || cands[i].h == cands[j].h || !done.insert((i, j)) {
                        continue;
                    }
                    let h = cands[i].h ^ cands[j].h;
                    if let Some(ks) = by_h.get(&h) {
                        for &k in ks {
                            if k > j && cands[k].site != cands[i].site && cands[k].site != cands[j].site {
                                found.push(vec![i, j, k]);
                            }
                        }
                    }
                    if inp.max_size >= 4 {
                        pairs.entry(h).or_default().push((i, j));
                    }
                }
            }
        }
        // only touching pairs are hashed: a 4-set whose pairings never touch is missed (fine for local codes)
        let mut seen4: std::collections::HashSet<[usize; 4]> = std::collections::HashSet::new();
        for v in pairs.values() {
            for (x, &(a, b)) in v.iter().enumerate() {
                for &(c, d) in &v[x + 1..] {
                    let mut q = [a, b, c, d];
                    q.sort_unstable();
                    let sites: std::collections::HashSet<u32> = q.iter().map(|&i| cands[i].site).collect();
                    if sites.len() == 4 && seen4.insert(q) {
                        found.push(q.to_vec());
                    }
                }
            }
        }
    }
    // keep the connected ones: no proper subset XORs to 0 (else a product of smaller ones, which convolve)
    let connected = |r: &[usize]| -> bool {
        let m = r.len();
        (1..(1usize << m) - 1).all(|mask| r.iter().enumerate().filter(|(i, _)| mask >> i & 1 == 1).fold(0u64, |h, (_, &i)| h ^ cands[i].h) != 0)
    };
    found.retain(|r| connected(r));
    found.sort();
    found.dedup();
    w.rel_ptr.push(0);
    for r in &found {
        // exact check of sigma (the hash said so)
        let mut x: Vec<u32> = Vec::new();
        for &i in r {
            let t = w.site_turn[cands[i].site as usize] as usize;
            let (p, q, _o) = options(&reps_of[cands[i].site as usize], cands[i].h)[0];
            for e in [p, q] {
                if e != 0 {
                    x = xor(&x, &el[t][e as usize - 1].p.x);
                }
            }
        }
        if !x.is_empty() {
            continue;
        }
        let id = (w.rel_ptr.len() - 1) as u32;
        let opts: Vec<Vec<(u8, u8, u8)>> = r.iter().map(|&i| options(&reps_of[cands[i].site as usize], cands[i].h)).collect();
        let mut any = false;
        let mut idx = vec![0usize; r.len()];
        'combos: loop {
            let order: usize = idx.iter().zip(&opts).map(|(&j, o)| o[j].2 as usize).sum();
            if order <= inp.max_order {
                // beta_B^dag (earliest on the left) beta_A (latest on the left); places by turn key
                let place = |i: usize| inp.key[w.site_turn[cands[r[i]].site as usize] as usize];
                let mut ms: Vec<usize> = (0..r.len()).collect();
                ms.sort_by_key(|&i| (place(i), cands[r[i]].site));
                let beta = |i: usize, e: u8| -> Pauli {
                    if e == 0 {
                        Pauli::default()
                    } else {
                        el[w.site_turn[cands[r[i]].site as usize] as usize][e as usize - 1].p.clone()
                    }
                };
                let mut m = Pauli::default();
                for &i in &ms {
                    m = mul(&m, &beta(i, opts[i][idx[i]].1));
                }
                for &i in ms.iter().rev() {
                    m = mul(&m, &beta(i, opts[i][idx[i]].0));
                }
                if !m.x.is_empty() {
                    return invalid("a Turn relation", "multiply to a stabiliser", r.len());
                }
                w.combo_rel.push(id);
                for (i, o) in opts.iter().enumerate() {
                    w.combo_pq.push(o[idx[i]].0);
                    w.combo_pq.push(o[idx[i]].1);
                }
                w.combo_m.push(m.k);
                let mut f: Vec<u32> = Vec::new();
                for i in 0..r.len() {
                    let e = opts[i][idx[i]].0;
                    if e != 0 {
                        f = xor(&f, &el[w.site_turn[cands[r[i]].site as usize] as usize][e as usize - 1].flips);
                    }
                }
                w.combo_empty.push(f.is_empty() as u8);
                any = true;
            }
            for i in 0..r.len() {
                idx[i] += 1;
                if idx[i] < opts[i].len() {
                    continue 'combos;
                }
                idx[i] = 0;
            }
            break;
        }
        if any {
            for &i in r {
                w.rel_site.push(cands[i].site);
                w.rel_tau.push(cands[i].tau);
            }
            w.rel_ptr.push(w.rel_site.len() as u32);
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn run(n: usize, ops: &[(u8, u8, u32, u32)], turns: &[(i64, u32, u32, u16)], dets: &[Vec<u32>]) -> Walk {
        let (kind, code, a, b): (Vec<u8>, Vec<u8>, Vec<u32>, Vec<u32>) =
            (ops.iter().map(|o| o.0).collect(), ops.iter().map(|o| o.1).collect(), ops.iter().map(|o| o.2).collect(), ops.iter().map(|o| o.3).collect());
        let cond = vec![0u32; ops.len()];
        let (key, q0, q1, sup): (Vec<i64>, Vec<u32>, Vec<u32>, Vec<u16>) =
            (turns.iter().map(|t| t.0).collect(), turns.iter().map(|t| t.1).collect(), turns.iter().map(|t| t.2).collect(), turns.iter().map(|t| t.3).collect());
        let mut det_ptr = vec![0u32];
        let mut det_rec = Vec::new();
        for d in dets {
            det_rec.extend_from_slice(d);
            det_ptr.push(det_rec.len() as u32);
        }
        let inp = Input { n, kind: &kind, code: &code, a: &a, b: &b, cond: &cond, key: &key, q0: &q0, q1: &q1, sup: &sup, det_ptr: &det_ptr, det_rec: &det_rec, max_size: 4, max_order: 4 };
        walk(&inp).unwrap()
    }

    #[test]
    fn one_qubit_turns_through_a_z_are_one_sum() {
        let ops = [(1, 2, 0, NONE), (0, 0, 0, NONE), (0, 5, 0, NONE), (0, 0, 0, NONE), (1, 0, 0, NONE)];
        let w = run(1, &ops, &[(5, 0, NONE, 4), (8, 0, NONE, 4), (11, 0, NONE, 4)], &[vec![0]]);
        assert_eq!(w.site_turn, vec![2]);
        assert_eq!(w.kind, vec![0, 0, 2, 0, 2]);
        assert_eq!(w.site_mask[0], 1);
    }

    #[test]
    fn a_gates_own_errors_in_a_row_are_one_sum() {
        let ops = [(1, 2, 0, NONE), (1, 2, 1, NONE), (0, 0, 0, NONE), (0, 0, 1, NONE), (0, 7, 0, 1), (0, 7, 0, 1), (0, 0, 0, NONE), (0, 0, 1, NONE), (1, 0, 0, NONE), (1, 0, 1, NONE)];
        let w = run(2, &ops, &[(14, 0, 1, 1 << 14), (17, 0, 1, 1 << 14)], &[vec![0], vec![1]]);
        assert_eq!(w.site_turn.len(), 1);
        assert_eq!(w.kind, vec![0, 0, 2]);
        assert_eq!(w.site_mask[0], 1 << 14);
    }

    #[test]
    fn the_phase_of_one_state_two_ways() {
        // Y|0> = i X|0>: on |0> (a fresh qubit) Y and X are one error, with phase i, so they never join as one
        let x = Pauli { x: vec![3], z: vec![], k: 0 };
        let y = Pauli { x: vec![3], z: vec![3], k: 1 };
        assert_eq!(sign(&x, &y), None);
        assert_eq!(sign(&x, &Pauli { x: vec![3], z: vec![2], k: 2 }), Some(-1));
    }
}
