//! Shots whose models differ by group (`qliff.codes.adapt`): each group's slices joined, decoded on its own shots.
use crate::{to_py, PyDem};
use pyo3::prelude::*;
use pyo3::types::PyBytes;
use qliff_core::bits::width;
use qliff_core::error::invalid;
use qliff_core::wire::{pack, unpack};
use qliff_core::{BitMat, BitRows, Decoded, Decoder, Dem, Result};
use rayon::prelude::*;

/// The binding behind a decoder's `<name>_paths`: `picks` (u32, groups x width) each group's slices, `parents`
/// (u32 per slice) its parent mechanisms (`origin` counts on across slices), `group` (u32 per shot) each shot's group.
#[allow(clippy::too_many_arguments)]
pub fn decode_paths<'py, D: Decoder>(
    py: Python<'py>,
    slices: Vec<PyRef<'py, PyDem>>,
    parents: &[u8],
    picks: &[u8],
    group: &[u8],
    detectors: &[u8],
    shots: usize,
    build: impl Fn(&Dem) -> Result<D> + Sync + Send,
) -> PyResult<(Bound<'py, PyBytes>, Bound<'py, PyBytes>)> {
    let dems: Vec<&Dem> = slices.iter().map(|s| &s.inner).collect();
    let (parents, picks, group): (Vec<u32>, Vec<u32>, Vec<u32>) =
        (unpack("parents", parents).map_err(to_py)?, unpack("picks", picks).map_err(to_py)?, unpack("group", group).map_err(to_py)?);
    let nd = dems.first().map_or(0, |d| d.n_detectors as usize);
    let rows = BitRows::new(detectors, shots, nd).map_err(to_py)?;
    let out = py.detach(|| by_path(&dems, &parents, &picks, &group, rows, build)).map_err(to_py)?;
    Ok((PyBytes::new(py, &out.predictions.data), PyBytes::new(py, &pack(&out.logits))))
}

/// Decode each group of shots with the model its picked slices make (see `decode_paths`).
pub fn by_path<D: Decoder>(dems: &[&Dem], parents: &[u32], picks: &[u32], group: &[u32], rows: BitRows<'_>, build: impl Fn(&Dem) -> Result<D> + Sync) -> Result<Decoded> {
    let groups = group.iter().max().map_or(0, |&g| g as usize + 1);
    if parents.len() != dems.len() || dems.iter().any(|d| (d.n_detectors, d.n_observables) != (dems[0].n_detectors, dems[0].n_observables)) {
        return invalid("slices", "come with one parent count each and share their detectors and observables", parents.len());
    }
    if group.len() != rows.rows || groups == 0 || picks.len() % groups != 0 || picks.iter().any(|&s| s as usize >= dems.len()) {
        return invalid("picks", &format!("name {groups} groups' slices, as many each, from the {} given", dems.len()), picks.len());
    }
    let (wide, nk) = (picks.len() / groups, dems[0].n_observables as usize);
    let mut members: Vec<Vec<usize>> = vec![Vec::new(); groups];
    for (s, &g) in group.iter().enumerate() {
        members[g as usize].push(s);
    }
    let parts: Vec<Decoded> = members
        .par_iter()
        .enumerate()
        .map(|(g, shots)| {
            let model = joined(dems, parents, &picks[g * wide..(g + 1) * wide]);
            let mut data = Vec::with_capacity(shots.len() * rows.width());
            for &s in shots {
                data.extend_from_slice(rows.row(s));
            }
            build(&model)?.decode(BitRows { data: &data, rows: shots.len(), bits: rows.bits })
        })
        .collect::<Result<_>>()?;
    let ow = width(nk);
    let soft = parts.iter().any(|p| !p.logits.is_empty());
    let mut out = Decoded { predictions: BitMat::zeros(rows.rows, nk), logits: if soft { vec![0.0; rows.rows * nk] } else { Vec::new() } };
    for (shots, part) in members.iter().zip(&parts) {
        for (i, &s) in shots.iter().enumerate() {
            out.predictions.data[s * ow..(s + 1) * ow].copy_from_slice(&part.predictions.data[i * ow..(i + 1) * ow]);
            if !part.logits.is_empty() {
                out.logits[s * nk..(s + 1) * nk].copy_from_slice(&part.logits[i * nk..(i + 1) * nk]);
            }
        }
    }
    Ok(out)
}

/// The picked slices one after another; a slice's parents are counted on from the slices before it.
fn joined(dems: &[&Dem], parents: &[u32], pick: &[u32]) -> Dem {
    let first = dems[pick[0] as usize];
    let mut out = Dem { n_detectors: first.n_detectors, n_observables: first.n_observables, det_ptr: vec![0], obs_ptr: vec![0], ..Dem::default() };
    let mut base = 0;
    for &s in pick {
        let d = dems[s as usize];
        let (d0, o0) = (out.det.len() as u32, out.obs.len() as u32);
        out.p.extend_from_slice(&d.p);
        out.det.extend_from_slice(&d.det);
        out.det_ptr.extend(d.det_ptr[1..].iter().map(|&x| x + d0));
        out.obs.extend_from_slice(&d.obs);
        out.obs_ptr.extend(d.obs_ptr[1..].iter().map(|&x| x + o0));
        out.origin.extend(d.origin.iter().map(|&o| o + base));
        base += parents[s as usize];
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    struct One(Dem);
    impl Decoder for One {
        fn n_detectors(&self) -> usize {
            self.0.n_detectors as usize
        }
        fn n_observables(&self) -> usize {
            self.0.n_observables as usize
        }
        fn decode(&self, s: BitRows<'_>) -> Result<Decoded> {
            let flips = (0..self.0.len()).any(|m| self.0.dets(m) == [0] && self.0.obss(m) == [0]);
            let data = (0..s.rows).map(|r| (s.get(r, 0) && flips) as u8).collect();
            Ok(Decoded { predictions: BitMat { data, rows: s.rows, bits: 1 }, logits: Vec::new() })
        }
    }

    #[test]
    fn each_group_decodes_on_its_own_slices() {
        let (flip, quiet) = (Dem::from_rows(2, 1, vec![(vec![0], vec![0], 0.1)]), Dem::from_rows(2, 1, vec![(vec![0], vec![], 0.1)]));
        let next = Dem::from_rows(2, 1, vec![(vec![1], vec![], 0.1)]);
        let (dems, parents, picks) = (vec![&quiet, &flip, &next], vec![1, 1, 1], vec![1, 2, 0, 2]);
        let syndromes = [1u8, 1, 1, 0];
        let rows = BitRows::new(&syndromes, 4, 2).unwrap();
        let out = by_path(&dems, &parents, &picks, &[0, 1, 0, 1], rows, |d| Ok(One(d.clone()))).unwrap();
        assert_eq!(out.predictions.data, vec![1, 0, 1, 0]);
        let joined = joined(&dems, &parents, &[1, 2]);
        joined.check().unwrap();
        assert_eq!((joined.len(), joined.dets(1), joined.obss(0)), (2, &[1u32][..], &[0u32][..]));
    }
}
