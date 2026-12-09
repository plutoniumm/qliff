"""
Decoupling: echo pulses in a circuit's waits, above all beside a read, flip the sign of later Z turns (`Stark`, `ZZ`,
`Detune`) so the turns cancel. XY4 (X Y X Y) also cancels the pulses' own over-rotations to first order, and the pulses
multiply to the identity (Y X Y X = -1, a global phase).
"""

from __future__ import annotations

import bisect

import numpy as np

from ..._abi import NONE
from ..._lower import schedule
from ._common import averaged, bare, coupled, dressed, laid, layers, reads, rebuilt, sampled, tried, wrong
from .score import SHOTS

_PULSES = {
    "XX": ("X", "X"),
    "XY4": ("X", "Y", "X", "Y"),
}


def _windows(noisy) -> list[dict]:
    """
    The waits of a noisy circuit an echo fits in, one per (qubit, wait): a wait through a coupled neighbour's read (with
    the middle of its first such read), or through two layers or more. Each holds its start and end, its layers that
    hold an op, and the rows of its qubit's ops before and after it.
    """
    s = laid(noisy)
    near, out = coupled(s), []
    ops = [[] for _ in range(s.num_qubits)]
    two = s.b != NONE
    for i in range(s.num_ops):
        for q in (int(s.a[i]), int(s.b[i])) if two[i] else (int(s.a[i]),):
            ops[q].append((int(s.layer[i]), float(s.t0[i]), float(s.t0[i] + s.dt[i]), int(s.instr[i])))
    full = set(s.layer.tolist())
    beside = {}
    for r in reads(s).tolist():
        for q in np.flatnonzero(near[s.a[r]]).tolist():
            beside.setdefault((q, int(s.layer[r])), float(s.t0[r] + s.dt[r] / 2))
    for q in range(s.num_qubits):
        for lo, hi in zip(ops[q], ops[q][1:]):
            idle = [x for x in range(lo[0] + 1, hi[0]) if x in full]
            # one echo per wait, on its first read
            read = next((x for x in idle if (q, x) in beside), None)
            if idle and (read is not None or len(idle) >= 2):
                mid = None if read is None else beside[q, read]
                out.append(
                    {
                        "qubit": q,
                        "mid": mid,
                        "span": (lo[2], hi[1]),
                        "idle": idle,
                        "prev": lo[3],
                        "next": hi[3],
                    }
                )

    return out


def _times(w: dict, n: int) -> list[float]:
    # n pulses T / n apart, the train shifted (by at most T / 2n) so one lands on the read's middle
    (a, b), T = w["span"], w["span"][1] - w["span"][0]
    p = a + T / (2 * n) + T / n * np.arange(n)

    return (p if w["mid"] is None else p + w["mid"] - p[np.argmin(abs(p - w["mid"]))]).tolist()


def _layers(w: dict, n: int, t0, t1) -> list:
    times, left, on = _times(w, n), list(w["idle"]), []
    first = None if w["mid"] is None else int(np.argmin([abs(t - w["mid"]) for t in times]))
    read = None if w["mid"] is None else next(x for x in left if t0[x] <= w["mid"] <= t1[x])
    if read is not None:
        left.remove(read)
    for k, t in enumerate(times):
        if k == first:
            on.append((read, t))
        elif left:
            L = min(left, key=lambda x: max(t0[x] - t, t - t1[x], 0.0))
            left.remove(L)
            on.append((L, t))
        else:
            on.append((None, t))

    return sorted(on, key=lambda x: (x[0] is None, x[1]))


def _echoed(noisy, chosen: list[dict], _first: bool = False):
    """
    The noisy circuit with an echo of its "kind" ("XX" or "XY4", XX in a wait under four layers) in each chosen wait:
    one pulse at the read's middle and the rest each delayed inside the layer nearest its time. A wait whose layers run
    out closes with a pulse before its qubit's next op, and a pulse the layering puts elsewhere moves its wait's pulses
    to the wait's first layers.
    """
    circuit, noises = bare(noisy)
    s = laid(noisy)
    t0, t1 = layers(s)
    first = {}
    for L, r in zip(s.layer.tolist(), s.instr.tolist()):
        first[L] = min(first.get(L, r), r)
    ticks = [i for i, (name, _t, _a) in enumerate(circuit.instructions) if name == "TICK"]

    def floor(L):
        k = bisect.bisect_left(ticks, first[L]) - 1

        return ticks[k] if k >= 0 else -1

    plan = []
    for wi, w in enumerate(chosen):
        gates = _PULSES[w.get("kind", "XX")] if len(w["idle"]) >= 4 else _PULSES["XX"]
        if w.get("first"):
            k = (
                len(w["idle"])
                if w["mid"] is None
                else 1 + next(j for j, x in enumerate(w["idle"]) if t0[x] <= w["mid"] <= t1[x])
            )
            k = max(2, k + k % 2)
            gates = ("X",) * k  # an even train of X's is the identity
            on = [(x, w["mid"] if t0[x] <= (w["mid"] or -1) <= t1[x] else t0[x]) for x in w["idle"][:k]]
            on += [(None, 0.0)] * (k - len(on))
        else:
            on = _layers(w, len(gates), t0, t1)
        row = w["prev"]
        for (L, t), g in zip(on, gates):
            row = row if L is None else max(row, floor(L))
            plan.append((wi, w["qubit"], L, g, t, row))

    def put(widths):
        out, keys = {}, []
        for (_wi, q, L, g, t, row), dx in zip(plan, widths):
            at = out.setdefault(row, [])
            keys.append((row, len(at)))
            late = (
                None
                if L is None or dx is None
                else float(np.clip(t - dx / 2 - t0[L], 0.0, max(t1[L] - t0[L] - dx, 0.0)))
            )
            at.append((g, (q,), late))

        return out, keys

    plain, keys = put([None] * len(plan))
    probe, where = rebuilt(circuit, plain)
    ps = schedule(dressed(probe, noises))
    op = {int(r): i for i, r in enumerate(ps.instr.tolist())}
    hit = [op[where[k]] for k in keys]
    bad = {plan[j][0] for j, i in enumerate(hit) if plan[j][2] is not None and int(ps.layer[i]) != plan[j][2]}
    if bad:
        if _first:

            return _echoed(noisy, [w for i, w in enumerate(chosen) if i not in bad], True)

        return _echoed(noisy, [{**w, "first": True} if i in bad else w for i, w in enumerate(chosen)], True)

    return dressed(rebuilt(circuit, put([float(ps.dt[i]) for i in hit])[0])[0], noises)


def _choose(noisy, shots: int, seed: int, margin: float, target: str) -> tuple:
    if target == "cost":
        return noisy, []

    ws = _windows(noisy)
    base = wrong(noisy, shots, seed, target)
    if not any(v.any() for v in base.values()):
        return noisy, [{"note": "no output error in the shots: nothing for an echo to gain"}]

    rows, best = [], {}
    for q in sorted({w["qubit"] for w in ws}):
        mine = [w for w in ws if w["qubit"] == q]
        for kind in ("XX", "XY4") if all(len(w["idle"]) >= 4 for w in mine) else ("XX",):
            g = tried(lambda: _echoed(noisy, [{**w, "kind": kind} for w in mine]), base, shots, seed, target)
            v, e = averaged(g)
            rows.append(
                {
                    "qubit": q,
                    "kind": kind,
                    "waits": len(mine),
                    "gain": [v, e],
                    "decoders": g,
                }
            )
            if q not in best or v > best[q][0]:
                best[q] = (v, e, kind)
    # small gains under their error bars can add up, so the groups are tried whole
    groups = {
        "significant": [q for q, (v, e, _k) in best.items() if v > margin * e],
        "positive": [q for q, (v, _e, _k) in best.items() if v > 0],
        "all": list(best),
    }
    # fresh shots: the groups were picked on the first ones
    seed2 = seed + 1_000_003
    base, pick, top = wrong(noisy, shots, seed2, target), None, None
    for name, qs in groups.items():
        if not qs or any(qs == groups[n] for n in list(groups)[: list(groups).index(name)]):
            continue
        chosen = [{**w, "kind": best[w["qubit"]][2]} for w in ws if w["qubit"] in qs]
        g = tried(lambda: _echoed(noisy, chosen), base, shots, seed2, target)
        v, e = averaged(g)
        rows.append(
            {
                "group": name,
                "qubits": qs,
                "gain": [v, e],
                "decoders": g,
            }
        )
        if v > margin * e and (top is None or v > top):
            pick, top = chosen, v

    return (_echoed(noisy, pick) if pick else noisy), rows


def echo(
    circuit, noise=None, *, target: str = "outputs", shots: int = SHOTS, seed: int = 0, margin: float = 2.0
) -> tuple:
    """
    Put echo pulses in a circuit's waits where sampling shows they lower the output error. The pulses flip the sign of
    later Z turns (`Stark`, `ZZ`, `Detune`) so the turns cancel, and noiselessly they multiply to the identity.

    **Parameters**

    - `circuit` (Circuit or Both): the circuit.
    - `noise` (Noise or None, default None): noise added to the circuit's own.
    - `target` (str, default "outputs"): "outputs", "distribution", or "cost". By "cost" it keeps no echo, since
      every echo adds pulses.
    - `shots` (int, default 131072): the shots of each comparison.
    - `seed` (int, default 0): the seed of the shots.
    - `margin` (float, default 2.0): the error bars a gain must clear.

    **Returns**

    `tuple`: (the circuit, with its own noise only, rows), a Both of each for a Both. Each row is a dict:

    - per qubit and kind: `qubit`, `kind`, `waits`, `gain` ([mean, error bar]), and `decoders` ({scorer: `Rates`}).
    - per group tried on fresh shots: `group` ("significant", "positive", or "all"), `qubits`, `gain`, and
      `decoders`.
    - with no output error in the shots: one row with a `note`.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.forensics.rewrite import echo
    from qliff.noise import Stark

    ramsey = Circuit(2).R(0, 1).CZ(0, 1).H(0).tick().M(1).tick().H(1).tick().H(0).M(0).observable(0, -1)
    better, rows = echo(ramsey, Stark(0.4), shots=4000, seed=1)
    print(len(better.instructions) - len(ramsey.instructions), rows[-1]["group"], rows[-1]["qubits"])
    ```
    """
    return sampled(_choose, circuit, noise, target, shots, seed, margin)
