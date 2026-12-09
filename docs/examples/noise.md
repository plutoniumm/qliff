# Run noise examples

Each example below is one block that runs as it is. The pages behind them are [Add noise](/noise),
[Model leakage and loss](/leakage), [Add correlated noise](/correlated) and [Write a noise piece](/piece).

## Sample a noisy Bell pair

Gate errors and readout errors on a Bell pair. The `01` and `10` counts are the errors:

```python run
from qliff import Circuit
from qliff.noise import Depolarize, Readout

c = Circuit(2)
c.H(0).CX(0, 1).M(0, 1)
shots = c.noise(Depolarize(0.02) + Readout(0.01)).sample(10_000, seed=1)
print(shots.counts())
```

## Read an expectation value

`Depolarize(p)` after a one-qubit gate shrinks every expectation by 1 - 4p / 3, in either basis:

```python run
from qliff import Circuit
from qliff.noise import Depolarize

p = 0.1
for basis, gate in (("Z", "X"), ("X", "H")):
    c = Circuit(1)
    c.append(gate, 0)  # |1> or |+>, then the gate's error
    value, error = c.noise(Depolarize(p)).expect(basis, shots=100_000, seed=1, error=True)
    print(basis, f"{value:+.4f} +- {error:.4f}", "true", f"{(-1 if basis == 'Z' else 1) * (1 - 4 * p / 3):+.4f}")
```

## Take a noise apart

Drop one piece, or keep the pieces of one place, to see what each costs a code:

```python run
from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import AD, Depolarize, Readout

memory = surface(3).memory(3)
noise = Depolarize(1e-3) + AD(50e-6) + Readout(1e-2)
for name, part in (("all", noise), ("no readout", noise.without("readout")), ("idle only", noise.only("idle"))):
    print(f"{name:10}", mwpm(memory.noise(part.positive()).sample(20_000, seed=1)).fails)
```

## Sweep a rate

`set` gives a named piece another rate, and leaves the rest of the noise as it was:

```python run
from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import Depolarize, Readout

memory = surface(3).memory(3)
noise = Depolarize(1e-3) + Readout(1e-2)
for p in (1e-3, 2e-3, 4e-3, 8e-3):
    print(p, mwpm(memory.noise(noise.set(depolarize=p)).sample(20_000, seed=1)).fails)
```

`set` with a name belongs to a `Noise`. A piece alone takes its own parameters: `Depolarize(1e-3).set(2e-3)`.

## Use a calibration's numbers

A rate per qubit, T1 and T2 per qubit, and a readout error per qubit. The qubits with T2 above T1 make the shots
signed, and `positive()` makes them plain:

```python run
import numpy as np

from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import AD, Depolarize, Readout

memory = surface(3).memory(3)
n = memory["Z"].num_qubits
rng = np.random.default_rng(7)
t1 = rng.uniform(80e-6, 120e-6, n)  # a calibration's numbers, one per qubit
t2 = rng.uniform(60e-6, 150e-6, n)
tphi = 1 / (1 / t2 - 1 / (2 * t1))
noise = Depolarize(rng.uniform(5e-4, 2e-3, n), p2=5e-3) + AD(t1, tphi) + Readout(rng.uniform(5e-3, 2e-2, n))
print("signed qubits:", np.flatnonzero(AD(t1, tphi).signed))
shots = memory.noise(noise).sample(20_000, seed=1)
print({basis: s.weighted for basis, s in shots.items()})
print({basis: round(f) for basis, f in mwpm(shots).fails.items()})
print(mwpm(memory.noise(noise.positive()).sample(20_000, seed=1)).fails)
```

A real chip's numbers come as a [device](/devices).

## Draw nearby noises

`vary` gives a random noise near a told one, every rate up to `rel` off. Each draw is a new chip to train or test
on:

```python run
from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import Depolarize, Readout

memory = surface(3).memory(3)
told = Depolarize(2e-3) + Readout(1e-2)
for seed in range(3):
    nearby = told.vary(0.5, seed=seed)  # every rate up to 50% off
    print([round(float(x), 5) for x in nearby.numbers()], mwpm(memory.noise(nearby).sample(10_000, seed=seed)).fails)
```

## Compare coherent and twirled turns

A coherent over-rotation about X fails the Z memory more often than its Pauli twirl says:

```python run
from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import Depolarize, Turn

memory = surface(3).memory(3)
turn = Turn(0.05, "X")
for name, noise in (("coherent", turn), ("twirl", turn.twirl())):
    print(f"{name:8}", mwpm(memory.noise(Depolarize(1e-3) + noise).sample(20_000, seed=1)).fails)
```

## Leak a code's qubits

Leakage on the two-qubit gates of a surface code, with and without a way back:

```python run
from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import Depolarize, Leakage

memory = surface(3).memory(3)
noises = {
    "no leakage": Depolarize(1e-3),
    "leakage": Depolarize(1e-3) + Leakage(2e-3),
    "seep 0.1": Depolarize(1e-3) + Leakage(2e-3, seep=0.1),
}
for name, noise in noises.items():
    print(f"{name:10}", mwpm(memory.noise(noise).sample(20_000, seed=1)).fails)
```

## Write a two-qubit piece

A piece of your own that puts a ZZ after each two-qubit gate, with a chance that grows with the gate's time:

```python run
from qliff import Circuit
from qliff.noise import Piece
from qliff.noise.channel import PauliChannel


class Stray(Piece):
    """A ZZ after each two-qubit gate, with a chance that grows with the gate's time."""

    rates = ("rate",)

    def __init__(self, rate):
        super().__init__(rate=rate)

    def channel(self, site):
        if len(site.qubits) != 2:
            return None  # nothing after a one-qubit gate
        return PauliChannel({"ZZ": min(0.5, self.rate * site.dt)})


c = Circuit(2)
c.H(0).H(1).CZ(0, 1).CZ(0, 1).H(0).H(1).M(0, 1)
noise = Stray(2e5)  # 2e5 per second: 0.02 over a 100 ns gate
print([(row, qubits) for _piece, row, qubits in c.noise(noise).sites])
print(c.noise(noise).sample(100_000, seed=1).counts())
```

The two qubits read in the X basis, so each ZZ flips both records together.
