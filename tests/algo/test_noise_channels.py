"""Depolarize, Pauli, Dephase, AD, GAD, Readout, Reset and the start place, exact: the channels' decompositions, Kraus sets and twirls, the tables each piece writes, the map's prices, places, numbers and refusals."""

import math
import tempfile
import warnings
from dataclasses import replace
from pathlib import Path

import numpy as np

from qliff import Circuit, _abi, _core
from qliff._lower import schedule
from qliff._util import intp
from qliff.devices import Device
from qliff.noise import AD, GAD, Dephase, Depolarize, Pauli, Readout, Reset
from qliff.noise.base import Layout, Noise, Out, Schedule
from qliff.noise.channel import (
    AmplitudeDamping,
    GeneralizedDamping,
    PauliChannel,
    bias_split,
    channel_arg,
    clifford_gates,
    make_channel,
)
from qliff.noise.channel import Rotation as RotationChannel
from qliff.noise.decomp import CLIFFORD_TOL, clifford_power

from .._dense import H, I, S, X, Y, Z, rx, ry, rz
from .._kit import dual, frame, members
from .._samplers import sample, xor
from .._nchan import coin, idle, measure, prep
from ..harness import BASES, Case, f32, swap_xz, zoo

_PAULI = [I, X, Y, Z]
_PAULI_MAT = {"I": I, "X": X, "Y": Y, "Z": Z}
_GATE = {"H": H, "S": S, "S_DAG": S.conj().T, "X": X, "Y": Y, "Z": Z}
_ROT = {"X": rx, "Y": ry, "Z": rz}
_R0 = np.array([[1, 0], [0, 0]], dtype=complex)
_R1 = np.array([[0, 1], [0, 0]], dtype=complex)
_GENERIC = (0.3, math.pi / 4, 1.2, 2.5, 3.0, 4.0, -0.5, 5.5)
_DAMPING_TIMES = (
    (100.0, 50.0, 1.0),
    (100.0, 40.0, 10.0),
    (1000.0, 10.0, 1.0),
    (50.0, 90.0, 1.0),
    (50.0, 100.0, 10.0),
    (20.0, 40.0, 5.0),
)
_DAMPING_PARAMS = (
    (0.9, 0.95, 0.05),
    (0.7, 0.6, 0.2),
    (0.94, 0.9, 0.1),
    (0.5, 0.5, 0.0),
    (0.3, 0.8, -0.1),
    (0.0, 1.0, 0.0),
    (1.0, 1.0, 0.0),
)


def arrays(program):
    return {k: bytes(v) for k, v in program.arrays().items()}


def prices(c) -> dict:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        return {d: p for p, d, _o in c.dem().mechanisms if p > 0}


class Priced(Case):
    def assertPrices(self, c, want, rtol=1e-6, msg=None):
        """The map of `c` has a mechanism on each detector set of `want` at its price (to the f32 the table stores), and no other."""
        got = prices(c)
        self.assertEqual(sorted(got), sorted(d for d, p in want.items() if p), msg)
        for d, p in got.items():
            self.assertLess(
                abs(p - want[d]),
                rtol * want[d],
                f"{msg or ''} {d}: {p} is not {want[d]}",
            )


def one(basis, piece, n=1):
    gate = "X" if basis == "Z" else "Z"
    c = Circuit(n)
    for q in range(n):
        c.X(q) if basis == "Z" else c.H(q).Z(q).H(q)
    c.M(*range(n))
    for q in range(n):
        c.detector(q)

    return c.noise(piece.after(gate))


def pair(basis, piece=None):
    c = Circuit(4)
    if basis == "Z":
        c.CX(0, 1, 2, 3)
    else:
        c.H(0, 1, 2, 3).CX(1, 0, 3, 2).H(0, 1, 2, 3)
    c.M(0, 1, 2, 3)
    for q in range(4):
        c.detector(q)

    return c if piece is None else c.noise(piece.after("CX"))


def pairs(a=(0.0, 0.0), b=(0.0, 0.0)):
    return {(0,): a[0], (0, 1): a[1], (1,): a[0], (2,): b[0], (2, 3): b[1], (3,): b[0]}


def dep2(p):
    return (4 * p / 15, 4 * p / 15)


def arr(program, key, dtype):
    return np.frombuffer(bytes(program.arrays()[key]), dtype)


class PauliTests(Priced):
    def test_prices(self):
        """Each piece prices the flips it makes, in both bases: Depolarize 2p/3 on one qubit and 8 p2 / 15 on each of a pair, Pauli by its letters (X and Z one coin), Dephase as Z; per qubit, per pair and on() land where named, and a rate of 0 writes nothing."""
        heavy, light = (
            0.3,
            0.05,
        )
        rows = (
            ("Depolarize", one, Depolarize(0.3), {(0,): 0.2}, {(0,): 0.2}),
            (
                "Depolarize p2",
                pair,
                Depolarize(0.0, p2=0.3),
                pairs(dep2(0.3), dep2(0.3)),
                pairs(dep2(0.3), dep2(0.3)),
            ),
            (
                "p2 is p",
                pair,
                Depolarize(0.3),
                pairs(dep2(0.3), dep2(0.3)),
                pairs(dep2(0.3), dep2(0.3)),
            ),
            (
                "per qubit",
                lambda b, p: one(b, p, 3),
                Depolarize([0.3, 0.0, 0.6]),
                {(0,): 0.2, (2,): 0.4},
                {(0,): 0.2, (2,): 0.4},
            ),
            (
                "per pair",
                pair,
                Depolarize(0.0, p2={(1, 0): 0.3, (2, 3): 0.6}),
                pairs(dep2(0.3), dep2(0.6)),
                pairs(dep2(0.3), dep2(0.6)),
            ),
            (
                "on qubits",
                lambda b, p: one(b, p, 3),
                Depolarize(0.3).on(0, 2),
                {(0,): 0.2, (2,): 0.2},
                {(0,): 0.2, (2,): 0.2},
            ),
            (
                "on qubits, a pair",
                pair,
                Depolarize(0.3).on(0, 1),
                pairs(dep2(0.3)),
                pairs(dep2(0.3)),
            ),
            (
                "on pairs",
                pair,
                Depolarize(0.0, p2=0.3).on((1, 0)),
                pairs(dep2(0.3)),
                pairs(dep2(0.3)),
            ),
            ("Pauli xyz", one, Pauli(x=0.1, y=0.05, z=0.2), {(0,): 0.15}, {(0,): 0.25}),
            ("Pauli x", one, Pauli(x=0.2), {(0,): 0.2}, {}),
            ("Pauli z", one, Pauli(z=0.2), {}, {(0,): 0.2}),
            ("Pauli xx", pair, Pauli(xx=0.2), pairs((0.0, 0.2), (0.0, 0.2)), {}),
            ("Pauli zz", pair, Pauli(zz=0.2), {}, pairs((0.0, 0.2), (0.0, 0.2))),
            (
                "biased Z",
                one,
                Pauli.biased(0.4, 3.0, "Z"),
                {(0,): 2 * light},
                {(0,): heavy + light},
            ),
            (
                "biased X",
                one,
                Pauli.biased(0.4, 3.0, "X"),
                {(0,): heavy + light},
                {(0,): 2 * light},
            ),
            (
                "Pauli per qubit",
                lambda b, p: one(b, p, 2),
                Pauli(x=[0.3, 0.0]),
                {(0,): 0.3},
                {},
            ),
            ("Dephase", one, Dephase(0.2), {}, {(0,): 0.2}),
            ("Dephase pair", pair, Dephase(0.2), {}, {(q,): 0.2 for q in range(4)}),
        )
        for label, make, piece, *want in rows:
            for basis, w in zip(BASES, want[::-1]):
                with self.subTest(label, basis=basis):
                    self.assertPrices(make(basis, piece), w)

    def test_idle_measure_reset(self):
        """Re-aimed at idle, measure or reset Depolarize is the one-qubit form there, in both bases."""

        def check(basis):
            c = Circuit(2)
            if basis == "Z":
                c.X(0).X(1).X(0).X(0).tick()
            else:
                c.H(0, 1).Z(0).Z(1).Z(0).Z(0).tick().H(0, 1)
            c.M(0, 1).detector(0).detector(1)
            s = schedule(c)
            read = int(np.flatnonzero((s.kind == 1) & (s.a == 1))[0])
            k = int(((s.idle_q == 1) & (s.idle_at <= read)).sum())
            self.assertGreater(k, 0)
            self.assertPrices(c.noise(Depolarize(0.3).idle()), {(1,): (1 - (1 - 0.4) ** k) / 2})
            c = measure(prep(Circuit(1), basis, 0, 1), basis, 0).detector(-1)
            self.assertPrices(c.noise(Depolarize(0.3).at("measure")), {(0,): 0.2})
            c = measure(prep(Circuit(1).R(0), basis, 0, 0), basis, 0).detector(-1)
            self.assertPrices(c.noise(Depolarize(0.3).at("reset")), {(0,): 0.2})

        self.both(check)

    def test_t2_follows_the_schedule(self):
        """Dephase(t2=) flips at the parity of (1 - exp(-dt / t2)) / 2 over every gate and idle window between a qubit's two H."""
        t2 = [1e-6, 3e-7]
        for c in (
            Circuit(2).H(0).H(1).Z(0).Z(1).H(0).H(1).M(0, 1),
            Circuit(2).H(0).H(1).X(1).X(1).X(1).tick().H(0).H(1).M(0, 1),
        ):
            c.detector(0).detector(1)
            s = schedule(c)
            want = {}
            for q in (0, 1):
                hs = np.flatnonzero((s.kind == 0) & (s.code == 0) & (s.a == q))
                lo, hi = hs[0], hs[-1]
                gate = [s.dt[i] for i in range(lo, hi) if q in (s.a[i], s.b[i])]
                waits = s.idle_dt[(s.idle_q == q) & (s.idle_at > lo) & (s.idle_at <= hi)]
                ps = (1 - np.exp(-np.array([*gate, *waits]) / t2[q])) / 2
                want[(q,)] = (1 - np.prod(1 - 2 * ps)) / 2
            self.assertPrices(c.noise(Dephase(t2=t2)), want)

    def test_width(self):
        """A one-letter Pauli follows one-qubit gates only, until .after() names gates."""
        c = Circuit(2).CX(0, 1).M(0, 1).detector(0).detector(1)
        self.assertEqual(c.noise(Pauli(x=0.2)).program().n_sites, 0)
        self.assertEqual(c.noise(Pauli(x=0.2).after("CX")).program().n_sites, 2)

    def test_p2_follows_p(self):
        """A per-qubit p needs a p2 once a two-qubit gate is reached (I08); p2 is a rate as soon as it is set."""
        per_qubit = Depolarize([0.1, 0.2, 0.1, 0.2])
        for basis in BASES:
            with self.subTest(basis=basis), self.assertRaisesRegex(ValueError, "p2"):
                pair(basis, per_qubit).program()
            self.assertGreater(one(basis, Depolarize([0.1, 0.2]), 2).program().n_sites, 0)
        self.assertEqual(len(Depolarize(0.01).numbers()), 1)
        self.assertEqual(len(Depolarize(0.01, 0.02).numbers()), 2)
        late = Depolarize(0.01).set(p2=0.05)
        self.assertEqual((late.rates, len(late.numbers())), (("p", "p2"), 2))
        self.assertNotEqual(Noise(late).vary(0.5, seed=7).pieces[0].p2, 0.05)
        self.assertEqual(len(Depolarize(0.01, 0.02).set(p2=None).numbers()), 1)
        self.assertEqual(
            len((Depolarize(0.01) + Dephase(0.01)).set(depolarize=dict(p2=0.02)).numbers()),
            3,
        )

    def test_refusals(self):
        """Dephase takes exactly one of p and t2, a Pauli one width, a per-pair p2 coupled pairs only; on(pairs) at idle time, a measurement or a reset names nothing, so it is refused, never ignored."""
        for make in (
            lambda: Dephase(),
            lambda: Dephase(0.1, t2=1e-6),
            lambda: Pauli(x=0.1, zz=0.1),
        ):
            with self.assertRaises(ValueError):
                make()

        def check(basis):
            with self.assertRaises(ValueError):
                pair(basis, Depolarize(0.0, p2={(0, 1): 0.3})).sample(10, seed=1)
            for piece in (
                Depolarize(0.3).idle(),
                Depolarize(0.3).at("measure"),
                Dephase(t2=1e-6),
            ):
                with self.assertRaisesRegex(ValueError, "pairs"):
                    pair(basis).noise(piece.on((0, 1))).program()

        self.both(check)

    def test_set_names_pieces(self):
        """noise.set takes piece names; a place (a gate, "idle") names no piece and is refused, not ignored."""
        noise = Depolarize(0.01) + Dephase(0.02)
        self.assertEqual(noise.set(dephase=0.03).pieces[1].p, 0.03)
        for key in ("gate", "idle", "cx"):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "noise piece"):
                noise.set(**{key: 0.5})

    def test_idle_after(self):
        """A window the schedule marks idle_after (a wait cut at a tick) sits right after its op, the rest right before theirs, and each block keeps one bool."""

        def check(basis):
            c = Circuit(3)
            c.X(0, 1, 2).X(0).X(0) if basis == "Z" else c.H(0, 1, 2).Z(0).Z(0)
            c.tick()
            if basis == "X":
                c.H(0, 1, 2)
            c.M(0, 1, 2)
            s = schedule(c)
            self.assertGreaterEqual(len(s.idle_q), 2)
            self.assertTrue(
                s.idle_after.all(),
                "the compiler puts a wait that ends at a tick before its mark",
            )
            flag = np.arange(len(s.idle_q)) % 2 == 0
            for cut, want in (
                (replace(s, idle_after=None), np.zeros_like(flag)),
                (replace(s, idle_after=flag), flag),
            ):
                out = Out(cut)
                Noise(Dephase(t2=1e-6).idle()).lower(cut, out)
                got = sorted((int(at), blk.after) for blk in out.faults_ for at in blk.at)
                self.assertTrue(all(type(blk.after) is bool for blk in out.faults_))
                self.assertEqual(got, sorted(zip(s.idle_at.astype(int).tolist(), want.tolist())))

        self.both(check)

    def test_fully_random_at_most(self):
        """No reading flipped more often than a coin (as a readout's p01 + p10 <= 1): the top is fully random."""
        top = (
            (one, Depolarize(0.75)),
            (pair, Depolarize(0.0, p2=15 / 16)),
            (one, Pauli(x=0.5)),
            (one, Pauli(x=0.25, y=0.25)),
            (one, Dephase(0.5)),
            (pair, Pauli(zz=0.5)),
        )
        past = (
            (one, Depolarize(0.76)),
            (pair, Depolarize(0.0, p2=0.95)),
            (one, Pauli(x=0.51)),
            (one, Pauli(x=0.3, y=0.3)),
            (one, Dephase(0.51)),
            (pair, Pauli(zz=0.6)),
        )
        for (make, piece), refused in [(t, False) for t in top] + [(p, True) for p in past]:
            with self.subTest(piece=piece.params, refused=refused):
                if refused:
                    with self.assertRaisesRegex(ValueError, "coin"):
                        make("Z", piece).program()
                else:
                    make("Z", piece).program()

    def test_vary(self):
        """vary(0.5) keeps every rate within 50% (t2 as the rate 1 / t2)."""
        for piece in (
            Depolarize(0.01, 0.02),
            Depolarize([0.01, 0.02], 0.03),
            Pauli(x=0.01, z=0.02),
            Dephase(0.01),
            Dephase(t2=1e-4),
            Dephase(t2=[1e-4, 2e-4]),
        ):
            with self.subTest(piece=repr(piece)):
                old = piece.numbers()
                new = Noise(piece).vary(0.5, seed=7).numbers()
                ratio = new / old if "t2" not in piece.params else old / new
                self.assertTrue(((ratio >= 0.5 - 1e-12) & (ratio <= 1.5 + 1e-12)).all())
                self.assertTrue((new != old).any())

    def test_swap_xz(self):
        """Conjugating by Hadamards: Depolarize is its own conjugate; Pauli(x=p) becomes Pauli(z=p)."""
        for basis in BASES:
            with self.subTest(basis=basis):
                dep = one(basis, Depolarize(0.1)).program()
                sw = swap_xz(dep)
                self.assertEqual(
                    sorted(arr(sw, "branch_ops", "<u4").reshape(-1, 2)[:, 0]),
                    sorted(arr(dep, "branch_ops", "<u4").reshape(-1, 2)[:, 0]),
                )
                self.assertTrue((arr(sw, "branch_w", "<f4") == arr(dep, "branch_w", "<f4")).all())
                x = swap_xz(one(basis, Pauli(x=0.1)).program())
                z = one(basis, Pauli(z=0.1)).program()
                self.assertTrue((arr(x, "branch_ops", "<u4") == arr(z, "branch_ops", "<u4")).all())
                self.assertTrue((arr(x, "branch_w", "<f4") == arr(z, "branch_w", "<f4")).all())

    def test_zero_writes_nothing(self):
        """Every piece here with every rate at 0 (t1 = inf, gamma = 0) compiles to the noiseless program, in both bases."""
        zeros = (
            Depolarize(0.0), Depolarize(0.0, p2=0.0), Pauli(x=0.0), Dephase(0.0), AD(math.inf), AD(math.inf).positive(), GAD(0.0, 0.3),
            Reset(0.0), Readout(0.0, state=0.5), Readout(0.0, dephase=0.0, spill=0.0), Readout(0.0, pair=0.0),
            Readout(0.0, cross1=0.0, cross0=0.0, hit1=0.0, hit0=0.0, line=0), Pauli(x=0.0).at("start"),
        )  # fmt: skip
        for basis, c in zoo()["repetition"].items():
            want = arrays(c.program())
            for piece in zeros:
                with self.subTest(piece=repr(piece), basis=basis):
                    self.assertEqual(arrays(c.noise(piece).program()), want)


def _ptm(ks):
    m = np.zeros((4, 4))
    for j in range(4):
        out = sum(k @ _PAULI[j] @ k.conj().T for k in ks)
        for i in range(4):
            m[i, j] = (0.5 * np.trace(_PAULI[i] @ out)).real

    return m


def _branch_kraus(ops):
    ks = [I]
    for gate, _q in ops:
        ks = [_R0 @ k for k in ks] + [_R1 @ k for k in ks] if gate == "R" else [_GATE[gate] @ k for k in ks]

    return ks


def _channel_ptm(branches):
    return sum(w * _ptm(_branch_kraus(ops)) for w, ops in branches)


def _gate_matrix(gates):
    u = I
    for g in gates:
        u = _GATE[g] @ u

    return u


def _ampphase_ptm(ga, gp):
    a0 = np.array([[1, 0], [0, math.sqrt(1 - ga)]], dtype=complex)
    a1 = np.array([[0, math.sqrt(ga)], [0, 0]], dtype=complex)
    d0 = np.array([[1, 0], [0, math.sqrt(1 - gp)]], dtype=complex)
    d1 = np.array([[0, 0], [0, math.sqrt(gp)]], dtype=complex)

    return _ptm([d @ a for d in (d0, d1) for a in (a0, a1)])


def _damping(ga, gp):
    return GeneralizedDamping(math.sqrt(1 - ga) * math.sqrt(1 - gp), 1 - ga, ga)


def _kraus_matrices(channel):
    return [
        sum(amp * _PAULI_MAT[ops[0][0] if ops else "I"] for amp, ops in terms) for terms in channel.kraus_branches((0,))
    ]


def _damping_cases():
    out = [(f"T1={t1} T2={t2} t={t}", GeneralizedDamping.from_times(t1, t2, t)) for t1, t2, t in _DAMPING_TIMES]
    out += [(f"lam={lam} mu={mu} tau={tau}", GeneralizedDamping(lam, mu, tau)) for lam, mu, tau in _DAMPING_PARAMS]
    out += [
        (f"from_gamma({g}, {p})", GeneralizedDamping.from_gamma(g, p))
        for g in (0.05, 0.5, 1.0)
        for p in (0.0, 0.3, 1.0)
    ]

    return out


def _branches(name, arg, targets):
    return make_channel(name, arg).branches(targets)


class RotationDecompTests(Case):
    def test_branches_match_channel(self):
        """On every axis and angle the branches reproduce exp(-i theta P / 2) as a superoperator; 1 < gamma <= sqrt 2 off Clifford angles, gamma = 1 on them."""
        angles = _GENERIC + tuple(k * math.pi / 2 for k in range(-4, 9))
        for axis in ("X", "Y", "Z"):
            for theta in angles:
                channel = RotationChannel(axis, theta)
                branches = channel.branches((0,))
                live = [ops for w, ops in branches[1:] if w != 0.0]
                label = f"R{axis}({theta:.3f})"
                self.assertTrue(
                    np.allclose(_channel_ptm(branches), _ptm([_ROT[axis](theta)]), atol=1e-12),
                    label,
                )
                self.assertEqual(branches[0][1], [], f"{label} branch 0 not empty")
                if channel.clifford is None:
                    self.assertTrue(
                        1.0 < channel.gamma <= math.sqrt(2) + 1e-9,
                        f"{label} gamma {channel.gamma}",
                    )
                else:
                    self.assertTrue(
                        abs(channel.gamma - 1.0) < 1e-12 and len(live) < 2,
                        f"{label} {live}",
                    )

    def test_clifford_gates(self):
        """clifford_gates(axis, k pi / 2) multiplies out to the rotation up to phase on all three axes, and is None off those angles."""
        for axis in ("X", "Y", "Z"):
            for k in range(-4, 9):
                theta = k * math.pi / 2
                u = _gate_matrix(clifford_gates(axis, theta))
                overlap = abs(np.trace(u.conj().T @ _ROT[axis](theta))) / 2.0
                self.assertLess(abs(overlap - 1.0), 1e-12, f"R{axis}({k} pi / 2)")
            for theta in (0.3, 1.2, 2.5, -0.5):
                self.assertIsNone(clifford_gates(axis, theta))

    def test_clifford_tolerance(self):
        """A Clifford angle is within CLIFFORD_TOL = 1e-9 rad of k pi / 2: math.pi folds, a hand-typed 3.14159265 does not."""
        self.assertLess(CLIFFORD_TOL, 1e-6)
        self.assertIsNone(clifford_power(3.14159265))
        self.assertEqual(clifford_power(math.pi), 2)
        self.assertEqual(clifford_power(100 * math.pi), 0)
        self.assertIsNone(clifford_power(math.pi / 2 + 2e-9))

    def test_half_turns_are_pauli(self):
        """A half turn is the axis Pauli and a full turn the identity (is_pauli); a quarter turn and a generic angle are not."""
        for axis in ("X", "Y", "Z"):
            for k, want in ((0, True), (1, False), (2, True), (3, False), (4, True)):
                self.assertEqual(
                    RotationChannel(axis, k * math.pi / 2).is_pauli,
                    want,
                    f"R{axis}({k} pi / 2)",
                )
            self.assertFalse(RotationChannel(axis, 0.3).is_pauli)

    def test_clifford_angles_are_exact(self):
        """RZ(pi / 2) is S (gamma = 1), so <Y> on |+> is exactly 1, and RX(pi / 2) on |0> gives <Y> exactly -1; H, RZ(pi), H, M reads 1 on every shot and its detector never fires."""
        self.assertExpectation(
            Circuit(1).H(0).append("RZ", [0], math.pi / 2).expect("Y", shots=2000, seed=1),
            1.0,
        )
        self.assertExpectation(
            Circuit(1).append("RX", [0], math.pi / 2).expect("Y", shots=2000, seed=1),
            -1.0,
        )
        c = Circuit(1).H(0).append("RZ", [0], math.pi).H(0).M(0).detector(-1).observable(0, -1)
        shots = c.sample(512, seed=2)
        self.assertFalse(c.noisy)
        self.assertTrue((shots.records[:, 0] == 1).all())
        self.assertFalse(shots.detectors.any())


class DampingDecompTests(Case):
    def test_reproduces_channel(self):
        """GeneralizedDamping reproduces amplitude + phase damping over {I, Z, reset |0>, reset |1>}."""
        for ga in (0.05, 0.2, 0.4):
            for gp in (0.0, 0.3, 0.8):
                self.assertTrue(
                    np.allclose(
                        _channel_ptm(_damping(ga, gp).branches((0,))),
                        _ampphase_ptm(ga, gp),
                        atol=1e-12,
                    )
                )

    def test_positive_regime(self):
        """With T2 <= T1 the decomposition is positive (gamma = 1); pure amplitude damping is signed (gamma > 1)."""
        self.assertLess(abs(_damping(0.2, 0.8).gamma - 1.0), 1e-12)
        self.assertGreater(_damping(0.2, 0.0).gamma, 1.0 + 1e-6)

    def test_amplitude_branches(self):
        """AMPLITUDE_DAMP(p) is identity, Z, reset at ((1-p) + sqrt(1-p)) / 2, ((1-p) - sqrt(1-p)) / 2 < 0 and p; gamma = sqrt(1-p) + p."""
        for p in (0.0001, 0.01, 0.1, 0.3):
            channel = make_channel("AMPLITUDE_DAMP", p)
            branches = channel.branches((0,))
            root = math.sqrt(1 - p)
            want = [
                ((1 - p + root) / 2, []),
                ((1 - p - root) / 2, [("Z", (0,))]),
                (p, [("R", (0,))]),
            ]
            self.assertEqual([ops for _w, ops in branches], [ops for _w, ops in want])
            self.assertTrue(np.allclose([w for w, _ in branches], [w for w, _ in want]))
            self.assertLess(abs(channel.gamma - (root + p)), 1e-12)

    def test_from_gamma(self):
        """from_gamma(gamma, 1) is AmplitudeDamping(gamma); p = 0.5 has no drift; the fixed point puts p on |0>; every (gamma, p) is CP."""
        for g in (0.0, 0.01, 0.3, 1.0):
            a, b = GeneralizedDamping.from_gamma(g, 1.0), AmplitudeDamping(g)
            self.assertEqual((a.lam, a.mu, a.tau), (b.lam, b.mu, b.tau))
            self.assertEqual(GeneralizedDamping.from_gamma(g, 0.5).tau, 0.0)
            for p in (0.0, 0.2, 0.5, 0.9, 1.0):
                ch = GeneralizedDamping.from_gamma(g, p)
                self.assertTrue(min(ch.choi) >= 0.0 and ch.choi[0] * ch.choi[3] >= ch.lam**2 - 1e-12)
                if g > 0:
                    self.assertAlmostEqual(ch.tau / (1.0 - ch.mu), 2 * p - 1, places=12)
                e = [
                    math.sqrt(p) * np.array([[1, 0], [0, math.sqrt(1 - g)]]),
                    math.sqrt(p) * np.array([[0, math.sqrt(g)], [0, 0]]),
                ]
                e += [
                    math.sqrt(1 - p) * np.array([[math.sqrt(1 - g), 0], [0, 1]]),
                    math.sqrt(1 - p) * np.array([[0, 0], [math.sqrt(g), 0]]),
                ]
                self.assertTrue(
                    np.allclose(_channel_ptm(ch.branches((0,))), _ptm(e), atol=1e-12),
                    f"GAD({g}, {p})",
                )


class DampingKrausTests(Case):
    def test_kraus_set(self):
        """The Kraus set is trace preserving, holds only Pauli terms, and reproduces the branch superoperator."""
        for label, ch in _damping_cases():
            mats = _kraus_matrices(ch)
            gates = {g for kraus in ch.kraus_branches((0,)) for _a, ops in kraus for g, _q in ops}
            self.assertTrue(np.allclose(sum(m.conj().T @ m for m in mats), I, atol=1e-12), label)
            self.assertTrue(gates <= {"X", "Y", "Z"}, label)
            self.assertTrue(
                np.allclose(_ptm(mats), _channel_ptm(ch.branches((0,))), atol=1e-12),
                label,
            )

    def test_choi_positive(self):
        """Every damping channel's Choi matrix is positive semi-definite; a non-CP (lam, mu, tau) is refused."""
        for label, ch in _damping_cases():
            a, b, c, e = ch.choi
            choi = np.array([[a, 0, 0, ch.lam], [0, b, 0, 0], [0, 0, c, 0], [ch.lam, 0, 0, e]])
            self.assertGreaterEqual(np.linalg.eigvalsh(choi).min(), -1e-12, label)
        for args in ((0.5, 0.9, 0.5), (1.0, 0.5, 0.5)):
            with self.assertRaisesRegex(ValueError, "completely positive"):
                GeneralizedDamping(*args)

    def test_twirl(self):
        """pauli_twirl is the chi diagonal of the dense Kraus matrices, a probability vector, and keeps the decay (lam, lam, mu)."""
        for label, ch in _damping_cases():
            px, py, pz = ch.pauli_twirl((0,))
            mats = _kraus_matrices(ch)
            chi = [sum(abs(np.trace(p @ m)) ** 2 / 4 for m in mats) for p in (X, Y, Z)]
            p_i = 1.0 - px - py - pz
            decay = (p_i + px - py - pz, p_i - px + py - pz, p_i - px - py + pz)
            self.assertTrue(np.allclose([px, py, pz], chi, atol=1e-12), label)
            self.assertTrue(min(px, py, pz) >= 0.0 and p_i >= -1e-12, label)
            self.assertTrue(np.allclose(decay, (ch.lam, ch.lam, ch.mu), atol=1e-12), label)

    def test_twirl_named_cases(self):
        """T1 = 100, T2 = 50 over t = 1 twirls to ((1-mu)/4, (1-mu)/4, (1+mu-2 lam)/4); GeneralizedDamping(0.9, 0.95, 0.05) to (0.0125, 0.0125, 0.0375)."""
        mu, lam = math.exp(-0.01), math.exp(-0.02)
        got = GeneralizedDamping.from_times(100.0, 50.0, 1.0).pauli_twirl((0,))
        self.assertTrue(np.allclose(got, ((1 - mu) / 4, (1 - mu) / 4, (1 + mu - 2 * lam) / 4), atol=1e-15))
        got = GeneralizedDamping(0.9, 0.95, 0.05).pauli_twirl((0,))
        self.assertTrue(np.allclose(got, (0.0125, 0.0125, 0.0375), atol=1e-15))


class ChannelTests(Priced):
    def test_accepts_legal_rates(self):
        """p = 0, p = 1 and the equal-thirds split are legal channels whose branch weights sum to 1."""
        for name, arg in (
            ("DEPOLARIZE1", 0.0),
            ("DEPOLARIZE1", 0.75),
            ("DEPOLARIZE1", 1.0),
            ("DEPOLARIZE2", 1.0),
            ("AMPLITUDE_DAMP", 1.0),
            ("PAULI_CHANNEL_1", (1 / 3, 1 / 3, 1 / 3)),
        ):
            channel = make_channel(name, arg)
            total = sum(w for w, _ops in channel.branches(tuple(range(channel.arity))))
            self.assertLess(abs(total - 1.0), 1e-12, f"{name}({arg})")

    def test_refusals(self):
        """Bad channel arguments raise ValueError naming the problem: rates out of range, wrong lengths or labels, non-CP damping, wrong target counts."""
        rows = (
            (make_channel, ("DEPOLARIZE1", -0.1), "-0.1"),
            (make_channel, ("DEPOLARIZE2", 1.5), "1.5"),
            (make_channel, ("X_ERROR", -0.1), "-0.1"),
            (make_channel, ("Z_ERROR", 1.5), "1.5"),
            (make_channel, ("AMPLITUDE_DAMP", -0.1), "-0.1"),
            (make_channel, ("AMPLITUDE_DAMP", 1.5), "1.5"),
            (make_channel, ("PAULI_CHANNEL_1", (-0.1, 0.0, 0.0)), "-0.1"),
            (make_channel, ("PAULI_CHANNEL_1", (0.5, 0.5, 0.5)), "sum to 1 or less"),
            (make_channel, ("PAULI_CHANNEL_1", (0.1, 0.2)), "3 entries"),
            (make_channel, ("PAULI_CHANNEL_1", (0.1, 0.2, 0.3, 0.4)), "3 entries"),
            (make_channel, ("PAULI_CHANNEL_2", [0.001] * 14), "15 entries"),
            (make_channel, ("PAULI_CHANNEL_2", {"zz": 0.1}), "Pauli label"),
            (make_channel, ("PAULI_CHANNEL_2", {"Z": 0.1}), "Pauli label"),
            (make_channel, ("DEPOLARIZE1", {"XX": 0.1}), "Pauli label"),
            (make_channel, ("X_ERROR", (0.1, 0.2, 0.3)), "finite number"),
            (make_channel, ("RZ", (0.1, 0.2, 0.3)), "finite number"),
            (make_channel, ("BOGUS", 0.1), "noise channel"),
            (PauliChannel, (dict(X=0.01, ZZ=0.01),), "Pauli label"),
            (GeneralizedDamping, (0.5, 0.9, 0.5), "completely positive"),
            (GeneralizedDamping, (1.0, 0.5, 0.5), "completely positive"),
            (GeneralizedDamping.from_gamma, (1.5, 0.5), "1.5"),
            (GeneralizedDamping.from_gamma, (0.1, -0.2), "-0.2"),
            (channel_arg, ("PAULI_CHANNEL_2", 0.01, 4.0), "PAULI_CHANNEL_2"),
            (bias_split, (0.03, -1.0, "X"), "bias eta"),
            (
                channel_arg,
                ("PAULI_CHANNEL_1", 0.01, 4.0),
                "bias axis",
            ),
            (_branches, ("X_ERROR", 0.1, (0, 1)), "zip()"),
            (_branches, ("DEPOLARIZE2", 0.1, (0,)), "zip()"),
            (_branches, ("AMPLITUDE_DAMP", 0.1, (0, 1)), "unpack"),
            (_branches, ("RZ", 0.3, (0, 1)), "unpack"),
        )
        for fn, args, fragment in rows:
            with self.assertRaises(ValueError, msg=f"{fn.__name__}{args}") as caught:
                fn(*args)
            self.assertIn(fragment, str(caught.exception), f"{fn.__name__}{args}")

    def test_pair_rates(self):
        """A {label: rate} dict puts each rate on the Pauli it names, every other at zero; the label width is the arity."""
        channel = make_channel("PAULI_CHANNEL_2", {"ZZ": 0.02, "XI": 0.01})
        got = {w: tuple(ops) for w, ops in channel.branches((3, 7)) if w > 0}
        self.assertEqual(got, {0.97: (), 0.02: (("Z", (3,)), ("Z", (7,))), 0.01: (("X", (3,)),)})
        self.assertEqual((channel.arity, PauliChannel({"X": 0.01}).arity), (2, 1))

    def test_isotropic_default(self):
        """A bare scalar spreads p evenly: over X, Y, Z for DEPOLARIZE1 / PAULI_CHANNEL_1, over the 15 pairs for the two-qubit ones."""
        one_, two = make_channel("DEPOLARIZE1", 0.03), make_channel("DEPOLARIZE2", 0.15)
        self.assertEqual(one_.rates, dict.fromkeys("XYZ", 0.01))
        self.assertEqual(set(two.rates.values()), {0.01})
        self.assertEqual(make_channel("PAULI_CHANNEL_1", 0.03).branches((0,)), one_.branches((0,)))
        self.assertEqual(make_channel("PAULI_CHANNEL_2", 0.15).branches((0, 1)), two.branches((0, 1)))

    def test_bias_axes(self):
        """bias_split puts the heavy rate on the axis it is told, and eta = 0.5 is depolarising on all three."""
        for i, axis in enumerate(("X", "Y", "Z")):
            heavy = bias_split(0.03, 9.0, axis)
            self.assertEqual(heavy.index(max(heavy)), i)
            self.assertEqual(
                tuple(round(v, 12) for v in bias_split(0.03, 0.5, axis)),
                (0.01, 0.01, 0.01),
            )

    def test_instruction_prices(self):
        """A flip instruction at p is one mechanism at p (none at 0), DEPOLARIZE1(0.75) one at 1/2, and at p = 1 every shot flips, in both bases."""

        def flip(basis, name, arg):
            c = Circuit(1)
            if basis == "X":
                c.H(0)
            c.append(name, [0], arg)
            if basis == "X":
                c.H(0)

            return c.M(0).detector(-1)

        def check(basis):
            name = "X_ERROR" if basis == "Z" else "Z_ERROR"
            for p in (0.0, 0.25, 1.0):
                self.assertPrices(flip(basis, name, p), {(0,): p})
            self.assertTrue((flip(basis, name, 1.0).sample(64, seed=0).records == 1).all())
            self.assertPrices(flip(basis, "DEPOLARIZE1", 0.75), {(0,): 0.5})

        self.both(check)

    def test_correlated_pair_fault(self):
        """A ZZ-only PAULI_CHANNEL_2 reaches the model as one mechanism flipping both qubits' detectors at its rate."""
        c = Circuit(2).H(0).H(1).append("PAULI_CHANNEL_2", [0, 1], {"ZZ": 0.05}).H(0).H(1).M(0).M(1)
        c.detector(-1).detector(-2)
        live = [m for m in c.dem().mechanisms if m[0] > 0]
        self.assertEqual(len(live), 1, live)
        self.assertEqual(live[0][1], (0, 1))
        self.assertAlmostEqual(live[0][0], f32(0.05), places=12)

    def test_bias_duality(self):
        """X-heavy noise on a circuit and Z-heavy noise on its Hadamard conjugate give the same model (X and Z are one coin)."""
        ghz = members()["ghz"]

        def model(axis, basis):
            h, p, _obs = ghz[basis].noise(Pauli.biased(0.06, 9.0, axis).after("CX")).dem().check_matrix()

            return h.shape, tuple(sorted(round(float(v), 12) for v in p))

        self.assertGreater(len(model("X", "Z")[1]), 0)
        self.assertEqual(model("X", "Z"), model("Z", "X"))
        self.assertEqual(model("Z", "Z"), model("X", "X"))

    def test_stratified_is_exact_on_fault_counts(self):
        """Where the observable depends only on the fault count, stratified sampling is exact at any seed: <X..X> = (1 - 2p)^n under independent dephasing, where flat sampling spreads."""
        n, p = 6, 0.1
        c = Circuit(n).H(*range(n))
        for q in range(n):
            c.append("Z_ERROR", [q], p)
        want = (1 - 2 * f32(p)) ** n
        for seed in range(4):
            self.assertAlmostEqual(c.expect("X" * n, shots=1500, seed=seed, stratify=True), want, places=12)
        self.assertGreater(
            len({c.expect("X" * n, shots=1500, seed=s, stratify=False) for s in range(4)}),
            1,
        )


_OPS = ((0, 0, 0, None, 30e-9), (0, 6, 0, 1, 100e-9), (1, 0, 1, None, 1e-6))
_IDLE = ((2, 3, 1.13e-6), (0, 3, 1e-6))


def sched():
    col = lambda i, dtype: np.array([o[i] for o in _OPS], dtype=dtype)  # noqa: E731
    k = len(_OPS)

    return Schedule(
        num_qubits=3,
        kind=col(0, np.uint8),
        code=col(1, np.uint8),
        a=col(2, np.uint32),
        b=np.array([0xFFFFFFFF if o[3] is None else o[3] for o in _OPS], dtype=np.uint32),
        cond=np.zeros(k, np.uint32),
        instr=np.arange(k, dtype=np.uint32),
        layer=np.arange(k, dtype=np.uint32),
        t0=np.array([0.0, 30e-9, 130e-9]),
        dt=col(4, np.float64),
        idle_q=np.array([w[0] for w in _IDLE], np.uint32),
        idle_at=np.array([w[1] for w in _IDLE], np.uint32),
        idle_t0=np.array([0.0, 130e-9]),
        idle_dt=np.array([w[2] for w in _IDLE]),
        tick_at=np.zeros(0, np.uint32),
        layout=Layout(3, [(0, 1)]),
        chip=np.arange(3, dtype=np.uint32),
    )


def blocks(piece, s=None):
    s = sched() if s is None else s
    out = Out(s)
    Noise(piece).lower(s, out)

    return out.faults_


def sites(piece):
    return {
        (int(blk.at[i]), int(blk.a[i]), blk.after): (
            blk.weights[i],
            None if blk.twirl is None else blk.twirl[i],
            blk.ops,
        )
        for blk in blocks(piece)
        for i in range(len(blk.at))
    }


_NAME = {"Z": 5, "R": 9, "X": 3}


def table(channel):
    br = channel.branches((0,))[1:]

    return (
        tuple(tuple((_NAME[g], 0) for g, _t in ops) for _w, ops in br),
        [w for w, _ in br],
        channel.pauli_twirl((0,)),
    )


def stored(c, what):
    """
    The exact value the one damping site of `c` gives as stored (its f32 weights: Z z, reset g,
    reset then X e): "Z1" <Z> from |1>, "X" |<X>| from |+> or |->.
    """
    a = c.program().arrays()
    ops = _abi.from_bytes(a["ops"], "u4", (-1, 4))
    t = int(ops[(ops[:, 0] & 0xFF) == 2, 3][0])
    ptr, bptr = _abi.from_bytes(a["table_ptr"], "u4"), _abi.from_bytes(a["branch_ptr"], "u4")
    w, bops = (
        _abi.from_bytes(a["branch_w"], "f4").astype(np.float64),
        _abi.from_bytes(a["branch_ops"], "u4", (-1, 2)).tolist(),
    )
    by = {tuple(map(tuple, bops[bptr[b] : bptr[b + 1]])): w[b] for b in range(ptr[t], ptr[t + 1])}
    z, g, e = (
        by.get(((5, 0),), 0.0),
        by.get(((9, 0),), 0.0),
        by.get(((9, 0), (3, 0)), 0.0),
    )

    return {"Z1": 2 * g - 1, "X": 1 - 2 * z - g - e}[what]


class LoweringTests(Case):
    def test_ad_tables(self):
        """AD writes AmplitudeDamping(1 - exp(-dt / t1)) per qubit on gate and idle time (not the measurement), its twirl for the model."""
        t1 = np.array([1e-5, 2e-5, 4e-5])
        got = sites(AD(t1))
        want = {
            (3, 2, False): 1.13e-6,
            (3, 0, False): 1e-6,
            (0, 0, True): 30e-9,
            (1, 0, True): 100e-9,
            (1, 1, True): 100e-9,
        }
        self.assertEqual(set(got), set(want))
        for key, dt in want.items():
            ops, w, twirl = table(AmplitudeDamping(-math.expm1(-dt / t1[key[1]])))
            self.assertEqual(got[key][2], ops)
            self.assertTrue(np.allclose(got[key][0], w, rtol=1e-12, atol=0), key)
            self.assertTrue(np.allclose(got[key][1], twirl, rtol=1e-9, atol=1e-14), key)
            self.assertLess(got[key][0][0], 0.0, "the Z branch is signed")

    def test_ad_positive(self):
        """AD.positive() is one reset branch at gamma, twirled to gamma / 4 on each Pauli."""
        got = sites(AD(1e-5).positive())
        for (at, q, after), (w, twirl, ops) in got.items():
            dt = {(3, 2): 1.13e-6, (3, 0): 1e-6}.get((at, q), 30e-9 if at == 0 else 100e-9)
            g = -math.expm1(-dt / 1e-5)
            self.assertEqual(ops, (((9, 0),),))
            self.assertTrue(np.allclose(w, [g], rtol=1e-12, atol=0))
            self.assertTrue(np.allclose(twirl, [g / 4] * 3, rtol=1e-12, atol=0))

    def test_ad_with_tphi_is_one_channel(self):
        """AD(t1, tphi) is one site per wait holding GeneralizedDamping.from_times(t1, t2, dt): a reset at 1 - exp(-dt / t1) plus the dephasing left over, every weight >= 0 where T2 <= T1 and a negative Z only where T2 > T1; tphi = inf is AD(t1); positive() drops that negative Z and nothing else."""
        t1 = 1e-5
        waits = {
            (3, 2, False): 1.13e-6,
            (3, 0, False): 1e-6,
            (0, 0, True): 30e-9,
            (1, 0, True): 100e-9,
            (1, 1, True): 100e-9,
        }
        for t2 in (4e-6, 1e-5, 1.5e-5, 2e-5):
            tphi = 2 * t1 if t2 == t1 else math.inf if t2 == 2 * t1 else 1 / (1 / t2 - 0.5 / t1)
            got, plain = sites(AD(t1, tphi)), sites(AD(t1, tphi).positive())
            self.assertEqual(set(got), set(waits), "one site per wait and gate, as AD alone")
            for key, dt in waits.items():
                ops, w, twirl = table(GeneralizedDamping.from_times(t1, t2, dt))
                want = {o: x for o, x in zip(ops, w) if abs(x) > 1e-15}
                have = dict(zip(got[key][2], got[key][0]))
                self.assertEqual(set(have), set(want), (t2, key))
                for o in want:
                    self.assertAlmostEqual(have[o] / want[o], 1.0, delta=1e-9, msg=(t2, key, o))
                self.assertTrue(np.allclose(got[key][1], twirl, rtol=1e-9, atol=1e-16), (t2, key))
                z = have.get(((5, 0),), 0.0)
                self.assertEqual(z < 0.0, t2 > t1, "signed exactly where T2 > T1")
                self.assertEqual(((5, 0),) in have, t2 != t1, "at T2 = T1 the reset is all there is")
                kept = {o: x for o, x in have.items() if x > 0.0}
                self.assertEqual(
                    dict(zip(plain[key][2], plain[key][0])),
                    kept,
                    "positive() drops the negative Z only",
                )
        for a, b in (
            (AD(t1), AD(t1, math.inf)),
            (AD(t1).positive(), AD(t1, math.inf).positive()),
        ):
            for key, (w, twirl, ops) in sites(a).items():
                self.assertEqual(ops, sites(b)[key][2])
                self.assertTrue(np.allclose(w, sites(b)[key][0], rtol=1e-12, atol=0))
                self.assertTrue(np.allclose(twirl, sites(b)[key][1], rtol=1e-9, atol=1e-18))
        np.testing.assert_array_equal(AD([1e-5, 1e-5, 1e-5], [1e-5, 2e-5, 3e-5]).signed, [False, False, True])
        self.assertEqual(
            (
                AD(t1).signed,
                AD(t1).positive().signed,
                bool(AD(t1, 3e-5).positive().signed),
            ),
            (True, False, False),
        )
        self.assertEqual((AD(t1).rates, AD(t1, 1e-5).rates), (("t1",), ("t1", "tphi")))
        with self.assertRaises(ValueError):
            blocks(AD(t1, 0.0))

    def test_gad_tables(self):
        """GAD writes GeneralizedDamping.from_gamma(gamma, p) after gates only; its positive form resets to |0> at gamma p and to |1> at gamma (1 - p)."""
        g, p = 0.1, 0.7
        got = sites(GAD(g, p))
        self.assertEqual(set(got), {(0, 0, True), (1, 0, True), (1, 1, True)})
        ops, w, twirl = table(GeneralizedDamping.from_gamma(g, p))
        for key in got:
            self.assertEqual(got[key][2], ops)
            self.assertTrue(np.allclose(got[key][0], w, rtol=1e-12, atol=0))
            self.assertTrue(np.allclose(got[key][1], twirl, rtol=1e-9, atol=1e-14))
        for w, twirl, ops in sites(GAD(g, p).positive()).values():
            self.assertEqual(ops, (((9, 0),), ((9, 0), (3, 0))))
            self.assertTrue(np.allclose(w, [g * p, g * (1 - p)]))
            self.assertTrue(np.allclose(twirl, [g / 4] * 3))

    def test_gad_at_one_is_ad(self):
        """GAD(gamma, 1) writes exactly what AD writes at that gamma, exact and positive."""
        t1 = 1e-6
        g = -math.expm1(-30e-9 / t1)
        for form in (lambda x: x, lambda x: x.positive()):
            a = sites(form(AD(t1).after("H")))
            b = sites(form(GAD(g, 1.0).after("H")))
            self.assertEqual(set(a), set(b))
            for key in a:
                self.assertEqual(a[key][2], b[key][2])
                self.assertTrue(np.allclose(a[key][0], b[key][0], rtol=1e-12, atol=0))
                self.assertTrue(np.allclose(a[key][1], b[key][1], rtol=1e-12, atol=1e-18))

    def test_per_qubit_and_on(self):
        """A per-qubit rate lands on its own qubit; on(q) keeps a piece to q; at("measure") puts AD before the measurement over its duration."""
        got = sites(GAD([0.1, 0.2, 0.3], 0.5))
        self.assertTrue(np.allclose(got[(1, 1, True)][0], table(GeneralizedDamping.from_gamma(0.2, 0.5))[1]))
        self.assertTrue(np.allclose(got[(1, 0, True)][0], table(GeneralizedDamping.from_gamma(0.1, 0.5))[1]))
        self.assertEqual(set(sites(AD(1e-5).on(1))), {(1, 1, True)})
        got = sites(AD(1e-5).at("measure"))
        self.assertEqual(set(got), {(2, 1, False)})
        self.assertTrue(np.allclose(got[(2, 1, False)][0][1], -math.expm1(-1e-6 / 1e-5)))

    def test_zero_writes_nothing(self):
        """A rate of 0 (t1 = inf, gamma = 0) writes no site, exact or positive."""
        for piece in (AD(math.inf), GAD(0.0, 0.3)):
            self.assertEqual(blocks(piece), [], piece)
            self.assertEqual(blocks(piece.positive()), [], piece)

    def test_refusals(self):
        """A t1 <= 0 and a gamma or p outside [0, 1] are refused when the piece lowers."""
        for piece in (AD(-1e-5), AD(0.0), GAD(1.5), GAD(0.1, -0.1)):
            with self.assertRaises(ValueError, msg=repr(piece)):
                blocks(piece)

    def test_vary_t1(self):
        """AD.vary jitters the rate 1 / t1: t1 is divided by the factor, not multiplied."""
        got = AD(1e-4).vary(0.5, np.random.default_rng(3)).t1
        f = np.random.default_rng(3).uniform(0.5, 1.5)
        self.assertAlmostEqual(got, 1e-4 / f, delta=1e-18)
        got = AD(np.array([1e-4, 2e-4])).vary(0.5, np.random.default_rng(3)).t1
        self.assertTrue(
            np.allclose(
                got,
                np.array([1e-4, 2e-4]) / np.random.default_rng(3).uniform(0.5, 1.5, 2),
            )
        )


def bell(basis):
    c = Circuit(2).H(0).CX(0, 1).tick(1e-6)
    if basis == "X":
        c.H(0, 1)

    return c.M(0, 1).detector(0, 1)


class DampingTests(Case):
    def test_stored_tables_are_the_bloch_map(self):
        """The one site a damping instruction, AD or GAD writes is its channel to f32: from |1> <Z> goes to tau - mu (1 - 2 exp(-t / t1) for AD, 2 gamma - 1 for GAD at 1), from |+> and |-> |<X>| to lam (exp(-t / T2), 1 / T2 = 1 / (2 t1) + 1 / tphi); the positive form over-dephases to exp(-t / t1)."""
        t1, t = 20e-6, 15e-6
        rows = []
        for name, arg in (
            ("AMPLITUDE_DAMP", 0.1),
            ("AMPLITUDE_DAMP", 0.3),
            ("GeneralizedDamping", GeneralizedDamping(0.4, 0.8, 0.2)),
        ):
            ch = make_channel(name, arg)
            rows += [
                (
                    f"{name} Z",
                    Circuit(1).X(0).append(name, [0], arg),
                    "Z1",
                    ch.tau - ch.mu,
                )
            ]
            rows += [(f"{name} X", Circuit(1).H(0).append(name, [0], arg), "X", ch.lam)]
        for prep_ in ("H", "XH"):
            rows += [(f"AD {prep_}", idle(prep_, t, AD(t1)), "X", math.exp(-t / (2 * t1)))]
            rows += [
                (
                    f"AD positive {prep_}",
                    idle(prep_, t, AD(t1).positive()),
                    "X",
                    math.exp(-t / t1),
                )
            ]
            for tphi in (20e-6, 40e-6, 120e-6):
                rows += [
                    (
                        f"AD tphi={tphi} {prep_}",
                        idle(prep_, t, AD(t1, tphi)),
                        "X",
                        math.exp(-t * (0.5 / t1 + 1 / tphi)),
                    )
                ]
        for piece in (AD(t1), AD(t1).positive(), AD(t1, 40e-6)):
            rows += [(f"{piece} Z", idle("X", t, piece), "Z1", 1 - 2 * math.exp(-t / t1))]
        g = 0.3
        for piece in (
            GAD(g, 1.0),
            AD(30e-9 / -math.log(1 - g)),
        ):
            rows += [
                (f"{piece} Z", Circuit(1).X(0).noise(piece), "Z1", 2 * g - 1),
                (f"{piece} X", Circuit(1).H(0).noise(piece), "X", math.sqrt(1 - g)),
            ]
        for label, c, what, want in rows:
            with self.subTest(label):
                self.assertLess(abs(stored(c, what) - want), 1e-7)

    def test_paths_and_weights(self):
        """Damping takes the frame path in both bases: exact with weights not all one, positive forms and AD(t1, tphi) with T2 <= T1 plain with all ones, signed exactly where T2 > T1."""

        def check(basis):
            c = bell(basis)
            for piece in (AD(20e-6), GAD(0.05, 0.8), AD(20e-6, 120e-6)):
                exact, plain = c.noise(piece), c.noise(piece.positive())
                self.assertEqual(
                    (exact.program().path(), exact.program().has_signed),
                    ("frame", True),
                    piece,
                )
                self.assertFalse((exact.sample(500, seed=1).weights == 1.0).all(), piece)
                self.assertEqual(
                    (plain.program().path(), plain.program().has_signed),
                    ("frame", False),
                    piece,
                )
                self.assertTrue((plain.sample(500, seed=1).weights == 1.0).all(), piece)
            for tphi in (10e-6, 40e-6):
                c = bell(basis).noise(AD(20e-6, tphi))
                self.assertEqual((c.program().path(), c.program().has_signed), ("frame", False))
                self.assertTrue((c.sample(500, seed=1).weights == 1.0).all())

        self.both(check)


class ReadoutTests(Priced):
    def test_record_rates(self):
        """The record flips are solved so that, with the state changes in front, a 0 reads 1 with p01 and a 1 reads 0 with p10 whatever share are state flips; the map prices p01 or p10 by the noiseless outcome, a state flip too, in both bases."""
        s = schedule(Circuit(1).M(0))
        for r in (
            Readout(0.02, 0.07),
            Readout(0.02, 0.07, state=0.5),
            Readout(0.02, 0.07, state=1.0),
            Readout(0.02, 0.08, decay=0.01, excite=0.005, seen=0.5),
        ):
            with self.subTest(r=r):
                before = [b.weights[0] for b in blocks(r, s) if b.kind == "site" and not b.after]
                down, up = before[0] if before else (0.0, 0.0)
                ((f01, f10),) = [b.weights[0] for b in blocks(r, s) if b.kind == "flip"] or [(0.0, 0.0)]
                self.assertAlmostEqual(up * (1 - f10) + (1 - up) * f01, r.p01, places=12)
                self.assertAlmostEqual(down * (1 - f01) + (1 - down) * f10, r.p10, places=12)

        def check(basis):
            for bit, want in ((0, 0.02), (1, 0.06)):
                c = measure(prep(Circuit(1), basis, 0, bit), basis, 0).detector(-1)
                for state in (0.0, 1.0):
                    self.assertPrices(c.noise(Readout(0.02, 0.06, state=state)), {(0,): want})

        self.both(check)

    def test_per_qubit_and_on(self):
        """Rates given per qubit land on their own qubits; on() keeps the piece to the listed qubits."""
        p01, p10 = np.array([0.01, 0.05, 0.2]), np.array([0.1, 0.02, 0.0])

        def check(basis):
            for bit in (0, 1):
                c = Circuit(3)
                for q in range(3):
                    prep(c, basis, q, bit)
                for q in range(3):
                    measure(c, basis, q).detector(-1)
                want = p01 if bit == 0 else p10
                self.assertPrices(c.noise(Readout(p01, p10)), {(q,): float(want[q]) for q in range(3)})
                self.assertPrices(c.noise(Readout(0.2).on(1)), {(1,): 0.2})

        self.both(check)

    def test_reset_hides_state_flips(self):
        """With MR first, a state flip is seen once: state=1 and state=0 give the same map, each record flipped at p01."""

        def check(basis):
            c = measure(measure(prep(Circuit(1), basis, 0, 0), basis, 0, reset=True), basis, 0)
            c.detector(0).detector(1)
            for state in (0.0, 1.0):
                self.assertPrices(c.noise(Readout(0.03, 0.08, state=state)), {(0,): 0.03, (1,): 0.03})

        self.both(check)

    def test_neighbour_dephasing(self):
        """Measuring a neighbour of a Bell pair flips its XX parity with dephase times the falloff (step: nothing beyond range; exp: d at exp(-d / range) for each of the pair), a spill with 2 spill / 3 in both bases; ZZ sees no dephasing."""
        p = 0.1

        def chain(m, basis):
            c = Circuit(4).H(0).CX(0, 1).CZ(1, 2).CZ(2, 3)
            measure(c, basis, m)
            for q in (0, 1):
                measure(c, basis, q)

            return c.detector(1, 2)

        a, b = 0.2 * np.exp(-2.0 / 1.5), 0.2 * np.exp(-3.0 / 1.5)

        def check(basis):
            seen = basis == "X"
            for m, rng, want in (
                (2, 1.0, p),
                (3, 1.0, 0.0),
                (3, 2.0, p),
                (3, 2.0 / 3.0, 0.0),
            ):
                self.assertPrices(
                    chain(m, basis).noise(Readout(0.0, dephase=p, range=rng).on(m)),
                    {(0,): seen * want},
                    msg=f"{m} {rng}",
                )
            self.assertPrices(
                chain(3, basis).noise(Readout(0.0, dephase=0.2, range=1.5, shape="exp").on(3)),
                {(0,): seen * (a + b - 2 * a * b)},
            )
            self.assertPrices(chain(2, basis).noise(Readout(0.0, spill=0.15).on(2)), {(0,): 0.1})

        self.both(check)

    def test_unseen_change_map(self):
        """The map prices an unseen decay by the state the read found: decay on a |1>, and on a coin X and Y a quarter of decay + excite each."""
        c = Circuit(2).X(0).M(0).M(0).H(1).M(1).M(1).detector(-3, -4).detector(-1, -2)
        got = sorted(
            (round(p, 12), d) for p, d, _o in c.noise(Readout(0.0, 0.0, decay=0.1, excite=0.04)).dem().mechanisms
        )
        self.assertEqual(
            got,
            [(round(2 * f32((0.1 + 0.04) / 4), 12), (1,)), (round(f32(0.1), 12), (0,))],
        )

    def test_frame_path(self):
        """Record flips, state flips (reset branches) and dephasing each keep the program on the frame path."""
        for basis, c in zoo()["repetition"].items():
            for noise in (
                Readout(0.01, 0.02),
                Readout(0.01, state=0.5),
                Readout(0.0, dephase=0.01),
            ):
                with self.subTest(basis=basis, noise=noise):
                    self.assertEqual(c.noise(noise).program().path(), "frame")

    def test_rates_and_checks(self):
        """set re-rates both directions, vary moves only p01 and p10, impossible numbers and a seen change the record cannot show are refused at compile; the state changes are no rates."""
        r = Readout(0.01, 0.03, state=0.5, dephase=0.02)
        self.assertEqual((r.set(0.05).p01, r.set(0.05).p10), (0.05, 0.05))
        self.assertEqual((Depolarize(1e-3) + r).set(readout=0.04).pieces[1].p10, 0.04)
        near = (Depolarize(1e-3) + r).vary(0.5, seed=1).pieces[1]
        self.assertEqual((near.state, near.dephase), (0.5, 0.02))
        self.assertNotEqual((near.p01, near.p10), (0.01, 0.03))
        self.assertEqual(Readout(0.01, decay=0.1).rates, ("p01", "p10"))
        bad = (
            Readout(1.5),
            Readout(0.7, 0.6, state=0.5),
            Readout(0.0, dephase=2.0),
            Readout(0.0, dephase=0.1, shape="nope"),
        )
        bad += (
            Readout(0.01, 0.05, decay=0.2, seen=0.5),
            Readout(0.0, 0.0, excite=1.5),
            Readout(0.1, seen=2.0),
        )

        def check(basis):
            c = measure(prep(Circuit(1), basis, 0, 0), basis, 0)
            for piece in bad:
                with self.subTest(piece=piece), self.assertRaises(ValueError):
                    c.noise(piece).program()
            with self.assertRaisesRegex(ValueError, "pairs"):
                c.noise(Readout(0.2).on((0, 1))).program()

        self.both(check)


def reads(c, basis, how, *qs):
    if basis == "X":
        c.H(*qs)
    getattr(c, how)(*qs)
    if basis == "X":
        c.H(*qs)

    return c.tick()


def linked(basis, bits):
    c = Circuit(len(bits))
    for q, bit in enumerate(bits):
        prep(c, basis, q, bit)
    c.tick()
    for q in range(len(bits) - 1):
        c.CZ(q, q + 1).CZ(q, q + 1)

    return c.tick()


class ReadoutPairTests(Case):
    """Readout pair: the records of two neighbours read in one layer flip together, the qubits' states untouched; one number for the chip."""

    def test_records_flip_together_and_the_states_stay(self):
        """Two linked qubits read in one layer by MR, then by M at the end: both records of each layer flip together on both samplers, never apart, and the map holds one mechanism for both at p, its law exact; a pair read with no reset and read again takes none, so a state is never touched."""
        p, noise = 0.1, Readout(0.0, pair=0.1)

        def check(basis):
            c = reads(reads(linked(basis, (0, 1)), basis, "MR", 0, 1), basis, "M", 0, 1)
            program = c.noise(noise).program()
            self.assertEqual(program.path(), "frame")
            for seed, sampler in ((1, None), (2, _core.shot_sample)):
                r = frame(program, 4000, seed=seed, sampler=sampler, records=True)["records"]
                np.testing.assert_array_equal(r[:, 0], r[:, 1] ^ 1)
                np.testing.assert_array_equal(r[:, 2], r[:, 3])
            c.detector(0).detector(1).detector(2).detector(3)
            dem = c.noise(noise).dem()
            self.assertEqual(sorted(d for _p, d, _o in dem.mechanisms), [(0, 1), (2, 3)])
            for got, _d, _o in dem.mechanisms:
                self.assertAlmostEqual(got, f32(p), places=12)
            *_rest, exact = dem._structure.terms(c.noise(noise).program())
            self.assertTrue(exact)
            on = reads(reads(linked(basis, (0, 1)), basis, "M", 0, 1), basis, "M", 0, 1)
            r = on.noise(noise).sample(4000, seed=4).records
            np.testing.assert_array_equal(r[:, :2], np.broadcast_to([0, 1], (4000, 2)))
            np.testing.assert_array_equal(r[:, 2], r[:, 3] ^ 1)

        self.both(check)

    def test_neighbours_within_two_hops(self):
        """On a line 0-1-2-3 read in one layer, every two qubits within two hops flip together at the one number, each pair its own coin: the map has one mechanism for each of 0-1, 0-2, 1-2, 1-3, 2-3, none for 0-3 (three hops apart)."""

        def check(basis):
            c = reads(linked(basis, (0, 0, 0, 0)), basis, "M", 0, 1, 2, 3)
            for q in range(4):
                c.detector(q)
            got = sorted(d for _p, d, _o in c.noise(Readout(0.0, pair=0.01)).dem().mechanisms)
            self.assertEqual(got, [(0, 1), (0, 2), (1, 2), (1, 3), (2, 3)])

        self.both(check)

    def test_rates_and_checks(self):
        """The pair is one rate once given; a number past a coin or under 0, and one by pair or by qubit, are refused, and so is a pair whose layer the circuit lists apart (no place before both reads); reads in two layers take none."""
        r = Readout(0.01, pair=0.1)
        self.assertEqual(r.rates, ("p01", "p10", "pair"))
        np.testing.assert_array_equal(r.numbers(), [0.01, 0.01, 0.1])
        self.assertEqual(r.with_numbers([0.01, 0.01, 0.3]).pair, 0.3)
        self.assertEqual(Readout(0.01).set(pair=0.1).rates, ("p01", "p10", "pair"))

        def check(basis):
            c = reads(linked(basis, (0, 0)), basis, "M", 0, 1)
            for bad in (
                Readout(0.0, pair=0.6),
                Readout(0.0, pair=-0.1),
                Readout(0.0, pair={(0, 1): 0.1}),
                Readout(0.0, pair=np.array([0.1, 0.1])),
            ):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    c.noise(bad).program()
            crossed = Circuit(2).CZ(0, 1).tick().X(0).X(0).MR(0).X(1).X(1).MR(1)
            with self.assertRaisesRegex(ValueError, "place before both reads"):
                crossed.noise(Readout(0.0, pair=0.1)).program()
            apart = reads(reads(linked(basis, (0, 0)), basis, "MR", 0), basis, "MR", 1)
            self.assertEqual(
                int(apart.noise(Readout(0.0, pair=0.3)).sample(4000, seed=5).records.sum()),
                0,
            )

        self.both(check)


class ReadoutCrossTests(Case):
    """Readout crosstalk and hits: n's record flips by the outcome m's read meets, and reading m knocks a neighbour's state, when both are read in one layer."""

    p1, p0 = 0.2, 0.05
    h1, h0 = 0.15, 0.04

    def test_map_prices_by_the_noiseless_outcome(self):
        """The map prices 0's flip by 1's noiseless outcome (the mean where it is a coin) and on 0's detector only; terms are exact only at cross1 == cross0; reads in different layers write no row."""

        def check(basis):
            for state, want in (
                (0, f32(self.p0)),
                (1, f32(self.p1)),
                (None, 0.5 * (f32(self.p0) + f32(self.p1))),
            ):
                c = prep(Circuit(2), basis, 0, 0)
                (prep(c, basis, 1, state or 0) if state is not None else coin(c, basis, 1))
                measure(measure(c.tick(), basis, 0), basis, 1).detector(-2)
                for p1, p0, w in (
                    (self.p1, self.p0, want),
                    (self.p1, self.p1, f32(self.p1)),
                ):
                    noisy = c.noise(Readout(0.0, cross1={(1, 0): p1}, cross0={(1, 0): p0}))
                    ((got, dets, _o),) = [m for m in noisy.dem().mechanisms if m[1]]
                    self.assertEqual(dets, (0,))
                    self.assertAlmostEqual(got, w, places=12)
                    *_rest, exact = noisy.dem()._structure.terms(noisy.program())
                    self.assertEqual(exact, p1 == p0)
            apart = measure(measure(coin(Circuit(2), basis, 1), basis, 1).tick(), basis, 0)
            self.assertEqual(
                len(apart.noise(Readout(0.0, cross1=0.3, line=[0, 0])).program().arrays()["xtalk"]),
                0,
            )

        self.both(check)

    def test_map_prices_the_hit(self):
        """The map prices a hit by the neighbour's noiseless state: hit1 on a |1>, hit0 on a |0>, (hit1 + hit0) / 2 on a |+> read in X."""

        def check(basis):
            for state, want in (
                (1, f32(self.h1)),
                (0, f32(self.h0)),
                (None, 2 * f32((self.h1 + self.h0) / 4)),
            ):
                c = around(basis, state).detector(-1)
                noisy = c.noise(Readout(0.0, hit1={(0, 1): self.h1}, hit0={(0, 1): self.h0}))
                ((got, dets, _o),) = [m for m in noisy.dem().mechanisms if m[1]]
                self.assertEqual(dets, (0,))
                self.assertAlmostEqual(got, want, places=12)

        self.both(check)

    def test_a_later_gate_reads_the_flipped_record(self):
        """A gate conditioned on the flipped record after both reads sees the flip: a copy of it by feed-forward equals it on every shot, both samplers."""

        def check(basis):
            c = prep(coin(prep(Circuit(3), basis, 0, 0), basis, 1), basis, 2, 0).tick()
            measure(measure(c, basis, 0), basis, 1)
            getattr(c, "X" if basis == "Z" else "Z")(2, when=0)
            program = measure(c, basis, 2).noise(Readout(0.0, cross1={(1, 0): 0.3})).program()
            for seed, sampler in ((6, None), (7, _core.shot_sample)):
                r = frame(program, 4000, seed=seed, sampler=sampler, records=True)["records"]
                np.testing.assert_array_equal(r[:, 2], r[:, 0])
                self.assertTrue(r[:, 0].any())

        self.both(check)

    def test_truth_lists_the_flips(self):
        """With truth, a crosstalk flip is a flip of its record: each shot's mechanisms XOR to its detectors and observables, both samplers."""
        from qliff.truth import mechanisms

        for basis, c in zoo(Depolarize(0.005) + Readout(0.0, cross1=0.05, cross0=0.01, line=np.arange(17) % 2))[
            "surface"
        ].items():
            for path in ("frame", "shot"):
                with self.subTest(basis=basis, path=path):
                    shots = sample(c, 1000, 21, path)
                    self.assertGreater(len(shots.truth.flips), 0)
                    ptr, ids = mechanisms(shots)
                    h, _, obs = c.dem().check_matrix()
                    np.testing.assert_array_equal(xor(ptr, ids, h), shots.detectors)
                    np.testing.assert_array_equal(xor(ptr, ids, obs), shots.observables)

    def test_rates_and_checks(self):
        """The crosstalk and hit numbers are rates once given; out-of-range numbers, bad pairs, and a gate reading the flipped record before the other read are refused."""
        self.assertEqual(Readout(0.01, line=[0, 0]).rates, ("p01", "p10"))
        r = Readout(0.01, cross1={(0, 1): 0.1, (1, 0): 0.2}, hit0=0.02)
        self.assertEqual(r.rates, ("p01", "p10", "cross1", "hit0"))
        np.testing.assert_array_equal(r.numbers(), [0.01, 0.01, 0.1, 0.2, 0.02])
        self.assertEqual(
            r.with_numbers([0.01, 0.01, 0.3, 0.4, 0.05]).cross1,
            {(0, 1): 0.3, (1, 0): 0.4},
        )
        self.assertEqual(Readout(0.01).set(cross0=0.03).rates, ("p01", "p10", "cross0"))
        self.assertNotEqual(r.vary(0.5, np.random.default_rng(1)).cross1, r.cross1)

        def check(basis):
            c = measure(
                measure(coin(prep(Circuit(2), basis, 0, 0), basis, 1).tick(), basis, 0),
                basis,
                1,
            )
            for bad in (
                Readout(0.0, cross1=1.5, line=[0, 0]),
                Readout(0.0, cross1={(0, 0): 0.1}),
                Readout(0.0, hit1={(0, 1): 2.0}),
            ):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    c.noise(bad).program()
            fed = Circuit(3).H(1).tick().M(0).X(2, when=0).M(1)
            with self.assertRaisesRegex(ValueError, "crosstalk"):
                fed.noise(Readout(0.0, cross1={(1, 0): 0.1})).program()

        self.both(check)

    def test_crosstalk_keeps_the_steps_and_the_leaks(self):
        """Crosstalk rows beside pieces that write steps, peeks and leak sites (a hidden level, ZZ, leakage, loss), both bases: every such op is still in the program and each site still names its own piece. (Found in the round-5 merge: the loop over the rows took the name of the list that says which piece wrote what, so ZZ's peeks beside a crosstalk row dropped every leak site.)"""
        from qliff.noise import ZZ, Leakage, Level, Loss

        def kinds(circuit):
            ops = np.frombuffer(circuit.program().arrays()["ops"], "<u4").reshape(-1, 4)
            return np.bincount(intp(ops[:, 0] & 0xFF), minlength=8)[3:].tolist()

        def check(basis):
            c = zoo()["surface"][basis]
            level = Level((0.5, 1.5), start=(0.5, 0.5), memory=1e-6, range=0)
            more = Depolarize(0.002) + ZZ(4e4) + level + Leakage(0.005) + Loss(0.005)
            m, n = next(t for name, t, _arg in c.instructions if name in ("M", "MR") and len(t) > 1)[:2]
            plain, crossed = c.noise(more + Readout(0.01, 0.02)), c.noise(
                more + Readout(0.01, 0.02, cross1={(m, n): 0.05})
            )
            self.assertIn("xtalk", crossed.program().arrays())
            self.assertGreater(min(kinds(plain)[:2] + kinds(plain)[3:4]), 0)
            self.assertEqual(kinds(crossed), kinds(plain))
            self.assertTrue(crossed.program().has_leak)
            np.testing.assert_array_equal(crossed.sites.piece, plain.sites.piece)

        self.both(check)


def around(basis, state):
    c = Circuit(2)
    prep(c, basis, 1, state or 0)
    if basis == "X":
        c.H(1)
    if state is None:
        c.H(1)
    measure(c, basis, 0)
    if state is None:
        c.H(1)
    if basis == "X":
        c.H(1)

    return measure(c.tick(), basis, 1)


def reset(c, basis, *qs, how="R"):
    if basis == "X":
        c.H(*qs)
    getattr(c, how)(*qs)
    if basis == "X":
        c.H(*qs)

    return c


class ResetTests(Priced):
    def test_prices_by_state(self):
        """The map holds an X after the reset: p10 where it meets |1>, p01 where |0>, their mean on a coin, p10 after an MR of a |1> (its record untouched); per qubit numbers land on their qubits, on() keeps to the listed ones, and p01 + p10 may pass 1 (unlike a readout); both bases."""

        def check(basis):
            c = coin(prep(prep(Circuit(3), basis, 0, 1), basis, 1, 0), basis, 2).tick()
            reset(c, basis, 0, 1, 2)
            for q in range(3):
                measure(c, basis, q).detector(-1)
            self.assertPrices(c.noise(Reset(0.1, 0.3)), {(0,): 0.3, (1,): 0.1, (2,): 0.2})
            mr = (
                measure(
                    measure(prep(Circuit(1), basis, 0, 1), basis, 0, reset=True),
                    basis,
                    0,
                )
                .detector(0)
                .detector(1)
            )
            self.assertPrices(mr.noise(Reset(0.1, 0.3)), {(1,): 0.3})
            c = prep(prep(prep(Circuit(3), basis, 0, 1), basis, 1, 1), basis, 2, 1)
            reset(c, basis, 0, 1, 2)
            for q in range(3):
                measure(c, basis, q).detector(-1)
            self.assertPrices(c.noise(Reset(0.0, np.array([0.1, 0.0, 0.3]))), {(0,): 0.1, (2,): 0.3})
            self.assertPrices(c.noise(Reset(0.2).on(1)), {(1,): 0.2})
            c = Circuit(1)
            for _ in range(3):
                measure(reset(c, basis, 0), basis, 0).detector(-1)
            self.assertPrices(c.noise(Reset(0.95, 0.95)), {(0,): 0.95, (1,): 0.95, (2,): 0.95})

        self.both(check)

    def test_no_replay_under_t1(self):
        """Under T1 as a real reset, a Reset that fails alike either way (a plain X after the reset) and one that fails by state (feed-forward on its hidden outcome) keep the frame path and replay no shot: the outcome each reset meets is exact in the frame, so its failure is drawn from it."""
        for basis, c in zoo()["surface"].items():
            with self.subTest(basis=basis):

                def redo(extra):
                    program = c.noise(AD(40e-6).positive() + Depolarize(1e-3) + extra).program()
                    self.assertEqual(program.path(), "frame")
                    raw = _core.frame_sample(
                        program,
                        20_000,
                        1,
                        records=False,
                        detectors=True,
                        observables=True,
                    )
                    return len(raw["redo"]) // 4

                self.assertEqual(
                    [redo(Depolarize(0.0)), redo(Reset(0.03)), redo(Reset(0.01, 0.05))],
                    [0, 0, 0],
                )

    def test_names_and_checks(self):
        """set and vary move p01 and p10; it lands at resets only; bad numbers are refused."""
        r = Reset(0.01, 0.1)
        self.assertEqual((r.set(0.05).p01, r.set(0.05).p10), (0.05, 0.05))
        near = (Depolarize(1e-3) + r).vary(0.5, seed=1).pieces[1]
        self.assertNotEqual((near.p01, near.p10), (0.01, 0.1))
        self.assertEqual(len((Depolarize(1e-3) + r).without("reset")), 1)
        c = Circuit(1).X(0).R(0).M(0)
        for bad in (
            Reset(1.5),
            Reset(0.1, -0.1),
            Reset(0.1).at("measure"),
            Reset(0.1).after("H"),
            Reset(0.1).on((0, 1)),
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                c.noise(bad).program()

    def test_device_holds_it(self):
        """A device holds Reset, the readout's state changes and a start flip with numbers by chip qubit; save and load keep the program."""
        dev = Device(
            Reset(np.array([0.01, 0.02, 0.03]), np.array([0.1, 0.2, 0.3])),
            Readout(0.02, 0.06, decay=np.array([0.0, 0.03, 0.05]), seen=0.5),
            Pauli(x=np.array([0.01, 0.0, 0.02])).at("start"),
            name="three", layout=Layout(3, [(0, 1), (1, 2)]), source="by hand", date="2026-11-14",
        )  # fmt: skip
        c = Circuit(2).X(0).CX(0, 1).R(0).M(0, 1).R(1).M(1)
        with tempfile.TemporaryDirectory() as tmp:
            dev.save(Path(tmp, "three.json"))
            back = Device.load(Path(tmp, "three.json"))
        self.assertEqual(
            arrays(c.noise(back.at([2, 1])).program()),
            arrays(c.noise(dev.at([2, 1])).program()),
        )
        self.assertIn(
            "resets",
            {k for k, v in arrays(c.noise(dev.at([2, 1])).program()).items() if v},
        )


class StartTests(Priced):
    def test_start_flip(self):
        """Pauli(x=p).at("start") flips a qubit right before its first op, a gate's second qubit too; nothing lands on a qubit no op uses; on() narrows it. The Hadamard conjugate has the same map."""
        p = 0.1
        c = Circuit(4).H(0).CX(0, 1).tick().M(0, 1).M(2).detector(0, 1).detector(2)
        self.assertEqual(c.noise(Pauli(x=p).at("start")).program().n_sites, 3)
        for basis, side in (("Z", c), ("X", dual(c))):
            with self.subTest(basis=basis):
                self.assertPrices(side.noise(Pauli(x=p).at("start")), {(0,): p, (1,): p})
                self.assertPrices(side.noise(Pauli(x=p).at("start").on(2)), {(1,): p})

    def test_any_piece_lands_there(self):
        """A one-qubit piece of any kind lands at the start: an excitation (GAD toward |1>) and depolarising flip the first read, and before a leading reset they are wiped."""
        c = Circuit(2).M(0).R(1).M(1).detector(0).detector(1)
        self.assertPrices(c.noise(GAD(0.2, 0.0).positive().at("start")), {(0,): 0.2})
        self.assertPrices(c.noise(Depolarize(0.3).at("start")), {(0,): 0.2})

    def test_names(self):
        """without("start") drops a start flip, and a pair is refused there."""
        noise = Depolarize(1e-3) + Pauli(x=0.01).at("start")
        self.assertEqual(len(noise.without("start")), 1)
        with self.assertRaisesRegex(ValueError, "pairs"):
            Circuit(2).CX(0, 1).M(0, 1).noise(Pauli(x=0.1).at("start").on((0, 1))).program()


class SI1000Tests(Case):
    def test_si1000_is_its_channels_written_out(self):
        """SI1000(p) prices a surface memory as its channels written out layer by layer do, to second order in p: p / 10 after a one-qubit gate, p after a pair, a flip of 5p before a read and of 2p after a reset, and an idle of 2p in a layer that reads, else p / 10."""
        from qliff.codes import surface
        from qliff.noise import SI1000

        p = 1e-3

        def written(c):
            out, layers, depth, wall = Circuit(), [], {}, 0
            used = sorted({q for _n, t, _a in c.instructions for q in t})
            for name, t, _a in c.instructions:
                if name == "TICK":
                    wall = len(layers)
                    continue
                for op in ([t[i : i + 2] for i in range(0, len(t), 2)] if name in ("CX", "CZ") else [(q,) for q in t]):
                    k = max([wall, *(depth.get(q, 0) for q in op)])
                    layers += [[] for _ in range(k + 1 - len(layers))]
                    layers[k].append((name, op))
                    depth.update(dict.fromkeys(op, k + 1))
            for layer in layers:
                for name, op in layer:
                    if name in ("M", "MR"):
                        out.append("X_ERROR", op, 5 * p)
                    out.append(name, op)
                    if name in ("CX", "CZ"):
                        out.append("DEPOLARIZE2", op, p)
                    elif name in ("R", "MR"):
                        out.append("X_ERROR", op, 2 * p)
                    elif name != "M":
                        out.append("DEPOLARIZE1", op, p / 10)
                hit = {q for _n, op in layer for q in op}
                reads = any(name in ("M", "MR", "R") for name, _op in layer)
                if [q for q in used if q not in hit]:
                    out.append(
                        "DEPOLARIZE1",
                        [q for q in used if q not in hit],
                        2 * p if reads else p / 10,
                    )
                out.tick()
            for d in c.detectors:
                out.detector(*d)
            for i, recs in c.observables:
                out.observable(i, *recs)
            return out

        def run(basis):
            c = surface(3).memory(2, basis=basis)
            got, want = (
                sorted((det, obs, prob) for prob, det, obs in m.dem().mechanisms)
                for m in (c.noise(SI1000(p)), written(c))
            )
            self.assertEqual([m[:2] for m in got], [m[:2] for m in want])
            np.testing.assert_allclose([m[2] for m in got], [m[2] for m in want], rtol=1e-3)

        self.both(run)
