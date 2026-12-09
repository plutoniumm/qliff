"""
Arrays across the Rust boundary: little-endian bytes in, bytes out. Bit tables are
shot-major, LSB first (numpy bitorder="little").
"""

from __future__ import annotations

import numpy as np

NONE = 0xFFFFFFFF  # "no qubit" / "no chain" in a uint32 slot (qliff_core::program::NONE)


def to_bytes(a, dtype) -> bytes:
    return np.ascontiguousarray(a, dtype=np.dtype(dtype).newbyteorder("<")).tobytes()


def from_bytes(buf: bytes, dtype, shape=(-1,)) -> np.ndarray:
    return np.frombuffer(buf, dtype=np.dtype(dtype).newbyteorder("<")).reshape(shape)


def width(bits: int) -> int:
    return (bits + 7) // 8


def pack(bits) -> np.ndarray:
    """
    (rows, n) bits -> (rows, ceil(n / 8)) uint8.
    """
    bits = np.asarray(bits, dtype=np.uint8)
    # an empty table: reshape cannot guess the width, so keep the one it has
    cols = -1 if bits.size else (bits.shape[1] if bits.ndim > 1 else 0)

    return np.packbits(bits.reshape(len(bits), cols), axis=1, bitorder="little")


def unpack(packed, bits: int) -> np.ndarray:
    """
    (rows, ceil(n / 8)) uint8 -> (rows, n) uint8 of bits.
    """
    packed = np.asarray(packed, dtype=np.uint8)
    if not bits:  # no columns (a circuit with no observables): reshape cannot guess the rows

        return np.zeros((len(packed), 0), dtype=np.uint8)

    return np.unpackbits(packed.reshape(-1, width(bits)), axis=1, count=bits, bitorder="little")


def table(buf: bytes, rows: int, bits: int) -> np.ndarray:
    """
    A packed bit table from the core: (rows, ceil(bits / 8)) uint8, or None when the
    core sent nothing (the table was not asked for).
    """
    if not buf and rows * width(bits):
        return None

    return from_bytes(buf, np.uint8, (rows, width(bits)))
