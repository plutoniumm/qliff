# Run logical gates

`qliff.codes` builds experiments that act on logical qubits: gates between patches, lattice surgery, and magic
states. Each returns circuits with detectors and observables. Attach noise and decode them like a memory
([decode shots](/decoders)).

## Set patches side by side

`stack(patches)` sets codes side by side as one device. Qubits and checks run patch after patch, and logical `i`
is patch `i`'s. The result is a `Varying` code, so a patch that changes round by round changes in the stack too.

```python run
from qliff.codes import cdsc, stack, surface

dev = stack([surface(3), cdsc(3), cdsc(3, pattern=["xzzx", "zxxz"])])
print(dev, len(dev.logical.X))
print(dev.memory(rounds=2))
```

The patches must be one code, or deformations of it, at one size.

## Make a graph state

`dev.graph(edges, rounds=1, basis=None)` makes the graph state of `edges` between patches, in its CSS form. Each
edge is `(control, target)`. The circuit runs in this order:

1. Prepare the controls in |+> and the targets in |0>.
2. Run `rounds` rounds of checks.
3. Run one transversal CNOT per edge.
4. Run `rounds` more rounds, then read out.

The X circuit reads each control's X(v) X(its targets). The Z circuit reads each target's Z(u) Z(its controls).
A patch is a control or a target, never both.

```python run
from qliff.codes import cdsc, stack
from qliff.decoders import mwpm
from qliff.noise import Depolarize

dev = stack([cdsc(3)] * 3)
star = dev.graph([(0, 1), (0, 2)], rounds=2)
shots = star.noise(Depolarize(0.001)).sample(10_000, seed=1)
print({basis: len({i for i, _r in c.observables}) for basis, c in star.items()})
print(mwpm(shots).fails)
```

## Chain logical gates

`dev.chain(steps, prep, rounds=1, basis=None)` runs logical gates in turn and decodes them jointly. It runs
`rounds` rounds before, between and after the steps. A step is one gate, or a list of gates on different patches.

The gates:

- `("H", v)`: transversal H on every data qubit of patch `v`. The patch then reads the H-deformed checks, so its
  logical X and Z swap. A rotated patch ends a quarter turned.
- `("S", v)`: fold-transversal S (Moussa, PRA 94, 042316, 2016). S and S_DAG down the diagonal, CZ across it.
  It needs a square unrotated patch: the rotated patch has no fold.
- `("CX", a, b)`: transversal CNOT, qubit for qubit.
- `("CZ", a, b)`: transversal CZ, qubit for qubit.

`prep` prepares each patch in X, Y or Z: one letter, or one per patch. `basis` reads each patch the same way.
With no `basis`, the result is a `Both` of an X and a Z readout. Each stabiliser of the final state that the
readout reads is an observable.

Here is a logical GHZ state on three unrotated patches:

```python run
from qliff.codes import stack, surface
from qliff.decoders import correlated
from qliff.noise import Depolarize

dev = stack([surface(3, rotated=False)] * 3)
ghz = dev.chain([("H", 0), ("CX", 0, 1), ("CX", 1, 2)], prep="Z", rounds=3)
print({basis: len({i for i, _r in c.observables}) for basis, c in ghz.items()})

shots = ghz.noise(Depolarize(0.001)).sample(10_000, seed=1)
print(correlated(shots).fails)
```

An H turns a patch. Two patches are turned alike when both took an even number of H gates, or both an odd
number. CX and CZ then need these patches:

| Gate | Patches turned alike | Patches turned unalike |
| --- | --- | --- |
| CX | any | square unrotated, paired by the transpose |
| CZ | square unrotated, paired by the transpose | any |

What each gate asks of the chip:

| Gate | New coupling |
| --- | --- |
| H | none |
| CX, CZ | qubit `i` to qubit `i` of another patch, or to its transposed partner (stacked layers, or moved atoms) |
| fold S | mirror pairs across the diagonal (a folded two-layer patch, or atoms moved across the fold) |

In a chain, a check's image picks up checks measured after it, so its read faults are hyperedges. `mwpm` warns
that its graphlike map drops some. Decode with `correlated`, or with `bposd(shots, max_iter=100)`, which reads
the hyperedges whole.

## Join patches by lattice surgery

`qliff.codes.surgery` joins rotated surface patches by lattice surgery (Horsman, Fowler, Devitt and Van Meter, NJP
14, 123011, 2012). Each patch is a `distance` by `distance` tile, with one line of fresh qubits between neighbors.
Each function returns a `Both`.

- `merge(distance, rounds=None, basis=None, joint="ZZ")`: two patches joined for `rounds` rounds (`distance` by
  default), then split. `"ZZ"` sets them side by side, `"XX"` stacks them.
- `cnot(distance, rounds=None, basis=None)`: a logical CNOT from patch C onto patch T, through an ancilla patch in
  |+>. It runs ZZ on C and the ancilla, XX on the ancilla and T, then reads the ancilla in Z.
- `concat(distance=2, rounds=None, basis=None)`: four patches in a 2 by 2 grid as the qubits of a distance-2
  surface code, for `rounds` outer rounds (`distance` by default). Each outer check's outcome against its last is
  a detector.

`merge` and `cnot` also take `between=1`, the rounds each patch runs alone before and after, and `state="00"`,
which flips an input patch with a `"1"`.

```python run
from qliff.codes import surgery
from qliff.decoders import mwpm
from qliff.noise import Depolarize

zz = surgery.merge(3, joint="ZZ")
print({basis: len({i for i, _r in c.observables}) for basis, c in zz.items()})

shots = zz.noise(Depolarize(0.001)).sample(10_000, seed=1)
print(mwpm(shots).fails)
```

In the joint's letter, the observables are each patch's logical, then the joint outcome. In the other letter,
the one observable is the two patches' product.

The CNOT's observables in Z are Z_C and Z_T, the second the input's Z_C Z_T. In X they are X_C X_T, the input's
X_C, and X_T.

## Prepare magic states

Two factories make T states. Each returns a `Both` of two bare circuits, one per logical read (`"X"` and `"Y"`):

- `inject(distance, rounds=2)`: the center qubit of a rotated surface code in the T state, grown into the code by
  `rounds` rounds. One more round and a read of the logical on a qubit of its own follow.
- `cultivate(checks=1)`: the T state encoded in the d = 3 color code, then `checks` double checks of its H_XY
  logical Clifford, after magic state cultivation (Gidney, Shutty and Jones, arXiv:2409.17595).

Attach the noise as to any circuit, for example `SI1000(p)` (Gidney, Newman and McEwen, Quantum 5, 605, 2021). It
lands on every op, the last round and the read too, so the infidelity counts the read's own errors. Every detector
post-selects: a shot is kept when none fires.

`magic_error(circuits, shots=100_000, seed=None)` returns four numbers: the kept share, its error, the infidelity of
the kept states, and its error.

```python run
from qliff.codes import inject, magic_error
from qliff.noise import SI1000

kept, dkept, infidelity, dinf = magic_error(inject(3).noise(SI1000(1e-3)), 200_000, seed=1)
print(f"kept {kept:.4f} +- {dkept:.4f}, infidelity {infidelity:.4f} +- {dinf:.4f}")
```

A T gate samples as a signed sum over Cliffords, so the shots carry weights. Cultivation holds 15 T gates, and its
weights spread so far that the tests take millions of shots. `magic="S"` swaps in the S state, a Clifford proxy
whose shots carry no weights.
