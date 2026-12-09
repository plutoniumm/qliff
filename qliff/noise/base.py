"""
What every noise piece is made of: when a circuit compiles, each piece reads the circuit laid out in time (`Schedule`)
and writes its faults into an `Out`. To write your own piece, subclass `Piece` or `Modifier` ([write a noise
piece](/piece)).
"""

from __future__ import annotations

import copy
import pickle
from collections.abc import Iterator
from dataclasses import dataclass, replace

import numpy as np

from .. import _core
from .._abi import NONE, to_bytes
from .._seed import derive
from .._util import Check, see
from ..simulator import GATE_OPCODE, GATES_2
from .channel import Channel

K_GATE, K_MEAS = 0, 1  # Schedule.kind
M, MR, R = 0, 1, 2  # Schedule.code of a measurement row
OP_RESET = 9

__all__ = ["Piece", "Modifier", "Noise", "Schedule", "Site", "Out", "Faults", "Layout", "per_qubit", "per_pair"]
# Pauli table branches: X, Y, Z on slot 0, or IX to ZZ on slots 0 and 1
PAULI_OPS = {
    3: tuple(((3 + i, 0),) for i in range(3)),
    15: tuple(
        tuple((3 + "XYZ".index(c), slot) for slot, c in enumerate(a + b) if c != "I") for a in "IXYZ" for b in "IXYZ"
    )[1:],
}
EVENTS = ("gate", "idle", "measure", "reset", "start")
TIMES = {
    "1q": 30e-9,
    "2q": 100e-9,
    "M": 1e-6,
    "MR": 1.2e-6,
    "R": 200e-9,
}
_OPCODE = {**GATE_OPCODE, "R": OP_RESET}


_WHAT = {
    "flip": "a record flip",
    "cross": "a crosstalk flip",
    "fail": "a reset failure",
    "leak": "a leak rate",
}


class Layout:
    """
    Where the qubits sit, which tells a piece with a range what "distance" means. A device brings its own layout,
    and a bare circuit gets `Layout.of(circuit)`, the graph of its two-qubit gates.

    **Parameters**

    - `num_qubits` (int): the number of qubits.
    - `edges` (iterable of (a, b) pairs, default ()): the coupled pairs, in either order.
    - `xy` (array-like of shape (num_qubits, d), or None, default None): the qubit positions, in
      any unit. None means no positions, so `distance("euclid")` refuses.

    **Example**

    ```python run
    from qliff.noise.base import Layout

    layout = Layout(3, [(0, 1), (2, 1)], xy=[[0, 0], [1, 0], [2, 0]])
    print(layout.coupled(1, 0), layout.coupled(0, 2))
    print(layout.distance().tolist())
    print(layout.distance("euclid").tolist())
    ```
    """

    def __init__(self, num_qubits: int, edges=(), xy=None):
        self.num_qubits = int(num_qubits)
        """The number of qubits (int)."""
        self.edges = np.asarray(sorted({tuple(sorted(e)) for e in edges}), dtype=np.int64)
        self.edges = self.edges.reshape(-1, 2)
        """The coupled pairs as an (m, 2) int64 array, each pair sorted, lower qubit first."""
        self.xy = None if xy is None else np.asarray(xy, dtype=np.float64).reshape(self.num_qubits, -1)
        """The qubit positions as an (n, d) float64 array, or None."""
        self._dist: dict = {}

    @classmethod
    def of(cls, circuit) -> Layout:
        """
        Build the layout of a bare circuit: an edge for each pair a two-qubit gate acts on.

        **Parameters**

        - `circuit` (`Circuit`): the circuit to read.

        **Returns**

        `Layout`: the circuit's qubits and edges, with no positions.

        **Example**

        ```python run
        from qliff import Circuit
        from qliff.noise.base import Layout

        print(Layout.of(Circuit(3).CX(0, 1).CZ(2, 1)).edges.tolist())
        ```
        """
        edges = [
            pair
            for name, targets, _arg in circuit.instructions
            if name in GATES_2
            for pair in zip(targets[::2], targets[1::2])
        ]

        return cls(circuit.num_qubits, edges)

    def coupled(self, a: int, b: int) -> bool:
        """
        Tell whether qubits `a` and `b` share an edge, in either order.

        **Parameters**

        - `a` (int): one qubit.
        - `b` (int): the other qubit.

        **Returns**

        `bool`: True when (a, b) or (b, a) is an edge.

        **Example**

        ```python run
        from qliff.noise.base import Layout

        print(Layout(3, [(0, 1)]).coupled(1, 0))
        ```
        """
        return bool(((self.edges == sorted((a, b))).all(axis=1)).any())

    def distance(self, metric: str = "graph") -> np.ndarray:
        """
        Give the distance between every two qubits.

        **Parameters**

        - `metric` (str, default "graph"): "graph" counts the couplers on the shortest path
          (inf when there is none). "euclid" is the straight line between the `xy` positions,
          in their unit.

        **Returns**

        `numpy.ndarray`: an (n, n) float64 array. The layout keeps it for the next call, so do
        not change it.

        **Raises**

        - `ValueError`: `metric` is not "graph" or "euclid", or it is "euclid" and the layout
          has no `xy`.

        **Example**

        ```python run
        from qliff.noise.base import Layout

        print(Layout(3, [(0, 1)]).distance().tolist())
        ```
        """
        Check.one_of(metric, "metric", ("graph", "euclid"))
        if metric not in self._dist:
            if metric == "euclid":
                if self.xy is None:
                    Check.fail(
                        "Layout(xy=...)",
                        "give qubit positions for a euclid distance",
                        None,
                        "Pass xy=, one row of coordinates per qubit.",
                    )
                diff = self.xy[:, None, :] - self.xy[None, :, :]
                self._dist[metric] = np.sqrt((diff**2).sum(axis=-1))
            else:
                self._dist[metric] = self._hops()

        return self._dist[metric]

    def _hops(self) -> np.ndarray:
        return (
            np.frombuffer(_core.lower_hops(self.num_qubits, to_bytes(self.edges, "<u4")), "<f8")
            .reshape(self.num_qubits, self.num_qubits)
            .copy()
        )


@dataclass(frozen=True)
class Schedule:
    """
    A circuit laid out in time, as arrays, that the compiler builds and hands to each piece's `lower`. It has one
    row per op in program order (`CX(0, 1, 2, 3)` is two ops), each in the first layer after the last op on its
    qubits or the last `tick()`, and one row per idle window (the `idle_` fields).

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.noise import Piece


    class Look(Piece):
        def lower(self, s, out):
            print(s.num_ops, s.layer.tolist(), s.t0.tolist(), s.duration)


    Circuit(2).H(0).CX(0, 1).M(0, 1).noise(Look()).program()
    ```
    """

    num_qubits: int
    """The number of qubits (int): the circuit's, or the whole register's for a piece of a longer run."""
    kind: np.ndarray
    """Per op (uint8): 0 (`K_GATE`) for a gate, 1 (`K_MEAS`) for a measurement or reset."""
    code: np.ndarray
    """Per op (uint8): the gate's opcode (`qliff.simulator.GATE_OPCODE`), or 0 for M, 1 for MR, 2 for R."""
    a: np.ndarray
    """Per op (uint32): the op's first qubit."""
    b: np.ndarray
    """Per op (uint32): the op's second qubit, or `NONE` (0xFFFFFFFF) for a one-qubit op."""
    cond: np.ndarray
    """Per op (uint32): 0, or 1 plus the record a conditioned gate reads (`when=`)."""
    instr: np.ndarray
    """Per op (uint32): the row of `circuit.instructions` the op came from."""
    layer: np.ndarray
    """Per op (uint32): the layer the op sits in."""
    t0: np.ndarray
    """Per op (float64, seconds): when the op starts."""
    dt: np.ndarray
    """Per op (float64, seconds): how long the op takes."""
    idle_q: np.ndarray
    """Per idle window (uint32): the qubit that waits."""
    idle_at: np.ndarray
    """Per idle window (uint32): the op the wait ends at, or `num_ops` for a wait to the end of the circuit."""
    idle_t0: np.ndarray
    """Per idle window (float64, seconds): when the wait starts."""
    idle_dt: np.ndarray
    """Per idle window (float64, seconds): how long the wait lasts."""
    tick_at: np.ndarray
    """Per tick (uint32): the op each `tick()` sits before, or `num_ops` for a tick at the end."""
    layout: Layout
    """The qubits' `Layout`: the device's, or the graph of the circuit's two-qubit gates."""
    chip: np.ndarray
    """Per circuit qubit (uint32): the device qubit it sits on, itself with no device. Read per-qubit numbers through `qliff.noise.base.per_qubit`."""
    piece: bool = False
    """True when this circuit is a piece of a longer run (`Sim.run`): its qubits live on after its last op."""
    idle_after: np.ndarray | None = None
    """Per idle window (bool), or None for all False: True puts the window's noise right after op `idle_at` instead, for the part of a wait that ends at a tick."""

    @property
    def num_ops(self) -> int:
        """
        The number of ops (int).
        """
        return len(self.kind)

    @property
    def duration(self) -> float:
        """
        When the last op ends (float, seconds).
        """
        return float((self.t0 + self.dt).max(initial=0.0))

    def is_gate(self, names=None) -> np.ndarray:
        """
        Mark the ops that are gates, or only the gates in `names`.

        **Parameters**

        - `names` (iterable of str, or None, default None): gate names, "1q" for every
          one-qubit gate, or "2q" for every two-qubit gate. None or empty means every gate.

        **Returns**

        `numpy.ndarray`: a bool mask, one entry per op.

        **Raises**

        - `ValueError`: a name is not a gate name, "1q" or "2q".

        **Example**

        ```python run
        from qliff import Circuit
        from qliff.noise import Piece


        class Look(Piece):
            def lower(self, s, out):
                print(s.is_gate().tolist(), s.is_gate(["2q"]).tolist())


        Circuit(2).H(0).CX(0, 1).M(0, 1).noise(Look()).program()
        ```
        """
        keep = self.kind == K_GATE
        if names:
            two = self.b != NONE
            hit = np.zeros(self.num_ops, dtype=bool)
            for name in names:
                if name in ("1q", "2q"):
                    hit |= two == (name == "2q")
                else:
                    Check.one_of(name, "gate", GATE_OPCODE, "Pass a gate name from that list, '1q' or '2q' to after().")
                    hit |= self.code == GATE_OPCODE[name]
            keep &= hit

        return keep

    def is_measure(self) -> np.ndarray:
        """
        Mark the ops that measure: M and MR.

        **Returns**

        `numpy.ndarray`: a bool mask, one entry per op.

        **Example**

        ```python run
        from qliff import Circuit
        from qliff.noise import Piece


        class Look(Piece):
            def lower(self, s, out):
                print(s.is_measure().tolist(), s.is_reset().tolist())


        Circuit(1).R(0).H(0).MR(0).M(0).noise(Look()).program()
        ```
        """
        return (self.kind == K_MEAS) & (self.code != R)

    def is_reset(self) -> np.ndarray:
        """
        Mark the ops that reset: R and MR (see the example in `Schedule.is_measure`).

        **Returns**

        `numpy.ndarray`: a bool mask, one entry per op.
        """
        return (self.kind == K_MEAS) & (self.code != M)

    def on_device(self, noise) -> Schedule:
        """
        Give this schedule as a device sees it: the device's layout and qubit numbering.

        **Parameters**

        - `noise` (`Noise` or a device): read for its `layout` and `chip`. Where both are None,
          the schedule comes back as it is.

        **Returns**

        `Schedule`: a copy with the device's `layout` and `chip`, or this schedule.
        """
        layout = getattr(noise, "layout", None)
        chip = getattr(noise, "chip", None)
        if layout is None and chip is None:
            return self

        return replace(
            self,
            layout=layout or self.layout,
            chip=self.chip if chip is None else np.asarray(chip, dtype=np.uint32),
        )


def starts(s: Schedule) -> tuple[np.ndarray, np.ndarray]:
    """
    (op rows, qubits): each qubit's first op, the place "start" sits right before. Both are
    empty in a piece of a longer run (`Sim.run`): its qubits began in a piece before.
    """
    # a Sim piece cannot tell it is the first: put a start under Sim in the first piece by hand
    if s.piece:
        return np.zeros(0, dtype=np.int64), np.zeros(0, dtype=np.int64)

    two = s.b != NONE
    first = np.full(s.num_qubits, s.num_ops, dtype=np.int64)
    np.minimum.at(first, s.a.astype(np.int64), np.arange(s.num_ops))
    np.minimum.at(first, s.b[two].astype(np.int64), np.flatnonzero(two))
    q = np.flatnonzero(first < s.num_ops)

    return first[q], q


def per_qubit(value, q, s: Schedule) -> np.ndarray:
    """
    A piece's number for qubits `q`: one number for all, or an array by device qubit.
    """
    q = np.asarray(q)
    value = np.asarray(value, dtype=np.float64)
    if value.ndim == 0:
        return np.full(q.shape, float(value))

    return value[s.chip[q]]


def per_pair(value, a, b, s: Schedule) -> np.ndarray:
    """
    A piece's number for pairs (a, b): one number, a {(qa, qb): number} dict by device pair in either order, or an (n,
    n) array. A pair missing from the dict raises, since the chip does not couple it.
    """
    a, b = np.asarray(a), np.asarray(b)
    if isinstance(value, dict):
        out = np.empty(a.shape)
        for i, pair in enumerate(zip(s.chip[a].tolist(), s.chip[b].tolist())):
            hit = value.get(pair, value.get(pair[::-1]))
            if hit is None:
                Check.fail(
                    "a two-qubit gate",
                    "act on a coupled pair of the device (a key of the piece's pair dict)",
                    pair,
                    f"Add {pair} to the pair dict, or put the gate on a coupled pair.",
                )
            out[i] = hit

        return out

    value = np.asarray(value, dtype=np.float64)
    if value.ndim == 0:
        return np.full(a.shape, float(value))

    return value[s.chip[a], s.chip[b]]


@dataclass(frozen=True)
class Site:
    """
    One place a piece lands, as `Piece.sites` gives it to `Piece.channel`.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.noise import Piece


    class Look(Piece):
        events = ("gate", "measure")

        def channel(self, site):
            print(site.event, site.gate, site.qubits, site.at, site.after)


    Circuit(2).H(0).CX(0, 1).M(0).noise(Look()).program()
    ```
    """

    event: str
    """Where it lands (str): "gate", "idle", "measure", "reset" or "start"."""
    gate: str | None
    """The op's name (str): a gate name, or "M", "MR" or "R" at a measurement or reset. None in idle time and at the start."""
    qubits: tuple[int, ...]
    """The qubits of the op or the wait (tuple of int): one, or two at a two-qubit gate."""
    t0: float
    """When the op or the wait starts (float, seconds)."""
    dt: float
    """How long the op or the wait lasts (float, seconds), 0 at the start."""
    at: int
    """The op row the place sits at (int), or `num_ops` for the end of the circuit."""
    after: bool
    """True when the place is right after op `at`, False when right before it."""


@dataclass(frozen=True)
class Where:
    # None = the piece's own default
    events: tuple | None = None
    gates: tuple | None = None
    qubits: tuple | None = None
    pairs: tuple | None = None


@dataclass
class Faults:
    """
    One block of rows of the error table, from one `Out` call: k rows of one `kind` at op rows `at`, which a `Modifier`
    edits. Each kind has its own `weights`:

    - "site" (k, branches): a branch table (`Out.faults`).
    - "flip", "cross", "fail" (k, 2): the chance given 0 and given 1 (`Out.flips`, `Out.cross`, `Out.resets`).
    - "leak" (k, 1): a way into leakage or loss (`Out.leaks`), with `how` its LEAK_* code and stay class and `on` the
      op's qubits (a, b).

    `a` is the qubit a modifier sees, and `by` (cross) is the measurement whose outcome picks the chance.
    """

    piece: object
    at: np.ndarray
    after: bool
    a: np.ndarray
    b: np.ndarray | None
    ops: tuple
    weights: np.ndarray
    twirl: np.ndarray | None
    chains: np.ndarray
    gains: np.ndarray
    fire: tuple | None
    kind: str = "site"
    by: np.ndarray | None = None
    how: int = 0
    on: tuple | None = None
    seq: int = 0

    def couple(self, chains, gains=1.0) -> None:
        """
        Multiply these sites' weights by one more hidden chain each:
        M *= 1 + gain * (level - 1). `chains`: (k,) or (k, c) ids, -1 for none.
        """
        k = len(self.at)
        chains = np.asarray(chains, dtype=np.int64).reshape(k, -1)
        gains = np.asarray(gains, dtype=np.float64)
        gains = np.broadcast_to(gains.reshape(k, -1) if gains.ndim else gains, chains.shape)
        self.chains = np.hstack([self.chains, chains])
        self.gains = np.hstack([self.gains, gains])


class Out:
    """
    What pieces write while a circuit compiles: the error table and the hidden state, which `qliff._lower` packs
    into a `Program`. A place is an op row `at` and a side (`after=True` is right after the op, `at = num_ops` the
    end), and at one place the sites, steps and leak sites run in the order written, after a tick's mark.

    **Parameters**

    - `schedule` (`Schedule`): the circuit laid out in time.

    **Example**

    ```python run
    import numpy as np
    from qliff import Circuit
    from qliff.noise import Piece


    class FlipAfterX(Piece):
        def lower(self, s, out):
            rows = np.flatnonzero(s.is_gate(["X"]))
            out.faults(rows, s.a[rows], ops=(((3, 0),),), weights=np.full((len(rows), 1), 0.1))


    print(Circuit(1).X(0).M(0).noise(FlipAfterX()).sample(1000, seed=1).counts())
    ```
    """

    def __init__(self, schedule: Schedule):
        self.schedule = schedule
        """The `Schedule` the pieces write against."""
        self.piece = None
        """The piece that writes now (set by `Noise.lower`), or None."""
        self.circuit = None
        """The circuit being compiled, for a piece that reads its detectors (set by `qliff._lower`), or None."""
        self.memo: dict = {}
        """What a piece found about this schedule and keeps for its next compile (dict). Every compile of the schedule gets the same one."""
        self.modifiers: list = []
        """The modifiers that edit each row block as it is written (list of `Modifier`)."""
        self.faults_: list[Faults] = []
        """The error table: every row block of every kind, in write order, after the modifier pass (list of `Faults`)."""
        self.steps_: list[tuple] = []
        """The chain steps and peeks, as (at, first, count, matrix, after, piece, seq) tuples (list)."""
        self._seq = 0
        self.leak_rules_: list[dict] = []
        """What a qubit that is out does, one dict per stay class (`leak_rules`)."""
        self.leak_pick_: dict[int, np.ndarray] = {}
        """Per stay class, the shares its stays are split over (`leak_stays`), as {class: array}."""
        self.drops_: list[np.ndarray] = []
        """The gate rows that do not happen (`drop`), as a list of int64 arrays."""
        self.specs: list[tuple] = []
        """One (levels, init) pair of tuples per distinct chain spec (list)."""
        self.spec_at: dict = {}
        """Each chain spec's index in `specs` (dict)."""
        self.chain_spec: list[int] = []
        """Per chain, the index of its spec in `specs` (list of int)."""
        self.chain_view: list[int] = []
        """Per chain, the chain whose state it shows, or -1 for its own (list of int)."""
        self.mats: list[np.ndarray] = []
        """The transition matrices that `matrix` registered, by id (list of numpy arrays)."""
        self._raw: list | None = None
        self._specs: list | None = None
        self._edits = None

    def faults(
        self,
        at,
        a,
        b=None,
        *,
        ops: tuple,
        weights,
        after: bool = True,
        twirl=None,
        chains=None,
        gains=None,
        fire=None,
        drawn: bool = False,
    ) -> None:
        """
        Write k fault sites that share one branch shape: Paulis, resets, or a signed mix of Cliffords. At each site
        each branch happens with its weight, which can be negative, and nothing happens with 1 minus their sum.

        **Parameters**

        - `at` (array-like of int, shape (k,)): the op rows of the sites.
        - `a` (array-like of int, shape (k,)): each site's first qubit, slot 0 in `ops`.
        - `b` (array-like of int, shape (k,), or None, default None): each site's second qubit,
          slot 1 in `ops`, for a two-qubit shape. None for a one-qubit shape.
        - `ops` (tuple): for each branch but the identity, its ops as ((opcode, slot), ...).
          The opcodes are X 3, Y 4, Z 5, reset 9, or a Clifford opcode
          (`qliff.simulator.GATE_OPCODE`) for a signed mix. A two-qubit opcode acts on (slot,
          the other slot).
        - `weights` (array-like, shape (k, branches)): each site's signed branch weights.
        - `after` (bool, default True): True puts the sites right after op `at`, False right
          before it.
        - `twirl` (array-like of shape (k, 3) or (k, 15), or None, default None): the channel's
          Pauli twirl when the branches are not all Paulis, as X, Y, Z or IX to ZZ
          probabilities. The detector error model reads it for a table of Paulis and resets (a
          table with another Clifford has no model). `piece.twirl()` writes it in place of the
          branches.
        - `chains` (array-like of int, shape (k,) or (k, c), or None, default None): the hidden
          chains that multiply each site's weights (`Out.chains`), -1 for none.
        - `gains` (float or array-like like `chains`, or None, default None): each chain's gain
          from 0 to 1. A site's weights are multiplied by 1 + gain * (level - 1). None means 1.
        - `fire` (tuple (chains, state), or None, default None): a fault that fires at site i
          puts chain `chains[i]` in `state`. A state of -1 means 1 plus the branch that fired, so
          the chain needs 1 + branches states.
        - `drawn` (bool, default False): True when these sites are the rest of a draw that
          another site made and fired through `chains`. No modifier reaches them, as every one
          reached that site.

        **Raises**

        - `ValueError`: the piece is twirled (`piece.twirl()`), a branch is not a Pauli, and
          `twirl` is None. Or `twirl` has neither 3 nor 15 columns.

        **Example**

        ```python run
        import numpy as np
        from qliff import Circuit
        from qliff.noise import Piece


        class Kick(Piece):
            def lower(self, s, out):
                rows = np.flatnonzero(s.is_gate(["X"]))
                # two branches after each X: an X with chance 0.1, a Z with chance 0.2
                w = np.tile([0.1, 0.2], (len(rows), 1))
                out.faults(rows, s.a[rows], ops=(((3, 0),), ((5, 0),)), weights=w)


        print(Circuit(1).X(0).M(0).noise(Kick()).sample(1000, seed=1).counts())
        ```
        """
        at = np.asarray(at, dtype=np.int64).reshape(-1)
        k = len(at)
        twirled = getattr(self.piece, "twirled", False)
        if twirled and twirl is None and any(c not in (3, 4, 5) for branch in ops for c, _slot in branch):
            Check.fail(
                f"{self.piece.key}.twirl()",
                "have a Pauli twirl to use, given as out.faults(twirl=...)",
                ops,
                "Drop .twirl(), or pass twirl= to out.faults in the piece's lower.",
            )
        if twirled and twirl is not None:
            twirl = np.asarray(twirl, dtype=np.float64).reshape(k, -1)
            if twirl.shape[1] not in PAULI_OPS:
                Check.fail(
                    "out.faults(twirl=...)",
                    "give 3 (X, Y, Z) or 15 (IX to ZZ) probabilities per site",
                    twirl.shape[1],
                    "Pass twirl as a (k, 3) or (k, 15) array.",
                )
            cols = twirl.any(axis=0)
            ops = tuple(o for o, keep in zip(PAULI_OPS[twirl.shape[1]], cols) if keep)
            weights, twirl = twirl[:, cols], None
        weights = np.asarray(weights, dtype=np.float64).reshape(k, len(ops))
        block = Faults(
            self.piece,
            at,
            bool(after),
            np.asarray(a, dtype=np.int64).reshape(k),
            None if b is None else np.asarray(b, dtype=np.int64).reshape(k),
            tuple(tuple((int(c), int(slot)) for c, slot in branch) for branch in ops),
            weights,
            None if twirl is None else np.asarray(twirl, dtype=np.float64).reshape(k, -1),
            np.zeros((k, 0), dtype=np.int64),
            np.zeros((k, 0)),
            fire,
        )
        if chains is not None:
            block.couple(chains, 1.0 if gains is None else gains)
        self._write(block, drawn)

    def _write(self, block: Faults, drawn: bool = False) -> None:
        raw = None
        if self._raw is not None:
            raw = copy.copy(block)
            self._raw.append((raw, drawn))
        self._modify(block, drawn)
        block.seq, self._seq = self._seq, self._seq + 1
        if raw is not None:
            raw.seq = block.seq
        self.faults_.append(block)

    def _modify(self, block: Faults, drawn: bool = False) -> None:
        for mod in () if drawn else sorted(self.modifiers, key=lambda m: m.last):
            if not mod.targets(self.piece):
                continue
            if block.kind not in mod.kinds and mod.of is None:
                continue
            pushed = block.fire
            mod.modify(block, self.schedule, self)
            if block.kind == "leak" and block.fire is not pushed and "leak" not in mod.kinds:
                Check.fail(f"{mod.key}(of={sorted(mod.of)})", f"reach a leak rate ({self.piece.key}'s) without a push", mod.key,
                           "Only a Level (by=) is pushed by a leak. Level and Drift reach leak rates." + see("correlated#aim-a-modifier"))  # fmt: skip
            if block.kind in _WHAT and block.kind != "leak" and block.fire is not None:
                Check.fail(f"{mod.key}(of={sorted(mod.of or ())})", f"push a chain from {_WHAT[block.kind]} ({self.piece.key}'s)", mod.key,
                           "A record flip pushes nothing. Aim it at the piece's fault sites." + see("correlated#aim-a-modifier"))  # fmt: skip

    def _rows(self, kind: str, at, p0, p1, by=None) -> None:
        # a record row block: (k, 2) chances given 0 and given 1
        at = np.asarray(at, np.int64).reshape(-1)
        k = len(at)
        w = np.stack(
            np.broadcast_arrays(np.asarray(p0, float).reshape(-1), np.asarray(p1, float).reshape(-1), at)[:2], axis=1
        )
        self._write(Faults(self.piece, at, False, self.schedule.a[at].astype(np.int64), None, (), w, None,
                           np.zeros((k, 0), dtype=np.int64), np.zeros((k, 0)), None, kind,
                           None if by is None else np.asarray(by, np.int64).reshape(-1)))  # fmt: skip

    def drop(self, at) -> None:
        """
        Leave the gates at op rows `at` out of the program, as for a gate that fails for sure (`Off(1)`).

        Every place stays where it was.

        **Parameters**

        - `at` (array-like of int): the op rows of the gates.

        **Example**

        ```python run
        import numpy as np
        from qliff import Circuit
        from qliff.noise import Piece


        class NoX(Piece):
            def lower(self, s, out):
                out.drop(np.flatnonzero(s.is_gate(["X"])))


        print(Circuit(1).X(0).M(0).noise(NoX()).sample(10, seed=1).counts())
        ```
        """
        self.drops_.append(np.asarray(at, dtype=np.int64).reshape(-1))

    def flips(self, at, p01, p10) -> None:
        """
        Write record flips at measurement ops `at`. The state is not touched.

        **Parameters**

        - `at` (array-like of int, shape (k,)): the op rows of the measurements.
        - `p01` (float or array-like, shape (k,)): the chance to record 1 when the outcome is 0.
        - `p10` (float or array-like, shape (k,)): the chance to record 0 when the outcome is 1.

        **Example**

        ```python run
        import numpy as np
        from qliff import Circuit
        from qliff.noise import Piece


        class Misread(Piece):
            def lower(self, s, out):
                out.flips(np.flatnonzero(s.is_measure()), 0.1, 0.0)


        print(Circuit(1).M(0).noise(Misread()).sample(1000, seed=1).counts())
        ```
        """
        self._rows("flip", at, p01, p10)

    def cross(self, at, by, p0, p1) -> None:
        """
        Write readout crosstalk: the record of measurement op `at` flips with a chance set by the outcome of measurement op `by`.
        The outcome of `by` is taken before its own record flip, and no gate may read the flipped record before `by`
        is read.

        **Parameters**

        - `at` (array-like of int, shape (k,)): the op rows of the measurements whose records flip.
        - `by` (array-like of int, shape (k,)): the op rows of the measurements whose outcomes
          set the chance.
        - `p0` (float or array-like, shape (k,)): the flip chance where `by` meets 0.
        - `p1` (float or array-like, shape (k,)): the flip chance where `by` meets 1.

        **Example**

        ```python run
        import numpy as np
        from qliff import Circuit
        from qliff.noise import Piece


        class Spill(Piece):
            def lower(self, s, out):
                m = np.flatnonzero(s.is_measure())
                out.cross(m[1:], m[:1], 0.0, 0.5)  # qubit 1's record flips half the time qubit 0 meets 1


        print(Circuit(2).X(0).M(0, 1).noise(Spill()).sample(1000, seed=1).counts())
        ```
        """
        self._rows("cross", at, p0, p1, by)

    def resets(self, at, p01, p10) -> None:
        """
        Write resets that fail by the state they meet, at reset ops `at` (R or MR). A failed reset leaves the qubit
        in |1>, as a hidden readout and an X, and touches no record.

        **Parameters**

        - `at` (array-like of int, shape (k,)): the op rows of the resets.
        - `p01` (float or array-like, shape (k,)): the chance to end in |1> where the qubit was |0>.
        - `p10` (float or array-like, shape (k,)): the chance to stay in |1> where the qubit was |1>.

        **Example**

        ```python run
        import numpy as np
        from qliff import Circuit
        from qliff.noise import Piece


        class Weak(Piece):
            def lower(self, s, out):
                out.resets(np.flatnonzero(s.is_reset()), 0.2, 0.0)


        print(Circuit(1).R(0).M(0).noise(Weak()).sample(1000, seed=1).counts())
        ```
        """
        self._rows("fail", at, p01, p10)

    def chains(self, n: int, levels, init=None) -> int:
        """
        Make `n` new hidden chains, with ids from the returned one on. Every shot carries one state per chain, and a
        site coupled to a chain (`chains=` in `faults` or `leaks`) has its weights multiplied by that state's level.

        **Parameters**

        - `n` (int): how many chains to make.
        - `levels` (array-like of float): the rate multiplier of each state.
        - `init` (array-like of float, or None, default None): the distribution each shot starts
          from, one entry per state. None starts every shot in state 0.

        **Returns**

        `int`: the id of the first new chain.

        **Raises**

        - `ValueError`: `init` does not have one entry per level, or it is not a distribution.

        **Example**

        ```python run
        import numpy as np
        from qliff import Circuit
        from qliff.noise import Piece


        class Sometimes(Piece):
            def lower(self, s, out):
                # one hidden coin per shot: on, every X is followed by a sure X
                coin = out.chains(1, levels=[0.0, 1.0], init=[0.5, 0.5])
                rows = np.flatnonzero(s.is_gate(["X"]))
                w = np.ones((len(rows), 1))
                out.faults(rows, s.a[rows], ops=(((3, 0),),), weights=w, chains=np.full(len(rows), coin))


        print(Circuit(1).X(0).M(0).noise(Sometimes()).sample(1000, seed=1).counts())
        ```
        """
        levels = np.asarray(levels, dtype=np.float64)
        init = np.eye(len(levels))[0] if init is None else np.asarray(init, dtype=np.float64)
        Check.count(init, len(levels), "out.chains(init=...)", "Pass one init entry per level.")
        if (init < 0.0).any() or abs(init.sum() - 1.0) > 1e-9:
            Check.fail(
                f"{getattr(self.piece, 'key', 'a chain')}'s init",
                "be a distribution: entries of 0 or more that sum to 1",
                init.tolist(),
                "Pass init as chances that sum to 1.",
            )
        spec = (tuple(levels.tolist()), tuple(init.tolist()))
        at = self.spec_at.setdefault(spec, len(self.specs))
        if self._specs is not None:
            self._specs.append((spec, at))
        if at == len(self.specs):
            self.specs.append(spec)
        first = len(self.chain_spec)
        self.chain_spec += [at] * int(n)
        self.chain_view += [-1] * int(n)

        return first

    def views(self, of, levels) -> int:
        """
        Make one view of each chain in `of`, with ids from the returned one on. A view has its chain's state but
        levels of its own, so one hidden state can scale sites by different tables, and it is never stepped or pushed.

        **Parameters**

        - `of` (array-like of int): the chains to view.
        - `levels` (array-like of float): one row of levels for every view, or one row per view.

        **Returns**

        `int`: the id of the first view.

        **Raises**

        - `ValueError`: `levels` has more than one row, but not one row per chain in `of`.

        **Example**

        ```python run
        import numpy as np
        from qliff import Circuit
        from qliff.noise import Piece


        class OneOrOther(Piece):
            def lower(self, s, out):
                coin = out.chains(1, levels=[0.0, 1.0], init=[0.5, 0.5])
                other = out.views([coin], levels=[1.0, 0.0])
                rows = np.flatnonzero(s.is_measure())
                w = np.ones((len(rows), 1))
                # qubit 0 flips when the coin is on, qubit 1 when it is off
                out.faults(rows, s.a[rows], ops=(((3, 0),),), weights=w, after=False, chains=np.array([coin, other]))


        print(Circuit(2).M(0, 1).noise(OneOrOther()).sample(1000, seed=1).counts())
        ```
        """
        of = np.asarray(of, dtype=np.int64).reshape(-1)
        levels = np.asarray(levels, dtype=np.float64)
        if levels.ndim == 1:
            first = self.chains(len(of), levels, np.eye(len(levels))[0])
        else:
            if levels.shape[0] != len(of):
                Check.fail(
                    "out.views(levels=...)",
                    f"be one row, or one row per chain in of ({len(of)} rows)",
                    levels.shape,
                    f"Pass one row of levels, or {len(of)} rows.",
                )
            first = len(self.chain_spec)
            init = tuple(np.eye(levels.shape[1])[0].tolist())
            for row in map(tuple, levels.tolist()):
                at = self.spec_at.setdefault((row, init), len(self.specs))
                if self._specs is not None:
                    self._specs.append(((row, init), at))
                if at == len(self.specs):
                    self.specs.append((row, init))
                self.chain_spec.append(at)
            self.chain_view += [-1] * len(of)
        self.chain_view[first:] = of.tolist()

        return first

    def matrix(self, t) -> int:
        """
        Register a K x K transition matrix for `steps` and return its id.

        **Parameters**

        - `t` (array-like, shape (K, K)): the chance to go from state i (row) to state j
          (column). Each row sums to 1.

        **Returns**

        `int`: the id to pass to `steps` (see the example there).

        **Raises**

        - `ValueError`: `t` is not square, or a row does not sum to 1 (to within 1e-9).
        """
        t = np.asarray(t, dtype=np.float64)
        # 1e-9 is the core's bound: np.allclose passes rows off by 1e-5 that the core refuses
        if t.ndim != 2 or t.shape[0] != t.shape[1] or not (abs(t.sum(axis=1) - 1.0) <= 1e-9).all():
            Check.fail(
                f"{getattr(self.piece, 'key', 'a piece')}'s transition matrix",
                "be square, with rows that sum to 1",
                t.tolist(),
                "Divide each row by its sum.",
            )
        self.mats.append(t)

        return len(self.mats) - 1

    def steps(self, at, first: int, count: int, matrix: int, after: bool = False) -> None:
        """
        Step chains `first` to `first + count - 1` once with `matrix`, at each op row of `at`.

        **Parameters**

        - `at` (array-like of int): the op rows to step at.
        - `first` (int): the first chain, as `chains` returned it.
        - `count` (int): how many chains to step, from `first` on.
        - `matrix` (int): the matrix id, as `matrix` returned it.
        - `after` (bool, default False): True steps right after op `at`, False right before it.

        **Example**

        ```python run
        import numpy as np
        from qliff import Circuit
        from qliff.noise import Piece


        class Late(Piece):
            def lower(self, s, out):
                # off at the first X, then a step turns it on for the second
                chain = out.chains(1, levels=[0.0, 1.0])
                turn = out.matrix([[0.0, 1.0], [1.0, 0.0]])
                rows = np.flatnonzero(s.is_gate(["X"]))
                out.steps(rows[1:], chain, 1, turn)
                w = np.ones((len(rows), 1))
                out.faults(rows, s.a[rows], ops=(((3, 0),),), weights=w, chains=np.full(len(rows), chain))


        print(Circuit(1).X(0).X(0).M(0).noise(Late()).sample(1000, seed=1).counts())
        ```
        """
        self.steps_.append(
            (
                np.asarray(at, np.int64).reshape(-1),
                int(first),
                int(count),
                int(matrix),
                bool(after),
                self.piece,
                self._seq,
            )
        )
        self._seq += 1

    def peeks(self, at, chain: int, qubit, bit: int) -> None:
        """
        Set bit `bit` of `chain`'s state to the outcome of each measurement op of `at` (an M or MR of `qubit`), right
        after it. The bit holds the outcome before the readout flip, so a piece can condition on the qubit's state.

        **Parameters**

        - `at` (array-like of int): the op rows of the measurements.
        - `chain` (int): the chain, with 2^k states of its own (not a view). Its `init` is what a
          detector error model prices it at.
        - `qubit` (int or array-like of int, one per row of `at`): the measured qubit.
        - `bit` (int): the bit of the chain's state to set.
        """
        # a peek is a step with matrix -1 - bit
        at = np.asarray(at, np.int64).reshape(-1)
        for a, q in zip(at.tolist(), np.broadcast_to(qubit, at.shape).tolist()):
            self.steps(np.array([a]), int(chain), int(q), -1 - int(bit), after=True)

    def leaks(self, at, a, b=None, *, how: int, rate, chains=None, gains=None, fire=None, kind: int = 0) -> None:
        """
        Write ways into leakage or loss, right before op rows `at`.

        The modifiers that target the piece add their rows on the leaking qubit: `Level`, which
        may push, or one that names the piece with `of=`, which may not.

        **Parameters**

        - `at` (array-like of int, shape (k,)): the op rows.
        - `a` (array-like of int, shape (k,)): each op's first qubit.
        - `b` (array-like of int, shape (k,), or None, default None): each pair gate's second
          qubit, for `how` 0 and 1.
        - `how` (int): the way in, a `qliff_core` LEAK_* code:
          - 0: the pair gate leaks `b`, given the pair is in |11>.
          - 1: the same, but `a` leaks.
          - 2: the measurement of `a` leaves it leaked, given it read 1.
          - 3: `a` leaks, whatever its state.
          - 4: `a` is lost, whatever its state (an atom that is gone, `qliff.noise.Loss`).
          - 5: the same as 4, and no measurement reports it.
          - 6: `a` is lost, given it is in |1> (a hidden Z readout).
          - 7: the same as 6, exact: it also carries the no-loss tilt, a signed weight.
          - 8: the measurement of `a` reports it lost though it is there (a false flag).
          - 9: the measurement of `a` reports it present though it is lost (a missed flag, one per read).
        - `rate` (float or array-like, shape (k,)): the chance of each way in.
        - `chains`, `gains`, `fire`: as in `faults`. A qubit that leaks here puts the fired
          chain in the state.
        - `kind` (int, default 0): the stay class the ways lead to, as `leak_rules` returned it.

        **Example**

        ```python run
        import numpy as np
        from qliff import Circuit
        from qliff.noise import Piece


        class Out20(Piece):
            def lower(self, s, out):
                # a leaked qubit reads 1 half the time
                kind = out.leak_rules(seep=0.0, read1=0.5, reset_clear=1.0)
                m = np.flatnonzero(s.is_measure())
                out.leaks(m, s.a[m], how=3, rate=0.2, kind=kind)


        print(Circuit(1).M(0).noise(Out20()).sample(1000, seed=1).counts())
        ```
        """
        at, a = np.asarray(at, np.int64).reshape(-1), np.asarray(a, np.int64)
        k = at.size
        leaker = np.broadcast_to(a if b is None or how != 0 else np.asarray(b, np.int64), (k,))
        on = (np.broadcast_to(a, (k,)), None if b is None else np.broadcast_to(np.asarray(b, np.int64), (k,)))
        # the stay class sits above `how`, in bits 16 to 23 of the packed op
        block = Faults(self.piece, at, False, leaker, None, (), np.broadcast_to(np.asarray(rate, float), (k,)).reshape(k, 1), None,
                       np.zeros((k, 0), dtype=np.int64), np.zeros((k, 0)), fire, "leak", None, int(how) | int(kind) << 8, on)  # fmt: skip
        if chains is not None:
            block.couple(chains, 1.0 if gains is None else gains)
        self._write(block)

    def leak_rules(
        self, *, seep, read1, reset_clear, kick_x=None, kick_z=None, hop=None, mclear=None, kick_pair=None
    ) -> int:
        """
        Say what a qubit that is out (leaked or lost) does, and return a new stay class. Each number is one number
        for all, or one per circuit qubit, shape (n_qubits,).

        **Parameters**

        - `seep` (float or array-like): the chance to fall back to |1>, per pair gate it joins.
        - `read1` (float or array-like): the chance a measurement records 1.
        - `reset_clear` (float or array-like): the chance a reset returns it.
        - `kick_x` (tuple (ops, weights), or None, default None): the one-qubit table its gate
          partner takes when the partner's axis is X (a CX target). `weights` has shape
          (n_qubits, branches), indexed by the leaked qubit. None means no kick.
        - `kick_z` (tuple (ops, weights), or None, default None): the same, when the partner's
          axis is Z (every other partner).
        - `hop` (float or array-like, or None, default None): the chance the leak moves to an
          excited partner, per pair gate. None means 0.
        - `mclear` (float or array-like, or None, default None): the chance an M returns it to
          |0>, as a reset does with `reset_clear`. None means 0.
        - `kick_pair` (tuple (leaked, partner, kick_x, kick_z), or None, default None): circuit
          qubits of shape (m,) and the tables, weights of shape (m, branches), that a gate of
          that pair puts on the partner in place of the leaked qubit's own.

        **Returns**

        `int`: the stay class, to pass as `kind=` to `leaks` (see the example there).

        **Raises**

        - `ValueError`: the circuit already carries 256 stay classes.
        """
        if len(self.leak_rules_) >= 256:
            Check.fail(
                "circuit.noise(...)",
                "carry at most 256 leakage and loss pieces",
                len(self.leak_rules_) + 1,
                "Merge leakage and loss pieces that share their numbers.",
            )
        self.leak_rules_.append(
            dict(
                seep=seep,
                read1=read1,
                reset_clear=reset_clear,
                kick_x=kick_x,
                kick_z=kick_z,
                hop=hop,
                mclear=mclear,
                kick_pair=kick_pair,
            )
        )

        return len(self.leak_rules_) - 1

    def leak_hops(self, kind: int, to: int) -> None:
        """
        Make a stay of class `kind` that hops to a partner become class `to` there.

        The hop is one way: give `to` no hop of its own.

        **Parameters**

        - `kind` (int): the class that hops, as `leak_rules` returned it.
        - `to` (int): the class it becomes on the partner, as `leak_rules` returned it.

        **Raises**

        - `ValueError`: `kind` or `to` is not a class that `leak_rules` returned.
        """
        if not (0 <= kind < len(self.leak_rules_) and 0 <= to < len(self.leak_rules_)):
            Check.fail(
                "out.leak_hops(kind, to)",
                "name classes that out.leak_rules returned",
                (kind, to),
                "Pass the numbers out.leak_rules gave back.",
            )
        self.leak_rules_[kind]["hop_to"] = int(to)

    def leak_stays(self, kind: int, shares) -> None:
        """
        Split the stays that lead to class `kind` over the classes `kind`, `kind + 1`, and on.

        A stay that a way in leads to class `kind` is of class `kind + j` with chance
        `shares[j]`, drawn once when it begins (a kick angle the stay holds).

        **Parameters**

        - `kind` (int): the first class, as `leak_rules` returned it.
        - `shares` (array-like of float): the chance of each class from `kind` on. The shares
          are 0 or more and sum to 1.

        **Raises**

        - `ValueError`: a share is below 0, the shares do not sum to 1, or they reach past the
          last class that `leak_rules` returned.
        """
        shares = np.asarray(shares, dtype=np.float64)
        if (shares < 0.0).any() or abs(shares.sum() - 1.0) > 1e-9 or kind + len(shares) > len(self.leak_rules_):
            Check.fail(
                "out.leak_stays(kind, shares)",
                "give shares of 0 or more that sum to 1, over classes that out.leak_rules returned",
                shares.tolist(),
                "Pass one share per class from kind on.",
            )
        self.leak_pick_[int(kind)] = shares


def _owes_rate(piece: Piece, rates) -> None:
    """
    Refuse a piece whose every rate is 0 and every other setting its default: it lands nothing, and a fit cannot
    move a rate that starts at 0. A setting given on its own (a refill, a kick) is a rule a longer run can use.
    """
    import inspect

    def given(v) -> bool:
        if v is None:
            return False

        values = list(v.values()) if isinstance(v, dict) else v
        if isinstance(values, list) and values and isinstance(values[0], tuple):
            values = [w for _a, w in values]

        return bool(np.any(np.asarray(values, dtype=np.float64) != 0.0))

    def default(k, v) -> bool:
        return not isinstance(v, dict) and bool(np.all(np.asarray(v, dtype=object) == sig[k].default))

    sig = inspect.signature(type(piece)).parameters
    if any(given(piece.params.get(k)) for k in rates):
        return

    if any(k in sig and not default(k, v) for k, v in piece.params.items() if k not in rates):
        return
    name = type(piece).__name__
    Check.fail(
        f"{name}()",
        "have a rate above 0",
        0.0,
        f"Pass one, as {name}(1e-3): with every rate 0 it lands nothing, and a fit cannot move a 0.",
    )


def _rng(seed) -> np.random.Generator:
    return seed if isinstance(seed, np.random.Generator) else np.random.default_rng(derive(seed, "vary"))


class Piece:
    """
    One kind of noise: what happens, where it lands, and its rates. To write your own piece, subclass it and give
    the channel per place in `channel`, or override `lower` with array code, as every built-in piece does.

    **Parameters**

    - `params` (keyword arguments): the piece's numbers and options. They are kept in `params`
      and read as attributes (`piece.t1`).

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.noise import Piece
    from qliff.noise.channel import PauliChannel


    class Flip(Piece):
        events = ("gate",)
        rates = ("p",)

        def __init__(self, p):
            super().__init__(p=p)

        def channel(self, site):
            return PauliChannel({"X": self.p})


    print(Circuit(1).X(0).M(0).noise(Flip(0.1)).sample(1000, seed=1).counts())
    ```
    """

    name = ""
    """The key that `Noise.without`, `Noise.only` and `Noise.set` know the piece by (str). Empty means the class name in lower case."""
    events: tuple = ("gate",)
    """Where the piece lands unless re-aimed (tuple of str): any of "gate", "idle", "measure", "reset" and "start"."""
    rates: tuple = ()
    """The names of the parameters that are rates (tuple of str): `vary` jitters them and a fit tunes them."""
    twirled = False
    """True for a piece made by `twirl()`."""

    def __init__(self, **params):
        self.params = dict(params)
        """The piece's parameters, as given at construction (dict)."""
        self.where = Where()
        """Where `after`, `idle`, `at` and `on` aimed the piece: events, gates, qubits and pairs, None for the piece's own default."""

    def __getattr__(self, key: str):
        params = self.__dict__.get("params")
        if params is None or key not in params:
            raise AttributeError(key)

        return params[key]

    @property
    def key(self) -> str:
        """
        The piece's key (str): its `name`, or the class name in lower case.
        """
        return self.name or type(self).__name__.lower()

    @property
    def tags(self) -> set[str]:
        """
        The names that `Noise.without` and `Noise.only` match (set of str): the key, the events, and the gates it follows in lower case.
        """
        events = self.where.events or self.events
        gates = self.where.gates or ()

        return {self.key, *events, *(g.lower() for g in gates)}

    def _but(self, **changes) -> Piece:
        out = copy.copy(self)
        out.params = dict(self.params)
        out.where = replace(self.where, **changes)

        return out

    def after(self, *gates: str) -> Piece:
        """
        Return a copy that lands only after these gates.

        **Parameters**

        - `gates` (str): gate names in any case, "1q" for every one-qubit gate, or "2q" for every
          two-qubit gate.

        **Returns**

        `Piece`: the re-aimed copy.

        **Raises**

        - `ValueError` (when the circuit compiles): a name is not a gate name, "1q" or "2q".

        **Example**

        ```python run
        from qliff import Circuit
        from qliff.noise import Depolarize

        c = Circuit(2).H(0).CX(0, 1).M(0, 1)
        print(c.noise(Depolarize(0.1).after("cx")).sample(1000, seed=1).counts())
        ```
        """
        return self._but(events=("gate",), gates=tuple(g if g in ("1q", "2q") else g.upper() for g in gates))

    def idle(self) -> Piece:
        """
        Return a copy that lands only in idle time, while a qubit waits.

        **Returns**

        `Piece`: the re-aimed copy.

        **Example**

        ```python run
        from qliff import Circuit
        from qliff.noise import Depolarize

        # qubit 1 waits while qubit 0 is measured
        c = Circuit(2).X(0).X(1).M(0).X(1).M(1)
        print(c.noise(Depolarize(0.3).idle()).sample(1000, seed=1).counts())
        ```
        """
        return self._but(events=("idle",), gates=None)

    def at(self, *events: str) -> Piece:
        """
        Return a copy that lands at these events only.

        **Parameters**

        - `events` (str): any of "measure" (right before a measurement), "reset" (right after
          one), "start" (right before a qubit's first op, for a qubit that does not begin
          clean), "gate" (after every gate) and "idle" (in idle time).

        **Returns**

        `Piece`: the re-aimed copy.

        **Raises**

        - `ValueError`: an event is not one of these five.

        **Example**

        ```python run
        from qliff import Circuit
        from qliff.noise import Depolarize

        c = Circuit(1).X(0).M(0)
        print(c.noise(Depolarize(0.3).at("measure")).sample(1000, seed=1).counts())
        ```
        """
        for event in events:
            Check.one_of(event, "event", EVENTS, "Use at('measure'), at('reset') or at('start').")

        return self._but(events=tuple(events), gates=None)

    def on(self, *targets) -> Piece:
        """
        Return a copy that lands only on these qubits or pairs. A two-qubit channel lands on gates with both qubits
        listed, or on the listed pairs in either order.

        **Parameters**

        - `targets` (int, or tuple (a, b)): qubits, or pairs of qubits for two-qubit gates.

        **Returns**

        `Piece`: the re-aimed copy.

        **Raises**

        - `ValueError` (when the circuit compiles): pairs are given to a piece that lands in
          idle time, at a measurement or at a reset.

        **Example**

        ```python run
        from qliff import Circuit
        from qliff.noise import Depolarize

        c = Circuit(2).X(0).X(1).M(0, 1)
        print(c.noise(Depolarize(0.3).on(1)).sample(1000, seed=1).counts())
        ```
        """
        qubits = tuple(t for t in targets if not isinstance(t, tuple))
        pairs = tuple(tuple(sorted(t)) for t in targets if isinstance(t, tuple))

        return self._but(qubits=qubits or None, pairs=pairs or None)

    def set(self, value=None, **params) -> Piece:
        """
        Return a copy with other numbers.

        **Parameters**

        - `value` (number, dict, or None, default None): a number sets the first of `rates`. A
          dict sets the parameters it names. None sets only `params`.
        - `params` (keyword arguments): parameters to set by name.

        **Returns**

        `Piece`: the copy.

        **Raises**

        - `ValueError`: a name is not one of the piece's parameters.

        **Example**

        ```python run
        from qliff.noise import Depolarize

        print(Depolarize(0.01).set(0.02))
        print(Depolarize(0.01).set(p2=0.05))
        ```
        """
        out = self._but()
        if value is not None:
            if isinstance(value, dict):
                params = {**value, **params}
            else:
                params = {self.rates[0]: value, **params}
        for key in params:
            Check.one_of(key, f"{self.key} parameter", self.params, "Pass a parameter name from that list.")
        out.params.update(params)

        return out

    def vary(self, rel: float, seed: int | np.random.Generator | None = None) -> Piece:
        """
        Return a copy with every rate up to `rel` off, as `Noise.vary` does for a sum.

        Each number gets its own uniform factor from 1 - rel to 1 + rel.

        **Parameters**

        - `rel` (float): the largest relative change.
        - `seed` (int, `numpy.random.Generator`, or None, default None): the random seed, or a generator to draw
          from. None draws a fresh one.

        **Returns**

        `Piece`: the copy.

        **Example**

        ```python run
        from qliff.noise import Depolarize

        print(Depolarize(0.01).vary(0.5, seed=1).p)
        ```
        """
        rng = _rng(seed)

        def jitter(v):
            if isinstance(v, dict):
                # one draw for all entries gives the same numbers as one draw each, in order
                return dict(
                    zip(
                        v,
                        (
                            np.fromiter(v.values(), np.float64, len(v)) * rng.uniform(1.0 - rel, 1.0 + rel, size=len(v))
                        ).tolist(),
                    )
                )

            v = np.asarray(v, dtype=np.float64)
            out = v * rng.uniform(1.0 - rel, 1.0 + rel, size=v.shape)

            return float(out) if out.ndim == 0 else out

        return self.set(**{k: jitter(self.params[k]) for k in self.rates})

    def numbers(self) -> np.ndarray:
        """
        Give the rates as one flat vector, the numbers a fit searches over.

        The rates come in `rates` order. A dict rate gives its values in sorted key order.

        **Returns**

        `numpy.ndarray`: the float64 vector.

        **Example**

        ```python run
        from qliff.noise import Depolarize

        p = Depolarize(0.01, p2=0.02)
        print(p.numbers(), p.with_numbers([0.03, 0.04]))
        ```
        """
        parts = [
            np.asarray([v[k] for k in sorted(v)] if isinstance(v, dict) else v, dtype=np.float64).ravel()
            for v in (self.params[k] for k in self.rates)
        ]

        return np.concatenate(parts) if parts else np.zeros(0)

    def with_numbers(self, x) -> Piece:
        """
        Return a copy with its rates read back from a flat vector, the inverse of `numbers` (see the example there).

        **Parameters**

        - `x` (array-like of float): the vector, as `numbers` gives it.

        **Returns**

        `Piece`: the copy.
        """
        x = np.asarray(x, dtype=np.float64)
        new, i = {}, 0
        for k in self.rates:
            v = self.params[k]
            if isinstance(v, dict):
                new[k] = dict(zip(sorted(v), x[i : i + len(v)].tolist()))
                i += len(v)
            else:
                shape = np.shape(v)
                size = int(np.prod(shape, dtype=np.int64))
                chunk = x[i : i + size]
                new[k] = float(chunk[0]) if shape == () else chunk.reshape(shape).copy()
                i += size

        return self.set(**new)

    def positive(self) -> Piece:
        """
        Return the nearest piece whose shots need no signed weights, this piece unless its class says otherwise. The
        result is never a twirl: a piece with no positive form raises.

        **Returns**

        `Piece`: the positive piece, or this piece.

        **Raises**

        - `Unsupported`: the piece has no positive form, such as a leak kick that is a coherent
          rotation.

        **Example**

        ```python run
        from qliff.noise import AD

        print(AD(t1=80e-6, exact=True).positive())
        ```
        """
        return self

    def twirl(self) -> Piece:
        """
        Return this piece with its channel replaced by its Pauli twirl wherever it is not a mix of Paulis. Use it as
        a last resort: the twirl loses what made the piece damping or coherent, and the result says so in `twirled`.

        **Returns**

        `Piece`: the twirled copy.

        **Example**

        ```python run
        from qliff.noise import AD

        piece = AD(t1=80e-6).twirl()
        print(piece, piece.twirled)
        ```
        """
        out = self._but()
        out.twirled = True

        return out

    def pick(self, s: Schedule, event: str) -> np.ndarray:
        """
        Give the rows this piece lands on for `event`, as `after` and `on` aimed it: op rows, or idle-window rows for
        "idle". A row is kept when any of its qubits is listed in `on`, and the piece narrows it further.

        **Parameters**

        - `s` (`Schedule`): the circuit laid out in time.
        - `event` (str): "gate", "idle", "measure", "reset" or "start".

        **Returns**

        `numpy.ndarray`: the rows, sorted.

        **Raises**

        - `ValueError`: the piece is aimed at pairs with `on`, and `event` is not "gate".

        **Example**

        ```python run
        from qliff import Circuit
        from qliff.noise import Piece


        class Look(Piece):
            def lower(self, s, out):
                print(self.pick(s, "gate").tolist(), self.pick(s, "measure").tolist())


        Circuit(2).H(0).CX(0, 1).M(0, 1).noise(Look().after("CX")).program()
        ```
        """
        w = self.where
        if w.pairs is not None and event != "gate":
            Check.fail(f"{self.key}.on({', '.join(map(str, w.pairs))})", f"name qubits, not pairs, to land at {event}", w.pairs,
                       "Aim it with after(...) at two-qubit gates, or name the qubits: on(0, 1)." + see("noise#aim-a-piece"))  # fmt: skip
        if event == "start":
            at, q = starts(s)

            return np.unique(at if w.qubits is None else at[np.isin(q, w.qubits)])

        if event == "idle":
            keep = np.ones(len(s.idle_q), dtype=bool)
            if w.qubits is not None:
                keep &= np.isin(s.idle_q, w.qubits)

            return np.flatnonzero(keep)

        if event == "gate":
            keep = s.is_gate(w.gates)
        else:
            keep = s.is_measure() if event == "measure" else s.is_reset()
        if w.qubits is not None:
            keep &= np.isin(s.a, w.qubits) | np.isin(s.b, w.qubits)
        if w.pairs is not None:
            lo, hi = np.minimum(s.a, s.b), np.maximum(s.a, s.b)
            keep &= np.isin(lo * (s.num_qubits + 1) + hi, [a * (s.num_qubits + 1) + b for a, b in w.pairs])

        return np.flatnonzero(keep)

    def places(self, s: Schedule, only1: bool = False):
        """
        Give the one-qubit places of this piece, in groups that share a side.

        A gate lands on each of its qubits. Under `on(qubits)`, only the listed qubits are kept.

        **Parameters**

        - `s` (`Schedule`): the circuit laid out in time.
        - `only1` (bool, default False): True keeps only the one-qubit gates for "gate".

        **Returns**

        Iterator of tuples (at, q, after, dt): the op rows (int array), the qubits (int array),
        True for right after the ops or False for right before them (bool), and how long each op
        or wait lasts (float64 array, seconds, 0 at the start).

        **Example**

        ```python run
        from qliff import Circuit
        from qliff.noise import Piece


        class Look(Piece):
            events = ("gate", "idle")

            def lower(self, s, out):
                for at, q, after, dt in self.places(s):
                    print(at.tolist(), q.tolist(), after, dt.tolist())


        Circuit(2).X(0).X(1).M(0).X(1).M(1).noise(Look()).program()
        ```
        """
        listed = self.where.qubits
        for event in self.where.events or self.events:
            rows = self.pick(s, event)
            if event == "start":
                at, q = starts(s)
                groups = [(at, q, False, np.zeros(len(at)))]
            elif event == "idle":
                side = np.zeros(len(rows), dtype=bool) if s.idle_after is None else s.idle_after[rows].astype(bool)
                groups = [(s.idle_at[rows[side == x]], s.idle_q[rows[side == x]], x, s.idle_dt[rows[side == x]])
                          for x in (False, True) if not x or side.any()]  # fmt: skip
            else:
                if only1 and event == "gate":
                    rows = rows[s.b[rows] == NONE]
                two = rows[s.b[rows] != NONE]
                at, q = np.concatenate([rows, two]), np.concatenate([s.a[rows], s.b[two]])
                groups = [(at, q, event != "measure", s.dt[at])]
            for at, q, after, dt in groups:
                if listed is not None:
                    keep = np.isin(q, listed)
                    at, q, dt = at[keep], q[keep], dt[keep]
                yield at, q, after, dt

    def stays(self, where: str) -> None:
        """
        Refuse a re-aim that would move a piece with one place of its own. Call it in such a piece's `lower`, so that
        `after`, `idle` or `at` raises instead of being ignored.

        **Parameters**

        - `where` (str): where the piece lands, for the message, as
          'at "measure" (aim it with on(qubits))'.

        **Raises**

        - `ValueError`: the piece was re-aimed with `after`, `idle` or `at`.

        **Example**

        ```python run
        from qliff import Circuit
        from qliff.noise import Readout

        try:
            Circuit(1).M(0).noise(Readout(0.01).idle()).program()
        except ValueError as e:
            print(e)
        ```
        """
        w = self.where
        if w.gates is not None or (w.events is not None and set(w.events) != set(self.events)):
            Check.fail(
                type(self).__name__,
                f"land {where}",
                w.gates or w.events,
                f"Drop .after(), .idle() and .at() from {type(self).__name__}(...).{see('noise#aim-a-piece')}",
            )

    def sites(self, s: Schedule) -> Iterator[Site]:
        """
        Give every place this piece lands, one at a time, for a piece written the simple way.

        **Parameters**

        - `s` (`Schedule`): the circuit laid out in time.

        **Returns**

        Iterator of `Site`: one per place, event by event (see the example in `Site`).
        """
        name_of = {code: name for name, code in GATE_OPCODE.items() if name != "CNOT"}
        for event in self.where.events or self.events:
            if event == "start":
                for at, q in zip(*(x.tolist() for x in starts(s))):
                    if self.where.qubits is None or q in self.where.qubits:
                        yield Site("start", None, (q,), float(s.t0[at]), 0.0, at, False)
                continue

            for i in self.pick(s, event).tolist():
                if event == "idle":
                    q, at = int(s.idle_q[i]), int(s.idle_at[i])
                    after = s.idle_after is not None and bool(s.idle_after[i])
                    yield Site("idle", None, (q,), float(s.idle_t0[i]), float(s.idle_dt[i]), at, after)
                    continue

                qubits = (int(s.a[i]),) if s.b[i] == NONE else (int(s.a[i]), int(s.b[i]))
                gate = name_of[int(s.code[i])] if event == "gate" else ("M", "MR", "R")[int(s.code[i])]
                yield Site(event, gate, qubits, float(s.t0[i]), float(s.dt[i]), i, event != "measure")

    def channel(self, site: Site) -> Channel | None:
        """
        Give the channel that goes at `site`, or None for nothing. Override this to write a piece the simple way.

        **Parameters**

        - `site` (`Site`): the place, with its event, gate, qubits and times.

        **Returns**

        `Channel` or None: a one-qubit or two-qubit channel from `qliff.noise.channel`. A
        one-qubit channel at a two-qubit gate lands on each of its qubits.

        **Example**

        ```python run
        from qliff import Circuit
        from qliff.noise import Piece
        from qliff.noise.channel import PauliChannel


        class Wait(Piece):
            events = ("idle",)

            def channel(self, site):
                # an X with a chance that grows with the wait, 10% per microsecond
                return PauliChannel({"X": min(1.0, site.dt / 1e-5)})


        c = Circuit(2).X(0).X(1).M(0).X(1).M(1)
        print(c.noise(Wait()).sample(1000, seed=1).counts())
        ```
        """
        return None

    def lower(self, s: Schedule, out: Out) -> None:
        """
        Write this piece into `out`. Override it to write a piece with array code, or keep the default, which asks
        `channel(site)` place by place.

        **Parameters**

        - `s` (`Schedule`): the circuit laid out in time.
        - `out` (`Out`): where the piece writes its faults, flips, chains and leaks.

        **Example**

        ```python run
        import numpy as np
        from qliff import Circuit
        from qliff.noise import Piece


        class Flip(Piece):
            def __init__(self, p):
                super().__init__(p=p)

            def lower(self, s, out):
                for at, q, after, _dt in self.places(s):
                    w = np.full((len(at), 1), self.p)
                    out.faults(at, q, ops=(((3, 0),),), weights=w, after=after)


        print(Circuit(1).X(0).M(0).noise(Flip(0.1)).sample(1000, seed=1).counts())
        ```
        """
        listed = self.where.qubits
        for site in self.sites(s):
            ch = self.channel(site)
            if ch is None:
                continue

            groups = [site.qubits] if ch.arity == len(site.qubits) else [(q,) for q in site.qubits]
            for qubits in groups:
                if listed is not None and not set(qubits) <= set(listed):
                    continue

                branches = ch.branches(qubits)
                ops = tuple(tuple((_OPCODE[g], qubits.index(t[0])) for g, t in bops) for _w, bops in branches[1:])
                twirl = None if ch.is_pauli or ch.arity != 1 else [ch.pauli_twirl(qubits)]
                out.faults(
                    [site.at],
                    [qubits[0]],
                    [qubits[1]] if len(qubits) == 2 else None,
                    ops=ops,
                    weights=[[w for w, _ops in branches[1:]]],
                    after=site.after,
                    twirl=twirl,
                )

    def __add__(self, other) -> Noise:
        return Noise(self) + other

    def __repr__(self) -> str:
        args = ", ".join(f"{k}={v!r}" for k, v in self.params.items())

        return f"{type(self).__name__}({args})" + ".twirl()" * self.twirled


class Modifier(Piece):
    """
    A piece that lands nowhere itself and changes the rates of other pieces: a rate that drifts, follows a hidden
    level, or is pushed up by an earlier error. Write `prepare` to make chains and place their steps, and `modify`
    to edit each row block of the pieces it targets.

    **Parameters**

    - `of` (str, iterable of str, or None, default None): the pieces it acts on, by their
      `tags`. None means every other piece of the noise.
    - `params` (keyword arguments): the modifier's numbers and options, as for `Piece`.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.noise import Modifier, Pauli


    class Double(Modifier):
        def modify(self, block, s, out):
            block.weights = block.weights * 2


    c = Circuit(1).X(0).M(0)
    print(c.noise(Pauli(x=0.1) + Double(of="pauli")).sample(1000, seed=1).counts())
    ```
    """

    events: tuple = ()
    """A modifier lands nowhere itself (empty tuple)."""
    kinds: tuple = ("site",)
    """The kinds of row block it reaches while `of` is None (tuple of str, see `Faults`). With `of`, it reaches every kind."""
    last: bool = False
    """True when it edits a row after every other modifier has (bool)."""
    planned: bool = False
    """True when its `modify` reads only what `prepare` kept and its parameters that are not numbers. A row it edited then stays edited while those stay the same."""

    def __init__(self, of=None, **params):
        super().__init__(**params)
        self.of = None if of is None else {of} if isinstance(of, str) else set(of)
        """The tags of the pieces it acts on (set of str), or None for every other piece."""

    def targets(self, piece) -> bool:
        """
        Tell whether this modifier acts on `piece`. It never acts on itself or on another modifier.

        **Parameters**

        - `piece` (`Piece`): the piece to test.

        **Returns**

        `bool`: True when `of` is None or shares a tag with `piece`.
        """
        if piece is self or isinstance(piece, Modifier):
            return False

        return self.of is None or bool(self.of & piece.tags)

    def prepare(self, s: Schedule, out: Out) -> None:
        """
        Make chains and place their steps, once per compile, before any piece writes. The default does nothing.

        **Parameters**

        - `s` (`Schedule`): the circuit laid out in time.
        - `out` (`Out`): where to write the chains and steps.
        """

    def modify(self, block: Faults, s: Schedule, out: Out) -> None:
        """
        Edit one row block (`Faults`) of a piece this modifier targets, as the piece writes it. Scale `block.weights`
        for a rate known ahead, call `block.couple(chains, gains)` for a rate with a hidden state, or set `block.fire`
        to push a chain.

        **Parameters**

        - `block` (`Faults`): the row block, edited in place.
        - `s` (`Schedule`): the circuit laid out in time.
        - `out` (`Out`): the compile's output, with the chains `prepare` made.
        """

    def lower(self, s: Schedule, out: Out) -> None:
        """
        Write this modifier into `out` by calling `prepare` (see `Piece.lower`).
        """
        self.prepare(s, out)


def _pieces(x) -> tuple:
    if isinstance(x, Noise):
        return x.pieces

    if isinstance(x, Piece):
        return (x,)

    Check.fail("x in noise + x", "be a Piece or a Noise", x, "Add a noise piece, such as Depolarize(0.01).")


class Noise:
    """
    A sum of pieces, as `Depolarize(0.01) + Readout(0.05)` makes it.

    **Parameters**

    - `pieces` (`Piece`): the pieces, in the order they write.
    - `times` (dict or None, default None): the seconds each op takes, keyed by "1q", "2q", "M",
      "MR", "R" or a gate name. A value is a number, or an array by device qubit (a two-qubit
      gate also takes a {(a, b): seconds} dict). A missing key falls back to
      `qliff.noise.base.TIMES`. None sets no times.

    **Raises**

    - `ValueError` (when the circuit compiles): a `times` key is not one of those names.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.noise import Depolarize, Noise, Readout

    noise = Noise(Depolarize(0.01), times={"2q": 50e-9}) + Readout(0.05)
    print(len(noise), noise.times)
    print(Circuit(1).X(0).M(0).noise(noise).sample(1000, seed=1).counts())
    ```
    """

    layout: Layout | None = None
    """The device's `Layout`, or None. A device sets it."""
    chip = None
    """The device qubit each circuit qubit sits on (uint32 array), or None. A device sets it."""

    def __init__(self, *pieces: Piece, times: dict | None = None):
        self.pieces = tuple(pieces)
        """The pieces, in the order they write (tuple of `Piece`)."""
        self.times = dict(times or {})
        """The op times this noise sets, in seconds (dict)."""

    def _with(self, pieces) -> Noise:
        out = copy.copy(self)
        out.pieces = tuple(pieces)

        return out

    def __add__(self, other) -> Noise:
        out = self._with(self.pieces + _pieces(other))
        out.times = {**self.times, **getattr(other, "times", {})}

        return out

    def __iter__(self) -> Iterator[Piece]:
        return iter(self.pieces)

    def __len__(self) -> int:
        return len(self.pieces)

    def _known(self, keys) -> None:
        known = set().union(*(p.tags for p in self.pieces), EVENTS)
        for key in keys:
            Check.one_of(key, "noise piece or place", sorted(known), "Pass a piece name or a place from that list.")

    def without(self, *keys: str) -> Noise:
        """
        Return the noise without the pieces that match `keys`.

        **Parameters**

        - `keys` (str): piece names, or places: "gate", "idle", "measure", "reset", "start", or a
          gate a piece follows ("cx").

        **Returns**

        `Noise`: the other pieces.

        **Raises**

        - `ValueError`: a key is neither a tag of a piece nor a place.

        **Example**

        ```python run
        from qliff.noise import Depolarize, Readout

        noise = Depolarize(0.01) + Readout(0.05)
        print(noise.without("readout"))
        ```
        """
        self._known(keys)

        return self._with(p for p in self.pieces if not p.tags & set(keys))

    def only(self, *keys: str) -> Noise:
        """
        Return the noise with only the pieces that match `keys`.

        **Parameters**

        - `keys` (str): piece names or places, as in `without`.

        **Returns**

        `Noise`: the pieces that match.

        **Raises**

        - `ValueError`: a key is neither a tag of a piece nor a place.

        **Example**

        ```python run
        from qliff.noise import Depolarize, Readout

        noise = Depolarize(0.01) + Readout(0.05)
        print(noise.only("readout"))
        ```
        """
        self._known(keys)

        return self._with(p for p in self.pieces if p.tags & set(keys))

    def set(self, **values) -> Noise:
        """
        Return the noise with other numbers for the pieces named.

        **Parameters**

        - `values` (keyword arguments): per piece name, a number for its first rate, or a dict of
          parameters, as `set(readout=0.01)` or `set(crosstalk=dict(range=3, shape="exp"))`.

        **Returns**

        `Noise`: the noise with the new numbers.

        **Raises**

        - `ValueError`: a key is not a piece's name. A place, such as "gate" or "idle", names no
          piece.

        **Example**

        ```python run
        from qliff.noise import Depolarize, Readout

        noise = Depolarize(0.01) + Readout(0.05)
        print(noise.set(readout=0.1, depolarize=dict(p2=0.02)))
        ```
        """
        for key in values:
            Check.one_of(
                key,
                "noise piece",
                sorted({p.key for p in self.pieces}),
                "Pass a piece name from that list: a place names no piece.",
            )

        return self._with(p.set(values[p.key]) if p.key in values else p for p in self.pieces)

    def vary(self, rel: float, seed: int | None = None) -> Noise:
        """
        Return a random nearby noise, with every rate up to `rel` off (see `Piece.vary`).

        **Parameters**

        - `rel` (float): the largest relative change.
        - `seed` (int or None, default None): the random seed. None draws a fresh one.

        **Returns**

        `Noise`: the nearby noise.

        **Example**

        ```python run
        from qliff.noise import Depolarize, Readout

        print((Depolarize(0.01) + Readout(0.05)).vary(0.5, seed=1).numbers())
        ```
        """
        rng = _rng(seed)

        return self._with(p.vary(rel, rng) for p in self.pieces)

    def positive(self) -> Noise:
        """
        Return the nearest noise whose shots are plain shots, each piece by `Piece.positive` (T1 becomes a real
        reset). The result is never a twirl: ask for `twirl` by name.

        **Returns**

        `Noise`: the positive noise.

        **Raises**

        - `Unsupported`: a piece has no positive form, such as a leak kick that is a coherent
          rotation.

        **Example**

        ```python run
        from qliff.noise import AD, Readout

        print((AD(t1=80e-6, exact=True) + Readout(0.05)).positive())
        ```
        """
        return self._with(p.positive() for p in self.pieces)

    def twirl(self, *keys: str) -> Noise:
        """
        Return the noise with the pieces that match `keys`, or every piece with no keys, replaced by their Pauli
        twirls (see `Piece.twirl`). Use it as a last resort: the result says so in `twirled`.

        **Parameters**

        - `keys` (str): piece names or places, as in `without`.

        **Returns**

        `Noise`: the twirled noise.

        **Raises**

        - `ValueError`: a key is neither a tag of a piece nor a place.

        **Example**

        ```python run
        from qliff.noise import AD, Readout

        noise = (AD(t1=80e-6) + Readout(0.05)).twirl("ad")
        print(noise, noise.twirled)
        ```
        """
        self._known(keys)

        return self._with(p.twirl() if not keys or p.tags & set(keys) else p for p in self.pieces)

    @property
    def twirled(self) -> bool:
        """
        True when some piece of this noise is a Pauli twirl of what it was (`twirl`).
        """
        return any(p.twirled for p in self.pieces)

    def numbers(self) -> np.ndarray:
        """
        Give every piece's rates as one flat vector, piece by piece (see `Piece.numbers`).

        **Returns**

        `numpy.ndarray`: the float64 vector.

        **Example**

        ```python run
        from qliff.noise import Depolarize, Readout

        noise = Depolarize(0.01) + Readout(0.05)
        print(noise.numbers(), noise.with_numbers([0.02, 0.1, 0.1]))
        ```
        """
        return np.concatenate([p.numbers() for p in self.pieces] or [np.zeros(0)])

    def with_numbers(self, x) -> Noise:
        """
        Return the noise with its rates read back from a flat vector, the inverse of `numbers` (see the example there).

        **Parameters**

        - `x` (array-like of float): the vector, as `numbers` gives it.

        **Returns**

        `Noise`: the noise with the new rates.
        """
        pieces, i = [], 0
        for p in self.pieces:
            n = len(p.numbers())
            pieces.append(p.with_numbers(x[i : i + n]))
            i += n

        return self._with(pieces)

    def lower(self, s: Schedule, out: Out) -> None:
        """
        Write every piece into `out`: the modifiers first, then the rest in order. A piece that matches an earlier
        compile of this schedule writes what it wrote then, so a fit that moves one number lowers only that piece again.

        **Parameters**

        - `s` (`Schedule`): the circuit laid out in time.
        - `out` (`Out`): where the pieces write.
        """
        base, before = out.schedule, list(out.modifiers)
        s = out.schedule = _seated(s, self, out.memo)
        prints = [_print(p) for p in self.pieces]
        theirs = [_print(m) for m in before]
        for p, mine in zip(self.pieces, prints):
            if isinstance(p, Modifier):
                out.piece = p
                _lowered(p, mine, s, out, theirs)
                out.modifiers.append(p)
                theirs.append(mine)
        edits, out._edits = out._edits, tuple(_edit(m) for m in out.modifiers)
        for p, mine in zip(self.pieces, prints):
            if not isinstance(p, Modifier):
                out.piece = p
                _lowered(p, mine, s, out, theirs)
        out.modifiers[:] = before
        out._edits = edits
        out.schedule, out.piece = base, None

    def __repr__(self) -> str:
        return " + ".join(map(repr, self.pieces)) or "Noise()"


KEPT = 64
RAW = 16
EDITED = 256
_OWN = (
    "memo",
    "modifiers",
    "schedule",
    "piece",
    "circuit",
    "_raw",
    "_specs",
    "_edits",
)
_GONE = object()


class _Kept(dict):
    # a pickle or deepcopy of the circuit starts this cache empty
    def __reduce__(self):
        return _Kept, ()


def _kept(memo: dict, name: str) -> _Kept:
    if not isinstance(memo.get(name), _Kept):
        memo[name] = _Kept()

    return memo[name]


def _seated(s: Schedule, noise, memo: dict) -> Schedule:
    layout, chip = getattr(noise, "layout", None), getattr(noise, "chip", None)
    if layout is None and chip is None:
        return s

    memo = _kept(memo, "seated")
    key = (id(s), id(layout), None if chip is None else np.asarray(chip, dtype=np.uint32).tobytes())
    hit = memo.get(key)
    if hit is None or hit[0] is not s or hit[1] is not layout:
        hit = memo[key] = (s, layout, s.on_device(noise))

    return hit[2]


def _print(p) -> tuple | None:
    # pickled for an exact match: -0.0 is not 0.0, and 1 is not 1.0
    try:
        return type(p), pickle.dumps({k: v for k, v in vars(p).items() if not k.startswith("_")}, protocol=5)
    except (pickle.PicklingError, TypeError, AttributeError):
        return None


def _state(out: Out, raw: bool = False) -> tuple:
    def one(v):
        return (
            len(v)
            if isinstance(v, list)
            else tuple(v) if isinstance(v, dict) else v if isinstance(v, (int, float, str)) else object()
        )

    return tuple((k, one(v)) for k, v in vars(out).items() if k not in _OWN and not (raw and k in ("specs", "spec_at")))


def _shape(m) -> tuple:
    return (
        type(m),
        None if m.of is None else tuple(sorted(m.of)),
        tuple(m.params.get("by") or ()),
        getattr(m, "_plan", None) is None,
    )


def _edit(m) -> tuple | None:
    def number(v) -> bool:
        try:
            return np.asarray(v).dtype.kind in "biufc"
        except (TypeError, ValueError):
            return False

    try:
        own = {k: v for k, v in vars(m).items() if k.startswith("_")}
        public = {k: v for k, v in vars(m).items() if not k.startswith("_")}
        if m.planned:
            public["params"] = {k: v for k, v in m.params.items() if not number(v)}

        return type(m), pickle.dumps((own, public), protocol=5)
    except (pickle.PicklingError, TypeError, AttributeError):
        return None


def _again(out: Out, raw: Faults, drawn: bool) -> Faults:
    # reuses the very block from the last pass under the same `_edit` prints, so the pack's own memos hold
    edits = out._edits
    done = _kept(out.memo, "edited")
    key = None if edits is None or None in edits else (id(raw), drawn, edits)
    hit = None if key is None else done.pop(key, None)
    if hit is not None and hit[0] is raw:
        done[key] = hit

        return hit[1]

    block = copy.copy(raw)
    out._modify(block, drawn)
    block.seq = raw.seq
    if key is not None:
        done[key] = (raw, block)
        while len(done) > EDITED:
            done.pop(next(iter(done)))

    return block


def _specs_ok(out: Out, used: list) -> bool:
    new = {}
    for spec, at in used:
        got = out.spec_at.get(spec, new.get(spec, len(out.specs) + len(new)))
        if got != at:
            return False

        if spec not in out.spec_at:
            new.setdefault(spec, at)

    return True


def _put(out: Out, wrote: list) -> None:
    for k, how, v in wrote:
        if how == "add":
            getattr(out, k).extend(v)
        elif how == "put":
            getattr(out, k).update(v)
        else:
            setattr(out, k, copy.copy(v) if isinstance(v, list) else v)


def _own(p, private: dict) -> None:
    for k in [k for k in vars(p) if k.startswith("_")]:
        del vars(p)[k]
    vars(p).update(private)


def _lowered(p, mine, s: Schedule, out: Out, theirs: list) -> None:
    """
    Run `p.lower(s, out)`, or replay what it wrote when a piece of the same value was lowered on `s` under the same
    modifiers and `out` state (`_state`). Under modifiers of other values it replays the rows written before any
    modifier and runs only the modifier pass again, and a piece that changes a modifier or does not pickle is lowered
    every time.
    """
    memo = _kept(out.memo, "lowered")
    raws = _kept(out.memo, "raw").setdefault((id(s), p.key, type(p)), {})
    key = None if mine is None or None in theirs else (id(s), mine, tuple(theirs), _state(out))
    hit = None if key is None else memo.pop(key, None)
    if hit is not None and hit[0] is s:
        memo[key] = hit
        _put(out, hit[1])
        _own(p, hit[2])

        return

    rkey = None if mine is None else (id(s), mine, tuple(_shape(m) for m in out.modifiers), _state(out, raw=True))
    rhit = None if rkey is None else raws.pop(rkey, None)
    if rhit is not None and rhit[0] is s and _specs_ok(out, rhit[3]):
        raws[rkey] = rhit
        _, other, blocks, _used, private = rhit
        _put(out, other)
        _own(p, private)
        again = [_again(out, raw, drawn) for raw, drawn in blocks]
        out.faults_.extend(again)
        if key is not None:
            memo[key] = (s, other + [("faults_", "add", again)], private)
            while len(memo) > KEPT:
                memo.pop(next(iter(memo)))

        return

    seen = {k: (len(v) if isinstance(v, (list, dict)) else v) for k, v in vars(out).items() if k not in _OWN}
    olds = {k: dict(v) for k, v in vars(out).items() if k not in _OWN and isinstance(v, dict)}
    held = [dict(vars(m)) for m in out.modifiers]
    out._raw, out._specs = [], []
    try:
        p.lower(s, out)
        blocks, used = out._raw, out._specs
    finally:
        out._raw = out._specs = None
    if mine is None or any(
        len(vars(m)) != len(d) or any(d.get(k, _GONE) is not v for k, v in vars(m).items())
        for m, d in zip(out.modifiers, held)
    ):
        return

    wrote = []
    for k, v in vars(out).items():
        if k in _OWN:
            continue
        if k not in seen:
            wrote.append((k, "set", copy.copy(v) if isinstance(v, list) else v))
        elif isinstance(v, list):
            if len(v) < seen[k]:
                return
            wrote.append((k, "add", v[seen[k] :]))
        elif isinstance(v, dict):
            wrote.append((k, "put", {x: y for x, y in v.items() if olds[k].get(x, _GONE) is not y}))
        elif v != seen[k]:
            wrote.append((k, "set", v))
    private = {k: v for k, v in vars(p).items() if k.startswith("_")}
    if key is not None:
        memo[key] = (s, wrote, private)
        while len(memo) > KEPT:
            memo.pop(next(iter(memo)))
    raws[rkey] = (s, [w for w in wrote if w[0] != "faults_"], blocks, used, private)
    while len(raws) > (4 * RAW if isinstance(p, Modifier) else RAW):
        raws.pop(next(iter(raws)))
    edits = out._edits
    if edits is not None and None not in edits:
        done = _kept(out.memo, "edited")
        for (raw, drawn), block in zip(blocks, out.faults_[seen["faults_"] :]):
            done[(id(raw), drawn, edits)] = (raw, block)
        while len(done) > EDITED:
            done.pop(next(iter(done)))


def __getattr__(name: str):
    # lazy, since `qliff.noise.correlated` imports this module
    if name == "Correlated":
        from .correlated import Correlated

        return Correlated

    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
