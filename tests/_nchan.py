"""
Helpers the noise-channel tests of two orders read: a qubit prepared and read in a basis, a wait under damping, the Ramsey circuits of Turn and ZZ.
"""

from __future__ import annotations

import math

from qliff import Circuit
from qliff.noise.base import Noise

ZERO = {
    "1q": 0.0,
    "2q": 0.0,
    "M": 0.0,
    "MR": 0.0,
    "R": 0.0,
}
T = 3.5e-6
ZETA = 2 * math.pi * 60e3  # 60 kHz, ten times a chip's, so that a rate stands out
READ = 1e-6


def prep(c, basis, q, bit):
    if bit:
        c.X(q)
    if basis == "X":
        c.H(q)

    return c


def measure(c, basis, q, reset=False):
    if basis == "X":
        c.H(q)
    getattr(c, "MR" if reset else "M")(q)
    if basis == "X":
        c.H(q)

    return c


def coin(c, basis, q):
    return prep(c, basis, q, 0).H(q)


def idle(gates, t, piece):
    c = Circuit(1)
    for g in gates:
        getattr(c, g)(0)

    return c.tick(t).noise(Noise(piece, times=ZERO))


def turn_ramsey(axis, gates):
    c = Circuit(1).R(0)
    if axis == "Z":
        c.H(0)
    for g in gates:
        getattr(c, g)(0)
    if axis == "Z":
        c.H(0)

    return c.M(0).detector(-1)


def spare(c, slow):
    if slow:
        c.M(c.num_qubits - 1).H(c.num_qubits - 1, when=-1)

    return c


def zz_ramsey(basis, state, slow=False):
    """
    Qubit 0 waits through qubit 1's M and T more, then is read in `basis`; qubit 1 is |1>,
    |0> or a coin ("+") when its M reads it. The CZ couples them (a |0> partner: nothing).
    """
    c = spare(Circuit(2 + slow), slow).R(0, 1)
    if basis == "X":
        c.H(0)
    c.CZ(0, 1)
    if state != "0":
        getattr(c, "X" if state == "1" else "H")(1)
    c.tick().M(1).tick(T)
    if basis == "X":
        c.H(0)

    return c.M(0).detector(-1)
