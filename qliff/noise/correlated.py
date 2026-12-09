"""
Correlated noise: errors that strike several qubits together, and noise with memory. Each piece lowers to hidden chains,
one small Markov chain per shot per source, stepping in time and coupled to the sites near it by the fall-off.
"""

from __future__ import annotations

import math

import numpy as np

from .._util import Check, matmul, see
from .base import Faults, Modifier, Out, Schedule

SHAPES = {
    "exp": lambda x: np.exp(-x),
    "gauss": lambda x: np.exp(-0.5 * x * x),
    "step": lambda x: (x <= 1.0).astype(np.float64),
    "power": lambda x: 1.0 / (1.0 + x) ** 2,
}
STEPS = ("tick", "layer")
MAX_SITES = 2e7


class Correlated:
    """
    The settings every correlated piece (`Crosstalk`, `Level`, `Clock`, `Detune`, `Turn`) shares: how far it reaches and
    when its hidden states move.

    Without a device, the layout is the graph of the circuit's own two-qubit gates.

    **Parameters**

    - `range` (float): how far a piece reaches, in `metric` distance on the layout. 0 reaches only the
      qubit itself, and `math.inf` reaches the whole chip.
    - `shape` (str or function): how it falls off with x = distance / range: "exp" is exp(-x), "gauss"
      is exp(-x^2 / 2), "step" is 1 up to x = 1 and 0 past it, "power" is 1 / (1 + x)^2. A function of
      x returns a number from 0 to 1.
    - `memory` (float, seconds): how long a hidden state lasts.
    - `step` (str or float): when hidden states move: at every "tick" (`Circuit.tick()`), at every
      "layer", or every that many seconds.
    - `metric` (str): "graph" (couplers on the shortest path) or "euclid" (needs qubit positions).
    - `cutoff` (float): a fall-off below this counts as 0, which bounds the reach.

    **Raises**

    - `ValueError`: `shape`, `step` or `metric` is not an allowed word, or `range` or `memory` is
      below 0.

    **Example**

    ```python run
    from qliff.noise import Crosstalk

    print(Crosstalk(0.01, range=2, shape="exp").falloff([0, 1, 2, 3]))
    ```
    """

    def _settings(self, strength, range, memory, shape, step, metric, cutoff) -> dict:
        if not callable(shape):
            Check.one_of(shape, "shape", SHAPES, "Pass shape='exp', or a function of distance over range.")
        if not isinstance(step, (int, float)):
            Check.one_of(step, "step", STEPS, "Pass step='tick', step='layer', or a number of seconds.")
        Check.one_of(metric, "metric", ("graph", "euclid"))
        if not range >= 0.0:
            Check.fail("range", "be 0 or more", range, "Pass range=0 or more (math.inf reaches the whole chip).")
        if not memory >= 0.0:
            Check.fail("memory", "be 0 seconds or more", memory, "Pass memory=0 or more, in seconds.")

        return dict(strength=strength, range=range, memory=memory, shape=shape, step=step, metric=metric, cutoff=cutoff)

    def falloff(self, distance, range=None, cutoff=None) -> np.ndarray:
        """
        The fall-off at these distances, each from 0 to 1: 1 at distance 0, and 0 where it drops below `cutoff`.

        A range of 0 reaches only the qubit itself, and an infinite range reaches every qubit.

        **Parameters**

        - `distance` (float or array): distances on the layout, in `metric` units.
        - `range` (float or None, default None): the reach to use. None uses the piece's own `range`.
        - `cutoff` (float or None, default None): the cutoff to use. None uses the piece's own `cutoff`.

        **Returns**

        `numpy.ndarray`: the fall-off at each distance.

        **Example**

        ```python run
        from qliff.noise import Crosstalk

        print(Crosstalk(0.01, range=1, shape="gauss").falloff([0, 1, 2, 4]))
        ```
        """
        d = np.asarray(distance, dtype=np.float64)
        r = float(self.range if range is None else range)
        cut = self.cutoff if cutoff is None else cutoff
        if r == 0.0:
            return (d == 0.0).astype(np.float64)

        shape = self.shape if callable(self.shape) else SHAPES[self.shape]
        f = (
            np.where(np.isfinite(d), shape(np.where(np.isfinite(d), d, 0.0) / r), 0.0)
            if math.isfinite(r)
            else np.ones(d.shape)
        )

        return np.where(f >= cut, f, 0.0)

    def reach(self, s: Schedule) -> np.ndarray:
        """
        The fall-offs between the circuit's qubits on the device layout.

        **Parameters**

        - `s` (Schedule): the circuit's schedule.

        **Returns**

        `numpy.ndarray`: a (qubits, qubits) array. Row q is what q feels of every qubit, and 0 for a
        qubit out of reach.
        """
        return self.falloff(s.layout.distance(self.metric)[np.ix_(s.chip, s.chip)])

    def steps_at(self, s: Schedule) -> tuple[np.ndarray, np.ndarray]:
        """
        The op rows where hidden states move, and the seconds since the move before.

        A step sits right before its op, row `n_ops` is the end, and the first gap counts from the start.

        **Parameters**

        - `s` (Schedule): the circuit's schedule.

        **Returns**

        `tuple`: (op rows, seconds), two numpy arrays.

        **Raises**

        - `ValueError`: `step="tick"` on a circuit with no ticks, `step="layer"` on a circuit that lists
          its layers out of order, or a `step` in seconds that is not above 0 or makes more than 2e7 steps.
        """
        if self.step == "tick" and not len(s.tick_at):
            Check.fail(
                f'{self.key}(step="tick")',
                "have circuit.tick() marks to step at",
                0,
                'Call circuit.tick() between layers, or pass step="layer" or seconds.'
                + see("circuit#mark-time-with-ticks"),
            )
        if self.step == "layer" and (np.diff(s.layer.astype(np.int64)) < 0).any():
            Check.fail(f'{self.key}(step="layer")', "step a circuit that lists its layers in order", "an op listed after a later layer's",
                       'Put a tick() between gate layers, or pass step="tick".' + see("timing#place-ops-in-layers"))  # fmt: skip
        if isinstance(self.step, str):
            # ticks with no op between share a row: the first takes the whole wait, the rest 0
            at = (
                s.tick_at.astype(np.int64) if self.step == "tick" else np.sort(np.unique(s.layer, return_index=True)[1])
            )

            return at, np.diff(np.append(s.t0, s.duration)[at], prepend=0.0).clip(min=0.0)

        if not self.step > 0.0 or s.duration / self.step > MAX_SITES:
            Check.fail(
                "step",
                f"be more than 0 seconds and make at most {MAX_SITES:g} steps",
                self.step,
                'Pass step="tick" or step="layer".',
            )
        # program order, not time order: an op listed later but starting earlier runs after the step
        at = np.searchsorted(np.maximum.accumulate(s.t0), self.step * np.arange(1, int(s.duration / self.step) + 1))

        return at, np.full(len(at), float(self.step))

    def rho(self, gap: float) -> float:
        """
        The share of a hidden state kept after `gap` seconds: exp(-gap / memory), or 0 when `memory` is 0.

        **Parameters**

        - `gap` (float, seconds): the time since the last step.

        **Returns**

        `float`: the share kept, from 0 to 1.
        """
        return math.exp(-gap / self.memory) if self.memory > 0.0 else 0.0

    def _walk(self, s: Schedule, out: Out, first: int, count: int, matrix) -> np.ndarray:
        at, gap = self.steps_at(s)
        gaps, which = np.unique(np.round(gap, 12), return_inverse=True)
        # longest gap first, so the step that took the whole wait runs before the gap-0 ones on its row
        for i in range(len(gaps) - 1, -1, -1):
            out.steps(at[which == i], first, count, out.matrix(matrix(float(gaps[i]))))

        return at

    def _couple(self, block: Faults, first: int, gain: np.ndarray, out: Out, keep=None, signed=False) -> None:
        if self.where.qubits or self.where.pairs:
            Check.fail(
                self.key,
                "be aimed with of=, not on()",
                self.where.qubits or self.where.pairs,
                "Drop .on(...) and name the pieces it scales with of=." + see("correlated#aim-a-modifier"),
            )
        if not len(block.at):
            return

        piece = getattr(block.piece, "key", "a channel")
        if (block.weights < 0).any() and not signed:
            Check.fail(f"{piece} under {self.key}", "have no signed weights (a hidden rate cannot scale them)", float(block.weights.min()),
                       "Use noise.positive(), or aim the modifier at other pieces with of=." + see("correlated#aim-a-modifier"))  # fmt: skip

        n = len(gain)
        pair, which = np.unique(block.a * n + (block.a if block.b is None else block.b), return_inverse=True)
        g = (gain[pair // n] + gain[pair % n]) / 2.0
        near = np.argsort(-g, axis=1, kind="stable")[:, : int((g > 0).sum(axis=1).max())]
        g = np.take_along_axis(g, near, axis=1)
        # no bound to keep: a site's multiplier saturates at 1 / sum(weights), a fault for sure
        chains, g = np.where(g > 0, first + near, -1)[which], g[which]
        if keep is not None:
            chains[~keep], g[~keep] = -1, 0.0
        block.couple(chains, g)


def expm(q) -> np.ndarray:
    """
    e^Q of a chain's generator Q (rows summing to 0, off the diagonal >= 0): the
    transition matrix over one gap. Scaling and squaring, Taylor to order 16.
    """
    q = np.asarray(q, dtype=np.float64)
    norm = float(np.abs(q).sum(axis=1).max(initial=0.0))
    n = max(0, math.ceil(math.log2(norm)) + 1) if norm > 0.0 else 0  # |Q / 2^n| <= 1/2
    a, out, term = q / 2.0**n, np.eye(len(q)), np.eye(len(q))
    for k in range(1, 17):
        term = matmul(term, a) / k
        out = out + term
    for _ in range(n):
        out = matmul(out, out)
    out = out.clip(min=0.0)

    return out / out.sum(axis=1, keepdims=True)


class Level(Correlated, Modifier):
    """
    A modifier: a hidden level whose state k multiplies the rates of the pieces `of` by `levels[k]`.

    A shot starts in state k with chance `start[k]`, then keeps it, redraws it from `start`, or moves at the rates in
    `moves`.

    **Parameters**

    - `levels` (sequence of float): the multiplier in each state, each 0 or more. With `range=0` it may
      be an array with one row per device qubit.
    - `start` (sequence of float or None, default None): the chance of each start state. None starts
      in state 0.
    - `memory` (float, default inf, seconds): the mean time between redraws from `start`. `math.inf`
      keeps the state for the shot.
    - `moves` (table or None, default None): `moves[i][j]` is the rate per second of a move from state
      i to state j, as in `moves=[[0, a], [b, 0]]` for an onset. Use it in place of `memory`.
    - `range` (float, default inf): `math.inf` gives one level for the whole device, and 0 one for
      each qubit. In between, each qubit is a source, and a site feels each source in reach by its
      fall-off (they multiply).
    - `shape` (str or function, default "exp"): the fall-off with distance (see `Correlated`).
    - `of` (str, list of str, or None, default None): the pieces it scales, by name. None scales every
      other piece.
    - `by` (str, list of str, or None, default None): the pieces whose events (a fault fired, a qubit
      leaked) put the level in its last state.
    - `share` (float or None, default None): for two levels and no `start`, the share of shots that
      start in the second state, between 0 and 1. A fit can search it.
    - `step` (str or float, default "tick"): when the state may move: "tick", "layer", or seconds.
    - `metric` (str, default "graph"): "graph" or "euclid" (see `Correlated`).
    - `cutoff` (float, default 1e-3): a fall-off below this counts as 0.

    **Raises**

    - `ValueError`: `memory` and `moves` are both given, `shape`, `step` or `metric` is not an allowed
      word, or `range` or `memory` is below 0.
    - `ValueError` (at compile): the level is aimed with `on()` or away from gates, `levels`, `share`
      or `moves` is malformed, rows per qubit come without `range=0`, a piece it scales has signed
      weights (unless every level is 0 or 1), or two modifiers push from the same fault sites.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.noise import Depolarize, Level

    # one shot in ten runs at ten times the rate
    c = Circuit(1).X(0).M(0)
    print(c.noise(Depolarize(0.01) + Level((1, 10), start=(0.9, 0.1))).sample(1000, seed=1).counts())
    ```
    """

    rates = ("levels",)
    """The parameters that a fit tunes and `vary` jitters."""
    planned = True
    """True: `modify` reads only what `prepare` kept (see `Modifier.planned`)."""
    kinds = ("site", "flip", "cross", "fail", "leak")
    """The rows it reaches when `of` names no piece: every error (fault sites, record flips, crosstalk flips, reset failures and leak rates)."""

    def __init__(self, levels, start=None, memory=math.inf, moves=None, range=math.inf, shape="exp", *, of=None, by=None, share=None,
                 step="tick", metric="graph", cutoff=1e-3):  # fmt: skip
        by = None if by is None else sorted({by} if isinstance(by, str) else set(by))
        Modifier.__init__(
            self,
            of,
            **self._settings(None, range, memory, shape, step, metric, cutoff),
            levels=levels,
            start=start,
            moves=moves,
            by=by,
            share=share,
        )
        del self.params["strength"]
        if moves is not None and math.isfinite(memory):
            Check.fail("Level", "take memory= or moves=, not both", (memory, moves),
                       "Drop one. A redraw from start at rate 1 / memory is moves=(ones * start - eye) / memory.")  # fmt: skip

    def targets(self, piece) -> bool:
        """
        Whether this level acts on `piece`: a piece it scales (see `Modifier.targets`), or one it is pushed `by`.
        """
        return Modifier.targets(self, piece) or self._pushed_by(piece)

    def _pushed_by(self, piece) -> bool:
        by = self.params["by"]

        return by is not None and piece is not self and not isinstance(piece, Modifier) and bool(set(by) & piece.tags)

    def prepare(self, s: Schedule, out: Out) -> None:
        """
        Make this modifier's chains before any piece writes (see `Modifier.prepare`).
        """
        if self.where.qubits or self.where.pairs:
            Check.fail(
                self.key,
                "be aimed with of= and after(), not on()",
                self.where.qubits or self.where.pairs,
                "Drop .on(...) and name the pieces with of=." + see("correlated#aim-a-modifier"),
            )
        if self.where.events is not None and set(self.where.events) != {"gate"}:
            Check.fail(
                self.key,
                "be aimed at gates with after() only",
                self.where.events,
                "Drop .idle() or .at(...), and name the pieces with of=." + see("correlated#aim-a-modifier"),
            )
        levels = np.asarray(self.levels, dtype=np.float64)
        k = levels.shape[-1] if levels.ndim else 0
        if levels.ndim not in (1, 2) or not k or not (levels >= 0.0).all() or not np.isfinite(levels).all():
            Check.fail("Level(levels=...)", "be one or more finite multipliers, each 0 or more (a row per device qubit with range=0)", self.levels,
                       "Pass levels=(1.0, 2.0).")  # fmt: skip
        if levels.ndim == 2 and self.range != 0.0:
            Check.fail(
                "Level(levels=...) with a row per device qubit",
                "come with range=0, each qubit its own level",
                self.range,
                "Pass range=0.",
            )
        self._plan = None
        if (levels == 1.0).all():
            return

        gain = np.ones((s.num_qubits, 1)) if math.isinf(self.range) else self.reach(s)
        if self.share is not None:
            if self.start is not None or k != 2 or levels.ndim != 1 or not 0.0 < self.share < 1.0:
                Check.fail("Level(share=...)", "be one number between 0 and 1, for two levels and no start", (self.share, self.start, levels.shape),
                           "Pass two levels, start=None, and a share between 0 and 1.")  # fmt: skip
            start = np.array([1.0 - self.share, self.share])
        else:
            start = np.eye(k)[0] if self.start is None else np.asarray(self.start, dtype=np.float64)
        if levels.ndim == 2:
            first = [out.chains(1, levels[c], start) for c in s.chip.tolist()][0]
        else:
            first = out.chains(gain.shape[1], levels, start)
        if self.moves is not None:
            q = np.array(self.moves, dtype=np.float64)
            if q.shape != (k, k) or (q < 0.0).any() or not np.isfinite(q).all():
                Check.fail(
                    "Level(moves=...)",
                    f"be a {k} x {k} table of finite rates per second, each 0 or more",
                    self.moves,
                    f"Pass one row of {k} rates for each state.",
                )
            np.fill_diagonal(q, 0.0)
            q -= np.diag(q.sum(axis=1))
            self._walk(s, out, first, gain.shape[1], lambda g: expm(q * g))
        elif math.isfinite(self.memory):
            self._walk(s, out, first, gain.shape[1], lambda g: self.rho(g) * np.eye(k) + (1.0 - self.rho(g)) * start)
        # a switch (levels 0 or 1) may carry a signed table: off it is not there, on it is itself
        self._plan = first, gain, bool(np.isin(levels, (0.0, 1.0)).all()), k - 1

    def _aimed(self, block: Faults, s: Schedule) -> np.ndarray | None:
        if self.where.gates is None:
            return None

        rows = np.minimum(block.at, s.num_ops - 1)
        keep = block.at < s.num_ops
        if block.kind == "site":  # a fault site sits right after its gate, a leak site right before it
            keep &= block.after
        keep &= s.is_gate(self.where.gates)[rows] & ((s.a[rows] == block.a) | (s.b[rows] == block.a))
        if block.b is not None:
            keep &= (s.a[rows] == block.b) | (s.b[rows] == block.b)

        return keep

    def modify(self, block: Faults, s: Schedule, out: Out) -> None:
        """
        Couple the rows of `block` to this level, and push it from the pieces it is pushed `by` (see `Modifier.modify`).
        """
        if self._plan is None:
            return

        first, gain, switch, last = self._plan
        keep = self._aimed(block, s)
        if Modifier.targets(self, block.piece):
            self._couple(block, first, gain, out, keep, signed=switch)
        if self._pushed_by(block.piece) and block.kind in ("site", "leak"):
            if block.fire is not None:
                Check.fail(f"{self.key} on {getattr(block.piece, 'key', 'a channel')}", "be the only modifier that pushes from its fault sites", self.key,
                           "Aim each Level at other pieces with by= or of=." + see("correlated#aim-a-modifier"))  # fmt: skip
            chain = np.full(len(block.at), first) if gain.shape[1] == 1 else first + block.a
            block.fire = (chain if keep is None else np.where(keep, chain, -1), last)
