"""Noise pieces' laws that no exact table shows, sampled at 7 sigma or more: signed expectations, state changes that persist, readout crosstalk and resets by each shot's state, coherent turns, correlation in time and space on hidden chains, the shot clock and heat's kernel, _LeakySimulator's leakage, loss against its density-matrix law, the coupler's law, a failed gate on both samplers, and the coins of a dead gate."""

import math
import random
import warnings
from collections import Counter

import numpy as np

from qliff import Circuit, _abi, _core, _sample
from qliff._lower import schedule
from qliff._util import intp
from qliff.codes import repetition, surface
from qliff.noise import (
    AD,
    Clock,
    Coupler,
    Crosstalk,
    Dead,
    Depolarize,
    Detune,
    GAD,
    Leakage,
    Level,
    Loss,
    Off,
    Pauli,
    Readout,
    Reset,
    Turn,
    ZZ,
)
from qliff.noise.base import Noise
from qliff.noise.channel import GeneralizedDamping, make_channel
from qliff.noise.correlated import expm
from qliff.noise.leakage import _LeakageModel, _LeakySimulator
from qliff.simulator import CLIFFORD_OPS, GATES_2, MEAS, Simulator

from .. import _dense
from .._dense import H, I, X, Y, Z, expect, rx, rz
from .._kit import frame, pairs
from .._nchan import (
    READ,
    T,
    ZERO,
    ZETA,
    coin,
    idle,
    measure,
    prep,
    spare,
    turn_ramsey,
    zz_ramsey,
)
from .._nhidden import (
    FAULT,
    WAIT,
    arrays,
    falloff,
    fault,
    laid,
    line,
    probe,
    read,
)
from .._nleak import (
    check,
    coupled,
    coupler_law,
    held,
    hop_twice,
    kicked,
    kinds,
    kinds_law,
    one,
    pair,
    partners,
)
from ..harness import BASES, Case, swap_xz, zoo

SIG = 7.0  # per comparison: a test makes at most about 100, so a chance failure stays below 1e-9
WIDE = 8.0
N = 20_000
SAMPLERS = ((None, "frame"), (_core.shot_sample, "shot"))


def records(c, noise, seed, shots=N):
    return c.noise(noise).sample(shots, seed=seed, records=True).records


class SignedTests(Case):
    def close(self, c, pauli, want, shots=40_000, seed=7, **kw):
        """<pauli> of `c` is `want` within SIG of its own standard errors (to f32, when the estimate has none)."""
        got, err = c.expect(pauli, shots=shots, seed=seed, error=True, **kw)
        self.assertLessEqual(
            abs(got - want),
            SIG * err + 1e-7,  # the error table stores rates as f32
            f"<{pauli}> = {got:.4f} +- {err:.4f}, want {want:.4f}",
        )

    def test_expectations_are_the_exact_values(self):
        """Signed sampling reproduces the exact expectations: rotations at Clifford, generic and wasteful angles, damping instructions, AD (exact, positive, with tphi on both sides of T2 = T1) over a wait, GAD gate after gate to its fixed point, and a rotation under depolarising, stratified or flat."""
        zero = np.array([1, 0], dtype=complex)
        for name, prep_, gate, thetas, observables in (
            ("RZ", H, rz, (0.0, math.pi / 6, math.pi / 4, math.pi, 2.5, 3.0), "XY"),
            ("RX", I, rx, (math.pi / 6, math.pi / 3, math.pi / 2, 4.0), "ZY"),
        ):
            for theta in thetas:
                c = Circuit(1)
                if name == "RZ":
                    c.H(0)
                c.append(name, [0], theta)
                psi = gate(theta) @ prep_ @ zero
                for obs in observables:
                    with self.subTest(name=name, theta=theta, obs=obs):
                        self.close(
                            c,
                            obs,
                            expect(psi, {"X": X, "Y": Y, "Z": Z}[obs]),
                            shots=20_000,
                        )
        for name, arg in (
            ("AMPLITUDE_DAMP", 0.1),
            ("AMPLITUDE_DAMP", 0.3),
            ("GeneralizedDamping", GeneralizedDamping(0.4, 0.8, 0.2)),
        ):
            ch = make_channel(name, arg)
            with self.subTest(name=name, arg=arg):
                self.close(Circuit(1).X(0).append(name, [0], arg), "Z", ch.tau - ch.mu)
                self.close(Circuit(1).H(0).append(name, [0], arg), "X", ch.lam)
        t1, t = 20e-6, 15e-6
        for piece, t2 in (
            (AD(t1), 2 * t1),
            (AD(t1).positive(), t1),
            (AD(t1, 20e-6), None),
            (AD(t1, 40e-6), None),
            (AD(t1, 120e-6), None),
        ):
            t2 = t2 or 1 / (0.5 / t1 + 1 / piece.tphi)
            with self.subTest(piece=piece):
                self.close(idle("X", t, piece), "Z", 1 - 2 * math.exp(-t / t1))
                self.close(idle("XX", t, piece), "Z", 1.0)
                for gates, sign in (("H", 1), ("XH", -1)):
                    self.close(idle(gates, t, piece), "X", sign * math.exp(-t / t2))
                    self.close(idle(gates, t, piece), "Y", 0.0)
        g = 0.2
        for p in (0.9, 0.5, 0.2):
            ch = GeneralizedDamping.from_gamma(g, p)
            for n, piece in ((4, GAD(g, p)), (60, GAD(g, p).positive())):
                for start in (1.0, -1.0):
                    c = Circuit(1)
                    if start < 0:
                        c.X(0)
                    for _ in range(n):
                        c.Z(0)
                    steps = n + (start < 0)
                    with self.subTest(p=p, n=n, start=start):
                        self.close(
                            c.noise(piece),
                            "Z",
                            ch.mu**steps * start + ch.tau * (1 - ch.mu**steps) / (1 - ch.mu),
                        )
        c = Circuit(1).H(0).append("RZ", [0], math.pi / 5).append("DEPOLARIZE1", [0], 0.05)
        for stratify in (True, False):
            self.close(
                c,
                "X",
                math.cos(math.pi / 5) * (1 - 4 * 0.05 / 3),
                shots=20_000,
                seed=1 + stratify,
                stratify=stratify,
            )

    def test_signed_damping_on_the_frame_is_the_per_shot_law(self):
        """Exact AD(t1, tphi) with T2 > T1 on half the qubits of a d = 3 surface memory takes the frame path; its weighted detector rates, observable flips and pair parities are the per-shot sampler's on the same program, with the same spread; on one idle qubit the weighted record is the channel's own; both bases."""
        n = 200_000

        def weighted(p, raw):
            det, obs = (
                _abi.unpack(_abi.table(raw[k], n, m), m).astype(np.float64)
                for k, m in (
                    ("detectors", p.n_detectors),
                    ("observables", p.n_observables),
                )
            )
            i, j = np.triu_indices(det.shape[1], 1)
            w = _abi.from_bytes(raw["weights"], np.float64)[:, None]
            return [
                w * x
                for x in (
                    np.hstack([det, obs]),
                    (det[:, i] != det[:, j]).astype(np.float64),
                )
            ]

        def check(basis):
            c = surface(3).memory(3)[basis]
            q = np.arange(c.num_qubits)
            p = c.noise(Depolarize(2e-3) + AD(np.full(len(q), 50e-6), np.where(q % 2 == 0, 300e-6, 60e-6))).program()
            self.assertEqual((p.path(), p.has_signed), ("frame", True))
            kw = dict(records=False, detectors=True, observables=True, truth=False)
            fast, slow = weighted(p, _core.frame_sample(p, n, 11, **kw)), weighted(p, _core.shot_sample(p, n, 12, **kw))
            for a, b in zip(fast, slow):
                sa, sb = a.std(0, ddof=1) / math.sqrt(n), b.std(0, ddof=1) / math.sqrt(n)
                z = np.abs(a.mean(0) - b.mean(0)) / np.sqrt(sa**2 + sb**2)
                self.assertLessEqual(float(z.max()), 7.5)
                self.assertLess(float(np.abs(sa / sb - 1.0).max()), 0.15, "the same spread")

        self.both(check)
        t1, tphi, t = 20e-6, 120e-6, 15e-6
        t2 = 1 / (0.5 / t1 + 1 / tphi)
        c = Circuit(1).H(0).tick(t).H(0).M(0).noise(Noise(AD(t1, tphi), times=ZERO))
        s = c.sample(n, seed=3)
        v = s.weights * s.records[:, 0]
        self.assertLessEqual(abs(v.mean() - (1 - math.exp(-t / t2)) / 2), SIG * v.std() / math.sqrt(n))


def joint(r) -> np.ndarray:
    return np.bincount(intp(2 * r[:, 0].astype(np.int64) + r[:, 1]), minlength=4)


def reads(c, basis, how, *qs):
    if basis == "X":
        c.H(*qs)
    getattr(c, how)(*qs)
    if basis == "X":
        c.H(*qs)

    return c.tick()


class ReadoutTests(Case):
    def test_state_changes_persist(self):
        """A state flip is read again by a second measurement without reset (state=1), unlike a record flip (state=0); a decay or excitation the read makes changes what the next read finds (seen before the record, the rest after); an MR's reset meets what the read found; both bases."""
        p = 0.05

        def check(basis):
            c = measure(measure(prep(Circuit(1), basis, 0, 0), basis, 0), basis, 0)
            r = records(c, Readout(p, 0.0, state=1.0), seed=4).astype(bool)
            self.assertEqual(int((r[:, 0] & ~r[:, 1]).sum()), 0)
            self.assertRate(int(r[:, 0].sum()), N, p, SIG)
            self.assertRate(int(r[:, 1].sum()), N, p + (1 - p) * p, SIG)
            r = records(c, Readout(p, 0.0, state=0.0), seed=5).astype(bool)
            self.assertRate(int((r[:, 0] & ~r[:, 1]).sum()), N, p * (1 - p), SIG)
            self.assertRate(int((r[:, 0] & r[:, 1]).sum()), N, p * p, SIG)
            p01, p10, g, e = 0.02, 0.08, 0.1, 0.03
            for seen in (0.0, 0.5):
                for bit in (0, 1):
                    c = measure(measure(prep(Circuit(1), basis, 0, bit), basis, 0), basis, 0)
                    r = records(c, Readout(p01, p10, decay=g, excite=e, seen=seen), seed=12).astype(bool)
                    self.assertRate(
                        int(r[:, 0].sum()),
                        N,
                        p01 if bit == 0 else 1.0 - p10,
                        SIG,
                        msg=f"seen={seen} bit={bit}",
                    )
                    one = (1.0 - g * seen) if bit else e * seen
                    one = one * (1.0 - g * (1.0 - seen)) + (1.0 - one) * e * (1.0 - seen)
                    self.assertRate(
                        int(r[:, 1].sum()),
                        N,
                        one * (1.0 - p10) + (1.0 - one) * p01,
                        SIG,
                        msg=f"second read, seen={seen} bit={bit}",
                    )

        self.both(check)
        c = Circuit(1).X(0).MR(0).M(0)
        r = records(c, Readout(0.0, 0.2, decay=0.2, seen=1.0) + Reset(0.0, 0.5), seed=13).astype(bool)
        self.assertRate(int(r[:, 1].sum()), N, 0.8 * 0.5 * 0.8, SIG)
        r = records(c, Readout(0.0, 0.0, decay=0.2) + Reset(0.0, 0.5), seed=14).astype(bool)
        self.assertRate(int(r[:, 1].sum()), N, 0.5, SIG)

    def test_flips_by_outcome(self):
        """On both samplers and in both bases: crosstalk flips each record by the other's outcome (the four joint record rates of a coin beside a fixed bit), a hit knocks a |1> neighbour to 0 and a |0> one to 1 and measures one in superposition, and a pair's two records flip together, layer by layer."""
        p1, p0, h1, h0 = 0.2, 0.05, 0.15, 0.04
        p = {0: p0, 1: p1}

        def around(basis, state):
            c = Circuit(2)
            prep(c, basis, 1, state or 0)
            for _ in range((basis == "X") + (state is None)):
                c.H(1)
            measure(c, basis, 0)
            for _ in range((basis == "X") + (state is None)):
                c.H(1)
            return measure(c.tick(), basis, 1)

        def check(basis):
            for bit in (0, 1):
                c = measure(
                    measure(coin(prep(Circuit(2), basis, 0, bit), basis, 1).tick(), basis, 0),
                    basis,
                    1,
                )
                program = c.noise(Readout(0.0, cross1=p1, cross0=p0, line=[0, 0])).program()
                want = np.zeros(4)
                for b in (0, 1):
                    for ra in (0, 1):
                        for rb in (0, 1):
                            fa, fb = p[b] if ra != bit else 1.0 - p[b], (p[bit] if rb != b else 1.0 - p[bit])
                            want[2 * ra + rb] += 0.5 * fa * fb
                for seed, (sampler, name) in enumerate(SAMPLERS):
                    got = joint(frame(program, N, seed=1 + seed, sampler=sampler, records=True)["records"])
                    for cell in range(4):
                        self.assertRate(
                            int(got[cell]),
                            N,
                            float(want[cell]),
                            SIG,
                            msg=f"bit={bit} cell={cell:02b} {name}",
                        )
            for state, want in ((1, 1.0 - h1), (0, h0), (None, 0.5 * (h1 + h0))):
                program = around(basis, state).noise(Readout(0.0, hit1=h1, hit0=h0, line=[0, 0]).on(0)).program()
                for seed, (sampler, name) in enumerate(SAMPLERS):
                    r = frame(program, N, seed=4 + seed, sampler=sampler, records=True)["records"]
                    self.assertRate(int(r[:, 1].sum()), N, want, SIG, msg=f"state={state} {name}")
            c = Circuit(2)
            prep(prep(c, basis, 0, 0), basis, 1, 1).tick().CZ(0, 1).CZ(0, 1).tick()
            program = reads(reads(c, basis, "MR", 0, 1), basis, "M", 0, 1).noise(Readout(0.0, pair=0.1)).program()
            for seed, (sampler, name) in enumerate(SAMPLERS):
                r = frame(program, N, seed=8 + seed, sampler=sampler, records=True)["records"] ^ np.array(
                    [0, 1, 0, 0], np.uint8
                )
                self.assertRate(int(r[:, 0].sum()), N, 0.1, SIG, msg=name)
                self.assertRate(int(r[:, 2].sum()), N, 0.1, SIG, msg=name)
                self.assertRate(int((r[:, 0] & r[:, 2]).sum()), N, 0.01, SIG, msg=name)

        self.both(check)


def states():
    return Circuit(5).X(0).H(2).CX(2, 3).X(4).tick().R(0, 1, 2).MR(4).tick().M(0, 1, 2, 3, 4)


class ResetTests(Case):
    def test_fails_by_each_shots_state(self):
        """A reset that meets a coin fails by each shot's own outcome, each direction at its own rate, its partner untouched, on both samplers and in the X frame (Hadamard conjugate) too; an MR's record is untouched; a start flip before a reset that fails by state is a state the reset meets."""
        p01, p10 = 0.04, 0.25
        program = states().noise(Reset(p01, p10)).program()
        for name, p in (("Z", program), ("X", swap_xz(program))):
            for sampler, path in SAMPLERS:
                with self.subTest(frame=name, sampler=path):
                    r = frame(p, N, seed=1, sampler=sampler, records=True)["records"].astype(bool)
                    _q0, _q1, q2, q3, _q4 = r[:, 1:].T
                    self.assertTrue(r[:, 0].all())
                    self.assertRate(int((q2 & q3).sum()), int(q3.sum()), p10, SIG)
                    self.assertRate(int((q2 & ~q3).sum()), int((~q3).sum()), p01, SIG)
        c = Circuit(2).M(0).R(1).M(1)
        r = records(c, Pauli(x=0.5).at("start") + Reset(0.0, 0.2), seed=10)
        self.assertRate(int(r[:, 1].sum()), N, 0.5 * 0.2, SIG)


def turned(c, zeta, shots, seed):
    """
    Detection events of `c` with the coupling as the coherent turn exp(-i Phi Z / 2) on each
    stretch of a qubit's Z, Phi from the outcomes this shot's measurements met (where ZZ
    lands: `ZZ._places`), a state vector per shot. Gates H, X, Z, CX, CZ; M, MR and R.
    """
    s = schedule(c)
    places = ZZ(zeta)._places(s)
    empty = np.zeros(0, dtype=np.int64)
    (sid, src, _a, _b, sign, lap, flip), (close, sq), _p1 = places or (
        (empty,) * 7,
        (empty, empty),
        None,
    )
    turn = sign * zeta * lap
    n = c.num_qubits
    rng = np.random.default_rng(seed)
    psi = np.zeros((shots, 2**n), complex)
    psi[:, 0] = 1.0
    idx = np.arange(2**n)
    bit = lambda q: (idx >> q) & 1  # noqa: E731
    met, recs = {}, []
    for i in range(s.num_ops + 1):
        for st in np.flatnonzero(close == i):
            hit = sid == st
            if hit.any():
                phi = sum(t * (met[int(r)] ^ int(f)) for t, r, f in zip(turn[hit], src[hit], flip[hit]))
                psi *= np.exp(-0.5j * phi[:, None] * (1 - 2 * bit(int(sq[st])))[None, :])
        if i == s.num_ops:
            break
        kind, code, q, r = int(s.kind[i]), int(s.code[i]), int(s.a[i]), int(s.b[i])
        if kind == 1:
            p1 = (np.abs(psi) ** 2 * bit(q)).sum(axis=1)
            out = rng.random(shots) < p1
            psi *= bit(q)[None, :] == out[:, None]
            psi /= np.sqrt((np.abs(psi) ** 2).sum(axis=1, keepdims=True))
            met[i] = out.astype(np.int64)
            if code != 2:
                recs.append(out)
            if code != 0:
                psi = np.where(out[:, None], psi[:, idx ^ (1 << q)], psi)
        elif code == 0:
            lo, hi = psi[:, idx & ~(1 << q)], psi[:, idx | (1 << q)]
            psi = (lo + (1 - 2 * bit(q))[None, :] * hi) / math.sqrt(2)
        elif code == 3:
            psi = psi[:, idx ^ (1 << q)]
        elif code == 5:
            psi = psi * (1 - 2 * bit(q))[None, :]
        elif code == 6:
            psi = psi[:, idx ^ (bit(q) << r)]
        elif code == 7:
            psi = psi * (1 - 2 * (bit(q) & bit(r)))[None, :]
        else:
            raise NotImplementedError(code)
    rec = np.stack(recs, axis=1).astype(np.uint8)
    ref = np.array(c.run(seed=0).record, np.uint8)

    return np.stack(
        [rec[:, list(d)].sum(1) % 2 ^ ref[list(d)].sum() % 2 for d in c.detectors],
        axis=1,
    ).astype(np.uint8)


class CoherentTests(Case):
    def test_slow_parts_reach_the_shots(self):
        """A slow turn's hidden chain carries its price E[sin^2(n theta / 2)] into the shots, at a mean of 0.2 and at a zero mean, about Z and about X."""
        for axis, n, mu, sigma, shots in (
            ("Z", 4, 0.2, 0.1, 400_000),
            ("Z", 4, 0.0, 0.2, 100_000),
            ("X", 3, 0.0, 0.2, 100_000),
        ):
            with self.subTest(axis=axis, mu=mu):
                c = turn_ramsey(axis, [axis] * 3).noise(Turn(mu, axis, sigma=sigma))
                want = (1 - math.cos(n * mu) * math.exp(-((n * sigma) ** 2) / 2)) / 2
                self.assertRate(int(c.sample(shots, seed=2).detectors.sum()), shots, want, SIG)

    def test_interference(self):
        """Errors that differ by a stabiliser with a fixed sign interfere as sets: on a GHZ state read in Z, X-turns on its four qubits make X0 X1 the same error as X2 X3, and the pair's probability is |u0 u1 + u2 u3|^2, not the sum. The sites alone are off by far more than shot noise, and the sampled law with the walk's pair events (hidden chains, set where the earlier error fires) is the exact one."""
        th = np.array([0.25, 0.22, 0.2, 0.27])
        c = Circuit(4).R(0, 1, 2, 3).H(0).CX(0, 1).CX(1, 2).CX(2, 3).Y(0, 1, 2, 3).M(0, 1, 2, 3)
        c = c.detector(-4, -3).detector(-3, -2).detector(-2, -1)
        turn = Turn(th, "X").after("Y")
        psi = np.zeros(16, complex)
        psi[0] = psi[15] = 1 / math.sqrt(2)
        for q in range(4):
            ry = math.cos(th[q] / 2) * np.eye(2) - 1j * math.sin(th[q] / 2) * X
            psi = np.moveaxis(
                np.tensordot(ry @ Y, np.moveaxis(psi.reshape([2] * 4), q, 0), axes=1),
                0,
                q,
            ).reshape(16)
        bits = (np.arange(16)[:, None] >> np.array([3, 2, 1, 0])) & 1
        dets = np.stack(
            [bits[:, 0] ^ bits[:, 1], bits[:, 1] ^ bits[:, 2], bits[:, 2] ^ bits[:, 3]],
            axis=1,
        )
        want = np.bincount(dets @ np.array([1, 2, 4]), np.abs(psi) ** 2, 8)
        shots = 2_000_000
        s = c.noise(turn).sample(shots, seed=7)
        got = np.bincount(intp(s.detectors.astype(np.int64) @ np.array([1, 2, 4])), minlength=8) / shots
        noise = np.sqrt(want * (1 - want) / shots)
        sites = np.zeros(8)
        sites[0] = 1.0
        for q, d, _o in c.noise(turn).dem().mechanisms:
            m = sum(1 << k for k in d)
            sites = (1 - q) * sites + q * sites[np.arange(8) ^ m]
        self.assertGreater(np.max(np.abs(sites - want) / noise), 2 * SIG)
        self.assertLess(np.max(np.abs(got - want) / noise), SIG)

    def test_zz_reads_a_coin(self):
        """A qubit in |+> beside a neighbour that reads a coin flips only where the neighbour read 1, at sin^2(zeta L / 2), on both paths; read in Z it never flips."""
        p = math.sin(ZETA * (READ + T) / 2) ** 2
        for slow in (False, True):
            with self.subTest(slow=slow):
                shots = zz_ramsey("X", "+", slow).noise(ZZ(ZETA)).sample(100_000, seed=1 + slow)
                d, m = shots.detectors[:, 0], shots.records[:, -2]
                self.assertRate(int(d[m == 1].sum()), int((m == 1).sum()), p, SIG)
                self.assertEqual(int(d[m == 0].sum()), 0)
                self.assertEqual(
                    int(zz_ramsey("Z", "+", slow).noise(ZZ(ZETA)).sample(10_000, seed=3).detectors.sum()),
                    0,
                )

    def test_zz_against_a_state_vector(self):
        """ZZ on a repetition memory whose ancillas are flipped to |1> after one round's read (XX checks on |+> in X, ZZ checks on |0> in Z): detector rates and pairs on both paths match the coherent turn, a state vector per shot."""

        def memory(basis, slow):
            c = Circuit(5 + slow).R(0, 1, 2)
            if basis == "X":
                c.H(0, 1, 2)
            for r in range(3):
                c.tick().R(3, 4)
                if basis == "X":
                    c.H(3, 4).tick().CX(3, 0, 4, 1).tick().CX(3, 1, 4, 2).tick().H(3, 4)
                else:
                    c.CX(0, 3, 1, 4).tick().CX(1, 3, 2, 4)
                c.tick().M(3, 4)
                if r == 0:
                    c.X(3, 4)
                c.tick(2e-6)
                for k in (-2, -1):
                    c.detector(k) if r == 0 else c.detector(k, k - 2)
            if basis == "X":
                c.H(0, 1, 2)
            c.M(0, 1, 2)
            c.detector(-3, -2, -5).detector(-2, -1, -4)
            return spare(c, slow)

        def check(basis):
            b = turned(memory(basis, False), ZETA, 100_000, seed=6)
            for slow in (False, True):
                a = memory(basis, slow).noise(ZZ(ZETA)).sample(100_000, seed=7 + slow).detectors
                if basis == "X":
                    self.assertGreater(a.mean(), 0.05)
                else:
                    self.assertEqual(int(a.sum()), 0)
                self.assertSameStatistics(
                    a,
                    b,
                    WIDE,
                    msg=f"{basis} slow={slow}: stabiliser form against the state vector",
                )

        self.both(check)

    def test_shared_offset(self):
        """Detune(shared=True), two qubits read after a wait t: each flips at E[sin^2(sigma_q z t / 2)], both together at E[sin^2 sin^2] over one normal z (unshared: the product), on both paths; in |0> they never flip."""
        t, s1, s2, n = 1e-6, 4e5, 6e5, 200_000
        e = lambda k: math.exp(-((k * t) ** 2) / 2)  # noqa: E731  E[cos(k z t)]
        p1, p2 = (1 - e(s1)) / 2, (1 - e(s2)) / 2
        both = (1 - e(s1) - e(s2) + (e(s1 + s2) + e(s1 - s2)) / 2) / 4
        self.assertGreater(both, 2.5 * p1 * p2)

        def check(basis):
            on = basis == "X"
            for shared, pair in ((True, both), (False, p1 * p2)):
                for slow in (False, True):
                    c = spare(Circuit(2 + slow), slow).R(0, 1)
                    if on:
                        c.H(0, 1)
                    c.tick(t)
                    if on:
                        c.H(0, 1)
                    c.M(0, 1).detector(-2).detector(-1)
                    d = c.noise(Detune(np.array([s1, s2]), shared=shared)).sample(n, seed=10 + slow).detectors
                    self.assertRate(int(d[:, 0].sum()), n, on * p1, SIG)
                    self.assertRate(int(d[:, 1].sum()), n, on * p2, SIG)
                    self.assertRate(
                        int((d[:, 0] & d[:, 1]).sum()),
                        n,
                        on * pair,
                        SIG,
                        msg=f"shared={shared} slow={slow}",
                    )

        self.both(check)


N_HIDDEN = 200_000
# sigmas per comparison: no test here makes more than a few hundred, so a chance failure stays below 1e-9
S = 7.0
Q, T_CLOCK = 3, 4


def held_level(levels, start, p, size, groups=1):
    m, w = np.minimum(np.asarray(levels) * p, 1.0), np.asarray(start)
    mean = size * (w @ m)
    var = size * (w @ (m * (1 - m))) + size**2 * (w @ m**2 - (w @ m) ** 2)

    return groups * mean, groups * var


def counts(c, shots=N_HIDDEN, seed=1, truth=False):
    s = c.sample(shots, seed=seed, truth=truth)

    return s.detectors.sum(axis=1, dtype=np.float64), s


def autocorr(x, lag):
    x = x - x.mean()

    return float((x[lag:] * x[:-lag]).mean() / x.var())


def bartlett(rho, n):
    # Bartlett's standard error of a sample autocorrelation, for a series whose correlations are rho(j)
    return math.sqrt((1.0 + 2.0 * sum(rho(j) ** 2 for j in range(1, 200))) / n)


def law(levels, share, p, m=Q * T_CLOCK):
    # faults per shot given the level are Binomial(m, p * level): (E[count | level], the variance of a count, its part between levels)
    mean = m * p * np.asarray(levels)
    within = (np.asarray(share) * mean * (1.0 - p * np.asarray(levels))).sum()
    between = (np.asarray(share) * mean**2).sum() - ((np.asarray(share) * mean).sum()) ** 2

    return mean, within + between, between


def rep_memory(basis, rounds=3, wait=2e-6):
    """
    A three-qubit repetition memory written out by hand (data 0-2, ancillas 3, 4): XX
    checks on |+> data in X, ZZ checks on |0> data in Z, with a `wait` while the ancillas
    are read. Small enough for a state vector.
    """
    c = Circuit(5).R(0, 1, 2)
    if basis == "X":
        c.H(0, 1, 2)
    for r in range(rounds):
        c.tick().R(3, 4)
        if basis == "X":
            c.H(3, 4).tick().CX(3, 0, 4, 1).tick().CX(3, 1, 4, 2).tick().H(3, 4)
        else:
            c.CX(0, 3, 1, 4).tick().CX(1, 3, 2, 4)
        c.tick().M(3, 4).tick(wait)
        for k in (-2, -1):
            c.detector(k) if r == 0 else c.detector(k, k - 2)
    if basis == "X":
        c.H(0, 1, 2)
    c.M(0, 1, 2)
    c.detector(-3, -2, -5).detector(-2, -1, -4)

    return c


def statevector(c, sigma, shots, seed):
    """
    Detection events of circuit `c` with every qubit's frequency off by an offset drawn per
    shot from N(0, sigma^2): the exact coherent turn exp(-i delta t Z / 2) on every wait of
    the schedule, a state vector per shot. Gates H, X, Z, CX; M and R.
    """
    s = schedule(c)
    n = c.num_qubits
    rng = np.random.default_rng(seed)
    delta = rng.normal(0.0, sigma, (shots, n))
    psi = np.zeros((shots, 2**n), complex)
    psi[:, 0] = 1.0
    idx = np.arange(2**n)
    bit = lambda q: (idx >> q) & 1  # noqa: E731
    events = [(3 * int(at) + (2 if s.idle_after is not None and s.idle_after[w] else 0), "wait", int(q), float(dt))
              for w, (at, q, dt) in enumerate(zip(s.idle_at, s.idle_q, s.idle_dt))]  # fmt: skip
    events += [(3 * i + 1, "op", i, 0.0) for i in range(s.num_ops)]
    records = []
    for _key, what, x, dt in sorted(events, key=lambda e: e[0]):
        if what == "wait":
            sign = 1 - 2 * bit(x)
            psi *= np.exp(-0.5j * delta[:, x : x + 1] * dt * sign[None, :])
            continue
        kind, code, a, b = int(s.kind[x]), int(s.code[x]), int(s.a[x]), int(s.b[x])
        if kind == 1:
            p1 = (np.abs(psi) ** 2 * bit(a)).sum(axis=1)
            out = rng.random(shots) < p1
            psi *= bit(a)[None, :] == out[:, None]
            psi /= np.sqrt((np.abs(psi) ** 2).sum(axis=1, keepdims=True))
            if code != 2:
                records.append(out)
            if code != 0:
                flip = out[:, None] & np.ones(2**n, bool)
                psi = np.where(flip, psi[:, idx ^ (1 << a)], psi)
        elif code == 0:
            lo, hi = psi[:, idx & ~(1 << a)], psi[:, idx | (1 << a)]
            psi = (lo + (1 - 2 * bit(a))[None, :] * hi) / math.sqrt(2)
        elif code == 3:
            psi = psi[:, idx ^ (1 << a)]
        elif code == 5:
            psi = psi * (1 - 2 * bit(a))[None, :]
        elif code == 6:
            psi = psi[:, idx ^ (bit(a) << b)]
        else:
            raise NotImplementedError(code)
    rec = np.stack(records, axis=1).astype(np.uint8)
    ref = np.array(c.run(seed=0).record, np.uint8)
    det = np.stack(
        [rec[:, list(d)].sum(1) % 2 ^ ref[list(d)].sum() % 2 for d in c.detectors],
        axis=1,
    )

    return det.astype(np.uint8)


class ChainTests(Case):
    def test_in_time(self):
        """A level that persists from round to round: P(a qubit faults at round 0 and at round k) = E[m]^2 + rho^k Var[m], rho = exp(-gap / memory), under a Level redrawn from `start`. Detune's one offset bunches a qubit's flips at E[sin^4(delta t / 2)]."""
        n, t = 2, 5

        def check(basis):
            p, mod = 0.03, Level((0.5, 2.0, 6.0), start=(0.6, 0.3, 0.1), memory=2 * WAIT)
            c = probe(basis, n, [range(n)] * t).noise(fault(basis, p) + mod)
            a = arrays(c)
            m, w = p * a["spec_level"], a["spec_init"]
            d = c.sample(N_HIDDEN, seed=4).detectors.reshape(N_HIDDEN, t, n)
            for k in range(1, t):
                want = (w @ m) ** 2 + math.exp(-k / 2) * (w @ m**2 - (w @ m) ** 2)
                self.assertRate(
                    int((d[:, 0] & d[:, k]).sum()),
                    N_HIDDEN * n,
                    want,
                    S,
                    f"level lag {k}",
                )

        self.both(check)
        sig, wait = 3e5, 1e-6
        c = Circuit(1)
        for w in (wait, 2 * wait, wait):
            c.R(0).H(0).tick(w).H(0).M(0)
            c.detector(-1)
        d = c.noise(Detune(sig)).sample(N_HIDDEN, seed=15).detectors
        x = (sig * wait) ** 2
        both = (3 - 4 * math.exp(-x / 2) + math.exp(-2 * x)) / 8
        self.assertRate(int((d[:, 0] & d[:, 2]).sum()), N_HIDDEN, both, S)
        self.assertGreater(both, 1.5 * ((1 - math.exp(-x / 2)) / 2) ** 2)

    def test_in_space(self):
        """Sites that share a hidden source fault together: under a Level of mean 1 two qubits fault at p^2 prod (1 + g g' V) over their shared sources (along a shape, and at range inf), two Levels on one piece give p^2 E[G^2] E[L]^2, and two record rows under one level E[M^2] p q."""
        n, p, cutoff = 7, 0.1, 0.05
        dist = np.abs(np.arange(n)[:, None] - np.arange(n)[None, :])

        def check(basis):
            for shape, reach in (("exp", 2.0), ("step", 1.0), ("exp", math.inf)):
                gain = np.ones((n, 1)) if reach == math.inf else falloff(shape, dist, reach, cutoff)
                level = Level(
                    (0.5, 1.5),
                    start=(0.5, 0.5),
                    range=reach,
                    shape=shape,
                    cutoff=cutoff,
                )
                c = probe(basis, n, [range(n)]).noise(line(fault(basis, p) + level, n))
                v = float(arrays(c)["spec_level"].var())
                d = c.sample(N_HIDDEN, seed=5).detectors
                for q in range(1, n):
                    want = p * p * float(np.prod(1 + gain[0] * gain[q] * v))
                    self.assertRate(
                        int((d[:, 0] & d[:, q]).sum()),
                        N_HIDDEN,
                        want,
                        S,
                        f"level {shape} range {reach} distance {q}",
                    )

            g, gw, lv, lw = (1, 4), (0.8, 0.2), (0.5, 3), (0.7, 0.3)
            two = fault(basis, 0.05) + Level(g, start=gw) + Level(lv, start=lw, range=0)
            d = probe(basis, 4, [range(4)]).noise(line(two, 4)).sample(N_HIDDEN, seed=4).detectors
            self.assertRate(
                int((d[:, 0] & d[:, 3]).sum()),
                N_HIDDEN,
                0.05**2 * np.dot(np.square(g), gw) * np.dot(lv, lw) ** 2,
                S,
                "two Levels",
            )

            c = Circuit(3)
            if basis == "X":
                c.H(0, 1, 2)
            readout = c.MX if basis == "X" else c.M
            readout(0, 1, 2).R(2)
            if basis == "X":
                c.H(2)
            readout(2)
            for r in range(4):
                c.detector(r)
            q = 0.02
            noise = Readout(q, cross1={(0, 1): q}, cross0={(0, 1): q}) + Reset(q) + Level((1.0, 5.0), start=(0.5, 0.5))
            d = c.noise(noise).sample(N_HIDDEN, seed=3).detectors
            self.assertRate(
                int((d[:, 0] & d[:, 2]).sum()),
                N_HIDDEN,
                13 * q * q,
                S,
                "two record rows share the level",
            )
            self.assertRate(
                int(d[:, 3].sum()),
                N_HIDDEN,
                6 * q - 2 * 13 * q * q,
                S,
                "a record and the reset before it",
            )

        self.both(check)

    def test_held_for_the_shot(self):
        """A level drawn once per shot: faults per shot have the mean and the variance of the mixture, under a Level with memory=inf at range 0 (a level per qubit) and range inf (one for all, a rare bad Level((1, 50), start=(0.98, 0.02)))."""
        n, t = 4, 8
        cases = (
            ("level range 0", 0.05, Level((0.5, 4), start=(0.7, 0.3), range=0), t, n),
            ("level", 0.004, Level((1, 50), start=(0.98, 0.02)), n * t, 1),
        )

        def check(basis):
            for name, p, mod, size, groups in cases:
                c = probe(basis, n, [range(n)] * t).noise(line(fault(basis, p) + mod, n))
                a = arrays(c)
                mean, var = held_level(a["spec_level"], a["spec_init"], p, size, groups)
                rate = mean / (n * t)
                self.assertGreater(var, 1.3 * n * t * rate * (1 - rate), name)
                faults = c.sample(N_HIDDEN, seed=3).detectors.sum(axis=1, dtype=np.float64)
                self.assertLessEqual(abs(faults.mean() - mean), S * math.sqrt(var / N_HIDDEN), name)
                spread = (faults - mean) ** 2
                self.assertLessEqual(
                    abs(spread.mean() - var),
                    S * spread.std() / math.sqrt(N_HIDDEN),
                    name,
                )

        self.both(check)

    def test_pushes(self):
        """A fault that pushes a chain makes later faults likelier: a Level put up by one piece's fault (by=) or by a leak scales another piece's. A Level also scales a leak rate and a loss rate by its mean."""

        def check(basis):
            hook = Pauli(**{FAULT[basis]: 0.2}).after(basis).on(0)
            later = Pauli(**{FAULT[basis]: 0.02}).after(basis).on(1)
            later.name = "later"
            d = (
                probe(basis, 2, [[0], [1]])
                .noise(line(hook + later + Level((1, 10), by="pauli", of="later"), 2))
                .sample(N_HIDDEN, seed=21)
                .detectors
            )
            first = d[:, 0] == 1
            self.assertRate(int(d[first, 3].sum()), int(first.sum()), 0.2, S, "pushed by the hook")
            self.assertRate(int(d[~first, 3].sum()), int((~first).sum()), 0.02, S, "not pushed")

        self.both(check)

        c = Circuit(3).X(0, 1).CX(0, 1).tick().X(2).tick().M(2)
        c.detector(-1)

        def leaked(noise):
            s = c.noise(noise).sample(N_HIDDEN, seed=6, truth=True)
            out = np.zeros(N_HIDDEN, bool)
            out[s.truth.leaks[:, 0]] = True
            return out, s.detectors[:, 0].astype(bool)

        base, up = (
            leaked(noise)[0].mean()
            for noise in (
                Leakage(0.2),
                Leakage(0.2) + Level((1, 3), start=(0.5, 0.5), of="leakage"),
            )
        )
        self.assertLessEqual(
            abs(up - 2 * base),
            S * math.sqrt((up * (1 - up) + 4 * base * (1 - base)) / N_HIDDEN),
            "a leak rate at the mean, x2",
        )
        out, d = leaked(Leakage(0.2) + Pauli(x=0.02).after("X").on(2) + Level((1, 10), by="leakage", of="pauli"))
        self.assertRate(int(d[out].sum()), int(out.sum()), 10 * 0.02, S, "after a leak")
        self.assertRate(int(d[~out].sum()), int((~out).sum()), 0.02, S, "with no leak")
        lost = Circuit(1).X(0).tick().M(0)
        s = lost.noise(Loss(0.1) + Level((1, 4), start=(0.5, 0.5), of="loss")).sample(N_HIDDEN, seed=7)
        self.assertRate(int(s.lost.sum()), N_HIDDEN, 0.1 * 2.5, S, "a loss rate at the mean, x2.5")

    def test_a_switch_carries_a_signed_table(self):
        """Level((0, 1)) on exact AD (signed, T2 > T1): in a bad spell the damping, out of it nothing, so the weighted rate is the spell's share of AD's own."""
        on, n = 0.3, 400_000
        c = Circuit(1).R(0).X(0).tick(10e-6).M(0)
        c.detector(-1)
        x, y = (
            s.weights * s.detectors[:, 0]
            for s in (
                c.noise(AD(20e-6) + Level((0, 1), start=(1 - on, on), of="ad")).sample(n, seed=8),
                c.noise(AD(20e-6)).sample(n, seed=9),
            )
        )
        self.assertGreater(y.mean(), 0.1)
        self.assertLessEqual(
            abs(x.mean() - on * y.mean()),
            S * math.sqrt((x.var() + on * on * y.var()) / n),
        )

    def test_a_split_draw_is_one_draw(self):
        """
        A circuit that lists a later op of one qubit before an earlier op of the other (qubit 1's second CX before qubit 2's
        first) has the shots of the same circuit listed in time order, wherever the pair waits together: one site where a
        letter carries through the op between (XX through the CX 1 is the target of), two halves of one draw where it
        cannot (the 15 stop at every pair gate; XX at a CX 1 controls), under a hidden level too, which reaches the draw
        once. A Level pushed by split halves is refused: its push has no site to ride.
        """

        def listed(cx01, crossed):
            c = Circuit(4)
            first = [
                lambda: c.CX(*cx01),
                lambda: c.H(0),
                lambda: c.H(0),
                lambda: c.H(0),
                lambda: c.CX(*cx01),
            ]
            second = [
                lambda: c.H(3),
                lambda: c.CX(2, 3),
                lambda: c.H(3),
                lambda: c.H(3),
                lambda: c.H(3),
                lambda: c.CX(2, 3),
            ]
            if crossed:
                for op in first + second:
                    op()
            else:
                for op in (
                    first[0],
                    second[0],
                    first[1],
                    second[1],
                    first[2],
                    second[2],
                    first[3],
                    second[3],
                    first[4],
                    second[4],
                    second[5],
                ):
                    op()
            return read(c.tick(), 0, 1, 2, 3)

        for pauli, cx01, split in (
            ("XX", (0, 1), False),
            ("XX", (1, 0), True),
            ("depolarize", (0, 1), True),
        ):
            piece = Crosstalk(0.3, pauli=pauli).idle()
            a, b = listed(cx01, True), listed(cx01, False)
            for extra in (None, Level((1.0, 3.0), share=0.4)):
                with self.subTest(pauli=pauli, cx=cx01, level=extra is not None):
                    sa = schedule(a.noise(laid(piece)))
                    self.assertEqual(sa.layer.tolist(), [0, 1, 2, 3, 4, 0, 1, 2, 3, 4, 5, 6, 6, 6, 6])
                    got = piece.waits(sa)
                    pair = (got[0][got[4]] == 1) & (got[1][got[4]] == 2)
                    self.assertTrue(pair.any())
                    self.assertEqual(bool(got[9][pair].any()), split)
                    noise = piece if extra is None else piece + extra
                    da, db = (
                        a.noise(laid(noise)).sample(100_000, seed=1).detectors,
                        b.noise(laid(noise)).sample(100_000, seed=2).detectors,
                    )
                    self.assertSameStatistics(da, db, sigmas=S)
                    self.assertGreater(float(((da[:, 1] == 1) & (da[:, 2] == 1)).mean()), 0.01)
            if split:
                with self.assertRaisesRegex(ValueError, "pushes"):
                    a.noise(laid(piece + Level((1.0, 2.0), by=piece.key))).program()

    def test_detune_against_a_state_vector(self):
        """Detune on a repetition memory (XX checks on |+> in X, ZZ checks on |0> in Z): detector rates and pairs match the exact coherent turn on every wait, a state vector per shot with a normal offset."""
        sigma = 1.5e5

        def check(basis):
            c = rep_memory(basis)
            a = c.noise(Detune(sigma, levels=8)).sample(100_000, seed=16).detectors
            b = statevector(c, sigma, 100_000, seed=17)
            if basis == "X":
                self.assertGreater(a.mean(), 0.005)
            self.assertSameStatistics(a, b, sigmas=S, msg=f"{basis}: stabiliser form against the state vector")

        self.both(check)


class ClockTests(Case):
    def test_rate_follows_the_shot_index(self):
        """order=: shot i's rate is p * levels[order[i % len]] (every third shot, and a 20-shot excursion at known shots); two clocks multiply."""
        p = 0.01

        def check(basis):
            c = probe(basis, Q, [range(Q)] * T_CLOCK).noise(fault(basis, p) + Clock((2.0, 0.5, 1.0), order=(0, 1, 2)))
            f, _s = counts(c, 60_000)
            for r, level in enumerate((2.0, 0.5, 1.0)):
                self.assertRate(
                    int(f[r::3].sum()),
                    20_000 * Q * T_CLOCK,
                    p * level,
                    S,
                    f"shots {r} mod 3",
                )
            order = np.zeros(1000, int)
            order[350:370] = 1
            c = probe(basis, Q, [range(Q)] * T_CLOCK).noise(fault(basis, p) + Clock((1.0, 50.0), order=order))
            f = counts(c, 200_000)[0].reshape(-1, 1000)
            self.assertRate(
                int(f[:, 350:370].sum()),
                200 * 20 * Q * T_CLOCK,
                50 * p,
                S,
                "inside the excursion",
            )
            self.assertRate(
                int(f[:, :350].sum() + f[:, 370:].sum()),
                200 * 980 * Q * T_CLOCK,
                p,
                S,
                "outside it",
            )
            c = probe(basis, Q, [range(Q)] * T_CLOCK).noise(
                fault(basis, p) + Clock((2.0, 1.0), order=(0, 1)) + Clock((1.0, 3.0), order=(0, 0, 1))
            )
            f = counts(c, 60_000)[0]
            for r in range(6):
                self.assertRate(
                    int(f[r::6].sum()),
                    10_000 * Q * T_CLOCK,
                    p * (2.0 if r % 2 == 0 else 1.0) * (3.0 if r % 3 == 2 else 1.0),
                    S,
                    f"{r} mod 6",
                )

        self.both(check)

    def test_a_chain_over_shots(self):
        """The clock's state is a chain over shots. Under memory= faults per shot correlate at lag k as rho^k Var(E[count | level]) / Var(count), rho = exp(-period / memory), where a Level drawn fresh each shot carries nothing over. Under moves= the state's share, its lag-1 moves and the faults' lag-1 correlation follow the step e^(Q period), and the rates follow the state."""
        levels, start, p, period, memory = (
            (0.5, 3.0),
            (0.6, 0.4),
            0.05,
            0.5,
            0.5 / math.log(1 / 0.7),
        )
        rho = math.exp(-period / memory)
        mean, var, between = law(levels, start, p)
        q, half = 0.004, 0.5
        onset, back = 1 / (400 * half), 1 / (20 * half)
        step = expm(np.array([[-onset, onset], [back, -back]]) * half)
        share = np.array([back, onset]) / (onset + back)
        _m, xvar, xbetween = law((1.0, 50.0), share, q)
        lam = 1.0 - step[0, 1] - step[1, 0]

        def check(basis):
            c = probe(basis, Q, [range(Q)] * T_CLOCK).noise(
                fault(basis, p) + Clock(levels, start=start, memory=memory, period=period)
            )
            f, _s = counts(c, seed=3)
            sd = math.sqrt(var / N_HIDDEN * (1 + 2 * between / var * rho / (1 - rho)))
            self.assertLessEqual(abs(f.mean() - (np.asarray(start) * mean).sum()), S * sd)
            for lag in (1, 2, 5):
                want = rho**lag * between / var
                self.assertLessEqual(
                    abs(autocorr(f, lag) - want),
                    S * bartlett(lambda j: rho**j * between / var, N_HIDDEN),
                    f"lag {lag}: want {want:.4f}",
                )
            c = probe(basis, Q, [range(Q)] * T_CLOCK).noise(fault(basis, p) + Level(levels, start=start))
            self.assertLessEqual(abs(autocorr(counts(c, seed=4)[0], 1)), S / math.sqrt(N_HIDDEN))

            clock = Clock((1.0, 50.0), moves=[[0, onset], [back, 0]], period=half)
            c = probe(basis, Q, [range(Q)] * T_CLOCK).noise(fault(basis, q) + clock)
            f, s = counts(c, seed=5, truth=True)
            k = s.truth.states[:, 0, c.sites.clocks[0][0]].astype(np.int64)
            self.assertRate(
                int(k[1000:].sum()),
                N_HIDDEN - 1000,
                share[1],
                S * math.sqrt((1 + lam) / (1 - lam)),
            )
            bad = k[:-1] == 1
            self.assertRate(
                int((k[1:][bad] == 0).sum()),
                int(bad.sum()),
                step[1, 0],
                S,
                "leaving the excursion",
            )
            self.assertRate(
                int((k[1:][~bad] == 1).sum()),
                int((~bad).sum()),
                step[0, 1],
                S,
                "entering it",
            )
            self.assertRate(int(f[k == 1].sum()), int((k == 1).sum()) * Q * T_CLOCK, 50 * q, S)
            self.assertRate(int(f[k == 0].sum()), int((k == 0).sum()) * Q * T_CLOCK, q, S)
            want = lam * xbetween / xvar
            self.assertLessEqual(
                abs(autocorr(f, 1) - want),
                S * bartlett(lambda j: lam**j * xbetween / xvar, N_HIDDEN),
            )

        self.both(check)


N_LEAK = 100_000
LOG = 30.0  # a count check fails by chance below 2 exp(-30) = 2e-13: a test of ~500 of them stays below 1e-10
SIG = 7.0
WIDE_LEAK = 7.5

CASES = (
    dict(rate=0.05, seep=0.1, phi=0.6, twirl=True),
    dict(rate=0.05, seep=0.1, phi=0.6, twirl=True, site="control"),
    dict(rate=0.05, read1=0.8, reset_clear=0.3, measure=0.1, twirl=True, site="control"),
    dict(rate=0.1, persist=False, phi=0.6, twirl=True),
    *(
        dict(
            rate=0.2,
            seep=0.15,
            read1=0.8,
            reset_clear=0.5,
            measure=0.1,
            phi=0.7,
            twirl=True,
            site=s,
        )
        for s in ("target", "control")
    ),
)


def _run(circuit, sim):
    for name, targets, arg in circuit.instructions:
        if name in CLIFFORD_OPS and (arg is None or name in MEAS or sim.record[arg]):
            sim._apply(name, *targets)

    return np.array(sim.record, dtype=np.uint8)


def _parities(circuit, rec):
    groups = [*circuit.detectors, *(r for _i, r in circuit.observables)]

    return np.array([rec[list(g)].sum() % 2 for g in groups], dtype=np.uint8)


def _model(piece):
    p = piece.params
    return _LeakageModel(leak=p["rate"], seep=p["seep"] if p["persist"] else 1.0, phi=p["phi"], readout=p["read1"],
                        kick="TWIRL" if p["twirl"] else "COHERENT", site=p["site"],
                        reset_clear=p["reset_clear"], measure=p["measure"])  # fmt: skip


def _reference(circuit, model, shots, seed):
    ref = _parities(circuit, _run(circuit, Simulator(circuit.num_qubits, seed)))
    rng = random.Random(seed)
    rows, weights = [], []
    for _ in range(shots):
        sim = _LeakySimulator(circuit.num_qubits, seed=rng.getrandbits(63), model=model)
        rows.append(_parities(circuit, _run(circuit, sim)) ^ ref)
        weights.append(sim.weight)

    return np.array(rows), np.array(weights)


def _bits(shots):
    return np.c_[shots.detectors, shots.observables]


def _embed(u, qubits, n):
    full = np.zeros((2**n, 2**n), dtype=complex)
    k = len(qubits)
    for col in range(2**n):
        bits = [(col >> (n - 1 - q)) & 1 for q in range(n)]
        sub = sum(bits[q] << (k - 1 - i) for i, q in enumerate(qubits))
        for out in range(2**k):
            new = list(bits)
            for i, q in enumerate(qubits):
                new[q] = (out >> (k - 1 - i)) & 1
            row = sum(b << (n - 1 - q) for q, b in enumerate(new))
            full[row, col] += u[out, sub]

    return full


_GATES = {
    "H": _dense.H,
    "X": _dense.X,
    "Z": _dense.Z,
    "S": _dense.S,
    "CX": _dense.CX,
    "CZ": np.diag([1, 1, 1, -1]).astype(complex),
}


def _exact(circuit, rate, refill=0.0):
    """
    The exact law of the outcome string (0, 1, 2 = lost) of a noiseless circuit under
    `Loss(rate, refill=refill)`, by density matrices: after every gate each of its qubits
    is traced out with `rate` (and put in |0>, out of reach); a lost qubit takes no gate
    and stops its pair gates; its M reads 2; its R or MR refills it with `refill`.
    """
    n = circuit.num_qubits
    proj = [[_embed(np.diag([1.0 - b, b]).astype(complex), (q,), n) for b in (0, 1)] for q in range(n)]
    flip = [_embed(_dense.X, (q,), n) for q in range(n)]
    rho = np.zeros((2**n, 2**n), dtype=complex)
    rho[0, 0] = 1.0
    states = {((False,) * n, ""): rho}

    def step(rule):
        new: dict = {}
        for (lost, out), r in states.items():
            for lost2, out2, r2 in rule(lost, out, r):
                if abs(np.trace(r2)) > 1e-15:
                    new[lost2, out2] = new.get((lost2, out2), 0) + r2

        return new

    def collapse(r, q):
        p0, p1 = proj[q]

        return p0 @ r @ p0 + flip[q] @ p1 @ r @ p1 @ flip[q]

    for name, targets, _arg in circuit.instructions:
        if name == "TICK":
            continue
        width = 2 if name in GATES_2 else 1
        for i in range(0, len(targets), width):
            qs = tuple(targets[i : i + width])
            if name in ("M", "MR", "R"):
                (q,) = qs

                def read(lost, out, r, q=q, name=name):
                    said = name != "R"
                    if lost[q]:
                        back = lost[:q] + (False,) + lost[q + 1 :]
                        fill = refill if name != "M" else 0.0
                        return [
                            (lost, out + "2" * said, (1 - fill) * r),
                            (back, out + "2" * said, fill * r),
                        ]
                    p0, p1 = proj[q]
                    one_ = p1 @ r @ p1

                    return [
                        (lost, out + "0" * said, p0 @ r @ p0),
                        (
                            lost,
                            out + "1" * said,
                            one_ if name == "M" else flip[q] @ one_ @ flip[q],
                        ),
                    ]

                states = step(read)
                continue

            u = _embed(_GATES[name], qs, n)
            states = step(
                lambda lost, out, r, u=u, qs=qs: [(lost, out, r if any(lost[q] for q in qs) else u @ r @ u.conj().T)]
            )
            for q in qs:

                def lose(lost, out, r, q=q):
                    if lost[q]:
                        return [(lost, out, r)]

                    return [
                        (lost, out, (1 - rate) * r),
                        (
                            lost[:q] + (True,) + lost[q + 1 :],
                            out,
                            rate * collapse(r, q),
                        ),
                    ]

                states = step(lose)

    law: dict = {}
    for (_lost, out), r in states.items():
        law[out] = law.get(out, 0.0) + float(np.trace(r).real)

    return law


def _told(c, reset, gate, wait, read):
    t = schedule(c)
    keep, out = np.ones(c.num_qubits), []
    waits = [[] for _ in range(t.num_ops + 1)]
    for q, at, dt, after in zip(
        t.idle_q,
        t.idle_at,
        t.idle_dt,
        np.zeros(len(t.idle_q)) if t.idle_after is None else t.idle_after,
    ):
        waits[at + int(after)].append((q, dt))
    for i in range(t.num_ops + 1):
        for q, dt in waits[i]:
            keep[q] *= np.exp(-wait * dt)
        if i == t.num_ops:
            break
        q = t.a[i]
        if t.kind[i] == 0:
            if t.b[i] != _abi.NONE:
                keep[[q, t.b[i]]] *= 1 - gate
            continue
        if t.code[i] != 2:
            keep[q] *= 1 - read
            out.append(1 - keep[q])
        if t.code[i] != 0:
            keep[q] = 1 - reset[q]

    return np.array(out)


def _weighted(shots, hit) -> tuple[float, float]:
    x = shots.weights * hit

    return float(x.mean()), float(x.std() / np.sqrt(len(x)))


def _shot_path(program, n, seed):
    raw = _core.shot_sample(program, n, seed, records=False, detectors=True, observables=True, truth=False)
    d = _abi.unpack(_abi.table(raw["detectors"], n, program.n_detectors), program.n_detectors)
    o = _abi.unpack(_abi.table(raw["observables"], n, program.n_observables), program.n_observables)

    return np.hstack([d, o])


class Laws(Case):
    def assertCount(self, k, n, p, msg=None):
        """k hits in n trials are within Bernstein's bound of n p, which holds at any p (a normal tail does not, for few expected hits)."""
        t = LOG / 3 + np.sqrt(LOG**2 / 9 + 2 * LOG * n * p * (1 - p))
        self.assertLessEqual(abs(k - n * p), t, msg or f"{k} of {n} is not {p:.4g}")


class LeakageTests(Laws):
    def assertSameWeighted(self, a, wa, b, wb, sigmas):
        """Two signed samples have the same mean weight and weighted column means."""
        xa = wa[:, None] * np.c_[np.ones(len(a)), a]
        xb = wb[:, None] * np.c_[np.ones(len(b)), b]
        sd = np.sqrt(xa.var(0) / len(xa) + xb.var(0) / len(xb)) + 1e-12
        worst = float(np.max(np.abs(xa.mean(0) - xb.mean(0)) / sd))
        self.assertLessEqual(worst, sigmas, f"weighted means differ by {worst:.1f} sigma")

    def test_matches_leaky_simulator(self):
        """Through the program each rule has _LeakySimulator's detector and observable rates and pair correlations, twirled, and the coherent kick (the default) has its weighted means."""
        n = 20_000

        def run(basis):
            for name, c in (
                ("check", check(basis)),
                ("repetition", repetition(3).memory(2, basis=basis)),
            ):
                for kw in CASES:
                    with self.subTest(circuit=name, **kw):
                        piece = Leakage(**kw)
                        want, _w = _reference(c, _model(piece), n, seed=15)
                        self.assertSameStatistics(
                            _bits(c.noise(piece).sample(n, seed=14)),
                            want,
                            sigmas=WIDE_LEAK,
                        )
            c = repetition(3).memory(2, basis=basis)
            piece = Leakage(0.1, seep=0.2, phi=0.6)
            got = c.noise(piece).sample(n, seed=16)
            want, w = _reference(c, _model(piece), n, seed=17)
            self.assertSameWeighted(_bits(got), got.weights, want, w, sigmas=WIDE_LEAK)

        self.both(run)

    def test_partial_chances(self):
        """At partial chances Leakage keeps its closed forms: `either` and `start`, a reset or an M that clears, a stay of geometric length per class, hops and one-way hops as two coins, spread kicks, an angle held per stay, and a spread by pair."""

        def run(basis):
            rows = []
            rate = lambda c, noise, col=0: c.noise(noise).sample(N_LEAK, seed=len(rows)).records[:, col]  # noqa: E731
            r = 0.3
            rec = pair(basis).noise(Leakage(r, site="either", read1=1.0)).sample(N_LEAK, seed=1).records
            rows += [
                (f"either {k}", (rec == k).all(1), p)
                for k, p in (([0, 1], r), ([1, 0], (1 - r) * r), ([1, 1], (1 - r) ** 2))
            ]
            rows.append(("start", rate(one(basis), Leakage(start=0.25, read1=0.0)), 0.75))
            rows.append(
                (
                    "reset_clear",
                    rate(
                        Circuit(1).R(0).X(0).M(0),
                        Leakage(start=0.25, read1=0.0, reset_clear=0.4),
                    ),
                    0.4 + 0.6 * 0.75,
                )
            )
            c = Circuit(2).X(0, 1)
            c = (c.H(1).CX(0, 1).H(1) if basis == "X" else c.CZ(0, 1)).M(1).M(1)
            rows.append(
                (
                    "clear at an M",
                    1 - rate(c, Leakage(1.0, read1=1.0, clear=0.5), 1),
                    0.5,
                )
            )
            c = Circuit(2)
            for _ in range(6):
                (c.CX if basis == "X" else c.CZ)(0, 1)
            c.M(0)
            back = lambda s: 1 - (1 - s) ** 6  # noqa: E731
            for seep in (0.5, 0.05):
                rows.append(
                    (
                        f"seep {seep}",
                        rate(c, Leakage(start=1.0, read1=0.0, seep=seep).on(0)),
                        back(seep),
                    )
                )
            mix = Leakage(start=0.5, read1=0.0, seep=0.5).on(0) + Leakage(start=1.0, read1=0.0, seep=0.05).on(0)
            rows.append(("two classes", rate(c, mix), 0.5 * back(0.5) + 0.5 * back(0.05)))
            c, h = pair(basis, excited=(False, True)), 0.4
            hop = Leakage(start=1.0, read1=0.0, hop=h).on(0)
            rows += [
                ("hop, left", rate(c, hop, 0), h),
                ("hop, partner", rate(c, hop, 1), 1 - h),
            ]
            c = Circuit(2).H(1)
            if basis == "X":
                c.H(1)
            (c.CX if basis == "X" else c.CZ)(0, 1)
            rows.append(
                (
                    "hop to a superposition",
                    rate(c.M(0), Leakage(start=1.0, read1=0.0, hop=1.0).on(0)),
                    0.5,
                )
            )
            for onward, p in (
                (None, 2 * h * (1 - h)),
                (0.0, 1 - (1 - h) ** 2),
                (0.7, h * (1 - 0.7) + (1 - h) * h),
            ):
                noise = Leakage(start=1.0, read1=0.0, hop=h, onward=onward).on(0)
                rows += [
                    (
                        f"onward {onward}, partner out",
                        1 - rate(hop_twice(basis), noise, 1),
                        p,
                    ),
                    (f"onward {onward}, left", rate(hop_twice(basis), noise, 0), p),
                ]
            for phi, spread, gates in (
                (0.0, 0.7, 1),
                (0.0, 0.7, 3),
                (np.pi, 1.1, 2),
                (np.pi / 2, float("inf"), 1),
            ):
                f = -0.5 * np.expm1(-0.5 * spread * spread)
                q = 0.5 * (1 - (1 - 2 * f) ** gates)
                q = 0.5 if phi == np.pi / 2 else 1 - q if phi == np.pi and gates % 2 else q
                rows.append(
                    (
                        f"spread {spread}, phi {phi:.3f}, {gates} kicks",
                        rate(
                            kicked(basis, gates),
                            Leakage(start=1.0, phi=phi, spread=spread).on(0),
                        ),
                        q,
                    )
                )
            for gates in (1, 3):
                rows.append(
                    (
                        f"angle held, {gates} kicks",
                        rate(
                            kicked(basis, gates),
                            Leakage(start=1.0, phi={0.0: 0.5, np.pi: 0.5}).on(0),
                        ),
                        0.5,
                    )
                )
            f = -0.5 * np.expm1(-0.5 * 1.1 * 1.1)
            noise = Leakage(start=1.0, phi={(1, 0): np.pi, (1, 2): 0.0}, spread=1.1).on(1)
            rows += [
                ("pair spread, q0", rate(partners(basis), noise, 0), 1 - f),
                ("pair spread, q2", rate(partners(basis), noise, 1), f),
            ]
            for what, hit, p in rows:
                self.assertCount(
                    int(hit.sum()),
                    len(hit),
                    p,
                    msg=f"{what}: {hit.mean():.4f} is not {p:.4f}",
                )

        self.both(run)

    def test_a_level_bunches_leaks(self):
        """A hidden level named on the piece (`Level(of="leakage")`, mean 1) keeps the mean leak rate and makes leaks bunch in shots, where a flat rate gives the product."""

        def run(basis):
            p = 0.05
            c = Circuit(2)
            for _ in range(8):
                c.X(0, 1)
            if basis == "X":
                c.H(0, 1).H(0, 1)
            c.M(0, 1)
            piece = Leakage(read1=1.0, start=p)
            flat = c.noise(piece).sample(N_LEAK, seed=6).records
            level = Level((0.0, 2.0), start=(0.5, 0.5), of="leakage")
            moved = c.noise(piece + level).sample(N_LEAK, seed=6).records
            for q in range(2):
                self.assertCount(int(moved[:, q].sum()), N_LEAK, p)
            self.assertCount(int((flat[:, 0] & flat[:, 1]).sum()), N_LEAK, p * p)
            self.assertGreater(
                int((moved[:, 0] & moved[:, 1]).sum()),
                N_LEAK * p * p + SIG * np.sqrt(N_LEAK * p * p),
                "a shared level makes the two leaks bunch",
            )

        self.both(run)

    def test_split_agrees_with_every_shot(self):
        """On a code, the leaky split (the frame path for shots with no candidate) and the per-shot path for every shot give the same statistics, with every leakage and loss rule at once."""
        n = 20_000
        noises = (
            Depolarize(2e-3)
            + Leakage(
                2e-3,
                site="either",
                hop=0.3,
                spread=0.5,
                seep=0.05,
                start=2e-3,
                read1=0.9,
            )
            + Leakage(blind=1e-3, seep=0.5).zone()
            + Loss(1e-3).zone()
            + Loss(unflagged=1e-3, refill=1.0).after("2q"),
            Depolarize(2e-3)
            + Leakage(
                3e-3,
                site="either",
                hop=0.5,
                start=2e-3,
                read1=0.9,
                onward=0.0,
                seep=0.05,
            )
            + Coupler(0.05, 1e-5, zz=0.05, xx=0.05)
            + Loss(1e-3, one=2e-3, false_flag=2e-3, missed=0.2, exact=False).zone(),
        )

        def run(basis):
            for i, noise in enumerate(noises):
                with self.subTest(noise=i):
                    program = surface(3).memory(3, basis=basis).noise(noise).program()
                    self.assertTrue(0.0 < _core.shot_leak_candidate_probability(program) < 1.0)
                    split = _sample._split(program, n, 17 + 2 * i, False, False)
                    every = _core.shot_sample(program, n, 18 + 2 * i, detectors=True, observables=True)
                    table = lambda raw: np.hstack(
                        [
                            _abi.unpack(_abi.table(raw[k], n, m), m)
                            for k, m in (
                                ("detectors", program.n_detectors),
                                ("observables", program.n_observables),
                            )
                        ]
                    )  # noqa: E731
                    self.assertSameStatistics(table(split), table(every), sigmas=WIDE_LEAK)

        self.both(run)


class LossTests(Laws):
    def test_exact_laws(self):
        """On circuits that are no code the outcome strings (0, 1, 2 = lost) have the density-matrix law of tracing the atom out, with and without refill. An atom machine's four loss pieces lose each record at the product of their chances, on a code memory too."""
        reset, gate, wait, read = (
            np.where(np.arange(40) % 2, 0.02, 0.01),
            0.005,
            2e4,
            0.01,
        )
        machine = (
            Loss(reset, refill=1.0).at("reset")
            + Loss(gate, refill=1.0).after("2q")
            + Loss(per_second=wait, refill=1.0).idle()
            + Loss(read, refill=1.0).at("measure")
        )

        def run(basis):
            ghz = Circuit(3).H(0).CX(0, 1).CX(1, 2)
            ghz = (ghz.H(0, 1, 2) if basis == "X" else ghz).M(0, 1, 2)
            for name, c, kw in (
                ("ghz", ghz, dict(rate=0.15)),
                ("check", check(basis, 2), dict(rate=0.1)),
                ("check, refilled", check(basis, 2), dict(rate=0.1, refill=0.6)),
            ):
                with self.subTest(circuit=name):
                    counts, law = c.noise(Loss(**kw)).sample(N_LEAK, seed=3).counts(), _exact(
                        c, kw["rate"], kw.get("refill", 0.0)
                    )
                    self.assertLessEqual(
                        set(counts),
                        set(law),
                        "an outcome the exact law gives no weight",
                    )
                    self.assertAlmostEqual(sum(law.values()), 1.0, places=9)
                    for out, p in law.items():
                        self.assertCount(
                            counts.get(out, 0),
                            N_LEAK,
                            p,
                            msg=f"{out}: {counts.get(out, 0)} of {N} is not {p:.4g}",
                        )
            for name, c in (
                ("memory", surface(3).memory(3, basis=basis)),
                ("check", check(basis, rounds=3)),
            ):
                with self.subTest(circuit=name):
                    lost, want = c.noise(machine).sample(50_000, seed=19).lost, _told(c, reset, gate, wait, read)
                    self.assertGreater(float(want.min()), 0.005)
                    for j, p in enumerate(want):
                        self.assertCount(
                            int(lost[:, j].sum()),
                            len(lost),
                            p,
                            msg=f"record {j}: {lost[:, j].mean():.4f} is not {p:.4f}",
                        )

        self.both(run)

    def test_by_state_and_detection(self):
        """`Loss(one=r)` loses |1> with r (and `rate` beside it whatever the state), and the survivor of |+> is exact with signed shots where `positive()` over-dephases by the stated amount. Unflagged loss, false flags, missed losses and a zone lose and flag at their own chances, each read on its own."""

        def run(basis):
            rows = []
            r = 0.3
            if basis == "Z":
                for prep, rate, p in (
                    (True, 0.0, r),
                    (False, 0.0, 0.0),
                    (True, 0.1, 1 - 0.9 * (1 - r)),
                    (False, 0.1, 0.1),
                ):
                    c = (Circuit(1).X(0) if prep else Circuit(1)).M(0)
                    rows.append(
                        (
                            f"|{int(prep)}>, rate {rate}",
                            c.noise(Loss(rate, one=r).at("measure")).sample(N_LEAK, seed=34).lost[:, 0],
                            p,
                        )
                    )
            else:
                c = Circuit(1).H(0).X(0).H(0).M(0)
                for piece, want in (
                    (Loss(one=r).after("X").on(0), (1 - r / 2 + np.sqrt(1 - r)) / 2),
                    (Loss(one=r, exact=False).after("X").on(0), 1 - 0.75 * r),
                ):
                    shots = c.noise(piece).sample(N_LEAK, seed=35)
                    for what, hit, p in (
                        (
                            "kept, read +",
                            (shots.lost[:, 0] == 0) & (shots.records[:, 0] == 0),
                            want,
                        ),
                        ("lost", shots.lost[:, 0] == 1, r / 2),
                    ):
                        mean, se = _weighted(shots, hit)
                        self.assertLess(abs(mean - p), SIG * se, (repr(piece), what, mean, se, p))
            c = one(basis, "X", "X")
            shots = c.noise(Loss(0.2, unflagged=0.5, read1=0.0).at("measure")).sample(N_LEAK, seed=16)
            rows += [
                ("lost", shots.lost[:, 0], 0.2),
                (
                    "out unflagged",
                    (shots.records[:, 0] == 0) & (shots.lost[:, 0] == 0),
                    0.8 * 0.5,
                ),
            ]
            c = Circuit(1).H(0)
            if basis == "X":
                c.H(0)
            shots = c.M(0).M(0).noise(Loss(false_flag=0.2)).sample(N_LEAK, seed=36)
            rows += [(f"false flag, read {k}", shots.lost[:, k], 0.2) for k in range(2)]
            if basis == "Z":  # the qubit is measured under a flag too: the second read is a fair coin
                rows.append(
                    (
                        "read under a flag",
                        shots.records[(shots.lost[:, 0] == 1) & (shots.lost[:, 1] == 0), 1],
                        0.5,
                    )
                )
            c = Circuit(1).X(0)
            if basis == "X":
                c.H(0).H(0)
            flagged = (
                c.M(0)
                .M(0)
                .M(0)
                .noise(Loss(1.0, missed=0.3, read1=1.0).at("measure").on(0))
                .sample(N_LEAK, seed=37)
                .lost.sum(1)
            )
            rows += [
                (
                    f"{k} of 3 flagged",
                    flagged == k,
                    [1, 3, 3, 1][k] * 0.7**k * 0.3 ** (3 - k),
                )
                for k in range(4)
            ]
            c = Circuit(3).X(0, 1, 2)
            if basis == "X":
                c.H(0, 1, 2)
            for _ in range(2):
                c.CZ(1, 0).tick().CZ(1, 2).tick()
            rows.append(
                (
                    "zone, standing by",
                    c.M(0, 1, 2).noise(Loss(0.1).zone().on(0)).sample(N_LEAK, seed=13).lost[:, 0],
                    1 - 0.9**4,
                )
            )
            for what, hit, p in rows:
                self.assertCount(
                    int(hit.sum()),
                    len(hit),
                    p,
                    msg=f"{what}: {hit.mean():.4f} is not {p:.4f}",
                )

        self.both(run)


class CouplerTests(Laws):
    def test_matches_brute_force(self):
        """`Coupler` of one kind, or two kinds of their own lifetimes begun from calm one at a time, has the brute-force law on both samplers."""

        def run(basis):
            gates, flip = 6, 0.3
            c = coupled(basis, gates)
            spoil = {"zi" if basis == "X" else "xi": flip}
            memory = (150e-9, 2e-6)
            for noise, p1 in (
                (Coupler(0.2, float("inf"), **spoil), coupler_law(gates, 0.2, flip)[0]),
                (
                    Coupler([0.15, 0.1], list(memory), **spoil),
                    kinds_law(gates, (0.15, 0.1), kinds(c, memory), flip)[0],
                ),
            ):
                program = c.noise(noise).program()
                for sampler in (_core.frame_sample, _core.shot_sample):
                    raw = sampler(
                        program,
                        N_LEAK,
                        32,
                        records=True,
                        detectors=True,
                        observables=True,
                    )
                    self.assertCount(
                        int(_abi.unpack(_abi.table(raw["records"], N_LEAK, 1), 1).sum()),
                        N_LEAK,
                        p1,
                        msg=f"{noise!r}, {sampler}",
                    )

        self.both(run)


class OffTests(Laws):
    def test_a_failed_gate_on_both_samplers(self):
        """At 0 < p < 1 the frame sampler draws a failed gate and names its shots for a replay (past 1/2 the gate is out of the program and happens at 1 - p). Its detectors, observables and their pairs are the per-shot sampler's on surface, GHZ and a cz beside a Z state drawn in the frame, both bases."""
        n = 20_000
        cases = [
            (
                f"surface {b}, p {p}",
                surface(3).memory(2)[b],
                Off(p).on(*pairs(surface(3).memory(2)[b])[1:3]) + Depolarize(2e-3) + Readout(0.01, 0.03),
            )
            for b in BASES
            for p in (0.3, 0.7)
        ]
        cases += [
            (
                f"ghz, p {p}",
                zoo()["ghz"],
                Off(p).on(*pairs(zoo()["ghz"])[1:3]) + Depolarize(2e-3) + Readout(0.01, 0.03),
            )
            for p in (0.3, 0.7)
        ]
        cases += [
            (
                f"held {b}",
                held(b),
                Off({(0, 1): 0.3, (1, 2): 0.7}) + Depolarize(0.02) + Readout(0.01),
            )
            for b in BASES
        ]
        for name, c, noise in cases:
            with self.subTest(case=name):
                noisy = c.noise(noise)
                self.assertEqual(noisy.program().path(), "frame")
                s = noisy.sample(n, seed=5)
                self.assertSameStatistics(_bits(s), _shot_path(noisy.program(), n, 6), sigmas=WIDE_LEAK)

    def test_the_map_is_what_one_failed_gate_does(self):
        """Each failed gate's mechanisms are the signatures one such fault gives in the noiseless circuit (its replay alone), each equally likely: exact, not a twirl, which would strike the data qubit's other checks. On surface, repetition and GHZ, both bases."""
        cases = [
            (f"{name} {b}", code(3).memory(2)[b])
            for name, code in (("surface", surface), ("repetition", repetition))
            for b in BASES
        ] + [("ghz", zoo()["ghz"])]
        n = 20_000
        for name, c in cases:
            with self.subTest(code=name):
                noisy = c.noise(Off(0.2).on(pairs(c)[1]))
                prog, dem = noisy.program(), noisy.dem()
                ptr, mech = (
                    _abi.from_bytes(x, t).astype(np.int64) for x, t in zip(dem._structure.branch_mech(), ("u4", "i4"))
                )
                nd, no = prog.n_detectors, prog.n_observables
                for site in range(prog.n_sites):
                    ms = mech[ptr[site] : ptr[site + 1]]
                    self.assertEqual(len(ms) & (len(ms) - 1), 0, "2^k signatures")
                    want = Counter()
                    for m in ms:
                        want[
                            (
                                ((), ())
                                if m < 0
                                else (
                                    tuple(dem.dets(m).tolist()),
                                    tuple(dem.obss(m).tolist()),
                                )
                            )
                        ] += 1 / len(ms)
                    faults = np.tile(np.array([[site, 0]], np.uint32), (n, 1))
                    raw = _core.shot_replay(
                        prog,
                        _abi.to_bytes(np.arange(n + 1, dtype=np.uint64), np.uint64),
                        _abi.to_bytes(faults, np.uint32),
                        9 + site,
                    )
                    det = _abi.unpack(_abi.table(raw["detectors"], n, nd), nd)
                    obs = _abi.unpack(_abi.table(raw["observables"], n, no), no)
                    got = Counter(
                        (
                            tuple(np.flatnonzero(d).tolist()),
                            tuple(np.flatnonzero(o).tolist()),
                        )
                        for d, o in zip(det, obs)
                    )
                    self.assertLessEqual(
                        set(got),
                        set(want),
                        "every outcome of the fault is a mechanism of its site",
                    )
                    for k, share in want.items():
                        self.assertCount(
                            got[k],
                            n,
                            share,
                            msg=f"{k}: {got[k]} of {n} is not {share}",
                        )

    def test_coins_are_coins(self):
        """The checks a dead gate makes coins (dem.gauge) fire half the time, and so does every read of a `Dead` qubit, also under a two-level spread (no modifier reaches it), while the other checks stay quiet. With its state random too, the checks that are coins in the shots are those the map holds at 1/2."""
        n = 20_000
        half = lambda rates: np.abs(rates - 0.5) <= SIG * np.sqrt(0.25 / n)  # noqa: E731
        told = Depolarize(2e-3, 8e-3) + Readout(0.01) + Level((1.0, 3.0), share=0.5)
        q = 4
        for basis in BASES:
            with self.subTest(basis=basis):
                c = surface(3).memory(3)[basis]
                dead = c.noise(Off(1).on(pairs(c)[5]) + Depolarize(1e-3, 3e-3) + Readout(0.005))
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    gauge = dead.dem().gauge
                self.assertTrue(half(dead.sample(n, seed=2).detectors[:, gauge].mean(0)).all())
                read = [x for name, t, _a in c.instructions if name in ("M", "MR") for x in t]
                mine = sorted(j for j, x in enumerate(read) if x == q)
                own = [d for d, recs in enumerate(c.detectors) if set(recs) & set(mine)]
                reads = c.noise(told + Dead((q,))).sample(n, seed=5)
                self.assertTrue(half(reads.records[:, mine].mean(0)).all())
                self.assertLess(np.delete(reads.detectors.mean(0), own).max(), 0.2)
                state = c.noise(told + Dead((q,), state=(q,)))
                dem = state.dem()
                law = np.ones(dem.num_detectors)
                for k in range(len(dem.p)):
                    law[dem.det[dem.det_ptr[k] : dem.det_ptr[k + 1]]] *= 1.0 - 2.0 * dem.p[k]
                np.testing.assert_array_equal(
                    np.flatnonzero(np.abs(law) < 1e-9),
                    np.flatnonzero(half(state.sample(n, seed=6).detectors.mean(0))),
                )
