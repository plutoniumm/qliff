"""
Moves after Rodatz, Poor, Kissinger (2506.17181) and Rüsch, Kissinger, Rodatz (2510.08477): circuits one step from a
given one with the same ideal map and, when proven, the same faults weight for weight (their fault equivalence).
"""

from __future__ import annotations

import heapq

from ... import _core
from ...circuit import Circuit
from ...simulator import GATE_OPCODE, GATES_2
from .resynth import _bytes

_READ = {"R": 9, "M": 10, "MR": 11}


def _atoms(circuit) -> list:
    out = []
    for i, (name, t, arg) in enumerate(circuit.instructions):
        if name in GATES_2:
            out += [(i, name, p, arg) for p in zip(t[::2], t[1::2])]
        elif name in GATE_OPCODE or name in _READ:
            out += [(i, name, (q,), arg) for q in t]
        else:
            out.append((i, name, tuple(t), arg))

    return out


def _runs(line, atoms):
    run = []
    for k in line:
        name = atoms[k][1]
        if name == "R":
            if run:
                yield run
            run = [k]
        elif name in ("M", "MR"):
            yield run + [k]
            run = [k] if name == "MR" else []
        else:
            run.append(k)
    if run:
        yield run


def moves(circuit, faults: str = "gate", proven: bool = True):
    """
    List each circuit one move from a circuit: two adjacent commuting gates on a qubit swapped. With `proven`, a move
    counts only where the qubit's run from reset to read keeps its faults one for one, which makes the whole circuit
    fault equivalent (arXiv:2506.17181 Def 3.1 and Prop 3.12).

    **Parameters**

    - `circuit` (Circuit): the circuit. Its noise is kept on each new circuit.
    - `faults` (str, default "gate"): the faults a proof keeps: "gate" (any Pauli after a two-qubit gate, as
      circuit noise has) or "wire" (one qubit's flips, the edge-flip noise of the paper).
    - `proven` (bool, default True): keep only the moves that keep the faults. False gives every commuting swap.

    **Returns**

    An iterator of `(str, Circuit)`: what the move does, as "CX (0, 1) after CX (0, 2)", and the new circuit.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.forensics.rewrite import moves

    c = Circuit(4).R(0, 1, 2, 3).H(0).CX(0, 1).CX(0, 2).CX(0, 3).M(0, 1, 2, 3)
    for faults in ("gate", "wire"):
        print(faults, [what for what, _new in moves(c, faults)])
    print("any", [what for what, _new in moves(c, proven=False)])
    ```
    """
    # swaps only: the rules that add or drop spiders (Fuse-4fe, Fuse-nfe, Props 6.9-6.10) need ZX circuit extraction
    atoms, lines = _atoms(circuit), {}
    for k, (_, name, qs, _) in enumerate(atoms):
        for q in qs if name != "TICK" else ():
            lines.setdefault(q, []).append(k)
    where = {q: {k: j for j, k in enumerate(line)} for q, line in lines.items()}
    for q, line in lines.items():
        for run in _runs(line, atoms):
            head = [run[0]] if atoms[run[0]][1] in ("R", "MR") else []
            tail = [run[-1]] if atoms[run[-1]][1] in ("M", "MR") and run[-1] not in head else []
            inner = run[len(head) : len(run) - len(tail)]
            if any(atoms[k][1] not in GATE_OPCODE or atoms[k][3] is not None for k in inner):
                continue
            local = {q: 0}
            for k in inner:
                for p in atoms[k][2]:
                    local.setdefault(p, len(local))
            if any(_gap(where[p], [k for k in inner if p in atoms[k][2]]) for p in local if p != q):
                continue
            rows = (
                [(9, 0, 0)] * bool(head)
                + [_row(atoms[k], local) for k in inner]
                + [(_READ[atoms[k][1]], 0, 0) for k in tail]
            )
            for j in range(len(inner) - 1):
                k1, k2 = inner[j], inner[j + 1]
                g1, g2 = _row(atoms[k1], local), _row(atoms[k2], local)
                if atoms[k1][1:3] == atoms[k2][1:3] or not _core.clifford_same(
                    _bytes([g1, g2]), _bytes([g2, g1]), len(local)
                ):
                    continue
                at = len(head) + j
                swapped = rows[:at] + [g2, g1] + rows[at + 2 :]
                if proven and not _core.fault_same(_bytes(rows), _bytes(swapped), len(local), faults == "gate"):
                    continue
                new = _reorder(circuit, atoms, k1, k2)
                if new is not None:
                    yield f"{atoms[k1][1]} {atoms[k1][2]} after {atoms[k2][1]} {atoms[k2][2]}", new


def _gap(pos: dict, ks: list) -> bool:
    idx = sorted(pos[k] for k in ks)

    return idx[-1] - idx[0] != len(idx) - 1


def _row(atom, local) -> tuple:
    _, name, qs, _ = atom

    return (GATE_OPCODE[name], local[qs[0]], local[qs[-1]])


def _reorder(circuit, atoms, k1: int, k2: int):
    chains, reads, ticks = {}, [], []
    for k, (i, name, qs, arg) in enumerate(atoms):
        if name == "TICK":
            ticks.append(k)
            continue
        for q in qs:
            chains.setdefault(q, []).append(k)
        if name in ("M", "MR"):
            reads.append(k)
    preds = [[] for _ in atoms]
    for line in [*chains.values(), reads]:
        line = [k2 if k == k1 else k1 if k == k2 else k for k in line] if k1 in line and k2 in line else line
        for u, v in zip(line, line[1:]):
            preds[v].append(u)
    for k, (i, name, qs, arg) in enumerate(atoms):
        if name in GATE_OPCODE and arg is not None:
            preds[k].append(reads[arg])
    slot = [a[0] for a in atoms]
    for t in ticks:
        before = {line[-1] for line in ([k for k in c if k < t] for c in chains.values()) if line}
        preds[t] += sorted(before)
        for c in chains.values():
            after = [k for k in c if k > t]
            if after:
                preds[after[0]].append(t)
    succs, deg = [[] for _ in atoms], [len(p) for p in preds]
    for v, ps in enumerate(preds):
        for u in ps:
            succs[u].append(v)
    prio = list(range(len(atoms)))
    prio[k1], prio[k2] = prio[k2], prio[k1]
    heap, when, order = [(prio[k], k) for k in range(len(atoms)) if not deg[k]], [0] * len(atoms), []
    heapq.heapify(heap)
    while heap:
        _, u = heapq.heappop(heap)
        when[u] = max([slot[u]] + [when[p] + (slot[p] != slot[u] or p in (k1, k2) and u in (k1, k2)) for p in preds[u]])
        order.append(u)
        for v in succs[u]:
            deg[v] -= 1
            if not deg[v]:
                heapq.heappush(heap, (prio[v], v))
    if len(order) < len(atoms):
        return None

    rank = {k: j for j, k in enumerate(order)}
    order.sort(key=lambda k: (when[k], rank[k]))
    ins, last = [], None
    for k in order:
        _, name, qs, arg = atoms[k]
        if ins and ins[-1][0] == name and ins[-1][2] == arg and name in GATE_OPCODE | _READ.keys() and last == when[k]:
            ins[-1][1].extend(qs)
        else:
            ins.append((name, list(qs), arg))
        last = when[k]
    out = Circuit(circuit.num_qubits)
    for name, qs, arg in ins:
        out.append(name, qs, arg)
    out.detectors, out.detector_coords, out.observables = (
        list(circuit.detectors),
        list(circuit.detector_coords),
        list(circuit.observables),
    )
    for x in circuit.noises:
        out = out.noise(x)

    return out
