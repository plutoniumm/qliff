"""
Circuit rewriting (qliff.forensics.rewrite) end to end: the scorer's targets, an annealed circuit no worse than its
start, confirm on common seeds, the greedy extra qubits, long-range rewriting beside Qiskit and PyZX, and rewrites by
exact sampling (an echo against a Stark turn, the twirl test, the leak step); both bases.
"""

import math
import os
import random
import time
from multiprocessing import get_context

import numpy as np

from qliff import Circuit
from qliff.codes import stack, surface
from qliff.forensics.faults import distance
from qliff.forensics.rewrite import (
    anneal,
    confirm,
    echo,
    equivalent,
    extra,
    law,
    resynth,
    score,
)
from qliff.forensics.rewrite._common import kept, wrong
from qliff.forensics.rewrite.echo import _echoed, _windows
from qliff.forensics.rewrite.extra import _same
from qliff.forensics.rewrite.leak import _STEP, _cleared, _cost as leak_cost, _places
from qliff.forensics.rewrite.resynth import (
    _bytes,
    _cost,
    _emit,
    _pairs,
    _phases,
    _rows,
)
from qliff.forensics.rewrite.score import _same_law
from qliff.forensics.rewrite.twirl import _coherent, _test as twirl_test, _twirled
from qliff.noise import Depolarize, Leakage, Readout, Stark
from qliff.simulator import GATES_1

from .._faults import N, grown, pendants
from .._kit import grid
from ..harness import BASES, Case

HOUR, WORKERS, POOL = (
    3600.0,
    int(os.environ.get("REWRITE_WORKERS", "4")),
    int(os.environ.get("REWRITE_POOL", "1")),
)
UNIFORM = Depolarize(1e-3) + Depolarize(1e-3).at("reset") + Readout(1e-3)


def read(c, n, basis):
    """Every qubit read in `basis`."""
    if basis == "X":
        c.append("H", range(n))

    return c.append("M", range(n))


def patch(n):
    """n qubits of a 12 x 10 square lattice nearest one corner, numbered 0..n-1 by distance, and the couplers among them."""
    edges = grid(12, 10).edges.tolist()
    near = {}
    for a, b in edges:
        near.setdefault(a, []).append(b)
        near.setdefault(b, []).append(a)
    order, seen = [], {0}
    frontier = [0]
    while len(order) < n:
        order.append(q := frontier.pop(0))
        frontier += [v for v in sorted(near[q]) if v not in seen and not seen.add(v)]
    idx = {q: i for i, q in enumerate(order)}

    return [(idx[a], idx[b]) for a, b in edges if a in idx and b in idx]


def deep(n, layers, basis, seed=1):
    """From |0..0>, `layers` layers on a patch of that lattice: a random H, S or S_DAG on every qubit, then CX or CZ on a random matching."""
    rng, edges, c = random.Random(seed), patch(n), Circuit(n)
    c.append("R", range(n))
    for _ in range(layers):
        for q in range(n):
            c.append(rng.choice(("H", "S", "S_DAG")), [q])
        used = set()
        for a, b in rng.sample(edges, len(edges)):
            if a not in used and b not in used:
                used |= {a, b}
                c.append(rng.choice(("CX", "CZ")), [a, b] if rng.random() < 0.5 else [b, a])

    return read(c, n, basis)


def ghz(n, basis):
    """The GHZ state by a CNOT chain, read in `basis`."""
    c = Circuit(n).append("R", range(n)).append("H", [0])
    for i in range(n - 1):
        c.append("CX", [i, i + 1])

    return read(c, n, basis)


def cluster(w, h, basis):
    """The w x h cluster state (H on all, CZ on the grid), read in `basis`."""
    c, n = Circuit(w * h), w * h
    c.append("R", range(n)).append("H", range(n))
    for i in range(n):
        for j in (i + 1, i + w):
            if j < n and (j == i + w or j % w):
                c.append("CZ", [i, j])

    return read(c, n, basis)


_CLIFF = None


def _cliffords():
    global _CLIFF
    if _CLIFF is None:
        m = {
            "H": np.array([[1, 1], [1, -1]]) / 2**0.5,
            "S": np.diag([1, 1j]),
            "S_DAG": np.diag([1, -1j]),
            "X": np.array([[0, 1], [1, 0]]),
            "Z": np.diag([1, -1]),
        }
        m["Y"] = 1j * m["X"] @ m["Z"]
        out, todo = [(np.eye(2), [])], [(np.eye(2), [])]
        while todo:
            u, w = todo.pop(0)
            for g in ("H", "S", "S_DAG", "X", "Y", "Z"):
                v = m[g] @ u
                if not any(abs(abs(np.trace(x.conj().T @ v)) - 2) < 1e-6 for x, _ in out):
                    out.append((v, w + [g]))
                    todo.append((v, w + [g]))
        _CLIFF = out, m

    return _CLIFF


def _word(u, axis=None):
    """(the shortest Clifford word A, the rest K) with u = K A up to phase and K diagonal in `axis` ("Z" or "X"; None: K = 1)."""
    cl, m = _cliffords()
    for v, w in cl:
        k = u @ v.conj().T
        k = m["H"] @ k @ m["H"] if axis == "X" else k
        if abs(k[0, 1]) < 1e-6 and abs(k[1, 0]) < 1e-6 and (axis or abs(k[0, 0] - k[1, 1]) < 1e-6):
            return w, u @ v.conj().T
    raise ValueError("not a Clifford")


def to_qiskit(c, reads=True):
    """`c` as a Qiskit circuit (its reads and resets too when `reads`)."""
    from qiskit import QuantumCircuit

    qc, rec = QuantumCircuit(c.num_qubits, c.num_measurements if reads else 0), 0
    for name, t, _ in c.instructions:
        if name in ("CX", "CNOT", "CZ", "SWAP"):
            for a, b in zip(t[::2], t[1::2]):
                getattr(qc, {"CNOT": "cx"}.get(name, name.lower()))(a, b)
        elif name in GATES_1:
            for q in t:
                getattr(qc, {"S_DAG": "sdg"}.get(name, name.lower()))(q)
        elif reads and name in ("M", "MR"):
            for q in t:
                qc.measure(q, rec)
                rec += 1
                if name == "MR":
                    qc.reset(q)
        elif reads and name == "R":
            for q in t:
                qc.reset(q)

    return qc


def from_ops(n, ops) -> Circuit:
    """
    A qliff circuit from (name, qubits, 2x2 unitary or None) ops: each single-qubit run as its shortest Clifford word,
    a part that commutes with the next gate (Z-diagonal on a control, a read; X-diagonal on a target) carried past it.
    """
    c, run = Circuit(n), {}
    eye = np.eye(2)

    def flush(q, axis=None):
        w, k = _word(run.pop(q, eye), axis)
        for g in w:
            c.append(g, [q])
        if axis:
            run[q] = k

    for name, qs, u in ops:
        if u is not None:
            run[qs[0]] = u @ run.get(qs[0], eye)
        elif name == "SWAP":
            c.append(name, qs)
            a, b = qs
            run[a], run[b] = run.pop(b, eye), run.pop(a, eye)
        elif name == "R":
            run.pop(qs[0], None)
            c.append(name, qs)
        else:
            for q, axis in zip(qs, {"CX": "ZX", "CZ": "ZZ", "M": "Z"}[name]):
                flush(q, axis)
            c.append(name, qs)
            if name == "M":
                run.pop(qs[0], None)
    for q in list(run):
        flush(q)

    return c


def from_qiskit(qc) -> Circuit:
    """A Qiskit circuit of cx, cz, swap, single-qubit gates, reads and resets as a qliff circuit."""
    from qiskit.quantum_info import Operator

    ops = []
    for ins in qc.data:
        name, qs = ins.operation.name, [qc.find_bit(q).index for q in ins.qubits]
        if name in ("barrier", "delay", "id"):
            continue
        if name in ("cx", "cz", "swap", "measure", "reset"):
            ops.append(({"measure": "M", "reset": "R"}.get(name, name.upper()), qs, None))
        else:
            ops.append((name, qs, Operator(ins.operation).data))

    return from_ops(qc.num_qubits, ops)


def from_pyzx(zc, n) -> Circuit:
    """A PyZX circuit of Clifford gates as a qliff circuit."""
    _, m = _cliffords()
    ops = []
    for g in zc.gates:
        name = type(g).__name__
        if name in ("CNOT", "CZ", "SWAP"):
            ops.append(({"CNOT": "CX"}.get(name, name), [g.control, g.target], None))
            continue
        k = int(round(float(getattr(g, "phase", 0)) * 2)) % 4
        z = np.diag([1, 1j**k])
        u = {
            "HAD": m["H"],
            "NOT": m["X"],
            "Z": m["Z"],
            "S": m["S_DAG"] if getattr(g, "adjoint", False) else m["S"],
            "ZPhase": z,
            "XPhase": m["H"] @ z @ m["H"],
        }[name]
        ops.append((name, [g.target], u))

    return from_ops(n, ops)


def tidied(c) -> Circuit:
    """`c` with each block's single-qubit runs merged (the Rust tidy), so depths compare word for word."""
    from qliff import _core

    ops = _phases(c, push=False)
    picks = [
        _rows(_core.clifford_synth(_bytes(b.rows), c.num_qubits, _bytes([]), 0, 0)[2])
        for blocks, _ in ops
        for b in blocks
    ]

    return _emit(c, ops, picks)


def gates(c):
    """(the resets it starts with, its gates, the reads it ends with), and whether the middle is gates only."""
    ins = [x for x in c.instructions if x[0] != "TICK"]
    lo = next(i for i, x in enumerate(ins) if x[0] != "R")
    hi = max(i for i, x in enumerate(ins) if x[0] != "M") + 1
    body = Circuit(c.num_qubits)
    for x in ins[lo:hi]:
        body.append(*x)

    return (
        ins[:lo],
        body,
        ins[hi:],
        all(x[0] not in ("M", "MR", "R") and x[2] is None for x in ins[lo:hi]),
    )


def qiskit_l3(c, edges):
    """Qiskit transpile at level 3 on `edges` (no layout change; its Clifford unitary synthesis, so the gates stay Clifford): (circuit, seconds), None without Qiskit."""
    try:
        from qiskit import transpile
        from qiskit.transpiler import CouplingMap
    except ImportError:
        return None
    t0 = time.perf_counter()
    cm = CouplingMap([list(e) for e in edges] + [[b, a] for a, b in edges])
    qc = transpile(
        to_qiskit(c),
        coupling_map=cm,
        initial_layout=list(range(c.num_qubits)),
        basis_gates=["cx", "sx", "rz", "x"],
        optimization_level=3,
        seed_transpiler=1,
        unitary_synthesis_method="clifford",
    )

    return qc, time.perf_counter() - t0


def pyzx(c):
    """PyZX full_reduce and extraction on the circuit's gates, its resets and reads put back: (circuit, seconds), None without PyZX or with mid-circuit reads."""
    try:
        import pyzx as zx
        from qiskit import qasm2
    except ImportError:
        return None
    head, body, tail, unitary = gates(c)
    if not unitary:
        return None
    t0 = time.perf_counter()
    g = zx.Circuit.from_qasm(qasm2.dumps(to_qiskit(body, reads=False))).to_graph()
    zx.full_reduce(g)
    zc = zx.basic_optimization(zx.extract_circuit(g.copy()).to_basic_gates())
    out = Circuit(c.num_qubits)
    for x in head + from_pyzx(zc, c.num_qubits).instructions + tail:
        out.append(*x)
    out.detectors = list(c.detectors)

    return out, time.perf_counter() - t0


def _cases():
    out = {}
    for n, layers in ((20, 100), (20, 400), (50, 100), (50, 400)):
        out[f"random {n}q x{layers}"] = (
            lambda b, n=n, layers=layers: deep(n, layers, b),
            lambda n=n: patch(n),
        )
    out["GHZ 20"] = (lambda b: ghz(20, b), None)
    out["cluster 4x5"] = (lambda b: cluster(4, 5, b), None)
    out["stack 3+3, 3 rounds"] = (
        lambda b: stack([surface(3), surface(3)]).graph([(0, 1)], rounds=3, basis=b),
        None,
    )
    out["surface 5, 3 rounds"] = (lambda b: surface(5).memory(3, b), None)

    return out


CASES = _cases()


def row(key):
    """One case: before; qliff on the map, on all pairs, and after Qiskit L3; Qiskit L3 and PyZX; law, distance, seconds."""
    name, basis = key
    make, edges = CASES[name]
    c = make(basis)
    edges = edges() if edges else sorted(tuple(sorted(p)) for p in _pairs(c))
    r = dict(
        name=name,
        basis=basis,
        before=_cost(c),
        qec=bool(c.detectors) and bool(c.observables),
    )
    for label, layout in (("map", edges), ("all", "all")):
        t0 = time.perf_counter()
        new, rep = resynth(c, layout=layout, workers=WORKERS)
        r[label] = dict(
            cost=_cost(new),
            seconds=time.perf_counter() - t0,
            same=_same_law(c, new),
            how=sorted({k.how for k in rep.kept}),
            hooks=len(rep.hooks),
            push=rep.push,
        )
        if r["qec"] and label == "map":
            d0 = distance(c.noise(UNIFORM)).weight
            r["distance"] = (
                d0,
                d0 if new is c else distance(new.noise(UNIFORM)).weight,
            )
    q = qiskit_l3(c, edges)
    if q is not None:
        qc, s = q
        try:
            qq = tidied(from_qiskit(qc))
            r["qiskit"] = dict(cost=_cost(qq), seconds=s)
            if not c.detectors or not r["qec"]:
                t0 = time.perf_counter()
                new, rep = resynth(qq, layout=edges, workers=WORKERS)
                r["after qiskit"] = dict(
                    cost=_cost(new),
                    seconds=time.perf_counter() - t0,
                    same=_same_law(qq, new) and _same_law(c, qq),
                )
        except ValueError:
            r["qiskit"] = dict(
                cost=None,
                seconds=s,
                two=sum(i.operation.num_qubits == 2 for i in qc.data),
                depth=qc.depth(),
            )
    z = pyzx(c) if os.environ.get("REWRITE_TABLE") else None
    if z is not None:
        zc, s = z
        r["pyzx"] = dict(
            cost=_cost(zc),
            seconds=s,
            same=_same_law(c, zc),
            off=any(frozenset(p) not in {frozenset(e) for e in edges} for p in _pairs(zc)),
        )

    return key, r


_ROWS = {}


def rows():
    """Every case in both bases, made once."""
    if not _ROWS:
        keys = [(name, basis) for name in CASES for basis in BASES]
        if POOL > 1:
            with get_context("spawn").Pool(POOL) as pool:
                _ROWS.update(pool.imap_unordered(row, keys))
        else:
            _ROWS.update(map(row, keys))

    return {k: _ROWS[k] for k in sorted(_ROWS)}


def table() -> str:
    """Two-qubit gates/depth and seconds per case: before; qliff on the map, on all pairs, after Qiskit L3; Qiskit L3; PyZX."""

    def f(x, extra=""):
        if x is None:
            return "-"
        c = x["cost"]
        s = f"{c.two}/{c.depth}" if c is not None else f"({x['two']}/{x['depth']} Qiskit's count)"
        return f"{s} ({x['seconds']:.1f} s){extra}"

    head = "| case | basis | before 2q/depth | qliff on map | qliff all pairs | qliff after Qiskit L3 | Qiskit L3 | PyZX (all pairs) | kept by | distance |"
    out = [head, "|" + "---|" * (head.count("|") - 1)]
    for (name, basis), r in rows().items():
        z = r.get("pyzx")
        out.append(
            f"| {name} | {basis} | {r['before'].two}/{r['before'].depth} | {f(r['map'])} | {f(r['all'])} | {f(r.get('after qiskit'))} "
            f"| {f(r.get('qiskit'))} | {f(z, ' off-map' if z and z['off'] else '')} | {','.join(r['map']['how']) or '-'} "
            f"| {'-' if 'distance' not in r else '%s -> %s' % r['distance']} |"
        )

    return "\n".join(out)


def ramsey(basis: str, reads: int = 1) -> Circuit:
    c = Circuit(2).R(0, 1).CZ(0, 1)
    if basis == "X":
        c.H(0)
    for _ in range(reads):
        c.tick().M(1).tick().H(1)
    c.tick()
    if basis == "X":
        c.H(0)
    return c.M(0).observable(0, -1)


class Search(Case):
    def test_score(self):
        """Each target: a code's decoded rate with distance and sparsity; Paulis and the whole law of a GHZ; its cost."""

        def check(basis):
            s = score(surface(3).memory(2)[basis], N)
            self.assertEqual((s.distance, s.weight), (3, 2))
            self.assertGreater(s.rate, 0.0)
            self.assertEqual(s.value, s.rate)
            self.assertGreater(s.most, 1)
            self.assertEqual(s.gates2, 2 * 24)
            g = grown(basis)
            st = score(g, N, outputs=["X" * 5 if basis == "Z" else "Z" * 5], shots=20_000)
            self.assertIsNone(st.rate)
            self.assertGreater(st.sampled, 0.0)
            whole = score(g, N, target="distribution", shots=20_000)
            self.assertGreaterEqual(whole.sampled + 5 * whole.serror, st.sampled)
            self.assertEqual(score(g, target="cost").depth, 1 + 3 + (basis == "X"))
            r = grown(basis, reads=True)
            reads = score(r, N, target="distribution", shots=200_000)
            self.assertLess(abs(reads.rate - reads.sampled), 5 * reads.serror + 0.2 * reads.rate)
            self.assertEqual(len(law(r)[0]), 1 if basis == "Z" else 4)

        self.both(check)

    def test_anneal(self):
        """The annealed circuit is equivalent to its start, scores what it says, and no worse; a GHZ's search too."""

        def check(basis):
            c = surface(3).memory(2)[basis]
            better, found = anneal(c, N, steps=15, seed=1)
            self.assertTrue(equivalent(c, better, N))
            self.assertLessEqual(found.after.value, found.before.value)
            self.assertAlmostEqual(score(better, N).value, found.after.value, places=12)
            g = grown(basis, n=6)
            better, found = anneal(g, N, steps=15, target="distribution", shots=4000)
            self.assertTrue(equivalent(g, better))
            self.assertLessEqual(found.after.value, found.before.value)

        self.both(check)

    def test_confirm(self):
        """A circuit confirmed against itself on the same seeds differs by exactly nothing."""

        def check(basis):
            c = surface(3).memory(2)[basis]
            r = confirm(c, c, N, shots=20_000)["mwpm"]
            self.assertEqual((r.diff, r.ediff), (0.0, 0.0))
            self.assertGreater(r.a, 0.0)
            g = grown(basis)
            r = confirm(g, g, N, shots=20_000, target="distribution")["distribution"]
            self.assertEqual(r.diff, 0.0)
            self.assertGreater(r.a, 0.0)

        self.both(check)

    def test_greedy(self):
        """On the hook-prone order with a spare by every qubit, what extra keeps keeps the law and distance and samples better."""

        def check(basis):
            c = surface(3, edge="odd").memory(2)[basis]
            grown_c, found = extra(c, N, layout=pendants(c), steps=2, shots=200_000, draws=8)
            self.assertTrue(_same(c, grown_c, found.records))
            if found.before.distance is not None:
                self.assertGreaterEqual(found.after.distance, found.before.distance)
            self.assertLessEqual(found.after.value, found.before.value)
            for a in found.added:
                self.assertGreater(a["rates"]["diff"], 0.0)
            self.assertEqual(grown_c.num_qubits, c.num_qubits + len(found.added))
            np.testing.assert_array_equal(found.seats[: c.num_qubits], list(range(c.num_qubits)))

        self.both(check)


class Long(Case):
    def test_long(self):
        """Each long rewrite (on the map, on all pairs, after Qiskit L3) keeps the ideal output law, never adds two-qubit gates or depth, never lowers the distance, and finishes well inside the hour."""
        print("\n" + table())
        for (name, basis), r in rows().items():
            for label in ("map", "all", "after qiskit"):
                if label not in r:
                    continue
                with self.subTest(name, basis=basis, on=label):
                    x = r[label]
                    self.assertTrue(x["same"])
                    ref = r["qiskit"]["cost"] if label == "after qiskit" else r["before"]
                    self.assertLessEqual(x["cost"].two, ref.two)
                    self.assertLessEqual(x["cost"].depth, ref.depth)
            with self.subTest(name, basis=basis, on="time and distance"):
                self.assertLess(r["map"]["seconds"] + r["all"]["seconds"], HOUR)
                if "distance" in r:
                    self.assertGreaterEqual(r["distance"][1], r["distance"][0])


class Sampled(Case):
    def test_echo_cancels_stark(self):
        """Stark turns a qubit waiting beside a read: read in X it fails sin^2(phi / 2), and an echo (a pulse on the read's middle, one after) takes it to 0. Read in Z nothing changes. The law is kept, and `echo` keeps one only in X."""
        phi = 0.4

        def check(basis):
            c = ramsey(basis).noise(Stark(phi))
            e = _echoed(c, _windows(c))
            self.assertGreater(len(e.instructions), len(c.instructions))
            self.assertTrue(kept(c, e)["ok"])
            before, after = (
                wrong(c, 20_000, 1)["raw"].mean(),
                wrong(e, 20_000, 1)["raw"].mean(),
            )
            self.assertAlmostEqual(before, math.sin(phi / 2) ** 2 if basis == "X" else 0.0, delta=0.01)
            self.assertLess(after, 0.003)
            better, _rows = echo(ramsey(basis), Stark(phi), shots=20_000, seed=1)
            self.assertFalse(better.noisy)
            self.assertTrue(equivalent(ramsey(basis), better))
            self.assertEqual(len(better.instructions) > len(ramsey(basis).instructions), basis == "X")

        self.both(check)

    def test_twirl_helps_then_hurts(self):
        """Two Stark turns in one wait add as amplitudes (sin^2 phi), and their twirl is two coins (2 p (1 - p), p = sin^2(phi / 2)), lower, so twirling helps. An echoed read's two half turns cancel exactly and their twirl does not, so there it hurts. Read in Z neither matters."""
        phi = 0.4

        def coins(a):
            p = math.sin(a / 2) ** 2
            return 2 * p * (1 - p)

        def check(basis):
            # each delta is at least 7 binomial sigmas (the echoed twirl sits 3 of them under its two coins)
            c = ramsey(basis, reads=2).noise(Stark(phi))
            self.assertEqual(_coherent(c), ["stark"])
            self.assertAlmostEqual(
                wrong(c, 40_000, 2)["raw"].mean(),
                math.sin(phi) ** 2 if basis == "X" else 0.0,
                delta=0.013,
            )
            self.assertAlmostEqual(
                wrong(_twirled(c), 40_000, 2)["raw"].mean(),
                coins(phi) if basis == "X" else 0.0,
                delta=0.01,
            )
            one = ramsey(basis).noise(Stark(phi))
            e = _echoed(one, _windows(one))
            self.assertAlmostEqual(
                wrong(_twirled(e), 40_000, 2)["raw"].mean(),
                coins(phi / 2) if basis == "X" else 0.0,
                delta=0.008,
            )
            rows = twirl_test(c, shots=20_000, seed=3)
            if basis == "Z":
                self.assertIn("note", rows[0])
                return
            whole = next(r for r in rows if r["piece"] == "stark")
            self.assertGreater(whole["gain"][0], 3 * whole["gain"][1])

        self.both(check)

    def test_leak_step(self):
        """The swap step (SWAP, a reset, SWAP) after a reset keeps a surface memory's ideal law, adds its 7 ops a pair, and samples and decodes with leakage on its gates."""
        exp = surface(3).memory(2)

        def check(basis):
            c = exp[basis].noise(Depolarize(1e-3) + Leakage(1e-2, seep=0.0))
            ps = _places(c)
            self.assertTrue(ps)
            after = _cleared(c, ps[:1])
            self.assertTrue(kept(c, after)["same"])
            self.assertEqual(leak_cost(c, after)["ops"], len(_STEP) * len(ps[0]["pairs"]))
            self.assertEqual(set(wrong(after, 2_000, 0)), {"mwpm", "correlated"})

        self.both(check)

    def test_targets(self):
        """With no detectors the outputs are the observables read raw and the distribution every parity the circuit fixes. Noiseless both are 0, and a flip before the read breaks both."""
        c = Circuit(3).H(0).CX(0, 1).CX(1, 2).M(0, 1, 2).observable(0, -1, -2)
        self.assertEqual(wrong(c, 100, 0)["raw"].sum(), 0)
        noisy = c.noise(Depolarize(0.05))
        out, whole = (
            wrong(noisy, 4_000, 0)["raw"].mean(),
            wrong(noisy, 4_000, 0, "distribution")["raw"].mean(),
        )
        self.assertGreater(out, 0.01)
        self.assertGreaterEqual(whole, out)
        self.assertTrue(np.isfinite(whole))
