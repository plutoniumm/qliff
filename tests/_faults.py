"""
Helpers the rewrite and estimator tests share across orders: the circuits they run and the coupling maps they seat on.
"""

from qliff import Circuit
from qliff.noise import Depolarize, Readout
from qliff.noise.base import Layout

N = Depolarize(2e-3) + Readout(5e-3)


def grown(basis: str, n: int = 5, reads: bool = False) -> Circuit:
    c, mid = Circuit(n), n // 2
    c.H(mid)
    for k in range(1, n):
        a = mid - (k + 1) // 2 if k % 2 else mid + k // 2
        c.CX(a + (1 if k % 2 else -1), a)
    if basis == "X":
        c.H(*range(n))
    if reads:
        c.tick().M(*range(n))
        c.observable(0, *range(n))

    return c


def pendants(circuit) -> list:
    n = circuit.num_qubits
    edges = Layout.of(circuit).edges.tolist() + [(q, n + q) for q in range(n)]

    return edges + [(0, 2 * n), (3, 2 * n), (4, 2 * n)]


def repeater(hops):
    n = 2 * hops
    c = Circuit(n)
    for i in range(0, n, 2):
        c.H(i).CX(i, i + 1)
    for i in range(1, n - 1, 2):
        c.CX(i, i + 1).H(i).M(i, i + 1)
        c.Z(n - 1, when=-2).X(n - 1, when=-1)

    return c


def ghz(basis):
    c = Circuit(3).H(0).CX(0, 1).CX(1, 2)

    return c.H(0, 1, 2) if basis == "Z" else c


def damped(basis, gates=8):
    c = Circuit(1)
    c.X(0) if basis == "Z" else c.H(0)
    for _ in range(gates):
        c.Z(0)
    if basis == "X":
        c.H(0)
    c.M(0)
    c.observable(0, -1)

    return c
