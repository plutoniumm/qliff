"""
Helpers the sampler tests of more than one order share: shots on either path with their truth, a shot's mechanisms as rows, the round-6 device with every piece on, two samples' law side by side.
"""

from __future__ import annotations

import functools
import math
import warnings

import numpy as np

from qliff import Circuit, Shots, _abi, _core, _sample
from qliff._util import intp
from qliff.codes import surface
from qliff.noise import (
    AD,
    ZZ,
    Clock,
    Coupler,
    Crosstalk,
    Depolarize,
    Detune,
    Drift,
    Leakage,
    Level,
    Loss,
    Noise,
    Off,
    Pauli,
    Readout,
    Reset,
)
from qliff.shots import Truth

from ._kit import pairs

PATHS = ("frame", "shot")
EXP = surface(3).memory(2)


def check(basis, rounds=3, excited=False):
    """
    Three qubits, `rounds` rounds of one weight-two check: qubit 1 reads the parity of
    qubits 0 and 2 in `basis` (the target of two CX in Z, their control in X) and is
    reset. A detector per round against the last, then the data read in `basis`.
    `excited` starts the data in the basis' |1> state, so every gate can leak.
    Without noise every detector and the observable are quiet.
    """
    c = Circuit(3)
    if excited:
        c.X(0, 2)
    if basis == "X":
        c.H(0, 2)
    for r in range(rounds):
        if basis == "X":
            c.H(1).CX(1, 0).CX(1, 2).H(1)
        else:
            c.CX(0, 1).CX(2, 1)
        c.MR(1).detector(*((-1, -2) if r else (-1,))).tick()
    if basis == "X":
        c.H(0, 2)

    return c.M(0, 2).detector(-1, -2, -3).observable(0, -1, -2)


def repeater(hops):
    n = 2 * hops
    c = Circuit(n)
    for i in range(0, n, 2):
        c.H(i).CX(i, i + 1)
    for i in range(1, n - 1, 2):
        c.CX(i, i + 1).H(i).M(i, i + 1)
        c.Z(n - 1, when=-2).X(n - 1, when=-1)

    return c


def bits(raw, program, shots, names=("detectors", "observables")):
    size = {
        "records": program.n_records,
        "detectors": program.n_detectors,
        "observables": program.n_observables,
    }

    return np.concatenate(
        [_abi.unpack(_abi.table(raw[k], shots, size[k]), size[k]) for k in names],
        axis=1,
    )


def sample(circuit, shots: int, seed: int, path: str, **want) -> Shots:
    """
    `shots` shots with their truth: "frame" is `Circuit.sample` (the frame sampler where the
    program allows it), "shot" the per-shot sampler on every shot of the same program (given
    the shot clock's states as `Circuit.sample` draws them).
    """
    if path == "frame":
        return circuit.sample(shots, seed=seed, truth=True, **want)

    program = circuit.program()
    given = _sample._given(_sample._clock(circuit, shots, seed))
    raw = _core.shot_sample(
        program,
        shots,
        seed,
        records=True,
        detectors=True,
        observables=True,
        truth=True,
        **given,
    )
    t = Truth._from_raw(raw["truth"], shots, program.n_marks, program.n_qubits, program.n_chains)

    return Shots._from_raw(circuit, raw, shots, truth=t)


def every_shot(circuit, shots: int, seed: int) -> Shots:
    """
    `shots` of the per-shot sampler on every shot, records too, no truth.
    """
    program = circuit.program()
    given = _sample._given(_sample._clock(circuit, shots, seed + 1))
    raw = _core.shot_sample(program, shots, seed, records=True, detectors=True, observables=True, **given)

    return Shots._from_raw(circuit, raw, shots)


def table(s: Shots) -> np.ndarray:
    parts = [s.records, s.detectors, s.observables] + ([s.lost] if "lost" in s._packed else [])

    return np.hstack(parts)


def xor(ptr, ids, matrix) -> np.ndarray:
    out = np.zeros((len(ptr) - 1, len(matrix)), np.int64)
    np.add.at(
        out,
        np.repeat(np.arange(len(ptr) - 1), intp(np.diff(ptr))),
        matrix.T[ids].astype(np.int64),
    )

    return (out % 2).astype(np.uint8)


def quiet(f, *args, **kwargs):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)

        return f(*args, **kwargs)


def couplers(c) -> list:
    return list(dict.fromkeys(tuple(sorted(p)) for p in pairs(c)))


@functools.cache
def dead_and_flaky() -> tuple:
    """
    Two couplers of the memory (the same in both bases): one whose gates never happen and that
    still leaves both observables fixed (a dead gate on a logical's support makes it a coin, and
    no map can hold that), and another that fails now and then.
    """
    found = couplers(EXP["Z"])

    assert found == couplers(EXP["X"]), f"the bases' circuits have other couplers: {found}"
    fixed = lambda pair: all(
        not EXP[b].noise(Off(1.0).on(pair)).sample(64, seed=0).observables.any() for b in "XZ"
    )  # noqa: E731
    dead = next(pair for pair in found if fixed(pair))

    return dead, next(pair for pair in found[3:] if set(pair).isdisjoint(dead))


def device(c, s: float = 1.0) -> Noise:
    """
    Every noise piece on at once, at rates where the memory's detectors fire a few percent of
    the time. All of it has weights >= 0 (T2 <= T1 on every qubit, loss by state as
    `exact=False`), so neither sampler signs a shot; the hidden levels name pieces that are not
    leak rates, so the leaky split runs (a level on a leak rate puts every shot on the per-shot
    path: `_split`). `s` scales every fault's probability at first order (times by 1 / s, angles
    by sqrt(s)); the levels, the drift and the dead gate stay.
    """
    dead, flaky = dead_and_flaky()
    r = math.sqrt(s)

    return (
        Depolarize(2e-3 * s)
        + AD(60e-6 / s, 30e-6 / s)
        + Readout(
            0.01 * s,
            0.02 * s,
            decay=0.004 * s,
            excite=0.002 * s,
            seen=0.5,
            cross1=0.01 * s,
            cross0=0.002 * s,
            line=np.arange(c.num_qubits) % 2,
        )
        + Reset(0.005 * s, 0.02 * s)
        + Pauli(x=0.01 * s).at("start")
        + Leakage(1e-3 * s, hop=0.3, onward=0.0, start=1e-3 * s, read1=0.7, seep=0.05)
        + Coupler(0.02, 1e-6, zz=0.05 * s)
        + Loss(2e-4 * s, one=5e-4 * s, false_flag=1e-3 * s, missed=0.1, exact=False)
        + Crosstalk(3e-3 * s)
        + Drift(0.5, of="depolarize")
        + Clock((1.5, 0.5), order=(0, 1), of="crosstalk")
        + Level((1.0, 4.0), start=(0.9, 0.1), memory=2e-6, of="depolarize")
        + Off(1.0).on(dead)
        + Off(0.05 * s).on(flaky)
        + ZZ(4e4 * r)
        + Detune(5e4 * r, shared=True)
    )


def law(t: np.ndarray, w=None) -> tuple:
    t = t.astype(np.float64)
    w = np.ones(len(t)) if w is None else np.asarray(w, np.float64)
    with np.errstate(all="ignore"):  # Accelerate's spurious FP flags on 0/1 products
        m1, m2 = (w[:, None] * t).T @ t / len(t), (w[:, None] ** 2 * t).T @ t / len(t)

    return m1, m2 - m1 * m1


def worst(a, b, wa=None, wb=None) -> tuple:
    """
    The largest gap in standard errors between two samples' weighted column and pair means -> (z, (i, j)).
    """
    (ma, va), (mb, vb) = law(a, wa), law(b, wb)
    z = np.abs(ma - mb) / (np.sqrt(va / len(a) + vb / len(b)) + 1e-12)
    i, j = np.unravel_index(int(z.argmax()), z.shape) if z.size else (0, 0)

    return float(z.max(initial=0.0)), (int(i), int(j))
