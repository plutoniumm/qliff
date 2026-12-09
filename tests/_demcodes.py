"""
Helpers the codes and DEM tests share across orders: hand-written codes, SI1000 noise, the 3 x 3 grid's edges, the logical GHZ and cluster chains, stim's model of a program, the map priced at the noiseless state alone.
"""

import numpy as np

from qliff import _abi
from qliff.codes import surface
from qliff.noise import Depolarize, Readout, Reset

FIVE = [
    "XZZXI",
    "IXZZX",
    "XIXZZ",
    "ZXIXZ",
]
REP = ["ZZI", "IZZ"]
RING3 = [
    [1, 1, 0],
    [0, 1, 1],
    [1, 0, 1],
]
BB_A, BB_B = [("x", 1), ("y", 1), ("y", 0)], [
    ("y", 1),
    ("x", 1),
    ("x", 0),
]

EDGES = [
    (v, u)
    for v in range(9)
    for u in range(9)
    if (v // 3 + v % 3) % 2 == 0 and abs(v // 3 - u // 3) + abs(v % 3 - u % 3) == 1
]


def by_hand(code) -> list:
    return ["".join(dict(c).get(q, "I") for q in range(code.num_qubits)) for c in code.checks]


def si1000(p: float = 1e-3):
    # SI1000-like (Gidney, Newman, McEwen, Quantum 5, 605, 2021): pair gates p, one-qubit gates and idling p/10,
    # reads 5p, resets 2p (no extra idling during reads)
    return Depolarize(p / 10, p) + Depolarize(p / 10).idle() + Readout(5 * p) + Reset(2 * p)


def stim_dem(program, **options):
    from ._stim import to_stim

    return to_stim(program).detector_error_model(approximate_disjoint_errors=True, **options)


def window(rounds: int = 6):
    exp = surface(3).memory(rounds, reset=False)

    return exp, Depolarize(0.002) + Readout(0.01, 0.02, decay=np.full(exp["Z"].num_qubits, 0.03))


def first_order(circuit) -> np.ndarray:
    s, program = circuit.dem()._structure, circuit.program()
    mech, w = (
        _abi.from_bytes(x, t) for x, t in zip(s.terms(program, _abi.to_bytes(np.zeros(1), "f8"))[:2], ("i4", "f8"))
    )
    theta = np.bincount(mech, -np.log1p(-2.0 * np.minimum(w, 0.499)), len(circuit.dem()))

    return (1.0 - np.exp(-theta)) / 2.0


def logical_states() -> dict:
    from qliff.codes import stack

    ghz = stack([surface(3, rotated=False)] * 4).chain(
        [("H", 0), [("CX", 0, 1), ("CX", 1, 2), ("CX", 2, 3)]], "Z", rounds=3
    )
    cluster = stack([surface(3)] * 4)
    steps = [[("CX", 0, 1), ("CX", 2, 1), ("CX", 2, 3)], [("H", 1), ("H", 3)]]

    return {
        **dict(ghz.items()),
        **{read: cluster.chain(steps, "XZXZ", 3, read) for read in ("XZXZ", "ZXZX")},
    }
