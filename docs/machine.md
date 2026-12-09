# Run on your machine

qliff picks its speed settings from the machine it runs on: the core build, the thread count, and a GPU for some
parts. Two commands show and set them: `qliff status` and `qliff tune`.

## Check this machine

Run this in a shell:

```sh
qliff status
```

`python -m qliff status` prints the same. In Python, `qliff.status()` returns it as a string:

```python run
import qliff

print(qliff.status())
```

The output above is from the machine that built this page. It reads:

- `CPU`: the chip, the core build in use (`AVX2`, `SSE2`, `NEON`, ...), the logical cores and the threads qliff runs.
- `RAM`: the total and what a new process can take.
- `GPU`: the GPU qliff found, and how it talks to it (CUDA, Metal, wgpu). `no f64` means the GPU has no 64-bit
  floats, so the BP and TN decoders stay on the CPU.
- The table: where each part runs, by the rules in [Choose CPU or GPU](#choose-cpu-or-gpu).
- The last line: the date of the last `qliff tune`, or `not tuned`.

A line marked `!` says why a GPU that is there ran nothing, or that an x86-64 CPU runs the baseline core where the
wheel's AVX2 core would run faster.

## Tune this machine

Run this in a shell, on a quiet machine:

```sh
qliff tune
```

`qliff tune` runs short probes and saves what it finds. It refuses when the CPU or the GPU is more than half busy,
since other work would skew its timings. Run it again when the machine is quieter.

The probes stop within 100 seconds. They set two things:

- The thread count: a count other than all logical cores is kept only when it runs the probes in under 93% of the
  time.
- The GPU's cost scales: how fast this GPU and this CPU run the frame and tableau samplers, for `device="auto"`.

Then it prints the `qliff status` table with the chosen thread count, and the file it saved.

Each `import qliff` reads that file, before any work starts:

- The file is `$XDG_CACHE_HOME/qliff/tune.json`. Without `XDG_CACHE_HOME` it is `~/Library/Caches/qliff/tune.json`
  on macOS, `~/.cache/qliff/tune.json` on Linux, and `%LOCALAPPDATA%\qliff\tune.json` on Windows.
- It holds for one CPU, one count of logical cores and one qliff version. On another machine or version it is
  ignored: run `qliff tune` again.
- A set `RAYON_NUM_THREADS` wins over its thread count. A set `QLIFF_GPU` wins over its GPU numbers.
- A GPU that failed a test launch is saved under `"fails"`, so later imports leave that GPU unused.

A tune that moves a crossover can move a run from the CPU to the GPU. On a GPU machine that changes a seed's bits,
not its law: see [Repeat a run](/sampling#repeat-a-run).

## Choose CPU or GPU

`Circuit.sample` takes `device="auto"` (the default), `"cpu"` or `"gpu"`. The environment variable `QLIFF_GPU`
takes the same words, and `0` for `cpu` and `1` for `gpu`. A `device=` given to a call wins over `QLIFF_GPU`.

- `"cpu"`: never the GPU.
- `"gpu"`: the GPU whenever there is one, at any size.
- `"auto"`: the rules below.

Under `auto`, each part runs here:

| Part | Runs on the GPU when |
| --- | --- |
| Pauli sampling, with records (the default) | there are 1M shots or more, on any GPU that passes the device check |
| Pauli sampling, `records=False` | the cost model has the GPU a fifth faster for this program and shot count |
| Other sampling (the tableau path) | the same, on CUDA in f64, or on Metal in f32 for unsigned programs |
| BP decoders (`bp`, `bposd`, `bplsd`) | the GPU is CUDA with f64, at any batch (OSD and LSD stay on the CPU) |
| TN decoder (`tn`) | the GPU is CUDA with f64, and `max_bond` is 8 or less |
| Other decoders, the DEM | never |

The frame sampler's GPU path takes Pauli faults without feed-forward. A program with anything else samples on the
CPU.

The cost model starts from measured times, and `qliff tune` scales them to this machine. A kernel's first runs stay
on the CPU until the time the GPU would have saved pays for its compile.

The GPU changes bits, not laws:

- The frame sampler on a GPU gives the same law as the CPU, with other bits for the same seed.
- The tableau sampler's coupled shots are the CPU's byte for byte, on CUDA and on Metal.
- BP and TN run in f64 on the GPU, as on the CPU. A GPU without f64 (Metal, Vulkan) keeps them on the CPU.
- Set `QLIFF_GPU=cpu` to keep a seed's bits fixed on every machine.

Measured crossovers are on the [speed page](/speed#compare-gpu-against-cpu).

## Fix a GPU that idles

A GPU can be there and still run nothing. qliff then runs the call on the CPU, and says why:

- `qliff status` shows the reason on a line marked `!`, and a sampler warns once.
- A GPU whose launch fails is retired for the process, and that call runs on the CPU. `qliff status` checks the GPU
  with one small launch and shows a failing one as not used.
- A wgpu GPU that fails gives way to the same chip through wgpu's GL backend.

CUDA needs a driver as new as the NVRTC it finds. An NVRTC 12.9 makes code that a CUDA 12.8 driver refuses. Put the
library folder of the CUDA that matches your driver first on `LD_LIBRARY_PATH`.

## Load the AVX2 core

An x86-64 wheel holds two cores:

- `_core`, for every x86-64 CPU.
- `_core_v3`, built for x86-64-v3 (AVX2, FMA, BMI2).

`import qliff` loads `_core_v3` on a CPU that has x86-64-v3 (`qliff/_cpu.py`). Both cores give the same bits for the
same seed. To keep it so, the TN sweep rounds `a * b + c` in two steps on both. The `CPU` line of `qliff status` names the build in use. An Arm wheel holds one core (NEON).

An in-place build (`./do develop`) holds the baseline core only. Its speed is not the wheel's: see
[Develop qliff](/developer).

## Set the thread count

qliff runs its Rust loops on every logical core by default. Set `RAYON_NUM_THREADS` before `import qliff` to choose
another count:

```sh
RAYON_NUM_THREADS=4 python my_run.py
```

Without it, the count saved by `qliff tune` holds, when there is one.

## Run in a browser

In a browser qliff has one thread and no GPU, and `qliff tune` has nothing to tune. See
[Try in the browser](/try).
