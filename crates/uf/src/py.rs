//! Python binding: one factory per decoder, each returning the shared `RustDecoder`.
use pyo3::prelude::*;
use pyo3::types::PyBytes;
use qliff_core::BitRows;
use qliff_glue::{to_py, PyDecoder, PyDem};

#[pyfunction]
#[pyo3(signature = (dem))]
fn uf(dem: &PyDem) -> PyResult<PyDecoder> {
    Ok(PyDecoder::new(crate::Uf::new(&dem.inner).map_err(to_py)?))
}

/// Packed (shots, mechanisms) bits: the mechanisms of each shot's correction; an empty row where
/// none explains the shot. For the tests.
#[pyfunction]
fn uf_correction<'py>(py: Python<'py>, dem: &PyDem, detectors: &[u8], shots: usize) -> PyResult<Bound<'py, PyBytes>> {
    let u = crate::Uf::new(&dem.inner).map_err(to_py)?;
    let rows = BitRows::new(detectors, shots, dem.inner.n_detectors as usize).map_err(to_py)?;
    let out = py.detach(|| u.corrections(rows)).map_err(to_py)?;
    Ok(PyBytes::new(py, &out.data))
}

/// `uf` on shots grouped by path (an adaptive run's, `qliff_glue::decode_paths`): each group decodes on its
/// own picked slices joined.
#[pyfunction]
#[allow(clippy::too_many_arguments)]
fn uf_paths<'py>(
    py: Python<'py>,
    slices: Vec<PyRef<'py, PyDem>>,
    parents: &[u8],
    picks: &[u8],
    group: &[u8],
    detectors: &[u8],
    shots: usize,
) -> PyResult<(Bound<'py, pyo3::types::PyBytes>, Bound<'py, pyo3::types::PyBytes>)> {
    qliff_glue::decode_paths(py, slices, parents, picks, group, detectors, shots, crate::Uf::new)
}

pub fn register(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(uf, m)?)?;
    m.add_function(wrap_pyfunction!(uf_paths, m)?)?;
    m.add_function(wrap_pyfunction!(uf_correction, m)?)?;
    Ok(())
}
