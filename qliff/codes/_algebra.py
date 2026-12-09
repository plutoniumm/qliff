"""
GF(2) and symplectic helpers for codes. A Pauli is a list of (qubit, letter) corners, and its symplectic vector is a
Python int with the X part in the low n bits and the Z part in the high n bits.
"""

from __future__ import annotations

import numpy as np

from .. import _abi, _core
from .._util import Check


def _sym_vec(op: list[tuple[int, str]], n: int) -> int:
    v = 0
    for q, p in op:
        if p != "Z":
            v ^= 1 << q
        if p != "X":
            v ^= 1 << (n + q)

    return v


def _sym_to_corners(v: int, n: int) -> list[tuple[int, str]]:
    x, z = v & ((1 << n) - 1), v >> n
    on, out = x | z, []
    while on:
        q = (on & -on).bit_length() - 1
        out.append((q, "IXZY"[(x >> q & 1) | (z >> q & 1) << 1]))
        on &= on - 1

    return out


def _sym_commute(a: int, b: int, n: int) -> bool:
    mask = (1 << n) - 1
    cross = ((a & mask) & (b >> n)) ^ ((a >> n) & (b & mask))

    return cross.bit_count() % 2 == 0


def _sym_form(v: int, n: int) -> int:
    # parity(u & _sym_form(v)) is the symplectic product of u and v
    low = (1 << n) - 1

    return (v >> n) | ((v & low) << n)


# GF(2) matrices for Rust are packed bit tables, shape (rows, ceil(width / 8)), little bit order


def _table(rows: list[int], width: int) -> np.ndarray:
    k = _abi.width(width)

    return np.frombuffer(b"".join(r.to_bytes(k, "little") for r in rows), dtype=np.uint8).reshape(len(rows), k)


def _ints(t: np.ndarray) -> list[int]:
    buf, k = t.tobytes(), t.shape[1]

    return [int.from_bytes(buf[i : i + k], "little") for i in range(0, len(buf), k)] if k else [0] * len(t)


def _pack(bits: np.ndarray) -> np.ndarray:
    return np.packbits(bits, axis=1, bitorder="little")


def _swap(t: np.ndarray, n: int) -> np.ndarray:
    bits = _abi.unpack(t, 2 * n)

    return _pack(np.hstack([bits[:, n:], bits[:, :n]]))


def _out(buf: bytes, width: int) -> np.ndarray:
    return np.frombuffer(buf, dtype=np.uint8).reshape(-1, _abi.width(width))


def _new(t: np.ndarray, width: int) -> np.ndarray:
    # per row: whether it lies outside the span of the rows before it
    return np.frombuffer(_core.gf2_new(t.tobytes(), len(t), width), dtype=bool)


def _rank(t: np.ndarray, width: int) -> int:
    return int(_new(t, width).sum())


def _nullspace(t: np.ndarray, width: int) -> np.ndarray:
    # basis of {v : parity(v & r) = 0 for every row r}, one vector per non-pivot column, ascending
    return _out(_core.gf2_nullspace(t.tobytes(), len(t), width), width)


def _products(a: np.ndarray, b: np.ndarray, width: int) -> np.ndarray:
    buf = _core.gf2_products(a.tobytes(), len(a), b.tobytes(), len(b), width)

    return _abi.unpack(_abi.table(buf, len(a), len(b)), len(b))


def _reduce_weight(vs: np.ndarray, gens: np.ndarray, width: int) -> np.ndarray:
    # greedy: multiply generators into each row while that lowers its weight
    return _out(_core.gf2_reduce_weight(vs.tobytes(), len(vs), gens.tobytes(), len(gens), width), width)


def _parse(items: list, label: str, n: int | None = None) -> tuple[int, list[list[tuple[int, str]]]]:
    """
    Pauli strings ("-XZZXI", sign dropped, "_" = I) or letter lists -> (n, corners).
    """
    Check.nonempty(items, label, "Pass at least one Pauli string, as ['ZZI', 'IZZ'].")
    ops = []
    for i, item in enumerate(items):
        name = f"{label}[{i}]"
        s = "".join(item).strip().lstrip("+-").upper()
        n = len(s) if n is None else n
        Check.count(s, n, name, f"Give every Pauli string {n} letters, one per qubit.")
        for pl in s:
            Check.one_of(pl, f"{name} letter", "IXYZ_", "Write Pauli strings in I, X, Y, Z and _, as 'XZZXI'.")
        ops.append([(q, pl) for q, pl in enumerate(s) if pl in "XYZ"])
        if not ops[-1]:
            Check.fail(name, "act on at least one qubit", item, "Drop the string that has no X, Y or Z.")

    return n, ops


def _commuting(n: int, checks: list[list[tuple[int, str]]]) -> list[int]:
    """
    Symplectic vectors of `checks`, which must pairwise commute.
    """
    vecs = [_sym_vec(check, n) for check in checks]
    for i, a in enumerate(vecs):
        for j in range(i):
            if not _sym_commute(a, vecs[j], n):
                Check.fail(
                    f"stabilisers[{j}] and stabilisers[{i}]",
                    "commute",
                    (checks[j], checks[i]),
                    "Use from_gauges(...) for gauges that anticommute.",
                )

    return vecs
