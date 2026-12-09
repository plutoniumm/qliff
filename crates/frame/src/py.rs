//! Python binding of the frame sampler.
use crate::Plan;
use pyo3::exceptions::PyRuntimeError;
use pyo3::prelude::*;
use pyo3::types::{PyBytes, PyDict};
use qliff_core::bits::width;
use qliff_core::sample::Want;
use qliff_core::error::invalid;
use qliff_core::wire::{pack, unpack};
use qliff_core::Result;
use qliff_glue::{raw_to_py, to_py, PyProgram};

fn bytes_with<'py, T>(py: Python<'py>, len: usize, fill: impl FnOnce(&mut [u8]) -> PyResult<T>) -> PyResult<(Bound<'py, PyBytes>, T)> {
    let mut got = None;
    let bytes = PyBytes::new_with(py, len, |buf| fill(buf).map(|x| got = Some(x)))?;
    got.map(|x| (bytes, x)).ok_or_else(|| PyRuntimeError::new_err("frame_sample must fill every table it is asked for, got an unfilled one. Report this as a qliff bug."))
}

struct Planned(Want, Result<Plan>);

/// Frame-path shots as `raw_to_py`'s dict; the bit tables wrap the sampler's buffers without a copy.
#[pyfunction]
#[pyo3(signature = (program, shots, seed, records=false, detectors=true, observables=true, truth=false, given_chains=None, given_states=None, device=None))]
#[allow(clippy::too_many_arguments)]
fn frame_sample<'py>(
    py: Python<'py>,
    program: &PyProgram,
    shots: usize,
    seed: u64,
    records: bool,
    detectors: bool,
    observables: bool,
    truth: bool,
    given_chains: Option<&[u8]>,
    given_states: Option<&[u8]>,
    device: Option<&str>,
) -> PyResult<Bound<'py, PyDict>> {
    let dev = qliff_glue::device(device)?;
    let (want, p) = (Want { records, detectors, observables, truth }, &program.inner);
    let mut ids = Vec::new();
    let given = qliff_shot::Given::parse(&mut ids, given_chains, given_states).map_err(to_py)?;
    let planned = py.detach(|| {
        program.kept.get(
            |k: &Planned| k.0 == want,
            || {
                let re = crate::on_path_given(p, program.facts()).and_then(|_| program.shared.get(|_: &crate::reference::Reference| true, || Ok(crate::reference(p))));
                Ok(Planned(want, re.and_then(|re| Plan::new(p, want, Some(&re)))))
            },
        )
    });
    let plan = planned.as_ref().map_err(|e| to_py(e.clone()))?.1.as_ref().map_err(|e| to_py(e.clone()))?;
    let (raw, tables) = py.detach(|| qliff_core::device::on(dev, || crate::run_owned(plan, shots, seed, given))).map_err(to_py)?;
    let dict = raw_to_py(py, &raw)?;
    // lost records, packed (shots, n_records); b"" without loss
    dict.set_item("lost", PyBytes::new(py, &raw.lost.data))?;
    for (name, table) in ["detectors", "observables", "records"].into_iter().zip(tables) {
        dict.set_item(name, qliff_glue::PyTable::new(table))?;
    }
    Ok(dict)
}

/// `frame_sample` on common random numbers: the same seed at other rates gives almost the same shots.
#[pyfunction]
#[pyo3(signature = (program, shots, seed, records=false, detectors=true, observables=true, given_chains=None, given_states=None, device=None))]
#[allow(clippy::too_many_arguments)]
fn frame_coupled<'py>(
    py: Python<'py>,
    program: &PyProgram,
    shots: usize,
    seed: u64,
    records: bool,
    detectors: bool,
    observables: bool,
    given_chains: Option<&[u8]>,
    given_states: Option<&[u8]>,
    device: Option<&str>,
) -> PyResult<Bound<'py, PyDict>> {
    let dev = qliff_glue::device(device)?;
    let (want, p) = (Want { records, detectors, observables, truth: false }, &program.inner);
    let mut ids = Vec::new();
    let given = qliff_shot::Given::parse(&mut ids, given_chains, given_states).map_err(to_py)?;
    let planned = py.detach(|| {
        program.kept.get(
            |k: &Planned| k.0 == want,
            || {
                let re = crate::on_path_given(p, program.facts()).and_then(|_| program.shared.get(|_: &crate::reference::Reference| true, || Ok(crate::reference(p))));
                Ok(Planned(want, re.and_then(|re| Plan::new(p, want, Some(&re)))))
            },
        )
    });
    let plan = planned.as_ref().map_err(|e| to_py(e.clone()))?.1.as_ref().map_err(|e| to_py(e.clone()))?;
    let size = |on: bool, bits: usize| if on { shots * width(bits) } else { 0 };
    let sizes = [size(detectors, p.n_detectors()), size(observables, p.n_observables()), size(records, plan.bits.len())];
    let (det, (obs, (rec, raw))) = bytes_with(py, sizes[0], |d| {
        bytes_with(py, sizes[1], |o| bytes_with(py, sizes[2], |r| py.detach(|| qliff_core::device::on(dev, || crate::crn::run_coupled(plan, shots, seed, [d, o, r], given))).map_err(to_py)))
    })?;
    let dict = raw_to_py(py, &raw)?;
    dict.set_item("lost", PyBytes::new(py, &raw.lost.data))?;
    for (name, table) in [("detectors", det), ("observables", obs), ("records", rec)] {
        dict.set_item(name, table)?;
    }
    Ok(dict)
}

/// `frame_sample`'s detectors and observables with each base coin's odds times `tilt`, plus uint32 "faults" and "excess" per shot.
#[pyfunction]
#[pyo3(signature = (program, shots, seed, tilt, given_chains=None, given_states=None, device=None))]
fn frame_tilted<'py>(py: Python<'py>, program: &PyProgram, shots: usize, seed: u64, tilt: f64, given_chains: Option<&[u8]>, given_states: Option<&[u8]>,
    device: Option<&str>,
) -> PyResult<Bound<'py, PyDict>> {
    let dev = qliff_glue::device(device)?;
    if !(tilt.is_finite() && tilt > 0.0) {
        return invalid("tilt", "be finite and above 0", tilt).map_err(to_py);
    }
    let (want, p) = (Want { records: false, detectors: true, observables: true, truth: false }, &program.inner);
    let mut ids = Vec::new();
    let given = qliff_shot::Given::parse(&mut ids, given_chains, given_states).map_err(to_py)?;
    let planned = py.detach(|| {
        program.kept.get(
            |k: &Planned| k.0 == want,
            || {
                let re = crate::on_path_given(p, program.facts()).and_then(|_| program.shared.get(|_: &crate::reference::Reference| true, || Ok(crate::reference(p))));
                Ok(Planned(want, re.and_then(|re| Plan::new(p, want, Some(&re)))))
            },
        )
    });
    let plan = planned.as_ref().map_err(|e| to_py(e.clone()))?.1.as_ref().map_err(|e| to_py(e.clone()))?;
    let (nd, no) = (shots * width(p.n_detectors()), shots * width(p.n_observables()));
    let (det, (obs, (raw, count, extra))) = bytes_with(py, nd, |d| bytes_with(py, no, |o| py.detach(|| qliff_core::device::on(dev, || crate::run_tilted(plan, shots, seed, [d, o, &mut []], given, tilt))).map_err(to_py)))?;
    let dict = raw_to_py(py, &raw)?;
    dict.set_item("lost", PyBytes::new(py, &raw.lost.data))?;
    dict.set_item("detectors", det)?;
    dict.set_item("observables", obs)?;
    dict.set_item("records", PyBytes::new(py, b""))?;
    dict.set_item("faults", PyBytes::new(py, &pack(&count)))?;
    dict.set_item("excess", PyBytes::new(py, &pack(&extra)))?;
    Ok(dict)
}

/// Per rate row, the base coin's rate (float64) and how many sites draw it (uint32).
#[pyfunction]
fn frame_strata<'py>(py: Python<'py>, program: &PyProgram) -> PyResult<(Bound<'py, PyBytes>, Bound<'py, PyBytes>)> {
    let (want, p) = (Want { records: false, detectors: true, observables: true, truth: false }, &program.inner);
    let planned = py.detach(|| {
        program.kept.get(
            |k: &Planned| k.0 == want,
            || {
                let re = crate::on_path_given(p, program.facts()).and_then(|_| program.shared.get(|_: &crate::reference::Reference| true, || Ok(crate::reference(p))));
                Ok(Planned(want, re.and_then(|re| Plan::new(p, want, Some(&re)))))
            },
        )
    });
    let plan = planned.as_ref().map_err(|e| to_py(e.clone()))?.1.as_ref().map_err(|e| to_py(e.clone()))?;
    let (rates, sites) = crate::base_rates(plan);
    Ok((PyBytes::new(py, &pack(&rates)), PyBytes::new(py, &pack(&sites))))
}

/// Parity counts (`count::parities`): `ptr`, `idx` uint32 CSR, `weights` float64, `edges` uint64.
/// Returns float64 odd, read, odd by block, read by block.
#[pyfunction]
#[pyo3(signature = (det, n_det, obs, n_obs, shots, ptr, idx, weights=None, lost_det=None, lost_obs=None, edges=None))]
#[allow(clippy::too_many_arguments)]
fn frame_parities<'py>(
    py: Python<'py>,
    det: &[u8],
    n_det: usize,
    obs: &[u8],
    n_obs: usize,
    shots: usize,
    ptr: &[u8],
    idx: &[u8],
    weights: Option<&[u8]>,
    lost_det: Option<&[u8]>,
    lost_obs: Option<&[u8]>,
    edges: Option<&[u8]>,
) -> PyResult<(Bound<'py, PyBytes>, Bound<'py, PyBytes>, Bound<'py, PyBytes>, Bound<'py, PyBytes>)> {
    let ptr: Vec<u32> = unpack("ptr", ptr).map_err(to_py)?;
    let idx: Vec<u32> = unpack("idx", idx).map_err(to_py)?;
    let (lost_det, lost_obs) = (lost_det.unwrap_or_default(), lost_obs.unwrap_or_default());
    let weights: Vec<f64> = unpack("weights", weights.unwrap_or_default()).map_err(to_py)?;
    let edges: Vec<u64> = unpack("edges", edges.unwrap_or_default()).map_err(to_py)?;
    let edges: Vec<usize> = edges.iter().map(|&e| e as usize).collect();
    for (what, table, bits) in [("det", det, n_det), ("obs", obs, n_obs), ("lost_det", lost_det, n_det), ("lost_obs", lost_obs, n_obs)] {
        if table.len() != shots * width(bits) && !(what.starts_with("lost") && table.is_empty()) {
            return invalid(what, &format!("be {shots} packed rows of {bits} bits"), table.len()).map_err(to_py);
        }
    }
    let bad_idx = idx.iter().any(|&j| j as usize >= n_det + n_obs) || ptr.first() != Some(&0) || ptr.last() != Some(&(idx.len() as u32)) || ptr.windows(2).any(|w| w[0] > w[1]);
    let bad_edges = edges.windows(2).any(|w| w[0] > w[1]) || (!edges.is_empty() && (edges[0] != 0 || edges[edges.len() - 1] != shots));
    if bad_idx || bad_edges || !(weights.is_empty() || weights.len() == shots) {
        return invalid("the sets, weights and edges", "be CSR over the columns, one weight a shot, edges rising from 0 to the shots", (ptr.len(), idx.len(), weights.len(), edges.len())).map_err(to_py);
    }
    let (odd, read, odd_b, read_b) = py.detach(|| {
        let cols = [crate::count::columns(det, shots, n_det), crate::count::columns(obs, shots, n_obs)].concat();
        let lost = (!lost_det.is_empty() || !lost_obs.is_empty()).then(|| {
            let part = |t: &[u8], bits| if t.is_empty() { vec![0u64; bits * shots.div_ceil(64)] } else { crate::count::columns(t, shots, bits) };
            [part(lost_det, n_det), part(lost_obs, n_obs)].concat()
        });
        crate::count::parities(&cols, lost.as_deref(), shots, &ptr, &idx, (!weights.is_empty()).then_some(&weights[..]), &edges)
    });
    let b = |v: &[f64]| PyBytes::new(py, &pack(v));
    Ok((b(&odd), b(&read), b(&odd_b), b(&read_b)))
}

/// Pair coincidences (`count::pairs`): `ci`, `cj` uint32, `edges` uint64; returns float64, pairs x blocks.
#[pyfunction]
#[pyo3(signature = (table, bits, shots, ci, cj, edges=None))]
fn frame_pairs<'py>(py: Python<'py>, table: &[u8], bits: usize, shots: usize, ci: &[u8], cj: &[u8], edges: Option<&[u8]>) -> PyResult<Bound<'py, PyBytes>> {
    let (ci, cj): (Vec<u32>, Vec<u32>) = (unpack("ci", ci).map_err(to_py)?, unpack("cj", cj).map_err(to_py)?);
    let edges: Vec<u64> = unpack("edges", edges.unwrap_or_default()).map_err(to_py)?;
    let edges: Vec<usize> = edges.iter().map(|&e| e as usize).collect();
    if table.len() != shots * width(bits) {
        return invalid("table", &format!("be {shots} packed rows of {bits} bits"), table.len()).map_err(to_py);
    }
    let bad_edges = edges.windows(2).any(|w| w[0] > w[1]) || (!edges.is_empty() && (edges[0] != 0 || edges[edges.len() - 1] != shots));
    if ci.len() != cj.len() || ci.iter().chain(&cj).any(|&j| j as usize >= bits) || bad_edges {
        return invalid("the pairs and edges", "be two equal lists of columns, edges rising from 0 to the shots", (ci.len(), cj.len(), edges.len())).map_err(to_py);
    }
    let n = py.detach(|| crate::count::pairs(&crate::count::columns(table, shots, bits), shots, &ci, &cj, &edges));
    Ok(PyBytes::new(py, &pack(&n.iter().map(|&x| x as f64).collect::<Vec<f64>>())))
}

/// Set bits per shot and tick (`count::ticks`), `tick` uint32 per column; returns uint32, shots x ticks.
#[pyfunction]
fn frame_ticks<'py>(py: Python<'py>, table: &[u8], shots: usize, bits: usize, tick: &[u8], ticks: usize) -> PyResult<Bound<'py, PyBytes>> {
    let tick: Vec<u32> = unpack("tick", tick).map_err(to_py)?;
    if table.len() != shots * width(bits) || tick.len() != bits || tick.iter().any(|&t| t as usize >= ticks) {
        return invalid("table and tick", &format!("be {shots} packed rows of {bits} bits, and a tick below {ticks} per column"), (table.len(), tick.len())).map_err(to_py);
    }
    let out = py.detach(|| crate::count::ticks(table, shots, bits, &tick, ticks));
    Ok(PyBytes::new(py, &pack(&out)))
}

/// The leakage counters of the frame path (`leak::STATS`), zeroed after reading when `reset`.
#[pyfunction]
#[pyo3(signature = (reset=false))]
fn frame_leak_stats(reset: bool) -> Vec<u64> {
    use std::sync::atomic::Ordering::Relaxed;
    crate::leak::STATS.iter().map(|x| if reset { x.swap(0, Relaxed) } else { x.load(Relaxed) }).collect()
}

/// The GPU the frame path samples Pauli-fault programs on, or None without a device or with `QLIFF_GPU=0`.
#[pyfunction]
fn frame_gpu() -> Option<String> {
    #[cfg(feature = "gpu")]
    if qliff_core::gpu::wanted() {
        return qliff_core::gpu::device().map(|g| g.name.clone());
    }
    None
}

/// The widest SIMD this build was compiled for, the widest the CPU has, and rayon's thread count.
#[pyfunction]
fn machine() -> (String, String, usize) {
    #[cfg(target_arch = "x86_64")]
    let levels = [
        ("AVX-512", cfg!(target_feature = "avx512f"), std::arch::is_x86_feature_detected!("avx512f")),
        ("AVX2", cfg!(target_feature = "avx2"), std::arch::is_x86_feature_detected!("avx2")),
        ("SSE4.2", cfg!(target_feature = "sse4.2"), std::arch::is_x86_feature_detected!("sse4.2")),
        ("SSE2", cfg!(target_feature = "sse2"), true),
    ];
    #[cfg(target_arch = "aarch64")]
    let levels = [("NEON", cfg!(target_feature = "neon"), std::arch::is_aarch64_feature_detected!("neon"))];
    #[cfg(not(any(target_arch = "x86_64", target_arch = "aarch64")))]
    let levels: [(&str, bool, bool); 0] = [];
    let widest = |built: bool| levels.iter().find(|l| if built { l.1 } else { l.2 }).map_or("none", |l| l.0).to_string();
    (widest(true), widest(false), rayon::current_num_threads())
}

pub fn register(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add("frame_records_from", crate::RECORDS_FROM)?;
    m.add_function(wrap_pyfunction!(frame_leak_stats, m)?)?;
    m.add_function(wrap_pyfunction!(machine, m)?)?;
    m.add_function(wrap_pyfunction!(frame_gpu, m)?)?;
    m.add_function(wrap_pyfunction!(frame_sample, m)?)?;
    m.add_function(wrap_pyfunction!(frame_coupled, m)?)?;
    m.add_function(wrap_pyfunction!(frame_tilted, m)?)?;
    m.add_function(wrap_pyfunction!(frame_strata, m)?)?;
    m.add_function(wrap_pyfunction!(frame_parities, m)?)?;
    m.add_function(wrap_pyfunction!(frame_pairs, m)?)?;
    m.add_function(wrap_pyfunction!(frame_ticks, m)?)?;
    Ok(())
}
