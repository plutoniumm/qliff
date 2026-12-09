# Decode shots

A decoder in `qliff.decoders` reads shots' detection events and predicts which observables flipped. Every
decoder is a function of shots, with the shots' [DEM](/dem) as its prior. Then measure a logical error rate with
`qliff.rate`.

## Run a decoder

Call a decoder on shots. Shots of a both-bases experiment give a `Both` of results:

```python run
from qliff.codes import surface
from qliff.decoders import mwpm, tesseract
from qliff.noise import Depolarize

shots = surface(3).memory(rounds=3).noise(Depolarize(0.005)).sample(10_000, seed=1)
print(mwpm(shots).fails)
print(tesseract(shots, beam=40).fails)
```

A decoder takes its own options at the call, as `beam=40` above. `prior=` decodes with another DEM, or a `Both` of
them, in place of `shots.dem`. Shots of one basis give a plain `Result`.

## Read a result

A `Result` holds what a decoder said about some shots:

- `predictions`: `(shots, observables)` of `uint8`, 1 where it says the observable flipped.
- `logits`: `(shots, observables)` of `float32`, or `None` for a decoder with no soft output.
- `wrong`: `(shots,)` of `bool`, true where a prediction misses the truth in any observable.
- `fails`: how many shots it got wrong. For shots that carry signed weights, a weighted sum, a `float`.
- `rate`: `fails` over the number of shots.
- `shots`: the shots it decoded.

A fired detector that no mechanism flips has no explanation: the decoder predicts no flip.

```python run
from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import Depolarize

shots = surface(3).memory(rounds=3).noise(Depolarize(0.005)).sample(10_000, seed=1)
z = mwpm(shots)["Z"]
print(z, z.rate)
print(z.predictions[:5].ravel(), z.wrong[:5])
```

## Choose a decoder

Every decoder below reads a DEM but `coherent`, which reads the circuit:

| Decoder | Method | Reads | Soft output |
| --- | --- | --- | --- |
| `uf` | weighted union-find with peeling (Delfosse and Nickerson, arXiv:1709.06218) | graphlike DEM | no |
| `mwpm` | sparse blossom matching (Higgott and Gidney, arXiv:2303.15933) | graphlike DEM | no |
| `correlated` | two-pass matching (Fowler, arXiv:1310.0863) | graphlike DEM | no |
| `bp` | belief propagation (Roffe et al., arXiv:2005.07016) | DEM | yes |
| `bposd` | BP, then ordered-statistics decoding | DEM | no |
| `bplsd` | BP, then localised statistics decoding (Hillmann et al., arXiv:2406.18655) | DEM | no |
| `tesseract` | A* search (Beni, Higgott and Shutty, arXiv:2503.10988) | DEM | with `soft=True` |
| `trellis` | one sweep, keeping the best states | DEM | yes |
| `mld` | exact maximum likelihood, by a dense sweep | DEM | yes |
| `tn` | maximum likelihood, by a matrix product state (Bravyi, Suchara and Vargo, arXiv:1405.4883) | DEM | yes |
| `color` | exact minimum-weight search, for color codes | DEM | no |
| `coherent` | exact maximum likelihood over the Kraus operators | circuit | yes |

The graphlike decoders build `dem.graphlike()` themselves ([make a DEM graphlike](/dem#make-a-dem-graphlike)).
Speeds against PyMatching, ldpc and tesseract-decoder are on the [speed page](/speed).

## Know each decoder's limits

`uf`, `mwpm` and `correlated` take at most 64 observables.

- `uf()`: approximate. The smallest odd clusters grow together. It equals `mwpm` on up to (d - 1) / 2 faults, d
  the graph's distance. A mechanism with p of 0.5 or more is a free edge.
- `mwpm()`: equal to PyMatching 2 up to ties. Where two mechanisms join the same detectors but flip different
  observables, it keeps the lightest error set, and PyMatching merges them. A p over 0.5 is a negative weight.
- `correlated()`: equal to PyMatching's `enable_correlations=True` up to ties, on the same split. Each edge on
  the first matching lifts its partners to P(partner given the edge), capped at 0.5.

The BP decoders run as the ldpc package runs them:

- `bp(max_iter=100, min_sum=False)`: `max_iter=0` means one iteration per mechanism with p over 0, ldpc's rule.
  `min_sum=True` runs min-sum, else product-sum.
- `bposd(max_iter=100, osd_order=7)`: BP, then OSD-CS, the combination sweep, as ldpc's. On a syndrome with no
  solution it solves OSD's pivot rows.
- `bplsd(max_iter=100, lsd_order=0)`: BP, then localised statistics decoding where BP misses the syndrome, as
  ldpc's `BpLsdDecoder`. `lsd_order=0` is LSD-0. Any other order runs OSD-CS of that order inside each cluster.

The search and sweep decoders read the hypergraph. Each refuses a graphlike DEM as `prior=`, since the parts of
one parent fire together:

- `tesseract(beam=20, pqlimit=1_000_000, orders=21, soft=False)`: the "long beam" preset of Google's
  tesseract-decoder (Apache 2.0). It is a search, not exact: it misses about 1 in 1,400 on small dense DEMs, as
  the library does. A mechanism with p over 0.5 is taken as fired and searched at 1 - p. `beam` is at most 65535,
  and a mechanism flips at most 32767 detectors. Its detector orders are qliff's own coins.
- `trellis(beam=1024)`: one sweep in the DEM's order, keeping the `beam` best states, from tesseract-decoder's
  trellis (Apache 2.0). It holds at most 512 open detectors. A beam that never cuts is exact maximum likelihood.
- `mld()`: exact. Its sweep holds 2^rank weights a shot, and it refuses a DEM whose rank peaks past 24. Surface
  memories peak near rank 10 at d = 3 with 3 rounds, 14 at d = 5 with 2 rounds, 21 at d = 7 with 2 rounds, and 27
  at d = 5 with 5 rounds. Past 24, use `tn`.
- `tn(max_bond=16)`: the same sweep with its state as a matrix product state, cut to `max_bond`. At the exact bond
  it equals `mld`. `mld` and `tn` take at most 24 observables.

The two Python decoders take only their own options:

- `color(max_nodes=20_000)`: color codes only. It searches the DEM's hyperedges, which `mwpm` cannot take, and slows
  past a few hundred mechanisms. A syndrome past `max_nodes` steps is scored as no flip, and warned.
- `coherent(max_bond=None, memory_budget=None)`: reads `shots.circuit` and ignores `prior=`. It decodes noise that
  is not Pauli (channel instructions, `GAD`) as it is, never its twirl. It is exponential in the noise's reach:
  small circuits only. `max_bond` caps the contraction's bonds, and `memory_budget` slices it, exactly. Where it is
  not exact, it warns `APPROXIMATE`.

## Decode on a GPU

`bp`, `bposd`, `bplsd` and `tn` can run their BP or their sweep on a CUDA GPU, in f64. The rules are under
[choose CPU or GPU](/machine#choose-cpu-or-gpu).

## Read soft output

A logit is the log-odds that an observable flipped, ln(P(flip) / P(no flip)) given the syndrome. A positive logit
means flipped:

```python run
from qliff.codes import surface
from qliff.decoders import bp, mld, tesseract
from qliff.noise import Depolarize

z = surface(3).memory(rounds=3).noise(Depolarize(0.01)).sample(2000, seed=1)["Z"]
for decoder, options in ((bp, {}), (mld, {}), (tesseract, {"soft": True})):
    r = decoder(z, **options)
    logit = r.logits[:, 0]
    print(decoder, f"{logit.min():.1f} to {logit.max():.1f}", ((logit > 0) == r.predictions[:, 0]).all())
```

How each decoder bounds its logits:

- `bp`: the tanh rule on BP's marginals, per observable, unclipped. It reads plus or minus infinity when certain,
  and 0 on a NaN.
- `trellis`: per-observable marginals, clipped to plus or minus 60.
- `tesseract(soft=True)`: W_0 - W_1, from a second search with the observable pinned, clipped to plus or minus 60.
  It costs one search per observable per shot. A small `pqlimit` makes it a bound.
- `mld`, `tn`, `coherent`: the log ratio of the class weights. A class that `tn` cuts to 0 reads infinity.

## Know how TN batches shots

`tn` sweeps each distinct syndrome once. It sorts them by their bits, in the order the sweep reads them, and
sweeps them in batches of 8.

Two batches that agree on every bit read before some step share their state up to that step. So a batch starts
from an earlier batch's state where their lanes first differ. Its numbers are byte for byte those of a sweep of
that batch alone.

The lanes of a batch share their bond sizes, so a shot's rounding depends on the other shots of its batch.
Reordering shots can move logits in their last bits. In the tests, surface d = 3 to 11, no prediction moved.

## Write a decoder

Subclass `Decoder` and write one method, `decode(self, shots)`. It is called once per basis, with plain `Shots`.
`shots.detectors` are the detection events, and `shots.dem` is the prior. Options given at the call reach `decode`
as keywords.

```python run
import numpy as np
from qliff.codes import surface
from qliff.decoders import Decoder, mwpm
from qliff.noise import Depolarize


class Nothing(Decoder):
    """Predict that no observable flipped: the baseline a decoder must beat."""

    def decode(self, shots):
        return np.zeros(shots.observables.shape, np.uint8)


shots = surface(3).memory(rounds=3).noise(Depolarize(0.005)).sample(10_000, seed=1)
print(Nothing()(shots).fails)
print(mwpm(shots).fails)
```

`decode` may return any of these:

- Predictions: `(shots, observables)` of 0 and 1.
- Logits: a float array. A positive logit is a flip.
- A `(predictions, logits)` pair.
- A `Result`.

Two kinds of detector need care:

- A gauge detector ([handle gauge detectors](/dem#handle-gauge-detectors)) says nothing about a fault. The
  built-in decoders read `shots.dem.read(shots.detectors)`. Your decoder sees each detector as it fired, and
  decides.
- Atom loss: `shots.lost_detectors` and `shots.lost_observables` mark the bits that miss a lost record. A decoder
  that reads them sets `reads_lost = True`. Any other refuses shots that have them.

## Preset a built-in decoder

`Builtin(name, graphlike=False, **defaults)`, from `qliff.decoders.base`, is a Rust decoder by its name in
`qliff._core`, with its own defaults. Options given at the call override them:

```python run
from qliff.codes import bivariate_bicycle
from qliff.decoders.base import Builtin
from qliff.noise import Depolarize

deep = Builtin("bposd", max_iter=100)
shots = bivariate_bicycle().memory(rounds=2).noise(Depolarize(0.001)).sample(200, seed=1)
print(deep(shots).fails)
```

`graphlike=True` builds the decoder on `dem.graphlike()`, as `mwpm` does. A `Builtin` keeps the last 8 decoders
it built, one per DEM and options.

## Decode in windows

`Window(decoder, ticks, keep=None)` decodes with any decoder but `coherent`, over windows of `ticks` ticks:

1. Decode the detectors of ticks `[t, t + ticks)` with the mechanisms that start there.
2. Keep what it says of the mechanisms that start in `[t, t + keep)`. Their observable flips are final. Their
   flips of later detectors go forward as flipped detection events.
3. Slide by `keep`, and repeat.

A detector's tick is that of its last record. A mechanism's tick is that of its first detector. A code's memory
has one tick a round, so `ticks` and `keep` count rounds there. `keep` is at most `ticks`, and half of it by
default.

```python run
from qliff.codes import surface
from qliff.decoders import Window, mwpm
from qliff.noise import Depolarize

shots = surface(3).memory(rounds=30).noise(Depolarize(0.003)).sample(2000, seed=1)
print(Window(mwpm, ticks=6)(shots).fails)
print(mwpm(shots).fails)
```

Each window's DEM is built from its own slice of the circuit, so memory stays flat over a long run. A slice seen
before, a repeated round for example, is not built again. A window prices its own DEMs, so it refuses `prior=`.
Options after `keep` go to the decoder.

On the same shots, under SI1000-like noise at p = 0.001, windows were measured against the whole run for qliff 1.0.
On surface d = 5 and 7 and repetition d = 11, at 10 to 10,000 rounds, windows of `ticks = 2d` and `keep = d` failed
on at most one shot more than the whole run.

## Stream detection events

A window's `stream(circuit, shots)` takes the detection events of `shots` shots a slice at a time, as a chip makes
them. `feed(events)` takes the next detectors' events, `(shots, m)` of 0 and 1 in detector order.

`feed` returns a list of `(t0, t1, flips)`, one per slice of ticks `[t0, t1)` committed since. `flips` is that
slice's part of the observable prediction, final.

```python run
from qliff.codes import surface
from qliff.decoders import Window, mwpm
from qliff.noise import Depolarize

circuit = surface(3).memory(rounds=12, basis="Z").noise(Depolarize(0.003))
shots = circuit.sample(500, seed=1)
stream = Window(mwpm, ticks=4).stream(circuit, len(shots))
for lo in range(0, shots.detectors.shape[1], 24):
    for t0, t1, flips in stream.feed(shots.detectors[:, lo : lo + 24]):
        print(f"ticks {t0} to {t1}: {flips.sum()} flips")
```

The XOR of the committed slices is the batch answer. `stream.latency` lists the seconds each committed slice took
once its last event was in.

## Measure a logical error rate

`qliff.rate(experiment, decoder=mwpm, shots=10_000, *, seed=None)` returns `(rate, standard error)`, or a `Both` of
them for a both-bases experiment. `shots` is how many shots the decoder sees.

```python run
from qliff import rate
from qliff.codes import surface
from qliff.noise import Depolarize

print(rate(surface(3).memory(rounds=3).noise(Depolarize(0.005)), seed=1))
```

`rate` is unbiased. Where the frame sampler holds the program, it samples shots by fault count:

1. A pilot, an eighth of the shots spread over the counts, shows where the failures are.
2. The rest are drawn with every site's odds of a fault tilted by one factor.
3. Each shot of count k weighs P(k) over Q(k), its count's chance untilted over tilted, computed exactly.

So no count is cut off. Where the pilot predicts no gain, or sees no failure, the rest is flat sampling. With no
failure at all, the standard error is the Wilson bound of none in `shots` shots.

## Read a signed rate

Under exact noise that is not Pauli, such as `AD`, shots carry signed weights, and so does the rate. One run can
land below 0.
Average raw rates, and clamp only to show them. `clamped(rate, stderr, z=1.96)` returns `(rate, lo, hi)`, clipped
into [0, 1]:

```python run
from qliff import rate
from qliff.codes import surface
from qliff.noise import AD, Depolarize
from qliff.sweep import clamped

exp = surface(3).memory(rounds=3).noise(Depolarize(0.001) + AD(20e-6))
for basis, (r, err) in rate(exp, shots=20_000, seed=1).items():
    print(basis, f"{r:.4f} +- {err:.4f}", [round(v, 4) for v in clamped(r, err)])
```

Clipping biases the mean up, by 67% on a memory whose shots weigh plus or minus 7.2. Never average clamped rates.
`wilson(k, n, z=1.96)`, also in `qliff.sweep`, gives the Wilson interval `(lo, hi)` of `k` failures in `n` shots.

## Sweep a noise rate

`qliff.sweep(experiment, noise_at, values, decoder=mwpm, shots=10_000, *, seed=None)` runs `rate` at
`experiment.noise(noise_at(value))` for each value. It returns `[(value, rate, standard error)]`, or a `Both` of
such lists. One seed serves every value, so neighbors share random numbers and their difference is sharper.

```python run
from qliff import sweep
from qliff.codes import surface
from qliff.noise import Depolarize

for d in (3, 5):
    exp = surface(d).memory(rounds=d)
    for p, r, err in sweep(exp, Depolarize, [0.002, 0.005, 0.01], seed=1)["Z"]:
        print(f"d={d} p={p} {r:.4f} +- {err:.4f}")
```

Below threshold the rate falls from d = 3 to d = 5. Above it, it rises.

## Reach rare failures

`qliff.rare(experiment, noise_at, ladder=None, *, decoder=mwpm, seed=None)` estimates a failure rate too small to
sample, by multilevel splitting in the noise rate (Bravyi and Vargo, PRA 88, 062308, 2013). It walks a ladder of
rates down from one high enough to sample:

```python run
from qliff import rare
from qliff.codes import surface
from qliff.noise import Depolarize

exp = surface(3).memory(rounds=3)
out = rare(exp, Depolarize, p_top=0.02, p_target=0.0005, levels=6,
            top_shots=10_000, samples=4000, burn=500, seed=1)
for basis, (r, rel, decodes) in out.items():
    print(basis, f"{r:.2e} +- {100 * rel:.0f}%", decodes, "decodes")
```

It returns `(rate, relative error, decodes)` at the last rate, or a `Both` of them. The settings:

- `ladder`: the rates, strictly descending. Or `p_top`, `p_target` and `levels=8` for a geometric one.
- `decoder`: `mwpm` by default, fixed at the DEM of the last rate.
- `top_shots=40_000`: the direct count at the top rate.
- `chains=64`, `burn=3000`, `samples=25_000`: the walks per level, the steps each takes before it counts, and the
  counted steps per level over all chains.

`noise_at(p)` must change rates only, never where the noise lands. `rare` refuses a ladder whose DEMs differ.
