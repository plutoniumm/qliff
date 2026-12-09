//! Python binding: edges are little-endian u32 pairs, placements and path lengths little-endian u32 rows.
use pyo3::prelude::*;
use pyo3::types::PyBytes;
use qliff_core::wire::{pack, unpack, unpack_rows};
use qliff_glue::to_py;

/// Up to `most` placements of the `n`-node graph `small` on the `m`-node graph `big`, `n` u32 each.
#[pyfunction]
fn graph_embed<'py>(py: Python<'py>, n: usize, small: &[u8], m: usize, big: &[u8], most: usize) -> PyResult<Bound<'py, PyBytes>> {
    let (a, b) = (unpack_rows::<u32, 2>("small", small).map_err(to_py)?, unpack_rows::<u32, 2>("big", big).map_err(to_py)?);
    let out: Vec<u32> = py.detach(|| crate::embed(n, &a, m, &b, most).concat());
    Ok(PyBytes::new(py, &pack(&out)))
}

/// Per node of `from`, its path length to each of the `m` nodes (u32::MAX: none).
#[pyfunction]
fn graph_hops<'py>(py: Python<'py>, m: usize, edges: &[u8], from: &[u8]) -> PyResult<Bound<'py, PyBytes>> {
    let (e, f) = (unpack_rows::<u32, 2>("edges", edges).map_err(to_py)?, unpack::<u32>("from", from).map_err(to_py)?);
    let out = py.detach(|| crate::hops(m, &e, &f));
    Ok(PyBytes::new(py, &pack(&out)))
}

pub fn register(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(graph_embed, m)?)?;
    m.add_function(wrap_pyfunction!(graph_hops, m)?)?;
    Ok(())
}
