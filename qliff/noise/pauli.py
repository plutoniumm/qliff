"""
Pauli pieces: `Depolarize`, `Pauli`, `Flipped` and `Dephase`, and the `SI1000` model.
"""

from __future__ import annotations

from functools import lru_cache
from itertools import product

import numpy as np

from .._abi import NONE
from .._util import Check, matmul, see
from .base import Out, Piece, Schedule, _rng, per_pair, per_qubit, starts
from .channel import _PAULI2, bias_split

_OP = {"X": 3, "Y": 4, "Z": 5}
_LABELS1 = ("X", "Y", "Z")


@lru_cache(maxsize=None)
def _flips(labels: tuple) -> np.ndarray:
    # (P, label): 1 where the error `label` flips a reading of the Pauli P, every P of that width
    def anti(p, q):
        return sum(x != "I" and y != "I" and x != y for x, y in zip(p, q)) % 2

    ps = [p for p in product("IXYZ", repeat=len(labels[0])) if set(p) != {"I"}]

    return np.array([[anti(p, q) for q in labels] for p in ps], dtype=np.float64)


def _coin(labels, w, what: str) -> None:
    # no reading flipped more often than a coin (as a readout's p01 + p10 <= 1), so fully random is the top
    flipped = matmul(np.asarray(w), _flips(tuple(labels)).T)
    if len(w) and (flipped > 0.5 + 1e-9).any():
        Check.fail(what, "flip each reading at most as often as a coin, half the time", float(np.max(flipped)),
                   "Lower it to fully random or less: Depolarize(p=0.75), Depolarize(0, p2=0.9375) or Pauli(x=0.5)." + see("noise#add-gate-errors"))  # fmt: skip


def _put(out: Out, at, a, b, labels, w, after: bool, s: Schedule | None = None, sure: bool = False) -> None:
    w = np.asarray(w, dtype=np.float64).reshape(len(at), len(labels))
    if (w < 0).any() or (w.sum(axis=1) > 1.0 + 1e-9).any():
        Check.fail(f"{type(out.piece).__name__} rates", "be 0 or more and sum to 1 or less at each place",
                   float(w.min()) if (w < 0).any() else float(w.sum(axis=1).max()), "Pass smaller rates.")  # fmt: skip
    known = np.zeros(len(at), dtype=bool)
    if s is not None and not after:
        rows, qs = starts(s)
        known = np.isin(np.asarray(at) * s.num_qubits + a, rows * s.num_qubits + qs)
    if not sure:
        _coin(labels, w[~known], f"{type(out.piece).__name__} rates")
    live = w.sum(axis=1) > 0
    if not live.any():
        return

    w = w[live]
    cols = w.any(axis=0)
    ops = tuple(tuple((_OP[c], i) for i, c in enumerate(label) if c != "I") for label, k in zip(labels, cols) if k)
    out.faults(at[live], a[live], None if b is None else b[live], ops=ops, weights=w[:, cols], after=after)


def _one(piece: Piece, s: Schedule, only1: bool):
    return piece.places(s, only1)


def _pairs(piece: Piece, s: Schedule) -> np.ndarray:
    rows = piece.pick(s, "gate")
    rows = rows[s.b[rows] != NONE]
    if piece.where.qubits is not None:
        rows = rows[np.isin(s.a[rows], piece.where.qubits) & np.isin(s.b[rows], piece.where.qubits)]

    return rows


class Depolarize(Piece):
    """
    Depolarizing noise after each gate, or on each qubit where it is re-aimed: a random Pauli error with chance `p` or
    `p2`.

    X, Y and Z each happen with chance `p / 3` after a one-qubit gate, and each of the 15 two-qubit Paulis with chance
    `p2 / 15` after a two-qubit gate.

    **Parameters**

    - `p` (float, or array by device qubit): the error chance after a one-qubit gate.
    - `p2` (float, dict {(a, b): float}, array (n, n), or None, default None): the error
      chance after a two-qubit gate, by device pair in either order. None uses `p`, which
      must then be one number.

    **Raises**

    - `ValueError`: `p2` is None while `p` is per qubit.
    - `ValueError`: a rate is past fully random: `p` over 0.75 or `p2` over 0.9375.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.noise import Depolarize

    c = Circuit(2).H(0).CX(0, 1).M(0, 1)
    print(c.noise(Depolarize(0.01)).sample(1000, seed=1).counts())
    ```
    """

    def __init__(self, p, p2=None):
        super().__init__(p=p, p2=p2)

    @property
    def rates(self) -> tuple:
        """
        The names of the rates `vary` and a fit move: `("p",)`, or `("p", "p2")` once `p2` is given.
        """
        return ("p",) if self.params["p2"] is None else ("p", "p2")

    def _p2(self):
        if self.p2 is not None:
            return self.p2

        if np.ndim(self.p) != 0:
            Check.fail(
                "Depolarize(p2=...)", "be given when p is per qubit", self.p2, "Pass p2=0.01, or one number for p."
            )

        return self.p

    def lower(self, s: Schedule, out: Out) -> None:
        """
        Write this piece's faults into `out` (see `Piece.lower`).
        """
        for at, q, after, _ in _one(self, s, True):
            w = np.repeat(per_qubit(self.p, q, s)[:, None] / 3, 3, axis=1)
            _put(out, at, q, None, _LABELS1, w, after, s)

        if "gate" in (self.where.events or self.events):
            rows = _pairs(self, s)
            if not len(rows):

                return
            a, b = s.a[rows], s.b[rows]
            w = np.repeat(per_pair(self._p2(), a, b, s)[:, None] / 15, 15, axis=1)
            _put(out, rows, a, b, _PAULI2, w, True)


class Pauli(Piece):
    """
    Named Pauli errors, each with its own chance, after every gate of their width.

    One-letter names (`x`, `y`, `z`) land after one-qubit gates or on each qubit of the gates `after()` names, and
    two-letter names (`zz`, `xi`) after two-qubit gates, one kind per piece.

    **Parameters**

    - `**rates` (float, or array by device qubit): one chance per one-letter Pauli name,
      in any case. For two-letter names: a float, a dict {(a, b): float} by device pair in
      either order, or an array (n, n).

    **Raises**

    - `ValueError`: no rate is given, or the names mix one and two letters, or a name is
      not a Pauli.
    - `ValueError`: the chances at a place are below 0, sum past 1, or flip a reading more
      often than a coin (0.5 for one Pauli).
    - `ValueError`: a two-letter piece is re-aimed off two-qubit gates.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.noise import Pauli

    c = Circuit(1).X(0).M(0)
    print(c.noise(Pauli(x=0.1)).sample(1000, seed=1).counts())
    ```
    """

    def __init__(self, **rates):
        Check.nonempty(rates, "Pauli(**rates)", "Pass a rate by name: Pauli(x=0.01).")
        labels = {k.upper(): v for k, v in rates.items()}
        if len({len(k) for k in labels}) != 1 or set("".join(labels)) - set("IXYZ") or len(next(iter(labels))) > 2:
            Check.fail(
                "Pauli(...) names",
                "be all one-letter or all two-letter Paulis",
                sorted(rates),
                "Use two pieces: Pauli(x=0.01) + Pauli(zz=0.01).",
            )
        super().__init__(**labels)
        self.rates = tuple(labels)
        """The Pauli names, upper case, in the order given: the rates `vary` and a fit move."""

    @classmethod
    def biased(cls, p: float, eta: float, axis: str) -> Pauli:
        """
        Make a one-qubit `Pauli` with total chance `p`, `eta` times more on `axis` than on the other two together.

        **Parameters**

        - `p` (float): the total error chance, from 0 to 1.
        - `eta` (float): the bias, 0 or more: the chance on `axis` over the sum of the other two. 0.5 is depolarizing.
        - `axis` (str): `"X"`, `"Y"` or `"Z"`.

        **Returns**

        `Pauli`: with rates `X`, `Y` and `Z`.

        **Raises**

        - `ValueError`: `axis` is not `"X"`, `"Y"` or `"Z"`, `p` is outside 0 to 1, or `eta` is below 0.

        **Example**

        ```python run
        from qliff.noise import Pauli

        print(Pauli.biased(0.01, 10.0, "Z"))
        ```
        """
        return cls(**dict(zip("xyz", bias_split(p, eta, axis))))

    def lower(self, s: Schedule, out: Out) -> None:
        """
        Write this piece's faults into `out` (see `Piece.lower`).
        """
        labels = [k for k in self.rates if set(k) != {"I"}]
        if len(self.rates[0]) == 1:
            for at, q, after, _ in _one(self, s, self.where.gates is None):
                w = np.stack([per_qubit(self.params[k], q, s) for k in labels], axis=1)
                _put(out, at, q, None, labels, w, after, s)

            return

        if (self.where.events or self.events) != ("gate",):
            Check.fail(
                f"Pauli({self.rates[0].lower()}=...)",
                "land after two-qubit gates",
                self.where.events,
                "Aim it with after('2q') or on(pairs), not idle() or at().",
            )
        rows = _pairs(self, s)
        a, b = s.a[rows], s.b[rows]
        w = np.stack([per_pair(self.params[k], a, b, s) for k in labels], axis=1)
        _put(out, rows, a, b, labels, w, True)


class Flipped(Pauli):
    """
    A one-qubit Pauli that the shots say nearly always happens at a place, such as a check read the other way round.

    It lands as a one-letter `Pauli` does, its chance may pass a coin's, and no fit or modifier moves it.

    **Parameters**

    - `**rates` (float, or array by device qubit): one chance per one-letter Pauli name (`x`, `y` or `z`).

    **Raises**

    - `ValueError`: no rate is given, or a name is not a one-letter Pauli.
    - `ValueError`: the chances at a place are below 0 or sum past 1.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.noise import Flipped

    c = Circuit(1).X(0).M(0)
    print(c.noise(Flipped(x=0.95).after("X")).sample(1000, seed=1).counts())
    ```
    """

    def __init__(self, **rates):
        super().__init__(**rates)
        if len(next(iter(self.params))) != 1:
            Check.fail("Flipped(...) names", "be one-letter Paulis (x, y or z)", sorted(rates), "Pass Flipped(z=0.95).")
        self.rates = ()
        """Empty: a `Flipped` is found, not searched, so `vary` and a fit leave it alone."""

    def lower(self, s: Schedule, out: Out) -> None:
        """
        Write this piece's faults into `out` (see `Piece.lower`).
        """
        labels = list(self.params)
        for at, q, after, _ in _one(self, s, self.where.gates is None):
            _put(
                out,
                at,
                q,
                None,
                labels,
                np.stack([per_qubit(self.params[k], q, s) for k in labels], axis=1),
                after,
                sure=True,
            )


class Dephase(Piece):
    """
    Dephasing: a Z error with chance `p` after every gate, or pure dephasing over time from `t2`.

    With `t2`, a wait or gate of `dt` seconds has a Z error with chance `(1 - exp(-dt / t2)) / 2`, so beside `AD` pass
    the pure-dephasing time Tphi (`1 / Tphi = 1 / T2 - 1 / (2 T1)`), not a measured T2.

    **Parameters**

    - `p` (float, array by device qubit, or None, default None): the Z error chance after each
      gate, on each of its qubits.
    - `t2` (float, array by device qubit, or None, default None, seconds): the pure-dephasing
      time Tphi, over idle time and gate time.

    **Raises**

    - `ValueError`: both `p` and `t2` are given, or neither.
    - `ValueError`: `p` is past 0.5, which flips a reading more often than a coin.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.noise import Dephase

    c = Circuit(1).H(0).H(0).M(0)
    print(c.noise(Dephase(0.1)).sample(1000, seed=1).counts())
    ```
    """

    def __init__(self, p=None, *, t2=None):
        if (p is None) == (t2 is None):
            Check.fail(
                "Dephase(p, t2=...)",
                "take p or t2, one of the two",
                (p, t2),
                "Pass Dephase(0.01) or Dephase(t2=50e-6).",
            )
        super().__init__(**({"p": p} if t2 is None else {"t2": t2}))
        self.rates = tuple(self.params)
        """The rate `vary` and a fit move: `("p",)` or `("t2",)`."""
        self.events = ("gate",) if t2 is None else ("idle", "gate")
        """Where it lands unless re-aimed: after gates for `p`, idle time and gates for `t2`."""

    def vary(self, rel: float, seed=None) -> Piece:
        """
        Make a copy with its rate up to `rel` off (see `Piece.vary`). With `t2`, the rate `1 / t2` moves.
        """
        if "t2" not in self.params:
            return super().vary(rel, seed)

        t2 = np.asarray(self.t2, dtype=np.float64)
        out = t2 / _rng(seed).uniform(1.0 - rel, 1.0 + rel, size=t2.shape)

        return self.set(t2=float(out) if out.ndim == 0 else out)

    def lower(self, s: Schedule, out: Out) -> None:
        """
        Write this piece's faults into `out` (see `Piece.lower`).
        """
        for at, q, after, dt in _one(self, s, False):
            if "t2" in self.params:
                p = -np.expm1(-dt / per_qubit(self.t2, q, s)) / 2
            else:
                p = per_qubit(self.p, q, s)
            _put(out, at, q, None, ("Z",), p[:, None], after)


class SI1000(Piece):
    """
    The SI1000 model from one rate `p` (Gidney, Newman and McEwen, Quantum 5, 605, 2021), a superconducting chip in Pauli noise.

    Each place gets depolarizing noise or a bit flip:

    - after a one-qubit gate: depolarizing, `p / 10`.
    - after a two-qubit gate: two-qubit depolarizing, `p`.
    - right before a measurement: an X flip, `5 * p`.
    - right after a reset: an X flip, `2 * p`.
    - in a layer a qubit has no op in: depolarizing, `2 * p` if the layer measures or resets, else `p / 10`.

    **Parameters**

    - `p` (float): the rate, one number for every qubit, 0.1 at most.

    **Raises**

    - `ValueError`, when the circuit compiles: `p` is below 0 or above 0.1, where a read flips more often than
      a coin.

    **Example**

    ```python run
    from qliff.codes import surface
    from qliff.decoders import mwpm
    from qliff.noise import SI1000

    shots = surface(3).memory(3).noise(SI1000(1e-3)).sample(10_000, seed=1)
    print({basis: result.fails for basis, result in mwpm(shots).items()})
    ```
    """

    events = ("gate", "idle", "measure", "reset")
    """Where it lands unless re-aimed: after gates, in idle time, before a measurement and after a reset."""
    rates = ("p",)
    """The rate `vary` and a fit move."""

    def __init__(self, p):
        super().__init__(p=p)

    def lower(self, s: Schedule, out: Out) -> None:
        """
        Write this piece's faults into `out` (see `Piece.lower`).
        """
        p = float(self.p)
        events = self.where.events or self.events
        flips = {
            "gate": (_LABELS1, p / 30),
            "measure": (("X",), 5 * p),
            "reset": (("X",), 2 * p),
        }
        for event in (e for e in ("gate", "measure", "reset") if e in events):
            labels, rate = flips[event]
            for at, q, after, _dt in self._but(events=(event,)).places(s, only1=True):
                _put(
                    out,
                    at,
                    q,
                    None,
                    labels,
                    np.full((len(at), len(labels)), rate),
                    after,
                    s,
                )
        if "gate" in events:
            rows = _pairs(self, s)
            _put(
                out,
                rows,
                s.a[rows],
                s.b[rows],
                _PAULI2,
                np.full((len(rows), 15), p / 15),
                True,
            )
        if "idle" in events:
            rows = self.pick(s, "idle")
            n = int(s.layer.max(initial=0)) + 1
            first = np.full(n, np.inf)
            np.minimum.at(first, s.layer, s.t0)
            first = np.minimum.accumulate(first[::-1])[::-1]
            reads = np.zeros(n, dtype=bool)
            reads[s.layer[s.is_measure() | s.is_reset()]] = True
            kept = np.concatenate(
                [
                    [0.0],
                    np.cumsum(np.log1p(-4.0 / 3.0 * np.where(reads, 2 * p, p / 10))),
                ]
            )
            t0 = s.idle_t0[rows]
            lo = np.searchsorted(first, t0 + 1e-12, side="right") - 1
            hi = np.searchsorted(first, t0 + s.idle_dt[rows] - 1e-12, side="right") - 1
            at = s.layer.astype(np.int64) * s.num_qubits
            pair = s.b != NONE
            busy = np.concatenate([at + s.a, at[pair] + s.b[pair]])
            lo = lo + np.isin(lo * s.num_qubits + s.idle_q[rows], busy)
            hi = np.maximum(hi, lo - 1)
            share = -0.75 * np.expm1(kept[hi + 1] - kept[lo])
            side = np.zeros(len(rows), dtype=bool) if s.idle_after is None else s.idle_after[rows].astype(bool)
            for x in (False, True):
                keep = side == x
                rate = share[keep] / 3
                _put(
                    out,
                    s.idle_at[rows[keep]],
                    s.idle_q[rows[keep]],
                    None,
                    _LABELS1,
                    np.repeat(rate[:, None], 3, axis=1),
                    x,
                    s,
                )
