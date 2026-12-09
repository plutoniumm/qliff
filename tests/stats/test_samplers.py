"""The samplers' laws, at bounds wide enough never to fail by chance: frame marginals against the DEM and its second order, the frame path against stim and against the per-shot path for every piece, X <-> Z, leakage and the split against every shot, estimates against closed forms, T gates against a state vector, coupled shots against plain ones, a Sim run piece by piece against the whole circuit, and a capped rate."""

import math
from math import cos, pi, sqrt

import numpy as np

from qliff import Circuit, Shots, Sim, _abi, _core, _sample
from qliff.codes import repetition, surface
from qliff.noise import (
    AD,
    Depolarize,
    GAD,
    Leakage,
    Level,
    Loss,
    Modifier,
    Noise,
    Pauli,
    Readout,
    Reset,
)

from .._core import flip, read, reset, rounds, whole
from .._demcodes import first_order, window
from .._dense import CX, H, S, X, Y, Z
from .._kit import circuits, events, frame, pieces
from .._samplers import (
    EXP,
    bits,
    check,
    every_shot,
    quiet,
    repeater,
    sample,
    table,
    worst,
)
from .._stim import to_stim
from ..harness import BASES, Case, needs, swap_xz, zoo

SIGMAS = 8.0
RESETS = {
    "reset": AD(t1=30e-6).positive(),
    "reset uneven readout": AD(t1=30e-6).positive() + Readout(0.02, 0.3),
    "reset even readout": AD(t1=30e-6).positive() + Readout(0.3, 0.3),
    "reset level": AD(t1=100e-6).positive() + Level((0.5, 1.5), start=(0.5, 0.5), memory=5e-6, range=0),
}
EXTRA = {
    "AD positive": AD(t1=100e-6).positive(),
    "AD positive, uneven readout": AD(t1=100e-6).positive() + Readout(0.01, 0.04),
    "Readout state": Readout(0.01, 0.04, state=0.5),
    "Readout crosstalk": Readout(
        0.01,
        0.03,
        cross1=0.02,
        cross0=0.004,
        hit1=4e-4,
        hit0=1e-4,
        line=np.arange(256) % 3,
    ),
    "Reset beside T1": AD(40e-6).positive() + Readout(0.01, 0.04) + Reset(0.01, 0.12),
}


def acting(piece) -> Noise:
    if isinstance(piece, Noise):
        return piece

    return piece + Depolarize(0.002) if isinstance(piece, Modifier) else Noise(piece)


def coins(basis: str) -> dict:
    """Circuits whose records are coins without noise: two Bell pairs under an uneven readout, and one qubit waiting under T1 as a reset (|+> read in Z, |0> read in X)."""
    bell = Circuit(4).H(0).CX(0, 1).H(2).CX(2, 3)
    if basis == "X":
        bell.H(0, 1, 2, 3)
    bell = bell.M(0, 1, 2, 3).detector(0, 1).detector(2, 3).observable(0, 0).observable(1, 2).noise(Readout(0.0, 0.4))
    wait = Circuit(1).H(0).tick(50e-6) if basis == "Z" else Circuit(1).R(0).tick(50e-6).H(0)
    wait = wait.M(0).M(0).detector(0, 1).observable(0, 0).noise(AD(t1=50e-6).positive() + Readout(0.0, 0.4))

    return {"bell pairs": bell, "reset coin": wait}


def at_scale(basis: str):
    return surface(5).memory(17, basis=basis).noise(AD(t1=220e-6).positive() + Readout(0.01, 0.03))


class Laws(Case):
    def assertSameLaw(self, a, b, wa=None, wb=None, msg=""):
        """Two samples' weighted column means and pair means agree within SIGMAS standard errors."""
        z, (i, j) = worst(a, b, wa, wb)
        self.assertLessEqual(z, SIGMAS, f"{msg}: columns {i} and {j} differ by {z:.1f} sigma")

    def assertSameShots(self, a: Shots, b: Shots, msg=""):
        """Two `Shots` have the same law of records, detectors, observables and lost records, weighted where signed."""
        self.assertEqual("lost" in a._packed, "lost" in b._packed, msg)
        self.assertEqual(a.weighted, b.weighted, msg)
        self.assertSameLaw(table(a), table(b), a.weights, b.weights, msg)

    def test_marginals_match_dem(self):
        """
        Each detector and observable of the frame path fires at the DEM's exact marginal (1 - prod(1
        - 2 p_i)) / 2 on a surface memory under one Pauli axis, X or Z, in both bases. At p = 0
        every shot is silent.
        """
        for axis in "xz":
            for p, shots in ((0.0, 512), (0.02, 50_000), (0.05, 50_000)):
                for basis in BASES:
                    with self.subTest(axis=axis, p=p, basis=basis):
                        circuit = surface(3).memory(3, basis=basis).noise(Pauli(**{axis: p}).after("2q"))
                        got = frame(circuit.program(), shots, seed=1)
                        h, priors, obs = circuit.dem().check_matrix()
                        if not p:
                            self.assertFalse(events(got).any(), "noiseless shots must be silent")
                            continue

                        for rows, tab in (
                            (h, got["detectors"]),
                            (obs, got["observables"]),
                        ):
                            want = (1.0 - np.where(rows == 1, 1.0 - 2.0 * priors, 1.0).prod(axis=1)) / 2.0
                            for j, k in enumerate(tab.sum(axis=0).tolist()):
                                self.assertRate(k, shots, want[j], sigmas=7.0)

    @needs("stim")
    def test_against_stim(self):
        """
        Under Pauli noise with a symmetric record flip, on every circuit of the zoo and
        in both bases, the frame path's detectors and observables have stim's rates and
        pair correlations.
        """
        shots = 100_000
        for name, experiment in zoo(Depolarize(0.01) + Readout(0.02)).items():
            for basis, circuit in circuits(experiment):
                with self.subTest(circuit=name, basis=basis):
                    program = circuit.program()
                    self.assertEqual(program.path(), "frame")
                    dets, obs = (
                        to_stim(program).compile_detector_sampler(seed=2).sample(shots, separate_observables=True)
                    )
                    theirs = np.hstack([dets, obs]).astype(np.uint8)
                    self.assertSameLaw(
                        events(frame(program, shots, seed=1)),
                        theirs,
                        msg=f"{name} {basis}",
                    )

    def test_every_piece_on_both_paths(self):
        """
        Every piece of qliff.noise alone (a modifier beside Depolarize), and T1 as a real reset
        with and without an uneven readout, on a d = 3 surface memory, both bases: `Circuit.sample`
        (the frame path for each of them, leakage, signs and replays included) and the per-shot
        sampler on every shot have the same weighted rates and pair rates of records, detectors,
        observables and lost records.
        """
        n = 100_000
        for label, piece in {**pieces(), **EXTRA}.items():
            for basis in BASES:
                with self.subTest(piece=label, basis=basis):
                    c = EXP[basis].noise(acting(piece))
                    _core.frame_sample(quiet(c.program), 64, 0)
                    self.assertSameShots(
                        quiet(c.sample, n, seed=1, records=True),
                        quiet(every_shot, c, n, 2),
                        label,
                    )

    def test_resets_and_coins_on_both_paths(self):
        """
        T1 as a real reset (alone, beside readouts and a hidden level) on codes and a circuit that is no
        code, records that are coins without noise, and a d = 5 memory over 17 rounds, both bases:
        the frame path names no shot for a replay and has the per-shot sampler's rates and pair
        rates of records, detectors and observables. On a surface memory its truth frames at every
        mark have the per-shot law too.
        """
        n = 50_000
        cases = {}
        for kind, noise in RESETS.items():
            cases.update(
                {
                    f"{kind} surface": surface(3).memory(3).noise(noise),
                    f"{kind} repetition": repetition(5).memory(3).noise(noise),
                    f"{kind} ghz": zoo(noise)["ghz"],
                }
            )
        for basis in BASES:
            cases.update({f"{k} {basis}": c for k, c in coins(basis).items()})
            cases[f"d = 5 {basis}"] = at_scale(basis)
        for name, experiment in cases.items():
            for basis, c in circuits(experiment):
                with self.subTest(circuit=name, basis=basis):
                    program = c.program()
                    self.assertEqual(program.path(), "frame")
                    self.assertFalse(
                        _core.frame_sample(program, 1000, 1)["redo"],
                        "a shot is named for a replay",
                    )
                    self.assertSameShots(c.sample(n, seed=3, records=True), every_shot(c, n, 4), name)
        for basis in BASES:
            with self.subTest(truth=basis):
                c = surface(3).memory(3, basis=basis).noise(AD(t1=100e-6).positive() + Depolarize(0.01))
                planes = [
                    np.hstack(
                        [
                            np.unpackbits(
                                getattr(s.truth, k),
                                axis=2,
                                count=c.num_qubits,
                                bitorder="little",
                            ).reshape(n // 2, -1)
                            for k in ("fx", "fz")
                        ]
                    )
                    for s in (sample(c, n // 2, 11, path) for path in ("frame", "shot"))
                ]
                self.assertTrue(planes[0].any())
                self.assertSameLaw(*planes, msg="truth frames")

    def test_x_and_z_are_one_coin(self):
        """A program and its Hadamard conjugate (X and Z swapped everywhere) have the same statistics: the frame path on every zoo circuit, the per-shot sampler on a check, readout crosstalk on a surface memory, both bases."""
        for name, experiment in zoo(Depolarize(0.01) + Readout(0.02)).items():
            for basis, circuit in circuits(experiment):
                with self.subTest(circuit=name, basis=basis):
                    program = circuit.program()
                    self.assertSameLaw(
                        events(frame(program, 100_000, seed=5)),
                        events(frame(swap_xz(program), 100_000, seed=6)),
                        msg=name,
                    )
        for basis in BASES:
            with self.subTest(sampler="shot", basis=basis):
                program = check(basis).noise(Depolarize(0.03)).program()
                a, b = (_core.shot_sample(p, 50_000, s) for p, s in ((program, 7), (swap_xz(program), 8)))
                self.assertSameLaw(bits(a, program, 50_000), bits(b, program, 50_000), msg="shot")
        for basis, c in zoo()["surface"].items():
            with self.subTest(crosstalk=basis):
                program = c.noise(Depolarize(2e-3) + Readout(0.01, cross1=0.05, line=0)).program()
                self.assertSameLaw(
                    events(frame(program, 100_000, seed=19)),
                    events(frame(swap_xz(program), 100_000, seed=20)),
                    msg="crosstalk",
                )

    def test_leakage_on_every_path(self):
        """
        Leakage in the frame, with every way in and rule it runs, has the per-shot path's detectors,
        observables and lost records, both bases. On a check the leaky split has the statistics of
        every shot, and every shot is the mix q (given a candidate) + (1 - q) (no leakage at all).
        """
        n = 200_000
        kick = dict(seep=0.05, read1=0.9, phi={pi / 2: 0.8, 0.0: 0.2}, site="either")
        rules = {
            "leaks": Depolarize(2e-3) + AD(2e-4).positive() + Leakage(0.03, **kick),
            "every rule": Depolarize(2e-3) + AD(2e-4).positive() + Leakage(0.03, **kick, hop=0.3, reset_clear=0.8, measure=0.02, blind=0.002, start=0.02)
            + Loss(0.002, refill=0.6, unflagged=0.001, read1=0.4, one=0.01, exact=False, false_flag=0.005, missed=0.1) + Level((0.2, 5), start=(5 / 6, 1 / 6), of="leakage"),
        }  # fmt: skip

        def run(basis):
            for name, noise in rules.items():
                with self.subTest(noise=name):
                    p = surface(3).memory(3, basis=basis).noise(noise).program()
                    got = [
                        f(p, n, seed, records=False) for f, seed in ((_core.frame_sample, 1), (_core.shot_sample, 2))
                    ]
                    lost = lambda r: (
                        [_abi.unpack(_abi.table(r["lost"], n, p.n_records), p.n_records)] if r["lost"] else []
                    )  # noqa: E731
                    self.assertSameLaw(*(np.hstack([bits(r, p, n), *lost(r)]) for r in got), msg=name)
            c = check(basis, excited=True).noise(Leakage(0.02, seep=0.1, phi=0.5, twirl=True) + Depolarize(0.01))
            program = c.program()
            whole = bits(_core.shot_sample(program, n, 11), program, n)
            split = c.sample(n, seed=12, truth=True)
            self.assertSameLaw(np.c_[split.detectors, split.observables], whole, msg="split")
            q = _core.shot_leak_candidate_probability(program)
            given = bits(_core.shot_sample(program, n, 13, only_leak_candidates=True), program, n)
            rest = bits(_core.shot_sample(program.without_leak(), n, 14), program, n)
            mix = q * given.mean(axis=0) + (1.0 - q) * rest.mean(axis=0)
            se = (
                np.sqrt((q * q * given.var(axis=0) + (1.0 - q) ** 2 * rest.var(axis=0) + whole.var(axis=0)) / n) + 1e-12
            )
            self.assertLessEqual(float(np.max(np.abs(whole.mean(axis=0) - mix) / se)), SIGMAS)
            self.assertGreater(
                given.mean(),
                rest.mean(),
                "given a candidate a shot leaks far more often",
            )

        self.both(run)

    def test_estimates_against_closed_forms(self):
        """
        The per-shot sampler's weighted estimates match closed forms: a rotation past a quarter turn
        reads cos(theta), a GHZ parity under Depolarize(p) has the error bar sqrt((1 - v^2) / N),
        the one-hop repeater's <XX>, <YY> and <ZZ> under GAD come out estimated and from replayed
        faults, and the mean signed weight is 1. Both bases where a basis is read.
        """
        n, p = 20_000, 0.03

        def near(mean, err, want, what):
            self.assertLessEqual(abs(mean - want), SIGMAS * err, f"{what}: {mean} +- {err} is not {want}")

        def unit(w, what):
            near(w.mean(), w.std() / sqrt(len(w)), 1.0, f"{what}: the mean weight")

        theta = pi / 2 + 0.3
        for basis in BASES:
            with self.subTest(basis=basis):
                c, axis, want = (
                    (Circuit(1).H(0), "Z", cos(theta)) if basis == "X" else (Circuit(1).X(0), "X", -cos(theta))
                )
                program = c.append("R" + axis, [0], theta).program()
                near(
                    *_core.shot_estimate(program, bytes([basis == "X"]), bytes([basis == "Z"]), n, 23),
                    want,
                    "rotation",
                )
                unit(
                    np.frombuffer(_core.shot_sample(program, n, 25)["weights"], "<f8"),
                    "rotation",
                )
                c = Circuit(3).H(0).CX(0, 1).CX(1, 2)
                want = (1 - 4 * p / 3) * (1 - 16 * p / 15) ** 2
                if basis == "Z":
                    c.H(0, 1, 2)
                    want *= (1 - 4 * p / 3) ** 3
                x = np.full(3, basis == "X", dtype=np.uint8)
                mean, err = _core.shot_estimate(
                    c.noise(Depolarize(p)).program(),
                    x.tobytes(),
                    (1 - x).tobytes(),
                    n,
                    15,
                )
                near(mean, err, want, "GHZ parity")
                self.assertAlmostEqual(err, sqrt((1 - want * want) / n), delta=0.1 * err)
                unit(
                    np.frombuffer(
                        _core.shot_sample(check(basis).noise(GAD(0.03, 0.8)).program(), n, 1)["weights"],
                        "<f8",
                    ),
                    "GAD",
                )
        gamma, q = 0.1, 0.8
        program = repeater(1).noise(GAD(gamma, q)).program()
        raw = _core.shot_sample(program, n, 33, truth=True)
        w = np.frombuffer(raw["weights"], "<f8")
        a, g, c = sqrt(1 - gamma), 1 - gamma, gamma * (2 * q - 1)
        for name, x, z, want in (
            ("XX", 1, 0, a**3),
            ("YY", 1, 1, -(a**3)),
            ("ZZ", 0, 1, g * g + c * c * (1 + 2 * g)),
        ):
            with self.subTest(pauli=name):
                near(
                    *_core.shot_estimate(program, bytes([x, x]), bytes([z, z]), n, 16),
                    want,
                    f"<{name}>",
                )
                again = _core.shot_replay(
                    program,
                    raw["truth"]["fault_ptr"],
                    raw["truth"]["faults"],
                    35,
                    detectors=False,
                    observables=False,
                    px=bytes([x, x]),
                    pz=bytes([z, z]),
                )
                est = abs(w[0]) * np.frombuffer(again["values"], "<f8")
                near(est.mean(), est.std() / sqrt(n), want, f"replayed <{name}>")

    def test_a_slope_at_one_seed_is_quiet(self):
        """A central difference of the detector rates in a gate error at 0.05 logs, both ends at one seed: its variance over seeds is under a tenth of the plain sampler's, where common random numbers do not hold."""

        def run(basis):
            c = surface(3).memory(3)[basis]

            def m(f, seed, how):
                return how(c.noise(Depolarize(0.004 * f) + Readout(0.01)), 8192, seed=seed).detectors.mean(axis=0)

            def var(how):
                return np.var(
                    [m(np.exp(0.05), s, how) - m(np.exp(-0.05), s, how) for s in range(10)],
                    axis=0,
                    ddof=1,
                ).mean()

            self.assertLess(
                var(_sample.coupled),
                0.1 * var(lambda c, n, seed: c.sample(n, seed=seed)),
            )

        self.both(run)


N = 40_000


class SimLaws(Case):
    def test_pieces(self):
        """Pieces run one after another through a Sim have the record statistics of the whole circuit sampled at once, under gate noise with an asymmetric readout, under leakage that outlives its piece, and under a level each shot keeps, both bases."""
        leak = Leakage(0.2, seep=0.2, reset_clear=0.5, phi=0.6, twirl=True)
        cases = {
            "readout": (Depolarize(0.02) + Readout(0.03, 0.06), False, 1),
            "leakage": (leak + Depolarize(0.01), True, 3),
            "level": (
                Depolarize(0.05) + Level((0.5, 3.0), start=(0.8, 0.2), range=0),
                False,
                5,
            ),
        }
        for name, (noise, excited, seed) in cases.items():
            for basis in ("X", "Z"):
                with self.subTest(noise=name, basis=basis):
                    parts = rounds(basis, excited=excited)
                    sim = Sim(3, N, seed=seed)
                    rec = [sim.run(part.noise(noise)) for part in parts]
                    self.assertEqual([r.shape for r in rec], [(N, 0), *[(N, 1)] * 4, (N, 2)])
                    full = whole(parts).noise(noise).sample(N, seed=seed + 1, records=True).records
                    # 126 rates and pair rates: 7 sigma each keeps a chance failure near 1e-10
                    self.assertSameStatistics(np.concatenate(rec, axis=1), full, sigmas=7.0)

    def test_a_level_is_kept_between_pieces(self):
        """A shot keeps its noise level from piece to piece: its count of noisy pieces spreads wider than independent pieces give, both bases."""

        def run(basis):
            piece = read(getattr(reset(Circuit(1), basis, 0), basis)(0), basis, 0)

            def spread(noise):
                sim = Sim(1, N, seed=7)
                rec = np.concatenate([sim.run(piece.noise(noise)) for _ in range(20)], axis=1)
                rates = rec.mean(axis=0)

                return rec.sum(axis=1).var() / (rates * (1 - rates)).sum()

            self.assertGreater(
                spread(Depolarize(0.15) + Level((0.25, 4.0), start=(0.8, 0.2), range=0)),
                1.5,
            )
            self.assertLess(spread(Depolarize(0.15)), 1.1)

        self.both(run)


class CapTests(Case):
    def test_a_multiplier_saturates(self):
        """R07 cap: a site whose rate times its multiplier passes 1 saturates at a fault for sure, and the map prices what is sampled, with and without records, both bases."""

        def check(basis):
            noisy = flip(basis).noise(
                Pauli(**{"x" if basis == "Z" else "z": 0.45}).idle() + Level((0.5, 4.0), start=(6 / 7, 1 / 7))
            )
            p = float(noisy.dem().p.max())
            self.assertLess(p, 0.45, "the map knows the hot levels are capped")
            for kw in ({}, {"records": True}):
                # four comparisons at 6.5 sigma: a chance failure near 3e-10
                self.assertRate(
                    int(noisy.sample(N, seed=5, **kw).detectors[:, 0].sum()),
                    N,
                    p,
                    sigmas=6.5,
                    msg=str(kw),
                )

        self.both(check)


_T = np.diag([1, np.exp(1j * math.pi / 4)])
_ONE = {
    "H": H,
    "S": S,
    "S_DAG": S.conj().T,
    "X": X,
    "Y": Y,
    "Z": Z,
    "T": _T,
    "T_DAG": _T.conj().T,
}
_TWO = {
    "CX": CX.reshape(2, 2, 2, 2),
    "CZ": np.diag([1, 1, 1, -1]).astype(complex).reshape(2, 2, 2, 2),
}
_DEP = ((X,), (Y,), (Z,))


def _apply(psi: np.ndarray, name: str, qs: tuple) -> np.ndarray:
    if name in _TWO:
        out = np.tensordot(_TWO[name], psi, axes=([2, 3], list(qs)))
        return np.moveaxis(out, [0, 1], list(qs))
    return np.moveaxis(np.tensordot(_ONE[name], psi, axes=([1], [qs[0]])), 0, qs[0])


def _law(n: int, ops: list) -> np.ndarray:
    sites = [i for i, op in enumerate(ops) if op[0] == "DEP"]
    law = np.zeros((2,) * n)
    for pick in np.ndindex(*(4,) * len(sites)):
        psi, w = np.zeros((2,) * n, complex), 1.0
        psi[(0,) * n] = 1
        for name, qs, *p in ops:
            if name != "DEP":
                psi = _apply(psi, name, qs)
                continue
            k = pick[sites.index(ops.index((name, qs, *p)))]
            w *= 1 - p[0] if k == 0 else p[0] / 3
            if k:
                psi = np.moveaxis(np.tensordot(_DEP[k - 1][0], psi, axes=([1], [qs[0]])), 0, qs[0])
        law += w * np.abs(psi) ** 2
    return law


def _random(rng, n: int, k: int, noise: bool) -> list:
    ops = [("H", (q,)) for q in range(n)]
    for _ in range(40):
        g = rng.choice(["H", "S", "S_DAG", "X", "CX", "CZ", "CX"])
        ops.append(
            (
                g,
                tuple(int(q) for q in rng.choice(n, 2 if g in _TWO else 1, replace=False)),
            )
        )
    for _ in range(k):
        ops.insert(
            int(rng.integers(n, len(ops) + 1)),
            (str(rng.choice(["T", "T_DAG"])), (int(rng.integers(n)),)),
        )
    for i in range(2 if noise else 0):
        ops.insert(
            int(rng.integers(n, len(ops) + 1)),
            ("DEP", (int(rng.integers(n)),), 0.15, i),
        )
    return ops


def gaps(dem, p, shots) -> np.ndarray:
    # per detector: (the rate the probabilities p say - the sampled one) / sigma
    h, _p, _obs = dem.check_matrix()
    said = (1.0 - np.exp(-(h @ -np.log1p(-2.0 * np.minimum(p, 0.499))))) / 2.0
    seen = shots.detectors.mean(axis=0)

    return (said - seen) / np.sqrt(seen * (1.0 - seen) / len(shots))


def rms(z) -> float:
    return float(np.sqrt(np.mean(z**2)))


class State(Case):
    def test_second_order_closes_the_gap(self):
        """Two memories whose noiseless state hides a cause, both bases: one without reset whose ancillas decay after their record with an uneven readout (1,600,000 shots), and one with reset under a T1 over idle and gate time with an uneven reset (400,000 shots). Priced at the noiseless state alone the map's detector rates fall far below the sampled ones (mean z under -2), and its second order leaves under 0.6 of that rms gap."""
        exp, told = window()
        reset = surface(3).memory(6), Depolarize(0.003) + AD(t1=30e-6).positive() + Readout(0.01, 0.03) + Reset(
            0.005, 0.02
        )

        def check(basis):
            for circuit, shots, seed in (
                (exp[basis].noise(told), 1_600_000, 7),
                (reset[0][basis].noise(reset[1]), 400_000, 6),
            ):
                dem, sampled = circuit.dem(), circuit.sample(shots, seed=seed)
                new, old = gaps(dem, dem.p, sampled), gaps(dem, first_order(circuit), sampled)
                self.assertLess(
                    old.mean(),
                    -2.0,
                    "the noiseless state alone misses the causes behind a flip",
                )
                self.assertLess(
                    rms(new),
                    0.6 * rms(old),
                    f"the map: mean z {new.mean():+.2f}, first order {old.mean():+.2f}",
                )

        self.both(check)


class TGate(Case):
    def test_random_circuits_match_the_statevector(self):
        """Random 8-12 qubit circuits with 1-8 T gates, noiseless and with depolarizing sites: every bit's and 30 random parities' weighted means sit within 7.5 sigma of the statevector's (some 640 comparisons)."""
        rng = np.random.default_rng(7)
        for noise in (False, True):
            for k in range(1, 9):
                n = int(rng.integers(8, 13))
                ops = _random(rng, n, k, noise)
                with self.subTest(noise=noise, t=k, n=n):
                    c = Circuit()
                    for name, qs, *p in ops:
                        c.append(
                            "DEPOLARIZE1" if name == "DEP" else name,
                            qs,
                            p[0] if p else None,
                        )
                    c.M(*range(n))
                    self.assertEqual(c.program().path(), "shot")
                    s = c.sample(400_000, seed=k + 10 * noise)
                    w, r = s.weights, s.records.astype(bool)
                    law = _law(n, ops)
                    masks = [np.eye(n, dtype=bool)[q] for q in range(n)] + [rng.random(n) < 0.5 for _ in range(30)]
                    for m in masks:
                        sign = np.ones((2,) * n)
                        for q in np.flatnonzero(m):
                            sign = sign * np.array([1, -1]).reshape([-1 if a == q else 1 for a in range(n)])
                        exact = float((law * sign).sum())
                        v = w * (1 - 2 * (r[:, m].sum(axis=1) % 2))
                        self.assertLess(
                            abs(v.mean() - exact),
                            7.5 * v.std() / math.sqrt(len(v)) + 1e-9,
                            (m.nonzero(), exact),
                        )

    def test_the_walk_is_exact_only_where_a_T_meets_a_fixed_read(self):
        """`Turn` by pi/4 about Z (a T after every gate) walks T exactly where each T's Z meets a read the circuit fixes (H H, and H CX H H: total variation under 0.01), and misses where it meets a coin (H S H, where T S T = Z reads as 50/50: over 0.4)."""
        from qliff.noise import Turn

        for gates, exact in [
            (["H", "H"], True),
            (["H", "CX", "H", "H"], True),
            (["H", "S", "H"], False),
        ]:
            n = 1 + ("CX" in gates)
            places = {"CX": (0, 1)}
            c, ops = Circuit(), []
            for i, g in enumerate(gates):
                qs = places.get(g, (int(i == 3),))
                c.append(g, qs)
                ops += [(g, qs)] + [("T", (q,)) for q in qs]
            c.M(*range(n))
            s = c.noise(Turn(math.pi / 4, "Z")).sample(400_000, seed=1)
            idx = (s.records.astype(np.int64) * (1 << np.arange(n)[::-1])).sum(1)
            tv = 0.5 * np.abs(np.bincount(idx, minlength=2**n) / len(idx) - _law(n, ops).ravel()).sum()
            with self.subTest(" ".join(gates)):
                self.assertLess(tv, 0.01) if exact else self.assertGreater(tv, 0.4)
