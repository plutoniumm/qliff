//! The `ColTableau` class `qliff.Simulator` runs on, over `qliff_core::tableau::Inv`.
use pyo3::prelude::*;
use qliff_core::rng::entropy_seed;
use qliff_core::tableau::Inv;
use qliff_core::wire::unpack_rows;

#[pyclass(name = "ColTableau", module = "qliff._core")]
#[derive(Clone)]
pub struct PyColTableau {
    pub inner: Inv,
    /// Every M and MR outcome, in order (a reset writes none).
    record: Vec<bool>,
}

#[pymethods]
impl PyColTableau {
    #[new]
    #[pyo3(signature = (n, seed=None))]
    fn new(n: usize, seed: Option<u64>) -> Self {
        PyColTableau { inner: Inv::new(n, seed.unwrap_or_else(entropy_seed)), record: Vec::new() }
    }

    #[getter]
    fn n(&self) -> usize {
        self.inner.n()
    }

    fn gate(&mut self, op: u8, a: usize, b: usize) {
        self.inner.gate(op, a, b)
    }

    fn run(&mut self, ops: Vec<(u8, u32, u32)>) {
        self.inner.run(ops.into_iter().map(|(op, a, b)| (op, a as usize, b as usize)))
    }

    /// Runs `Program` op rows (little-endian u32 `[kind | code << 8, a, b, c]`) without noise, as `Circuit.run`.
    fn run_ops(&mut self, py: Python<'_>, ops: &[u8]) -> PyResult<()> {
        let ops = unpack_rows::<u32, 4>("ops", ops).map_err(crate::to_py)?;
        let (t, record) = (&mut self.inner, &mut self.record);
        py.detach(|| t.run_ops(&ops, record));
        Ok(())
    }

    #[pyo3(signature = (a, force=None))]
    fn measure(&mut self, a: usize, force: Option<bool>) -> bool {
        let bit = self.inner.measure(a, force);
        self.record.push(bit);
        bit
    }

    fn mr(&mut self, a: usize) -> bool {
        let bit = self.inner.mr(a);
        self.record.push(bit);
        bit
    }

    fn reset(&mut self, a: usize) {
        self.inner.reset(a)
    }

    #[getter]
    fn record(&self) -> Vec<bool> {
        self.record.clone()
    }

    fn clear_record(&mut self) {
        self.record.clear()
    }

    fn stabilizers(&mut self) -> Vec<(bool, Vec<u8>, Vec<u8>)> {
        self.inner.stabilizers()
    }

    fn expectation(&mut self, px: Vec<u8>, pz: Vec<u8>) -> i8 {
        self.inner.expectation(&px, &pz)
    }

    #[pyo3(signature = (px, pz, force=None))]
    fn measure_pauli(&mut self, px: Vec<u8>, pz: Vec<u8>, force: Option<bool>) -> (bool, bool) {
        self.inner.measure_pauli(&px, &pz, force)
    }

    fn __deepcopy__(&self, _memo: &Bound<'_, PyAny>) -> Self {
        self.clone()
    }
}
