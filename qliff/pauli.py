"""
PauliString: an n-qubit Pauli with its phase, as `Simulator` and `Circuit.expect` read it.

**Example**

```python run
from qliff import PauliString

p = PauliString.parse("-XZ")
print(p.x, p.z, p.phase, p * PauliString.parse("ZZ"))
```
"""

from __future__ import annotations

from typing import Self

from ._types import Bits
from ._util import Check

_CHAR = "IXZY"  # index x + 2z
_PHASE = ("+", "+i", "-", "-i")
_PREFIX = (
    ("+i", 1),
    ("-i", 3),
    ("+", 0),
    ("-", 2),
)


def _g(x1: int, z1: int, x2: int, z2: int) -> int:
    # the power e of i in the product of two one-qubit Paulis given as (x, z) bits, P1 P2 = i^e P3: -1, 0 or 1
    if x1 and z1:
        return z2 - x2

    if x1:
        return z2 * (2 * x2 - 1)

    return x2 * (1 - 2 * z2) if z1 else 0


class PauliString:
    """
    An n-qubit Pauli with a phase: i^phase times a tensor product of I, X, Y and Z, with phase 0, 1, 2 or 3 for +1,
    +i, -1 or -i. It is Hermitian, an observable, when the phase is even.

    **Parameters**

    - `x` (list of int, 0 or 1): the X bit of each qubit.
    - `z` (list of int, 0 or 1): the Z bit of each qubit. X is (1, 0), Z is (0, 1) and Y is (1, 1).
    - `phase` (int, default 0): the power of i, taken mod 4.

    **Raises**

    - `ValueError`: `z` has another length than `x`.

    **Example**

    ```python run
    from qliff import PauliString

    print(PauliString([1, 0], [1, 1], 2))
    ```
    """

    __slots__ = ("x", "z", "phase")

    def __init__(self, x: Bits, z: Bits, phase: int = 0):
        self.x = [int(v) & 1 for v in x]
        """
        The X bit of each qubit (list of int).
        """
        self.z = [int(v) & 1 for v in z]
        """
        The Z bit of each qubit (list of int).
        """
        Check.count(self.z, len(self.x), "z", "Pass x and z with one bit per qubit each.")
        self.phase = int(phase) % 4
        """
        The power of i, 0 to 3 (int).
        """

    @classmethod
    def parse(cls, s: str) -> Self:
        """
        Read a Pauli from its spelling, as `"+XYZ"`, `"-Y"`, `"+iXZ"` or `"X_Z"`.

        The sign is `+`, `-`, `+i` or `-i`, and no sign means `+`. `_` is the identity, as `I` is.

        **Parameters**

        - `s` (str): the spelling.

        **Returns**

        `PauliString`: the Pauli.

        **Raises**

        - `ValueError`: `s` has a letter other than I, X, Y, Z and _ after its sign.

        **Example**

        ```python run
        from qliff import PauliString

        print(PauliString.parse("-iX_Z"), PauliString.parse("YY").phase)
        ```
        """
        phase = 0
        for prefix, p in _PREFIX:
            if s.startswith(prefix):
                phase, s = p, s[len(prefix) :]
                break
        body = s.replace("_", "I")
        if set(body) - set(_CHAR):
            Check.fail(
                "PauliString.parse(s)",
                "use only I, X, Y, Z and _ after its sign",
                s,
                "Spell it as '+XYZ', '-iX_Z' or 'XZ'.",
            )
        codes = [_CHAR.index(ch) for ch in body]

        return cls([c & 1 for c in codes], [c >> 1 for c in codes], phase)

    @classmethod
    def identity(cls, num_qubits: int) -> Self:
        """
        Return the identity on `num_qubits` qubits, `+I...I`.

        **Parameters**

        - `num_qubits` (int): the number of qubits.

        **Returns**

        `PauliString`: the identity.
        """
        return cls([0] * num_qubits, [0] * num_qubits, 0)

    @classmethod
    def from_sparse(cls, num_qubits: int, ops: dict[int, str], phase: int = 0) -> Self:
        """
        Return a Pauli on `num_qubits` qubits from its letters on a few of them. Every qubit not listed is I.

        **Parameters**

        - `num_qubits` (int): the number of qubits.
        - `ops` (dict {qubit: str}): the letter, `"I"`, `"X"`, `"Y"` or `"Z"`, on each listed qubit.
        - `phase` (int, default 0): the power of i, taken mod 4.

        **Returns**

        `PauliString`: the Pauli.

        **Example**

        ```python run
        from qliff import PauliString

        print(PauliString.from_sparse(4, {1: "X", 3: "Y"}))
        ```
        """
        codes = [0] * num_qubits
        for q, p in ops.items():
            codes[q] = _CHAR.index(p)

        return cls([c & 1 for c in codes], [c >> 1 for c in codes], phase)

    @property
    def num_qubits(self) -> int:
        """
        The number of qubits (int).
        """
        return len(self.x)

    def commutes_with(self, other: PauliString) -> bool:
        """
        Return True when this Pauli commutes with `other`.

        **Parameters**

        - `other` (PauliString): a Pauli on the same number of qubits.

        **Returns**

        `bool`: True when they commute, False when they anticommute.

        **Example**

        ```python run
        from qliff import PauliString

        xx, zz, zi = (PauliString.parse(s) for s in ("XX", "ZZ", "ZI"))
        print(xx.commutes_with(zz), xx.commutes_with(zi))
        ```
        """
        pairs = zip(self.x, self.z, other.x, other.z)

        return sum(a & d ^ b & c for a, b, c, d in pairs) % 2 == 0

    def __mul__(self, other: PauliString) -> PauliString:
        Check.count(other, self.num_qubits, "other", "Multiply Paulis on the same number of qubits.")
        pairs = list(zip(self.x, self.z, other.x, other.z))
        phase = self.phase + other.phase + sum(_g(*p) for p in pairs)
        x = [a ^ c for a, _b, c, _d in pairs]
        z = [b ^ d for _a, b, _c, d in pairs]

        return PauliString(x, z, phase)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, PauliString):
            return NotImplemented

        return (self.phase, self.x, self.z) == (other.phase, other.x, other.z)

    def __hash__(self) -> int:
        return hash((self.phase, tuple(self.x), tuple(self.z)))

    def __len__(self) -> int:
        return self.num_qubits

    def __repr__(self) -> str:
        body = "".join(_CHAR[a | b << 1] for a, b in zip(self.x, self.z))

        return _PHASE[self.phase] + body


def as_observable(pauli: PauliString | str) -> PauliString:
    """
    Return `pauli` as a Hermitian `PauliString`, reading a string first.

    **Parameters**

    - `pauli` (PauliString or str): the Pauli, as `"+XZ"` or a `PauliString`.

    **Returns**

    `PauliString`: the Pauli.

    **Raises**

    - `ValueError`: the sign has an i, so the Pauli has no real eigenvalues, or a string
      has a letter other than I, X, Y, Z and _.

    **Example**

    ```python run
    from qliff.pauli import as_observable

    print(as_observable("-XZ").phase)
    ```
    """
    if isinstance(pauli, str):
        pauli = PauliString.parse(pauli)
    if pauli.phase % 2:
        Check.fail(
            "pauli",
            "be Hermitian, with sign + or -",
            pauli,
            f"Drop the i from its sign: pass '+{str(pauli)[2:]}' or '-{str(pauli)[2:]}'.",
        )

    return pauli


def canonicalize(paulis: list[PauliString]) -> list[str]:
    """
    Return the canonical generators of the group the Paulis generate, as strings, the same for any two lists that
    generate one group. Gaussian elimination over the X bits, then the Z bits, keeps the exact sign.

    **Parameters**

    - `paulis` (list of PauliString): the generators, all on the same number of qubits.

    **Returns**

    `list[str]`: the independent generators in canonical form, as `"+XX"`.

    **Example**

    ```python run
    from qliff import PauliString
    from qliff.pauli import canonicalize

    print(canonicalize([PauliString.parse(s) for s in ("ZZ", "XX", "-YY")]))
    ```
    """
    rows = list(paulis)
    n = rows[0].num_qubits if rows else 0
    top = 0
    for c in range(2 * n):
        bit = (lambda p: p.x[c]) if c < n else (lambda p: p.z[c - n])
        pick = next((r for r in range(top, len(rows)) if bit(rows[r])), None)
        if pick is None:
            continue

        rows[top], rows[pick] = rows[pick], rows[top]
        for r in range(len(rows)):
            if r != top and bit(rows[r]):
                rows[r] = rows[r] * rows[top]
        top += 1

    return [repr(p) for p in rows[:top]]
