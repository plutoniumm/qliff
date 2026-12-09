//! qliff._core: the one Python extension. It only gathers: every crate registers its own names.
use pyo3::prelude::*;

#[cfg(not(target_os = "emscripten"))]
#[global_allocator]
static GLOBAL: mimalloc::MiMalloc = mimalloc::MiMalloc;

#[pymodule]
fn _core(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add("__version__", env!("CARGO_PKG_VERSION"))?;
    m.add("__doc__", "qliff native core.")?;
    // Pyodide cannot spawn threads: the pool is the calling thread (bits do not depend on thread count).
    #[cfg(target_os = "emscripten")]
    let _ = rayon::ThreadPoolBuilder::new().num_threads(1).use_current_thread().build_global();
    qliff_glue::register(m)?;
    qliff_frame::py::register(m)?;
    qliff_shot::py::register(m)?;
    qliff_dem::py::register(m)?;
    qliff_uf::py::register(m)?;
    qliff_mwpm::py::register(m)?;
    qliff_correlated::py::register(m)?;
    qliff_bp::py::register(m)?;
    qliff_tesseract::py::register(m)?;
    qliff_trellis::py::register(m)?;
    qliff_tn::py::register(m)?;
    qliff_gf2::py::register(m)?;
    qliff_graph::py::register(m)?;
    Ok(())
}
