"""
`Drift` moves rates over a shot in a way known ahead, and `Clock` moves them from shot to shot. `Detune` is slow
dephasing (T2*) from a frequency offset held for each shot.
"""

from __future__ import annotations

import math

import numpy as np

from .._util import Check, intp, see
from .base import _WHAT, K_MEAS, Faults, Modifier, Out, Piece, Schedule, per_qubit
from .correlated import Correlated, Level, expm

SHAPES = ("linear", "exp", "step")
# what a qubit's Z does at an op (H S S_DAG X Y Z CX CZ SWAP): waits between ops that commute with Z add into one turn
# exp(-i delta T Z / 2), X and Y flip its sign, a measurement or reset drops it, and any other op closes it as a Z with
# chance sin^2(delta T / 2)
PASS, FLIP, DROP, CLOSE = 0, 1, 2, 3
_EFFECT = (CLOSE, PASS, PASS, FLIP, FLIP, PASS, PASS, PASS, CLOSE)


class Drift(Modifier):
    """
    A modifier that multiplies the rates of the pieces `of` by 1 + strength * g(t), where t is the time since the circuit
    began.

    Use `on(qubits)` to keep it to those qubits.

    **Parameters**

    - `strength` (float): how far the rate moves, -1 or more. Below 0 the rate improves.
    - `shape` (str, default "linear"): g(t): "linear" is t / over, "exp" is exp(t / over) - 1, and
      "step" is 0 before `at` and 1 from then on.
    - `over` (float or None, default None, seconds): the time scale of "linear" and "exp". None uses
      the circuit's duration.
    - `at` (float, default 0.0, seconds): when a "step" drift switches on.
    - `of` (str, list of str, or None, default None): the pieces it scales, by name. None scales every
      other piece.

    **Raises**

    - `ValueError`: `shape` is not "linear", "exp" or "step", or `strength` is below -1.
    - `ValueError` (at compile): `over` is not above 0, a rate leaves 0 to 1, a piece it reaches has
      signed weights (exact `AD` or `GAD`, a coherent kick: drift their `positive()` form), or the
      drift is re-aimed with `after()`, `idle()` or `at()`.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.noise import Depolarize, Drift

    # the gate error is ten times larger from 0.5 us on: a qubit that turns bad mid-run
    c = Circuit(1).X(0).tick(1e-6).X(0).M(0)
    print(c.noise(Depolarize(0.01) + Drift(9.0, shape="step", at=0.5e-6)).sample(1000, seed=1).counts())
    ```
    """

    rates = ("strength",)
    """The parameters that a fit tunes and `vary` jitters."""
    kinds = ("site", "flip", "cross", "fail", "leak")
    """The rows it reaches when `of` names no piece: every error (fault sites, record flips, crosstalk flips, reset failures and leak rates)."""

    def __init__(self, strength, shape: str = "linear", *, over=None, at=0.0, of=None):
        Check.one_of(shape, "shape", SHAPES)
        Check.at_least(strength, "Drift(strength=...)", -1.0, "Pass strength=-1 or more (-1 turns the rate off).")
        super().__init__(of, strength=strength, shape=shape, over=over, at=at)

    def prepare(self, s: Schedule, out: Out) -> None:
        """
        Check the drift's aim before any piece writes (see `Modifier.prepare`).
        """
        self.stays("nowhere itself (aim it with of= and on())")

    def _factor(self, at, a, b, s: Schedule) -> np.ndarray:
        # `self.at` is Piece.at (re-aiming), so the step time comes from params
        t = np.append(s.t0, s.duration)[at]
        if self.shape == "step":
            g = (t >= self.params["at"]).astype(np.float64)
        else:
            over = s.duration if self.over is None else self.over
            if not over > 0:
                Check.fail(
                    "Drift(over=...)",
                    "be more than 0 seconds",
                    over,
                    "Pass over= in seconds, or give the circuit ops that take time."
                    + see("correlated#drift-rates-in-time"),
                )
            g = t / over if self.shape == "linear" else np.expm1(t / over)

        hit = np.ones(len(t), dtype=bool)
        if self.where.qubits is not None:
            hit = np.isin(a, self.where.qubits)
            if b is not None:
                hit |= np.isin(b, self.where.qubits)
        if self.where.pairs is not None:
            n, b = s.num_qubits, a if b is None else b
            key = np.minimum(a, b) * n + np.maximum(a, b)
            hit &= np.isin(key, [x * n + y for x, y in self.where.pairs])

        return np.where(hit, 1.0 + self.strength * g, 1.0)

    def modify(self, block: Faults, s: Schedule, out: Out) -> None:
        """
        Scale the rates of `block` by this drift (see `Modifier.modify`).
        """
        if block.kind != "site":
            w = block.weights * self._factor(block.at, block.a, None, s)[:, None]
            if ((w < 0.0) | (w > 1.0)).any():
                Check.fail(f"Drift({self.strength!r}, {self.shape!r}) on {block.piece!r}", f"let {_WHAT[block.kind]} stay a probability", float(w.max()),
                           "Pass a smaller drift strength, or lower the piece's rate.")  # fmt: skip
            block.weights = w

            return

        m = self._factor(block.at, block.a, block.b, s)
        signed = (block.weights < 0).any(axis=1) & (m != 1.0)
        if signed.any():
            # a signed table scales as (1 - m) id + m E, not as the channel at another rate
            Check.fail(f"Drift({self.strength!r}, {self.shape!r}) on {block.piece!r}", "reach no signed weights (a signed table does not scale)",
                       float(block.weights[signed].min()), "Use noise.positive(), where T1 as a reset drifts exactly, or aim the drift with of=." + see("correlated#aim-a-modifier"))  # fmt: skip
        w = block.weights * m[:, None]
        if (m < 0).any() or (w > 1).any() or (w.sum(axis=1) > 1).any():
            Check.fail(
                f"Drift({self.strength!r}, {self.shape!r}) on {block.piece!r}",
                "keep every site's rate from 0 to 1",
                float(m[(m < 0) | (w > 1).any(axis=1) | (w.sum(axis=1) > 1)][0]),
                "The value is the rate multiplier it reached. Pass a smaller drift strength, or lower the piece's rate.",
            )
        block.weights = w
        if block.twirl is not None:
            block.twirl = block.twirl * m[:, None]


def walk(s: Schedule, qubits=None) -> tuple[np.ndarray, ...]:
    """
    Group each qubit's idle windows into stretches by the rule at `_EFFECT`, for the qubits listed (None: all). Returns
    the window rows, the stretch each adds into and its sign there, then per stretch its qubit and the op row it closes
    before (`n_ops` if still open at the end of a piece of a longer run, -1 if its turn is lost).
    """
    n = s.num_ops
    rows = np.arange(n)
    # events per qubit in program order: a wait before op i is 3i, op i itself 3i + 1, a wait after it 3i + 2
    two = s.b != np.uint32(0xFFFFFFFF)
    q = np.concatenate([s.a, s.b[two], s.idle_q]).astype(np.int64)
    side = np.zeros(len(s.idle_q), dtype=np.int64) if s.idle_after is None else 2 * s.idle_after.astype(np.int64)
    key = np.concatenate([3 * rows + 1, 3 * rows[two] + 1, 3 * s.idle_at.astype(np.int64) + side])
    gate = np.where(s.kind == K_MEAS, DROP, np.asarray(_EFFECT)[np.minimum(s.code, 8)])
    gate = np.where((s.cond != 0) & (gate == FLIP), CLOSE, gate)
    second = np.where(s.code[two] == 6, CLOSE, gate[two])  # the target of a CX
    effect = np.concatenate([gate, second, -1 - np.arange(len(s.idle_q))])
    keep = np.ones(len(q), dtype=bool) if qubits is None else np.isin(q, qubits)
    order = np.lexsort((key[keep], q[keep]))
    q, key, effect = q[keep][order], key[keep][order], effect[keep][order]

    win, sid, sgn, sq, close = [], [], [], [], []
    sign, last = 1.0, -1
    for qi, ki, ei in zip(q.tolist(), key.tolist(), effect.tolist()):
        if qi != last:
            if last >= 0:
                close[-1] = n if s.piece else -1
            sq.append(qi), close.append(-1)
            sign, last = 1.0, qi
        if ei < 0:
            win.append(-1 - ei), sid.append(len(sq) - 1), sgn.append(sign)
        elif ei == FLIP:
            sign = -sign
        elif ei in (DROP, CLOSE):
            close[-1] = ki // 3 if ei == CLOSE else -1
            sq.append(qi), close.append(-1)
            sign = 1.0
    if last >= 0:
        close[-1] = n if s.piece else -1

    return (
        np.asarray(win, np.int64),
        np.asarray(sid, np.int64),
        np.asarray(sgn),
        np.asarray(sq, np.int64),
        np.asarray(close, np.int64),
    )


def stretches(s: Schedule, qubits=None) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    The stretches of waits whose turns about Z add up (see `_EFFECT`), for the qubits listed (None: all): (op row each
    closes before, its qubit, its length in seconds). A stretch still open at the end closes at row `n_ops` in a piece
    of a longer run, else it is dropped.
    """
    win, sid, sgn, sq, close = walk(s, qubits)
    t = np.zeros(len(sq))
    np.add.at(t, sid, sgn * s.idle_dt[win])
    live = (close >= 0) & (t != 0.0)

    return close[live], sq[live], np.abs(t[live])


class Detune(Correlated, Piece):
    """
    Slow dephasing (T2*): each qubit's frequency is off by an offset held for the shot, so its waits turn it about Z.

    Each stretch of waits between ops that move the qubit's Z is one Z error, so phase errors come in bunches and grow
    as the wait squared.

    **Parameters**

    - `sigma` (float, or array by device qubit, radians per second): the spread of the offset.
    - `memory` (float, default inf, seconds): the correlation time of the offset. `math.inf` holds it
      for the shot.
    - `law` (str or pair, default "gauss"): "gauss" for a normal offset, or (sizes, odds): the
      offset's sizes in units of `sigma` and their chances. Its sign is a fair coin.
    - `levels` (int, default 8): how many levels stand in for the normal law, 1 or more.
    - `step` (str or float, default "tick"): when the offset may be redrawn: "tick", "layer", or
      seconds.
    - `shared` (bool, default False): one offset for every qubit (an ion trap's field). Each qubit's
      offset is then its `sigma` times one draw.

    **Raises**

    - `ValueError`: `memory` is below 0, or `law` is neither "gauss" nor a (sizes, odds) pair of one
      length.
    - `ValueError` (at compile): `levels` is below 1, `sigma` is below 0 or not finite, or the piece
      is re-aimed away from idle time.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.noise import Detune

    # a Ramsey: |+>, a 1 us wait, then a read in X
    c = Circuit(1).H(0).tick(1e-6).H(0).M(0)
    print(c.noise(Detune(3e5)).sample(1000, seed=1).counts())
    ```
    """

    events = ("idle",)
    """Where it lands: in idle time."""
    rates = ("sigma",)
    """The parameters that a fit tunes and `vary` jitters."""

    def __init__(self, sigma, memory=math.inf, *, law="gauss", levels=8, step="tick", shared=False):
        if not memory >= 0.0:
            Check.fail(
                "memory",
                "be 0 seconds or more",
                memory,
                "Pass memory=0 or more (math.inf holds the offset for the shot).",
            )
        if not isinstance(law, str) and (len(law) != 2 or len(law[0]) != len(law[1])):
            Check.fail(
                "Detune(law=...)",
                'be "gauss" or a pair (sizes, odds) of one length',
                law,
                'Pass law="gauss", or law=((0.5, 1.5), (0.5, 0.5)).',
            )
        Piece.__init__(self, sigma=sigma, memory=memory, law=law, levels=levels, step=step)
        if shared:
            self.params["shared"] = True

    def _law(self) -> tuple[np.ndarray, np.ndarray]:
        if not isinstance(self.law, str):

            return np.abs(np.asarray(self.law[0], dtype=np.float64)), np.asarray(self.law[1], dtype=np.float64)

        k = int(self.levels)
        if k < 1:
            Check.fail("levels", "be at least 1", self.levels, "Pass levels=8.")
        x, w = np.polynomial.hermite_e.hermegauss(2 * k)  # N(0, 1), both signs: |delta| keeps the half

        return x[k:], w[k:] / w[k:].sum()

    def lower(self, s: Schedule, out: Out) -> None:
        """
        Write this piece's faults into `out` (see `Piece.lower`).
        """
        self.stays("in idle time (aim it with on(qubits))")
        at, q, t = stretches(s, self.where.qubits)
        sigma = per_qubit(self.sigma, q, s)
        if (sigma < 0).any() or not np.isfinite(sigma).all():
            Check.fail(
                "Detune(sigma=...)",
                "be finite and 0 radians per second or more",
                float(sigma.min()),
                "Pass sigma=0 or more, in radians per second.",
            )
        live = sigma > 0
        at, q, t, sigma = at[live], q[live], t[live], sigma[live]
        if not len(at):

            return

        x, w = self._law()
        # each stretch is a Z with chance E[sin^2(delta T / 2)]: the sign of delta is a fair coin, so cross terms odd in
        # delta vanish, and terms between stretches (even in delta) are dropped
        qs, master = np.unique(q, return_index=True)
        if self.params.get("shared", False):
            one = out.chains(1, x, w)
            first = dict.fromkeys(qs.tolist(), one)
        else:
            first = {int(qq): out.chains(1, sigma[i] * x, w) for qq, i in zip(qs, master)}
        if math.isfinite(self.memory):
            for c in dict.fromkeys(first.values()):
                self._walk(s, out, c, 1, lambda g: self.rho(g) * np.eye(len(w)) + (1.0 - self.rho(g)) * w)
        groups, head, which = np.unique(
            np.stack([q, np.round(t * 1e15)]), axis=1, return_index=True, return_inverse=True
        )
        which = which.reshape(-1)
        levels = np.sin(sigma[head][:, None] * x * groups[1][:, None] / 2e15) ** 2
        view = out.views([first[int(qq)] for qq in groups[0]], levels) + np.arange(groups.shape[1])
        out.faults(at, q, ops=(((5, 0),),), weights=np.ones((len(at), 1)), after=False, chains=view[which])


class Clock(Level):
    """
    The shot clock: a modifier that multiplies the rates of the pieces `of` by `levels[k]` in state k, one state for the
    whole device, held for each shot.

    Only `Circuit.sample` runs the clock, and `circuit.dem()` and other paths use each state's long-run share.

    **Parameters**

    - `levels` (sequence of float): the multiplier in each state, 1 to 256 of them, each 0 or more.
    - `start` (sequence of float or None, default None): the chance of each state at shot 0. None
      starts in state 0.
    - `memory` (float, default inf, seconds): the mean time between redraws from `start`. `math.inf`
      holds one state for the whole run.
    - `moves` (table or None, default None): `moves[i][j]` is the rate per second of a move from state
      i to state j, as in `Clock((1, 50), moves=[[0, 1 / 2125], [1 / 10, 0]], period=0.5)` for an
      excursion. Use it in place of `memory`.
    - `order` (sequence of int or None, default None): a known sequence of states: shot i is in state
      `order[i % len(order)]`. It takes no `start`, `memory` or `moves`.
    - `period` (float or None, default None, seconds): the time from one shot to the next, so shot i
      of `circuit.sample(n)` is at i * period. A clock that moves (`memory` or `moves`) needs it.
    - `of` (str, list of str, or None, default None): the pieces it scales, by name. None scales every
      other piece.

    **Raises**

    - `ValueError`: `memory` is below 0, `memory` and `moves` are both given, `order` comes with
      `start`, `memory` or `moves`, or a clock that moves has no `period` above 0.
    - `ValueError` (at compile): `levels`, `order`, `start` or `moves` is malformed, the clock is aimed
      with `on()` or away from gates, or it runs in a `Sim` piece.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.noise import Clock, Depolarize

    # state 0 has the full rate and state 1 none: every second shot is clean
    c = Circuit(1).X(0).M(0)
    shots = c.noise(Depolarize(0.75) + Clock((1, 0), order=(0, 1))).sample(8, seed=3)
    print(shots.records[:, 0])
    ```
    """

    rates = ("levels",)
    """The parameters that a fit tunes and `vary` jitters."""

    def __init__(self, levels, start=None, memory=math.inf, moves=None, *, order=None, period=None, of=None):
        Modifier.__init__(self, of, levels=levels, start=start, memory=memory, moves=moves, order=order, period=period)
        if not memory >= 0.0:
            Check.fail(
                "memory",
                "be 0 seconds or more",
                memory,
                "Pass memory=0 or more (math.inf holds one state for the run).",
            )
        if moves is not None and math.isfinite(memory):
            Check.fail("Clock", "take memory= or moves=, not both", (memory, moves), "Drop memory= or moves=.")
        if order is not None and (moves is not None or math.isfinite(memory) or start is not None):
            Check.fail("Clock(order=...)", "come alone, with no start, memory or moves beside it", (start, memory, moves),
                       "Drop start=, memory= and moves=, or drop order=.")  # fmt: skip
        if (moves is not None or math.isfinite(memory)) and not (period is not None and period > 0.0):
            Check.fail("Clock(period=...)", "be the seconds from one shot to the next, more than 0, when the clock moves", period,
                       "Pass period= in seconds, as in period=0.5.")  # fmt: skip

    def _pushed_by(self, piece) -> bool:
        return False

    def _levels(self) -> np.ndarray:
        levels = np.asarray(self.levels, dtype=np.float64)
        if (
            levels.ndim != 1
            or not 1 <= len(levels) <= 256
            or not (levels >= 0.0).all()
            or not np.isfinite(levels).all()
        ):
            Check.fail(
                "Clock(levels=...)",
                "be 1 to 256 finite multipliers, each 0 or more",
                self.levels,
                "Pass levels=(1.0, 2.0).",
            )

        return levels

    def _order(self, k: int) -> np.ndarray:
        order = np.asarray(self.order).reshape(-1)
        if not len(order) or order.dtype.kind not in "iu" or (order < 0).any() or (order >= k).any():
            Check.fail(
                "Clock(order=...)",
                f"list at least one state, each a whole number from 0 to {k - 1}",
                self.order,
                f"Pass order=tuple(range({k})).",
            )

        return order.astype(np.uint8)

    def _step(self, k: int) -> tuple[np.ndarray, np.ndarray]:
        start = np.eye(k)[0] if self.start is None else np.asarray(self.start, dtype=np.float64)
        if start.shape != (k,) or (start < 0.0).any() or abs(start.sum() - 1.0) > 1e-9:
            Check.fail(
                "Clock(start=...)",
                f"be {k} chances, each 0 or more, that sum to 1",
                self.start,
                "Pass start=None to start in state 0.",
            )
        if self.moves is None:
            rho = 1.0 if math.isinf(self.memory) else self.rho(self.period)

            return start, rho * np.eye(k) + (1.0 - rho) * start

        q = np.array(self.moves, dtype=np.float64)
        if q.shape != (k, k) or (q < 0.0).any() or not np.isfinite(q).all():
            Check.fail(
                "Clock(moves=...)",
                f"be a {k} x {k} table of finite rates per second, each 0 or more",
                self.moves,
                f"Pass one row of {k} rates for each state.",
            )
        np.fill_diagonal(q, 0.0)

        return start, expm((q - np.diag(q.sum(axis=1))) * self.period)

    def _marginal(self, k: int, shot) -> np.ndarray:
        if self.order is not None:
            order = self._order(k)
            if shot is None:
                return np.bincount(intp(order), minlength=k) / len(order)

            return np.eye(k)[order[shot % len(order)]]

        start, step = self._step(k)
        # a chain that moves is aperiodic, so its powers converge: 2^60 shots is the long run
        p = start @ np.linalg.matrix_power(step, 2**60 if shot is None else shot)
        p = p.clip(min=0.0)

        return p / p.sum()

    def prepare(self, s: Schedule, out: Out) -> None:
        """
        Make the clock's chain before any piece writes (see `Modifier.prepare`).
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
        if s.piece:
            Check.fail(
                "Clock",
                "run in Circuit.sample, since a Sim piece has no shot clock",
                self.key,
                "Use a Level, held per shot, in a Sim piece.",
            )
        levels = self._levels()
        self._plan = None
        if (levels == 1.0).all():
            return

        first = out.chains(1, levels, self._marginal(len(levels), None))
        if getattr(out, "clocks", None) is None:
            out.clocks = []
        out.clocks.append((first, self))
        self._plan = first, np.ones((s.num_qubits, 1)), bool(np.isin(levels, (0.0, 1.0)).all()), len(levels) - 1

    def states(self, shots: int, rng: np.random.Generator) -> np.ndarray:
        """
        Draw the state of each shot of a run, in order.

        **Parameters**

        - `shots` (int): how many shots.
        - `rng` (numpy.random.Generator): the random source.

        **Returns**

        `numpy.ndarray`: a uint8 array of `shots` states.

        **Example**

        ```python run
        import numpy as np
        from qliff.noise import Clock

        print(Clock((1, 3), order=(0, 1)).states(6, np.random.default_rng(1)))
        ```
        """
        k = len(self._levels())
        if self.order is not None:
            order = self._order(k)

            return order[np.arange(shots) % len(order)]

        start, step = self._step(k)
        # two uniforms a shot whatever the numbers (common random numbers)
        u, v = rng.random((2, shots))
        pick = lambda row, x: min(int(np.searchsorted(row, x * row[-1], side="right")), k - 1)  # noqa: E731
        if self.moves is None:
            new = u >= (1.0 if math.isinf(self.memory) else self.rho(self.period))
            new[:1] = True
            drawn = np.minimum(np.searchsorted(np.cumsum(start), v * start.sum(), side="right"), k - 1).astype(np.uint8)

            return drawn[np.maximum.accumulate(np.where(new, np.arange(shots), 0))]

        # moves: shot i leaves its state where u_i < its chance to, for the state v_i picks
        away = np.cumsum(step - np.diag(np.diag(step)), axis=1)
        leaves = [np.flatnonzero(u < x) for x in 1.0 - np.diag(step)]
        out, now, at = np.empty(shots, np.uint8), pick(np.cumsum(start), v[0]), 0
        while at < shots:
            after = leaves[now][np.searchsorted(leaves[now], at, side="right") :]
            end = int(after[0]) if len(after) else shots
            out[at:end] = now
            if end < shots:
                now = pick(away[now], v[end])
            at = end

        return out

    def shot(self, i: int) -> Level:
        """
        Shot `i` alone, as a `Level` with that shot's law.

        Under `order` the level is in shot i's state for sure, else in the chain's law at shot i.

        **Parameters**

        - `i` (int): the shot number, 0 or more.

        **Returns**

        `Level`: a level with shot i's law.

        **Raises**

        - `ValueError`: `i` is not a whole number 0 or more.

        **Example**

        ```python run
        from qliff.noise import Clock

        print(Clock((1, 3), order=(0, 1)).shot(1).start)
        ```
        """
        if int(i) != i or i < 0:
            Check.fail("Clock.shot(i)", "take a whole number 0 or more", i, "Pass i=0 for the first shot.")
        out = Level(self.levels, start=self._marginal(len(self._levels()), int(i)), of=self.of)
        out.where, out.name = self.where, self.key

        return out
