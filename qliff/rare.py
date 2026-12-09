"""
Rare events: failure rates too small to sample, by multilevel splitting in the noise rate (Bravyi and Vargo, PRA 88
062308, arXiv:1308.6270). The maps of one circuit at every rate line up mechanism for mechanism, so a rate's priors are
its `dem.p`.

**Example**

```python run
from qliff import rare
from qliff.codes import surface
from qliff.noise import Depolarize

c = surface(3).memory(2, basis="Z")
print(rare(c, Depolarize, [0.02, 0.01, 0.005], top_shots=1000, burn=10, samples=100, seed=1))
```
"""

from __future__ import annotations

import math

import numpy as np

from . import _abi
from ._seed import derive
from ._util import Check, matmul, see
from .both import Both
from .decoders import mwpm
from .shots import Shots
from .sweep import _each

__all__ = ["rare"]


def rare(experiment, noise_at, ladder=None, *, decoder=mwpm, seed: int | None = None, p_top: float | None = None,
         p_target: float | None = None, levels: int = 8, top_shots: int = 40_000, chains: int = 64, burn: int = 3_000,
         samples: int = 25_000):  # fmt: skip
    """
    Estimate the failure rate at the last rate of a ladder of noise rates: a direct count at the top rate, then
    Metropolis walks that carry the failures down the ladder one rate at a time. The decoder reads the last rate's map
    at every rate.

    **Parameters**

    - `experiment` (Circuit, or a both-bases experiment): the circuit, without noise. A
      both-bases experiment gives a `Both`, with its own seed stream per basis.
    - `noise_at` (callable): `noise_at(p)` returns the noise at rate p. It changes rates
      only, never where the noise lands.
    - `ladder` (list of float, or None, default None): the rates, at least two, strictly
      descending, each between 0 and 1. None makes a geometric ladder from `p_top`,
      `p_target` and `levels`.
    - `decoder` (callable, default `mwpm`): the decoder whose failures count.
    - `seed` (int or None, default None): the seed. None draws a fresh seed.
    - `p_top` (float or None, default None): the first rate of a geometric ladder.
    - `p_target` (float or None, default None): the last rate of a geometric ladder, the one you want.
    - `levels` (int, default 8): the number of rates of a geometric ladder.
    - `top_shots` (int, default 40000): the shots of the direct count at the top rate.
    - `chains` (int, default 64): the number of Metropolis walks per rate, at least 2.
    - `burn` (int, default 3000): the steps of each walk before it counts.
    - `samples` (int, default 25000): the counted steps per rate, over all walks.

    **Returns**

    `tuple[float, float, int]`: (failure rate, relative error, decodes), or a `Both` of them.

    **Raises**

    - `ValueError`: there is no ladder, it has one rate, or it does not descend strictly
      between 0 and 1. Also when `noise_at` moves the noise, or the top rate never fails in
      `top_shots` shots.

    **Example**

    ```python run
    from qliff import rare
    from qliff.codes import surface
    from qliff.noise import Depolarize

    c = surface(3).memory(2, basis="Z")
    rate, rel, decodes = rare(c, Depolarize, p_top=0.02, p_target=0.005, levels=3,
                              top_shots=1000, burn=10, samples=100, seed=1)
    print(f"{rate:.4f} {rel:.2f} {decodes}")
    ```
    """
    settings = dict(
        p_top=p_top, p_target=p_target, levels=levels, top_shots=top_shots, chains=chains, burn=burn, samples=samples
    )
    if isinstance(experiment, Both):
        return _each(rare, experiment, seed, noise_at, ladder, decoder=decoder, **settings)

    return _split(experiment, noise_at, ladder, decoder, seed, **settings)



def _split(circuit, noise_at, ladder, decoder, seed, *, p_top=None, p_target=None, levels: int = 8,
           top_shots: int = 40_000, chains: int = 64, burn: int = 3_000, samples: int = 25_000):  # fmt: skip
    """
    LER(p_L) = LER(p_0) prod_l R_l, R_l = E_l[w_{l+1}(E) / w_l(E)] over the decoder's
    failing set F, which does not depend on p because the decoder's map is fixed. Each
    R_l is the mean over `chains` independent Metropolis walks over F.
    """
    if ladder is None:
        if p_top is None or p_target is None:
            Check.fail("ladder", "be given, or p_top and p_target", ladder,
                       "Pass ladder=[0.02, 0.01, 0.005], or p_top=0.02 and p_target=0.001.")  # fmt: skip
        ladder = np.geomspace(p_top, p_target, int(levels))
    ladder = [float(p) for p in ladder]
    Check.at_least(len(ladder), "len(ladder)", 2, "Pass at least two rates.")
    if not all(a > b for a, b in zip(ladder, ladder[1:])) or not 0.0 < ladder[-1] < ladder[0] < 1.0:
        Check.fail(
            "ladder",
            "descend strictly between 0 and 1",
            ladder,
            "Pass the rates from high to low, as [0.02, 0.01, 0.005].",
        )
    top_shots = int(Check.at_least(top_shots, "top_shots", 1))
    chains = int(Check.at_least(chains, "chains", 2))
    burn = int(Check.at_least(burn, "burn", 0))
    steps = -(-int(Check.at_least(samples, "samples", 1)) // chains)

    noisy = [circuit.noise(noise_at(p)) for p in ladder]
    dems = [c.dem() for c in noisy]
    told = dems[-1]
    for p, d in zip(ladder, dems):
        same = len(d) == len(told) and all(
            np.array_equal(getattr(d, k), getattr(told, k)) for k in ("det_ptr", "det", "obs_ptr", "obs")
        )
        if not same:
            Check.fail(
                f"noise_at({p:g}).dem()", f"have the {len(told)} mechanisms of the map at the last rate, in the same places", len(d),
                "Change only the rates in noise_at, never where the noise lands." + see("decoders#reach-rare-failures"),
            )  # fmt: skip
    h, _p, ell = told.check_matrix()
    ht, lt = np.ascontiguousarray(h.T), np.ascontiguousarray(ell.T)

    def wrong(syn, obs):
        raw = {
            "records": b"",
            "weights": b"",
            "detectors": _abi.pack(syn).tobytes(),
            "observables": _abi.pack(obs).tobytes(),
        }

        return decoder(Shots._from_raw(noisy[-1], raw, len(syn)), prior=told).wrong

    rng = np.random.default_rng(derive(seed, "rare"))
    e = rng.random((top_shots, len(told))) < dems[0].p
    fails = np.flatnonzero(wrong(_flips(e, ht), _flips(e, lt)))
    if not len(fails):
        Check.fail("ladder[0]", f"fail at least once in {top_shots} shots", ladder[0],
                   f"Pass a higher first rate (p_top=), or more shots, as top_shots={10 * top_shots}.")  # fmt: skip

    ler = len(fails) / top_shots
    rel_sq = (1.0 - ler) / len(fails)
    e = e[rng.choice(fails, chains, replace=len(fails) < chains)].astype(np.uint8)
    decodes = top_shots
    for lo, hi in zip(dems, dems[1:]):
        ratio, err, e, used = _walk(lo.p, hi.p, e, ht, lt, wrong, burn, steps, rng)
        ler *= ratio
        rel_sq += (err / ratio) ** 2 if ratio > 0.0 else 0.0
        decodes += used

    return ler, math.sqrt(rel_sq), decodes


def _flips(e: np.ndarray, t: np.ndarray) -> np.ndarray:
    return (matmul(e.astype(np.float32), t.astype(np.float32)) % 2).astype(np.uint8)


def _walk(lo, hi, e, ht, lt, wrong, burn: int, steps: int, rng):
    """
    (R, stderr, final configurations, decodes) for R = LER(hi) / LER(lo): the mean of w_hi(E) / w_lo(E) along Metropolis
    walks at weight w_lo, one per row of `e`, kept inside the failing set. The stderr is the spread of the walks' means,
    which sees their autocorrelation without an IAT estimate.
    """
    chains, m = e.shape
    on = (lo > 0) & (hi > 0)  # a mechanism at p = 0 never fires
    a, b = np.where(on, lo, 0.5), np.where(on, hi, 0.5)
    # log w_hi/w_lo = sum log((1-hi)/(1-lo)) + sum_{E_i = 1} delta_i
    delta = np.where(on, np.log(b / a) - np.log1p(-b) + np.log1p(-a), 0.0)
    odds = np.where(on, a / (1.0 - a), 0.0)
    log_r = float(np.sum(np.log1p(-hi) - np.log1p(-lo))) + matmul(e, delta)
    syn, obs = _flips(e, ht), _flips(e, lt)
    rows = np.arange(chains)
    series = np.empty((steps, chains))
    used = 0
    for step in range(burn + steps):
        i = rng.integers(m, size=chains)
        cur = e[rows, i]
        accept = np.where(cur == 0, odds[i], 1.0 / np.maximum(odds[i], 1e-300))
        # the Metropolis coin first: only a move it lets through needs the decoder
        go = np.flatnonzero(rng.random(chains) < accept)
        if len(go):
            j = i[go]
            syn2, obs2 = syn[go] ^ ht[j], obs[go] ^ lt[j]
            stay = wrong(syn2, obs2)
            used += len(go)
            mv, j = go[stay], j[stay]
            log_r[mv] += np.where(e[mv, j] == 0, delta[j], -delta[j])
            e[mv, j] ^= 1
            syn[mv], obs[mv] = syn2[stay], obs2[stay]
        if step >= burn:
            series[step - burn] = log_r
    means = np.exp(series).mean(axis=0)

    return float(means.mean()), float(means.std(ddof=1)) / math.sqrt(chains), e, used
