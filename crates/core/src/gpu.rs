//! The GPU the packages share (CubeCL: CUDA, else wgpu on Metal or Vulkan); None from `run` means the CPU path.
use std::collections::HashMap;
use std::panic::{catch_unwind, AssertUnwindSafe};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Mutex, OnceLock};
use std::time::Duration;

pub use cubecl;
use cubecl::prelude::*;
use cubecl::server::Handle;
use cubecl::std::tensor::TensorHandle;
use cubecl::wgpu::{WgpuDevice, WgpuRuntime};
use cubecl::{calculate_cube_count_elemwise, CubeElement};

pub enum Client {
    #[cfg(not(target_os = "macos"))]
    Cuda(ComputeClient<cubecl::cuda::CudaRuntime>),
    Wgpu(ComputeClient<WgpuRuntime>),
}

pub struct Gpu {
    pub client: Client,
    pub name: String,
    /// Set once a launch failed: a lost Vulkan device can hang or hand back rows it never wrote.
    dead: AtomicBool,
}

impl Gpu {
    fn new(client: Client, name: String) -> Gpu {
        Gpu { client, name, dead: AtomicBool::new(false) }
    }

    fn usable(&self) -> bool {
        !self.dead.load(Ordering::Relaxed) && !crate::device::skipped(&self.name)
    }
}

/// Launches on one runtime's client; None on a failure.
pub trait Job {
    type Out;
    fn run<R: Runtime>(&mut self, c: &ComputeClient<R>) -> Option<Self::Out>;
}

static NOTE: Mutex<Option<String>> = Mutex::new(None);
static PANIC: Mutex<String> = Mutex::new(String::new());

/// A GPU path fell back to the CPU for `why` (the latest is kept).
pub fn note(why: String) {
    *NOTE.lock().unwrap_or_else(|e| e.into_inner()) = Some(why);
}

/// Why a GPU that is there runs nothing (no GPU at all is no note).
pub fn noted() -> Option<String> {
    NOTE.lock().unwrap_or_else(|e| e.into_inner()).clone()
}

/// The device, found once; a wgpu GPU whose launches fail gives way to its GL backend (Mesa 21.2 Vulkan on a UHD 630).
pub fn device() -> Option<&'static Gpu> {
    static GPU: OnceLock<Option<Gpu>> = OnceLock::new();
    static GL: OnceLock<Option<Gpu>> = OnceLock::new();
    let first = GPU.get_or_init(|| quiet(open)).as_ref()?;
    if first.usable() {
        return Some(first);
    }
    if !matches!(first.client, Client::Wgpu(_)) {
        return None;
    }
    GL.get_or_init(|| quiet(open_gl)).as_ref().filter(|g| g.usable())
}

/// A runtime that cannot start panics inside CubeCL: keep the message, do not print it.
fn quiet(open: fn() -> Option<Gpu>) -> Option<Gpu> {
    let hook = std::panic::take_hook();
    std::panic::set_hook(Box::new(|info| *PANIC.lock().unwrap_or_else(|e| e.into_inner()) = info.to_string()));
    let found = open();
    std::panic::set_hook(hook);
    found
}

fn open_gl() -> Option<Gpu> {
    let setup = catch_unwind(|| cubecl::wgpu::init_setup::<cubecl::wgpu::OpenGl>(&WgpuDevice::DefaultDevice, Default::default())).ok()?;
    let name = format!("{} · wgpu GL", setup.adapter.get_info().name);
    let c = catch_unwind(AssertUnwindSafe(|| WgpuRuntime::client(&cubecl::wgpu::init_device(setup, Default::default())))).ok()?;
    works(&c).then(|| Gpu::new(Client::Wgpu(c), name))
}

pub use crate::device::{asked, forced, on, wanted, Device};

/// What a run would do, for `take`'s cost model (`chunk`: the shots a CPU thread runs together).
#[derive(Clone, Copy, Debug)]
pub enum Work {
    Shot { qubits: usize, gates: usize, sites: usize, reads: usize, shots: usize, chunk: usize },
    Frame { ops: usize, shots: usize },
    Bp { edges: usize, shots: usize, iters: usize },
}

/// For `auto`: where `cost` has the GPU a fifth faster, once the time it would have saved pays for its compile.
pub fn take(work: Work) -> bool {
    let Some(g) = device().filter(|_| asked() != Device::Cpu) else {
        return false;
    };
    let threads = rayon::current_num_threads().max(1) as f64;
    let (parts, key) = cost(g, work, threads);
    crate::device::seen(parts);
    let s = crate::device::tuned(&g.name).map_or([1.0; 4], |t| t.scales[key.0 as usize]);
    let (cpu, gpu, compile) = (parts[0] * s[0], parts[1] * s[1] + parts[2] * s[2], parts[3] * s[3]);
    let mut saved = SAVED.lock().unwrap_or_else(|e| e.into_inner());
    let got = saved.get_or_insert_with(HashMap::new).entry(key).or_insert(0.0);
    if asked() == Device::Gpu {
        *got = f64::INFINITY;
        return true;
    }
    if gpu >= 0.8 * cpu {
        return false;
    }
    // Ski rental: run on the CPU until what the GPU would have saved passes its compile time.
    if *got >= compile {
        *got = f64::INFINITY;
        return true;
    }
    *got += cpu - gpu;
    false
}

/// Per kernel (kind, width): the time the GPU would have saved, against its compile (infinite once compiled).
static SAVED: Mutex<Option<HashMap<(u8, usize), f64>>> = Mutex::new(None);

/// Cost parts (CPU s, GPU fixed s, GPU s by size, compile s) and the kernel's key. Shot sampler, ns per shot: device
/// 0.084 a gate and 32-qubit word, 0.093 a site, 0.031 a read and row-word; CPU thread 15.6 a site, 0.96 a read and
/// row-word. Fitted on a GH200 and 70 Grace cores (surface codes, within 30%); a GPU run costs at least 25000 shots.
// One GPU, one CPU and one Mac behind every coefficient; `qliff tune` rescales them per machine.
fn cost(g: &Gpu, work: Work, threads: f64) -> ([f64; 4], (u8, usize)) {
    let cuda = g.name.starts_with("CUDA");
    match work {
        Work::Shot { qubits, gates, sites, reads, shots, chunk } => {
            let w = qubits.div_ceil(32).max(1);
            let (wf, n) = (w as f64, shots as f64);
            let rows = reads as f64 * qubits as f64 * wf / 32.0;
            let cpu_ns = 15.6 * sites as f64 + 0.96 * rows;
            let gpu_ns = (0.084 * gates as f64 * wf + 0.093 * sites as f64 + 0.031 * rows) * if cuda { 1.0 } else { METAL };
            let cpu = cpu_ns * 1e-9 * (n / threads).max(n.min(chunk as f64));
            ([cpu, 5e-3, gpu_ns * 1e-9 * n.max(25_000.0), if cuda { 8.0 } else { METAL_COMPILE }], (0, w))
        }
        Work::Frame { ops, shots } => {
            let n = shots as f64 * ops as f64;
            // As one overhead: the GPU is faster past 4e9 site-shots.
            ([n * 2.5e-10, 0.5, n * 1.25e-10, 0.0], (1, 0))
        }
        Work::Bp { edges, shots, iters } => {
            // A quarter of the shots never converge and run all `iters` on the CPU (device f32 cannot replace f64);
            // the rest converge in 3.6. 8.5 ns an edge-iteration per CPU thread, 0.13 on an M4 Max. Fitted to
            // surface d = 11, p = 1e-3: the CPU's part left is 0.56, 0.81 and 0.94 at max_iter 10, 30 and 100.
            let (e, n, it) = (edges as f64, shots as f64, iters as f64);
            let cpu = 8.5e-9 * e * n * it.min(3.6 + 0.25 * it) / threads;
            let left = 8.5e-9 * e * n * (0.27 * it + 0.8).min(it) / threads;
            ([cpu, 5e-3, left.max(0.13e-9 * e * n * 6.0), 1.0], (2, 0))
        }
    }
}

/// An M4 Max's shot sampler time over a GH200's, per shot (surface d = 3 and 5), and its compile seconds.
const METAL: f64 = 3.0;
const METAL_COMPILE: f64 = 1.5;

/// Dispatch sizing on Metal: 40 ms of work at the kernel's rate so far, so the window server waits little; the rate
/// is read off the time past the kernel's least dispatch, as one shot takes as long as thousands.
pub struct Pace(Mutex<Option<HashMap<(u64, u64), (f64, f64)>>>);

impl Pace {
    pub const fn new() -> Pace {
        Pace(Mutex::new(None))
    }

    /// Items filling a dispatch of kernel (`key`, `unit`); programs of one width differ in least time.
    pub fn items(&self, key: u64, unit: f64) -> usize {
        let rate = self.0.lock().unwrap_or_else(|e| e.into_inner()).as_ref().and_then(|m| m.get(&(key, unit.to_bits())).map(|r| r.0));
        let budget = rate.map_or(2e6, |r| r * 0.04);
        ((budget / unit.max(1.0)) as usize).max(1)
    }

    /// Time past the least dispatch is work; the rate moves a quarter of the way (half oscillates), fully when slower.
    pub fn seen(&self, key: u64, unit: f64, items: f64, took: Duration) {
        let (t, work) = (took.as_secs_f64().max(1e-6), items * unit.max(1.0));
        let mut m = self.0.lock().unwrap_or_else(|e| e.into_inner());
        let (rate, least) = m.get_or_insert_with(HashMap::new).entry((key, unit.to_bits())).or_insert((f64::INFINITY, t));
        *least = least.min(t);
        let now = work / (t - *least).max(0.1 * t);
        *rate = if now < *rate { now } else { *rate + 0.25 * (now - *rate) };
    }
}

impl Default for Pace {
    fn default() -> Self {
        Pace::new()
    }
}

/// `f`, aborting past `QLIFF_GPU_WATCHDOG_MS` (a display's GPU must not stall the window server).
pub fn watch<T>(f: impl FnOnce() -> T) -> T {
    let Some(ms) = std::env::var("QLIFF_GPU_WATCHDOG_MS").ok().and_then(|v| v.parse::<u64>().ok()) else {
        return f();
    };
    let done = std::sync::Arc::new(std::sync::atomic::AtomicBool::new(false));
    let seen = done.clone();
    std::thread::spawn(move || {
        std::thread::sleep(Duration::from_millis(ms));
        if !seen.load(Ordering::Relaxed) {
            eprintln!("qliff: a GPU dispatch ran past QLIFF_GPU_WATCHDOG_MS={ms}: aborting");
            std::process::abort();
        }
    });
    let out = f();
    done.store(true, Ordering::Relaxed);
    out
}

/// `job` on the device, or None; the answer counts only if a round trip passes after (lost devices return stale rows).
pub fn run<J: Job>(job: &mut J) -> Option<J::Out> {
    if !wanted() {
        return None;
    }
    let gpu = device()?;
    let _turn = crate::device::turn()?;
    let got = catch_unwind(AssertUnwindSafe(|| match &gpu.client {
        #[cfg(not(target_os = "macos"))]
        Client::Cuda(c) => checked(c, job),
        Client::Wgpu(c) => checked(c, job),
    }));
    let _ = catch_unwind(AssertUnwindSafe(|| match &gpu.client {
        #[cfg(not(target_os = "macos"))]
        Client::Cuda(c) => c.memory_cleanup(),
        Client::Wgpu(c) => c.memory_cleanup(),
    }));
    match got {
        Ok(Ok(out)) => out,
        _ => {
            gpu.dead.store(true, Ordering::Relaxed);
            note(format!("a GPU launch on {} failed, so that call ran on the CPU and {} is not used again", gpu.name, gpu.name));
            None
        }
    }
}

fn checked<R: Runtime, J: Job>(c: &ComputeClient<R>, job: &mut J) -> Result<Option<J::Out>, ()> {
    STUCK.store(false, Ordering::Relaxed);
    let out = job.run(c);
    if !STUCK.load(Ordering::Relaxed) && works(c) {
        Ok(out)
    } else {
        Err(())
    }
}

/// CUDA (NVIDIA), else a wgpu GPU: discrete, then integrated (Apple's, on Metal); never a software one.
fn open() -> Option<Gpu> {
    #[cfg(not(target_os = "macos"))]
    match catch_unwind(|| cubecl::cuda::CudaRuntime::client(&Default::default())) {
        Ok(c) if works(&c) => return Some(Gpu::new(Client::Cuda(c), "CUDA device 0".into())),
        // Opened but a kernel does not run: said, unlike no GPU at all.
        Ok(_) => note(format!(
            "CUDA device 0 opened but its test kernel failed ({}), so the GPU paths run on the CPU. An NVRTC newer than \
             the driver causes this: put a CUDA toolkit no newer than nvidia-smi's 'CUDA Version' first, as in \
             export LD_LIBRARY_PATH=/usr/local/cuda-12.8/lib64:$LD_LIBRARY_PATH",
            PANIC.lock().unwrap_or_else(|e| e.into_inner()).lines().last().unwrap_or("no message")
        )),
        Err(_) => {
            // No driver library is no GPU; anything else is a GPU that did not start.
            let why = PANIC.lock().unwrap_or_else(|e| e.into_inner()).clone();
            let missing = ["libcuda", "nvcuda", "Unable to dynamically load", "not found", "NoDevice", "no CUDA"].iter().any(|m| why.contains(m));
            if !missing && std::path::Path::new("/dev/nvidia0").exists() {
                note(format!("CUDA did not start ({}), so the GPU paths run on the CPU", why.lines().last().unwrap_or("no message")));
            }
        }
    }
    [WgpuDevice::DiscreteGpu(0), WgpuDevice::IntegratedGpu(0)].into_iter().find_map(|d| {
        let c = catch_unwind(|| WgpuRuntime::client(&d)).ok()?;
        let name = format!("{} {d:?}", WgpuRuntime::name(&c));
        works(&c).then(|| Gpu::new(Client::Wgpu(c), name))
    })
}

#[cube(launch)]
fn probe(out: &mut Array<u32>) {
    let p = ABSOLUTE_POS;
    if p < out.len() {
        out[p] = (p as u32) ^ 0x9e37_79b9u32;
    }
}

fn works<R: Runtime>(c: &ComputeClient<R>) -> bool {
    catch_unwind(AssertUnwindSafe(|| {
        let n = 1000;
        let h = c.empty(n * 4);
        let (cc, cd) = launch_size(c, n);
        probe::launch::<R>(c, cc, cd, arg::<R, u32>(&h, n));
        read::<R, u32>(c, &h).is_some_and(|v| v.iter().enumerate().all(|(i, &x)| x == i as u32 ^ 0x9e37_79b9))
    }))
    .unwrap_or(false)
}

pub fn up<R: Runtime>(c: &ComputeClient<R>, v: &[u32]) -> Handle {
    c.create_from_slice(u32::as_bytes(v))
}

pub fn up_f32<R: Runtime>(c: &ComputeClient<R>, v: &[f32]) -> Handle {
    c.create_from_slice(f32::as_bytes(v))
}

pub fn read<R: Runtime, T: CubeElement>(c: &ComputeClient<R>, h: &Handle) -> Option<Vec<T>> {
    Some(T::from_bytes(&wait(c.read_async(vec![h.clone()]))?.ok()?.pop()?).to_vec())
}

/// The longest a read-back may take, launches and a first compile included (CUDA's shot kernel compiles in 8 s).
const WAIT: Duration = Duration::from_secs(30);

/// Set when a read-back did not come back within `WAIT`; `run` then retires the device.
// One flag for every device and thread (a job's runs are one thread's); per device if runs overlap.
static STUCK: AtomicBool = AtomicBool::new(false);

/// `f`, or None after `WAIT`: Mesa's GL and Vulkan drivers on a UHD 630 can leave a read pending for good.
pub fn wait<F: std::future::Future>(f: F) -> Option<F::Output> {
    struct Unpark(std::thread::Thread);
    impl std::task::Wake for Unpark {
        fn wake(self: std::sync::Arc<Self>) {
            self.0.unpark();
        }
    }
    let waker = std::task::Waker::from(std::sync::Arc::new(Unpark(std::thread::current())));
    let mut cx = std::task::Context::from_waker(&waker);
    let mut f = std::pin::pin!(f);
    let end = std::time::Instant::now() + WAIT;
    loop {
        if let std::task::Poll::Ready(out) = f.as_mut().poll(&mut cx) {
            return Some(out);
        }
        let now = std::time::Instant::now();
        if now >= end {
            STUCK.store(true, Ordering::Relaxed);
            return None;
        }
        std::thread::park_timeout(end - now);
    }
}

pub fn arg<R: Runtime, T: CubeElement>(h: &Handle, len: usize) -> ArrayArg<R> {
    TensorHandle::<R>::new_contiguous([len], h.clone(), T::cube_type()).into_arg().into_array_arg()
}

/// One thread an item, 256 a cube.
pub fn launch_size<R: Runtime>(c: &ComputeClient<R>, threads: usize) -> (CubeCount, CubeDim) {
    let dim = CubeDim::new_1d(256);
    (calculate_cube_count_elemwise(c, threads, dim), dim)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_kernel_as_slow_for_one_item_as_for_thousands_does_not_shrink_its_dispatches_to_one() {
        let pace = Pace::new();
        let mut items = vec![];
        for k in 0..60 {
            let n = pace.items(7, 29_000.0);
            let ms = 80.0 + 0.0032 * n.saturating_sub(25_000) as f64 + if k == 0 { 120.0 } else { 0.0 };
            pace.seen(7, 29_000.0, n as f64, Duration::from_secs_f64(ms / 1000.0));
            items.push(n);
        }
        let last = &items[20..];
        assert!(last.iter().all(|&n| n >= 10_000), "{items:?}");
        assert!(last.iter().all(|&n| 0.0032 * n.saturating_sub(25_000) as f64 <= 80.0), "{items:?}");
        let fast = Pace::new();
        for _ in 0..20 {
            let n = fast.items(7, 100.0);
            fast.seen(7, 100.0, n as f64, Duration::from_secs_f64((10.0 + 1e-4 * n as f64) / 1000.0));
        }
        let mut slow = vec![];
        for _ in 0..40 {
            let n = fast.items(7, 29_000.0);
            fast.seen(7, 29_000.0, n as f64, Duration::from_secs_f64((80.0 + 0.0032 * n.saturating_sub(25_000) as f64) / 1000.0));
            slow.push(n);
        }
        assert!(slow[20..].iter().all(|&n| n >= 10_000), "{slow:?}");
    }
}
