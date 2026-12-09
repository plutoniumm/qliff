"""
A statistical search over a circuit's gate order and timing: simulated annealing whose moves swap two-qubit gates on a
qubit between its reset and its read or shift a gate across a tick, each kept only while the circuit stays `equivalent`.
The target's `score` (the malignant-set logical rate by default) drives it.
"""

from __future__ import annotations

import math
import time
from typing import NamedTuple

import numpy as np

from ...both import Both
from ...circuit import Circuit
from ...decoders import mwpm
from ...simulator import CLIFFORD_OPS, GATES_1, GATES_2
from .score import DRAWS, SAMPLES, SHOTS, Score, _both, _dressed, _same_law, _split, law, score


class Annealed(NamedTuple):
    """
    What `anneal` did: the start's score and the best circuit's, the moves it made, and the time it took. `anneal`
    returns one.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.forensics.rewrite import anneal
    from qliff.noise import Depolarize, Readout

    ghz = Circuit(5).H(2).CX(2, 1).CX(2, 3).CX(1, 0).CX(3, 4).tick().M(0, 1, 2, 3, 4)
    ghz.observable(0, -5, -4, -3, -2, -1)
    _better, report = anneal(ghz, Depolarize(2e-3) + Readout(5e-3), steps=10, seed=1)
    print(report.steps, report.kept, report.scored)
    ```
    """

    before: Score
    """`Score`: the start's score."""
    after: Score
    """`Score`: the best circuit's score."""
    steps: int
    """`int`: the moves tried."""
    kept: int
    """`int`: the moves taken."""
    scored: int
    """`int`: the distinct circuits checked, each scored once."""
    seconds: float
    """`float` (seconds): the time the search took."""


def _ops(circuit) -> list:
    items = []
    for name, targets, arg in circuit.instructions:
        k = 2 if name in GATES_2 else 1 if name in CLIFFORD_OPS else max(len(targets), 1)
        for i in range(0, max(len(targets), 1), k):
            items.append((name, tuple(targets[i : i + k]), arg))

    return items


def _build(src: Circuit, items: list, seq: np.ndarray) -> Circuit:
    # the compiler places each op after the last op on its qubits, so per-qubit order and ticks fix the schedule
    rows = []
    for i in seq.tolist():
        name, targets, arg = items[i]
        if rows and rows[-1][0] == name and arg is None and rows[-1][2] is None and name in CLIFFORD_OPS:
            rows[-1] = (name, rows[-1][1] + targets, None)
        else:
            rows.append((name, targets, arg))
    c = Circuit(src.num_qubits)
    for row in rows:
        c.append(*row)
    c.detectors, c.detector_coords, c.observables = (
        list(src.detectors),
        list(src.detector_coords),
        list(src.observables),
    )

    return c


def equivalent(a, b, noise=None) -> bool:
    """
    Check that circuit `b` can stand in for circuit `a`: the same records and ideal output law (`law`), or the same
    final state with no reads. When `a` has detectors and noise, `b`'s fault distance under that noise must not be
    below `a`'s.

    **Parameters**

    - `a` (Circuit): the circuit to stand in for.
    - `b` (Circuit): the candidate. Its own noise is left out.
    - `noise` (Noise or None, default None): noise added to `a`'s own, for the distance check.

    **Returns**

    `bool`: True when `b` can stand in for `a`.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.forensics.rewrite import equivalent

    line = Circuit(3).H(0).CX(0, 1).CX(1, 2).M(0, 1, 2)
    star = Circuit(3).H(0).CX(0, 1).CX(0, 2).M(0, 1, 2)
    pair = Circuit(3).H(0).CX(0, 1).M(0, 1, 2)
    print(equivalent(line, star), equivalent(line, pair))
    ```
    """
    from ..faults import distance

    a, noise, _own = _split(a, noise)
    b = b.bare()
    if not _same_law(a, b):
        return False

    if noise is None or not a.detectors:
        return True

    da, db = distance(a.noise(noise).dem()), distance(b.noise(noise).dem())

    return db is None or (da is not None and db.weight >= da.weight)


class _Moves:
    """
    The items of one circuit and the moves on their order that keep each qubit's resets and reads in place.
    """

    def __init__(self, items: list, rng):
        self.items, self.rng = items, rng
        free = [n in GATES_1 | GATES_2 and a is None for n, _t, a in items]
        self.is2 = np.array([f and n in GATES_2 and len(set(t)) == 2 for f, (n, t, _a) in zip(free, items)], dtype=bool)
        self.two, self.free = np.flatnonzero(self.is2), np.flatnonzero(free)
        self.ticks = np.array([n == "TICK" for n, _t, _a in items], dtype=bool)
        on: dict[int, list] = {}
        for i, (_n, t, _a) in enumerate(items):
            for q in t:
                on.setdefault(q, []).append(i)
        self.on = {q: np.asarray(v, dtype=np.int64) for q, v in on.items()}

    def _crosses(self, pos: np.ndarray, i: int, lo: int, hi: int, skip=()) -> bool:
        for r in self.items[i][1]:
            v = self.on[r]
            between = v[(pos[v] > lo) & (pos[v] < hi)]
            if not self.is2[np.setdiff1d(between, skip)].all():
                return True

        return False

    def reorder(self, seq: np.ndarray):
        rng = self.rng
        pos = np.empty(len(seq), np.int64)
        pos[seq] = np.arange(len(seq))
        g = int(rng.choice(self.two))
        q = self.items[g][1][rng.integers(2)]
        on = self.on[q][np.argsort(pos[self.on[q]])]
        k = int(np.flatnonzero(on == g)[0])
        lo, hi = k, k
        while lo > 0 and self.is2[on[lo - 1]]:
            lo -= 1
        while hi + 1 < len(on) and self.is2[on[hi + 1]]:
            hi += 1
        mates = [int(j) for j in on[lo : hi + 1] if j != g]
        if not mates:
            return None

        h = mates[rng.integers(len(mates))]
        a, b = sorted((int(pos[g]), int(pos[h])))
        if self._crosses(pos, g, a, b, (g, h)) or self._crosses(pos, h, a, b, (g, h)):
            return None

        new = seq.copy()
        new[pos[g]], new[pos[h]] = h, g

        return new

    def shift(self, seq: np.ndarray):
        pos = np.empty(len(seq), np.int64)
        pos[seq] = np.arange(len(seq))
        i = int(self.rng.choice(self.free))
        p, lo, hi = int(pos[i]), -1, len(seq)
        for r in self.items[i][1]:
            v = pos[self.on[r]]
            lo, hi = max(lo, int(v[v < p].max(initial=-1))), min(hi, int(v[v > p].min(initial=len(seq))))
        ticks = [t for t in np.flatnonzero(self.ticks[seq]).tolist() if lo < t < hi]
        if not ticks:
            return None

        t = ticks[self.rng.integers(len(ticks))]
        rest = np.delete(seq, p)

        return np.insert(rest, t, i)


def anneal(circuit, noise=None, *, seconds: float = 600.0, steps: int | None = None, hot: float = 0.1, cold: float = 0.005,
           shift: float = 0.3, seed: int = 0, target: str = "outputs", outputs=None, decoder=mwpm, samples: int = SAMPLES,
           shots: int = SHOTS, draws: int = DRAWS) -> tuple:  # fmt: skip
    """
    Search a circuit's gate order and timing by simulated annealing, scored by `score`, with only moves that keep the
    ideal output law and the fault distance. The temperature falls from `hot` to `cold`, in units of log `Score.value`.

    **Parameters**

    - `circuit` (Circuit or Both): the circuit. A Both searches each basis on its own.
    - `noise` (Noise or None, default None): noise added to the circuit's own.
    - `seconds` (float, default 600.0, seconds): the time the search may take.
    - `steps` (int or None, default None): the moves to try. None tries moves until `seconds` runs out.
    - `hot` (float, default 0.1): the starting temperature.
    - `cold` (float, default 0.005): the final temperature.
    - `shift` (float, default 0.3): the share of moves that shift a gate across a tick.
    - `seed` (int, default 0): the seed of the moves.
    - `target`, `outputs`, `decoder`, `samples`, `shots`, `draws`: how each circuit is scored, as in `score`.

    **Returns**

    `tuple`: (the best circuit, with its own noise, `Annealed`). A Both of each for a Both.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.forensics.rewrite import anneal, equivalent
    from qliff.noise import Depolarize, Readout

    ghz = Circuit(5).H(2).CX(2, 1).CX(2, 3).CX(1, 0).CX(3, 4).tick().M(0, 1, 2, 3, 4)
    ghz.observable(0, -5, -4, -3, -2, -1)
    noise = Depolarize(2e-3) + Readout(5e-3)
    better, report = anneal(ghz, noise, steps=10, seed=1)
    print(f"{report.before.value:.4f} {report.after.value:.4f}", equivalent(ghz, better, noise))
    ```
    """
    options = dict(target=target, outputs=outputs, decoder=decoder, samples=samples, shots=shots, draws=draws)
    if isinstance(circuit, Both):
        return _both(
            anneal, circuit, noise, seconds=seconds, steps=steps, hot=hot, cold=cold, shift=shift, seed=seed, **options
        )

    t0 = time.time()
    circuit, noise, own = _split(circuit, noise)
    rng = np.random.default_rng(seed)
    items = _ops(circuit)
    seq = np.arange(len(items))
    moves = _Moves(items, rng)
    ref = law(circuit)
    start = score(circuit, noise, **options)
    floor = start.distance
    cur, cur_s = seq, start
    best, best_s = seq, start
    seen = {seq.tobytes(): start}
    k = kept = 0
    while (steps is None or k < steps) and time.time() - t0 < seconds:
        frac = k / steps if steps else (time.time() - t0) / seconds
        temp = hot * (cold / hot) ** frac
        k += 1
        new = None
        for _ in range(200):  # most draws on a full schedule hit a reset: redraw, which costs no score
            new = (
                moves.shift(cur)
                if (len(moves.free) and rng.random() < shift) or not len(moves.two)
                else moves.reorder(cur)
            )
            if new is not None:
                break
        if new is None:
            break
        key = new.tobytes()
        s = seen.get(key)
        if s is None:
            cand = _build(circuit, items, new)
            s = score(cand, noise, **options) if law(cand) == ref else None
            if s is not None and floor is not None and (s.distance is not None and s.distance < floor):
                s = None
            seen[key] = s
        if s is None:
            continue
        delta = math.log(max(s.value, 1e-300)) - math.log(max(cur_s.value, 1e-300))
        if delta <= 0 or rng.random() < math.exp(-delta / temp):
            cur, cur_s = new, s
            kept += 1
            if s.value < best_s.value:
                best, best_s = new, s

    return _dressed(_build(circuit, items, best), own), Annealed(
        start, best_s, k, kept, len(seen) - 1, time.time() - t0
    )
