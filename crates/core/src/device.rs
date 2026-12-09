//! Where a run goes, `device=` of a sampler or `QLIFF_GPU`: one choice for every GPU path (crate::gpu `take`).
use std::cell::Cell;
use std::sync::Mutex;

/// `Auto` takes the GPU where the cost model has it faster, `Cpu` never, `Gpu` whenever there is one.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Device {
    Auto,
    Cpu,
    Gpu,
}

impl Device {
    /// `auto`, `cpu` or `gpu` (and `QLIFF_GPU`'s `0` and `1`, as cpu and gpu); None for anything else.
    pub fn parse(s: &str) -> Option<Device> {
        match s {
            "auto" | "" => Some(Device::Auto),
            "cpu" | "0" => Some(Device::Cpu),
            "gpu" | "1" => Some(Device::Gpu),
            _ => None,
        }
    }
}

thread_local! {
    static ASKED: Cell<Option<Device>> = const { Cell::new(None) };
}

/// `f` with `device` asked for on this thread (a sampler's `device=`, over `QLIFF_GPU`; None leaves it).
pub fn on<T>(device: Option<Device>, f: impl FnOnce() -> T) -> T {
    let Some(device) = device else {
        return f();
    };
    struct Back(Option<Device>);
    impl Drop for Back {
        fn drop(&mut self) {
            ASKED.with(|a| a.set(self.0));
        }
    }
    let _back = Back(ASKED.with(|a| a.replace(Some(device))));
    f()
}

/// This thread's `on`, else `QLIFF_GPU` (anything unknown reads as auto).
pub fn asked() -> Device {
    ASKED.with(|a| a.get()).unwrap_or_else(|| std::env::var("QLIFF_GPU").ok().and_then(|v| Device::parse(&v)).unwrap_or(Device::Auto))
}

/// One GPU job at a time in this process (None: run on the CPU). CubeCL logs a failed allocation instead of raising it,
/// so concurrent jobs that overrun memory read back rows no kernel wrote.
pub fn turn() -> Option<std::sync::MutexGuard<'static, ()>> {
    static ONE: Mutex<()> = Mutex::new(());
    match ONE.try_lock() {
        Ok(g) => Some(g),
        Err(std::sync::TryLockError::Poisoned(e)) => Some(e.into_inner()),
        Err(std::sync::TryLockError::WouldBlock) => None,
    }
}

pub fn wanted() -> bool {
    asked() != Device::Cpu
}

/// `gpu`: a caller that picks its path by size takes the GPU whenever it can.
pub fn forced() -> bool {
    asked() == Device::Gpu
}

/// `qliff tune`'s numbers for the GPU named `gpu`: a scale per part per `gpu::cost` kind, and GPUs to skip.
#[derive(Clone, Debug)]
pub struct Tuned {
    pub gpu: String,
    pub scales: [[f64; 4]; 3],
    pub skip: Vec<String>,
}

static TUNED: Mutex<Option<Tuned>> = Mutex::new(None);
/// The parts of the last `gpu::cost` asked, in the built-in numbers (`qliff tune` fits its scales to them).
static LAST: Mutex<Option<[f64; 4]>> = Mutex::new(None);

pub fn set_tuned(t: Option<Tuned>) {
    *TUNED.lock().unwrap_or_else(|e| e.into_inner()) = t;
}

pub fn tuned(gpu: &str) -> Option<Tuned> {
    TUNED.lock().unwrap_or_else(|e| e.into_inner()).as_ref().filter(|t| t.gpu == gpu).cloned()
}

pub fn skipped(gpu: &str) -> bool {
    TUNED.lock().unwrap_or_else(|e| e.into_inner()).as_ref().is_some_and(|t| t.skip.iter().any(|s| s == gpu))
}

/// Each rayon thread's stack: a worker waiting in a join runs other jobs on it, so nesting overflows std's 2 MiB.
pub const STACK: usize = 64 << 20;

/// rayon's pool as qliff builds it: `n` threads (0: RAYON_NUM_THREADS, else one a core), each with `STACK`.
pub fn pool(n: usize) -> rayon::ThreadPoolBuilder {
    let b = rayon::ThreadPoolBuilder::new().stack_size(STACK);
    if n > 0 { b.num_threads(n) } else { b }
}

/// rayon's global pool, `pool(n)`; false when it already runs (its size is fixed once it starts).
pub fn set_threads(n: usize) -> bool {
    pool(n).build_global().is_ok()
}

pub fn seen(parts: [f64; 4]) {
    *LAST.lock().unwrap_or_else(|e| e.into_inner()) = Some(parts);
}

pub fn last() -> Option<[f64; 4]> {
    *LAST.lock().unwrap_or_else(|e| e.into_inner())
}


#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_device_is_asked_for_one_call() {
        assert_eq!([Device::parse("auto"), Device::parse("0"), Device::parse("gpu"), Device::parse("f64")], [Some(Device::Auto), Some(Device::Cpu), Some(Device::Gpu), None]);
        let before = asked();
        assert_eq!(on(Some(Device::Cpu), || (asked(), on(Some(Device::Gpu), asked), asked())), (Device::Cpu, Device::Gpu, Device::Cpu));
        assert_eq!(on(None, asked), before);
        assert_eq!(asked(), before);
    }

    #[test]
    fn a_worker_has_room_for_nested_jobs() {
        fn deep(left: usize) -> usize {
            let frame = std::hint::black_box([1u8; 4096]);
            if left <= frame.len() { frame[0] as usize } else { frame[1] as usize + deep(left - frame.len()) }
        }
        assert_eq!(pool(2).build().unwrap().install(|| deep(8 << 20)), (8 << 20) / 4096);
    }

    #[test]
    fn tuned_numbers_are_for_their_gpu() {
        set_tuned(Some(Tuned { gpu: "a test GPU".into(), scales: [[2.0; 4]; 3], skip: vec!["a broken GPU".into()] }));
        assert!(skipped("a broken GPU") && !skipped("a test GPU"));
        assert_eq!(tuned("a test GPU").map(|t| t.scales[0][0]), Some(2.0));
        assert!(tuned("another GPU").is_none());
        set_tuned(None);
    }
}
