//! The noiseless reference run: record bits, the kick of every random outcome (Gidney 2021, Stim), and
//! the Z rows reset branches and failing gates read. It is the seed-0 noiseless shot: the k-th random
//! outcome is the k-th `next_bool` of `Rng::new(0)`.
//!
//! On the inverse tableau (`Inv`), row 2q + 1 is Z_q = i^e prod_i d_i^b_i s_i^a_i over destabilisers d_i
//! and stabilisers s_i: `<Z_q>` is fixed iff `b` is empty, its value is the sign, and a random outcome
//! replaces the stabiliser of the first index of `b`.
use crate::legacy::{terminal_of, Kick};
use qliff_core::bits::ones;
use qliff_core::program::{code, kind, K_GATE, K_LEAK, K_MEAS, K_NOISE, LEAK_PAIR_A, M, NONE, R};
use qliff_core::rng::Rng;
use qliff_core::tableau::{inv_mul, Inv, OP_CX, OP_CZ, OP_RESET};
use qliff_core::Program;

/// Z of a qubit over the run's basis there: `i^e` times destabilisers `b` and stabilisers `a` (ascending).
#[derive(Clone, Copy)]
pub(crate) struct Z<'a> {
    pub b: &'a [u32],
    pub a: &'a [u32],
    pub e: u8,
}

/// The `Z` rows a plan keeps, in CSR since each has few indices.
#[derive(Default, Clone)]
pub(crate) struct Rows {
    /// Per row, where its `b` indices and then its `a` indices start in `idx`.
    ptr: Vec<[u32; 2]>,
    idx: Vec<u32>,
    e: Vec<u8>,
}

impl Rows {
    pub fn is_empty(&self) -> bool {
        self.e.is_empty()
    }

    pub fn z(&self, r: u32) -> Z<'_> {
        let [at, mid] = self.ptr[r as usize];
        let end = self.ptr.get(r as usize + 1).map_or(self.idx.len(), |p| p[0] as usize);
        Z { b: &self.idx[at as usize..mid as usize], a: &self.idx[mid as usize..end], e: self.e[r as usize] }
    }

    /// Stores a tableau row (X part, then Z part) and returns its number.
    fn push(&mut self, row: &[u64], e: u8) -> u32 {
        let w = row.len() / 2;
        let at = self.idx.len() as u32;
        self.idx.extend(ones(&row[..w]));
        self.ptr.push([at, self.idx.len() as u32]);
        self.idx.extend(ones(&row[w..]));
        self.e.push(e);
        self.e.len() as u32 - 1
    }
}

#[derive(Default)]
pub(crate) struct Reference {
    pub bits: Vec<bool>,
    /// (op position, X support, Z support) of each random outcome's kick, in op order.
    pub kicks: Vec<Kick>,
    pub rows: Rows,
    /// Per measurement or reset op: [its qubit's Z row just before, the stabiliser its random outcome replaces
    /// (`NONE`: fixed)], and the outcome.
    pub meas: Vec<([u32; 2], bool)>,
    /// Per site ordinal, the Z row of slot 0 and slot 1 (`NONE`: unread).
    pub z: Vec<[u32; 2]>,
    /// Per reset that fails by state: its hidden readout in the reference.
    pub met: Vec<bool>,
    /// Per pair gate (leakage only): Z_a, X_a, Z_b, X_b before it, then Z_a, Z_b after it.
    pub gate: Vec<[u32; 6]>,
    /// Per pair way into leakage: E_a, E_b, E_a E_b before it (E = X on a CX target, else Z).
    pub way: Vec<[u32; 3]>,
    /// The tableau before every `SNAP`-th op (leakage only).
    pub snaps: Vec<Inv>,
}

pub(crate) const SNAP: usize = 256;

/// The qubit form of `v`, a row over the basis before op `pos`: per qubit, X where it anticommutes with
/// Z_q, Z where it does with X_q.
pub(crate) fn form(p: &Program, snaps: &[Inv], bits: &[bool], pos: usize, v: &[u64]) -> Vec<(u32, bool, bool)> {
    let mut t = snaps[pos / SNAP].clone();
    let mut rec = p.ops[..pos / SNAP * SNAP].iter().filter(|o| kind(o) == K_MEAS && code(o) != R).count();
    for o in &p.ops[pos / SNAP * SNAP..pos] {
        match kind(o) {
            K_GATE if o[3] == 0 || bits[o[3] as usize - 1] => t.gate(code(o) as u8, o[1] as usize, o[2] as usize),
            K_MEAS => {
                let bit = if code(o) == M { t.measure(o[1] as usize, None) } else { t.mr(o[1] as usize) };
                if code(o) != R {
                    debug_assert_eq!(bit, bits[rec]);
                    rec += 1;
                }
            }
            _ => {}
        }
    }
    let w = v.len() / 2;
    let odd = |r: &[u64]| (0..w).fold(0, |acc, k| acc ^ (v[k] & r[w + k]).count_ones() ^ (v[w + k] & r[k]).count_ones()) & 1 == 1;
    (0..p.n_qubits as usize).map(|q| (q as u32, odd(t.row(2 * q + 1).0), odd(t.row(2 * q).0))).filter(|x| x.1 || x.2).collect()
}

fn terminal(p: &Program) -> Option<Reference> {
    let ops = p.ops.iter().enumerate().filter_map(|(pos, o)| match kind(o) {
        K_GATE => Some((pos as u32, (0, code(o), o[1], o[2]))),
        K_MEAS => Some((pos as u32, (1, code(o), o[1], 0))),
        _ => None,
    });
    let (mut bits, kicks, order) = terminal_of(p.n_qubits as usize, ops)?;
    // `terminal_of` leaves each free component at 0; the seed-0 shot gives its first measured qubit the next coin
    let mut rec = vec![0usize; p.n_qubits as usize];
    for (r, &q) in order.iter().enumerate() {
        rec[q] = r;
    }
    let mut coins = Rng::new(0);
    for (_, x, _) in &kicks {
        if coins.next_bool() != bits[rec[x[0] as usize]] {
            x.iter().for_each(|&q| bits[rec[q as usize]] ^= true);
        }
    }
    Some(Reference { bits, kicks, ..Reference::default() })
}

pub(crate) fn reference(p: &Program) -> Reference {
    let n = p.n_qubits as usize;
    // slots each table resets, and slots whose Z a failing gate reads (a CZ's two, a CX's control)
    let (mut resets, mut rows) = (vec![[false; 2]; p.n_tables()], vec![[false; 2]; p.n_tables()]);
    for t in 0..p.n_tables() {
        for o in p.branches(t).flat_map(|b| p.branch(b)) {
            let (g, s) = (o[0] as u8, o[1] as usize & 1);
            resets[t][s] |= g == OP_RESET;
            rows[t][s] |= matches!(g, OP_RESET | OP_CZ | OP_CX);
            rows[t][1 - s] |= g == OP_CZ;
        }
    }
    let leaky = p.has_leak();
    let any_reset = resets.iter().any(|r| r[0] || r[1]) || leaky;
    let any_row = rows.iter().any(|r| r[0] || r[1]);
    if !any_row && !leaky {
        if let Some(found) = terminal(p) {
            return found;
        }
    }

    let mut t = Inv::new(n, 0);
    let mut out = Reference::default();
    // each qubit's Z row, shared by its sites until a gate changes it
    let mut kept = vec![NONE; n];
    let z = |t: &Inv, kept: &mut [u32], rows: &mut Rows, q: usize| {
        if kept[q] == NONE {
            let (row, e) = t.row(2 * q + 1);
            kept[q] = rows.push(row, e);
        }
        kept[q]
    };
    // X_q is row 2q
    let mut keptx = vec![NONE; n];
    let x = |t: &Inv, kept: &mut [u32], rows: &mut Rows, q: usize| {
        if kept[q] == NONE {
            let (row, e) = t.row(2 * q);
            kept[q] = rows.push(row, e);
        }
        kept[q]
    };
    let pair = |t: &Inv, rows: &mut Rows, r0: usize, r1: usize| {
        let (a, ea) = t.row(r0);
        let (b, eb) = t.row(r1);
        let mut v = a.to_vec();
        let sign = inv_mul(&mut v, b, a.len() / 2);
        rows.push(&v, (ea + eb + 2 * sign) & 3)
    };
    for (pos, o) in p.ops.iter().enumerate() {
        let a = o[1] as usize;
        if leaky && pos % SNAP == 0 {
            out.snaps.push(t.clone());
        }
        match kind(o) {
            // a conditioned gate is applied by the reference's own record
            K_GATE if o[3] == 0 || out.bits[o[3] as usize - 1] => {
                let two = leaky && o[2] != NONE;
                let b = o[2] as usize;
                let mut g = [NONE; 6];
                if two {
                    g[..4].copy_from_slice(&[z(&t, &mut kept, &mut out.rows, a), x(&t, &mut keptx, &mut out.rows, a), z(&t, &mut kept, &mut out.rows, b), x(&t, &mut keptx, &mut out.rows, b)]);
                }
                t.gate(code(o) as u8, a, o[2] as usize);
                kept[a] = NONE;
                keptx[a] = NONE;
                if let Some(b) = kept.get_mut(o[2] as usize) {
                    *b = NONE;
                    keptx[o[2] as usize] = NONE;
                }
                if two {
                    g[4] = z(&t, &mut kept, &mut out.rows, a);
                    g[5] = z(&t, &mut kept, &mut out.rows, b);
                    out.gate.push(g);
                }
            }
            K_LEAK if code(o) <= LEAK_PAIR_A => {
                // E: X on the target of the CX this way waits for, else Z
                let xq = crate::way_gate(p, pos).map(|j| &p.ops[j]).filter(|n| code(n) == OP_CX as u32).map_or(NONE, |n| n[2]);
                let (b, xa, xb) = (o[2] as usize, o[1] == xq, o[2] == xq);
                let ra = if xa { x(&t, &mut keptx, &mut out.rows, a) } else { z(&t, &mut kept, &mut out.rows, a) };
                let rb = if xb { x(&t, &mut keptx, &mut out.rows, b) } else { z(&t, &mut kept, &mut out.rows, b) };
                let ab = pair(&t, &mut out.rows, 2 * a + !xa as usize, 2 * b + !xb as usize);
                out.way.push([ra, rb, ab]);
            }
            K_LEAK if leaky => out.way.push([z(&t, &mut kept, &mut out.rows, a), NONE, NONE]),
            K_MEAS => {
                // random iff a stabiliser anticommutes with Z_a; the first such is replaced, and its kick is
                // X where it anticommutes with Z_j, Z where it does with X_j
                let w = t.row(0).0.len() / 2;
                let pivot = ones(&t.row(2 * a + 1).0[..w]).next();
                if any_reset {
                    out.meas.push(([z(&t, &mut kept, &mut out.rows, a), pivot.unwrap_or(NONE)], false));
                }
                if let Some(i) = pivot {
                    let has = |r: usize| (t.row(r).0[i as usize >> 6] >> (i & 63)) & 1 == 1;
                    let x = (0..n).filter(|&j| has(2 * j + 1)).map(|j| j as u32).collect();
                    let z = (0..n).filter(|&j| has(2 * j)).map(|j| j as u32).collect();
                    out.kicks.push((pos as u32, x, z));
                    // the basis changed, so every kept row is stale
                    kept.fill(NONE);
                    keptx.fill(NONE);
                }
                // a random outcome is the tableau's own seed-0 coin, as on the shot path
                let bit = if code(o) == M { t.measure(a, None) } else { t.mr(a) };
                if let Some(m) = out.meas.last_mut().filter(|_| any_reset) {
                    m.1 = bit;
                }
                if code(o) != R {
                    out.bits.push(bit);
                }
                if o[3] != 0 {
                    out.met.push(bit);
                }
                kept[a] = NONE;
                keptx[a] = NONE;
            }
            K_NOISE if any_row => {
                let mut slot = |s: usize| if rows[o[3] as usize][s] && o[1 + s] != NONE { z(&t, &mut kept, &mut out.rows, o[1 + s] as usize) } else { NONE };
                out.z.push([slot(0), slot(1)]);
            }
            _ => {}
        }
    }
    out
}
