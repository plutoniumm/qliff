//! qliff-correlated: correlated (two-pass) matching (Fowler, arXiv 1310.0863; reference: PyMatching 2.3's
//! `enable_correlations`). Pass 2 rematches with each partner b of a pass-1 edge a lifted to
//! P(b | a) = P(a parent of both fired) / P(a parent of a fired), capped at 1/2; parents come from `origin`.
use qliff_core::decode::per_shot;
use qliff_core::error::invalid;
use qliff_core::{BitRows, Decoded, Decoder, Dem, Result};
use qliff_mwpm::{Mwpm, NONE};
use std::collections::BTreeMap;

#[cfg(feature = "py")]
pub mod py;

/// An edge by its ends: (u, v) with u < v, or (u, NONE) to the boundary.
type Edge = (u32, u32);

/// Two-pass correlated matching; the model must carry `origin` (qliff_dem::graphlike).
pub struct Correlated {
    matcher: Mwpm,
    /// Edges with partners, ascending; `causes[i]`'s lifts are `rules[rule_ptr[i]..rule_ptr[i + 1]]`.
    causes: Vec<Edge>,
    /// Node u's causes (u the lesser end) are `causes[by_node[u]..by_node[u + 1]]`.
    by_node: Vec<u32>,
    rule_ptr: Vec<u32>,
    rules: Vec<(u32, i32)>,
}

/// `p` becomes the probability that an odd number of it and an independent cause `q` fired.
fn xor(p: &mut f64, q: f64) {
    *p = *p + q - 2.0 * *p * q;
}

impl Correlated {
    pub fn new(dem: &Dem) -> Result<Self> {
        // mwpm's refusals are ours: a hyperedge, more than 64 observables
        let matcher = Mwpm::new(dem)?.with_paths();
        if dem.origin.len() != dem.len() {
            let rule = "name the parent of each row in origin (decode on dem.graphlike())";
            return invalid("the model correlated decodes", rule, dem.origin.len());
        }
        // `fired[a]`: P(a parent of edge a fired); `both[(a, b)]`: P(a parent of a and b fired)
        let (mut fired, mut both) = (BTreeMap::<Edge, f64>::new(), BTreeMap::<(Edge, Edge), f64>::new());
        let (mut m, mut parts) = (0, Vec::new());
        for parent in dem.origin.chunk_by(|a, b| a == b) {
            // every part carries its parent's probability, so the first row's stands for all
            let p = dem.p[m];
            parts.clear();
            parts.extend((m..m + parent.len()).filter_map(|k| match *dem.dets(k) {
                [u] => Some((u, NONE)),
                [u, v] => Some((u, v)),
                _ => None,
            }));
            m += parent.len();
            if p <= 0.0 {
                continue;
            }
            for (i, &a) in parts.iter().enumerate() {
                xor(fired.entry(a).or_insert(0.0), p);
                for &b in parts[i + 1..].iter().filter(|&&b| b != a) {
                    xor(both.entry((a, b)).or_insert(0.0), p);
                    xor(both.entry((b, a)).or_insert(0.0), p);
                }
            }
        }
        let (mut causes, mut rule_ptr, mut rules) = (Vec::new(), vec![0u32], Vec::new());
        for (&(a, b), &joint) in &both {
            if fired[&a] <= 0.0 {
                continue;
            }
            if causes.last() != Some(&a) {
                causes.push(a);
                rule_ptr.push(rules.len() as u32);
            }
            // PyMatching's cap: a correlation never makes an edge likelier than not
            rules.extend(matcher.lifts(b.0, b.1, (joint / fired[&a]).min(0.5)));
            *rule_ptr.last_mut().unwrap() = rules.len() as u32;
        }
        let n = dem.n_detectors;
        let by_node = (0..=n).map(|u| causes.partition_point(|c| c.0 < u) as u32).collect();
        Ok(Correlated { matcher, causes, by_node, rule_ptr, rules })
    }
}

impl Decoder for Correlated {
    fn n_detectors(&self) -> usize {
        self.matcher.n_detectors()
    }

    fn n_observables(&self) -> usize {
        self.matcher.n_observables()
    }

    fn decode(&self, syndromes: BitRows<'_>) -> Result<Decoded> {
        let init = || (self.matcher.scratch(), Vec::new(), Vec::new());
        per_shot(syndromes, self.n_detectors(), self.n_observables(), false, init, |(scratch, used, lifted), fired, prediction, _| {
            let Some((mut obs, _)) = self.matcher.shot(scratch, fired, [], Some(used)) else {
                return Ok(());
            };
            lifted.clear();
            lifted.extend(used.iter().filter_map(|&(u, v)| {
                let lo = self.by_node[u as usize] as usize;
                self.causes[lo..self.by_node[u as usize + 1] as usize].binary_search_by_key(&v, |c| c.1).ok().map(|i| lo + i)
            }));
            // pass 2, skipped when nothing is lifted: it would repeat pass 1
            if !lifted.is_empty() {
                let rules = lifted.iter().flat_map(|&i| &self.rules[self.rule_ptr[i] as usize..self.rule_ptr[i + 1] as usize]);
                let Some(second) = self.matcher.shot(scratch, fired, rules.copied(), None) else {
                    return Ok(());
                };
                obs = second.0;
            }
            for (i, byte) in prediction.iter_mut().enumerate() {
                *byte = (obs >> (8 * i)) as u8;
            }
            Ok(())
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use qliff_core::rng::Rng;
    use qliff_core::{BitMat, Error};

    fn model(n: u32, rows: &[(Vec<u32>, Vec<u32>, f64)], origin: Vec<u32>) -> Dem {
        let mut dem = Dem { n_detectors: n, n_observables: 2, det_ptr: vec![0], obs_ptr: vec![0], origin, ..Dem::default() };
        for (dets, obs, p) in rows {
            dem.p.push(*p);
            dem.det.extend_from_slice(dets);
            dem.obs.extend_from_slice(obs);
            dem.det_ptr.push(dem.det.len() as u32);
            dem.obs_ptr.push(dem.obs.len() as u32);
        }
        dem.check().unwrap();
        dem
    }

    fn decode(decoder: &impl Decoder, syndromes: &[&[u32]]) -> Vec<u8> {
        let mut syn = BitMat::zeros(syndromes.len(), decoder.n_detectors());
        for (s, fired) in syndromes.iter().enumerate() {
            for &d in *fired {
                syn.set(s, d as usize, true);
            }
        }
        decoder.decode(syn.as_rows()).unwrap().predictions.data
    }

    fn qubit(swap: bool, together: bool) -> Dem {
        let s = if swap { 2 } else { 0 };
        let (near, far) = (vec![s, s + 1], vec![2 - s, 3 - s]);
        let rows = [
            (near.clone(), vec![], 0.1),
            (near, vec![], 0.04),
            (far.clone(), vec![], 0.04),
            (far.clone(), vec![], 0.001),
            (vec![far[0]], vec![s / 2], 0.2),
            (vec![far[1]], vec![], 0.2),
        ];
        model(4, &rows, if together { vec![0, 1, 1, 2, 3, 4] } else { (0..6).collect() })
    }

    #[test]
    fn a_fired_part_makes_its_partner_cheap() {
        for swap in [false, true] {
            let s = if swap { 2 } else { 0 };
            let (near, far, flip) = ([s, s + 1], [2 - s, 3 - s], 1u8 << (s / 2));
            let syndromes: [&[u32]; 5] = [&[0, 1, 2, 3], &far, &near, &[], &near[..1]];
            // far edge alone 0.041: 2 ln 4 < ln 23.4, so the boundary wins
            let together = qubit(swap, true);
            assert_eq!(decode(&Mwpm::new(&together).unwrap(), &syndromes), [flip, flip, 0, 0, 0]);
            // pass 1 lifts the far edge to 0.04 / 0.132: ln 2.3 < 2 ln 4
            assert_eq!(decode(&Correlated::new(&together).unwrap(), &syndromes), [0, flip, 0, 0, 0]);
            let apart = qubit(swap, false);
            assert_eq!(decode(&Correlated::new(&apart).unwrap(), &syndromes), [flip, flip, 0, 0, 0]);
        }
    }

    #[test]
    fn a_pair_nearer_the_boundary_than_each_other() {
        for (near, far) in [(0, 1), (1, 0)] {
            let rows = [(vec![near], vec![0], 0.2), (vec![0, 1], vec![], 0.01), (vec![far], vec![], 1e-4)];
            let syndromes: [&[u32]; 4] = [&[0, 1], &[near], &[far], &[]];
            // ln 99 < ln 4 + ln 9999: the pair is one edge
            let apart = model(2, &rows, vec![0, 1, 2]);
            assert_eq!(decode(&Mwpm::new(&apart).unwrap(), &syndromes), [0, 1, 1, 0], "near {near}");
            assert_eq!(decode(&Correlated::new(&apart).unwrap(), &syndromes), [0, 1, 1, 0], "near {near}");
            // parts of one parent lift each other to 0.01 / 0.01, capped at 1/2: weight 0; ln 4 + 0 < ln 99
            let mut rows = rows;
            rows[2].2 = 0.01;
            let together = model(2, &rows, vec![0, 1, 1]);
            assert_eq!(decode(&Mwpm::new(&together).unwrap(), &syndromes), [0, 1, 0, 0], "near {near}");
            assert_eq!(decode(&Correlated::new(&together).unwrap(), &syndromes), [1, 1, 1, 0], "near {near}");
        }
    }

    #[test]
    fn without_correlations_it_is_mwpm() {
        let mut rng = Rng::new(20);
        for trial in 0..20 {
            let n = 30 + (rng.next_u64() % 30) as u32;
            let mut rows = vec![(vec![], vec![1], 0.7)];
            for u in 0..n {
                for v in u + 1..=n {
                    if rng.next_f64() > 8.0 / n as f64 {
                        continue;
                    }
                    let dets = if v == n { vec![u] } else { vec![u, v] };
                    for _ in 0..1 + (rng.next_u64() % 8 == 0) as usize {
                        let p = if rng.next_u64() % 16 == 0 { 0.55 + 0.4 * rng.next_f64() } else { 0.01 + 0.3 * rng.next_f64() };
                        rows.push((dets.clone(), (0..2).filter(|_| rng.next_bool()).collect(), p));
                    }
                }
            }
            let mut dem = Dem::from_rows(n, 2, rows);
            dem.origin = (0..dem.len() as u32).collect();
            let mut syn = BitMat::zeros(300, n as usize);
            for s in 0..300 {
                (0..n as usize).filter(|_| rng.next_u64() % 10 == 0).for_each(|d| syn.set(s, d, true));
            }
            let (plain, two) = (Mwpm::new(&dem).unwrap(), Correlated::new(&dem).unwrap());
            assert!(two.rules.is_empty(), "trial {trial}");
            assert_eq!(two.decode(syn.as_rows()).unwrap(), plain.decode(syn.as_rows()).unwrap(), "trial {trial}");
        }
    }

    #[test]
    fn needs_origin() {
        let plain = Dem::from_rows(2, 1, vec![(vec![0, 1], vec![0], 0.1)]);
        assert!(matches!(Correlated::new(&plain), Err(Error::Invalid(m)) if m.contains("origin")));
        let hyper = model(3, &[(vec![0, 1, 2], vec![], 0.1)], vec![0]);
        assert!(matches!(Correlated::new(&hyper), Err(Error::Invalid(m)) if m.contains("mwpm")));
    }
}
