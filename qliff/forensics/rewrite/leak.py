"""
Leakage reduction: after a reset, swap a long-lived coupled qubit's state onto the fresh qubit, reset it, and swap back
(SWAP, R, SWAP, each SWAP as three CX). The reset ends a leak at once, and noiselessly the step is the identity, so
detectors and observables keep their values and meaning.
"""

from __future__ import annotations

import numpy as np

from ..._abi import NONE
from ..._lower import schedule
from ...noise.base import K_MEAS, MR, R
from ._common import averaged, bare, coupled, dressed, kept, laid, rebuilt, sampled, tried, wrong
from .score import SHOTS

_STEP = (("CX", 0, 1), ("CX", 1, 0), ("CX", 0, 1), ("R", 0), ("CX", 0, 1), ("CX", 1, 0), ("CX", 0, 1))


def _places(noisy) -> list[dict]:
    """
    Each layer of resets, with each reset qubit paired to the coupled qubit still in use that has gone longest without a
    reset (never counts as longest). Each qubit is in at most one pair a layer: {"layer", "pairs": [(qubit, reset one,
    row)]}.
    """
    s = laid(noisy)
    near = coupled(s)
    reset = (s.kind == K_MEAS) & np.isin(s.code, (MR, R))
    last_op = np.full(s.num_qubits, -1)
    np.maximum.at(last_op, s.a, s.layer.astype(np.int64))
    two = s.b != NONE
    np.maximum.at(last_op, s.b[two], s.layer[two].astype(np.int64))
    since = np.full(s.num_qubits, -1)
    out = []
    for L in np.unique(s.layer[reset]).tolist():
        here = np.flatnonzero(reset & (s.layer == L))
        fresh = {int(s.a[i]): int(s.instr[i]) for i in here}
        pairs, used = [], set(fresh)
        for a, row in sorted(fresh.items()):
            free = [q for q in np.flatnonzero(near[a]).tolist() if q not in used and last_op[q] > L]
            if free:
                q = min(free, key=lambda q: (since[q], q))
                used.add(q)
                pairs.append((q, a, row))
        since[list(fresh)] = L
        if pairs:
            out.append({"layer": L, "pairs": pairs})

    return out


def _cleared(noisy, chosen: list[dict]):
    """
    The noisy circuit with the swap step on each pair of the chosen reset layers, right after the reset. The step is a
    full SWAP, as qliff has no gate for a chip's cheaper leakage-iSWAP (one pulse, no state swap).
    """
    circuit, noises = bare(noisy)
    at = {}
    for p in chosen:
        for q, a, row in p["pairs"]:
            at.setdefault(row, []).append((q, a))
    # step-major order keeps each layer's gates together, as the noise pieces read a layer
    put = {row: [(g, tuple(qa[i] for i in on), None) for g, *on in _STEP for qa in pairs] for row, pairs in at.items()}

    return dressed(rebuilt(circuit, put)[0], noises)


def _cost(before, after) -> dict:
    """
    The gates and the time a rewrite adds.
    """
    s0, s1 = schedule(before), schedule(after)

    return {
        "ops": int(s1.num_ops - s0.num_ops),
        "seconds": float(s1.duration - s0.duration),
    }


def _choose(noisy, shots: int, seed: int, margin: float, target: str) -> tuple:
    if target == "cost":
        return noisy, []

    base, rows, keep = wrong(noisy, shots, seed, target), [], []
    if not any(v.any() for v in base.values()):
        return noisy, [{"note": "no output error in the shots: nothing for a leak step to gain"}]

    for p in _places(noisy):
        after = _cleared(noisy, [p])
        g = tried(lambda: after, base, shots, seed, target)
        ok = kept(noisy, after) if "refused" not in g else {"ok": False}
        v, e = averaged(g)
        rows.append(
            {
                "layer": p["layer"],
                "pairs": len(p["pairs"]),
                "gain": [v, e],
                "cost": _cost(noisy, after),
                "kept": ok,
                "decoders": g,
            }
        )
        if v > margin * e and ok["ok"]:  # out if it lowers the distance (a swap can spread one fault to two)
            keep.append(p)

    return (_cleared(noisy, keep) if keep else noisy), rows


def leak(
    circuit, noise=None, *, target: str = "outputs", shots: int = SHOTS, seed: int = 0, margin: float = 2.0
) -> tuple:
    """
    Clear leaks by a swap step after resets, where sampling shows it lowers the output error. Each reset layer's step
    is kept when its gain clears `margin` error bars on common seeds and the law and distance hold.

    **Parameters**

    - `circuit` (Circuit or Both): the circuit.
    - `noise` (Noise or None, default None): noise added to the circuit's own.
    - `target` (str, default "outputs"): "outputs", "distribution", or "cost". By "cost" it keeps no step, since
      every step adds gates and time.
    - `shots` (int, default 131072): the shots of each comparison.
    - `seed` (int, default 0): the seed of the shots.
    - `margin` (float, default 2.0): the error bars a gain must clear.

    **Returns**

    `tuple`: (the circuit, with its own noise only, rows), a Both of each for a Both. Each row is a dict:

    - per reset layer: `layer`, `pairs` (the swaps in it), `gain` ([mean, error bar]), `cost` (the "ops" and
      "seconds" it adds), `kept` (whether the law and distance hold, in "ok"), and `decoders` ({scorer: `Rates`}).
    - with no output error in the shots: one row with a `note`.

    **Example**

    ```python run
    from qliff.codes import repetition
    from qliff.forensics.rewrite import leak
    from qliff.noise import Depolarize, Leakage

    memory = repetition(3).memory(3)
    better, rows = leak(memory, Depolarize(1e-3) + Leakage(2e-2, blind=2e-2), shots=4000, seed=1)
    for basis, found in rows.items():
        print(basis, [(r["layer"], r["pairs"], r["kept"]["ok"]) for r in found])
    ```
    """
    return sampled(_choose, circuit, noise, target, shots, seed, margin)
