//! Python binding: one factory per decoder, each returning the shared `RustDecoder`.
use pyo3::prelude::*;
use qliff_glue::{to_py, PyDecoder, PyDem};

#[pyfunction]
#[pyo3(signature = (dem))]
fn correlated(dem: &PyDem) -> PyResult<PyDecoder> {
    Ok(PyDecoder::new(crate::Correlated::new(&dem.inner).map_err(to_py)?))
}

/// `correlated` on shots grouped by path, each group decoding on its picked slices joined.
#[pyfunction]
#[allow(clippy::too_many_arguments)]
fn correlated_paths<'py>(
    py: Python<'py>,
    slices: Vec<PyRef<'py, PyDem>>,
    parents: &[u8],
    picks: &[u8],
    group: &[u8],
    detectors: &[u8],
    shots: usize,
) -> PyResult<(Bound<'py, pyo3::types::PyBytes>, Bound<'py, pyo3::types::PyBytes>)> {
    qliff_glue::decode_paths(py, slices, parents, picks, group, detectors, shots, crate::Correlated::new)
}

pub fn register(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(correlated, m)?)?;
    m.add_function(wrap_pyfunction!(correlated_paths, m)?)?;
    Ok(())
}
