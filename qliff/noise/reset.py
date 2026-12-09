"""
`Reset`: a reset that fails by the state it meets.
"""

from __future__ import annotations

from .._util import Check
from .base import Out, Piece, Schedule, per_qubit


class Reset(Piece):
    """
    A reset that fails by the state it meets, at every R and MR, as on chips that reset by measurement. It changes
    no record and is exact on both samplers.

    **Parameters**

    - `p01` (float, or array by device qubit): the chance a qubit in |0> is left in |1>.
    - `p10` (float, array by device qubit, or None, default None): the chance a qubit in
      |1> stays in |1>. None uses `p01`.

    **Raises**

    - `ValueError`: `p01` or `p10` is outside 0 to 1, when the circuit compiles.
    - `ValueError`: it is re-aimed with `after()`, `idle()` or `at()`. Use `on(qubits)`.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.noise import Reset

    c = Circuit(1).X(0).R(0).M(0)
    print(c.noise(Reset(0.01, 0.1)).sample(1000, seed=1).counts())
    ```
    """

    events = ("reset",)
    """Where it lands: at every R and MR."""
    rates = ("p01", "p10")
    """The rates `vary` and a fit move: `p01` and `p10`."""

    def __init__(self, p01, p10=None):
        super().__init__(p01=p01, p10=p01 if p10 is None else p10)

    def set(self, value=None, **params) -> Reset:
        """
        Make a copy with other numbers (see `Piece.set`): a bare number sets both `p01` and `p10`.
        """
        if value is not None and not isinstance(value, dict):
            params, value = {"p01": value, "p10": value, **params}, None

        return super().set(value, **params)

    def lower(self, s: Schedule, out: Out) -> None:
        """
        Write this piece's faults into `out` (see `Piece.lower`).
        """
        self.stays('at "reset" (aim it with on(qubits))')
        at = self.pick(s, "reset")
        q = s.a[at]
        p01, p10 = (per_qubit(self.params[k], q, s) for k in ("p01", "p10"))
        for key, v in (("p01", p01), ("p10", p10)):
            if not ((v >= 0.0) & (v <= 1.0)).all():
                Check.fail(
                    f"Reset({key}=...)",
                    "be a probability from 0 to 1",
                    self.params[key],
                    f"Pass {key} from 0 to 1.",
                )
        hit = (p01 > 0.0) | (p10 > 0.0)
        if hit.any():
            out.resets(at[hit], p01[hit], p10[hit])
