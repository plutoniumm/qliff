"""Circuit rewriting (qliff.forensics.rewrite), exact: re-synthesised blocks keep the ideal output law, never add two-qubit gates or depth, and never lower the fault distance; proven swaps keep both; seats land on couplers; extra-qubit candidates keep the law; the equivalence check; a delay inside its layer."""

import random

import numpy as np

from qliff import Circuit
from qliff._lower import schedule
from qliff.codes import repetition, stack, surface
from qliff.forensics.faults import distance
from qliff.forensics.rewrite import equivalent, law, moves, resynth, seat
from qliff.forensics.rewrite.extra import _candidates, _make, _same, _seats
from qliff.forensics.rewrite.resynth import _blocks, _local, _outside
from qliff.forensics.rewrite.score import _same_law
from qliff.forensics.rewrite.search import _build, _ops
from qliff.noise import Depolarize, Leakage, Readout
from qliff.devices import Device
from qliff.noise.base import Layout
from qliff.simulator import GATE_OPCODE, GATES_2

from .._faults import N, grown, pendants
from .._kit import grid
from ..harness import BASES, Case

P, RATE = 1e-3, 1e-3


def uniform(p):
    """Every gate, reset, idle step and readout at the one rate p."""
    return Depolarize(p) + Depolarize(p).at("reset") + Depolarize(p).idle() + Readout(p)


def leaky():
    """uniform(P) and leakage at pair gates (from |11> at RATE, any state at RATE / 4), seeping back at 0.1."""
    return uniform(P) + Leakage(RATE, blind=RATE / 4, seep=0.1)


def read(c, n, basis):
    """Every qubit read in `basis`."""
    if basis == "X":
        c.append("H", range(n))
    c.append("M", range(n))

    return c


def randomised(n, seed, basis):
    """From |0..0>, 10 n gates drawn from H, S, CX, CX on random qubits, then every qubit read in `basis`."""
    rng, c = random.Random(seed), Circuit(n)
    c.append("R", range(n))
    for _ in range(10 * n):
        g = rng.choice(("H", "S", "CX", "CX"))
        c.append(g, rng.sample(range(n), 2 if g == "CX" else 1))

    return read(c, n, basis)


def ghz(n, basis):
    """The GHZ state by a CNOT chain, read in `basis`."""
    c = Circuit(n)
    c.append("R", range(n)).append("H", [0])
    for i in range(n - 1):
        c.append("CX", [i, i + 1])

    return read(c, n, basis)


def ring(n, basis):
    """The ring graph state (H on all, CZ around), read in `basis`."""
    c = Circuit(n)
    c.append("R", range(n)).append("H", range(n))
    for i in range(n):
        c.append("CZ", [i, (i + 1) % n])

    return read(c, n, basis)


def tripled(c):
    """`c` with each pair-gate instruction written three times (the same circuit, three times the CNOTs)."""
    out = Circuit(c.num_qubits)
    for name, t, arg in c.instructions:
        for _ in range(3 if name in ("CX", "CZ") else 1):
            out.append(name, t, arg)
    out.detectors, out.detector_coords, out.observables = (
        list(c.detectors),
        list(c.detector_coords),
        list(c.observables),
    )

    return out


CASES = {
    **{f"random {n}": (lambda b, n=n: randomised(n, n, b)) for n in (4, 6, 8, 10, 12)},
    "GHZ 8": lambda b: ghz(8, b),
    "ring graph 8": lambda b: ring(8, b),
    "repetition 5": lambda b: repetition(5).memory(1, b),
    "surface 3": lambda b: surface(3).memory(1, b),
    "surface 3, CNOTs x3": lambda b: tripled(surface(3).memory(1, b)),
    "surface 5": lambda b: surface(5).memory(1, b),
    "stack 3+3, CNOT": lambda b: stack([surface(3), surface(3)]).graph([(0, 1)], rounds=1, basis=b),
}


def row(name, basis):
    """One case before and after: cost, law, distance with leaks, and the swaps `moves` finds."""
    c = CASES[name](basis)
    qec = bool(c.detectors)
    new, rep = resynth(c, noise=leaky() if qec else None)
    r = dict(
        before=rep.before,
        after=rep.after,
        same=_same_law(c, new),
        outside=_outside(c, new.bare(), 1000),
    )
    gates = [i for i, (g, _t, a) in enumerate(c.instructions) if g in GATE_OPCODE and a is None]
    cut = _blocks(c)
    r["cut"] = [i for b in cut for i in b if c.instructions[i][0] != "TICK"] == gates
    r["rows"] = sum(len(_local(c, b)[1]) for b in cut) == sum(
        len(c.instructions[i][1]) // (2 if c.instructions[i][0] in GATES_2 else 1) for i in gates
    )
    if qec:
        d = distance(new.noise(leaky()))
        r["distance"] = rep.distance, None if d is None else d.weight
        r["moves"] = [
            sum(1 for _ in moves(c, faults=f, proven=p)) for f, p in (("gate", True), ("wire", True), ("gate", False))
        ]
        r["proven"] = [(w, _same_law(c, m), distance(m.noise(leaky())).weight) for w, m in moves(c, faults="wire")][:3]

    return r


_ROWS = {}


def rows():
    """Every case in both bases, made once."""
    if not _ROWS:
        _ROWS.update({(name, basis): row(name, basis) for name in CASES for basis in BASES})

    return _ROWS


def fan(basis: str) -> Circuit:
    c = Circuit(5)
    c.H(0)
    for t in range(1, 5):
        c.CX(0, t)
    if basis == "X":
        c.H(*range(5))
    c.tick().M(*range(5))
    c.observable(0, *(range(5) if basis == "X" else (0, 1)))

    return c


def line(n: int = 5) -> Circuit:
    c = Circuit(n)
    c.H(0)
    for q in range(n - 1):
        c.CX(q, q + 1)

    return c


class Resynth(Case):
    def test_law_gates_depth_distance(self):
        """Every re-synthesised circuit's noiseless reads have the law of the original's, none falls outside it, two-qubit gates and depth never rise, and with detectors the fault distance with leaks never drops. The blocks cut hold every gate once."""
        for (name, basis), r in rows().items():
            with self.subTest(name, basis=basis):
                self.assertTrue(r["cut"] and r["rows"])
                self.assertTrue(r["same"])
                self.assertEqual(r["outside"], 0.0)
                self.assertLessEqual(r["after"].two, r["before"].two)
                self.assertLessEqual(r["after"].depth, r["before"].depth)
                if r.get("distance", (None, None))[0] is not None:
                    self.assertGreaterEqual(r["distance"][1], r["distance"][0])

    def test_moves_keep_the_law_and_distance(self):
        """Each proven swap keeps the reads' law and the distance, and the proven swaps are among the commuting ones."""
        for (name, basis), r in rows().items():
            if "moves" in r:
                self.assertLessEqual(max(r["moves"][:2]), r["moves"][2], (name, basis))
            for what, same, d in r.get("proven", []):
                with self.subTest(name, basis=basis, move=what):
                    self.assertTrue(same)
                    self.assertEqual(d, r["distance"][0])


class Equivalent(Case):
    def test_equivalent(self):
        """A circuit laid out in layers and built again has the same error model and law. A code missing a gate of its last check is not equivalent, nor a GHZ grown out of order, and one with two commuting gates swapped is."""

        def check(basis):
            c = surface(3).memory(2)[basis]
            items = _ops(c)
            b = _build(c, items, np.arange(len(items)))
            np.testing.assert_allclose(np.sort(c.noise(N).dem().p), np.sort(b.noise(N).dem().p))
            self.assertTrue(equivalent(c, b, N))
            k = max(i for i, (name, _t, _a) in enumerate(items) if name in ("CX", "CZ"))
            self.assertFalse(equivalent(c, _build(c, items[:k] + items[k + 1 :], np.arange(len(items) - 1))))
            g = grown(basis)
            items = _ops(g)
            two = [i for i, (name, _t, _a) in enumerate(items) if name == "CX"]
            seq = np.arange(len(items))
            seq[two[0]], seq[two[-1]] = two[-1], two[0]
            self.assertFalse(equivalent(g, _build(g, items, seq)))
            seq = np.arange(len(items))
            seq[two[0]], seq[two[1]] = (
                two[1],
                two[0],
            )
            self.assertTrue(equivalent(g, _build(g, items, seq)))

        self.both(check)

    def test_delay(self):
        """A delayed gate starts that long after its layer does and its layer lasts until it ends; the wait beside it splits there."""
        c = Circuit(2).M(1).X(0).delay(400e-9).noise(Depolarize(0.0))
        s = schedule(c)
        self.assertAlmostEqual(float(s.t0[1]), 400e-9, places=15)
        self.assertAlmostEqual(s.duration, 1e-6, places=15)
        c = Circuit(2).M(1).X(0).delay(990e-9).noise(Depolarize(0.0))
        self.assertAlmostEqual(schedule(c).duration, 990e-9 + 30e-9, places=15)


class Extra(Case):
    def test_seat(self):
        """A seat puts every two-qubit gate on a coupler, on a device's chip or a given map; one that cannot fit is refused."""
        chain = [(q, q + 1) for q in range(19)]
        cases = [
            (surface(3).memory(1)["Z"], Device(Depolarize(1e-3), layout=grid(8, 8))),
            (line(), chain),
            (fan("Z"), pendants(fan("Z"))),
        ]
        for c, chip in cases:
            s = seat(c, chip)
            lay = chip.layout if hasattr(chip, "layout") else Layout(1 + max(map(max, chip)), chip)
            self.assertEqual(len(set(s)), c.num_qubits)
            self.assertTrue(all(lay.coupled(s[a], s[b]) for a, b in Layout.of(c).edges.tolist()))
        with self.assertRaises(ValueError):
            seat(surface(3).memory(1)["Z"], chain)

    def test_candidates(self):
        """Every flag, helper and leak swap keeps the law on the original records, and a flag's read is a fixed detector."""

        def check(basis):
            for c in (fan(basis), surface(3).memory(2)[basis]):
                lay = Layout(2 * c.num_qubits + 1, pendants(c))
                seats = _seats(c, None, lay)
                cands = _candidates(
                    c,
                    seats,
                    lay,
                    "observables",
                    {},
                    {q: 1.0 for q in range(c.num_qubits)},
                    99,
                )
                kinds = {x.kind for x in cands}
                self.assertTrue({"flag", "leak"} <= kinds, kinds)
                if c.num_qubits == 5:
                    self.assertIn("helper", kinds)
                for x in cands:
                    b, rec, new = _make(c, x)
                    self.assertTrue(_same(c, b, rec), (basis, x.kind, x.qubit))
                    if x.kind == "flag":
                        basis_rows, _ = law(b)
                        self.assertFalse(any(row >> r & 1 for row in basis_rows for r in new))

        self.both(check)
