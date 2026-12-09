"""
`Readout`: what goes wrong at a measurement.
"""

from __future__ import annotations

import numpy as np

from .._abi import NONE
from .._util import Check, see
from .base import K_GATE, K_MEAS, MR, M, OP_RESET, R, Out, Piece, Schedule, per_qubit
from .correlated import SHAPES, Correlated
from .pauli import _coin

X, Y, Z = 3, 4, 5  # branch opcodes
CHANGES = ("decay", "excite", "seen")
NEAR = ("cross1", "cross0", "hit1", "hit0", "cross", "pair")
PAIR = 2  # graph distance 1 or 2: a coupler, or a shared neighbour


class Readout(Piece):
    """
    Readout error at every measurement: a wrong record, a changed state, and what the read does to its neighbors.

    `Readout(0.01)` makes the record wrong 1% of the time.

    **Parameters**

    - `p01` (float, or array by device qubit): the chance of reading 1 on a 0.
    - `p10` (float, array by device qubit, or None, default None): the chance of reading 0 on a 1.
      None uses `p01`.
    - `state` (float, or array by device qubit, default 0.0): the share of those errors that flip
      the qubit, not only the record. A flip stays on the qubit until a reset.
    - `decay` (float, or array by device qubit, default 0.0): the chance the read takes a |1> to |0>.
    - `excite` (float, or array by device qubit, default 0.0): the chance the read takes a |0> to |1>.
    - `seen` (float, or array by device qubit, default 0.0): the share of `decay` and `excite` that
      happens before the record is made, so the record shows the new state. These count in `p10`
      and `p01`, which stay the record's totals. The rest happens after an M, not after an MR.
    - `dephase` (float, default 0.0): the chance of a Z on each neighbor of a measured qubit, times
      the fall-off at its distance.
    - `range` (float, default 1.0): how far the fall-off reaches, in hops on the device layout.
    - `shape` (str or callable, default "step"): the fall-off: `"exp"`, `"gauss"`, `"step"`,
      `"power"`, or a function of distance over `range`.
    - `cross1`, `cross0` (float, default 0.0): readout crosstalk. A neighbor read in the same layer
      has its record flipped with `cross1` where the measured qubit reads 1, and `cross0` where it reads 0.
    - `hit1`, `hit0` (float, default 0.0): stray light, as on ions. Right before the read, a neighbor
      in |1> goes to |0> with `hit1`, and one in |0> goes to |1> with `hit0`.
    - `cross` (float, default 0.0): readout crosstalk whatever the measured qubit reads, on top of
      `cross1` and `cross0`.
    - `line` (array by device qubit, or None, default None): the feed line or ion zone of each
      device qubit, -1 for none. Given, a qubit's neighbors are the other qubits of its line, each at the full number.
    - `spill` (float, default 0.0): the chance of a random X, Y or Z on each neighbor, times the
      fall-off, as stray light on ions and atoms.
    - `pair` (float or None, default None): the chance that the records of two qubits within 2 hops,
      read in one layer, flip together. It lands only where both reads end their qubit's state:
      an MR, or a read followed only by one-qubit gates until a reset or the end.

    `dephase`, `cross1`, `cross0`, `hit1`, `hit0`, `cross` and `spill` each take a float, an array
    by measured device qubit, or a dict {(measured, neighbor): float} by device pair, which names
    the pairs, so `range` and `line` do not matter.

    **Raises**

    - `ValueError`: a chance is outside 0 to 1, or `p01 + p10` is past 1, when the circuit compiles.
    - `ValueError`: the state changes `seen` makes do not fit in `p01` and `p10`.
    - `ValueError`: `pair` is not one number, or is past 0.5, or a pair of reads has no place before both.
    - `ValueError`: it is re-aimed with `after()`, `idle()` or `at()`. Use `on(qubits)`.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.noise import Readout

    c = Circuit(1).X(0).M(0)
    print(c.noise(Readout(0.01, 0.05)).sample(1000, seed=1).counts())
    ```
    """

    events = ("measure",)
    """Where it lands: at every measurement, right before it."""
    rates = ("p01", "p10")
    cutoff = 1e-3
    """The fall-off below which a neighbor takes nothing (float)."""

    def __init__(self, p01, p10=None, *, state=0.0, decay=0.0, excite=0.0, seen=0.0, dephase=0.0, range=1.0, shape="step",
                 cross1=0.0, cross0=0.0, hit1=0.0, hit0=0.0, cross=0.0, line=None, spill=0.0, pair=None):  # fmt: skip
        p10 = p01 if p10 is None else p10
        super().__init__(p01=p01, p10=p10, state=state, dephase=dephase, range=range, shape=shape)
        self.params.update({k: v for k, v in zip(CHANGES, (decay, excite, seen)) if np.any(v)})
        self.params.update({k: v for k, v in zip(NEAR, (cross1, cross0, hit1, hit0, cross, pair)) if _given(v)})
        if _given(spill):
            self.params["spill"] = spill
        if line is not None:
            self.params["line"] = line

    decay = property(lambda self: self.params.get("decay", 0.0))
    """The chance the read takes a |1> to |0>, 0.0 when not given."""
    excite = property(lambda self: self.params.get("excite", 0.0))
    """The chance the read takes a |0> to |1>, 0.0 when not given."""
    seen = property(lambda self: self.params.get("seen", 0.0))
    """The share of `decay` and `excite` the record shows, 0.0 when not given."""
    cross1 = property(lambda self: self.params.get("cross1", 0.0))
    """The crosstalk flip of a neighbor's record where the measured qubit reads 1, 0.0 when not given."""
    cross0 = property(lambda self: self.params.get("cross0", 0.0))
    """The crosstalk flip of a neighbor's record where the measured qubit reads 0, 0.0 when not given."""
    cross = property(lambda self: self.params.get("cross", 0.0))
    """The crosstalk flip of a neighbor's record whatever the measured qubit reads, 0.0 when not given."""
    pair = property(lambda self: self.params.get("pair", 0.0))
    """The chance two neighbors' records flip together, 0.0 when not given."""
    hit1 = property(lambda self: self.params.get("hit1", 0.0))
    """The chance stray light takes a neighbor in |1> to |0>, 0.0 when not given."""
    hit0 = property(lambda self: self.params.get("hit0", 0.0))
    """The chance stray light takes a neighbor in |0> to |1>, 0.0 when not given."""
    line = property(lambda self: self.params.get("line"))
    """The feed line of each device qubit, or None when not given."""
    spill = property(lambda self: self.params.get("spill", 0.0))
    """The chance of a random Pauli on a neighbor, 0.0 when not given."""

    @property
    def rates(self) -> tuple:
        """
        The names of the rates `vary` and a fit move: `p01`, `p10`, and each of `cross1`, `cross0`,
        `hit1`, `hit0`, `cross` and `pair` that is given.
        """
        return ("p01", "p10", *(k for k in NEAR if k in self.params))

    def set(self, value=None, **params) -> Readout:
        """
        Make a copy with other numbers (see `Piece.set`): a bare number sets both `p01` and `p10`.
        """
        if value is not None:
            params = {**(value if isinstance(value, dict) else {"p01": value, "p10": value}), **params}
            value = None
        out = self
        if set(CHANGES) & set(params) - set(self.params):
            out = self._but()
            out.params.update({k: getattr(self, k) for k in CHANGES})
        new = [k for k in (*NEAR, "spill", "line") if k in params and k not in self.params]
        if new:
            out = out._but()
            out.params.update({k: getattr(self, k) for k in new})

        return Piece.set(out, value, **params)

    def _prob(self, key: str, q, s: Schedule) -> np.ndarray:
        v = per_qubit(self.params.get(key, 0.0), q, s)
        if not ((v >= 0.0) & (v <= 1.0)).all():
            Check.fail(
                f"Readout({key}=...)", "be a probability from 0 to 1", self.params[key], f"Pass {key} from 0 to 1."
            )

        return v

    def lower(self, s: Schedule, out: Out) -> None:
        """
        Write this piece's faults into `out` (see `Piece.lower`).
        """
        self.stays('at "measure" (aim it with on(qubits))')
        at = self.pick(s, "measure")
        if not len(at):
            return

        q = s.a[at]
        p01, p10, share, decay, excite, seen = (
            self._prob(k, q, s) for k in ("p01", "p10", "state", "decay", "excite", "seen")
        )

        up, down = p01 * share + excite * seen, p10 * share + decay * seen
        if ((up > p01) | (down > p10)).any():
            Check.fail("Readout(state=..., decay=..., excite=..., seen=...)", "fit in p01 and p10, which count the state changes the record shows",
                       (self.decay, self.excite, self.seen), "Raise p01 and p10, or lower state or seen.")  # fmt: skip
        if (p01 + p10 > 1.0).any():
            Check.fail("Readout(p01, p10)", "sum to 1 or less, since past 1 a read is more often wrong than right", (self.p01, self.p10),
                       "Lower p01 or p10, or check that the data labels 0 and 1 the right way round.")  # fmt: skip
        self._changes(out, at, q, up, down, after=False)

        # record flips solved so the totals are exactly p01 and p10: P(1 | 0) = up (1 - f10) + (1 - up) f01 and P(0 | 1)
        # = down (1 - f01) + (1 - down) f10, which is (p01 - up) / keep when up p10 = down p01
        keep = 1.0 - up - down
        n01 = np.where(up * p10 == down * p01, p01 - up, (p01 - up) * (1.0 - down) + up * (p10 - down))
        n10 = np.where(up * p10 == down * p01, p10 - down, (p10 - down) * (1.0 - up) + down * (p01 - up))
        f01 = np.divide(n01, keep, out=np.zeros_like(keep), where=keep > 0.0)
        f10 = np.divide(n10, keep, out=np.zeros_like(keep), where=keep > 0.0)
        hit = (f01 > 0.0) | (f10 > 0.0)
        if hit.any():
            out.flips(at[hit], f01[hit], f10[hit])

        plain = s.code[at] == M
        self._changes(
            out, at[plain], q[plain], (excite * (1.0 - seen))[plain], (decay * (1.0 - seen))[plain], after=True
        )

        kept = {}

        def fall() -> np.ndarray:
            if "near" not in kept:
                if self.line is not None:
                    line = per_qubit(self.line, np.arange(s.num_qubits), s)
                    near = ((line[:, None] == line[None, :]) & (line[:, None] >= 0)).astype(np.float64)
                else:
                    if not callable(self.shape):
                        Check.one_of(self.shape, "Readout(shape=...)", SHAPES, "Pass shape='step'.")
                    if not float(self.range) >= 0.0:
                        Check.fail("Readout(range=...)", "be 0 or more", self.range, "Pass range=1.0.")
                    near = Correlated.falloff(self, s.layout.distance("graph")[np.ix_(s.chip, s.chip)])
                np.fill_diagonal(near, 0.0)  # the measured qubit itself: Z before its Z measurement is nothing
                kept["near"] = near

            return kept["near"]

        row, nb, w = self._near("dephase", q, s, fall)
        if len(row):
            out.faults(at[row], nb, ops=(((Z, 0),),), weights=w, after=False)
        row, nb, w = self._near("spill", q, s, fall)
        if len(row):
            out.faults(
                at[row], nb, ops=(((X, 0),), ((Y, 0),), ((Z, 0),)), weights=np.stack([w / 3.0] * 3, axis=1), after=False
            )
        if {"hit1", "hit0"} & self.params.keys():
            row, nb, down, up = _join(s.num_qubits, self._near("hit1", q, s, fall), self._near("hit0", q, s, fall))
            if len(row):
                self._changes(out, at[row], nb, up, down, after=False)
        if {"cross1", "cross0", "cross"} & self.params.keys():
            near = (self._near(k, q, s, fall) for k in ("cross1", "cross0", "cross"))
            row, nb, one, zero, both = _join(s.num_qubits, *near)
            # `cross` is its own coin beside the outcome's: two flips combine as a + b - 2 a b
            one, zero = one + both - 2.0 * one * both, zero + both - 2.0 * zero * both
            meas = np.flatnonzero(s.is_measure())
            key = s.layer[meas].astype(np.int64) * s.num_qubits + s.a[meas]
            order = np.argsort(key)
            want = s.layer[at[row]].astype(np.int64) * s.num_qubits + nb
            i = np.minimum(np.searchsorted(key[order], want), len(meas) - 1)
            hit = key[order][i] == want
            if hit.any():
                out.cross(meas[order][i][hit], at[row[hit]], zero[hit], one[hit])
        if "pair" in self.params:
            self._pairs(s, out, at)

    def _pairs(self, s: Schedule, out: Out, at) -> None:
        x = self.params["pair"]
        if isinstance(x, dict) or np.ndim(x) != 0:
            Check.fail("Readout(pair=...)", "be one number for the whole chip", x, "Pass pair=0.01.")
        if not float(x) >= 0.0:
            Check.fail("Readout(pair=...)", "be 0 or more", x, "Pass pair=0.01.")
        _coin(("XX",), [[float(x)]], "Readout(pair=...)")
        key = ("readout pair", id(s.layout), s.chip.tobytes(), s.piece)
        if key not in out.memo:
            out.memo[key] = (s.layout, _together(s))
        place, ra, rb, bad = out.memo[key][1]
        live = np.isin(ra, at) & np.isin(rb, at) & (float(x) > 0.0)
        if (live & bad).any():
            k = int(np.flatnonzero(live & bad)[0])
            Check.fail(f"Readout(pair=...) on qubits {int(s.a[ra[k]])} and {int(s.a[rb[k]])}", "have a place before both reads and after both qubits' earlier ops",
                       (int(ra[k]), int(rb[k])), "List each layer's ops together: put a tick() between layers." + see("timing#place-ops-in-layers"))  # fmt: skip
        if live.any():
            out.faults(
                place[live],
                s.a[ra[live]],
                s.a[rb[live]],
                ops=(((X, 0), (X, 1)),),
                weights=np.full((int(live.sum()), 1), float(x)),
                after=False,
            )

    def _near(self, key: str, q, s: Schedule, fall) -> tuple:
        v = self.params.get(key, 0.0)
        if not isinstance(v, dict):
            v = self._prob(key, q, s)
            if not v.any():
                return _NONE

            w = v[:, None] * fall()[q]
            row, nb = np.nonzero(w)

            return row, nb, w[row, nb]

        of = {int(c): i for i, c in enumerate(s.chip.tolist())}  # device qubit -> circuit qubit
        parts = [_NONE]
        for pair, x in v.items():
            if not (isinstance(pair, tuple) and len(pair) == 2 and pair[0] != pair[1]):
                Check.fail(
                    f"Readout({key}=...)",
                    "be keyed by (measured, neighbor) pairs of two different device qubits",
                    pair,
                    f"Pass {key}={{(0, 1): 0.01}}.",
                )
            if not 0.0 <= x <= 1.0:
                Check.fail(f"Readout({key}=...)", "be a probability from 0 to 1", x, f"Pass {key} from 0 to 1.")
            if x > 0.0 and pair[0] in of and pair[1] in of:
                row = np.flatnonzero(q == of[pair[0]])
                parts.append((row, np.full(len(row), of[pair[1]]), np.full(len(row), float(x))))

        return tuple(np.concatenate(x) for x in zip(*parts))

    @staticmethod
    def _changes(out: Out, at, q, up, down, after: bool) -> None:
        hit = (up > 0.0) | (down > 0.0)
        if hit.any():
            out.faults(
                at[hit],
                q[hit],
                ops=(((OP_RESET, 0),), ((OP_RESET, 0), (X, 0))),
                weights=np.stack([down, up], axis=1)[hit],
                after=after,
                twirl=np.repeat(((up + down) / 4.0)[hit][:, None], 3, axis=1),
            )


_NONE = (np.zeros(0, np.int64), np.zeros(0, np.int64), np.zeros(0))


def _together(s: Schedule) -> tuple:
    """
    Every two reads of one layer, of qubits within `PAIR` hops, that each end their qubit's state, as (the row an X
    before both sits before, which is the earlier read, the read of the lower circuit qubit, the other's, and whether no
    row is such a place). A read ends its qubit's state where it is an MR, or where the qubit meets only one-qubit gates
    after it until a reset or the end of a whole circuit.
    """
    n = s.num_ops
    two = s.b != NONE
    q = np.concatenate([s.a, s.b[two]]).astype(np.int64)
    row = np.concatenate([np.arange(n), np.flatnonzero(two)])
    o = np.lexsort((row, q))
    q, row = q[o], row[o]
    before = np.insert(np.where(q[1:] == q[:-1], row[:-1], -1), 0, -1)
    plain = (s.kind[row] == K_GATE) & (s.b[row] == NONE)
    stop = np.flatnonzero(~plain)
    k = np.searchsorted(stop, np.arange(len(row)), side="right")
    nxt = stop[np.minimum(k, max(len(stop) - 1, 0))] if len(stop) else np.zeros(len(row), np.int64)
    last = (k >= len(stop)) | (q[nxt] != q)
    by = row[nxt]
    reset = (s.kind[by] == K_MEAS) & (s.code[by] == R)
    read = s.is_measure()[row]
    ends = read & ((s.code[row] == MR) | (last & (not s.piece)) | (~last & reset))
    r, q, before = row[ends], q[ends], before[ends]
    lay = s.layer[r].astype(np.int64)
    o = np.lexsort((q, lay))
    r, before, lay = r[o], before[o], lay[o]
    first = np.flatnonzero(np.r_[True, lay[1:] != lay[:-1]]) if len(lay) else np.zeros(0, np.int64)
    i, j = [np.zeros(0, np.int64)], [np.zeros(0, np.int64)]
    for a, size in zip(first.tolist(), np.diff(np.r_[first, len(lay)]).tolist()):
        u, v = np.triu_indices(size, 1)
        i.append(a + u)
        j.append(a + v)
    i, j = np.concatenate(i), np.concatenate(j)
    near = s.layout.distance("graph")[s.chip[s.a[r[i]]], s.chip[s.a[r[j]]]] <= PAIR
    i, j = i[near], j[near]
    place = np.minimum(r[i], r[j])

    return place, r[i], r[j], (before[i] >= place) | (before[j] >= place)


def _given(v) -> bool:
    return len(v) > 0 if isinstance(v, dict) else bool(np.any(v))


def _join(n: int, *parts: tuple) -> tuple:
    key = np.concatenate([p[0] * n + p[1] for p in parts])
    u, inv = np.unique(key, return_inverse=True)
    out, at = [u // n, u % n], 0
    for p in parts:
        w = np.zeros(len(u))
        w[inv[at : at + len(p[0])]] = p[2]
        out.append(w)
        at += len(p[0])

    return tuple(out)
