//! qliff-glue: the Python classes of the shared types, so every package's `py.rs` takes and returns the same ones.
//! Arrays cross as little-endian `bytes` (`qliff_core::wire`), errors go through `to_py`, slow calls release the GIL.
use pyo3::create_exception;
use pyo3::exceptions::{PyNotImplementedError, PyValueError};
use pyo3::prelude::*;
use pyo3::types::{PyBytes, PyDict};
use qliff_core::program::Path;
use qliff_core::sample::{Raw, Truth};
use qliff_core::wire::{pack, pack_rows, unpack, unpack_rows};
use qliff_core::{BitRows, Decoder, Dem, Error, Kept, Program};
use std::sync::{Arc, OnceLock};

mod legacy;
mod paths;
pub use legacy::PyColTableau;
pub use paths::{by_path, decode_paths};

create_exception!(_core, QliffError, PyValueError, "An argument is wrong. The message names it, the value given, and the fix.");
create_exception!(_core, Unsupported, PyNotImplementedError, "The input is valid, but this path cannot run it. The message says what to use instead.");

/// `Error::Invalid` -> `QliffError` (a `ValueError`), `Error::Unsupported` -> `Unsupported` (a `NotImplementedError`).
pub fn to_py(e: Error) -> PyErr {
    match e {
        Error::Invalid(m) => QliffError::new_err(m),
        Error::Unsupported(m) => Unsupported::new_err(m),
    }
}

// A dict's bytes, borrowed (a program's ops are the size of its circuit); empty when absent.
struct Buf<'py>(Option<Bound<'py, PyBytes>>);

impl std::ops::Deref for Buf<'_> {
    type Target = [u8];
    fn deref(&self) -> &[u8] {
        self.0.as_ref().map_or(&[], |b| b.as_bytes())
    }
}

fn bytes_of<'py>(d: &Bound<'py, PyDict>, key: &str) -> PyResult<Buf<'py>> {
    Ok(Buf(d.get_item(key)?.map(|v| v.cast_into::<PyBytes>()).transpose()?))
}

/// Rates cross as signed f32, one width for every rate; the core holds each as the f64 it is, exactly.
fn rates(name: &str, b: &[u8]) -> PyResult<Vec<f64>> {
    Ok(unpack::<f32>(name, b).map_err(to_py)?.into_iter().map(f64::from).collect())
}

fn pairs(name: &str, b: &[u8]) -> PyResult<Vec<[f64; 2]>> {
    Ok(unpack_rows::<f32, 2>(name, b).map_err(to_py)?.into_iter().map(|[x, y]| [x.into(), y.into()]).collect())
}

fn f32s(v: &[f64]) -> Vec<f32> {
    v.iter().map(|&x| x as f32).collect()
}

/// `_core.Program(n_qubits, arrays, like=None)`: `arrays` maps `qliff_core::Program` field names to little-endian bytes
/// (missing = empty); a `like` program alike this one (`Program::alike`) shares its `shared`.
#[pyclass(name = "Program", frozen, module = "qliff._core")]
pub struct PyProgram {
    pub inner: Arc<Program>,
    /// What a sampler worked out about this program and keeps for its next call (its plan).
    pub kept: Kept,
    /// The same for what the ops alone decide (the noiseless reference), shared by every program alike.
    pub shared: Arc<Kept>,
    /// `path()` and `has_leak`, asked on every sample call.
    facts: OnceLock<(Path, bool)>,
    records: OnceLock<usize>,
    leakless: OnceLock<Py<PyProgram>>,
}

/// The `shared` of the program without its leak ops, kept in the `shared` of the one with them.
struct Leakless(Arc<Kept>);

impl PyProgram {
    fn wrap(inner: Program, shared: Arc<Kept>) -> Self {
        PyProgram { inner: Arc::new(inner), kept: Kept::default(), shared, facts: OnceLock::new(), records: OnceLock::new(), leakless: OnceLock::new() }
    }

    pub fn facts(&self) -> (Path, bool) {
        *self.facts.get_or_init(|| self.inner.facts())
    }
}

const PROGRAM_FIELDS: [&str; 38] = [
    "ops", "table_ptr", "branch_w", "branch_ptr", "branch_ops", "twirl", "readouts", "resets", "xtalk", "xtalk_p", "det_ptr", "det_rec",
    "obs_ptr", "obs_rec", "chain_spec", "spec_ptr", "spec_level", "spec_init", "mat_ptr", "mats", "site_mod",
    "mod_ptr", "mod_chain", "mod_gain", "mod_fire", "leak_rate", "leak_mod", "leak_q", "leak_kick", "chain_view",
    "leak_hop", "leak_pick", "leak_hop_to", "leak_mclear", "leak_kick_pair", "rec_mod", "rec_side", "site_key",
];

#[pymethods]
impl PyProgram {
    #[new]
    #[pyo3(signature = (n_qubits, arrays, like=None, exact=None))]
    fn new(n_qubits: u32, arrays: &Bound<'_, PyDict>, like: Option<&PyProgram>, exact: Option<&Bound<'_, PyDict>>) -> PyResult<Self> {
        for key in arrays.keys() {
            let key: String = key.extract()?;
            if !PROGRAM_FIELDS.contains(&key.as_str()) {
                return Err(QliffError::new_err(format!("Program array must be one of {PROGRAM_FIELDS:?}, got {key:?}.")));
            }
        }
        let g = |k: &str| bytes_of(arrays, k);
        let mut p = Program {
            n_qubits,
            ops: unpack_rows("ops", &g("ops")?).map_err(to_py)?,
            table_ptr: unpack("table_ptr", &g("table_ptr")?).map_err(to_py)?,
            branch_w: rates("branch_w", &g("branch_w")?)?,
            branch_ptr: unpack("branch_ptr", &g("branch_ptr")?).map_err(to_py)?,
            branch_ops: unpack_rows("branch_ops", &g("branch_ops")?).map_err(to_py)?,
            twirl: unpack("twirl", &g("twirl")?).map_err(to_py)?,
            readouts: pairs("readouts", &g("readouts")?)?,
            resets: pairs("resets", &g("resets")?)?,
            xtalk: unpack_rows("xtalk", &g("xtalk")?).map_err(to_py)?,
            xtalk_p: pairs("xtalk_p", &g("xtalk_p")?)?,
            rec_mod: unpack("rec_mod", &g("rec_mod")?).map_err(to_py)?,
            rec_side: unpack_rows("rec_side", &g("rec_side")?).map_err(to_py)?,
            det_ptr: unpack("det_ptr", &g("det_ptr")?).map_err(to_py)?,
            det_rec: unpack("det_rec", &g("det_rec")?).map_err(to_py)?,
            obs_ptr: unpack("obs_ptr", &g("obs_ptr")?).map_err(to_py)?,
            obs_rec: unpack("obs_rec", &g("obs_rec")?).map_err(to_py)?,
            chain_spec: unpack("chain_spec", &g("chain_spec")?).map_err(to_py)?,
            spec_ptr: unpack("spec_ptr", &g("spec_ptr")?).map_err(to_py)?,
            spec_level: unpack("spec_level", &g("spec_level")?).map_err(to_py)?,
            spec_init: unpack("spec_init", &g("spec_init")?).map_err(to_py)?,
            chain_view: unpack("chain_view", &g("chain_view")?).map_err(to_py)?,
            mat_ptr: unpack("mat_ptr", &g("mat_ptr")?).map_err(to_py)?,
            mats: unpack("mats", &g("mats")?).map_err(to_py)?,
            site_mod: unpack("site_mod", &g("site_mod")?).map_err(to_py)?,
            site_key: unpack("site_key", &g("site_key")?).map_err(to_py)?,
            mod_ptr: unpack("mod_ptr", &g("mod_ptr")?).map_err(to_py)?,
            mod_chain: unpack("mod_chain", &g("mod_chain")?).map_err(to_py)?,
            mod_gain: unpack("mod_gain", &g("mod_gain")?).map_err(to_py)?,
            mod_fire: unpack_rows("mod_fire", &g("mod_fire")?).map_err(to_py)?,
            leak_rate: rates("leak_rate", &g("leak_rate")?)?,
            leak_mod: unpack("leak_mod", &g("leak_mod")?).map_err(to_py)?,
            leak_q: unpack_rows("leak_q", &g("leak_q")?).map_err(to_py)?,
            leak_kick: unpack_rows("leak_kick", &g("leak_kick")?).map_err(to_py)?,
            leak_kick_pair: unpack_rows("leak_kick_pair", &g("leak_kick_pair")?).map_err(to_py)?,
            leak_hop: unpack("leak_hop", &g("leak_hop")?).map_err(to_py)?,
            leak_pick: unpack("leak_pick", &g("leak_pick")?).map_err(to_py)?,
            leak_hop_to: unpack("leak_hop_to", &g("leak_hop_to")?).map_err(to_py)?,
            leak_mclear: unpack("leak_mclear", &g("leak_mclear")?).map_err(to_py)?,
        };
        if let Some(d) = exact {
            // A fit's rates as f64, where its slope steps finer than f32.
            let same = |k: &str, got: usize, want: usize| {
                if got == want {
                    Ok(())
                } else {
                    Err(QliffError::new_err(format!("exact {k:?} must hold every rate of the program as f64 ({want}), got {got}.")))
                }
            };
            for k in d.keys() {
                let k: String = k.extract()?;
                let b = bytes_of(d, &k)?;
                match k.as_str() {
                    "branch_w" | "leak_rate" => {
                        let v: Vec<f64> = unpack(&k, &b).map_err(to_py)?;
                        let at = if k == "branch_w" { &mut p.branch_w } else { &mut p.leak_rate };
                        same(&k, v.len(), at.len())?;
                        *at = v;
                    }
                    "readouts" | "resets" | "xtalk_p" => {
                        let v: Vec<[f64; 2]> = unpack_rows(&k, &b).map_err(to_py)?;
                        let at = match k.as_str() { "readouts" => &mut p.readouts, "resets" => &mut p.resets, _ => &mut p.xtalk_p };
                        same(&k, v.len(), at.len())?;
                        *at = v;
                    }
                    _ => return Err(QliffError::new_err(format!("exact must name rates of the program, got {k:?}."))),
                }
            }
        }
        p.check().map_err(to_py)?;
        let shared = like.filter(|l| p.alike(&l.inner)).map_or_else(Arc::default, |l| l.shared.clone());
        Ok(PyProgram::wrap(p, shared))
    }

    fn arrays<'py>(&self, py: Python<'py>) -> PyResult<Bound<'py, PyDict>> {
        let (p, d) = (&self.inner, PyDict::new(py));
        let put = |k: &str, v: Vec<u8>| d.set_item(k, PyBytes::new(py, &v));
        put("ops", pack_rows(&p.ops))?;
        put("table_ptr", pack(&p.table_ptr))?;
        put("branch_w", pack(&f32s(&p.branch_w)))?;
        put("branch_ptr", pack(&p.branch_ptr))?;
        put("branch_ops", pack_rows(&p.branch_ops))?;
        put("twirl", pack(&p.twirl))?;
        put("readouts", pack(&f32s(p.readouts.as_flattened())))?;
        put("resets", pack(&f32s(p.resets.as_flattened())))?;
        put("xtalk", pack_rows(&p.xtalk))?;
        put("xtalk_p", pack(&f32s(p.xtalk_p.as_flattened())))?;
        put("rec_mod", pack(&p.rec_mod))?;
        put("rec_side", pack_rows(&p.rec_side))?;
        put("det_ptr", pack(&p.det_ptr))?;
        put("det_rec", pack(&p.det_rec))?;
        put("obs_ptr", pack(&p.obs_ptr))?;
        put("obs_rec", pack(&p.obs_rec))?;
        put("chain_spec", pack(&p.chain_spec))?;
        put("spec_ptr", pack(&p.spec_ptr))?;
        put("spec_level", pack(&p.spec_level))?;
        put("spec_init", pack(&p.spec_init))?;
        put("chain_view", pack(&p.chain_view))?;
        put("mat_ptr", pack(&p.mat_ptr))?;
        put("mats", pack(&p.mats))?;
        put("site_mod", pack(&p.site_mod))?;
        put("site_key", pack(&p.site_key))?;
        put("mod_ptr", pack(&p.mod_ptr))?;
        put("mod_chain", pack(&p.mod_chain))?;
        put("mod_gain", pack(&p.mod_gain))?;
        put("mod_fire", pack_rows(&p.mod_fire))?;
        put("leak_rate", pack(&f32s(&p.leak_rate)))?;
        put("leak_mod", pack(&p.leak_mod))?;
        put("leak_q", pack_rows(&p.leak_q))?;
        put("leak_kick", pack_rows(&p.leak_kick))?;
        put("leak_kick_pair", pack_rows(&p.leak_kick_pair))?;
        put("leak_hop", pack(&p.leak_hop))?;
        put("leak_pick", pack(&p.leak_pick))?;
        put("leak_hop_to", pack(&p.leak_hop_to))?;
        put("leak_mclear", pack(&p.leak_mclear))?;
        Ok(d)
    }

    #[getter]
    fn n_qubits(&self) -> u32 {
        self.inner.n_qubits
    }

    #[getter]
    fn n_records(&self) -> usize {
        *self.records.get_or_init(|| self.inner.n_records())
    }

    #[getter]
    fn n_detectors(&self) -> usize {
        self.inner.n_detectors()
    }

    #[getter]
    fn n_observables(&self) -> usize {
        self.inner.n_observables()
    }

    #[getter]
    fn n_sites(&self) -> usize {
        self.inner.n_sites()
    }

    #[getter]
    fn n_marks(&self) -> usize {
        self.inner.n_marks()
    }

    #[getter]
    fn n_chains(&self) -> usize {
        self.inner.n_chains()
    }

    #[getter]
    fn has_leak(&self) -> bool {
        self.facts().1
    }

    #[getter]
    fn has_signed(&self) -> bool {
        self.inner.has_signed()
    }

    /// "frame" or "shot": the sampler this program runs on.
    fn path(&self) -> &'static str {
        match self.facts().0 {
            Path::Frame => "frame",
            Path::Shot => "shot",
        }
    }

    /// The program with every way into leakage removed, made once and kept (the leaky split asks on every call).
    fn without_leak(&self, py: Python<'_>) -> PyResult<Py<PyProgram>> {
        if let Some(found) = self.leakless.get() {
            return Ok(found.clone_ref(py));
        }
        let shared = self.shared.get(|_: &Leakless| true, || Ok(Leakless(Arc::default()))).map_err(to_py)?.0.clone();
        let made = Py::new(py, PyProgram::wrap(self.inner.without_leak(), shared))?;
        Ok(self.leakless.get_or_init(|| made).clone_ref(py))
    }

    /// float64[n_sites]: E[M] of every site.
    fn mean_multipliers<'py>(&self, py: Python<'py>) -> Bound<'py, PyBytes> {
        PyBytes::new(py, &pack(&self.inner.mean_multipliers()))
    }
}

/// `_core.Dem(n_detectors, n_observables, p, det_ptr, det, obs_ptr, obs, origin=b"")`.
#[pyclass(name = "Dem", frozen, module = "qliff._core")]
pub struct PyDem {
    pub inner: Dem,
}

impl PyDem {
    pub fn wrap(inner: Dem) -> Self {
        PyDem { inner }
    }
}

#[pymethods]
impl PyDem {
    #[new]
    #[pyo3(signature = (n_detectors, n_observables, p, det_ptr, det, obs_ptr, obs, origin=None))]
    #[allow(clippy::too_many_arguments)]
    fn new(
        n_detectors: u32,
        n_observables: u32,
        p: &[u8],
        det_ptr: &[u8],
        det: &[u8],
        obs_ptr: &[u8],
        obs: &[u8],
        origin: Option<&[u8]>,
    ) -> PyResult<Self> {
        let d = Dem {
            n_detectors,
            n_observables,
            p: unpack("p", p).map_err(to_py)?,
            det_ptr: unpack("det_ptr", det_ptr).map_err(to_py)?,
            det: unpack("det", det).map_err(to_py)?,
            obs_ptr: unpack("obs_ptr", obs_ptr).map_err(to_py)?,
            obs: unpack("obs", obs).map_err(to_py)?,
            origin: unpack("origin", origin.unwrap_or(&[])).map_err(to_py)?,
        };
        d.check().map_err(to_py)?;
        Ok(PyDem { inner: d })
    }

    /// `{"p", "det_ptr", "det", "obs_ptr", "obs", "origin"}` as bytes.
    fn arrays<'py>(&self, py: Python<'py>) -> PyResult<Bound<'py, PyDict>> {
        let (m, d) = (&self.inner, PyDict::new(py));
        d.set_item("p", PyBytes::new(py, &pack(&m.p)))?;
        d.set_item("det_ptr", PyBytes::new(py, &pack(&m.det_ptr)))?;
        d.set_item("det", PyBytes::new(py, &pack(&m.det)))?;
        d.set_item("obs_ptr", PyBytes::new(py, &pack(&m.obs_ptr)))?;
        d.set_item("obs", PyBytes::new(py, &pack(&m.obs)))?;
        d.set_item("origin", PyBytes::new(py, &pack(&m.origin)))?;
        Ok(d)
    }

    #[getter]
    fn n_detectors(&self) -> u32 {
        self.inner.n_detectors
    }

    #[getter]
    fn n_observables(&self) -> u32 {
        self.inner.n_observables
    }

    fn __len__(&self) -> usize {
        self.inner.len()
    }
}

/// Any built-in decoder, as Python sees it (each decoder crate has a factory, e.g. `_core.mwpm(dem)`).
#[pyclass(name = "RustDecoder", frozen, module = "qliff._core")]
pub struct PyDecoder {
    pub inner: Box<dyn Decoder>,
}

impl PyDecoder {
    pub fn new(d: impl Decoder + 'static) -> Self {
        PyDecoder { inner: Box::new(d) }
    }
}

#[pymethods]
impl PyDecoder {
    /// `decode(detectors, shots) -> (predictions, logits)`: packed bits in, packed bits and float32 (or b"") out.
    fn decode<'py>(&self, py: Python<'py>, detectors: &[u8], shots: usize) -> PyResult<(Bound<'py, PyBytes>, Bound<'py, PyBytes>)> {
        let rows = BitRows::new(detectors, shots, self.inner.n_detectors()).map_err(to_py)?;
        let out = py.detach(|| self.inner.decode(rows)).map_err(to_py)?;
        Ok((PyBytes::new(py, &out.predictions.data), PyBytes::new(py, &pack(&out.logits))))
    }

    #[getter]
    fn n_detectors(&self) -> usize {
        self.inner.n_detectors()
    }

    #[getter]
    fn n_observables(&self) -> usize {
        self.inner.n_observables()
    }
}

fn truth_to_py<'py>(py: Python<'py>, t: &Truth) -> PyResult<Bound<'py, PyDict>> {
    let d = PyDict::new(py);
    d.set_item("fault_ptr", PyBytes::new(py, &pack(&t.fault_ptr)))?;
    d.set_item("faults", PyBytes::new(py, &pack_rows(&t.faults)))?;
    d.set_item("fx", PyBytes::new(py, &t.fx.data))?;
    d.set_item("fz", PyBytes::new(py, &t.fz.data))?;
    d.set_item("leaks", PyBytes::new(py, &pack_rows(&t.leaks)))?;
    d.set_item("states", PyBytes::new(py, &t.states))?;
    d.set_item("lost", PyBytes::new(py, &pack(&t.lost)))?;
    d.set_item("flips", PyBytes::new(py, &pack_rows(&t.flips)))?;
    Ok(d)
}

/// A sampler's `Raw` as the dict `qliff.shots` reads; b"" for a table not asked for, or for weights all 1.
pub fn raw_to_py<'py>(py: Python<'py>, raw: &Raw) -> PyResult<Bound<'py, PyDict>> {
    let d = PyDict::new(py);
    d.set_item("records", PyBytes::new(py, &raw.records.data))?;
    d.set_item("detectors", PyBytes::new(py, &raw.detectors.data))?;
    d.set_item("observables", PyBytes::new(py, &raw.observables.data))?;
    d.set_item("weights", PyBytes::new(py, &pack(&raw.weights)))?;
    match &raw.truth {
        Some(t) => d.set_item("truth", truth_to_py(py, t)?)?,
        None => d.set_item("truth", py.None())?,
    }
    d.set_item("redo", PyBytes::new(py, &pack(&raw.redo)))?;
    d.set_item("redo_ptr", PyBytes::new(py, &pack(&raw.redo_ptr)))?;
    d.set_item("redo_faults", PyBytes::new(py, &pack_rows(&raw.redo_faults)))?;
    Ok(d)
}

/// `np.unique` of float64 rows as bytes -> int64 (first, inv) (`qliff_core::lower::unique_rows`).
#[pyfunction]
fn lower_unique<'py>(py: Python<'py>, rows: &[u8], cols: usize) -> PyResult<(Bound<'py, PyBytes>, Bound<'py, PyBytes>)> {
    let rows: Vec<u64> = unpack("rows", rows).map_err(to_py)?;
    let (first, inv) = py.detach(|| qliff_core::lower::unique_rows(&rows, cols));
    Ok((PyBytes::new(py, &pack(&first)), PyBytes::new(py, &pack(&inv))))
}

/// `lower_order(major, minor) -> order`: int64 in, int64 out; `np.lexsort((minor, major))`.
#[pyfunction]
fn lower_order<'py>(py: Python<'py>, major: &[u8], minor: &[u8]) -> PyResult<Bound<'py, PyBytes>> {
    let (major, minor): (Vec<i64>, Vec<i64>) = (unpack("major", major).map_err(to_py)?, unpack("minor", minor).map_err(to_py)?);
    if major.len() != minor.len() {
        return Err(QliffError::new_err(format!("lower_order keys must have one value per op each, got {} and {}.", major.len(), minor.len())));
    }
    Ok(PyBytes::new(py, &pack(&py.detach(|| qliff_core::lower::pair_order(&major, &minor)))))
}

/// `lower_ops(n_qubits, prims, flat, instrs, events) -> (cols, rows, floors, top)`: int64 (k, 3) prims, uint32 targets,
/// int64 (j, 7) instructions and (k, 3) events (`qliff_core::lower::ops_into`).
#[pyfunction]
#[allow(clippy::type_complexity)]
fn lower_ops<'py>(py: Python<'py>, n_qubits: usize, prims: &[u8], flat: &[u8], instrs: &[u8], events: &[u8]) -> PyResult<(Bound<'py, PyBytes>, Bound<'py, PyBytes>, Bound<'py, PyBytes>, i64)> {
    let (prims, flat): (Vec<[i64; 3]>, Vec<u32>) = (unpack_rows("prims", prims).map_err(to_py)?, unpack("flat", flat).map_err(to_py)?);
    let (instrs, events): (Vec<[i64; 7]>, Vec<[i64; 3]>) = (unpack_rows("instrs", instrs).map_err(to_py)?, unpack_rows("events", events).map_err(to_py)?);
    let n = qliff_core::lower::op_count(&instrs);
    let (mut laid, mut cols) = (None, None);
    let rows = PyBytes::new_with(py, 16 * n, |rows| {
        cols = Some(PyBytes::new_with(py, 22 * n, |cols| {
            laid = Some(py.detach(|| qliff_core::lower::ops_into(n_qubits, &prims, &flat, &instrs, &events, cols, rows)).map_err(to_py)?);
            Ok(())
        })?);
        Ok(())
    })?;
    let (Some((floors, top)), Some(cols)) = (laid, cols) else {
        return Err(QliffError::new_err("lower_ops must fill its op tables, got none. Report this as a qliff bug."));
    };
    Ok((cols, rows, PyBytes::new(py, &pack(&floors)), top))
}

/// `lower_window(a, b, stop, q, r, letter) -> (lo, hi)`: uint32 a, b, uint8 (n, 8) stop, int64 queries.
#[pyfunction]
fn lower_window<'py>(py: Python<'py>, a: &[u8], b: &[u8], stop: &[u8], q: &[u8], r: &[u8], letter: &[u8]) -> PyResult<(Bound<'py, PyBytes>, Bound<'py, PyBytes>)> {
    let (a, b): (Vec<u32>, Vec<u32>) = (unpack("a", a).map_err(to_py)?, unpack("b", b).map_err(to_py)?);
    let stop: Vec<[u8; 8]> = unpack_rows("stop", stop).map_err(to_py)?;
    let (q, r, letter): (Vec<i64>, Vec<i64>, Vec<i64>) = (unpack("q", q).map_err(to_py)?, unpack("r", r).map_err(to_py)?, unpack("letter", letter).map_err(to_py)?);
    let (lo, hi) = py.detach(|| qliff_core::lower::windows(&a, &b, &stop, &q, &r, &letter)).map_err(to_py)?;
    Ok((PyBytes::new(py, &pack(&lo)), PyBytes::new(py, &pack(&hi))))
}

/// `lower_hops(n, edges) -> dist`: uint32 pairs in, float64 (n, n) out; `qliff_core::lower::hops`.
#[pyfunction]
fn lower_hops<'py>(py: Python<'py>, n: usize, edges: &[u8]) -> PyResult<Bound<'py, PyBytes>> {
    let edges: Vec<[u32; 2]> = unpack_rows("edges", edges).map_err(to_py)?;
    if let Some(e) = edges.iter().find(|e| e.iter().any(|&q| q as usize >= n)) {
        return Err(QliffError::new_err(format!("lower_hops edges must name qubits below {n}, got {e:?}.")));
    }
    Ok(PyBytes::new(py, &pack(&py.detach(|| qliff_core::lower::hops(n, &edges)))))
}

/// Bytes the core owns, as a read-only buffer for Python without a copy; never written after `new`.
#[pyclass(name = "Table", frozen, module = "qliff._core")]
pub struct PyTable {
    data: Box<dyn AsRef<[u8]> + Send + Sync>,
}

impl PyTable {
    pub fn new(data: Box<dyn AsRef<[u8]> + Send + Sync>) -> Self {
        PyTable { data }
    }
}

#[pymethods]
impl PyTable {
    fn __len__(&self) -> usize {
        (*self.data).as_ref().len()
    }

    unsafe fn __getbuffer__(slf: Bound<'_, Self>, view: *mut pyo3::ffi::Py_buffer, flags: std::os::raw::c_int) -> PyResult<()> {
        let bytes: &[u8] = (*slf.get().data).as_ref();
        // SAFETY: FillInfo keeps a reference to `slf` in view->obj, so the table outlives the view; `data`
        // is a heap block never moved or written after `new` (frozen class); readonly = 1 refuses writers.
        let r = unsafe { pyo3::ffi::PyBuffer_FillInfo(view, slf.as_ptr(), bytes.as_ptr() as *mut std::os::raw::c_void, bytes.len() as pyo3::ffi::Py_ssize_t, 1, flags) };
        if r == -1 {
            return Err(PyErr::fetch(slf.py()));
        }
        Ok(())
    }

    /// Nothing to release: PyBuffer_Release drops the reference FillInfo took.
    unsafe fn __releasebuffer__(&self, _view: *mut pyo3::ffi::Py_buffer) {}
}

/// `tune(threads, gpu, shot, frame, skip, bp)`: holds `qliff tune`'s scales for the GPU `gpu` (`skip`: GPUs to avoid)
/// and starts rayon's pool on `threads` (0 leaves it); false when the pool already ran.
#[pyfunction]
#[pyo3(signature = (threads, gpu, shot, frame, skip=Vec::new(), bp=[1.0; 4]))]
fn tune(threads: usize, gpu: String, shot: [f64; 4], frame: [f64; 4], skip: Vec<String>, bp: [f64; 4]) -> bool {
    qliff_core::device::set_tuned(Some(qliff_core::device::Tuned { gpu, scales: [shot, frame, bp], skip }));
    threads == 0 || qliff_core::device::set_threads(threads)
}

/// Starts rayon's global pool as qliff runs it (`qliff_core::device::pool`); false when it already ran.
#[pyfunction]
fn pool() -> bool {
    qliff_core::device::set_threads(0)
}

/// The parts of the last cost `auto` asked, in the built-in numbers, for `qliff tune` to fit; None before any.
#[pyfunction]
fn gpu_cost() -> Option<[f64; 4]> {
    qliff_core::device::last()
}

pub fn register(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<PyTable>()?;
    m.add_function(wrap_pyfunction!(tune, m)?)?;
    m.add_function(wrap_pyfunction!(pool, m)?)?;
    m.add_function(wrap_pyfunction!(gpu_cost, m)?)?;
    m.add_function(wrap_pyfunction!(lower_hops, m)?)?;
    m.add_function(wrap_pyfunction!(lower_unique, m)?)?;
    m.add_function(wrap_pyfunction!(lower_order, m)?)?;
    m.add_function(wrap_pyfunction!(lower_ops, m)?)?;
    m.add_function(wrap_pyfunction!(lower_window, m)?)?;
    m.add_class::<PyProgram>()?;
    m.add_class::<PyDem>()?;
    m.add_class::<PyDecoder>()?;
    m.add_class::<PyColTableau>()?;
    m.add("QliffError", m.py().get_type::<QliffError>())?;
    m.add("Unsupported", m.py().get_type::<Unsupported>())?;
    Ok(())
}

/// A sampler's `device=` (auto, cpu or gpu; None: `QLIFF_GPU`'s), for `qliff_core::device::on`.
pub fn device(device: Option<&str>) -> PyResult<Option<qliff_core::device::Device>> {
    device
        .map(|d| {
            qliff_core::device::Device::parse(d).ok_or_else(|| {
                pyo3::exceptions::PyValueError::new_err(format!("device must be one of 'auto', 'cpu', 'gpu', got '{d}'. Pass device='auto'."))
            })
        })
        .transpose()
}
