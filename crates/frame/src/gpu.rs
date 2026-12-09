//! The frame path on a GPU, for detectors and observables of programs of Pauli faults alone. A Pauli fault
//! flips a fixed set of output bits, so the op stream is walked backward once (`Sigs::new`), and a shot is
//! the XOR of the sets of the faults it draws, by a jump over (site, shot). f32 on the device (Metal has no
//! f64), each rate within ~1e-6. Records stay on the CPU, where a random outcome's dense set is drawn 64
//! shots a word. The read-back is still copied into a staging buffer; avoiding it needs CubeCL to keep
//! wgpu's MAPPABLE_PRIMARY_BUFFERS.
use qliff_core::bits::width;
use qliff_core::gpu::{self, arg, launch_size, up, up_f32, Job};
use qliff_core::program::NONE;
use rayon::prelude::*;
use std::collections::HashMap;

use cubecl::prelude::*;

use crate::{Op, Plan};

pub(crate) mod walk;

/// From 2^15 shots, on the device asked for, or by `gpu::take`'s cost model for auto.
pub(crate) fn worth(plan: &Plan, shots: usize) -> bool {
    if !gpu::wanted() || shots < 1 << 15 {
        return false;
    }
    let sites = plan.gpu.get_or_init(|| Sigs::new(plan)).as_ref().map_or(0, |s| s.sb.len() - 1);
    sites > 0 && gpu::take(gpu::Work::Frame { ops: sites, shots })
}

/// A set's entries are bits of a detector row, or with bit 31 set of an observable row.
pub(crate) struct Sigs {
    /// Per rate group (CSR), its first site, and its jump scale -1 / ln(1 - p).
    gptr: Vec<u32>,
    gscale: Vec<f32>,
    /// Per site (CSR) its first branch; per branch its cumulative weight and (CSR) its first entry in `sig`.
    sb: Vec<u32>,
    bcum: Vec<f32>,
    sp: Vec<u32>,
    sig: Vec<u32>,
    ng: u32,
}

struct Fault {
    p: f64,
    branches: Vec<(f64, Vec<u32>)>,
}

fn ones(row: &[u64], out: &mut Vec<u32>) {
    for (w, &x) in row.iter().enumerate() {
        let mut x = x;
        while x != 0 {
            out.push((w * 64) as u32 + x.trailing_zeros());
            x &= x - 1;
        }
    }
}

/// The symmetric difference of sorted lists.
fn sum(lists: &[&[u32]]) -> Vec<u32> {
    let mut all: Vec<u32> = lists.iter().flat_map(|l| l.iter().copied()).collect();
    all.sort_unstable();
    let mut out = Vec::with_capacity(all.len());
    for x in all {
        if out.last() == Some(&x) {
            out.pop();
        } else {
            out.push(x);
        }
    }
    out
}

impl Sigs {
    pub(crate) fn new(plan: &Plan) -> Option<Sigs> {
        let (p, want) = (&*plan.p, plan.want);
        if want.truth || want.records || plan.leaky || plan.signed || plan.lossy || plan.cliff || plan.peeks || plan.fed || !plan.chains.is_empty() || !plan.cross.is_empty() {
            return None;
        }
        let [wd, wo] = [plan.n_det, plan.n_obs].map(|n| n.div_ceil(32));
        let stride = wd + wo;
        if stride == 0 {
            return None;
        }
        // an output plane's bit: detector j is parity plane j, observable k plane n_det + k
        let plane_bit = |to: u32| if (to as usize) < plan.n_det { to } else { (32 * wd) as u32 + to - plan.n_det as u32 };
        let ow = (32 * stride).div_ceil(64);
        let np = 2 * p.n_qubits as usize;
        // sens[plane]: the output bits a flip of that plane here would flip
        let mut sens = vec![0u64; np * ow];
        let row = |q: u32| q as usize * ow..(q as usize + 1) * ow;
        let mut starts = vec![0u32; plan.flush.len()];
        let mut last = vec![0u32; plan.rates.len()];
        for (e, &[ri, end]) in plan.flush.iter().enumerate() {
            starts[e] = last[ri as usize];
            last[ri as usize] = end;
        }
        let mut faults: Vec<Fault> = Vec::new();
        let (mut tmp, mut lists): (Vec<u64>, [Vec<u32>; 4]) = (vec![0; ow], Default::default());
        let site = |o: &crate::Site, sens: &[u64], lists: &mut [Vec<u32>; 4], faults: &mut Vec<Fault>| -> Option<()> {
            let r = &plan.rates[o.rate as usize];
            let t = &plan.tables[r.table as usize];
            if !t.plain || t.signed || r.modset != NONE || r.span != 0.0 {
                return None;
            }
            if r.base[0] <= 0.0 {
                return Some(());
            }
            let hits = &plan.hits[t.first..t.first + t.n];
            for (i, l) in lists.iter_mut().enumerate() {
                l.clear();
                if hits.iter().any(|h| h[i] != 0) {
                    ones(&sens[row(o.pl[i])], l);
                }
            }
            let cum = &plan.cum[t.first..t.first + t.n];
            let branches = (0..t.n)
                .map(|b| {
                    let pick: Vec<&[u32]> = (0..4).filter(|&i| hits[b][i] != 0).map(|i| lists[i].as_slice()).collect();
                    (cum[b] - if b > 0 { cum[b - 1] } else { 0.0 }, sum(&pick))
                })
                .collect();
            faults.push(Fault { p: r.base[0] / t.f, branches });
            Some(())
        };
        for op in plan.ops.iter().rev() {
            match *op {
                Op::Xor(first, count) => {
                    for &[to, from] in plan.xors[first as usize..(first + count) as usize].iter().rev() {
                        tmp.copy_from_slice(&sens[row(to)]);
                        sens[row(from)].iter_mut().zip(&tmp).for_each(|(a, b)| *a ^= b);
                    }
                }
                Op::Meas(m) => {
                    let m = &plan.meas[m as usize];
                    if m.fail != 0 || m.see != NONE || m.keep != NONE || m.cross[1] != 0 {
                        return None;
                    }
                    if m.clear {
                        sens[row(m.x)].fill(0);
                        sens[row(m.z)].fill(0);
                    }
                    if m.slot != NONE {
                        let mut o: Vec<u32> = plan.feeds[m.feed[0] as usize..(m.feed[0] + m.feed[1]) as usize].iter().map(|&to| plane_bit(to)).collect();
                        o.sort_unstable();
                        let o = sum(&[&o]);
                        let x = &mut sens[row(m.x)];
                        o.iter().for_each(|&b| x[b as usize / 64] ^= 1 << (b % 64));
                        if m.readout != 0 {
                            let r = m.readout as usize - 1;
                            // a readout that flips by the outcome it meets stays on the CPU, which has the records in time order
                            if plan.rhi[r][0] != plan.rhi[r][1] || p.rec_modset(r).is_some() {
                                return None;
                            }
                            faults.push(Fault { p: plan.rhi[r][0], branches: vec![(1.0, o)] });
                        }
                    }
                    if m.kick != NONE {
                        tmp.fill(0);
                        for &k in &plan.kicks[m.kick as usize] {
                            tmp.iter_mut().zip(&sens[row(k)]).for_each(|(a, b)| *a ^= b);
                        }
                        let mut o = Vec::new();
                        ones(&tmp, &mut o);
                        faults.push(Fault { p: 0.5, branches: vec![(1.0, o)] });
                    }
                }
                Op::Noise(o) => site(&o, &sens, &mut lists, &mut faults)?,
                Op::Flush(k) => {
                    for e in plan.flush_ptr[k as usize] as usize..plan.flush_ptr[k as usize + 1] as usize {
                        let [ri, end] = plan.flush[e];
                        let first = plan.rates[ri as usize].first as usize;
                        for i in starts[e] as usize..end as usize {
                            site(&plan.batch[first + i], &sens, &mut lists, &mut faults)?;
                        }
                    }
                }
                _ => return None,
            }
        }
        // a branch that flips nothing is dropped, and its rate with it
        let mut groups: HashMap<u64, Vec<usize>> = HashMap::new();
        let mut kept: Vec<(f64, Vec<(f64, Vec<u32>)>)> = Vec::new();
        for f in faults.into_iter().rev() {
            let live: Vec<(f64, Vec<u32>)> = f.branches.into_iter().filter(|b| !b.1.is_empty() && b.0 > 0.0).collect();
            let w: f64 = live.iter().map(|b| b.0).sum();
            if live.is_empty() || w <= 0.0 {
                continue;
            }
            let rate = (f.p * w).min(1.0);
            groups.entry(rate.to_bits()).or_default().push(kept.len());
            kept.push((w, live));
        }
        let mut g: Vec<(u64, Vec<usize>)> = groups.into_iter().collect();
        g.sort_unstable_by_key(|x| x.1[0]);
        let mut s = Sigs { gptr: vec![0], gscale: Vec::new(), sb: vec![0], bcum: Vec::new(), sp: vec![0], sig: Vec::new(), ng: 0 };
        for (rate, sites) in g {
            let rate = f64::from_bits(rate);
            s.gscale.push((-1.0 / (-rate).ln_1p()) as f32);
            for i in sites {
                let (w, live) = &kept[i];
                let mut acc = 0.0;
                for (bw, bits) in live {
                    acc += bw;
                    s.bcum.push((acc / w) as f32);
                    let obs = (32 * wd) as u32;
                    s.sig.extend(bits.iter().map(|&b| if b < obs { b } else { 1 << 31 | (b - obs) }));
                    s.sp.push(s.sig.len() as u32);
                }
                s.sb.push(s.bcum.len() as u32);
            }
            s.gptr.push(s.sb.len() as u32 - 1);
        }
        // no array goes to the device empty
        for v in [&mut s.bcum] {
            if v.is_empty() {
                v.push(0.0);
            }
        }
        s.ng = s.gscale.len() as u32;
        if s.gscale.is_empty() {
            s.gscale.push(0.0);
        }
        if s.sig.is_empty() {
            s.sig.push(0);
        }
        Some(s)
    }
}

/// The bit tables, or None for the CPU path; one launch's read-back is handed back uncopied.
pub(crate) fn sample_owned(plan: &Plan, shots: usize, seed: u64) -> Option<[crate::Owned; 3]> {
    let s = plan.gpu.get_or_init(|| Sigs::new(plan)).as_ref()?;
    let (p, want) = (&*plan.p, plan.want);
    let widths = [(want.detectors, p.n_detectors()), (want.observables, p.n_observables())].map(|(on, n)| if on { width(n) } else { 0 });
    let [d, o] = gpu::run(&mut Shoot { s, shots, seed, widths })?;
    Some([d, o, Box::new(Vec::new())])
}

pub(crate) fn sample(plan: &Plan, shots: usize, seed: u64, out: [&mut [u8]; 3]) -> Option<()> {
    let t = sample_owned(plan, shots, seed)?;
    for (o, t) in out.into_iter().zip(&t) {
        let t: &[u8] = (**t).as_ref();
        if o.len() != t.len() {
            return None;
        }
        o.par_chunks_mut(1 << 20).zip(t.par_chunks(1 << 20)).for_each(|(o, t)| o.copy_from_slice(t));
    }
    Some(())
}

struct Shoot<'a> {
    s: &'a Sigs,
    shots: usize,
    seed: u64,
    widths: [usize; 2],
}

/// A read-back's first `len` bytes (the device pads a buffer to whole words).
struct Head(cubecl::bytes::Bytes, usize);

impl AsRef<[u8]> for Head {
    fn as_ref(&self) -> &[u8] {
        &self.0[..self.1]
    }
}

impl Job for Shoot<'_> {
    type Out = [crate::Owned; 2];

    fn run<R: Runtime>(&mut self, c: &ComputeClient<R>) -> Option<[crate::Owned; 2]> {
        let s = self.s;
        let [wd, wo] = self.widths;
        // shots a thread: a multiple of 4, so no two threads' rows share a word
        let per = (s.ng as usize / 8).clamp(4, 32).min((self.shots >> 16).max(4)) / 4 * 4;
        let page = c.properties().memory.max_page_size as usize;
        let bn = (page / wd.max(wo).max(1)) / per * per;
        if bn == 0 {
            return None;
        }
        let v = [&s.gptr, &s.sb, &s.sp, &s.sig].map(|v| (up(c, v), v.len()));
        let f = [&s.gscale, &s.bcum].map(|v| (up_f32(c, v), v.len()));
        let mut got: [Vec<cubecl::bytes::Bytes>; 2] = Default::default();
        // a display's GPU (not CUDA) sizes each dispatch from the rate met so far
        let (display, unit) = (R::name(c) != "cuda", (s.sb.len().max(1)) as f64);
        let (mut lo, mut sizes) = (0, Vec::new());
        while lo < self.shots {
            let mut n = bn.min(self.shots - lo);
            if display {
                n = n.min((PACE.items(0, unit) / per).max(1) * per);
            }
            let clock = std::time::Instant::now();
            let words = [wd, wo].map(|w| (n * w).div_ceil(4).max(1));
            let rows = words.map(|k| c.empty(4 * k));
            let (cc, cd) = launch_size(c, n.div_ceil(per));
            let back = gpu::watch(|| {
                shoot::launch::<R>(
                    c,
                    cc,
                    cd,
                    arg::<R, u32>(&v[0].0, v[0].1),
                    arg::<R, f32>(&f[0].0, f[0].1),
                    arg::<R, u32>(&v[1].0, v[1].1),
                    arg::<R, f32>(&f[1].0, f[1].1),
                    arg::<R, u32>(&v[2].0, v[2].1),
                    arg::<R, u32>(&v[3].0, v[3].1),
                    arg::<R, u32>(&rows[0], words[0]),
                    arg::<R, u32>(&rows[1], words[1]),
                    wd as u32,
                    wo as u32,
                    s.ng,
                    n as u32,
                    per as u32,
                    self.seed as u32,
                    (self.seed >> 32) as u32,
                    (lo / per) as u32,
                );
                gpu::wait(c.read_async(rows.to_vec()))?.ok()
            });
            let mut back = back?;
            if display {
                PACE.seen(0, unit, n as f64, clock.elapsed());
            }
            got[1].push(back.pop()?);
            got[0].push(back.pop()?);
            sizes.push(n);
            lo += n;
        }
        let shots = self.shots;
        Some([0, 1].map(|t| -> crate::Owned {
            let w = self.widths[t];
            let parts = std::mem::take(&mut got[t]);
            if parts.len() == 1 {
                return Box::new(Head(parts.into_iter().next().expect("one launch"), shots * w));
            }
            let mut out = vec![0u8; shots * w];
            let mut at = 0;
            for (p, &n) in parts.iter().zip(&sizes) {
                out[at..at + n * w].copy_from_slice(&p[..n * w]);
                at += n * w;
            }
            Box::new(out)
        }))
    }
}

static PACE: gpu::Pace = gpu::Pace::new();

/// murmur3's finaliser: a bijection of u32 that every input bit reaches.
#[cube]
fn mix(x: u32) -> u32 {
    let mut h = x;
    h ^= h >> 16;
    h *= 0x85eb_ca6bu32;
    h ^= h >> 13;
    h *= 0xc2b2_ae35u32;
    h ^= h >> 16;
    h
}

/// xoshiro128** (Blackman and Vigna): 32 bits, the state moved on.
#[cube]
fn next(s: &mut Array<u32>) -> u32 {
    let x = s[1usize] * 5;
    let out = ((x << 7) | (x >> 25)) * 9;
    let t = s[1usize] << 9;
    s[2usize] ^= s[0usize];
    s[3usize] ^= s[1usize];
    s[1usize] ^= s[2usize];
    s[0usize] ^= s[3usize];
    s[2usize] ^= t;
    s[3usize] = (s[3usize] << 11) | (s[3usize] >> 21);
    out
}

/// floor(E * scale), E a unit exponential, capped at u32::MAX: P(gap >= k) = (1 - p)^k. E = -ln(1 - v) is
/// 2 atanh(v / (2 - v)) by its series for v <= 1/2 (no log near 1, where Metal's fast log is off by 2^-21),
/// -ln(w) for w = 1 - v < 1/2 (exact from the bits): a few ulps either way.
#[cube]
fn gap(s: &mut Array<u32>, scale: f32) -> u32 {
    let x = next(s);
    let w = (f32::cast_from(!x) + f32::new(0.5)) * f32::new(2.328_306_4e-10);
    let mut e = -w.ln();
    if x < 0x8000_0000u32 {
        let v = (f32::cast_from(x) + f32::new(0.5)) * f32::new(2.328_306_4e-10);
        let a = v / (f32::new(2.0) - v);
        let a2 = a * a;
        let poly = f32::new(1.0) + a2 * (f32::new(0.333_333_34) + a2 * (f32::new(0.2) + a2 * (f32::new(0.142_857_15) + a2 * (f32::new(0.111_111_11) + a2 * (f32::new(0.090_909_09) + a2 * f32::new(0.076_923_08))))));
        e = f32::new(2.0) * a * poly;
    }
    // capped at 4e9, past every (site, shot) of a launch; a group of more than 4e9 would be wrong
    u32::cast_from((e * scale).min(f32::new(4.0e9)))
}

/// A table's bit b of shot s is bit b & 7 of byte s * w + b / 8; thread `t0 + ABSOLUTE_POS` seeds it.
#[cube(launch)]
#[allow(clippy::too_many_arguments)]
fn shoot(gptr: &Array<u32>, gscale: &Array<f32>, sb: &Array<u32>, bcum: &Array<f32>, sp: &Array<u32>, sig: &Array<u32>, od: &mut Array<u32>, oo: &mut Array<u32>, wd: u32, wo: u32, ng: u32, shots: u32, per: u32, seed0: u32, seed1: u32, t0: u32) {
    let th = ABSOLUTE_POS as u32;
    let first = th * per;
    if first >= shots {
        terminate!();
    }
    let ns = if shots - first < per { shots - first } else { per };
    let mut st = Array::<u32>::new(4usize);
    let a = mix((t0 + th) ^ seed0);
    let b = mix(a ^ seed1);
    let c = mix(b ^ 0x9e37_79b9u32);
    st[0usize] = a;
    st[1usize] = b;
    st[2usize] = c;
    st[3usize] = mix(c ^ 0x7f4a_7c15u32) | 1;
    // whole words, as `per` is a multiple of 4 rows
    for j in (first * wd / 4) as usize..((first + ns) * wd).div_ceil(4) as usize {
        od[j] = 0u32;
    }
    for j in (first * wo / 4) as usize..((first + ns) * wo).div_ceil(4) as usize {
        oo[j] = 0u32;
    }
    for g in 0usize..ng as usize {
        let lo = gptr[g];
        let n = (gptr[g + 1] - lo) * ns;
        let scale = gscale[g];
        let mut at = gap(&mut st, scale);
        while at < n {
            let i = lo + at / ns;
            let shot = first + at % ns;
            let mut br = sb[i as usize];
            let end = sb[i as usize + 1];
            if end - br > 1 {
                let u = f32::cast_from(next(&mut st) >> 8) * f32::new(5.960_464_5e-8);
                while br + 1 < end && u >= bcum[br as usize] {
                    br += 1;
                }
            }
            for e in sp[br as usize] as usize..sp[br as usize + 1] as usize {
                let x = sig[e];
                let bit = x & 0x7fff_ffffu32;
                if x < 0x8000_0000u32 {
                    let byte = shot * wd + bit / 8;
                    od[(byte / 4) as usize] ^= 1u32 << ((byte % 4) * 8 + bit % 8);
                } else {
                    let byte = shot * wo + bit / 8;
                    oo[(byte / 4) as usize] ^= 1u32 << ((byte % 4) * 8 + bit % 8);
                }
            }
            let k = gap(&mut st, scale);
            if k >= n - at {
                at = n;
            } else {
                at += k + 1;
            }
        }
    }
}
