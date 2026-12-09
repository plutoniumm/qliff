# Run both bases

In qliff, X and Z are one coin. Nothing defaults a basis to Z. Where a basis is a choice and you give none, qliff
answers in both bases at once, with a `Both`.

## Read a `Both`

A `Both` is a dict with the keys `"X"` and `"Z"`, in that order. A code's `memory()` returns one:

```python run
from qliff.codes import surface

exp = surface(3).memory(rounds=3)
print(type(exp).__name__, list(exp))
print(exp["X"].num_qubits, exp["Z"].num_qubits)
```

Read one side by its key. `exp["X"]` is a plain `Circuit`.

## Ask both sides at once

Anything you ask of a `Both` is asked of each side, and the answer is a `Both` again:

- An attribute: `exp.num_qubits` is a `Both` of each side's `num_qubits`.
- A method: `exp.noise(...)`, `exp.sample(...)` and `exp.dem()` run on each side.
- A decoder: `mwpm(shots)` decodes each side, and `.fails` is a `Both` of counts.

```python run
from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import Depolarize

exp = surface(3).memory(rounds=3).noise(Depolarize(0.003))
shots = exp.sample(10_000, seed=1)
print(shots["X"].detectors.shape)
print(mwpm(shots).fails)
```

An argument that is itself a `Both` is split by basis. An integer `seed=` becomes a different stream for each
basis, so the two sides never share coins.

## See why both matter

A memory in one basis is blind to noise along that basis. Pure dephasing (`Dephase`) flips the X memory and leaves
the Z memory alone:

```python run
from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import Dephase

exp = surface(3).memory(rounds=3).noise(Dephase(t2=20e-6))
print(mwpm(exp.sample(20_000, seed=1)).fails)
```

A Z memory alone would report a logical error rate of 0 here, at any `t2`. qliff warns when a circuit's noise flips
no observable, and running both bases shows the side that sees it.

## Ask for one basis

Name the basis when you want one side only:

```python run
from qliff.codes import surface

one = surface(3).memory(rounds=3, basis="X")
print(type(one).__name__)
```

`memory(rounds, basis="X")` returns a plain `Circuit`. Codes are on [Error-correcting codes](/codes).
