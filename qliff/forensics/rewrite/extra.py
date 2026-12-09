"""
Extra qubits for any Clifford circuit on a chip (`extra`): a flag, a helper, or a leak swap on a spare chip qubit
coupled to one of the circuit's trouble spots. Greedy: each candidate is scored on the target (`score`), and the best is
kept while it beats the circuit without it and sampling on the same seeds agrees.
"""

from __future__ import annotations

import math
import time
from typing import NamedTuple

import numpy as np

from ... import _abi, _core
from ..._util import Check, see
from ...both import Both
from ...decoders import mwpm
from ...devices.base import Device, _embed
from ...noise.base import Layout
from ...simulator import CLIFFORD_OPS
from ..faults import budget, malignant
from ..faults.distance import _where
from ..faults.leaks import _ways
from ._common import layout_of
from .score import (
    DRAWS,
    SAMPLES,
    Rates,
    Score,
    _bad_frames,
    _bad_reads,
    _both,
    _copy,
    _fixed_parities,
    _paulis,
    _rref,
    _split,
    _wrongs,
    law,
    score,
)
from .search import _ops

_READS = {"M", "MR"}
_CLEARS = {"R", "MR"}
_PAIRS = {"CX", "CNOT", "CZ"}


class Added(NamedTuple):
    """
    What `extra` did: the qubits it added, the scores before and after, and the time it took. `extra` returns one.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.forensics.rewrite import extra
    from qliff.noise import Depolarize

    fan = Circuit(5).H(0).CX(0, 1).CX(0, 2).CX(0, 3).CX(0, 4).tick().M(0, 1, 2, 3, 4).observable(0, 0, 1)
    layout = [(0, 1), (0, 2), (0, 3), (0, 4), (1, 5), (2, 6), (3, 7), (4, 8), (0, 9), (3, 9), (4, 9)]
    _grown, report = extra(fan, Depolarize(1e-2), layout=layout, steps=2, shots=20_000)
    print(report.seats, [(a["kind"], a["qubit"], a["spare"]) for a in report.added])
    ```
    """

    noise: object
    """`Noise` or Device: the grown circuit's noise, a Device placed on `seats`."""
    seats: list
    """`list[int]`: the chip qubit of each qubit of the grown circuit."""
    records: list
    """`list[int]`: where each record of the start sits in the grown circuit."""
    added: list
    """
    `list[dict]`: one dict per added qubit: `kind` ("flag", "helper", or "leak"), `qubit` (the qubit it serves),
    `chip` (that qubit's chip qubit), `spare` (the new qubit's chip qubit), `score`, and `rates`.
    """
    before: Score
    """`Score`: the start's score."""
    after: Score
    """`Score`: the grown circuit's score."""
    rates: Rates
    """`Rates`: the start against the grown circuit, sampled on the same seeds."""
    seconds: float
    """`float` (seconds): the time it took."""


def _u32(a) -> bytes:
    return _abi.to_bytes(np.asarray(a, dtype=np.uint32).reshape(-1), "u4")


def seat(circuit, layout) -> list:
    """
    Place a circuit on a chip: a chip qubit for each circuit qubit, with every two-qubit gate on a coupler. It tries
    petgraph's VF2 (induced matches) first, then a backtracking search.

    **Parameters**

    - `circuit` (Circuit): the circuit.
    - `layout` (Device, Layout, or list of pairs): the chip's couplers, as a device with a layout, a `Layout`, or
      coupler pairs.

    **Returns**

    `list[int]`: the chip qubit of each circuit qubit.

    **Raises**

    - `ValueError`: `layout` is a Device with no layout, or no placement puts every two-qubit gate on a coupler.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.forensics.rewrite import seat

    line = Circuit(3).H(0).CX(0, 1).CX(1, 2)
    print(seat(line, [(0, 3), (3, 1), (1, 2)]))
    ```
    """
    lay = layout_of(layout)
    pairs = Layout.of(circuit).edges
    used = sorted(set(pairs.ravel().tolist()))
    idx = {q: i for i, q in enumerate(used)}
    small = [[idx[a], idx[b]] for a, b in pairs.tolist()]
    f = _abi.from_bytes(_core.graph_embed(len(used), _u32(small), lay.num_qubits, _u32(lay.edges), 1), "u4")
    found = None
    if len(f):
        on = dict(zip(used, f.tolist()))
        rest = iter(sorted(set(range(lay.num_qubits)) - set(on.values())))
        found = [on[q] if q in on else next(rest, None) for q in range(circuit.num_qubits)]
    else:
        near = [set() for _ in range(lay.num_qubits)]
        for a, b in lay.edges.tolist():
            near[a].add(b)
            near[b].add(a)
        found = _embed(circuit.num_qubits, {tuple(e) for e in pairs.tolist()}, near)
    if found is None or None in found:
        Check.fail(
            "layout",
            "seat the circuit with every two-qubit gate on a coupler",
            f"a chip of {lay.num_qubits} qubits and {len(lay.edges)} couplers",
            "Pass a chip whose couplers fit the circuit's two-qubit gates." + see("rewrite#add-qubits-from-the-chip"),
        )

    return [int(q) for q in found]


def _seats(circuit, noise, lay) -> list:
    pairs = Layout.of(circuit).edges.tolist()
    if isinstance(noise, Device):
        chip = noise._placed(circuit.num_qubits).chip
        if chip is not None:
            return [int(q) for q in chip[: circuit.num_qubits]]

    if circuit.num_qubits <= lay.num_qubits and all(lay.coupled(a, b) for a, b in pairs):
        return list(range(circuit.num_qubits))

    return seat(circuit, lay)


def _on(noise, seats):
    return noise.at(seats) if isinstance(noise, Device) else noise


def _target(a, target: str, outputs) -> tuple:
    if target == "distribution":
        if not a.num_measurements:
            return "paulis", list(law(a))

        return "records", _fixed_parities(law(a)[0], a.num_measurements)

    if outputs is None:
        return "observables", None

    if isinstance(outputs[0], str):
        return "paulis", list(outputs)

    return "records", [tuple(int(r) for r in t) for t in outputs]


def _moved(kind: str, outs, rec: list, n: int):
    if kind == "paulis":
        return [p + "I" * (n - len(p.lstrip("+-i"))) for p in outs]

    if kind == "records":
        return [tuple(rec[r] for r in t) for t in outs]

    return None


def _score(c, noise, kind, outs, rec, options) -> Score:
    return score(c, noise, target="outputs", outputs=_moved(kind, outs, rec, c.num_qubits), **options)


def _fails(c, noise, kind, outs, rec, shots: int, seed: int, decoder) -> np.ndarray:
    o = _moved(kind, outs, rec, c.num_qubits)
    if kind == "paulis":
        return _bad_frames(c, noise, _paulis(o, c.num_qubits), shots, seed)

    if kind == "records":
        c = _copy(c, o, c.detectors)
    if c.detectors:
        return _wrongs(c.noise(noise).sample(shots, seed=seed), decoder)

    return _bad_reads(c, noise, [t for _, t in c.observables], shots, seed).astype(np.float64)


def _paired(xa: np.ndarray, xb: np.ndarray) -> Rates:
    n = math.sqrt(len(xa))

    return Rates(xa.mean(), xa.std() / n, xb.mean(), xb.std() / n, (xa - xb).mean(), (xa - xb).std() / n)


def _project(found, rec: list) -> tuple:
    basis, offset = found
    pick = lambda v: sum((v >> r & 1) << i for i, r in enumerate(rec))  # noqa: E731
    rows = _rref([pick(v) for v in basis])
    v = pick(offset)
    for row in rows:
        if v >> (row.bit_length() - 1) & 1:
            v ^= row

    return rows, v


def _same(a, b, rec: list) -> bool:
    if a.num_measurements:
        return _project(law(b), rec) == law(a)

    clean = type(b)(b.num_qubits)
    for row in b.instructions:
        if row[0] in CLIFFORD_OPS:
            clean.append(*row)
    sim = clean.run(seed=0)
    pad = "I" * (b.num_qubits - a.num_qubits)

    return all(sim.peek(p + pad) == 1 for p in law(a))


def _runs(items: list) -> dict:
    out: dict = {}
    for i, (name, t, _a) in enumerate(items):
        for q in t:
            runs = out.setdefault(q, [[]])
            if name in _PAIRS and len(set(t)) == 2:
                runs[-1].append(i)
            elif runs[-1]:
                runs.append([])

    return {q: [r for r in v if r] for q, v in out.items()}


def _parts(items: list, run: list, q: int) -> list:
    # a flag's two gates cancel only across gates that keep the Pauli it reads
    out = [[run[0]]]
    for i in run[1:]:
        if _drives(items[i], q) == _drives(items[out[-1][-1]], q):
            out[-1].append(i)
        else:
            out.append([i])

    return out


def _drives(item, q: int) -> bool:
    name, t, _a = item

    return name == "CZ" or t[0] == q


class _Cand(NamedTuple):
    kind: str
    qubit: int
    spare: int
    heat: float
    before: dict
    after: dict
    swap: dict


def _spots(cur, noise, kind, outs, rec, decoder) -> tuple:
    heat: dict = {}
    noisy = cur.noise(noise)
    if kind != "paulis":
        probe = _copy(cur, _moved(kind, outs, rec, cur.num_qubits), cur.detectors) if kind == "records" else cur
        pn = probe.noise(noise)
        sets = malignant(pn, decoder, weight=2 if probe.detectors else 1)
        p = pn.dem().p
        hot = budget(pn, sets).counts[: len(p)] * p
        where = _where(pn)
        for m in np.argsort(-hot)[:32].tolist():
            if hot[m] <= 0:
                break
            for f in where[m]:
                for q in f["qubits"]:
                    heat[q] = heat.get(q, 0.0) + float(hot[m])
    leak: dict = {}
    found = _ways(noisy)
    if found is not None:
        (_way, p, q, *_rest), *_ = found
        for x, w in zip(q.tolist(), p.tolist()):
            leak[x] = leak.get(x, 0.0) + w

    return heat, leak


def _candidates(cur, seats, lay, kind, heat, leak, most: int) -> list:
    items = _ops(cur)
    n = cur.num_qubits
    used = set(seats)
    hops = _abi.from_bytes(_core.graph_hops(lay.num_qubits, _u32(lay.edges), _u32(seats)), "u4", (n, lay.num_qubits))
    wired = {q: [c for c in np.flatnonzero(hops[q] == 1).tolist() if c not in used] for q in range(n)}
    runs = _runs(items)
    flags, helpers, swaps = [], [], []
    for q, rs in runs.items():
        long = [part for r in rs for part in _parts(items, r, q) if len(part) >= 3]
        if not long or not wired.get(q):
            continue
        for f in wired[q]:
            new = n
            if kind != "paulis":
                before, after = {}, {}
                for k, r in enumerate(long):
                    x = _drives(items[r[0]], q)
                    reset = [("R", (new,), None)] if k else []
                    if x:
                        after.setdefault(r[0], []).extend(reset + [("CX", (q, new), None)])
                        before.setdefault(r[-1], []).extend([("CX", (q, new), None), ("M", (new,), None)])
                    else:
                        after.setdefault(r[0], []).extend(reset + [("H", (new,), None), ("CX", (new, q), None)])
                        before.setdefault(r[-1], []).extend(
                            [("CX", (new, q), None), ("H", (new,), None), ("M", (new,), None)]
                        )
                flags.append(_Cand("flag", q, f, heat.get(q, 0.0) + 1e-12 * sum(map(len, long)), before, after, {}))
            # a helper copies q's Z, takes the run's later half where coupled, and is uncopied (fan-outs from q only)
            before, after, swap = {}, {}, {}
            for r in long:
                if not all(_drives(items[i], q) for i in r):
                    continue
                take = [i for i in r[len(r) // 2 :] if hops[[p for p in items[i][1] if p != q][0], f] == 1]
                if not take:
                    continue
                before.setdefault(r[0], []).extend(([("R", (new,), None)] if swap else []) + [("CX", (q, new), None)])
                after.setdefault(r[-1], []).append(("CX", (q, new), None))
                for i in take:
                    name, t, arg = items[i]
                    swap[i] = (name, tuple(new if p == q else p for p in t), arg)
            if swap:
                helpers.append(_Cand("helper", q, f, float(sum(map(len, long))), before, after, swap))
    for q in range(n):
        if leak.get(q, 0.0) <= 0 or not wired.get(q):
            continue
        stretches = [[]]
        for i in (i for i, (_n, t, _a) in enumerate(items) if q in t):
            if items[i][0] in _CLEARS:
                stretches.append([])
            else:
                stretches[-1].append(i)
        s = max(stretches, key=len)
        if len(s) < 4:
            continue
        mid = s[len(s) // 2 - 1]
        for f in wired[q]:
            new = n
            out = [
                ("CX", (q, new), None),
                ("CX", (new, q), None),
                ("R", (q,), None),
                ("CX", (new, q), None),
                ("CX", (q, new), None),
            ]
            swaps.append(_Cand("leak", q, f, leak[q] * len(s), {}, {mid: out}, {}))
    pick = lambda c: sorted(c, key=lambda x: -x.heat)[: most * 2]  # noqa: E731

    return pick(flags) + pick(helpers) + pick(swaps)


def _emit(items: list, n: int):
    from ...circuit import Circuit

    c = Circuit(n)
    rows: list = []
    for name, t, arg in items:
        last = rows[-1] if rows else None
        if (
            last
            and last[0] == name
            and arg is None
            and last[2] is None
            and name in CLIFFORD_OPS
            and not set(t) & set(last[1])
        ):
            rows[-1] = (name, last[1] + tuple(t), None)
        else:
            rows.append((name, tuple(t), arg))
    for row in rows:
        c.append(*row)

    return c


def _make(cur, cand: _Cand) -> tuple:
    items = _ops(cur)
    out = []
    for i, it in enumerate(items):
        for x in cand.before.get(i, ()):
            out.append((x, False))
        out.append((cand.swap.get(i, it), True))
        for x in cand.after.get(i, ()):
            out.append((x, False))
    rec, new, m = [], [], 0
    for (name, t, _a), old in out:
        if name in _READS:
            for _ in t:
                (rec if old else new).append(m)
                m += 1
    b = _emit([x for x, _ in out], cur.num_qubits + 1)
    b.detectors = [tuple(rec[r] for r in d) for d in cur.detectors]
    b.observables = [(k, tuple(rec[r] for r in t)) for k, t in cur.observables]
    b.detector_coords = []

    return b, rec, new


def extra(circuit, noise=None, *, target: str = "outputs", outputs=None, layout=None, most: int = 3, steps: int = 4,
          shots: int | None = None, seconds: float = 3000.0, margin: float = 2.0, seed: int = 0, decoder=mwpm,
          samples: int = SAMPLES, draws: int = DRAWS) -> tuple:  # fmt: skip
    """
    Add qubits to a circuit on spare chip qubits, one at a time, while each one lowers the error. A candidate is a
    "flag" that catches a fault spreading over a run of two-qubit gates, a "helper" that takes part of a long fan-out,
    or a "leak" swap that parks a leak-prone qubit's state while it is reset.

    **Parameters**

    - `circuit` (Circuit or Both): the circuit.
    - `noise` (Noise, Device, or None, default None): noise added to the circuit's own. A Device places each new
      qubit's numbers on its chip qubit.
    - `target` (str, default "outputs"): "outputs" or "distribution", as in `score`.
    - `outputs` (list or None, default None): the outputs to score, as in `score`.
    - `layout` (Device, Layout, list of pairs, or None, default None): the chip's couplers. None uses the noise's
      Device.
    - `most` (int, default 3): the candidates confirmed by shots each step, best first.
    - `steps` (int, default 4): the most qubits it adds.
    - `shots` (int or None, default None): the shots of each check. None picks enough for the start's rate.
    - `seconds` (float, default 3000.0, seconds): the time it may take.
    - `margin` (float, default 2.0): the error bars a gain must clear.
    - `seed` (int, default 0): the seed of the shots.
    - `decoder` (callable, default `mwpm`): the decoder of the shots and of the malignant sets.
    - `samples`, `draws`: how each candidate is scored, as in `score`.

    **Returns**

    `tuple`: (the grown circuit, `Added`), a Both of each for a Both. A circuit that came with its own noise gets the
    grown circuit's noise.

    **Raises**

    - `ValueError`: `layout` is None and the noise is not a Device, or `layout` has no seat for the circuit.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.forensics.rewrite import extra
    from qliff.noise import Depolarize

    fan = Circuit(5).H(0).CX(0, 1).CX(0, 2).CX(0, 3).CX(0, 4).tick().M(0, 1, 2, 3, 4).observable(0, 0, 1)
    layout = [(0, 1), (0, 2), (0, 3), (0, 4), (1, 5), (2, 6), (3, 7), (4, 8), (0, 9), (3, 9), (4, 9)]
    grown, report = extra(fan, Depolarize(1e-2), layout=layout, steps=2, shots=20_000)
    print(grown.num_qubits, f"{report.before.value:.4f} {report.after.value:.4f}")
    ```
    """
    options = dict(samples=samples, draws=draws)
    if isinstance(circuit, Both):
        return _both(extra, circuit, noise, target=target, outputs=outputs, layout=layout, most=most, steps=steps, shots=shots,
                     seconds=seconds, margin=margin, seed=seed, decoder=decoder, **options)  # fmt: skip

    t0 = time.time()
    circuit, noise, own = _split(circuit, noise)
    if layout is None and isinstance(noise, Device):
        layout = noise
    if layout is None:
        Check.fail(
            "layout",
            "be given when the noise is not a Device",
            layout,
            "Pass layout=[(0, 1), (1, 2)] (its couplers), a Layout, or a Device."
            + see("rewrite#add-qubits-from-the-chip"),
        )
    lay = layout_of(layout)
    seats = _seats(circuit, noise, lay)
    kind, outs = _target(circuit, target, outputs)
    rec = list(range(circuit.num_measurements))
    cur, cur_n = circuit, _on(noise, seats)
    start = cur_s = _score(cur, cur_n, kind, outs, rec, options)
    shots = shots or int(min(max(4000 / max(start.value, 1e-9), 1e5), 2e6))
    added: list = []
    for _ in range(steps):
        heat, leak = _spots(cur, cur_n, kind, outs, rec, decoder)
        tried = []
        for cand in _candidates(cur, seats, lay, kind, heat, leak, most):
            if time.time() - t0 > seconds:
                break
            b, step_rec, new = _make(cur, cand)
            b_rec = [step_rec[r] for r in rec]
            if not _same(circuit, b, b_rec):
                continue
            basis, _off = law(b) if b.num_measurements else ((), 0)
            b.detectors += [(r,) for r in new if not any(row >> r & 1 for row in basis)]
            b_n = _on(noise, seats + [cand.spare])
            s = _score(b, b_n, kind, outs, b_rec, options)
            if s.distance is not None and start.distance is not None and s.distance < start.distance:
                continue
            bar = 2.0 * math.hypot(s.error, s.serror, cur_s.error, cur_s.serror)
            if s.value < cur_s.value - bar:
                tried.append((s.value, len(tried), s, cand, b, b_rec, b_n))
        kept = None
        for _v, _k, s, cand, b, b_rec, b_n in sorted(tried, key=lambda x: x[:2])[:most]:
            if time.time() - t0 > seconds:
                break
            r = _paired(
                _fails(cur, b_n, kind, outs, rec, shots, seed, decoder),
                _fails(b, b_n, kind, outs, b_rec, shots, seed, decoder),
            )
            if r.diff > margin * r.ediff:
                kept = (s, cand, b, b_rec, b_n, r)
                break
        if kept is None:
            break
        cur_s, cand, cur, rec, cur_n, r = kept
        seats = seats + [cand.spare]
        added.append(
            dict(
                kind=cand.kind,
                qubit=cand.qubit,
                chip=seats[cand.qubit],
                spare=cand.spare,
                score=cur_s.value,
                rates=r._asdict(),
            )
        )
    xa = _fails(circuit, cur_n, kind, outs, list(range(circuit.num_measurements)), shots, seed + 1, decoder)
    xb = xa if cur is circuit else _fails(cur, cur_n, kind, outs, rec, shots, seed + 1, decoder)

    return (cur.noise(cur_n) if own else cur), Added(
        cur_n, seats, rec, added, start, cur_s, _paired(xa, xb), time.time() - t0
    )
