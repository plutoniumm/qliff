//! Python binding.
use pyo3::prelude::*;
use pyo3::types::PyBytes;
use qliff_core::wire::pack;
use qliff_core::BitRows;
use qliff_glue::{to_py, PyDecoder, PyDem};

#[pyfunction]
#[pyo3(signature = (dem))]
fn mld(dem: &PyDem) -> PyResult<PyDecoder> {
    Ok(PyDecoder::new(crate::Mld::new(&dem.inner).map_err(to_py)?))
}

#[pyfunction]
#[pyo3(signature = (dem, max_bond=16))]
fn tn(dem: &PyDem, max_bond: u32) -> PyResult<PyDecoder> {
    Ok(PyDecoder::new(crate::Tn::new(&dem.inner, max_bond).map_err(to_py)?))
}

/// float64 (shots, 2^observables) P(syndrome, class), bit o of the class = observable o.
#[pyfunction]
#[pyo3(signature = (dem, detectors, shots, max_bond=None))]
fn tn_weights<'py>(py: Python<'py>, dem: &PyDem, detectors: &[u8], shots: usize, max_bond: Option<u32>) -> PyResult<Bound<'py, PyBytes>> {
    let rows = BitRows::new(detectors, shots, dem.inner.n_detectors as usize).map_err(to_py)?;
    let w = match max_bond {
        None => {
            let d = crate::Mld::new(&dem.inner).map_err(to_py)?;
            py.detach(|| d.weights(rows))
        }
        Some(b) => {
            let d = crate::Tn::new(&dem.inner, b).map_err(to_py)?;
            py.detach(|| d.weights(rows))
        }
    };
    Ok(PyBytes::new(py, &pack(&w.map_err(to_py)?)))
}

/// Per detector the op that first reads its bit (2^32 - 1: none), and the op count.
#[pyfunction]
fn tn_reads<'py>(py: Python<'py>, dem: &PyDem) -> PyResult<(Bound<'py, PyBytes>, usize)> {
    let (first, ops) = crate::Tn::new(&dem.inner, 1).map_err(to_py)?.reads();
    Ok((PyBytes::new(py, &pack(&first)), ops))
}

/// The CUDA device the TN sweep uses at bond 8 or less, or None.
#[pyfunction]
fn tn_gpu(py: Python<'_>) -> Option<String> {
    // the first call compiles a test kernel: release the GIL
    #[cfg(all(feature = "gpu", not(target_os = "macos")))]
    return py.detach(|| crate::gpu::device().map(|g| g.name.clone()));
    #[cfg(not(all(feature = "gpu", not(target_os = "macos"))))]
    {
        let _ = py;
        None
    }
}

pub fn register(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(tn_gpu, m)?)?;
    m.add_function(wrap_pyfunction!(mld, m)?)?;
    m.add_function(wrap_pyfunction!(tn, m)?)?;
    m.add_function(wrap_pyfunction!(tn_weights, m)?)?;
    m.add_function(wrap_pyfunction!(tn_reads, m)?)?;
    Ok(())
}
