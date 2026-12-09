"""Turn, Stark, ZZ and a shared Detune, exact: coherent errors in stabiliser form (qliff/noise/rotation.py, its walk crates/dem/src/turn.rs) against state vectors and closed forms, through the map's prices, its causes and the program's chains."""

import math
import os
import tempfile

import numpy as np

from qliff import Circuit, _abi
from qliff.codes import repetition
from qliff.noise import ZZ, Detune, Stark, Turn

from .._dense import H, I, S, X, Y, Z
from .._nchan import READ, T, ZETA, turn_ramsey, zz_ramsey
from ..harness import BASES, Case, f32

PAULI = {"I": I, "X": X, "Y": Y, "Z": Z}
GATE = {"H": H, "S": S, "X": X, "Z": Z}


def ghz_x():
    return (
        Circuit(4)
        .R(0, 1, 2, 3)
        .H(0)
        .CX(0, 1)
        .CX(1, 2)
        .CX(2, 3)
        .H(0, 1, 2, 3)
        .tick()
        .M(0, 1, 2, 3)
        .detector(-4, -3, -2, -1)
    )


def law_dets(dem, D):
    p = np.zeros(2**D)
    p[0] = 1.0
    for q, dets, _o in dem.mechanisms:
        m = sum(1 << d for d in dets)
        p = (1 - q) * p + q * p[np.arange(2**D) ^ m]
    return p


def one_site_law(dem, D):
    p = np.zeros(2**D)
    for q, dets, _o in dem.mechanisms:
        p[sum(1 << d for d in dets)] += q
    p[0] = 1 - p[1:].sum()
    return p


def dense2(c, row):
    k = PAULI
    h = (
        row[0] * np.kron(k["Z"], k["Z"])
        + row[1] * np.kron(k["Z"], k["I"])
        + row[2] * np.kron(k["I"], k["Z"])
        + row[3] * (np.kron(k["X"], k["X"]) + np.kron(k["Y"], k["Y"])) / 2
    )
    val, vec = np.linalg.eigh(h)
    err = (vec * np.exp(-0.5j * val)) @ vec.conj().T
    one = {"H": GATE["H"], "X": k["X"], "Z": k["Z"]}
    two = {
        "CZ": np.diag([1, 1, 1, -1.0]),
        "CX": np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1], [0, 0, 1, 0]]),
    }
    psi = np.array([1, 0, 0, 0], complex)
    for name, targets, _arg in c:
        if name in two:
            psi = err @ two[name] @ psi
        elif name in one:
            for q in targets:
                psi = (np.kron(one[name], np.eye(2)) if q == 0 else np.kron(np.eye(2), one[name])) @ psi
    p = np.abs(psi) ** 2
    return np.array([p[0], p[2], p[1], p[3]])


class TurnTests(Case):
    def test_one_qubit_turns_add(self):
        """One qubit's turns through gates that keep its axis add, in both axes: sin^2(n theta / 2), not n flips; an X (or Z) gate reverses what follows, so +1 - 1 is no error at all; the twirl is n sin^2(theta / 2); with no read after them, expect gives -cos(n theta) on the final state."""
        th = 0.2
        for axis, keep in (("Z", "Z"), ("X", "X")):
            with self.subTest(axis=axis):
                n = 4 if axis == "Z" else 3
                d = turn_ramsey(axis, [keep] * 3).noise(Turn(th, axis)).dem()
                self.assertAlmostEqual(
                    sum(p for p, _d, _o in d.mechanisms),
                    math.sin(n * th / 2) ** 2,
                    places=7,
                )  # the error table stores rates as f32
                d = turn_ramsey(axis, [keep] * 3).noise(Turn(th, axis).twirl()).dem()
                self.assertGreater(math.sin(n * th / 2) ** 2, 2 * sum(p for p, _d, _o in d.mechanisms))
                net = Circuit(1).R(0).X(0).Z(0) if axis == "X" else Circuit(1).R(0).H(0).X(0).H(0)
                net = net.M(0).detector(-1)
                self.assertEqual(len(net.noise(Turn(th, axis)).dem().mechanisms), 0)
                bare = Circuit(1).R(0)
                for g in ["H", *[keep] * 3, "H"] if axis == "Z" else [keep] * 3:
                    getattr(bare, g)(0)
                self.assertAlmostEqual(
                    bare.noise(Turn(th, axis)).expect("Z", stratify=True),
                    -math.cos(n * th),
                    places=6,
                )

    def test_turns_join_across_qubits(self):
        """A GHZ state's Z-turns are one sum (Z Z is a stabiliser), read in X: sin^2((2 t0 + 2 t1 + 2 t2 + t3) / 2), what the state vector gives; the twirl is far below."""
        t = np.array([0.05, 0.08, 0.11, 0.14])
        want = math.sin((2 * t[0] + 2 * t[1] + 2 * t[2] + t[3]) / 2) ** 2
        got = ghz_x().noise(Turn(t, "Z")).dem()
        self.assertAlmostEqual(
            sum(p for p, _d, _o in got.mechanisms), want, places=7
        )  # the error table stores rates as f32
        self.assertLess(
            sum(p for p, _d, _o in ghz_x().noise(Turn(t, "Z").twirl()).dem().mechanisms),
            0.3 * want,
        )

    def test_fast_and_slow_parts(self):
        """The fast part is a Pauli of (1 - exp(-f^2 / 2)) / 2 at every gate, its own twirl; the slow part is priced at E[sin^2(n theta / 2)] = (1 - cos(n mu) exp(-n^2 sigma^2 / 2)) / 2 by its Gauss-Hermite chain, at a zero mean too, about X and about Z."""
        f = 0.3
        fast = turn_ramsey("Z", ["Z"] * 3).noise(Turn(0.0, "Z", fast=f)).dem()
        np.testing.assert_allclose(
            sorted(p for p, _d, _o in fast.mechanisms),
            sorted(turn_ramsey("Z", ["Z"] * 3).noise(Turn(0.0, "Z", fast=f).twirl()).dem().p),
            rtol=1e-12,
        )
        q = -math.expm1(-f * f / 2) / 2
        flips = np.prod([1 - 2 * p for p, d, _o in fast.mechanisms if d])
        self.assertAlmostEqual(
            (1 - flips) / 2, (1 - (1 - 2 * q) ** 4) / 2, places=7
        )  # the error table stores rates as f32
        mu, sigma = 0.2, 0.1
        c = turn_ramsey("Z", ["Z"] * 3).noise(Turn(mu, "Z", sigma=sigma))
        self.assertAlmostEqual(
            float(c.dem().p[0]),
            (1 - math.cos(4 * mu) * math.exp(-16 * sigma**2 / 2)) / 2,
            places=9,
        )
        for axis, n in (("X", 3), ("Z", 4)):
            with self.subTest(axis=axis):
                c = turn_ramsey(axis, [axis] * 3).noise(Turn(0.0, axis, sigma=0.2))
                self.assertAlmostEqual(
                    float(c.dem().p.sum()),
                    -math.expm1(-((n * 0.2) ** 2) / 2) / 2,
                    places=7,
                )

    def test_one_qubit_any_axis(self):
        """A turn about a general axis after every gate of one qubit (X, H, S, S, H, in both bases): the turns are one rotation, so the read's site has the exact Pauli parts u_X^2 and u_Y^2 of the 2 x 2 product as exclusive branches, and its law is the exact flip; the twirl is far off."""
        n, th = np.array([0.48, -0.36, 0.8]), 0.3
        turn = math.cos(th / 2) * PAULI["I"] - 1j * math.sin(th / 2) * sum(v * PAULI[k] for v, k in zip(n, "XYZ"))
        for basis in BASES:
            with self.subTest(basis=basis):
                gates = (["H"] if basis == "X" else []) + ["X", "H", "S", "S", "H"] + (["H"] if basis == "X" else [])
                c = Circuit(1).R(0)
                for g in gates:
                    getattr(c, g)(0)
                c = c.M(0).detector(-1)
                ideal, noisy = PAULI["I"], PAULI["I"]
                for g in gates:
                    ideal, noisy = GATE[g] @ ideal, turn @ GATE[g] @ noisy
                err = noisy @ ideal.conj().T
                u = [abs(np.trace(err @ PAULI[k])) / 2 for k in "XY"]
                law = lambda dem: (1 - np.prod([1 - 2 * p for p, d, _o in dem.mechanisms if d])) / 2  # noqa: E731
                got = law(c.noise(Turn(th * n, "XYZ")).dem())
                flip = abs((noisy @ np.array([1, 0]))[1]) ** 2
                self.assertAlmostEqual(flip, u[0] ** 2 + u[1] ** 2, places=12)
                self.assertAlmostEqual(got, flip, places=7)  # the error table stores rates as f32
                self.assertGreater(
                    abs(law(c.noise(Turn(th * n, "XYZ").twirl()).dem()) - flip),
                    0.1 * flip,
                )

    def test_vector_and_axis_forms(self):
        """A rotation vector along one axis is that axis's Turn (mean, slow and fast parts: the same map), and one vector for all is the same row per qubit, on a memory in both bases."""

        def check(basis):
            c = repetition(3).memory(2)[basis]
            n = c.num_qubits
            for k, axis in enumerate("XYZ"):
                v = np.eye(3)[k] * 0.07
                one = c.noise(Turn(0.07, axis, sigma=0.03, fast=0.05)).dem()
                vec = c.noise(Turn(v, "XYZ", sigma=0.03, fast=0.05)).dem()
                self.assertEqual([m[1:] for m in one.mechanisms], [m[1:] for m in vec.mechanisms])
                np.testing.assert_allclose(vec.p, one.p, rtol=1e-12, atol=1e-15)
            v = np.array([0.03, -0.02, 0.05])
            np.testing.assert_allclose(
                c.noise(Turn(np.tile(v, (n, 1)), "XYZ")).dem().p,
                c.noise(Turn(v, "XYZ")).dem().p,
                rtol=1e-12,
            )

        self.both(check)

    def test_fast_per_axis(self):
        """With several axes, fast may give one spread per axis, as mu gives its vector: about the mean's own axis it is that axis's fast part (the same law of the read), and a spread about another axis is that axis's own Pauli of (1 - exp(-f^2 / 2)) / 2 at every gate: a Z spread never flips a read in Z, an X spread on a Z Ramsey flips it only at its last H, about X and about Z."""
        f, m = 0.3, 1e-3
        q = -math.expm1(-f * f / 2) / 2
        law = lambda dem: (1 - np.prod([1 - 2 * p for p, d, _o in dem.mechanisms if d])) / 2  # noqa: E731
        for axis, other in (("X", "Z"), ("Z", "X")):
            with self.subTest(axis=axis):
                c = turn_ramsey(axis, [axis] * 3)
                v, e = np.eye(3)["XYZ".index(axis)] * m, np.eye(3)["XYZ".index(other)]
                self.assertAlmostEqual(
                    law(c.noise(Turn(v, "XYZ", fast=v / m * f)).dem()),
                    law(c.noise(Turn(m, axis, fast=f)).dem()),
                    places=7,
                )
                plain = law(c.noise(Turn(v, "XYZ")).dem())
                hit = 0.0 if axis == "X" else q
                self.assertAlmostEqual(
                    law(c.noise(Turn(v, "XYZ", fast=e * f)).dem()),
                    (1 - (1 - 2 * plain) * (1 - 2 * hit)) / 2,
                    places=7,
                )

    def test_two_qubit_turns(self):
        """A two-qubit gate's own error (pair=: a wrong conditional phase, a phase on each qubit, a partial swap, alone and together) on two CZ or two CX in a row, read in both bases: the turns are one 4 x 4 rotation, one site whose branches (the elements of one error on the state, added as amplitudes) are the exact law of the state vector; the twirl of all four together is far off."""
        for gate in ("CZ", "CX"):
            for basis in BASES:
                for row in (
                    (0.3, 0, 0, 0),
                    (0, 0.3, 0, 0),
                    (0, 0, 0.3, 0),
                    (0, 0, 0, 0.3),
                    (0.2, 0.1, -0.15, 0.25),
                ):
                    with self.subTest(gate=gate, basis=basis, row=row):
                        c = Circuit(2).R(0, 1)
                        pre = ["H"] if basis == "X" else []
                        pre += ["H"] if gate == "CZ" else []
                        for g in pre:
                            getattr(c, g)(0, 1) if gate == "CZ" else getattr(c, g)(0)
                        getattr(c, gate)(0, 1)
                        getattr(c, gate)(0, 1)
                        for g in pre[::-1]:
                            getattr(c, g)(0, 1) if gate == "CZ" else getattr(c, g)(0)
                        c = c.M(0, 1).detector(-2).detector(-1)
                        want = dense2(c, row)
                        noisy = c.noise(Turn(np.zeros((2, 3)), "XYZ", pair=row))
                        self.assertLessEqual(noisy.program().n_sites, 1)
                        np.testing.assert_allclose(one_site_law(noisy.dem(), 2), want, rtol=0, atol=1e-8)  # f32 rates
                        if all(row) and want[0] < 1:
                            twirl = law_dets(
                                c.noise(Turn(np.zeros((2, 3)), "XYZ", pair=row).twirl()).dem(),
                                2,
                            )
                            self.assertGreater(np.max(np.abs(twirl - want)), 0.1 * (1 - want[0]))

    def test_coin_products_keep_the_sites(self):
        """A turn after the pair gates reads the detectors (its relations), and a map whose coin products stand at their first coin prices the circuit's own sites: on a distance-3 surface memory, each two-record detector split into its two records, the map builds, and the 4 coin pairs come back as products."""
        from qliff.codes import surface
        from qliff.dem import _with_detectors

        exp, turn = surface(3).memory(2), Turn(np.full(3, 0.05), "XYZ").after("2q")
        for basis in BASES:
            with self.subTest(basis=basis):
                c, got = exp[basis], 0
                d = list(c.detectors)
                for i in (k for k, x in enumerate(d) if len(x) == 2):
                    got += len(_with_detectors(c, d[:i] + [d[i][:1], d[i][1:]] + d[i + 1 :]).noise(turn).dem().products)
                self.assertEqual(got, 4)

    def test_refusals(self):
        """Turn takes one to three different axes of X, Y, Z, not ZZ; a rotation vector of the wrong length, a random part on a qubit with no axis, a conditioned Clifford other than a Pauli and a negative sigma are refused."""
        for bad in ("ZZ", "XX", "W", ""):
            with self.assertRaises(ValueError):
                Turn(0.1, bad)
        with self.assertRaises(ValueError):
            turn_ramsey("Z", ["Z"]).noise(Turn((0.1, 0.2), "XYZ")).program()
        with self.assertRaises(ValueError):
            turn_ramsey("Z", ["Z"]).noise(Turn((0.0, 0.0), "XZ", fast=0.1)).program()
        c = Circuit(2).R(0, 1).H(0).M(0).H(1, when=-1).M(1).detector(-1)
        with self.assertRaises(ValueError):
            c.noise(Turn(0.1, "Z")).program()
        with self.assertRaises(ValueError):
            turn_ramsey("Z", ["Z"]).noise(Turn(0.1, "Z", sigma=-1.0)).program()


class StarkTests(Case):
    def test_ramsey(self):
        """A qubit in |+> waits beside two reads of its neighbour and is read in X: P(1) = sin^2(phi) exactly (two turns of phi add as amplitudes)."""
        c = Circuit(2).R(0, 1).CZ(0, 1).H(0).tick().M(1).tick().M(1).tick().H(0).M(0).detector(-1)
        for phi in (0.4, 1.3, 2.5):
            self.assertAlmostEqual(c.noise(Stark(phi)).dem().mechanisms[0][0], math.sin(phi) ** 2, places=5)


class ZZTests(Case):
    def test_ramsey_beside_a_read_neighbour(self):
        """A qubit in |+> beside a neighbour an M read is priced at P(1) sin^2(zeta L / 2), L its wait through the read and after: 1, 0 and a coin; in |0> it never flips (a phase). The program takes the frame path, the per-shot one with a spare conditioned gate."""
        p = math.sin(ZETA * (READ + T) / 2) ** 2

        def check(basis):
            for state, odds in (("1", 1.0), ("0", 0.0), ("+", 0.5)):
                for slow in (False, True):
                    self.assertEqual(
                        zz_ramsey(basis, state, slow).noise(ZZ(ZETA)).program().path(),
                        "shot" if slow else "frame",
                    )
                got = zz_ramsey(basis, state).noise(ZZ(ZETA)).dem().p
                if basis == "X":
                    np.testing.assert_allclose(got, [odds * f32(p)], rtol=1e-12)
                else:
                    self.assertEqual(float(got.sum()), 0.0)

        self.both(check)

    def test_turns_add_as_amplitudes(self):
        """Two neighbours at 1 turn a qubit by the sum, sin^2(zeta L), not two flips; an X on it turns what follows the other way (a net 0 never flips); an X on the neighbour stops its turn."""
        both = math.sin(ZETA * (READ + T)) ** 2
        p = math.sin(ZETA * (READ + T) / 2) ** 2
        self.assertGreater(both, 1.9 * 2 * p * (1 - p))
        c = Circuit(3).R(0, 1, 2).H(1).CZ(0, 1).CZ(1, 2).X(0, 2).tick().M(0, 2).tick(T).H(1).M(1).detector(-1)
        np.testing.assert_allclose(c.noise(ZZ(ZETA)).dem().p, [f32(both)], rtol=1e-12)
        c = Circuit(2).R(0, 1).H(0).CZ(0, 1).X(1).tick().M(1).tick(T).X(0).tick(READ + T).H(0).M(0).detector(-1)
        self.assertEqual(float(c.noise(ZZ(ZETA)).dem().p.sum()), 0.0)
        c = Circuit(2).R(0, 1).H(0).CZ(0, 1).X(1).tick().M(1).tick(T).X(1).tick(T).H(0).M(0).detector(-1)
        np.testing.assert_allclose(c.noise(ZZ(ZETA)).dem().p, [f32(p)], rtol=1e-12)

    def test_the_map_and_its_causes(self):
        """The map prices a stretch at its mean over the reads it conditions on (each a fixed bit or a fair coin), and fit's causes (`DemStructure.terms`) are the same numbers."""
        c = Circuit(3).R(0, 1, 2).H(0).CZ(0, 1).CZ(0, 2).X(1).H(2).tick().M(1, 2).tick(T).H(0).M(0)
        c.detector(-1)
        c = c.noise(ZZ(ZETA))
        a, ab = ZETA * (READ + T), 2 * ZETA * (READ + T)
        want = 0.5 * math.sin(a / 2) ** 2 + 0.5 * math.sin(ab / 2) ** 2
        top = max(math.sin(a / 2) ** 2, math.sin(ab / 2) ** 2)
        want *= f32(top) / top
        np.testing.assert_allclose(c.dem().p, [want], rtol=1e-12)
        w = _abi.from_bytes(c.dem()._structure.terms(c.program())[1], "f8")
        np.testing.assert_allclose(sorted(w[w > 0]), [want], rtol=1e-12)

    def test_refusals_and_numbers(self):
        """ZZ refuses a stretch that reads more than 8 measurements and a re-aim, and says what it leaves out (a read listed after the op that ends the wait); zeta by pair reaches each pair (a pair it lacks at 0); zeta 0 writes nothing."""
        c = Circuit(2).R(0, 1).H(0).CZ(0, 1)
        for _ in range(9):
            c.tick().H(1).M(1).tick(T)
        c.H(0).M(0)
        c.detector(-1)
        with self.assertRaisesRegex(ValueError, "at most 8"):
            c.noise(ZZ(ZETA)).program()
        late = Circuit(3).R(0, 1, 2).H(0).CZ(0, 1).X(2).X(2).X(2).CX(2, 0).M(1).H(0).M(0)
        late.detector(-1)
        with self.assertWarnsRegex(UserWarning, "leaves out 1 waits"):
            late.noise(ZZ(ZETA)).program()
        with self.assertRaises(ValueError):
            zz_ramsey("X", "1").noise(ZZ(ZETA).after("CX")).program()
        c = Circuit(3).R(0, 1, 2).H(1).CZ(0, 1).CZ(1, 2).X(0, 2).tick().M(0, 2).tick(T).H(1).M(1)
        c.detector(-1)
        np.testing.assert_allclose(
            c.noise(ZZ({(0, 1): ZETA})).dem().p,
            [f32(math.sin(ZETA * (READ + T) / 2) ** 2)],
            rtol=1e-12,
        )
        self.assertEqual(c.noise(ZZ(0.0)).program().n_sites, 0)


class SharedDetuneTests(Case):
    def test_map_memory_and_number_file(self):
        """Shared, the map is told each stretch's own mean (as unshared); a finite memory redraws the one offset; a device keeps shared=True through its number file, the same shots."""
        from qliff.devices import Device
        from qliff.noise.base import Layout

        c = Circuit(2).R(0, 1).H(0, 1).tick(1e-6).H(0, 1).M(0, 1)
        c.detector(-2).detector(-1)
        np.testing.assert_allclose(
            c.noise(Detune(4e5, shared=True)).dem().p,
            c.noise(Detune(4e5)).dem().p,
            rtol=1e-12,
        )
        self.assertEqual(c.noise(Detune(4e5, shared=True)).program().n_chains, 1 + 2)
        self.assertEqual(c.noise(Detune(4e5)).program().n_chains, 2 + 2)
        self.assertEqual(c.noise(Detune(4e5, memory=1e-6, shared=True)).program().n_chains, 1 + 2)
        dev = Device(
            Detune(np.array([1e5, 2e5]), shared=True),
            name="ions",
            layout=Layout(2, [(0, 1)]),
            source="a test",
            date="2026-11-15",
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "ions.json")
            dev.save(path)
            back = Device.load(path)
        a, b = (c.noise(d).sample(20_000, seed=11).detectors for d in (dev, back))
        np.testing.assert_array_equal(a, b)
        self.assertIn("shared=True", repr(back))
