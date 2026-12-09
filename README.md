<p align="center">
  <img src="https://raw.githubusercontent.com/plutoniumm/qliff/main/docs/public/icon.png" alt="qliff logo" width="128" height="128">
</p>

<h1 align="center">qliff</h1>

<p align="center">
  A Clifford circuit simulator with Pauli and non-Pauli noise, detector error models, and decoders.
  <br>
  <a href="https://qliff.dev/">Docs</a> ·
  <a href="https://qliff.dev/getting-started">Get started</a> ·
  <a href="https://qliff.dev/try">Try in the browser</a> ·
  <a href="https://qliff.dev/api/qliff">API reference</a>
</p>

qliff is a Python package on a Rust core. You build a circuit in Python, attach noise to it, and then sample its
shots, build its detector error model, or decode it. The Rust core runs the loops over shots, on every CPU core and
on a GPU for some parts.

## Install qliff

Install the wheel from PyPI:

```sh
pip install qliff
```

Until 1.0 is final, add `--pre` to get the release candidate:

```sh
pip install --pre qliff
```

Each wheel holds the compiled core, so you need no Rust toolchain. One wheel serves Python 3.11 and later. The
hardware section below lists the systems.

qliff 1.0 breaks with 0.5. If you come from 0.5, read [Move from 0.5](https://qliff.dev/migration).

### Build from source

You need a Rust toolchain (cargo and rustc). Clone the repository and install it with pip:

```sh
git clone https://github.com/plutoniumm/qliff.git
cd qliff
pip install .
```

The build needs no CUDA toolkit, since qliff loads the CUDA driver and NVRTC when it runs. To build and test while
you change qliff, read [Develop qliff](https://qliff.dev/developer).

## Decode a surface code

This example samples a distance-3 surface code memory under gate and readout noise, and decodes it by matching:

```python
from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import Depolarize, Readout

exp = surface(3).memory(rounds=3)
noisy = exp.noise(Depolarize(0.003) + Readout(0.01))
shots = noisy.sample(10_000, seed=1)
result = mwpm(shots)
print(result.fails)
print(result.rate)
```

```text
{'X': 91.0, 'Z': 61.0}
{'X': 0.0091, 'Z': 0.0061}
```

`memory(rounds=3)` gives the memory experiment in both bases, X and Z, so each result has one entry per basis.
`fails` counts the shots the decoder got wrong, out of 10,000 in each basis, and `rate` divides that count by the
shots.

## See what qliff does

qliff has these parts:

- **Noise**: Pauli noise, amplitude damping, readout errors, leakage, atom loss, crosstalk, drift, correlated bursts,
  and coherent rotations. You can write your own noise piece.
- **Simulation**: a `Simulator` for one stabilizer state, a Pauli-frame sampler for Pauli noise, and a tableau
  sampler, one tableau a shot, for non-Pauli noise and leakage.
- **Detector error models**: built from a noisy circuit, for the decoders and for fault analysis.
- **Codes**: surface, repetition, toric, color, Bacon-Shor, hypergraph-product, and bivariate-bicycle codes, codes
  from your own stabilizers or gauges, lattice surgery, and magic-state injection and cultivation.
- **Decoders**: matching, correlated matching, union-find, belief propagation (BP), BP+OSD, BP+LSD, tesseract,
  trellis, exact maximum likelihood, and tensor-network decoding. You can subclass `Decoder` to add your own.
- **Devices**: noise models with each qubit's and coupler's own numbers, built from your chip's calibration.
- **Faults and rewrites**: the fewest faults that flip an observable and no detector, and rewrites of a circuit
  scored by its logical error rate, output law, or gate count.
- **Both bases**: a code's memory experiment comes in X and Z together, as a `Both`, and each result reports both.

## Run on your hardware

qliff is built for these systems. It looks for a GPU when it runs and works without one:

| System | CPU | GPU |
| --- | --- | --- |
| macOS 11 or later | Arm64, x86-64 | Metal |
| Linux (glibc 2.28 or later) | x86-64, Arm64 | CUDA, Vulkan |
| Windows | x86-64, Arm64 | CUDA on x86-64, Vulkan |
| Browser (Pyodide) | WebAssembly | none |

CUDA needs an NVIDIA driver and NVRTC. qliff has no OpenCL path. An x86-64 wheel also holds a core built for AVX2,
which qliff loads on a CPU that has it. The browser build ships with the docs site and runs on one thread: see
[Try in the browser](https://qliff.dev/try).

Two commands show and set what runs where:

```sh
qliff status   # the CPU core in use, the GPU, and where each part runs
qliff tune     # time this machine once and save its settings
```

Set `QLIFF_GPU=cpu` to keep every part on the CPU. [Run on your machine](https://qliff.dev/machine) gives the rules.
[Compare the speed](https://qliff.dev/speed) compares qliff with stim, PyMatching, ldpc, and tesseract-decoder, and
names the machine and setting of each number.

## Cite qliff

qliff has no paper yet. To cite the software, use this entry:

```bibtex
@software{qliff,
  author  = {plutoniumm},
  title   = {qliff},
  url     = {https://github.com/plutoniumm/qliff},
  version = {1.0},
  year    = {2026},
}
```

## License

qliff is under the MIT license. See [LICENSE](https://github.com/plutoniumm/qliff/blob/main/LICENSE).
