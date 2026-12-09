//! Python binding: one factory per decoder, each returning the shared `RustDecoder`.
use pyo3::prelude::*;
use pyo3::types::PyBytes;
use qliff_core::wire::pack;
use qliff_core::BitRows;
use qliff_glue::{to_py, PyDecoder, PyDem};

#[pyfunction]
#[pyo3(signature = (dem))]
fn mwpm(dem: &PyDem) -> PyResult<PyDecoder> {
    Ok(PyDecoder::new(crate::Mwpm::new(&dem.inner).map_err(to_py)?))
}

/// float64 per shot: its matching weight in units of ln((1 - p) / p), as PyMatching's `return_weights`; inf without one.
#[pyfunction]
fn mwpm_weight<'py>(py: Python<'py>, dem: &PyDem, detectors: &[u8], shots: usize) -> PyResult<Bound<'py, PyBytes>> {
    let m = crate::Mwpm::new(&dem.inner).map_err(to_py)?;
    let rows = BitRows::new(detectors, shots, dem.inner.n_detectors as usize).map_err(to_py)?;
    let weights = py.detach(|| m.weights(rows)).map_err(to_py)?;
    Ok(PyBytes::new(py, &pack(&weights)))
}

/// `mwpm` on shots grouped by path, each group decoding on its picked slices joined.
#[pyfunction]
#[allow(clippy::too_many_arguments)]
fn mwpm_paths<'py>(
    py: Python<'py>,
    slices: Vec<PyRef<'py, PyDem>>,
    parents: &[u8],
    picks: &[u8],
    group: &[u8],
    detectors: &[u8],
    shots: usize,
) -> PyResult<(Bound<'py, pyo3::types::PyBytes>, Bound<'py, pyo3::types::PyBytes>)> {
    qliff_glue::decode_paths(py, slices, parents, picks, group, detectors, shots, crate::Mwpm::new)
}

pub fn register(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(mwpm, m)?)?;
    m.add_function(wrap_pyfunction!(mwpm_paths, m)?)?;
    m.add_function(wrap_pyfunction!(mwpm_weight, m)?)?;
    Ok(())
}
