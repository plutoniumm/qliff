//! qliff-frame: the Pauli-frame sampler, 64 shots a word, two frame planes per qubit and a parity plane per detector and observable.
use qliff_core::bits::{ones, width, BitMat};
use qliff_core::error::{invalid, Error};
use qliff_core::program::{code, kind, leak_class, Path, K_GATE, K_LEAK, K_MARK, K_MEAS, K_NOISE, K_PEEK, K_STEP, LEAK_FLAG, LEAK_LOSS, LEAK_LOSS_ONE, LEAK_LOSS_ONE_EXACT, LEAK_MISS, LEAK_ON_ONE, LEAK_PAIR_A, M, NONE, R};
use qliff_core::rng::{unit_seeds, Rng, UNIT};
use qliff_core::sample::{Raw, Truth, Want};
use qliff_core::tableau::{transpose64, OP_CX, OP_CZ, OP_H, OP_RESET, OP_S, OP_S_DAG, OP_X, OP_Y, OP_Z};
use qliff_core::{Program, Result};

mod cons;
pub mod count;
mod crn;
#[cfg(feature = "gpu")]
mod gpu;
pub(crate) mod leak;
pub mod legacy;
#[cfg(feature = "py")]
pub mod py;
mod reference;

use cons::{Cons, Verdict};
use qliff_shot::Given;
use rayon::prelude::*;
use reference::{reference, Reference, Rows};
use std::collections::HashMap;
use std::sync::{Arc, LazyLock};

/// `shots` shots of `program` on the frame path; `Err(Unsupported)` unless `program.path() == Path::Frame`.
/// The same arguments give the same bytes on any number of threads, and across machines whose libm agrees on `exp` and `ln`.
pub fn sample(program: &Program, shots: usize, seed: u64, want: Want) -> Result<Raw> {
    let size = |on: bool, bits: usize| if on { shots * width(bits) } else { 0 };
    let mut det = vec![0u8; size(want.detectors, program.n_detectors())];
    let mut obs = vec![0u8; size(want.observables, program.n_observables())];
    let mut rec = vec![0u8; size(want.records, program.n_records())];
    let mut raw = sample_into(program, shots, seed, want, [&mut det, &mut obs, &mut rec])?;
    (raw.detectors.data, raw.observables.data, raw.records.data) = (det, obs, rec);
    Ok(raw)
}

/// `sample` with the bit tables written into `out` (detectors, observables, records), each `shots`
/// packed rows when asked for and empty when not; the returned `Raw`'s tables have their shape and no data.
pub fn sample_into(program: &Program, shots: usize, seed: u64, want: Want, out: [&mut [u8]; 3]) -> Result<Raw> {
    // A plan owns its program, so this entry copies it; the Python binding shares it and keeps the plan.
    run_into(&Plan::new(&Arc::new(program.clone()), want, None)?, shots, seed, out)
}

/// `sample` with some chains' state given per shot (`qliff_shot::Given`).
pub fn sample_given(program: &Program, shots: usize, seed: u64, want: Want, given: Given) -> Result<Raw> {
    let size = |on: bool, bits: usize| if on { shots * width(bits) } else { 0 };
    let (mut det, mut obs) = (vec![0u8; size(want.detectors, program.n_detectors())], vec![0u8; size(want.observables, program.n_observables())]);
    let mut rec = vec![0u8; size(want.records, program.n_records())];
    let plan = Plan::new(&Arc::new(program.clone()), want, None)?;
    let mut raw = run_given(&plan, shots, seed, [&mut det, &mut obs, &mut rec], given)?;
    (raw.detectors.data, raw.observables.data, raw.records.data) = (det, obs, rec);
    Ok(raw)
}

/// Shots from which `auto` samples a run that keeps records on the GPU (`gpu::walk`), when there is one.
pub const RECORDS_FROM: usize = 1_000_000;

/// A `Vec` or a GPU's read-back, handed to Python as it is.
pub(crate) type Owned = Box<dyn AsRef<[u8]> + Send + Sync>;

pub(crate) fn run_owned(plan: &Plan, shots: usize, seed: u64, given: Given) -> Result<(Raw, [Owned; 3])> {
    #[cfg(feature = "gpu")]
    if given.chains.is_empty() && plan.want.records && gpu::walk::takes(shots) {
        if let Some(t) = gpu::walk::sample_owned(plan, shots, seed) {
            return Ok((plan.join(&[], shots), t));
        }
    }
    #[cfg(feature = "gpu")]
    if given.chains.is_empty() && gpu::worth(plan, shots) {
        if let Some(t) = gpu::sample_owned(plan, shots, seed) {
            return Ok((plan.join(&[], shots), t));
        }
    }
    let (p, want) = (&*plan.p, plan.want);
    let size = |on: bool, bits: usize| if on { shots * width(bits) } else { 0 };
    // vec![0; n] takes the allocator's zeroed pages, faster than pyo3's zeroed bytes.
    let mut t = [size(want.detectors, p.n_detectors()), size(want.observables, p.n_observables()), size(want.records, plan.bits.len())].map(|n| vec![0u8; n]);
    let [d, o, r] = &mut t;
    let raw = run_given(plan, shots, seed, [d, o, r], given)?;
    Ok((raw, t.map(|v| Box::new(v) as Owned)))
}

pub(crate) fn run_into(plan: &Plan, shots: usize, seed: u64, out: [&mut [u8]; 3]) -> Result<Raw> {
    run_given(plan, shots, seed, out, Given::default())
}

pub(crate) fn run_given(plan: &Plan, shots: usize, seed: u64, out: [&mut [u8]; 3], given: Given) -> Result<Raw> {
    Ok(plan.join(&chunks(plan, shots, seed, out, given, None)?, shots))
}

/// `run_given` with each base coin's odds of a fault times `tilt`; also returns per shot its base strikes k and excess faults.
/// Given k a shot's base faults follow the untilted law, so the shot weighs P(k) / Q(k) (untilted over tilted).
pub(crate) fn run_tilted(plan: &Plan, shots: usize, seed: u64, out: [&mut [u8]; 3], given: Given, tilt: f64) -> Result<(Raw, Vec<u32>, Vec<u32>)> {
    let parts = chunks(plan, shots, seed, out, given, Some(tilt))?;
    let cat = |get: fn(&Part) -> &Vec<u32>| parts.iter().flat_map(|x| get(x).iter().copied()).collect();
    Ok((plan.join(&parts, shots), cat(|x| &x.count), cat(|x| &x.extra)))
}

fn tilted(rate: f64, tilt: f64) -> [f64; 2] {
    coin(if rate > 0.0 && rate < 1.0 && tilt != 1.0 { tilt * rate / (1.0 - rate + tilt * rate) } else { rate })
}

/// Per rate row, its base coin's rate (0 where it never strikes) and how many sites draw it; a signed table's is |weight| / gamma.
pub(crate) fn base_rates(plan: &Plan) -> (Vec<f64>, Vec<u32>) {
    let mut sites = vec![0u32; plan.rates.len()];
    for o in plan.batch.iter().chain(plan.ops.iter().filter_map(|op| if let Op::Noise(o) = op { Some(o) } else { None })) {
        sites[o.rate as usize] += 1;
    }
    (plan.rates.iter().map(|r| r.base[0].max(0.0)).collect(), sites)
}

fn chunks(plan: &Plan, shots: usize, seed: u64, out: [&mut [u8]; 3], given: Given, tilt: Option<f64>) -> Result<Vec<Part>> {
    given.check(&plan.p, shots)?;
    let (program, want) = (&*plan.p, plan.want);
    let [nd, no, nr] = [(want.detectors, program.n_detectors()), (want.observables, program.n_observables()), (want.records, plan.bits.len())]
        .map(|(on, bits)| if on { width(bits) } else { 0 });
    let [det, obs, rec] = out;
    for (what, buf, w) in [("detectors", &*det, nd), ("observables", &*obs, no), ("records", &*rec, nr)] {
        if buf.len() != shots * w {
            return invalid(&format!("the {what} buffer"), &format!("hold {} bytes", shots * w), buf.len());
        }
    }
    #[cfg(feature = "gpu")]
    if tilt.is_none() && given.chains.is_empty() && gpu::worth(plan, shots) && gpu::sample(plan, shots, seed, [&mut *det, &mut *obs, &mut *rec]).is_some() {
        return Ok(Vec::new());
    }
    Ok(blocks(plan, shots, seed, [det, obs, rec], [nd, no, nr], given, How::Plain(tilt)))
}

#[derive(Clone, Copy)]
pub(crate) enum How {
    Plain(Option<f64>),
    Coupled,
}

/// In words; every width gives the same bits. 32 (2048 shots) was within 3% of the best of 64 to 4096 shots a block.
const WIDE: usize = 32;
const WIDTHS: [usize; 4] = [WIDE, 16, 4, 1];

/// Pieces a task's blocks are cut into: enough to even out the threads, few enough to reuse each `Run`'s buffers.
const TASKS: usize = 4;

/// Least work a task holds, in shots times (ops + plane XORs): 20 to 30 us, so a small call wakes few workers.
const SPREAD: usize = 1 << 20;

fn split(plan: &Plan, shots: usize) -> (usize, usize) {
    let tasks = (shots.saturating_mul(plan.ops.len() + plan.xors.len()) / SPREAD).clamp(1, rayon::current_num_threads());
    let units = shots.div_ceil(UNIT);
    let fits = |w: usize| {
        let blocks = units.div_ceil(w);
        if tasks == 1 { w <= units } else { blocks >= tasks && 4 * blocks.div_ceil(tasks) * tasks <= 5 * blocks }
    };
    (tasks, WIDTHS.into_iter().find(|&w| fits(w)).unwrap_or(1))
}

/// `w`: bytes a shot in each table of `out`.
pub(crate) fn blocks<'a>(plan: &'a Plan, shots: usize, seed: u64, out: [&mut [u8]; 3], w: [usize; 3], given: Given<'a>, how: How) -> Vec<Part> {
    let (tasks, width) = split(plan, shots);
    match width {
        1 => blocks_of::<1>(plan, shots, seed, out, w, given, how, tasks),
        4 => blocks_of::<4>(plan, shots, seed, out, w, given, how, tasks),
        16 => blocks_of::<16>(plan, shots, seed, out, w, given, how, tasks),
        _ => blocks_of::<WIDE>(plan, shots, seed, out, w, given, how, tasks),
    }
}

#[allow(clippy::too_many_arguments)]
fn blocks_of<'a, const W: usize>(plan: &'a Plan, shots: usize, seed: u64, out: [&mut [u8]; 3], w: [usize; 3], given: Given<'a>, how: How, tasks: usize) -> Vec<Part> {
    let (block, [det, obs, rec]) = (W * UNIT, out);
    let n = shots.div_ceil(block);
    let one = |run: &mut Run<'a, W>, c: usize, out: [&mut [u8]; 3]| {
        let k = (shots - c * block).min(block);
        let run = run.given(given.rows(c * block, k));
        match how {
            How::Plain(tilt) => run.tilt(tilt).run(k, c * W, seed, out),
            How::Coupled => run.coupled(k, c * W, seed, out),
        }
    };
    let rows = |buf, w| rows(buf, w, n, block);
    let mut jobs: Vec<_> = (0..n).zip(rows(det, w[0])).zip(rows(obs, w[1])).zip(rows(rec, w[2])).collect();
    // one `Run` per run of blocks, so its buffers are made once (`map_init` made one about every block)
    let group = |run: &mut Run<'a, W>, group: &mut [(((usize, &mut [u8]), &mut [u8]), &mut [u8])]| -> Vec<Part> {
        group.iter_mut().map(|(((c, d), o), r)| one(run, *c, [&mut **d, &mut **o, &mut **r])).collect()
    };
    if tasks <= 1 || n <= 1 {
        return group(&mut Run::new(plan), &mut jobs);
    }
    let per = (n / (TASKS * tasks)).max(1);
    let parts: Vec<Vec<Part>> = rayon::scope(|_| jobs.par_chunks_mut(per).map(|g| group(&mut Run::new(plan), g)).collect());
    parts.into_iter().flatten().collect()
}

/// A coupled chain with at most this many shots off its lowest level is read shot by shot (`Run::most`).
const FEW: usize = 64;
/// Shot s is bit `s & 63` of word `s >> 6`; a width fixed per block makes a plane op straight-line vector code.
type Plane<const W: usize> = [u64; W];

#[derive(Clone, Copy)]
struct Site {
    site: u32,
    /// `[x0, z0, x1, z1]` planes; slot 0's again on a one-qubit site.
    pl: [u32; 4],
    rate: u32,
    z: [u32; 2],
    q: [u32; 2],
    bucket: u32,
}

/// A coin jumped over its slots, `[bucket, tag]` each; ops read buckets in order, so a unit's jump only moves forward.
struct Line {
    coin: Coin,
    slots: Vec<[u32; 2]>,
    /// Every slot's tag is its place in the line.
    plain: bool,
    rounds: bool,
}

/// Strikes a bucket of a unit expects, under which a flush draws its units in rounds.
const ROUNDS: f64 = 4.0;

#[derive(Clone, Copy)]
enum Coin {
    Base(u32),
    Rec(u32, u8),
    Way(u32),
}

/// A table and modset's base coin f * lo (every chain at its lowest level) and excess coin f * (hi - lo) / (1 - f * lo).
struct Rate {
    table: u32,
    modset: u32,
    first: u32,
    lo: f64,
    /// hi - lo, or 0 when no chain can raise the site.
    span: f64,
    /// The multiplier at which the fault is certain, 1 / f.
    cap: f64,
    base: [f64; 2],
    up: [f64; 2],
}

#[derive(Clone, Copy)]
struct Meas {
    x: u32,
    z: u32,
    /// Its record; `NONE` when nobody reads it, and for `R`.
    slot: u32,
    kick: u32,
    /// 0, or 1 + its row of `readouts`.
    readout: u32,
    clear: bool,
    /// 0, or 1 + its row of `resets`.
    fail: u32,
    /// The noiseless outcome.
    one: bool,
    fed: bool,
    /// `[first, count]` of its parity planes in `Plan::feeds`.
    feed: [u32; 2],
    /// Its outcome's plane in `Run::seen`, or `NONE`; `cross`: `[first, count]` of the crosstalk rows it completes.
    see: u32,
    cross: [u32; 2],
    /// With reset branches: Z on its qubit before it (row of `Plan::zs`), the stabiliser a random outcome replaces, the reference's outcome.
    row: u32,
    pivot: u32,
    out: bool,
    keep: u32,
    q: u32,
    pos: u32,
    code: u32,
    rec: u32,
    /// Buckets of its readout's coins (`rb`) and its reset's (`fb`), by direction.
    rb: [u32; 2],
    fb: [u32; 2],
}

/// A readout crosstalk row (`Program::xtalk`) somebody reads, drawn after the later of its two measurements.
struct Cross {
    row: u32,
    a: u32,
    feed: [u32; 2],
    see: u32,
    /// The record that completes it (the later of a and b).
    at: u32,
    keep: bool,
    tkeep: bool,
    /// Buckets by b's outcome: `[met 0, met 1]`.
    b: [u32; 2],
}

/// Pauli faults with no modset wait until an op touches their qubits (they commute with the rest), then are drawn per rate row.
#[derive(Default)]
struct Batch {
    sites: Vec<Vec<Site>>,
    flushed: Vec<u32>,
    dirty: Vec<u32>,
    held: Vec<u32>,
    busy: Vec<bool>,
    /// Per flush (CSR), `[rate row, its sites before this point]`.
    ptr: Vec<u32>,
    rows: Vec<[u32; 2]>,
}

impl Batch {
    fn hold(&mut self, o: Site, qubits: [u32; 2]) {
        let row = o.rate as usize;
        if self.sites[row].len() == self.flushed[row] as usize {
            self.dirty.push(o.rate);
        }
        for q in qubits {
            if !std::mem::replace(&mut self.busy[q as usize], true) {
                self.held.push(q);
            }
        }
        self.sites[row].push(o);
    }

    fn before(&mut self, qubits: [u32; 2], ops: &mut Vec<Op>) {
        if qubits.iter().any(|&q| q != NONE && self.busy[q as usize]) {
            self.flush(ops);
        }
    }

    fn flush(&mut self, ops: &mut Vec<Op>) {
        if self.dirty.is_empty() {
            return;
        }
        ops.push(Op::Flush(self.ptr.len() as u32 - 1));
        for r in self.dirty.drain(..) {
            self.flushed[r as usize] = self.sites[r as usize].len() as u32;
            self.rows.push([r, self.flushed[r as usize]]);
        }
        self.ptr.push(self.rows.len() as u32);
        for q in self.held.drain(..) {
            self.busy[q as usize] = false;
        }
    }
}

#[derive(Clone, Copy)]
enum Op {
    /// `Plan::xors[first .. first + count]`, each `[to, from]`; H and SWAP only rename planes and Paulis are no-ops, so neither is here.
    Xor(u32, u32),
    /// A Pauli iff record `slot` is 1 (`NONE`: not that part); the reference took it by its own record, so the frame takes it where flipped.
    Cond { x: u32, z: u32, slot: u32 },
    Meas(u32),
    /// A site whose faults cannot wait (a reset branch, a modset).
    Noise(Site),
    Flush(u32),
    /// Chains `first .. first + count` take one step of matrix `mat`.
    Step(u32, u32, u32),
    Mark(u32),
    /// Bit `bit` of `chain` takes the outcome (not the record) the last M or MR of `qubit` met.
    Peek { chain: u32, bit: u32, qubit: u32 },
    /// Leakage (`leak.rs`): a pair way in (row of `Plan::lways`); a pair gate's rules before and after its XORs (row of `Plan::lgates`).
    LWay(u32),
    LPre(u32),
    LPost(u32),
}

struct Table {
    first: usize,
    n: usize,
    /// Total weight f of the non-identity branches; signed: their sum |w| / gamma, gamma the sum of |w| over all branches.
    f: f64,
    /// No branch resets: each is the four masks of `Plan::hits`.
    plain: bool,
    two: bool,
    guide: [u8; 256],
    signed: bool,
}

impl Table {
    #[inline]
    fn draw(&self, cum: &[f64], rng: &mut Rng) -> usize {
        if self.n < 2 {
            return 0;
        }
        let u = rng.next_f64();
        let (thr, mut b) = (u * self.f, self.guide[(u * 256.0) as usize] as usize);
        while b + 1 < self.n && thr >= cum[b] {
            b += 1;
        }
        b
    }
}

struct Chain {
    lvl: usize,
    k: usize,
    occ: usize,
    /// Its lowest level, and the states at it (a bit a state).
    floor: f64,
    floors: [u64; 4],
    /// Its likeliest start state, and the coin of starting anywhere else.
    top: usize,
    rest: [f64; 2],
    /// The chain a view shows (`Program::chain_view`), or `NONE`.
    of: u32,
    views: Vec<u32>,
    /// Peeks set every bit before any read, so its start is never drawn.
    fresh: bool,
    /// Only a fired fault moves it from `top`: a chunk of the same size undoes the last one's moves instead of starting afresh.
    steady: bool,
}

struct Mod {
    /// The multiplier with every coupled chain in a lowest state, and the largest it can be.
    lo: f64,
    hi: f64,
    /// A coupled level makes its factor negative (`Run::most` has no bound).
    neg: bool,
    /// `[chain, state]` a fired fault pushes, or `NONE`.
    fire: [u32; 2],
}

pub(crate) struct Plan {
    p: Arc<Program>,
    want: Want,
    ops: Vec<Op>,
    xors: Vec<[u32; 2]>,
    meas: Vec<Meas>,
    /// Per read record, its parity planes: detector j is plane j, observable k plane `n_det + k`.
    feeds: Vec<u32>,
    n_det: usize,
    n_obs: usize,
    /// Per branch of a plain table, all ones where it flips: `[X0, Z0, X1, Z1]`.
    hits: Vec<[u64; 4]>,
    /// Waiting sites by rate row; per flush (CSR) `[rate row, its sites before that point]`.
    batch: Vec<Site>,
    flush_ptr: Vec<u32>,
    flush: Vec<[u32; 2]>,
    flush_bucket: Vec<u32>,
    way_bucket: Vec<u32>,
    /// The coins jumped over by slot (`Line`); per bucket `[line, lo, hi]` of its slots.
    lines: Vec<Line>,
    buckets: Vec<[u32; 3]>,
    /// The planes of each random outcome's kick (its X support's X frames, its Z support's Z).
    kicks: Vec<Vec<u32>>,
    /// Per mark (truth), the plane of every qubit's X frame there, then of every qubit's Z frame.
    marks: Vec<u32>,
    /// The noiseless record bits.
    bits: Vec<bool>,
    tables: Vec<Table>,
    /// Per table, branch weights summed from its first (|weight| / gamma when signed).
    cum: Vec<f64>,
    /// Per signed branch: drawn, it turns the shot's sign (its sign is not the identity's).
    /// Every shot starts at `w0` = the product over signed sites of gamma times the identity's sign.
    turn: Vec<bool>,
    w0: f64,
    /// Per record row (`Program::rec_mod` order), both directions' rates; where a chain moves it, its modset's top
    /// (capped at 1), each shot then kept with min(p M, 1) / top (`Run::kept`).
    rhi: Vec<[f64; 2]>,
    cross: Vec<Cross>,
    n_seen: usize,
    rates: Vec<Rate>,
    chains: Vec<Chain>,
    n_occ: usize,
    mods: Vec<Mod>,
    /// Per coupling, its chain and where its factors 1 + gain (level - 1) start in `fac`.
    fac_at: Vec<[usize; 2]>,
    fac: Vec<f64>,
    /// Per transition matrix its first row; per row the `coin` of leaving the state.
    row0: Vec<usize>,
    rows: Vec<[f64; 2]>,
    n_marks: usize,
    fed: bool,
    /// Z in the reference's basis where a reset branch or a failing CZ/CX reads it (`Site::z`, `Meas::row`); else empty.
    zs: Rows,
    /// A Clifford branch (a failing gate): the frame cannot hold it, so a shot it strikes is replayed, unless it is a Pauli there (`fire_reset`).
    cliff: bool,
    /// A chain peeks (`K_PEEK`): each M and MR keeps its outcome.
    peeks: bool,
    leaky: bool,
    lways: Vec<leak::Way>,
    lgates: Vec<leak::Gate>,
    turns: Vec<leak::Turn>,
    /// Shots carry signed weights; `lossy`: records can be flagged lost (atom loss, a false flag).
    signed: bool,
    lossy: bool,
    /// The reference's tableau and the planes' names at every `reference::SNAP`-th op (`leak.rs`).
    snaps: Vec<qliff_core::tableau::Inv>,
    snap_pl: Vec<(Vec<u32>, Vec<u32>)>,
    #[cfg(feature = "gpu")]
    gpu: std::sync::OnceLock<Option<gpu::Sigs>>,
    #[cfg(feature = "gpu")]
    walk: std::sync::OnceLock<Option<gpu::walk::Walk>>,
}

/// Ziggurat of Marsaglia and Tsang (2000) for the unit exponential, f = exp(-x): 256 layers of equal area, layer i > 0
/// the box [0, x[i]] x [f[i], f[i + 1]], layer 0 the strip under f(R) plus the tail past R; x[1] = R, x[256] = 0.
struct Zig {
    x: [f64; 257],
    f: [f64; 257],
}

/// Where the 256 layers close: x[256] comes out as 8e-15.
const ZIG_R: f64 = 7.697_117_470_131_05;

static ZIG: LazyLock<Zig> = LazyLock::new(|| {
    // a layer's area: the strip R * f(R) and the tail f(R)
    let v = (ZIG_R + 1.0) * (-ZIG_R).exp();
    let (mut x, mut f) = ([0.0; 257], [1.0; 257]);
    (x[0], x[1]) = (v / (-ZIG_R).exp(), ZIG_R);
    for i in 1..255 {
        x[i + 1] = -(v / x[i] + (-x[i]).exp()).ln();
    }
    for i in 0..256 {
        f[i] = (-x[i]).exp();
    }
    Zig { x, f }
});

#[inline]
fn exp1(rng: &mut Rng) -> f64 {
    let z = &*ZIG;
    loop {
        // the layer from the low byte, the place in it from the 53 bits `next_f64` reads
        let bits = rng.next_u64();
        let i = (bits & 255) as usize;
        let x = (bits >> 11) as f64 / ((1u64 << 53) as f64) * z.x[i];
        if x < z.x[i + 1] {
            return x;
        }
        if i == 0 {
            // past R the tail is R plus a fresh unit exponential (memoryless)
            return ZIG_R - (1.0 - rng.next_f64()).ln();
        }
        if z.f[i + 1] + (z.f[i] - z.f[i + 1]) * rng.next_f64() < (-x).exp() {
            return x;
        }
    }
}

/// floor(E * scale), E a unit exponential and scale = -1 / ln(1 - p), so P(gap >= k) = (1 - p)^k; needs p > 0.
#[inline]
fn gap(rng: &mut Rng, scale: f64) -> usize {
    (exp1(rng) * scale) as usize
}

fn first(rng: &mut Rng, [rate, scale]: [f64; 2]) -> usize {
    if rate > 0.0 {
        gap(rng, scale)
    } else {
        usize::MAX
    }
}

/// First `j >= k` with `cum[j] > t`, else `cum.len() - 1`: a gallop from k, then a binary search.
fn reach(cum: &[f64], k: usize, t: f64) -> usize {
    let (m, mut b) = (cum.len() - 1, 1);
    if k == m {
        return m;
    }
    while k + b <= m && cum[k + b] <= t {
        b *= 2;
    }
    k + cum[k + 1..=(k + b).min(m)].partition_point(|&c| c <= t)
}

/// `[rate, the scale of its jump -1 / ln(1 - rate)]`.
fn coin(rate: f64) -> [f64; 2] {
    [rate, -1.0 / (-rate).ln_1p()]
}

/// Each set bit of `mask` with the coin's probability; `skip[w]` carries word w's jump on to the next mask of the same coin.
fn pick(mask: &[u64], scale: f64, skip: &mut [usize], rng: &mut [Rng], out: &mut Vec<u32>) {
    for (w, &word) in mask.iter().enumerate() {
        let (mut bits, mut n, skip, rng) = (word, word.count_ones() as usize, &mut skip[w], &mut rng[w]);
        while *skip < n {
            for _ in 0..*skip {
                bits &= bits - 1;
            }
            out.push((w * 64) as u32 + bits.trailing_zeros());
            bits &= bits - 1;
            n -= *skip + 1;
            *skip = gap(rng, scale);
        }
        *skip -= n;
    }
}

/// A state other than `not`, in proportion to `w`; `total` is their sum without `not`.
fn other(rng: &mut Rng, w: &[f64], not: usize, total: f64) -> u8 {
    let thr = rng.next_f64() * total;
    let (mut acc, mut to) = (0.0, not);
    for (j, &x) in w.iter().enumerate() {
        if j != not && x > 0.0 {
            acc += x;
            to = j;
            if thr < acc {
                break;
            }
        }
    }
    to as u8
}

#[inline]
fn xor<const W: usize>(to: &mut Plane<W>, from: &Plane<W>) {
    for (d, &s) in to.iter_mut().zip(from) {
        *d ^= s;
    }
}

#[inline]
fn xors<const W: usize>(frame: &mut [Plane<W>], pairs: &[[u32; 2]]) {
    for &[to, from] in pairs {
        let from = frame[from as usize];
        xor(&mut frame[to as usize], &from);
    }
}

/// Planes to shot-major packed rows: shot s goes to row `s * stride + at` of `out`, inverted where `ones` is set.
fn pack<const W: usize>(planes: &[Plane<W>], shots: usize, out: &mut [u8], stride: usize, at: usize, ones: Option<&[bool]>) {
    let (items, sw) = (planes.len(), shots.div_ceil(64));
    let row = width(items);
    // 64 planes by 8 words at a time: each plane's cache line is read once and the 512 rows written stay in L1
    for (w0, m0) in (0..sw).step_by(8).flat_map(|w0| (0..items).step_by(64).map(move |m0| (w0, m0))) {
        let cb = (items - m0).min(64);
        for w in w0..(w0 + 8).min(sw) {
            let mut blk = [0u64; 64];
            for (b, plane) in blk.iter_mut().zip(&planes[m0..m0 + cb]) {
                *b = plane[w];
            }
            if let Some(ones) = ones {
                for i in 0..cb {
                    blk[i] ^= if ones[m0 + i] { !0 } else { 0 };
                }
            }
            // a 64-item block starts on a byte boundary, so a transposed word is its LE bytes.
            transpose64(&mut blk);
            let (byte0, nbytes) = (m0 >> 3, cb.div_ceil(8));
            for b in 0..(shots - w * 64).min(64) {
                let base = ((w * 64 + b) * stride + at) * row + byte0;
                if cb == 64 {
                    out[base..base + 8].copy_from_slice(&blk[b].to_le_bytes());
                } else {
                    out[base..base + nbytes].copy_from_slice(&blk[b].to_le_bytes()[..nbytes]);
                }
            }
        }
    }
}

fn rows(buf: &mut [u8], w: usize, chunks: usize, block: usize) -> Vec<&mut [u8]> {
    if w == 0 {
        (0..chunks).map(|_| Default::default()).collect()
    } else {
        buf.chunks_mut(block * w).collect()
    }
}

fn cat(parts: &[Part], get: fn(&Part) -> &Vec<u8>) -> Vec<u8> {
    parts.iter().map(|x| get(x).as_slice()).collect::<Vec<_>>().concat()
}

/// The pair gate a pair way into leakage at op `pos` waits for: the next op on its qubits if that is a gate on both (as `qliff_shot`).
pub(crate) fn way_gate(p: &Program, pos: usize) -> Option<usize> {
    let o = &p.ops[pos];
    let hits = |q: u32| q == o[1] || q == o[2];
    let (j, n) = p.ops.iter().enumerate().skip(pos + 1).find(|(_, n)| (kind(n) == K_GATE && (hits(n[1]) || (n[2] != NONE && hits(n[2])))) || (kind(n) == K_MEAS && hits(n[1])))?;
    (kind(n) == K_GATE && n[2] != NONE && hits(n[1]) && hits(n[2]) && n[1] != n[2]).then_some(j)
}

/// Whether the program leaks (`Program::facts`), or `Err(Unsupported)` off the frame path.
pub(crate) fn on_path(p: &Program) -> Result<bool> {
    on_path_given(p, p.facts())
}

pub(crate) fn on_path_given(p: &Program, (path, leak): (Path, bool)) -> Result<bool> {
    // leakage runs in the frame (`leak.rs`) when nothing else keeps the program off it
    if path != Path::Frame && !(leak && p.without_leak().path() == Path::Frame) {
        return Err(Error::Unsupported(
            "the frame sampler runs Pauli and reset branches (signed ones on sites no hidden chain moves, \
             each shot with its weight), conditioned Paulis and gates that fail (a Clifford table with no \
             Pauli table beside it, no signed table: its shots are replayed); this program needs the \
             per-shot sampler (shot_sample)."
                .into(),
        ));
    }
    Ok(leak)
}

impl Plan {
    /// `re`: the reference, the same for every program `Program::alike` this one; made here when `None`.
    pub(crate) fn new(program: &Arc<Program>, want: Want, re: Option<&Reference>) -> Result<Self> {
        let p: &Program = program;
        let leaky = on_path(p)?;
        let clifford = |t: u32| p.branches(t as usize).flat_map(|b| p.branch(b)).any(|o| !matches!(o[0] as u8, OP_X | OP_Y | OP_Z | OP_RESET));
        let (mut cliff, mut peeks, mut lossy) = (false, false, false);
        for o in &p.ops {
            match kind(o) {
                K_NOISE => cliff = cliff || clifford(o[3]),
                K_PEEK => peeks = true,
                K_LEAK => lossy |= matches!(code(o), LEAK_LOSS | LEAK_LOSS_ONE | LEAK_LOSS_ONE_EXACT | LEAK_FLAG | LEAK_MISS),
                _ => {}
            }
        }
        let (turns, signed) = if leaky { leak::check(p, want, cliff, peeks)? } else { (Vec::new(), false) };
        let (mut lways, mut lgates, mut waiting): (Vec<leak::Way>, Vec<leak::Gate>, Vec<(u32, usize)>) = (Vec::new(), Vec::new(), Vec::new());

        let (mut n_occ, mut chains): (usize, Vec<Chain>) = (0, Vec::with_capacity(p.n_chains()));
        for k in 0..p.n_chains() {
            let r = p.states(k);
            if r.is_empty() || r.len() > 256 {
                return invalid(&format!("hidden chain {k}"), "have 1 to 256 states", r.len());
            }
            let floor = p.spec_level[r.clone()].iter().cloned().fold(f64::INFINITY, f64::min);
            let init = &p.spec_init[r.clone()];
            let top = (0..r.len()).fold(0, |best, i| if init[i] > init[best] { i } else { best });
            let rest = coin(init.iter().sum::<f64>() - init[top]);
            let mut floors = [0u64; 4];
            for (i, &l) in p.spec_level[r.clone()].iter().enumerate() {
                floors[i >> 6] |= ((l == floor) as u64) << (i & 63);
            }
            let of = if p.shown(k) == k { NONE } else { p.shown(k) as u32 };
            let occ = if of == NONE { n_occ } else { chains[of as usize].occ };
            chains.push(Chain { lvl: r.start, k: r.len(), occ, floor, floors, top, rest, of, views: Vec::new(), fresh: false, steady: rest[0] == 0.0 });
            if of != NONE {
                chains[of as usize].views.push(k as u32);
            } else {
                n_occ += r.len();
            }
        }
        if peeks {
            let (mut set, mut seen, mut site) = (vec![0usize; chains.len()], vec![false; chains.len()], 0);
            let read = |m: usize, seen: &mut Vec<bool>| p.modset(m).for_each(|c| seen[p.shown(p.mod_chain[c] as usize)] = true);
            for o in &p.ops {
                match kind(o) {
                    K_PEEK => {
                        let k = o[1] as usize;
                        set[k] |= 1 << code(o);
                        chains[k].fresh |= !seen[k] && set[k] + 1 == chains[k].k;
                    }
                    K_NOISE => {
                        if let Some(m) = p.site_modset(site) {
                            read(m, &mut seen);
                        }
                        site += 1;
                    }
                    K_STEP => seen[o[1] as usize..(o[1] + o[2]) as usize].fill(true),
                    K_LEAK => {
                        if let Some(&m) = p.leak_mod.get(o[3] as usize).filter(|&&m| m != 0) {
                            read(m as usize - 1, &mut seen);
                        }
                    }
                    K_MARK if want.truth => seen.fill(true),
                    _ => {}
                }
            }
        }
        for o in &p.ops {
            match kind(o) {
                K_STEP => (o[1]..o[1] + o[2]).for_each(|k| chains[k as usize].steady = false),
                K_PEEK => chains[o[1] as usize].steady = false,
                _ => {}
            }
        }
        for k in 0..chains.len() {
            if chains[k].of != NONE {
                chains[k].steady = chains[chains[k].of as usize].steady;
            }
        }
        let mods: Vec<Mod> = (0..p.mod_ptr.len().saturating_sub(1))
            .map(|m| {
                let (mut lo, mut hi, mut neg) = (1.0, 1.0, false);
                for c in p.modset(m) {
                    let (ch, g) = (&chains[p.mod_chain[c] as usize], p.mod_gain[c]);
                    let top = p.spec_level[ch.lvl..ch.lvl + ch.k].iter().cloned().fold(0.0, f64::max);
                    lo *= 1.0 + g * (ch.floor - 1.0);
                    hi *= 1.0 + g * (top - 1.0);
                    neg |= p.spec_level[ch.lvl..ch.lvl + ch.k].iter().any(|&l| 1.0 + g * (l - 1.0) < 0.0);
                }
                Mod { lo, hi, neg, fire: p.mod_fire.get(m).copied().unwrap_or([NONE, 0]) }
            })
            .collect();
        let (mut fac_at, mut fac) = (Vec::with_capacity(p.mod_chain.len()), Vec::new());
        for (&k, &g) in p.mod_chain.iter().zip(&p.mod_gain) {
            let ch = &chains[k as usize];
            fac_at.push([if ch.of == NONE { k as usize } else { ch.of as usize }, fac.len()]);
            fac.extend(p.spec_level[ch.lvl..ch.lvl + ch.k].iter().map(|&level| 1.0 + g * (level - 1.0)));
        }

        let (mut cum, mut hits) = (vec![0.0; p.branch_w.len()], vec![[0u64; 4]; p.branch_w.len()]);
        let mut turn = vec![false; p.branch_w.len()];
        let tables: Vec<Table> = (0..p.n_tables())
            .map(|t| {
                let (r, mut f, mut plain, mut two) = (p.branches(t), 0.0, true, false);
                let (signed, gamma, id_neg) = (p.signed(t), p.gamma(t), p.identity_weight(t) < 0.0);
                for b in r.clone() {
                    let w = p.branch_w[b];
                    f += if signed { w.abs() / gamma } else { w };
                    cum[b] = f;
                    turn[b] = signed && (w < 0.0) != id_neg;
                    for o in p.branch(b) {
                        let (g, slot) = (o[0] as u8, 2 * (o[1] as usize & 1));
                        plain &= matches!(g, OP_X | OP_Y | OP_Z);
                        two |= o[1] != 0;
                        hits[b][slot] ^= if g == OP_X || g == OP_Y { !0 } else { 0 };
                        hits[b][slot + 1] ^= if g == OP_Z || g == OP_Y { !0 } else { 0 };
                    }
                }
                // thr >= k / 256 * f in part k, so no branch before `guide[k]` is the one drawn
                let guide = std::array::from_fn(|k| {
                    let low = k as f64 / 256.0 * f;
                    cum[r.clone()].iter().position(|&c| low < c).unwrap_or(r.len().saturating_sub(1)).min(255) as u8
                });
                Table { first: r.start, n: r.len(), f, plain, two, guide, signed }
            })
            .collect();

        // square, rows summing to 1 (`Program::check`)
        let (mut row0, mut rows) = (Vec::with_capacity(p.mat_ptr.len()), Vec::new());
        for w in p.mat_ptr.windows(2) {
            let t = &p.mats[w[0] as usize..w[1] as usize];
            let k = ((t.len() as f64).sqrt() as usize).max(1);
            row0.push(rows.len());
            rows.extend(t.chunks_exact(k).enumerate().map(|(i, row)| coin(row.iter().sum::<f64>() - row[i])));
        }

        let n_rec = p.n_records();
        let (mut read, mut fed) = (vec![want.records; n_rec], vec![false; n_rec]);
        for (on, recs) in [(want.detectors, &p.det_rec), (want.observables, &p.obs_rec)] {
            if on {
                recs.iter().for_each(|&r| read[r as usize] = true);
            }
        }
        for o in p.ops.iter().filter(|o| kind(o) == K_GATE && o[3] != 0) {
            read[o[3] as usize - 1] = true;
            fed[o[3] as usize - 1] = true;
        }

        let made;
        let re = match re {
            Some(re) => re,
            None => {
                made = reference(p);
                &made
            }
        };

        let (n_det, n_obs) = (if want.detectors { p.n_detectors() } else { 0 }, if want.observables { p.n_observables() } else { 0 });
        let mut feed_ptr = vec![0u32; n_rec + 2];
        let groups = [(want.detectors, &p.det_ptr, &p.det_rec, 0), (want.observables, &p.obs_ptr, &p.obs_rec, n_det)];
        for (_, _, recs, _) in groups.iter().filter(|g| g.0) {
            recs.iter().for_each(|&r| feed_ptr[r as usize + 2] += 1);
        }
        for r in 2..n_rec + 2 {
            feed_ptr[r] += feed_ptr[r - 1];
        }
        // `feed_ptr[r + 1]` runs from the start of record r to its end as its planes are filed
        let mut feeds = vec![0u32; feed_ptr[n_rec + 1] as usize];
        for (_, ptr, recs, base) in groups.iter().filter(|g| g.0) {
            for (j, w) in ptr.windows(2).enumerate() {
                for &r in &recs[w[0] as usize..w[1] as usize] {
                    feeds[feed_ptr[r as usize + 1] as usize] = (base + j) as u32;
                    feed_ptr[r as usize + 1] += 1;
                }
            }
        }

        let mut see = vec![NONE; if p.xtalk.is_empty() { 0 } else { n_rec }];
        let (mut cross, mut n_seen) = (Vec::new(), 0usize);
        let mut rows_x: Vec<usize> = (0..p.xtalk.len()).filter(|&k| read[p.xtalk[k][0] as usize]).collect();
        rows_x.sort_by_key(|&k| p.xtalk[k][0].max(p.xtalk[k][1]));
        let rhi: Vec<[f64; 2]> = p.readouts.iter().chain(&p.resets).chain(&p.xtalk_p).enumerate()
            .map(|(i, r)| [0, 1].map(|d| p.rec_modset_dir(i, d).map_or(r[d], |m| (r[d] * p.max_multiplier(m)).min(1.0))))
            .collect();
        for k in rows_x {
            let [a, b] = p.xtalk[k];
            if see[b as usize] == NONE {
                see[b as usize] = n_seen as u32;
                n_seen += 1;
            }
            let r = a as usize;
            cross.push(Cross {
                row: k as u32,
                a,
                feed: [feed_ptr[r], feed_ptr[r + 1] - feed_ptr[r]],
                see: see[b as usize],
                at: a.max(b),
                keep: want.records || fed[r],
                tkeep: want.truth && fed[r],
                b: [NONE; 2],
            });
        }
        let mut next_cross = 0usize;

        let (mut ops, mut meas) = (Vec::with_capacity(p.ops.len()), Vec::new());
        let mut batch = Batch { busy: vec![false; p.n_qubits as usize], ptr: vec![0], ..Batch::default() };
        let (mut rates, mut class): (Vec<Rate>, HashMap<(u32, u32), u32>) = (Vec::new(), HashMap::new());
        // the plane of each qubit's X frame and of its Z frame: 2q and 2q + 1 until a gate trades them
        let (mut px, mut pz): (Vec<u32>, Vec<u32>) = ((0..p.n_qubits).map(|q| 2 * q).collect(), (0..p.n_qubits).map(|q| 2 * q + 1).collect());
        let (mut xors, mut kicks, mut marks) = (Vec::new(), Vec::new(), Vec::new());
        let (mut rec, mut site, mut mark, mut n_fail, mut w0) = (0usize, 0usize, 0u32, 0usize, 1.0f64);
        let mut signs = false;
        let mut snap_pl = Vec::new();
        for (pos, o) in p.ops.iter().enumerate() {
            let a = o[1] as usize;
            if leaky && pos % reference::SNAP == 0 {
                snap_pl.push((px.clone(), pz.clone()));
            }
            match kind(o) {
                K_GATE => match (code(o) as u8, o[3]) {
                    (OP_X | OP_Y | OP_Z, 0) => {}
                    (g @ (OP_X | OP_Y | OP_Z), c) => {
                        batch.before([o[1], NONE], &mut ops);
                        ops.push(Op::Cond { x: if g != OP_Z { px[a] } else { NONE }, z: if g != OP_X { pz[a] } else { NONE }, slot: c - 1 });
                    }
                    // a waiting fault flips the planes it was given, whatever they are called by then
                    (OP_H, _) => std::mem::swap(&mut px[a], &mut pz[a]),
                    (g, _) => {
                        batch.before([o[1], o[2]], &mut ops);
                        let b = o[2] as usize;
                        let lg = leaky && o[2] != NONE;
                        if lg {
                            waiting.retain(|&(k, at)| {
                                if at == pos {
                                    lways[k as usize].gate = lgates.len() as u32;
                                }
                                at != pos
                            });
                            ops.push(Op::LPre(lgates.len() as u32));
                            let pl = [px[a], pz[a], px[b], pz[b]];
                            lgates.push(leak::Gate { op: g, a: o[1], b: o[2], pl, post: pl, rows: re.gate[lgates.len()], pos: pos as u32 });
                        }
                        let (pairs, n) = match g {
                            OP_S | OP_S_DAG => ([[pz[a], px[a]], [NONE; 2]], 1),
                            OP_CX => ([[px[b], px[a]], [pz[a], pz[b]]], 2),
                            OP_CZ => ([[pz[a], px[b]], [pz[b], px[a]]], 2),
                            // SWAP
                            _ => {
                                px.swap(a, b);
                                pz.swap(a, b);
                                ([[NONE; 2]; 2], 0)
                            }
                        };
                        // every frame is 0 before the first op, so the gates before it stay out of the stream
                        let n = if ops.is_empty() { 0 } else { n };
                        for &pair in &pairs[..n] {
                            match ops.last_mut() {
                                Some(Op::Xor(_, count)) => *count += 1,
                                _ => ops.push(Op::Xor(xors.len() as u32, 1)),
                            }
                            xors.push(pair);
                        }
                        if lg {
                            lgates.last_mut().expect("its gate").post = [px[a], pz[a], px[b], pz[b]];
                            ops.push(Op::LPost(lgates.len() as u32 - 1));
                        }
                    }
                },
                K_LEAK if leaky => {
                    let how = code(o);
                    let pair = how <= LEAK_PAIR_A;
                    batch.before([o[1], if pair { o[2] } else { NONE }], &mut ops);
                    let (a, b) = (o[1] as usize, if pair { o[2] as usize } else { o[1] as usize });
                    if let Some(at) = pair.then(|| way_gate(p, pos)).flatten() {
                        waiting.push((lways.len() as u32, at));
                    }
                    let meas = if matches!(how, LEAK_ON_ONE | LEAK_FLAG | LEAK_MISS) {
                        p.ops[pos + 1..]
                            .iter()
                            .enumerate()
                            .find(|(_, n)| (kind(n) == K_GATE && (n[1] == o[1] || n[2] == o[1])) || (kind(n) == K_MEAS && n[1] == o[1]))
                            .filter(|(_, n)| kind(n) == K_MEAS && code(n) != R)
                            .map_or(NONE, |(j, _)| (pos + 1 + j) as u32)
                    } else {
                        NONE
                    };
                    // a rate on a hidden level: candidates at its top multiplier, thinned per shot
                    let modset = p.leak_mod.get(o[3] as usize).filter(|&&m| m != 0).map_or(NONE, |&m| m - 1);
                    let rate = p.leak_rate[o[3] as usize];
                    let hi = if modset == NONE { 1.0 } else { mods[modset as usize].hi };
                    ops.push(Op::LWay(lways.len() as u32));
                    lways.push(leak::Way {
                        how,
                        class: leak_class(o) as u8,
                        rate,
                        top: coin((rate * hi).min(1.0)),
                        modset,
                        a: o[1],
                        b: if pair { o[2] } else { NONE },
                        gate: NONE,
                        meas,
                        pl: [px[a], pz[a], px[b], pz[b]],
                        rows: re.way[lways.len()],
                        x: [false; 2],
                        pos: pos as u32,
                    });
                }
                K_MEAS => {
                    batch.before([o[1], NONE], &mut ops);
                    let ([row, pivot], out) = re.meas.get(meas.len()).copied().unwrap_or(([NONE; 2], false));
                    let mut m = Meas { x: px[a], z: pz[a], slot: NONE, kick: NONE, readout: o[2], clear: code(o) != M, fail: o[3], one: false, fed: false, feed: [0; 2], see: NONE, cross: [0; 2], row, pivot, out, keep: NONE, q: o[1], pos: pos as u32, code: code(o), rec: if code(o) != R { rec as u32 } else { NONE }, rb: [NONE; 2], fb: [NONE; 2] };
                    if let Some((_, xs, zs)) = re.kicks.get(kicks.len()).filter(|k| k.0 as usize == pos) {
                        m.kick = kicks.len() as u32;
                        kicks.push(xs.iter().map(|&k| px[k as usize]).chain(zs.iter().map(|&k| pz[k as usize])).collect());
                    }
                    if code(o) != R {
                        if peeks {
                            m.keep = o[1];
                        }
                        if read[rec] {
                            m.slot = rec as u32;
                        }
                        (m.one, m.fed) = (re.bits[rec], fed[rec]);
                        m.feed = [feed_ptr[rec], feed_ptr[rec + 1] - feed_ptr[rec]];
                        m.see = see.get(rec).copied().unwrap_or(NONE);
                        let first = next_cross;
                        while next_cross < cross.len() && cross[next_cross].at as usize == rec {
                            next_cross += 1;
                        }
                        m.cross = [first as u32, (next_cross - first) as u32];
                        rec += 1;
                    }
                    if o[3] != 0 {
                        // a reset that fails by state: a hidden readout, then a flip drawn by the shot's outcome (exact under reset branches too, `cons`)
                        m.one = re.met[n_fail];
                        n_fail += 1;
                    }
                    ops.push(Op::Meas(meas.len() as u32));
                    meas.push(m);
                }
                K_NOISE => {
                    let f = tables[o[3] as usize].f;
                    if tables[o[3] as usize].signed {
                        let t = o[3] as usize;
                        w0 *= if p.identity_weight(t) < 0.0 { -p.gamma(t) } else { p.gamma(t) };
                        signs = true;
                    }
                    if f > 0.0 {
                        let modset = p.site_modset(site).map_or(NONE, |m| m as u32);
                        let rate = *class.entry((o[3], modset)).or_insert(rates.len() as u32);
                        if rate as usize == rates.len() {
                            let cap = 1.0 / f;
                            let (lo, hi) = mods.get(modset as usize).map_or((1.0, 1.0), |m: &Mod| (m.lo.min(cap), m.hi.min(cap)));
                            let span = if hi > lo && f * lo < 1.0 { hi - lo } else { 0.0 };
                            rates.push(Rate { table: o[3], modset, first: NONE, lo, span, cap, base: coin(f * lo), up: coin(f * span / (1.0 - f * lo)) });
                            batch.sites.push(Vec::new());
                            batch.flushed.push(0);
                        }
                        let t = &tables[o[3] as usize];
                        let b = if o[2] == NONE && !t.two { o[1] } else { o[2] };
                        let slot1 = if b == NONE { [NONE; 2] } else { [px[b as usize], pz[b as usize]] };
                        let here = Site { site: site as u32, pl: [px[a], pz[a], slot1[0], slot1[1]], rate, z: re.z.get(site).copied().unwrap_or([NONE; 2]), q: [o[1], b], bucket: NONE };
                        if t.plain && modset == NONE && b != NONE {
                            batch.hold(here, [o[1], b]);
                        } else {
                            batch.before([o[1], o[2]], &mut ops);
                            ops.push(Op::Noise(here));
                        }
                    }
                    site += 1;
                }
                K_STEP if o[2] > 0 => ops.push(Op::Step(o[1], o[2], o[3])),
                K_PEEK => ops.push(Op::Peek { chain: o[1], bit: code(o), qubit: o[2] }),
                K_MARK => {
                    if want.truth {
                        batch.flush(&mut ops);
                        ops.push(Op::Mark(mark));
                        marks.extend(px.iter().chain(&pz));
                    }
                    mark += 1;
                }
                _ => {}
            }
        }

        // what still waits changes no record, but its faults are part of the truth
        batch.flush(&mut ops);
        let mut sites = Vec::new();
        for (r, row) in batch.sites.iter().enumerate().filter(|x| !x.1.is_empty()) {
            rates[r].first = sites.len() as u32;
            sites.extend_from_slice(row);
        }

        let mut plan = Plan {
            p: program.clone(),
            want,
            ops,
            xors,
            meas,
            feeds,
            n_det,
            n_obs,
            hits,
            batch: sites,
            flush_ptr: batch.ptr,
            flush: batch.rows,
            flush_bucket: Vec::new(),
            way_bucket: Vec::new(),
            lines: Vec::new(),
            buckets: Vec::new(),
            kicks,
            marks,
            bits: re.bits.clone(),
            tables,
            cum,
            turn,
            w0,
            rhi,
            cross,
            n_seen,
            rates,
            chains,
            n_occ,
            mods,
            fac_at,
            fac,
            row0,
            rows,
            n_marks: mark as usize,
            fed: fed.contains(&true),
            zs: re.rows.clone(),
            cliff,
            peeks,
            leaky,
            lways: leak::finish(lways, &lgates),
            lgates,
            turns,
            signed: signed || signs,
            lossy,
            snaps: re.snaps.clone(),
            snap_pl,
            #[cfg(feature = "gpu")]
            gpu: Default::default(),
            #[cfg(feature = "gpu")]
            walk: Default::default(),
        };
        plan.lay_lines();
        Ok(plan)
    }

    fn lay_lines(&mut self) {
        let (n_ro, n_rs) = (self.p.readouts.len(), self.p.resets.len());
        let (mut lines, mut buckets) = (Vec::new(), Vec::new());
        // coins of one value share a line (a base coin is tilted by its value alone)
        let (rates, rhi, lways) = (&self.rates, &self.rhi, &self.lways);
        let value = |c: Coin| -> (bool, u64, u64) {
            let [a, b] = match c {
                Coin::Base(ri) => rates[ri as usize].base,
                Coin::Rec(row, dir) => coin(rhi[row as usize][dir as usize]),
                Coin::Way(k) => lways[k as usize].top,
            };
            (matches!(c, Coin::Base(_)), a.to_bits(), b.to_bits())
        };
        let mut of = HashMap::new();
        let mut bucket = |lines: &mut Vec<Line>, buckets: &mut Vec<[u32; 3]>, coin: Coin, tags: std::ops::Range<u32>| -> u32 {
            let at = of.entry(value(coin)).or_insert(NONE);
            if *at == NONE {
                *at = lines.len() as u32;
                lines.push(Line { coin, slots: Vec::new(), plain: false, rounds: false });
            }
            let (l, b) = (*at, buckets.len() as u32);
            let line = &mut lines[l as usize];
            buckets.push([l, line.slots.len() as u32, (line.slots.len() + tags.len()) as u32]);
            line.slots.extend(tags.map(|tag| [b, tag]));
            b
        };
        let mut done = vec![0u32; self.rates.len()];
        (self.flush_bucket, self.way_bucket) = (vec![NONE; self.flush.len()], vec![NONE; self.lways.len()]);
        for i in 0..self.ops.len() {
            match self.ops[i] {
                Op::Flush(k) => {
                    for e in self.flush_ptr[k as usize] as usize..self.flush_ptr[k as usize + 1] as usize {
                        let [ri, end] = self.flush[e];
                        self.flush_bucket[e] = bucket(&mut lines, &mut buckets, Coin::Base(ri), done[ri as usize]..end);
                        done[ri as usize] = end;
                    }
                }
                Op::Noise(ref mut o) => o.bucket = bucket(&mut lines, &mut buckets, Coin::Base(o.rate), 0..1),
                Op::LWay(k) => self.way_bucket[k as usize] = bucket(&mut lines, &mut buckets, Coin::Way(k), 0..1),
                Op::Meas(mi) => {
                    // in the order `Run::measure` reads them: its readout, its reset, its crosstalk rows
                    let m = &mut self.meas[mi as usize];
                    for dir in 0..2 {
                        if m.slot != NONE && m.readout != 0 {
                            m.rb[dir] = bucket(&mut lines, &mut buckets, Coin::Rec(m.readout - 1, dir as u8), 0..1);
                        }
                    }
                    for dir in 0..2 {
                        if m.clear && m.fail != 0 {
                            m.fb[dir] = bucket(&mut lines, &mut buckets, Coin::Rec((n_ro + m.fail as usize - 1) as u32, dir as u8), 0..1);
                        }
                    }
                    for c in &mut self.cross[m.cross[0] as usize..(m.cross[0] + m.cross[1]) as usize] {
                        for dir in 0..2 {
                            c.b[dir] = bucket(&mut lines, &mut buckets, Coin::Rec((n_ro + n_rs) as u32 + c.row, dir as u8), 0..1);
                        }
                    }
                }
                _ => {}
            }
        }
        let mut per_line = vec![0u32; lines.len()];
        buckets.iter().for_each(|b| per_line[b[0] as usize] += 1);
        for (line, nb) in lines.iter_mut().zip(per_line) {
            line.plain = line.slots.iter().enumerate().all(|(i, x)| x[1] as usize == i);
            let rate = match line.coin {
                Coin::Base(ri) => self.rates[ri as usize].base[0],
                Coin::Rec(row, dir) => self.rhi[row as usize][dir as usize],
                Coin::Way(k) => self.lways[k as usize].top[0],
            };
            line.rounds = rate * (line.slots.len() as f64 / nb as f64) * (UNIT as f64) < ROUNDS;
        }
        (self.lines, self.buckets) = (lines, buckets);
    }

    fn join(&self, parts: &[Part], shots: usize) -> Raw {
        let (p, want) = (&*self.p, self.want);
        let table = |on: bool, bits: usize| BitMat { data: Vec::new(), rows: if on { shots } else { 0 }, bits };
        let truth = want.truth.then(|| {
            let mut t = Truth { fault_ptr: vec![0; shots + 1], ..Truth::default() };
            for part in parts {
                let base = part.first as usize;
                for f in &part.faults {
                    t.fault_ptr[base + f[0] as usize + 1] += 1;
                    t.faults.push([f[1], f[2]]);
                }
                t.lost.extend(part.lost.iter().map(|&s| base as u32 + s));
                t.flips.extend(part.flips.iter().map(|f| [base as u32 + f[0], f[1]]));
            }
            for s in 0..shots {
                t.fault_ptr[s + 1] += t.fault_ptr[s];
            }
            let rows = shots * self.n_marks;
            t.fx = BitMat { data: cat(parts, |x| &x.mx), rows, bits: p.n_qubits as usize };
            t.fz = BitMat { data: cat(parts, |x| &x.mz), rows, bits: p.n_qubits as usize };
            t.states = cat(parts, |x| &x.states);
            t
        });
        let mut raw = Raw {
            records: table(want.records, self.bits.len()),
            detectors: table(want.detectors, p.n_detectors()),
            observables: table(want.observables, p.n_observables()),
            weights: if self.signed { parts.iter().flat_map(|x| x.weights.iter().copied()).collect() } else { Vec::new() },
            lost: BitMat { data: if self.lossy { cat(parts, |x| &x.lostrows) } else { Vec::new() }, rows: if self.lossy { shots } else { 0 }, bits: self.bits.len() },
            truth,
            redo: Vec::new(),
            redo_ptr: vec![0],
            redo_faults: Vec::new(),
        };
        for part in parts {
            let mut f = 0;
            for &s in &part.redo {
                while f < part.faults.len() && part.faults[f][0] < s {
                    f += 1;
                }
                while f < part.faults.len() && part.faults[f][0] == s {
                    raw.redo_faults.push([part.faults[f][1], part.faults[f][2]]);
                    f += 1;
                }
                raw.redo.push(part.first + s);
                raw.redo_ptr.push(raw.redo_faults.len() as u64);
            }
        }
        raw
    }
}

struct Part {
    first: u32,
    /// Truth: `[shot of the chunk, site, branch]`, by shot, each shot's in circuit order.
    faults: Vec<[u32; 3]>,
    lost: Vec<u32>,
    redo: Vec<u32>,
    /// Truth: `[shot of the chunk, record]` of every record flip, by shot.
    flips: Vec<[u32; 2]>,
    /// Truth: the fault-only frame and the chain states at every mark, shot-major.
    mx: Vec<u8>,
    mz: Vec<u8>,
    states: Vec<u8>,
    weights: Vec<f64>,
    lostrows: Vec<u8>,
    count: Vec<u32>,
    extra: Vec<u32>,
}

fn zero<T: Clone + Default>(v: &mut Vec<T>, n: usize) {
    v.clear();
    v.resize(n, T::default());
}

/// `zero` for planes (an array has no `Default` at every width).
fn planes<const W: usize>(v: &mut Vec<Plane<W>>, n: usize) {
    v.clear();
    v.resize(n, [0; W]);
}

/// Chain planes (`occ`, `low`) and shot masks are `sw` words each, end to end.
struct Run<'a, const W: usize> {
    plan: &'a Plan,
    shots: usize,
    first: usize,
    sw: usize,
    /// The Pauli between each shot and the reference, an X and a Z plane a qubit; where reset branches fired, projected on `cons`.
    f: Vec<Plane<W>>,
    /// Truth only: the frame from the fired faults alone, no kicks.
    t: Vec<Plane<W>>,
    par: Vec<Plane<W>>,
    meas: Vec<Plane<W>>,
    tmeas: Vec<Plane<W>>,
    /// Per unit (a word of the planes) its own streams and seed, so no block size moves a bit.
    noise: [Rng; W],
    coins: [Rng; W],
    seeds: [u64; W],
    coin: Plane<W>,
    /// Per line and unit, its next two strikes; the second drawn one ahead so the run's end test waits on no draw (0: not drawn).
    jumps: Vec<[[usize; 2]; W]>,
    /// Per line, the units (a bit each) it strikes at all this block; the others' places are stale.
    live: Vec<u64>,
    #[cfg(debug_assertions)]
    read: Vec<u32>,
    lcoin: Vec<[f64; 2]>,
    lcum: Vec<f64>,
    /// Per rate row (excess coin) and transition row, per unit: shots to pass before the next strike, carried across sites and steps.
    up: Vec<[usize; W]>,
    leave: Vec<[usize; W]>,
    /// Chains: state by `[chain * shots + shot]`, an occupancy plane per state, per chain the plane of shots at a lowest level.
    st: Vec<u8>,
    occ: Vec<u64>,
    low: Vec<u64>,
    /// Steady chains' moves `(chain, shot, from)` this chunk, and the size of the last chunk started (0: none).
    undo: Vec<(u32, u32, u8)>,
    warm: usize,
    /// The real shots of the last word.
    valid: Vec<u64>,
    // scratch
    mask: Vec<u64>,
    done: Vec<u64>,
    hits: Vec<u32>,
    moves: Vec<(u32, u8)>,
    rec: Plane<W>,
    seen: Vec<Plane<W>>,
    gather: Vec<Plane<W>>,
    // truth
    faults: Vec<[u32; 3]>,
    flips: Vec<[u32; 2]>,
    lost: Vec<u64>,
    redo: Vec<u64>,
    /// With `plan.peeks`: per qubit, the outcome its last M or MR met.
    last: Vec<Plane<W>>,
    /// With reset branches: what the shots know that the reference does not.
    cons: Cons,
    mx: Vec<u8>,
    mz: Vec<u8>,
    states: Vec<u8>,
    given: Given<'a>,
    /// Leakage (`leak.rs`): per qubit the shots it is out in; stay class by `[q * shots + s]`; per pair gate the shots whose way fired before it.
    lk: Vec<Plane<W>>,
    lclass: Vec<u8>,
    fresh: Vec<[u32; 2]>,
    /// Loss by `[q * shots + s]` (1 flagged, 2 unseen); armed ways `[op, shot, LEAK_*, class | modset << 8]`; weights; lost-record planes.
    lgone: Vec<u8>,
    armed: Vec<[u32; 4]>,
    wt: Vec<f64>,
    lostp: Vec<Plane<W>>,
    taken: Vec<[u32; 3]>,
    /// Common random numbers (`crn.rs`): a leaky shot's draws at an event are keyed from its unit's seed (`Run::event`).
    crn: bool,
    /// Per modset, the epoch it was read at and `Run::most`; `epoch` moves whenever a chain's state does.
    most: Vec<(u64, Most<W>)>,
    epoch: u64,
    cnt: Vec<u32>,
    cnt_at: Vec<u64>,
    over: Vec<f64>,
    tilt: f64,
    counted: bool,
    base: Vec<[f64; 2]>,
    count: Vec<u32>,
    extra: Vec<u32>,
}

/// `top`: the most a modset's multiplier is over the chunk; `rest`: over the shots outside `few`.
#[derive(Clone, Copy)]
struct Most<const W: usize> {
    top: f64,
    rest: f64,
    few: Plane<W>,
}

impl<'a, const W: usize> Run<'a, W> {
    fn new(plan: &'a Plan) -> Self {
        let (noise, coins) = ([Rng::new(0); W], [Rng::new(0); W]);
        Run {
            plan,
            shots: 0,
            first: 0,
            sw: 0,
            f: Vec::new(),
            t: Vec::new(),
            par: Vec::new(),
            meas: Vec::new(),
            tmeas: Vec::new(),
            noise,
            coins,
            seeds: [0; W],
            coin: [0; W],
            jumps: Vec::new(),
            live: Vec::new(),
            #[cfg(debug_assertions)]
            read: Vec::new(),
            lcoin: Vec::new(),
            lcum: Vec::new(),
            up: Vec::new(),
            leave: Vec::new(),
            st: Vec::new(),
            occ: Vec::new(),
            low: Vec::new(),
            undo: Vec::new(),
            warm: 0,
            valid: Vec::new(),
            mask: Vec::new(),
            done: Vec::new(),
            hits: Vec::new(),
            moves: Vec::new(),
            rec: [0; W],
            seen: Vec::new(),
            gather: Vec::new(),
            faults: Vec::new(),
            flips: Vec::new(),
            lost: Vec::new(),
            redo: Vec::new(),
            last: Vec::new(),
            cons: Cons::default(),
            mx: Vec::new(),
            mz: Vec::new(),
            states: Vec::new(),
            given: Given::default(),
            lk: Vec::new(),
            lclass: Vec::new(),
            fresh: Vec::new(),
            lgone: Vec::new(),
            armed: Vec::new(),
            wt: Vec::new(),
            lostp: Vec::new(),
            taken: Vec::new(),
            crn: false,
            most: Vec::new(),
            epoch: 1,
            cnt: Vec::new(),
            cnt_at: Vec::new(),
            over: Vec::new(),
            tilt: 1.0,
            counted: false,
            base: Vec::new(),
            count: Vec::new(),
            extra: Vec::new(),
        }
    }

    fn given(&mut self, given: Given<'a>) -> &mut Self {
        self.given = given;
        self
    }

    fn tilt(&mut self, tilt: Option<f64>) -> &mut Self {
        (self.tilt, self.counted) = (tilt.unwrap_or(1.0), tilt.is_some());
        self
    }

    fn start(&mut self, shots: usize, unit: usize, seed: u64) {
        let plan = self.plan;
        let p = &*plan.p;
        let (n, sw, nc) = (p.n_qubits as usize, shots.div_ceil(64), plan.chains.len());
        let truth = plan.want.truth;
        let marks = if truth { shots * plan.n_marks } else { 0 };
        (self.shots, self.first, self.sw) = (shots, unit * UNIT, sw);
        zero(&mut self.valid, sw);
        self.valid.fill(!0);
        if shots & 63 != 0 {
            self.valid[sw - 1] = (1u64 << (shots & 63)) - 1;
        }
        for u in 0..sw {
            let (coin, noise) = unit_seeds(seed, unit + u);
            (self.coins[u], self.noise[u], self.seeds[u]) = (Rng::new(coin), Rng::new(noise), noise);
        }
        self.crn = false;
        self.epoch += 1;
        if self.most.len() != plan.mods.len() {
            self.most = vec![(0, Most { top: 0.0, rest: 0.0, few: [0; W] }); plan.mods.len()];
        }
        if self.cnt_at.len() != nc {
            (self.cnt, self.cnt_at) = (vec![0; plan.n_occ], vec![0; nc]);
        }
        let noise = &mut self.noise;
        let mut firsts = |coin: [f64; 2]| -> [usize; W] { std::array::from_fn(|u| if u < sw { first(&mut noise[u], coin) } else { usize::MAX }) };
        self.base.clear();
        self.base.extend(plan.rates.iter().map(|r| tilted(r.base[0], self.tilt)));
        self.up.clear();
        self.up.extend(plan.rates.iter().map(|r| firsts(r.up)));
        self.leave.clear();
        self.leave.extend(plan.rows.iter().map(|&r| firsts(r)));
        planes(&mut self.f, 2 * n);
        planes(&mut self.t, if truth { 2 * n } else { 0 });
        planes(&mut self.par, plan.n_det + plan.n_obs);
        planes(&mut self.meas, if plan.want.records || plan.fed { plan.bits.len() } else { 0 });
        planes(&mut self.tmeas, if truth && plan.fed { plan.bits.len() } else { 0 });
        planes(&mut self.seen, plan.n_seen);
        self.coin = [0; W];
        // chains stay warm only across chunks of one size; a given state or another size starts them afresh
        let warm = self.warm == shots && self.given.chains.is_empty();
        if warm {
            while let Some((k, s, from)) = self.undo.pop() {
                self.set(k as usize, s as usize, from);
            }
            for (k, ch) in plan.chains.iter().enumerate().filter(|(_, ch)| !ch.steady) {
                if ch.of == NONE {
                    self.st[k * shots..(k + 1) * shots].fill(0);
                    self.occ[ch.occ * sw..(ch.occ + ch.k) * sw].fill(0);
                }
                self.low[k * sw..(k + 1) * sw].fill(0);
            }
        } else {
            zero(&mut self.st, nc * shots);
            zero(&mut self.occ, plan.n_occ * sw);
            zero(&mut self.low, nc * sw);
            self.undo.clear();
        }
        zero(&mut self.mask, sw);
        zero(&mut self.done, sw);
        zero(&mut self.over, shots);
        zero(&mut self.count, shots);
        zero(&mut self.extra, shots);
        zero(&mut self.lost, if truth { sw } else { 0 });
        if !plan.zs.is_empty() {
            self.cons.start(n, shots);
        }
        zero(&mut self.redo, if plan.cliff { sw } else { 0 });
        planes(&mut self.last, if plan.peeks { n } else { 0 });
        zero(&mut self.mx, marks * width(n));
        zero(&mut self.mz, marks * width(n));
        zero(&mut self.states, marks * nc);
        planes(&mut self.lk, if plan.leaky { n } else { 0 });
        zero(&mut self.lclass, if plan.leaky { n * shots } else { 0 });
        zero(&mut self.lgone, if plan.leaky { n * shots } else { 0 });
        self.wt.clear();
        self.wt.resize(if plan.signed { shots } else { 0 }, plan.w0);
        planes(&mut self.lostp, if plan.lossy { plan.bits.len() } else { 0 });
        self.armed.clear();
        self.fresh.clear();
        self.start_chains(warm);
        self.warm = shots;
    }

    /// Each line's first strike per unit: one unit exponential spent across the lines' summed hazards, so a line nothing strikes draws nothing.
    fn ahead(&mut self) {
        let plan = self.plan;
        let (shots, sw) = (self.shots, self.sw);
        let (mut lc, mut cum) = (std::mem::take(&mut self.lcoin), std::mem::take(&mut self.lcum));
        lc.clear();
        lc.extend(plan.lines.iter().map(|l| match l.coin {
            Coin::Base(ri) => self.base[ri as usize],
            Coin::Rec(row, dir) => coin(plan.rhi[row as usize][dir as usize]),
            Coin::Way(k) => plan.lways[k as usize].top,
        }));
        cum.clear();
        cum.push(0.0);
        for (line, &[rate, scale]) in plan.lines.iter().zip(&lc) {
            cum.push(cum[cum.len() - 1] + if rate > 0.0 && rate < 1.0 { (line.slots.len() * UNIT) as f64 / scale } else { 0.0 });
        }
        if self.jumps.len() != plan.lines.len() {
            self.jumps = vec![[[0; 2]; W]; plan.lines.len()];
        }
        let all = u64::MAX >> (64 - sw);
        #[cfg(debug_assertions)]
        zero(&mut self.read, plan.lines.len());
        self.live.clear();
        for (l, &[rate, _]) in lc.iter().enumerate() {
            // a certain coin: every shot, with no draw
            self.live.push(if rate >= 1.0 { all } else { 0 });
            if rate >= 1.0 {
                self.jumps[l].fill([0, 1]);
            }
        }
        let m = plan.lines.len();
        for u in 0..sw {
            // `f`: a whole unit's hazard over this one's
            let (n, mut rng) = ((shots - u * UNIT).min(UNIT), self.noise[u]);
            let (f, mut k) = (UNIT as f64 / n as f64, 0);
            let mut target = exp1(&mut rng) * f;
            loop {
                k = reach(&cum, k, target);
                if k == m {
                    break;
                }
                self.jumps[k][u] = [((target - cum[k]) / f * lc[k][1]) as usize, 0];
                self.live[k] |= 1 << u;
                k += 1;
                target = cum[k] + exp1(&mut rng) * f;
            }
            self.noise[u] = rng;
        }
        (self.lcoin, self.lcum) = (lc, cum);
    }

    #[inline(always)]
    fn due(&mut self, b: usize) -> u64 {
        let [l, _lo, hi] = self.plan.buckets[b].map(|x| x as usize);
        #[cfg(debug_assertions)]
        {
            debug_assert!(_lo as u32 >= self.read[l], "line {l}: a bucket read out of order");
            self.read[l] = hi as u32;
        }
        let live = self.live[l];
        if live == 0 {
            return 0;
        }
        let (st, mut units) = (&self.jumps[l], 0u64);
        for (u, x) in st.iter().enumerate() {
            units |= ((x[0] < hi * UNIT) as u64) << u;
        }
        // the last unit may be short
        let last = self.sw - 1;
        let short = st[last][0] < hi * ((self.shots - last * UNIT).min(UNIT));
        (units & !(1 << last) | (short as u64) << last) & live
    }

    /// `hit(run, tag, shot)` at every strike of bucket `b`, unit by unit, each in order.
    #[inline]
    fn strikes(&mut self, b: u32, mut hit: impl FnMut(&mut Self, u32, usize)) {
        let plan = self.plan;
        let [l, _, hi] = plan.buckets[b as usize].map(|x| x as usize);
        let (line, scale) = (&plan.lines[l], self.lcoin[l][1]);
        let mut units = self.due(b as usize);
        while units != 0 {
            let u = units.trailing_zeros() as usize;
            units &= units - 1;
            let (n, [mut a, mut next]) = ((self.shots - u * UNIT).min(UNIT), self.jumps[l][u]);
            if next == 0 {
                next = a.saturating_add(gap(&mut self.noise[u], scale)).saturating_add(1);
            }
            while a < hi * n {
                let (i, s) = if n == UNIT { (a / UNIT, a % UNIT) } else { (a / n, a % n) };
                hit(self, line.slots[i][1], u * UNIT + s);
                (a, next) = (next, next.saturating_add(gap(&mut self.noise[u], scale)).saturating_add(1));
            }
            self.jumps[l][u] = [a, next];
        }
    }

    fn start_chains(&mut self, warm: bool) {
        let (plan, sw, shots) = (self.plan, self.sw, self.shots);
        for (k, ch) in plan.chains.iter().enumerate().filter(|(_, ch)| !(warm && ch.steady)) {
            let top = if ch.of == NONE { ch.top } else { plan.chains[ch.of as usize].top };
            if ch.of == NONE {
                self.st[k * shots..(k + 1) * shots].fill(top as u8);
                self.occ[(ch.occ + top) * sw..(ch.occ + top + 1) * sw].copy_from_slice(&self.valid);
            }
            if plan.p.spec_level[ch.lvl + top] == ch.floor {
                self.low[k * sw..(k + 1) * sw].copy_from_slice(&self.valid);
            }
        }
        let given = self.given;
        for (k, ch) in plan.chains.iter().enumerate().filter(|(_, ch)| ch.of == NONE && !ch.fresh && !(warm && ch.steady)) {
            if let Some(j) = given.chains.iter().position(|&c| c as usize == k) {
                let n = given.chains.len();
                for s in 0..shots {
                    let to = given.states[s * n + j];
                    if to as usize != ch.top {
                        self.put(k, s, to);
                    }
                }
                continue;
            }
            let (init, top) = (&plan.p.spec_init[ch.lvl..ch.lvl + ch.k], ch.top);
            let mut skip: [usize; W] = std::array::from_fn(|u| if u < sw { first(&mut self.noise[u], ch.rest) } else { usize::MAX });
            self.hits.clear();
            pick(&self.valid, ch.rest[1], &mut skip, &mut self.noise, &mut self.hits);
            for i in 0..self.hits.len() {
                let s = self.hits[i] as usize;
                let to = other(&mut self.noise[s >> 6], init, top, ch.rest[0]);
                self.put(k, s, to);
            }
        }
    }

    /// `k` is not a view (`Program::check`).
    fn put(&mut self, k: usize, s: usize, to: u8) {
        if self.plan.chains[k].steady {
            self.undo.push((k as u32, s as u32, self.st[k * self.shots + s]));
        }
        self.set(k, s, to);
    }

    /// Also sets `k`'s views, each with its own plane of the shots at its lowest level.
    fn set(&mut self, k: usize, s: usize, to: u8) {
        let (plan, sw) = (self.plan, self.sw);
        let ch = &plan.chains[k];
        let (w, bit) = (s >> 6, 1u64 << (s & 63));
        let from = std::mem::replace(&mut self.st[k * self.shots + s], to);
        self.epoch += 1;
        self.occ[(ch.occ + from as usize) * sw + w] &= !bit;
        self.occ[(ch.occ + to as usize) * sw + w] |= bit;
        let (i, b) = (to as usize >> 6, 1u64 << (to & 63));
        for v in std::iter::once(k).chain(ch.views.iter().map(|&v| v as usize)) {
            let low = &mut self.low[v * sw + w];
            *low = if plan.chains[v].floors[i] & b != 0 { *low | bit } else { *low & !bit };
        }
    }

    #[inline]
    fn state(&self, k: usize, s: usize) -> usize {
        let of = self.plan.chains[k].of;
        self.st[if of == NONE { k } else { of as usize } * self.shots + s] as usize
    }

    /// Thinning: a candidate drawn at `rhi` is kept with min(p M, 1) / top where a chain moves the row.
    #[inline]
    fn kept(&mut self, i: usize, dir: usize, s: usize) -> bool {
        let p = &*self.plan.p;
        match p.rec_modset_dir(i, dir) {
            None => true,
            Some(m) => {
                self.noise[s >> 6].next_f64() * self.plan.rhi[i][dir] < (p.rec_row(i)[dir] * self.multiplier(m, s)).min(1.0)
            }
        }
    }

    fn multiplier(&self, modset: usize, s: usize) -> f64 {
        let (plan, shots) = (self.plan, self.shots);
        plan.fac_at[plan.p.modset(modset)]
            .iter()
            .map(|&[k, at]| plan.fac[at + self.st[k * shots + s] as usize])
            .product()
    }

    /// An upper bound on `multiplier(modset, s)` over the chunk (None: none), to draw coins up to instead of `Mod::hi`.
    fn most(&mut self, modset: usize) -> Option<Most<W>> {
        if self.plan.mods[modset].neg {
            return None;
        }
        if self.most[modset].0 == self.epoch {
            return Some(self.most[modset].1);
        }
        let (plan, sw) = (self.plan, self.sw);
        let p = &*plan.p;
        let factor = |c: usize, level: f64| 1.0 + p.mod_gain[c] * (level - 1.0);
        let (mut dense, mut floor, mut few) = (1.0, 1.0, Vec::new());
        let mut union = [0u64; W];
        for c in p.modset(modset) {
            let (k, ch) = (p.mod_chain[c] as usize, &plan.chains[p.mod_chain[c] as usize]);
            let b = if ch.of == NONE { k } else { ch.of as usize };
            if self.cnt_at[b] != self.epoch {
                for i in ch.occ..ch.occ + ch.k {
                    self.cnt[i] = self.occ[i * sw..(i + 1) * sw].iter().map(|x| x.count_ones()).sum();
                }
                self.cnt_at[b] = self.epoch;
            }
            let cnt = &self.cnt[ch.occ..ch.occ + ch.k];
            let up: u32 = (0..ch.k).filter(|&i| ch.floors[i >> 6] >> (i & 63) & 1 == 0).map(|i| cnt[i]).sum();
            if up as usize <= FEW {
                floor *= factor(c, ch.floor);
                for (w, u) in union.iter_mut().enumerate().take(sw) {
                    *u |= !self.low[k * sw + w] & self.valid[w];
                }
                few.push(c);
            } else {
                let fac = &plan.fac[plan.fac_at[c][1]..plan.fac_at[c][1] + ch.k];
                dense *= (0..ch.k).filter(|&i| cnt[i] != 0).map(|i| fac[i]).fold(0.0, f64::max);
            }
        }
        let mut top = if union[..sw].iter().zip(&self.valid).all(|(u, v)| u == v) { 0.0 } else { floor };
        let level = |run: &Self, c: usize, s: usize| p.spec_level[plan.chains[p.mod_chain[c] as usize].lvl + run.state(p.mod_chain[c] as usize, s)];
        let bits = |word: u64, w: usize| (0..word.count_ones()).scan(word, move |b, _| {
            let s = w * 64 + b.trailing_zeros() as usize;
            *b &= *b - 1;
            Some(s)
        });
        if floor > 0.0 {
            // per shot: floor times the product of factor / lowest factor
            for (w, &word) in union.iter().enumerate().take(sw) {
                bits(word, w).for_each(|s| self.over[s] = 1.0);
            }
            for &c in &few {
                let (k, lo) = (p.mod_chain[c] as usize, factor(c, plan.chains[p.mod_chain[c] as usize].floor));
                for w in 0..sw {
                    for s in bits(!self.low[k * sw + w] & self.valid[w], w) {
                        self.over[s] *= factor(c, level(self, c, s)) / lo;
                    }
                }
            }
            for (w, &word) in union.iter().enumerate().take(sw) {
                top = bits(word, w).fold(top, |t, s| f64::max(t, floor * self.over[s]));
            }
        } else {
            // a lowest factor of 0: each shot's product as it is
            for (w, &word) in union.iter().enumerate().take(sw) {
                for s in bits(word, w) {
                    top = f64::max(top, few.iter().map(|&c| factor(c, level(self, c, s))).product());
                }
            }
        }
        // products in another order than `multiplier`'s: a hair over, for their rounding
        let out = Most { top: dense * top * (1.0 + 1e-12), rest: dense * floor * (1.0 + 1e-12), few: union };
        self.most[modset] = (self.epoch, out);
        Some(out)
    }

    fn run(&mut self, shots: usize, unit: usize, seed: u64, out: [&mut [u8]; 3]) -> Part {
        self.start(shots, unit, seed);
        self.ahead();
        let plan = self.plan;
        let truth = plan.want.truth;
        for op in &plan.ops {
            match op {
                &Op::Xor(first, count) => {
                    let pairs = &plan.xors[first as usize..(first + count) as usize];
                    xors(&mut self.f, pairs);
                    if truth {
                        xors(&mut self.t, pairs);
                    }
                }
                &Op::Cond { x, z, slot } => {
                    for plane in [x, z].into_iter().filter(|&plane| plane != NONE) {
                        xor(&mut self.f[plane as usize], &self.meas[slot as usize]);
                        if truth {
                            xor(&mut self.t[plane as usize], &self.tmeas[slot as usize]);
                        }
                    }
                }
                &Op::Meas(m) => {
                    self.measure(&plan.meas[m as usize]);
                }
                Op::Noise(o) => self.site(o),
                &Op::Flush(k) => self.flush(k as usize),
                &Op::Step(first, count, mat) => self.step(first as usize, count as usize, mat as usize),
                &Op::Mark(m) => self.mark(m as usize),
                &Op::Peek { chain, bit, qubit } => self.peek(chain as usize, bit, qubit as usize),
                &Op::LWay(k) => self.way(k as usize),
                &Op::LPre(g) => self.pre(g as usize),
                &Op::LPost(g) => self.post(g as usize),
            }
        }
        self.finish(out)
    }

    /// -> the shots its qubit is out in, those flagged lost, and those a way in here took out.
    fn measure(&mut self, m: &Meas) -> [Plane<W>; 3] {
        let (plan, truth) = (self.plan, self.plan.want.truth);
        let (x, z) = (m.x as usize, m.z as usize);
        if m.kick != NONE {
            // a random outcome: the stabiliser it anticommuted with, times a fresh coin per shot
            for (c, coins) in self.coin[..self.sw].iter_mut().zip(&mut self.coins) {
                *c = coins.next_u64();
            }
            if self.cons.live != 0 {
                self.look(m);
            }
            for &k in &plan.kicks[m.kick as usize] {
                xor(&mut self.f[k as usize], &self.coin);
            }
            if self.cons.live != 0 {
                self.cons.turn(plan.zs.z(m.row), m.pivot, m.out, &self.coin);
            }
        } else if self.cons.live != 0 {
            self.look(m);
        }
        let mut taken = std::mem::take(&mut self.taken);
        let (out, read, flag) = if plan.leaky { self.reads(m.q as usize, m.code, m.pos, &mut taken) } else { ([0; W], [0; W], [0; W]) };
        let one = if m.one { !0 } else { 0 };
        let mut met = [0; W];
        for w in 0..W {
            met[w] = self.f[x][w] ^ one;
        }
        if m.see != NONE {
            // the outcome before any record flip: the frame's X part against the reference; a leaked qubit's coin, 0 where flagged lost
            for w in 0..W {
                self.seen[m.see as usize][w] = (met[w] & !out[w]) | (read[w] & out[w] & !flag[w]);
            }
        }
        if m.keep != NONE {
            let one = if m.one { !0 } else { 0 };
            for (l, &f) in self.last[m.keep as usize].iter_mut().zip(&self.f[x]) {
                *l = f ^ one;
            }
        }
        if m.slot != NONE {
            self.rec = self.f[x];
            if m.readout != 0 {
                let row = m.readout as usize - 1;
                for dir in 0..2 {
                    self.strikes(m.rb[dir], |run, _, s| {
                        let (w, bit) = (s >> 6, 1u64 << (s & 63));
                        if ((run.f[x][w] & bit != 0) != m.one) as usize == dir && run.kept(row, dir, s) {
                            run.rec[w] ^= bit;
                            if truth {
                                run.flips.push([s as u32, m.slot]);
                            }
                        }
                    });
                }
            }
            // a leaked qubit's record is its coin, a flagged one reads 0, no readout flip on top
            for w in 0..W {
                let (take, val) = (out[w] | flag[w], read[w] & !flag[w]);
                self.rec[w] = (self.rec[w] & !take) | ((val ^ one) & take);
            }
            for &to in &plan.feeds[m.feed[0] as usize..(m.feed[0] + m.feed[1]) as usize] {
                xor(&mut self.par[to as usize], &self.rec);
            }
            if plan.want.records || m.fed {
                self.meas[m.slot as usize] = self.rec;
            }
            if truth && m.fed {
                for w in 0..W {
                    self.tmeas[m.slot as usize][w] = self.t[x][w] ^ self.rec[w] ^ self.f[x][w];
                }
            }
        }
        if plan.lossy && m.rec != NONE {
            self.lostp[m.rec as usize] = flag;
        }
        let fresh = if taken.is_empty() { [0; W] } else { self.measured(m.q as usize, m.code, m.pos, &met, &taken) };
        self.taken = taken;
        if plan.leaky && m.code == M && !plan.p.leak_mclear.is_empty() {
            self.mclears(m.q as usize, &out, &met, x, m.pos);
        }
        if m.clear {
            let mut up = [0; W];
            if m.fail != 0 {
                let row = m.fail as usize - 1;
                for dir in 0..2 {
                    self.strikes(m.fb[dir], |run, _, s| {
                        let (w, bit) = (s >> 6, 1u64 << (s & 63));
                        if ((run.f[x][w] & bit != 0) != m.one) as usize == dir && run.kept(plan.p.readouts.len() + row, dir, s) {
                            up[w] |= bit;
                        }
                    });
                }
            }
            // a leaked qubit's reset does not fail by state: it brings it back (`reset_clear`)
            for w in 0..W {
                up[w] &= !(out[w] | fresh[w]);
            }
            (self.f[x], self.f[z]) = (up, [0; W]);
            if plan.leaky {
                self.clears(m.q as usize, &out, false, (m.pos as u64) << 2 | 2);
            }
            if truth {
                // an X no site names: the shot's faults are not its whole story
                (self.t[x], self.t[z]) = (up, [0; W]);
                for (l, u) in self.lost.iter_mut().zip(&up) {
                    *l |= u;
                }
            }
        }
        if m.cross[1] != 0 {
            self.cross(m);
        }
        [out, flag, fresh]
    }

    fn cross(&mut self, m: &Meas) {
        let (plan, truth) = (self.plan, self.plan.want.truth);
        for c in plan.cross.iter().skip(m.cross[0] as usize).take(m.cross[1] as usize) {
            let mut flip = [0u64; W];
            for dir in 0..2 {
                self.strikes(c.b[dir], |run, _, s| {
                    let (w, bit) = (s >> 6, 1u64 << (s & 63));
                    if (run.seen[c.see as usize][w] & bit != 0) as usize == dir && run.kept(plan.p.readouts.len() + plan.p.resets.len() + c.row as usize, dir, s) {
                        flip[w] ^= bit;
                        if truth {
                            run.flips.push([s as u32, c.a]);
                        }
                    }
                });
            }
            for &to in &plan.feeds[c.feed[0] as usize..(c.feed[0] + c.feed[1]) as usize] {
                xor(&mut self.par[to as usize], &flip);
            }
            if c.keep {
                xor(&mut self.meas[c.a as usize], &flip);
            }
            if c.tkeep {
                xor(&mut self.tmeas[c.a as usize], &flip);
            }
        }
    }

    /// Under constraints: an anticommuting one ends; where they fix what the shot reads and the reference draws a coin, the shot takes theirs.
    fn look(&mut self, m: &Meas) {
        let z = self.plan.zs.z(m.row);
        self.cons.touched(z, (m.pivot != NONE).then_some(m.pivot), &mut self.hits);
        for i in 0..self.hits.len() {
            let s = self.hits[i] as usize;
            if let Verdict::Forced(one) = self.cons.meet(s, z, true) {
                let (w, bit) = (s >> 6, 1u64 << (s & 63));
                self.coin[w] = (self.coin[w] & !bit) | if one != m.out { bit } else { 0 };
            }
        }
    }

    /// A fault with probability f * M (M = 1 without chains): base f * lo on every shot, then on raised shots
    /// an independent coin of rate f (M - lo) / (1 - f * lo), thinned from its value at M = hi.
    // Raised shots are gathered per site, a pass per chain; a plane per modset would pay if wide couplings get slow.
    #[inline]
    fn site(&mut self, o: &Site) {
        let plan = self.plan;
        let (ri, sw) = (o.rate as usize, self.sw);
        let r = &plan.rates[ri];
        let mut any = false;
        if r.span > 0.0 {
            self.mask.fill(0);
            for c in plan.p.modset(r.modset as usize).filter(|&c| plan.p.mod_gain[c] > 0.0) {
                let k = plan.p.mod_chain[c] as usize * sw;
                for (u, &l) in self.mask.iter_mut().zip(&self.low[k..k + sw]) {
                    *u |= !l;
                }
            }
            self.mask[sw - 1] &= self.valid[sw - 1];
            self.hits.clear();
            pick(&self.mask, r.up[1], &mut self.up[ri], &mut self.noise, &mut self.hits);
            for i in 0..self.hits.len() {
                let s = self.hits[i] as usize;
                if self.noise[s >> 6].next_f64() * r.span < self.multiplier(r.modset as usize, s).min(r.cap) - r.lo {
                    self.done[s >> 6] |= 1u64 << (s & 63);
                    any = true;
                    self.extra[s] += 1;
                    self.fire(s, o, r);
                }
            }
        }
        self.strikes(o.bucket, |run, _, s| {
            run.count[s] += 1;
            if !any || (run.done[s >> 6] >> (s & 63)) & 1 == 0 {
                run.fire(s, o, r);
            }
        });
        if any {
            self.done.fill(0);
        }
    }

    fn flush(&mut self, k: usize) {
        let plan = self.plan;
        let keep = plan.want.truth || plan.cliff;
        for e in plan.flush_ptr[k] as usize..plan.flush_ptr[k + 1] as usize {
            let r = &plan.rates[plan.flush[e][0] as usize];
            let t = &plan.tables[r.table as usize];
            let sites = &plan.batch[r.first as usize..];
            // `strikes` inlined, so the stream and a dense line's jump stay in registers through a unit's run
            let bk = plan.flush_bucket[e] as usize;
            let [l, _, hi] = plan.buckets[bk].map(|x| x as usize);
            let (line, scale) = (&plan.lines[l], self.lcoin[l][1]);
            let mut units = self.due(bk);
            if line.rounds {
                // few strikes a unit: draw a strike of each due unit in turn, so one branch ends a round, not each unit's run
                while units != 0 {
                    let mut round = units;
                    while round != 0 {
                        let u = round.trailing_zeros() as usize;
                        round &= round - 1;
                        let (n, [a, mut next], mut rng) = ((self.shots - u * UNIT).min(UNIT), self.jumps[l][u], self.noise[u]);
                        if next == 0 {
                            next = a.saturating_add(gap(&mut rng, scale)).saturating_add(1);
                        }
                        let (i, s) = if n == UNIT { (a / UNIT, a % UNIT) } else { (a / n, a % n) };
                        let site = if line.plain { i } else { line.slots[i][1] as usize };
                        self.flushed(&mut rng, t, &sites[site], u * UNIT + s, keep);
                        let after = next.saturating_add(gap(&mut rng, scale)).saturating_add(1);
                        (self.jumps[l][u], self.noise[u]) = ([next, after], rng);
                        units &= !(((next >= hi * n) as u64) << u);
                    }
                }
                continue;
            }
            while units != 0 {
                let u = units.trailing_zeros() as usize;
                units &= units - 1;
                let (n, [mut a, mut next], mut rng) = ((self.shots - u * UNIT).min(UNIT), self.jumps[l][u], self.noise[u]);
                if next == 0 {
                    next = a.saturating_add(gap(&mut rng, scale)).saturating_add(1);
                }
                while a < hi * n {
                    // a whole unit divides by a constant
                    let (i, s) = if n == UNIT { (a / UNIT, a % UNIT) } else { (a / n, a % n) };
                    let site = if line.plain { i } else { line.slots[i][1] as usize };
                    self.flushed(&mut rng, t, &sites[site], u * UNIT + s, keep);
                    (a, next) = (next, next.saturating_add(gap(&mut rng, scale)).saturating_add(1));
                }
                (self.jumps[l][u], self.noise[u]) = ([a, next], rng);
            }
        }
    }

    #[inline(always)]
    fn flushed(&mut self, rng: &mut Rng, t: &Table, o: &Site, s: usize, keep: bool) {
        let plan = self.plan;
        let b = t.draw(&plan.cum[t.first..t.first + t.n], rng);
        self.pauli(o, s, plan.hits[t.first + b]);
        if t.signed && plan.turn[t.first + b] {
            self.wt[s] = -self.wt[s];
        }
        self.count[s] += 1;
        if keep {
            self.faults.push([s as u32, o.site, b as u32]);
            if t.signed && plan.want.truth {
                self.lost[s >> 6] |= 1u64 << (s & 63);
            }
        }
    }

    #[inline(always)]
    fn pauli(&mut self, o: &Site, s: usize, masks: [u64; 4]) {
        let (w, bit) = (s >> 6, 1u64 << (s & 63));
        for (&plane, mask) in o.pl.iter().zip(masks) {
            self.f[plane as usize][w] ^= bit & mask;
        }
        if self.plan.want.truth {
            for (&plane, mask) in o.pl.iter().zip(masks) {
                self.t[plane as usize][w] ^= bit & mask;
            }
        }
    }

    #[inline]
    fn fire(&mut self, s: usize, o: &Site, r: &Rate) {
        let plan = self.plan;
        let (t, truth) = (&plan.tables[r.table as usize], plan.want.truth);
        let b = t.draw(&plan.cum[t.first..t.first + t.n], &mut self.noise[s >> 6]);
        if plan.turn[t.first + b] {
            self.wt[s] = -self.wt[s];
        }
        if truth && t.signed {
            self.lost[s >> 6] |= 1u64 << (s & 63);
        }
        if t.plain {
            self.pauli(o, s, plan.hits[t.first + b]);
        } else {
            self.fire_reset(s >> 6, 1u64 << (s & 63), t.first + b, o);
        }
        if truth || plan.cliff {
            self.faults.push([s as u32, o.site, b as u32]);
        }
        if r.modset != NONE {
            let [k, to] = plan.mods[r.modset as usize].fire;
            if k != NONE {
                // to NONE: the state is 1 + the branch that fired
                self.put(k as usize, s, if to == NONE { b as u8 + 1 } else { to as u8 });
            }
        }
    }

    fn fire_reset(&mut self, w: usize, bit: u64, b: usize, o: &Site) {
        let plan = self.plan;
        let truth = plan.want.truth;
        for op in plan.p.branch(b) {
            let (px, pz) = (o.pl[2 * (op[1] as usize & 1)] as usize, o.pl[2 * (op[1] as usize & 1) + 1] as usize);
            let g = op[0] as u8;
            let (mut x, mut z) = (g == OP_X || g == OP_Y, g == OP_Z || g == OP_Y);
            if !matches!(g, OP_X | OP_Y | OP_Z | OP_RESET) {
                // a failing gate: CZ = Z_t^z_c and CX = X_t^z_c are Paulis where the shot holds the control's Z fixed;
                // else, and for any other Clifford, the shot is replayed
                if truth {
                    self.lost[w] |= bit;
                }
                let s = op[1] as usize & 1;
                let pairs: &[[usize; 2]] = match g {
                    OP_CZ => &[[1 - s, s], [s, 1 - s]],
                    OP_CX => &[[s, 1 - s]],
                    _ => &[],
                };
                let shot = w * 64 + bit.trailing_zeros() as usize;
                let held = pairs.iter().find_map(|&[c, t]| {
                    let here = (o.z[c] != NONE).then(|| plan.zs.z(o.z[c])).filter(|h| h.b.is_empty() && self.cons.quiet(shot, *h))?;
                    Some((t, (self.f[o.pl[2 * c] as usize][w] & bit != 0) != (here.e & 2 != 0)))
                });
                match held {
                    Some((t, true)) => {
                        let plane = o.pl[2 * t + (g == OP_CZ) as usize] as usize;
                        self.f[plane][w] ^= bit;
                        if truth {
                            self.t[plane][w] ^= bit;
                        }
                    }
                    Some((_, false)) => {}
                    None => self.redo[w] |= bit,
                }
                continue;
            }
            if g == OP_RESET {
                // the reset reads the reference's fixed `<Z>`, the value the shot's constraints give, or a coin
                let (s, here) = (w * 64 + bit.trailing_zeros() as usize, plan.zs.z(o.z[op[1] as usize]));
                let read = if self.cons.holds(s) {
                    self.cons.meet(s, here, false)
                } else if here.b.is_empty() {
                    Verdict::Fixed
                } else {
                    Verdict::Free
                };
                let flipped = self.f[px][w] & bit != 0;
                match read {
                    // X on the shots whose frame makes Z read 1
                    Verdict::Fixed => x = flipped != (here.e & 2 != 0),
                    Verdict::Forced(one) => x = flipped != one,
                    // a uniform X (what it read) and a uniform Z; the shot knows Z from here on
                    Verdict::Free => {
                        let r = self.noise[w].next_u64();
                        (x, z) = (r >> 63 == 1, (r >> 62) & 1 == 1);
                        self.cons.add(s, here, flipped != x);
                    }
                }
                if truth {
                    self.lost[w] |= bit;
                }
                if plan.leaky {
                    let mut one = [0; W];
                    one[w] = bit & self.lk[o.q[op[1] as usize & 1] as usize][w];
                    self.clears(o.q[op[1] as usize & 1] as usize, &one, true, 0);
                }
            }
            if x {
                self.f[px][w] ^= bit;
            }
            if z {
                self.f[pz][w] ^= bit;
            }
            if truth && g == OP_RESET {
                // the truth frame is the fired Paulis; a reset clears its qubit, as on the shot path
                self.t[px][w] &= !bit;
                self.t[pz][w] &= !bit;
            } else if truth {
                if x {
                    self.t[px][w] ^= bit;
                }
                if z {
                    self.t[pz][w] ^= bit;
                }
            }
        }
    }

    // Leavers move one shot at a time; a word at a time would pay where a state loses over about one shot in eight per step.
    fn step(&mut self, first: usize, count: usize, mat: usize) {
        let (plan, sw) = (self.plan, self.sw);
        let p = &*plan.p;
        let t = &p.mats[p.mat_ptr[mat] as usize..p.mat_ptr[mat + 1] as usize];
        let r0 = plan.row0[mat];
        for k in first..first + count {
            let ch = &plan.chains[k];
            if ch.k < 2 {
                continue;
            }
            // all leavers are drawn from the states before the step, then moved
            self.moves.clear();
            for (i, row) in t.chunks_exact(ch.k).enumerate() {
                let [out, scale] = plan.rows[r0 + i];
                self.hits.clear();
                pick(&self.occ[(ch.occ + i) * sw..(ch.occ + i + 1) * sw], scale, &mut self.leave[r0 + i], &mut self.noise, &mut self.hits);
                for &s in &self.hits {
                    self.moves.push((s, other(&mut self.noise[s as usize >> 6], row, i, out)));
                }
            }
            for i in 0..self.moves.len() {
                let (s, to) = self.moves[i];
                self.put(k, s as usize, to);
            }
        }
    }

    fn peek(&mut self, k: usize, bit: u32, q: usize) {
        let (sw, shots, m) = (self.sw, self.shots, 1usize << bit);
        let (occ, n) = (self.plan.chains[k].occ, self.plan.chains[k].k);
        let met = self.last[q];
        for w in 0..sw {
            let mut moved = (0..n).fold(0u64, |acc, s| acc | (self.occ[(occ + s) * sw + w] & if s & m != 0 { !met[w] } else { met[w] }));
            moved &= self.valid[w];
            while moved != 0 {
                let s = (w << 6) | moved.trailing_zeros() as usize;
                self.put(k, s, self.st[k * shots + s] ^ m as u8);
                moved &= moved - 1;
            }
        }
    }

    fn mark(&mut self, m: usize) {
        let (n, nm, nc, shots) = (self.plan.p.n_qubits as usize, self.plan.n_marks, self.plan.chains.len(), self.shots);
        let names = &self.plan.marks[m * 2 * n..(m + 1) * 2 * n];
        for (half, out) in [(&names[..n], &mut self.mx), (&names[n..], &mut self.mz)] {
            self.gather.clear();
            self.gather.extend(half.iter().map(|&plane| self.t[plane as usize]));
            pack(&self.gather, shots, out, nm, m, None);
        }
        for k in 0..nc {
            for s in 0..shots {
                self.states[(s * nm + m) * nc + k] = self.state(k, s) as u8;
            }
        }
    }

    fn finish(&mut self, [det, obs, rec]: [&mut [u8]; 3]) -> Part {
        let (plan, shots) = (self.plan, self.shots);
        let (dets, obss) = self.par.split_at(plan.n_det);
        if !det.is_empty() {
            pack(dets, shots, det, 1, 0, None);
        }
        if !obs.is_empty() {
            pack(obss, shots, obs, 1, 0, None);
        }
        if !rec.is_empty() {
            pack(&self.meas, shots, rec, 1, 0, Some(&plan.bits));
        }
        // a shot's faults in circuit order and flips in record order: waiting sites log row by row and crosstalk flips come late
        self.faults.sort_unstable_by_key(|f| (f[0], f[1]));
        self.flips.sort_unstable();
        let (lost, redo) = (ones(&self.lost).collect(), ones(&self.redo).collect());
        let mut lostrows = Vec::new();
        if plan.lossy {
            lostrows = vec![0u8; shots * width(plan.bits.len())];
            pack(&self.lostp, shots, &mut lostrows, 1, 0, None);
        }
        use std::mem::take;
        Part { first: self.first as u32, faults: take(&mut self.faults), lost, redo, flips: take(&mut self.flips), mx: take(&mut self.mx), mz: take(&mut self.mz), states: take(&mut self.states), weights: take(&mut self.wt), lostrows, count: if self.counted { take(&mut self.count) } else { Vec::new() }, extra: if self.counted { take(&mut self.extra) } else { Vec::new() } }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use qliff_core::program::{op, MR};
    use qliff_core::tableau::{ColTableau, OP_SWAP};

    const SEED: u64 = 0xBEEF;
    const SHOTS: usize = 100_000;
    const ALL: Want = Want { records: true, detectors: true, observables: true, truth: false };
    const DETS: Want = Want { records: false, detectors: true, observables: true, truth: false };
    const TRUTH: Want = Want { records: false, detectors: true, observables: true, truth: true };
    const X: [u32; 2] = [OP_X as u32, 0];
    const Y: [u32; 2] = [OP_Y as u32, 0];
    const Z: [u32; 2] = [OP_Z as u32, 0];
    const RESET: [u32; 2] = [OP_RESET as u32, 0];

    fn g(c: u8, a: u32, b: u32) -> [u32; 4] {
        op(K_GATE, c as u32, a, b, 0)
    }

    fn when(c: u8, q: u32, record: u32) -> [u32; 4] {
        op(K_GATE, c as u32, q, NONE, 1 + record)
    }

    fn m(c: u32, q: u32, readout: u32) -> [u32; 4] {
        op(K_MEAS, c, q, readout, 0)
    }

    fn site(a: u32, b: u32, table: u32) -> [u32; 4] {
        op(K_NOISE, 0, a, b, table)
    }

    /// Every record is its own detector: an event means the record is not the noiseless one.
    fn program(n: u32, ops: Vec<[u32; 4]>, tables: &[&[(f64, &[[u32; 2]])]]) -> Program {
        let mut p = Program { n_qubits: n, ops, table_ptr: vec![0], branch_ptr: vec![0], obs_ptr: vec![0], ..Program::default() };
        for t in tables {
            for (w, branch) in t.iter() {
                p.branch_w.push(*w);
                p.branch_ops.extend_from_slice(branch);
                p.branch_ptr.push(p.branch_ops.len() as u32);
            }
            p.table_ptr.push(p.branch_w.len() as u32);
        }
        let records = p.n_records() as u32;
        p.det_ptr = (0..=records).collect();
        p.det_rec = (0..records).collect();
        p
    }

    fn couple(p: &mut Program, levels: &[f64], init: &[f64], gain: f64) {
        p.chain_spec = vec![0];
        p.spec_ptr = vec![0, levels.len() as u32];
        p.spec_level = levels.to_vec();
        p.spec_init = init.to_vec();
        p.site_mod = vec![0; p.n_sites()];
        p.site_mod[0] = 1;
        p.mod_ptr = vec![0, 1];
        p.mod_chain = vec![0];
        p.mod_gain = vec![gain];
    }

    fn run(p: &Program, shots: usize, want: Want) -> Raw {
        p.check().unwrap();
        sample(p, shots, SEED, want).unwrap()
    }

    fn rate(t: &BitMat, j: usize) -> f64 {
        (0..t.rows).filter(|&r| t.get(r, j)).count() as f64 / t.rows as f64
    }

    fn near(got: f64, want: f64, what: &str) {
        let sd = (want * (1.0 - want) / SHOTS as f64).sqrt();
        assert!((got - want).abs() <= 5.0 * sd + 1e-12, "{what}: {got} is not {want}");
    }

    // M takes the union-find reference, MR the tableau one; the seed-0 noiseless shot reads 111.
    #[test]
    fn ghz_records_agree() {
        for read in [M, MR] {
            let ops = vec![g(OP_H, 0, NONE), g(OP_CX, 0, 1), g(OP_CX, 0, 2), m(read, 0, 0), m(read, 1, 0), m(read, 2, 0)];
            let p = program(3, ops, &[]);
            let raw = run(&p, SHOTS, ALL);
            let r = &raw.records;
            assert_eq!((r.rows, r.bits), (SHOTS, 3));
            assert!((0..SHOTS).all(|s| r.get(s, 0) == r.get(s, 1) && r.get(s, 1) == r.get(s, 2)), "read {read}");
            near(rate(r, 0), 0.5, "GHZ marginal");
            assert_eq!(seed0(&p), [true; 3], "the seed-0 shot's first coin is 1");
            assert!((0..SHOTS).all(|s| (0..3).all(|j| raw.detectors.get(s, j) != r.get(s, j))), "read {read}: folded against 111");
        }
    }

    #[test]
    fn reset_kicks_partner() {
        let ops = vec![g(OP_H, 0, NONE), g(OP_CX, 0, 1), m(R, 0, 0), m(M, 1, 0)];
        near(rate(&run(&program(2, ops, &[]), SHOTS, ALL).records, 0), 0.5, "M(1) after R(0)");
    }

    #[test]
    fn pauli_faults_in_both_bases() {
        for basis_x in [false, true] {
            let (seen, blind) = if basis_x { (Z, X) } else { (X, Z) };
            let mut ops = vec![site(0, NONE, 0), site(0, NONE, 1), site(1, NONE, 2), site(2, NONE, 3)];
            if basis_x {
                ops.splice(0..0, (0..3).map(|q| g(OP_H, q, NONE)));
                ops.extend((0..3).map(|q| g(OP_H, q, NONE)));
            }
            ops.extend((0..3).map(|q| m(M, q, 0)));
            let (p1, p2) = (0.1, 0.3);
            let tables: [&[(f64, &[[u32; 2]])]; 4] = [&[(p1, &[seen])], &[(p2, &[seen]), (0.2, &[blind])], &[(0.4, &[blind])], &[(0.0, &[seen])]];
            let d = run(&program(3, ops, &tables), SHOTS, DETS).detectors;
            near(rate(&d, 0), (1.0 - (1.0 - 2.0 * p1) * (1.0 - 2.0 * p2)) / 2.0, "two faults on one qubit");
            near(rate(&d, 1), 0.0, "a fault the measurement commutes with");
            near(rate(&d, 2), 0.0, "a rate of zero");
        }
    }

    #[test]
    fn swap_and_pair_branch() {
        let ops = vec![site(0, NONE, 0), g(OP_SWAP, 0, 1), site(2, 3, 1), m(M, 0, 0), m(M, 1, 0), m(M, 2, 0), m(M, 3, 0)];
        let raw = run(&program(4, ops, &[&[(1.0, &[X])], &[(0.25, &[X, [OP_Y as u32, 1]])]]), SHOTS, ALL);
        let r = &raw.records;
        near(rate(r, 0), 0.0, "the swapped-away qubit");
        near(rate(r, 1), 1.0, "the swapped-in fault");
        near(rate(r, 2), 0.25, "slot 0 of the pair");
        assert!((0..SHOTS).all(|s| r.get(s, 2) == r.get(s, 3)), "both slots fire together");
    }

    #[test]
    fn conditioned_pauli() {
        for (pauli, in_x) in [(OP_X, false), (OP_Y, false), (OP_Z, true), (OP_Y, true)] {
            let mut ops = vec![g(OP_H, 0, NONE), m(M, 0, 0), when(pauli, 1, 0), m(M, 1, 0)];
            if in_x {
                ops.insert(2, g(OP_H, 1, NONE));
                ops.insert(4, g(OP_H, 1, NONE));
            }
            let p = program(2, ops, &[]);
            assert_eq!(p.path(), Path::Frame);
            let r = run(&p, SHOTS, ALL).records;
            assert!((0..SHOTS).all(|s| r.get(s, 0) == r.get(s, 1)), "gate {pauli}, X basis {in_x}");
            near(rate(&r, 0), 0.5, "the copied outcome");
        }
        let ops = vec![g(OP_X, 0, NONE), m(M, 0, 0), when(OP_X, 1, 0), m(M, 1, 0)];
        let r = run(&program(2, ops, &[]), 500, ALL).records;
        assert!((0..500).all(|s| r.get(s, 0) && r.get(s, 1)), "the reference applies it by its own record");
    }

    #[test]
    fn record_flips_both_directions() {
        let ops = vec![g(OP_X, 0, NONE), m(M, 0, 1), m(M, 1, 1), g(OP_H, 2, NONE), m(M, 2, 1), m(M, 0, 0)];
        let mut p = program(3, ops, &[]);
        p.readouts = vec![[0.1, 0.3]];
        let r = run(&p, SHOTS, ALL).records;
        near(rate(&r, 0), 0.7, "an outcome of 1 read as 0 at 0.3");
        near(rate(&r, 1), 0.1, "an outcome of 0 read as 1 at 0.1");
        near(rate(&r, 2), 0.5 * 0.1 + 0.5 * 0.7, "a random outcome, by what each shot read");
        near(rate(&r, 3), 1.0, "the state is not touched");
    }

    #[test]
    fn crosstalk_flips_by_the_other_outcome() {
        let ops = vec![g(OP_X, 1, NONE), g(OP_H, 2, NONE), m(M, 0, 0), m(M, 1, 1), m(M, 2, 0), m(M, 3, 0), when(OP_X, 4, 0), m(M, 4, 0)];
        let mut p = program(5, ops, &[]);
        p.readouts = vec![[0.0, 1.0]];
        (p.xtalk, p.xtalk_p) = (vec![[0, 1], [3, 2]], vec![[0.1, 0.4]; 2]);
        p.check().unwrap();
        let r = run(&p, SHOTS, ALL).records;
        near(rate(&r, 0), 0.4, "drawn at 1's read, by 1's outcome (1), not its record (0)");
        near(rate(&r, 1), 0.0, "1 is no crosstalk's a");
        near(rate(&r, 3), 0.5 * 0.1 + 0.5 * 0.4, "drawn at its own read, by the coin's outcome");
        assert!((0..SHOTS).all(|s| r.get(s, 4) == r.get(s, 0)), "the gate reads the flipped record");
        let both = (0..SHOTS).filter(|&s| r.get(s, 2) && r.get(s, 3)).count() as f64 / SHOTS as f64;
        near(both, 0.5 * 0.4, "3 flips with the coin's 1");
    }

    #[test]
    fn reset_branch_fixed() {
        let ops = vec![
            g(OP_X, 0, NONE), site(0, NONE, 0), m(M, 0, 0),
            site(1, NONE, 0), m(M, 1, 0),
            site(2, NONE, 1), site(2, NONE, 2), m(M, 2, 0),
            g(OP_X, 3, NONE), site(3, NONE, 3), m(M, 3, 0),
        ];
        let p = program(4, ops, &[&[(0.25, &[RESET])], &[(0.5, &[X])], &[(1.0, &[RESET])], &[(1.0, &[RESET, X])]]);
        let raw = run(&p, SHOTS, ALL);
        let (d, r) = (&raw.detectors, &raw.records);
        near(rate(d, 0), 0.25, "|1> reset to |0>");
        near(rate(d, 1), 0.0, "|0> reset");
        near(rate(d, 2), 0.0, "a reset undoes the X before it");
        near(rate(d, 3), 0.0, "reset then X leaves |1>");
        assert!((0..SHOTS).all(|s| r.get(s, 0) != d.get(s, 0) && !r.get(s, 1) && !r.get(s, 2) && r.get(s, 3)), "the records are what the qubits hold");
        let t = run(&p, 100, TRUTH).truth.unwrap();
        assert_eq!(t.lost, (0..100).collect::<Vec<u32>>(), "site 3 resets every shot");
    }

    /// Rate-1 single-branch faults draw no coin, so the GPU's record flips must equal the CPU's.
    #[cfg(feature = "gpu")]
    #[test]
    fn the_gpu_draws_certain_faults_as_the_cpu() {
        let ops = vec![
            g(OP_X, 0, NONE), site(0, NONE, 0), g(OP_CX, 0, 1), site(1, 2, 3),
            g(OP_H, 2, NONE), site(2, NONE, 1), g(OP_H, 2, NONE), g(OP_CX, 2, 3), g(OP_S, 3, NONE), site(3, NONE, 2),
            g(OP_CZ, 3, 4), m(M, 0, 0), m(MR, 1, 0), site(1, NONE, 0), g(OP_SWAP, 1, 4), m(M, 1, 0), m(R, 2, 0),
            site(2, 0, 3), m(M, 2, 0), m(M, 3, 0), m(M, 4, 0),
        ];
        let p = program(5, ops, &[&[(1.0, &[X])], &[(1.0, &[Z])], &[(1.0, &[Y])], &[(1.0, &[X, [OP_Z as u32, 1]])]]);
        let cpu = run(&p, 64, DETS);
        let plan = Plan::new(&Arc::new(p.clone()), DETS, None).unwrap();
        assert!(gpu::Sigs::new(&plan).is_some(), "a program of Pauli faults is the GPU's");
        let n = 1 << 15;
        let mut det = vec![0u8; n * width(p.n_detectors())];
        let on = gpu::sample(&plan, n, SEED, [&mut det, &mut [], &mut []]).is_some();
        assert_eq!(on, qliff_core::gpu::wanted() && qliff_core::gpu::device().is_some(), "the GPU took it, if there is one");
        if !on {
            return;
        }
        let w = width(cpu.detectors.bits);
        assert!(cpu.detectors.data[..w].iter().any(|&b| b != 0), "something flips");
        assert!(det.chunks(w).all(|r| r == &cpu.detectors.data[..w]), "every shot is the CPU's");
    }

    #[test]
    fn a_gate_that_fails_is_named_for_replay() {
        let ops = vec![g(OP_H, 0, NONE), g(OP_CX, 0, 1), site(0, 1, 0), site(1, NONE, 1), m(M, 0, 0), m(M, 1, 0)];
        let mut p = program(2, ops, &[&[(0.3, &[[OP_CX as u32, 0]])], &[(0.2, &[[OP_X as u32, 0]])]]);
        (p.det_ptr, p.det_rec) = (vec![0, 2], vec![0, 1]);
        assert_eq!(p.path(), Path::Frame);
        let raw = run(&p, SHOTS, ALL);
        let truth = run(&p, SHOTS, TRUTH).truth.unwrap();
        near(raw.redo.len() as f64 / SHOTS as f64, 0.3, "the CX struck");
        let both = raw.redo_ptr.windows(2).filter(|w| w[1] - w[0] == 2).count();
        near(both as f64 / SHOTS as f64, 0.3 * 0.2, "with the X");
        assert!(raw.redo_faults.chunks(1).all(|f| f[0][0] <= 1));
        assert_eq!(raw.records.rows, SHOTS);
        // the shots no CX struck: Z0 Z1 flips only by the X
        let quiet: Vec<usize> = (0..SHOTS).filter(|s| raw.redo.binary_search(&(*s as u32)).is_err()).collect();
        let flips = quiet.iter().filter(|&&s| raw.detectors.get(s, 0)).count();
        near(flips as f64 / quiet.len() as f64, 0.2, "the X alone");
        assert!(!truth.lost.is_empty(), "a struck shot is lost to the truth's frames");
    }

    // With a reset (0.5) first, the shot holds a constraint the CZ's Z does not commute with, so struck shots are replayed.
    #[test]
    fn a_cz_that_fails_beside_a_fixed_z_is_drawn_in_the_frame() {
        let h = |q| g(OP_H, q, NONE);
        let off: &[(f64, &[[u32; 2]])] = &[(0.3, &[[OP_CZ as u32, 0]])];
        for in_x in [false, true] {
            for reset in [false, true] {
                let hit = if reset { site(0, NONE, 2) } else { site(0, NONE, 1) };
                let ops = if in_x {
                    vec![g(OP_X, 0, NONE), h(0), hit, h(0), h(1), g(OP_CZ, 0, 1), site(0, 1, 0), h(1), h(0), m(M, 1, 0), h(0), m(M, 0, 0)]
                } else {
                    vec![g(OP_X, 0, NONE), hit, h(1), g(OP_CZ, 0, 1), site(0, 1, 0), h(1), m(M, 1, 0), m(M, 0, 0)]
                };
                let flip: &[(f64, &[[u32; 2]])] = if in_x { &[(0.2, &[Z])] } else { &[(0.2, &[X])] };
                let p = program(2, ops, &[off, flip, &[(0.5, &[RESET])]]);
                assert_eq!(p.path(), Path::Frame);
                let mut raw = run(&p, SHOTS, ALL);
                let again = qliff_shot::replay(&p, &raw.redo_ptr, &raw.redo_faults, SEED, ALL, None).unwrap().0;
                for (i, &s) in raw.redo.iter().enumerate() {
                    for j in 0..2 {
                        raw.records.set(s as usize, j, again.records.get(i, j));
                    }
                }
                let (r, what) = (&raw.records, format!("in X {in_x}, reset {reset}"));
                let ones = |q: usize| (0..SHOTS).filter(|&s| r.get(s, 1 - q)).count() as f64 / SHOTS as f64;
                if reset && in_x {
                    near(raw.redo.len() as f64 / SHOTS as f64, 0.5 * 0.3, &format!("{what}: replayed"));
                    near(ones(0), 0.5 + 0.5 * 0.5, &format!("{what}: qubit 0"));
                    near(ones(1), 0.5 * 0.7 + 0.5 * 0.7 * 0.5, &format!("{what}: qubit 1"));
                } else if reset {
                    assert!(raw.redo.is_empty(), "{what}: no shot replayed");
                    near(ones(0), 0.5, &format!("{what}: qubit 0"));
                    near(ones(1), 0.5 * 0.7, &format!("{what}: qubit 1"));
                } else {
                    assert!(raw.redo.is_empty(), "{what}: no shot replayed");
                    near(ones(0), 0.8, &format!("{what}: qubit 0"));
                    near(ones(1), 0.8 * 0.7, &format!("{what}: qubit 1"));
                    assert!((0..SHOTS).all(|s| r.get(s, 1) || !r.get(s, 0)), "{what}: no CZ without qubit 0");
                }
            }
        }
    }

    // Both resets fired leave both records 0, which no frame alone can say.
    #[test]
    fn resets_that_meet_are_exact_in_the_frame() {
        let ops = vec![g(OP_H, 0, NONE), g(OP_CX, 0, 1), site(0, NONE, 0), m(M, 0, 0), site(1, NONE, 0), m(M, 1, 0)];
        let mut p = program(2, ops, &[&[(1.0, &[RESET])]]);
        (p.det_ptr, p.det_rec) = (vec![0, 2], vec![0, 1]);
        let raw = run(&p, SHOTS, ALL);
        assert!(raw.redo.is_empty() && raw.redo_ptr == [0] && raw.redo_faults.is_empty(), "no shot is replayed");
        assert!((0..SHOTS).all(|s| !raw.records.get(s, 0) && !raw.records.get(s, 1) && !raw.detectors.get(s, 0)), "both qubits were reset");
        let ops = vec![g(OP_H, 0, NONE), g(OP_CX, 0, 1), site(0, NONE, 0), m(M, 0, 0), site(1, NONE, 1), m(M, 1, 0)];
        let mut half = program(2, ops, &[&[(1.0, &[RESET])], &[(0.5, &[RESET])]]);
        (half.det_ptr, half.det_rec) = (vec![0, 2], vec![0, 1]);
        let raw = run(&half, SHOTS, Want { records: true, ..TRUTH });
        assert!((0..SHOTS).all(|s| !raw.records.get(s, 0)), "qubit 0 was reset");
        near(rate(&raw.records, 1), 0.25, "qubit 1: not reset, and the coin");
        let fired = raw.truth.unwrap().faults.iter().filter(|f| f[0] == 1).count();
        near(fired as f64 / SHOTS as f64, 0.5, "the second reset");
        let mut one = program(2, vec![g(OP_H, 0, NONE), g(OP_CX, 0, 1), site(0, NONE, 0), m(M, 0, 0), m(M, 1, 0)], &[&[(1.0, &[RESET])]]);
        (one.det_ptr, one.det_rec) = (vec![0, 2], vec![0, 1]);
        let raw = run(&one, SHOTS, ALL);
        assert!(raw.redo.is_empty());
        near(rate(&raw.detectors, 0), 0.5, "Z0 Z1 after one reset");
        near(rate(&raw.records, 1), 0.5, "qubit 1 is a coin");
        assert!((0..SHOTS).all(|s| !raw.records.get(s, 0)), "qubit 0 was reset");
    }

    #[test]
    fn resets_in_a_row() {
        let h = |q| g(OP_H, q, NONE);
        let ops = vec![h(0), h(1), site(0, NONE, 0), site(1, NONE, 0), h(0), h(1), m(M, 0, 0), m(M, 1, 0)];
        let p = program(2, ops, &[&[(1.0, &[RESET])]]);
        let raw = run(&p, SHOTS, ALL);
        assert!(raw.redo.is_empty());
        near(rate(&raw.records, 0), 0.5, "|0> read in X");
        near((0..SHOTS).filter(|&s| raw.records.get(s, 0) && raw.records.get(s, 1)).count() as f64 / SHOTS as f64, 0.25, "two coins");
        let mut fed = p.clone();
        fed.ops.push(when(OP_X, 0, 0));
        assert!(run(&fed, 200, DETS).redo.is_empty());
        let twice = program(1, vec![h(0), site(0, NONE, 0), site(0, NONE, 0), h(0), h(0), m(M, 0, 0)], &[&[(1.0, &[RESET])]]);
        let raw = run(&twice, SHOTS, ALL);
        assert!((0..SHOTS).all(|s| !raw.records.get(s, 0)), "|0> after two resets");
        let apart = program(1, vec![h(0), site(0, NONE, 0), h(0), site(0, NONE, 0), m(M, 0, 0), h(0), m(M, 0, 0)], &[&[(1.0, &[RESET])]]);
        let raw = run(&apart, SHOTS, ALL);
        assert!((0..SHOTS).all(|s| !raw.records.get(s, 0)), "reset, then read");
        near(rate(&raw.records, 1), 0.5, "|0> read in X");
    }

    /// As `crates/shot` makes them (its `reference`).
    fn seed0(p: &Program) -> Vec<bool> {
        let mut t = ColTableau::new(p.n_qubits as usize, Some(0));
        for o in &p.ops {
            match kind(o) {
                K_GATE => {
                    if o[3] != 0 {
                        t.flush_pending();
                        if !t.inner.record[o[3] as usize - 1] {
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
        t.inner.record.clone()
    }

    // Both samplers fold a parity that is random without noise against the seed-0 noiseless shot.
    #[test]
    fn the_reference_is_the_seed_0_shot() {
        let h = |q| g(OP_H, q, NONE);
        let n = 12;
        let pairs = |read: u32, in_x: bool| {
            let mut ops: Vec<[u32; 4]> = (0..n).step_by(2).flat_map(|q| [h(q), g(OP_CX, q, q + 1)]).collect();
            if in_x {
                ops.extend((0..n).map(h));
            }
            ops.extend((0..n).map(|q| m(read, q, 0)));
            ops
        };
        let mut cases = vec![pairs(M, false), pairs(M, true), pairs(MR, false), pairs(MR, true)];
        let mut mixed: Vec<[u32; 4]> = (0..n).map(h).collect();
        mixed.extend((0..n).map(|q| m(if q % 3 == 0 { R } else { MR }, q, 0)));
        mixed.extend((0..n).flat_map(|q| [h(q), m(M, q, 0), m(M, q, 0)]));
        mixed.extend([when(OP_X, 0, 3), when(OP_Z, 1, 4), h(1), m(M, 0, 0), m(M, 1, 0)]);
        cases.push(mixed);
        let mut signed = vec![h(0), g(OP_CX, 0, 1), g(OP_CX, 0, 2), g(OP_X, 1, NONE), h(3), g(OP_CX, 3, 4), g(OP_X, 3, NONE), g(OP_X, 5, NONE), h(6)];
        signed.extend([2, 4, 5, 1, 6, 0, 3].map(|q| m(M, q, 0)));
        cases.push(signed);
        for (i, ops) in cases.into_iter().enumerate() {
            let p = program(n, ops.clone(), &[]);
            p.check().unwrap();
            let want = seed0(&p);
            assert!(want.iter().any(|&b| b), "case {i}: the seed-0 shot has a 1 somewhere");
            assert_eq!(reference(&p).bits, want, "case {i}");
            let mut probed = Vec::new();
            for o in ops {
                if kind(&o) == K_MEAS {
                    probed.push(site(o[1], NONE, 0));
                }
                probed.push(o);
            }
            let p = program(n, probed, &[&[(0.1, &[RESET])]]);
            assert_eq!(reference(&p).bits, want, "case {i}, with reset sites");
        }
    }

    #[test]
    fn a_coin_parity_folds_against_the_seed_0_shot() {
        for in_x in [false, true] {
            let mut ops = vec![g(OP_H, 0, NONE), g(OP_CX, 0, 1)];
            if in_x {
                ops.extend([g(OP_H, 0, NONE), g(OP_H, 1, NONE)]);
            }
            ops.extend([m(M, 0, 1), m(M, 1, 1)]);
            let mut p = program(2, ops, &[]);
            p.readouts = vec![[0.0, 0.4]];
            (p.det_ptr, p.det_rec, p.obs_ptr, p.obs_rec) = (vec![0, 1], vec![0], vec![0, 1], vec![1]);
            let (raw, zero) = (run(&p, SHOTS, ALL), seed0(&p));
            for s in 0..SHOTS {
                assert_eq!(raw.detectors.get(s, 0), raw.records.get(s, 0) ^ zero[0], "X basis {in_x}, shot {s}");
                assert_eq!(raw.observables.get(s, 0), raw.records.get(s, 1) ^ zero[1], "X basis {in_x}, shot {s}");
            }
            near(rate(&raw.records, 0), 0.5 * 0.6, "a coin read as 0 at 0.4 when it is 1");
        }
    }

    #[test]
    fn an_uneven_flip_of_a_coin_record_is_exact_under_a_reset() {
        let h = |q| g(OP_H, q, NONE);
        let mut z = program(1, vec![h(0), site(0, NONE, 0), m(M, 0, 1), m(M, 0, 0)], &[&[(0.25, &[RESET])]]);
        (z.det_ptr, z.det_rec, z.readouts) = (vec![0, 2], vec![0, 1], vec![[0.0, 0.5]]);
        let raw = run(&z, SHOTS, Want { records: true, ..TRUTH });
        assert!(raw.redo.is_empty());
        near(rate(&raw.detectors, 0), 0.75 * 0.5 * 0.5, "a 1 read as 0: not reset, a 1, flipped");
        near(rate(&raw.records, 1), 0.75 * 0.5, "the qubit is 1: not reset, and the coin");
        let t = raw.truth.unwrap();
        near(t.lost.len() as f64 / SHOTS as f64, 0.25, "the reset fired in a quarter");
        assert!(t.lost.iter().all(|&s| !raw.detectors.get(s as usize, 0) && !raw.records.get(s as usize, 1)), "a reset qubit reads 0 twice");
        // an even flip does not look at the outcome
        z.readouts = vec![[0.3, 0.3]];
        let raw = run(&z, SHOTS, DETS);
        assert!(raw.redo.is_empty());
        near(rate(&raw.detectors, 0), 0.3, "an even flip");

        let mut x = program(1, vec![site(0, NONE, 0), h(0), m(M, 0, 1), m(M, 0, 0), h(0)], &[&[(0.25, &[RESET])]]);
        (x.det_ptr, x.det_rec, x.readouts) = (vec![0, 2], vec![0, 1], vec![[0.0, 0.5]]);
        let raw = run(&x, SHOTS, DETS);
        assert!(raw.redo.is_empty(), "<Z> is fixed at the reset");
        near(rate(&raw.detectors, 0), 0.5 * 0.5, "a coin, read as 0 at 0.5 when it is 1");
    }

    #[test]
    fn a_coin_parity_is_exact_under_a_reset() {
        let h = |q| g(OP_H, q, NONE);
        let mut p = program(2, vec![h(0), site(0, NONE, 0), m(M, 0, 0), m(M, 1, 0)], &[&[(0.25, &[RESET])]]);
        (p.det_ptr, p.det_rec, p.obs_ptr, p.obs_rec) = (vec![0, 1], vec![1], vec![0, 1], vec![0]);
        let zero = seed0(&p)[0];
        // the record is 1 in 3/8 of the shots (not reset, and the coin)
        let want = if zero { 1.0 - 0.375 } else { 0.375 };
        let raw = run(&p, SHOTS, TRUTH);
        assert!(raw.redo.is_empty());
        near(rate(&raw.observables, 0), want, &format!("a record that is 0 where the reset fired, against the seed-0 shot's {zero}"));
        let lost = raw.truth.unwrap().lost;
        assert!(lost.iter().all(|&s| raw.observables.get(s as usize, 0) == zero), "a reset qubit reads 0");
        (p.det_ptr, p.det_rec, p.obs_ptr, p.obs_rec) = (vec![0, 1], vec![0], vec![0], vec![]);
        near(rate(&run(&p, SHOTS, DETS).detectors, 0), want, "the same as a detector");
        let mut x = program(1, vec![site(0, NONE, 0), h(0), m(M, 0, 0)], &[&[(0.25, &[RESET])]]);
        (x.det_ptr, x.det_rec) = (vec![0, 1], vec![0]);
        let raw = run(&x, SHOTS, DETS);
        assert!(raw.redo.is_empty(), "<Z> is fixed at the reset");
        let zero = seed0(&x)[0];
        near(rate(&raw.detectors, 0), 0.5, &format!("a coin against the seed-0 shot's {zero}"));
    }

    #[test]
    fn pick_carries_its_jump() {
        let mut rng = [Rng::new(SEED), Rng::new(SEED + 1)];
        let c = coin(0.1);
        let (mut skip, mut hits, mut seen) = (rng.map(|mut r| first(&mut r, c)), Vec::new(), 0usize);
        let masks: [[u64; 2]; 3] = [[!0, 0x0F0F], [0, !0], [0xAAAA_AAAA_AAAA_AAAA, 1]];
        let rounds = 21_000;
        for i in 0..rounds {
            let mask = masks[i % 3];
            hits.clear();
            pick(&mask, c[1], &mut skip, &mut rng, &mut hits);
            assert!(hits.iter().all(|&s| (mask[s as usize >> 6] >> (s & 63)) & 1 == 1) && hits.windows(2).all(|w| w[0] < w[1]));
            seen += hits.len();
        }
        let bits: usize = masks.iter().flatten().map(|w| w.count_ones() as usize).sum::<usize>() * rounds / 3;
        let sd = (bits as f64 * 0.1 * 0.9).sqrt();
        assert!((seen as f64 - 0.1 * bits as f64).abs() < 5.0 * sd, "{seen} of {bits}");
        for (rate, want) in [(0.0, 0), (1.0, 64 + 8)] {
            let c = coin(rate);
            let mut skip = [first(&mut rng[0], c), first(&mut rng[1], c)];
            hits.clear();
            pick(&masks[0], c[1], &mut skip, &mut rng, &mut hits);
            assert_eq!(hits.len(), want, "rate {rate}");
        }
    }

    fn within(count: usize, n: usize, p: f64, what: &str) {
        let sd = (n as f64 * p * (1.0 - p)).sqrt();
        assert!((count as f64 - n as f64 * p).abs() <= 5.0 * sd + 1e-9, "{what}: {count} of {n} is not {p}");
    }

    #[test]
    fn the_ziggurat_is_the_unit_exponential() {
        let (mut rng, n) = (Rng::new(SEED), 4_000_000usize);
        let cuts = [0.01, 0.1, 0.5, 1.0, 2.0, 4.0, 7.0, ZIG_R, 9.0, 12.0];
        let (mut sum, mut sq, mut past) = (0.0, 0.0, [0usize; 10]);
        for _ in 0..n {
            let e = exp1(&mut rng);
            assert!(e >= 0.0);
            sum += e;
            sq += e * e;
            cuts.iter().zip(&mut past).for_each(|(&c, k)| *k += (e > c) as usize);
        }
        // sd of E is 1, of E^2 sqrt(24 - 4)
        assert!((sum / n as f64 - 1.0).abs() < 5.0 / (n as f64).sqrt(), "mean {}", sum / n as f64);
        assert!((sq / n as f64 - 2.0).abs() < 5.0 * 20f64.sqrt() / (n as f64).sqrt(), "second moment {}", sq / n as f64);
        for (&c, &k) in cuts.iter().zip(&past) {
            within(k, n, (-c).exp(), &format!("P(E > {c})"));
        }
    }

    // P(gap < k) = 1 - (1 - p)^k, and the gap is 0 at rate 1.
    #[test]
    fn a_jump_is_geometric() {
        let (mut rng, n) = (Rng::new(SEED), 1_000_000usize);
        for p in [0.5, 0.1, 1e-3] {
            let c = coin(p);
            let cuts = [1usize, 2, 3, 5, 10, 100, 1000, 3000];
            let mut below = [0usize; 8];
            for _ in 0..n {
                let g = gap(&mut rng, c[1]);
                cuts.iter().zip(&mut below).for_each(|(&c, k)| *k += (g < c) as usize);
            }
            for (&k, &got) in cuts.iter().zip(&below) {
                within(got, n, 1.0 - (1.0 - p).powi(k as i32), &format!("rate {p}: P(gap < {k})"));
            }
        }
        assert!((0..1000).all(|_| gap(&mut rng, coin(1.0)[1]) == 0), "a certain coin never jumps");
    }

    #[test]
    fn a_waiting_fault_goes_before_its_qubit_is_used() {
        for basis_x in [false, true] {
            // the fault the readout sees, carried from qubit 0 to qubit 1 (CX in Z; in X, from its target back)
            let (seen, cx) = if basis_x { (Z, g(OP_CX, 1, 0)) } else { (X, g(OP_CX, 0, 1)) };
            let mut ops = vec![site(0, NONE, 0), g(OP_H, 2, NONE), site(2, NONE, 1), g(OP_H, 2, NONE), cx, site(0, NONE, 1), site(1, NONE, 1)];
            if basis_x {
                ops.splice(0..0, (0..2).map(|q| g(OP_H, q, NONE)));
                ops.extend((0..2).map(|q| g(OP_H, q, NONE)));
            }
            ops.extend((0..3).map(|q| m(M, q, 0)));
            let (p0, p1) = (0.25, 0.1);
            let raw = run(&program(3, ops, &[&[(p0, &[seen])], &[(p1, &[seen])]]), SHOTS, TRUTH);
            let d = &raw.detectors;
            near(rate(d, 0), (1.0 - (1.0 - 2.0 * p0) * (1.0 - 2.0 * p1)) / 2.0, "the first qubit: its fault, and one after the gate");
            near(rate(d, 1), (1.0 - (1.0 - 2.0 * p0) * (1.0 - 2.0 * p1)) / 2.0, "the second: the fault carried over, and its own");
            near(rate(d, 2), if basis_x { p1 } else { 0.0 }, "between two Hadamards a fault is the other Pauli");
            let t = raw.truth.unwrap();
            assert!((0..SHOTS).all(|s| t.faults[t.fault_ptr[s] as usize..t.fault_ptr[s + 1] as usize].windows(2).all(|w| w[0][0] < w[1][0])), "circuit order");
            near(t.faults.len() as f64 / SHOTS as f64 / 4.0, (p0 + 3.0 * p1) / 4.0, "every site strikes at its rate");
        }
    }

    #[test]
    fn sample_into_fills_the_callers_buffers() {
        let ops = vec![g(OP_H, 0, NONE), g(OP_CX, 0, 1), site(0, 1, 0), m(M, 0, 0), m(MR, 1, 0), m(M, 1, 0)];
        let mut p = program(2, ops, &[&[(0.2, &[X, [OP_Y as u32, 1]])]]);
        (p.obs_ptr, p.obs_rec) = (vec![0, 2], vec![0, 2]);
        for (shots, want) in [(3000, ALL), (1024, DETS), (1, Want { records: true, ..Want::default() }), (0, ALL)] {
            let raw = run(&p, shots, want);
            let size = |on: bool, bits: usize| if on { shots * width(bits) } else { 0 };
            let (mut d, mut o, mut r) = (vec![0u8; size(want.detectors, 3)], vec![0u8; size(want.observables, 1)], vec![0u8; size(want.records, 3)]);
            let shape = sample_into(&p, shots, SEED, want, [&mut d, &mut o, &mut r]).unwrap();
            assert_eq!((&d, &o, &r), (&raw.detectors.data, &raw.observables.data, &raw.records.data), "{shots} shots");
            assert_eq!((shape.detectors.rows, shape.detectors.bits, shape.records.rows), (raw.detectors.rows, 3, raw.records.rows));
            assert!(shape.detectors.data.is_empty());
            if shots > 0 && want.detectors {
                assert!(sample_into(&p, shots, SEED, want, [&mut d[1..], &mut o, &mut r]).is_err(), "a short buffer");
            }
        }
    }

    #[test]
    fn a_reset_fails_by_the_state_it_meets() {
        let h = |q: u32| g(OP_H, q, NONE);
        for in_x in [false, true] {
            let ops = [
                g(OP_X, 0, NONE),
                op(K_MEAS, R, 0, 0, 1),
                m(M, 0, 0),
                op(K_MEAS, R, 1, 0, 1),
                m(M, 1, 0),
                h(2),
                g(OP_CX, 2, 3),
                op(K_MEAS, MR, 2, 0, 1),
                m(M, 2, 0),
                m(M, 3, 0),
            ];
            let mut all: Vec<[u32; 4]> = if in_x { (0..4).map(h).collect() } else { Vec::new() };
            for o in ops {
                // a measurement's b is its readout row, not a qubit
                let qs: Vec<u32> = [o[1], o[2]].into_iter().take(1 + (kind(&o) == K_GATE) as usize).filter(|&q| in_x && q < 4).collect();
                all.extend(qs.iter().map(|&q| h(q)));
                all.push(o);
                all.extend(qs.iter().map(|&q| h(q)));
            }
            let mut p = program(4, all, &[]);
            p.resets = vec![[0.1, 0.3]];
            assert_eq!(p.path(), Path::Frame);
            let raw = run(&p, SHOTS, Want { truth: true, ..ALL });
            let r = &raw.records;
            near(rate(r, 0), 0.3, "a |1> stays with p10");
            near(rate(r, 1), 0.1, "a |0> is left in |1> with p01");
            near(rate(r, 2), 0.5, "the MR's own record: a coin, untouched");
            assert!((0..SHOTS).all(|s| r.get(s, 2) == r.get(s, 4)), "and its partner follows it");
            let ones = (0..SHOTS).filter(|&s| r.get(s, 2)).count();
            let up = |met: bool| (0..SHOTS).filter(|&s| r.get(s, 2) == met && r.get(s, 3)).count() as f64;
            let sd = |p: f64, n: f64| 5.0 * (p * (1.0 - p) * n).sqrt();
            assert!((up(true) - 0.3 * ones as f64).abs() < sd(0.3, ones as f64), "it met 1: p10, {in_x}");
            assert!((up(false) - 0.1 * (SHOTS - ones) as f64).abs() < sd(0.1, (SHOTS - ones) as f64), "it met 0: p01, {in_x}");
            let failed: Vec<u32> = (0..SHOTS).filter(|&s| r.get(s, 0) || r.get(s, 1) || r.get(s, 3)).map(|s| s as u32).collect();
            assert_eq!(raw.truth.unwrap().lost, failed);
        }
    }

    #[test]
    fn truth_lists_the_record_flips() {
        let mut p = program(1, vec![g(OP_X, 0, NONE), m(M, 0, 1), m(M, 0, 0)], &[]);
        p.readouts = vec![[0.1, 0.3]];
        let raw = run(&p, SHOTS, Want { records: true, truth: true, ..DETS });
        let flips = raw.truth.unwrap().flips;
        assert!(flips.windows(2).all(|f| f[0] < f[1]) && flips.iter().all(|f| f[1] == 0), "by shot, record 0 only");
        assert!(flips.iter().all(|f| !raw.records.get(f[0] as usize, 0)), "a flipped 1 reads 0");
        assert_eq!(flips.len(), (0..SHOTS).filter(|&s| !raw.records.get(s, 0)).count());
    }

    #[test]
    fn reset_branch_random() {
        let ops = vec![g(OP_H, 0, NONE), g(OP_CX, 0, 1), g(OP_CX, 0, 2), site(0, NONE, 0), m(M, 0, 0), m(M, 1, 0), m(M, 2, 0)];
        let mut p = program(3, ops, &[&[(1.0, &[RESET])]]);
        (p.det_ptr, p.det_rec) = (vec![0, 2, 4], vec![0, 1, 1, 2]);
        let d = run(&p, SHOTS, DETS).detectors;
        near(rate(&d, 0), 0.5, "Z0 Z1 after resetting qubit 0");
        near(rate(&d, 1), 0.0, "Z1 Z2");
    }

    // 3001 shots, so the last unit is short.
    #[test]
    fn every_width_gives_the_same_bits() {
        let two: &[(f64, &[[u32; 2]])] = &[(0.01, &[X]), (0.02, &[[OP_Z as u32, 1]]), (0.03, &[Y, [OP_X as u32, 1]])];
        let ops = vec![
            op(K_STEP, 0, 0, 1, 0),
            g(OP_H, 0, NONE),
            g(OP_CX, 0, 1),
            site(0, 1, 1),
            site(0, NONE, 0),
            g(OP_CX, 1, 2),
            site(1, 2, 1),
            m(M, 0, 1),
            m(MR, 1, 1),
            m(M, 2, 0),
        ];
        let mut p = program(3, ops, &[&[(0.05, &[X])], two]);
        couple(&mut p, &[1.0, 3.0], &[0.7, 0.3], 1.0);
        (p.mat_ptr, p.mats) = (vec![0, 4], vec![0.9, 0.1, 0.2, 0.8]);
        (p.readouts, p.resets) = (vec![[0.02, 0.05]], vec![[0.1, 0.2]]);
        p.check().unwrap();
        for want in [ALL, TRUTH] {
            let plan = Plan::new(&Arc::new(p.clone()), want, None).unwrap();
            let shots = 3001;
            let go = |w: usize| {
                let (p, want) = (&*plan.p, plan.want);
                let size = |on: bool, bits: usize| if on { width(bits) } else { 0 };
                let nw = [size(want.detectors, p.n_detectors()), size(want.observables, p.n_observables()), size(want.records, plan.bits.len())];
                let mut t = nw.map(|x| vec![0u8; shots * x]);
                let [d, o, r] = &mut t;
                let parts = match w {
                    1 => blocks_of::<1>(&plan, shots, SEED, [d, o, r], nw, Given::default(), How::Plain(None), 4),
                    4 => blocks_of::<4>(&plan, shots, SEED, [d, o, r], nw, Given::default(), How::Plain(None), 4),
                    16 => blocks_of::<16>(&plan, shots, SEED, [d, o, r], nw, Given::default(), How::Plain(None), 4),
                    _ => blocks_of::<WIDE>(&plan, shots, SEED, [d, o, r], nw, Given::default(), How::Plain(None), 4),
                };
                let raw = plan.join(&parts, shots);
                (t, raw.truth.map(|t| (t.fault_ptr, t.faults, t.fx.data, t.states, t.flips)))
            };
            let wide = go(WIDE);
            assert!(wide.0.iter().any(|t| t.iter().any(|&b| b != 0)), "something fires");
            for w in [1, 4, 16] {
                assert!(go(w) == wide, "width {w} words against {WIDE}, truth {}", want.truth);
            }
        }
    }

    // Rate = weight times the chain's level per shot, so the mean is the core's E[M].
    #[test]
    fn chain_mean_rate() {
        let step = op(K_STEP, 0, 0, 1, 0);
        for (levels, init, gain, stepped) in [
            ([1.0, 3.0], [0.5, 0.5], 1.0, false),
            ([1.0, 3.0], [1.0, 0.0], 1.0, true),
            ([1.0, 3.0], [0.2, 0.8], 0.5, false),
            ([0.0, 4.0], [0.75, 0.25], 1.0, false),
            ([0.5, 2.0], [0.0, 1.0], 1.0, true),
        ] {
            let mut ops = vec![site(0, NONE, 0), m(M, 0, 0)];
            if stepped {
                ops.insert(0, step);
            }
            let mut p = program(1, ops, &[&[(0.1, &[X])]]);
            couple(&mut p, &levels, &init, gain);
            (p.mat_ptr, p.mats) = (vec![0, 4], vec![0.5, 0.5, 0.25, 0.75]);
            let want = 0.1 * p.mean_multipliers()[0];
            near(rate(&run(&p, SHOTS, DETS).detectors, 0), want, &format!("levels {levels:?} from {init:?}"));
        }
    }

    #[test]
    fn a_peek_reads_the_outcome_not_the_record() {
        for code in [M, MR] {
            let ops = vec![g(OP_H, 0, NONE), op(K_MEAS, code, 0, 1, 0), op(K_PEEK, 0, 0, 0, 0), site(1, NONE, 0), m(M, 1, 0)];
            let mut p = program(2, ops, &[&[(1.0, &[X])]]);
            p.readouts = vec![[0.25, 0.25]];
            couple(&mut p, &[0.0, 1.0], &[1.0, 0.0], 1.0);
            let r = run(&p, SHOTS, ALL).records;
            near(rate(&r, 1), 0.5, "the outcome is a coin");
            let differ = (0..SHOTS).filter(|&s| r.get(s, 0) != r.get(s, 1)).count() as f64 / SHOTS as f64;
            near(differ, 0.25, "only the record flips");
        }
        let ops = vec![g(OP_H, 0, NONE), g(OP_H, 2, NONE), m(M, 0, 0), m(M, 2, 0), op(K_PEEK, 0, 0, 0, 0), op(K_PEEK, 1, 0, 2, 0), site(1, NONE, 0), m(M, 1, 0)];
        let mut p = program(3, ops, &[&[(1.0, &[X])]]);
        couple(&mut p, &[0.0, 0.0, 0.0, 1.0], &[1.0, 0.0, 0.0, 0.0], 1.0);
        let r = run(&p, SHOTS, ALL).records;
        assert!((0..SHOTS).all(|s| r.get(s, 2) == (r.get(s, 0) && r.get(s, 1))));
        near(rate(&r, 2), 0.25, "both coins");
    }

    #[test]
    fn chain_is_shared_by_its_sites() {
        let mut p = program(2, vec![site(0, NONE, 0), site(1, NONE, 0), m(M, 0, 0), m(M, 1, 0)], &[&[(0.1, &[X])]]);
        couple(&mut p, &[0.0, 4.0], &[0.75, 0.25], 1.0);
        p.site_mod = vec![1, 1];
        let d = run(&p, SHOTS, DETS).detectors;
        near(rate(&d, 0), 0.1, "site 0");
        near(rate(&d, 1), 0.1, "site 1");
        let both = (0..SHOTS).filter(|&s| d.get(s, 0) && d.get(s, 1)).count() as f64 / SHOTS as f64;
        near(both, 0.25 * 0.4 * 0.4, "both, in the shots that are on");
    }

    #[test]
    fn chains_sharing_a_matrix_are_independent() {
        let step = op(K_STEP, 0, 0, 2, 0);
        let mut ops = vec![step, step];
        ops.extend((0..4).map(|q| site(q, NONE, 0)));
        ops.extend((0..4).map(|q| m(M, q, 0)));
        let mut p = program(4, ops, &[&[(0.1, &[X])]]);
        (p.chain_spec, p.spec_ptr, p.spec_level, p.spec_init) = (vec![0, 0], vec![0, 2], vec![0.5, 2.0], vec![1.0, 0.0]);
        (p.mat_ptr, p.mats) = (vec![0, 4], vec![0.7, 0.3, 0.5, 0.5]);
        (p.site_mod, p.mod_ptr, p.mod_chain, p.mod_gain) = (vec![1, 1, 2, 2], vec![0, 1, 2], vec![0, 1], vec![1.0, 1.0]);
        let d = run(&p, SHOTS, DETS).detectors;
        // raised after two steps: 0.7 * 0.3 + 0.3 * 0.5
        let up = 0.36;
        let (low, high) = (0.1 * 0.5, 0.1 * 2.0);
        let mean = (1.0 - up) * low + up * high;
        let both = |a: usize, b: usize| (0..SHOTS).filter(|&s| d.get(s, a) && d.get(s, b)).count() as f64 / SHOTS as f64;
        for q in 0..4 {
            near(rate(&d, q), mean, &format!("site {q}"));
        }
        for (a, b) in [(0, 1), (2, 3)] {
            near(both(a, b), (1.0 - up) * low * low + up * high * high, "two sites of one chain");
        }
        for (a, b) in [(0, 2), (1, 3), (0, 3)] {
            near(both(a, b), mean * mean, "two sites of different chains");
        }
    }

    fn tilted_run(p: &Program, shots: usize, want: Want, tilt: f64) -> (Raw, Vec<u32>, Vec<u32>) {
        p.check().unwrap();
        let plan = Plan::new(&Arc::new(p.clone()), want, None).unwrap();
        let (mut det, mut obs) = (vec![0u8; shots * width(p.n_detectors())], vec![0u8; shots * width(p.n_observables())]);
        let (mut raw, count, extra) = run_tilted(&plan, shots, SEED, [&mut det, &mut obs, &mut []], Given::default(), tilt).unwrap();
        raw.detectors.data = det;
        (raw, count, extra)
    }

    // At a tilt the count's mean is the tilted rates' sum; given the count, which sites fired is as untilted.
    #[test]
    fn a_tilt_counts_the_base_faults() {
        let ops = vec![site(0, 1, 0), site(0, NONE, 1), site(1, NONE, 1), m(M, 0, 0), m(M, 1, 0)];
        let p = program(2, ops, &[&[(0.02, &[X, [OP_X as u32, 1]])], &[(0.05, &[X])]]);
        let rates = [0.02, 0.05, 0.05];
        for tilt in [1.0, 4.0, 30.0] {
            let (raw, count, extra) = tilted_run(&p, SHOTS, TRUTH, tilt);
            assert!(extra.iter().all(|&e| e == 0), "no chain, no excess");
            let t = raw.truth.unwrap();
            assert!((0..SHOTS).all(|s| t.fault_ptr[s + 1] - t.fault_ptr[s] == count[s] as u64), "tilt {tilt}: the count is the faults");
            let q: Vec<f64> = rates.iter().map(|&r| tilted(r, tilt)[0]).collect();
            let (mean, var) = (q.iter().sum::<f64>(), q.iter().map(|x| x * (1.0 - x)).sum::<f64>());
            let got = count.iter().map(|&c| c as f64).sum::<f64>() / SHOTS as f64;
            assert!((got - mean).abs() < 5.0 * (var / SHOTS as f64).sqrt(), "tilt {tilt}: mean count {got} is not {mean}");
            // one fault: site 0 (odds 0.02/0.98) against the two others (0.05/0.95 each), at any tilt
            let ones: Vec<usize> = (0..SHOTS).filter(|&s| count[s] == 1).collect();
            let first = ones.iter().filter(|&&s| t.faults[t.fault_ptr[s] as usize][0] == 0).count() as f64 / ones.len() as f64;
            let (a, b) = (0.02 / 0.98, 0.05 / 0.95);
            let want = a / (a + 2.0 * b);
            assert!((first - want).abs() < 5.0 * (want * (1.0 - want) / ones.len() as f64).sqrt(), "tilt {tilt}: {first} is not {want}");
        }
    }

    #[test]
    fn a_tilt_leaves_the_excess_as_it_is() {
        let mut p = program(1, vec![site(0, NONE, 0), m(M, 0, 0)], &[&[(0.1, &[X])]]);
        couple(&mut p, &[0.5, 3.0], &[0.5, 0.5], 1.0);
        let plan = Plan::new(&Arc::new(p.clone()), DETS, None).unwrap();
        assert_eq!(base_rates(&plan), (vec![0.05], vec![1]));
        for tilt in [1.0, 6.0] {
            let (raw, count, extra) = tilted_run(&p, SHOTS, DETS, tilt);
            let b = tilted(0.05, tilt)[0];
            let mean = |v: &[u32]| v.iter().map(|&c| c as f64).sum::<f64>() / SHOTS as f64;
            near(mean(&count), b, &format!("tilt {tilt}: the base count"));
            // a fault: the base, or else the excess of the raised half, 0.1 (3 - 0.5) / (1 - 0.05)
            let e = 0.5 * 0.1 * 2.5 / 0.95;
            near(mean(&extra), e, &format!("tilt {tilt}: the excess count"));
            near(rate(&raw.detectors, 0), b + (1.0 - b) * e, &format!("tilt {tilt}: the fault rate"));
        }
    }

    // A shot weighs its sign times P(k) / Q(k) = Z / tilt^k. q0: |+> under exact damping (z < 0), read in X; q1: |1> under it, read in Z;
    // q2: |+> dephased by -0.1 (gamma 1.2), read in X; q3: |0> under X and Z at 0.6 (identity -0.2).
    #[test]
    fn a_tilt_keeps_the_signed_weights() {
        let (g0, z) = (0.2, -0.05);
        let ops = vec![
            g(OP_H, 0, NONE), site(0, NONE, 0), g(OP_H, 0, NONE), m(M, 0, 0),
            g(OP_X, 1, NONE), site(1, NONE, 0), m(M, 1, 0),
            g(OP_H, 2, NONE), site(2, NONE, 1), g(OP_H, 2, NONE), m(M, 2, 0),
            site(3, NONE, 2), m(M, 3, 0),
        ];
        let p = program(4, ops, &[&[(z, &[Z]), (g0, &[RESET]), (0.0, &[RESET, X])], &[(-0.1, &[Z])], &[(0.6, &[X]), (0.6, &[Z])]]);
        let plan = Plan::new(&Arc::new(p.clone()), DETS, None).unwrap();
        let (b, n) = base_rates(&plan);
        let want_b = [(g0 - z) / (1.0 - g0 - z + g0 - z), 0.1 / 1.2, 1.2 / 1.4];
        assert!(n == [2, 1, 1] && b.iter().zip(want_b).all(|(x, y)| (x - y).abs() < 1e-12), "{b:?} {n:?}");
        for tilt in [1.0, 3.0] {
            let (raw, count, _) = tilted_run(&p, SHOTS, DETS, tilt);
            let big_z: f64 = b.iter().zip(&n).map(|(&x, &k)| (1.0 - x + tilt * x).powi(k as i32)).product();
            // the detector is the record against the noiseless one (q1's reads 1): 1 - (1 - g) for q1
            for (q, want) in [(0, (g0 + 2.0 * z) / 2.0), (1, g0), (2, (1.0 - 1.2) / 2.0), (3, 0.6)] {
                let v: Vec<f64> = (0..SHOTS).map(|s| if raw.detectors.get(s, q) { raw.weights[s] * big_z / tilt.powi(count[s] as i32) } else { 0.0 }).collect();
                let mean = v.iter().sum::<f64>() / SHOTS as f64;
                let sd = (v.iter().map(|x| (x - mean).powi(2)).sum::<f64>() / (SHOTS - 1) as f64 / SHOTS as f64).sqrt();
                assert!((mean - want).abs() < 5.0 * sd + 1e-12, "tilt {tilt}, qubit {q}: {mean} +- {sd} is not {want}");
            }
        }
    }

    #[test]
    fn fire_pushes_the_chain() {
        let mut p = program(2, vec![site(0, NONE, 0), site(1, NONE, 0), m(M, 0, 0), m(M, 1, 0)], &[&[(0.5, &[X])]]);
        couple(&mut p, &[0.0, 1.0], &[1.0, 0.0], 1.0);
        // modset 0: no coupling, pushes chain 0 to "on"; modset 1: the coupling
        (p.site_mod, p.mod_ptr, p.mod_fire) = (vec![1, 2], vec![0, 0, 1], vec![[0, 1], [NONE, 0]]);
        let r = run(&p, SHOTS, ALL).records;
        near(rate(&r, 0), 0.5, "the first site");
        near(rate(&r, 1), 0.25, "the second, only after the first");
        assert!((0..SHOTS).all(|s| r.get(s, 0) || !r.get(s, 1)), "never without the push");
    }

    #[test]
    fn given_states_set_each_shot() {
        let mut p = program(1, vec![site(0, NONE, 0), m(M, 0, 0)], &[&[(0.25, &[X])]]);
        couple(&mut p, &[0.0, 4.0, 1.0], &[0.0, 0.0, 1.0], 1.0);
        let shots = 3000;
        let states: Vec<u8> = (0..shots).map(|s| [0, 1, 2][(s % 7).min(2)]).collect();
        let given = Given { chains: &[0], states: &states };
        let r = sample_given(&p, shots, SEED, ALL, given).unwrap().records;
        for s in 0..shots {
            match states[s] {
                0 => assert!(!r.get(s, 0), "shot {s}: level 0 never fires"),
                1 => assert!(r.get(s, 0), "shot {s}: level 4 fires for sure (capped)"),
                _ => {}
            }
        }
        let rest: Vec<usize> = (0..shots).filter(|&s| states[s] == 2).collect();
        let k = rest.iter().filter(|&&s| r.get(s, 0)).count() as f64;
        let n = rest.len() as f64;
        assert!((k / n - 0.25).abs() <= 5.0 * (0.25 * 0.75 / n).sqrt(), "level 1: {k} of {n}");
        for (chains, states) in [(&[1u32][..], &states[..]), (&[0], &states[1..]), (&[0, 0], &[0u8; 6000][..])] {
            assert!(sample_given(&p, shots, SEED, ALL, Given { chains, states }).is_err());
        }
        assert!(sample_given(&p, 1, SEED, ALL, Given { chains: &[0], states: &[3] }).is_err(), "a state past the last");
    }

    // Truth of a shot made by hand: X on 0, mark, CX 0 1, Z on 1, mark, MR 0, mark, M 1.
    #[test]
    fn truth_of_a_hand_made_shot() {
        let mark = |i| op(K_MARK, 0, i, 0, 0);
        let ops = vec![site(0, NONE, 0), mark(0), g(OP_CX, 0, 1), site(1, NONE, 1), mark(1), m(MR, 0, 0), mark(2), m(M, 1, 0)];
        let mut p = program(2, ops, &[&[(1.0, &[X])], &[(1.0, &[Z])]]);
        // a chain nothing is coupled to, always in state 1
        (p.chain_spec, p.spec_ptr, p.spec_level, p.spec_init) = (vec![0], vec![0, 2], vec![1.0, 1.0], vec![0.0, 1.0]);
        let shots = 1100;
        let raw = run(&p, shots, TRUTH);
        let t = raw.truth.unwrap();
        assert_eq!(t.fault_ptr, (0..=shots as u64).map(|s| 2 * s).collect::<Vec<_>>());
        assert_eq!((t.fx.rows, t.fx.bits, t.fz.rows), (shots * 3, 2, shots * 3));
        // [X on 0, X on 1, Z on 0, Z on 1] at the three marks
        let want = [[true, false, false, false], [true, true, false, true], [false, true, false, true]];
        for s in 0..shots {
            assert_eq!(t.faults[2 * s..2 * s + 2], [[0, 0], [1, 0]], "shot {s}");
            for (i, w) in want.iter().enumerate() {
                let r = s * 3 + i;
                assert_eq!([t.fx.get(r, 0), t.fx.get(r, 1), t.fz.get(r, 0), t.fz.get(r, 1)], *w, "shot {s} mark {i}");
            }
            assert!(raw.detectors.get(s, 0) && raw.detectors.get(s, 1), "both records are flipped");
        }
        assert_eq!(t.states, vec![1u8; shots * 3]);
        assert!(t.lost.is_empty() && t.leaks.is_empty());
    }

    #[test]
    fn a_reset_branch_clears_its_qubits_truth_frame() {
        let (mark, h) = (op(K_MARK, 0, 0, 0, 0), |q| g(OP_H, q, NONE));
        let ops = vec![
            site(0, NONE, 0), site(0, NONE, 1),
            h(1), site(1, NONE, 1), site(1, NONE, 1),
            h(2), site(2, NONE, 2),
            mark, m(M, 0, 0), m(M, 1, 0), m(M, 2, 0),
        ];
        let p = program(3, ops, &[&[(1.0, &[X])], &[(1.0, &[RESET])], &[(1.0, &[RESET, X])]]);
        let shots = 1000;
        let raw = run(&p, shots, Want { records: true, ..TRUTH });
        let t = raw.truth.unwrap();
        assert_eq!(t.lost, (0..shots as u32).collect::<Vec<_>>());
        for s in 0..shots {
            assert_eq!([0, 1, 2].map(|q| (t.fx.get(s, q), t.fz.get(s, q))), [(false, false), (false, false), (true, false)], "shot {s}");
            assert_eq!([0, 1, 2].map(|r| raw.records.get(s, r)), [false, false, true], "shot {s}: |0>, |0>, |1>");
        }
    }

    #[test]
    fn determinism_across_chunks() {
        let ops = vec![
            g(OP_H, 0, NONE), g(OP_CX, 0, 1), g(OP_CX, 0, 2), op(K_STEP, 0, 0, 1, 0),
            site(0, NONE, 0), site(1, 2, 1), m(MR, 0, 0), op(K_MARK, 0, 0, 0, 0), m(M, 1, 1), m(M, 2, 0),
        ];
        let mut p = program(3, ops, &[&[(0.05, &[X]), (0.05, &[Y]), (0.05, &[Z])], &[(0.1, &[X, [OP_Z as u32, 1]])]]);
        couple(&mut p, &[1.0, 2.0], &[0.9, 0.1], 1.0);
        (p.mat_ptr, p.mats, p.readouts) = (vec![0, 4], vec![0.9, 0.1, 0.5, 0.5], vec![[0.02, 0.05]]);
        p.check().unwrap();
        let want = Want { truth: true, ..ALL };
        let a = sample(&p, 3000, 7, want).unwrap();
        assert_eq!(a, sample(&p, 3000, 7, want).unwrap(), "the same call twice");
        // wasm runs on one thread already, and cannot start a pool's
        #[cfg(not(target_family = "wasm"))]
        {
            let one = rayon::ThreadPoolBuilder::new().num_threads(1).build().unwrap();
            assert_eq!(a, one.install(|| sample(&p, 3000, 7, want)).unwrap(), "one thread");
        }
        assert_ne!(a.records, sample(&p, 3000, 8, want).unwrap().records, "another seed");
        // the first two chunks do not know how many follow
        let b = sample(&p, 2048, 7, want).unwrap();
        assert_eq!(a.records.data[..b.records.data.len()], b.records.data[..]);
        assert_eq!(a.detectors.data[..b.detectors.data.len()], b.detectors.data[..]);
        let (ta, tb) = (a.truth.unwrap(), b.truth.unwrap());
        assert_eq!(ta.fault_ptr[..=2048], tb.fault_ptr[..]);
        assert_eq!(ta.fx.data[..tb.fx.data.len()], tb.fx.data[..]);
        assert_eq!(ta.states[..tb.states.len()], tb.states[..]);
    }

    #[test]
    fn wants_and_refusals() {
        let mut p = program(1, vec![site(0, NONE, 0), m(M, 0, 0)], &[&[(0.1, &[X])]]);
        let raw = run(&p, 100, Want { detectors: true, ..Want::default() });
        assert_eq!((raw.detectors.rows, raw.records.rows, raw.observables.rows), (100, 0, 0));
        assert!(raw.records.data.is_empty() && raw.truth.is_none() && raw.weights.is_empty());
        p.branch_w[0] = -0.1;
        assert_eq!(run(&p, 100, ALL).weights.len(), 100, "a signed Pauli table runs here, a weight a shot");
        p.branch_ops[0] = [OP_S as u32, 0];
        assert!(matches!(sample(&p, 100, SEED, ALL), Err(Error::Unsupported(_))), "a signed Clifford table is the shot path's");
    }

    // q0: |+> under exact damping (T2 > T1), (1 - g - z) rho + g |0><0| + z Z rho Z with z < 0, read in X: (g + 2 z) / 2.
    // q1: |1> under it, read in Z: 1 - g. q2: |+> under it, read in Z: (1 - g) / 2. q4: |0> under X and Z at 0.6, identity -0.2: 0.6.
    // q3: |+> dephased by 0.2, then by -0.1 (a waiting Pauli table), read in X: (1 - 0.6 * 1.2) / 2.
    #[test]
    fn signed_tables_carry_their_weights() {
        let (g0, z) = (0.2, -0.05);
        let ops = vec![
            g(OP_H, 0, NONE), site(0, NONE, 0), g(OP_H, 0, NONE), m(M, 0, 0),
            g(OP_X, 1, NONE), site(1, NONE, 0), m(M, 1, 0),
            g(OP_H, 2, NONE), site(2, NONE, 0), m(M, 2, 0),
            g(OP_H, 3, NONE), site(3, NONE, 1), site(3, NONE, 2), g(OP_H, 3, NONE), m(M, 3, 0),
            site(4, NONE, 3), m(M, 4, 0),
        ];
        let p = program(5, ops, &[&[(z, &[Z]), (g0, &[RESET]), (0.0, &[RESET, X])], &[(0.2, &[Z])], &[(-0.1, &[Z])], &[(0.6, &[X]), (0.6, &[Z])]]);
        assert_eq!(p.path(), Path::Frame);
        let raw = run(&p, SHOTS, ALL);
        let w = &raw.weights;
        let gamma = (1.0 - g0 - z) + g0 + z.abs();
        let w0 = gamma.powi(3) * 1.2 * 1.4;
        assert!(w.len() == SHOTS && w.iter().all(|x| (x.abs() - w0).abs() < 1e-12), "every shot weighs +-gamma over its sites");
        for (q, want) in [(0, (g0 + 2.0 * z) / 2.0), (1, 1.0 - g0), (2, (1.0 - g0) / 2.0), (3, (1.0 - 0.6 * 1.2) / 2.0), (4, 0.6)] {
            let v: Vec<f64> = (0..SHOTS).map(|s| if raw.records.get(s, q) { w[s] } else { 0.0 }).collect();
            let mean = v.iter().sum::<f64>() / SHOTS as f64;
            let sd = (v.iter().map(|x| (x - mean).powi(2)).sum::<f64>() / (SHOTS - 1) as f64 / SHOTS as f64).sqrt();
            assert!((mean - want).abs() < 5.0 * sd + 1e-12, "qubit {q}: {mean} +- {sd} is not {want}");
        }
        let t = run(&p, 2000, TRUTH).truth.unwrap();
        let faults = |s: usize| &t.faults[t.fault_ptr[s] as usize..t.fault_ptr[s + 1] as usize];
        let struck: Vec<u32> = (0..2000).filter(|&s| faults(s).iter().any(|f| f[0] != 3)).map(|s| s as u32).collect();
        assert!(!struck.is_empty() && t.lost == struck, "site 3 is the one positive table");
        let mut q = p.clone();
        couple(&mut q, &[0.0, 1.0], &[0.5, 0.5], 1.0);
        assert_eq!(q.path(), Path::Shot);
        let mut q = p.clone();
        q.ops.insert(0, site(0, NONE, p.n_tables() as u32));
        (q.table_ptr, q.branch_w, q.branch_ops, q.branch_ptr) = ([&q.table_ptr[..], &[q.branch_w.len() as u32 + 1]].concat(), [&q.branch_w[..], &[0.1]].concat(), [&q.branch_ops[..], &[[OP_H as u32, 0]]].concat(), [&q.branch_ptr[..], &[q.branch_ops.len() as u32 + 1]].concat());
        assert_eq!(q.path(), Path::Shot);
    }
}
