"""
Magic-state preparation: `inject` grows the rotated surface code around one qubit in the T state,
`cultivate` checks the T-type logical Clifford of the d = 3 color code and keeps clean shots. Both give
bare circuits: attach the noise, as `.noise(SI1000(p))`.
"""

from __future__ import annotations

import numpy as np

from .._util import Check
from ..both import Both
from .surface import surface

_BLOCH = {
    "T": {"X": 2**-0.5, "Y": 2**-0.5},
    "S": {"Y": 1.0},
}
_DAG = {"T": "T_DAG", "S": "S_DAG"}
_ONE = {"H", "S", "S_DAG", "X", "Y", "Z", "T", "T_DAG"}
_STEANE = ((6, 2, 4, 0), (2, 6, 5, 1), (4, 5, 6, 3))
_LINE = (2, 4, 5)


def _round(checks: list, slots: list, anc: list) -> list:
    steps = [[] for _ in range(max(map(max, slots)) + 1)]
    for a, check, slot in zip(anc, checks, slots):
        for (q, letter), k in zip(check, slot):
            steps[k].append(({"X": "CX", "Z": "CZ"}[letter], (a, q)))
    layers = [[("H", tuple(anc))]]
    for step in steps:
        merged: dict = {}
        for g, t in step:
            merged[g] = merged.get(g, ()) + t
        layers.append(list(merged.items()))

    return layers + [[("H", tuple(anc))], [("MR", tuple(anc))]]


def _read(read: int, rep: list, flip: bool) -> list:
    # Y reads as CX between S_DAG and S
    ys = tuple(q for q, letter in rep if letter == "Y")
    gates = {"X": "CX", "Y": "CX", "Z": "CZ"}
    layers = [[("R", (read,))], [("H", (read,))], [("S_DAG", ys)] if ys else []]
    layers += [[(gates[letter], (read, q))] for q, letter in rep]
    layers += [
        [("S", ys)] if ys else [],
        [("H", (read,))] + ([("X", (read,))] if flip else []),
        [("M", (read,))],
    ]

    return [layer for layer in layers if layer]


def _circuit(layers: list, detectors: list):
    from ..circuit import Circuit

    c = Circuit()
    for layer in layers:
        for g, t in layer:
            c.append(g, t)
        c.tick()
    for recs in detectors:
        c.detector(*recs)
    c.observable(0, -1)

    return c


def inject(distance: int, *, rounds: int = 2, magic: str = "T") -> Both:
    """
    Build T-state injection: a rotated surface code grown around a center qubit in the `magic` state, with its row
    in |+> and the rest in |0>. `rounds` rounds, one more round and a read of the logical on a qubit of its own
    follow, and every detector post-selects.

    **Parameters**

    - `distance` (int): the distance of the rotated surface code, at least 2.
    - `rounds` (int, default 2): the number of rounds before the last one.
    - `magic` (str, default "T"): "T", or "S" as a Clifford stand-in.

    **Returns**

    `Both` {"X": Circuit, "Y": Circuit}: the circuits that read the logical X and the logical Y, for
    `magic_error`.

    **Raises**

    - `ValueError`: `magic` is not "T" or "S", or `distance` is below 2.

    **Example**

    ```python run
    from qliff.codes import inject
    from qliff.noise import SI1000

    print(inject(3).noise(SI1000(1e-3)))
    ```
    """
    Check.one_of(magic, "magic", _BLOCH)
    d = distance
    code = surface(d)
    n, m = code.num_qubits, len(code.checks)
    anc, read, mid = list(range(n, n + m)), n + m, d // 2
    q0, row, col = (
        mid * d + mid,
        [mid * d + c for c in range(d)],
        [r * d + mid for r in range(d)],
    )
    # a row and a column through q0 are X and Z logicals, so the first round keeps q0's state
    plus = set(row)
    layers = [
        [("R", tuple(range(read + 1)))],
        [("H", tuple(sorted(plus)))],
        [(magic, (q0,))],
    ]
    rnd = _round(code.checks, code.slots, anc)
    layers += rnd * rounds
    fixed = [
        j
        for j, check in enumerate(code.checks)
        if q0 not in dict(check) and all((q in plus) == (letter == "X") for q, letter in check)
    ]
    total = (rounds + 1) * m + 1
    dets = [[j - total] for j in fixed]
    dets += [[t * m + j - total, (t + 1) * m + j - total] for t in range(rounds) for j in range(m)]
    reps = {
        "X": [(q, "X") for q in row],
        "Y": [(q, "Y" if q == q0 else "X") for q in row] + [(q, "Z") for q in col if q != q0],
    }

    return Both({b: _circuit(layers + rnd + _read(read, rep, False), dets) for b, rep in reps.items()})


def cultivate(*, checks: int = 1, magic: str = "T") -> Both:
    """
    Build the check stage of T-state cultivation in the d = 3 color code (arXiv:2409.17595): the `magic` state is
    encoded unitarily, then `checks` double checks of its H_XY (T on every qubit, X^7 read twice, T_DAG on every
    qubit) run, each followed by a round of the six checks. A last round and a read of the logical end it, and
    every measurement but the read is a detector.

    **Parameters**

    - `checks` (int, default 1): the number of double checks, at least 0.
    - `magic` (str, default "T"): "T", or "S" as a Clifford stand-in.

    **Returns**

    `Both` {"X": Circuit, "Y": Circuit}: the circuits that read the logical X and the logical Y, for
    `magic_error`.

    **Raises**

    - `ValueError`: `magic` is not "T" or "S", or `checks` is below 0.

    **Example**

    ```python run
    from qliff.codes import cultivate
    from qliff.noise import SI1000

    print(cultivate().noise(SI1000(1e-3)))
    ```
    """
    Check.one_of(magic, "magic", _BLOCH)
    Check.at_least(checks, "checks", 0)
    data, a, anc, read = tuple(range(7)), 7, list(range(8, 14)), 14
    stabs = [[(q, "X") for q in g] for g in _STEANE] + [[(q, "Z") for q in g] for g in _STEANE]
    layers = [[("R", tuple(range(15)))], [("H", (2,))], [(magic, (2,))], [("CX", (2, 4)), ("H", (0, 1, 3))],
              [("CX", (2, 5))], [("CX", (0, 2, 1, 5, 3, 4))], [("CX", (0, 4, 1, 2, 3, 6))], [("CX", (0, 6, 3, 5))], [("CX", (1, 6))]]  # fmt: skip
    rnd = _round(stabs, [range(4)] * 3 + [range(4, 8)] * 3, anc)
    # with T on every qubit, X^7 is (T_DAG X T)^7, the logical (X + Y) / sqrt 2, so the T state reads +1
    read_x = [
        [("H", (a,))],
        *([("CX", (a, q))] for q in data),
        [("H", (a,))],
        [("MR", (a,))],
    ]
    check = [[(magic, data)], *read_x, *read_x, [(_DAG[magic], data)]]
    layers += rnd + (check + rnd) * int(checks)
    m = 6 * (int(checks) + 2) + 2 * int(checks)
    dets = [[r - m - 1] for r in range(m)]
    # the logical Y is i X Z on the line: -Y^3, read with its sign flipped
    reps = {
        "X": ([(q, "X") for q in _LINE], False),
        "Y": ([(q, "Y") for q in _LINE], True),
    }

    return Both({b: _circuit(layers + rnd + _read(read, rep, flip), dets) for b, (rep, flip) in reps.items()})


def magic_error(
    circuits,
    shots: int = 100_000,
    *,
    seed: int | None = None,
    magic: str = "T",
    chunk: int = 1 << 21,
) -> tuple:
    """
    Estimate the kept share and the infidelity of post-selected magic states from weighted shots. A shot is kept
    when no detector fires, and each circuit's last record is its logical read.

    **Parameters**

    - `circuits` (`Both` {"X": Circuit, "Y": Circuit}): the circuits `inject` or `cultivate` builds, with
      their noise attached. "S" needs only "Y".
    - `shots` (int, default 100000): the number of shots per circuit.
    - `seed` (int or None, default None): the seed. None draws a fresh one.
    - `magic` (str, default "T"): the ideal state, "T" or "S".
    - `chunk` (int, default 2**21): the most shots sampled at once, which bounds the memory used.

    **Returns**

    `tuple` of four floats: the kept share, its standard error, the infidelity of the kept states with
    the ideal `magic` state, and its standard error.

    **Example**

    ```python run
    from qliff.codes import inject, magic_error
    from qliff.noise import SI1000

    kept, kept_err, infidelity, err = magic_error(inject(3).noise(SI1000(1e-3)), 2000, seed=1)
    print(round(kept, 2), round(infidelity, 3))
    ```
    """
    kept, err, var_k, var_e = [], 0.0, [], 0.0
    for i, (b, nb) in enumerate(_BLOCH[magic].items()):
        sums = np.zeros(5)  # sum of b = w keep, a = b (-1)^obs, b^2, a b, n
        for j, lo in enumerate(range(0, int(shots), chunk)):
            s = circuits[b].sample(
                min(chunk, int(shots) - lo),
                seed=None if seed is None else seed * 7919 + i * 104729 + j,
                records=True,
            )
            wk = s.weights * ~s.detectors.any(axis=1)
            wa = wk * (1 - 2 * s.records[:, -1].astype(np.float64))
            sums += (wk.sum(), wa.sum(), (wk * wk).sum(), (wa * wk).sum(), len(wk))
        sb, sa, sbb, sab, n = sums
        B, A = sb / n, sa / n
        e = A / B
        # the ratio's delta method: var(a - e b) / (n B^2), with a^2 = b^2
        var_ratio = (sbb / n - 2 * e * sab / n + e * e * sbb / n) / (n * B * B)
        kept.append(B)
        var_k.append((sbb / n - B * B) / n)
        err += nb * e
        var_e += nb * nb * var_ratio
    k = len(kept)

    return (
        sum(kept) / k,
        float(np.sqrt(sum(var_k))) / k,
        (1 - err) / 2,
        float(np.sqrt(var_e)) / 2,
    )
