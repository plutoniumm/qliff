# Build a code

A code factory in `qliff.codes` returns a `Code`: checks on data qubits. A factory takes no noise and no basis.
`code.memory(rounds)` builds the memory experiment, in both bases at once.

## Run a memory experiment

Build a code, then its memory experiment. Attach noise, sample, and decode:

```python run
from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import Depolarize

exp = surface(3).memory(rounds=3)
print(exp)

shots = exp.noise(Depolarize(0.005)).sample(10_000, seed=1)
print(mwpm(shots).fails)
```

`memory()` returns a [`Both`](/both): an X memory and a Z memory. The X memory prepares every logical qubit in
X and reads it out in X. The Z memory does the same in Z.

Pass `basis=` for one side only:

- `basis="X"` or `basis="Z"`: that one `Circuit`.
- `basis="XZ"`: one letter per logical qubit, for a code with two or more.
- `reset=False`: read the ancillas without resetting them, a habit of some chips.

## Read the memory circuit

The memory circuit runs in this order:

1. Reset every qubit.
2. Turn the data qubits into the basis of the tracked logicals.
3. Run `rounds` rounds. In each, every check runs on its own ancilla, then one `tick()`, then every ancilla is
   read together.
4. One more `tick()`, then read the data qubits in the tracked basis.

Data qubits are `0` to `n - 1`. Check `i` runs on ancilla `n + i`. Here is a repetition code, two rounds, Z basis:

```python run
from qliff.codes import repetition

c = repetition(3).memory(rounds=2, basis="Z")
for name, targets, arg in c.instructions:
    print(name, *targets)
print("detectors", c.detectors)
print("observables", c.observables)
```

Every check, X and Z, is a detector: its value against the round before. A check the preparation fixes is a
detector in the first round too. A check the readout rebuilds closes the circuit as a last detector. The tracked
logicals, read off the data, are the observables.

## Pick a code family

Every factory below returns a `Code`:

```python run
from qliff.codes import (bacon_shor, bivariate_bicycle, hex_color, hypergraph_product,
                         kagome, repetition, surface, toric, triangular)

ring = [[1, 1, 0], [0, 1, 1], [1, 0, 1]]
for code in (surface(3), surface(3, 5), surface(3, rotated=False), repetition(5), toric(3),
             hex_color(3), triangular(3), kagome(3), bacon_shor(3),
             hypergraph_product(ring), bivariate_bicycle()):
    print(f"{code.name:22}{code.num_qubits:4} qubits{len(code.checks):4} checks{len(code.logical.Z):3} logical")
```

What each factory takes:

- `surface(d)` or `surface(rows, cols)`: the planar surface code, rotated. `rotated=False` gives the unrotated
  code. `edge="even"` or `"odd"` picks the boundary that holds the weight-2 checks, and so the way each logical
  runs.
- `repetition(d)`: ZZ checks on neighbors. It guards against X flips only.
- `toric(d)`: the toric code on a `d` by `d` torus, two logical qubits.
- `hex_color(d)`: the 6.6.6 color code on a torus of triangles.
- `triangular(d)`: the surface code on a triangular torus, Z checks on the triangles.
- `kagome(d)`: the medial dual of `triangular`.
- `bacon_shor(d)`: the Bacon-Shor subsystem code from its weight-2 gauges. Logical X is a column of X, logical Z a
  row of Z.
- `hypergraph_product(h1, h2=None)`: the hypergraph product of two classical parity checks (`h2` defaults to `h1`).
- `bivariate_bicycle(l=6, m=6, a=None, b=None)`: a bivariate-bicycle code (Bravyi et al., Nature 627, 778, 2024).

`hex_color`, `triangular` and `kagome` grow the torus side from `d` until the code holds a logical qubit.

`bivariate_bicycle` takes its two polynomials as lists of `("x", power)` and `("y", power)` terms. The defaults,
x^3 + y + y^2 and y^3 + x + x^2, give [[72, 12, 6]] at `l = m = 6` and the [[144, 12, 12]] gross code at
`l = m = 12`.

The repetition code shows why both bases run. Its X memory has no check that sees a Z flip:

```python run
from qliff.codes import repetition
from qliff.decoders import mwpm
from qliff.noise import Depolarize

shots = repetition(5).memory(rounds=5).noise(Depolarize(0.01)).sample(10_000, seed=1)
print(mwpm(shots).fails)
```

## Read the logical operators

`code.logical.X` and `code.logical.Z` list one `PauliString` per logical qubit, on the data qubits. `X[i]`
anticommutes with `Z[i]` only. A factory that names no logicals has them derived from the checks.

```python run
from qliff.codes import surface, toric

print(surface(3).logical.X, surface(3).logical.Z)
print(toric(3).logical.Z)
```

Use them as observables of [`Circuit.expect`](/api/circuit#Circuit-expect).

## Deform a code

`code.deform(what, on=None)` puts a one-qubit Clifford on some data qubits. Every check and logical is carried
through it. `what` names the Clifford: `"I"`, `"H"`, `"S"`, `"H_YZ"`, `"SH"` or `"HS"`. `on` picks the qubits:

- `"all"` (the default), every data qubit.
- `"odd"` or `"even"`, the sublattice by `code.parity`.
- A list of data qubits.

Or pass a dict, one Clifford per qubit: `code.deform({0: "H", 4: "SH"})`.

```python run
from qliff.codes import surface

xzzx = surface(3).deform("H", on="odd")
print(xzzx.checks[2])
print(xzzx.logical.X, xzzx.logical.Z)
```

`surface(d).deform("H", on="odd")` is the XZZX surface code.

## Deform the surface code

`cdsc(d, pattern="xzzx")` is a Clifford-deformed surface code (Dua, Kubica, Jiang, Flammia and Gullans, PRX
Quantum 5, 010347, 2024). It takes the sizes of `surface`. The patterns:

- `"xzzx"`: H on the odd qubits. `"zxxz"`: H on the even ones.
- `"xy"`: H_YZ on every qubit.
- `"random"`: I, H or H_YZ on each qubit, drawn with `seed=`.
- `"surface"`: none.
- A dict, one Clifford per qubit.

Under noise biased to Z, XZZX fails less often than the plain surface code:

```python run
from qliff.codes import cdsc, surface
from qliff.decoders import mwpm
from qliff.noise import Pauli

noise = Pauli.biased(0.01, 100, "Z")
for name, code in (("surface", surface(3)), ("xzzx", cdsc(3))):
    shots = code.memory(rounds=3).noise(noise).sample(10_000, seed=1)
    print(name, mwpm(shots).fails)
```

A list of patterns is a schedule: round `t` measures the code of entry `t` modulo the length. The result is a
`Varying` code. Between rounds, its memory turns each data qubit by the Clifford from one deformation to the next.
A `Varying` memory takes no `reset=False`.

```python run
from qliff.codes import cdsc

code = cdsc(3, pattern=["xzzx", "zxxz"])
print(type(code).__name__, len(code.codes))
print(code.memory(rounds=4))
```

## Adapt the layout per shot

A schedule fixed before the run is one more fixed code. `code.env(noise, rounds=, shots=)` runs the memory one round
at a time instead, and each shot measures the layout you pick for it from its own syndromes:

1. `env.reset()` starts new shots. It returns a [`Seen`](/api/codes#Seen): every shot's detection events, records
   and layouts so far.
2. `env.step(actions)` runs the next round. An action is a layout word (`"surface"`, `"xzzx"`, `"zxxz"` or `"xy"`)
   for every shot, one word per shot, or a `(shots, n)` array of Clifford names as `code.deform` takes them.
3. `env.finish(decoder)` reads out the data and decodes each shot. It returns 1 for each shot the decoder gets
   right, else 0.

Here each shot measures XZZX, and ZXXZ in the round after one that fires more than six detectors:

```python run
import numpy as np
from qliff.codes import cdsc
from qliff.decoders import mwpm
from qliff.noise import Pauli, Readout

noise = Pauli.biased(0.01, 100, "Z").after("CX", "CZ") + Readout(0.01)
env = cdsc(5).env(noise, rounds=10, shots=4096, seed=1)
seen = env.reset()
for t in range(10):
    burst = seen.detectors[:, -1].sum(axis=1) > 6 if t else False
    seen = env.step(np.where(burst, "zxxz", "xzzx"))
print(seen.detectors.shape, env.finish(mwpm).mean())
paths = env.finished["Z"].paths
moved = paths[(paths != paths[:, :1]).any(axis=1)]
print(len(moved), moved[0], [code.name for code in env.layouts])
```

Rows are shots, X ones first: 4,096 shots in each basis make 8,192 rows. `paths` names each round's layout by its
place in `env.layouts`. Each round, the shots that picked one layout run that round together on one [`Sim`](/sim).
Between rounds, each data qubit turns from its last layout to its new one, as a `Varying` memory does.

## Decode each path

`env.finish(decoder)` decodes each shot with the error model of its own path of layouts. Slice `t` of that model
holds the mechanisms whose first detector is in round `t`, and only the layouts of rounds `t - 1` and `t` decide it.
qliff builds each slice once and keeps it, so a path's model costs one join of its slices.

`mwpm`, `uf` and `correlated` join and decode every path at once in Rust. Any other decoder decodes one path after
another (`Decoder.decode_paths`). Take d = 5, 10 rounds, and 4,096 shots on 4,089 distinct paths, with qliff
1.0.0-dev on imu (2 x Xeon Gold 6542Y, 96 threads, load 60). The env loop takes 0.12 s, and `mwpm` takes 0.066 s
where one path at a time takes 2.5 s.

## Run a rule as an experiment

`code.adapt(rule, rounds=)` runs a finished rule. Each round, `rule(seen)` returns the actions that `env.step`
takes. It samples both bases, and each shot keeps its path in `shots.paths`:

```python run
import numpy as np
from qliff.codes import cdsc
from qliff.decoders import mwpm
from qliff.noise import Pauli, Readout


def rule(seen):
    burst = seen.detectors[:, -1].sum(axis=1) > 6 if seen.round else False
    return np.where(burst, "zxxz", "xzzx")


noise = Pauli.biased(0.01, 100, "Z").after("CX", "CZ") + Readout(0.01)
shots = cdsc(5).adapt(rule, rounds=10).noise(noise).sample(20_000, seed=1)
print(shots["Z"].paths.shape, mwpm(shots).fails)
```

A rule that returns one schedule gives the shots of `cdsc(5, pattern=[...])`, record for record, when that
memory's rounds run through a `Sim` of the same seed.

## Train a layout rule

`env.finish` returns a reward per shot, so any trainer that reads rewards works, such as policy gradient or PPO.
Nothing differentiates through qliff. Here a softmax policy over three layouts, from two features, learns by
REINFORCE (Williams, Machine Learning 8, 229, 1992) to leave the surface code under Z-biased noise:

```python run
import numpy as np
from qliff.codes import cdsc
from qliff.decoders import mwpm
from qliff.noise import Pauli, Readout

noise = Pauli.biased(0.01, 100, "Z").after("CX", "CZ") + Readout(0.01)
layouts = np.array(["surface", "xzzx", "zxxz"])
env = cdsc(3).env(noise, rounds=3, shots=2000, seed=1)
theta = np.zeros((2, 3))  # per feature, a logit per layout
rng = np.random.default_rng(1)


def features(seen):
    # a constant, and whether the shot's last round fired a detector
    fired = seen.detectors[:, -1].any(axis=1) if seen.round else np.zeros(len(seen.paths), bool)
    return np.stack([np.ones(len(fired)), fired], axis=1)


def chances(x):
    z = np.exp(np.einsum("sf,fl->sl", x, theta))
    return z / z.sum(axis=1, keepdims=True)


for step in range(30):
    seen, grad = env.reset(), 0.0
    for _ in range(3):
        x = features(seen)
        p = chances(x)
        pick = (rng.random((len(p), 1)) > p.cumsum(axis=1)).sum(axis=1)
        grad = grad + x[:, :, None] * (np.eye(3)[pick] - p)[:, None, :]
        seen = env.step(layouts[pick])
    reward = env.finish(mwpm)
    theta += 20 * np.einsum("sfl,s->fl", grad, reward - reward.mean()) / len(reward)

print("p(layout), quiet then fired:", chances(np.array([[1, 0], [1, 1]])).round(2))


def trained(seen):
    return layouts[np.argmax(np.einsum("sf,fl->sl", features(seen), theta), axis=1)]


for name, rule in (("surface", lambda seen: "surface"), ("trained", trained)):
    shots = cdsc(3).adapt(rule, rounds=3).noise(noise).sample(20_000, seed=2)
    print(name, mwpm(shots).fails)
```

Each reset draws new shots, so each step trains on fresh noise. The trained rule picks ZXXZ and fails about 650
times in 40,000 shots, where the surface code fails about 1,550 times. The surface code still wins in Z: no Z error
flips its Z logical.

## Define your own code

`from_stabilisers(stabilisers, logicals=None)` takes any stabiliser code, CSS or not. Give each stabiliser as a
Pauli string (`"XZZXI"`, sign ignored) or a list of letters. Here is the five-qubit code:

```python run
from qliff.codes import from_stabilisers
from qliff.decoders import tesseract
from qliff.noise import Depolarize

five = from_stabilisers(["XZZXI", "IXZZX", "XIXZZ", "ZXIXZ"])
print(five, five.logical.X, five.logical.Z)

shots = five.memory(rounds=3).noise(Depolarize(0.001)).sample(10_000, seed=1)
print(tesseract(shots).fails)
```

`logicals=` names the logical operators, one Pauli per logical qubit:

- `(xs, zs)`: the X logicals, then the Z logicals.
- `{"X": xs, "Z": zs}`: the same as a dict.

Leave either half out, and it is derived. Leave out `logicals`, and both are.

`from_gauges(gauges, logicals=None)` takes a subsystem code from its gauge generators, which may anticommute. The
gauges are the checks. Each stabiliser of the gauge group's center is a detector, the product of its gauges'
outcomes. `logicals` works as above, with bare logicals that commute with every gauge.

```python run
from qliff.codes import from_gauges

# the 2 x 2 Bacon-Shor code: XX on each row, ZZ on each column
code = from_gauges(["XXII", "IIXX", "ZIZI", "IZIZ"])
print(code, code.detect)
print(code.memory(rounds=2))
```

The maps of these codes are rarely graphlike. Decode them with `bposd`, `tesseract` or `mld`, not `mwpm`
([choose a decoder](/decoders#choose-a-decoder)).

## Write a code by hand

`Code(num_qubits, checks, ...)` takes `num_qubits` data qubits and the checks measured each round. Each check is a
list of corners, `(qubit, "X" | "Y" | "Z")`:

```python run
from qliff.codes import Code

code = Code(4, [[(q, "X") for q in range(4)], [(q, "Z") for q in range(4)]], name="[[4,2,2]]")
print(code, code.logical.X, code.logical.Z)
```

Every other argument is keyword-only and optional:

- `detect`: which products of checks are stabilisers, as lists of check indices. The default makes every check
  one. A subsystem code lists its gauge products.
- `logical_x`, `logical_z`: one Pauli per logical qubit, as corners. The default derives them.
- `coords`: an `(x, y)` per check, for pictures and learning decoders.
- `order`: the order the checks are measured in. The default is as listed.
- `parity`: a 0 or 1 per data qubit, the sublattices `deform(on="odd")` picks. The default is the qubit's index
  modulo 2.
- `slots`: per check, the time step of each corner in a round. The default is its place in the check.
- `name`: shown in `repr`.

## Run logical gates

Gates between patches, lattice surgery and magic states are on [their own page](/logical).
