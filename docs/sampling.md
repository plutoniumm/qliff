# Sample shots

`Circuit.sample(shots, seed=)` runs the circuit many times with its noise and gives back a `Shots`.

```python run
from qliff import Circuit
from qliff.noise import Depolarize, Readout

c = Circuit()
c.H(0).CX(0, 1).M(0, 1)
c.detector(-1, -2)
noisy = c.noise(Depolarize(0.01) + Readout(0.02))

shots = noisy.sample(10_000, seed=1)
print(shots)
print(shots.records[:4].tolist())
print(shots.detectors.mean())
print(shots.counts())
```

A whole number as a float is fine: `sample(1e6)`. Leave out `seed` for fresh shots each call.

## Read the tables

A `Shots` holds three tables of 0 and 1, one row a shot:

- `records`: every measurement, in order.
- `detectors`: each detector's parity, with the noiseless parity taken off. A 1 means the detector fired.
- `observables`: each observable's parity, the same way. Column `i` is observable index `i`.

`counts()` gives `{record string: number of shots}`, with record 0 on the left.
`packed(name)` gives a table as packed bytes, the form the Rust decoders read.

Pick shots by index, slice or mask. `shots[i]` is a `Shots` of one shot, and `shots[:100]` is the first 100.
A subset drops `truth` (see [Read what fired](/truth)). `with_prior(dem)` keeps every shot and its `truth`, and
sets the map a decoder reads (see [Decode shots](/decoders)).

## Skip the records

Pass `records=False` when you need only detectors and observables. This is the fastest way: a record nobody
reads is never built.

```python run
from qliff import Circuit
from qliff.noise import Depolarize

c = Circuit()
c.H(0).CX(0, 1).M(0, 1)
c.detector(-1, -2)
noisy = c.noise(Depolarize(0.01))

full = noisy.sample(10_000, seed=1)
fast = noisy.sample(10_000, seed=1, records=False)
print((full.detectors == fast.detectors).all())
```

Reading `fast.records` raises `Unsupported`. The detectors are the same bits as with records.

## Wrap a machine's records

`Shots(circuit, records)` wraps records from a real machine, an array of 0 and 1 of shape
(shots, measurements). It works out detectors and observables from them.

```python run
import numpy as np
from qliff import Circuit, Shots

c = Circuit()
c.M(0).M(0)
c.detector(-1, -2)
records = np.array([[0, 0], [0, 1], [1, 1]])
print(Shots(c, records).detectors.ravel())
```

A detector is its record parity XOR its parity in one noiseless shot, the one at seed 0. Simulated shots fold
the same way.

A neutral-atom machine can report a third outcome, a lost atom. Pass it as a mask:
`Shots(circuit, r == 1, lost=r == 2)`. The loss noise itself is on [Add noise](/noise).

## Know the paths

`sample` picks a sampler for the compiled program. Both samplers are exact. They differ in speed and in what
they hold.

| Path | How it works | What runs on it |
| --- | --- | --- |
| frame | Pauli frames, 64 shots in one machine word | Pauli noise, record flips, resets (T1 as a real reset), [correlated noise](/correlated), `when=` on `X`, `Y`, `Z`, gates that fail, leakage and loss, exact T1 with signed weights |
| per shot | one tableau per shot | coherent rotations and `T`, `when=` on any other gate |

`program().path()` names the path, `"frame"` or `"shot"`. A leaky program reads `"shot"`, but `sample` tries
the frame path first (see the leaky split below).

```python run
from qliff import Circuit

c = Circuit()
c.H(0).M(0)
c.X(1, when=-1)
print(c.program().path())

c = Circuit()
c.H(0).M(0)
c.H(1, when=-1)
print(c.program().path())
```

Two more steps mix the two paths:

- **Replay.** A gate that fails ([`Off`](/api/noise#Off)) runs on the frame path. The frame names the shots the
  failure struck. Those shots run again per shot, with the same faults.
- **Leaky split.** A leaky program runs on the frame path. When you ask for `truth=True`, or the frame cannot
  hold the program, qliff splits the batch. A shot with no chance to leak runs without the leak ops, on the
  frame path where it can. Only the other shots run per shot. Then the shots are shuffled back into place.

Both steps are exact: the shots have the same law as one run per shot.

## Read signed shots

Some noise is no mix of Clifford operations: exact T1 (`AD`), `GAD`, and coherent turns such as `T`. A
stabilizer sampler draws it exactly with a signed weight on each shot. `Shots.weights` holds them, and
`Shots.weighted` says if there are any.

```python run
import math
from qliff import Circuit

c = Circuit()
c.H(0).T(0).H(0).M(0)
s = c.sample(10_000, seed=1)
print(s.weighted, sorted(set(s.weights.round(4).tolist())))

w = s.weights * s.records[:, 0]
print(f"P(1) = {w.mean():.3f} +- {w.std() / len(w) ** 0.5:.3f}")
print(f"exact  {math.sin(math.pi / 8) ** 2:.3f}")
```

Every count from signed shots is a weighted sum: `counts()`, a decoder's failure count, `compare`. One signed
shot means nothing alone. Only weighted sums over many shots estimate the law.

`noise.positive()` gives the nearest noise with plain shots: T1 as a real reset. Use it for training data.

```python run
from qliff import Circuit
from qliff.noise import AD

c = Circuit()
c.X(0).tick(10e-6).M(0)
for noise in (AD(t1=20e-6), AD(t1=20e-6).positive()):
    s = c.noise(noise).sample(10_000, seed=1)
    print(s.weighted, s.counts())
```

To estimate an expectation value with an error bar, use [`expect`](/observables#estimate-under-noise).

## Choose a device

`sample` takes `device=`:

- `"auto"` runs on a GPU where qliff's cost model has it faster for this program and shot count.
- `"cpu"` never uses a GPU.
- `"gpu"` uses a GPU whenever there is one.
- `None`, the default, reads the environment variable `QLIFF_GPU`, and is `"auto"` when it is not set.

`QLIFF_GPU` takes the same words, and also `0` for cpu and `1` for gpu:

```sh
QLIFF_GPU=cpu python run.py
```

When auto picks the GPU, and what `qliff status` shows, is on
[Choose CPU or GPU](/machine#choose-cpu-or-gpu).

## Repeat a run

Pass an int `seed` to repeat a run. The same program, shot count, seed and device give the same bytes.

```python run
import numpy as np
from qliff.codes import surface
from qliff.noise import Depolarize, Readout

mem = surface(3).memory(3).noise(Depolarize(1e-3) + Readout(1e-2))
a = mem.sample(4096, seed=7)
b = mem.sample(4096, seed=7)
more = mem.sample(10_000, seed=7)
for basis in "XZ":
    same = np.array_equal(a[basis].detectors, b[basis].detectors)
    prefix = np.array_equal(a[basis].detectors, more[basis].detectors[:4096])
    print(basis, same, prefix)
```

The seed rule:

- On the frame path, each unit of 64 shots draws from two streams of its own, keyed by the seed and the
  unit's number. On the per-shot path, each shot does.
- So a seed gives the same bytes at any thread count, and at any block size the frame path picks (64 to 2048
  shots).
- So the first shots of a longer run are the same shots: in whole units of 64 on the frame path, and shot by
  shot on the per-shot path.
- Asking for records or truth does not change the shots. One exception: `truth=True` on a leaky program takes
  the leaky split, which draws other shots.
- qliff never hands your seed to the core as it is. It derives one seed for each use: the sampler, the leaky
  split, and the X and Z circuits of a [`Both`](/both). So two uses of one seed never share a stream.

A GPU gives shots of the same law as the CPU, but other bits for a seed. Set `QLIFF_GPU=cpu` (or pass
`device="cpu"`) to keep the bits fixed on a machine with a GPU.

Across machines, the bits agree as far as their math libraries agree on `exp` and `ln`. qliff does not check
this.

qliff 1.0 draws other streams than 0.5: the same seed gives other samples of the same law.
