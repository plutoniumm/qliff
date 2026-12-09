"""
Failure rates, and sweeps of them over a noise setting to find thresholds. On the frame path, `rate` samples a failure
rate by fault count.

**Example**

```python run
from qliff import sweep
from qliff.codes import surface
from qliff.noise import Depolarize

c = surface(3).memory(2, basis="Z")
for p, rate, err in sweep(c, Depolarize, [0.005, 0.01], shots=1000, seed=1):
    print(f"{p} {rate:.4f} {err:.4f}")
```
"""

from __future__ import annotations

import math

import numpy as np

from . import _abi, _core
from ._sample import tilted
from ._seed import derive
from ._util import Check, intp, matmul
from .both import Both
from .decoders import mwpm
from .expect import Z95, _product, _wilson_stderr, wilson

__all__ = ["rate", "sweep", "wilson", "clamped"]

PILOT = 8  # a pilot on an eighth of the shots finds where the failures are
SHARE = 0.1  # each fault count keeps a tenth of the shots flat sampling gives it
WIDE = 6.0  # the pilot looks up to mean + WIDE (sqrt(mean) + 1) faults
RARE = 1e-3  # a count below the commonest is dropped when its P(k) is under this share of the largest
ENOUGH = 20  # failures the pilot wants of a count
HEDGE = 0.25  # a count below the lowest seen failing gets this share of the next count's shots
GAIN = 2.0  # the pilot's design is used where it predicts this many times fewer shots than flat sampling
CHUNK = 1 << 18
EXCESS = 1 << 16  # untilted shots that measure the excess faults hidden chains fire


def _each(fn, experiment: Both, seed, *args, **kwargs) -> Both:
    return Both({
        basis: fn(side, *args, seed=None if seed is None else derive(seed, "basis", basis), **kwargs)
        for basis, side in experiment.items()
    })  # fmt: skip


def rate(experiment, decoder=mwpm, shots: int = 10_000, *, seed: int | None = None):
    """
    Estimate the failure rate of `decoder` on `experiment`, unbiased, with its standard error. Under signed noise one
    run can land below zero, so average the raw rates and use `clamped` only to show one.

    **Parameters**

    - `experiment` (Circuit, or a both-bases experiment): the circuit with its noise attached.
      A both-bases experiment gives a `Both`, with its own seed stream per basis.
    - `decoder` (callable, default `mwpm`): the decoder, any `qliff.decoders` one.
    - `shots` (int, default 10000): the number of shots the decoder sees.
    - `seed` (int or None, default None): the seed. None draws a fresh seed.

    **Returns**

    `tuple[float, float]`: (failure rate, standard error), or a `Both` of them. With no
    failure at all, the standard error is the Wilson bound of none in `shots` shots.

    **Raises**

    - `ValueError`: `shots` is below 1.

    **Example**

    ```python run
    from qliff import rate
    from qliff.codes import surface
    from qliff.noise import Depolarize

    c = surface(3).memory(2).noise(Depolarize(0.01))
    for basis, (r, err) in rate(c, shots=2000, seed=1).items():
        print(basis, f"{r:.4f} {err:.4f}")
    ```
    """
    if isinstance(experiment, Both):
        return _each(rate, experiment, seed, decoder, shots)

    shots = int(Check.at_least(shots, "shots", 1))
    try:
        law = _Law(experiment.program())
    except _core.Unsupported:
        law = None
    if law is None or not law.live:
        batch = experiment.sample(shots, seed=seed, records=False)

        return _flat(batch.weights, decoder(batch).wrong)

    if experiment.program().n_chains:
        law.excess = np.bincount(intp(tilted(experiment, EXCESS, derive(seed, "excess"), 1.0)[2]))
    seen, used = _pilot(experiment, decoder, law, shots // PILOT, seed)

    return _counted(experiment, decoder, law, law.design(seen), shots - used, seed)


class _Law:
    """
    A shot's fault count on the frame path: a sum of independent coins, `n` sites of rate
    `b` per rate row (`_core.frame_strata`). Every coin's odds times e^theta makes it
    Q(k) = P(k) e^(k theta) / Z(theta), Z(theta) = prod (1 - b + b e^theta)^n.
    """

    def __init__(self, program):
        b, n = _core.frame_strata(program)
        b, n = _abi.from_bytes(b, np.float64), _abi.from_bytes(n, np.uint32).astype(np.float64)
        on = (b > 0.0) & (n > 0)
        self.b, self.n = np.minimum(b[on], 1.0), n[on]
        self.mu = float(matmul(self.b, self.n))
        self.live = int(self.n.sum())
        self.excess = np.ones(1)

    def pk(self, top: int) -> np.ndarray:
        out = np.zeros(top + 1)
        got = _product([((1.0 - b, b), n) for b, n in zip(self.b, self.n)], top)
        out[: len(got)] = got

        return out

    def logz(self, theta) -> np.ndarray:
        th = np.atleast_1d(np.asarray(theta, dtype=np.float64))[:, None]

        return (self.n * np.log1p(self.b * np.expm1(th))).sum(axis=1)

    def theta(self, k):
        k = np.atleast_1d(np.asarray(k, dtype=np.float64))
        lo, hi = np.full(len(k), -60.0), np.full(len(k), 60.0)
        for _ in range(64):
            mid = (lo + hi) / 2
            e = np.exp(mid)[:, None]
            low = (self.n * self.b * e / (1.0 - self.b + self.b * e)).sum(axis=1) < k
            lo, hi = np.where(low, mid, lo), np.where(low, hi, mid)

        return (lo + hi) / 2

    def design(self, seen) -> np.ndarray:
        """
        g(k), the shots count k gets over those flat sampling gives it (sum P(k) g(k) = 1), for k = 0 .. top and a last
        entry for every count past it. SHARE goes everywhere and the rest by Neyman allocation P(k) sqrt(m(k)) on the
        pilot's second moments m(k) of w * wrong, counts below the first failing one hedged by HEDGE, and the design is
        1 everywhere (flat) unless it saves GAIN times the shots.
        """
        n, m1, m2 = seen
        top = len(n) - 1
        g = np.ones(top + 2)
        m = np.divide(m2, n, out=np.zeros(top + 1), where=n > 0)
        if len(self.excess) > 1:
            # count j - e fails about P(excess >= e) times as often as count j
            h = np.r_[self.excess, np.zeros(top + 1)][: top + 2] / self.excess.sum()
            nu = float(matmul(np.arange(len(self.excess)), self.excess)) / self.excess.sum()
            pois = np.exp(-nu) * nu ** np.arange(top + 2) / np.cumprod(np.r_[1.0, np.arange(1, top + 2)])
            tail = np.maximum(1.0 - np.cumsum(h), 1.0 - np.cumsum(pois))[:-1]  # tail[e - 1] = P(excess >= e)
            for j in np.flatnonzero(m):
                m[:j] = np.maximum(m[:j], tail[j - np.arange(j) - 1] * m[j])
        m = np.maximum.accumulate(m)
        if not m.any():
            return g

        pk = self.pk(top)
        w = pk * np.sqrt(m)
        first = int(np.flatnonzero(m)[0])
        for j in range(first - 1, -1, -1):
            if n[j] > 0:
                w[j] = max(w[j], w[first] * HEDGE ** (first - 1 - j))
        past = math.sqrt(m[-1]) * max(0.0, 1.0 - float(pk.sum()))
        total = float(w.sum()) + past
        g[:-1] = np.where(
            pk > 0, SHARE + (1.0 - SHARE) * np.divide(w, pk * total, out=np.zeros(top + 1), where=pk > 0), 0.0
        )
        g[-1] = SHARE + (1.0 - SHARE) * math.sqrt(m[-1]) / total
        # variance of one shot under each design: sum P(k) m(k) / g(k) - mu^2
        rest = max(0.0, 1.0 - float(pk.sum()))
        mu = float(matmul(pk, np.divide(m1, n, out=np.zeros(top + 1), where=n > 0)))
        flat = float(matmul(pk, m)) + rest * m[-1] - mu * mu
        ours = (
            float(matmul(pk, np.divide(m, g[:-1], out=np.zeros(top + 1), where=g[:-1] > 0)))
            + rest * m[-1] / g[-1]
            - mu * mu
        )

        return g if flat >= GAIN * max(ours, 1e-300) else np.ones(top + 2)


def _pilot(experiment, decoder, law: _Law, budget: int, seed):
    """
    -> ((shots, sum of w * wrong, sum of its square) per count 0 .. top, the decodes it used). Each count from mean +
    WIDE (sqrt(mean) + 1) down to the lowest whose P(k) is RARE of the largest is drawn at the tilt whose mean count it
    is and decoded until it has ENOUGH failures or its equal share of `budget`.
    """
    top = min(law.live, math.ceil(law.mu + WIDE * (math.sqrt(law.mu) + 1.0)))
    pk = law.pk(top)
    n, m1, m2 = np.zeros(top + 1), np.zeros(top + 1), np.zeros(top + 1)
    ks = [k for k in range(top, -1, -1) if pk[k] > 0.0 and (pk[k] >= RARE * pk.max() or k > pk.argmax())]
    left = budget
    thetas = np.clip(law.theta(np.clip(ks, 0.5, law.live - 0.5)), -60.0, 60.0)
    qs = np.exp(np.log(pk[ks]) + np.array(ks) * thetas - law.logz(thetas))
    for i, k in enumerate(ks):
        share, fails = left // (len(ks) - i), 0
        theta, q = float(thetas[i]), float(qs[i])
        draw = 0
        while n[k] < share and fails < ENOUGH:
            want = int(min(share - n[k], 256 << draw))
            shots, counts, _ = tilted(
                experiment, min(CHUNK, math.ceil(1.25 * want / q) + 64), derive(seed, "pilot", k, draw), math.exp(theta)
            )
            draw += 1
            batch = shots[np.flatnonzero(counts == k)[:want]]
            if not len(batch):
                continue

            y = batch.weights * decoder(batch).wrong
            n[k] += len(batch)
            m1[k] += float(y.sum())
            m2[k] += float(matmul(y, y))
            fails += int(np.count_nonzero(y))
        left -= int(n[k])

    return (n, m1, m2), budget - left


def _counted(experiment, decoder, law: _Law, g: np.ndarray, budget: int, seed):
    """
    The rate from `budget` decodes (in expectation) by design `g`, from G shots at the tilt e^theta (theta >= 0) that
    needs fewest. A shot of count k is decoded with chance a(k) = budget g(k) r(k) / G <= 1, r(k) = P(k) / Q(k) =
    Z(theta) e^(-k theta), and adds w * wrong / (budget g(k)).
    """
    top = len(g) - 2
    ks = np.arange(top + 2)
    with np.errstate(divide="ignore"):
        log_g = np.log(g)
    # past top + 1 the terms only fall, since r(k) falls with k for theta >= 0
    aim = min(top + 1.0, law.live - 0.5)
    reach = float(law.theta(aim)[0]) if aim > law.mu else 0.0
    grid = np.linspace(0.0, reach, 257)
    need = (log_g[None, :] + law.logz(grid)[:, None] - grid[:, None] * ks[None, :]).max(axis=1)
    theta = float(grid[need.argmin()])
    big = max(1, math.ceil(budget * math.exp(float(need.min()))))
    logz = float(law.logz(theta)[0])
    rng = np.random.default_rng(derive(seed, "thin"))
    total = square = mass = 0.0
    decoded = 0
    for c, at in enumerate(range(0, big, CHUNK)):
        m = min(CHUNK, big - at)
        shots, counts, _ = tilted(experiment, m, derive(seed, "counted", c), math.exp(theta))
        k = np.minimum(counts.astype(np.int64), top + 1)
        a = budget * g[k] * np.exp(logz - counts * theta) / big
        keep = np.flatnonzero(rng.random(m) < a)
        if not len(keep):
            continue

        batch = shots[keep]
        u = batch.weights * decoder(batch).wrong / (budget * g[k[keep]])
        total += float(u.sum())
        square += float(matmul(u, u))
        mass += float(np.abs(batch.weights).sum())
        decoded += len(keep)
    spread = math.sqrt(max(big * square - total * total, 0.0) / (big - 1)) if big > 1 else 0.0
    if square == 0.0:
        # no failure: the Wilson bound of none in `budget` shots, weighed by the smallest share
        spread = (mass / max(decoded, 1)) * _wilson_stderr(0, budget) / float(g[g > 0].min())

    return total, spread


def sweep(experiment, noise_at, values, decoder=mwpm, shots: int = 10_000, *, seed: int | None = None):
    """
    Estimate the failure rate at each value of a noise setting, with one seed for every value.

    One seed gives common random numbers, so the differences between values are less noisy
    than with a seed per value.

    **Parameters**

    - `experiment` (Circuit, or a both-bases experiment): the circuit, without noise. A
      both-bases experiment gives a `Both` of lists.
    - `noise_at` (callable): `noise_at(value)` returns the noise at that value, as `Depolarize` does.
    - `values` (iterable of float): the values to run.
    - `decoder` (callable, default `mwpm`): the decoder, any `qliff.decoders` one.
    - `shots` (int, default 10000): the number of shots per value.
    - `seed` (int or None, default None): the seed of every value's run. None draws a fresh
      seed for each value.

    **Returns**

    `list[tuple[float, float, float]]`: one (value, failure rate, standard error) per value,
    or a `Both` of such lists.

    **Raises**

    - `ValueError`: `shots` is below 1.

    **Example**

    ```python run
    from qliff import sweep
    from qliff.codes import surface
    from qliff.noise import Depolarize

    c = surface(3).memory(2, basis="Z")
    rows = sweep(c, Depolarize, [0.005, 0.01, 0.02], shots=1000, seed=1)
    print([(p, round(r, 4)) for p, r, _err in rows])
    ```
    """
    values = list(values)
    if isinstance(experiment, Both):
        return _each(sweep, experiment, seed, noise_at, values, decoder, shots)

    return [(v, *rate(experiment.noise(noise_at(v)), decoder, shots, seed=seed)) for v in values]


def clamped(rate: float, stderr: float = 0.0, z: float = Z95) -> tuple[float, float, float]:
    """
    Clip a signed rate and its interval of z standard errors into [0, 1], to show them. Clipping biases the mean up,
    so use it for display only.

    **Parameters**

    - `rate` (float): the signed estimate.
    - `stderr` (float, default 0.0): its standard error.
    - `z` (float, default `Z95`, 1.96): the half-width of the interval in standard errors.

    **Returns**

    `tuple[float, float, float]`: (rate, lo, hi), each clipped into [0, 1].

    **Example**

    ```python run
    from qliff.sweep import clamped

    print([round(v, 4) for v in clamped(-0.001, 0.002)])
    ```
    """
    lo, rate, hi = np.clip([rate - z * stderr, rate, rate + z * stderr], 0.0, 1.0)

    return float(rate), float(lo), float(hi)


def _flat(weights: np.ndarray, wrong: np.ndarray) -> tuple[float, float]:
    contrib = weights * wrong
    n = contrib.size
    spread = float(contrib.std(ddof=1)) / math.sqrt(n) if n > 1 else 0.0
    floor = float(np.abs(weights).mean()) * _wilson_stderr(int(wrong.sum()), n)

    return float(contrib.mean()), max(spread, floor)
