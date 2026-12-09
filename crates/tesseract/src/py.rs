//! Python binding.
use pyo3::prelude::*;
use pyo3::types::PyBytes;
use qliff_core::wire::pack;
use qliff_core::BitRows;
use qliff_glue::{to_py, PyDecoder, PyDem};

#[pyfunction]
#[pyo3(signature = (dem, beam=20, pqlimit=1_000_000, orders=21, soft=false))]
fn tesseract(dem: &PyDem, beam: u32, pqlimit: u64, orders: u32, soft: bool) -> PyResult<PyDecoder> {
    Ok(PyDecoder::new(crate::Tesseract::new(&dem.inner, beam, pqlimit, orders, soft).map_err(to_py)?))
}

/// One byte per detector order: 1 = highest detector first, 0 = lowest.
#[pyfunction]
fn tesseract_orders(py: Python<'_>, orders: u32) -> Bound<'_, PyBytes> {
    PyBytes::new(py, &crate::order_coins(orders).iter().map(|&c| c as u8).collect::<Vec<u8>>())
}

/// float64[shots]: each shot's answer cost (inf: none).
#[pyfunction]
#[pyo3(signature = (dem, detectors, shots, beam=20, pqlimit=1_000_000, orders=21))]
fn tesseract_costs<'py>(py: Python<'py>, dem: &PyDem, detectors: &[u8], shots: usize, beam: u32, pqlimit: u64, orders: u32) -> PyResult<Bound<'py, PyBytes>> {
    let decoder = crate::Tesseract::new(&dem.inner, beam, pqlimit, orders, false).map_err(to_py)?;
    let rows = BitRows::new(detectors, shots, dem.inner.n_detectors as usize).map_err(to_py)?;
    let costs = py.detach(|| decoder.costs(rows)).map_err(to_py)?;
    Ok(PyBytes::new(py, &pack(&costs)))
}

pub fn register(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(tesseract, m)?)?;
    m.add_function(wrap_pyfunction!(tesseract_orders, m)?)?;
    m.add_function(wrap_pyfunction!(tesseract_costs, m)?)?;
    Ok(())
}
