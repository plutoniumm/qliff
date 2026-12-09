from __future__ import annotations

import math

_HALF_PI = math.pi / 2.0

S_POWER_GATE = {
    0: None,
    1: "S",
    2: "Z",
    3: "S_DAG",
}
"""The Z-diagonal Clifford S^k for each k from 0 to 3, by gate name: None (I), "S", "Z", "S_DAG"."""

# the identity (no-fault) core must come first
_CORE_ORDER = (0, 2, 1, 3)

# a tolerance, since a float such as 3.14159265 is not pi
CLIFFORD_TOL = 1e-9
"""The largest residual angle, in radians, that still counts as a Clifford angle (float)."""


def reduce_angle(theta: float) -> tuple[int, float]:
    """
    Split an angle into whole quarter turns and a residual: theta = k pi/2 + r, with |r| at most pi/4.

    **Parameters**

    - `theta` (float, radians): the angle.

    **Returns**

    `tuple` (k, r): the quarter turns (int) and the residual (float, radians).

    **Example**

    ```python run
    from qliff.noise.decomp import reduce_angle

    print(reduce_angle(2.0))
    ```
    """
    k = round(theta / _HALF_PI)

    return k, theta - k * _HALF_PI


def clifford_power(theta: float) -> int | None:
    """
    Give k from 0 to 3 where exp(-i theta Z / 2) is S^k up to a phase, or None off a Clifford angle.

    **Parameters**

    - `theta` (float, radians): the angle. A residual within `CLIFFORD_TOL` of a quarter turn
      counts as one.

    **Returns**

    `int` or None: the power k of S.

    **Example**

    ```python run
    import math
    from qliff.noise.decomp import clifford_power

    print(clifford_power(math.pi), clifford_power(0.3))
    ```
    """
    k, r = reduce_angle(theta)
    if abs(r) > CLIFFORD_TOL:
        return None

    return k % 4


def rotation_cores(theta: float) -> list[tuple[float, str | None]]:
    """
    Write exp(-i theta Z / 2) as a signed mix of the cores I, Z, S and S_DAG, the identity first.

    The whole quarter turns S^k are folded in exactly, and only the residual r is mixed, so
    the sum of the absolute weights is cos r + |sin r|, at most sqrt(2).

    **Parameters**

    - `theta` (float, radians): the angle.

    **Returns**

    `list` of (weight, core): the signed weight and the gate name, None for I.

    **Example**

    ```python run
    from qliff.noise.decomp import rotation_cores

    print(rotation_cores(0.3))
    ```
    """
    k, r = reduce_angle(theta)
    cr = math.cos(r)
    sr = math.sin(r)
    bd = (1.0 - cr - abs(sr)) / 4.0
    # S-power -> weight before the S^k shift
    base = {
        0: bd + cr,
        1: bd + max(sr, 0.0),
        2: bd,
        3: bd - min(sr, 0.0),
    }

    return [(base[(p - k) % 4], S_POWER_GATE[p]) for p in _CORE_ORDER]
