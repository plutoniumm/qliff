"""
Clifford blocks re-synthesised from their tableaux (`qliff._core.clifford_synth`): greedy for any size, the fewest CNOTs
for a few qubits, and canonical layers by Steiner-Gauss. A block is kept when it has no more two-qubit gates, no qubit
ends later, the noiseless reads keep their law, and the fault distance does not drop.
"""

from __future__ import annotations

import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from itertools import chain
from types import SimpleNamespace

import numpy as np

from ... import _abi, _core
from ...both import Both
from ...circuit import Circuit
from ...codes._algebra import _nullspace, _pack
from ...simulator import GATE_OPCODE, GATES_2
from ...noise import Depolarize, Readout
from ..._util import Check
from ..faults import distance
from ._common import layout_of
from .score import _both, _same_law

_SHOTS = 256
_SPLIT = 8
_HOWS = ("greedy", "exact", "tidy", "layers")
_NAME = {c: g for g, c in GATE_OPCODE.items() if g != "CNOT"}
_TWO = {GATE_OPCODE[g] for g in GATES_2}
_DIAG = {GATE_OPCODE[g] for g in ("Z", "S", "S_DAG")}
_CX, _CZ, _SWAP = GATE_OPCODE["CX"], GATE_OPCODE["CZ"], GATE_OPCODE["SWAP"]


def _blocks(circuit) -> list[range]:
    """
    The maximal runs of unconditioned gates of `circuit` (ticks inside them included), as instruction ranges.
    """
    ins, out, start = circuit.instructions, [], None
    for i, (name, _, arg) in enumerate(chain(ins, [("END", (), None)])):
        if name in GATE_OPCODE and arg is None:
            start = i if start is None else start
        elif name != "TICK" and start is not None:
            stop = i
            while ins[stop - 1][0] == "TICK":
                stop -= 1
            out.append(range(start, stop))
            start = None

    return out


def _local(circuit, block: range) -> tuple[list, list]:
    qubits, rows = {}, []
    for name, t, _ in (circuit.instructions[i] for i in block):
        if name == "TICK":
            continue
        code = GATE_OPCODE[name]
        if name in GATES_2:
            rows += [
                (code, qubits.setdefault(a, len(qubits)), qubits.setdefault(b, len(qubits)))
                for a, b in zip(t[::2], t[1::2])
            ]
        else:
            rows += [(code, k, k) for k in (qubits.setdefault(a, len(qubits)) for a in t)]

    return list(qubits), rows


def _bytes(rows) -> bytes:
    return np.asarray(rows, dtype="<u4").reshape(-1, 3).tobytes()


def _rows(buf: bytes) -> list:
    return [tuple(r) for r in np.frombuffer(buf, dtype="<u4").reshape(-1, 3).tolist()]


def _score(rows) -> tuple[int, int, int]:
    level, two = {}, 0
    for code, a, b in rows:
        qs = (a, b) if code in _TWO else (a,)
        two += (3 if _NAME[code] == "SWAP" else 1) * (code in _TWO)
        top = max(level.get(q, 0) for q in qs) + 1
        level.update(dict.fromkeys(qs, top))

    return two, max(level.values(), default=0), len(rows) - sum(c in _TWO for c, _, _ in rows)


def _layers(qubits, rows) -> list:
    level, layers = {}, []
    for code, a, b in rows:
        qs = (a, b) if code in _TWO else (a,)
        top = max(level.get(q, 0) for q in qs)
        level.update(dict.fromkeys(qs, top + 1))
        layers += [{} for _ in range(top + 1 - len(layers))]
        layers[top].setdefault(_NAME[code], []).extend(qubits[q] for q in qs)

    return [[(name, tuple(t), None) for name, t in layer.items()] for layer in layers]


def _cost(circuit) -> SimpleNamespace:
    """
    Two-qubit gates (a SWAP is three), single-qubit gates and depth (ops on shared qubits, as soon as possible).
    """
    level, two, one = np.zeros(circuit.num_qubits + 1, np.int64), 0, 0
    for name, t, _ in circuit.instructions:
        if name in GATES_2:
            two += (3 if name == "SWAP" else 1) * (len(t) // 2)
            for a, b in zip(t[::2], t[1::2]):
                level[[a, b]] = max(level[a], level[b]) + 1
        elif name in GATE_OPCODE or name in ("M", "MR", "R"):
            one += len(t) * (name in GATE_OPCODE)
            level[list(t)] += 1

    return SimpleNamespace(two=two, one=one, depth=int(level.max()))


def _pairs(circuit) -> set:
    """
    The qubit pairs some two-qubit gate of `circuit` joins, as frozensets.
    """
    return {frozenset(p) for name, t, _ in circuit.instructions if name in GATES_2 for p in zip(t[::2], t[1::2])}


def _diffs(circuit, shots: int = _SHOTS) -> np.ndarray:
    # each read XOR the first spans the law's support
    r = circuit.bare().sample(shots, seed=1).records

    return r ^ r[:1]


def _outside(ideal, noisy, shots: int, seed: int = 1) -> float:
    """
    The share of `noisy`'s shots whose reads fall outside the support of `ideal`'s noiseless law, which is its total
    variation distance from that law under Pauli noise.
    """
    d = _diffs(ideal)
    m = d.shape[1]
    if not m:
        return 0.0

    checks = _abi.unpack(_nullspace(_pack(d), m), m).astype(np.int64)
    r = noisy.sample(shots, seed=seed).records ^ ideal.bare().sample(1, seed=1).records

    return float(((r.astype(np.int64) @ checks.T) % 2).any(axis=1).mean())


def _distance(circuit):
    if not circuit.detectors or not circuit.noisy:
        return None

    d = distance(circuit)

    return None if d is None else d.weight


def _commutes(code, a, b, q) -> bool:
    # diagonal on q in Z, so it commutes with a Z read of q
    return code in _DIAG or code == _CZ or (code == _CX and q == a)


def _phases(circuit, push: bool = True) -> list:
    """
    The ops of `circuit` in order as [(blocks, others)]: each block a connected run of unconditioned gates (`.rows`
    (code, a, b), `.fresh` {qubit: from |0>}) cut only on qubits a read or reset touches, and `others` the instruction
    indices that follow. With `push`, a gate Z-diagonal on a qubit read last goes before that read.
    """
    ins = circuit.instructions
    rows, preds, hi, fresh, at = [], [], [], [], []
    chain, last, base, skip = [], {}, {}, {}
    for i, (name, t, arg) in enumerate(ins):
        if name == "TICK":
            continue
        if name in GATE_OPCODE and arg is None:
            code, two = GATE_OPCODE[name], name in GATES_2
            for a, b in zip(t[::2], t[1::2]) if two else ((q, q) for q in t):
                qs = (a, b) if two else (a,)
                through = {q for q in qs if push and skip.get(q) and _commutes(code, a, b, q)}
                while True:
                    prev = {q: base.get(q) if q in through else last.get(q) for q in qs}
                    h = max((hi[p] for p in prev.values() if p is not None), default=-1)
                    bad = {q for q in through if h >= hi[skip[q][0]]}
                    if not bad:
                        break
                    through -= bad
                k = len(rows)
                rows.append((code, a, b))
                preds.append({p for p in prev.values() if p is not None})
                hi.append(h)
                at.append(None)
                fresh.append(
                    {q: p is None or (at[p] is not None and ins[at[p]][0] in ("R", "MR")) for q, p in prev.items()}
                )
                for q in qs:
                    if q in through:
                        for m in skip[q]:
                            preds[m].add(k)
                        base[q] = k
                    else:
                        last[q] = base[q] = k
                        skip[q] = []
            continue
        k = len(rows)
        rows.append(None)
        preds.append({last[q] for q in t if q in last} | set(chain[-1:]))
        hi.append(len(chain))
        at.append(i)
        fresh.append(None)
        chain.append(k)
        for q in t:
            if name == "M":
                if not skip.get(q):
                    base[q] = last.get(q)
                skip.setdefault(q, []).append(k)
            else:
                skip[q], base[q] = [], k
            last[q] = k
    done, pending, out, j = [False] * len(rows), [k for k in range(len(rows)) if rows[k] is not None], [], 0
    while pending or j < len(chain):
        took, rest, others = [], [], []
        for k in pending:
            if all(done[p] for p in preds[k]):
                done[k] = True
                took.append(k)
            else:
                rest.append(k)
        while j < len(chain) and all(done[p] for p in preds[chain[j]]):
            done[chain[j]] = True
            others.append(at[chain[j]])
            j += 1
        if not took and not others:
            raise RuntimeError(
                "resynth found a cycle in the order of the circuit's ops, which a circuit cannot have. Report the circuit as a qliff bug."
            )
        pending = rest
        blocks = []
        for part in _parts(took, lambda k: rows[k][1:]):
            f = {}
            for k in part:
                for q, v in fresh[k].items():
                    f.setdefault(q, v)
            blocks.append(SimpleNamespace(rows=[rows[k] for k in part], fresh=f))
        out.append((blocks, others))

    return out


def _parts(items, qubits) -> list:
    root = {}

    def find(q):
        while root.setdefault(q, q) != q:
            root[q] = root[root[q]]
            q = root[q]

        return q

    for x in items:
        a, b = qubits(x)
        root[find(a)] = find(b)
    groups = {}
    for x in items:
        groups.setdefault(find(qubits(x)[0]), []).append(x)

    return list(groups.values())


def _tree(rows, fresh, seen, todo) -> list:
    out = []
    for part in _parts(rows, lambda r: r[1:]):
        qs = list(dict.fromkeys(q for r in part for q in r[1:]))
        node = SimpleNamespace(
            rows=part, qubits=qs, fresh=all(fresh.get(q) and q not in seen for q in qs), synth={}, kids=None, root=False
        )
        todo.append(node)
        if sum(c in _TWO for c, _, _ in part) >= max(_SPLIT, len(qs)):
            h = len(part) // 2
            node.kids = _tree(part[:h], fresh, seen, todo) + _tree(
                part[h:], fresh, seen | {q for r in part[:h] for q in r[1:]}, todo
            )
        out.append(node)

    return out


def _synth(node, adj, exact: int, budget: int) -> None:
    idx = {q: i for i, q in enumerate(node.qubits)}
    n, rows = len(idx), [(c, idx[a], idx[b]) for c, a, b in node.rows]
    if adj is None:
        local = [(_CX, i, j) for i in range(n) for j in range(i + 1, n)]
    else:
        local = [(_CX, idx[a], idx[b]) for a in node.qubits for b in adj.get(a, ()) if b in idx and idx[a] < idx[b]]
    # full search budget on whole blocks, a fortieth on their halves
    budget = (budget if node.root else budget // 40) if n <= exact else 0
    got = _core.clifford_synth(_bytes(rows), n, _bytes(local), _score(rows)[0], budget, node.fresh)
    node.synth = {
        how: [(c, node.qubits[a], node.qubits[b]) for c, a, b in _rows(r)]
        for how, r in zip(_HOWS, got)
        if r is not None
    }


def _run(rows, level) -> tuple:
    lv, two = {}, 0
    for code, a, b in rows:
        qs = (a, b) if code in _TWO else (a,)
        lv.update(dict.fromkeys(qs, max(lv.get(q, level[q]) for q in qs) + 1))
        two += (3 if code == _SWAP else 1) * (code in _TWO)

    return two, len(rows) - sum(c in _TWO for c, _, _ in rows), lv


def _choose(node, level, used) -> list:
    old = _run(node.rows, level)

    def key(r):
        ends = [r[2].get(q, level[q]) for q in old[2]]

        return r[0], max(ends, default=0), sum(ends), r[1]

    opts, sub = list(node.synth.items()), []
    if node.kids:
        lv, rows = list(level), []
        for k in node.kids:
            rows += _choose(k, lv, sub)
        opts.append(("halves", rows))
    best, how, top = node.rows, None, key(old)
    for h, rows in opts:
        r = _run(rows, level)
        if r[0] <= old[0] and all(r[2].get(q, level[q]) <= v for q, v in old[2].items()) and key(r) < top:
            best, how, top = rows, h, key(r)
    used += sub if how == "halves" else [how] if how else []
    for q, v in _run(best, level)[2].items():
        level[q] = v

    return best


def _step(level, name, t) -> None:
    if name in GATES_2:
        for a, b in zip(t[::2], t[1::2]):
            level[a] = level[b] = max(level[a], level[b]) + 1
    elif name in GATE_OPCODE or name in ("M", "MR", "R"):
        for q in t:
            level[q] += 1


def _emit(circuit, ops, picks) -> Circuit:
    ins, out, every = circuit.instructions, Circuit(circuit.num_qubits), list(range(circuit.num_qubits))
    ticks, it = any(x[0] == "TICK" for x in ins), iter(picks)
    for blocks, others in ops:
        for layer in _layers(every, [r for _ in blocks for r in next(it)]):
            for x in layer:
                out.append(*x)
            if ticks:
                out.append("TICK")
        for i in others:
            out.append(*ins[i])
        if ticks and others:
            out.append("TICK")
    out.detectors, out.detector_coords, out.observables = (
        list(circuit.detectors),
        list(circuit.detector_coords),
        list(circuit.observables),
    )
    for x in circuit.noises:
        out = out.noise(x)

    return out


def _adjacency(circuit, layout):
    if isinstance(layout, str):
        if layout != "all":
            Check.fail(
                "layout",
                "be None, 'all', a Device, a Layout, or coupler pairs",
                layout,
                "Pass layout='all' or layout=[(0, 1), (1, 2)].",
            )

        return None

    edges = [tuple(p) for p in _pairs(circuit)]
    if layout is not None:
        edges += [tuple(e) for e in layout_of(layout).edges.tolist()]
    adj = {}
    for a, b in edges:
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)

    return adj


def resynth(
    circuit,
    noise=None,
    *,
    exact: int = 6,
    budget: int = 2_000_000,
    layout=None,
    push: bool = True,
    workers: int | None = None,
):
    """
    Rebuild each Clifford block of a circuit from its tableau where that does better. A block is a run of unconditioned
    gates, cut per qubit at reads and resets, and the rewrite holds only when the noiseless reads keep their law and the
    fault distance does not drop.

    **Parameters**

    - `circuit` (Circuit or Both): the circuit.
    - `noise` (Noise or None, default None): noise added to the circuit's own, for the distance check. None uses the
      circuit's own, and a circuit with detectors and no noise gets `Depolarize(1e-3)` on gates and resets and
      `Readout(1e-3)`.
    - `exact` (int, default 6): the most qubits a block may have for the exact search.
    - `budget` (int, default 2000000): the most states the exact search visits for a whole block (a fortieth for
      its halves).
    - `layout` (None, "all", Device, Layout, or list of pairs, default None): the couplers a new two-qubit gate may
      use. None uses the circuit's own pairs, "all" any pair, and a Device, a Layout, or a list of pairs adds its
      couplers to the circuit's own.
    - `push` (bool, default True): move a gate Z-diagonal on a read qubit before the read, so blocks join across
      reads. When that does worse, it runs again without.
    - `workers` (int or None, default None): the threads that synthesize. None uses up to 8.

    **Returns**

    `tuple`: (circuit, report), a Both of each for a Both. The circuit keeps its own noise. The report holds:

    - `blocks`: per block, `block.start` (its index), and `old` and `best`, each (two-qubit gates, depth, one-qubit
      gates) with a SWAP counted as three.
    - `kept`: per block kept, `block.start`, `old`, `new`, and `how`: the ways used, joined by "+". "greedy" works
      on any size, "exact" finds the fewest CNOTs on a few qubits, "tidy" merges one-qubit runs and drops equal pairs
      met back to back, and "layers" gives canonical layers by Steiner-Gauss.
    - `hooks`: per block left out when tried one at a time (it lowers the fault distance), `block.start`, and the
      distance `before` and `after`.
    - `before`, `after`: the circuit's cost before and after: `two`, `one`, and `depth`.
    - `distance`: the fault distance before, None with no detectors.
    - `push`: whether the result moved gates before reads.
    - `seconds` (float, seconds): the time it took.

    **Raises**

    - `ValueError`: `layout` is a string other than "all", or a Device with no layout.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.forensics.rewrite import resynth

    c = Circuit(2).H(0).S(0).H(0).S(0).CX(0, 1).CX(0, 1).CX(0, 1).M(0, 1)
    better, report = resynth(c)
    print(better.instructions)
    print(report.before, report.after)
    ```
    """
    if isinstance(circuit, Both):
        return _both(resynth, circuit, noise, exact=exact, budget=budget, layout=layout, push=push, workers=workers)

    t0, before, adj = time.perf_counter(), _cost(circuit), _adjacency(circuit, layout)
    if noise is None and circuit.detectors and not circuit.noisy:
        noise = Depolarize(1e-3) + Depolarize(1e-3).at("reset") + Readout(1e-3)
    noisy = (lambda c: c) if noise is None else (lambda c: c.noise(noise))

    def attempt(push):
        ops, todo = _phases(circuit, push), []
        forests = [[_tree(b.rows, b.fresh, frozenset(), todo) for b in blocks] for blocks, _ in ops]
        for nd in (nd for forest in forests for nodes in forest for nd in nodes):
            nd.root = True
        if sys.platform == "emscripten":  # Pyodide starts no thread
            for nd in todo:
                _synth(nd, adj, exact, budget)
        else:
            with ThreadPoolExecutor(workers or min(8, os.cpu_count() or 1)) as pool:
                list(pool.map(lambda nd: _synth(nd, adj, exact, budget), todo))
        level, picks, used = [0] * circuit.num_qubits, [], []
        for (blocks, others), forest in zip(ops, forests):
            for nodes in forest:
                got = []
                used.append([])
                for nd in nodes:
                    got += _choose(nd, level, used[-1])
                picks.append(got)
            for i in others:
                _step(level, *circuit.instructions[i][:2])
        olds = [b.rows for blocks, _ in ops for b in blocks]

        return ops, olds, picks, used

    tried = [push, False] if push else [False]
    for p in tried:
        ops, olds, picks, used = attempt(p)
        out = _emit(circuit, ops, picks)
        if _cost(out).two <= before.two and _cost(out).depth <= before.depth:
            break
    else:
        picks = olds
    changed = [j for j, (a, b) in enumerate(zip(olds, picks)) if a != b]
    base = _distance(noisy(circuit))

    def ok(keep) -> tuple:
        c = _emit(circuit, ops, [picks[j] if j in keep else olds[j] for j in range(len(olds))])
        d = _distance(noisy(c)) if keep else base
        good = _same_law(circuit, c) and (base is None or (d is not None and d >= base))

        return good and _cost(c).two <= before.two and _cost(c).depth <= before.depth, c, d

    keep, hooks = set(changed), []
    good, out, _ = ok(keep) if changed else (True, circuit, None)
    if not good:
        keep = set()
        for j in changed:
            good, _, d = ok(keep | {j})
            keep |= {j} if good else set()
            hooks += [] if good else [SimpleNamespace(block=SimpleNamespace(start=j), before=base, after=d)]
        out = ok(keep)[1] if keep else circuit
    made = [
        SimpleNamespace(block=SimpleNamespace(start=j), old=_score(o), best=_score(n))
        for j, (o, n) in enumerate(zip(olds, picks))
    ]
    kept = [
        SimpleNamespace(
            block=SimpleNamespace(start=j),
            old=_score(olds[j]),
            new=_score(picks[j]),
            how="+".join(sorted(set(used[j]))),
        )
        for j in sorted(keep)
    ]
    report = SimpleNamespace(
        blocks=made,
        kept=kept,
        hooks=hooks,
        before=before,
        after=_cost(out),
        distance=base,
        push=p,
        seconds=time.perf_counter() - t0,
    )

    return out, report
