# Run circuit examples

Each example below is one block that runs as it is. The pages behind them are [Build a circuit](/circuit),
[Sample shots](/sampling) and [Read observables](/observables).

## Prepare a Bell state

Prepare $(|00\rangle + |11\rangle)/\sqrt{2}$ and read its stabilizer generators.

```python run
from qliff import Simulator

sim = Simulator(2).H(0).CX(0, 1)
print(sim.canon())
```

The state is fixed by $+XX$ and $+ZZ$.

## Prepare a GHZ state

Spread one `H` down a chain of `CX` gates.

```python run
from qliff import Simulator

n = 4
sim = Simulator(n).H(0)
for q in range(n - 1):
    sim.CX(q, q + 1)
print(sim.canon())
```

The generators are $X^{\otimes n}$ and the $Z_i Z_j$ parities.

## Sample Bell bitstrings

Build a circuit once, then draw many shots with `Circuit.sample`.

```python run
from qliff import Circuit

c = Circuit()
c.H(0).CX(0, 1).M(0, 1)
shots = c.sample(1000, seed=0)
print(shots.counts())
```

Every shot reads `00` or `11`, about half each.

## Reset a qubit mid-circuit

`MR` measures, then resets to $|0\rangle$. A `Simulator` returns each bit as you go and keeps them in
`record`.

```python run
from qliff import Simulator

sim = Simulator(1, seed=0)
sim.H(0)
print(sim.MR(0))
sim.X(0)
print(sim.M(0))
print(sim.record)
```

The second read is always 1: the reset left $|0\rangle$, and `X` turned it to $|1\rangle$.

## Teleport a qubit

Send $|+\rangle$ from qubit 0 to qubit 2. The fixes on qubit 2 use `when=`, so the circuit holds the
feed-forward.

```python run
from qliff import Circuit

c = Circuit()
c.H(0)
c.H(1).CX(1, 2)
c.CX(0, 1).H(0).M(0, 1)
c.X(2, when=-1)
c.Z(2, when=-2)
print(c.expect("X", on=2, seed=1))
```

$\langle X\rangle = +1$ on qubit 2, whatever the two reads gave.

## Steer a simulator from Python

A `Simulator` returns each bit at once, so plain Python can act on it.

```python run
from qliff import Simulator

sim = Simulator(3, seed=0)
sim.H(0)
sim.H(1).CX(1, 2)
sim.CX(0, 1).H(0)
if sim.M(1) == 1:
    sim.X(2)
if sim.M(0) == 1:
    sim.Z(2)
print(sim.peek("__X"))
```

## Flag a readout error

Read one qubit twice. A detector on the two reads fires when only one of them flips.

```python run
from qliff import Circuit
from qliff.noise import Readout

c = Circuit()
c.M(0).M(0)
c.detector(-1, -2)
shots = c.noise(Readout(0.05)).sample(10_000, seed=1)
print(shots.detectors.mean())
```

The rate is about $2p(1 - p) = 0.095$ at $p = 0.05$.

## Estimate a T gate

`T` is no Clifford gate. `expect` still gives an unbiased estimate, with its error.

```python run
import math
from qliff import Circuit

c = Circuit()
c.H(0).T(0)
value, error = c.expect("X", seed=1, error=True)
print(f"{value:.3f} +- {error:.3f}")
print(f"exact {math.cos(math.pi / 4):.3f}")
```
