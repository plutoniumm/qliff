# Run error-correction examples

Each recipe below runs on its own. The guides behind them: [build a code](/codes),
[build a detector error model](/dem) and [decode shots](/decoders).

## Sample a repetition code

Sample a distance-5 repetition-code memory in both bases. Read the detection events and the observables:

```python run
from qliff.codes import repetition
from qliff.noise import Depolarize

shots = repetition(5).memory(rounds=5).noise(Depolarize(0.01)).sample(10_000, seed=1)
for basis, s in shots.items():
    print(basis, s.detectors.shape, f"detectors fire {s.detectors.mean():.3f}",
          f"observable flips {s.observables.mean():.3f}")
```

The repetition code has only Z checks, so no detector sees a Z flip. Its X observable flips far more often.

## Compare decoders on one batch

Decode one batch of a surface-code memory with four decoders:

```python run
from qliff.codes import surface
from qliff.decoders import correlated, mwpm, tesseract, uf
from qliff.noise import Depolarize

shots = surface(5).memory(rounds=5).noise(Depolarize(0.005)).sample(10_000, seed=1)
for decoder in (uf, mwpm, correlated, tesseract):
    print(decoder, decoder(shots).fails)
```

Depolarizing noise makes Y errors, which flip X and Z checks together. `correlated` and `tesseract` read that, and
fail less often than `uf` and `mwpm`.

## Decode XZZX under SI1000 noise

Run the XZZX surface code under superconducting-inspired noise:

```python run
from qliff.codes import surface
from qliff.decoders import correlated, mwpm
from qliff.noise import SI1000

exp = surface(5).deform("H", on="odd").memory(rounds=5)
shots = exp.noise(SI1000(1e-3)).sample(4096, seed=1)
print(mwpm(shots).fails)
print(correlated(shots).fails)
```

## Train on varied chips

A learning decoder trains best on shots from chips that differ from the noise it is told. `vary(0.5, seed=)` draws
a nearby chip, every rate up to 50% off. Decode with the told DEM as `prior=`:

```python run
from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import SI1000

exp = surface(5).memory(rounds=5)
told = SI1000(1e-3)
prior = exp.noise(told).dem()
for step in range(3):
    batch = exp.noise(told.vary(0.5, seed=step)).sample(1024, seed=step)
    print(step, batch["Z"].detectors.shape, mwpm(batch, prior=prior).rate)
```

Each basis's `detectors` and `observables` are the training pairs. Here `mwpm` with the told prior stands in for
the model.

## Export a DEM to PyMatching

Write the graphlike DEM in stim's format, and decode it with PyMatching:

```python run nolive
import pymatching
import stim
from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import Depolarize

z = surface(3).memory(rounds=3, basis="Z").noise(Depolarize(0.005))
shots = z.sample(10_000, seed=1)
model = stim.DetectorErrorModel(z.dem().graphlike().text())
predicted = pymatching.Matching.from_detector_error_model(model).decode_batch(shots.detectors)
print(int((predicted != shots.observables).any(axis=1).sum()))
print(mwpm(shots).fails)
```

The two matchings agree on this batch.

## Find a threshold

Sweep the noise rate at two distances, in both bases, and plot the logical error rate:

```python run nolive
import matplotlib.pyplot as plt
from qliff import sweep
from qliff.codes import surface
from qliff.noise import Depolarize

rates = [0.002, 0.004, 0.006, 0.008, 0.01]
fig, ax = plt.subplots(figsize=(5, 3.5))
for d, line in ((3, "-"), (5, "--")):
    out = sweep(surface(d).memory(rounds=d), Depolarize, rates, seed=1)
    for basis, fill in (("X", "white"), ("Z", "black")):
        p, r, err = zip(*out[basis])
        ax.errorbar(p, r, yerr=err, fmt="o" + line, color="black", mfc=fill, capsize=3, label=f"d = {d}, {basis}")
ax.set_xlabel("depolarizing rate p per gate")
ax.set_ylabel("logical error rate per shot")
ax.set_yscale("log")
ax.legend()
fig.tight_layout()
fig.savefig("threshold.png", dpi=120)
```

The d = 3 and d = 5 curves cross near p = 0.006: below it, the bigger code fails less often. Each shot runs d
rounds. Error bars are one standard error.

## Estimate a rate past sampling

Multilevel splitting reaches a rate too small to sample directly:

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

About 13,000 decodes give each rate to within about 15%. Flat sampling at that budget would see about one failure.
