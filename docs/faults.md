# Find a circuit's faults

`qliff.forensics.faults` analyses the faults of any noisy circuit. A fault is one mechanism of the circuit's
[detector error model](/dem). The detectors and observables are whatever the circuit declares, so no code is needed.

## Find the fault distance

`distance(noisy)` returns the fewest faults that flip an observable and no detector:

```python run
from qliff.codes import surface
from qliff.forensics.faults import distance
from qliff.noise import Depolarize, Readout

noisy = surface(3).memory(rounds=3).noise(Depolarize(1e-3) + Readout(1e-3))
for basis, found in distance(noisy).items():
    print(basis, "distance", found.weight, "from mechanisms", found.mechanisms)
```

The result holds `weight`, `mechanisms`, and each mechanism's `detectors`, `observables`, and `faults`. It is
`None` when no set of faults flips an observable unseen. A `Both` gives one result per basis.

With no detector, every fault that flips an observable is unseen. With no observable, nothing is a logical error.

`method="graph"` counts on the matching graph instead, as stim's `shortest_graphlike_error` does, with no leaks. The
default, `"exact"`, counts whole faults.

## Locate a fault

`explain(circuit, m)` says where mechanism `m` of `circuit.dem()` comes from, in circuit words:

```python run
from qliff.codes import surface
from qliff.forensics.faults import distance, explain
from qliff.noise import Depolarize, Readout

noisy = surface(3).memory(rounds=3).noise(Depolarize(1e-3) + Readout(1e-3))["Z"]
m = distance(noisy).mechanisms[0]
for fault in explain(noisy, m)[:3]:
    print(fault)
```

Each fault that makes the mechanism is one dict: the instruction's `row` and `gate`, its `qubits`, `tick`, and
`layer`, the Pauli `fault`, and the noise `piece` it comes from.

## Count malignant fault sets

`malignant(noisy)` lists every set of 1 or 2 faults that a fixed decoder gets wrong (Aliferis, Gottesman, and
Preskill, quant-ph/0504218). The decoder is `mwpm` unless you pass another, and `weight=` picks the set size. `budget(noisy, sets)` prices them: the sum over the sets of the product of
their chances, the leading-order logical rate.

A GHZ state with one parity check is no code, and the two calls work the same:

```python run
from qliff import Circuit
from qliff.decoders import mwpm
from qliff.forensics.faults import budget, malignant
from qliff.noise import Depolarize, Readout


def ghz(basis):
    # a three-qubit GHZ state, one parity check on qubit 3, every qubit read in `basis`
    c = Circuit(4).H(0).CX(0, 1).CX(1, 2)
    if basis == "X":
        c.H(0, 1, 2).H(3).CX(3, 0).CX(3, 1).H(3)
    else:
        c.CX(0, 3).CX(1, 3)
    c.tick().M(3)
    if basis == "X":
        c.H(0, 1, 2)
    return c.tick().M(0, 1, 2).detector(-4).detector(-4, -3, -2).observable(0, -2, -1)


for basis in "XZ":
    noisy = ghz(basis).noise(Depolarize(1e-3) + Readout(1e-3))
    sets = malignant(noisy, mwpm, weight=1)
    b = budget(noisy, sets)
    shots = noisy.sample(200_000, seed=1)
    print(f"{basis}: {len(sets)} single faults mwpm gets wrong, rate {b.rate:.2e}, sampled {mwpm(shots).fails / len(shots):.2e}")
```

The budget needs no shots, and it agrees with the sampled rate.

What the two calls return:

- `malignant` returns an `(n, weight)` array of mechanism indices. A set that holds a smaller malignant set is left
  out. `prior=` decodes with another map (default: the circuit's own).
- `budget` returns a `Budget`: `rate`, then `counts` (per mechanism, how many sets hold it: the hot spots), `leak`,
  and `leaks`.
- `budget(other, sets)` prices the same sets at another circuit or map with the same mechanisms, with no decoding.

## Count leaks as faults

A leaked qubit is out of its computational states. Its gates do not happen, and its records are coins. It comes
back in a fixed state: after a pair gate (`seep`), at a reset (`reset_clear`), or at a measurement (`clear`).

Against the circuit it should have run, a leak is a random Pauli where it begins, another where it ends, and a coin
on each record in between.

`leaks(noisy)` lists each way into leakage as one fault: its chance `p`, where it begins (`places`), what it can flip
over its life (`reach`), and `draws` of what it does flip.

The fault tools count leaks too. `distance` counts a leak as one fault that flips any part of what it can reach:

```python run
from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.forensics.faults import budget, distance, malignant
from qliff.noise import Depolarize, Leakage, Readout

noise = Depolarize(1e-3) + Readout(1e-3) + Leakage(1e-3, blind=1e-3, seep=0.1)
noisy = surface(3).memory(rounds=3).noise(noise)
for basis, c in noisy.items():
    d = distance(c)
    print(basis, "distance", d.weight, "with leaks,", d.pauli, "without")
    print("  the leak it uses:", d.leaks[0])
    b = budget(c, malignant(c, mwpm, weight=2))
    print(f"  sets of two mwpm gets wrong: {b.rate:.2e}, {b.leak / b.rate:.0%} of it from leaks")
```

`weight` below `pauli` is a leak that lowers the distance, and `leaks` lists the ones the set uses. In `malignant`,
each leak's draws are members too (`shots=`, default 32 draws a leak), and `Budget.leak` is the leaks' share of the
rate.

The chance of a leak at a pair gate is its rate times the chance that the pair sits in $\ket{11}$ in the noiseless
circuit. `leaks` returns `None` for a circuit with no [`Leakage`](/noise).

The slow test prints the full table for surface d = 3 and repetition d = 5, with leaks of three lifetimes:

```sh
QLIFF_SLOW=1 python -m unittest tests.algo.test_faults.Leaks.test_report
```

## Diagnose shots against a copy

`diagnose(shots, noise)` reads a machine's shots against their circuit run with `noise`, the copy. For each fault set
of the copy's map, the detectors one fault flips, it gives the signed gap: real minus copy.

The gap is in x = -ln(1 - 2q), read off every parity row (arXiv:2601.22286, Eq. 6). Each sigma is a jackknife over
32 blocks of consecutive shots, so it counts rows that share shots, and slow drift.

This mirror circuit makes a GHZ state and unmakes it. On the machine, the pair (1, 2) errs 5 times as often as on the
copy:

```python run
from qliff import Circuit
from qliff.forensics import detect
from qliff.forensics.faults import diagnose
from qliff.noise import Depolarize

circuit = Circuit(5).H(0)
for q in range(4):
    circuit.CX(q, q + 1)
circuit.tick()
for q in reversed(range(4)):
    circuit.CX(q, q + 1)
circuit.H(0).tick().M(0, 1, 2, 3, 4)
exp = detect(circuit)

copy = Depolarize(2e-3) + Depolarize(2e-3).at("measure")
machine = copy + Depolarize(0.0, 8e-3).after("2q").on((1, 2))
out = diagnose(exp.noise(machine).sample(100_000, seed=1), copy, seed=2)
for row in out["faults"][:3]:
    print("detectors", row["dets"], f"gap {row['gap']:+.4f}, z {row['z']:.1f}")
for row in out["qubits"]:
    print("qubit", row["place"], f"z {row['z']:+.1f}")
```

The result holds `faults` (one row per fault set) and the gaps summed by place: `qubits`, `pairs`, and `kinds` (such
as "last read" or "same read, two qubits"). Each list is sorted by |z|.

A place here is a qubit that reads the fault set's detectors. Qubit 0 reads the bad pair's faults, so it shows too.
A diagnosis finds gaps up and down both, and it adds nothing to any shot.

## Find where faults happen

`sources(shots, noise)` names where the faults happen instead. For each qubit, it gives the factor on its rates
that the parity rows ask for, and its z. Here qubit 2's rates are 3 times the copy's:

```python run
from qliff import Circuit
from qliff.forensics import detect
from qliff.forensics.faults import Scale, sources
from qliff.noise import Depolarize

circuit = Circuit(5).H(0)
for q in range(4):
    circuit.CX(q, q + 1)
circuit.tick()
for q in reversed(range(4)):
    circuit.CX(q, q + 1)
circuit.H(0).tick().M(0, 1, 2, 3, 4)
exp = detect(circuit)

copy = Depolarize(2e-3) + Depolarize(2e-3).at("measure")
shots = exp.noise(copy + Scale(3.0).on(2)).sample(100_000, seed=1)
found = sources(shots, copy, seed=2)
print("picked:", found["picked"])
for q, (factor, sigma, z) in found["step"].items():
    print(f"qubit {q}: factor {factor:.2f} +- {sigma:.2f} (z {z:.1f})")
again = sources(shots, copy + Scale(found["step"][2][0]).on(2), kept=[2], seed=3)
print("picked with that factor in the copy:", again["picked"])
```

`sources` picks one qubit at a time, the one of largest |z| given those before:

- It stops past `most=5` picks, or when no z is past `bar`: max(4, sqrt(2 ln N)) for N qubits.
- A factor must lie from 0.2 to 5. Past that, the copy lacks something there that no factor fixes.
- `kept=` qubits go in first. `skip=` qubits are never picked. A pick the later ones explain goes again.

`Scale(factor).on(qubits)` multiplies the rates of the pieces `of` on those qubits. By default `of` holds the gate,
wait, start, reset, and read errors.
