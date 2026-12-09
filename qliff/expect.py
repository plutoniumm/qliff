"""
Expectation values under any noise: the estimator behind `Circuit.expect`. It samples flat, or stratified by fault
count on the per-shot sampler, drawing fault sets in numpy and replaying them in the core.

**Example**

```python run
from qliff import Circuit
from qliff.noise import Depolarize

c = Circuit(2).H(0).CX(0, 1).noise(Depolarize(0.01))
print(c.expect("XX", seed=1))
```
"""

from __future__ import annotations

import math
import warnings
from types import SimpleNamespace

import numpy as np

from . import _abi, _core
from ._seed import derive
from ._util import Check, intp, see
from .errors import Unsupported
from .pauli import as_observable

Z95 = 1.959963984540054
"""
The two-sided 95% standard-normal quantile, 1.96 (float).
"""
K_NOISE = 2
"""
The op kind of a noise site in a compiled program (int).
"""


def expect(circuit, pauli, on=None, *, shots: int = 10_000, seed: int | None = None,
           stratify: bool | None = None, error: bool = False):  # fmt: skip
    """
    Estimate the expectation of a Pauli on the final state of `circuit`, unbiased under any noise.

    A stratified run warns (`RuntimeWarning`) when its shots miss strata that hold weight,
    since that is a bias no error bar shows.

    **Parameters**

    - `circuit` (Circuit): the circuit, with its noise attached.
    - `pauli` (PauliString or str): a Hermitian Pauli, as `"XX"` or `"-ZI"`.
    - `on` (int, list of int, or None, default None): the qubit of each letter of `pauli`.
      None puts the letters on qubits 0, 1, 2 and on.
    - `shots` (int, default 10000): the number of shots.
    - `seed` (int or None, default None): the seed. None draws a fresh seed.
    - `stratify` (bool or None, default None): True stratifies by fault count, False samples
      flat. None stratifies only when the noise has signed weights and no hidden chain sets its odds.
    - `error` (bool, default False): True returns the standard error too.

    **Returns**

    `float`: the estimate, or (estimate, standard error) when `error` is True.

    **Raises**

    - `ValueError`: `pauli` is not Hermitian or has a bad letter, `on` has not one qubit per
      letter, names a qubit twice or one outside the circuit, or `shots` is below 1.
    - `Unsupported`: `stratify=True` on noise whose odds a hidden chain sets.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.expect import expect
    from qliff.noise import Depolarize

    c = Circuit(2).H(0).CX(0, 1).noise(Depolarize(0.01))
    value, err = expect(c, "XX", shots=10000, seed=1, error=True)
    print(f"{value:.3f} {err:.3f}")
    ```
    """
    p = as_observable(pauli)
    n = circuit.num_qubits
    on = list(range(p.num_qubits)) if on is None else [int(q) for q in np.atleast_1d(on)]
    Check.count(on, p.num_qubits, "on", "Pass one qubit per letter of pauli.")
    Check.qubits(on, n, "on", "Pass qubits of this circuit.")
    if len(set(on)) != len(on):
        Check.fail("on", "name each qubit once", tuple(on), "Drop the repeated qubit.")
    shots = int(Check.at_least(shots, "shots", 1))
    px, pz = np.zeros(n, np.uint8), np.zeros(n, np.uint8)
    px[on], pz[on] = p.x, p.z
    value, err = 1.0, 0.0
    if (px | pz).any():
        program = circuit.program()
        st = None if stratify is False else _strata(program)
        if stratify is None:
            stratify = st.signed and not st.coupled
        if stratify and len(st.live):

            def score(raw, m):
                # the replay hands back weight * <P>, with <P> in {-1, 0, 1} and the weight a sign
                v = _abi.from_bytes(raw["values"], np.float64)

                return v * _abi.from_bytes(raw["weights"], np.float64) if raw["weights"] else v

            want = dict(records=False, detectors=False, observables=False, px=px.tobytes(), pz=pz.tobytes())
            value, err = _stratified(st, program, score, shots, seed, **want)
        else:
            value, err = _core.shot_estimate(program, px.tobytes(), pz.tobytes(), shots, derive(seed, "expect"))
    value = -value if p.phase == 2 else value

    return (float(value), float(err)) if error else float(value)


def _product(factors, top: int) -> np.ndarray:
    # prod_i (a_i + b_i x)^m_i over ((a_i, b_i), m_i), coefficients up to x^top
    out = np.ones(1)
    for ab, m in factors:
        base, m = np.asarray(ab, dtype=np.float64), int(m)
        while m:
            if m & 1:
                out = np.convolve(out, base)[: top + 1]
            m >>= 1
            if m:
                base = np.convolve(base, base)[: top + 1]

    return out


def _strata(program) -> SimpleNamespace:
    """
    The program's noise sites by fault count: each site's table and fault probability phi = sum |fault w| / gamma, P(k),
    the signed stratum masses (the coefficients of prod (identity w + summed fault w x)) and Gamma. Also whether any
    site is signed, and whether any is coupled to a hidden chain.
    """
    a = program.arrays()
    ops = _abi.from_bytes(a["ops"], np.uint32, (-1, 4))
    table = ops[(ops[:, 0] & 0xFF) == K_NOISE, 3].astype(np.int64)
    ptr = _abi.from_bytes(a["table_ptr"], np.uint32).astype(np.int64)
    w = _abi.from_bytes(a["branch_w"], np.float32).astype(np.float64)
    nt = max(len(ptr) - 1, 0)
    tb = np.repeat(np.arange(nt), intp(np.diff(ptr)))
    fsum = np.bincount(intp(tb), weights=w, minlength=nt)
    fabs = np.bincount(intp(tb), weights=np.abs(w), minlength=nt)
    ident = 1.0 - fsum
    gam = np.abs(ident) + fabs
    phi_t = np.divide(fabs, gam, out=np.zeros(nt), where=gam > 0)
    neg = (ident < 0) | (np.bincount(intp(tb), weights=(w < 0).astype(np.float64), minlength=nt) > 0)
    phi = phi_t[table]
    live = np.flatnonzero(phi > 0)
    frac = np.divide(np.abs(w), fabs[tb], out=np.zeros(len(w)), where=fabs[tb] > 0)
    key = np.cumsum(frac)
    edge = np.concatenate([[0.0], key])
    mu = float(phi.sum())
    # P(k) stops at mu + 10 sqrt(mu) + 10 faults, far past what a shot budget resolves
    top = min(len(live), int(mu + 10.0 * math.sqrt(mu) + 10.0))
    used, count = np.unique(table[live], return_counts=True)

    return SimpleNamespace(
        table=table,
        phi=phi,
        live=live,
        ptr=ptr,
        key=key,
        base=edge[ptr[:-1]],
        tot=edge[ptr[1:]] - edge[ptr[:-1]],
        pk=_product([((1.0 - phi_t[t], phi_t[t]), c) for t, c in zip(used, count)], top),
        mass=_product([((ident[t], fsum[t]), c) for t, c in zip(used, count)], top),
        gamma=float(np.prod(gam[table])),
        signed=bool(neg[table].any()),
        coupled=bool(_abi.from_bytes(a["site_mod"], np.uint32).any()),
    )


def _draw(st, ks: np.ndarray, rng: np.random.Generator):
    """
    One fault set per shot with exactly ks[j] faulty sites, by the sequential conditional draw over all shots at once,
    each faulty site's branch drawn by |w|. Returns the (fault_ptr, faults) of `shot_replay`.
    """
    live, phi = st.live, st.phi[st.live]
    top = int(ks.max(initial=0))
    # suf[r, j] = P(live sites r.. give exactly j faults)
    suf = np.zeros((len(live) + 1, top + 1))
    suf[-1, 0] = 1.0
    for r in range(len(live) - 1, -1, -1):
        suf[r] = (1.0 - phi[r]) * suf[r + 1]
        suf[r, 1:] += phi[r] * suf[r + 1, :-1]
    need = ks.astype(np.int64)
    act = np.flatnonzero(need > 0)
    shot, site = [np.zeros(0, np.int64)], [np.zeros(0, np.int64)]
    for r in range(len(live)):
        if not len(act):
            break
        nd = need[act]
        hit = act[rng.random(len(act)) * suf[r, nd] < phi[r] * suf[r + 1, nd - 1]]
        if len(hit):
            shot.append(hit)
            site.append(np.full(len(hit), live[r]))
            need[hit] -= 1
            act = act[need[act] > 0]
    shot, site = np.concatenate(shot), np.concatenate(site)
    order = np.argsort(shot, kind="stable")
    shot, site = shot[order], site[order]
    t = st.table[site]
    b = np.searchsorted(st.key, st.base[t] + rng.random(len(t)) * st.tot[t], side="right")
    b = np.clip(b, st.ptr[t], st.ptr[t + 1] - 1) - st.ptr[t]
    ptr = np.concatenate([[0], np.cumsum(np.bincount(intp(shot), minlength=len(ks)))])

    return ptr, np.stack([site, b], axis=1)


def neyman_counts(masses: dict, sigmas: dict | None, shots: int) -> dict:
    """
    Split a shot budget over strata by Neyman allocation, in proportion to masses[k] * sigmas[k], each stratum getting
    at least 2 shots while the budget lasts. Pass P(k) as the masses, since the signed stratum mass starves the high-k
    strata.

    **Parameters**

    - `masses` (dict {k: float}): each stratum's probability P(k).
    - `sigmas` (dict {k: float}, or None): each stratum's standard deviation. A stratum not
      listed, or with sigma 0, uses 1. None uses 1 for every stratum.
    - `shots` (int): the budget.

    **Returns**

    `dict`: {k: shots} for the strata that got shots, adding up to at most `shots`.

    **Example**

    ```python run
    from qliff.expect import neyman_counts

    print(neyman_counts({0: 0.9, 1: 0.09, 2: 0.01}, None, 100))
    ```
    """
    sigmas = sigmas or {}
    weight = {k: m * (sigmas.get(k) or 1.0) for k, m in masses.items()}
    counts = {}
    for k in sorted(weight, key=weight.get, reverse=True):
        if shots < 2:
            break

        counts[k] = 2
        shots -= 2

    total = sum(weight[k] for k in counts)
    for k in counts:
        counts[k] += int(shots * weight[k] / total) if total > 0.0 else 0

    return counts


def _run(st, program, counts: dict, seed: int, score, want: dict):
    keys = sorted(counts)
    ks = np.repeat(np.array(keys, dtype=np.int64), intp([counts[k] for k in keys]))
    if not len(ks):
        return np.zeros(0), ks, np.zeros(0)

    ptr, faults = _draw(st, ks, np.random.default_rng(seed))
    raw = _core.shot_replay(
        program, _abi.to_bytes(ptr, np.uint64), _abi.to_bytes(faults, np.uint32), derive(seed, "replay"), **want
    )  # fmt: skip
    signs = _abi.from_bytes(raw["weights"], np.float64) if raw["weights"] else np.ones(len(ks))

    return signs, ks, np.asarray(score(raw, len(ks)), dtype=np.float64)


def _stratified(st, program, score, shots: int, seed, **want):
    """
    sum_k Gamma P(k) E[s v | k], from a pilot on a quarter of the shots by P(k) and the rest by Neyman P(k) * sd_k. Each
    shot is scored by `score(raw, shots)`, and the result is (value, stderr) with the control variate on the signs.
    """
    if st.coupled:
        raise Unsupported(
            "stratify=True cannot run noise whose odds a hidden chain sets (Level, Coupler, "
            "a dying qubit), since a fault count does not set the odds there. Pass stratify=False."
            + see("observables#estimate-under-noise")
        )

    live = {k: p for k, p in enumerate(st.pk.tolist()) if p > 0.0}
    out = _run(st, program, neyman_counts(live, None, max(1, shots // 4)), derive(seed, "strata", 0), score, want)
    rest = shots - len(out[1])
    if rest > 0:
        sigma = _pilot_sigma(*out)
        more = _run(st, program, neyman_counts(live, sigma, rest), derive(seed, "strata", 1), score, want)
        out = tuple(np.concatenate(pair) for pair in zip(out, more))
    signs, strata, values = out
    total = float(np.abs(st.mass).sum())
    lost = (total - float(np.abs(st.mass[np.unique(strata)]).sum())) / total
    if lost > 1e-3:
        warnings.warn(
            f"the stratified estimate misses {lost:.1%} of the quasi-probability mass, in strata "
            f"no shot reached with shots={shots}. That is a bias, not noise. Pass more shots.",
            RuntimeWarning,
            stacklevel=3,
        )

    return _combine(st.pk, st.mass, st.gamma, signs, strata, values)


def wilson(k, n, z: float = Z95):
    """
    Return the Wilson score interval (lo, hi) for k failures in n shots, elementwise on arrays. Unlike the normal
    interval, it keeps a width above zero at k = 0.

    **Parameters**

    - `k` (int, float or array): the failures.
    - `n` (int, float or array): the shots. Where n is 0 or less, the interval is (0, 1).
    - `z` (float, default `Z95`, 1.96): the half-width in standard deviations.

    **Returns**

    `tuple`: (lo, hi), each a float, or an array for array input.

    **Example**

    ```python run
    from qliff.expect import wilson

    lo, hi = wilson(0, 1000)
    print(f"{lo:.4f} {hi:.4f}")
    ```
    """
    k = np.asarray(k, dtype=np.float64)
    n = np.asarray(n, dtype=np.float64)
    m = np.where(n > 0, n, 1.0)
    p = k / m
    t = z * z / m
    center = (p + t / 2.0) / (1.0 + t)
    half = np.sqrt(t * p * (1.0 - p) + t * t / 4.0) / (1.0 + t)
    lo = np.where(n > 0, np.maximum(center - half, 0.0), 0.0)
    hi = np.where(n > 0, np.minimum(center + half, 1.0), 1.0)

    return lo[()], hi[()]


def _wilson_stderr(k, n) -> float:
    # half the 95% Wilson width in sigmas: ~sqrt(p(1-p)/n), positive at k = 0
    lo, hi = wilson(k, n)

    return float(hi - lo) / (2.0 * Z95)


def _loo_beta(sv: np.ndarray, s: np.ndarray) -> np.ndarray:
    """
    Leave-one-out control-variate coefficient beta_i = Cov(s*v, s) / Var(s) over every
    shot but i, so beta_i never biases shot i.
    """
    n = s.size
    if n < 3:
        return np.zeros(n)

    m1 = (s.sum() - s) / (n - 1)
    m2 = ((s * s).sum() - s * s) / (n - 1)
    msv = (sv.sum() - sv) / (n - 1)
    mw = ((sv * s).sum() - sv * s) / (n - 1)
    cov = mw - msv * m1
    var = m2 - m1 * m1

    return np.where(var > 1e-12, cov / np.where(var > 1e-12, var, 1.0), 0.0)


def _cv_stratum(coef: float, r_k: float, s: np.ndarray, v: np.ndarray) -> tuple[float, float]:
    """
    One stratum's (contribution, variance): coef * mean(y), y = s*v - beta * (s - r_k).
    E[s] = r_k exactly, so E[y] = E[s*v] for any beta: unbiased, no denominator.
    """
    sv = s * v
    y = sv - _loo_beta(sv, s) * (s - r_k)
    n = s.size
    variance = coef**2 * float(y.var(ddof=1)) / n if n > 1 else 0.0

    return coef * float(y.mean()), variance


def _pilot_sigma(signs: np.ndarray, strata: np.ndarray, values: np.ndarray) -> dict:
    # per-stratum sd of s*v, floored at one pseudo-failure so no stratum is starved
    sigma = {}
    for k in np.unique(strata).tolist():
        flat = signs[strata == k] * values[strata == k]
        sigma[k] = math.sqrt(max(float(flat.var()), 1.0 / max(flat.size, 2) ** 2))

    return sigma


def _combine(pk, mass, gamma: float, signs, strata, values) -> tuple[float, float]:
    """
    sum_k coef_k * mean(y_k), with coef_k = Gamma * P(k) the |weight| of a stratum-k shot and r_k = mass_k / coef_k =
    E[s], stratum variances adding. A stratum whose shots all read 0 adds the Wilson bound of none past the first k > 0
    stratum that reads anything, and when none does, the floor is that bound where one would weigh most.
    """
    value = 0.0
    variance = 0.0
    floor = 0.0
    read = np.unique(strata[(strata > 0) & (values != 0)])
    first = int(read[0]) if len(read) else None
    for k in np.unique(strata).tolist():
        coef = gamma * pk[k]
        if coef == 0.0:
            continue

        pick = strata == k
        part, var_k = _cv_stratum(coef, mass[k] / coef, signs[pick], values[pick])
        if k > 0:
            bound = coef * _wilson_stderr(0, pick.sum())
            floor = max(floor, bound)
            if first is not None and k > first and not values[pick].any():
                var_k = max(var_k, bound**2)

        value += part
        variance += var_k
    if first is None:
        variance = max(variance, floor**2)

    return value, math.sqrt(variance)
