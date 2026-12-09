//! qliff-dem: the detector error model of a `Program`, from one backward sweep that keeps, per qubit, what an X and a Z
//! injected there would flip by the end (detectors, then observables as `n_detectors + index`).
//!
//! Nothing here twirls noise. A reset on a qubit whose Z is not fixed is priced as its Pauli table (`Program::twirl_of`), on
//! a qubit fixed in every noiseless shot as the flip it makes there; a price that depends on a state gets a second-order
//! term from the shots where an earlier fault changed that state (`causes`). A gate that fails is priced by its fault alone
//! in the noiseless circuit (`fans`); a coherent rotation has no detector error model and is refused.
use qliff_core::bits::xor_sorted;
use qliff_core::error::invalid;
use qliff_core::program::{code, kind, K_GATE, K_LEAK, K_MARK, K_MEAS, K_NOISE, M, MR, NONE, R};
use qliff_core::rng::{splitmix_finalize, GOLDEN};
use qliff_core::tableau::{rowsum_words, ColTableau, RowTableau, OP_CX, OP_CZ, OP_H, OP_RESET, OP_S, OP_S_DAG, OP_SWAP, OP_X, OP_Y, OP_Z};
use qliff_core::{BitMat, Dem, Error, Program, Result};
use rayon::prelude::*;
use std::collections::hash_map::DefaultHasher;
use std::collections::HashMap;
use std::hash::{BuildHasherDefault, Hash, Hasher};
use std::sync::OnceLock;

pub mod law;
#[cfg(feature = "py")]
pub mod py;
pub mod turn;

/// Search steps `graphlike` spends covering one hyperedge that its sites do not split.
// a hyperedge past it keeps the likeliest cover found so far, or is dropped and counted if none was
const BUDGET: usize = 10_000;

/// The rate-free half of a model: which mechanism every branch of every site fires.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Structure {
    /// The mechanisms, canonical order, every `p` zero.
    pub dem: Dem,
    /// Branch range of each site ordinal in `branch_mech`: `[n_sites + 1]`.
    pub site_ptr: Vec<u32>,
    /// Per non-identity branch of the site's DEM table: its mechanism, or -1 when it flips nothing.
    pub branch_mech: Vec<i32>,
    /// Per record: the mechanism of its readout flip, -1 when it flips nothing, -2 without a readout row.
    pub rec_mech: Vec<i32>,
    /// Per reset with a row of `resets`, in op order: the mechanism of the X a failure leaves, or -1.
    pub reset_mech: Vec<i32>,
    /// The detectors whose noiseless parity is random (gauges), ascending; no mechanism names them.
    pub gauge: Vec<u32>,
    /// Per `CLIFFORD` site, per branch: k, the coins one fault makes (2^k entries in `branch_mech`, each 1 / 2^k of the weight).
    pub fan: HashMap<u32, Vec<u8>>,
    facts: OnceLock<Facts>,
    slots: OnceLock<Vec<u32>>,
    taps: OnceLock<Taps>,
    /// Mechanism m's parts by stim's split: `part_at[m]..part_at[m + 1]` (none: not split), part k the signature
    /// `part_sig[part_ptr[k]..part_ptr[k + 1]]`.
    part_at: Vec<u32>,
    part_ptr: Vec<u32>,
    part_sig: Vec<u32>,
}

/// rustc's FxHash: SipHash cost a tenth of a cold build here.
#[derive(Default)]
struct Fx(u64);

impl Hasher for Fx {
    fn finish(&self) -> u64 {
        self.0
    }

    fn write(&mut self, bytes: &[u8]) {
        for c in bytes.chunks(8) {
            let mut w = [0u8; 8];
            w[..c.len()].copy_from_slice(c);
            self.write_u64(u64::from_le_bytes(w));
        }
    }

    fn write_u64(&mut self, x: u64) {
        self.0 = (self.0.rotate_left(5) ^ x).wrapping_mul(0x51_7c_c1_b7_27_22_0a_95);
    }

    fn write_usize(&mut self, x: usize) {
        self.write_u64(x as u64);
    }
}

/// A site's own table: `OWN` Paulis only, `RESETS` Paulis and resets of its first qubit (the model reads the Pauli table
/// beside it), `COHERENT` anything else (a coherent rotation, or a reset in a two-qubit table).
const OWN: u8 = 0;
const RESETS: u8 = 1;
const COHERENT: u8 = 2;
/// Gates that fail with a probability: Clifford branches and no Pauli table beside them, priced by `fans`.
const CLIFFORD: u8 = 3;
/// The most coins one failed gate may make: its branch has 2^FAN entries.
const FAN: usize = 12;

fn class(program: &Program, t: usize) -> u8 {
    let all = |f: fn(&[u32; 2]) -> bool| program.branches(t).all(|b| program.branch(b).iter().all(f));
    if all(|o| is_pauli(o[0])) {
        OWN
    } else if all(|o| o[1] == 0 && (is_pauli(o[0]) || o[0] == OP_RESET as u32)) {
        // a reset in a two-qubit table is COHERENT; supporting it needs a slot in `noiseless_facts`
        RESETS
    } else if program.twirl_of(t) == t && all(|o| o[0] <= OP_SWAP as u32) {
        CLIFFORD
    } else {
        COHERENT
    }
}

fn dem_table(program: &Program, t: usize, c: u8) -> usize {
    if c == OWN {
        t
    } else {
        program.twirl_of(t)
    }
}

/// X of the first qubit 1, its Z 2, X of the second 4, its Z 8
fn mask(ops: &[[u32; 2]]) -> u8 {
    let bits = |o: &[u32; 2]| ((o[0] != OP_Z as u32) as u8 | ((o[0] != OP_X as u32) as u8) << 1) << (2 * o[1]);
    ops.iter().fold(0, |m, o| m ^ bits(o))
}

fn flips(ops: &[[u32; 2]], z: u8) -> bool {
    let mut now = z;
    for o in ops {
        if o[0] == OP_RESET as u32 {
            now = 0;
        } else if o[0] == OP_X as u32 || o[0] == OP_Y as u32 {
            now ^= 1;
        }
    }
    now != z
}

fn is_pauli(op: u32) -> bool {
    (OP_X as u32..=OP_Z as u32).contains(&op)
}

fn xor(a: &mut Vec<u32>, b: &[u32], buf: &mut Vec<u32>) {
    if b.is_empty() {
        return;
    }
    xor_sorted(a, b, buf);
    std::mem::swap(a, buf);
}

fn xor_in(s: &mut [Vec<u32>], dst: usize, src: usize, buf: &mut Vec<u32>) {
    let (d, from) = if dst < src {
        let (lo, hi) = s.split_at_mut(src);
        (&mut lo[dst], &hi[0])
    } else {
        let (lo, hi) = s.split_at_mut(dst);
        (&mut hi[0], &lo[src])
    };
    xor(d, from, buf);
}

fn halves(v: &[u32], nd: u32) -> (&[u32], &[u32]) {
    v.split_at(v.partition_point(|&x| x < nd))
}

/// The structure of `program`. `Unsupported` for a coherent rotation or a conditioned non-Pauli gate; `Invalid` for a
/// table with resets and no Pauli table of one fault beside it.
pub fn structure(program: &Program) -> Result<Structure> {
    let cls: Vec<u8> = (0..program.n_tables()).map(|t| class(program, t)).collect();
    let cliff = program.ops.iter().filter(|o| kind(o) == K_NOISE).any(|o| cls[o[3] as usize] == CLIFFORD);
    if !cliff {
        let s = sweep(program, &[], &HashMap::new(), None)?;
        if s.gauge.is_empty() {
            return Ok(s);
        }
        // a second sweep without the gauges; dropping them from the first's signatures and splits is the upgrade
        let gauge = s.gauge;
        let mut s = sweep(program, &gauge, &HashMap::new(), None)?;
        s.gauge = gauge;
        return Ok(s);
    }
    let (gauge, facts, fans) = fans(program, &cls)?;
    let mut s = sweep(program, &gauge, &fans, None)?;
    debug_assert!(s.gauge.is_empty(), "the noiseless run and the sweep find the same gauges");
    s.gauge = gauge;
    s.fan = fans.into_iter().map(|(site, f)| (site, f.k)).collect();
    let _ = s.facts.set(facts);
    Ok(s)
}

/// Per branch of a failing gate's table: k, and the 2^k signatures its fault is equally likely to flip.
struct Fan {
    k: Vec<u8>,
    sigs: Vec<Vec<u32>>,
}

/// A symbolic run's records: per record its bit when every coin is 0, and its coins.
type Sym = Vec<(bool, Vec<u32>)>;

/// One failed branch's fan: (site ordinal, k, its 2^k signatures).
type Fanned = (usize, u8, Vec<Vec<u32>>);

fn parity(rec: &[(bool, Vec<u32>)], recs: &[u32], buf: &mut Vec<u32>) -> (bool, Vec<u32>) {
    let (mut bit, mut coins) = (false, Vec::new());
    for &r in recs {
        bit ^= rec[r as usize].0;
        xor(&mut coins, &rec[r as usize].1, buf);
    }
    (bit, coins)
}

/// What one fault of every `CLIFFORD` site does to the noiseless circuit (`sym_run` with and without it): a fixed parity
/// comes out as its bit XOR some coins, so the signature is uniform on v + span(the coins' columns), 2^k of 1 / 2^k each.
// one noiseless run per branch; starting each at its site is the upgrade
fn fans(program: &Program, cls: &[u8]) -> Result<(Vec<u32>, Facts, HashMap<u32, Fan>)> {
    let nd = program.n_detectors();
    let (base, pins, met) = sym_run(program, None)?;
    let mut buf = Vec::new();
    let groups: Vec<(u32, &[u32])> = (0..nd)
        .map(|d| (d as u32, program.detector(d)))
        .chain((0..program.n_observables()).map(|o| ((nd + o) as u32, program.observable(o))))
        .collect();
    let mut gauge = Vec::new();
    let mut fixed: Vec<(u32, &[u32], bool)> = Vec::new();
    for &(i, recs) in &groups {
        let (bit, coins) = parity(&base, recs, &mut buf);
        if coins.is_empty() {
            fixed.push((i, recs, bit));
        } else if (i as usize) < nd {
            gauge.push(i);
        }
    }
    let facts = Facts { outcomes: base.iter().map(|(bit, coins)| if coins.is_empty() { *bit as u8 } else { 2 }).collect(), pins, met };

    let mut jobs = Vec::new();
    for (site, o) in program.ops.iter().filter(|o| kind(o) == K_NOISE).enumerate() {
        if cls[o[3] as usize] == CLIFFORD {
            jobs.extend(program.branches(o[3] as usize).map(|b| (site, b, o[1])));
        }
    }
    let one = |&(site, b, q): &(usize, usize, u32)| -> Result<Fanned> {
        let (rec, _, _) = sym_run(program, Some((site, b)))?;
        let (mut buf, mut v) = (Vec::new(), Vec::new());
        let mut cols: std::collections::BTreeMap<u32, Vec<u32>> = Default::default();
        for &(i, recs, bit) in &fixed {
            let (now, coins) = parity(&rec, recs, &mut buf);
            if now != bit {
                v.push(i);
            }
            for c in coins {
                cols.entry(c).or_default().push(i);
            }
        }
        // a basis of the coins' span, each vector led by an index no other leads
        let mut basis: Vec<Vec<u32>> = Vec::new();
        for (_, mut x) in cols {
            while let Some(b) = x.first().and_then(|l| basis.iter().find(|b| b[0] == *l)) {
                xor(&mut x, b, &mut buf);
            }
            if !x.is_empty() {
                basis.push(x);
            }
        }
        if basis.len() > FAN {
            return Err(Error::Unsupported(format!(
                "a gate that fails at qubit {q} makes {} detectors or observables coins at once; a detector \
                 error model holds at most {FAN} coins of one fault (2^{FAN} signatures).",
                basis.len()
            )));
        }
        let sigs = (0..1usize << basis.len())
            .map(|m| {
                let mut sig = v.clone();
                for (_, b) in basis.iter().enumerate().filter(|(j, _)| m >> j & 1 == 1) {
                    xor(&mut sig, b, &mut buf);
                }
                sig
            })
            .collect();
        Ok((site, basis.len() as u8, sigs))
    };
    let done: Vec<Result<Fanned>> = jobs.par_iter().map(one).collect();
    let mut fans: HashMap<u32, Fan> = HashMap::new();
    for r in done {
        let (site, k, sigs) = r?;
        let f = fans.entry(site as u32).or_insert(Fan { k: Vec::new(), sigs: Vec::new() });
        f.k.push(k);
        f.sigs.extend(sigs);
    }
    Ok((gauge, facts, fans))
}

/// One backward sweep; with `taps` the taps stand in for the detectors and a signature is the chain differences a fault flips.
fn sweep(program: &Program, drop: &[u32], fans: &HashMap<u32, Fan>, taps: Option<&[u32]>) -> Result<Structure> {
    let n_rec = program.n_records();
    let (nd, no) = match taps {
        Some(at) => (at.iter().filter(|&&k| k != NONE).count() as u32, 0),
        None => (program.n_detectors() as u32, program.n_observables()),
    };
    // what flipping each record flips: the detectors and observables reading it an odd number of times
    let mut rec: Vec<Vec<u32>> = vec![Vec::new(); n_rec];
    let toggle = |v: &mut Vec<u32>, x: u32| {
        if v.last() == Some(&x) {
            v.pop();
        } else {
            v.push(x);
        }
    };
    let real = if taps.is_none() { nd as usize } else { 0 };
    for d in (0..real).filter(|&d| drop.binary_search(&(d as u32)).is_err()) {
        program.detector(d).iter().for_each(|&r| toggle(&mut rec[r as usize], d as u32));
    }
    for o in 0..no {
        program.observable(o).iter().for_each(|&r| toggle(&mut rec[r as usize], nd + o as u32));
    }

    let cls: Vec<u8> = (0..program.n_tables()).map(|t| class(program, t)).collect();
    let bmask: Vec<u8> = (0..program.branch_w.len()).map(|b| mask(program.branch(b))).collect();
    let used: Vec<u8> = (0..program.n_tables()).map(|t| program.branches(t).fold(0, |m, b| m | bmask[b])).collect();
    let (mut site_ptr, mut tables) = (vec![0u32], Vec::new());
    for (k, o) in program.ops.iter().filter(|o| kind(o) == K_NOISE).enumerate() {
        let own = o[3] as usize;
        let t = dem_table(program, own, cls[own]);
        if let Some(f) = fans.get(&(k as u32)) {
            tables.push(t);
            site_ptr.push(site_ptr.last().unwrap() + f.sigs.len() as u32);
            continue;
        }
        match cls[own] {
            COHERENT => {
                return Err(Error::Unsupported(format!(
                    "a detector error model cannot hold the noise on qubit {}: its table holds a Clifford that is \
                     not a Pauli or a one-qubit reset (a coherent rotation), whose errors add as amplitudes from \
                     site to site. Decode it with qliff.decoders.coherent, or ask for its Pauli twirl by name: \
                     noise.twirl().",
                    o[1]
                )))
            }
            RESETS if t == own || cls[t] != OWN => {
                let rule = "hold Pauli branches only (a piece with a reset branch gives the Pauli table of one fault as twirl=)";
                return invalid("a noise site's DEM table", rule, t);
            }
            _ => {}
        }
        tables.push(t);
        site_ptr.push(site_ptr.last().unwrap() + program.branches(t).len() as u32);
    }

    // X of qubit q at 2q, Z at 2q + 1
    let mut s: Vec<Vec<u32>> = vec![Vec::new(); 2 * program.n_qubits as usize];
    let mut buf = Vec::new();
    let mut combo: [Vec<u32>; 16] = Default::default();
    let mut sc = Scratch::default();
    let mut ids: HashMap<Vec<u32>, u32, BuildHasherDefault<Fx>> =
        HashMap::with_capacity_and_hasher(program.n_sites() / 2, Default::default());
    let mut intern = |v: &[u32]| -> i32 {
        if v.is_empty() {
            return -1;
        }
        if let Some(&i) = ids.get(v) {
            return i as i32;
        }
        let i = ids.len() as u32;
        ids.insert(v.to_vec(), i);
        i as i32
    };
    // by mechanism: stim's split (fewest parts, the last site on a tie) and whether some site or record flip keeps it whole
    let (mut split, mut whole): (Vec<[u32; 2]>, Vec<bool>) = Default::default();
    let (mut cut, mut cut_sig): (Vec<[u32; 2]>, Vec<u32>) = Default::default();
    let keep = |whole: &mut Vec<bool>, id: i32| {
        if whole.len() <= id as usize {
            whole.resize(id as usize + 1, false);
        }
        whole[id as usize] = true;
    };
    let mut branch_id = vec![-1i32; *site_ptr.last().unwrap() as usize];
    let mut gauge: Vec<u32> = Vec::new();
    let mut rec_id = vec![-2i32; n_rec];
    // a reset that fails by state leaves an X right after it: last first, as the sweep meets them
    let mut reset_id: Vec<i32> = Vec::new();
    // a site sweeps as the last one it repeats did (same masks and qubits, no op on them between): `memo` by `ver`
    let mut shape: Vec<u32> = Vec::with_capacity(program.n_tables());
    for t in 0..program.n_tables() {
        let masks = |t: usize| program.branches(t).map(|b| bmask[b]);
        shape.push((0..t).find(|&u| masks(u).eq(masks(t))).unwrap_or(t) as u32);
    }
    let mut ver = vec![0u32; program.n_qubits as usize];
    let mut memo: Vec<Vec<[u32; 5]>> = vec![Vec::new(); program.n_qubits as usize];
    let (mut r, mut site) = (n_rec, site_ptr.len() - 1);
    // a tap is the Z of its qubit before its op: an X before the op flips it and its difference to the next tap (`later`)
    let (mut tapped, mut later): (Option<(usize, u32)>, Vec<u32>) = (None, vec![NONE; program.n_qubits as usize]);
    for (i, o) in program.ops.iter().enumerate().rev() {
        let (a, b) = (o[1] as usize, o[2] as usize);
        if let Some((q, k)) = tapped.take() {
            let pair = [k, later[q]];
            xor(&mut s[2 * q], &pair[..1 + (later[q] != NONE) as usize], &mut buf);
            later[q] = k;
            ver[q] += 1;
        }
        if let Some(k) = taps.map(|at| at[i]).filter(|&k| k != NONE) {
            tapped = Some((a, k));
        }
        match kind(o) {
            K_GATE if o[3] == 0 => {
                ver[a] += 1;
                if b < ver.len() {
                    ver[b] += 1;
                }
            }
            K_MEAS => ver[a] += 1,
            _ => {}
        }
        if kind(o) == K_MEAS && o[3] != 0 {
            reset_id.push(intern(&s[2 * a]));
            if halves(&s[2 * a], nd).0.len() == 2 {
                keep(&mut whole, *reset_id.last().unwrap());
            }
        }
        match kind(o) {
            K_GATE if o[3] != 0 => {
                // flipping the record toggles the Pauli: the record also flips what the Pauli flips
                let (g, m) = (code(o), o[3] as usize - 1);
                if !is_pauli(g) {
                    return Err(Error::Unsupported(format!(
                        "a detector error model must see only Paulis conditioned on records, got opcode {g} on \
                         qubit {a} conditioned on record {m}. A conditioned Clifford makes errors nonlinear."
                    )));
                }
                if g != OP_Z as u32 {
                    xor(&mut rec[m], &s[2 * a], &mut buf);
                }
                if g != OP_X as u32 {
                    xor(&mut rec[m], &s[2 * a + 1], &mut buf);
                }
            }
            K_GATE => match code(o) as u8 {
                OP_H => s.swap(2 * a, 2 * a + 1),
                OP_S | OP_S_DAG => xor_in(&mut s, 2 * a, 2 * a + 1, &mut buf),
                OP_CX => {
                    xor_in(&mut s, 2 * a, 2 * b, &mut buf);
                    xor_in(&mut s, 2 * b + 1, 2 * a + 1, &mut buf);
                }
                OP_CZ => {
                    xor_in(&mut s, 2 * a, 2 * b + 1, &mut buf);
                    xor_in(&mut s, 2 * b, 2 * a + 1, &mut buf);
                }
                OP_SWAP => {
                    s.swap(2 * a, 2 * b);
                    s.swap(2 * a + 1, 2 * b + 1);
                }
                _ => {} // Paulis move no error
            },
            K_MEAS if code(o) == R => {
                gauge.extend_from_slice(halves(&s[2 * a + 1], nd).0);
                s[2 * a].clear();
                s[2 * a + 1].clear();
            }
            K_MEAS => {
                gauge.extend_from_slice(halves(&s[2 * a + 1], nd).0);
                r -= 1;
                if o[2] != 0 {
                    rec_id[r] = intern(&rec[r]);
                    if halves(&rec[r], nd).0.len() == 2 {
                        keep(&mut whole, rec_id[r]);
                    }
                }
                if code(o) == MR {
                    s[2 * a].clone_from(&rec[r]);
                    s[2 * a + 1].clear();
                } else {
                    xor(&mut s[2 * a], &rec[r], &mut buf);
                }
            }
            K_NOISE if fans.contains_key(&(site as u32 - 1)) => {
                site -= 1;
                let first = site_ptr[site] as usize;
                for (i, sig) in fans[&(site as u32)].sigs.iter().enumerate() {
                    let id = intern(sig);
                    branch_id[first + i] = id;
                    if id >= 0 && halves(sig, nd).0.len() == 2 {
                        keep(&mut whole, id);
                    }
                }
            }
            K_NOISE => {
                site -= 1;
                let (t, first) = (tables[site], site_ptr[site] as usize);
                if taps.is_some() && cls[o[3] as usize] == CLIFFORD {
                    // a gate that fails flips no tap (its fan holds detectors, not states); reading its records in `fans` is the upgrade
                    continue;
                }
                let key = [shape[t], o[2], ver[a], if b < ver.len() { ver[b] } else { 0 }];
                if let Some(e) = memo[a].iter().find(|e| e[..4] == key) {
                    branch_id.copy_within(e[4] as usize..e[4] as usize + program.branches(t).len(), first);
                    continue;
                }
                memo[a].retain(|e| e[2] == key[2]);
                memo[a].push([key[0], key[1], key[2], key[3], first as u32]);
                let u = used[t] as usize;
                for k in (1..16).filter(|k| k & !u == 0) {
                    let low = k & k.wrapping_neg();
                    let j = low.trailing_zeros() as usize;
                    let q = if j < 2 { a } else { b };
                    let (head, tail) = combo.split_at_mut(k);
                    tail[0].clone_from(&head[k ^ low]);
                    xor(&mut tail[0], &s[2 * q + (j & 1)], &mut buf);
                }
                let mut wide = false;
                for (i, br) in program.branches(t).enumerate() {
                    let sig = &combo[bmask[br] as usize];
                    wide |= halves(sig, nd).0.len() > 1;
                    branch_id[first + i] = intern(sig);
                }
                if !wide || taps.is_some() {
                    continue;
                }
                // what a mechanism already kept whole, or split in two, can learn nothing from this site
                let mut pairs: Option<u16> = None;
                for (i, br) in program.branches(t).enumerate() {
                    let (id, k) = (branch_id[first + i], bmask[br] as usize);
                    let d = halves(&combo[k], nd).0;
                    if id < 0 || d.len() < 2 || whole.get(id as usize).is_some_and(|&w| w) {
                        continue;
                    }
                    if d.len() > 2 && split.get(id as usize).is_some_and(|e| e[1] - e[0] == 2) {
                        continue;
                    }
                    let pairs = *pairs.get_or_insert_with(|| sc.site(&combo, u, nd));
                    let reducible = d.len() > 2 || d.iter().all(|x| sc.singles.binary_search(x).is_ok());
                    match reducible.then(|| sc.natural(&combo, u, nd, pairs, k)).flatten() {
                        Some(parts) => {
                            if split.len() <= id as usize {
                                split.resize(id as usize + 1, [0, 0]);
                            }
                            let [lo, hi] = split[id as usize];
                            if lo == hi || parts.count_ones() < hi - lo {
                                let lo = cut.len() as u32;
                                for j in (1..16).filter(|j| parts >> j & 1 == 1) {
                                    let at = cut_sig.len() as u32;
                                    cut_sig.extend_from_slice(&combo[j]);
                                    cut.push([at, cut_sig.len() as u32]);
                                }
                                split[id as usize] = [lo, cut.len() as u32];
                            }
                        }
                        None if d.len() == 2 => keep(&mut whole, id),
                        None => {}
                    }
                }
            }
            _ => {} // chains, leakage and marks: the model has no memory and leaves leakage out
        }
    }

    // every qubit starts in |0>
    for q in 0..program.n_qubits as usize {
        gauge.extend_from_slice(halves(&s[2 * q + 1], nd).0);
    }
    gauge.sort_unstable();
    gauge.dedup();

    // canonical order: by (detectors, observables)
    let mut sigs = vec![Vec::new(); ids.len()];
    for (v, i) in ids {
        sigs[i as usize] = v;
    }
    // the first two detectors (1 + each, 0 when there is none) decide most comparisons
    let head = |v: &[u32]| {
        let d = halves(v, nd).0;
        let at = |k: usize| d.get(k).map_or(0, |&x| x as u64 + 1);
        at(0) << 32 | at(1)
    };
    let mut order: Vec<(u64, usize)> = sigs.iter().enumerate().map(|(i, v)| (head(v), i)).collect();
    order.sort_unstable_by(|x, y| x.0.cmp(&y.0).then_with(|| halves(&sigs[x.1], nd).cmp(&halves(&sigs[y.1], nd))));
    let mut rank = vec![0i32; sigs.len()];
    let mut dem = Dem {
        n_detectors: nd,
        n_observables: no as u32,
        p: vec![0.0; sigs.len()],
        det_ptr: vec![0],
        obs_ptr: vec![0],
        ..Dem::default()
    };
    let (mut part_at, mut part_ptr, mut part_sig) = (vec![0u32], vec![0u32], Vec::new());
    let mut ps: Vec<&[u32]> = Vec::new();
    for (pos, &(_, i)) in order.iter().enumerate() {
        rank[i] = pos as i32;
        let (d, o) = halves(&sigs[i], nd);
        dem.det.extend_from_slice(d);
        dem.obs.extend(o.iter().map(|&x| x - nd));
        dem.det_ptr.push(dem.det.len() as u32);
        dem.obs_ptr.push(dem.obs.len() as u32);
        if !whole.get(i).is_some_and(|&w| w) {
            let [lo, hi] = split.get(i).copied().unwrap_or_default();
            ps.clear();
            ps.extend(cut[lo as usize..hi as usize].iter().map(|&[a, b]| &cut_sig[a as usize..b as usize]));
            ps.sort_unstable_by(|x, y| halves(x, nd).cmp(&halves(y, nd)));
            for p in &ps {
                part_sig.extend_from_slice(p);
                part_ptr.push(part_sig.len() as u32);
            }
        }
        part_at.push(part_ptr.len() as u32 - 1);
    }
    let remap = |i: i32| if i < 0 { i } else { rank[i as usize] };

    Ok(Structure {
        dem,
        site_ptr,
        branch_mech: branch_id.into_iter().map(remap).collect(),
        rec_mech: rec_id.into_iter().map(remap).collect(),
        reset_mech: reset_id.into_iter().rev().map(remap).collect(),
        gauge,
        fan: HashMap::new(),
        facts: OnceLock::new(),
        slots: OnceLock::new(),
        taps: OnceLock::new(),
        part_at,
        part_ptr,
        part_sig,
    })
}

#[derive(Default)]
struct Scratch {
    singles: Vec<u32>,
    goal: Vec<u32>,
    left: Vec<u32>,
    x: Vec<u32>,
    obs: Vec<u32>,
    buf: Vec<u32>,
}

impl Scratch {
    /// The singles and irreducible pairs of one site: a combination of one detector is a single, of two not both singles' a pair.
    fn site(&mut self, combo: &[Vec<u32>; 16], used: usize, nd: u32) -> u16 {
        let dets = |k: usize| halves(&combo[k], nd).0;
        let subs = (1..16).filter(move |k| k & !used == 0);
        self.singles.clear();
        self.singles.extend(subs.clone().filter_map(|k| if let [d] = dets(k) { Some(*d) } else { None }));
        self.singles.sort_unstable();
        self.singles.dedup();
        let single = |d: &u32| self.singles.binary_search(d).is_ok();
        subs.filter(|&k| matches!(dets(k), [x, y] if !(single(x) && single(y)))).fold(0, |m, k| m | 1 << k)
    }

    /// stim's split of a fault (`decompose_errors`): one or two irreducible pairs of its site, then singles; None when there
    /// is no such split or its observables do not add up.
    fn natural(&mut self, combo: &[Vec<u32>; 16], used: usize, nd: u32, pairs: u16, k: usize) -> Option<u16> {
        let dets = |j: usize| halves(&combo[j], nd).0;
        let each = |m: u16| (1..16).filter(move |j| m >> j & 1 == 1);
        self.goal.clear();
        self.goal.extend(dets(k).iter().filter(|d| self.singles.binary_search(d).is_err()));
        let mut parts = 0u16;
        if !self.goal.is_empty() {
            if let Some(j) = each(pairs).find(|&j| dets(j) == self.goal.as_slice()) {
                parts |= 1 << j;
            } else {
                let (x, buf, goal) = (&mut self.x, &mut self.buf, &self.goal);
                let (i, j) = each(pairs).flat_map(|i| each(pairs).map(move |j| (i, j))).find(|&(i, j)| {
                    x.clear();
                    x.extend_from_slice(dets(i));
                    xor(x, dets(j), buf);
                    x == goal
                })?;
                parts |= 1 << i | 1 << j;
            }
        }
        self.left.clear();
        self.left.extend_from_slice(dets(k));
        for j in each(parts) {
            xor(&mut self.left, dets(j), &mut self.buf);
        }
        for j in (1..16).filter(|j| j & !used == 0) {
            if let [d] = dets(j) {
                if let Ok(i) = self.left.binary_search(d) {
                    self.left.remove(i);
                    parts |= 1 << j;
                }
            }
        }
        self.obs.clear();
        for j in each(parts) {
            xor(&mut self.obs, halves(&combo[j], nd).1, &mut self.buf);
        }
        (self.left.is_empty() && self.obs == halves(&combo[k], nd).1).then_some(parts)
    }
}

/// Mechanism probabilities for `program`'s rates: branches of one mechanism add within a site, sites combine as
/// p + q - 2pq. `program` must have the ops `s` was built from.
pub fn price(s: &Structure, program: &Program) -> Result<Vec<f64>> {
    let mut p = vec![0.0; s.dem.len()];
    causes(s, program, None, |m, w, _, _, _| {
        let q = &mut p[m as usize];
        *q = *q + w - 2.0 * *q * w;
    })?;
    // the pairs are second order: near rate 1 a pair can add past 1, and a joint cause take off more than there is
    p.iter_mut().for_each(|q| *q = q.clamp(0.0, 1.0));
    Ok(p)
}

/// What `price` combines: one (mechanism, probability, source) per cause, in program order, so two programs of one
/// structure line up cause for cause: -ln(1 - 2 p) of a mechanism is the sum of -ln(1 - 2 w) over its causes. Causes of
/// one source exclude each other and those of two are independent, so -ln E[(-1)^S] = sum over sources of
/// -ln(1 - 2 (w of its causes that flip S)); `exact` says whether that law is the program's own. Sources: the sites,
/// then n_sites + each record, then the failing resets, then the crosstalk rows. Joint causes (second order) come
/// last; `held` (from `shares`) fixes the shares so each w is linear in its own site's weights, `[0.0]` gives first order.
#[allow(clippy::type_complexity)]
pub fn terms(s: &Structure, program: &Program, held: Option<&[f64]>) -> Result<(Vec<i32>, Vec<f64>, Vec<i32>, bool)> {
    let (mut mech, mut w, mut src) = (Vec::new(), Vec::new(), Vec::new());
    let (exact, _) = causes(s, program, held, |m, q, k, _, _| {
        mech.push(m);
        w.push(q);
        src.push(k);
    })?;
    Ok((mech, w, src, exact))
}

pub fn weights(s: &Structure, program: &Program, held: Option<&[f64]>) -> Result<Vec<f64>> {
    let mut w = Vec::new();
    causes(s, program, held, |_, q, _, _, _| w.push(q))?;
    Ok(w)
}

/// [pairs, per pair (the earlier fault's probability, what the pair moved), then per cause of `terms` (the share of shots
/// in which its pricing state is the other one, the part of its probability its joint causes took)]
pub fn shares(s: &Structure, program: &Program) -> Result<Vec<f64>> {
    let mut per = Vec::new();
    let (_, pairs) = causes(s, program, None, |_, _, _, a, b| per.extend([a, b]))?;
    let mut out = vec![(pairs.len() / 2) as f64];
    out.extend(pairs);
    out.extend(per);
    Ok(out)
}

/// The states the prices ask after: a tap is the Z of a qubit right before an op whose price a fixed state picks. The
/// sweep keeps differences along each qubit's chain of taps, as a detector is two rounds of one check.
#[derive(Clone, Debug, Default, PartialEq)]
struct Taps {
    /// Per op: its tap, or NONE. Taps are numbered in program order.
    at: Vec<u32>,
    /// The kinds of the program's ops, hashed (`op_kinds`): `at` holds only for a program with these.
    kinds: u64,
    /// Per tap: its qubit, and the tap before it on that qubit (NONE: the first).
    qubit: Vec<u32>,
    prev: Vec<u32>,
    /// Per record: the tap that is the state its measurement meets (NONE: not fixed, or not asked).
    rec: Vec<u32>,
    /// the sweep's answer with signatures of taps for mechanisms; signature v is `sig[sig_ptr[v]..sig_ptr[v + 1]]`
    ptr: Vec<u32>,
    branch: Vec<i32>,
    rec_flip: Vec<i32>,
    reset_flip: Vec<i32>,
    sig_ptr: Vec<u32>,
    sig: Vec<u32>,
    /// per priced cause in `causes` order: its pairs, the earlier faults that flip its tap and make a mechanism with it
    pair_ptr: Vec<u32>,
    pair_c: Vec<u32>,
    /// per fault (a branch's place in `branch_mech`, then failing resets, then record flips): its number if paired, or NONE
    fault: Vec<u32>,
    paired: u32,
    /// per pair: its joint cause in `joint`, or -1 where together they flip nothing
    pair_g: Vec<i32>,
    /// per pair with a joint cause: the joint cause on the earlier fault's mechanism that `terms` moves when held, or -1
    pair_a: Vec<i32>,
    /// the joint causes: [mechanism, the priced cause's source]
    joint: Vec<[i32; 2]>,
    /// per priced cause: does a fault outside its pairs flip its tap (else no independent share is left to it)
    open: Vec<bool>,
}

fn signature(dem: &Dem, m: usize) -> Vec<u32> {
    dem.dets(m).iter().copied().chain(dem.obss(m).iter().map(|&o| dem.n_detectors + o)).collect()
}

/// Two programs of one structure may differ in the ops it leaves out, and so in the op indices taps are filed by.
fn op_kinds(program: &Program) -> u64 {
    // Fx, not SipHash: read on every `terms` of a fit's candidates
    let mut h = Fx::default();
    program.ops.iter().for_each(|o| h.write_u64(kind(o) as u64));
    h.finish()
}

fn taps(s: &Structure, program: &Program, facts: &Facts) -> Result<Taps> {
    let cls: Vec<u8> = (0..program.n_tables()).map(|t| class(program, t)).collect();
    let mut asked = vec![false; program.n_records()];
    program.xtalk.iter().for_each(|r| asked[r[1] as usize] = true);
    let mut t = Taps { at: vec![NONE; program.ops.len()], kinds: op_kinds(program), rec: vec![NONE; program.n_records()], ..Taps::default() };
    let mut last = vec![NONE; program.n_qubits as usize];
    // the causes a fixed state prices, as `causes` meets them: (op, mechanism, source)
    let mut fixed: Vec<(usize, i32, [usize; 2])> = Vec::new();
    let (mut site, mut rec, mut reset) = (0, 0, 0);
    for (i, o) in program.ops.iter().enumerate() {
        let mut tap = false;
        match kind(o) {
            K_NOISE => {
                let own = o[3] as usize;
                if cls[own] == RESETS && facts.pins[site] < 2 {
                    tap = true;
                    let x = program.branches(program.twirl_of(own)).position(|b| *program.branch(b) == [[OP_X as u32, 0]]);
                    fixed.push((i, x.map_or(-1, |x| s.branch_mech[s.site_ptr[site] as usize + x]), [0, site]));
                }
                site += 1;
            }
            K_MEAS => {
                if o[3] != 0 {
                    if facts.met[reset] < 2 {
                        tap = true;
                        fixed.push((i, s.reset_mech[reset], [2, reset]));
                    }
                    reset += 1;
                }
                if code(o) != R {
                    if (o[2] != 0 || asked[rec]) && facts.outcomes[rec] < 2 {
                        tap = true;
                        t.rec[rec] = t.qubit.len() as u32;
                        if o[2] != 0 {
                            fixed.push((i, s.rec_mech[rec], [1, rec]));
                        }
                    }
                    rec += 1;
                }
            }
            _ => {}
        }
        if tap {
            let q = o[1] as usize;
            t.at[i] = t.qubit.len() as u32;
            t.qubit.push(q as u32);
            t.prev.push(last[q]);
            last[q] = t.at[i];
        }
    }
    let (n_sites, n_rec, n_reset) = (site, rec, reset);
    let swept = sweep(program, &[], &HashMap::new(), Some(&t.at))?;
    (t.ptr, t.branch, t.rec_flip, t.reset_flip) = (swept.site_ptr, swept.branch_mech, swept.rec_mech, swept.reset_mech);
    (t.sig_ptr, t.sig) = (swept.dem.det_ptr, swept.dem.det);

    // the pairs. Per earlier fault (`pair_c`'s numbering): its mechanism, the taps it flips
    let nb = s.branch_mech.len();
    let mut faults = vec![(-1i32, -1i32); nb + n_reset + n_rec];
    for site in (0..n_sites).filter(|k| !s.fan.contains_key(&(*k as u32))) {
        let (a, b) = (s.site_ptr[site] as usize, t.ptr[site] as usize);
        for k in 0..s.site_ptr[site + 1] as usize - a {
            faults[a + k] = (s.branch_mech[a + k], t.branch[b + k]);
        }
    }
    for r in 0..n_reset {
        faults[nb + r] = (s.reset_mech[r], t.reset_flip[r]);
    }
    for r in 0..n_rec {
        faults[nb + n_reset + r] = (s.rec_mech[r], t.rec_flip[r]);
    }
    let (sig_ptr, sig, qubit) = (&t.sig_ptr, &t.sig, &t.qubit);
    let taps_of = |v: i32| &sig[sig_ptr[v as usize] as usize..sig_ptr[v as usize + 1] as usize];
    let (mut pair_ptr, mut pair_c, mut pair_g, mut pair_a, mut open) = (vec![0u32], Vec::new(), Vec::new(), Vec::new(), Vec::new());
    // per qubit, CSR: the faults that flip a tap of its chain, and its toggles by tap (odd count of the chain's taps up to k)
    let nq = program.n_qubits as usize;
    let mut held: Vec<(u32, u32, u32)> = Vec::new(); // (qubit, fault, tap)
    for (c, f) in faults.iter().enumerate().filter(|(_, f)| f.1 >= 0) {
        held.extend(taps_of(f.1).iter().map(|&j| (qubit[j as usize], c as u32, j)));
    }
    held.sort_unstable();
    let (mut touch_ptr, mut touch_c, mut ev_ptr, mut ev) = (vec![0u32; nq + 1], Vec::new(), vec![0u32; nq + 1], Vec::new());
    let mut fill = 0;
    for g in held.chunk_by(|a, b| a.0 == b.0) {
        let q = g[0].0 as usize;
        for p in fill..=q {
            (touch_ptr[p], ev_ptr[p]) = (touch_c.len() as u32, ev.len() as u32);
        }
        fill = q + 1;
        let base = ev.len();
        for h in g.chunk_by(|a, b| a.1 == b.1) {
            let local = (touch_c.len() as u32) - touch_ptr[q];
            touch_c.push(h[0].1);
            ev.extend(h.iter().map(|x| (x.2, local)));
        }
        ev[base..].sort_unstable();
    }
    for p in fill..=nq {
        (touch_ptr[p], ev_ptr[p]) = (touch_c.len() as u32, ev.len() as u32);
    }
    let word_ptr: Vec<usize> = std::iter::once(0).chain((0..nq).scan(0, |w, q| {
        *w += ((touch_ptr[q + 1] - touch_ptr[q]) as usize).div_ceil(64);
        Some(*w)
    })).collect();
    let (mut on, mut cur, mut upto) = (vec![0u64; word_ptr[nq]], ev_ptr[..nq].to_vec(), vec![0u32; nq]);
    let ids: HashMap<Vec<u32>, i32, BuildHasherDefault<Fx>> = (0..s.dem.len()).map(|m| (signature(&s.dem, m), m as i32)).collect();
    // a fault and a priced cause together: a mechanism, -1 for nothing, -2 when the map has none (adding those measured 2.7-4.1x the mechanisms)
    let mut made: HashMap<(i32, i32), i32, BuildHasherDefault<Fx>> = HashMap::default();
    // two mechanisms whose detectors lie apart wider than any mechanism spans flip no mechanism together
    let span: Vec<[u32; 2]> = (0..s.dem.len()).map(|m| s.dem.dets(m).iter().min().zip(s.dem.dets(m).iter().max()).map_or([u32::MAX, 0], |(&a, &b)| [a, b])).collect();
    let widest = span.iter().filter(|r| r[0] <= r[1]).map(|r| r[1] - r[0]).max().unwrap_or(0);
    let far = |a: [u32; 2], b: [u32; 2]| a[0] <= a[1] && b[0] <= b[1] && (b[0] > a[1] || a[0] > b[1]) && a[1].max(b[1]) - a[0].min(b[0]) > widest;
    let mut joint: HashMap<[i32; 2], i32, BuildHasherDefault<Fx>> = HashMap::default();
    let (mut buf, mut both) = (Vec::new(), Vec::new());
    let rows = program.xtalk.iter().enumerate();
    fixed.extend(rows.map(|(k, &[a, b])| (usize::MAX, if facts.outcomes[b as usize] < 2 { s.rec_mech[a as usize] } else { -3 }, [3, k])));
    // a source as `terms` numbers it: the sites, the records, the failing resets, the crosstalk rows
    let sources = [0, n_sites, n_sites + n_rec, n_sites + n_rec + n_reset];
    let mut row = 0;
    for &(i, m, [kind, at]) in &fixed {
        let k = if i == usize::MAX {
            row += 1;
            t.rec[program.xtalk[row - 1][1] as usize]
        } else {
            t.at[i]
        };
        if m == -3 {
            continue; // a crosstalk row whose b is a coin: no fixed state prices it
        }
        if m >= 0 && k != NONE {
            let q = qubit[k as usize] as usize;
            let words = &mut on[word_ptr[q]..word_ptr[q + 1]];
            if k < upto[q] {
                // a tap before the sweep's (a crosstalk row's): sweep the chain again from its start
                words.fill(0);
                cur[q] = ev_ptr[q];
            }
            while cur[q] < ev_ptr[q + 1] && ev[cur[q] as usize].0 <= k {
                let local = ev[cur[q] as usize].1 as usize;
                words[local / 64] ^= 1 << (local % 64);
                cur[q] += 1;
            }
            upto[q] = k;
            let mut apart = false;
            for (w, &bits) in words.iter().enumerate() {
                let mut bits = bits;
                while bits != 0 {
                    let c = touch_c[touch_ptr[q] as usize + w * 64 + bits.trailing_zeros() as usize];
                    bits &= bits - 1;
                    let m2 = faults[c as usize].0;
                    let to = if m2 < 0 || far(span[m as usize], span[m2 as usize]) {
                        -2
                    } else {
                        *made.entry((m2, m)).or_insert_with(|| {
                            both.clone_from(&signature(&s.dem, m as usize));
                            xor(&mut both, &signature(&s.dem, m2 as usize), &mut buf);
                            if both.is_empty() {
                                -1
                            } else {
                                ids.get(&both).copied().unwrap_or(-2)
                            }
                        })
                    };
                    if to == -2 {
                        apart = true;
                    } else {
                        let mut slot = |m: i32| {
                            let n = joint.len() as i32;
                            *joint.entry([m, (sources[kind] + at) as i32]).or_insert(n)
                        };
                        let (g, a) = if to < 0 { (-1, -1) } else { (slot(to), slot(m2)) };
                        pair_c.push(c);
                        pair_g.push(g);
                        pair_a.push(a);
                    }
                }
            }
            open.push(apart);
        } else {
            open.push(false);
        }
        pair_ptr.push(pair_c.len() as u32);
    }
    // the faults in some pair, numbered as they come: a pass keeps two numbers for each of those only
    t.fault = vec![NONE; faults.len()];
    for c in pair_c.iter_mut() {
        if t.fault[*c as usize] == NONE {
            t.fault[*c as usize] = t.paired;
            t.paired += 1;
        }
        *c = t.fault[*c as usize];
    }
    (t.pair_ptr, t.pair_c, t.pair_g, t.pair_a, t.open) = (pair_ptr, pair_c, pair_g, pair_a, open);
    t.joint = vec![[0, 0]; joint.len()];
    for (key, g) in joint {
        t.joint[g as usize] = key;
    }
    Ok(t)
}

/// -ln(1 - 2 w): what a cause of probability w adds to a parity's -ln E[(-1)^parity].
fn theta(w: f64) -> f64 {
    -(1.0 - 2.0 * w.min(0.499_999)).ln()
}

/// One pass of `causes` over the taps: per tap -ln E[(-1)^(its state is the other)] so far, as chain differences.
struct Shares<'a> {
    t: &'a Taps,
    diff: Vec<f64>,
    log: Vec<f64>,
    sign: Vec<f64>,
    left: Vec<f64>,
    place: Vec<u32>,
    /// The causes so far: (mechanism, probability, source, share, probability before its pairs).
    out: Vec<(i32, f64, i32, f64, f64)>,
    joint: Vec<f64>,
    pair: Vec<f64>,
}

impl Shares<'_> {
    fn reach(&mut self, k: u32) {
        let (k, before) = (k as usize, self.t.prev[k as usize]);
        self.log[k] = self.diff[k] + if before == NONE { 0.0 } else { self.log[before as usize] };
    }

    /// The share of shots in which tap `k`'s qubit is in the other state (0 for NONE).
    fn share(&self, k: u32) -> f64 {
        if k == NONE {
            return 0.0;
        }
        (-0.5 * (-self.log[k as usize]).exp_m1()).max(0.0)
    }

    fn fire(&mut self, v: i32, w: f64, own: Option<(u32, f64)>) {
        if v < 0 || w <= 0.0 {
            return;
        }
        let (th, t) = (theta(w), self.t);
        let sig = &t.sig[t.sig_ptr[v as usize] as usize..t.sig_ptr[v as usize + 1] as usize];
        for &k in sig {
            let q = t.qubit[k as usize];
            let mine = match own {
                Some((o, x)) if o == q => x,
                _ => th,
            };
            self.diff[k as usize] += self.sign[q as usize] * mine;
            self.sign[q as usize] = -self.sign[q as usize];
        }
        sig.iter().for_each(|&k| self.sign[t.qubit[k as usize] as usize] = 1.0);
    }

    fn met(&mut self, c: usize, w: f64, ahead: u32) {
        let c = self.t.fault[c];
        if c != NONE {
            (self.left[c as usize], self.place[c as usize]) = (w, self.out.len() as u32 + ahead);
        }
    }

    /// Priced cause `d`, w0 at the noiseless state and w1 at the other: its pairs move, -> its independent share.
    fn pairs(&mut self, d: usize, k: u32, w0: f64, w1: f64) -> f64 {
        let (t, delta, mut moved) = (self.t, w1 - w0, 0.0);
        for j in t.pair_ptr[d] as usize..t.pair_ptr[d + 1] as usize {
            let c = t.pair_c[j] as usize;
            let had = self.left[c];
            self.pair[2 * j] = had;
            if had <= 0.0 {
                continue;
            }
            // in the shots where fault c left the other state this cause fires by `delta` more, and the two make another mechanism
            let x = had * delta;
            self.pair[2 * j + 1] = x;
            self.out[self.place[c] as usize].1 -= x;
            if t.pair_g[j] >= 0 {
                self.joint[t.pair_g[j] as usize] += x;
            }
            moved += had;
            if delta > 0.0 {
                self.left[c] = had - x; // what it flipped is flipped back
            }
        }
        // never exactly 0 where a fault outside the pairs can flip the tap, so which causes a number moves does not turn on rounding
        if t.open[d] {
            (self.share(k) - moved).max(1e-9 * self.share(k))
        } else {
            0.0
        }
    }
}

/// Every cause of `program` at its rates, handed to `add` -> (whether the sources' law is exact, what `shares` keeps per pair).
///
/// A price a fixed state picks is expanded to second order around the noiseless circuit. With w0 its price at the
/// noiseless state and w1 at the other, beside an earlier fault c that left the other state the cause fires with w1 - w0 more.
///  - Where c and the cause together flip a mechanism of the map, or nothing, the pair is a cause of its own: w_c (w1 - w0)
///    moves from c's mechanism to theirs, in the cause's own source. Exact for every parity. Held, the cause's source takes
///    off what more w1 - w0 moves (`Taps::pair_a`), so a slope sees c's mechanism fall as the pair's rises.
///  - Else the cause stays independent at w = w0 + share (w1 - w0), share the probability that the state is the other one.
/// The share sums theta over the causes that flip the tap; on a cause's own qubit the two-state chain is followed exactly,
/// u' = (1 - w0 - w1) u + (w1 - w0) with u = 1 - 2 share. Third order is dropped.
fn causes(s: &Structure, program: &Program, held: Option<&[f64]>, mut add: impl FnMut(i32, f64, i32, f64, f64)) -> Result<(bool, Vec<f64>)> {
    let mismatch = || {
        invalid(
            "the program priced",
            "have the ops, table shapes and readout rows the structure was built from",
            (program.n_sites(), program.n_records()),
        )
    };
    let (mut n_sites, mut n_rec, mut n_reset, mut leaks) = (0usize, 0usize, 0usize, false);
    for o in &program.ops {
        match kind(o) {
            K_NOISE => n_sites += 1,
            K_MEAS => {
                n_rec += (code(o) != R) as usize;
                n_reset += (o[3] != 0) as usize;
            }
            K_LEAK => leaks = true,
            _ => {}
        }
    }
    if n_sites + 1 != s.site_ptr.len()
        || n_rec != s.rec_mech.len()
        || n_reset != s.reset_mech.len()
        || program.n_detectors() != s.dem.n_detectors as usize
        || program.n_observables() != s.dem.n_observables as usize
    {
        return mismatch();
    }
    // no chain: every site at multiplier 1, a record row a chain moves at its mean chances
    let (mult, rr) = if program.site_mod.is_empty() && !program.rec_moves() { (Vec::new(), Vec::new()) } else { program.means() };
    let rr = if program.rec_moves() { rr } else { Vec::new() };
    let (n_ro, n_rs) = (program.readouts.len(), program.resets.len());
    let row = |i: usize, own: [f64; 2]| rr.get(i).copied().unwrap_or(own);
    let moved = |i: usize| program.rec_modset(i).is_some();
    let cls: Vec<u8> = (0..program.n_tables()).map(|t| class(program, t)).collect();
    let facts = || -> Result<&Facts> {
        match s.facts.get() {
            Some(f) => Ok(f),
            None => {
                let f = noiseless_facts(program)?;
                Ok(s.facts.get_or_init(|| f))
            }
        }
    };
    let slots = s.slots.get_or_init(|| slots(s));
    // cached taps are filed by op index, so a program of this structure with other ops makes its own
    let own = match s.taps.get() {
        Some(t) if t.kinds != op_kinds(program) => Some(taps(s, program, facts()?)?),
        _ => None,
    };
    let tapped = || -> Result<&Taps> {
        match own.as_ref().or(s.taps.get()) {
            Some(t) => Ok(t),
            None => {
                let t = taps(s, program, facts()?)?;
                Ok(s.taps.get_or_init(|| t))
            }
        }
    };
    // the shares these rates make: only where some price can depend on a state, and none is held
    let uneven = |rows: &[[f64; 2]]| rows.iter().any(|r| r[0] != r[1]);
    let asks = cls.contains(&RESETS) || uneven(&program.readouts) || uneven(&program.resets) || uneven(&program.xtalk_p);
    let mut sh = match held {
        None if asks => Some(tapped()?).filter(|t| !t.qubit.is_empty()).map(|t| Shares {
            t,
            diff: vec![0.0; t.qubit.len()],
            log: vec![0.0; t.qubit.len()],
            sign: vec![1.0; program.n_qubits as usize],
            left: vec![0.0; t.paired as usize],
            place: vec![NONE; t.paired as usize],
            out: Vec::new(),
            joint: vec![0.0; t.joint.len()],
            pair: vec![0.0; 2 * t.pair_c.len()],
        }),
        _ => None,
    };
    fn bad<T>(n: usize) -> Result<T> {
        invalid("the shares held", "be what shares() gave for a program of this structure", n)
    }
    let (held_pair, held_per): (&[f64], &[f64]) = match held {
        Some(h) => match h.first().map(|&n| n as usize) {
            Some(n) if 2 * n < h.len() && (h.len() - 1) % 2 == 0 => (&h[1..1 + 2 * n], &h[1 + 2 * n..]),
            _ => return bad(h.len()),
        },
        None => (&[], &[]),
    };
    let held_taps = if held_pair.is_empty() { None } else { Some(tapped()?).filter(|t| 2 * t.pair_c.len() == held_pair.len()) };
    if !held_pair.is_empty() && held_taps.is_none() {
        return bad(held_pair.len());
    }
    let (mut d, mut deltas) = (0usize, Vec::new());
    let count_fixed = sh.is_some() || held_taps.is_some();
    let mut count = 0usize;
    let priced = |sh: &mut Option<Shares>, d: &mut usize, deltas: &mut Vec<f64>, k: u32, w0: f64, w1: f64, count: usize| -> Result<(f64, f64)> {
        let share = match (held, sh.as_mut()) {
            (Some(_), _) => match held_per.get(2 * count) {
                Some(&x) if (0.0..=1.0).contains(&x) => x,
                None if held_per.is_empty() => 0.0,
                _ => return bad(held_per.len()),
            },
            (None, Some(sh)) => sh.pairs(*d, k, w0, w1),
            (None, None) => 0.0,
        };
        let mut w = w0 + share * (w1 - w0);
        if let Some(t) = held_taps {
            deltas.push(w1 - w0);
            // held, a pair moves with this cause's numbers: what it took off the earlier fault comes off again as w1 - w0 grows
            for j in (t.pair_ptr[*d] as usize..t.pair_ptr[*d + 1] as usize).filter(|&j| t.pair_g[j] < 0) {
                w += held_pair[2 * j + 1] - held_pair[2 * j] * (w1 - w0);
            }
        }
        *d += 1;
        Ok((w, share))
    };
    // a cause is handed on at once, or kept while later pairs may still move it
    let mut put = |sh: &mut Option<Shares>, m: i32, w: f64, k: i32, share: f64, count: &mut usize| -> Result<()> {
        match (held, sh.as_mut()) {
            (Some(_), _) => match held_per.get(2 * *count + 1) {
                Some(&took) => add(m, w * (1.0 - took), k, share, took),
                None if held_per.is_empty() => add(m, w, k, 0.0, 0.0),
                None => return bad(held_per.len()),
            },
            (None, Some(sh)) => sh.out.push((m, w, k, share, w)),
            (None, None) => add(m, w, k, share, 0.0),
        }
        *count += 1;
        Ok(())
    };

    let mut local: Vec<(i32, f64)> = Vec::new();
    let (mut site, mut rec, mut reset) = (0, 0, 0);
    let (n_sites, n_rec) = (n_sites as i32, n_rec as i32);
    let nb = s.branch_mech.len();
    let mut exact = !leaks;
    for (i, o) in program.ops.iter().enumerate() {
        let tap = sh.as_ref().map_or(NONE, |sh| sh.t.at[i]);
        if tap != NONE {
            sh.as_mut().unwrap().reach(tap);
        }
        if kind(o) == K_MEAS && o[3] != 0 {
            let m = s.reset_mech[reset];
            let [p01, p10] = row(n_ro + o[3] as usize - 1, program.resets[o[3] as usize - 1]);
            let met = if p01 != p10 || count_fixed { facts()?.met[reset] } else { 2 };
            let (w0, w1) = match met {
                0 => (p01, p10),
                1 => (p10, p01),
                _ => (0.5 * (p01 + p10), 0.5 * (p01 + p10)),
            };
            let (mut w, mut share) = (w0, 0.0);
            if met < 2 && m >= 0 {
                (w, share) = priced(&mut sh, &mut d, &mut deltas, tap, w0, w1, count)?;
            } else if met < 2 {
                // a reset nothing reads still leaves its X for the states after it
                w = w0 + sh.as_ref().map_or(0.0, |sh| sh.share(tap)) * (w1 - w0);
                d += 1;
                if held_taps.is_some() {
                    deltas.push(0.0);
                }
            }
            if m >= 0 {
                // its own source, after the sites and records; exact only when it fails alike either way
                exact &= p01 == p10 && !moved(n_ro + o[3] as usize - 1);
                if let Some(sh) = sh.as_mut() {
                    sh.met(nb + reset, w0, 0);
                }
                put(&mut sh, m, w, n_sites + n_rec + reset as i32, share, &mut count)?;
            }
            // the X it leaves is the state from here on, whatever came before
            if let Some(sh) = sh.as_mut() {
                sh.fire(sh.t.reset_flip[reset], w, None);
            }
            reset += 1;
        }
        match kind(o) {
            K_NOISE if !s.fan.is_empty() && s.fan.contains_key(&(site as u32)) => {
                // a gate that fails: branch b's weight is shared evenly by its 2^k signatures
                let (own, first) = (o[3] as usize, s.site_ptr[site] as usize);
                let ks = &s.fan[&(site as u32)];
                if cls[own] != CLIFFORD || ks.len() != program.branches(own).len() || ks.iter().map(|&k| 1usize << k).sum::<usize>() != s.site_ptr[site + 1] as usize - first {
                    return mismatch();
                }
                if program.signed(own) {
                    return Err(Error::Unsupported(format!(
                        "a gate that fails at qubit {} must fail with a probability: its table has a negative weight, \
                         a coherent mix of Cliffords, which has no detector error model.",
                        o[1]
                    )));
                }
                local.clear();
                let mut at = first;
                for (b, &k) in program.branches(own).zip(ks) {
                    let share = program.branch_w[b] / (1u64 << k) as f64;
                    for &m in &s.branch_mech[at..at + (1 << k)] {
                        if m < 0 {
                            continue;
                        }
                        match local.iter_mut().find(|e| e.0 == m) {
                            Some(e) => e.1 += share,
                            None => local.push((m, share)),
                        }
                    }
                    at += 1 << k;
                }
                // a fan is one fault alone in the noiseless circuit, so the sources' law is not the program's own
                exact = false;
                let ml = mult.get(site).copied().unwrap_or(1.0);
                for &(m, w) in &local {
                    put(&mut sh, m, w * ml, site as i32, 0.0, &mut count)?;
                }
                site += 1;
            }
            K_NOISE => {
                let own = o[3] as usize;
                let t = dem_table(program, own, cls[own]);
                let (first, end) = (s.site_ptr[site] as usize, s.site_ptr[site + 1] as usize);
                let ws = &program.branch_w[program.branches(t)];
                if cls[own] == CLIFFORD || ws.len() != end - first {
                    return mismatch();
                }
                local.clear();
                let ml = mult.get(site).copied().unwrap_or(1.0);
                exact &= t == own && ml == 1.0;
                let pin = if t == own { 2 } else { facts()?.pins[site] };
                if pin < 2 {
                    // the flip is the model's X on that qubit (a Z does nothing to |0> or |1>)
                    let flip = |z: u8| -> f64 { program.branches(own).filter(|&b| flips(program.branch(b), z)).map(|b| program.branch_w[b]).sum() };
                    let (w0, w1) = (flip(pin) * ml, flip(pin ^ 1) * ml);
                    let x = program.branches(t).position(|b| *program.branch(b) == [[OP_X as u32, 0]]);
                    let Some(x) = x else {
                        return invalid("the Pauli table beside a table with a reset", "hold an X on the qubit", t);
                    };
                    if w0 < 0.0 || w1 < 0.0 {
                        return invalid("a reset table's flip of a qubit in |0> or |1>", "have a weight >= 0", w0.min(w1));
                    }
                    let m = s.branch_mech[first + x];
                    let (w, share) = if m >= 0 {
                        priced(&mut sh, &mut d, &mut deltas, tap, w0, w1, count)?
                    } else {
                        // a flip no detector sees still changes the state for the taps after it
                        d += 1;
                        if held_taps.is_some() {
                            deltas.push(0.0);
                        }
                        let share = sh.as_ref().map_or(0.0, |sh| sh.share(tap));
                        (w0 + share * (w1 - w0), share)
                    };
                    if m >= 0 {
                        if let Some(sh) = sh.as_mut() {
                            sh.met(first + x, w0, 0);
                        }
                        put(&mut sh, m, w, site as i32, share, &mut count)?;
                    }
                    if let Some(sh) = sh.as_mut() {
                        // on its own qubit the flip follows the state: u' = (1 - w0 - w1) u + (w1 - w0)
                        let u = 1.0 - 2.0 * sh.share(tap);
                        let next = (1.0 - w0 - w1) * u + (w1 - w0);
                        let mean = w0 + 0.5 * (1.0 - u) * (w1 - w0);
                        let mine = if u > 0.0 && next > 0.0 { -(next / u).ln() } else { theta(mean) };
                        sh.fire(sh.t.branch[sh.t.ptr[site] as usize + x], mean, Some((o[1], mine)));
                    }
                } else {
                    for ((&m, &w), &j) in s.branch_mech[first..end].iter().zip(ws).zip(&slots[first..end]) {
                        if w < 0.0 {
                            return invalid("a noise site's DEM table", "have weights >= 0", w);
                        }
                        // branches of one mechanism add, into the cause `slots` names
                        if m >= 0 {
                            match j as usize {
                                j if j == local.len() => local.push((m, w)),
                                j => local[j].1 += w,
                            }
                        }
                    }
                    if let Some(sh) = sh.as_mut() {
                        for (k, &w) in ws.iter().enumerate() {
                            if s.branch_mech[first + k] >= 0 {
                                sh.met(first + k, w * ml, slots[first + k]);
                            }
                        }
                    }
                    for &(m, w) in &local {
                        put(&mut sh, m, w * ml, site as i32, 0.0, &mut count)?;
                    }
                    if let Some(sh) = sh.as_mut() {
                        let at = sh.t.ptr[site] as usize;
                        if sh.t.ptr[site + 1] as usize - at != ws.len() {
                            return mismatch();
                        }
                        local.clear();
                        for (k, &w) in ws.iter().enumerate() {
                            let v = sh.t.branch[at + k];
                            if v >= 0 {
                                match local.iter_mut().find(|e| e.0 == v) {
                                    Some(e) => e.1 += w * ml,
                                    None => local.push((v, w * ml)),
                                }
                            }
                        }
                        for &(v, w) in &local {
                            sh.fire(v, w, None);
                        }
                    }
                }
                site += 1;
            }
            K_MEAS if code(o) != R => {
                let m = s.rec_mech[rec];
                if (o[2] != 0) != (m != -2) {
                    return mismatch();
                }
                if o[2] != 0 {
                    let [p01, p10] = row(o[2] as usize - 1, program.readouts[o[2] as usize - 1]);
                    let met = if p01 != p10 || count_fixed { facts()?.outcomes[rec] } else { 2 };
                    let (w0, w1) = match met {
                        0 => (p01, p10),
                        1 => (p10, p01),
                        _ => (0.5 * (p01 + p10), 0.5 * (p01 + p10)),
                    };
                    if m >= 0 {
                        exact &= p01 == p10 && !moved(o[2] as usize - 1);
                        let (mut w, mut share) = (w0, 0.0);
                        if met < 2 {
                            (w, share) = priced(&mut sh, &mut d, &mut deltas, tap, w0, w1, count)?;
                        }
                        if let Some(sh) = sh.as_mut() {
                            sh.met(nb + s.reset_mech.len() + rec, w0, 0);
                        }
                        put(&mut sh, m, w, n_sites + rec as i32, share, &mut count)?;
                        // a wrong record changes a state only through a gate conditioned on it
                        if let Some(sh) = sh.as_mut() {
                            sh.fire(sh.t.rec_flip[rec], w, None);
                        }
                    } else if met < 2 {
                        d += 1;
                        if held_taps.is_some() {
                            deltas.push(0.0);
                        }
                    }
                }
                rec += 1;
            }
            _ => {}
        }
    }
    // readout crosstalk: the flip the noiseless outcome of b picks when fixed, else the mean; a crosstalk flip of a record a
    // gate is conditioned on is not counted in the shares after that gate
    let n_resets = s.reset_mech.len() as i32;
    for (k, (&[a, b], &own)) in program.xtalk.iter().zip(&program.xtalk_p).enumerate() {
        let [p0, p1] = row(n_ro + n_rs + k, own);
        exact &= !moved(n_ro + n_rs + k);
        let m = s.rec_mech[a as usize];
        if m == -2 {
            return invalid("a readout crosstalk row", "flip a record whose measurement has a readout row", a);
        }
        let met = if p0 != p1 || count_fixed { facts()?.outcomes[b as usize] } else { 2 };
        let (w0, w1) = match met {
            0 => (p0, p1),
            1 => (p1, p0),
            _ => (0.5 * (p0 + p1), 0.5 * (p0 + p1)),
        };
        if m >= 0 {
            exact &= p0 == p1;
            let (mut w, mut share) = (w0, 0.0);
            if met < 2 {
                let tap = sh.as_ref().map_or(NONE, |sh| sh.t.rec[b as usize]);
                (w, share) = priced(&mut sh, &mut d, &mut deltas, tap, w0, w1, count)?;
            }
            put(&mut sh, m, w, n_sites + n_rec + n_resets + k as i32, share, &mut count)?;
        } else if met < 2 {
            d += 1;
            if held_taps.is_some() {
                deltas.push(0.0);
            }
        }
    }
    // the joint causes, after every other: each in its priced cause's source
    let mut pairs = Vec::new();
    match (held_taps, sh) {
        (Some(t), _) => {
            if d + 1 != t.pair_ptr.len() || held_per.len() != 2 * (count + t.joint.len()) {
                return bad(held_per.len());
            }
            let mut joint = vec![0.0; t.joint.len()];
            for (d, delta) in deltas.iter().enumerate() {
                for j in t.pair_ptr[d] as usize..t.pair_ptr[d + 1] as usize {
                    if t.pair_g[j] >= 0 {
                        let (had, moved) = (held_pair[2 * j], held_pair[2 * j + 1]);
                        joint[t.pair_g[j] as usize] += had * delta;
                        joint[t.pair_a[j] as usize] += moved - had * delta;
                    }
                }
            }
            for (&[m, k], w) in t.joint.iter().zip(joint) {
                add(m, w, k, 0.0, 0.0);
            }
        }
        (None, Some(sh)) => {
            debug_assert_eq!(d + 1, sh.t.pair_ptr.len(), "the pass meets the priced causes `taps` listed");
            for (m, w, k, share, before) in sh.out {
                add(m, w, k, share, if before != 0.0 { 1.0 - w / before } else { 0.0 });
            }
            for (&[m, k], w) in sh.t.joint.iter().zip(sh.joint) {
                add(m, w, k, 0.0, 0.0);
            }
            pairs = sh.pair;
        }
        (None, None) => {
            if held.is_some() && !held_per.is_empty() && held_per.len() != 2 * count {
                return bad(held_per.len());
            }
        }
    }
    Ok((exact, pairs))
}

/// Per branch, the cause of its site it adds to: the site's mechanisms in order of first appearance (no mechanism: 0).
// quadratic in a site's branches (at most 15 for Paulis); a fan's 2^k are left to `causes`
fn slots(s: &Structure) -> Vec<u32> {
    let mut out = vec![0u32; s.branch_mech.len()];
    for (site, w) in s.site_ptr.windows(2).enumerate() {
        if s.fan.contains_key(&(site as u32)) {
            continue;
        }
        let (ms, slot) = (&s.branch_mech[w[0] as usize..w[1] as usize], &mut out[w[0] as usize..w[1] as usize]);
        let mut n = 0;
        for k in 0..ms.len() {
            if ms[k] < 0 {
                continue;
            }
            slot[k] = match (0..k).find(|&j| ms[j] == ms[k]) {
                Some(j) => slot[j],
                None => {
                    n += 1;
                    n - 1
                }
            };
        }
    }
    out
}

pub fn build(program: &Program) -> Result<Dem> {
    let s = structure(program)?;
    let p = price(&s, program)?;
    Ok(Dem { p, ..s.dem })
}

/// One noiseless run -> its records; run `k` has its own stream, so nothing depends on the core count.
fn run(program: &Program, seed: u64, k: usize) -> Vec<bool> {
    let n = program.n_qubits as usize;
    let mut t = ColTableau::new(n, Some(splitmix_finalize(seed ^ (k as u64 + 1).wrapping_mul(GOLDEN))));
    for o in &program.ops {
        match kind(o) {
            K_GATE => {
                if o[3] != 0 {
                    let m = o[3] as usize - 1;
                    if m >= t.inner.record.len() {
                        t.flush_pending();
                    }
                    if !t.inner.record[m] {
                        continue;
                    }
                }
                t.gate(code(o) as u8, o[1] as usize, o[2] as usize);
            }
            K_MEAS => t.defer_meas(o[1] as usize, code(o) as u8),
            _ => {}
        }
    }
    t.flush_pending();
    std::mem::take(&mut t.inner.record)
}

pub fn noiseless(program: &Program, shots: usize, seed: u64) -> BitMat {
    let runs: Vec<Vec<bool>> = (0..shots).into_par_iter().map(|k| run(program, seed, k)).collect();
    let mut out = BitMat::zeros(shots, program.n_records());
    for (k, run) in runs.iter().enumerate() {
        for (j, &bit) in run.iter().enumerate() {
            if bit {
                out.set(k, j, true);
            }
        }
    }
    out
}

/// Per tick mark, what an X and a Z on each qubit there would flip of the observables: bit `(2q + z) * n_observables + o`
/// of the mark's row (z = 1 for the Z).
pub fn obs_frames(program: &Program) -> Result<BitMat> {
    let (nq, no) = (program.n_qubits as usize, program.n_observables());
    if no > 64 {
        // the frames ride in a u64 per qubit; past 64 observables they would need lists, as in `sweep`
        return Err(Error::Unsupported(format!("observable frames take at most 64 observables, got {no}.")));
    }
    let mut rec = vec![0u64; program.n_records()];
    for o in 0..no {
        program.observable(o).iter().for_each(|&r| rec[r as usize] ^= 1 << o);
    }
    let (mut s, mut r) = (vec![0u64; 2 * nq], program.n_records());
    let mut out = BitMat::zeros(program.n_marks(), 2 * nq * no);
    for o in program.ops.iter().rev() {
        let (a, b) = (o[1] as usize, o[2] as usize);
        match kind(o) {
            K_MARK => {
                for (i, &m) in s.iter().enumerate() {
                    (0..no).filter(|k| m >> k & 1 == 1).for_each(|k| out.set(a, i * no + k, true));
                }
            }
            K_GATE if o[3] != 0 => {
                let (g, m) = (code(o), o[3] as usize - 1);
                if g != OP_Z as u32 {
                    rec[m] ^= s[2 * a];
                }
                if g != OP_X as u32 {
                    rec[m] ^= s[2 * a + 1];
                }
            }
            K_GATE => match code(o) as u8 {
                OP_H => s.swap(2 * a, 2 * a + 1),
                OP_S | OP_S_DAG => s[2 * a] ^= s[2 * a + 1],
                OP_CX => {
                    s[2 * a] ^= s[2 * b];
                    s[2 * b + 1] ^= s[2 * a + 1];
                }
                OP_CZ => {
                    s[2 * a] ^= s[2 * b + 1];
                    s[2 * b] ^= s[2 * a + 1];
                }
                OP_SWAP => {
                    s.swap(2 * a, 2 * b);
                    s.swap(2 * a + 1, 2 * b + 1);
                }
                _ => {}
            },
            K_MEAS if code(o) == R => (s[2 * a], s[2 * a + 1]) = (0, 0),
            K_MEAS => {
                r -= 1;
                if code(o) == MR {
                    (s[2 * a], s[2 * a + 1]) = (rec[r], 0);
                } else {
                    s[2 * a] ^= rec[r];
                }
            }
            _ => {}
        }
    }
    Ok(out)
}

/// Per record without noise: its bit when every coin is 0, and its coins; a parity is fixed iff its coins cancel.
pub fn coins(program: &Program) -> Result<Vec<(bool, Vec<u32>)>> {
    Ok(sym_run(program, None)?.0)
}

/// What the noiseless circuit fixes: per record its outcome and per reset site its qubit's Z (0, 1, or 2: not fixed).
/// A reset is a Pauli on a pinned qubit and a quarter each of I, X, Y, Z on any other.
#[derive(Clone, Debug, Default, PartialEq)]
struct Facts {
    outcomes: Vec<u8>,
    pins: Vec<u8>,
    /// Per reset with a row of `resets`: the outcome its hidden readout meets (0, 1, or 2 as above).
    met: Vec<u8>,
}

/// A site's look at its qubit's Z, beside M, MR and R: it collapses nothing.
const LOOK: u8 = 3;

const FREE: u8 = 2;

/// `Facts` from one run in which every random outcome is 0 and each stabilizer's sign carries the coins it is XOR-ed with:
/// a record or Z is fixed iff its list is empty. Collapses wait until a gate touches their qubit (`ColTableau::defer_meas`).
fn noiseless_facts(program: &Program) -> Result<Facts> {
    let (rec, pins, met) = sym_run(program, None)?;
    let outcomes = rec.iter().map(|(bit, coins)| if coins.is_empty() { *bit as u8 } else { 2 }).collect();
    Ok(Facts { outcomes, pins, met })
}

fn sym_run(program: &Program, fault: Option<(usize, usize)>) -> Result<(Sym, Vec<u8>, Vec<u8>)> {
    let n = program.n_qubits as usize;
    let cls: Vec<u8> = (0..program.n_tables()).map(|t| class(program, t)).collect();
    let mut t = ColTableau::new(n, Some(0));
    let mut run = Run { sym: vec![Vec::new(); 2 * n + 1], pmask: vec![false; n], known: vec![0; n], ..Run::default() };
    let mut pins = vec![2u8; program.n_sites()];
    // the stabilizer rows n..2n of a column plane
    let mut stab = vec![0u64; t.rw];
    for r in n..2 * n {
        stab[r >> 6] |= 1 << (r & 63);
    }
    // per reset with a row: the record that reads what it meets, or `usize::MAX` for an R (its outcomes go to `Run::met`)
    let mut met_rec: Vec<usize> = Vec::new();
    let (mut site, mut n_rec) = (0, 0);
    for o in &program.ops {
        let (a, b) = (o[1] as usize, o[2] as usize);
        match kind(o) {
            K_GATE => {
                let g = code(o) as u8;
                if run.pmask[a] || (matches!(g, OP_CX | OP_CZ | OP_SWAP) && run.pmask[b]) {
                    run.flush(&mut t, &mut pins);
                }
                if o[3] != 0 {
                    let m = o[3] as usize - 1;
                    if m >= run.rec.len() {
                        run.flush(&mut t, &mut pins);
                    }
                    let (bit, coins) = std::mem::take(&mut run.rec[m]);
                    if !coins.is_empty() {
                        if g != OP_Z {
                            run.known[a] = FREE;
                        }
                        if !is_pauli(g as u32) {
                            return Err(Error::Unsupported(format!(
                                "a detector error model must see only Paulis conditioned on records, got opcode {g} \
                                 on qubit {a} conditioned on record {m}. A conditioned Clifford makes errors nonlinear."
                            )));
                        }
                        // in a shot where the record differs the Pauli flips the stabilizers it anticommutes with
                        t.to_col();
                        let at = |v: &[u64], r: usize| v[a * t.rw + (r >> 6)] >> (r & 63) & 1 == 1;
                        for r in n..2 * n {
                            let anti = (g != OP_Z && at(&t.zc, r)) ^ (g != OP_X && at(&t.xc, r));
                            if anti {
                                xor(&mut run.sym[r], &coins, &mut run.buf);
                            }
                        }
                    }
                    run.rec[m] = (bit, coins);
                    if !bit {
                        continue;
                    }
                }
                run.gate(&mut t, g, a, b);
            }
            K_MEAS => {
                // an R's `idx`: 0, or 1 + its place in `Run::met`
                let mut idx = if code(o) == R { 0 } else { n_rec };
                if o[3] != 0 {
                    met_rec.push(if code(o) == R { usize::MAX } else { n_rec });
                    if code(o) == R {
                        run.met.push(2);
                        idx = run.met.len();
                    }
                }
                n_rec += (code(o) != R) as usize;
                run.pend.push((a, code(o) as u8, idx));
                run.pmask[a] = true;
            }
            K_NOISE => {
                if cls[o[3] as usize] == RESETS {
                    // after its own pending collapse the Z is fixed; a Z `known` is the pin; else a look where the tableau fixes it
                    if run.pmask[a] {
                        run.pend.push((a, LOOK, site));
                    } else if run.known[a] != FREE {
                        pins[site] = run.known[a];
                    } else {
                        t.to_col();
                        let plane = &t.xc[a * t.rw..(a + 1) * t.rw];
                        if !plane.iter().zip(&stab).any(|(x, m)| x & m != 0) {
                            run.pend.push((a, LOOK, site));
                            run.pmask[a] = true;
                        }
                    }
                }
                if fault.is_some_and(|f| f.0 == site) {
                    // slot 0 is the site's first qubit; a two-qubit opcode acts on (its slot, the other slot)
                    for op in program.branch(fault.unwrap().1) {
                        let (g, q) = (op[0] as u8, if op[1] == 0 { (a, b) } else { (b, a) });
                        if run.pmask[q.0] || (matches!(g, OP_CX | OP_CZ | OP_SWAP) && run.pmask[q.1]) {
                            run.flush(&mut t, &mut pins);
                        }
                        run.gate(&mut t, g, q.0, q.1);
                    }
                }
                site += 1;
            }
            _ => {}
        }
    }
    run.flush(&mut t, &mut pins);
    // what each reset with a row meets: an MR's own record, an R's own look
    let mut bare = run.met.iter();
    let met = met_rec
        .iter()
        .map(|&r| if r == usize::MAX { *bare.next().unwrap() } else if run.rec[r].1.is_empty() { run.rec[r].0 as u8 } else { 2 })
        .collect();
    Ok((run.rec, pins, met))
}

#[derive(Default)]
struct Run {
    /// per tableau row, the coins its sign is XOR-ed with; only rows n..2n and the scratch row 2n are kept
    sym: Vec<Vec<u32>>,
    /// Collapses waiting for a gate on their qubit: (qubit, M / MR / R / LOOK, record or site).
    pend: Vec<(usize, u8, usize)>,
    pmask: Vec<bool>,
    rec: Vec<(bool, Vec<u32>)>,
    met: Vec<u8>,
    /// per qubit its Z where simple to follow (0 or 1, else FREE): saves the look and two transposes at a qubit at rest
    known: Vec<u8>,
    coins: u32,
    buf: Vec<u32>,
}

impl Run {
    fn gate(&mut self, t: &mut ColTableau, g: u8, a: usize, b: usize) {
        t.gate(g, a, b);
        let k = &mut self.known;
        match g {
            OP_X | OP_Y if k[a] != FREE => k[a] ^= 1,
            OP_X | OP_Y | OP_Z | OP_S | OP_S_DAG | OP_CZ => {}
            OP_CX => k[b] = if k[a] == FREE || k[b] == FREE { FREE } else { k[a] ^ k[b] },
            OP_SWAP => k.swap(a, b),
            _ => {
                k[a] = FREE;
                if b < k.len() {
                    k[b] = FREE;
                }
            }
        }
    }

    /// CHP's measurement of Z on the row-major tableau, with the coins carried through every row product.
    fn flush(&mut self, t: &mut ColTableau, pins: &mut [u8]) {
        if self.pend.is_empty() {
            return;
        }
        t.to_row();
        let tab = &mut t.inner;
        let n = tab.nq;
        for i in 0..self.pend.len() {
            let (a, k, idx) = self.pend[i];
            self.pmask[a] = false;
            let anti = |tab: &RowTableau, r: usize| tab.get_x(r, a);
            let (bit, coins) = match (n..2 * n).find(|&p| anti(tab, p)) {
                // a look only ever meets a fixed Z (a collapse on another qubit keeps it fixed)
                Some(_) if k == LOOK => continue,
                Some(p) => {
                    for r in (0..2 * n).filter(|&r| r != p) {
                        if anti(tab, r) {
                            rowsum_words(&mut tab.xs, &mut tab.zs, &mut tab.signs, tab.w, r, p);
                            if r >= n {
                                xor_in(&mut self.sym, r, p, &mut self.buf);
                            }
                        }
                    }
                    tab.copy_row(p - n, p);
                    tab.zero_row(p);
                    tab.zs[p * tab.w + (a >> 6)] |= 1u64 << (a & 63);
                    self.sym[p] = vec![self.coins];
                    self.coins += 1;
                    (false, self.sym[p].clone())
                }
                None => {
                    let sc = 2 * n;
                    tab.zero_row(sc);
                    self.sym[sc].clear();
                    for r in 0..n {
                        if anti(tab, r) {
                            rowsum_words(&mut tab.xs, &mut tab.zs, &mut tab.signs, tab.w, sc, r + n);
                            xor_in(&mut self.sym, sc, r + n, &mut self.buf);
                        }
                    }
                    (tab.signs[sc] != 0, self.sym[sc].clone())
                }
            };
            if k == MR as u8 || k == R as u8 {
                // back to |0>: an X where the outcome is 1, in this run and in the shots its coins pick
                if bit {
                    tab.x(a);
                }
                if !coins.is_empty() {
                    for r in (n..2 * n).filter(|&r| tab.get_z(r, a)) {
                        xor(&mut self.sym[r], &coins, &mut self.buf);
                    }
                }
            }
            if k != LOOK {
                self.known[a] = if k != M as u8 { 0 } else if coins.is_empty() { bit as u8 } else { FREE };
            }
            match k {
                LOOK if coins.is_empty() => pins[idx] = bit as u8,
                LOOK => {}
                _ if k == R as u8 => {
                    if idx != 0 {
                        self.met[idx - 1] = if coins.is_empty() { bit as u8 } else { 2 };
                    }
                }
                _ => {
                    debug_assert_eq!(idx, self.rec.len());
                    self.rec.push((bit, coins));
                }
            }
        }
        self.pend.clear();
    }
}

/// A hash of everything `structure` and `noiseless_facts` read and nothing they do not (rates, which table a site names):
/// equal keys, one structure.
pub fn key(program: &Program) -> u64 {
    let shape: Vec<u64> = (0..program.n_tables())
        .map(|t| {
            let mut h = DefaultHasher::new();
            program.branches(t).for_each(|b| program.branch(b).hash(&mut h));
            h.finish()
        })
        .collect();
    let own: Vec<u8> = (0..program.n_tables()).map(|t| class(program, t)).collect();
    let mut h = DefaultHasher::new();
    program.n_qubits.hash(&mut h);
    for o in &program.ops {
        match kind(o) {
            K_GATE => o.hash(&mut h),
            K_MEAS => (o[0], o[1], o[2] != 0, o[3] != 0).hash(&mut h),
            K_NOISE => {
                let t = o[3] as usize;
                (o[0], o[1], o[2], shape[dem_table(program, t, own[t])], own[t]).hash(&mut h)
            }
            _ => {}
        }
    }
    (&program.det_ptr, &program.det_rec, &program.obs_ptr, &program.obs_rec).hash(&mut h);
    // the crosstalk rows are causes (`terms`): two programs of one structure have the same
    if !program.xtalk.is_empty() {
        program.xtalk.hash(&mut h);
    }
    h.finish()
}

/// The model with every mechanism its sites split by stim's rule written as its parts, and every other hyperedge as its
/// likeliest cover by whole edges; `origin` names each part's parent. A hyperedge with no cover is left out.
pub fn graphlike(dem: &Dem, s: Option<&Structure>) -> Result<Dem> {
    if !dem.origin.is_empty() {
        return Ok(dem.clone());
    }
    let split = match s {
        None => None,
        Some(s) if (&s.dem.det_ptr, &s.dem.det, &s.dem.obs_ptr, &s.dem.obs) == (&dem.det_ptr, &dem.det, &dem.obs_ptr, &dem.obs) => Some(s),
        Some(_) => return invalid("the structure given to graphlike", "be the one the model was priced from", dem.len()),
    };
    let parts = |m: usize| split.map_or(0..0, |s| s.part_at[m] as usize..s.part_at[m + 1] as usize);
    // what a hyperedge no site splits may be covered by: the mechanisms that stay whole
    let mut edges: HashMap<(u32, u32), Vec<u32>> = HashMap::new();
    for m in (0..dem.len()).filter(|&m| parts(m).is_empty()) {
        match *dem.dets(m) {
            [a] => edges.entry((a, NONE)).or_default().push(m as u32),
            [a, b] => edges.entry((a, b)).or_default().push(m as u32),
            _ => {}
        }
    }
    let nd = dem.n_detectors;
    let mut out = Dem {
        n_detectors: nd,
        n_observables: dem.n_observables,
        det_ptr: vec![0],
        obs_ptr: vec![0],
        ..Dem::default()
    };
    let mut row = |d: &[u32], o: &mut dyn Iterator<Item = u32>, m: usize| {
        out.p.push(dem.p[m]);
        out.det.extend_from_slice(d);
        out.obs.extend(o);
        out.det_ptr.push(out.det.len() as u32);
        out.obs_ptr.push(out.obs.len() as u32);
        out.origin.push(m as u32);
    };
    for m in 0..dem.len() {
        if let (Some(s), false) = (split, parts(m).is_empty()) {
            for k in parts(m) {
                let (d, o) = halves(&s.part_sig[s.part_ptr[k] as usize..s.part_ptr[k + 1] as usize], nd);
                row(d, &mut o.iter().map(|&x| x - nd), m);
            }
        } else if dem.dets(m).len() <= 2 {
            row(dem.dets(m), &mut dem.obss(m).iter().copied(), m);
        } else if let Some(mut parts) = cover(dem, &edges, m) {
            parts.sort_unstable();
            for k in parts {
                row(dem.dets(k as usize), &mut dem.obss(k as usize).iter().copied(), m);
            }
        }
    }
    Ok(out)
}

/// The likeliest cover of hyperedge `m` by `edges` (largest sum of ln p), observables XOR-ing to `m`'s, within BUDGET steps.
fn cover(dem: &Dem, edges: &HashMap<(u32, u32), Vec<u32>>, m: usize) -> Option<Vec<u32>> {
    let dets = dem.dets(m);
    if dets.len() > 64 {
        return None;
    }
    let mut c = Cover { dem, edges, dets, want: dem.obss(m), budget: BUDGET, parts: Vec::new(), best: None };
    c.go(u64::MAX >> (64 - dets.len()), Vec::new(), 0.0);
    c.best.map(|b| b.1)
}

struct Cover<'a> {
    dem: &'a Dem,
    edges: &'a HashMap<(u32, u32), Vec<u32>>,
    dets: &'a [u32],
    want: &'a [u32],
    budget: usize,
    parts: Vec<u32>,
    best: Option<(f64, Vec<u32>)>,
}

impl Cover<'_> {
    fn go(&mut self, left: u64, obs: Vec<u32>, ln: f64) {
        if self.best.as_ref().is_some_and(|b| ln <= b.0) {
            return;
        }
        if left == 0 {
            if obs == self.want {
                self.best = Some((ln, self.parts.clone()));
            }
            return;
        }
        if self.budget == 0 {
            return;
        }
        self.budget -= 1;
        let (dem, edges, dets) = (self.dem, self.edges, self.dets);
        let i = left.trailing_zeros() as usize;
        let rest = left & (left - 1);
        let pairs = (0..dets.len()).filter(|&j| rest >> j & 1 == 1).map(|j| ((dets[i], dets[j]), rest & !(1u64 << j)));
        let mut buf = Vec::new();
        for (key, next) in pairs.chain([((dets[i], NONE), rest)]) {
            for &k in edges.get(&key).into_iter().flatten() {
                let mut o = obs.clone();
                xor(&mut o, dem.obss(k as usize), &mut buf);
                self.parts.push(k);
                self.go(next, o, ln + dem.p[k as usize].max(f64::MIN_POSITIVE).ln());
                self.parts.pop();
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use qliff_core::program::{op, K_STEP};

    const X: u32 = OP_X as u32;
    const Y: u32 = OP_Y as u32;
    const Z: u32 = OP_Z as u32;

    fn prog(n: u32, ops: Vec<[u32; 4]>, tables: &[&[(f64, u32)]], dets: &[&[u32]], obs: &[&[u32]]) -> Program {
        let mut p = Program {
            n_qubits: n,
            ops,
            table_ptr: vec![0],
            branch_ptr: vec![0],
            det_ptr: vec![0],
            obs_ptr: vec![0],
            ..Program::default()
        };
        for t in tables {
            for &(w, pauli) in t.iter() {
                p.branch_w.push(w);
                p.branch_ops.push([pauli, 0]);
                p.branch_ptr.push(p.branch_ops.len() as u32);
            }
            p.table_ptr.push(p.branch_w.len() as u32);
        }
        for d in dets {
            p.det_rec.extend_from_slice(d);
            p.det_ptr.push(p.det_rec.len() as u32);
        }
        for o in obs {
            p.obs_rec.extend_from_slice(o);
            p.obs_ptr.push(p.obs_rec.len() as u32);
        }
        p
    }

    fn g1(c: u8, a: u32) -> [u32; 4] {
        op(K_GATE, c as u32, a, NONE, 0)
    }

    fn g2(c: u8, a: u32, b: u32) -> [u32; 4] {
        op(K_GATE, c as u32, a, b, 0)
    }

    fn meas(c: u32, a: u32, row: u32) -> [u32; 4] {
        op(K_MEAS, c, a, row, 0)
    }

    fn site(a: u32, t: u32) -> [u32; 4] {
        op(K_NOISE, 0, a, NONE, t)
    }

    fn mechs(d: &Dem) -> Vec<(Vec<u32>, Vec<u32>)> {
        (0..d.len()).map(|m| (d.dets(m).to_vec(), d.obss(m).to_vec())).collect()
    }

    fn close(a: &[f64], b: &[f64]) -> bool {
        a.len() == b.len() && a.iter().zip(b).all(|(x, y)| (x - y).abs() < 1e-12)
    }

    #[test]
    fn a_cx_spreads_x_and_not_z() {
        let p = prog(
            2,
            vec![site(0, 0), site(1, 1), g2(OP_CX, 0, 1), meas(M, 0, 0), meas(M, 1, 0)],
            &[&[(0.1, X)], &[(0.2, Z)]],
            &[&[0], &[1]],
            &[],
        );
        p.check().unwrap();
        let s = structure(&p).unwrap();
        assert_eq!(mechs(&s.dem), vec![(vec![0, 1], vec![])]);
        assert_eq!((s.site_ptr.clone(), s.branch_mech.clone()), (vec![0, 1, 2], vec![0, -1]));
        assert!(close(&price(&s, &p).unwrap(), &[0.1]));
    }

    #[test]
    fn an_mr_cuts() {
        let p = prog(
            1,
            vec![site(0, 0), meas(MR, 0, 0), site(0, 0), site(0, 1), meas(MR, 0, 0)],
            &[&[(0.1, X)], &[(0.3, Z)]],
            &[&[0], &[1], &[0, 1]],
            &[&[1]],
        );
        p.check().unwrap();
        let s = structure(&p).unwrap();
        assert_eq!(mechs(&s.dem), vec![(vec![0, 2], vec![]), (vec![1, 2], vec![0])]);
        assert_eq!(s.branch_mech, vec![0, 1, -1]);
        assert_eq!(s.rec_mech, vec![-2, -2]);
        s.dem.check().unwrap();
    }

    #[test]
    fn a_conditioned_x_adds_to_its_record() {
        let mut p = prog(
            2,
            vec![site(0, 0), meas(M, 0, 1), op(K_GATE, X, 1, NONE, 1), meas(M, 1, 0)],
            &[&[(0.1, X)]],
            &[&[1]],
            &[],
        );
        p.readouts = vec![[0.01, 0.01]];
        p.check().unwrap();
        let s = structure(&p).unwrap();
        assert_eq!(mechs(&s.dem), vec![(vec![0], vec![])]);
        assert_eq!((s.branch_mech.clone(), s.rec_mech.clone()), (vec![0], vec![0, -2]));
        assert!(close(&price(&s, &p).unwrap(), &[0.1 + 0.01 - 2.0 * 0.1 * 0.01]));
        assert_eq!(build(&p).unwrap().p.len(), 1);
    }

    #[test]
    fn terms_are_the_causes_price_combines_in_one_order_at_any_rate() {
        let at = |x: f64, y: f64, r: f64| {
            let mut p = prog(
                2,
                vec![site(0, 0), site(0, 1), meas(M, 0, 1), site(1, 0), meas(M, 1, 0)],
                &[&[(x, X), (y, Y)], &[(0.25, X), (0.5, Z)]],
                &[&[0], &[1]],
                &[],
            );
            p.readouts = vec![[r, r]];
            p.check().unwrap();
            p
        };
        let (a, b) = (at(0.01, 0.02, 0.05), at(0.03, 0.04, 0.0));
        let s = structure(&a).unwrap();
        let (mech, w, src, exact) = terms(&s, &a, None).unwrap();
        assert_eq!(mech, vec![0, 0, 0, 1]);
        assert!(close(&w, &[0.03, 0.25, 0.05, 0.03]));
        assert_eq!((src, exact), (vec![0, 1, 3, 2], true));
        let mut p = vec![0.0; s.dem.len()];
        for (&m, &q) in mech.iter().zip(&w) {
            p[m as usize] = p[m as usize] + q - 2.0 * p[m as usize] * q;
        }
        assert!(close(&p, &price(&s, &a).unwrap()));
        let (mech2, w2, _, _) = terms(&s, &b, None).unwrap();
        assert_eq!(mech2, mech);
        assert!(close(&w2, &[0.07, 0.25, 0.0, 0.07]));
        let mut c = at(0.01, 0.02, 0.05);
        c.readouts = vec![[0.05, 0.02]];
        assert!(!terms(&s, &c, None).unwrap().3);
    }

    #[test]
    fn terms_of_a_failing_reset_and_a_gate_that_fails() {
        let r = |c: u32, q: u32| op(K_MEAS, c, q, 0, 1);
        let ops = vec![g1(OP_X, 0), r(R, 0), site(0, 0), meas(M, 0, 1), r(R, 1), meas(M, 1, 1), g1(OP_H, 2), r(R, 2), meas(M, 2, 1)];
        let mut p = prog(3, ops, &[&[(0.04, X)]], &[&[0], &[1], &[2]], &[]);
        (p.resets, p.readouts) = (vec![[0.01, 0.2]], vec![[0.03, 0.03]]);
        p.check().unwrap();
        let s = structure(&p).unwrap();
        let (mech, w, src, exact) = terms(&s, &p, None).unwrap();
        assert_eq!(mech, vec![0, 0, 0, 1, 1, 2, 2]);
        assert_eq!(src, vec![4, 0, 1, 5, 2, 6, 3]);
        assert!(close(&w, &[0.2, 0.04, 0.03, 0.01, 0.03, 0.105, 0.03]));
        assert!(!exact, "a reset that fails by state");
        let mut q = vec![0.0; s.dem.len()];
        for (&m, &x) in mech.iter().zip(&w) {
            q[m as usize] = q[m as usize] + x - 2.0 * q[m as usize] * x;
        }
        assert!(close(&q, &price(&s, &p).unwrap()));
        p.resets = vec![[0.1, 0.1]];
        let (_, w, again, exact) = terms(&s, &p, None).unwrap();
        assert_eq!(again, src);
        assert!(close(&w, &[0.1, 0.04, 0.03, 0.1, 0.03, 0.1, 0.03]));
        assert!(exact);
        p.readouts = vec![[0.03, 0.05]];
        assert!(!terms(&s, &p, None).unwrap().3, "an uneven readout beside it");

        let h = prog(1, vec![site(0, 0), site(0, 1), meas(M, 0, 0)], &[&[(0.1, OP_H as u32)], &[(0.02, X)]], &[&[0]], &[]);
        h.check().unwrap();
        let s = structure(&h).unwrap();
        let (mech, w, src, exact) = terms(&s, &h, None).unwrap();
        assert_eq!((mech, src, exact), (vec![0, 0], vec![0, 1], false));
        assert!(close(&w, &[0.05, 0.02]));
    }

    #[test]
    fn pricing_adds_within_combines_across_and_takes_mean_multipliers() {
        let mut p = prog(
            1,
            vec![op(K_STEP, 0, 0, 1, 0), site(0, 0), site(0, 1), meas(M, 0, 0)],
            &[&[(0.1, X), (0.05, Y), (0.2, Z)], &[(0.3, X)]],
            &[&[0]],
            &[],
        );
        let s = structure(&p).unwrap();
        assert_eq!(s.branch_mech, vec![0, 0, -1, 0]);
        assert!(close(&price(&s, &p).unwrap(), &[0.15 + 0.3 - 2.0 * 0.15 * 0.3]));
        // the second site rides a chain at x1 or x3 with equal odds after one step: E[M] = 2
        p.chain_spec = vec![0];
        p.spec_ptr = vec![0, 2];
        p.spec_level = vec![1.0, 3.0];
        p.spec_init = vec![1.0, 0.0];
        p.mat_ptr = vec![0, 4];
        p.mats = vec![0.5, 0.5, 0.0, 1.0];
        p.site_mod = vec![0, 1];
        p.mod_ptr = vec![0, 1];
        p.mod_chain = vec![0];
        p.mod_gain = vec![1.0];
        p.check().unwrap();
        assert!(close(&price(&s, &p).unwrap(), &[0.15 + 0.6 - 2.0 * 0.15 * 0.6]));
    }

    #[test]
    fn an_asymmetric_readout_follows_the_noiseless_outcome() {
        let mut p = prog(2, vec![g1(OP_X, 0), meas(M, 0, 1), g1(OP_H, 1), meas(M, 1, 1), meas(M, 1, 1)], &[], &[&[0], &[1, 2]], &[]);
        p.readouts = vec![[0.01, 0.03]];
        p.check().unwrap();
        let s = structure(&p).unwrap();
        assert!(s.gauge.is_empty());
        assert!(close(&price(&s, &p).unwrap(), &[0.03, 0.02 + 0.02 - 2.0 * 0.02 * 0.02]));
    }

    #[test]
    fn crosstalk_follows_the_noiseless_outcome() {
        let mut p = prog(4, vec![g1(OP_X, 1), g1(OP_H, 3), meas(M, 0, 1), meas(M, 1, 0), meas(M, 2, 1), meas(M, 3, 0)], &[], &[&[0], &[2]], &[]);
        p.readouts = vec![[0.0, 0.0]];
        (p.xtalk, p.xtalk_p) = (vec![[0, 1], [2, 3]], vec![[0.1, 0.4]; 2]);
        p.check().unwrap();
        let s = structure(&p).unwrap();
        assert!(close(&price(&s, &p).unwrap(), &[0.4, 0.25]));
        let (_, _, src, exact) = terms(&s, &p, None).unwrap();
        assert_eq!((&src[2..], exact), (&[4, 5][..], false));
        p.xtalk_p = vec![[0.3, 0.3]; 2];
        assert!(terms(&s, &p, None).unwrap().3);
        p.xtalk[0] = [1, 0];
        assert!(price(&s, &p).is_err());
    }

    #[test]
    fn noiseless_runs_follow_feed_forward() {
        let p = prog(
            3,
            vec![
                g1(OP_X, 0),
                meas(M, 0, 0),
                g1(OP_H, 1),
                meas(M, 1, 0),
                g2(OP_CX, 1, 2),
                meas(M, 2, 0),
                op(K_GATE, X, 2, NONE, 3),
                meas(M, 2, 0),
            ],
            &[],
            &[],
            &[],
        );
        p.check().unwrap();
        assert_eq!(noiseless_facts(&p).unwrap().outcomes, vec![1, 2, 2, 0]);
        let a = noiseless(&p, 64, 7);
        assert!((0..64).all(|k| a.get(k, 1) == a.get(k, 2)));
        assert_eq!(a, noiseless(&p, 64, 7));
    }

    #[test]
    fn the_order_is_canonical() {
        // ([1], [0]) sorts before ([1, 2], []), though [1, nd] > [1, 2] as one list
        let p = prog(
            4,
            vec![
                site(1, 0),
                site(2, 0),
                g2(OP_CX, 1, 3),
                g2(OP_CX, 2, 1),
                meas(M, 0, 0),
                meas(M, 1, 0),
                meas(M, 2, 0),
                meas(M, 3, 0),
            ],
            &[&[(0.1, X)]],
            &[&[0], &[1], &[2]],
            &[&[3]],
        );
        p.check().unwrap();
        let s = structure(&p).unwrap();
        s.dem.check().unwrap();
        assert_eq!(mechs(&s.dem), vec![(vec![1], vec![0]), (vec![1, 2], vec![])]);
        assert_eq!(s.branch_mech, vec![0, 1]);
    }

    fn small_code() -> Program {
        let p = prog(
            6,
            vec![
                g1(OP_H, 0),
                g2(OP_CX, 0, 1),
                site(0, 0),
                g2(OP_CX, 0, 2),
                g2(OP_CX, 1, 2),
                g2(OP_CX, 0, 3),
                g2(OP_CX, 1, 3),
                g1(OP_H, 4),
                g2(OP_CX, 4, 0),
                g2(OP_CX, 4, 1),
                g1(OP_H, 4),
                g1(OP_H, 5),
                g2(OP_CX, 5, 0),
                g2(OP_CX, 5, 1),
                g1(OP_H, 5),
                meas(M, 2, 0),
                meas(M, 3, 0),
                meas(M, 4, 0),
                meas(M, 5, 0),
            ],
            &[&[(0.01, X), (0.02, Y), (0.03, Z)]],
            &[&[0], &[1], &[2], &[3]],
            &[],
        );
        p.check().unwrap();
        p
    }

    #[test]
    fn graphlike_splits_a_y_error() {
        let (p, dem) = (small_code(), build(&small_code()).unwrap());
        assert_eq!(mechs(&dem), vec![(vec![0, 1], vec![]), (vec![0, 1, 2, 3], vec![]), (vec![2, 3], vec![])]);
        let s = structure(&p).unwrap();
        for given in [Some(&s), None] {
            let g = graphlike(&dem, given).unwrap();
            g.check().unwrap();
            assert_eq!(g.origin, vec![0, 1, 1, 2]);
            assert_eq!(
                mechs(&g),
                vec![(vec![0, 1], vec![]), (vec![0, 1], vec![]), (vec![2, 3], vec![]), (vec![2, 3], vec![])]
            );
            assert!(close(&g.p, &[0.01, 0.02, 0.02, 0.03]));
            assert_eq!(graphlike(&g, None).unwrap(), g);
        }
        let alone = Dem::from_rows(4, 0, vec![(vec![0, 1, 2, 3], vec![], 0.1)]);
        assert!(graphlike(&alone, None).unwrap().is_empty());
        assert!(graphlike(&alone, Some(&s)).is_err());
    }

    #[test]
    fn graphlike_matches_observables() {
        let dem = Dem::from_rows(
            3,
            1,
            vec![
                (vec![0, 1, 2], vec![0], 0.1),
                (vec![0, 1], vec![], 0.2),
                (vec![2], vec![], 0.3),
                (vec![2], vec![0], 0.4),
            ],
        );
        let g = graphlike(&dem, None).unwrap();
        assert_eq!(g.origin, vec![0, 1, 1, 2, 3]);
        assert_eq!(mechs(&g)[1..3], [(vec![0, 1], vec![]), (vec![2], vec![0])]);
    }

    #[test]
    fn graphlike_takes_the_likeliest_cover() {
        let dem = Dem::from_rows(
            3,
            0,
            vec![
                (vec![0, 1, 2], vec![], 0.05),
                (vec![0, 1], vec![], 0.001),
                (vec![2], vec![], 0.001),
                (vec![0, 2], vec![], 0.1),
                (vec![1], vec![], 0.1),
            ],
        );
        let g = graphlike(&dem, None).unwrap();
        assert_eq!(g.origin, vec![0, 1, 1, 2, 3, 4]);
        assert_eq!(mechs(&g)[1..3], [(vec![0, 2], vec![]), (vec![1], vec![])]);
        assert!(close(&g.p[1..3], &[0.05, 0.05]));
    }

    #[test]
    fn graphlike_splits_where_the_site_splits() {
        let p = prog(
            6,
            vec![
                g1(OP_H, 0),
                g2(OP_CX, 0, 4),
                g2(OP_CX, 0, 5),
                site(0, 0),
                site(4, 1),
                g2(OP_CX, 0, 1),
                g2(OP_CX, 4, 1),
                g2(OP_CX, 0, 3),
                g2(OP_CX, 5, 3),
                g1(OP_H, 2),
                g2(OP_CX, 2, 0),
                g2(OP_CX, 2, 4),
                g2(OP_CX, 2, 5),
                g1(OP_H, 2),
                site(3, 2),
                meas(M, 1, 0),
                meas(M, 2, 0),
                meas(M, 3, 0),
            ],
            &[&[(0.01, X), (0.01, Y), (0.01, Z)], &[(0.2, Y)], &[(0.3, X)]],
            &[&[0], &[1], &[2]],
            &[],
        );
        p.check().unwrap();
        let (s, dem) = (structure(&p).unwrap(), build(&p).unwrap());
        let one = |d: &[u32]| -> (Vec<u32>, Vec<u32>) { (d.to_vec(), vec![]) };
        assert_eq!(mechs(&dem), [one(&[0, 1]), one(&[0, 1, 2]), one(&[0, 2]), one(&[1]), one(&[2])]);
        let g = graphlike(&dem, Some(&s)).unwrap();
        g.check().unwrap();
        assert_eq!(g.origin, vec![0, 0, 1, 1, 2, 3, 4]);
        assert_eq!(mechs(&g), [one(&[0]), one(&[1]), one(&[0, 2]), one(&[1]), one(&[0, 2]), one(&[1]), one(&[2])]);
        assert!(close(&g.p, &[0.2, 0.2, 0.01, 0.01, 0.01, 0.01, 0.3]));
        let g = graphlike(&dem, None).unwrap();
        assert_eq!(g.origin, vec![0, 1, 1, 2, 3, 4]);
        assert_eq!(mechs(&g)[1..3], [one(&[0, 1]), one(&[2])]);
    }

    fn table2(p: &mut Program, branches: &[(f64, Vec<[u32; 2]>)]) {
        for (w, ops) in branches {
            p.branch_w.push(*w);
            p.branch_ops.extend_from_slice(ops);
            p.branch_ptr.push(p.branch_ops.len() as u32);
        }
        p.table_ptr.push(p.branch_w.len() as u32);
    }

    #[test]
    fn a_pauli_table_with_a_twirl_beside_it_is_its_own() {
        let base = || {
            let mut p = prog(2, vec![op(K_NOISE, 0, 0, 1, 0), meas(M, 0, 0), meas(M, 1, 0)], &[], &[&[0], &[1]], &[]);
            table2(&mut p, &[(0.1, vec![[X, 0], [X, 1]])]);
            p
        };
        let mut p = base();
        let paulis: Vec<(f64, Vec<[u32; 2]>)> = (1..16)
            .map(|k| {
                let (i, j) = (k / 4, k % 4);
                let ops: Vec<[u32; 2]> = [(i, 0), (j, 1)].iter().filter(|o| o.0 > 0).map(|&(c, s)| [X + c - 1, s]).collect();
                (if k == 5 { 0.1 } else { 0.0 }, ops)
            })
            .collect();
        table2(&mut p, &paulis);
        p.twirl = vec![1, 1];
        p.check().unwrap();
        let plain = base();
        plain.check().unwrap();
        assert_eq!(build(&p).unwrap(), build(&plain).unwrap());
        assert_eq!(mechs(&build(&p).unwrap()), vec![(vec![0, 1], vec![])]);
        assert_eq!(structure(&p).unwrap().branch_mech, vec![0], "read through its own table");
        assert_eq!(key(&p), key(&plain));
    }

    #[test]
    fn the_key_ignores_rates_and_sees_structure() {
        let p = small_code();
        let mut q = p.clone();
        q.branch_w = vec![0.2, 0.1, 0.05];
        assert_eq!(key(&p), key(&q));
        q.ops.swap(1, 2);
        assert_ne!(key(&p), key(&q));
        let mut q = p.clone();
        q.det_rec = vec![0, 1, 3, 2];
        assert_ne!(key(&p), key(&q));
    }

    #[test]
    fn a_reset_that_fails_by_state_is_an_x_after_it() {
        let r = |c: u32, q: u32| op(K_MEAS, c, q, 0, 1);
        let ops = vec![g1(OP_X, 0), r(R, 0), meas(M, 0, 0), r(R, 1), meas(M, 1, 0), g1(OP_H, 2), r(R, 2), meas(M, 2, 0)];
        let mut p = prog(3, ops, &[], &[&[0], &[1], &[2]], &[]);
        p.resets = vec![[0.01, 0.2]];
        p.check().unwrap();
        let s = structure(&p).unwrap();
        assert_eq!(s.reset_mech, vec![0, 1, 2]);
        assert_eq!(noiseless_facts(&p).unwrap().met, vec![1, 0, 2]);
        assert!(close(&price(&s, &p).unwrap(), &[0.2, 0.01, 0.105]));
        let mut q = prog(2, vec![g1(OP_X, 0), r(MR, 0), meas(M, 0, 0), r(R, 1)], &[], &[&[1]], &[]);
        q.resets = vec![[0.01, 0.2]];
        q.check().unwrap();
        let s = structure(&q).unwrap();
        assert_eq!((s.reset_mech.clone(), noiseless_facts(&q).unwrap().met), (vec![0, -1], vec![1, 0]));
        assert!(close(&price(&s, &q).unwrap(), &[0.2]));
        let mut bare = q.clone();
        bare.ops[3][3] = 0;
        assert_ne!(key(&q), key(&bare));
        assert!(price(&s, &bare).is_err(), "another structure");
    }

    #[test]
    fn a_reset_is_priced_by_the_state_it_meets() {
        let reset = |ops: Vec<[u32; 4]>| {
            let mut p = prog(1, ops, &[&[(0.2, OP_RESET as u32)], &[(0.05, X), (0.05, Y), (0.05, Z)]], &[&[0]], &[]);
            p.twirl = vec![1, 1];
            p.check().unwrap();
            p
        };
        let one = reset(vec![g1(OP_X, 0), site(0, 0), meas(M, 0, 0)]);
        assert_eq!(noiseless_facts(&one).unwrap().pins, vec![1]);
        assert!(close(&build(&one).unwrap().p, &[0.2]));
        let zero = reset(vec![site(0, 0), meas(M, 0, 0)]);
        assert_eq!(noiseless_facts(&zero).unwrap().pins, vec![0]);
        assert!(close(&build(&zero).unwrap().p, &[0.0]));
        let plus = reset(vec![g1(OP_H, 0), site(0, 0), g1(OP_H, 0), meas(M, 0, 0)]);
        assert_eq!(noiseless_facts(&plus).unwrap().pins, vec![2]);
        assert!(close(&build(&plus).unwrap().p, &[0.1]));
        let coin = reset(vec![g1(OP_H, 0), meas(M, 0, 0), site(0, 0), meas(M, 0, 0)]);
        assert_eq!(noiseless_facts(&coin).unwrap().pins, vec![2]);
        let mut own = one.clone();
        own.ops[1] = site(0, 1);
        assert_ne!(key(&one), key(&own));
        let mut up = zero.clone();
        up.branch_ops = vec![[OP_RESET as u32, 0], [X, 0], [X, 0], [Y, 0], [Z, 0]];
        up.branch_ptr = vec![0, 2, 3, 4, 5];
        up.check().unwrap();
        assert!(close(&build(&up).unwrap().p, &[0.2]));
    }

    #[test]
    fn a_dead_qubit_prices_no_mechanism_past_one() {
        let mut p = prog(
            2,
            vec![g1(OP_X, 0), site(0, 1), g2(OP_CX, 0, 1), site(0, 0), site(1, 3), meas(M, 0, 0), meas(M, 1, 0)],
            &[&[(0.98, OP_RESET as u32)], &[(0.6, X)], &[(0.245, X), (0.245, Y), (0.245, Z)], &[(0.01, X)]],
            &[&[0], &[1]],
            &[],
        );
        p.twirl = vec![2, 1, 2, 3];
        p.check().unwrap();
        let d = build(&p).unwrap();
        assert!(d.p.iter().all(|q| (0.0..=1.0).contains(q)), "{:?}", d.p);
    }

    #[derive(Clone, Copy)]
    enum Step {
        X(u32),
        Cx(u32, u32),
        Flip(u32, f64),
        Decay(u32, f64),
        M(u32, f64, f64),
    }

    fn classical(n: u32, steps: &[Step], dets: &[&[u32]]) -> (Program, Vec<f64>) {
        let (mut ops, mut tables, mut twirl, mut rows) = (Vec::new(), Vec::<Vec<(f64, u32)>>::new(), Vec::new(), Vec::new());
        let mut law: Vec<(u32, u32, f64)> = vec![(0, 0, 1.0)];
        let (mut calm, mut calm_rec) = (0u32, 0u32);
        let mut n_rec = 0;
        let fork = |law: &mut Vec<(u32, u32, f64)>, f: &dyn Fn(u32, u32) -> (f64, u32, u32)| {
            let mut next = Vec::new();
            for &(q, r, p) in law.iter() {
                let (w, q2, r2) = f(q, r);
                next.push((q, r, p * (1.0 - w)));
                next.push((q2, r2, p * w));
            }
            *law = next;
        };
        for &step in steps {
            match step {
                Step::X(a) => {
                    ops.push(g1(OP_X, a));
                    law.iter_mut().for_each(|c| c.0 ^= 1 << a);
                    calm ^= 1 << a;
                }
                Step::Cx(a, b) => {
                    ops.push(g2(OP_CX, a, b));
                    law.iter_mut().for_each(|c| c.0 ^= (c.0 >> a & 1) << b);
                    calm ^= (calm >> a & 1) << b;
                }
                Step::Flip(a, w) => {
                    ops.push(site(a, tables.len() as u32));
                    twirl.push(tables.len() as u32);
                    tables.push(vec![(w, X)]);
                    fork(&mut law, &|q, r| (w, q ^ 1 << a, r));
                }
                Step::Decay(a, w) => {
                    ops.push(site(a, tables.len() as u32));
                    twirl.extend([tables.len() as u32 + 1; 2]);
                    tables.push(vec![(w, OP_RESET as u32)]);
                    tables.push(vec![(w / 4.0, X), (w / 4.0, Y), (w / 4.0, Z)]);
                    fork(&mut law, &|q, r| (if q >> a & 1 == 1 { w } else { 0.0 }, q & !(1 << a), r));
                }
                Step::M(a, p01, p10) => {
                    rows.push([p01, p10]);
                    ops.push(meas(M, a, rows.len() as u32));
                    law.iter_mut().for_each(|c| c.1 |= (c.0 >> a & 1) << n_rec);
                    calm_rec |= (calm >> a & 1) << n_rec;
                    fork(&mut law, &|q, r| (if q >> a & 1 == 1 { p10 } else { p01 }, q, r ^ 1 << n_rec));
                    n_rec += 1;
                }
            }
        }
        let refs: Vec<&[(f64, u32)]> = tables.iter().map(|t| &t[..]).collect();
        let mut p = prog(n, ops, &refs, dets, &[]);
        (p.twirl, p.readouts) = (twirl, rows);
        p.check().unwrap();
        let mut out = vec![0.0; 1 << n_rec];
        law.iter().for_each(|c| out[(c.1 ^ calm_rec) as usize] += c.2);
        (p, out)
    }

    fn worst(p: &Program, exact: &[f64], dets: &[&[u32]]) -> [f64; 4] {
        let s = structure(p).unwrap();
        let (dem, (mech, w, src, _)) = (Dem { p: price(&s, p).unwrap(), ..s.dem.clone() }, terms(&s, p, None).unwrap());
        let mut out = [0.0f64; 4];
        for set in 1u32..1 << dets.len() {
            let odd = |m: usize| dem.dets(m).iter().filter(|&&d| set >> d & 1 == 1).count() % 2 == 1;
            let recs = (0..dets.len()).filter(|d| set >> d & 1 == 1).flat_map(|d| dets[d]).fold(0u32, |a, &r| a ^ 1 << r);
            let truth: f64 = exact.iter().enumerate().map(|(r, q)| if (r as u32 & recs).count_ones() % 2 == 1 { -q } else { *q }).sum();
            let map: f64 = (0..dem.len()).filter(|&m| odd(m)).map(|m| 1.0 - 2.0 * dem.p[m]).product();
            let mut by: HashMap<i32, f64> = HashMap::new();
            for k in (0..mech.len()).filter(|&k| odd(mech[k] as usize)) {
                *by.entry(src[k]).or_default() += w[k];
            }
            let law: f64 = by.values().map(|x| 1.0 - 2.0 * x).product();
            for (k, off) in [(map - truth).abs(), (law - truth).abs()].into_iter().enumerate() {
                out[k] = out[k].max(off);
                if set.count_ones() == 1 {
                    out[2 + k] = out[2 + k].max(off);
                }
            }
        }
        out
    }

    #[test]
    fn a_price_at_the_other_state_is_right_to_second_order() {
        use Step::*;
        // a flip, then a decay that undoes it: 0.05 (1 - 0.2) exactly, where the noiseless state
        // alone says 0.05 and the decay priced apart says 0.05 + 0.01
        let (p, exact) = classical(1, &[Flip(0, 0.05), Decay(0, 0.2), M(0, 0.0, 0.0)], &[&[0]]);
        assert!(close(&build(&p).unwrap().p, &[0.04]));
        assert!((exact[1] - 0.04).abs() < 1e-12);
        let (p, exact) = classical(1, &[X(0), Decay(0, 0.03), Decay(0, 0.05), M(0, 0.0, 0.0)], &[&[0]]);
        assert!((exact[1] - (1.0 - 0.97 * 0.95)).abs() < 1e-12);
        let got = build(&p).unwrap().p[0];
        assert!((got - exact[1]).abs() < 2e-4 && (0.03 + 0.05 - 2.0 * 0.03 * 0.05 - exact[1]).abs() > 1e-3, "{got} against {}", exact[1]);

        // at half the rates what is left is third order (8 times smaller), where the noiseless state alone is second order (4 times)
        let cases = |x: f64| -> Vec<(u32, Vec<Step>, Vec<&'static [u32]>)> {
            let (f, e, g, r) = (0.04 * x, 0.02 * x, 0.06 * x, (0.01 * x, 0.03 * x));
            vec![
                (1, vec![Flip(0, f), M(0, r.0, r.1), Decay(0, g), M(0, r.0, r.1)], vec![&[0], &[0, 1]]),
                (2, vec![Flip(0, f), Cx(0, 1), Decay(1, g), Flip(1, e), M(1, 0.0, 0.0), M(0, 0.0, 0.0)], vec![&[0], &[1]]),
                (1, vec![X(0), Flip(0, f), M(0, r.0, r.1), Decay(0, g), Flip(0, e), M(0, r.0, r.1)], vec![&[0], &[1]]),
                (1, vec![Flip(0, f), M(0, 0.01 * x, 0.2 * x)], vec![&[0]]),
                (
                    2,
                    vec![Flip(0, f), Cx(0, 1), Flip(1, e), M(1, r.0, r.1), Decay(1, g), Cx(0, 1), Flip(1, e), M(1, r.0, r.1), Decay(1, g), Flip(0, f), Cx(0, 1), M(1, r.0, r.1), M(0, 0.0, 0.0)],
                    vec![&[0], &[1], &[0, 2], &[3]],
                ),
            ]
        };
        let off = |(n, steps, dets): &(u32, Vec<Step>, Vec<&'static [u32]>)| -> ([f64; 4], f64) {
            let (p, exact) = classical(*n, steps, dets);
            let s = structure(&p).unwrap();
            let first = terms(&s, &p, Some(&[0.0])).unwrap();
            let mut old = Dem { p: vec![0.0; s.dem.len()], ..s.dem.clone() };
            for (m, w) in first.0.iter().zip(&first.1) {
                let q = &mut old.p[*m as usize];
                *q = *q + w - 2.0 * *q * w;
            }
            let sign = |d: &Dem, det: u32| (0..d.len()).filter(|&m| d.dets(m).contains(&det)).map(|m| 1.0 - 2.0 * d.p[m]).product::<f64>();
            let truth = |det: usize| exact.iter().enumerate().map(|(r, q)| if dets[det].iter().fold(0, |a, &x| a ^ (r as u32 >> x & 1)) == 1 { -q } else { *q }).sum::<f64>();
            (worst(&p, &exact, dets), (0..dets.len()).map(|d| (sign(&old, d as u32) - truth(d)).abs()).fold(0.0, f64::max))
        };
        for (k, (full, half)) in cases(1.0).iter().zip(&cases(0.5)).enumerate() {
            let ((new, old), (new_half, old_half)) = (off(full), off(half));
            assert!(old > 2e-3 && old < 5.0 * old_half, "case {k}: the noiseless state alone is {old} off, {old_half} at half the rates");
            if k < 4 {
                let (now, at_half) = (new[0].max(new[1]), new_half[0].max(new_half[1]));
                assert!(now < 1.5e-3 && now > 6.0 * at_half, "case {k}: {new:?}, {new_half:?} at half the rates");
            } else {
                assert!(new[2].max(new[3]) < 0.35 * old, "case {k}: {new:?} against {old}");
                assert!(new[0] > 3.0 * new[2] && new[2] < 5.0 * new_half[2], "case {k}: {new:?}, {new_half:?} at half the rates");
            }
        }
    }

    fn count_plain(s: &Structure, p: &Program) -> usize {
        let all = terms(s, p, None).unwrap().0.len();
        all - s.taps.get().map_or(0, |t| t.joint.len())
    }

    #[test]
    fn held_shares_keep_the_slope_of_a_priced_cause() {
        use Step::*;
        let map = |s: &Structure, p: &Program, held: Option<&[f64]>| {
            let (mech, w, _, _) = terms(s, p, held).unwrap();
            let mut q = vec![0.0; s.dem.len()];
            for (&m, &x) in mech.iter().zip(&w) {
                q[m as usize] = q[m as usize] + x - 2.0 * q[m as usize] * x;
            }
            q
        };
        let cases: [(fn(f64) -> Vec<Step>, Vec<&[u32]>); 2] = [
            (|g| vec![Flip(0, 0.04), M(0, 0.01, g)], vec![&[0]]),
            (|g| vec![Flip(0, 0.04), M(0, 0.01, 0.03), Decay(0, g), M(0, 0.01, 0.03)], vec![&[0], &[0, 1]]),
        ];
        for (k, (steps, dets)) in cases.iter().enumerate() {
            let (p, _) = classical(1, &steps(0.2), dets);
            let s = structure(&p).unwrap();
            let held = shares(&s, &p).unwrap();
            let (q, _) = classical(1, &steps(0.2 * 1.01), dets);
            let (at, own, kept) = (map(&s, &p, None), map(&s, &q, None), map(&s, &q, Some(&held)));
            let moved: f64 = own.iter().zip(&at).map(|(a, b)| (a - b).abs()).sum();
            let off: f64 = own.iter().zip(&kept).map(|(a, b)| (a - b).abs()).sum();
            assert!(moved > 1e-5 && off < 0.1 * moved, "case {k}: the map moved {moved}, held it is {off} off");
        }
    }

    #[test]
    fn held_shares_keep_the_causes_and_make_them_linear() {
        use Step::*;
        let steps = |f: f64, g: f64| vec![Flip(0, f), Cx(0, 1), Flip(1, 0.02), M(1, 0.01, 0.03), Decay(1, g), Cx(0, 1), M(1, 0.01, 0.03), M(0, 0.0, 0.0)];
        let dets: Vec<&[u32]> = vec![&[0], &[1], &[2]];
        let (p, _) = classical(2, &steps(0.03, 0.06), &dets);
        let s = structure(&p).unwrap();
        let held = shares(&s, &p).unwrap();
        let (own, back) = (terms(&s, &p, None).unwrap(), terms(&s, &p, Some(&held)).unwrap());
        assert_eq!((&own.0, &own.2), (&back.0, &back.2));
        assert!(close(&own.1, &back.1));
        assert!(held[0] > 0.0 && held[1..].iter().any(|&x| x > 0.0), "a pair and a share");
        let (q, _) = classical(2, &steps(0.03, 0.12), &dets);
        assert_eq!(key(&p), key(&q));
        let (free, kept) = (terms(&s, &q, None).unwrap(), terms(&s, &q, Some(&held)).unwrap());
        assert_eq!((&own.0, &own.2), (&free.0, &free.2));
        assert_eq!((&own.0, &own.2), (&kept.0, &kept.2));
        let plain = count_plain(&s, &p);
        for k in 0..plain {
            let times = if own.2[k] == 2 { 2.0 } else { 1.0 };
            assert!((kept.1[k] - times * own.1[k]).abs() < 1e-15, "cause {k} of source {}", own.2[k]);
        }
        assert!((0..plain).any(|k| own.2[k] == 2 && own.1[k] > 0.0) && (plain..own.1.len()).any(|k| kept.1[k] != own.1[k]));
        assert!((0..own.1.len()).any(|k| (free.1[k] - kept.1[k]).abs() > 1e-6), "the shares these rates make differ");
        assert!(terms(&s, &q, Some(&held[..held.len() - 1])).is_err());
        assert!(terms(&s, &q, Some(&[])).is_err());
        assert_eq!(terms(&s, &q, Some(&[0.0])).unwrap().0.len(), plain);
    }

    #[test]
    fn the_sweep_finds_the_gauges() {
        let z = prog(2, vec![meas(M, 0, 0), g1(OP_H, 1), meas(M, 1, 0)], &[], &[&[0], &[1]], &[]);
        let x = prog(
            2,
            vec![g1(OP_H, 0), g1(OP_H, 0), meas(M, 0, 0), g1(OP_H, 1), meas(M, 1, 0)],
            &[],
            &[&[0], &[1]],
            &[],
        );
        for p in [z, x] {
            p.check().unwrap();
            assert_eq!(structure(&p).unwrap().gauge, vec![1]);
        }
        let mut p = prog(
            3,
            vec![
                g1(OP_X, 0),
                meas(M, 0, 0),
                g1(OP_H, 1),
                meas(M, 1, 0),
                g2(OP_CX, 1, 2),
                meas(M, 2, 0),
                op(K_GATE, X, 2, NONE, 3),
                meas(MR, 2, 0),
                meas(M, 2, 0),
            ],
            &[],
            &[&[0], &[1], &[1, 2], &[2], &[3], &[4]],
            &[],
        );
        p.check().unwrap();
        assert_eq!(structure(&p).unwrap().gauge, vec![1, 3]);
        p.ops.retain(|o| kind(o) != K_GATE || o[3] == 0);
        assert_eq!(structure(&p).unwrap().gauge, vec![1, 3, 4], "uncorrected, r3 is the coin");
    }

    #[test]
    fn a_gate_that_fails_is_priced_by_what_it_does() {
        let s1 = prog(1, vec![site(0, 0), meas(M, 0, 0)], &[&[(0.1, OP_S as u32)]], &[&[0]], &[]);
        let mut cz = prog(2, vec![op(K_NOISE, 0, 0, 1, 0), meas(M, 0, 0), meas(M, 1, 0)], &[], &[&[0], &[1]], &[]);
        table2(&mut cz, &[(0.1, vec![[OP_CZ as u32, 0]])]);
        for p in [s1, cz] {
            p.check().unwrap();
            assert!(build(&p).unwrap().p.iter().all(|&x| x == 0.0), "nothing to see");
        }
        let h = prog(1, vec![site(0, 0), meas(M, 0, 0)], &[&[(0.1, OP_H as u32)]], &[&[0]], &[]);
        let s = structure(&h).unwrap();
        assert_eq!(s.fan[&0], vec![1]);
        let d = build(&h).unwrap();
        assert_eq!(mechs(&d), vec![(vec![0], vec![])]);
        assert!(close(&d.p, &[0.05]));
        for x in [false, true] {
            let mut ops = vec![g1(OP_H, 0), g2(OP_CX, 0, 1), op(K_NOISE, 0, 0, 1, 0)];
            if x {
                ops.extend([g1(OP_H, 0), g1(OP_H, 1)]);
            }
            ops.extend([meas(M, 0, 0), meas(M, 1, 0)]);
            let mut p = prog(2, ops, &[], &[&[0, 1]], &[&[1]]);
            table2(&mut p, &[(0.3, vec![[OP_CX as u32, 0]])]);
            p.check().unwrap();
            let d = build(&p).unwrap();
            assert_eq!(mechs(&d), vec![(vec![0], vec![])], "X basis: {x}");
            assert!(close(&d.p, &[0.15]));
        }
        let p = prog(2, vec![g1(OP_H, 0), site(1, 0), meas(M, 0, 0), meas(M, 1, 0)], &[&[(0.1, X)]], &[&[0], &[1]], &[]);
        p.check().unwrap();
        let s = structure(&p).unwrap();
        assert_eq!(s.gauge, vec![0]);
        assert_eq!(mechs(&s.dem), vec![(vec![1], vec![])]);
    }

    fn random_program(seed: u64) -> Program {
        let mut rng = qliff_core::rng::Rng::new(seed);
        let mut below = |k: u32| (rng.next_u64() % k as u64) as u32;
        let n = 2 + below(3);
        let (mut ops, mut recs) = (Vec::new(), 0u32);
        for _ in 0..12 + below(20) {
            let (a, b) = (below(n), below(n));
            let b = if a == b { (b + 1) % n } else { b };
            ops.push(match below(11) {
                0 => g1(OP_H, a),
                1 => g1(OP_S, a),
                2 => g2(OP_CX, a, b),
                3 => g2(OP_CZ, a, b),
                4 => g1(OP_X, a),
                5 | 6 => site(a, 0),
                7 if recs > 0 => op(K_GATE, [X, Z][below(2) as usize], a, NONE, 1 + below(recs)),
                c => {
                    let m = [M, MR, R, M][(c - 7) as usize];
                    recs += (m != R) as u32;
                    meas(m, a, 0)
                }
            });
        }
        let mut p = prog(n, ops, &[&[(0.2, OP_RESET as u32)], &[(0.05, X), (0.05, Y), (0.05, Z)]], &[], &[]);
        p.twirl = vec![1, 1];
        p.check().unwrap();
        p
    }

    #[test]
    fn the_facts_match_64_noiseless_shots() {
        let sampled = |p: &Program, j: usize| {
            let runs = noiseless(p, 64, 3);
            match (0..64).filter(|&k| runs.get(k, j)).count() {
                0 => 0,
                64 => 1,
                _ => 2,
            }
        };
        let (mut fixed, mut pinned, mut total) = (0, 0, 0);
        for seed in 0..100 {
            let p = random_program(seed);
            let f = noiseless_facts(&p).unwrap();
            for j in 0..p.n_records() {
                assert_eq!(f.outcomes[j], sampled(&p, j), "seed {seed} record {j}");
                fixed += (f.outcomes[j] < 2) as usize;
                total += 1;
            }
            let at: Vec<usize> = (0..p.ops.len()).filter(|&i| kind(&p.ops[i]) == K_NOISE).collect();
            for (s, &i) in at.iter().enumerate() {
                let mut q = p.clone();
                q.ops.truncate(i);
                q.ops.push(meas(M, p.ops[i][1], 0));
                assert_eq!(f.pins[s], sampled(&q, q.n_records() - 1), "seed {seed} site {s}");
                pinned += (f.pins[s] < 2) as usize;
            }
        }
        assert!(fixed > 100 && pinned > 100 && fixed < total, "{fixed} of {total} records fixed, {pinned} pinned sites");
    }

    #[test]
    fn refuses_what_it_cannot_model() {
        let mut turn = prog(1, vec![site(0, 0), meas(M, 0, 0)], &[&[(0.1, OP_S as u32)], &[(0.1, Z)]], &[&[0]], &[]);
        turn.twirl = vec![1, 1];
        assert!(matches!(structure(&turn), Err(Error::Unsupported(_))), "a coherent table");
        let p = prog(1, vec![site(0, 0), meas(M, 0, 0)], &[&[(0.1, X)]], &[&[0]], &[]);
        let mut reset = p.clone();
        reset.branch_ops[0] = [OP_RESET as u32, 0];
        assert!(matches!(structure(&reset), Err(Error::Invalid(_))), "a reset branch with no twirl");
        let mut alone = turn.clone();
        alone.twirl.clear();
        alone.branch_w[0] = -0.1;
        let s = structure(&alone).unwrap();
        assert!(matches!(price(&s, &alone), Err(Error::Unsupported(_))), "a signed Clifford table");
        let mut cz = prog(2, vec![op(K_NOISE, 0, 0, 1, 0), meas(M, 0, 0), meas(M, 1, 0)], &[], &[&[0], &[1]], &[]);
        table2(&mut cz, &[(0.1, vec![[OP_CZ as u32, 0]])]);
        cz.check().unwrap();
        let mut both = cz.clone();
        both.branch_ops.push([OP_RESET as u32, 0]);
        both.branch_ptr[1] += 1;
        assert!(matches!(structure(&both), Err(Error::Unsupported(_))), "a Clifford beside a reset");
        let cond = prog(2, vec![meas(M, 0, 0), op(K_GATE, OP_H as u32, 1, NONE, 1), meas(M, 1, 0)], &[], &[&[1]], &[]);
        assert!(matches!(structure(&cond), Err(Error::Unsupported(_))), "a conditioned H");
        let s = structure(&p).unwrap();
        assert!(price(&s, &small_code()).is_err(), "another program's rates");
        let mut signed = p.clone();
        signed.branch_w[0] = -0.1;
        assert!(price(&s, &signed).is_err(), "a negative weight in a DEM table");
    }
}
