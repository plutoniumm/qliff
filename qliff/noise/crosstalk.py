"""
`Crosstalk`: correlated two-qubit errors between nearby qubits, at the gates and in idle time. `strength` is a pair's
error over one step of the gates it lands at (`Crosstalk.step`), and in idle time the same rate acts per unit time.
"""

from __future__ import annotations

import numpy as np

from .. import _core
from .._abi import NONE, to_bytes
from .._util import Check, intp, see
from ..simulator import GATE_OPCODE
from .base import K_MEAS, Out, Piece, Schedule, per_pair
from .channel import _PAULI2
from .correlated import Correlated, Level
from .pauli import _coin

_OP = {"X": 3, "Y": 4, "Z": 5}
_CX, _CZ = GATE_OPCODE["CX"], GATE_OPCODE["CZ"]
# [opcode, slot (0 a, 1 b), X / Y / Z / all three]: the letter passes the op up to a sign (last row: M, MR, R)
_MEAS = max(GATE_OPCODE.values()) + 1
_PASS = np.zeros((_MEAS + 1, 2, 4), dtype=bool)
_PASS[[GATE_OPCODE[g] for g in "XYZ"]] = True
_PASS[[GATE_OPCODE["S"], GATE_OPCODE["S_DAG"], _CZ, _MEAS], :, 2] = True
_PASS[GATE_OPCODE["H"], :, 1] = True
_PASS[_CX, 0, 2] = _PASS[_CX, 1, 0] = True
_PASS[:, :, 3] = _PASS[:, :, :3].all(axis=2)
_SPILL = _PASS.copy()
_SPILL[[GATE_OPCODE[g] for g in ("H", "S", "S_DAG", "X", "Y", "Z")], :, 3] = True
_ONE = [GATE_OPCODE[g] for g in ("H", "S", "S_DAG", "X", "Y", "Z")]
_TURN = np.tile(np.arange(4), (_MEAS + 1, 1))
_TURN[GATE_OPCODE["H"]] = (2, 1, 0, 3)
_TURN[[GATE_OPCODE["S"], GATE_OPCODE["S_DAG"]]] = (1, 0, 2, 3)


class Crosstalk(Correlated, Piece):
    """
    Crosstalk between nearby qubits: two qubits within `range` take `pauli` with chance `strength * falloff(distance)`,
    right after the later of their gates when both are gated in one layer.

    In idle time the same rate acts per second, so one gate step (`Crosstalk.step`) gives `strength`.

    **Parameters**

    - `strength` (float, (n, n) array, or dict {(qa, qb): float}): a pair's error chance over one gate
      step: one number for all pairs, an array by device qubits, or a dict by device pair. A pair the
      dict lacks gets 0.
    - `range` (float, default 1.0): how far it reaches, in `metric` distance on the layout.
    - `shape` (str or function, default "step"): the fall-off with distance (see `Correlated`).
    - `pauli` (str, default "ZZ"): "ZZ", "XX", "YY", or "depolarize" (the 15 two-qubit Paulis at equal
      chance). At gates "ZZ" is in each qubit's gate frame (Z on a CX control, X on a CX target). In
      idle time it is plain Z on both qubits.
    - `metric` (str, default "graph"): "graph" (couplers on the shortest path) or "euclid" (needs qubit
      positions).
    - `cutoff` (float, default 1e-3): a fall-off below this counts as 0.
    - `within` (float or None, default None): with a number, the pairs within this distance and no
      other, each at its fall-off however small (no `cutoff`), so a fit of `range` reweights the
      same pairs. None: `cutoff` bounds the reach.

    **Raises**

    - `ValueError`: `pauli`, `shape` or `metric` is not an allowed word, or `range` is below 0.
    - `ValueError` (at compile): a pair's chance is not a probability or flips a reading more often
      than a coin, the piece is aimed at measurements or resets, the idle part is on while the gates
      take no time, or the circuit lists one qubit's next op before the other's gate of a layer.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.noise import Crosstalk

    # CX(0, 1) and CX(2, 3) share a layer, and qubits 1 and 2 are neighbors
    c = Circuit(4).CX(1, 2).CX(0, 1).CX(2, 3).M(0, 1, 2, 3)
    print(c.noise(Crosstalk(0.05)).sample(1000, seed=1).counts())
    ```
    """

    events = ("gate", "idle")
    """Where it lands unless re-aimed: at gates and in idle time."""
    rates = ("strength",)
    """The parameters that a fit tunes and `vary` jitters."""

    def __init__(self, strength, range=1.0, shape="step", *, pauli="ZZ", metric="graph", cutoff=1e-3, within=None):
        Check.one_of(pauli, "pauli", ("ZZ", "XX", "YY", "depolarize"))
        Piece.__init__(
            self, **self._settings(strength, range, 0.0, shape, "layer", metric, cutoff), pauli=pauli, within=within
        )

    def falloff(self, distance, range=None, cutoff=None) -> np.ndarray:
        """
        The fall-off at these distances, as `Correlated.falloff`, and with `within` set above 0 up to it and 0 past it.
        """
        within = self.params.get("within")
        if within is None:
            return Correlated.falloff(self, distance, range, cutoff)

        d = np.asarray(distance, dtype=np.float64)

        # floored above 0: an underflow at a short range would drop a pair, and with it a fault site
        return np.where(d <= within, np.maximum(Correlated.falloff(self, d, range, 0.0), 1e-30), 0.0)

    def spill(self, *gates: str) -> Crosstalk:
        """
        Re-aim this crosstalk to spill from every gate onto the qubits near it, busy or idle.

        After each gate, each of its qubits g and every other qubit c within `range` of g take the 15
        two-qubit Paulis at equal chance, `strength * falloff(distance(g, c))` in all, unless c has no op
        before or after it.

        **Parameters**

        - `gates` (str): gate names, or "1q" or "2q". None given means every gate.

        **Returns**

        `Crosstalk`: a copy aimed this way. In idle time it acts as before.

        **Example**

        ```python run
        from qliff import Circuit
        from qliff.noise import Crosstalk

        # every X on qubit 0 spills onto its neighbor, qubit 1
        c = Circuit(3).CX(0, 1).CX(1, 2).X(0).M(0, 1, 2)
        print(c.noise(Crosstalk(0.03).spill("X")).sample(1000, seed=1).counts())
        ```
        """
        out = self._but(
            events=("spill", "idle"), gates=tuple(g if g in ("1q", "2q") else g.upper() for g in gates) or None
        )
        out.params["pauli"] = "depolarize"

        return out

    def lower(self, s: Schedule, out: Out) -> None:
        """
        Write this piece's faults into `out` (see `Piece.lower`).
        """
        events = set(self.where.events or self.events)
        if events not in ({"gate", "idle"}, {"gate"}, {"idle"}, {"spill", "idle"}):
            Check.fail("Crosstalk", "land at two-qubit gates or in idle time, or spill from every gate", self.where.events,
                       "Aim it with after(), idle(), spill() or on(), not at().")  # fmt: skip
        key = (
            "crosstalk",
            id(s.layout),
            s.chip.tobytes(),
            self.where,
            self.range,
            self.shape,
            self.metric,
            self.cutoff,
            self.pauli,
            self.params.get("within"),
        )
        if key not in out.memo:
            if len(out.memo) >= 8:
                out.memo.clear()
            out.memo[key] = (
                s.layout,
                (self._places(s) if events - {"idle"} else None, self.waits(s) if "idle" in events else None),
            )
        gates, waits = out.memo[key][1]
        if gates is not None:
            self._gates(s, out, gates)
        if waits is not None:
            self._waits(s, out, waits)

    def _strength(self, s: Schedule, qa, qb) -> np.ndarray:
        if not isinstance(self.strength, dict):
            return per_pair(self.strength, qa, qb, s)

        d = self.strength
        ca, cb = s.chip[qa].astype(np.int64), s.chip[qb].astype(np.int64)
        n = int(max(ca.max(initial=0), cb.max(initial=0))) + 1
        pair, which = np.unique(np.minimum(ca, cb) * n + np.maximum(ca, cb), return_inverse=True)
        st = np.array(
            [d.get((a, b), d.get((b, a), 0.0)) for a, b in zip((pair // n).tolist(), (pair % n).tolist())],
            dtype=np.float64,
        )

        return st[which.reshape(-1)]

    def _limits(self, w, labels) -> None:
        if ((w < 0) | (w > 1)).any():
            Check.fail("Crosstalk(strength=...) times falloff", "be a probability from 0 to 1 for every pair", float(w[(w < 0) | (w > 1)][0]),
                       "Pass a strength from 0 to 1.")  # fmt: skip
        if labels is _PAULI2:
            _coin(_PAULI2, np.repeat(w[:, None] / 15, 15, axis=1), "Crosstalk(strength=...) times falloff")
        else:
            _coin(("ZZ",), w[:, None], "Crosstalk(strength=...) times falloff")

    def _gates(self, s: Schedule, out: Out, places) -> None:
        qa, qb, ra, rb, fall, aimed, pa, pb, at, bad = places
        w = self._strength(s, qa, qb) * fall
        self._limits(w, _PAULI2 if pa is None else None)
        live = (w > 0) & aimed
        if not live.any():
            return

        if (bad & live).any():
            k = int(np.flatnonzero(bad & live)[0])
            Check.fail(
                f"Crosstalk(pauli={self.pauli!r}) on qubits {int(qa[k])} and {int(qb[k])}",
                "have a place after both qubits' ops of their layer and before an op of either qubit it does not commute with",
                (int(ra[k]), int(rb[k])),
                "The circuit lists one qubit's next op before the other's gate of that layer. Put a tick() between gate layers so each layer's gates are listed together."
                + see("timing#place-ops-in-layers"),
            )

        if not live.all():
            qa, qb, w, at = qa[live], qb[live], w[live], at[live]
        if pa is None:
            ops = tuple(tuple((_OP[c], k) for k, c in enumerate(label) if c != "I") for label in _PAULI2)
            out.faults(at, qa, qb, ops=ops, weights=np.repeat(w[:, None] / 15, 15, axis=1))

            return

        kind = (pa * 8 + pb)[live]
        for k in np.unique(kind).tolist():
            pick = kind == k
            out.faults(at[pick], qa[pick], qb[pick], ops=(((k // 8, 0), (k % 8, 1)),), weights=w[pick, None])

    def _waits(self, s: Schedule, out: Out, places) -> None:
        x, y, fall, aimed, k, place, secs, lx, ly, split, place2, ex, step = places
        p = self._strength(s, x, y) * fall
        depolarize = self.pauli == "depolarize"
        self._limits(p, _PAULI2 if depolarize else None)
        live = ((p > 0) & aimed)[k]
        if not live.any():
            return

        if step is None or not step > 0.0:
            Check.fail("Crosstalk", "find gates that take time, to scale its idle part (strength is a pair's error over one gate step)", step,
                       "Give the gates times with Noise(..., times={'2q': 1e-7}), or keep it at gates with .after('2q')." + see("timing#set-op-times"))  # fmt: skip
        # at a constant rate lambda(t) = lambda(step)^(t / step) with lambda(step) = 1 - f p (f = 2, or 16 / 15 for the
        # 15), so the error over t is (1 - (1 - f p)^(t / step)) / f
        f = 16.0 / 15.0 if depolarize else 2.0
        k, place, secs, lx, ly, split, place2, ex = (v[live] for v in (k, place, secs, lx, ly, split, place2, ex))
        with np.errstate(divide="ignore"):
            r = -np.expm1(secs / step * np.log1p(-f * p[k]))
        every = tuple(tuple((_OP[c], j) for j, c in enumerate(label) if c != "I") for label in _PAULI2)
        one = ~split
        key = place % 2 * 16 + lx * 4 + ly
        for g in np.unique(key[one]).tolist():
            hit = one & (key == g)
            ops = every if depolarize else ((((3 + (g >> 2) % 4, 0), (3 + g % 4, 1))),)
            w = np.repeat(r[hit, None] / 16, 15, axis=1) if depolarize else r[hit, None] / 2
            out.faults(place[hit] // 2, x[k[hit]], y[k[hit]], ops=ops, weights=w, after=bool(g >> 4))
        if not split.any():
            return

        # a split pair is two halves of one draw: e's site is struck with chance r, l's applies the rest
        e, l = np.where(ex, x[k], y[k])[split], np.where(ex, y[k], x[k])[split]
        push = [m.key for m in out.modifiers if getattr(m, "_plan", None) is not None and m.targets(self)
                and isinstance(m, Level) and m._pushed_by(self)]  # fmt: skip
        if push:
            Check.fail(f"Crosstalk on qubits {int(e[0])} and {int(l[0])}", "have no modifier that pushes from it where the circuit lists their waits crossed", push,
                       "Put a tick() between layers, or aim the pushing modifier at other pieces with of= or by=." + see("timing#place-ops-in-layers"))  # fmt: skip
        r, at1, at2 = r[split], place[split], place2[split]
        mine = (((_OP[self.pauli[0]], 0),),) if not depolarize else None
        ids = out.chains(len(e), [0.0, 1.0]) + np.arange(len(e))
        for side in (0, 1):
            hit = at1 % 2 == side
            if hit.any():
                ops, w = (
                    ((((3, 0),), ((4, 0),), ((5, 0),), ()), np.repeat(r[hit, None] / 4, 4, axis=1))
                    if depolarize
                    else (mine, r[hit, None] / 2)
                )
                out.faults(at1[hit] // 2, e[hit], l[hit], ops=ops, weights=w, after=bool(side), fire=(ids[hit], 1))
            hit = at2 % 2 == side
            if hit.any():
                ops, w = (
                    ((((3, 0),), ((4, 0),), ((5, 0),)), np.full((int(hit.sum()), 3), 0.25))
                    if depolarize
                    else (mine, np.ones((int(hit.sum()), 1)))
                )
                out.faults(at2[hit] // 2, l[hit], ops=ops, weights=w, after=bool(side), chains=ids[hit], drawn=True)

    def _places(self, s: Schedule):
        """
        Every pair this piece could strike at its gates on `s`, whatever its strength: (qubits
        qa, qb, their gates' rows, the fall-off between them, whether `on()` lets the pair
        through, each qubit's Pauli opcode or None for "depolarize", the row its site sits after,
        and whether it has no such row). None when there is no pair.
        """
        if "spill" in (self.where.events or ()):
            return self._spill(s)

        rows = np.flatnonzero(s.is_gate(self.where.gates) & (s.b != NONE))
        if len(rows) < 2:
            return None

        # the Pauli that commutes with each qubit's gate: Z on a CX control or a CZ, X on a CX target, none on a SWAP
        q = np.concatenate([s.a[rows], s.b[rows]]).astype(np.int64)
        row = np.tile(rows, 2)
        mate = np.concatenate([s.b[rows], s.a[rows]]).astype(np.int64)
        code, target = np.tile(s.code[rows], 2), np.repeat([False, True], len(rows))
        comm = np.select([code == _CZ, (code == _CX) & target, code == _CX], [5, 3, 5], 0)

        n = s.num_qubits
        fall = self.reach(s)
        np.fill_diagonal(fall, 0.0)
        i, y = _near(fall, q)
        keep = (y > q[i]) & (y != mate[i])
        i, y = i[keep], y[keep]
        key = s.layer[row].astype(np.int64) * n + q
        want = key[i] - q[i] + y
        size = (int(s.layer[rows].max()) + 1) * n
        if size <= 16 * len(q) + (1 << 20):
            entry = np.full(size, -1, dtype=np.int64)
            entry[key] = np.arange(len(q))
            j = entry[want]
            hit = j >= 0
            i, j = i[hit], j[hit]
        else:
            order = np.argsort(key)
            pos = np.minimum(np.searchsorted(key[order], want), len(q) - 1)
            hit = key[order][pos] == want
            i, j = i[hit], order[pos[hit]]
        if not len(i):
            return None

        qa, qb = q[i], q[j]
        aimed = self._aimed(qa, qb, n)

        if self.pauli == "ZZ":
            pa, pb = np.where(comm[i] == 3, 3, 5), np.where(comm[j] == 3, 3, 5)
        elif self.pauli == "depolarize":
            pa = pb = None
        else:
            pa = pb = np.full(len(i), _OP[self.pauli[0]])

        ra, rb = row[i], row[j]
        letter = (
            np.full(len(q), 3)
            if pa is None
            else np.where(comm == 3, 0, 2) if self.pauli == "ZZ" else np.full(len(q), _OP[self.pauli[0]] - 3)
        ).astype(np.int64)
        lo, hi = _window(s, q, row, letter)
        lo, hi = np.maximum(lo[i], lo[j]), np.minimum(hi[i], hi[j])
        at = np.minimum(np.maximum(ra, rb), hi - 1)

        return qa, qb, ra, rb, fall[qa, qb], aimed, pa, pb, at, at < lo

    def step(self, s: Schedule) -> float | None:
        """
        The time `strength` is given over, in seconds: the median step of the two-qubit gates, or of the gates of `spill()`.

        A gate's step runs from its start to the next later start of any op, so it holds the gate's own
        time and any wait after it.

        **Parameters**

        - `s` (Schedule): the circuit's schedule.

        **Returns**

        `float` or None: the step in seconds, or None when there is no such gate.
        """
        spill = "spill" in (self.where.events or ())
        rows = np.flatnonzero(s.is_gate(self.where.gates) & ((s.b != NONE) | spill))
        if not len(rows):
            return None

        starts = np.unique(np.append(s.t0, s.duration))
        later = starts[np.minimum(np.searchsorted(starts, s.t0[rows], side="right"), len(starts) - 1)]

        return float(np.median(later - s.t0[rows]))

    def waits(self, s: Schedule):
        """
        Where the idle part lands on `s`, whatever the strength: every stretch of time that two qubits within `range` both wait while in use.

        A stretch's site sits where the earlier-ending wait has its own idle noise, so no op of either
        qubit lies between the site and the time it stands for.

        **Parameters**

        - `s` (Schedule): the circuit's schedule.

        **Returns**

        `tuple` or None: (x, y, fall, aimed, k, place, secs, lx, ly, split, place2, first, step), or
        None when no pair waits together. The entries are:

        - per pair: x and y its qubits, fall their fall-off, and aimed whether `on()` lets it through.
        - per stretch: k its pair, place its site (2 r before op r, 2 r + 1 right after it), secs its
          seconds, lx and ly each qubit's letter (0 X, 1 Y, 2 Z, 3 the 15), split whether it is split
          in two halves of one draw, place2 the second half's place, and first whether x holds the
          first half.
        - step: `step(s)`.
        """
        if not len(s.idle_q):
            return None

        q = s.idle_q.astype(np.int64)
        t0 = np.rint(s.idle_t0 * 1e15).astype(np.int64)
        t1 = t0 + np.rint(s.idle_dt * 1e15).astype(np.int64)
        # a wait's place: 2 r before op r, 2 r + 1 right after it
        end = 2 * s.idle_at.astype(np.int64) + (0 if s.idle_after is None else s.idle_after.astype(np.int64))
        two = s.b != NONE
        big = s.num_ops + 1
        ops = np.sort(
            np.concatenate([s.a, s.b[two]]).astype(np.int64) * big
            + np.concatenate([np.arange(s.num_ops), np.flatnonzero(two)])
        )
        pos = np.searchsorted(ops, q * big + (end + 1) // 2) - 1

        def mine(i):
            return (i >= 0) & (i < len(ops)) & (ops[np.clip(i, 0, max(len(ops) - 1, 0))] // big == q)

        prev = np.where(mine(pos), ops[np.clip(pos, 0, max(len(ops) - 1, 0))] % big, -1)
        use = mine(pos + 1) | s.piece
        o = np.lexsort((t0, q))
        o = o[use[o]]
        q, t0, t1, end, prev = q[o], t0[o], t1[o], end[o], prev[o]

        n = s.num_qubits
        fall = self.reach(s)
        np.fill_diagonal(fall, 0.0)
        has = np.bincount(intp(q), minlength=n) > 0
        x, y = np.nonzero(np.triu(fall > 0, 1) & has[:, None] & has[None, :])
        if not len(x):
            return None

        cnt = np.bincount(intp(q), minlength=n)
        ptr = np.cumsum(cnt) - cnt
        na = cnt[x]
        k = np.repeat(np.arange(len(x)), intp(na))
        i = np.repeat(ptr[x], intp(na)) + np.arange(int(na.sum())) - np.repeat(np.cumsum(na) - na, intp(na))
        top = int(t1.max()) + 1
        # int64 keys: an index array is int32 under Pyodide, and qubit * top outgrows it
        yk = y[k].astype(np.int64)
        lo = np.searchsorted(q * top + t1, yk * top + t0[i], side="right")
        hi = np.searchsorted(q * top + t0, yk * top + t1[i], side="left")
        c = np.maximum(hi - lo, 0)
        k, i = np.repeat(k, intp(c)), np.repeat(i, intp(c))
        j = np.repeat(lo, intp(c)) + np.arange(int(c.sum())) - np.repeat(np.cumsum(c) - c, intp(c))
        if not len(k):
            return None

        place = np.minimum(end[i], end[j])
        secs = (np.minimum(t1[i], t1[j]) - np.maximum(t0[i], t0[j])) / 1e15
        base = 3 if self.pauli == "depolarize" else _OP[self.pauli[0]] - 3
        lx, ly = np.full(len(k), base), np.full(len(k), base)
        split = place <= 2 * np.maximum(prev[i], prev[j])
        at2, ex = np.zeros(len(k), dtype=np.int64), np.zeros(len(k), dtype=bool)
        if split.any():
            b = np.flatnonzero(split)
            ie = np.where(end[i[b]] <= end[j[b]], i[b], j[b])
            il = np.where(ie == i[b], j[b], i[b])
            first, last = (end[ie] + 1) // 2, prev[il]
            back, ok_back = _carry(s, ops, big, q[il], first, last, np.full(len(b), base), True)
            fwd, ok_fwd = _carry(s, ops, big, q[ie], first, last, np.full(len(b), base), False)
            ok = ok_back | ok_fwd
            place[b] = np.where(ok_back, end[ie], np.where(ok_fwd, 2 * last + 1, end[ie]))
            moved, letter = np.where(ok_back, il, ie), np.where(ok_back, back, fwd)
            on_x = ok & (moved == i[b])
            lx[b[on_x]], ly[b[ok & ~on_x]] = letter[on_x], letter[ok & ~on_x]
            split[b] = ~ok
            at2[b], ex[b] = end[il], ie == i[b]

        return x, y, fall[x, y], self._aimed(x, y, n), k, place, secs, lx, ly, split, at2, ex, self.step(s)

    def pairs(self, s: Schedule) -> set:
        """
        The device pairs this piece strikes on `s` at any strength above 0, at its gates and in idle time.

        **Parameters**

        - `s` (Schedule): the circuit's schedule.

        **Returns**

        `set`: (low, high) device qubit pairs, as `on()` lets them through.
        """
        events = set(self.where.events or self.events)
        out = set()
        gates = self._places(s) if events - {"idle"} else None
        if gates is not None:
            out |= set(zip(s.chip[gates[0][gates[5]]].tolist(), s.chip[gates[1][gates[5]]].tolist()))
        waits = self.waits(s) if "idle" in events else None
        if waits is not None:
            x, y, _f, aimed, k = waits[:5]
            hit = np.unique(k[aimed[k]])
            out |= set(zip(s.chip[x[hit]].tolist(), s.chip[y[hit]].tolist()))

        return {(min(a, b), max(a, b)) for a, b in out}

    def _spill(self, s: Schedule):
        """
        `_places` for spill(): every (gate qubit g, qubit c in its reach, not in its gate) of
        every gate, with c's last op in the gate's layer or before as c's row.
        """
        if self.pauli != "depolarize":
            Check.fail(
                "Crosstalk.spill()", 'take pauli="depolarize"', self.pauli, "Call spill() after any set(pauli=...)."
            )
        rows = np.flatnonzero(s.is_gate(self.where.gates))
        if not len(rows):
            return None

        two = s.b[rows] != NONE
        g = np.concatenate([s.a[rows], s.b[rows[two]]]).astype(np.int64)
        row = np.concatenate([rows, rows[two]])
        mate = np.concatenate([np.where(two, s.b[rows], s.a[rows]), s.a[rows[two]]]).astype(np.int64)
        fall = self.reach(s)
        np.fill_diagonal(fall, 0.0)
        i, c = _near(fall, g)
        keep = c != mate[i]
        i, c = i[keep], c[keep]

        lay = s.layer.astype(np.int64)
        pair = s.b != NONE
        oq = np.concatenate([s.a, s.b[pair]]).astype(np.int64)
        orow = np.concatenate([np.arange(s.num_ops), np.flatnonzero(pair)])
        top = int(lay.max()) + 1
        j, ok = _between(c, oq * top + lay[orow], c * top + lay[row[i]], top)
        if not ok.any():
            return None

        i, c, prev = i[ok], c[ok], orow[j[ok]]

        lo, hi = _window(
            s, np.concatenate([g, c]), np.concatenate([row, prev]), np.full(len(g) + len(c), 3, dtype=np.int64), _SPILL
        )
        k = len(g)
        ra, qa = row[i], g[i]
        lo, hi = np.maximum(lo[:k][i], lo[k:]), np.minimum(hi[:k][i], hi[k:])
        at = np.minimum(np.maximum(ra, prev), hi - 1)
        aimed = self._aimed(qa, c, s.num_qubits)

        bad = at < lo
        if bad.any():
            _j, seen = _between(c, oq * s.num_ops + orow, c * s.num_ops + ra, s.num_ops)
            at, aimed = np.where(bad, ra, at), aimed & (~bad | seen)

        return qa, c, ra, prev, fall[qa, c], aimed, None, None, at, np.zeros(len(at), dtype=bool)

    def _aimed(self, qa, qb, n):
        aimed = np.ones(len(qa), dtype=bool)
        if self.where.qubits is not None:
            aimed &= np.isin(qa, self.where.qubits) & np.isin(qb, self.where.qubits)
        if self.where.pairs is not None:
            aimed &= np.isin(np.minimum(qa, qb) * n + np.maximum(qa, qb), [a * n + b for a, b in self.where.pairs])

        return aimed


def _between(q, key, want, top):
    order = np.argsort(key, kind="stable")
    key = np.append(key[order], -1)
    pos = np.searchsorted(key[:-1], want, side="right") - 1

    return order[pos], (pos >= 0) & (key[pos] // top == q) & (key[pos + 1] // top == q)


def _near(fall, q):
    x, y = np.nonzero(fall > 0)
    ptr = np.searchsorted(x, np.arange(len(fall) + 1))
    cnt = ptr[q + 1] - ptr[q]
    i = np.repeat(np.arange(len(q)), intp(cnt))

    return i, y[np.repeat(ptr[q], intp(cnt)) + np.arange(len(i)) - np.repeat(np.cumsum(cnt) - cnt, intp(cnt))]


def _carry(s: Schedule, ops, big: int, q, first, last, letter, back: bool):
    """
    Letter `letter` (0 X, 1 Y, 2 Z, 3 all three) on qubit q carried along q's own ops at rows first .. last
    (`back`: from last down, as a Pauli moved before them, else up, moved after them): each one-qubit Clifford
    conjugates it (`_TURN`), any other op must pass it (`_PASS`) -> (the letters, whether every op let it through).
    `ops`: every op's (qubit * big + row), sorted.
    """
    a = np.searchsorted(ops, q * big + first)
    b = np.searchsorted(ops, q * big + last, side="right")
    c = np.maximum(b - a, 0)
    letter, ok = np.array(letter, dtype=np.int64), np.ones(len(q), dtype=bool)
    code = np.where(s.kind == K_MEAS, _MEAS, s.code).astype(np.int64)
    for t in range(int(c.max(initial=0))):
        on = np.flatnonzero((t < c) & ok)
        row = ops[(b - 1 - t if back else a + t)[on]] % big
        g, now = code[row], letter[on]
        one = np.isin(g, _ONE) & (s.kind[row] != K_MEAS) & ((s.cond[row] == 0) | np.isin(g, _ONE[3:]))
        through = _PASS[g, (s.b[row] == q[on]).astype(np.int64), now]
        letter[on] = np.where(one, _TURN[g, now], now)
        ok[on] = one | through

    return letter, ok


def _window(s: Schedule, q, r, letter, passes=_PASS):
    """
    Where a one-qubit Pauli `letter` (0 X, 1 Y, 2 Z, 3 all of them) on qubit q, due right after q's op at row r, may sit
    and act the same: after any row in [lo, hi). lo is q's last op at or before r that it does not pass (-1: none) and
    hi is q's first op after r (n_ops: none), with `passes` saying which letters pass which ops.
    """
    code = np.where(s.kind == K_MEAS, _MEAS, s.code).astype(np.int64)
    stop = (~passes[code]).reshape(s.num_ops, 8)  # (op, slot * 4 + letter)
    lo, hi = _core.lower_window(
        to_bytes(s.a, "<u4"),
        to_bytes(s.b, "<u4"),
        to_bytes(stop, "u1"),
        to_bytes(q, "<i8"),
        to_bytes(r, "<i8"),
        to_bytes(letter, "<i8"),
    )
    lo, hi = np.frombuffer(lo, "<i8"), np.frombuffer(hi, "<i8")

    return lo, hi
