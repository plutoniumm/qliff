"""
Color, subsystem, QLDPC and custom codes, as `Code` factories. Each one builds only the
geometry, and `Code` makes the memory circuit, the logicals and the detectors.
"""

from __future__ import annotations

from itertools import chain, repeat

import numpy as np

from .. import _abi
from .._util import Check, intp
from ._algebra import (
    _commuting,
    _new,
    _nullspace,
    _pack,
    _parse,
    _products,
    _rank,
    _swap,
    _sym_commute,
    _sym_vec,
    _table,
)
from .base import Code


def _triangles(lat: int) -> list[tuple[int, int, int]]:
    # up then down triangles of the periodic L x L lattice, vertex r * L + c
    def vert(r: int, c: int) -> int:
        return (r % lat) * lat + c % lat

    cells = [(r, c) for r in range(lat) for c in range(lat)]
    ups = [(vert(r, c), vert(r, c + 1), vert(r + 1, c)) for r, c in cells]
    downs = [(vert(r, c + 1), vert(r + 1, c + 1), vert(r + 1, c)) for r, c in cells]

    return ups + downs


def _incident(groups: list) -> list[list[int]]:
    found: dict[int, set[int]] = {}
    for i, members in enumerate(groups):
        for v in members:
            found.setdefault(v, set()).add(i)

    return [sorted(s) for s in found.values()]


def _honeycomb(lat: int) -> tuple[int, list, list]:
    tris = _triangles(lat)
    hexes = _incident(tris)

    return len(tris), hexes, hexes


def _triangular(lat: int) -> tuple[int, list, list]:
    edges: dict[tuple[int, int], int] = {}
    faces = [
        sorted({edges.setdefault((min(u, v), max(u, v)), len(edges)) for u, v in ((a, b), (b, c), (a, c))})
        for a, b, c in _triangles(lat)
    ]

    return len(edges), _incident(list(edges)), faces


def _kagome(lat: int) -> tuple[int, list, list]:
    n, stars, faces = _triangular(lat)

    return n, faces, stars


def _color(layout, name: str, distance: int) -> Code:
    Check.at_least(distance, "distance", 2)
    for lat in range(int(distance), int(distance) + 3):
        n, xs, zs = layout(lat)
        lens = [len(s) for s in xs + zs]
        row = np.repeat(np.arange(len(lens)), intp(lens))
        bits = np.zeros((len(lens), 2 * n), dtype=np.uint8)
        bits[row, np.fromiter(chain.from_iterable(xs + zs), np.int64, len(row)) + n * (row >= len(xs))] = 1
        if _rank(_pack(bits), 2 * n) < n:
            break
    css = [[(q, "X") for q in s] for s in xs] + [[(q, "Z") for q in s] for s in zs]
    parity = [q >= n // 2 for q in range(n)] if layout is _honeycomb else None

    return Code(n, css, parity=parity, name=name)


def hex_color(distance: int) -> Code:
    """
    Build the 6.6.6 color code on a torus, with qubits on the triangles of a periodic triangular lattice (`parity`
    marks the up and the down ones) and an X and a Z check on each vertex's hexagon. The torus side starts at
    `distance` and grows by up to 2 until the code encodes a qubit, since the honeycomb needs a multiple of 3.

    **Parameters**

    - `distance` (int): the torus side to start from, at least 2.

    **Returns**

    `Code`: the color code.

    **Raises**

    - `ValueError`: `distance` is below 2.

    **Example**

    ```python run
    from qliff.codes import hex_color

    code = hex_color(3)
    print(code, len(code.logical.X))
    ```
    """
    return _color(_honeycomb, "hex_color", distance)


def triangular(distance: int) -> Code:
    """
    Build the surface code on a triangular torus: qubits on the edges, X checks on the vertex
    stars, and Z checks on the triangles.

    **Parameters**

    - `distance` (int): the torus side, at least 2.

    **Returns**

    `Code`: the code.

    **Raises**

    - `ValueError`: `distance` is below 2.

    **Example**

    ```python run
    from qliff.codes import triangular

    code = triangular(3)
    print(code, len(code.logical.X))
    ```
    """
    return _color(_triangular, "triangular", distance)


def kagome(distance: int) -> Code:
    """
    Build `triangular` with its X and Z checks swapped: X checks on the triangles and Z
    checks on the vertex stars.

    **Parameters**

    - `distance` (int): the torus side, at least 2.

    **Returns**

    `Code`: the code.

    **Raises**

    - `ValueError`: `distance` is below 2.

    **Example**

    ```python run
    from qliff.codes import kagome

    code = kagome(3)
    print(code, len(code.logical.X))
    ```
    """
    return _color(_kagome, "kagome", distance)


def from_stabilisers(stabilisers: list, logicals: list | tuple | dict | None = None) -> Code:
    """
    Build any stabiliser code, non-CSS included, from its stabilisers.

    The stabilisers are the checks, and each check is a detector.

    **Parameters**

    - `stabilisers` (list of str, or list of letter lists): one Pauli string per
      stabiliser, as "XZZXI", with "I" or "_" for no Pauli. Every string has one letter per
      qubit. A leading sign is ignored, and lower case works too.
    - `logicals` (tuple, dict, or None, default None): the logicals as `(xs, zs)` or
      `{"X": xs, "Z": zs}`, each a list of Pauli strings, one per logical qubit. Either half
      may be None. None derives them.

    **Returns**

    `Code`: the code.

    **Raises**

    - `ValueError`: `stabilisers` is empty, the strings differ in length, a letter is not
      I, X, Y, Z or _, a string has no Pauli, or two stabilisers anticommute.
    - `ValueError`, from `code.logical` or `code.memory`: a given logical does not commute
      with every check, or the given logicals do not pair up.

    **Example**

    ```python run
    from qliff.codes import from_stabilisers

    code = from_stabilisers(["XZZXI", "IXZZX", "XIXZZ", "ZXIXZ"])
    print(code, code.logical.X, code.logical.Z)
    ```
    """
    n, stabs = _parse(stabilisers, "stabilisers")
    _commuting(n, stabs)
    xs, zs = _given(logicals, n)

    return Code(n, stabs, logical_x=xs, logical_z=zs, name="custom")


def _given(logicals, n: int):
    if logicals is None:
        return None, None

    xs, zs = (logicals.get("X"), logicals.get("Z")) if isinstance(logicals, dict) else logicals

    return tuple(
        None if ops is None else _parse(ops, name, n)[1] for ops, name in ((xs, 'logicals["X"]'), (zs, 'logicals["Z"]'))
    )


def _centre(vecs: list[int], n: int) -> list[list[int]]:
    # centre generators as gauge supports: Gram null vectors whose gauge product is new and not the identity
    t = _table(vecs, 2 * n)
    gram = _products(t, _swap(t, n), 2 * n)  # bit j of row i: gauges i and j anticommute
    coeff = _abi.unpack(_nullspace(_pack(gram), len(vecs)), len(vecs))
    products = _pack((coeff.astype(np.int64) @ _abi.unpack(t, 2 * n) % 2).astype(np.uint8))

    return [np.flatnonzero(c).tolist() for c, new in zip(coeff, _new(products, 2 * n)) if new]


def _layers(vecs: list[int], n: int) -> list[int]:
    colour: list[int] = []
    for i, a in enumerate(vecs):
        used = {colour[j] for j in range(i) if not _sym_commute(a, vecs[j], n)}
        colour.append(min(set(range(len(used) + 1)) - used))

    return sorted(range(len(vecs)), key=colour.__getitem__)


def from_gauges(gauges: list, logicals: list | tuple | dict | None = None) -> Code:
    """
    Build a subsystem code from its gauge generators, which may anticommute: the gauges are the checks, and each
    stabiliser of the center is a detector. The `Dem` is rarely graphlike, so decode with `bposd` or `mld`.

    **Parameters**

    - `gauges` (list of str, or list of letter lists): one Pauli string per gauge, as in
      `from_stabilisers`.
    - `logicals` (tuple, dict, or None, default None): the bare logicals, which commute with
      every gauge, as in `from_stabilisers`. None derives them.

    **Returns**

    `Code`: the code.

    **Raises**

    - `ValueError`: `gauges` is empty, the strings differ in length, a letter is not I, X,
      Y, Z or _, or a string has no Pauli.

    **Example**

    ```python run
    from qliff.codes import from_gauges

    code = from_gauges(["XXII", "IIXX", "ZIZI", "IZIZ"])
    print(code, code.detect)
    ```
    """
    n, group = _parse(gauges, "gauges")
    vecs = [_sym_vec(g, n) for g in group]
    xs, zs = _given(logicals, n)

    return Code(n, group, detect=_centre(vecs, n), order=_layers(vecs, n), logical_x=xs, logical_z=zs, name="subsystem")


def bacon_shor(distance: int) -> Code:
    """
    Build the Bacon-Shor code [[d^2, 1, d]] on a d x d grid from its weight-2 gauges: XX
    along each row and ZZ down each column.

    Logical X is a column of X and logical Z a row of Z.

    **Parameters**

    - `distance` (int): the side d of the grid, at least 2.

    **Returns**

    `Code`: the code.

    **Raises**

    - `ValueError`: `distance` is below 2.

    **Example**

    ```python run
    from qliff.codes import bacon_shor

    code = bacon_shor(3)
    print(code, code.detect)
    ```
    """
    d = int(Check.at_least(distance, "distance", 2))

    def pauli(letter: str, *qubits: int) -> str:
        return "".join(letter if q in qubits else "I" for q in range(d * d))

    gauges = [pauli("X", r * d + c, r * d + c + 1) for r in range(d) for c in range(d - 1)]
    gauges += [pauli("Z", r * d + c, (r + 1) * d + c) for c in range(d) for r in range(d - 1)]
    code = from_gauges(gauges, {"X": [pauli("X", *range(0, d * d, d))], "Z": [pauli("Z", *range(d))],})  # fmt: skip
    code.name = "bacon_shor"

    return code


def _css(hx: np.ndarray, hz: np.ndarray, parity, name: str) -> Code:
    h = np.vstack([hx, hz]) % 2
    row, q = np.nonzero(h)
    letters = np.where(row < len(hx), "X", "Z").tolist()
    corners = list(zip(q.tolist(), letters))
    cut = [0, *np.cumsum(np.bincount(intp(row), minlength=len(h))).tolist()]

    return Code(hx.shape[1], [corners[a:b] for a, b in zip(cut, cut[1:])], parity=parity, name=name)


def hypergraph_product(h1, h2=None) -> Code:
    """
    Build the hypergraph product of two classical codes, given by their check matrices, with `parity` 0 on the first
    block and 1 on the second. With h1 of shape (m1, n1) and h2 of shape (m2, n2), the code has n1 n2 + m1 m2 qubits
    and the checks `H_X = [h1 (x) I_n2 | I_m1 (x) h2^T]` and `H_Z = [I_n1 (x) h2 | h1^T (x) I_m2]`, with (x) the
    Kronecker product.

    **Parameters**

    - `h1` (array of 0 and 1, shape (m1, n1)): the first check matrix, taken mod 2.
    - `h2` (array of 0 and 1, shape (m2, n2), or None, default None): the second check
      matrix. None uses `h1`.

    **Returns**

    `Code`: the CSS code.

    **Example**

    ```python run
    from qliff.codes import hypergraph_product

    code = hypergraph_product([[1, 1, 0], [0, 1, 1]])
    print(code, len(code.logical.X))
    ```
    """
    h1 = np.asarray(h1, dtype=int) % 2
    h2 = h1 if h2 is None else np.asarray(h2, dtype=int) % 2
    (m1, n1), (m2, n2) = h1.shape, h2.shape
    hx = np.hstack([np.kron(h1, np.eye(n2, dtype=int)), np.kron(np.eye(m1, dtype=int), h2.T)])
    hz = np.hstack([np.kron(np.eye(n1, dtype=int), h2), np.kron(h1.T, np.eye(m2, dtype=int))])

    return _css(hx, hz, [0] * (n1 * n2) + [1] * (m1 * m2), "hypergraph_product")


def _shifts(terms: list[tuple[str, int]], l: int, m: int, sign: int = 1) -> np.ndarray:
    # shape (l m, terms): per row, the column of each monomial. x^p (x = S_l (x) I_m) maps row (r, c) to column (r + p,
    # c), y^p (y = I_l (x) S_m) to (r, c + p). Sign -1 gives the transpose.
    r, c = np.divmod(np.arange(l * m), m)
    cols = []
    for var, power in terms:
        Check.one_of(
            var, "bivariate_bicycle(a, b) term", ("x", "y"), "Write each term as ('x', power) or ('y', power)."
        )
        power = sign * int(power)
        cols.append(((r + power) % l) * m + c if var == "x" else r * m + (c + power) % m)

    return np.array(cols, dtype=np.int64).reshape(len(terms), l * m).T


def _sum(left: np.ndarray, right: np.ndarray, letter: str) -> list[list[tuple[int, str]]]:
    rows, wide = len(left), 2 * len(left)
    cols = np.hstack([left, right + rows])
    key, times = np.unique(np.repeat(np.arange(rows) * wide, intp(cols.shape[1])) + cols.ravel(), return_counts=True)
    row, q = np.divmod(key[times & 1 == 1], wide)
    corners = list(zip(q.tolist(), repeat(letter)))
    cut = [0, *np.cumsum(np.bincount(intp(row), minlength=rows)).tolist()]

    return [corners[i:j] for i, j in zip(cut, cut[1:])]


def bivariate_bicycle(l: int = 6, m: int = 6, a: list[tuple[str, int]] | None = None,
                      b: list[tuple[str, int]] | None = None) -> Code:  # fmt: skip
    """
    Build a bivariate-bicycle CSS code on 2 l m qubits (Bravyi et al. 2024, arXiv:2308.07915), with checks
    `H_X = [A | B]` and `H_Z = [B^T | A^T]` from polynomials A and B in x (order l) and y (order m). The defaults give
    [[72, 12, 6]] at l = m = 6 and the [[144, 12, 12]] gross code at l = 12, m = 6.

    **Parameters**

    - `l` (int, default 6): the order of x, at least 1.
    - `m` (int, default 6): the order of y, at least 1.
    - `a` (list of (str, int), or None, default None): the terms of A, each ("x", power)
      or ("y", power). None uses x^3 + y + y^2.
    - `b` (list of (str, int), or None, default None): the terms of B, as in `a`. None uses
      y^3 + x + x^2.

    **Returns**

    `Code`: the CSS code.

    **Raises**

    - `ValueError`: `l` or `m` is below 1, or a term's variable is not "x" or "y".

    **Example**

    ```python run
    from qliff.codes import bivariate_bicycle

    code = bivariate_bicycle()
    print(code, len(code.logical.X))
    ```
    """
    Check.at_least(l, "l", 1)
    Check.at_least(m, "m", 1)
    a, b = a or [("x", 3), ("y", 1), ("y", 2)], b or [("y", 3), ("x", 1), ("x", 2)]
    xa, xb = _shifts(a, l, m), _shifts(b, l, m)
    checks = _sum(xa, xb, "X") + _sum(_shifts(b, l, m, -1), _shifts(a, l, m, -1), "Z")

    return Code(2 * l * m, checks, parity=[0] * (l * m) + [1] * (l * m), name="bivariate_bicycle")
