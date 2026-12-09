"""
The surface code, rotated and unrotated, the toric code, and the repetition code.
"""

from __future__ import annotations

import numpy as np

from .._util import Check, intp
from .base import Code, Corners


def surface(*size: int, rotated: bool = True, edge: str = "even") -> Code:
    """
    Build the planar surface code, rotated by default, with a corner order that keeps hook errors from lowering the
    circuit's distance. For `edge="even"`, logical X runs along the top row and logical Z down the left column.

    **Parameters**

    - `*size` (int): one side `d` for a d x d patch, or `rows, cols`. Each side is at least 2.
    - `rotated` (bool, default True): the rotated code, with rows x cols data qubits. False
      gives the unrotated code, with rows x cols + (rows - 1) x (cols - 1) data qubits.
    - `edge` (str, default "even"): which weight-2 checks sit on the top and bottom edges.
      "even" puts Z checks there and X checks on the left and right, and "odd" swaps them.
      The unrotated code takes only "even".

    **Returns**

    `Code`: the surface code.

    **Raises**

    - `ValueError`: `size` has no number or more than two, a side is below 2, `edge` is
      another word, or `edge="odd"` comes with `rotated=False`.

    **Example**

    ```python run
    from qliff.codes import surface

    print(surface(3), surface(3).logical.X)
    print(surface(2, 3), surface(3, rotated=False))
    ```
    """
    Check.one_of(len(size), "surface(*size) count", (1, 2), "Pass surface(d) or surface(rows, cols).")
    rows, cols = (int(s) for s in (size * 2 if len(size) == 1 else size))
    Check.at_least(min(rows, cols), "surface(*size)", 2, "Pass sides of 2 or more, as surface(3).")
    Check.one_of(edge, "edge", ("even", "odd"))
    if not rotated:
        if edge != "even":
            Check.fail(
                "edge",
                "be 'even' for the unrotated code, whose boundaries are fixed",
                edge,
                "Drop edge= when you pass rotated=False.",
            )

        return _unrotated(rows, cols)

    r, c = np.divmod(np.arange((rows + 1) * (cols + 1)), cols + 1)
    r, c = r - 1, c - 1
    z = (r + c) % 2 == 0
    # one kind reads corners in N order (NW, SW, NE, SE), the other in Z order, so hooks run across the logical
    n_order = (~z if edge == "even" else z)[:, None]
    a = r[:, None] + np.where(n_order, [0, 1, 0, 1], [0, 0, 1, 1])
    b = c[:, None] + np.where(n_order, [0, 0, 1, 1], [0, 1, 0, 1])
    inside = (a >= 0) & (a < rows) & (b >= 0) & (b < cols)
    count = inside.sum(axis=1)
    on_row = (r < 0) | (r >= rows - 1)
    keep = (count == 4) | ((count == 2) & ((on_row == z) == (edge == "even")))
    inside, a, b, count = inside[keep], a[keep], b[keep], count[keep]
    # letters 1 X, 2 Z
    checks = Corners(
        count, (a * cols + b)[inside], np.repeat(np.where(z[keep], 2, 1), intp(count)), np.nonzero(inside)[1]
    )
    coords = list(zip(((b * inside).sum(axis=1) / count).tolist(), ((a * inside).sum(axis=1) / count).tolist()))
    row = list(range(cols))
    col = [a * cols for a in range(rows)]
    lx, lz = (row, col) if edge == "even" else (col, row)
    q = np.arange(rows * cols)
    code = Code(rows * cols, checks, logical_x=[[(q, "X") for q in lx]], logical_z=[[(q, "Z") for q in lz]],
                coords=coords, parity=((q // cols + q % cols) % 2).tolist(), name="surface")  # fmt: skip

    return code


def _unrotated(rows: int, cols: int) -> Code:
    sites = [(r, c) for r in range(2 * rows - 1) for c in range(2 * cols - 1)]
    data = {s: q for q, s in enumerate(s for s in sites if sum(s) % 2 == 0)}
    checks, slots, coords = [], [], []
    for r, c in sites:
        if (r + c) % 2:
            kind = "X" if r % 2 == 0 else "Z"
            # N, W, E, S for both kinds: the hooks are diagonal and cost no distance
            near = ((r - 1, c), (r, c - 1), (r, c + 1), (r + 1, c))
            corners = [(data[s], t) for t, s in enumerate(near) if s in data]
            checks.append([(q, kind) for q, _t in corners])
            slots.append([t for _q, t in corners])
            coords.append((c, r))

    code = Code(len(data), checks, logical_x=[[(data[r, 0], "X") for r in range(0, 2 * rows - 1, 2)]],
                logical_z=[[(data[0, c], "Z") for c in range(0, 2 * cols - 1, 2)]], coords=coords,
                parity=[r % 2 for r, _c in data], slots=slots, name="surface (unrotated)")  # fmt: skip
    if rows == cols:  # the transpose swaps X and Z checks and is its own inverse
        code._fold = code._dual = [data[c, r] for r, c in data]

    return code


def repetition(distance: int) -> Code:
    """
    Build the repetition code: ZZ checks on neighboring qubits in a line.

    The "X" memory of this code is the phase-flip code's "Z" memory, so `memory()` gives
    both codes at once.

    **Parameters**

    - `distance` (int): the number of data qubits, at least 2.

    **Returns**

    `Code`: the repetition code.

    **Raises**

    - `ValueError`: `distance` is below 2.

    **Example**

    ```python run
    from qliff.codes import repetition

    print(repetition(3).checks)
    ```
    """
    d = int(Check.at_least(distance, "distance", 2))

    return Code(d, [[(i, "Z"), (i + 1, "Z")] for i in range(d - 1)], logical_x=[[(q, "X") for q in range(d)]],
                logical_z=[[(0, "Z")]], coords=[(i + 0.5, 0.0) for i in range(d - 1)], name="repetition")  # fmt: skip


def toric(distance: int) -> Code:
    """
    Build the toric code on a d x d torus: 2 d^2 data qubits on the edges and two logical qubits.

    **Parameters**

    - `distance` (int): the side d of the torus, at least 2.

    **Returns**

    `Code`: the toric code.

    **Raises**

    - `ValueError`: `distance` is below 2.

    **Example**

    ```python run
    from qliff.codes import toric

    code = toric(3)
    print(code, len(code.logical.X))
    ```
    """
    d = int(Check.at_least(distance, "distance", 2))

    def h(r: int, c: int) -> int:  # the edge from vertex (r, c) to (r, c + 1)

        return (r % d) * d + c % d

    def v(r: int, c: int) -> int:  # the edge from vertex (r, c) to (r + 1, c)

        return d * d + h(r, c)

    cells = [(r, c) for r in range(d) for c in range(d)]
    faces = [[h(r, c), v(r, c), v(r, c + 1), h(r + 1, c)] for r, c in cells]
    stars = [[v(r - 1, c), h(r, c - 1), h(r, c), v(r, c)] for r, c in cells]
    checks = [[(q, "Z") for q in f] for f in faces] + [[(q, "X") for q in s] for s in stars]
    lx = [[(h(r, 0), "X") for r in range(d)], [(v(0, c), "X") for c in range(d)]]
    lz = [[(h(0, c), "Z") for c in range(d)], [(v(r, 0), "Z") for r in range(d)]]

    return Code(2 * d * d, checks, logical_x=lx, logical_z=lz, parity=[0] * d * d + [1] * d * d,
                slots=[[0, 1, 2, 3]] * len(checks), name="toric")  # fmt: skip
