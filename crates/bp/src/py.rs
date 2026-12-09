//! Python binding: one factory per decoder, and `bp_corrections` for the tests against ldpc.
use pyo3::prelude::*;
use pyo3::types::PyBytes;
use qliff_core::BitRows;
use qliff_glue::{to_py, PyDecoder, PyDem};

#[pyfunction]
#[pyo3(signature = (dem, max_iter=crate::MAX_ITER, min_sum=false))]
fn bp(dem: &PyDem, max_iter: u32, min_sum: bool) -> PyResult<PyDecoder> {
    Ok(PyDecoder::new(crate::Bp::new(&dem.inner, max_iter, min_sum).map_err(to_py)?))
}

#[pyfunction]
#[pyo3(signature = (dem, max_iter=crate::MAX_ITER, osd_order=7))]
fn bposd(dem: &PyDem, max_iter: u32, osd_order: u32) -> PyResult<PyDecoder> {
    Ok(PyDecoder::new(crate::BpOsd::new(&dem.inner, max_iter, osd_order).map_err(to_py)?))
}

#[pyfunction]
#[pyo3(signature = (dem, max_iter=crate::MAX_ITER, lsd_order=0))]
fn bplsd(dem: &PyDem, max_iter: u32, lsd_order: u32) -> PyResult<PyDecoder> {
    Ok(PyDecoder::new(crate::BpLsd::new(&dem.inner, max_iter, lsd_order).map_err(to_py)?))
}

/// Each shot's correction as packed (shots, mechanisms) bits.
#[pyfunction]
#[pyo3(signature = (dem, detectors, shots, max_iter=crate::MAX_ITER, min_sum=false, osd_order=None, lsd_order=None))]
fn bp_corrections<'py>(
    py: Python<'py>,
    dem: &PyDem,
    detectors: &[u8],
    shots: usize,
    max_iter: u32,
    min_sum: bool,
    osd_order: Option<u32>,
    lsd_order: Option<u32>,
) -> PyResult<Bound<'py, PyBytes>> {
    let post = match (osd_order, lsd_order) {
        (Some(k), _) => crate::Post::Osd(k as usize),
        (_, Some(k)) => crate::Post::Lsd(k as usize),
        _ => crate::Post::None,
    };
    let g = crate::Graph::new(&dem.inner, max_iter, min_sum, post).map_err(to_py)?;
    let rows = BitRows::new(detectors, shots, g.m).map_err(to_py)?;
    let out = py.detach(|| g.corrections(rows)).map_err(to_py)?;
    Ok(PyBytes::new(py, &out.data))
}

/// The GPU the BP decoders run on, or None.
#[pyfunction]
fn bp_gpu(py: Python<'_>) -> Option<String> {
    // the first call compiles a kernel, so release the GIL
    #[cfg(all(feature = "gpu", not(target_os = "macos")))]
    return py.detach(|| crate::gpu::device().map(|g| g.name.clone()));
    #[cfg(all(feature = "gpu", target_os = "macos"))]
    return py.detach(|| qliff_core::gpu::device().map(|g| g.name.clone()));
    #[cfg(not(feature = "gpu"))]
    {
        let _ = py;
        None
    }
}

pub fn register(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(bp_gpu, m)?)?;
    m.add_function(wrap_pyfunction!(bp, m)?)?;
    m.add_function(wrap_pyfunction!(bposd, m)?)?;
    m.add_function(wrap_pyfunction!(bplsd, m)?)?;
    m.add_function(wrap_pyfunction!(bp_corrections, m)?)?;
    Ok(())
}
