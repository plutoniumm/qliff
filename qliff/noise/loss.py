"""
Loss: `Loss`, an atom that is gone.

A neutral-atom machine reports a third outcome at a measurement: the atom was not
there. `Loss` is the leakage flag (one flag per qubit and per shot) with ways in and rules of its own. The table is what
`crates/shot` does to a lost qubit:

  where                          what happens
  -----------------------------  ------------------------------------------------------
  way in (how 4)                 a coin of the rate, whatever the qubit's state. The
                                 qubit is reset out of the tableau (traced out: what it
                                 was entangled with keeps no phase with it), flagged
  way in, unflagged (how 5)      the same, and the atom is "not reported": it left the
                                 qubit states and the readout does not see that
  one-qubit gate                 nothing on a lost qubit
  pair gate with a lost qubit    no gate, and nothing on its partner (no kick: a
                                 blockade gate is the identity on an atom alone)
  way in by state (how 6, 7)     a coin of the rate (`one`) first, then a hidden Z readout
                                 of the qubit: lost (as how 4) if it reads 1, left in |0>
                                 if 0. Exact (how 7) the coin also carries the no-loss
                                 tilt, a signed weight (below)
  M or MR of a lost qubit        no outcome: the record is flagged in `Shots.lost` and
                                 reads 0 there. No coin, no readout flip. With `missed`
                                 the read misses it: no flag, the record is 1 with `read1`
  M or MR, not reported          the record is 1 with `read1`, no flag, no readout flip
  false flag (how 8)             a coin of `false_flag` at an M or MR of a qubit that is
                                 there (in, leaked or not reported): measured as it is,
                                 its record flagged and read as 0, no readout flip
  R or MR of a lost qubit        a fresh atom in |0> with `refill`, else it stays lost
  reset branch of a noise site   nothing on a lost qubit: damping loads no trap
  way in on a lost qubit         nothing

Loss by state (`one`), exactly. Only |1> is lost ("almost all of it originates from state
|1>", Evered et al., arXiv 2304.05420). With r the probability an atom in |1> is lost,
the atom left behind has met K = |0><0| + sqrt(1 - r) |1><1|, and the lost branch is r
<1|rho|1>. Let J be the jump: a hidden Z readout, lost on 1, left in |0> on 0. Then

    rho -> (1 - r - z) rho + z Z rho Z + r J(rho),    z = (1 - r - sqrt(1 - r)) / 2

is that channel exactly: rho_00 stays, rho_11 goes to (1 - r) rho_11 and r of it is
lost, rho_01 goes to (1 - r - 2 z) rho_01 = sqrt(1 - r) rho_01, and a linear map is fixed
by what it does to those. z < 0 for every 0 < r < 1, so it is signed. It is drawn as a
candidate of r (no candidate: nothing at all, so the leaky split stays exact): given one,
J with 1, the identity with -z / r and Z with z / r, gamma 1 - 2 z / r (1.5 at small r),
and the shots carry signed weights (`signed`). Where the atom's Z is fixed (|0>, |1>, any
state Z stabilises) Z rho Z = rho, the two tilt branches cancel and the jump alone is drawn,
no sign: only an atom in a superposition pays gamma. It is not a twirl: a twirl would make the loss blind to the state.

A lost record has no bit, so it is left out of every parity: `Shots.detectors` and
`Shots.observables` are the parity of the records that were read, and
`Shots.lost_detectors` / `Shots.lost_observables` say which of them missed one.

Each `Loss` piece (and each `Leakage` piece) is a stay class of its own in the core: its
qubits follow its own rules, so a circuit carries as many of them as the machine has
ways out (lost at the reset, in the gate zone, at the readout, leaked beside lost).
"""

from __future__ import annotations

import numpy as np

from .._abi import NONE
from .._util import Check
from .base import Out, Piece, Schedule, _owes_rate, per_qubit

# ONE_EXACT: only |1> is lost (Evered et al., arXiv 2304.05420), rho -> (1 - r - z) rho + z Z rho Z + r J(rho) with
# z = (1 - r - sqrt(1 - r)) / 2 < 0 and J a hidden Z readout, lost on 1. ONE keeps J alone.
LOSS, UNSEEN, ONE, ONE_EXACT, FLAG, MISS = 4, 5, 6, 7, 8, 9


def zone(piece: Piece, s: Schedule) -> tuple[np.ndarray, np.ndarray]:
    """
    The places of every qubit in play at a layer of pair gates (those `after()` names, else all), as (op rows, qubits),
    each right before the qubit's next op after that layer (`n_ops`: the end). A qubit is in play from its first op to
    its last, or always in a piece of a longer run, and `on(qubits)` keeps those qubits.
    """
    w = piece.where
    layer = s.layer.astype(np.int64)
    layers = np.unique(layer[s.is_gate(w.gates or ("2q",)) & (s.b != NONE)])
    rows, pair = np.arange(s.num_ops), s.b != NONE
    q = np.concatenate([s.a, s.b[pair]]).astype(np.int64)
    row = np.concatenate([rows, rows[pair]])
    order = np.lexsort((row, q))
    q, row = q[order], row[order]
    first = np.searchsorted(q, np.arange(s.num_qubits + 1))
    at, qs = [np.zeros(0, np.int64)], [np.zeros(0, np.int64)]
    for x in range(s.num_qubits) if w.qubits is None else w.qubits:
        mine = row[first[x] : first[x + 1]]
        lay = layer[mine]
        if s.piece:
            live = layers
        elif len(mine):
            live = layers[(layers >= lay[0]) & (layers <= lay[-1])]
        else:
            continue
        at.append(np.append(mine, s.num_ops)[np.searchsorted(lay, live, side="right")])
        qs.append(np.full(len(live), x, np.int64))

    return np.concatenate(at), np.concatenate(qs)


class Loss(Piece):
    """
    Atom loss: a qubit that is gone for the rest of the shot, read as "lost" (`Shots.lost`).

    After every gate each of its qubits is lost with chance `rate`, and a lost qubit takes no gate and gives its gate
    partners nothing until a reset refills the trap.

    **Parameters**

    - `rate` (float, or array by device qubit, default 0.0): the chance each qubit of a gate is lost
      after the gate.
    - `per_second` (float, or array by device qubit, default 0.0, Hz): the loss rate over every wait and
      gate of `dt` seconds, with chance `1 - exp(-per_second * dt)`.
    - `refill` (float, or array by device qubit, default 0.0): the chance an R or MR of a lost qubit puts
      a fresh atom there in |0>.
    - `unflagged` (float, or array by device qubit, default 0.0): where `rate` lands, the chance an atom
      leaves the qubit states and is not reported. It follows the same rules, but its record is 1 with
      `read1` and carries no flag.
    - `read1` (float, or array by device qubit, default 0.5): the chance the record of an unreported or
      missed atom reads 1.
    - `one` (float, or array by device qubit, default 0.0): where `rate` lands, the chance an atom in |1>
      is lost (loss by state). Exact, it gives shots signed weights (`signed`).
    - `false_flag` (float, or array by device qubit, default 0.0): the chance an M or MR of an atom that
      is there reports it lost. Its record is flagged and reads 0.
    - `missed` (float, or array by device qubit, default 0.0): the chance an M or MR of a lost atom
      reports it there. No flag, and its record is 1 with `read1`.
    - `exact` (bool, default True): keep loss by state exact. False is `positive()`: plain shots that
      dephase a little too fast.

    **Raises**

    - `ValueError`: every rate is 0 and every other setting its default, so the piece lands nothing.
    - `ValueError`: a chance is outside 0 to 1, or `per_second` is below 0, when the circuit compiles.

    **Example**

    A lost record is a 2 in `counts()`:

    ```python run
    from qliff import Circuit
    from qliff.noise import Loss

    c = Circuit(2).H(0).CX(0, 1).M(0, 1)
    print(c.noise(Loss(0.05)).sample(1000, seed=1).counts())
    ```
    """

    events = ("gate", "idle")
    """Where it lands unless re-aimed: after gates (`rate`), and idle time and gates (`per_second`)."""
    rates = ("rate", "per_second", "unflagged", "one", "false_flag", "missed")
    """The rates `vary` and a fit move."""

    def __init__(self, rate=0.0, per_second=0.0, *, refill=0.0, unflagged=0.0, read1=0.5, one=0.0, false_flag=0.0,
                 missed=0.0, exact: bool = True):  # fmt: skip
        super().__init__(rate=rate, per_second=per_second, refill=refill, unflagged=unflagged, read1=read1, one=one,
                         false_flag=false_flag, missed=missed, exact=exact)  # fmt: skip
        _owes_rate(self, self.rates)

    @property
    def signed(self):
        """
        Whether its shots carry signed weights, from an exact loss by state (bool, or array of bool by device qubit).
        """
        one = np.asarray(self.one, dtype=np.float64)

        return (
            bool(self.exact) & ((one > 0.0) & (one < 1.0)) if one.ndim else bool(self.exact) and 0.0 < float(one) < 1.0
        )

    def positive(self) -> Loss:
        """
        Make the copy with plain shots for a loss by state (see `Piece.positive`).
        """
        return self.set(exact=False)

    def zone(self) -> Loss:
        """
        Make a copy that lands on every qubit in play at each layer of two-qubit gates, the ones standing by too.

        With `after()`, only the layers of the gates it names count.

        **Returns**

        `Loss`: the copy.

        **Example**

        ```python run
        from qliff import Circuit
        from qliff.noise import Loss

        c = Circuit(3).CZ(0, 1).M(0, 1, 2)
        print(c.noise(Loss(0.1).zone()).sample(1000, seed=1).counts())
        ```
        """
        return self._but(events=("zone",))

    def _number(self, key: str, q, s: Schedule, top: float) -> np.ndarray:
        v = per_qubit(self.params[key], q, s)
        if not ((v >= 0.0) & (v <= top)).all():
            Check.fail(f"Loss({key}=...)", "be 0 or more per second" if top == np.inf else "be a probability from 0 to 1", self.params[key],
                       f"Pass a rate in Hz, as {key}=100.0." if top == np.inf else f"Pass {key} from 0 to 1.")  # fmt: skip

        return v

    def lower(self, s: Schedule, out: Out) -> None:
        """
        Write this piece's losses and rules into `out` (see `Piece.lower`).
        """
        every = np.arange(s.num_qubits)
        rules = dict(
            seep=0.0, read1=self._number("read1", every, s, 1.0), reset_clear=self._number("refill", every, s, 1.0)
        )
        for key in (
            "rate",
            "per_second",
            "unflagged",
            "one",
            "false_flag",
            "missed",
        ):
            self._number(key, every, s, np.inf if key == "per_second" else 1.0)

        # (op rows it sits before, qubits, P(lost), P(out with no flag), P(lost given |1>))
        ways = []
        for event in self.where.events or self.events:
            if event == "zone":
                at, q = zone(self, s)
                ways.append((at, q, *(self._number(k, q, s, 1.0) for k in ("rate", "unflagged", "one"))))
                continue
            for at, q, after, dt in self._but(events=(event,)).places(s):
                p = -np.expm1(-self._number("per_second", q, s, np.inf) * dt)
                quiet, one = np.zeros(len(q)), np.zeros(len(q))
                if event != "idle":
                    p = 1.0 - (1.0 - p) * (1.0 - self._number("rate", q, s, 1.0))
                    quiet, one = self._number("unflagged", q, s, 1.0), self._number("one", q, s, 1.0)
                ways.append((at + int(after), q, p, quiet, one))
        flags = np.any(self.false_flag) or np.any(self.missed)
        mrows = self._but(events=("measure",)).pick(s, "measure") if flags else np.zeros(0, np.int64)
        flag, miss = (self._number(k, s.a[mrows], s, 1.0) for k in ("false_flag", "missed"))

        if not (s.piece or (flag > 0.0).any() or any((x > 0.0).any() for way in ways for x in way[2:])):
            return

        kind = out.leak_rules(**rules)
        for at, q, p, quiet, one in ways:
            for how, rate in ((LOSS, p), (UNSEEN, quiet), (ONE_EXACT if self.exact else ONE, one)):
                keep = rate > 0.0
                if keep.any():
                    out.leaks(at[keep], q[keep], how=how, rate=rate[keep], kind=kind)
        for how, rate in ((FLAG, flag), (MISS, miss)):
            if (rate > 0.0).any():
                out.leaks(mrows[rate > 0.0], s.a[mrows][rate > 0.0], how=how, rate=rate[rate > 0.0], kind=kind)
