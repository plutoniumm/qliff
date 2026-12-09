//! Python binding: every table is packed bit rows (`qliff._abi.pack`), `n` rows of `bits` bits.
use pyo3::prelude::*;
use pyo3::types::PyBytes;
use qliff_core::BitRows;
use qliff_glue::to_py;

use crate::clifford::{self, Op};
use crate::Row;

fn rows(data: &[u8], n: usize, bits: usize) -> PyResult<Vec<Row>> {
    Ok(crate::rows(BitRows::new(data, n, bits).map_err(to_py)?))
}

/// A basis of the vectors orthogonal to every row, one per free column, ascending.
#[pyfunction]
fn gf2_nullspace<'py>(py: Python<'py>, data: &[u8], n: usize, bits: usize) -> PyResult<Bound<'py, PyBytes>> {
    let m = rows(data, n, bits)?;
    let out = py.detach(|| crate::pack(&crate::nullspace(m, bits), bits));
    Ok(PyBytes::new(py, &out.data))
}

/// One byte per row: 1 when it is outside the span of the rows before it.
#[pyfunction]
fn gf2_new<'py>(py: Python<'py>, data: &[u8], n: usize, bits: usize) -> PyResult<Bound<'py, PyBytes>> {
    let m = rows(data, n, bits)?;
    let out: Vec<u8> = py.detach(|| crate::new(m, bits).into_iter().map(u8::from).collect());
    Ok(PyBytes::new(py, &out))
}

/// Each row with generators multiplied in greedily while that lowers its weight.
#[pyfunction]
fn gf2_reduce_weight<'py>(py: Python<'py>, data: &[u8], n: usize, gens: &[u8], n_gens: usize, bits: usize) -> PyResult<Bound<'py, PyBytes>> {
    let (v, g) = (rows(data, n, bits)?, rows(gens, n_gens, bits)?);
    let out = py.detach(|| crate::pack(&crate::reduce_weight(v, &g), bits));
    Ok(PyBytes::new(py, &out.data))
}

/// Packed (n_a, n_b) bits: bit j of row i is the parity of a[i] AND b[j].
#[pyfunction]
fn gf2_products<'py>(py: Python<'py>, a: &[u8], n_a: usize, b: &[u8], n_b: usize, bits: usize) -> PyResult<Bound<'py, PyBytes>> {
    let (x, y) = (rows(a, n_a, bits)?, rows(b, n_b, bits)?);
    let out = py.detach(|| crate::products(&x, &y));
    Ok(PyBytes::new(py, &out.data))
}

// Ops cross as uint32 (code, a, b) rows; a bad qubit or code is an error, not a panic.
fn ops(data: &[u8], n: usize) -> PyResult<Vec<Op>> {
    let w = |c: &[u8], i: usize| u32::from_le_bytes([c[4 * i], c[4 * i + 1], c[4 * i + 2], c[4 * i + 3]]) as usize;
    let out: Vec<Op> = data.chunks_exact(12).map(|c| (w(c, 0) as u8, w(c, 1), w(c, 2))).collect();
    if data.len() % 12 != 0 || out.iter().any(|&(g, a, b)| g > clifford::MR || a >= n || b >= n) {
        return Err(pyo3::exceptions::PyValueError::new_err(format!(
            "ops must be uint32 (code, a, b) rows with a known gate code on qubits below {n}, got {} bytes.",
            data.len()
        )));
    }
    Ok(out)
}

fn bytes(ops: &[Op]) -> Vec<u8> {
    ops.iter().flat_map(|&(g, a, b)| [g as u32, a as u32, b as u32]).flat_map(u32::to_le_bytes).collect()
}

/// A Clifford block re-synthesised on `pairs` -> (greedy, exact, tidied, canonical) op rows or None; exact only on
/// <= 6 qubits, below `below` and the greedy count, within `budget` states (0: none). `fresh`: qubits start in |0>.
#[pyfunction]
#[pyo3(signature = (data, n, pairs, below, budget, fresh=false))]
#[allow(clippy::type_complexity)]
fn clifford_synth<'py>(py: Python<'py>, data: &[u8], n: usize, pairs: &[u8], below: usize, budget: usize, fresh: bool) -> PyResult<[Option<Bound<'py, PyBytes>>; 4]> {
    let (block, pairs) = (ops(data, n)?, ops(pairs, n)?);
    let pairs: Vec<(usize, usize)> = pairs.iter().map(|&(_, a, b)| (a, b)).collect();
    let got = py.detach(|| {
        let g = clifford::greedy(n, &block, &pairs);
        let cut = g.as_ref().map_or(below, |g| below.min(g.iter().filter(|o| clifford::two(o.0)).count()));
        let e = if budget > 0 { clifford::exact(n, &block, &pairs, cut, budget) } else { None };
        [g, e, Some(clifford::tidy(n, &block)), clifford::layers(n, &block, &pairs, fresh)].map(|o| o.map(|o| bytes(&o)))
    });
    Ok(got.map(|o| o.map(|b| PyBytes::new(py, &b))))
}

/// Whether two gate lists on n qubits are the same Clifford, signs included.
#[pyfunction]
fn clifford_same(py: Python<'_>, a: &[u8], b: &[u8], n: usize) -> PyResult<bool> {
    let (a, b) = (ops(a, n)?, ops(b, n)?);
    Ok(py.detach(|| clifford::tableau(n, &a) == clifford::tableau(n, &b)))
}

/// Whether two small circuits on n qubits have the same faults one for one (`pairs`: pair-gate faults on both qubits).
#[pyfunction]
fn fault_same(py: Python<'_>, a: &[u8], b: &[u8], n: usize, pairs: bool) -> PyResult<bool> {
    let (a, b) = (ops(a, n)?, ops(b, n)?);
    Ok(py.detach(|| clifford::same_faults(n, &a, &b, pairs)))
}

pub fn register(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(gf2_nullspace, m)?)?;
    m.add_function(wrap_pyfunction!(gf2_new, m)?)?;
    m.add_function(wrap_pyfunction!(gf2_reduce_weight, m)?)?;
    m.add_function(wrap_pyfunction!(gf2_products, m)?)?;
    m.add_function(wrap_pyfunction!(clifford_synth, m)?)?;
    m.add_function(wrap_pyfunction!(clifford_same, m)?)?;
    m.add_function(wrap_pyfunction!(fault_same, m)?)?;
    Ok(())
}
