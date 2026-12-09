"""
Helpers the core worker's files share across orders: a Sim's memory in pieces, the pieces as one circuit, a flipped qubit read twice.
"""

from __future__ import annotations

from qliff import Circuit

FLIP = {"Z": "X", "X": "Z"}


def reset(c, basis, *qubits):
    c.R(*qubits)

    return c.H(*qubits) if basis == "X" else c


def read(c, basis, *qubits):
    return c.MX(*qubits) if basis == "X" else c.M(*qubits)


def rounds(basis, n=4, excited=False):
    """
    The memory of one weight-two check, cut where a closed loop would cut it: the
    preparation (no record), one piece per round (qubit 1 reads the parity of qubits 0
    and 2 in `basis` and is reset), and the data read in `basis`. `excited` starts the
    data in the basis' |1> state, so every gate can leak.
    """
    first = Circuit(3).R(0, 1, 2)
    if excited:
        first.X(0, 2)
    if basis == "X":
        first.H(0, 2)
    out = [first]
    for _ in range(n):
        c = Circuit(3)
        if basis == "X":
            c.H(1).CX(1, 0).CX(1, 2).H(1)
        else:
            c.CX(0, 1).CX(2, 1)
        out.append(c.MR(1).tick())

    return [*out, read(Circuit(3), basis, 0, 2)]


def whole(parts):
    c = Circuit(3)
    for part in parts:
        for name, targets, arg in part.instructions:
            c.append(name, targets, arg)

    return c


def flip(basis: str) -> Circuit:
    c = Circuit(1).X(0)
    if basis == "X":
        c.H(0)
    c.tick(1e-3)
    if basis == "X":
        c.H(0)
    c.M(0).M(0)

    return c.detector(0).detector(1)
