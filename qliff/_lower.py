"""
The compiler from a circuit and its attached noise to the core's `Program`. `schedule` lays the instructions out in
time, and `lower` packs what the noise pieces write, keeping the rate-free plan so a compile with new rates only fills
in the numbers.
"""

from __future__ import annotations

import array
import dataclasses
import functools
import hashlib
import itertools
import re
from types import SimpleNamespace

import numpy as np

from . import _core
from ._abi import NONE, to_bytes
from ._util import Check, intp, see
from .circuit import csr
from .errors import QliffError
from .noise.base import (
    K_GATE,
    K_MEAS,
    OP_RESET,
    PAULI_OPS,
    TIMES,
    Faults,
    Layout,
    M,
    MR,
    Noise,
    Out,
    R,
    Schedule,
    per_pair,
    per_qubit,
)
from .noise.channel import make_channel
from .simulator import COMPOSITE_GATES, GATE_OPCODE, GATES_2

K_NOISE, K_STEP, K_LEAK, K_MARK, K_PEEK = 2, 3, 4, 5, 6
_MEAS = {"M": M, "MR": MR, "R": R}
_NAME = {code: name for name, code in GATE_OPCODE.items() if name != "CNOT"}
_BRANCH_OP = {**GATE_OPCODE, "R": OP_RESET}
_TIME_KEYS = sorted({*_NAME.values(), *TIMES})
_LEAK_RULES = dict(seep=0.0, read1=0.5, reset_clear=1.0, kick_x=None, kick_z=None, hop=None)
_F8 = {"spec_level", "spec_init", "mats", "mod_gain", "leak_q", "leak_hop", "leak_pick", "leak_mclear"}
_RATES = ("branch_w", "readouts", "resets", "xtalk_p", "leak_rate")
# `_PRIM` rows are (measures?, code, records?), `_PRIMS[name]` is (first row, ops a target, measures?, records a target)
_PRIM, _PRIMS = [], {}
for _name, _prims in [*((g, (g,)) for g in (*GATE_OPCODE, *_MEAS)), *COMPOSITE_GATES.items()]:
    _rows = [(p in _MEAS, _MEAS[p] if p in _MEAS else GATE_OPCODE[p], p in _MEAS and _MEAS[p] != R) for p in _prims]
    _PRIMS[_name] = (len(_PRIM), len(_rows), any(r[0] for r in _rows), sum(r[2] for r in _rows))
    _PRIM += _rows
_PRIM = np.array(_PRIM, dtype=np.int64)


class Sites:
    """
    The noise sites of a compiled circuit by site ordinal (the n-th noise op of its `Program`): `sites[i]` is `(piece,
    row, qubits)`, with `piece` None for a channel instruction and `row`, the row of `circuit.instructions` it sits by,
    None at the end. The arrays `piece`, `instr` (-1 at the end), `a` and `b` hold the same, and `op_instr` holds the
    instruction row of every program op.
    """

    def __init__(self, pieces, plan: dict):
        self.pieces, self._plan = tuple(pieces), plan

    def _arrays(self) -> tuple:
        if "sites" not in self._plan:
            self._plan["sites"] = _sites(self._plan)

        return self._plan["sites"]

    @property
    def key(self) -> str:
        if "structure_key" not in self._plan:
            self._plan["structure_key"] = _structure_key(self._plan)

        return self._plan["structure_key"]

    piece = property(lambda self: self._arrays()[0])
    instr = property(lambda self: self._arrays()[1])
    a = property(lambda self: self._arrays()[2])
    b = property(lambda self: self._arrays()[3])
    op_instr = property(lambda self: self._arrays()[4])

    def __len__(self) -> int:
        return len(self.piece)

    def __getitem__(self, i):
        r, b = int(self.instr[i]), int(self.b[i])
        qubits = (int(self.a[i]),) if b == NONE else (int(self.a[i]), b)

        return self.pieces[self.piece[i]], (None if r < 0 else r), qubits


def _attached(circuit, n_qubits: int, coupled: bool = False):
    noises = tuple(n if isinstance(n, Noise) else Noise(n) for n in getattr(circuit, "noises", ()))
    if any(hasattr(n, "_placed") for n in noises):
        pairs = Layout.of(circuit).edges.T if coupled else None
        noises = tuple(n._placed(n_qubits, pairs) if hasattr(n, "_placed") else n for n in noises)
    times: dict = {}
    for noise in noises:
        times.update(noise.times)

    def first(attr):
        return next((x for x in (getattr(n, attr, None) for n in noises) if x is not None), None)

    return noises, times, first("layout"), first("chip")


def _freeze(v):
    if isinstance(v, dict):
        return tuple(sorted((tuple(int(q) for q in k), float(x)) for k, x in v.items()))

    a = np.asarray(v, dtype=np.float64)

    return a.shape, a.tobytes()


def schedule(circuit, times: dict | None = None, n_qubits: int | None = None) -> Schedule:
    """
    `circuit` laid out in time: ops, layers, durations, idle windows and ticks. `times` gives seconds per op (None takes
    the attached noises' times), and `n_qubits` lays it out as a piece of a longer run on a register of that many
    qubits.
    """
    _noises, merged, layout, chip = _attached(circuit, circuit.num_qubits if n_qubits is None else n_qubits)

    return _laid(circuit, merged if times is None else times, layout, chip, n_qubits, timed=True)["s"]


def _laid(circuit, times: dict, layout, chip, n_qubits: int | None = None, timed: bool = False) -> dict:
    # keyed by instruction count: an instruction edited in place is not seen
    if n_qubits is not None and n_qubits < circuit.num_qubits:
        Check.fail(
            "num_qubits",
            f"be at least the circuit's {circuit.num_qubits} qubits",
            n_qubits,
            f"Pass num_qubits={circuit.num_qubits} or more.",
        )
    times = {("CX" if k == "CNOT" else k): v for k, v in times.items()}
    n = len(circuit.instructions)
    key = (
        "schedule",
        n,
        circuit.num_qubits,
        n_qubits,
        id(layout),
        None if chip is None else np.asarray(chip).tobytes(),
        tuple(sorted((k, _freeze(v)) for k, v in times.items())),
        tuple(sorted(getattr(circuit, "delays", {}).items())),
    )
    cache = getattr(circuit, "_shared", None)
    cache = {} if cache is None else cache
    hit = cache.get(key)
    if hit is not None:
        if timed and "timed" in hit:
            hit["s"] = hit.pop("timed")()

        return hit

    for k in times:
        Check.one_of(
            k,
            "Noise(times=...) key",
            _TIME_KEYS,
            "Key each time by a gate name, '1q' or '2q', as times={'2q': 1e-7}." + see("timing#set-op-times"),
        )
    full = {**TIMES, **times}
    if "MR" not in times and ("M" in times or "R" in times):
        full["MR"] = np.add(full["M"], full["R"])
    laid = _build(circuit, full, layout, chip, n_qubits)
    for old in [k for k in cache if isinstance(k, tuple) and k[0] == "schedule" and k[1] != n]:
        del cache[old]
    cache[key] = laid
    if timed:
        laid["s"] = laid.pop("timed")()

    return laid


def _take(rows: np.ndarray, at) -> np.ndarray:
    # rows[at] of a C-ordered (n, k) array, each row viewed as one item (4x faster than numpy's row indexing)
    return rows.view(np.dtype((np.void, rows.strides[0]))).ravel()[at].view(rows.dtype).reshape(-1, rows.shape[1])


def _order(major, minor) -> np.ndarray:
    return np.frombuffer(_core.lower_order(to_bytes(major, "<i8"), to_bytes(minor, "<i8")), "<i8")


def _channel_site(chans: dict, row: int, at: int, qubits: tuple, ch) -> None:
    branches = ch.branches(qubits)
    ops = tuple(tuple((_BRANCH_OP[g], qubits.index(t[0])) for g, t in bops) for _w, bops in branches[1:])
    twirl = None if ch.is_pauli or ch.arity != 1 else ch.pauli_twirl(qubits)
    chans.setdefault((ops, len(qubits), twirl is not None), []).append(
        (row, at, qubits, [w for w, _ops in branches[1:]], twirl)
    )


def _build(circuit, times: dict, layout, chip, n_qubits: int | None) -> dict:
    piece = n_qubits is not None
    instrs, nq = circuit.instructions, (n_qubits if piece else circuit.num_qubits)
    n_ops, n_rec = 0, 0
    waits: list[tuple[int, float]] = []
    ticks: list[tuple[int, int]] = []
    chans: dict = {}
    events, per = [], []
    off = 0
    for row, (name, targets, arg) in enumerate(instrs):
        here, off = off, off + len(targets)
        if name == "TICK":
            if arg:
                waits.append((len(ticks), Check.at_least(arg, "duration", 0.0)))
            ticks.append((n_ops, row))
            events.append((2 if arg else 1, 0, 0))
            continue

        prims = _PRIMS.get(name)
        if prims is None:
            _channel_site(chans, row, n_ops, tuple(targets), make_channel(name, arg))
            continue

        at, w, measures, records = prims
        pair = name in GATES_2
        reps = len(targets) // 2 if pair else len(targets)
        k = reps * w
        if not k:
            continue

        cond = 0
        if arg is not None:
            if measures or not isinstance(arg, (int, np.integer)) or not 0 <= arg < n_rec:
                Check.fail(
                    f"{name} on qubits {tuple(targets)}",
                    "be a gate conditioned on an earlier record (when=)",
                    arg,
                    f"Pass when= a record from 0 to {n_rec - 1}." if n_rec and not measures else "Drop when=.",
                )
            cond = int(arg) + 1
        n_rec += reps * records
        events.append((0, k, cond - 1))
        per.append((at, w, 1 + pair, here, k, cond, row))
        n_ops += k

    per = np.array(per, dtype=np.int64).reshape(-1, 7)
    flat = circuit._packed() if hasattr(circuit, "_packed") else None
    if flat is None:
        try:
            flat = array.array("I", itertools.chain.from_iterable(t for _name, t, _arg in instrs))
        except OverflowError:
            Check.fail(
                "qubit",
                "be a whole number, 0 or more",
                min(min(t, default=0) for _name, t, _arg in instrs),
                "Number the qubits from 0.",
            )
    cols, wire, floors, top = _core.lower_ops(
        nq,
        to_bytes(_PRIM, "<i8"),
        to_bytes(flat, "<u4"),
        to_bytes(per, "<i8"),
        to_bytes(np.array(events, dtype=np.int64).reshape(-1, 3), "<i8"),
    )
    a, b, cond, rows, lay = (np.frombuffer(cols, "<u4", n_ops, 4 * n_ops * k) for k in range(5))
    kind, code = np.frombuffer(cols, np.uint8, n_ops, 20 * n_ops), np.frombuffer(cols, np.uint8, n_ops, 21 * n_ops)
    floors, base = np.frombuffer(floors, "<i8").tolist(), np.frombuffer(wire, "<u4").reshape(-1, 4)
    ticks = [(at, row, floor) for (at, row), floor in zip(ticks, floors)]
    tick_at = np.array([t for t, _row, _layer in ticks], dtype=np.uint32)
    s = Schedule(
        num_qubits=nq,
        kind=kind,
        code=code,
        a=a,
        b=b,
        cond=cond,
        instr=rows,
        layer=lay,
        t0=None,
        dt=None,
        idle_q=None,
        idle_at=None,
        idle_t0=None,
        idle_dt=None,
        tick_at=tick_at,
        layout=None,
        chip=np.arange(nq, dtype=np.uint32),
        piece=piece,
    )

    # channel instructions and ticks sort first at their place: seq = row - (rows + 1) < 0
    big = len(instrs) + 1
    marks = np.zeros((len(ticks), 4), dtype=np.uint32)
    marks[:, 0] = K_MARK
    marks[:, 1] = np.arange(len(ticks))
    chan = []
    for (ops, width, has_twirl), sites in chans.items():
        crow, cat, cq, cw, ctw = zip(*sites)
        cq = np.array(cq, dtype=np.int64).reshape(len(cq), width)
        k = len(crow)
        block = Faults(
            None,
            np.array(cat, dtype=np.int64),
            False,
            cq[:, 0],
            cq[:, 1] if width == 2 else None,
            ops,
            np.array(cw, dtype=np.float64).reshape(k, len(ops)),
            np.array(ctw, dtype=np.float64).reshape(k, -1) if has_twirl else None,
            np.zeros((k, 0), dtype=np.int64),
            np.zeros((k, 0)),
            None,
        )
        chan.append((block, np.array(crow, dtype=np.int64) - big, np.array(crow, dtype=np.int64)))

    return dict(
        s=s,
        base=base,
        base_wire=wire,
        marks=marks,
        mark_key=3 * tick_at.astype(np.int64),
        mark_seq=np.array([r for _t, r, _layer in ticks], dtype=np.int64) - big,
        chan=chan,
        # a partial, not a lambda, so the cache pickles with the circuit (to a worker process)
        timed=functools.partial(_timed, s, times, layout, chip, waits, ticks, top, getattr(circuit, "delays", None)),
    )


def _timed(
    s: Schedule, times: dict, layout, chip, waits: list, ticks: list, top: int, delays: dict | None = None
) -> Schedule:
    nq, n_ops, piece, tick_at = s.num_qubits, s.num_ops, s.piece, s.tick_at
    kind, code, a, lay = s.kind, s.code, s.a.astype(np.int64), s.layer
    two = s.b != NONE
    b = np.where(two, s.b.astype(np.int64), -1)
    floors = [layer for _t, _row, layer in ticks]
    view = SimpleNamespace(chip=np.arange(nq, dtype=np.uint32) if chip is None else np.asarray(chip, np.uint32))
    dt = np.zeros(n_ops)
    for kc in np.unique(kind.astype(np.int64) * 256 + code).tolist():
        hit = (kind == kc // 256) & (code == kc % 256)
        if kc // 256 == K_MEAS:
            dt[hit] = per_qubit(times[("M", "MR", "R")[kc % 256]], a[hit], view)
        elif _NAME[kc % 256] in GATES_2:
            dt[hit] = per_pair(times.get(_NAME[kc % 256], times["2q"]), a[hit], b[hit], view)
        else:
            dt[hit] = per_qubit(times.get(_NAME[kc % 256], times["1q"]), a[hit], view)
    bad = ~(np.isfinite(dt) & (dt >= 0))
    if bad.any():
        Check.fail(
            "Noise(times=...)",
            "give finite op times of 0 seconds or more",
            float(dt[bad][0]),
            "Pass each op time in seconds, 0 or more.",
        )

    # an integer 1 fs grid makes equal waits equal numbers wherever they fall, so uniform idle noise stays a few tables
    fs = np.rint(dt * 1e15).astype(np.int64)
    dur = np.zeros(top + 1, dtype=np.int64)
    late = np.zeros(n_ops, dtype=np.int64)
    if delays:
        rows, wait = np.array(sorted(delays), dtype=np.int64), np.rint(
            np.array([delays[r] for r in sorted(delays)]) * 1e15
        ).astype(np.int64)
        i = np.minimum(np.searchsorted(rows, s.instr), len(rows) - 1)
        hit = rows[i] == s.instr
        late[hit] = wait[i[hit]]
    np.maximum.at(dur, lay, late + fs)
    for tick, wait in waits:
        dur[floors[tick]] = round(wait * 1e15)
    start = np.concatenate([[0], np.cumsum(dur)]).astype(np.int64)
    t0, end = start[lay] + late, start[-1]

    q = np.concatenate([a, b[two]])
    at = np.concatenate([np.arange(n_ops), np.flatnonzero(two)])
    o = _order(q, at)
    q, at = q[o], at[o]
    fin = t0[at] + fs[at]
    same = q[1:] == q[:-1]
    final = np.append(~same, True) if len(q) else np.zeros(0, dtype=bool)
    n_final = int(final.sum())
    iq = [q[1:][same], q[final]]
    iat = [at[1:][same], np.full(n_final, n_ops)]
    it0 = [fin[:-1][same], fin[final]]
    it1 = [t0[at[1:][same]], np.full(n_final, end)]
    if piece:
        head = np.append(True, ~same) if len(q) else np.zeros(0, dtype=bool)
        never = np.setdiff1d(np.arange(nq), q)
        iq += [q[head], never]
        iat += [at[head], np.full(len(never), n_ops)]
        it0 += [np.zeros(int(head.sum()) + len(never), dtype=np.int64)]
        it1 += [t0[at[head]], np.full(len(never), end)]
    iq, iat, it0, it1 = (np.concatenate(x) for x in (iq, iat, it0, it1))
    after = np.zeros(len(iq), dtype=bool)
    if ticks:
        # cut waits at each tick they cross, so noise before a tick sits ahead of its mark (ticks at one place cut once)
        tk_at, first = np.unique(tick_at.astype(np.int64), return_index=True)
        tk_t = start[[layer for _t, _row, layer in ticks]][first]
        lo = np.searchsorted(tk_t, it0, side="right")
        hi = np.searchsorted(tk_at, iat, side="right")
        cuts = np.maximum(hi - lo, 0)
        w = np.repeat(np.arange(len(iq)), intp(cuts))
        j = lo[w] + np.arange(len(w)) - np.repeat(np.cumsum(cuts) - cuts, intp(cuts))
        since = np.where(j == lo[w], it0[w], tk_t[np.maximum(j - 1, 0)])
        it0 = np.where(cuts > 0, tk_t[np.maximum(hi - 1, 0)], it0)
        iq, iat = np.concatenate([iq, iq[w]]), np.concatenate([iat, tk_at[j] - 1])
        it0, it1 = np.concatenate([it0, since]), np.concatenate([it1, tk_t[j]])
        after = np.concatenate([after, np.ones(len(w), dtype=bool)])
    idt = it1 - it0
    keep = idt > 0
    o = _order(iat[keep], after[keep] * nq + iq[keep])

    edges = np.unique(np.minimum(a[two], b[two]).astype(np.int64) * nq + np.maximum(a[two], b[two]))
    if layout is None:
        layout = Layout(nq)
        layout.edges = np.stack([edges // nq, edges % nq], axis=1)

    return dataclasses.replace(
        s,
        t0=t0 / 1e15,
        dt=dt,
        idle_q=iq[keep][o].astype(np.uint32),
        idle_at=iat[keep][o].astype(np.uint32),
        idle_t0=it0[keep][o] / 1e15,
        idle_dt=idt[keep][o] / 1e15,
        idle_after=after[keep][o],
        layout=layout,
    )


def _f32(w: np.ndarray) -> np.ndarray:
    # a table of weights >= 0 whose f32 rounding sums past 1 steps down an ulp at a time, so it stays a probability
    v = np.asarray(w, dtype=np.float32)
    if v.ndim == 2:
        over = np.flatnonzero((w >= 0).all(axis=1) & (v.astype(np.float64).sum(axis=1) > 1.0))
        if len(over):
            v[over] = _down(v[over])

    return v


def _down(v: np.ndarray) -> np.ndarray:
    """
    Rows of f32 weights >= 0 whose sum (in f64) is past 1, each stepped down an ulp at a time to the first step at which
    the sum is at most 1. Bisection finds the step count, since a weight past 1 by a percent takes 10^5 steps.
    """
    bits = v.view(np.uint32).astype(np.int64)
    up = bits < 0x80000000  # +0.0 and positive weights (-0.0 has the sign bit)

    def at(k):
        k = np.asarray(k)[:, None]

        return np.where(up, np.maximum(bits - k, 0), np.where(k > 0, 0, bits)).astype(np.uint32).view(np.float32)

    lo, hi = np.zeros(len(v), np.int64), np.where(up, bits, 0).max(axis=1)
    while (hi - lo > 1).any():
        mid = (lo + hi) // 2
        ok = at(mid).astype(np.float64).sum(axis=1) <= 1.0
        lo, hi = np.where(ok, lo, mid), np.where(ok, mid, hi)

    return at(hi)


def lower(circuit, n_qubits: int | None = None, exact: bool = False) -> _core.Program:
    """
    The `Program` of `circuit` with every attached noise placed, which also sets `circuit.sites` unless `n_qubits` makes
    it a piece of a longer run on that many qubits. `exact` keeps every rate in f64, for a fit to read its law from.
    """
    n_qubits = None if n_qubits is None else int(n_qubits)
    noises, times, layout, chip = _attached(circuit, circuit.num_qubits if n_qubits is None else n_qubits, coupled=True)
    laid = _laid(circuit, times, layout, chip, n_qubits, timed=bool(noises))
    s = laid["s"]
    out = Out(s)
    out.memo = laid.setdefault("memo", {})
    out.circuit = getattr(circuit, "_lowered_as", circuit)
    for noise in noises:
        try:
            noise.lower(s, out)
        except ValueError as e:
            if out.piece is not None:
                e.args = (f"noise piece {out.piece.key!r}: {e}",)
            raise

    return _pack(circuit, laid, out, exact)


def _unique(rows: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """
    (first, inv): `rows[first]` are the distinct rows in `np.unique`'s bytewise order and `rows[first][inv]` is `rows`.
    The core hashes them in one pass where numpy sorts.
    """
    if not rows.shape[1]:
        return np.zeros(1, dtype=np.int64), np.zeros(len(rows), dtype=np.int64)

    first, inv = _core.lower_unique(to_bytes(rows, "<f8"), rows.shape[1])

    return np.frombuffer(first, "<i8"), np.frombuffer(inv, "<i8")


def _same(rows: np.ndarray, parts: list, last: list | None = None) -> bool:
    if last is not None and len(last) != len(parts):
        last = None
    at = 0
    for i, part in enumerate(parts):
        if part.shape[1:] != rows.shape[1:] or not (
            (last is not None and last[i] is part) or np.array_equal(rows[at : at + len(part)], part)
        ):
            return False

        at += len(part)

    return at == len(rows)


def _dedup(regs: list, memo: dict | None = None) -> tuple[list, list]:
    """
    [(shape, rows)] -> the id of every row, and [(shape, unique rows)] in id order: equal rows of one shape share an id.
    With `memo`, a shape whose rows equal the last compile's reuses that answer.
    """
    by_shape: dict = {}
    for i, (shape, _rows) in enumerate(regs):
        by_shape.setdefault(shape, []).append(i)

    ids: list = [None] * len(regs)
    tables, base = [], 0
    for shape, members in by_shape.items():
        parts = [regs[i][1] for i in members]
        hit = None if memo is None else memo.get(shape)
        if hit is None or not _same(hit[0], parts, hit[4]):
            rows = np.vstack(parts)
            np.add(rows, 0.0, out=rows)
            first, inv = _unique(rows)
            hit = (rows, first, inv, rows[first], parts)
            if memo is not None:
                memo[shape] = hit
        _rows, first, inv, uniq, _parts = hit
        tables.append((shape, uniq))
        cuts = np.cumsum([len(regs[i][1]) for i in members])[:-1]
        for i, part in zip(members, np.split(base + inv, cuts)):
            ids[i] = part
        base += len(first)

    return ids, tables


def _2d(x, k: int, dtype) -> np.ndarray:
    x = np.asarray(x, dtype=dtype)

    return x if x.ndim == 2 else np.broadcast_to(x.reshape(-1, 1), (k, 1))


def _coupled(f, n_chains: int, fire=True, gains=None):
    key = (n_chains, fire, gains)
    got = f.__dict__.get("_coupled")
    if got is None or got[0] != key:
        k, g = len(f.at), f.gains if gains is None else gains
        got = f._coupled = (key, _couplings(f.chains, g, f.fire if fire else None, k, _who(f.piece), n_chains))

    return got[1]


def _couplings(chains, gains, fire, k: int, who: str, n_chains: int):
    """
    (which sites have a coupling, their (count, 2 * c + 2) rows [chains (-1 = none), gains, fire chain, fire state] or
    None), with c the block's own chain count. Rows are not padded to the widest block, which can take gigabytes.
    """
    chains = _2d(chains, k, np.int64)
    if not chains.shape[1] and fire is None:
        return np.zeros(k, dtype=bool), None

    gains = np.broadcast_to(_2d(gains, k, np.float64), chains.shape)
    fc = np.full(k, -1, dtype=np.int64) if fire is None else np.broadcast_to(np.asarray(fire[0], np.int64), (k,))
    fs = np.zeros(k, dtype=np.int64) if fire is None else np.broadcast_to(np.asarray(fire[1], np.int64), (k,))
    on = chains >= 0
    if (chains >= n_chains).any() or (fc >= n_chains).any():
        Check.fail(
            f"{who}'s chains",
            f"be ids below {n_chains}",
            int(max(chains.max(initial=-1), fc.max(initial=-1))),
            "Use the ids that out.chains(...) returns.",
        )
    off = on & ((gains < 0) | (gains > 1))
    if off.any():
        Check.fail(f"{who}'s gains", "be from 0 to 1", float(gains[off][0]), "Pass gains from 0 to 1.")
    has = on.any(axis=1) | (fc >= 0)
    if not has.any():
        return has, None

    c = chains.shape[1]
    rows = np.zeros((k, 2 * c + 2))
    rows[:, :c] = chains
    rows[:, c : 2 * c] = np.where(on, gains, 0.0)
    rows[:, 2 * c] = fc
    rows[:, 2 * c + 1] = np.where(fc >= 0, fs, 0)

    return has, rows[has]


def _flip(r: np.ndarray, at: np.ndarray, p: np.ndarray) -> None:
    # independent flips of one record combine as p + q - 2pq
    first = np.unique(at, return_index=True)[1]
    if len(first) < len(at):
        rest = np.setdiff1d(np.arange(len(at)), first)
        _flip(r, at[first], p[first])
        _flip(r, at[rest], p[rest])

        return

    q = r[at]
    r[at] = q + p - 2.0 * q * p


def _cat(parts: list, dtype) -> np.ndarray:
    return np.concatenate(parts).astype(dtype) if parts else np.zeros(0, dtype=dtype)


def _who(p) -> str:
    return "a channel instruction" if p is None else f"noise piece {p.key!r}"


def _plan(
    circuit,
    laid: dict,
    live: list,
    by: list,
    steps: list,
    leaks: list,
    kicks: list,
    flips: list,
    drops=(),
    resets=(),
    cross=(),
) -> dict:
    """
    Everything of a `Program` that the rates do not move: which table shape each site
    draws from, the op stream in its final order (a noise op's table left open), the
    sites, the detectors and observables, the structure key. Made once per (schedule,
    where the noise sits) and kept in the schedule's cache entry. `_pack` fills in the
    numbers. The places are checked here, once: a plan that is found again has them.
    """
    s = laid["s"]
    n_ops = s.num_ops

    def in_range(at, p, what: str) -> None:
        if len(at) and (at.min() < 0 or at.max() > n_ops):
            Check.fail(
                f"{_who(p)}'s {what}",
                f"sit at op rows from 0 to {n_ops}",
                int(at[(at < 0) | (at > n_ops)][0]),
                "Place them at the op rows of the schedule.",
            )

    shapes, own, twirls, cols = [], [], [], []
    for (f, sq, instr), p in zip(live, by):
        k = len(f.at)
        in_range(f.at, f.piece, "fault sites")
        if f.b is None and any(slot for branch in f.ops for _op, slot in branch):
            Check.fail(
                f"{_who(f.piece)}'s two-qubit faults", "name a second qubit (b)", f.ops, "Pass b= to out.faults(...)."
            )
        tw = 0 if f.twirl is None else f.twirl.shape[1]
        if tw not in (0, 3, 15):
            Check.fail(
                f"{_who(f.piece)}'s twirl",
                "give 3 (X, Y, Z) or 15 (IX to ZZ) chances a site",
                tw,
                "Pass twirl= with 3 or 15 columns.",
            )
        own.append(len(shapes))
        shapes.append((f.ops, tw))
        if tw:
            twirls.append((own[-1], len(shapes)))
            shapes.append((PAULI_OPS[tw], 0))
        cols.append(
            (
                3 * f.at + 2 * f.after,
                np.broadcast_to(sq, (k,)),
                f.a,
                np.full(k, NONE) if f.b is None else f.b,
                np.full(k, p),
                (f.at, instr),
            )
        )
    kick_reg = []
    for ops in kicks:
        kick_reg.append(None if ops is None else len(shapes))
        if ops is not None:
            shapes.append((ops, 0))
    group = {shape: g for g, shape in enumerate(dict.fromkeys(shapes))}

    flipped = np.zeros(n_ops, dtype=bool)
    for p, at in flips:
        if len(at) and (at.min() < 0 or at.max() >= n_ops or not ((s.kind[at] == K_MEAS) & (s.code[at] != R)).all()):
            Check.fail(
                f"{_who(p)}'s record flips",
                "sit at measurements (M or MR)",
                at.tolist()[:8],
                "Pass out.flips(...) the op rows of measurements.",
            )
        flipped[at] = True
    if cross:
        measured = s.is_measure()
        record = np.cumsum(measured) - 1
    xtalk = []
    for p, at, seen in cross:
        for x in (at, seen):
            if len(x) and (x.min() < 0 or x.max() >= n_ops or not measured[x].all()):
                Check.fail(
                    f"{_who(p)}'s readout crosstalk",
                    "pair measurements (M or MR)",
                    x.tolist()[:8],
                    "Pass out.cross(...) the op rows of measurements.",
                )
        if (at == seen).any():
            Check.fail(
                f"{_who(p)}'s readout crosstalk",
                "pair two different measurements",
                int(at[at == seen][0]),
                "Pair each measurement with another one.",
            )
        flipped[at] = True
        xtalk.append(np.stack([record[at], record[seen]], axis=1))
    xtalk = _cat(xtalk, np.int64).reshape(-1, 2)
    base, ro = laid["base"], np.flatnonzero(flipped)
    if len(ro):
        base = base.copy()
        base[ro, 2] = 1 + np.arange(len(ro))

    failed = np.zeros(n_ops, dtype=bool)
    for p, at in resets:
        if len(at) and (at.min() < 0 or at.max() >= n_ops or not ((s.kind[at] == K_MEAS) & (s.code[at] != M)).all()):
            Check.fail(
                f"{_who(p)}'s reset failures",
                "sit at resets (R or MR)",
                at.tolist()[:8],
                "Pass out.resets(...) the op rows of resets.",
            )
        failed[at] = True
    fail = np.flatnonzero(failed)
    if len(fail):
        base = base.copy()
        base[fail, 3] = 1 + np.arange(len(fail))

    parts = [
        (base, 3 * np.arange(n_ops) + 1, np.zeros(n_ops, dtype=np.int64), np.zeros(n_ops, dtype=np.int64)),
        (laid["marks"], laid["mark_key"], laid["mark_seq"], np.zeros(len(laid["marks"]), dtype=np.int64)),
    ]
    for place, sq, a, b, p, _instr in cols:
        op = np.zeros((len(place), 4), dtype=np.uint32)
        op[:, 0] = K_NOISE
        op[:, 1] = a
        op[:, 2] = b
        parts.append((op, place, sq, p))
    for (piece, at, first, count, matrix, after, sq), p in zip(steps, by[len(live) :]):
        in_range(at, piece, "steps")
        # a peek (`Out.peeks`) comes as a step with matrix = -1 - bit and count = its qubit
        row = [K_STEP, first, count, matrix] if matrix >= 0 else [K_PEEK | (-1 - matrix) << 8, first, count, 0]
        op = np.tile(np.array(row, dtype=np.uint32), (len(at), 1))
        parts.append((op, 3 * at + 2 * after, np.full(len(at), sq), np.full(len(at), p)))
    n_leak = 0
    for (piece, at, a, b, how, sq), p in zip(leaks, by[len(live) + len(steps) :]):
        in_range(at, piece, "leaks")
        k = len(at)
        op = np.zeros((k, 4), dtype=np.uint32)
        op[:, 0] = K_LEAK | (int(how) << 8)
        op[:, 1] = a
        op[:, 2] = NONE if b is None else b
        op[:, 3] = n_leak + np.arange(k)
        parts.append((op, 3 * at, np.full(k, sq), np.full(k, p)))
        n_leak += k

    if not len(drops) and not any(len(x[0]) for x in parts[1:]):
        key, order, ops, by = None, None, base, np.zeros(n_ops, dtype=np.int64)
    else:
        key, order, ops, by = _stream(parts, drops, s)

    s0 = n_ops + len(laid["marks"])
    n_sites = sum(len(c[0]) for c in cols)
    is_site = (order >= s0) & (order < s0 + n_sites) if n_sites else np.zeros(0, dtype=np.int64)
    perm = order[is_site] - s0 if n_sites else np.zeros(0, dtype=np.int64)

    det_ptr, det_rec = csr(circuit.detectors)
    obs: list[list] = [[] for _ in range(1 + max((int(i) for i, _r in circuit.observables), default=-1))]
    for i, recs in circuit.observables:
        obs[i] += recs
    wire = {
        "det_ptr": det_ptr,
        "det_rec": det_rec,
        "obs_ptr": np.concatenate([[0], np.cumsum([len(o) for o in obs], dtype=np.int64)]),
        "obs_rec": np.fromiter(itertools.chain.from_iterable(obs), np.int64),
    }
    wire = {k: to_bytes(v, "<u4") for k, v in wire.items()}

    plan = dict(
        shapes=shapes, own=own, twirls=twirls, kick_reg=kick_reg, ro=ro, fail=fail, n_leak=n_leak, ops=ops, xtalk=xtalk,
        site_at=np.flatnonzero(is_site), perm=perm, order=order, key=key, wire=wire, last=_Kept(), by=by,
    )  # fmt: skip
    if s.piece:
        return plan

    plan["groups"] = ([group[shapes[o]] for o in own], [len(c[0]) for c in cols], repr(list(group)))
    plan["site_cols"], plan["instr"] = [c[2:6] for c in cols], s.instr

    return plan


def _stream(parts: list, drops: np.ndarray, s: Schedule) -> tuple:
    n_ops = s.num_ops
    key = np.concatenate([x[1] for x in parts]).astype(np.int64)
    seq = np.concatenate([x[2] for x in parts]).astype(np.int64)
    order = _order(key, seq)
    if len(drops):
        bad = (drops < 0) | (drops >= n_ops)
        bad[~bad] = s.kind[drops[~bad]] != K_GATE
        if bad.any():
            Check.fail(
                "out.drop(at)",
                "be the op row of a gate",
                int(drops[bad][0]),
                "Pass out.drop(...) the op rows of gates.",
            )
        order = order[~np.isin(order, drops)]
    ops = _take(np.concatenate([x[0] for x in parts]), order)

    return key, order, ops, np.concatenate([x[3] for x in parts])


def _structure_key(plan: dict) -> str:
    group, count, names = plan["groups"]
    h = hashlib.sha256(plan["ops"])
    h.update(np.repeat(np.array(group, dtype=np.uint32), intp(count))[plan["perm"]])
    h.update(names.encode())
    for k in ("det_ptr", "det_rec", "obs_ptr", "obs_rec"):
        h.update(plan["wire"][k])
    if len(plan["xtalk"]):
        h.update(to_bytes(plan["xtalk"], "<u4"))

    return h.hexdigest()[:32]


def _sites(plan: dict) -> tuple:
    cols, perm, instr_at = plan["site_cols"], plan["perm"], np.append(plan["instr"].astype(np.int64), -1)

    return (
        _cat([p for _a, _b, p, _at in cols], np.int64)[perm],
        _cat([instr_at[at] if instr is None else instr for _a, _b, _p, (at, instr) in cols], np.int64)[perm],
        _cat([a for a, _b, _p, _at in cols], np.uint32)[perm],
        _cat([b for _a, b, _p, _at in cols], np.uint32)[perm],
        (
            instr_at[:-1]
            if plan["order"] is None
            else instr_at[np.minimum(plan["key"][plan["order"]] // 3, len(instr_at) - 1)]
        ),
    )


class _Kept:
    def __init__(self, value=None):
        self.value = value

    def __reduce__(self):
        return _Kept, ()


def _pack(circuit, laid: dict, out: Out, exact: bool = False) -> _core.Program:
    s = laid["s"]
    n_ops, nq = s.num_ops, s.num_qubits
    n_chains = len(out.chain_spec)

    kinds: dict = {
        "site": [],
        "leak": [],
        "flip": [],
        "fail": [],
        "cross": [],
    }
    for f in out.faults_:
        kinds[f.kind].append(f)
    blocks = laid["chan"] + [(f, f.seq, None) for f in kinds["site"]]
    live = [x for x in blocks if len(x[0].at)]
    steps = [(p, at, first, count, matrix, after, sq) for at, first, count, matrix, after, p, sq in out.steps_]
    leaks, rates = [], []
    for f in kinds["leak"]:
        leaks.append((f.piece, f.at, f.on[0], f.on[1], f.how, f.seq))
        coupled = f.chains.shape[1] > 0
        rates.append(
            (f.weights[:, 0], f.chains if coupled or f.fire is not None else None, f.gains if coupled else None, f.fire)
        )
    flips = [(f.piece, f.at) for f in kinds["flip"]]
    drops = np.unique(np.concatenate(out.drops_)) if out.drops_ else np.zeros(0, dtype=np.int64)
    resets = [(f.piece, f.at) for f in kinds["fail"]]
    cross = [(f.piece, f.at, f.by) for f in kinds["cross"]]
    lrules = out.leak_rules_ or ([_LEAK_RULES] if leaks else [])
    kick_tabs = [r[axis] for r in lrules for axis in ("kick_x", "kick_z")]
    by_pair = [(c, r["kick_pair"]) for c, r in enumerate(lrules) if r.get("kick_pair") is not None]
    kick_tabs += [kp[2 + j] for _c, kp in by_pair for j in (0, 1)]
    kicks = []
    for kick in kick_tabs:
        kicks.append(
            None if kick is None else tuple(tuple((int(c), int(slot)) for c, slot in branch) for branch in kick[0])
        )

    pieces, index = [None], {}

    def piece_of(p) -> int:
        if p is None:
            return 0

        if id(p) not in index:
            index[id(p)] = len(pieces)
            pieces.append(p)

        return index[id(p)]

    by = [piece_of(x[0].piece) for x in live] + [piece_of(x[0]) for x in steps] + [piece_of(x[0]) for x in leaks]

    shape = (
        len(circuit.detectors),
        len(circuit.observables),
        tuple(by),
        tuple(
            (f.after, f.ops, f.b is None, None if f.twirl is None else f.twirl.shape[1], sq) for f, sq, _instr in live
        ),
        tuple(x[2:] for x in steps),
        tuple((how, b is None, sq) for _p, _at, _a, b, how, sq in leaks),
        tuple(kicks),
        len(flips),
        len(drops),
        len(resets),
        len(cross),
    )
    places = [x for f, _sq, _instr in live for x in (f.at, f.a, f.b) if x is not None]
    places += (
        [x[1] for x in steps] + [x for leak in leaks for x in leak[1:4] if x is not None] + [at for _p, at in flips]
    )
    places.append(drops)
    places += [at for _p, at in resets]
    places += [x for _p, at, by in cross for x in (at, by)]
    plan = laid.get("plan")
    if (
        plan is None
        or plan["shape"] != shape
        or plan["read"][0] is not circuit.detectors
        or plan["read"][1] is not circuit.observables
        or not all(a is b or np.array_equal(a, b) for a, b in zip(plan["places"], places))
    ):
        # one plan per schedule: alternating noises of different structure re-plans every time
        plan = laid["plan"] = _plan(circuit, laid, live, by, steps, leaks, kicks, flips, drops, resets, cross)
        plan["shape"], plan["places"], plan["read"] = shape, places, (circuit.detectors, circuit.observables)

    regs = []
    for f, _sq, _instr in live:
        if not np.isfinite(f.weights).all():
            Check.fail(
                f"{_who(f.piece)}'s fault weights",
                "be finite",
                f.weights[~np.isfinite(f.weights)][0],
                "Pass finite weights to out.faults(...).",
            )
        regs.append(f.weights if f.twirl is None else np.hstack([f.weights, f.twirl]))
        if f.twirl is not None:
            regs.append(f.twirl)
    for j, (ops, kick) in enumerate(zip(kicks, kick_tabs)):
        if ops is not None:
            w = np.asarray(kick[1], dtype=np.float64).reshape(-1, len(ops))
            regs.append(np.broadcast_to(w, (nq, len(ops))) if len(w) == 1 and j < 2 * len(lrules) else w)
    memo = plan.setdefault("uniq", _Kept())
    if memo.value is None:
        memo.value = {}
    ids, tables = _dedup(list(zip(plan["shapes"], regs)), memo.value)
    arrays: dict[str, np.ndarray] = {}
    if tables:
        count, w, lens, bops = [], [], [], []
        for (ops, _tw), uniq in tables:
            u, nb = len(uniq), len(ops)
            count.append(np.full(u, nb))
            w.append(uniq[:, :nb])
            lens.append(np.tile(np.array([len(br) for br in ops], dtype=np.int64), u))
            bops.append(np.tile(np.array([op for br in ops for op in br], dtype=np.uint32).reshape(-1, 2), (u, 1)))
        arrays["table_ptr"] = np.concatenate([[0], np.cumsum(np.concatenate(count))])
        arrays["branch_w"] = np.concatenate([x.ravel() for x in w])
        rounded = np.concatenate([_f32(x).ravel() for x in w])
        arrays["branch_ptr"] = np.concatenate([[0], np.cumsum(np.concatenate(lens))])
        arrays["branch_ops"] = np.concatenate(bops)
        if plan["twirls"]:
            twirl = np.arange(len(arrays["table_ptr"]) - 1)
            for own, tw in plan["twirls"]:
                twirl[ids[own]] = ids[tw]
            arrays["twirl"] = twirl

    ops, perm = plan["ops"], plan["perm"]
    tab = np.concatenate([ids[own] for own in plan["own"]]) if len(perm) else np.zeros(0, dtype=np.int64)
    if "ops_wire" not in plan or not np.array_equal(tab, plan["tab"]):
        filled = ops
        if len(perm):
            filled = ops.copy()
            filled[plan["site_at"], 3] = tab[perm]
        plan["tab"], plan["ops_wire"] = tab, laid["base_wire"] if filled is laid["base"] else to_bytes(filled, "<u4")

    recs = [f for k in ("flip", "fail", "cross") for f in kinds[k]]
    width = max([f.chains.shape[1] for f, _sq, _instr in blocks] + [c.shape[1] for _r, c, _g, _f in rates if c is not None]
                + [f.chains.shape[1] for f in recs], default=0)  # fmt: skip
    mregs, site_mod, leak_mod, rec_mod = [], [], [], []
    if width or any(f.fire is not None for f, _sq, _instr in live) or any(f is not None for *_r, f in rates):
        for f, _sq, _instr in live:
            has, mrows = _coupled(f, n_chains)
            site_mod.append((has, None if mrows is None else len(mregs)))
            if mrows is not None:
                mregs.append((("mod", mrows.shape[1]), mrows))
    for f, (p, at, *_rest), (_rate, chains, gains, fire) in zip(kinds["leak"], leaks, rates):
        has, mrows = np.zeros(len(at), dtype=bool), None
        if chains is not None:
            has, mrows = _coupled(f, n_chains, gains=None if gains is not None else 1.0)
        leak_mod.append((has, None if mrows is None else len(mregs)))
        if mrows is not None:
            mregs.append((("mod", mrows.shape[1]), mrows))
    n_ro, n_rs = len(plan["ro"]), len(plan["fail"])
    written = np.zeros(n_ro + n_rs, dtype=np.int64)
    at_rows, cross_at = [], n_ro + n_rs
    for f in recs:
        if f.kind == "cross":
            rows, cross_at = cross_at + np.arange(len(f.at)), cross_at + len(f.at)
        else:
            rows = np.searchsorted(plan["ro"], f.at) if f.kind == "flip" else n_ro + np.searchsorted(plan["fail"], f.at)
            np.add.at(written, rows, 1)
        at_rows.append(rows)
        if f.chains.shape[1]:
            has, mrows = _coupled(f, n_chains, fire=False)
            rec_mod.append((rows[has], None if mrows is None else len(mregs)))
            if mrows is not None:
                mregs.append((("mod", mrows.shape[1]), mrows))
    umods = plan.setdefault("umods", _Kept())
    if umods.value is None:
        umods.value = {}
    mids, mods = _dedup(mregs, umods.value)
    if mods:
        lens, chain, gain, fire = [], [], [], []
        for (_mod, cols), u in mods:
            w = (cols - 2) // 2
            on = u[:, :w] >= 0
            lens.append(on.sum(axis=1))
            chain.append(u[:, :w][on])
            gain.append(u[:, w : 2 * w][on])
            fire.append(u[:, 2 * w :])
        arrays["mod_ptr"] = np.concatenate([[0], np.cumsum(np.concatenate(lens))])
        arrays["mod_chain"] = np.concatenate(chain).astype(np.int64)
        arrays["mod_gain"] = np.concatenate(gain)
        fire = np.concatenate(fire)
        if (fire[:, 0] >= 0).any():
            arrays["mod_fire"] = np.where(fire[:, :1] >= 0, fire, [[NONE, 0]]).astype(np.int64)

    def modsets(marks: list) -> np.ndarray:
        out = []
        for has, m in marks:
            one = np.zeros(len(has), dtype=np.int64)
            if m is not None:
                one[has] = 1 + mids[m]
            out.append(one)

        return _cat(out, np.int64)

    if mods and rec_mod:
        rm = np.zeros(cross_at, dtype=np.int64)
        for rows, m in rec_mod:
            if m is not None:
                if (rows < n_ro + n_rs).any() and (written[rows[rows < n_ro + n_rs]] > 1).any():
                    # (p + q - 2pq) M is not p M + q M, so two pieces on one record would each need a row
                    Check.fail(
                        "record row",
                        "be flipped or failed by one piece when a hidden chain moves it",
                        int(rows[0]),
                        "Attach one of the two pieces that flip or fail this record.",
                    )
                rm[rows] = 1 + mids[m]
        if rm.any():
            arrays["rec_mod"] = rm
    if mods and site_mod:
        sm = modsets(site_mod)[perm]
        if sm.any():
            arrays["site_mod"] = sm

    if len(plan["ro"]):
        r = np.zeros((n_ops, 2))
        for f in kinds["flip"]:
            _flip(r, f.at, f.weights)
        arrays["readouts"] = r[plan["ro"]]
    if len(plan["fail"]):
        r = np.zeros((n_ops, 2))
        for f in kinds["fail"]:
            _flip(r, f.at, f.weights)
        arrays["resets"] = r[plan["fail"]]
    if len(plan["xtalk"]):
        k = len(plan["xtalk"])
        arrays["xtalk"], arrays["xtalk_p"] = plan["xtalk"], _cat(
            [f.weights for f in kinds["cross"]], np.float64
        ).reshape(k, 2)

    if out.chain_spec:
        arrays["chain_spec"] = np.asarray(out.chain_spec)
        arrays["spec_ptr"] = np.concatenate([[0], np.cumsum([len(lv) for lv, _init in out.specs])])
        arrays["spec_level"] = np.concatenate([lv for lv, _init in out.specs])
        arrays["spec_init"] = np.concatenate([init for _lv, init in out.specs])
        if any(v >= 0 for v in out.chain_view):
            arrays["chain_view"] = np.where(np.asarray(out.chain_view) >= 0, out.chain_view, NONE)
    if out.mats:
        arrays["mat_ptr"] = np.concatenate([[0], np.cumsum([m.size for m in out.mats])])
        arrays["mats"] = np.concatenate([m.ravel() for m in out.mats])

    if plan["n_leak"]:
        arrays["leak_rate"] = np.concatenate([rate for rate, _c, _g, _f in rates])
        lm = modsets(leak_mod)
        if lm.any():
            arrays["leak_mod"] = lm
    if lrules:
        leak_q = np.zeros((len(lrules), nq, 3))
        leak_hop, leak_mclear = np.zeros((len(lrules), nq)), np.zeros((len(lrules), nq))
        hop_to = np.arange(len(lrules))
        for c, rules in enumerate(lrules):
            for j, name in enumerate(("seep", "read1", "reset_clear")):
                leak_q[c, :, j] = rules[name]
            if rules.get("hop") is not None:
                leak_hop[c] = rules["hop"]
            if rules.get("mclear") is not None:
                leak_mclear[c] = rules["mclear"]
            hop_to[c] = rules.get("hop_to", c)
        leak_kick = np.full((len(lrules), nq, 2), NONE, dtype=np.uint32)
        for j, reg in enumerate(plan["kick_reg"][: 2 * len(lrules)]):
            if reg is not None:
                leak_kick[j // 2, :, j % 2] = ids[reg]
        arrays["leak_q"], arrays["leak_kick"] = leak_q.reshape(-1, 3), leak_kick.reshape(-1, 2)
        if by_pair:
            rows = []
            for i, (c, (out_q, partner, _x, _z)) in enumerate(by_pair):
                row = np.full((len(out_q), 4), NONE, dtype=np.int64)
                row[:, 0], row[:, 1] = c * nq + out_q, partner
                for j, reg in enumerate(plan["kick_reg"][2 * len(lrules) + 2 * i : 2 * len(lrules) + 2 * i + 2]):
                    if reg is not None:
                        row[:, 2 + j] = ids[reg]
                rows.append(row)
            rows = np.concatenate(rows)
            arrays["leak_kick_pair"] = rows[np.lexsort((rows[:, 1], rows[:, 0]))]
        if leak_hop.any():
            arrays["leak_hop"] = leak_hop.ravel()
        if leak_mclear.any():
            arrays["leak_mclear"] = leak_mclear.ravel()
        if (hop_to != np.arange(len(lrules))).any():
            arrays["leak_hop_to"] = hop_to
        if out.leak_pick_:
            pick = np.eye(len(lrules))
            for c, shares in out.leak_pick_.items():
                pick[c] = 0.0
                pick[c, c : c + len(shares)] = shares
            arrays["leak_pick"] = pick.ravel()

    law = {k: to_bytes(arrays[k], "<f8") for k in _RATES if k in arrays} if exact else None
    wire = {k: to_bytes(v, "<f8" if k in _F8 else "<f4" if k in _RATES else "<u4") for k, v in arrays.items()}
    if "branch_w" in arrays:
        wire["branch_w"] = to_bytes(rounded, "<f4")
    wire.update(plan["wire"], ops=plan["ops_wire"])
    try:
        program = _core.Program(nq, wire, plan["last"].value, law)
    except QliffError as e:
        hit = re.match(r"op (\d+) (must .*)", str(e), re.S)
        if hit is None:
            raise
        i = int(hit.group(1))
        j = i if plan["order"] is None else int(plan["order"][i])
        piece = pieces[int(plan["by"][j])]
        qubits = tuple(int(x) for x in ops[i, 1:3] if x != NONE)
        if j < n_ops:
            where = f"{circuit.instructions[int(s.instr[j])][0]} on qubits {qubits}"
        elif ops[i, 0] & 0xFF == K_STEP:
            where = f"{_who(piece)}'s step of chains {qubits}"
        else:
            at = j if plan["key"] is None else int(plan["key"][j] // 3)
            by = f"by {circuit.instructions[int(s.instr[at])][0]}" if at < n_ops else "at the end"
            where = f"{_who(piece)} {by} on qubits {qubits}"
        raise QliffError(f"{where} {hit.group(2)}") from None

    plan["last"].value = program
    if not s.piece:
        sites = Sites(pieces, plan)
        sites.clocks = tuple(getattr(out, "clocks", ()))
        circuit.sites = sites

    return program
