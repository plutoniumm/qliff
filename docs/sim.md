# Run a closed loop

A closed loop has three parts:

1. A model reads the records.
2. A circuit generator writes the next piece of circuit from them.
3. Something runs that piece and hands back its records.

[`Sim`](/api/sim#Sim) is the third part. Its shots keep their state from one piece to the next. A real
machine, or [`Replay`](/api/sim#Replay) of its stored records, can stand in for it.

## Run pieces of circuit

`Sim(num_qubits, shots, seed=)` holds `shots` copies of a `num_qubits`-qubit register, each starting in |0...0>.
`run(circuit)` runs a piece on every shot and returns that piece's records:

```python run
from qliff import Circuit, Sim

sim = Sim(2, 6, seed=1)
print(sim.run(Circuit(2).R(0, 1).H(0).CX(0, 1)).shape)
print(sim.run(Circuit(2).M(0, 1)))
```

The records are a `(shots run, records of the piece)` array of `uint8`. A piece may measure nothing,
as the first one here does: it still moves its shots.

Each piece compiles as a circuit of its own on the whole register. So every register qubit idles from
the piece's start, and idle noise reaches qubits the piece does not name. A piece may name fewer qubits
than the register, never more.

## Run some shots

Once records differ, the shots part ways. `on=` runs a piece on some shots only:

- A mask: one bool per shot.
- Shot numbers: whole numbers below `shots`, ascending, each once.

Row `i` of the records is the `i`-th shot run. Here each shot repeats a coin toss until it reads 0:

```python run
import numpy as np
from qliff import Circuit, Sim

sim = Sim(1, 1000, seed=1)
toss = Circuit(1).R(0).H(0).M(0)
todo = np.arange(1000)
while len(todo):
    read = sim.run(toss, on=todo)[:, 0]
    todo = todo[read == 1]
    print("left:", len(todo))
```

A shot outside `on=` keeps its state and its random stream. Shot numbers out of order, or a number
named twice, raise a `ValueError` and run nothing.

## Correct by a record

A mask from one piece's records picks who gets the next piece. Here a coin on qubit 0 decides if qubit
1 is flipped:

```python run
import numpy as np
from qliff import Circuit, Sim

sim = Sim(2, 200, seed=11)
coin = sim.run(Circuit(2).R(0, 1).H(0).M(0))[:, 0].astype(bool)
sim.run(Circuit(2).X(1), on=coin)
print(np.array_equal(sim.run(Circuit(2).M(1))[:, 0], coin))
```

## Add noise to the pieces

Attach noise to each piece as to any circuit ([Add noise](/noise)). Every shot keeps its own tableau,
its leaked and lost qubits, and its hidden noise states between pieces. Here a check runs five times
on noisy pieces, in both bases:

```python run
from qliff import Circuit, Sim
from qliff.noise import Depolarize, Readout

noise = Depolarize(0.01) + Readout(0.02)
for basis in "XZ":
    prep, check = Circuit(3).R(0, 1, 2), Circuit(3)
    if basis == "X":
        prep.H(0, 2)
        check.H(1).CX(1, 0).CX(1, 2).H(1)
    else:
        check.CX(0, 1).CX(2, 1)
    check.MR(1)

    sim = Sim(3, 4096, seed=1)
    sim.run(prep.noise(noise))
    fired = sum(sim.run(check.noise(noise))[:, 0].mean() for _ in range(5))
    print(basis, f"{fired / 5:.3f} of checks fire")
```

Give every piece the same noise. A hidden chain keeps its numbers, so a piece whose chain has other
levels under the same number raises a `ValueError`.

A `Sim` hands back records alone, with no weights, so it refuses noise that needs signed weights. Use
its `positive()` form:

```python run
from qliff import Circuit, Sim
from qliff.errors import Unsupported
from qliff.noise import GAD

piece = Circuit(1).R(0).X(0).M(0)
sim = Sim(1, 4, seed=1)
try:
    sim.run(piece.noise(GAD(0.1, 0.8)))
except Unsupported as e:
    print("refused:", e)
print(sim.run(piece.noise(GAD(0.1, 0.8).positive())).ravel())
```

After each `run`, `sim.lost` marks with 1 each record whose measurement found no atom
([`Loss`](/api/noise#Loss)). Such a record reads 0.

## Replay stored records

`Replay(records)` hands a real run's records back piece by piece. `records` is `(shots, records)`,
and `run(circuit, on=)` takes `on=` as `Sim.run` does. Each shot reads on from where it is:

```python run
import numpy as np
from qliff import Circuit, Replay

stored = np.random.default_rng(13).integers(0, 2, (5, 6), dtype=np.uint8)
machine = Replay(stored)
print(stored)
print(machine.run(Circuit(2).M(0, 1)))
print(machine.run(Circuit(1).M(0), on=[1, 3]))
```

A piece that reads past a shot's last record raises a `ValueError`.

## Write the loop once

Anything with `run(circuit, on=None) -> records` can run a loop. So one loop runs on a `Sim`, a
`Replay`, or a real machine:

```python run
import numpy as np
from qliff import Circuit, Replay, Sim

def repeat(machine, shots):
    toss, todo, tries = Circuit(1).R(0).H(0).M(0), np.arange(shots), 0
    while len(todo):
        todo = todo[machine.run(toss, on=todo)[:, 0] == 1]
        tries += 1
    return tries

print(repeat(Sim(1, 100, seed=2), 100))
stored = np.zeros((100, 1), dtype=np.uint8)
print(repeat(Replay(stored), 100))
```

## Size the register

A `Sim` holds one tableau per shot, about n² bytes a shot, and nothing guards it.

Measured with qliff 1.0.0-dev on an Apple M4 Max: `Sim(97, 20000)` grew the process by 9.3 kB a shot.
A distance-7 surface-code memory has 97 qubits, so 100,000 such shots need about 0.9 GB.

For shots that do not part ways, sample the whole circuit at once ([Sample shots](/sampling)).
