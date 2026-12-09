# Build a detector error model

A detector error model (DEM) lists the faults of a noisy circuit as independent mechanisms. Mechanism `m` fires
with probability `p[m]` and flips the detectors `dets(m)` and the observables `obss(m)`. Decoders read a DEM as
their prior.

## Build a DEM

Call `dem()` on a noisy circuit. A code's memory is a `Both`, so its `dem()` is a `Both` of two DEMs:

```python run
from qliff.codes import repetition
from qliff.noise import Depolarize

exp = repetition(3).memory(rounds=2).noise(Depolarize(0.01))
dem = exp.dem()
print(dem)
for p, dets, obs in dem["Z"].mechanisms[:4]:
    print(f"{p:.5f}", dets, obs)
```

`circuit.dem()` calls `Dem.of(circuit)`. Shots carry the DEM of their circuit's noise as `shots.dem`.

## Read a DEM

A `Dem` holds flat arrays, and a few methods read them:

- `len(dem)`, `dem.num_detectors`, `dem.num_observables`: the sizes.
- `dem.p`: each mechanism's probability.
- `dem.dets(m)`, `dem.obss(m)`: what mechanism `m` flips.
- `dem.mechanisms`: a list of `(p, detectors, observables)`.
- `dem.check_matrix()`: `H` (detectors by mechanisms, `uint8`), the priors, and the observable matrix.
- `dem.weights(clip=0.0)`: each mechanism's ln((1 - p) / p).
- `dem.max_degree()`, `dem.is_graphlike()`: the most detectors one mechanism flips, and whether that is 2 or fewer.
- `dem.with_p(p)`: the same mechanisms at other probabilities, as a fit makes.

Mechanisms are sorted by their detectors, then their observables. So two DEMs of one circuit line up index for
index, whatever their rates.

## See how faults are priced

A noise site is a set of branches, each with its probability. `circuit.dem()` combines them by two rules:

- Within one site, the branches are disjoint: the probabilities of branches that flip the same bits add.
- Across sites, the causes are independent: p and q combine to p + q - 2pq.

Under noise with several branches a site, these prices differ from stim's by a relative O(p).

Here a qubit is read twice. `Readout(0.01, 0.03)` reads a 0 as 1 with 0.01, and a 1 as 0 with 0.03. A record
whose noiseless outcome is fixed takes the rate of that direction. A random one takes the mean:

```python run
from qliff import Circuit
from qliff.noise import Readout

for prep in ("0", "1", "+"):
    c = Circuit(1)
    if prep == "1":
        c.X(0)
    if prep == "+":
        c.H(0)
    c.M(0).M(0).detector(-1, -2)
    (p, dets, obs), = c.noise(Readout(0.01, 0.03)).dem().mechanisms
    print(prep, f"{p:.4f}")
```

The two reads are two sites: 0.0198 is 0.01 + 0.01 - 2(0.01)(0.01).

The rest follows the same idea:

- No noise is twirled. Damping and resets are priced exactly, by the state they meet in the noiseless circuit.
- Where an earlier fault changes that state, the shots it touches are priced at the other state. This is second
  order in the rates. Third order is dropped.
- A gate that fails ([`Off`](/api/noise#Off)) flips some detectors for sure, and makes others coins, uniformly.

Two things have no DEM, and `circuit.dem()` raises `Unsupported` on them:

- A rotation that is not a Clifford, such as `T` or `RX(q, 0.1)`. A half turn is a Pauli and is priced.
- A Clifford that is not a Pauli, run on the outcome of a record.

Decode a rotation with `coherent` ([decoders](/decoders#choose-a-decoder)), or ask for its Pauli twirl by name with
`noise.twirl()`. The twirled circuit and its DEM then say `twirled`.

## Re-price a DEM

`circuit.dem()` caches the structure of a DEM: what the ops and the shapes of the noise tables make, never the
rates. qliff keeps 64 structures. New rates on a known circuit only re-price the mechanisms:

```python run
from qliff.codes import surface
from qliff.noise import Depolarize

exp = surface(3).memory(rounds=3)
low = exp.noise(Depolarize(0.001)).dem()["Z"]
high = exp.noise(Depolarize(0.002)).dem()["Z"]
print(len(low) == len(high), (low.det == high.det).all())
print(low.p[:3])
print(high.p[:3])
```

On an Apple M4 Max, qliff 1.0, a surface d = 7 memory of 25 rounds with six noise pieces, both
bases, builds in 17 ms cold and re-prices in 0.64 ms ([speed](/speed)).

## Handle gauge detectors

A detector whose noiseless parity is a coin is a gauge detector. It comes from a check beside a gate that never
happens, or a detector that reads a Pauli outside the stabiliser group. `circuit.dem()` warns once and names it in
`dem.gauge`. No mechanism flips it.

```python run
import warnings
from qliff import Circuit

warnings.simplefilter("ignore")
c = Circuit(2)
c.H(0).X_ERROR(1, 0.1).M(0).M(1).detector(-2).detector(-1)
dem = c.dem()
print(dem, dem.gauge)
```

To keep only the detectors a circuit fixes, put them on with `qliff.forensics.detect(circuit)`.

A product of coins that stays put over noiseless runs is a check like any other. The DEM holds a basis of them,
each at its first coin: `dem.products` maps that coin to the coins it multiplies.

`dem.read(detectors)` turns shots' detection events into what the DEM reads: each product at its first coin, every
other coin as 0. The built-in decoders call it.

## Make a DEM graphlike

`dem.graphlike()` writes every mechanism as edges of at most two detectors. `mwpm`, `uf` and `correlated` decode
on it, and build it themselves. Each part names its parent in `origin` and carries its parent's probability.

```python run
from qliff.codes import surface
from qliff.noise import Depolarize

dem = surface(3).memory(rounds=2).noise(Depolarize(0.01)).dem()["Z"]
edges = dem.graphlike()
print(dem.max_degree(), len(dem), "mechanisms")
print(edges.max_degree(), len(edges), "parts of", len(set(edges.origin)))
```

How each mechanism is split:

- A circuit's DEM splits a fault along its X and Z parts where its site allows it, as stim's `decompose_errors`
  does.
- Any other mechanism of more than two detectors becomes its likeliest cover by edges the DEM keeps whole. Pairs
  are tried before single detectors.
- A mechanism of over 64 detectors, or one whose search passes 10,000 steps, is left out. A `UserWarning` counts
  the mechanisms left out.
- A DEM already split comes back as it is.

## Write stim's format

`dem.text()` writes stim's flat `error(p) D0 D1 L0` lines. A graphlike DEM writes each parent once, its parts
joined by `^`. `Dem.from_text(text)` reads a flat stim DEM, a vendor's for example:

```python run
from qliff import Dem

dem = Dem.from_text("""
error(0.01) D0 D1
error(0.02) D1 ^ D2 L0
error[leak](0.01) D0 D1
detector(1, 0) D2
""")
print(dem)
print(dem.text())
```

How `from_text` reads a DEM:

- It joins the parts of a `^` line into one mechanism, their bits XORed.
- It merges lines that flip the same bits as independent causes, p + q - 2pq.
- It reads a tag, `error[tag](p)`, and drops it. It drops coordinates, too.
- It refuses `repeat` and `shift_detectors`. Flatten such a DEM in stim first: `dem.flattened()`.

## Use the helpers

`qliff.dem` holds one function of a compiled circuit:

- `noiseless(program, runs)`: what a compiled program fixes without noise.

The reference is [qliff.dem](/api/dem).
