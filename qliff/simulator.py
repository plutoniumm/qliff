"""
Simulator: one Clifford stabilizer state that you change gate by gate and measure in place, as `Circuit.run` returns
for a noiseless circuit.

**Example**

```python run
from qliff import Circuit

sim = Circuit(2).H(0).CX(0, 1).run(seed=1)
print(sim.canon(), sim.peek("XX"))
```
"""

from __future__ import annotations

from collections.abc import Iterable
from copy import deepcopy
from functools import partialmethod
from operator import index
from typing import Self

from ._core import ColTableau
from ._types import Op, Targets
from ._util import Check
from .pauli import PauliString, as_observable, canonicalize

GATES_1 = {"H", "S", "S_DAG", "X", "Y", "Z"}
"""
The one-qubit gate names (set of str).
"""
GATES_2 = {"CX", "CNOT", "CZ", "SWAP"}
"""
The two-qubit gate names, each taking (control, target) pairs (set of str).
"""
MEAS = {"M", "MR", "R"}
"""
The measurement and reset names (set of str).
"""
CLIFFORD_OPS = GATES_1 | GATES_2 | MEAS
"""
Every name in `GATES_1`, `GATES_2` and `MEAS` (set of str).
"""

GATE_OPCODE = {
    "H": 0,
    "S": 1,
    "S_DAG": 2,
    "X": 3,
    "Y": 4,
    "Z": 5,
    "CX": 6,
    "CNOT": 6,
    "CZ": 7,
    "SWAP": 8,
}
"""
Each gate name's opcode in the core tableau (dict of str to int).
"""

COMPOSITE_GATES = {
    "SX": ("H", "S", "H"),
    "SX_DAG": ("H", "S_DAG", "H"),
    "MX": ("H", "M", "H"),
    "MY": ("S_DAG", "H", "M", "H", "S"),
    "MZ": ("M",),
}
"""
Each composite gate as the primitives it runs on each qubit, an "M" step giving the record bit (dict of str to tuple of str).
"""


def _flat(args: Iterable) -> Targets:
    try:
        return tuple(map(index, args))
    except TypeError:
        pass
    out = []
    for a in args:
        if hasattr(a, "__iter__"):
            out.extend(int(x) for x in a)
        else:
            out.append(int(a))

    return tuple(out)


class Simulator:
    """
    A Clifford stabilizer simulator of one state, starting in |0...0>. Gates are methods named as in `Circuit` that
    return the simulator, and M, MR, MX, MY and MZ return the measured bit, or a list of bits for several qubits.

    **Parameters**

    - `num_qubits` (int): the number of qubits.
    - `seed` (int or None, default None): the seed of the measurement coins. None draws a fresh seed.

    **Raises**

    - `ValueError`: a gate names a qubit outside 0 to num_qubits - 1, or a pair gate gets an odd
      number of qubits or a pair on one qubit.

    **Example**

    ```python run
    from qliff import Simulator

    sim = Simulator(2, seed=1)
    sim.H(0).CX(0, 1)
    print(sim.canon(), sim.M(0, 1))
    ```
    """

    def __init__(self, num_qubits: int, seed: int | None = None):
        self._t = ColTableau(num_qubits, seed)

    @property
    def num_qubits(self) -> int:
        """
        The number of qubits (int).
        """
        return self._t.n

    # per-qubit hooks: a subclass (_LeakySimulator) overrides these only
    def _gate(self, name: str, a: int, b: int = 0) -> None:
        self._t.gate(GATE_OPCODE[name], a, b)

    def _read(self, q: int, reset: bool) -> int:
        return int(self._t.mr(q) if reset else self._t.measure(q, None))

    def _reset(self, q: int) -> None:
        self._t.reset(q)

    def _apply(self, name: str, *targets: int) -> Self | int | list[int]:
        qs = _flat(targets)
        Check.qubits(
            qs,
            self._t.n,
            f"{name} target",
            "Make a larger Simulator(num_qubits) for more qubits.",
        )
        outs = []
        if name in COMPOSITE_GATES:
            for q in qs:
                for prim in COMPOSITE_GATES[name]:
                    out = self._apply(prim, q)
                    if prim == "M":
                        outs.append(out)
        elif name in GATES_2:
            Check.pairs(qs, name, f"Pass pairs of different qubits, as {name}(0, 1).")
            for a, b in zip(qs[::2], qs[1::2]):
                self._gate(name, a, b)
        elif name in GATES_1:
            for q in qs:
                self._gate(name, q)
        elif name == "R":
            for q in qs:
                self._reset(q)
        else:
            outs = [self._read(q, name == "MR") for q in qs]

        if not outs:
            return self

        return outs[0] if len(outs) == 1 else outs

    def _observable(self, pauli: PauliString | str) -> PauliString:
        p = as_observable(pauli)
        Check.count(p, self._t.n, "pauli", f"Pass one letter per qubit, as '{'Z' * self._t.n}'.")

        return p

    def measure(self, pauli: PauliString | str, force: int | None = None) -> tuple[int, bool]:
        """
        Measure a Hermitian Pauli in place and return its value.

        The outcome does not go into `record`.

        **Parameters**

        - `pauli` (PauliString or str): the Pauli, one letter per qubit, as `"+XX"` or `"-ZI"`.
        - `force` (int or None, default None): `1` or `-1` pins a random outcome to that value.
          None draws it. An outcome that is not random ignores `force`.

        **Returns**

        `tuple[int, bool]`: the value, 1 or -1, and whether the outcome was random.

        **Raises**

        - `ValueError`: `pauli` has not one letter per qubit, has a letter other than I, X, Y,
          Z and _, or has an i in its sign.

        **Example**

        ```python run
        from qliff import Simulator

        sim = Simulator(2, seed=1).H(0).CX(0, 1)
        print(sim.measure("ZZ"), sim.measure("ZI", force=-1), sim.measure("IZ"))
        ```
        """
        p = self._observable(pauli)
        sign = p.phase == 2
        pin = None if force is None else (force == -1) ^ sign
        bit, random = self._t.measure_pauli(p.x, p.z, pin)

        return (-1 if bool(bit) ^ sign else 1), random

    def peek(self, pauli: PauliString | str) -> int:
        """
        Return the expectation of a Hermitian Pauli in the state, without collapsing it.

        **Parameters**

        - `pauli` (PauliString or str): the Pauli, one letter per qubit, as `"+XX"` or `"-ZI"`.

        **Returns**

        `int`: -1, 0 or 1.

        **Raises**

        - `ValueError`: as in `measure`.

        **Example**

        ```python run
        from qliff import Simulator

        sim = Simulator(2).H(0).CX(0, 1)
        print(sim.peek("XX"), sim.peek("ZI"), sim.peek("-YY"))
        ```
        """
        p = self._observable(pauli)
        e = self._t.expectation(p.x, p.z)

        return -e if p.phase == 2 else e

    def fidelity(self, other: Simulator) -> float:
        """
        Return the overlap |<self|other>|^2 of the two states.

        Each stabilizer of this state is measured on a copy of `other`, so `other` stays as it was.

        **Parameters**

        - `other` (Simulator): a simulator on the same number of qubits.

        **Returns**

        `float`: 0, or a power of 0.5 (1, 0.5, 0.25 and so on).

        **Raises**

        - `ValueError`: `other` has another number of qubits.

        **Example**

        ```python run
        from qliff import Simulator

        plus = Simulator(1).H(0)
        print(plus.fidelity(Simulator(1)), plus.fidelity(plus.copy()))
        ```
        """
        work = other.copy()
        overlap = 1.0
        for gen in self._generators():
            value, random = work.measure(gen, force=1)
            if random:
                overlap *= 0.5
            elif value != 1:
                return 0.0

        return overlap

    @property
    def record(self) -> list[int]:
        """
        The bits of every M, MR, MX, MY and MZ so far, in order (list of int).
        """
        return [int(b) for b in self._t.record]

    def clear(self) -> Self:
        """
        Empty `record` and return the simulator.

        **Returns**

        `Simulator`: this simulator, its state unchanged.
        """
        self._t.clear_record()

        return self

    def copy(self) -> Self:
        """
        Return an independent copy: the state, `record` and the random stream.

        **Returns**

        `Simulator`: the copy.
        """
        return deepcopy(self)

    def _generators(self) -> list[PauliString]:
        return [PauliString(x, z, 2 * s) for s, x, z in self._t.stabilizers()]

    def stabilizers(self) -> list[str]:
        """
        Return the stabilizer generators of the state as strings, in the tableau's own order.

        `canon` gives the unique form.

        **Returns**

        `list[str]`: one generator per qubit, as `"+XX"`.
        """
        return [repr(p) for p in self._generators()]

    def canon(self) -> list[str]:
        """
        Return the canonical stabilizer generators of the state, the same for any two equal states.

        **Returns**

        `list[str]`: the generators, as `"+XX"`.

        **Example**

        ```python run
        from qliff import Simulator

        print(Simulator(2).H(0).CX(0, 1).canon())
        ```
        """
        return canonicalize(self._generators())

    def __repr__(self) -> str:
        return f"{type(self).__name__}(num_qubits={self._t.n})"


for _name in CLIFFORD_OPS | COMPOSITE_GATES.keys():
    setattr(Simulator, _name, partialmethod(Simulator._apply, _name))


def expectation(sim: Simulator, pauli: PauliString | str) -> int:
    """
    Return the expectation of a Hermitian Pauli in `sim`'s state, without collapsing it.

    The function form of `Simulator.peek`.

    **Parameters**

    - `sim` (Simulator): the state.
    - `pauli` (PauliString or str): the Pauli, one letter per qubit, as `"+XX"` or `"-ZI"`.

    **Returns**

    `int`: -1, 0 or 1.

    **Raises**

    - `ValueError`: as in `Simulator.measure`.

    **Example**

    ```python run
    from qliff import Simulator, expectation

    print(expectation(Simulator(2).H(0).CX(0, 1), "ZZ"))
    ```
    """
    return sim.peek(pauli)


def _apply_ops(sim: Simulator, ops: Iterable[Op]) -> None:
    for gate, qubits in ops:
        sim._apply(gate, *qubits)
