"""Codes: every family's structure (silent memories, detectors, logicals, deformations, stacks, surgery layouts, exact distances), both bases, and T gates on the frame path."""

import math
import pickle
import random
import warnings
from collections import defaultdict
from itertools import product

import numpy as np

import qliff.dem
from qliff import Both, Circuit, PauliString
from qliff.codes import (
    Code,
    Varying,
    bacon_shor,
    bivariate_bicycle,
    cdsc,
    from_gauges,
    from_stabilisers,
    hex_color,
    hypergraph_product,
    kagome,
    repetition,
    stack,
    surface,
    surgery,
    toric,
    triangular,
)
from qliff.codes._memory import CLIFFORDS
from qliff.decoders import mwpm
from qliff.dem import _random_parities
from qliff.forensics.faults import distance
from qliff.noise import Depolarize, Pauli

from .._demcodes import (
    BB_A,
    BB_B,
    EDGES,
    FIVE,
    REP,
    RING3,
    by_hand,
    logical_states,
    si1000,
)
from ..harness import BASES, Case

STATES = ("00", "01", "10", "11")


def families() -> dict:
    return {
        "surface 3": (surface(3), 1, True),
        "surface 4": (surface(4), 1, True),
        "surface 2x4": (surface(2, 4), 1, True),
        "surface 3 odd edge": (surface(3, edge="odd"), 1, True),
        "surface 3 unrotated": (surface(3, rotated=False), 1, True),
        "repetition 3": (repetition(3), 1, True),
        "repetition 4": (repetition(4), 1, True),
        "toric 3": (toric(3), 2, True),
        "xzzx 3": (surface(3).deform("H", on="odd"), 1, False),
        "hex_color 3": (hex_color(3), 4, True),
        "triangular 3": (triangular(3), 2, True),
        "kagome 3": (kagome(3), 2, True),
        "hypergraph_product ring": (hypergraph_product(RING3), 2, True),
        "hypergraph_product 2 x 3": (
            hypergraph_product([[1, 1, 0], [0, 1, 1]], [[1, 1]]),
            None,
            True,
        ),
        "bivariate_bicycle 3x3": (bivariate_bicycle(3, 3, BB_A, BB_B), 4, True),
        "bivariate_bicycle 72": (bivariate_bicycle(), 12, True),
        "five": (from_stabilisers(FIVE), 1, False),
        "repetition by hand": (from_stabilisers(REP), 1, True),
        "surface by hand": (from_stabilisers(by_hand(surface(3))), 1, True),
        "bacon_shor 3": (bacon_shor(3), 1, False),
        "bacon_shor 4": (bacon_shor(4), 1, False),
    }


def five() -> Code:
    return Code(5, [[(q, p) for q, p in enumerate(s) if p != "I"] for s in FIVE], name="five")


def own(code, basis: str, rounds: int) -> int:
    mine = sum(all(p == basis for _q, p in check) for check in code.checks)

    return (rounds - 1) * len(code.checks) + 2 * mine


def counts(c) -> tuple:
    return c.num_qubits, len(c.detectors), len(c.observables)


def letters(op) -> str:
    return repr(op).lstrip("+-")


def lightest(ops) -> int:
    return min(len(letters(op).replace("I", "")) for op in ops)


def stabilisers(code, letter) -> list:
    return sorted(tuple(sorted(q for q, _p in c)) for c in code.checks if all(p == letter for _q, p in c))


def model(dem) -> dict:
    return {(d, o): p for p, d, o in dem.mechanisms}


def blind_warnings(circuit) -> tuple:
    qliff.dem._STRUCTURES.clear()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        dem = circuit.dem()

    return (
        sum("logical error rate is 0" in str(w.message) for w in caught),
        len(dem),
        len(dem.obs),
    )


def raw(shots, circuit, i: int) -> np.ndarray:
    recs = [r for k, r in circuit.observables if k == i]

    return shots.records[:, np.concatenate([np.atleast_1d(r) for r in recs]).astype(int)].sum(axis=1) % 2


def custom(rounds: int, n: int = 9, seed: int = 0) -> list:
    rng = random.Random(seed)

    return [{q: rng.choice(list(CLIFFORDS)) for q in range(n)} for _ in range(rounds)]


def gates(d: int) -> dict:
    rot, unrot = surface(d), surface(d, rotated=False)

    return {
        "H": ([rot], [("H", 0)]),
        "H unrotated": ([unrot], [("H", 0)]),
        "S": ([unrot], [("S", 0)]),
        "S turned": ([unrot], [("H", 0), ("S", 0)]),
        "CX": ([rot] * 2, [("CX", 0, 1)]),
        "CX turned alike": ([rot] * 2, [[("H", 0), ("H", 1)], ("CX", 0, 1)]),
        "CX turned unalike (unrotated)": ([unrot] * 2, [("H", 0), ("CX", 0, 1)]),
        "CZ turned unalike": ([rot] * 2, [("H", 1), ("CZ", 0, 1)]),
        "CZ (unrotated)": ([unrot] * 2, [("CZ", 0, 1)]),
    }


class Silent(Case):
    def silent(self, c, shots=128, msg=None):
        s = c.sample(shots, seed=0)
        self.assertFalse(s.detectors.any(), msg or "a detector fired without noise")
        self.assertFalse(s.observables.any(), msg or "an observable flipped without noise")


class Codes(Silent):
    def pairs(self, code, k):
        lx, lz = code.logical.X, code.logical.Z
        self.assertEqual((len(lx), len(lz)), (k, k))
        checks = [PauliString.from_sparse(code.num_qubits, dict(check)) for check in code.checks]
        for i, x in enumerate(lx):
            for j, z in enumerate(lz):
                self.assertEqual(x.commutes_with(z), i != j, f"X[{i}] and Z[{j}]")
        for ops in (lx, lz):
            for a in ops:
                self.assertTrue(
                    all(a.commutes_with(c) for c in checks),
                    f"{a} must commute with every check",
                )
                self.assertTrue(
                    all(a.commutes_with(b) for b in ops),
                    f"{a} must commute with its own kind",
                )

    def test_silent(self):
        """Every family, both bases: the noiseless memory is a Both that fires no detector and flips no observable, with one qubit per data qubit and per check and one observable per logical qubit."""
        for name, (code, k, _css) in families().items():
            exp = code.memory(3)
            self.assertIsInstance(exp, Both)
            for basis in BASES:
                with self.subTest(code=name, basis=basis):
                    c = exp[basis]
                    self.assertEqual(c.num_qubits, code.num_qubits + len(code.checks))
                    self.assertEqual(len(c.observables), k or len(code.logical.X))
                    self.silent(c)

    def test_detector_count(self):
        """Both bases: every check of a stabiliser family is a detector every round, and the memory's own checks once more at each end (surface d: (d^2 - 1) x rounds); a [[72, 12, 6]] memory has 12 observables and its logicals are pure X and pure Z."""
        for name, (code, _k, css) in families().items():
            if code.detect != [[i] for i in range(len(code.checks))]:
                continue
            for basis in BASES:
                for rounds in (1, 4):
                    with self.subTest(code=name, basis=basis, rounds=rounds):
                        n = len(code.memory(rounds, basis).detectors)
                        if name.startswith("xzzx"):
                            self.assertEqual(n, len(surface(3).memory(rounds, basis).detectors))
                        elif css:
                            self.assertEqual(n, own(code, basis, rounds))
                        else:
                            self.assertGreaterEqual(n, (rounds - 1) * len(code.checks))
        for d in (3, 5):
            self.both(lambda b: self.assertEqual(len(surface(d).memory(4, b).detectors), (d * d - 1) * 4))
        self.both(lambda b: self.assertEqual(len(toric(3).memory(4, b).detectors), 2 * 9 * 4))
        gross = bivariate_bicycle()
        self.assertEqual((gross.num_qubits, len(gross.checks), len(gross.logical.X)), (72, 72, 12))
        self.both(lambda b: self.assertEqual(len(gross.memory(1, b).observables), 12))
        for ops, letter in ((gross.logical.X, "X"), (gross.logical.Z, "Z")):
            self.assertTrue(
                all(set(letters(op)) - {"I"} <= {letter} for op in ops),
                f"{letter} logicals are pure",
            )

    def test_deterministic_detectors_of_the_shipped_codes(self):
        """No shipped code declares a detector a coin decides (the noiseless runs find none), whichever rounds and basis."""
        codes = {
            "repetition": repetition(3),
            "surface": surface(3),
            "toric": toric(3),
            "bacon_shor": bacon_shor(3),
            "colour": hex_color(3),
        }
        for name, code in codes.items():
            for basis in BASES:
                for rounds in (1, 3):
                    with self.subTest(code=name, basis=basis, rounds=rounds):
                        c = code.memory(rounds)[basis]
                        self.assertEqual(_random_parities(c, c.detectors), [])

    def test_ticks(self):
        """One tick before each round's read and one before the readout, both bases."""
        for rounds in (1, 5):
            exp = surface(3).memory(rounds)
            self.both(lambda b: self.assertEqual(sum(i[0] == "TICK" for i in exp[b].instructions), rounds + 1))

    def test_xzzx(self):
        """surface(5).deform("H", on="odd") is the XZZX code: each face has one letter per checkerboard colour, X on one and Z on the other; its memory is a Both of circuits with the CSS code's counts."""
        code = surface(5).deform("H", on="odd")
        for check in code.checks:
            if len(check) == 4:
                by = {}
                for q, p in check:
                    by.setdefault(sum(divmod(q, 5)) % 2, set()).add(p)
                self.assertEqual(sorted(map(sorted, by.values())), [["X"], ["Z"]], f"{check}")
        exp = code.memory(rounds=17)
        self.assertIsInstance(exp, Both)
        self.assertEqual(list(exp), ["X", "Z"])
        ref = surface(5).memory(17)
        self.both(lambda b: self.assertEqual(counts(exp[b]), counts(ref[b])))
        self.both(lambda b: self.silent(exp[b], 64))

    def test_coin(self):
        """X and Z are one coin: every family of at most 20 qubits with H on every qubit has, in each basis, the family's detectors and observables, is silent, and has the family's detector error model under two-qubit depolarising noise."""
        noise = Depolarize(0.02).after("2q")
        for name, (code, _k, _css) in families().items():
            if code.num_qubits > 20:
                continue
            h, plain = code.deform("H", on="all").memory(2), code.memory(2)
            for basis in BASES:
                with self.subTest(code=name, basis=basis):
                    self.assertEqual(h[basis].detectors, plain[basis].detectors)
                    self.assertEqual(h[basis].observables, plain[basis].observables)
                    self.silent(h[basis])
                    a, b = (model(x[basis].noise(noise).dem()) for x in (h, plain))
                    self.assertEqual(sorted(a), sorted(b))
                    self.assertLess(max(abs(a[key] - b[key]) for key in a), 1e-15)

    def test_blind_letter(self):
        """Pauli noise on the data of the letter a memory's logical commutes with reaches no observable and warns once, on a cold build, that the logical error rate is 0, while the other letter reaches it without a warning; its detectors fire where a check holds another letter. The blind memory is the letter's own for every family, the other one for the all-H surface code, and neither for XZZX, both bases."""
        plain = {"z": "Z", "x": "X"}
        rows = {
            "repetition": (repetition(3), plain),
            "repetition by hand": (from_stabilisers(REP), plain),
            "surface": (surface(3), plain),
            "unrotated": (surface(3, rotated=False), plain),
            "toric": (toric(3), plain),
            "hex_color": (hex_color(3), plain),
            "triangular": (triangular(3), plain),
            "kagome": (kagome(3), plain),
            "bacon_shor": (bacon_shor(3), plain),
            "hypergraph_product": (hypergraph_product(RING3), plain),
            "bivariate_bicycle": (bivariate_bicycle(3, 3, BB_A, BB_B), plain),
            "five": (from_stabilisers(FIVE), plain),
            "surface all H": (surface(3).deform("H"), {"z": "X", "x": "Z"}),
            "xzzx": (surface(3).deform("H", on="odd"), {}),
        }
        for name, (code, blind) in rows.items():
            for letter in "xz":
                fires = any(p != letter.upper() for c in code.checks for _q, p in c)
                noise = Pauli(**{letter: 0.01}).after("2q").on(*range(code.num_qubits))
                for basis in BASES:
                    with self.subTest(code=name, noise=letter, basis=basis):
                        warned, mechanisms, reach = blind_warnings(code.memory(2, basis).noise(noise))
                        if blind.get(letter) == basis:
                            self.assertEqual(
                                (warned, reach),
                                (1, 0),
                                "the blind memory must warn once and reach no logical",
                            )
                            self.assertEqual(mechanisms > 0, fires)
                        else:
                            self.assertEqual(warned, 0, "the memory sees this letter: no warning")
                            self.assertGreater(reach, 0)

    def test_round_time(self):
        """On a noise that times its read and reset alone (1q 25 ns, CZ 42 ns, M 500 ns, R 307 ns), a surface memory's round is its gate layers then one read window of M + R, with every check reading together, both bases."""
        from qliff._lower import schedule
        from qliff.noise import Noise

        noise = Noise(Depolarize(1e-3), times={"1q": 25e-9, "2q": 42e-9, "M": 500e-9, "R": 307e-9})
        for d in (3, 5):

            def check(basis, d=d):
                long, short = (schedule(surface(d).memory(r, basis).noise(noise)).duration for r in (4, 3))
                self.assertAlmostEqual(long - short, (25 + 4 * 42 + 25 + 500 + 307) * 1e-9, delta=1e-12)

            self.both(check)

    def test_rounds_follow_the_definition(self):
        """Both bases, reset or not, 1 to 6 rounds, with product detectors and a check named twice: each detector between the ends is its checks' value XOR last round's (a check's value is its record, or with no reset its record XOR the last one), and the memory is silent. Without reset it reads with M alone and keeps the detector count."""
        s = surface(3)
        odd = Code(
            s.num_qubits,
            s.checks,
            detect=[[i] for i in range(8)] + [[0, 1], [2, 2, 3], [5, 5]],
            coords=s.coords,
            slots=s.slots,
        )
        for code in (s, odd, toric(3), five(), repetition(3)):
            pos = {i: j for j, i in enumerate(code.order or range(len(code.checks)))}
            m, d = len(pos), len(code.detect)
            for reset in (True, False):

                def value(sup, t):
                    out = set()
                    for i in sup:
                        out ^= {t * m + pos[i]} if reset or not t else {t * m + pos[i], (t - 1) * m + pos[i]}

                    return out

                for rounds in (1, 2, 6):

                    def check(basis):
                        c = code.memory(rounds, basis, reset=reset)
                        self.silent(c, shots=64)
                        if not reset:
                            self.assertNotIn("MR", {i[0] for i in c.instructions})
                            self.assertEqual(
                                len(c.detectors),
                                len(code.memory(rounds, basis).detectors),
                            )
                        ends = (len(c.detectors) - (rounds - 1) * d) // 2
                        got = c.detectors[ends : ends + (rounds - 1) * d]
                        want = [
                            tuple(sorted(value(sup, t) ^ value(sup, t - 1)))
                            for t in range(1, rounds)
                            for sup in code.detect
                        ]
                        self.assertEqual(got, want)

                    with self.subTest(code=code.name, reset=reset, rounds=rounds):
                        self.both(check)

    def test_detectors_are_arrays_read_as_lists(self):
        """A memory keeps its detectors and their coordinates as flat arrays that read as lists of tuples: equal to the list either way round, sliced, appended to through a noisy copy, pickled; compiling reads the arrays without making the tuples."""

        def check(basis):
            c = surface(3).memory(3, basis)
            self.assertEqual(c.program().n_detectors, len(c.detectors))
            self.assertIsNone(c.detectors._list, "compiling made the tuples")
            ptr, rec = c.detectors.csr()
            listed = [tuple(rec[a:b].tolist()) for a, b in zip(ptr, ptr[1:])]
            self.assertEqual(c.detectors, listed)
            self.assertEqual(listed, c.detectors)
            self.assertEqual(c.detectors[1:3], listed[1:3])
            self.assertEqual(len(c.detector_coords), len(listed))
            noisy = c.noise(Depolarize(0.01))
            self.assertIs(noisy.detectors, c.detectors)
            c.detector(-1, -2)
            m = c.num_measurements
            self.assertEqual(noisy.detectors[-1], (m - 1, m - 2))
            self.assertEqual(noisy.program().n_detectors, len(listed) + 1)
            again = pickle.loads(pickle.dumps(c))
            self.assertEqual(
                (again.detectors, again.detector_coords),
                (c.detectors, c.detector_coords),
            )

        self.both(check)

    def test_corners_are_the_lists(self):
        """A code given its checks as `Corners` arrays (as surface() builds them) is the code given the lists they read as: the same checks, slots and detectors, the same memory circuits in both bases; a bad array is refused as its list is."""
        from qliff.codes.base import Corners

        for code in (surface(3), surface(4, edge="odd"), surface(2, 5)):
            listed = Code(code.num_qubits, code.checks, logical_x=code._logical[0], logical_z=code._logical[1], coords=code.coords,
                          parity=code.parity, slots=code.slots, name=code.name)  # fmt: skip
            self.assertEqual(
                (code.checks, code.slots, code.detect),
                (listed.checks, listed.slots, listed.detect),
            )
            for reset in (True, False):
                a, b = code.memory(3, reset=reset), listed.memory(3, reset=reset)
                self.both(lambda basis: self.assertEqual((a[basis].instructions, a[basis].detectors, a[basis].observables),
                                                         (b[basis].instructions, b[basis].detectors, b[basis].observables)))  # fmt: skip
        good = ([2, 2], [0, 1, 1, 2], [2, 2, 2, 2], [0, 1, 0, 1])
        self.assertEqual(
            Code(3, Corners(*map(np.array, good))).checks,
            [[(0, "Z"), (1, "Z")], [(1, "Z"), (2, "Z")]],
        )
        for bad, words in (
            (([2], [0, 0], [2, 2], [0, 1]), "once"),
            (([1], [5], [2], [0]), "qubit"),
            (([1], [0], [7], [0]), "letter"),
        ):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, words):
                Code(3, Corners(*map(np.array, bad)))
        with self.assertRaises(ValueError):
            Code(3, Corners(*map(np.array, good)), slots=[[0, 1], [0, 1]])

    def test_logicals(self):
        """logical.X[i] anticommutes with Z[i] alone, and every logical commutes with every check (every gauge for a subsystem code) and with its own kind, for every family. Derived logicals (surface, toric, XZZX, the five-qubit code; pure X and Z for CSS) and half given ones pair the same way."""
        for name, (code, k, _css) in families().items():
            with self.subTest(code=name):
                self.pairs(code, k or len(code.logical.X))
        for name, code, kk in (
            ("surface", surface(3), 1),
            ("toric", toric(3), 2),
            ("xzzx", surface(3).deform("H", on="odd"), 1),
        ):
            with self.subTest(derived=name):
                self.pairs(Code(code.num_qubits, code.checks), kk)
        derived = Code(9, surface(3).checks).logical
        self.assertTrue(set(repr(derived.X[0])[1:]) <= {"X", "I"} and set(repr(derived.Z[0])[1:]) <= {"Z", "I"})
        self.pairs(five(), 1)
        self.both(lambda b: self.silent(five().memory(3, b)))
        self.pairs(Code(9, surface(3).checks, logical_z=surface(3).logical.Z), 1)
        self.pairs(Code(9, surface(3).checks, logical_x=surface(3).logical.X), 1)

    def test_logical_weight(self):
        """The surface (both edges, unrotated) and toric logicals at d = 3 and 4 read d data qubits, in both bases."""
        for d in (3, 4):
            for code in (
                surface(d),
                surface(d, edge="odd"),
                surface(d, rotated=False),
                toric(d),
            ):
                with self.subTest(code=code.name, d=d):
                    exp = code.memory(1)
                    self.both(lambda b: self.assertEqual({len(recs) for _i, recs in exp[b].observables}, {d}))

    def test_two_logicals(self):
        """toric(3): "X" is both logicals in X (the same circuit as "XX"), "XZ" and "ZX" are silent, each memory has two observables."""
        code = toric(3)
        self.assertEqual(code.memory(2, "X").instructions, code.memory(2, "XX").instructions)
        self.assertEqual(code.memory(2, "Z").instructions, code.memory(2, "ZZ").instructions)
        for basis in ("X", "Z", "XZ", "ZX"):
            with self.subTest(basis=basis):
                c = code.memory(2, basis)
                self.assertEqual(len(c.observables), 2)
                self.silent(c)

    def test_hook_order(self):
        """On the even edge X faces read N order (NW, SW, NE, SE) and Z faces Z order, so hooks run across the logical; the odd edge swaps them. Faces keep distinct qubits and weight 2 or 4."""
        for edge, n_kind in (("even", "X"), ("odd", "Z")):
            code = surface(5, edge=edge)
            wrong = []
            for check in code.checks:
                touch = [q for q, _p in check]
                s = sorted(touch)
                want = [s[0], s[2], s[1], s[3]] if len(s) == 4 and check[0][1] == n_kind else s
                if touch != want:
                    wrong.append(check)
            self.assertEqual(wrong, [], f"edge {edge}")
            self.assertEqual(sorted({len({q for q, _p in c}) for c in code.checks}), [2, 4])

    def test_detector_coords(self):
        """The rotated code gives one distinct half-integer (x, y, t) per detector, t over 0..rounds, one (x, y) per check; the toric code gives none."""
        for d in (3, 5):
            for basis in BASES:
                with self.subTest(d=d, basis=basis):
                    c = surface(d).memory(d, basis)
                    xyt = c.detector_coords
                    xy = {(x, y) for x, y, _t in xyt}
                    self.assertEqual(len(set(xyt)), len(xyt))
                    self.assertEqual(len(xyt), len(c.detectors))
                    self.assertEqual(sorted({t for _x, _y, t in xyt}), list(range(d + 1)))
                    self.assertEqual(len(xy), d * d - 1)
                    self.assertTrue(all(2 * v == int(2 * v) for pair in xy for v in pair))
        self.both(lambda b: self.assertEqual(toric(3).memory(3, b).detector_coords, []))

    def test_variants_silent(self):
        """Each named deformation on all, odd and even qubits of either edge, and random per-qubit ones: silent in both bases with the undeformed counts."""
        rng = random.Random(13)
        cases = [(e, name, on) for e in ("even", "odd") for name in CLIFFORDS for on in ("all", "odd", "even")]
        cases += [("even", {q: rng.choice(sorted(CLIFFORDS)) for q in range(9)}, None) for _ in range(8)]
        for edge, what, on in cases:
            code = surface(3, edge=edge).deform(what, on)
            for basis in BASES:
                with self.subTest(edge=edge, what=what, on=on, basis=basis):
                    c = code.memory(2, basis)
                    self.assertEqual(counts(c), counts(surface(3, edge=edge).memory(2, basis)))
                    self.silent(c)

    def test_deform_map(self):
        """deform("H", on="odd") is the explicit map {odd-parity qubit: "H"}: the same circuit, instruction for instruction."""
        for rows, cols in ((3, 3), (4, 4), (2, 4)):
            code = surface(rows, cols)
            spelled = {q: "H" for q in range(code.num_qubits) if code.parity[q]}
            a, b = code.deform("H", on="odd").memory(2), code.deform(spelled).memory(2)
            self.both(lambda basis: self.assertEqual(a[basis].instructions, b[basis].instructions))

    def test_colour_family(self):
        """Hex colour, triangular and kagome: X and Z checks commute, the torus grows with the distance until it encodes a qubit, and a larger distance gives a heavier lightest logical in X and in Z; the colour code puts qubits on up and down triangles (parity)."""
        for fam in (hex_color, triangular, kagome):
            for d in (3, 4):
                with self.subTest(family=fam.__name__, d=d):
                    code = fam(d)
                    self.assertGreater(len(code.logical.X), 0)
                    self.assertGreaterEqual(code.num_qubits, 2 * d * d if fam is hex_color else 3 * d * d)
            for letter in BASES:
                with self.subTest(family=fam.__name__, logical=letter):
                    self.assertGreater(
                        lightest(getattr(fam(4).logical, letter)),
                        lightest(getattr(fam(3).logical, letter)),
                    )
        code = hex_color(3)
        self.assertEqual(sorted(set(code.parity)), [0, 1])
        self.assertEqual(sum(code.parity), code.num_qubits // 2)
        self.assertTrue(all(len(c) == 6 for c in code.checks))

    def test_triangular_kagome_dual(self):
        """Triangular and kagome are medial duals: the triangular code's X checks are the kagome code's Z checks and the reverse, on the same qubits, the lightest logicals swap with them, and the triangular X memory and the kagome Z memory are silent with as many detectors."""
        for d in (3, 4):
            tri, kag = triangular(d), kagome(d)
            with self.subTest(d=d):
                self.assertEqual(tri.num_qubits, kag.num_qubits)
                self.assertEqual(stabilisers(tri, "X"), stabilisers(kag, "Z"))
                self.assertEqual(stabilisers(tri, "Z"), stabilisers(kag, "X"))
                self.assertEqual(lightest(tri.logical.X), lightest(kag.logical.Z))
                self.assertEqual(lightest(tri.logical.Z), lightest(kag.logical.X))
                a, b = tri.memory(2, "X"), kag.memory(2, "Z")
                self.assertEqual(len(a.detectors), len(b.detectors))
                self.silent(a, 64)
                self.silent(b, 64)

    def test_algebraic_codes(self):
        """hypergraph_product of a ring is the toric-like k = 2 code on 18 qubits with weight-4 checks, of two rows [[1,1,0],[0,1,1]] with itself 13 qubits; bivariate_bicycle takes the 144 gross code's shape."""
        ring = hypergraph_product(RING3)
        self.assertEqual((ring.num_qubits, len(ring.checks)), (18, 18))
        self.assertEqual(sorted({len(c) for c in ring.checks}), [4])
        self.assertEqual(hypergraph_product([[1, 1, 0], [0, 1, 1]]).num_qubits, 3 * 3 + 2 * 2)
        gross = bivariate_bicycle(12, 12)
        self.assertEqual((gross.num_qubits, len(gross.checks)), (288, 288))
        self.assertEqual({len(c) for c in gross.checks}, {6})
        self.assertEqual(sorted(set(gross.parity)), [0, 1])

    def test_from_stabilisers(self):
        """The five-qubit code (non-CSS, every check mixed): k = 1, given logicals are honoured in every input form, 'XZZXI' = letter list = '-xzzxi'; bad inputs raise ValueError."""
        code = from_stabilisers(FIVE)
        self.assertEqual((code.num_qubits, len(code.checks), len(code.logical.X)), (5, 4, 1))
        self.assertTrue(all({p for _q, p in c} == {"X", "Z"} for c in code.checks if len(c) == 4))
        forms = [FIVE, [list(s) for s in FIVE], ["+" + FIVE[0].lower()] + FIVE[1:]]
        self.assertTrue(all(from_stabilisers(f).checks == code.checks for f in forms))
        mine = from_stabilisers(FIVE, {"X": ["XXXXX"], "Z": ["ZZZZZ"]})
        self.assertEqual(letters(mine.logical.X[0]), "XXXXX")
        self.assertEqual(
            letters(from_stabilisers(REP, ([["X", "X", "X"]], None)).logical.X[0]),
            "XXX",
        )
        for bad in (["ZZ", "IZZ"], ["ZQI", "IZZ"], ["III", "ZZI"], ["ZZI", "XII"]):
            with self.assertRaises(ValueError, msg=f"{bad}"):
                from_stabilisers(bad)
        with self.assertRaises(ValueError):
            from_stabilisers(REP, {"X": ["XXI"], "Z": ["ZZZ"]}).logical
        with self.assertRaises(ValueError):
            from_stabilisers(REP, {"Z": ["ZIZ"]}).logical

    def test_bacon_shor(self):
        """d = 3 Bacon-Shor: 12 weight-2 gauges, each read by a weight-2 measurement, never the weight-6 stabiliser, 4 stabilisers each the product of 3 gauges (detectors are products), bare logicals of weight 3 in X and Z, and 4 detectors a round in both bases. S on every qubit turns the XX gauges into YY, an abelian gauge group is its own centre, and d = 4 has 6 stabilisers."""
        code = bacon_shor(3)
        self.assertEqual({len(c) for c in code.checks}, {2})
        self.assertEqual(sorted(len(s) for s in code.detect), [3, 3, 3, 3])
        self.assertEqual(
            (len(code.logical.X), lightest(code.logical.X), lightest(code.logical.Z)),
            (1, 3, 3),
        )
        for basis in BASES:
            for rounds in (1, 2, 4):
                with self.subTest(basis=basis, rounds=rounds):
                    c = code.memory(rounds, basis)
                    partners = defaultdict(set)
                    for name, targets, _arg in c.instructions:
                        if name in ("CX", "CZ"):
                            for a, b in zip(targets[::2], targets[1::2]):
                                if (a >= code.num_qubits) != (b >= code.num_qubits):
                                    partners[max(a, b)].add(min(a, b))
                    self.assertEqual(len(partners), len(code.checks))
                    self.assertEqual({len(v) for v in partners.values()}, {2})
                    self.assertEqual(len(c.detectors), 4 * rounds)
        checks = code.deform("S", on="all").checks
        self.assertEqual(
            sorted("".join(sorted({p for _q, p in c})) for c in checks),
            ["Y"] * 6 + ["Z"] * 6,
        )
        self.assertEqual({len(c) for c in checks}, {2})
        self.assertEqual(from_gauges(REP).detect, [[0], [1]])
        self.assertEqual(len(bacon_shor(4).detect), 2 * 3)

    def test_bad_arguments(self):
        """ValueError for a wrong size, distance, edge, rounds or basis, an unknown deformation or pattern, an off-code qubit, checks that do not commute or repeat a qubit, logicals that do not pair, codes that are not deformations of one code, reset=False on a changing code, stacks of unlike patches, and chains that cannot run."""
        z2 = [[(0, "Z"), (1, "Z")]]
        one, two = stack([surface(3)]), stack([surface(3)] * 2)
        cases = (
            lambda: surface(),
            lambda: surface(3, 3, 3),
            lambda: surface(1),
            lambda: surface(3, edge="diagonal"),
            lambda: surface(3, rotated=False, edge="odd"),
            lambda: repetition(1),
            lambda: toric(1),
            lambda: surface(3).memory(0),
            lambda: surface(3).memory(2, "Y"),
            lambda: surface(3).memory(2, "XZ"),
            lambda: toric(3).memory(2, "XY"),
            lambda: toric(3).memory(2, "XXX"),
            lambda: surface(3).deform("Q"),
            lambda: surface(3).deform({99: "H"}),
            lambda: surface(3).deform("H", on="sideways"),
            lambda: Code(2, [[(0, "X")], [(0, "Z")]]).memory(1),
            lambda: Code(3, [[(0, "Z"), (0, "Z")]]),
            lambda: Code(3, [[(0, "Q")]]),
            lambda: Code(2, z2, logical_x=[[(0, "X"), (1, "X")]], logical_z=z2).logical,
            lambda: Code(2, z2, logical_x=[[(0, "X")]], logical_z=[[(0, "Z")]]).logical,
            lambda: cdsc(3, pattern="sideways"),
            lambda: cdsc(3, pattern=[]),
            lambda: Varying([surface(3), surface(4)]),
            lambda: Varying([surface(3), surface(3, edge="odd")]),
            lambda: cdsc(3, pattern=["xzzx", "xy"]).memory(2, "X", reset=False),
            lambda: cdsc(3, pattern=["xzzx", "xy"]).memory(2, "Z", reset=False),
            lambda: cdsc(3, pattern=["xzzx", "xy"]).memory(2, reset=False),
            lambda: stack([surface(3), surface(5)]).graph([(0, 1)], basis="X"),
            lambda: stack([surface(4), surface(2, 8)]).graph([(0, 1)], basis="X"),
            lambda: stack([surface(3)] * 3).graph([(0, 1), (1, 2)], basis="X"),
            lambda: stack([toric(3)]).graph([], basis="X"),
            lambda: one.chain([("S", 0)], "Z", basis="Z"),
            lambda: stack([surface(3, 5, rotated=False)]).chain([("S", 0)], "Z", basis="Z"),
            lambda: stack([surface(3, rotated=False).deform("H", "odd")]).chain([("S", 0)], "Z", basis="Z"),
            lambda: one.chain([("T", 0)], "Z", basis="Z"),
            lambda: two.chain([("CX", 0, 0)], "Z", basis="Z"),
            lambda: two.chain([("CX", 0)], "Z", basis="Z"),
            lambda: two.chain([("H", 2)], "Z", basis="Z"),
            lambda: one.chain([("H", 0)], "Z", basis="Z"),
            lambda: one.chain([], "Q", basis="Z"),
            lambda: two.chain([("CZ", 0, 1)], "XZ", basis="XZ"),
        )
        for i, build in enumerate(cases):
            with self.subTest(case=i), self.assertRaises(ValueError):
                build()


class Stack(Silent):
    def test_patterns_silent(self):
        """Every named pattern and a dict deform the surface code; each memory is silent in both bases with the surface code's counts."""
        plain = surface(3).memory(2)
        for pattern in ("surface", "xzzx", "zxxz", "xy", "random", {0: "SH", 4: "HS"}):
            c = cdsc(3, pattern=pattern, seed=2).memory(2)
            for basis in BASES:
                with self.subTest(pattern=str(pattern), basis=basis):
                    self.silent(c[basis])
                    self.assertEqual(counts(c[basis]), counts(plain[basis]))

    def test_varying_silent(self):
        """A schedule of deformations, named or any Clifford on every qubit every round: the memory is silent in both bases with the fixed code's counts; one code alone is Code.memory."""
        for schedule in (
            ["xzzx", "zxxz"],
            ["surface", "xy", "random", {0: "SH", 4: "HS"}],
            custom(5),
        ):
            code = cdsc(3, pattern=schedule, seed=3)
            self.assertIsInstance(code, Varying)
            c, fixed = code.memory(5), cdsc(3).memory(5)
            for basis in BASES:
                with self.subTest(schedule=len(schedule), basis=basis):
                    self.silent(c[basis])
                    self.assertEqual(counts(c[basis]), counts(fixed[basis]))
        one = Varying([cdsc(3)]).memory(3, "X")
        self.assertEqual(one.instructions, cdsc(3).memory(3, "X").instructions)

    def test_stack_silent(self):
        """A 3 x 3 stack of surface, XZZX and custom changing patches: its memory and its graph state are silent in both bases, the graph with 5 X and 4 Z stabilisers. Over 4 patches a logical GHZ state read in X and Z and a logical cluster state read X Z X Z and Z X Z X are silent with every stabiliser read."""
        patches = [surface(3), cdsc(3), cdsc(3, pattern=custom(3, seed=4))] * 3
        dev = stack(patches)
        self.assertEqual((dev.num_qubits, len(dev.logical.X)), (81, 9))
        for basis in BASES:
            with self.subTest(basis=basis):
                self.silent(dev.memory(3, basis))
                g = dev.graph(EDGES, rounds=2, basis=basis)
                self.silent(g)
                self.assertEqual(len({i for i, _r in g.observables}), 5 if basis == "X" else 4)
        for read, c in logical_states().items():
            with self.subTest(read=read):
                self.silent(c)
                self.assertEqual(len({i for i, _r in c.observables}), {"X": 1, "Z": 3}.get(read, 2))

    def test_gates_logical(self):
        """H (rotated, unrotated), fold S, CX and CZ on patches turned alike or unalike by H (unalike CX, alike CZ: unrotated, paired by the transpose), d = 3 and 5, noiseless: for every input X, Y, Z per patch and every readout letter per patch, each stabiliser of the gates' image of the input that the readout reads is silent; a Y prep or readout (one fault flips it unseen) warns."""
        from qliff.codes.stack import _readable

        for d in (3, 5):
            for name, (patches, steps) in gates(d).items():
                dev, k = stack(patches), len(patches)
                flat = [g for s in steps for g in ([s] if isinstance(s[0], str) else s)]
                for prep, read in product(map("".join, product("XYZ", repeat=k)), repeat=2):
                    if _readable(prep, flat, read):
                        with self.subTest(d=d, gate=name, prep=prep, read=read):
                            with warnings.catch_warnings(record=True) as got:
                                warnings.simplefilter("always")
                                c = dev.chain(steps, prep, basis=read)
                            self.assertEqual(bool(got), "Y" in prep + read)
                            self.silent(c, 64)


class Surgery(Case):
    def test_silent(self):
        """Without noise no detector fires and no observable flips: ZZ and XX merges, the CNOT, the 2 x 2 concatenation, and a GHZ state of four patches by `chain`, d = 2 and 3, every input state, both bases. The joint outcome is an observable only in its own letter. The GHZ state reads one observable in X (X0 X1 X2 X3) and three in Z (Z0 Z1, Z0 Z2, Z0 Z3)."""
        for d in (2, 3):
            ghz = [("ZZ", k, k + 1) for k in range(3)]
            builds = {
                "concat": surgery.concat(d, rounds=2),
                "ghz": surgery.chain(d, [ghz], "X"),
            }
            for s in STATES:
                builds[f"cnot {s}"] = surgery.cnot(d, state=s)
                for joint in ("ZZ", "XX"):
                    builds[f"{joint} {s}"] = surgery.merge(d, joint=joint, state=s)
            for name, exp in builds.items():
                for basis in BASES:
                    with self.subTest(d=d, build=name, basis=basis):
                        c = exp[basis]
                        shot = c.sample(64, seed=1)
                        self.assertFalse(shot.detectors.any())
                        self.assertFalse(shot.observables.any())
                        if name[:2] in ("ZZ", "XX"):
                            self.assertEqual(
                                len({i for i, _r in c.observables}),
                                3 if basis == name[0] else 1,
                            )
                        if name == "ghz":
                            self.assertEqual(
                                len({i for i, _r in c.observables}),
                                1 if basis == "X" else 3,
                            )

    def test_joint_outcome(self):
        """The decoded joint outcome on noiseless runs is the inputs' parity for all four input states, ZZ in Z and XX in X, d = 3 and 5. The CNOT's observables read its truth table in both bases: c and c + t in Z, c and t in X."""
        for d in (3, 5):
            for joint in ("ZZ", "XX"):
                for s in STATES:
                    with self.subTest(d=d, joint=joint, state=s):
                        c = surgery.merge(d, joint=joint, basis=joint[0], state=s)
                        shots = c.sample(32, seed=2)
                        got = raw(shots, c, 2) ^ mwpm(shots, prior=c.noise(si1000()).dem()).predictions[:, 2]
                        self.assertTrue((got == int(s[0]) ^ int(s[1])).all())
            for basis in BASES:
                for s in STATES:
                    with self.subTest(d=d, cnot=s, basis=basis):
                        c, (a, b) = surgery.cnot(d, basis=basis, state=s), map(int, s)
                        shots = c.sample(32, seed=3)
                        want = (a, a ^ b) if basis == "Z" else (a, b)
                        self.assertEqual(
                            [set(raw(shots, c, i).tolist()) for i in (0, 1)],
                            [{want[0]}, {want[1]}],
                        )

    def test_distance(self):
        """Circuit distance under SI1000 is d for the ZZ merge and the CNOT, d = 3 and 5, both bases."""
        for d in (3, 5):
            for name, exp in (("merge", surgery.merge(d)), ("cnot", surgery.cnot(d))):
                for basis in BASES:
                    with self.subTest(d=d, build=name, basis=basis):
                        self.assertEqual(distance(exp[basis].noise(si1000())).weight, d)


class TGate(Case):
    def test_clifford_circuits_keep_the_frame_path(self):
        """A circuit without T stays on the frame path, unweighted; T, and T at a Clifford angle (T T = S), as said."""
        c = Circuit().H(0).CX(0, 1).S(1)
        c.M(0, 1)
        self.assertEqual(c.program().path(), "frame")
        self.assertFalse(c.sample(10, seed=1).weighted)
        t = Circuit().H(0).T(0)
        t.M(0)
        self.assertEqual(t.program().path(), "shot")
        self.assertEqual([i[0] for i in Circuit().RZ(0, math.pi / 2).instructions], ["S"])
