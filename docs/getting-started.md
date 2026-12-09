# Get started

qliff simulates Clifford circuits under any noise. It samples shots, builds detector error models and decodes them.
You write Python, and a Rust core runs the hot loops.

This page takes you from install to a decoded surface code.

## Install qliff

Install the wheel:

```sh
pip install qliff
```

The wheel holds the compiled core for macOS, Linux and Windows, on x86-64 and Arm, for Python 3.11 and later. You
need no Rust toolchain. Check the install:

```python run
import qliff

print(qliff.__version__)
```

## Make a Bell pair

A `Simulator` holds one stabilizer state. It starts in $\ket{00}$, and each gate changes it at once:

```python run
from qliff import Simulator

sim = Simulator(2).H(0).CX(0, 1)
print(sim.canon())
print(sim.peek("ZZ"))
```

`canon()` lists the state's stabilizers. `peek` reads a Pauli's expectation without a measurement. Each gate returns
the simulator, so calls chain.

Measure both qubits. The outcomes agree:

```python run
from qliff import Simulator

sim = Simulator(2, seed=0).H(0).CX(0, 1)
print(sim.M(0), sim.M(1))
```

More on states: [Read observables](/observables).

## Sample a noisy circuit

A `Circuit` is a list of instructions you build once and run many times. Attach noise with `noise()`, then sample:

```python run
from qliff import Circuit
from qliff.noise import Depolarize

bell = Circuit(2).H(0).CX(0, 1).M(0, 1)
shots = bell.noise(Depolarize(0.05)).sample(1000, seed=1)
print(shots.records[:4])
print("disagree:", (shots.records[:, 0] != shots.records[:, 1]).mean())
```

`noise()` returns a new circuit and leaves `bell` as it was. `Depolarize(0.05)` puts depolarizing noise after every
gate. More: [Build a circuit](/circuit), [Add noise](/noise) and [Sample shots](/sampling).

## Decode a surface code

A code gives you a memory circuit, and a decoder reads its shots:

```python run
from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import Depolarize, Readout

exp = surface(3).memory(rounds=3)
noisy = exp.noise(Depolarize(0.003) + Readout(0.01))
shots = noisy.sample(10_000, seed=1)
print(mwpm(shots).fails)
print(mwpm(shots).rate)
```

Follow the steps:

1. `surface(3)` is the distance-3 surface code.
2. `memory(rounds=3)` is its memory circuit in both bases, X and Z, as a `Both`.
3. `Depolarize(0.003) + Readout(0.01)` adds gate noise and readout flips.
4. `sample(10_000)` gives 10,000 shots in each basis.
5. `mwpm(shots)` decodes them by matching. `fails` counts the shots it got wrong, in each basis.

Why both bases: [Run both bases](/both). More: [Error-correcting codes](/codes) and [Decode shots](/decoders).

## Check your machine

qliff runs on every core, and on a GPU for some parts. See what it found:

```sh
qliff status
```

Then run `qliff tune` once on a quiet machine. See [Run on your machine](/machine).

## Go further

Pick the next step:

- [Try in the browser](/try): run qliff with nothing installed.
- [Use a device](/devices): put a chip's own numbers on a circuit.
- [Move from 0.5](/migration): what changed.
- The [API reference](/api/qliff), made from the docstrings.
