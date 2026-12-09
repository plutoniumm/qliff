"""
Pauli propagation through a compiled circuit, for the coherent decoder, which needs the `reads` and `hits` the DEM
builder does not keep. It reads the compiled `Program` op stream (`flatten`), so an attached piece and a channel
instruction are one thing.
"""

from __future__ import annotations

import numpy as np

from .. import _abi
from .._abi import NONE
from .._util import Check
from ..circuit import Circuit
from ..simulator import CLIFFORD_OPS, GATE_OPCODE

# Pauli -> (k, x, z) of i^k X^x Z^z
_PAULI = {
    "X": (0, 1, 0),
    "Y": (1, 1, 1),
    "Z": (0, 0, 1),
}
# 1-qubit gate -> i-power it adds per X and per Z (an odd X power, S or S_DAG, is X -> iXZ)
_PHASE1 = {
    "S": (1, 0),
    "S_DAG": (3, 0),
    "X": (0, 2),
    "Y": (2, 2),
    "Z": (2, 0),
}
_GATES_2 = ("CX", "CZ", "SWAP")
_MEAS = ("M", "MR", "R")
NAME = {code: name for name, code in GATE_OPCODE.items() if name != "CNOT"}

# noiseless shots per determinism check: a random parity passes with probability 2^(1 - shots)
_SHOTS = 64


def flatten(circuit: Circuit):
    """
    (ops, noise, arrays). `ops[i]` = (name, targets, conditioned) in time order, name a
    gate, "M", "MR", "R", or "N" for a noise site. `noise[s]` = (index in ops, table
    id, qubits) of site ordinal s. `arrays` are the program's arrays by name.
    """
    arrays = {k: bytes(v) for k, v in circuit.program().arrays().items()}
    rows = _abi.from_bytes(arrays["ops"], np.uint32, (-1, 4)).tolist()
    ops, noise = [], []
    for head, a, b, c in rows:
        kind, code = head & 0xFF, head >> 8 & 0xFF
        if kind == 0:  # K_GATE
            ops.append((NAME[code], (a,) if b == NONE else (a, b), c != 0))
        elif kind == 1:  # K_MEAS
            ops.append((_MEAS[code], (a,), False))
        elif kind == 2:  # K_NOISE
            qubits = (a,) if b == NONE else (a, b)
            noise.append((len(ops), c, qubits))
            ops.append(("N", qubits, False))

    return ops, noise, arrays


def _scan(ops: list, n: int) -> tuple[list[int], list[int], list[int]]:
    """
    (measurements before each op, each qubit's last measurement if nothing touches it
    after or -1, the qubit of each record).
    """
    before = []
    measured: list[int] = []
    touch = [-1] * n
    last = [-1] * n

    for i, (name, targets, _cond) in enumerate(ops):
        before.append(len(measured))
        if name == "N":
            continue

        for q in targets:
            touch[q] = i
            if name in ("M", "MR"):
                last[q] = i
                measured.append(q)

    terminal = [m if m == t else -1 for m, t in zip(last, touch)]

    return before, terminal, measured


def propagate(
    ops: list,
    n: int,
    loc: int,
    word: list,
    midx: int,
    terminal: list[int],
    zsites: dict,
) -> tuple[frozenset, frozenset, int, tuple, bool]:
    """
    Push Pauli word `word` ([(gate, (qubit,))]), injected at op `loc` after `midx`
    measurements, to the end as i^k X^x Z^z. Returns (flips, reads, k, hits,
    supported): the records its X part flips, the records its Z part is read on (at MR,
    or a qubit's `terminal` M), the later (op, qubit) pairs in `zsites` it carries an X
    over, and False if it outlives a reset or the circuit.
    """
    x = [0] * n
    z = [0] * n
    k = 0
    for gate, qubits in word:
        Check.one_of(gate, "fault branch gate", _PAULI)
        q = qubits[0]
        dk, dx, dz = _PAULI[gate]
        k += dk + 2 * (z[q] & dx)
        x[q] ^= dx
        z[q] ^= dz

    flips: set[int] = set()
    reads: set[int] = set()
    hits: set[tuple[int, int]] = set()
    supported = True

    for i in range(loc, len(ops)):
        name, targets, _cond = ops[i]
        if name == "H":
            for q in targets:
                x[q], z[q] = z[q], x[q]
                k += 2 * (x[q] & z[q])
        elif name in _PHASE1:
            kx, kz = _PHASE1[name]
            for q in targets:
                k += kx * x[q] + kz * z[q]
                z[q] ^= x[q] & kx
        elif name in _GATES_2:
            a, b = targets
            if name == "SWAP":
                x[a], x[b], z[a], z[b] = x[b], x[a], z[b], z[a]
            elif name == "CZ":
                k += 2 * (x[a] & x[b])
                z[a] ^= x[b]
                z[b] ^= x[a]
            else:
                x[b] ^= x[a]
                z[a] ^= z[b]
        elif name in _MEAS:
            q = targets[0]
            if name == "R":
                supported = supported and not (x[q] or z[q])
            else:
                if x[q]:
                    flips.add(midx)
                if z[q] and (name == "MR" or i == terminal[q]):
                    reads.add(midx)
                midx += 1
            if name != "M" or i == terminal[q]:
                x[q] = z[q] = 0
        elif name == "N" and zsites and i != loc:
            hits.update((i, q) for q in zsites.get(i, ()) if x[q])

    supported = supported and not (any(x) or any(z))

    return frozenset(flips), frozenset(reads), k % 4, tuple(sorted(hits)), supported


def incidence_map(record_sets) -> dict[int, list[int]]:
    out: dict[int, list[int]] = {}
    for i, recs in enumerate(record_sets):
        for m in recs:
            out.setdefault(m, []).append(i)

    return out


def odd_parity(incidence: dict[int, list[int]], flipped) -> frozenset[int]:
    parity: dict[int, int] = {}
    for m in flipped:
        for idx in incidence.get(m, ()):
            parity[idx] = parity.get(idx, 0) ^ 1

    return frozenset(i for i, bit in parity.items() if bit)


def noiseless_records(circuit: Circuit) -> np.ndarray:
    """
    (shots, measurements) records of `circuit` with its noise stripped, kept in `circuit._shared` (the instructions
    alone decide them). A record parity is deterministic iff it is constant down the rows.
    """
    key = ("noiseless records", len(circuit.instructions))
    rows = circuit._shared.get(key)
    if rows is None:
        clean = Circuit(circuit.num_qubits)
        for name, targets, arg in circuit.instructions:
            if name in CLIFFORD_OPS:
                clean.append(name, targets, arg)
        rows = circuit._shared[key] = clean.sample(_SHOTS, seed=0, records=True).records

    return rows


def row_reduce(rows: list[int]) -> list[int]:
    piv: dict[int, int] = {}
    for cur in rows:
        while cur:
            lead = cur.bit_length() - 1
            if lead not in piv:
                piv[lead] = cur
                break
            cur ^= piv[lead]

    return list(piv.values())


def reduce_by(basis: list[int], v: int) -> int:
    piv = {b.bit_length() - 1: b for b in basis}
    while v and v.bit_length() - 1 in piv:
        v ^= piv[v.bit_length() - 1]

    return v
