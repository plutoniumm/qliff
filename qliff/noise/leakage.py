"""
`Leakage` and `Coupler`, and `_LeakySimulator`, the reference the tests check the leakage rules of `crates/shot`
against. A leaked qubit is reset out of the tableau and flagged until it comes back, skips its gates, reads at random,
and kicks the partner of each pair gate it joins.

The rules: the table is what `crates/shot` implements, and `_LeakySimulator` checks it rule for rule. Every qubit carries a flag. A leaked qubit is out of the
tableau: it was reset there, so it is entangled with nothing, until it comes back.

  where                          what happens
  -----------------------------  ------------------------------------------------------
  way in before a pair gate      a coin of the rate first (a "candidate"), only then a
    (how 0: b leaks, 1: a)       coin of P(|11>) = (1 - <Z_a> - <E_b> + <Z_a E_b>) / 4,
                                 E_b = X_b for a CX target, else Z_b (the thinned draw).
                                 If it fires: force Z_a = -1 and E_b = -1. The leaking
                                 qubit is reset and flagged, the other falls (X on it,
                                 Z on a CX target). No coin at all when either is leaked
  pair gate, neither leaked      the gate
  pair gate, one leaked          no gate. First a coin of the leaked one's `hop`, and if
                                 it fires a coin of P(the other is excited) = (1 - <E>)
                                 / 2, E = X for a CX target, else Z (thinned, as the way
                                 in): then the leak moves. The other is forced to E = -1,
                                 reset and flagged with the leaked one's class, and the
                                 leaked one comes back excited (|2, 1> -> |1, 2>): in
                                 |1>, or |-> as a CX target (the H frame of the core). If
                                 the leak did not move, the other qubit takes the leaked
                                 one's kick table (`leak_kick[leaked]`, or the pair's own,
                                 `leak_kick_pair`): X when the other is a CX target, else
                                 Z. Neither at the gate whose own way in fired: that
                                 gate kicks nobody
  pair gate, both leaked         nothing
  after every pair gate          each leaked qubit of the pair comes back with `seep`:
                                 reset, then X (in |1>, where |2> decays to). The qubit
                                 that leaked at this gate too: `persist=False` is seep 1
  one-qubit gate                 nothing on a leaked qubit
  noise branch op                nothing on a leaked qubit, except a reset: the R rule
  M or MR of a leaked qubit      record 1 with `read1`, no readout flip on top. MR then
                                 brings it back with `reset_clear` (flag off, reset)
  R of a leaked qubit            brings it back with `reset_clear` (flag off, reset).
                                 `reset_clear = 1` draws no coin
  way in at M or MR (how 2)      a coin of the rate first (a candidate). If the qubit was
                                 not leaked and its outcome is 1, the record keeps the 1
                                 and the qubit is reset and flagged. MR then brings it
                                 back with `reset_clear`
  way in, how 3                  a coin of the rate: an unleaked qubit is reset, flagged
                                 (`blind`, `per_second`, `start`)
  stay class                     every way in names the class it leads to (a piece
                                 each): a qubit that is out follows that class's rows
                                 of seep, read1, reset_clear, hop and kick, so two
                                 `Leakage` pieces are two kinds of stay and `Leakage`
                                 shares a circuit with `Loss`. A way in does nothing to
                                 a qubit that is out, whatever its class. A piece with a
                                 law of angles draws its stay's class from the law once,
                                 when the stay begins. A hop carries the class along, or
                                 leads into a class of its own whose hop is `onward` (a
                                 one-way hop: `onward=0`), the angle kept
  way in, not before its op      a pair way in whose qubits' next op is not that pair
                                 gate still fires, read in the Z basis. A measurement
                                 way in not followed by an M or MR of its qubit does
                                 nothing
  SWAP                           moves no flag

`reset_clear` and the way in at a measurement model a reset made of a measurement and a conditional X, which leaves
|2> alone.

The kick, and how it is carried. A pair gate turns the phase of a leaked qubit's
partner by an angle. `phi` is that angle when it is one known number: the rotation
itself, exact, a Clifford at a quarter turn and signed shots off one (never twirled
unless asked by name). `spread` is for an angle that is not one number: at each kick it
is `phi` plus a deviation drawn afresh from a normal law of that width. The average of
R(d) rho R(d)^ over a law of d that is even about 0 is (1 - f) rho + f Z rho Z with
f = (1 - E[cos d]) / 2 = (1 - exp(-spread^2 / 2)) / 2, because the cross term carries
E[sin d] = 0. So the kick is the rotation by `phi` and then the axis Pauli with
probability f: the channel of a phase nobody knows, exactly, with no sign and no
weight (`spread=inf`: f = 1 / 2). It is the same channel as the Pauli twirl of a known
angle a with sin^2(a / 2) = f. Which of the two the chip has is the user's to say: a
known angle off a quarter turn is `phi` (signed). An angle a stay holds for all of its
kicks is `phi={angle: share}`: one stay class per angle, the class drawn once when the
stay begins, so the kicks of one stay are all of one angle.
Exact for any law of angles, plain shots when every angle is a quarter turn. A
continuous law held per stay has no such form (its kicks' phases add up to multiples of
the angle that no four quarter turns match past three kicks): it is not offered.

The angle a leaked qubit puts on a partner is set by the pair's gate (which level the
pulse brings near |2>), so it may differ partner by partner: `phi={(leaked, partner):
angle}` is one angle per pair and way round, written as tables by pair in the core.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

import numpy as np

from .._abi import NONE
from .._util import Check, see
from ..errors import Unsupported
from ..pauli import PauliString
from ..simulator import GATE_OPCODE, GATES_1, Simulator, _apply_ops
from .base import MR, Out, Piece, Schedule, _owes_rate, per_pair, per_qubit
from .channel import Channel, PauliChannel, Rotation
from .decomp import clifford_power, rotation_cores
from .loss import zone
from .pauli import _OP, _pairs

KICKS = ("COHERENT", "TWIRL")
# which member of a two-qubit gate pair leaks: |11> -> |02> (target) or |20> (control)
SITES = ("target", "control")
PAIR_B, PAIR_A, ON_ONE, ANY = 0, 1, 2, 3


@dataclass
class _LeakageModel:
    """
    0.5's leakage model, through the |11> -> |02> transition of a two-qubit gate: `leak` is P(leak | pair in |11>) and
    `seep` P(return to |1>), per gate, and `phi` the kick on the partner. `readout` is P(read 1 | leaked), `reset_clear`
    P(a reset returns it), and `measure` P(a measurement that reads 1 leaks it).
    """

    leak: float = 0.0
    seep: float = 0.0
    phi: float = 0.0
    readout: float = 0.5
    kick: str = "COHERENT"
    site: str = "target"
    reset_clear: float = 1.0
    measure: float = 0.0

    def __post_init__(self) -> None:
        for name in ("leak", "seep", "readout", "reset_clear", "measure"):
            setattr(self, name, Check.prob(getattr(self, name), name))
        self.phi = Check.number(self.phi, "phi")
        Check.one_of(self.kick, "kick", KICKS)
        Check.one_of(self.site, "site", SITES)

    @property
    def is_pauli(self) -> bool:
        return self.kick == "TWIRL" or self.phi == 0.0

    def channels(self) -> dict[str, Channel]:
        """
        The partner's channel per axis: R_Z under CZ and for a CX control, R_X for a CX
        target (CZ conjugated by H on the target).
        """
        out = {}
        for axis in ("X", "Z"):
            rot = Rotation(axis, self.phi)
            twirl = PauliChannel(dict(zip("XYZ", rot.pauli_twirl((0,)))))
            out[axis] = twirl if self.kick == "TWIRL" else rot

        return out


class _LeakySimulator(Simulator):
    """
    Simulator with one leaked flag per qubit: a leaked qubit is reset out of the tableau, skips gates, reads a biased
    coin, and kicks the partner of each pair gate it joins (`weight` holds the kicks' importance weight). It neglects
    the sqrt(I - leak |11><11|) back-action of a gate that does not leak, and a SWAP does not move the flag.
    """

    def __init__(
        self,
        num_qubits: int,
        seed: int | None = None,
        model: _LeakageModel | None = None,
        rng: random.Random | None = None,
    ):
        super().__init__(num_qubits, seed)
        self.model = model if model is not None else _LeakageModel()
        self.weight = 1.0
        self._rng = rng if rng is not None else random.Random(seed)
        self._kicks = self.model.channels()
        self._leaked = bytearray(num_qubits)

    @property
    def leaked(self) -> list[int]:
        return [q for q, bit in enumerate(self._leaked) if bit]

    def _set_leak(self, q: int, leaked: bool) -> None:
        self._leaked[q] = leaked
        super()._reset(q)
        if not leaked:
            super()._gate("X", q)

    def _gate(self, name: str, a: int, b: int = 0) -> None:
        if name in GATES_1:
            if not self._leaked[a]:
                super()._gate(name, a)
        else:
            self._pair(name, a, b)

    def _pair(self, name: str, a: int, b: int) -> None:
        la, lb = self._leaked[a], self._leaked[b]
        if not (la or lb):
            self._transition(name, a, b)
            if not (self._leaked[a] or self._leaked[b]):
                super()._gate(name, a, b)
        elif not lb:
            self._kick(b, "X" if name in ("CX", "CNOT") else "Z")
        elif not la:
            self._kick(a, "Z")

        m = self.model
        for q in (a, b):
            if self._leaked[q] and m.seep and self._rng.random() < m.seep:
                self._set_leak(q, False)

    def _transition(self, name: str, a: int, b: int) -> None:
        # thinning (Lewis and Shedler 1979): the leak coin first, so P11's expectation values run on few draws
        m = self.model
        if not m.leak or self._rng.random() >= m.leak:
            return

        # excitation operators (-1 = excited): a CX target is excited in the X basis
        n = self.num_qubits
        axis = "X" if name in ("CX", "CNOT") else "Z"
        pa = PauliString.from_sparse(n, {a: "Z"})
        pb = PauliString.from_sparse(n, {b: axis})
        p11 = (1 - self.peek(pa) - self.peek(pb) + self.peek(pa * pb)) / 4
        if self._rng.random() >= p11:
            return

        self.measure(pa, force=-1)
        self.measure(pb, force=-1)
        leaks, falls, axis = (a, b, axis) if m.site == "control" else (b, a, "Z")
        super()._gate("X" if axis == "Z" else "Z", falls)
        self._set_leak(leaks, True)

    def _kick(self, q: int, axis: str) -> None:
        factor, ops = self._kicks[axis].sample((q,), self._rng)
        self.weight *= factor
        _apply_ops(self, ops)

    def _clears(self) -> bool:
        # reset_clear 1 draws no coin, keeping 0.5's random stream
        rc = self.model.reset_clear

        return rc >= 1.0 or (rc > 0.0 and self._rng.random() < rc)

    def _read(self, q: int, reset: bool) -> int:
        m = self.model
        if not self._leaked[q]:
            bit = super()._read(q, reset)
            if bit and m.measure and self._rng.random() < m.measure:
                self._set_leak(q, True)
                if reset and self._clears():
                    self._leaked[q] = 0

            return bit

        super()._gate("H", q)
        bit = int(self._t.measure(q, self._rng.random() < m.readout))
        if reset:
            self._reset(q)

        return bit

    def _reset(self, q: int) -> None:
        if self._leaked[q] and not self._clears():
            return

        self._leaked[q] = 0
        super()._reset(q)


def _probs(x, name: str) -> np.ndarray:
    x = np.asarray(x, dtype=np.float64)
    if not ((x >= 0.0) & (x <= 1.0)).all():
        Check.fail(name, "be a probability from 0 to 1", x.tolist(), "Pass a number from 0 to 1.")

    return x


def _law(phi):
    rows = np.asarray(phi, dtype=np.float64)
    if rows.ndim != 2:
        return None

    if rows.shape[1] != 2 or (rows[:, 1] < 0.0).any() or abs(rows[:, 1].sum() - 1.0) > 1e-9:
        Check.fail(
            "Leakage(phi=...)",
            "be an angle, one angle per qubit, or {angle: share} with shares that sum to 1",
            phi,
            "Pass phi=0.3 or phi={0.0: 0.5, 1.5708: 0.5}.",
        )

    return rows


def _kick(axis: str, phi: np.ndarray, spread: np.ndarray, twirl: bool):
    """
    The table a leaked qubit's gate partner takes about `axis`: the rotation by `phi`, then the axis Pauli with chance
    f, as (ops, weights (n, branches)). None when it is nothing.
    """
    # an even law of angle errors d averages to (1 - f) rho + f Z rho Z, f = (1 - E[cos d]) / 2
    flip = -0.5 * np.expm1(-0.5 * spread * spread)
    if not (phi.any() or flip.any()):
        return None

    if twirl:  # the twirl: the axis Pauli at sin^2(phi / 2), then the flip
        t = np.sin(phi / 2.0) ** 2

        return (((GATE_OPCODE[axis], 0),),), (t + flip - 2.0 * t * flip)[:, None]

    # signed branches over I, Z, S, S_DAG, exactly 0 and 1 at a Clifford angle (no sign from a rounded pi)
    rows = []
    for p, f in zip(phi.tolist(), flip.tolist()):
        k = clifford_power(p)
        i, z, sg, sd = (float(k == j) for j in (0, 2, 1, 3)) if k is not None else (w for w, _core in rotation_cores(p))
        # Z after S^j is S^(j + 2): the flip trades I with Z and S with S_DAG
        rows.append(((1.0 - f) * z + f * i, (1.0 - f) * sg + f * sd, (1.0 - f) * sd + f * sg))
    wrap = ("H",) if axis == "X" else ()
    ops = tuple(tuple((GATE_OPCODE[g], 0) for g in (*wrap, core, *wrap)) for core in ("Z", "S", "S_DAG"))

    return ops, np.array(rows)


def _by_pair(phi: dict, s: Schedule, spread: np.ndarray, twirl: bool):
    """
    The kick of every pair gate of the circuit, both ways round, from `phi`, a dict
    {(leaked, partner): angle} by device pair (a pair given one way round holds for the
    other): (leaked, partner, kick_x, kick_z), circuit qubits, or None when it is nothing.
    """
    g = np.flatnonzero(s.b != NONE)
    a, b, n = s.a[g].astype(np.int64), s.b[g].astype(np.int64), s.num_qubits
    ends = np.unique(np.concatenate([a * n + b, b * n + a]))
    out, partner = ends // n, ends % n
    angle = np.empty(len(ends))
    for i, pair in enumerate(zip(s.chip[out].tolist(), s.chip[partner].tolist())):
        hit = phi.get(pair, phi.get(pair[::-1]))
        if hit is None:
            Check.fail(
                "Leakage(phi={(leaked, partner): angle})",
                "name every pair the circuit's two-qubit gates act on",
                pair,
                f"Add {pair}: angle to phi.",
            )
        angle[i] = hit
    x, z = (_kick(axis, angle, spread[out], twirl) for axis in "XZ")

    return None if x is None else (out, partner, x, z)


class Leakage(Piece):
    """
    Leakage at two-qubit gates: a qubit of a pair in |11> leaves the computational states with chance `rate`.
    While out, the qubit skips its gates, kicks its gate partners (`phi`, `spread`) and reads at random (`read1`),
    until it seeps back (`seep`) or a reset clears it (`reset_clear`).

    **Parameters**

    - `rate` (float, array by device qubit, dict {(a, b): float}, or array (n, n), default 0.0): the
      chance a two-qubit gate leaks a qubit when the pair is in |11>. An array by device qubit is by
      the leaking qubit.
    - `persist` (bool, default True): False returns a leaked qubit right after its gate.
    - `seep` (float, or array by device qubit, default 0.0): the chance a leaked qubit comes back to
      |1> after each of its two-qubit gates.
    - `read1` (float, or array by device qubit, default 0.5): the chance a read of a leaked qubit gives 1.
    - `reset_clear` (float, or array by device qubit, default 1.0): the chance a reset (R or MR) returns
      a leaked qubit.
    - `measure` (float, or array by device qubit, default 0.0): the chance a measurement that reads 1
      leaves the qubit leaked.
    - `phi` (float, array by device qubit, or dict, default 0.0, radians): the angle a leaked qubit turns
      a gate partner by, about Z, or about X for a CX target. Off a quarter turn, shots carry signed
      weights. A dict {angle: share} draws one angle per stay. A dict {(leaked, partner): angle} gives
      one angle per device pair.
    - `twirl` (bool, default False): use the Pauli twirl of the kick, the same as `.twirl()`.
    - `site` (str or dict, default "target"): which qubit of the pair leaks: `"target"`, `"control"`,
      `"either"` (each at its own rate), or a dict {(a, b): qubit} by device pair.
    - `blind` (float, or array by device qubit, default 0.0): the chance a two-qubit gate leaks each of
      its qubits, whatever their state. With `.zone()`, every qubit in play at the gate's layer.
    - `per_second` (float, or array by device qubit, default 0.0, Hz): the leak rate over every wait and
      gate of `dt` seconds, with chance `1 - exp(-per_second * dt)`.
    - `start` (float, or array by device qubit, default 0.0): the chance a qubit begins the shot leaked.
    - `hop` (float, or array by device qubit, default 0.0): the chance a two-qubit gate moves the leak
      to an excited partner. The leaked qubit comes back in |1>.
    - `spread` (float, or array by device qubit, default 0.0, radians): the width of a normal spread of
      the kick angle around `phi`, drawn afresh at each kick, with no signed weights.
    - `onward` (float, array by device qubit, or None, default None): the chance a leak that has hopped
      hops again. `onward=0` is a one-way hop. None lets a hopped leak hop back at `hop`.
    - `clear` (float, array by device qubit, or None, default None): the chance a reset or a
      measurement returns a leaked qubit to |0>. Given, it replaces `reset_clear`. None: a measurement
      never returns it.

    **Raises**

    - `ValueError`: `site` is not `"target"`, `"control"`, `"either"` or a dict.
    - `ValueError`, when the circuit compiles: a chance is outside 0 to 1, `per_second` or `spread` is
      below 0, the shares of a `phi` law do not sum to 1, or a dict `phi` or `site` misses a pair.
    - `ValueError`: it is re-aimed with `idle()` or `at()`.
    - `ValueError`: every rate is 0 and every other setting its default, so the piece lands nothing.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.noise import Leakage

    c = Circuit(2).X(0).X(1).CZ(0, 1).M(0, 1)
    print(c.noise(Leakage(0.1)).sample(1000, seed=1).counts())
    ```
    """

    events = ("gate",)
    """Where it lands unless re-aimed: at two-qubit gates."""

    @property
    def rates(self) -> tuple:
        """
        The names of the rates `vary` and a fit move: every chance and `per_second`, plus `onward` and
        `clear` once given.
        """
        # `reset_clear` is fitted too: a measure-and-flip reset leaves |2> alone, so the chip sets it
        return ("rate", "seep", "measure", "blind", "per_second", "start", "hop", "reset_clear") + tuple(
            k for k in ("onward", "clear") if self.params.get(k) is not None
        )

    @property
    def amount(self) -> tuple:
        """
        The rates that no leakage sets near 0: every rate but `reset_clear`.
        """
        return tuple(k for k in self.rates if k != "reset_clear")

    def vary(self, rel: float, seed=None) -> Piece:
        """
        Make a copy with every rate up to `rel` off (see `Piece.vary`), with `reset_clear` and `clear` kept at 1 or less.
        """
        out = super().vary(rel, seed)

        def clip(v):
            if isinstance(v, dict):
                return {q: min(x, 1.0) for q, x in v.items()}

            v = np.minimum(v, 1.0)

            return float(v) if np.ndim(v) == 0 else v

        return out.set(**{k: clip(out.params[k]) for k in ("reset_clear", "clear") if out.params.get(k) is not None})

    def __init__(self, rate=0.0, persist: bool = True, *, seep=0.0, read1=0.5, reset_clear=1.0,
                 measure=0.0, phi=0.0, twirl: bool = False, site="target", blind=0.0, per_second=0.0,
                 start=0.0, hop=0.0, spread=0.0, onward=None, clear=None):  # fmt: skip
        if not isinstance(site, dict):
            Check.one_of(site, "site", (*SITES, "either"))
        if isinstance(phi, dict) and not all(isinstance(k, tuple) for k in phi):
            phi = [(float(a), float(w)) for a, w in phi.items()]
        super().__init__(rate=rate, persist=persist, seep=seep, read1=read1, reset_clear=reset_clear,
                         measure=measure, phi=phi, twirl=twirl, site=site, blind=blind, per_second=per_second,
                         start=start, hop=hop, spread=spread, **{k: v for k, v in (("onward", onward), ("clear", clear)) if v is not None})  # fmt: skip
        _owes_rate(self, self.amount)

    def positive(self) -> Leakage:
        """
        Return this piece when its kick needs no signed weights (see `Piece.positive`).

        **Raises**

        - `Unsupported`: the kick turns by an angle off a quarter turn and `twirl` is False.
        """
        # `twirl` the parameter is in params, as the attribute is the method
        phi = (
            list(self.phi.values())
            if isinstance(self.phi, dict)
            else _law(self.phi)[:, 0].tolist() if _law(self.phi) is not None else np.ravel(self.phi).tolist()
        )
        if self.params["twirl"] or all(clifford_power(p) is not None for p in phi):
            return self

        raise Unsupported(
            f"Leakage.positive() cannot drop the signed weights of a kick that turns by phi off a quarter turn, got phi={self.phi!r}. "
            "Keep it exact, set phi to a multiple of pi / 2 (with spread= for an angle that is not one number), or pass "
            "Leakage(..., twirl=True) or call noise.twirl('leakage')." + see("leakage#choose-the-partner-kick")
        )

    def twirl(self) -> Leakage:
        """
        Make the copy whose kick is its Pauli twirl (see `Piece.twirl`), the same as `twirl=True`.
        """
        out = self.set(twirl=True)
        out.twirled = True

        return out

    def zone(self) -> Leakage:
        """
        Make a copy whose `blind` lands on every qubit in play at each layer of two-qubit gates, the ones standing by too.

        **Returns**

        `Leakage`: the copy.

        **Example**

        ```python run
        from qliff import Circuit
        from qliff.noise import Leakage

        c = Circuit(3).CZ(0, 1).M(0, 1, 2)
        print(c.noise(Leakage(blind=0.1).zone()).sample(1000, seed=1).counts())
        ```
        """
        return self._but(events=("zone",))

    def _sites(self, s: Schedule, a: np.ndarray, b: np.ndarray):
        site = self.site
        if isinstance(site, dict):
            who = np.empty(len(a), dtype=np.int64)
            for i, pair in enumerate(zip(s.chip[a].tolist(), s.chip[b].tolist())):
                hit = site.get(pair, site.get(pair[::-1]))
                if hit not in pair:
                    Check.fail(
                        "Leakage(site={pair: qubit})",
                        "name a qubit of each pair the circuit's two-qubit gates act on",
                        {pair: hit},
                        f"Add {pair}: {pair[1]} to site.",
                    )
                who[i] = hit

            return [(PAIR_B, who == s.chip[b], b), (PAIR_A, who == s.chip[a], a)]

        every = np.ones(len(a), dtype=bool)

        return [
            (how, every, q)
            for how, q, name in ((PAIR_B, b, "target"), (PAIR_A, a, "control"))
            if site in (name, "either")
        ]

    def lower(self, s: Schedule, out: Out) -> None:
        """
        Write this piece's leaks and rules into `out` (see `Piece.lower`).
        """
        q = np.arange(s.num_qubits)
        given = self.params.get("clear")
        clear = _probs(
            per_qubit(self.reset_clear if given is None else given, q, s),
            "Leakage(reset_clear=...)" if given is None else "Leakage(clear=...)",
        )
        listed = self.where.qubits
        if not set(self.where.events or self.events) <= {"gate", "zone"}:
            Check.fail(
                "Leakage",
                "land at two-qubit gates",
                self.where.events,
                "Aim it with after(), on() or zone(), and use measure=, per_second= or start= for its other ways in."
                + see("leakage#aim-leakage"),
            )
        in_zone = "zone" in (self.where.events or ())
        ways = []

        def way(at, a, b, how, rate, name):
            keep = _probs(rate, name) > 0
            if keep.any():
                ways.append((at[keep], a[keep], None if b is None else b[keep], how, rate[keep]))

        # at pair gates given |11>, except a conditioned one (`when=`), which never leaks
        rows = self._but(events=("gate",)).pick(s, "gate")
        rows = rows[(s.b[rows] != NONE) & (s.cond[rows] == 0)]
        a, b = s.a[rows], s.b[rows]
        rate = self.rate
        two = isinstance(rate, dict) or np.ndim(rate) == 2
        for how, held, leaker in self._sites(s, a, b):
            if listed is not None:
                held = held & np.isin(leaker, listed)
            r = per_pair(rate, a[held], b[held], s) if two else per_qubit(rate, leaker[held], s)
            way(rows[held], a[held], b[held], how, r, "Leakage(rate=...)")

        mrows = (
            self._but(events=("measure",)).pick(s, "measure") if np.any(self.measure) else np.zeros(0, dtype=np.int64)
        )
        ma = s.a[mrows]
        r = _probs(per_qubit(self.measure, ma, s), "Leakage(measure=...)")
        if r.any():
            # a leak at a qubit's last op or at an MR that always clears changes nothing: skip it to stay off the slow path
            ops = np.arange(s.num_ops)
            last = np.full(s.num_qubits, -1)
            np.maximum.at(last, s.a, ops)
            pair = s.b != NONE
            np.maximum.at(last, s.b[pair], ops[pair])
            keep = ((mrows < last[ma]) | s.piece) & ~((s.code[mrows] == MR) & (clear[ma] >= 1.0))
            way(mrows[keep], ma[keep], None, ON_ONE, r[keep], "Leakage(measure=...)")

        if np.any(self.blind):
            if in_zone:
                at, x = zone(self, s)
            else:
                at, x = np.concatenate([rows, rows]) + 1, np.concatenate([a, b]).astype(np.int64)
                if listed is not None:
                    at, x = at[np.isin(x, listed)], x[np.isin(x, listed)]
            way(at, x, None, ANY, per_qubit(self.blind, x, s), "Leakage(blind=...)")
        if np.any(self.per_second):
            for event in ("gate", "idle"):
                for at, x, after, dt in self._but(events=(event,), gates=None).places(s):
                    per = per_qubit(self.per_second, x, s)
                    if (per < 0.0).any():
                        Check.fail(
                            "Leakage(per_second=...)",
                            "be 0 or more per second",
                            self.per_second,
                            "Pass a rate in Hz, as per_second=100.0.",
                        )
                    way(at + int(after), x, None, ANY, -np.expm1(-per * dt), "Leakage(per_second=...)")
        if np.any(self.start):
            ops = np.arange(s.num_ops)
            first = np.full(s.num_qubits, s.num_ops)
            np.minimum.at(first, s.a, ops)
            pair = s.b != NONE
            np.minimum.at(first, s.b[pair], ops[pair])
            x = q[(first < s.num_ops) | s.piece] if listed is None else np.asarray(listed, dtype=np.int64)
            way(
                np.where(first[x] < s.num_ops, first[x], 0),
                x,
                None,
                ANY,
                per_qubit(self.start, x, s),
                "Leakage(start=...)",
            )

        if not (ways or s.piece):
            return

        spread = per_qubit(self.spread, q, s)
        if (spread < 0.0).any():
            Check.fail("Leakage(spread=...)", "be a width in radians, 0 or more", self.spread, "Pass spread=0.1.")
        pair = isinstance(self.phi, dict)
        rows = None if pair else _law(self.phi)
        law = {None: 1.0} if rows is None else dict(rows.tolist())
        rules = dict(seep=_probs(per_qubit(self.seep if self.persist else 1.0, q, s), "Leakage(seep=...)"),
                     read1=_probs(per_qubit(self.read1, q, s), "Leakage(read1=...)"), reset_clear=clear, hop=_probs(per_qubit(self.hop, q, s), "Leakage(hop=...)"),
                     mclear=None if given is None else clear)  # fmt: skip
        twirl = bool(self.params["twirl"])
        kicks = (
            [(None, None)]
            if pair
            else [
                (_kick("X", phi, spread, twirl), _kick("Z", phi, spread, twirl))
                for phi in (per_qubit(self.phi if a is None else a, q, s) for a in law)
            ]
        )
        rules["kick_pair"] = _by_pair(self.phi, s, spread, twirl) if pair else None
        kinds = [out.leak_rules(**rules, kick_x=x, kick_z=z) for x, z in kicks]
        if len(kinds) > 1:
            out.leak_stays(kinds[0], list(law.values()))
        if self.params.get("onward") is not None:
            after = {**rules, "hop": _probs(per_qubit(self.onward, q, s), "Leakage(onward=...)")}
            for kind, (x, z) in zip(kinds, kicks):
                out.leak_hops(kind, out.leak_rules(**after, kick_x=x, kick_z=z))
        for at, a, b, how, rate in ways:
            out.leaks(at, a, b, how=how, rate=rate, kind=kinds[0])


class Coupler(Piece):
    """
    An excitation on a pair's coupler that spoils the pair's later gates with named two-qubit Paulis. Each gate on
    the pair excites the coupler with chance `rate`, and while the excitation lasts (`memory` seconds), each later
    gate on the pair takes the named Paulis.

    **Parameters**

    - `rate` (float, dict {(a, b): float}, array (n, n), or list of float): the chance a gate on the pair
      excites the coupler. A list of k numbers, with `memory` a list of k, is k kinds of excitation, one at
      a time.
    - `memory` (float, dict {(a, b): float}, array (n, n), or list of float, seconds): the e-folding time
      of the excitation.
    - `**paulis` (float, dict {(a, b): float}, or array (n, n)): the chance of each two-letter Pauli, by
      name (`zz=0.2, zi=0.05`), at a gate on an excited coupler.

    **Raises**

    - `ValueError`: no Pauli is given, or a name is not a two-letter Pauli.
    - `ValueError`, when the circuit compiles: `rate` and `memory` differ in form, `memory` is 0 or less,
      the rates sum past 1, or the Pauli chances are below 0 or sum past 1.
    - `ValueError`: it is re-aimed with `idle()` or `at()`.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.noise import Coupler

    c = Circuit(2).H(0).H(1).CZ(0, 1).CZ(0, 1).H(0).H(1).M(0, 1)
    print(c.noise(Coupler(0.2, 1e-6, zz=0.5)).sample(1000, seed=1).counts())
    ```
    """

    events = ("gate",)
    """Where it lands: at two-qubit gates."""

    def __init__(self, rate, memory, **paulis):
        Check.nonempty(
            paulis, "Coupler(rate, memory, **paulis)", "Pass a two-qubit Pauli by name: Coupler(0.01, 1e-6, zz=0.1)."
        )
        labels = {k.upper(): v for k, v in paulis.items()}
        if any(len(k) != 2 or set(k) - set("IXYZ") or k == "II" for k in labels):
            Check.fail(
                "Coupler(...) Pauli names",
                "be two-letter Paulis other than ii",
                sorted(paulis),
                "Pass names such as zz=0.1 or zi=0.05.",
            )
        super().__init__(rate=rate, memory=memory, **labels)
        self.rates = ("rate", "memory", *labels)
        """The rates `vary` and a fit move: `rate`, `memory` and the Pauli names, upper case."""

    def lower(self, s: Schedule, out: Out) -> None:
        """
        Write this piece's faults and coupler states into `out` (see `Piece.lower`).
        """
        if self.where.events is not None and set(self.where.events) != {"gate"}:
            Check.fail(
                "Coupler",
                "land at two-qubit gates",
                self.where.events,
                "Aim it with on(pairs) or after('CZ'), not idle() or at().",
            )
        rows = _pairs(self, s)
        a, b = s.a[rows], s.b[rows]
        # one kind by pair, or k kinds as two lists of k, the same for every pair
        kinds = not isinstance(self.rate, dict) and np.ndim(self.rate) == 1
        if kinds != (not isinstance(self.memory, dict) and np.ndim(self.memory) == 1) or (
            kinds and np.size(self.rate) != np.size(self.memory)
        ):
            Check.fail("Coupler(rate, memory)", "be one number or per pair each, or two lists of the same length", (self.rate, self.memory),
                       "Pass Coupler([0.01, 0.02], [1e-6, 5e-6], zz=0.1) for two kinds.")  # fmt: skip
        if kinds:
            rate = np.broadcast_to(_probs(self.rate, "Coupler(rate=...)"), (len(rows), np.size(self.rate)))
            memory = np.broadcast_to(np.asarray(self.memory, dtype=np.float64), rate.shape)
        else:
            rate, memory = (
                _probs(per_pair(self.rate, a, b, s), "Coupler(rate=...)")[:, None],
                per_pair(self.memory, a, b, s)[:, None],
            )
        if not (memory > 0.0).all():
            Check.fail("Coupler(memory=...)", "be more than 0 seconds", self.memory, "Pass memory in seconds, as 1e-6.")
        if (rate.sum(axis=1) > 1.0 + 1e-12).any():
            Check.fail("Coupler(rate=...)", "sum to 1 or less over its kinds", self.rate, "Pass smaller rates.")
        labels = self.rates[2:]
        w = (
            np.stack([per_pair(self.params[k], a, b, s) for k in labels], axis=1)
            if len(rows)
            else np.zeros((0, len(labels)))
        )
        if (w < 0).any() or (w.sum(axis=1) > 1.0 + 1e-9).any():
            Check.fail(
                "Coupler(...) Pauli chances",
                "be 0 or more and sum to 1 or less at each gate",
                float(w.max(initial=0.0)),
                "Pass smaller chances.",
            )
        if not (rate.any() and w.any()):

            return

        lo, hi = np.minimum(a, b), np.maximum(a, b)
        pairs, which = np.unique(lo * s.num_qubits + hi, return_inverse=True)
        first = out.chains(
            len(pairs), [0.0] + [1.0] * rate.shape[1]
        )  # calm (its sites off), excited (on), one state a kind
        cols = w.any(axis=0)
        ops = tuple(tuple((_OP[c], i) for i, c in enumerate(k) if c != "I") for k, keep in zip(labels, cols) if keep)
        out.faults(rows, a, b, ops=ops, weights=w[:, cols], after=True, chains=first + which)
        # a step to the pair's next gate (start to start), none after its last gate, and none across `Sim` pieces
        order = np.lexsort((rows, which))
        nxt = np.r_[order[1:], -1]
        keep = (nxt >= 0) & (which[order] == which[np.maximum(nxt, 0)])
        k, gap = order[keep], s.t0[rows[nxt[keep]]] - s.t0[rows[order[keep]]]
        rho = np.exp(-np.clip(gap, 0.0, None)[:, None] / memory[k])
        r = rate[k]
        # onset (calm -> kind j at r_j, an excited coupler stays), then decay (kind j -> calm at 1 - rho_j):
        # [[1 - sum r rho, r_1 rho_1, ...], [1 - rho_j at 0, rho_j at j]]
        K, on = 1 + rate.shape[1], np.arange(1, 1 + rate.shape[1])
        mats = np.zeros((len(k), K, K))
        mats[:, 0, 0], mats[:, 0, 1:] = 1.0 - (r * rho).sum(axis=1), r * rho
        mats[:, on, 0], mats[:, on, on] = 1.0 - rho, rho
        # one matrix per (pair, gap) whatever the numbers, so a refit at other rates keeps the structure
        _key, at, mid = np.unique(np.c_[which[k], np.rint(gap * 1e15)], axis=0, return_index=True, return_inverse=True)
        ids = [out.matrix(mats[i]) for i in at]
        for c, m in sorted(set(zip(which[k].tolist(), mid.ravel().tolist()))):
            hit = (which[k] == c) & (mid.ravel() == m)
            out.steps(rows[k[hit]], first + c, 1, ids[m], after=True)
