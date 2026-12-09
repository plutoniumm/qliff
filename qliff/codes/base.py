"""
`Code`: a stabiliser or subsystem code, as checks on data qubits.

To write your own code, build a `Code` from its checks: [write a code by hand](/codes#write-a-code-by-hand).
"""

from __future__ import annotations

from functools import cached_property
from itertools import chain
from operator import itemgetter
from types import SimpleNamespace
from typing import NamedTuple

import numpy as np

from .._util import Check, intp
from . import _memory

__all__ = ["Code", "Corners"]

Corner = tuple[int, str]  # (data qubit, "X" | "Y" | "Z")
_LETTER = np.zeros(256, dtype=np.uint8)
_LETTER[[ord("X"), ord("Z"), ord("Y")]] = 1, 2, 3
_NAME = dict(zip((1, 2, 3), "XZY"))


class Corners(NamedTuple):
    """
    A code's checks as flat arrays, what a family builds them as: each check's corner
    count, then every corner's qubit, letter (1 X, 2 Z, 3 Y) and time step, check by
    check. `Code` reads them as they are and lists them only when asked.
    """

    lens: np.ndarray
    qubits: np.ndarray
    letters: np.ndarray
    slots: np.ndarray


class Code:
    """
    A stabiliser or subsystem code, as the checks it measures on its data qubits. Build one by hand for a code the
    factories (`surface`, `from_stabilisers` and the others) do not make.

    **Parameters**

    - `num_qubits` (int): the number of data qubits, numbered 0 to num_qubits - 1.
    - `checks` (list of lists of (int, str)): the Paulis measured each round. Each check is
      a list of corners `(qubit, letter)`, with letter "X", "Y" or "Z".
    - `detect` (list of lists of int, or None, default None): the detectors, each as the
      indices of the checks whose product it is. None makes every check a detector. A
      subsystem code lists the products of its gauges here.
    - `logical_x` (list of Paulis, or None, default None): one X logical per logical qubit,
      each a list of corners or a `PauliString`. None derives them.
    - `logical_z` (list of Paulis, or None, default None): one Z logical per logical qubit,
      as in `logical_x`. None derives them.
    - `coords` (list of (x, y), or None, default None): a point per check, which the memory
      circuit gives its detectors as coordinates. None gives no coordinates.
    - `order` (list of int, or None, default None): the order the checks are measured in,
      as check indices. None measures them as listed.
    - `parity` (list of int, or None, default None): a 0 or 1 per data qubit, the
      sublattices `deform(on="odd")` and `deform(on="even")` pick. None uses each qubit
      index's parity.
    - `slots` (list of lists of int, or None, default None): per check, the time step of
      each corner in a round. The memory circuit runs one step at a time. None uses each
      corner's place in its check.
    - `name` (str, default ""): the name `repr` shows. "" shows "custom".

    **Raises**

    - `ValueError`: `num_qubits` is below 1, or a check is empty, names a qubit outside 0 to num_qubits - 1,
      names a qubit twice, or has a letter other than "X", "Y" or "Z".
    - `ValueError`: `detect`, `order`, `parity`, `coords` or `slots` has the wrong length or
      names a check that is not there.

    **Example**

    ```python run
    from qliff.codes import Code

    code = Code(3, [[(0, "Z"), (1, "Z")], [(1, "Z"), (2, "Z")]])
    print(code, code.logical.X, code.logical.Z)
    print(code.memory(2))
    ```
    """

    def __init__(self, num_qubits: int, checks: list[list[Corner]], *, detect=None, logical_x=None, logical_z=None,
                 coords=None, order=None, parity=None, slots=None, name: str = ""):  # fmt: skip
        self.num_qubits = int(Check.at_least(num_qubits, "num_qubits", 1))
        """The number of data qubits (int)."""
        self._single, self._slot_flat = detect is None, None
        if isinstance(checks, Corners):
            if slots is not None:
                Check.fail(
                    "slots",
                    "come inside the Corners, as their last array",
                    slots,
                    "Drop slots= and put the slots in the Corners.",
                )
            lens, qubits, letters, flat = (np.asarray(a, np.int64) for a in checks)
            if not len(flat) == len(qubits) == len(letters) == lens.sum():
                Check.fail(
                    "Corners",
                    "hold one count per check and one qubit, letter and slot per corner",
                    tuple(map(len, checks)),
                    "Pass lens.sum() qubits, letters and slots.",
                )
            fine = (
                len(lens)
                and lens.all()
                and np.isin(letters, (1, 2, 3)).all()
                and 0 <= qubits.min()
                and qubits.max() < self.num_qubits
            )
            if fine and len(np.unique(np.repeat(np.arange(len(lens)) * self.num_qubits, intp(lens)) + qubits)) == len(
                qubits
            ):
                self._corners, self._slot_flat = (lens, qubits, letters.astype(np.uint8)), flat
                self._rest(len(lens), detect, logical_x, logical_z, coords, order, parity, name)

                return

            named = np.array([_NAME.get(v, v) for v in letters.tolist()], dtype=object)
            checks, slots = _listed(lens, qubits, named), _listed(lens, flat)
        self.checks = [[(int(q), p) for q, p in check] for check in checks]
        # letters 1 X, 2 Z, 3 Y: the symplectic bits x | z << 1
        lens = np.fromiter(map(len, self.checks), np.int64, len(self.checks))
        corners = list(chain.from_iterable(self.checks))
        qs, ps = list(map(itemgetter(0), corners)), list(map(itemgetter(1), corners))
        try:
            fine = (
                lens.all() and set(ps) <= {"X", "Y", "Z"} and (not qs or (min(qs) >= 0 and max(qs) < self.num_qubits))
            )
        except TypeError:
            fine = False
        if fine:
            qubits = np.fromiter(qs, np.int64, len(qs))
            fine = len(set((np.repeat(np.arange(len(lens)) * self.num_qubits, intp(lens)) + qubits).tolist())) == len(
                qs
            )
        if not fine:
            for i, check in enumerate(self.checks):
                Check.nonempty(check, f"checks[{i}]", "Drop the empty check.")
                qubits = [q for q, _p in check]
                Check.qubits(
                    qubits,
                    self.num_qubits,
                    f"checks[{i}] qubit",
                    f"Use qubits from 0 to {self.num_qubits - 1}, or pass num_qubits above {self.num_qubits}.",
                )
                if len(set(qubits)) != len(qubits):
                    Check.fail(
                        f"checks[{i}]", "name each qubit once", check, "Join the repeated qubit's corners into one."
                    )
                for _q, p in check:
                    Check.one_of(
                        p,
                        f"checks[{i}] letter",
                        ("X", "Y", "Z"),
                        "Write each corner as (qubit, 'X'), (qubit, 'Y') or (qubit, 'Z').",
                    )
            qubits, ps = np.fromiter(qs, np.int64, len(qs)), map(str, ps)  # letters equal to X, Y, Z that are not str
        self._corners = (lens, qubits, _LETTER[np.frombuffer("".join(ps).encode(), np.uint8)])
        m = len(self.checks)
        if slots is not None:
            slots = [[int(s) for s in row] for row in slots]
            Check.count(slots, m, "slots", "Pass one row of time steps per check.")
            if list(map(len, slots)) != lens.tolist():
                for i, row in enumerate(slots):
                    Check.count(
                        row, len(self.checks[i]), f"slots[{i}]", f"Pass one time step per corner of checks[{i}]."
                    )
        self.slots = slots
        self._rest(m, detect, logical_x, logical_z, coords, order, parity, name)

    def _rest(self, m: int, detect, logical_x, logical_z, coords, order, parity, name: str) -> None:
        if detect is not None:
            self.detect = [[int(i) for i in sup] for sup in detect]
            for k, sup in enumerate(self.detect):
                Check.nonempty(sup, f"detect[{k}]", "List at least one check index per detector.")
                Check.qubits(sup, m, f"detect[{k}] check", f"Use check indices from 0 to {m - 1}.")
        if order is not None:
            order = [int(i) for i in order]
            if sorted(order) != list(range(m)):
                Check.fail(
                    "order",
                    f"list every check from 0 to {m - 1} once",
                    order,
                    f"Pass a reordering of list(range({m})).",
                )
        self.order = order
        self.parity = [q % 2 for q in range(self.num_qubits)] if parity is None else [int(p) & 1 for p in parity]
        Check.count(self.parity, self.num_qubits, "parity", "Pass one 0 or 1 per data qubit.")
        if coords is not None:
            Check.count(coords, m, "coords", "Pass one (x, y) per check.")
        self.coords = coords
        self.name = name
        self._logical = (logical_x, logical_z)

    # built on first use only when __init__ left them unset (checks as `Corners`, or `detect` None)
    @cached_property
    def checks(self) -> list[list[Corner]]:
        """
        The checks, each a list of corners `(qubit, letter)` (list of lists of (int, str)).
        """
        lens, qubits, letters = self._corners

        return _listed(lens, qubits, np.array(["", "X", "Z", "Y"])[letters])

    @cached_property
    def slots(self) -> list[list[int]]:
        """
        Per check, the time step of each corner in a round (list of lists of int), or None for
        each corner's place in its check.
        """
        return _listed(self._corners[0], self._slot_flat)

    @cached_property
    def detect(self) -> list[list[int]]:
        """
        The detectors, each the list of check indices whose product it is (list of lists of int).
        """
        return [[i] for i in range(len(self._corners[0]))]

    @cached_property
    def _pairs(self) -> tuple[list[list[Corner]], list[list[Corner]]]:
        return _memory.pairs(self)

    @cached_property
    def _plan(self):
        return _memory.plan(self)

    @cached_property
    def logical(self) -> SimpleNamespace:
        """
        The logical operators: `code.logical.X` and `code.logical.Z`, each a list of
        `PauliString` on the data qubits, one per logical qubit.
        """
        return _memory.logical(self)

    def deform(self, what, on=None) -> Code:
        """
        Return the code with a one-qubit Clifford on some data qubits, its checks and logicals
        carried through.

        `surface(3).deform("H", on="odd")` is the XZZX surface code.

        **Parameters**

        - `what` (str, or dict {qubit: str}): the Clifford by name, "I", "H", "S", "H_YZ",
          "SH" or "HS". A dict gives each listed qubit its own Clifford and ignores `on`.
        - `on` (str, list of int, or None, default None): the qubits `what` acts on: "all",
          "odd" or "even" (by `parity`), or a list of data qubits. None means "all".

        **Returns**

        `Code`: the deformed code, a new object.

        **Raises**

        - `ValueError`: `on` is another word, a qubit is outside 0 to n - 1, or a Clifford
          name is not one of the six.

        **Example**

        ```python run
        from qliff.codes import surface

        xzzx = surface(3).deform("H", on="odd")
        print(xzzx.checks[2])
        ```
        """
        return _memory.deform(self, what, on)

    def memory(self, rounds: int, basis: str | None = None, *, reset: bool = True):
        """
        Build the memory experiment: prepare the logicals, measure every check for `rounds` rounds, and read out.
        Qubits 0 to n - 1 are the data, qubit n + i measures check i, and the logicals in `basis` are the observables.

        **Parameters**

        - `rounds` (int): the number of rounds of checks, at least 1.
        - `basis` (str or None, default None): "X" or "Z" for every logical qubit, or one
          letter per logical qubit, as "XZ". None gives both bases.
        - `reset` (bool, default True): reset each check's qubit after it is measured. False
          measures it without the reset, a habit of some chips (`Device.habits`).

        **Returns**

        `Both` of `Circuit` ("X" then "Z") when `basis` is None, else one `Circuit`.

        **Raises**

        - `ValueError`: `rounds` is below 1, `basis` has another letter or the wrong length,
          the code encodes no logical qubit, or a check does not commute with a detector.

        **Example**

        ```python run
        from qliff.codes import surface

        print(surface(3).memory(2))
        print(surface(3).memory(2, basis="X"))
        ```
        """
        return _memory.memory(self, rounds, basis, reset=reset)

    def env(self, noise, *, rounds: int, shots: int, seed: int | None = None, basis: str | None = None):
        """
        Build an adaptive memory to run one round at a time, each shot in the layout you pick for it.

        See `qliff.codes.adapt.Env`: `reset()`, then `step(actions)` once a round, then `finish(decoder)`.

        **Parameters**

        - `noise` (`Noise`, a noise piece, a device, or None): the noise of every round.
        - `rounds` (int): the rounds of checks, at least 1.
        - `shots` (int): the shots per basis.
        - `seed` (int or None, default None): the seed. None draws a fresh one.
        - `basis` (str or None, default None): "X" or "Z". None runs both, X shots first.

        **Returns**

        `Env`.

        **Raises**

        - `ValueError`: `rounds` or `shots` is below 1, `basis` is another letter, or a check of the code is no
          detector of its own.

        **Example**

        ```python run
        from qliff.codes import cdsc
        from qliff.decoders import mwpm
        from qliff.noise import Pauli

        env = cdsc(3).env(Pauli.biased(0.01, 100, "Z"), rounds=2, shots=500, seed=1)
        seen = env.reset()
        for t in range(2):
            seen = env.step("xzzx")
        print(env.finish(mwpm).mean())
        ```
        """
        from .adapt import Env

        return Env(self, noise, rounds=rounds, shots=shots, seed=seed, basis=basis)

    def adapt(self, rule, *, rounds: int, basis: str | None = None):
        """
        Build an adaptive memory whose rule picks each shot's layout for each round from its syndromes so far.

        `rule(seen) -> actions` runs once a round on the `Seen` of every shot and returns what `Env.step` takes.

        **Parameters**

        - `rule` (callable): the rule.
        - `rounds` (int): the rounds of checks, at least 1.
        - `basis` (str or None, default None): "X" or "Z". None gives both.

        **Returns**

        `Adaptive`: attach noise with `noise(x)`, then `sample(shots)`.

        **Example**

        ```python run
        from qliff.codes import cdsc
        from qliff.decoders import mwpm
        from qliff.noise import Pauli

        rule = lambda seen: ["xzzx", "zxxz"][seen.round % 2]
        shots = cdsc(3).adapt(rule, rounds=4).noise(Pauli.biased(0.01, 100, "Z")).sample(1000, seed=1)
        print(shots["Z"].paths[0].tolist(), mwpm(shots).fails)
        ```
        """
        from .adapt import Adaptive

        return Adaptive(self, rule, rounds=rounds, basis=basis)

    def __repr__(self) -> str:
        return f"Code({self.name or 'custom'}, {self.num_qubits} qubits, {len(self._corners[0])} checks)"


def _listed(lens: np.ndarray, *flat: np.ndarray) -> list:
    cut = np.cumsum(lens).tolist()
    items = flat[0].tolist() if len(flat) == 1 else list(zip(*(f.tolist() for f in flat)))

    return [items[a:b] for a, b in zip([0, *cut], cut)]
