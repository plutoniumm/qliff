//! Python binding of the per-shot sampler.
use crate::{Given, Only};
use pyo3::prelude::*;
use pyo3::types::{PyBytes, PyDict};
use qliff_core::error::invalid;
use qliff_core::sample::Want;
use qliff_core::wire::{pack, unpack, unpack_rows};
use qliff_glue::{raw_to_py, to_py, PyProgram};

#[pyfunction]
#[pyo3(signature = (program, shots, seed, records=false, detectors=true, observables=true, truth=false, only_leak_candidates=false, given_chains=None, given_states=None, device=None))]
#[allow(clippy::too_many_arguments)]
fn shot_sample<'py>(
    py: Python<'py>,
    program: &PyProgram,
    shots: usize,
    seed: u64,
    records: bool,
    detectors: bool,
    observables: bool,
    truth: bool,
    only_leak_candidates: bool,
    given_chains: Option<&[u8]>,
    given_states: Option<&[u8]>,
    device: Option<&str>,
) -> PyResult<Bound<'py, PyDict>> {
    let dev = qliff_glue::device(device)?;
    let want = Want { records, detectors, observables, truth };
    let only = if only_leak_candidates { Only::LeakCandidates } else { Only::All };
    let mut ids = Vec::new();
    let given = Given::parse(&mut ids, given_chains, given_states).map_err(to_py)?;
    let (raw, lost) = py.detach(|| qliff_core::device::on(dev, || crate::sample_given(&program.inner, shots, seed, want, only, given))).map_err(to_py)?;
    let out = raw_to_py(py, &raw)?;
    // atom loss: packed (shots, n_records), the records read from a lost qubit; b"" without loss
    out.set_item("lost", PyBytes::new(py, &lost.data))?;
    Ok(out)
}

#[pyfunction]
fn shot_leak_candidate_probability(program: &PyProgram) -> PyResult<f64> {
    crate::leak_candidate_probability(&program.inner).map_err(to_py)
}

/// `fault_ptr`: uint64[shots + 1]; `faults`: uint32[k, 2]; with `px`, `pz` also "values", float64 weight * <P>.
#[pyfunction]
#[pyo3(signature = (program, fault_ptr, faults, seed, records=false, detectors=true, observables=true, px=None, pz=None, truth=false, given_chains=None, given_states=None, device=None))]
#[allow(clippy::too_many_arguments)]
fn shot_replay<'py>(
    py: Python<'py>,
    program: &PyProgram,
    fault_ptr: &[u8],
    faults: &[u8],
    seed: u64,
    records: bool,
    detectors: bool,
    observables: bool,
    px: Option<&[u8]>,
    pz: Option<&[u8]>,
    truth: bool,
    given_chains: Option<&[u8]>,
    given_states: Option<&[u8]>,
    device: Option<&str>,
) -> PyResult<Bound<'py, PyDict>> {
    let dev = qliff_glue::device(device)?;
    let ptr: Vec<u64> = unpack("fault_ptr", fault_ptr).map_err(to_py)?;
    let rows: Vec<[u32; 2]> = unpack_rows("faults", faults).map_err(to_py)?;
    let want = Want { records, detectors, observables, truth };
    let pauli = match (px, pz) {
        (Some(x), Some(z)) => Some((x, z)),
        (None, None) => None,
        _ => return invalid("px and pz", "be given together", (px.is_some(), pz.is_some())).map_err(to_py),
    };
    let mut ids = Vec::new();
    let given = Given::parse(&mut ids, given_chains, given_states).map_err(to_py)?;
    let (raw, values) = py.detach(|| qliff_core::device::on(dev, || crate::replay_given(&program.inner, &ptr, &rows, seed, want, pauli, given))).map_err(to_py)?;
    let out = raw_to_py(py, &raw)?;
    if pauli.is_some() {
        out.set_item("values", PyBytes::new(py, &pack(&values)))?;
    }
    Ok(out)
}

/// `shot_sample` on common random numbers; with `only_leak_candidates`, "rows" (uint32) names the shots made.
#[pyfunction]
#[pyo3(signature = (program, shots, seed, records=false, detectors=true, observables=true, only_leak_candidates=false, given_chains=None, given_states=None, device=None))]
#[allow(clippy::too_many_arguments)]
fn shot_coupled<'py>(
    py: Python<'py>,
    program: &PyProgram,
    shots: usize,
    seed: u64,
    records: bool,
    detectors: bool,
    observables: bool,
    only_leak_candidates: bool,
    given_chains: Option<&[u8]>,
    given_states: Option<&[u8]>,
    device: Option<&str>,
) -> PyResult<Bound<'py, PyDict>> {
    let dev = qliff_glue::device(device)?;
    let want = Want { records, detectors, observables, truth: false };
    let only = if only_leak_candidates { Only::LeakCandidates } else { Only::All };
    let mut ids = Vec::new();
    let given = Given::parse(&mut ids, given_chains, given_states).map_err(to_py)?;
    let (raw, lost, rows) = py.detach(|| qliff_core::device::on(dev, || crate::crn::sample_coupled(&program.inner, shots, seed, want, only, given))).map_err(to_py)?;
    let out = raw_to_py(py, &raw)?;
    out.set_item("lost", PyBytes::new(py, &lost.data))?;
    out.set_item("rows", PyBytes::new(py, &pack(&rows)))?;
    Ok(out)
}

/// `shot_replay` on common random numbers: row i is shot `rows[i]` (uint32) of a coupled run.
#[pyfunction]
#[pyo3(signature = (program, rows, fault_ptr, faults, seed, records=false, detectors=true, observables=true, given_chains=None, given_states=None, device=None))]
#[allow(clippy::too_many_arguments)]
fn shot_coupled_replay<'py>(
    py: Python<'py>,
    program: &PyProgram,
    rows: &[u8],
    fault_ptr: &[u8],
    faults: &[u8],
    seed: u64,
    records: bool,
    detectors: bool,
    observables: bool,
    given_chains: Option<&[u8]>,
    given_states: Option<&[u8]>,
    device: Option<&str>,
) -> PyResult<Bound<'py, PyDict>> {
    let dev = qliff_glue::device(device)?;
    let shots: Vec<u32> = unpack("rows", rows).map_err(to_py)?;
    let ptr: Vec<u64> = unpack("fault_ptr", fault_ptr).map_err(to_py)?;
    let faults: Vec<[u32; 2]> = unpack_rows("faults", faults).map_err(to_py)?;
    let want = Want { records, detectors, observables, truth: false };
    let mut ids = Vec::new();
    let given = Given::parse(&mut ids, given_chains, given_states).map_err(to_py)?;
    let (raw, lost) = py.detach(|| qliff_core::device::on(dev, || crate::crn::replay_coupled(&program.inner, &shots, &ptr, &faults, seed, want, given))).map_err(to_py)?;
    let out = raw_to_py(py, &raw)?;
    out.set_item("lost", PyBytes::new(py, &lost.data))?;
    Ok(out)
}

/// `px`, `pz`: one byte per qubit. -> (mean, standard error).
#[pyfunction]
fn shot_estimate(py: Python<'_>, program: &PyProgram, px: &[u8], pz: &[u8], shots: usize, seed: u64) -> PyResult<(f64, f64)> {
    py.detach(|| crate::estimate(&program.inner, px, pz, shots, seed)).map_err(to_py)
}

#[pyclass(name = "SimState", module = "qliff._core")]
struct PySimState {
    inner: crate::SimState,
}

#[pymethods]
impl PySimState {
    #[new]
    fn new(n_qubits: u32, shots: usize, seed: u64) -> PyResult<Self> {
        Ok(PySimState { inner: crate::SimState::new(n_qubits, shots, seed).map_err(to_py)? })
    }

    #[getter]
    fn shots(&self) -> usize {
        self.inner.shots()
    }

    /// `on`: uint32[k] shot indices, ascending. -> packed (k, program.n_records) record bits.
    fn run<'py>(&mut self, py: Python<'py>, program: &PyProgram, on: &[u8]) -> PyResult<Bound<'py, PyBytes>> {
        let on: Vec<u32> = unpack("on", on).map_err(to_py)?;
        let inner = &mut self.inner;
        let out = py.detach(|| inner.run(&program.inner, &on)).map_err(to_py)?;
        Ok(PyBytes::new(py, &out.data))
    }

    fn run_lost<'py>(&mut self, py: Python<'py>, program: &PyProgram, on: &[u8]) -> PyResult<(Bound<'py, PyBytes>, Bound<'py, PyBytes>)> {
        let on: Vec<u32> = unpack("on", on).map_err(to_py)?;
        let inner = &mut self.inner;
        let (rec, lost) = py.detach(|| inner.run_lost(&program.inner, &on)).map_err(to_py)?;
        Ok((PyBytes::new(py, &rec.data), PyBytes::new(py, &lost.data)))
    }
}

/// The GPU the shot sampler uses past its size cut, or None.
#[pyfunction]
fn shot_gpu(py: Python<'_>) -> Option<String> {
    #[cfg(feature = "gpu")]
    if qliff_core::gpu::wanted() {
        // the first call compiles a test kernel, so release the GIL
        return py.detach(|| qliff_core::gpu::device().map(|g| g.name.clone()));
    }
    let _ = py;
    None
}

/// Why a GPU that is there ran nothing (a test kernel that failed, a launch that did), or None.
#[pyfunction]
fn gpu_note() -> Option<String> {
    #[cfg(feature = "gpu")]
    return qliff_core::gpu::noted();
    #[cfg(not(feature = "gpu"))]
    None
}

pub fn register(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(shot_gpu, m)?)?;
    m.add_function(wrap_pyfunction!(gpu_note, m)?)?;
    m.add_function(wrap_pyfunction!(shot_sample, m)?)?;
    m.add_function(wrap_pyfunction!(shot_leak_candidate_probability, m)?)?;
    m.add_function(wrap_pyfunction!(shot_replay, m)?)?;
    m.add_function(wrap_pyfunction!(shot_estimate, m)?)?;
    m.add_function(wrap_pyfunction!(shot_coupled, m)?)?;
    m.add_function(wrap_pyfunction!(shot_coupled_replay, m)?)?;
    m.add_class::<PySimState>()?;
    Ok(())
}
