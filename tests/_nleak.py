"""
Circuits and brute-force laws the leakage, loss, coupler and off tests of more than one order share.
"""

from __future__ import annotations

import numpy as np

from qliff import Circuit, _abi

K_LEAK = 4


def leak_ops(program, how=None) -> np.ndarray:
    ops = _abi.from_bytes(bytes(program.arrays()["ops"]), "u4", (-1, 4))
    ops = ops[(ops[:, 0] & 0xFF) == K_LEAK]

    return ops if how is None else ops[(ops[:, 0] >> 8 & 0xFF) == how]


def array(program, key, dtype, shape=(-1,)) -> np.ndarray:
    return _abi.from_bytes(bytes(program.arrays()[key]), dtype, shape)


def check(basis, rounds=3) -> Circuit:
    c = Circuit(3).X(0, 2)
    if basis == "X":
        c.H(0, 2)
    gate = c.CX if basis == "X" else c.CZ
    for r in range(rounds):
        c.H(1)
        gate(1, 0)
        gate(1, 2)
        c.H(1).MR(1)
        c.detector(-1, -2) if r else c.detector(-1)
        c.tick()
    if basis == "X":
        c.H(0, 2)

    return c.M(0, 2).detector(-1, -2, -3).observable(0, -2)


def pair(basis, n=1, excited=(True, True)) -> Circuit:
    c = Circuit(2 * n)
    for i in range(0, 2 * n, 2):
        c.X(*(i + j for j in range(2) if excited[j]))
        if basis == "X":
            c.H(i + 1).CX(i, i + 1).H(i + 1)
        else:
            c.CZ(i, i + 1)

    return c.M(*range(2 * n))


def kicked(basis, gates) -> Circuit:
    c = Circuit(2)
    if basis == "Z":
        c.H(1)
    for _ in range(gates):
        (c.CX if basis == "X" else c.CZ)(0, 1)
    if basis == "Z":
        c.H(1)

    return c.M(1)


def hop_twice(basis) -> Circuit:
    c = Circuit(2).X(1)
    if basis == "X":
        c.H(1)
    for _ in range(2):
        (c.CX if basis == "X" else c.CZ)(0, 1)
    if basis == "X":
        c.H(1)

    return c.M(0, 1)


def one(basis, *between) -> Circuit:
    c = Circuit(1).X(0)
    if basis == "X":
        c.H(0)
    for name in between:
        getattr(c, name)(0)
    if basis == "X":
        c.H(0)

    return c.M(0)


def partners(basis) -> Circuit:
    c = Circuit(3)
    if basis == "Z":
        c.H(0, 2)
    gate = c.CX if basis == "X" else c.CZ
    gate(1, 0)
    gate(1, 2)
    if basis == "Z":
        c.H(0, 2)

    return c.M(0, 2)


def coupled(basis, gates) -> Circuit:
    c = Circuit(2)
    if basis == "X":
        c.H(0, 1)
    for _ in range(gates):
        (c.CX if basis == "X" else c.CZ)(0, 1).tick()
    if basis == "X":
        c.H(0, 1)

    return c.M(0)


def coupler_law(gates, rate, flip):
    d = np.array([[1.0, 0.0], [0.0, 0.0]])
    seen = []
    for _ in range(gates):
        seen.append(d[1].sum())
        d[1] = d[1] * (1 - flip) + d[1][::-1] * flip
        d = np.array([d[0] * (1 - rate), d[1] + d[0] * rate])

    return d[:, 1].sum(), np.array(seen)


def kinds_law(gates, rates, rhos, flip):
    k = len(rates)
    d = np.zeros((1 + k, 2))
    d[0, 0] = 1.0
    seen = []
    for i in range(gates):
        seen.append(d[1:].sum())
        d[1:] = d[1:] * (1 - flip) + d[1:, ::-1] * flip
        calm = d[0].copy()
        d[0] = calm * (1 - sum(rates))
        for j, r in enumerate(rates):
            d[1 + j] += calm * r
        if i + 1 < gates:
            for j in range(k):
                back = d[1 + j] * (1 - rhos[i][j])
                d[1 + j] -= back
                d[0] += back

    return d[:, 1].sum(), np.array(seen)


def kinds(c, memory):
    from qliff._lower import schedule

    s = schedule(c)
    t0 = s.t0[s.b != _abi.NONE]

    return [np.exp(-(t1 - t) / np.array(memory)) for t, t1 in zip(t0[:-1], t0[1:])]


def held(basis) -> Circuit:
    c = Circuit(3)
    c.append("X", [0, 2])
    h = (lambda: c.append("H", [0, 2])) if basis == "X" else (lambda: None)
    h()
    for _ in range(2):
        h()
        for name, targets in (
            ("H", [1]),
            ("CZ", [0, 1]),
            ("CZ", [2, 1]),
            ("H", [1]),
            ("M", [1]),
            ("R", [1]),
        ):
            c.append(name, targets)
        h()
    h()
    c.append("M", [0, 2])
    c.detector(0)
    c.detector(0, 1)
    c.detector(1, 2, 3)
    c.observable(0, 2)

    return c
