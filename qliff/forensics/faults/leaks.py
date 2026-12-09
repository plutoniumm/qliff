"""
The leaks of a circuit as faults (`leaks`): each way into leakage that its `Leakage` pieces place is one fault. Against
the circuit it should have run, a leak is a random Pauli where the qubit leaks, another where it comes back, the frame
carried through its skipped gates in between, and a coin on each record it makes while out.
"""

from __future__ import annotations

import bisect
from typing import NamedTuple

import numpy as np

from ... import _abi
from ..._abi import NONE
from ...pauli import PauliString
from ...simulator import GATE_OPCODE, Simulator

_K_GATE, _K_MEAS, _K_NOISE, _K_LEAK = 0, 1, 2, 4
_M, _MR, _R = 0, 1, 2
_ANY = 3  # ways 0..3 are leakage (qliff_core LEAK_*), 4 and up are loss
_NAME: dict = {}
for _n, _c in GATE_OPCODE.items():
    _NAME.setdefault(_c, _n)
SHOTS = 32
# paths below this chance (made only by hops) are left out of a leak's reach
CUT = 1e-6


class Leaks(NamedTuple):
    """
    The leaks of a noisy circuit as faults, one entry per way into leakage that can happen. `leaks` returns one, and a
    flip row has one bit per detector, then one bit per observable.

    **Example**

    ```python run
    from qliff.codes import repetition
    from qliff.forensics.faults import leaks
    from qliff.noise import Depolarize, Leakage

    memory = repetition(3).memory(2).noise(Depolarize(1e-3) + Leakage(1e-3, blind=1e-3))
    found = leaks(memory["X"], seed=1)
    print(len(found.p), found.reach[0].shape, found.draws.shape)
    ```
    """

    p: np.ndarray
    """`np.ndarray` (n,) of float: each leak's chance."""
    places: list
    """`list[dict]`: where each leak begins: the `row`, `gate`, `qubits`, and `tick` of its op, and the `qubit` that leaks."""
    reach: list
    """`list[np.ndarray]`: per leak, a basis of what it can flip, as rows (r, detectors + observables) of 0 and 1."""
    draws: np.ndarray
    """`np.ndarray` (n, shots, detectors + observables) of 0 and 1: draws of what each leak flips."""


def _get(arrays, key, dtype, shape=(-1,)):
    return _abi.from_bytes(bytes(arrays[key]), dtype, shape)


def _peek(sim, n, paulis) -> int:
    s = ["I"] * n
    for q, c in paulis:
        s[q] = c

    return sim.peek(PauliString.parse("".join(s)))


def _ways(circuit):
    """
    The ways into leakage of `circuit` that can happen: (stream rows, p, leaking qubit, class, how,
    places), the program's ops, and the stream rows of its gates and measurements. None when there is none.
    """
    arrays = circuit.program().arrays()
    ops = _get(arrays, "ops", "u4", (-1, 4))
    kind, code = ops[:, 0] & 0xFF, (ops[:, 0] >> 8) & 0xFF
    way = np.flatnonzero((kind == _K_LEAK) & (code <= _ANY))
    if not len(way):
        return None

    n = circuit.num_qubits
    rate = _get(arrays, "leak_rate", "f4").astype(np.float64)[ops[way, 3]]
    sim, cond, at = Simulator(n), np.ones(len(way)), dict(zip(way.tolist(), range(len(way))))
    # P(|11>) from one noiseless run: average several if random outcomes change it
    for i, (k, c, a, b) in enumerate(zip(kind.tolist(), code.tolist(), ops[:, 1].tolist(), ops[:, 2].tolist())):
        if k == _K_GATE:
            sim._gate(_NAME[c], a) if b == NONE else sim._gate(_NAME[c], a, b)
        elif k == _K_MEAS:
            sim._reset(a) if c == _R else sim._read(a, c == _MR)
        elif i in at and c <= 1:  # the pair in |11>: E_b is X_b on a CX target (the core's H frame)
            j = i + 1 + int(np.argmax(kind[i + 1 :] == _K_GATE))
            e = "X" if _NAME[int(code[j])] in ("CX", "CNOT") else "Z"
            za, eb, both = _peek(sim, n, [(a, "Z")]), _peek(sim, n, [(b, e)]), _peek(sim, n, [(a, "Z"), (b, e)])
            cond[at[i]] = (1 - za - eb + both) / 4
        elif i in at and c == 2:
            cond[at[i]] = (1 - _peek(sim, n, [(a, "Z")])) / 2
    p = rate * cond
    keep = p > 1e-15
    way, p = way[keep], p[keep]
    how = code[way]
    q = np.where(how == 0, ops[way, 2], ops[way, 1]).astype(np.int64)
    names = [name for name, _t, _a in circuit.instructions]
    tick = np.cumsum([name == "TICK" for name in names]).tolist()
    rows = circuit.sites.op_instr
    places = []
    for i, x in zip(way.tolist(), q.tolist()):
        r, b = int(rows[i]), int(ops[i, 2])
        qubits = (int(ops[i, 1]),) if b == NONE else (int(ops[i, 1]), b)
        places.append(dict(row=None if r < 0 else r, gate=None if r < 0 else names[r], qubits=qubits,
                           tick=tick[r] if r >= 0 else (tick[-1] if tick else 0), qubit=x))  # fmt: skip
    circ = np.flatnonzero((kind == _K_GATE) | (kind == _K_MEAS))

    return (way, p, q, (ops[way, 0] >> 16) & 0xFF, how, places), ops, arrays, circ


def _signatures(circuit, nbits):
    """
    What one Pauli after each gate (and a flip of each record) flips: (signatures (k, nbits), key
    (op ordinal, qubit, "X" / "Z" / "M") -> its row).
    """
    from ...noise import Depolarize, Readout
    from .distance import _where

    aux = circuit.bare().noise(Depolarize(0.1) + Readout(0.1))
    dem = aux.dem()
    h, _p, obs = dem.check_matrix()
    sig = np.concatenate([h.T, obs.T], axis=1).astype(np.uint8)
    ops = _get(aux.program().arrays(), "ops", "u4", (-1, 4))
    kind = ops[:, 0] & 0xFF
    circ = np.flatnonzero((kind == _K_GATE) | (kind == _K_MEAS))
    key = {}
    for m, faults in enumerate(_where(aux, with_op=True)):
        for f in faults:
            if f["piece"] == "readout":
                key[(int(np.searchsorted(circ, f["op"])), f["qubits"][0], "M")] = m
                continue
            t = f["fault"].split()
            if len(t) == 1 and t[0][0] in "XZ":
                key[(int(np.searchsorted(circ, f["op"])) - 1, int(t[0][1:]), t[0][0])] = m

    return sig, key


def leaks(circuit, *, shots: int = SHOTS, seed: int = 0) -> Leaks | None:
    """
    List the leaks of a noisy circuit as faults: their chance, where they begin, and what they flip. Each way into
    leakage that a `Leakage` piece places is one leak, and what it can flip spans every lifetime it can have.

    **Parameters**

    - `circuit` (Circuit): a circuit with noise attached.
    - `shots` (int, default 32): the draws of what each leak flips.
    - `seed` (int, default 0): the seed of those draws.

    **Returns**

    `Leaks` or None: None when the circuit has no leakage.

    **Example**

    ```python run
    from qliff.codes import repetition
    from qliff.forensics.faults import leaks
    from qliff.noise import Depolarize, Leakage

    memory = repetition(3).memory(2).noise(Depolarize(1e-3) + Leakage(1e-3, blind=1e-3))
    for basis, circuit in memory.items():
        found = leaks(circuit, seed=1)
        print(basis, len(found.p), found.places[0])
    ```
    """
    found = _ways(circuit)
    if found is None:
        return None

    (way, p, q0, cls0, how, places), ops, arrays, circ = found
    dem = circuit.dem()
    nd = dem.num_detectors
    nbits = nd + dem.num_observables
    sig, key = _signatures(circuit, nbits)
    n = circuit.num_qubits
    rules = _get(arrays, "leak_q", "f8", (-1, n, 3))
    ncls = len(rules)
    seep, clear = rules[:, :, 0], rules[:, :, 2]
    hop, mclear = (
        _get(arrays, k, "f8").reshape(ncls, n) if len(arrays.get(k, b"")) else np.zeros((ncls, n))
        for k in ("leak_hop", "leak_mclear")
    )
    hop_to = (
        _get(arrays, "leak_hop_to", "u4").astype(np.int64) if len(arrays.get("leak_hop_to", b"")) else np.arange(ncls)
    )
    co = ops[circ]
    ck, cc, ca, cb = (
        (co[:, 0] & 0xFF).tolist(),
        ((co[:, 0] >> 8) & 0xFF).tolist(),
        co[:, 1].tolist(),
        co[:, 2].tolist(),
    )
    gate = [_NAME.get(c) if k == _K_GATE else None for k, c in zip(ck, cc)]
    gates = [[] for _ in range(n)]
    for j in range(len(co)):
        if ck[j] == _K_GATE:
            gates[ca[j]].append(j)
            if cb[j] != NONE:
                gates[cb[j]].append(j)

    def before(j, x):
        i = bisect.bisect_left(gates[x], j)

        return gates[x][i - 1] if i else -1

    def vec(*keys):
        v = np.zeros(nbits, np.uint8)
        for k in keys:
            if k in key:
                v ^= sig[key[k]]

        return v

    def own(j, x):
        if j < 0 or ck[j] == _K_MEAS and cc[j] != _M:
            return []

        if ck[j] == _K_GATE:
            return [vec((j, x, "X")), vec((j, x, "Z"))]

        g = before(j, x)

        return [vec((g, x, "X"), (j, x, "M")), vec((g, x, "Z"))]

    def span(j, x, first):
        out = own(j, x)
        if ck[j] == _K_MEAS and cc[j] != _R:
            out.append(vec((j, x, "M")))
        elif ck[j] == _K_GATE and cb[j] != NONE:
            y = cb[j] if x == ca[j] else ca[j]
            cx = gate[j] in ("CX", "CNOT")
            if first or not (cx or gate[j] == "CZ"):
                out += [vec((j, y, "X")), vec((j, y, "Z"))]
            else:
                out.append(vec((j, y, "X" if cx and y == cb[j] else "Z")))

        return out

    # a partner's kick (phi, spread) is in the reach but not in the draws
    rng = np.random.default_rng(seed)
    starts = np.searchsorted(circ, way)
    reach, draws = [], np.zeros((len(way), shots, nbits), dtype=np.uint8)
    every = np.arange(shots)

    def put(out, sel, vs, w):
        if len(sel) and len(vs):
            coins = (rng.random((len(sel), len(vs))) < w).astype(np.uint8)
            out[sel] ^= ((coins @ np.array(vs)) & 1).astype(np.uint8)

    for L in range(len(way)):
        q, c, pair = int(q0[L]), int(cls0[L]), how[L] <= 1
        j = int(starts[L])
        while j < len(co) and q not in (ca[j], cb[j]):
            j += 1
        out = draws[L]
        if j < len(co) and pair:
            y, cx = (cb[j] if q == ca[j] else ca[j]), gate[j] in ("CX", "CNOT")
            o = own(j, q)
            if cx and q == cb[j]:
                put(out, every, o, 0.5)
            else:
                put(out, every, o[:1], 1.0)
                put(out, every, o[1:], 0.5)
            fall = "Z" if cx and y == cb[j] else "X"
            put(out, every, [vec((j, y, fall))], 1.0)
            put(out, every, [vec((j, y, "X" if fall == "Z" else "Z"))], 0.5)
        elif j < len(co) and how[L] == 2:
            put(out, every, own(j, q), 0.5)
            j += 1
        elif j < len(co):
            put(out, every, own(before(j, q), q), 0.5)
        mass = np.zeros((ncls, n))
        mass[c, q] = 1.0
        cur, cl, alive = np.full(shots, q), np.full(shots, c), np.ones(shots, bool)
        seen, first, live = [], pair, {q}
        for j in range(j, len(co)):
            a, b = ca[j], cb[j]
            xs = [x for x in (a, b) if x in live]
            if not xs:
                continue
            sels = []
            for x in xs:
                if mass[:, x].sum() > CUT:
                    seen += span(j, x, first)
                sels.append((x, np.flatnonzero(alive & (cur == x))))
            if ck[j] == _K_GATE and b != NONE:
                if not first:
                    for x, sel in sels:
                        y = b if x == a else a
                        moved = mass[:, x] * hop[:, x] / 2
                        mass[:, x] -= moved
                        np.add.at(mass[:, y], hop_to, moved)
                        go = sel[rng.random(len(sel)) < hop[cl[sel], x] / 2]
                        put(out, go, own(j, x) + own(j, y), 0.5)
                        cur[go], cl[go] = y, hop_to[cl[go]]
                mass[:, [a, b]] *= 1 - seep[:, [a, b]]
                sel = np.concatenate([s for _x, s in sels])
                back = sel[rng.random(len(sel)) < seep[cl[sel], cur[sel]]]
                alive[back] = False
                for x in (a, b):
                    put(out, back[cur[back] == x], own(j, x), 0.5)
            elif ck[j] == _K_MEAS:
                sel = sels[0][1]
                if cc[j] != _R:
                    put(out, sel, [vec((j, a, "M"))], 0.5)
                gone = mclear if cc[j] == _M else clear
                mass[:, a] *= 1 - gone[:, a]
                back = sel[rng.random(len(sel)) < gone[cl[sel], a]]
                alive[back] = False
                put(out, back, own(j, a), 0.5)
            first = False
            live = set(np.flatnonzero(mass.sum(axis=0) > CUT).tolist()) | set(cur[alive].tolist())
            if not live:
                break
        reach.append(_basis(np.array(seen, dtype=np.uint8).reshape(-1, nbits)))

    return Leaks(p, places, reach, draws)


def _basis(rows: np.ndarray) -> np.ndarray:
    nbits = rows.shape[1] if rows.ndim == 2 else 0
    basis: dict = {}
    for r in rows:
        v = int.from_bytes(np.packbits(r, bitorder="little").tobytes(), "little")
        while v:
            top = v.bit_length() - 1
            if top not in basis:
                basis[top] = v
                break
            v ^= basis[top]
    nbytes = (nbits + 7) // 8
    out = [
        np.unpackbits(np.frombuffer(v.to_bytes(nbytes, "little"), np.uint8), bitorder="little")[:nbits]
        for v in basis.values()
    ]

    return np.array(out, dtype=np.uint8).reshape(len(out), nbits)
