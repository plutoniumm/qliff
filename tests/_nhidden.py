"""
Helpers of the hidden-chain noise tests (algo and stats): the probe circuit, its fault, a line chip, the compiled tables and their sites.
"""

from __future__ import annotations

import numpy as np

from qliff import Circuit, _abi
from qliff.noise import Pauli
from qliff.noise.base import Layout, Noise

WAIT = 1.0
FAULT = {"X": "Z", "Z": "X"}
SHAPES = {
    "exp": lambda x: np.exp(-x),
    "gauss": lambda x: np.exp(-x * x / 2),
    "step": lambda x: (x <= 1) * 1.0,
    "power": lambda x: (1 + x) ** -2.0,
    "tent": lambda x: np.clip(1 - x / 3, 0, 1),
}


def probe(basis, n, rounds, slow=False):
    """
    `n` qubits prepared, left alone and read in `basis`, round after round, with one
    tick (a wait of WAIT) inside every round: detector t * n + q is 1 iff qubit q was
    flipped in round t. `rounds`: per round, the qubits that take the gate `fault`
    lands after. `slow`: a conditioned Clifford on a spare qubit, never applied, sends
    the program to the per-shot path.
    """
    c = Circuit(n + slow)
    if slow:
        c.M(n).H(n, when=-1)
    qs = range(n)
    for hooked in rounds:
        c.R(*qs)
        if basis == "X":
            c.H(*qs)
        if hooked:
            getattr(c, basis)(*hooked)
        c.tick(WAIT)
        if basis == "X":
            c.H(*qs)
        c.M(*qs)
        for q in qs:
            c.detector(q - n)

    return c


def fault(basis, p):
    return Pauli(**{FAULT[basis]: p}).after(basis)


def line(noise, n, spare=0, pitch=1.0):
    out = Noise() + noise
    xy = [(pitch * q, 0.0) for q in range(n)] + [(1e9, float(q)) for q in range(spare)]
    out.layout = Layout(n + spare, [(q, q + 1) for q in range(n - 1)], xy)

    return out


def falloff(shape, distance, reach, cutoff):
    f = SHAPES[shape](np.asarray(distance, dtype=np.float64) / reach)

    return np.where(f >= cutoff, f, 0.0)


def given(shape):
    return SHAPES[shape] if shape == "tent" else shape


def arrays(circuit):
    raw = circuit.program().arrays()
    kinds = {
        "ops": ("u4", (-1, 4)),
        "mod_fire": ("u4", (-1, 2)),
    }
    kinds.update({k: ("f8",) for k in ("spec_level", "spec_init", "mats", "mod_gain")})
    kinds["branch_w"] = ("f4",)  # the error table's rates: f32
    kinds.update({k: ("u4",) for k in ("table_ptr", "chain_spec", "site_mod", "mod_ptr", "mod_chain")})

    return {k: _abi.from_bytes(bytes(raw[k]), *kind) for k, kind in kinds.items()}


def sites(a):
    out = []
    for i, (_kind, qa, qb, table) in enumerate(a["ops"][(a["ops"][:, 0] & 0xFF) == 2].tolist()):
        m = int(a["site_mod"][i]) - 1 if len(a["site_mod"]) else -1
        near = slice(int(a["mod_ptr"][m]), int(a["mod_ptr"][m + 1])) if m >= 0 else slice(0)
        fire = tuple(a["mod_fire"][m].tolist()) if m >= 0 and len(a["mod_fire"]) else None
        w = float(a["branch_w"][a["table_ptr"][table] : a["table_ptr"][table + 1]].sum())
        out.append(
            (
                qa,
                qb,
                w,
                dict(zip(a["mod_chain"][near].tolist(), a["mod_gain"][near].tolist())),
                fire,
            )
        )

    return out


def laid(piece, layout=Layout(4, [(0, 1), (1, 2), (2, 3)])):
    noise = piece if isinstance(piece, Noise) else Noise(piece)
    noise.layout = layout

    return noise


def read(c, *qubits):
    c.M(*qubits)
    for k in range(len(qubits)):
        c.detector(k - len(qubits))

    return c
