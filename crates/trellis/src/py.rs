//! Python binding: one factory per decoder, each returning the shared `RustDecoder`.
use pyo3::prelude::*;
use pyo3::types::PyBytes;
use qliff_core::wire::pack;
use qliff_core::BitRows;
use qliff_glue::{to_py, PyDecoder, PyDem};

#[pyfunction]
#[pyo3(signature = (dem, beam=1024))]
fn trellis(dem: &PyDem, beam: u32) -> PyResult<PyDecoder> {
    Ok(PyDecoder::new(crate::Trellis::new(&dem.inner, beam).map_err(to_py)?))
}

/// float64[shots * n_observables]: the logits before `decode` rounds them to float32. For the
/// tests: a reference is met to 1e-9, which a float32 cannot say.
#[pyfunction]
#[pyo3(signature = (dem, detectors, shots, beam=1024))]
fn trellis_logits<'py>(py: Python<'py>, dem: &PyDem, detectors: &[u8], shots: usize, beam: u32) -> PyResult<Bound<'py, PyBytes>> {
    let decoder = crate::Trellis::new(&dem.inner, beam).map_err(to_py)?;
    let rows = BitRows::new(detectors, shots, dem.inner.n_detectors as usize).map_err(to_py)?;
    let logits = py.detach(|| decoder.logits(rows)).map_err(to_py)?;
    Ok(PyBytes::new(py, &pack(&logits)))
}

pub fn register(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(trellis, m)?)?;
    m.add_function(wrap_pyfunction!(trellis_logits, m)?)?;
    Ok(())
}
