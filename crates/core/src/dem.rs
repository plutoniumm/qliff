//! `Dem`: the detector error model. Mechanism `m` fires independently with probability `p[m]`, flipping `dets(m)` and
//! `obss(m)`; sorted by (detectors, observables), no two alike and kept at p = 0, so models of one circuit line up.
use crate::error::{invalid, Error, Result};
use crate::program::NONE;
use std::collections::BTreeMap;

#[derive(Clone, Debug, Default, PartialEq)]
pub struct Dem {
    pub n_detectors: u32,
    pub n_observables: u32,
    pub p: Vec<f64>,
    /// Detector range of each mechanism: `[len + 1]`.
    pub det_ptr: Vec<u32>,
    pub det: Vec<u32>,
    /// Observable range of each mechanism: `[len + 1]`.
    pub obs_ptr: Vec<u32>,
    pub obs: Vec<u32>,
    /// Empty, or for `qliff_dem::graphlike` each row's parent mechanism (a parent's rows fire together).
    pub origin: Vec<u32>,
}

impl Dem {
    pub fn len(&self) -> usize {
        self.p.len()
    }

    pub fn is_empty(&self) -> bool {
        self.p.is_empty()
    }

    #[inline]
    pub fn dets(&self, m: usize) -> &[u32] {
        &self.det[self.det_ptr[m] as usize..self.det_ptr[m + 1] as usize]
    }

    #[inline]
    pub fn obss(&self, m: usize) -> &[u32] {
        &self.obs[self.obs_ptr[m] as usize..self.obs_ptr[m + 1] as usize]
    }

    /// log((1 - p) / p), p clipped to [clip, 1 - clip]: a matching weight, a search cost.
    #[inline]
    pub fn weight(&self, m: usize, clip: f64) -> f64 {
        let p = self.p[m].clamp(clip, 1.0 - clip);
        ((1.0 - p) / p).ln()
    }

    pub fn obs_mask(&self, m: usize) -> Result<u64> {
        if self.n_observables > 64 {
            return invalid("observables for a mask", "number at most 64", self.n_observables);
        }
        Ok(self.obss(m).iter().fold(0u64, |a, &o| a | 1 << o))
    }

    /// Most detectors one mechanism flips; above 2 it is a hyperedge matching cannot take.
    pub fn max_degree(&self) -> usize {
        (0..self.len()).map(|m| self.dets(m).len()).max().unwrap_or(0)
    }

    pub fn is_graphlike(&self) -> bool {
        self.max_degree() <= 2
    }

    /// Matching edges per (u, v, observables), u < v, `NONE` for the boundary: probability and first mechanism;
    /// rows of one signature combine as p + q - 2pq.
    pub fn edges(&self, who: &str) -> Result<BTreeMap<(u32, u32, u64), (f64, u32)>> {
        self.check()?;
        if !self.is_graphlike() {
            let rule = "have at most 2 detectors per mechanism (decode on dem.graphlike())";
            return invalid(&format!("the model {who} decodes"), rule, self.max_degree());
        }
        if self.n_observables > 64 {
            // Observables ride in a u64 mask; past 64, walk the matched paths on a search graph, as PyMatching does.
            return Err(Error::Unsupported(format!("{who} takes at most 64 observables, got {}.", self.n_observables)));
        }
        let mut edges: BTreeMap<(u32, u32, u64), (f64, u32)> = BTreeMap::new();
        for m in (0..self.len()).filter(|&m| self.p[m] > 0.0) {
            let (u, v) = match *self.dets(m) {
                [] => (NONE, NONE),
                [u] => (u, NONE),
                [u, v] => (u, v),
                _ => continue,
            };
            let p = self.p[m];
            edges.entry((u, v, self.obs_mask(m)?)).and_modify(|q| q.0 = q.0 + p - 2.0 * q.0 * p).or_insert((p, m as u32));
        }
        Ok(edges)
    }

    /// Refuses `dem.graphlike()`'s split for a decoder that takes rows as independent (a parent's parts fire together).
    pub fn independent(&self, what: &str) -> Result<()> {
        match self.origin.windows(2).find(|w| w[0] == w[1]) {
            Some(w) => invalid(what, "be the hypergraph, not dem.graphlike() (the rows of one parent fire together)", format!("parent {} in several rows", w[0])),
            None => Ok(()),
        }
    }

    fn key(&self, m: usize) -> (&[u32], &[u32]) {
        (self.dets(m), self.obss(m))
    }

    /// Shapes agree, indices in range, lists ascending, and (without `origin`) the canonical order.
    pub fn check(&self) -> Result<()> {
        let n = self.len();
        let ptr_ok = |ptr: &[u32], len: usize| {
            ptr.len() == n + 1 && ptr[0] == 0 && ptr.windows(2).all(|w| w[0] <= w[1]) && ptr[n] as usize == len
        };
        if !ptr_ok(&self.det_ptr, self.det.len()) || !ptr_ok(&self.obs_ptr, self.obs.len()) {
            return invalid("Dem pointers", &format!("be row pointers over {n} mechanisms"), self.det_ptr.len());
        }
        if let Some((m, p)) = self.p.iter().enumerate().find(|(_, p)| !(0.0..=1.0).contains(*p)) {
            return invalid("Dem probabilities", "be in [0, 1]", format!("{p} (mechanism {m} of {n})"));
        }
        if self.det.iter().any(|&d| d >= self.n_detectors) || self.obs.iter().any(|&o| o >= self.n_observables) {
            return invalid("Dem indices", "be below the detector and observable counts", n);
        }
        let asc = |s: &[u32]| s.windows(2).all(|w| w[0] < w[1]);
        if (0..n).any(|m| !asc(self.dets(m)) || !asc(self.obss(m))) {
            return invalid("Dem rows", "list detectors and observables ascending, each once", n);
        }
        if self.origin.is_empty() {
            if (1..n).any(|m| self.key(m - 1) >= self.key(m)) {
                return invalid("Dem mechanisms", "be sorted by (detectors, observables), no two alike", n);
            }
        } else if self.origin.len() != n || self.origin.windows(2).any(|w| w[0] > w[1]) {
            return invalid("Dem origin", "name a parent per row, ascending", self.origin.len());
        }
        Ok(())
    }

    /// The canonical model from unordered rows; rows of one signature combine as p + q - 2pq.
    pub fn from_rows(n_detectors: u32, n_observables: u32, mut rows: Vec<(Vec<u32>, Vec<u32>, f64)>) -> Dem {
        for r in &mut rows {
            r.0.sort_unstable();
            r.1.sort_unstable();
        }
        rows.sort_by(|a, b| (&a.0, &a.1).cmp(&(&b.0, &b.1)));
        let mut out = Dem { n_detectors, n_observables, det_ptr: vec![0], obs_ptr: vec![0], ..Dem::default() };
        let mut last: Option<(Vec<u32>, Vec<u32>)> = None;
        for (d, o, p) in rows {
            if last.as_ref().is_some_and(|(ld, lo)| *ld == d && *lo == o) {
                let q = out.p.last_mut().unwrap();
                *q = *q + p - 2.0 * *q * p;
                continue;
            }
            out.p.push(p);
            out.det.extend_from_slice(&d);
            out.obs.extend_from_slice(&o);
            out.det_ptr.push(out.det.len() as u32);
            out.obs_ptr.push(out.obs.len() as u32);
            last = Some((d, o));
        }
        out
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn from_rows_is_canonical() {
        let d = Dem::from_rows(
            3,
            1,
            vec![(vec![2, 0], vec![], 0.1), (vec![0], vec![0], 0.2), (vec![0, 2], vec![], 0.1), (vec![0, 1, 2], vec![], 0.3)],
        );
        d.check().unwrap();
        assert_eq!(d.len(), 3);
        assert_eq!(d.dets(0), &[0]);
        // p + q - 2pq = 0.18, up to rounding
        assert_eq!(d.dets(2), &[0, 2]);
        assert!((d.p[2] - 0.18).abs() < 1e-15, "{}", d.p[2]);
        assert!(!d.is_graphlike() && d.obs_mask(0).unwrap() == 1);
    }
}
