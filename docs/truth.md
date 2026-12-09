# Read what fired

A simulated shot can tell you what really happened in it: which faults fired, which records flipped, and the
Pauli frame at each tick. Pass `truth=True` to `sample` to keep it in `Shots.truth`.

```python run
from qliff import Circuit
from qliff.noise import Depolarize, Readout

c = Circuit()
c.H(0).CX(0, 1).tick().M(0, 1)
c.detector(-1, -2)
noisy = c.noise(Depolarize(0.1) + Readout(0.05))

s = noisy.sample(8, seed=3, truth=True)
t = s.truth
print(t.fault_ptr.tolist())
print(t.faults.tolist())
print(t.flips.tolist())
print(s.detectors.ravel().tolist())
```

Training a learning decoder is the main use: the truth gives each shot's labels.

## Read the faults

Shot `s` fired the rows `faults[fault_ptr[s]:fault_ptr[s + 1]]`, and `t.of(s)` gives them. Each row is
`(site, branch)`, in circuit order:

- `site` is a noise site of the compiled circuit. `circuit.sites[site]` gives its piece, its instruction row
  and its qubits (see [Compile a circuit](/circuit#compile-a-circuit)).
- `branch` counts the site channel's branches other than the identity, from 0.

```python run
from qliff import Circuit
from qliff.noise import Depolarize

c = Circuit()
c.H(0).CX(0, 1).tick().M(0, 1)
noisy = c.noise(Depolarize(0.1))

s = noisy.sample(8, seed=3, truth=True)
for site, branch in s.truth.of(0).tolist():
    print(noisy.sites[site], "branch", branch)
```

A record flip (`Readout`) is no noise site, so it is not in `faults`. `flips` holds one `(shot, record)` row
for each flip that fired, by shot then record.

## Read the other fields

The rest of `Shots.truth`:

- `fx`, `fz`: the Pauli frame on every qubit at every mark, packed bits of shape (shots, marks, bytes). A mark is
  a `tick()`, and marks count in program order. `qliff.truth.frames` unpacks them.
- `states`: the hidden state of every correlated-noise chain at every mark, shape (shots, marks, chains).
- `leaks`: one row `(shot, qubit, op where it leaked, op where it came back)` for each leak. The second op is -1
  when the qubit never came back. `circuit.sites.op_instr` maps an op to its instruction row.
- `lost`: the shots whose frame is not the whole story.

The fields are on [`Truth`](/api/shots#Truth).

## Know the lost shots

A shot is in `lost` when its Pauli frame does not tell all that happened to it:

- a leak fired.
- a reset branch fired, such as T1 as a real reset. A fired reset clears its qubit's frame.
- a signed branch fired (see [Read signed shots](/sampling#read-signed-shots)).
- on the per-shot path only: a `when=` gate acted after a fault or a record flip.

On the frame path, a `when=` gate that a flipped record misfires puts its Pauli in the frame. On the per-shot
path, the frame follows the gates the shot applied.

A shot that a gate failure struck is replayed (see [Know the paths](/sampling#know-the-paths)). Its truth is
the replay's own: the replay keeps its faults and draws its record flips and chain steps again.

## Label shots with qliff.truth

`qliff.truth` reads `Shots.truth` in the terms a decoder trains in. Each function takes a `Shots` or a `Both`,
and needs shots sampled with `truth=True`.

```python run
from qliff import truth
from qliff.codes import surface
from qliff.noise import Depolarize, Readout

mem = surface(3).memory(3).noise(Depolarize(1e-2) + Readout(1e-2))
shots = mem.sample(1000, seed=1, truth=True)
for basis, counts in truth.by_piece(shots).items():
    print(basis, counts)
```

- `by_piece(shots)` gives `{piece name: number of fired faults}`. Channel instructions count as `"channel"`.
  Record flips are not counted. `per_shot=True` gives one count for each shot.
- `frames(shots)` gives `(fx, fz)`, each of shape (shots, marks, qubits) in 0 and 1.
- `mechanisms(shots)` gives `(ptr, ids)`: the mechanisms of the map that each shot fired an odd number of
  times, in rising order. Record flips are included.

For a shot not in `lost`, the XOR of its mechanisms is its detector row:

```python run
import numpy as np
from qliff import truth
from qliff.codes import surface
from qliff.noise import Depolarize, Readout

mem = surface(3).memory(3).noise(Depolarize(1e-2) + Readout(1e-2))
shots = mem.sample(200, seed=1, truth=True)
for basis, s in shots.items():
    ptr, ids = truth.mechanisms(s)
    dem = s.circuit.dem()
    match = 0
    for i in range(len(s)):
        row = np.zeros(dem.num_detectors, np.uint8)
        for m in ids[ptr[i] : ptr[i + 1]]:
            row[dem.dets(m)] ^= 1
        match += np.array_equal(row, s.detectors[i])
    print(basis, match, "of", len(s))
```

`mechanisms(shots, dem)` names the mechanisms by their rows in another map `dem` with the same detectors and
observables. It fails if `dem` lacks a mechanism the shots fired.

Which bits of a leaked shot to keep as a label is your call: `qliff.truth` leaves that to you.

## Keep the truth

A subset of shots (`shots[:n]`) drops `truth`. `with_prior(dem)` and `zero_lost()` keep every shot in order,
so they keep it.
