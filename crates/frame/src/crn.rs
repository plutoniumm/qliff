//! Common random numbers: `run_coupled` is `run_given` with every coin keyed by what it is (a site by its
//! ordinal, a readout by its measurement, a chain step by its place), not by where the plan files it, so
//! the same seed at nearby rates gives nearly the same shots. Construction: `qliff_shot::crn`.
use super::*;
use qliff_core::error::invalid;
use qliff_shot::crn::{field, key, lam, uniform, CROSS, FAIL, LWAY, RAISED, READOUT, SITE, START, STEP};
use qliff_core::rng::{splitmix_finalize, GOLDEN};

/// A hair over `e`, so a coin drawn up to it passes every uniform under `e` despite rounding in `lam`, `uniform`.
fn over(e: f64) -> f64 {
    e * (1.0 + 1e-9)
}

fn coin(key: u64, s: usize) -> Rng {
    Rng::new(splitmix_finalize(key ^ (s as u64 + 1).wrapping_mul(GOLDEN)))
}

/// `visit` gets the block's shot index, not the unit's.
fn fields(seeds: &[u64], shots: usize, kind: u64, id: u64, lam: f64, taken: &mut Vec<u64>, mut visit: impl FnMut(usize, f64, Rng)) {
    for (u, &seed) in seeds.iter().enumerate() {
        field(key(seed, kind, id), (shots - u * UNIT).min(UNIT), lam, taken, exp1, |s, x, own| visit(u * UNIT + s, x, own));
    }
}

pub(crate) fn run_coupled(plan: &Plan, shots: usize, seed: u64, out: [&mut [u8]; 3], given: Given) -> Result<Raw> {
    if plan.want.truth {
        return invalid("truth", "be left out of coupled shots (they are for fitting by simulation)", true);
    }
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
    Ok(plan.join(&blocks(plan, shots, seed, [det, obs, rec], [nd, no, nr], given, How::Coupled), shots))
}

impl<'a, const W: usize> Run<'a, W> {
    pub(crate) fn coupled(&mut self, shots: usize, unit: usize, seed: u64, out: [&mut [u8]; 3]) -> Part {
        self.start(shots, unit, seed);
        self.crn = true;
        self.born();
        let plan = self.plan;
        let (mut taken, mut done, mut step) = (Vec::new(), vec![0usize; plan.rates.len()], 0u64);
        for op in &plan.ops {
            match op {
                &Op::Xor(first, count) => xors(&mut self.f, &plan.xors[first as usize..(first + count) as usize]),
                &Op::Cond { x, z, slot } => {
                    for plane in [x, z].into_iter().filter(|&plane| plane != NONE) {
                        xor(&mut self.f[plane as usize], &self.meas[slot as usize]);
                    }
                }
                &Op::Meas(m) => self.read_coupled(m as usize, &mut taken),
                Op::Noise(o) => self.site_coupled(o, &mut taken),
                &Op::Flush(k) => self.flush_coupled(k as usize, &mut taken, &mut done),
                &Op::Step(first, count, mat) => {
                    self.step_coupled(first as usize, count as usize, mat as usize, step, &mut taken);
                    step += 1;
                }
                &Op::Mark(m) => self.mark(m as usize),
                &Op::Peek { chain, bit, qubit } => self.peek(chain as usize, bit, qubit as usize),
                &Op::LWay(k) => self.way_coupled(k as usize, &mut taken),
                &Op::LPre(g) => self.pre(g as usize),
                &Op::LPost(g) => self.post(g as usize),
            }
        }
        self.finish(out)
    }

    #[inline]
    fn most_of(&mut self, modset: u32) -> Option<Most<W>> {
        if modset == NONE {
            return None;
        }
        self.most(modset as usize)
    }

    /// In coupled shots, shot `s`'s draws at this event come from its own stream.
    #[inline]
    pub(crate) fn event(&mut self, kind: u64, id: u64, s: usize) {
        if self.crn {
            self.noise[s >> 6] = coin(key(self.seeds[s >> 6], kind, id), s & 63);
        }
    }

    fn units(&self) -> ([u64; W], usize, usize) {
        (self.seeds, self.sw, self.shots)
    }

    /// Candidates where U < the top rate, kept where U < the shot's own rate.
    fn way_coupled(&mut self, k: usize, taken: &mut Vec<u64>) {
        let plan = self.plan;
        let w = &plan.lways[k];
        if w.top[0] <= 0.0 {
            return;
        }
        // drawn up to the block's most; past the most outside `few`, a point is refused without its multiplier
        let most = self.most_of(w.modset);
        let top = most.map_or(w.top[0], |m| over(w.rate * m.top).min(w.top[0]));
        let (few, rest) = most.map_or(([!0; W], f64::INFINITY), |m| (m.few, lam(over(w.rate * m.rest))));
        let (seeds, sw, shots) = self.units();
        fields(&seeds[..sw], shots, LWAY, k as u64, lam(top), taken, |s, x, own| {
            if w.modset != NONE && x >= rest && few[s >> 6] >> (s & 63) & 1 == 0 {
                return;
            }
            let rate = if w.modset == NONE { w.rate } else { w.rate * self.multiplier(w.modset as usize, s) };
            if w.modset == NONE || uniform(x) < rate.min(1.0) {
                self.noise[s >> 6] = own;
                self.candidate(w, s, rate.min(1.0));
            }
        });
    }

    /// State 0 above, the others below in a fixed order, so a shot keeps its state while the shares move.
    fn born(&mut self) {
        let (plan, sw, shots) = (self.plan, self.sw, self.shots);
        let p = &*plan.p;
        self.epoch += 1;
        self.occ.fill(0);
        for (k, ch) in plan.chains.iter().enumerate() {
            self.st[k * shots..(k + 1) * shots].fill(0);
            self.occ[ch.occ * sw..(ch.occ + 1) * sw].copy_from_slice(&self.valid);
            let low = p.spec_level[ch.lvl] == ch.floor;
            for w in 0..sw {
                self.low[k * sw + w] = if low { self.valid[w] } else { 0 };
            }
        }
        let (given, mut taken) = (self.given, Vec::new());
        for (k, ch) in plan.chains.iter().enumerate().filter(|(_, ch)| ch.of == NONE && !ch.fresh) {
            if let Some(j) = given.chains.iter().position(|&c| c as usize == k) {
                let n = given.chains.len();
                for s in 0..shots {
                    let to = given.states[s * n + j];
                    if to != 0 {
                        self.put(k, s, to);
                    }
                }
                continue;
            }
            let init = &p.spec_init[ch.lvl..ch.lvl + ch.k];
            let seeds = self.seeds;
            fields(&seeds[..sw], shots, START, k as u64, lam(1.0 - init[0]), &mut taken, |s, x, _own| {
                let (u, mut acc) = (uniform(x), 0.0);
                let to = (1..ch.k).find(|&j| {
                    acc += init[j];
                    u < acc
                });
                if let Some(j) = to {
                    self.put(k, s, j as u8);
                }
            });
        }
    }

    /// A fault where U < f lo on every shot, and where V < e = f (M - lo) / (1 - f lo) on shots not struck
    /// (lo: the multiplier with every chain lowest; M: the multiplier now, capped): together f M.
    fn site_coupled(&mut self, o: &Site, taken: &mut Vec<u64>) {
        let plan = self.plan;
        let r = &plan.rates[o.rate as usize];
        let f = plan.tables[r.table as usize].f;
        let (mut hit, (seeds, sw, shots)) = ([0u64; W], self.units());
        // a twin site draws its site's coins (`site_key`)
        let id = plan.p.site_key(o.site as usize) as u64;
        fields(&seeds[..sw], shots, SITE, id, lam(f * r.lo), taken, |s, _x, own| {
            hit[s >> 6] |= 1 << (s & 63);
            self.noise[s >> 6] = own;
            self.fire(s, o, r);
        });
        if r.span > 0.0 {
            let e = |m: f64| over(f * (m.min(r.cap) - r.lo) / (1.0 - f * r.lo)).min(r.up[0]);
            let most = self.most_of(r.modset);
            let (up, few, rest) = most.map_or((r.up[0], [!0; W], f64::INFINITY), |m| (e(m.top), m.few, lam(e(m.rest))));
            fields(&seeds[..sw], shots, RAISED, id, lam(up), taken, |s, x, own| {
                if hit[s >> 6] >> (s & 63) & 1 == 0
                    && (x < rest || few[s >> 6] >> (s & 63) & 1 != 0)
                    && uniform(x) < f * (self.multiplier(r.modset as usize, s).min(r.cap) - r.lo) / (1.0 - f * r.lo)
                {
                    self.noise[s >> 6] = own;
                    self.fire(s, o, r);
                }
            });
        }
    }

    /// `done`: per rate row, the sites earlier flushes took.
    fn flush_coupled(&mut self, k: usize, taken: &mut Vec<u64>, done: &mut [usize]) {
        let (plan, (seeds, sw, shots)) = (self.plan, self.units());
        for &[ri, end] in &plan.flush[plan.flush_ptr[k] as usize..plan.flush_ptr[k + 1] as usize] {
            let r = &plan.rates[ri as usize];
            let t = &plan.tables[r.table as usize];
            let (cum, hits) = (&plan.cum[t.first..t.first + t.n], &plan.hits[t.first..t.first + t.n]);
            let from = std::mem::replace(&mut done[ri as usize], end as usize);
            for o in &plan.batch[r.first as usize + from..r.first as usize + end as usize] {
                fields(&seeds[..sw], shots, SITE, plan.p.site_key(o.site as usize) as u64, lam(t.f), taken, |s, _x, mut own| {
                    let b = t.draw(cum, &mut own);
                    self.pauli(o, s, hits[b]);
                    if plan.turn[t.first + b] {
                        self.wt[s] = -self.wt[s];
                    }
                    if plan.cliff {
                        self.faults.push([s as u32, o.site, b as u32]);
                    }
                });
            }
        }
    }

    /// State 0 is a field over every shot, other states a coin per shot in them, so no rate moves a draw between them.
    fn step_coupled(&mut self, first: usize, count: usize, mat: usize, step: u64, taken: &mut Vec<u64>) {
        let (plan, shots, sw) = (self.plan, self.shots, self.sw);
        let seeds: [u64; W] = std::array::from_fn(|u| key(self.seeds[u], STEP, step));
        let p = &*plan.p;
        let t = &p.mats[p.mat_ptr[mat] as usize..p.mat_ptr[mat + 1] as usize];
        let r0 = plan.row0[mat];
        for k in first..first + count {
            let ch = &plan.chains[k];
            if ch.k < 2 {
                continue;
            }
            let mut moves = std::mem::take(&mut self.moves);
            moves.clear();
            let (st, out) = (&self.st[k * shots..(k + 1) * shots], plan.rows[r0][0]);
            fields(&seeds[..sw], shots, STEP, (k as u64) << 8, lam(out), taken, |s, _x, mut own| {
                if st[s] == 0 {
                    moves.push((s as u32, other(&mut own, &t[..ch.k], 0, out)));
                }
            });
            for i in 1..ch.k {
                let out = plan.rows[r0 + i][0];
                for w in 0..sw {
                    let (mut bits, ki) = (self.occ[(ch.occ + i) * sw + w], key(seeds[w], STEP, (k as u64) << 8 | i as u64));
                    while bits != 0 && out > 0.0 {
                        let s = w * 64 + bits.trailing_zeros() as usize;
                        bits &= bits - 1;
                        let mut own = coin(ki, s & 63);
                        if own.next_f64() < out {
                            moves.push((s as u32, other(&mut own, &t[i * ch.k..(i + 1) * ch.k], i, out)));
                        }
                    }
                }
            }
            for &(s, to) in &moves {
                self.put(k, s as usize, to);
            }
            self.moves = moves;
        }
    }

    fn chance(&self, i: usize, dir: usize, s: usize) -> f64 {
        let p = &*self.plan.p;
        let own = p.rec_row(i)[dir];
        p.rec_modset_dir(i, dir).map_or(own, |m| (own * self.multiplier(m, s)).min(1.0))
    }

    /// `measure` without its three draws (readout flip, reset failure, crosstalk), which are made here on coupled coins.
    fn read_coupled(&mut self, mi: usize, taken: &mut Vec<u64>) {
        let (plan, (seeds, sw, shots)) = (self.plan, self.units());
        let p = &*plan.p;
        let m = &plan.meas[mi];
        // `out`: qubit out; `flag`: flagged lost (no flip on top); `fresh`: leaked here (no reset failure)
        let [out, flag, fresh] = self.measure(&Meas { readout: 0, clear: false, fail: 0, cross: [0, 0], ..*m });
        let bit = |plane: &Plane<W>, s: usize| (plane[s >> 6] >> (s & 63)) & 1 != 0;
        let (n_ro, n_rs) = (p.readouts.len(), p.resets.len());
        let top = |run: &mut Self, i: usize| {
            [0, 1]
                .map(|d| {
                    let hi = plan.rhi[i][d];
                    p.rec_modset_dir(i, d).and_then(|m| run.most(m)).map_or(hi, |m| over(p.rec_row(i)[d] * m.top).min(hi))
                })
                .into_iter()
                .fold(0.0, f64::max)
        };
        if m.slot != NONE && m.readout != 0 {
            // `rec`: the outcome against the reference's, before any readout flip
            let (i, rec, mut flip) = (m.readout as usize - 1, self.rec, [0u64; W]);
            let hi = top(self, i);
            fields(&seeds[..sw], shots, READOUT, mi as u64, lam(hi), taken, |s, x, _own| {
                if uniform(x) < self.chance(i, (bit(&rec, s) != m.one) as usize, s) {
                    flip[s >> 6] |= 1 << (s & 63);
                }
            });
            for w in 0..W {
                flip[w] &= !(out[w] | flag[w]);
            }
            for &to in &plan.feeds[m.feed[0] as usize..(m.feed[0] + m.feed[1]) as usize] {
                xor(&mut self.par[to as usize], &flip);
            }
            if plan.want.records || m.fed {
                xor(&mut self.meas[m.slot as usize], &flip);
            }
        }
        if m.clear {
            let (x, mut up) = (m.x as usize, [0u64; W]);
            if m.fail != 0 {
                let (i, met) = (n_ro + m.fail as usize - 1, self.f[x]);
                let hi = top(self, i);
                fields(&seeds[..sw], shots, FAIL, mi as u64, lam(hi), taken, |s, u, _own| {
                    if uniform(u) < self.chance(i, (bit(&met, s) != m.one) as usize, s) {
                        up[s >> 6] |= 1 << (s & 63);
                    }
                });
            }
            for w in 0..W {
                up[w] &= !(out[w] | fresh[w]);
            }
            (self.f[x], self.f[m.z as usize]) = (up, [0; W]);
            if plan.leaky {
                self.clears(m.q as usize, &out, false, (m.pos as u64) << 2 | 2);
            }
        }
        for c in plan.cross.iter().skip(m.cross[0] as usize).take(m.cross[1] as usize) {
            let (i, [a, b]) = (n_ro + n_rs + c.row as usize, p.xtalk[c.row as usize]);
            let (seen, mut flip) = (self.seen[c.see as usize], [0u64; W]);
            let hi = top(self, i);
            fields(&seeds[..sw], shots, CROSS, (a as u64) << 32 | b as u64, lam(hi), taken, |s, x, _own| {
                if uniform(x) < self.chance(i, bit(&seen, s) as usize, s) {
                    flip[s >> 6] |= 1 << (s & 63);
                }
            });
            for &to in &plan.feeds[c.feed[0] as usize..(c.feed[0] + c.feed[1]) as usize] {
                xor(&mut self.par[to as usize], &flip);
            }
            if c.keep {
                xor(&mut self.meas[c.a as usize], &flip);
            }
        }
    }
}
