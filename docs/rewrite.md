# Rewrite a circuit

`qliff.forensics.rewrite` rewrites any Clifford circuit and scores each change on the target itself: a logical rate,
the whole output law, or the gate count. Every rewrite keeps what the circuit computes.

## Call a rewrite

Every rewrite takes `(circuit, noise=None)`, and every other argument by name. It returns `(circuit, report)`:

- It scores the circuit under its own noise plus `noise`.
- The circuit it returns keeps its own noise, not `noise`.
- A [`Both`](/both) runs basis by basis, and the report is one per basis.
- It keeps the ideal output law: the same records, fixing the same parities at the same values. With detectors, the
  fault distance does not drop.

The rewrites compare as follows:

| Rewrite | What it changes | How it chooses | Report |
| --- | --- | --- | --- |
| `resynth` | Clifford blocks, rebuilt from their tableaux | fewer gates, by exact checks | blocks, `before`, `after` |
| `anneal` | gate order and timing | simulated annealing on `score` | `Annealed` |
| `extra` | qubits added on spare chip qubits | greedy on `score`, then sampling | `Added` |
| `echo` | pulses in the waits | sampling on common seeds | rows |
| `twirl` | Pauli frames around coherent noise | sampling on common seeds | rows |
| `leak` | SWAP, R, SWAP after a reset | sampling on common seeds | rows |

The sampled rewrites share `target="outputs"`, `shots=2**17`, `seed=0`, and `margin=2.0`. A change is kept only when
its gain clears `margin` error bars. By `target="cost"` they change nothing: an echo or a leak step adds gates, and a
twirl changes nothing the cost counts.

## Score a circuit

`score(circuit, noise, target="outputs")` returns a `Score`. Its `value` is what a search lowers. There are three targets:

- `"outputs"`: the chance any named output comes out wrong. `outputs=` names record parities (tuples of records) or
  Paulis on the final state (strings). The default is the circuit's observables.
- `"distribution"`: the chance the whole output law changes.
- `"cost"`: gates, two-qubit gates, depth, and duration. Its `value` is the depth.

```python run
from qliff import Circuit
from qliff.codes import surface
from qliff.forensics.rewrite import score
from qliff.noise import Depolarize, Readout

noise = Depolarize(1e-3) + Readout(1e-3)
for basis, s in score(surface(3).memory(rounds=2), noise).items():
    print(basis, f"rate {s.rate:.2e}, distance {s.distance}, two-qubit gates {s.gates2}, depth {s.depth}")

ghz = Circuit(4).H(0).CX(0, 1).CX(1, 2).CX(2, 3)
s = score(ghz, noise, outputs=["XXXX", "ZZII"])
print(f"GHZ: {s.sampled:.2e} +- {s.serror:.1e}")
```

With detectors, `rate` is the leading-order chance from the fault sets the decoder gets wrong, of weight up to half
the distance, rounded up (see [malignant fault sets](/faults#count-malignant-fault-sets)). The score also gives
`distance` and the map's sparsity: `mean`, `most`, and `over2` detectors per column.

Paulis on the final state and the whole law are sampled: `sampled` and `serror`.

## Compare two circuits

Three calls check a rewrite:

- `confirm(a, b, noise)` samples both on the same seeds and decodes each with `mwpm` and `correlated`. It
  returns `{decoder: Rates}`. The paired difference cancels the noise the two share.
- `equivalent(a, b, noise)` is true when `b` has `a`'s ideal output law and, with detectors, a distance not below.
- `law(circuit)` returns the ideal output law: a basis of its span as ints over the records, and an offset.

```python run
from qliff import Circuit
from qliff.forensics.rewrite import confirm, equivalent, law
from qliff.noise import Depolarize, Readout

a = Circuit(2).H(0).CX(0, 1).tick().M(0, 1)
b = Circuit(2).H(0).CX(0, 1).CX(0, 1).CX(0, 1).tick().M(0, 1)
noise = Depolarize(1e-3) + Readout(1e-3)
print(law(a), law(b), equivalent(a, b, noise))
r = confirm(a, b, noise, shots=100_000, target="distribution")["distribution"]
print(f"a {r.a:.2e} +- {r.ea:.1e}, b {r.b:.2e} +- {r.eb:.1e}, a - b {r.diff:.2e} +- {r.ediff:.1e}")
```

A `Rates` holds `a` and `b` with their error bars `ea` and `eb`, and the paired difference `diff` with its `ediff`.
Here `b` adds two CNOTs that cancel: the same law, and more error.

## Rebuild Clifford blocks

`resynth(circuit)` rebuilds each block of Clifford gates from its tableau. It keeps the new block only when it has no
more two-qubit gates, no qubit finishes later, and it is better in one of the two:

```python run
from qliff import Circuit
from qliff.forensics.rewrite import resynth

c = Circuit(3).H(0).CX(0, 1).CX(1, 2).CX(0, 1).CX(1, 2).CX(0, 1).CX(1, 2).S(1).H(2).tick().M(0, 1, 2)
better, report = resynth(c)
print("before:", report.before)
print("after: ", report.after)
print([(name, targets) for name, targets, _ in better.instructions])
```

Six CNOTs become one CZ. `report.kept` names how each kept block was made.

How `resynth` builds a block:

- Greedy at any size, and the fewest CNOTs by search for blocks of up to 6 qubits (`exact=6`).
- Canonical layers by Steiner-Gauss elimination. A block that starts from $\ket{0}$ takes the graph-state form.
- A block is cut per qubit, so a read splits only its own qubit. With `push=True`, a Z-diagonal gate right after
  a read of its qubit moves before the read, so blocks join across it.
- `layout=` sets the couplers a new gate may use: `None` (the circuit's own pairs), `"all"`, a device, a `Layout`,
  or a list of pairs.

With detectors, a block is kept only when the fault distance, leaks included, does not drop. The noise is the
circuit's own, else 1e-3 on gates, resets, and reads. `report.hooks` lists each block that would lower it.

On the repo's long cases (imu, 2026-11-26, `tests/integration/test_rewrite.py`), two-qubit gates and depth compare as
follows. Qiskit is 2.1.2 at `optimization_level=3` on the same pairs. PyZX uses all pairs, so its gates land off the
circuit's pairs:

| Circuit | Before | qliff | Qiskit | PyZX |
| --- | --- | --- | --- | --- |
| random, 20 qubits, 100 layers | 839 / 203 | 338 / 177 | 581 / 197 | 298 / 197 |
| random, 50 qubits, 400 layers | 8557 / 803 | 2219 / 640 | 6244 / 863 | 1799 / 547 |
| surface d = 5, 3 rounds, X | 240 / 22 | 235 / 22 | 240 / 31 | not run |

## Search the gate order

`anneal(circuit, noise)` runs simulated annealing over gate order and timing, for `seconds=600` or `steps` moves:

```python run
from qliff.codes import surface
from qliff.forensics.rewrite import anneal
from qliff.noise import Depolarize, Readout

better, reports = anneal(surface(3).memory(rounds=2), Depolarize(1e-3) + Readout(1e-3), steps=20)
for basis, r in reports.items():
    print(basis, f"{r.before.value:.3e} -> {r.after.value:.3e},", r.kept, "of", r.steps, "moves kept")
```

A move does one of two things:

- Two two-qubit gates on a qubit, between its reset and its read, trade places.
- A gate shifts across a tick, inside its free gap.

A move stays only while the circuit is `equivalent` to the start. `target=`, `outputs=`, and the other options of
`score` set how each circuit is scored.

Here no move lowers the score.

In the repo's runs (imu, 600 s a search, 2026-11-26), circuits that are not error correction gained. A 3 x 3 cluster
state under a published chip's device model went from 4.113% to 3.787% output error (16.0 sigma).

The error-correction circuits gained nothing past 2.1 sigma: their standard orders are already as good.

## List fault-equivalent moves

`moves(circuit)` yields each circuit one move away: two adjacent commuting gates on a qubit, swapped. With
`proven=True`, a move is listed only where it keeps every fault one for one (Rodatz, Poor, and Kissinger,
arXiv:2506.17181, Def. 3.1):

```python run
from qliff import Circuit
from qliff.forensics.rewrite import moves

c = Circuit(3).H(0).CX(0, 1).CX(1, 2).S(1).H(2).tick().M(0, 1, 2)
for what, moved in moves(c):
    print(what)
```

`faults="gate"` is circuit-level noise, any Pauli after a pair gate. `faults="wire"` is one qubit's flips.

## Add qubits from the chip

`extra(circuit, noise)` adds qubits on the chip's spare qubits, where the fault tools find trouble:

- A flag, where one fault spreads over a qubit's run of two-qubit gates.
- A helper, which takes part of a long fan-out the other qubits wait through. It needs triangles in the coupling map.
- A leak swap, which parks a leak-prone qubit's state on a fresh qubit while that qubit resets.

A new qubit starts in 0 and carries its own chip qubit's numbers. A read of it whose outcome is fixed becomes a
detector. `seat(circuit, layout)` gives the chip qubits a circuit sits on, every two-qubit gate on a coupler:

```python run
from qliff.codes import repetition
from qliff.devices import Device
from qliff.forensics.rewrite import extra, seat
from qliff.noise import AD, Depolarize, Readout
from qliff.noise.base import Layout

n = 5  # a 5 x 5 square lattice, qubits numbered row by row
edges = [(q, q + 1) for q in range(n * n) if q % n < n - 1] + [(q, q + n) for q in range(n * n - n)]
chip = Device(Depolarize(1e-4, 5e-3), AD(80e-6, 100e-6).positive(), Readout(0.01, 0.02), layout=Layout(n * n, edges),
              times={"1q": 30e-9, "2q": 100e-9, "M": 1e-6})
exp = repetition(3).memory(rounds=2)
print("seats:", seat(exp["Z"], chip))
grown, reports = extra(exp, chip)
for basis, r in reports.items():
    print(basis, "added:", r.added, f"score {r.before.value:.3e} -> {r.after.value:.3e}")
```

The search is greedy: it keeps the best candidate while it beats the circuit without it, and sampling on the same
seeds agrees. Here no candidate beats its own added noise, so nothing is added.

`layout=` names the chip's couplers when `noise` is no device: a device, a `Layout`, or a list of pairs. `steps=4`
caps the qubits added, one a step. Each step samples the `most=3` best-scored candidates, and `seconds=3000` caps the
whole search.

`Added` also holds the grown circuit's `noise`, its `seats`, where the start's `records` went, and `rates`: the start
against the end on the same seeds.

## Echo the waits

`echo(circuit, noise)` puts decoupling pulses in the waits: XX, or XY4 where a qubit's waits each hold four
layers. One pulse sits at the middle of a neighbour's read, placed inside its layer with
[`delay`](/timing#delay-a-gate).

A pulse flips the sign of each later turn about Z. So the echo cancels a read's turn of the qubits waiting beside it
(`Stark`), a neighbour's `ZZ`, and a qubit's own `Detune`. Its cost is each pulse's own error.

Here qubit 0 waits through three reads of its neighbour:

```python run
from qliff import Both, Circuit
from qliff.forensics.rewrite import echo
from qliff.noise import Depolarize, Stark


def wait(basis):
    c = Circuit(2)
    if basis == "X":
        c.H(0)
    c.CZ(0, 1).tick()
    for _ in range(3):
        c.M(1).tick()
    if basis == "X":
        c.H(0)
    return c.M(0).detector(-1)


exp = Both({b: wait(b) for b in "XZ"})
echoed, rows = echo(exp, Stark(0.2) + Depolarize(1e-3))
for basis, rs in rows.items():
    for r in rs:
        print(basis, r.get("qubit", r.get("group")), "gain", [round(x, 4) for x in r["gain"]])
```

In X, the read turns qubit 0 off its state, and the echo wins back most of it. In Z, a turn about Z does nothing, so
the pulses only add error and none is kept.

## Twirl coherent noise

`twirl(circuit, noise)` puts random Pauli frames around coherent noise where that helps. The twirl test compares the
exact rate with the one where the noise is replaced by its Pauli average, per piece and then per qubit.

Turns that meet before a check sees them add as amplitudes, and their twirls add as chances. So twirling helps
there. Where turns cancel, as in an echo, twirling hurts.

```python run
from qliff import Both, Circuit
from qliff.forensics.rewrite import twirl
from qliff.noise import Turn


def chain(basis):
    # ten X gates on one qubit, read in `basis`: noiselessly the identity
    c = Circuit(1)
    if basis == "X":
        c.H(0)
    for _ in range(10):
        c.X(0)
    if basis == "X":
        c.H(0)
    return c.tick().M(0).detector(-1)


exp = Both({b: chain(b) for b in "XZ"})
twirled, rows = twirl(exp, Turn(0.05, "X"))
for basis, rs in rows.items():
    for r in rs:
        print(basis, r.get("piece") or r.get("group") or f"qubit {r['qubit']}", "gain", [round(x, 4) for x in r["gain"]])
```

In Z, ten over-rotations about X add up, and the twirl cuts the error. In X, the state does not feel an X turn.

## Clear leaks

`leak(circuit, noise)` tries a step at each layer of resets. It swaps the state of a qubit that has gone longest
without a reset onto a neighbour fresh from its reset, resets the qubit, and swaps back: SWAP, R, SWAP.

The reset in the middle clears a leak on the spot. The cost is six CX gates, a reset, and the time every other qubit
waits:

```python run
from qliff.codes import repetition
from qliff.forensics.rewrite import leak
from qliff.noise import Depolarize, Leakage, Readout

noise = Depolarize(1e-3) + Readout(1e-3) + Leakage(1e-3, seep=0.025, reset_clear=0.99)
cleared, rows = leak(repetition(3).memory(rounds=3), noise)
for basis, rs in rows.items():
    for r in rs:
        print(basis, "layer", r["layer"], "gain", [round(x, 5) for x in r["gain"]], "adds", r["cost"]["ops"], "ops")
```

Every gain is below 0 here, so no step is kept.

In the repo's runs (imu, 1e6 shots, 2026-11-26), echo gained on circuits read in X beside reads. Twirling never
cleared 2 sigma, and leak clearing was never chosen.

## Read the reports

Each report names the start `before` and the end `after`:

- `resynth`: `before` and `after` are costs: `two` (a SWAP counts 3), `one`, and `depth`. `blocks` holds each block's
  old and best score, and `kept` the blocks it took.
- `anneal`: an `Annealed`, whose `before` and `after` are `Score`s. It also counts `steps`, `kept`, and `scored`, and
  takes `seconds`.
- `extra`: an `Added`, whose `before` and `after` are `Score`s.
- `echo`, `twirl`, and `leak`: a list of rows, one per choice tried. Each row's `gain` is `[value, error bar]`. Its
  `decoders` holds one `Rates` per scorer: `a` before and `b` after, on the same seeds.

To find where the faults sit before you rewrite: [find a circuit's faults](/faults).
