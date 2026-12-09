"""Simulator and PauliString: gate groups, measurement, teleportation, expectations."""

import random

import qliff
from qliff import Circuit, PauliString, Simulator
from qliff.pauli import canonicalize

from ..harness import Case


class TableauTests(Case):
    def test_gate_groups(self):
        """Gates map stabilizer groups: |0>, |000>, H, S, Z, Y, S_DAG, Bell, GHZ via flattened CX pairs, CZ on |++>, SWAP."""
        cases = [
            (Simulator(1), "+Z"),
            (Simulator(3), "+ZII +IZI +IIZ"),
            (Simulator(1).H(0), "+X"),
            (Simulator(1).H(0).S(0), "+Y"),
            (Simulator(1).H(0).Z(0), "-X"),
            (Simulator(1).Y(0), "-Z"),
            (Simulator(1).H(0).S(0).S_DAG(0), "+X"),
            (Simulator(2).H(0).CX(0, 1), "+XX +ZZ"),
            (Simulator(3).H(0).CX(0, 1, 1, 2), "+XXX +ZZI +IZZ"),
            (Simulator(2).H(0).H(1).CZ(0, 1), "+XZ +ZX"),
            (Simulator(2).H(0).SWAP(0, 1), "+ZI +IX"),
        ]
        for sim, gens in cases:
            want = canonicalize([PauliString.parse(g) for g in gens.split()])
            self.assertEqual(sim.canon(), want, msg=f"group must be {gens}")

    def test_random_clifford_inverse(self):
        """A random Clifford followed by its inverse returns to |0...0>."""
        rng = random.Random(7)
        n = 6
        s = Simulator(n)
        ops = []
        for _ in range(120):
            k = rng.random()
            if k < 0.67:
                op = ("H" if k < 0.34 else "S", rng.randrange(n))
            else:
                op = ("CX", *rng.sample(range(n), 2))
            getattr(s, op[0])(*op[1:])
            ops.append(op)
        for name, *qubits in reversed(ops):
            getattr(s, "S_DAG" if name == "S" else name)(*qubits)
        self.assertEqual(s.canon(), Simulator(n).canon(), msg="must return to |0...0>")


class StandardTests(Case):
    def test_teleport(self):
        """Teleporting |0>, |1>, |+>, |-> through a Bell pair gives <Z> or <X> = +-1 on q2."""
        cases = [
            (lambda s: s, "IIZ", 1),
            (lambda s: s.X(0), "IIZ", -1),
            (lambda s: s.H(0), "IIX", 1),
            (lambda s: s.H(0).Z(0), "IIX", -1),
        ]
        for prepare, obs, want in cases:
            for seed in range(12):
                sim = prepare(Simulator(3, seed=seed))
                sim.H(1).CX(1, 2).CX(0, 1).H(0)
                if sim.M(1) == 1:
                    sim.X(2)
                if sim.M(0) == 1:
                    sim.Z(2)
                self.assertEqual(sim.peek(obs), want, msg=f"<{obs}> (seed {seed})")

    def test_reset(self):
        """R and MR leave |0>, MR reports the value before the reset, and the qubit is reusable."""
        sim = Simulator(1).X(0).R(0)
        self.assertEqual(sim.peek("Z"), 1, msg="R must reset to |0>")
        self.assertEqual(sim.X(0).MR(0), 1, msg="MR must report the pre-reset value")
        self.assertEqual(sim.peek("Z"), 1, msg="MR must reset to |0>")
        self.assertEqual(sim.X(0).M(0), 1, msg="a reset qubit must be reusable")

    def test_measure_pauli(self):
        """measure() of ZZ and XX on a Bell state is a deterministic +1; XX on |00> is a coin flip."""
        bell = Simulator(2).H(0).CX(0, 1)
        for pauli in ("ZZ", "XX"):
            self.assertEqual(bell.measure(pauli), (1, False), msg=f"Bell {pauli}")
        _value, random_ = Simulator(2, seed=0).measure("XX")
        self.assertTrue(random_, msg="XX on |00> must be random")

    def test_fidelity(self):
        """fidelity: a Bell state and its copy 1, |Phi+> vs |Phi-> 0, |0> vs |+> 0.5."""
        bell = Simulator(2).H(0).CX(0, 1)
        cases = [
            (bell, bell.copy(), 1.0),
            (bell, Simulator(2).X(0).H(0).CX(0, 1), 0.0),
            (Simulator(1), Simulator(1).H(0), 0.5),
        ]
        for a, b, want in cases:
            self.assertEqual(a.fidelity(b), want, msg=f"{a.canon()} vs {b.canon()}")


class MeasureTests(Case):
    def test_repeatable(self):
        """Measuring the same qubit twice agrees."""
        s = Simulator(1).H(0)
        self.assertEqual(s.M(0), s.M(0), msg="repeated measurement must agree")

    def test_coins(self):
        """|+>, a Bell pair and GHZ_3 read in Z are one coin: peek says 0 before the read, every qubit reads alike, and both values appear over 64 seeds."""
        for n in (1, 2, 3):
            seen = set()
            for seed in range(64):
                s = Simulator(n, seed=seed).H(0)
                for q in range(1, n):
                    s.CX(0, q)
                self.assertEqual(s.peek("Z" + "I" * (n - 1)), 0, msg=f"{n} qubits: a coin")
                out = [s.M(q) for q in range(n)]
                self.assertEqual(len(set(out)), 1, msg=f"{n} qubits, seed {seed}: {out}")
                seen.add(out[0])
            self.assertEqual(seen, {0, 1}, msg=f"{n} qubits")

    def test_record(self):
        """|0> measures 0, X|0> measures 1, and the record keeps call order."""
        s = Simulator(2).X(0)
        s.M(0)
        s.M(1)
        self.assertEqual(s.record, [1, 0], msg="record must reflect measurement order")

    def test_composite_gates(self):
        """SX, SX_DAG, MX, MY and MZ act as their primitive sequences on a Simulator and on a Circuit; each basis measurement records one bit."""
        cases = [
            ("MX on |+>", Simulator(1).H(0), "MX", 0),
            ("MX on |->", Simulator(1).X(0).H(0), "MX", 1),
            ("MY on |+i>", Simulator(1).H(0).S(0), "MY", 0),
            ("MZ on |1>", Simulator(1).X(0), "MZ", 1),
            ("SX SX = X", Simulator(1).SX(0).SX(0), "M", 1),
            ("SX SX_DAG = I", Simulator(1).SX(0).SX_DAG(0), "M", 0),
        ]
        for label, sim, gate, want in cases:
            self.assertEqual(getattr(sim, gate)(0), want, msg=label)
        sim = Simulator(1).H(0)
        sim.MX(0)
        self.assertEqual(sim.peek("X"), 1, msg="MX leaves the qubit in the X basis")
        c = Circuit(2).H(0).MX(0).append("MY", 1)
        self.assertEqual(c.num_measurements, 2, msg="one record per basis measurement")
        self.assertEqual(len(c), len(c.instructions), msg="len counts instructions")
        self.assertEqual(c.run(seed=1).record[0], 0, msg="Circuit MX on |+> reads 0")


class ExpectationTests(Case):
    def test_peek(self):
        """peek: <Z> = +1 on |0>, -1 on |1>, 0 on |+>; <X> = +1 on |+>, -1 on |->; a '-' prefix flips it; Bell <YY> = -1, <ZI> = 0; qliff.expectation agrees."""
        bell = Simulator(2).H(0).CX(0, 1)
        cases = [
            (Simulator(1), "Z", 1),
            (Simulator(1).X(0), "Z", -1),
            (Simulator(1).H(0), "Z", 0),
            (Simulator(1).H(0), "X", 1),
            (Simulator(1).H(0).Z(0), "X", -1),
            (Simulator(1), "-Z", -1),
            (bell, "YY", -1),
            (bell, "ZI", 0),
            (bell, PauliString.parse("ZZ"), 1),
        ]
        for sim, pauli, want in cases:
            self.assertEqual(sim.peek(pauli), want, msg=f"<{pauli}> on {sim.canon()}")
            self.assertEqual(qliff.expectation(sim, pauli), want, msg=f"expectation <{pauli}>")


class PauliTests(Case):
    def test_parse_repr_roundtrip(self):
        """Parsing then repr is the identity for signed Paulis."""
        for s in ("+XZ", "-Y", "+III", "-XYZ"):
            self.assertEqual(repr(PauliString.parse(s)), s, msg=f"{s} must round-trip")

    def test_from_sparse(self):
        """from_sparse places single-qubit Paulis."""
        self.assertEqual(
            repr(PauliString.from_sparse(3, {0: "X", 2: "Z"})),
            "+XIZ",
            msg="must place X and Z",
        )

    def test_commutation(self):
        """X and Z anticommute; XX and ZZ commute."""
        x, z = PauliString.parse("X"), PauliString.parse("Z")
        self.assertFalse(x.commutes_with(z), msg="X and Z must anticommute")
        xx, zz = PauliString.parse("XX"), PauliString.parse("ZZ")
        self.assertTrue(xx.commutes_with(zz), msg="XX and ZZ must commute")

    def test_product(self):
        """Products track the i phase: X*Y = +iZ, Y*X = -iZ, Z*Z = +I, (-X)*Y = -iZ; the identity is neutral."""
        for a, b, want in [
            ("X", "Y", "+iZ"),
            ("Y", "X", "-iZ"),
            ("Z", "Z", "+I"),
            ("-X", "Y", "-iZ"),
        ]:
            got = repr(PauliString.parse(a) * PauliString.parse(b))
            self.assertEqual(got, want, msg=f"{a} * {b} must be {want}")
        xz = PauliString.parse("XZ")
        self.assertEqual(PauliString.identity(2) * xz, xz, msg="I * P must be P")
