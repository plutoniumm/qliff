//! Python binding of the DEM builder.
use pyo3::prelude::*;
use pyo3::types::{PyByteArray, PyBytes};
use qliff_core::wire::{pack, unpack};
use qliff_glue::{to_py, PyDem, PyProgram};

/// Little-endian float64 bytes, read in place when aligned (a fit reads them on every candidate), else copied.
fn floats(b: &[u8]) -> qliff_core::Result<std::borrow::Cow<'_, [f64]>> {
    // SAFETY: every bit pattern is an f64; `align_to` hands out only whole, aligned values
    let (pre, mid, post) = unsafe { b.align_to::<f64>() };
    if cfg!(target_endian = "little") && pre.is_empty() && post.is_empty() {
        return Ok(std::borrow::Cow::Borrowed(mid));
    }
    unpack("share", b).map(std::borrow::Cow::Owned)
}

#[pyclass(name = "DemStructure", frozen, module = "qliff._core")]
struct PyStructure {
    inner: crate::Structure,
}

#[pymethods]
impl PyStructure {
    #[new]
    fn new(py: Python<'_>, program: &PyProgram) -> PyResult<Self> {
        Ok(PyStructure { inner: py.detach(|| crate::structure(&program.inner)).map_err(to_py)? })
    }

    fn dem(&self, py: Python<'_>, program: &PyProgram) -> PyResult<PyDem> {
        let p = py.detach(|| crate::price(&self.inner, &program.inner)).map_err(to_py)?;
        Ok(PyDem::wrap(qliff_core::Dem { p, ..self.inner.dem.clone() }))
    }

    /// float64[mechanisms]: the probabilities alone.
    fn price<'py>(&self, py: Python<'py>, program: &PyProgram) -> PyResult<Bound<'py, PyBytes>> {
        let p = py.detach(|| crate::price(&self.inner, &program.inner)).map_err(to_py)?;
        Ok(PyBytes::new(py, &pack(&p)))
    }

    /// (int32[causes], float64[causes], int32[causes], bool): each cause's mechanism, probability and source, and whether
    /// the law is exact; `share` (from `shares`) fixes the second-order prices, a lone 0.0 gives first order.
    #[allow(clippy::type_complexity)]
    #[pyo3(signature = (program, share=None))]
    fn terms<'py>(&self, py: Python<'py>, program: &PyProgram, share: Option<&[u8]>) -> PyResult<(Bound<'py, PyBytes>, Bound<'py, PyBytes>, Bound<'py, PyBytes>, bool)> {
        let held = share.map(floats).transpose().map_err(to_py)?;
        let (mech, w, src, exact) = py.detach(|| crate::terms(&self.inner, &program.inner, held.as_deref())).map_err(to_py)?;
        Ok((PyBytes::new(py, &pack(&mech)), PyBytes::new(py, &pack(&w)), PyBytes::new(py, &pack(&src)), exact))
    }

    #[pyo3(signature = (program, share=None))]
    fn causes<'py>(&self, py: Python<'py>, program: &PyProgram, share: Option<&[u8]>) -> PyResult<Bound<'py, PyBytes>> {
        let held = share.map(floats).transpose().map_err(to_py)?;
        let w = py.detach(|| crate::weights(&self.inner, &program.inner, held.as_deref())).map_err(to_py)?;
        Ok(PyBytes::new(py, &pack(&w)))
    }

    /// float64[...]: what the second-order prices of `program` hold fixed, for `terms` to take back.
    fn shares<'py>(&self, py: Python<'py>, program: &PyProgram) -> PyResult<Bound<'py, PyBytes>> {
        let out = py.detach(|| crate::shares(&self.inner, &program.inner)).map_err(to_py)?;
        Ok(PyBytes::new(py, &pack(&out)))
    }

    /// int32[n_records]: each record flip's mechanism (-1: it flips nothing, -2: no readout row).
    fn flip_mech<'py>(&self, py: Python<'py>) -> Bound<'py, PyBytes> {
        PyBytes::new(py, &pack(&self.inner.rec_mech))
    }

    /// The detectors whose noiseless parity is random (gauges), ascending.
    fn gauge(&self) -> Vec<u32> {
        self.inner.gauge.clone()
    }

    /// (site_ptr uint32[n_sites + 1], branch_mech int32[...]).
    fn branch_mech<'py>(&self, py: Python<'py>) -> (Bound<'py, PyBytes>, Bound<'py, PyBytes>) {
        (PyBytes::new(py, &pack(&self.inner.site_ptr)), PyBytes::new(py, &pack(&self.inner.branch_mech)))
    }
}

/// `dem_noiseless(program, shots, seed) -> bytes`: packed (shots, n_records) records of noiseless runs.
#[pyfunction]
fn dem_noiseless<'py>(py: Python<'py>, program: &PyProgram, shots: usize, seed: u64) -> Bound<'py, PyBytes> {
    let rows = py.detach(|| crate::noiseless(&program.inner, shots, seed));
    PyBytes::new(py, &rows.data)
}

/// `dem_obs_frames(program) -> bytes`: packed (n_marks, 2 * n_qubits * n_observables), `obs_frames`.
#[pyfunction]
fn dem_obs_frames<'py>(py: Python<'py>, program: &PyProgram) -> PyResult<Bound<'py, PyBytes>> {
    let m = py.detach(|| crate::obs_frames(&program.inner)).map_err(to_py)?;
    Ok(PyBytes::new(py, &m.data))
}

/// `dem_coins(program) -> (bits, ptr, coins)`: per record its bit when every coin is 0 (uint8), and its coins (uint32, CSR).
#[pyfunction]
fn dem_coins<'py>(py: Python<'py>, program: &PyProgram) -> PyResult<(Bound<'py, PyBytes>, Bound<'py, PyBytes>, Bound<'py, PyBytes>)> {
    let rec = py.detach(|| crate::coins(&program.inner)).map_err(to_py)?;
    let bits: Vec<u8> = rec.iter().map(|r| r.0 as u8).collect();
    let mut ptr = vec![0u32];
    ptr.extend(rec.iter().scan(0u32, |n, r| {
        *n += r.1.len() as u32;
        Some(*n)
    }));
    let coins: Vec<u32> = rec.into_iter().flat_map(|r| r.1).collect();
    Ok((PyBytes::new(py, &bits), PyBytes::new(py, &pack(&ptr)), PyBytes::new(py, &pack(&coins))))
}

/// `dem_key(program) -> int`: equal for two programs iff they share one `DemStructure`.
#[pyfunction]
fn dem_key(py: Python<'_>, program: &PyProgram) -> u64 {
    py.detach(|| crate::key(&program.inner))
}

/// `dem_graphlike(dem, structure=None) -> Dem`: mechanisms split as stim does by `structure`'s sites, else covered.
#[pyfunction]
#[pyo3(signature = (dem, structure=None))]
fn dem_graphlike(py: Python<'_>, dem: &PyDem, structure: Option<PyRef<'_, PyStructure>>) -> PyResult<PyDem> {
    let s = structure.as_ref().map(|s| &s.inner);
    Ok(PyDem::wrap(py.detach(|| crate::graphlike(&dem.inner, s)).map_err(to_py)?))
}

/// `turn_walk(ops, turns, dets, max_size, max_order) -> dict of bytes`: `qliff.noise.Turn`'s walk. `ops`: (n_qubits,
/// kind u8, code u8, a u32, b u32, cond u32); `turns`: (key i64, q0 u32, q1 u32, support u16); `dets`: (ptr u32, records u32).
#[pyfunction]
#[allow(clippy::type_complexity)]
fn turn_walk<'py>(
    py: Python<'py>,
    ops: (usize, Vec<u8>, Vec<u8>, Vec<u8>, Vec<u8>, Vec<u8>),
    turns: (Vec<u8>, Vec<u8>, Vec<u8>, Vec<u8>),
    dets: (Vec<u8>, Vec<u8>),
    max_size: usize,
    max_order: usize,
) -> PyResult<Bound<'py, pyo3::types::PyDict>> {
    use qliff_core::wire::unpack;
    let u32s = |name: &str, b: &[u8]| unpack::<u32>(name, b).map_err(to_py);
    let (a, b, cond) = (u32s("a", &ops.3)?, u32s("b", &ops.4)?, u32s("cond", &ops.5)?);
    let key = unpack::<i64>("key", &turns.0).map_err(to_py)?;
    let (q0, q1) = (u32s("q0", &turns.1)?, u32s("q1", &turns.2)?);
    let sup: Vec<u16> = turns.3.chunks_exact(2).map(|c| u16::from_le_bytes([c[0], c[1]])).collect();
    let (det_ptr, det_rec) = (u32s("det_ptr", &dets.0)?, u32s("det_rec", &dets.1)?);
    let inp = crate::turn::Input {
        n: ops.0,
        kind: &ops.1,
        code: &ops.2,
        a: &a,
        b: &b,
        cond: &cond,
        key: &key,
        q0: &q0,
        q1: &q1,
        sup: &sup,
        det_ptr: &det_ptr,
        det_rec: &det_rec,
        max_size,
        max_order,
    };
    let w = py.detach(|| crate::turn::walk(&inp)).map_err(to_py)?;
    let d = pyo3::types::PyDict::new(py);
    let maps: Vec<u8> = w.maps.iter().flat_map(|m| m.iter().map(|&v| v as u8)).collect();
    let u16b = |v: &[u16]| -> Vec<u8> { v.iter().flat_map(|x| x.to_le_bytes()).collect() };
    d.set_item("kind", PyBytes::new(py, &w.kind))?;
    d.set_item("na", PyBytes::new(py, &pack(&w.na)))?;
    d.set_item("nb", PyBytes::new(py, &pack(&w.nb)))?;
    d.set_item("ma", PyBytes::new(py, &pack(&w.ma)))?;
    d.set_item("mb", PyBytes::new(py, &pack(&w.mb)))?;
    d.set_item("maps", PyBytes::new(py, &maps))?;
    d.set_item("site_turn", PyBytes::new(py, &pack(&w.site_turn)))?;
    d.set_item("site_node", PyBytes::new(py, &pack(&w.site_node)))?;
    d.set_item("site_mask", PyBytes::new(py, &u16b(&w.site_mask)))?;
    d.set_item("site_all", PyBytes::new(py, &u16b(&w.site_all)))?;
    d.set_item("site_rep", PyBytes::new(py, &w.site_rep))?;
    d.set_item("site_phase", PyBytes::new(py, &w.site_phase))?;
    d.set_item("rel_ptr", PyBytes::new(py, &pack(&w.rel_ptr)))?;
    d.set_item("rel_site", PyBytes::new(py, &pack(&w.rel_site)))?;
    d.set_item("rel_tau", PyBytes::new(py, &w.rel_tau))?;
    d.set_item("combo_rel", PyBytes::new(py, &pack(&w.combo_rel)))?;
    d.set_item("combo_pq", PyBytes::new(py, &w.combo_pq))?;
    d.set_item("combo_m", PyBytes::new(py, &w.combo_m))?;
    d.set_item("combo_empty", PyBytes::new(py, &w.combo_empty))?;
    Ok(d)
}

/// A fit's law by source: `Law(causes)`, then `add(idx, counts)` (int32 causes, int64 causes a pair), then `close(rows)`
/// (int64, each pair's row, ascending). The other methods take and give float64 bytes, scipy's and numpy's to the bit.
#[pyclass(name = "Law", module = "qliff._core")]
struct PyLaw {
    inner: crate::law::Law,
}

// n float64 bytes written in place by `fill` without the GIL (through a copy when not aligned)
fn filled<'py>(py: Python<'py>, n: usize, fill: impl FnOnce(&mut [f64]) -> qliff_core::Result<()> + Send) -> PyResult<Bound<'py, PyBytes>> {
    PyBytes::new_with(py, n * 8, |b| fill_in(py, b, n, fill))
}

// `filled` as a bytearray: numpy's view of it can be written (a caller can add columns in place)
fn filled_array<'py>(py: Python<'py>, n: usize, fill: impl FnOnce(&mut [f64]) -> qliff_core::Result<()> + Send) -> PyResult<Bound<'py, PyByteArray>> {
    PyByteArray::new_with(py, n * 8, |b| fill_in(py, b, n, fill))
}

fn fill_in(py: Python<'_>, b: &mut [u8], n: usize, fill: impl FnOnce(&mut [f64]) -> qliff_core::Result<()> + Send) -> PyResult<()> {
    // SAFETY: every bit pattern is an f64; `align_to_mut` hands out only whole, aligned values
    let (pre, mid, post) = unsafe { b.align_to_mut::<f64>() };
    if cfg!(target_endian = "little") && pre.is_empty() && post.is_empty() {
        return py.detach(|| fill(mid)).map_err(to_py);
    }
    let mut v = vec![0.0; n];
    py.detach(|| fill(&mut v)).map_err(to_py)?;
    b.copy_from_slice(&pack(&v));
    Ok(())
}

/// `law_dense(ap, aj, ax, bp, bj, bx, cols, k=None) -> bytearray`: float64 (a's rows, cols), the dense (a @ b) * k[:, None].
#[pyfunction]
#[allow(clippy::too_many_arguments)]
#[pyo3(signature = (ap, aj, ax, bp, bj, bx, cols, k=None))]
fn law_dense<'py>(py: Python<'py>, ap: &[u8], aj: &[u8], ax: &[u8], bp: &[u8], bj: &[u8], bx: &[u8], cols: usize, k: Option<&[u8]>) -> PyResult<Bound<'py, PyByteArray>> {
    // the indices are copied each call; reading them in place as `floats` does is the upgrade
    let ints = |name: &str, b: &[u8]| unpack::<i64>(name, b).map_err(to_py);
    let (ap, aj, bp, bj) = (ints("ap", ap)?, ints("aj", aj)?, ints("bp", bp)?, ints("bj", bj)?);
    let (ax, bx, k) = (floats(ax).map_err(to_py)?, floats(bx).map_err(to_py)?, floats(k.unwrap_or(&[])).map_err(to_py)?);
    filled_array(py, ap.len().saturating_sub(1) * cols, |out| crate::law::dense((&ap, &aj, &ax), (&bp, &bj, &bx), cols, &k, out))
}

#[pymethods]
impl PyLaw {
    #[new]
    fn new(causes: usize) -> Self {
        PyLaw { inner: crate::law::Law::new(causes) }
    }

    fn add(&mut self, idx: &[u8], counts: &[u8]) -> PyResult<()> {
        let (idx, counts): (Vec<i32>, Vec<i64>) = (unpack("idx", idx).map_err(to_py)?, unpack("counts", counts).map_err(to_py)?);
        self.inner.add(&idx, &counts).map_err(to_py)
    }

    fn close(&mut self, py: Python<'_>, rows: &[u8]) -> PyResult<()> {
        let rows: Vec<i64> = unpack("rows", rows).map_err(to_py)?;
        let law = &mut self.inner;
        py.detach(|| law.close(&rows)).map_err(to_py)
    }

    #[getter]
    fn pairs(&self) -> usize {
        self.inner.pairs()
    }

    #[getter]
    fn terms(&self) -> usize {
        self.inner.terms()
    }

    /// (uint64 ptr, uint32 causes, uint32 rows): the join as CSR without its values, and each pair's row.
    fn parts<'py>(&self, py: Python<'py>) -> (Bound<'py, PyBytes>, Bound<'py, PyBytes>, Bound<'py, PyBytes>) {
        let (ptr, idx, rows) = self.inner.parts();
        (PyBytes::new(py, &pack(ptr)), PyBytes::new(py, &pack(idx)), PyBytes::new(py, &pack(rows)))
    }

    fn odd<'py>(&self, py: Python<'py>, q: &[u8]) -> PyResult<Bound<'py, PyBytes>> {
        let (q, law) = (floats(q).map_err(to_py)?, &self.inner);
        filled(py, law.pairs(), |out| law.odd(&q, out))
    }

    #[pyo3(signature = (odd, r, up=None))]
    fn back<'py>(&self, py: Python<'py>, odd: &[u8], r: &[u8], up: Option<&[u8]>) -> PyResult<Bound<'py, PyBytes>> {
        let (odd, r, law, up) = (floats(odd).map_err(to_py)?, floats(r).map_err(to_py)?, &self.inner, up.unwrap_or(&[]));
        filled(py, law.causes(), |out| law.back(&odd, &r, up, out))
    }

    /// (odd bytes, left bytearray): `odd(q)` and the law's value on `rows` rows at it, in one pass (`Law::model`).
    #[pyo3(signature = (q, up, rows))]
    fn model<'py>(&self, py: Python<'py>, q: &[u8], up: Option<&[u8]>, rows: usize) -> PyResult<(Bound<'py, PyBytes>, Bound<'py, PyByteArray>)> {
        let (q, law, up, mut left) = (floats(q).map_err(to_py)?, &self.inner, up.unwrap_or(&[]), vec![0.0; rows]);
        let odd = filled(py, law.pairs(), |out| law.model(&q, up, out, &mut left))?;
        Ok((odd, PyByteArray::new(py, &pack(&left))))
    }

    /// bytearray: the law's value on `rows` rows at the pairs' `odd` (`Law::left`).
    #[pyo3(signature = (odd, up, rows))]
    fn left<'py>(&self, py: Python<'py>, odd: &[u8], up: Option<&[u8]>, rows: usize) -> PyResult<Bound<'py, PyByteArray>> {
        let (odd, law, up) = (floats(odd).map_err(to_py)?, &self.inner, up.unwrap_or(&[]));
        filled_array(py, rows, |out| law.left(&odd, up, out))
    }

    /// bytes: each row's sign under the law where `coin` (a byte a row) is set, else 1 (`Law::signed`).
    #[pyo3(signature = (odd, up, coin))]
    fn signed<'py>(&self, py: Python<'py>, odd: &[u8], up: Option<&[u8]>, coin: &[u8]) -> PyResult<Bound<'py, PyBytes>> {
        let (odd, law, up) = (floats(odd).map_err(to_py)?, &self.inner, up.unwrap_or(&[]));
        filled(py, coin.len(), |out| law.signed(&odd, up, coin, out))
    }
}

pub fn register(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(turn_walk, m)?)?;
    m.add_class::<PyStructure>()?;
    m.add_class::<PyLaw>()?;
    m.add_function(wrap_pyfunction!(law_dense, m)?)?;
    m.add_function(wrap_pyfunction!(dem_graphlike, m)?)?;
    m.add_function(wrap_pyfunction!(dem_noiseless, m)?)?;
    m.add_function(wrap_pyfunction!(dem_coins, m)?)?;
    m.add_function(wrap_pyfunction!(dem_key, m)?)?;
    m.add_function(wrap_pyfunction!(dem_obs_frames, m)?)?;
    Ok(())
}
