# Use a device

A device is a noise with one chip's own numbers: per qubit and per coupler, its layout, its op times,
and its habits. [`Device`](/api/devices#Device) is a [`Noise`](/noise), so it goes wherever a noise
goes. It never changes a circuit: it only adds noise.

A device is a chip on a date. Each number carries where it came from and when it was measured.
qliff ships no calibrations: you build a device from your chip's numbers, or load its number file.

## Build a device

Give `Device` the pieces with numbers per chip qubit and per coupler, the chip's layout, and where and
when the numbers come from:

```python run
from qliff.devices import Device
from qliff.noise import AD, Depolarize, Readout
from qliff.noise.base import Layout

n = 5  # a 5 x 5 square lattice, qubits numbered row by row
edges = [(q, q + 1) for q in range(n * n) if q % n < n - 1] + [(q, q + n) for q in range(n * n - n)]
dev = Device(
    Depolarize(1e-4, 5e-3),
    AD(80e-6, 100e-6),  # T1, Tphi
    Readout(0.01, 0.02),
    name="lab.grid5",
    layout=Layout(n * n, edges),
    times={"1q": 30e-9, "2q": 100e-9, "M": 1e-6},
    habits={"reset": False},
    source="my lab's calibration",
    date="2026-11-14",
)
print(dev.name, dev.date)
print(dev.layout.num_qubits, "qubits,", len(dev.layout.edges), "couplers")
print([p.key for p in dev])
```

A device lists its pieces like any noise. A number given once holds for every qubit or coupler. An array
gives one number per chip qubit, and a dict `{(a, b): value}` one per coupler.

## Mirror the chip's habits

A device's `habits` say how the chip runs a circuit. Mirror them in the circuit's own options. Here
`{"reset": False}` means the chip reads its measured qubits without a reset:

```python run
from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.devices import Device
from qliff.noise import Depolarize, Readout
from qliff.noise.base import Layout

n = 5
edges = [(q, q + 1) for q in range(n * n) if q % n < n - 1] + [(q, q + n) for q in range(n * n - n)]
dev = Device(Depolarize(1e-3, 5e-3), Readout(0.01), layout=Layout(n * n, edges), habits={"reset": False})

exp = surface(3).memory(3, reset=dev.habits["reset"])
shots = exp.noise(dev.place(exp)).sample(4096, seed=1)
print(mwpm(shots))
```

`memory()` returns both bases, so the shots and the result hold X and Z ([Both bases](/both)).

## Place a circuit

A device's numbers are per chip qubit. You choose which chip qubit each circuit qubit sits on in one of
three ways:

- `dev.at(qubits)`: circuit qubit `i` sits on chip qubit `qubits[i]`.
- `dev.place(circuit)`: a patch of the layout that carries the circuit, every two-qubit gate on a coupler.
  `place` tries the device's stored patch for that many qubits first, then searches the layout. For a code,
  pass its memory circuit: `dev.place(code.memory(1))`.
- The bare device: its stored patch for a circuit of that many qubits (`dev.patches`), else chip qubits 0,
  1, 2, and so on.

```python run
from qliff.codes import surface
from qliff.devices import Device
from qliff.noise import Depolarize
from qliff.noise.base import Layout

n = 5
edges = [(q, q + 1) for q in range(n * n) if q % n < n - 1] + [(q, q + n) for q in range(n * n - n)]
dev = Device(Depolarize(1e-3), layout=Layout(n * n, edges), patches={3: [6, 7, 8]})

print(dev.at([12, 13, 14]).chip)
print(dev.place(surface(3).memory(1)).chip)
print(sorted(dev.patches))
```

The `chip` attribute shows where a device sits.

## Read a placement error

A device refuses a circuit it cannot carry. A two-qubit gate on a pair of chip qubits with no coupler is
an error, and so is a circuit wider than the chip qubits it is given:

```python run
from qliff import Circuit
from qliff.devices import Device
from qliff.noise import Depolarize
from qliff.noise.base import Layout

dev = Device(Depolarize(1e-3), layout=Layout(3, [(0, 1), (1, 2)]))
c = Circuit(2).R(0, 1).H(0).CX(0, 1).M(0, 1)
for placed in (dev.at([0, 1]), dev.at([0, 2]), dev.at([0])):
    try:
        c.noise(placed).program()
        print("runs on", placed.chip)
    except ValueError as e:
        print(e)
```

Each error names the value it got.

## Add a piece

A device adds like any noise. `piece + device` and `device + piece` are both devices, with the chip's
layout, times, habits, and dates kept:

```python run
from qliff.devices import Device
from qliff.noise import Depolarize, Pauli

chip = Device(Depolarize(1e-3), name="lab.toy", source="my lab's calibration", date="2026-11-14")
dev = Pauli(z=1e-3).after("2q") + chip
print(type(dev).__name__, dev.name, dev.date)
print([p.key for p in dev])
```

Two devices add only when they hold numbers of one date. A device of another day raises a `ValueError`.

Every other noise verb keeps the device too: `set`, `vary`, `without`, `only`, `positive`, and
`with_numbers` ([Add noise](/noise)).

## Find the signed qubits

Hold T1 and T2 as one channel, `AD(t1, tphi)`. On a qubit with T2 at most T1 it gives plain shots. On a
qubit with T2 past T1 the excess coherence needs signed weights.

`dev.signed()` gives one bool per chip qubit: `True` where the shots carry signed weights.
`dev.positive()` drops that excess and gives plain shots everywhere:

```python run
import numpy as np
from qliff.devices import Device
from qliff.noise import AD
from qliff.noise.base import Layout

dev = Device(AD([80e-6, 90e-6, 70e-6, 60e-6], [100e-6, 400e-6, 100e-6, 300e-6]),
             layout=Layout(4, [(0, 1), (1, 2), (2, 3)]))
hit = dev.signed()
print(int(hit.sum()), "of", len(hit), "qubits signed")
print(np.flatnonzero(hit))
print(int(dev.positive().signed().sum()), "signed after positive()")
```

A device's repr names its signed qubits. An exact T1 beside a separate dephasing piece would be signed
on every qubit, and its weights at code scale make fail counts mean nothing.

## Mark a dead coupler

`dev.off(*pairs, p=1.0, source="", date=None)` fails the gates on those chip couplers with probability `p`.
The number carries its own source and date, the device's date when you give none:

```python run
from qliff.devices import Device
from qliff.noise import Depolarize
from qliff.noise.base import Layout

chip = Device(Depolarize(1e-3), layout=Layout(3, [(0, 1), (1, 2)]), source="my lab's calibration",
              date="2026-06-10")
dev = chip.off((0, 1), source="seen dead in my shots")
print([p.key for p in dev])
print(dev.sources[-1])
```

## Save a number file

`dev.save(path)` writes a device's number file. `Device.load(path)` reads it back, and
`Device.from_numbers(numbers)` takes the same contents as a dict:

```python run
from qliff.devices import Device
from qliff.noise import AD, Depolarize
from qliff.noise.base import Layout

line = Layout(3, [(0, 1), (1, 2)])
dev = Device(
    Depolarize(1e-4, {(0, 1): 3e-3, (1, 2): 5e-3}),
    AD([80e-6, 90e-6, 70e-6]),
    name="lab.line3",
    layout=line,
    times={"1q": 30e-9, "2q": 100e-9},
    source="my lab's calibration",
    date="2026-11-14",
)
dev.save("line3.json")
print(open("line3.json").read())
print(Device.load("line3.json").name)
```

The file is JSON. It holds:

- `name`, `source`, and `date`: `save` and `load` refuse a file with no source or with a date that is
  not ISO 8601.
- `sources`: the numbers whose source or date is not the file's, each as `{"numbers", "at", "source",
  "date"}`.
- `layout`: `n`, the couplers as `edges`, and the positions as `xy`.
- `times` (seconds per op), `habits`, and `patches` (chip qubits by circuit qubit count).
- `pieces`: each piece by its class name, its numbers, and where it is aimed.

Arrays are lists. A per-pair dict is a list of `[a, b, value]`. A fitted device's file also keeps
its `stats`, which `Device.load` reads back as a dict.

## Read a starting point

A device made from published figures has `starting_point` set. Each of its numbers then has an entry
in `sources` with a `trust` mark:

- `"A"`: the same machine and the same campaign as the data.
- `"B"`: the same machine, another date or another part of the chip.
- `"C"`: the same platform, another machine.
- `"guess"`: no published value, a stated neutral guess.

```python run
from qliff.devices import Device
from qliff.noise import Depolarize

dev = Device(
    Depolarize(1e-3, 6e-3),
    name="lab.paper",
    source="a published table",
    date="2026-01-01",
    starting_point=True,
    sources=[
        {"numbers": "depolarize.p", "source": "Table I", "date": "2026-01-01", "trust": "A"},
        {"numbers": "depolarize.p2", "source": "another chip", "date": "2025-06-01", "trust": "C"},
    ],
)
print(dev.starting_point)
print([(e["numbers"], e["trust"]) for e in dev.sources])
```

Its repr says it is a starting point, not the machine.
