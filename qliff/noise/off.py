"""
`Off`: a gate that does not happen, written exactly as its inverse with chance p right after the gate, with no twirl.
`Dead`: qubits that carry nothing, so every read of them is a coin.
"""

from __future__ import annotations

import numpy as np

from .._abi import NONE
from .._util import Check
from .base import Faults, Modifier, Out, Schedule

# the opcode that undoes each gate opcode: S and S_DAG undo each other, the rest undo themselves
UNDO = {
    0: 0,
    1: 2,
    2: 1,
    3: 3,
    4: 4,
    5: 5,
    6: 6,
    7: 7,
    8: 8,
}


def _probability(p):
    if isinstance(p, dict):
        p = {tuple(int(q) for q in k): float(v) for k, v in p.items()}
        bad = [v for v in p.values() if not 0.0 <= v <= 1.0]
    else:
        p = float(p)
        bad = [] if 0.0 <= p <= 1.0 else [p]
    if bad:
        Check.fail("Off(p)", "be a probability from 0 to 1", bad[0], "Pass p from 0 to 1, as Off(1.0).")

    return p


class Off(Modifier):
    """
    A gate that fails to happen with chance `p`, a coin per use of the gate.

    `p = 1` is a dead coupler and a small `p` an occasional dropped gate, and a gate conditioned on a record (`when=`)
    is left alone.

    **Parameters**

    - `p` (float or dict, default 1.0): the chance the gate fails, from 0 to 1. A dict {(a, b): float}
      is by device pair, with {(q,): float} for the one-qubit gates on device qubit q. A pair or qubit
      the dict lacks always happens.
    - `of` (str, iterable of str, or None, default None): the pieces whose error at the gate goes with
      it, by name. None is every other piece.

    **Raises**

    - `ValueError`: `p` is outside 0 to 1.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.noise import Off

    c = Circuit(2).X(0).CX(0, 1).M(0, 1)
    print(c.noise(Off(0.2).after("CX")).sample(1000, seed=1).counts())
    ```
    """

    events = ("gate",)
    """Where it lands unless re-aimed: after every gate."""
    rates = ()
    """Empty: `p` is found, not searched. Set it with `noise.set(off=0.5)` or `Off.set(0.5)`."""
    planned = True
    """True: `modify` reads what `prepare` kept for this compile."""

    def __init__(self, p=1.0, *, of=None):
        super().__init__(of, p=_probability(p))

    def set(self, value=None, **params) -> Off:
        """
        Make a copy with other numbers (see `Piece.set`): a bare number, or a dict by pair, sets `p`.
        """
        if value is not None and not (isinstance(value, dict) and all(isinstance(k, str) for k in value)):
            value, params = None, {"p": value, **params}
        out = super().set(value, **params)
        out.params["p"] = _probability(out.params["p"])

        return out

    @staticmethod
    def find(shots, start, *, gap: float = 0.2, sample: int | None = None, seed: int | None = None) -> list:
        """
        Find the two-qubit gates of the shots' circuit that do not happen.

        Each gate on the qubits of a detector that fires `gap` or more above what `start` gives is tried as `Off(1)` in a
        simulation, and kept while it brings the detector rates nearer the shots.

        **Parameters**

        - `shots` (Shots): the shots of one basis.
        - `start` (Noise or Piece): the noise the chip is told to have, without the dead gates.
        - `gap` (float, default 0.2): how far above the simulated rate a detector's rate must be to count.
        - `sample` (int or None, default None): the shots to simulate per try. None uses `len(shots)`.
        - `seed` (int or None, default None): the seed of the simulations.

        **Returns**

        `list` of (int, int): the circuit pairs whose gate does not happen, best first, or [] when none helps.

        **Raises**

        - `ValueError`: `shots` holds both bases.

        **Example**

        ```python run
        from qliff.codes import surface
        from qliff.noise import Depolarize, Off

        c = surface(3).memory(2)["Z"]
        told = Depolarize(1e-3, 4e-3)
        shots = c.noise(told + Off(1).on((3, 13))).sample(2000, seed=1)
        print(Off.find(shots, told, seed=1))
        ```
        """
        from ..both import Both

        if isinstance(shots, Both):
            Check.fail(
                "Off.find(shots, ...)",
                "take the shots of one basis",
                shots,
                "Pass shots['Z'] and shots['X'] one at a time.",
            )
        bare = shots.circuit.bare()
        n = int(sample or len(shots))
        real = shots.detectors.mean(axis=0)
        sd = np.sqrt(real * (1 - real) / len(shots) + real * (1 - real) / n) + 1e-9

        def miss(noise):
            sim = bare.noise(noise).sample(n, seed=seed, records=False).detectors.mean(axis=0)

            return sim, float((((sim - real) / sd) ** 2).sum())

        rec_q = [q for name, targets, _arg in bare.instructions if name in ("M", "MR") for q in targets]
        found, noise = [], start
        sim, best = miss(noise)
        while True:
            far = np.flatnonzero(real - sim >= gap)
            qubits = {rec_q[r] for d in far.tolist() for r in bare.detectors[d]}
            pairs = sorted({tuple(sorted(t[i : i + 2])) for name, t, _a in bare.instructions
                            if name in ("CX", "CZ", "SWAP") for i in range(0, len(t), 2) if qubits & set(t[i : i + 2])} - set(found))  # fmt: skip
            tried = [(miss(noise + Off(1.0).on(pair)), pair) for pair in pairs]
            if not tried:
                return found

            (sim_k, score), pair = min(tried, key=lambda x: x[0][1])
            if score >= best:
                return found
            found.append(pair)
            noise, sim, best = noise + Off(1.0).on(pair), sim_k, score

    def _rows(self, s: Schedule):
        rows = self.pick(s, "gate")
        rows = rows[s.cond[rows] == 0]
        if self.where.qubits is not None:
            two = s.b[rows] != NONE
            rows = rows[~two | (np.isin(s.a[rows], self.where.qubits) & np.isin(s.b[rows], self.where.qubits))]
        p = self.params["p"]
        if isinstance(p, dict):
            ca = s.chip[s.a[rows]].tolist()
            cb = [None if b == NONE else int(s.chip[b]) for b in s.b[rows].tolist()]
            fail = np.array(
                [p.get((x,), 0.0) if y is None else p.get((x, y), p.get((y, x), 0.0)) for x, y in zip(ca, cb)],
                dtype=np.float64,
            )
        else:
            fail = np.full(len(rows), p)
        keep = fail > 0.0

        return rows[keep], fail[keep]

    def prepare(self, s: Schedule, out: Out) -> None:
        """
        Write the dropped gates and their faults into `out` (see `Modifier.prepare`).
        """
        rows, fail = self._rows(s)
        self._at = dict(zip(rows.tolist(), fail.tolist()))
        # past 1/2 the gate is out of the program and happens as a fault at 1 - p, so no fault passes 1/2
        out.drop(rows[fail > 0.5])
        some = fail < 1.0
        rows, fail = rows[some], fail[some]
        for code in np.unique(s.code[rows]).tolist():
            for undo in (True, False):
                hit = (s.code[rows] == code) & ((fail <= 0.5) == undo)
                if not hit.any():
                    continue
                at = rows[hit]
                two = s.b[at[0]] != NONE
                op, w = (UNDO[code], fail[hit]) if undo else (code, 1.0 - fail[hit])
                out.faults(at, s.a[at], s.b[at] if two else None, ops=(((op, 0),),), weights=w[:, None])

    def modify(self, block: Faults, s: Schedule, out: Out) -> None:
        """
        Scale the two-qubit errors right after a failing gate by `1 - p` (see `Modifier.modify`).
        """
        # a failing gate's pair sites scale by 1 - p: exact at p = 0 and 1, the joint law off by p (1 - p) r between
        at = getattr(self, "_at", None)
        if not at or block.b is None or not block.after:
            return

        p = np.array([at.get(r, 0.0) for r in block.at.tolist()])
        g = np.minimum(block.at, s.num_ops - 1)
        hit = (p > 0.0) & (block.at < s.num_ops) & (s.b[g] != NONE)
        hit &= np.minimum(block.a, block.b) == np.minimum(s.a[g], s.b[g])
        hit &= np.maximum(block.a, block.b) == np.maximum(s.a[g], s.b[g])
        if not hit.any():
            return
        m = np.where(hit, 1.0 - p, 1.0)
        block.weights = block.weights * m[:, None]
        if block.twirl is not None:
            block.twirl = block.twirl * m[:, None]


class Dead(Modifier):
    """
    Qubits that carry nothing, by device qubit: every read of them is a coin.

    A read of a qubit in `reads` flips its record with chance 0.5, and a qubit in `state` is also fully mixed before
    its first op, after every gate on it and after every reset.

    **Parameters**

    - `reads` (iterable of int): the device qubits whose reads are coins.
    - `state` (iterable of int, default ()): the device qubits, all in `reads`, whose state is fully mixed too.

    **Raises**

    - `ValueError`: `state` names a qubit that is not in `reads`.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.noise import Dead

    c = Circuit(2).M(0, 1)
    print(c.noise(Dead([1])).sample(1000, seed=1).counts())
    ```
    """

    rates = ()
    """Empty: nothing is searched."""
    kinds = ("flip",)
    """The rows it reaches: the record flips of its reads."""
    last = True
    """True: it edits a row after every other modifier, so no hidden state moves its coins."""

    def __init__(self, reads, state=()):
        reads, state = tuple(sorted({int(q) for q in reads})), tuple(sorted({int(q) for q in state}))
        if set(state) - set(reads):
            Check.fail(
                "Dead(reads, state)",
                "name in state only qubits that are in reads",
                state,
                "Add those qubits to reads too.",
            )
        super().__init__(None, reads=reads, state=state)

    reads = property(lambda self: self.params["reads"])
    """The device qubits whose reads are coins (tuple of int, sorted)."""
    state = property(lambda self: self.params["state"])
    """The device qubits whose state is fully mixed (tuple of int, sorted)."""

    def modify(self, block: Faults, s: Schedule, out: Out) -> None:
        """
        Take the hidden states off the other pieces' flips of its reads (see `Modifier.modify`).
        """
        hit = np.isin(s.chip[block.a], self.reads)[:, None]
        if hit.any() and block.chains.shape[1]:
            block.chains, block.gains = np.where(hit, -1, block.chains), np.where(hit, 0.0, block.gains)

    def prepare(self, s: Schedule, out: Out) -> None:
        """
        Write the coin flips and the mixing into `out` (see `Modifier.prepare`).
        """
        from .pauli import Pauli

        at = np.flatnonzero(s.is_measure() & np.isin(s.chip[s.a], self.reads))
        if len(at):
            out.flips(at, np.full(len(at), 0.5), np.full(len(at), 0.5))
        mixed = np.flatnonzero(np.isin(s.chip, self.state)).tolist()
        for half in (Pauli(x=0.5), Pauli(z=0.5)) if mixed else ():
            half.after("1q", "2q").on(*mixed).lower(s, out)
            half.at("start", "reset").on(*mixed).lower(s, out)
