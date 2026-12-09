"""
Damping pieces `AD` and `GAD`. Exact damping is the signed mix of `channel.GeneralizedDamping` over I, Z and the resets
to |0> and |1>, and `positive()` resets for real and over-dephases a little.
"""

from __future__ import annotations

import numpy as np

from .._util import Check
from .base import OP_RESET, Out, Piece, Schedule, per_qubit

_X, _Z = 3, 5
# the non-identity branches: Z (signed), reset to |0>, reset to |1>
_BRANCHES = (((_Z, 0),), ((OP_RESET, 0),), ((OP_RESET, 0), (_X, 0)))


def places(piece: Piece, s: Schedule):
    """
    The one-qubit places of `piece` (`Piece.places`).
    """
    return piece.places(s)


def put(out: Out, at, a, b, ops, w, twirl, after: bool) -> None:
    """
    One `out.faults` block. Sites whose weights are all 0, and branches that are 0 at
    every site, are left out: a piece at rate 0 writes nothing.
    """
    live = (w != 0.0).any(axis=1)
    if not live.any():
        return

    w = w[live]
    cols = (w != 0.0).any(axis=0)
    out.faults(
        at[live],
        a[live],
        None if b is None else b[live],
        ops=tuple(o for o, k in zip(ops, cols) if k),
        weights=w[:, cols],
        after=after,
        twirl=None if twirl is None else twirl[live],
    )


def damp(out: Out, at, q, gamma, p, exact: bool, after: bool, dephase=None) -> None:
    """
    Damping of strength `gamma`, a share `p` of it toward |0>, at k one-qubit sites:
    `channel.GeneralizedDamping.from_gamma(gamma, p)` array-wise, or its positive form. `dephase` is (the Z weight, the
    twirl's Z) when dephasing rides in the same channel.
    """
    both = np.concatenate([gamma, p])
    bad = both[~((both >= 0.0) & (both <= 1.0))]
    if len(bad):
        Check.fail(
            "GAD(gamma, p)",
            "be probabilities from 0 to 1",
            float(bad[0]),
            "Pass gamma and p from 0 to 1, as GAD(0.01, 1.0).",
        )
    lam = np.sqrt(1.0 - gamma)
    down, up, x = gamma * p, gamma * (1.0 - p), gamma / 4.0
    # (mu - lam) / 2 and (1 + mu - 2 lam) / 4 with mu = lam^2, free of cancellation
    z, tz = (-lam * gamma / (2.0 * (1.0 + lam)), (gamma / (1.0 + lam)) ** 2 / 4.0) if dephase is None else dephase
    if not exact:
        z = np.maximum(z, 0.0)
        tz = x + z
    put(out, at, q, None, _BRANCHES, np.stack([z, down, up], axis=1), np.stack([x, x, tz], axis=1), after)


def _inverse(t):
    with np.errstate(divide="ignore"):
        r = 1.0 / np.asarray(t, dtype=np.float64)

    return float(r) if r.ndim == 0 else r


class AD(Piece):
    """
    Amplitude damping (T1) over idle time and gate time, with pure dephasing when `tphi` is given.

    Over a wait or gate of `dt` seconds a qubit in |1> decays to |0> with chance `1 - exp(-dt / t1)`, and with `tphi`
    T1 and T2 act as one exact channel, where `1 / T2 = 1 / (2 T1) + 1 / Tphi`.

    **Parameters**

    - `t1` (float, or array by device qubit, seconds): the T1 time.
    - `tphi` (float, array by device qubit, or None, default None, seconds): the pure-dephasing
      time Tphi. `float("inf")` is no pure dephasing. None is plain damping, T2 = 2 T1.
    - `exact` (bool, default True): keep the channel exact. Exact damping gives shots signed
      weights (`signed`), except with `tphi` on a qubit with T2 at most T1. False is
      `positive()`: T1 as a real reset, plain shots that dephase a little too fast.

    **Raises**

    - `ValueError`: `t1` or `tphi` is 0 or less, when the circuit compiles.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.noise import AD

    c = Circuit(1).X(0).tick(50e-6).M(0)
    counts = c.noise(AD(100e-6)).sample(1000, seed=1).counts()
    print({k: round(v) for k, v in counts.items()})
    ```
    """

    events = ("idle", "gate")
    """Where it lands unless re-aimed: idle time and gates."""

    def __init__(self, t1, tphi=None, *, exact: bool = True):
        super().__init__(t1=t1, tphi=tphi, exact=exact)

    @property
    def rates(self) -> tuple:
        """
        The names of the rates `vary` and a fit move: `("t1",)`, or `("t1", "tphi")` once `tphi` is given.
        """
        return ("t1",) if self.params["tphi"] is None else ("t1", "tphi")

    @property
    def signed(self):
        """
        Whether its shots carry signed weights (bool, or array of bool by device qubit with `tphi`).
        """
        exact = bool(self.exact) and not self.twirled
        if self.tphi is None:
            return exact

        return exact & (np.asarray(self.tphi, dtype=np.float64) > 2.0 * np.asarray(self.t1, dtype=np.float64))

    def positive(self) -> AD:
        """
        Make the copy with plain shots, T1 as a real reset (see `Piece.positive`).
        """
        return self.set(exact=False)

    def vary(self, rel: float, seed=None) -> AD:
        """
        Make a copy with its rates up to `rel` off (see `Piece.vary`): the rates `1 / t1` and `1 / tphi` move.
        """
        rate = Piece.vary(self.set(**{k: _inverse(self.params[k]) for k in self.rates}), rel, seed)

        return self.set(**{k: _inverse(rate.params[k]) for k in self.rates})

    def lower(self, s: Schedule, out: Out) -> None:
        """
        Write this piece's faults into `out` (see `Piece.lower`).
        """
        for at, q, after, dt in places(self, s):
            t1 = per_qubit(self.t1, q, s)
            if not (t1 > 0.0).all():
                Check.fail("AD(t1)", "be more than 0 seconds", float(t1.min()), "Pass t1 in seconds, as AD(100e-6).")
            dephase = None
            if self.tphi is not None:
                tphi = per_qubit(self.tphi, q, s)
                if not (tphi > 0.0).all():
                    Check.fail(
                        "AD(tphi=...)",
                        "be more than 0 seconds",
                        float(tphi.min()),
                        "Pass tphi in seconds, or float('inf') for no pure dephasing.",
                    )
                # rho -> (1 - g - z) rho + g |0><0| tr(rho) + z Z rho Z with g = 1 - mu and z = (mu - lam) / 2 = -mu
                # expm1(-dt (1 / T2 - 1 / T1)) / 2, signed only where T2 > T1. The twirl's Z, (1 + mu - 2 lam) / 4, is
                # (1 - lam0)^2 / 4 plus lam0 times the dephasing flip, lam0 = exp(-dt / (2 T1)).
                half = -np.expm1(-dt / (2.0 * t1))
                z = -np.exp(-dt / t1) * np.expm1(-dt * (1.0 / tphi - 0.5 / t1)) / 2.0
                dephase = z, half**2 / 4.0 - (1.0 - half) * np.expm1(-dt / tphi) / 2.0
            damp(out, at, q, -np.expm1(-dt / t1), np.ones(len(q)), self.exact, after, dephase)


class GAD(Piece):
    """
    Generalized amplitude damping after every gate, on each of its qubits.

    It follows Nielsen and Chuang: `gamma` is the damping strength and `p` the share of it
    that goes toward |0>, so `p = 1` is plain amplitude damping.

    **Parameters**

    - `gamma` (float, or array by device qubit): the damping strength per gate, from 0 to 1.
    - `p` (float, or array by device qubit, default 1.0): the share toward |0>, from 0 to 1.
    - `exact` (bool, default True): keep the channel exact, with signed shot weights
      (`signed`). False is `positive()`: real resets, plain shots that dephase a little too fast.

    **Raises**

    - `ValueError`: `gamma` or `p` is outside 0 to 1, when the circuit compiles.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.noise import GAD

    c = Circuit(1).X(0).M(0)
    counts = c.noise(GAD(0.2)).sample(1000, seed=1).counts()
    print({k: round(v) for k, v in counts.items()})
    ```
    """

    rates = ("gamma",)
    """The rate `vary` and a fit move: `gamma`."""

    def __init__(self, gamma, p=1.0, *, exact: bool = True):
        super().__init__(gamma=gamma, p=p, exact=exact)

    @property
    def signed(self) -> bool:
        """
        Whether its shots carry signed weights (bool): True when `exact` and not twirled.
        """
        return bool(self.exact) and not self.twirled

    def positive(self) -> GAD:
        """
        Make the copy with plain shots, damping as real resets (see `Piece.positive`).
        """
        return self.set(exact=False)

    def lower(self, s: Schedule, out: Out) -> None:
        """
        Write this piece's faults into `out` (see `Piece.lower`).
        """
        for at, q, after, _dt in places(self, s):
            damp(out, at, q, per_qubit(self.gamma, q, s), per_qubit(self.p, q, s), self.exact, after)
