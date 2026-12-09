"""
Helpers shared by test files of more than one order: the zoo's pieces and Hadamard twins, the frame sampler's tables, a circuit's pairs, a stand-in chip.
"""

from __future__ import annotations

import functools

import numpy as np

from qliff import Both, Circuit, _abi, _core
from qliff.noise import (
    AD,
    GAD,
    Clock,
    Coupler,
    Crosstalk,
    Dead,
    Dephase,
    Depolarize,
    Detune,
    Drift,
    Flipped,
    Leakage,
    Level,
    Loss,
    Off,
    Pauli,
    Readout,
    Reset,
    SI1000,
    Stark,
    Turn,
    ZZ,
)
from qliff.shots import Truth

from .harness import zoo


def pieces() -> dict:
    """
    One of every piece qliff.noise exports (both forms where a piece has two), by label.
    """
    return {
        "AD": AD(50e-6),
        "GAD": GAD(0.01, 0.9),
        "Dephase": Dephase(0.004),
        "Dephase t2": Dephase(t2=40e-6),
        "Depolarize": Depolarize(0.004),
        "Pauli": Pauli(x=0.004, z=0.002),
        "Pauli zz": Pauli(zz=0.003),
        "Flipped": Flipped(z=0.95).after("2q"),
        "Readout": Readout(0.01, 0.02),
        "Readout decay": Readout(0.01, 0.04, decay=0.02, excite=0.005, seen=0.5),
        "Reset": Reset(0.01, 0.05),
        "Pauli start": Pauli(x=0.01).at("start"),
        "Leakage": Leakage(0.005),
        "Loss": Loss(0.005),
        "Loss by state": Loss(0.005, one=0.005, false_flag=0.005, missed=0.1),
        "Coupler": Coupler(0.01, 1e-6, zz=0.01, xx=0.01),
        "Crosstalk": Crosstalk(0.002),
        "Turn": Turn(0.05, "X"),
        "Turn slow": Turn(0.05, "Z", sigma=0.02, fast=0.02),
        "Turn any axis": Turn(np.array([0.03, -0.02, 0.04]), "XYZ", sigma=0.01, fast=0.02),
        "Turn pair": Turn(np.array([0.03, -0.02, 0.04]), "XYZ", pair=(0.04, 0.01, -0.02, 0.03)),
        "Drift": Drift(1.0),
        "Off": Off(0.01),
        "Off dead": Off(1.0).after("CZ"),
        "Dead": Dead((1,), state=(1,)),
        "Level": Level((1, 20), start=(0.98, 0.02), memory=1e-6),
        "Detune": Detune(2e5),
        "Detune shared": Detune(2e5, shared=True),
        "ZZ": ZZ(4e4),
        "Stark": Stark(0.05),
        "Clock": Clock((1.03, 1), order=(0, 1)),
        "Clock moves": Clock((1, 50), moves=[[0, 1 / 2125], [1 / 10, 0]], period=0.5),
        "SI1000": SI1000(1e-3),
    }


def dual(c: Circuit) -> Circuit:
    """
    The Hadamard conjugate of a circuit of H, CX and M, started from |+>: the X side of
    a circuit that is not a code (zoo's GHZ), with its detectors.
    """
    d = Circuit(c.num_qubits).H(*range(c.num_qubits))
    for name, targets, arg in c.instructions:
        if name == "CX":
            d.CX(*(q for pair in zip(targets[1::2], targets[::2]) for q in pair))
        elif name == "M":
            d.H(*targets).M(*targets)
        elif name == "TICK":
            d.tick(arg)
        else:
            assert name == "H", f"dual: {name} is not H, CX, M or TICK"
            d.H(*targets)
    for recs in c.detectors:
        d.detector(*recs)
    for index, recs in c.observables:
        d.observable(index, *recs)

    return d


@functools.cache
def members() -> dict:
    """
    zoo(), every member a Both: the circuit that is not a code takes its Hadamard conjugate as X side.
    """
    return {k: v if isinstance(v, Both) else Both(X=dual(v), Z=v) for k, v in zoo().items()}


def frame(program, shots: int, seed: int = 0, sampler=None, **want) -> dict:
    """
    `_core.frame_sample` (or another sampler with its signature) with the tables it
    sent unpacked to (shots, n) 0/1 arrays, and `truth` as a `Truth`. The frame
    sampler names no shot for a replay: every one is exact as it comes.
    """
    raw = (sampler or _core.frame_sample)(program, shots, seed, **want)

    assert not raw.get("redo"), "a shot is named for a replay"
    sizes = {
        "records": program.n_records,
        "detectors": program.n_detectors,
        "observables": program.n_observables,
    }
    out = {}
    for name, bits in sizes.items():
        packed = _abi.table(raw[name], shots, bits)
        if packed is not None:
            out[name] = _abi.unpack(packed, bits) if bits else np.zeros((shots, 0), np.uint8)
    if raw["truth"] is not None:
        out["truth"] = Truth._from_raw(raw["truth"], shots, program.n_marks, program.n_qubits, program.n_chains)

    return out


def events(tables: dict) -> np.ndarray:
    return np.hstack([tables["detectors"], tables["observables"]])


def circuits(experiment) -> list:
    return list(experiment.items()) if isinstance(experiment, Both) else [("", experiment)]


def pairs(c):
    return [
        tuple(t[i : i + 2])
        for name, t, _a in c.instructions
        if name in ("CX", "CZ", "SWAP")
        for i in range(0, len(t), 2)
    ]


def grid(rows: int, cols: int):
    """
    A square-lattice layout, qubits numbered row by row.
    """
    from qliff.noise.base import Layout

    edges = [(r * cols + c, r * cols + c + 1) for r in range(rows) for c in range(cols - 1)]
    edges += [(r * cols + c, (r + 1) * cols + c) for r in range(rows - 1) for c in range(cols)]

    return Layout(rows * cols, edges, [(q % cols, q // cols) for q in range(rows * cols)])


@functools.lru_cache(maxsize=None)
def lattice(rows: int = 12, cols: int = 10):
    """
    A stand-in chip: a device on a square lattice with numbers per qubit and per coupler, T2 past T1 on some qubits.
    """
    from qliff.devices import Device

    lay, n = grid(rows, cols), rows * cols
    rng = np.random.default_rng(7)
    pairs = {tuple(e): float(x) for e, x in zip(lay.edges.tolist(), rng.uniform(1e-3, 1e-2, len(lay.edges)))}

    return Device(
        Depolarize(rng.uniform(1e-4, 1e-3, n), pairs),
        AD(rng.uniform(50e-6, 150e-6, n), rng.uniform(50e-6, 400e-6, n)),
        Readout(rng.uniform(0.005, 0.02, n), rng.uniform(0.01, 0.03, n)),
        name="test.lattice",
        layout=lay,
        times={"1q": 30e-9, "2q": 100e-9, "M": 1e-6},
        habits={"reset": False},
        source="a stand-in chip of the tests",
        date="2026-11-14",
    )
