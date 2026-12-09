"""Error bars that cover, at bounds wide enough never to fail by chance: expectations and rates against exact values and direct counts, unbiased signed rates, splitting and stratified sampling."""

import functools
import math

import numpy as np

from qliff import Circuit, Shots, _abi
from qliff.codes import surface
from qliff.decoders import Decoder, mwpm
from qliff.expect import Z95
from qliff.noise import AD, Depolarize, GAD, Level
from qliff import rare
from qliff.sweep import _flat, rate

from .. import _dense
from .._faults import damped, ghz, repeater
from ..harness import BASES, Case, slow

K = 7.0  # sigmas a comparison may be off: 2.6e-12 by chance, so a test's few dozen stay far under 1e-9


def _on(n, q, m):
    out = np.eye(1)
    for j in range(n):
        out = np.kron(out, m if j == q else np.eye(2))

    return out


# Accelerate (numpy's BLAS on a Mac) leaves false divide, overflow and invalid flags after these products
@np.errstate(divide="ignore", over="ignore", invalid="ignore")
def dense_pair(hops, gamma, p):
    """
    <XX>, <YY>, <ZZ> of the repeater's end pair under GAD(gamma, p) after every gate, by
    density matrix. A gate conditioned on a record is that gate controlled by the qubit
    the record measured (deferred measurement).
    """
    c = repeater(hops)
    n = c.num_qubits
    rho = np.zeros((2**n, 2**n), dtype=complex)
    rho[0, 0] = 1.0
    s, g = math.sqrt(1 - gamma), math.sqrt(gamma)
    kraus = [
        math.sqrt(p) * np.array([[1, 0], [0, s]]),
        math.sqrt(p) * np.array([[0, g], [0, 0]]),
        math.sqrt(1 - p) * np.array([[s, 0], [0, 1]]),
        math.sqrt(1 - p) * np.array([[0, 0], [g, 0]]),
    ]
    p0, p1 = np.diag([1.0, 0.0]), np.diag([0.0, 1.0])
    one = {"H": _dense.H, "X": _dense.X, "Z": _dense.Z}
    measured = []
    for name, targets, arg in c.instructions:
        if name == "M":
            measured += list(targets)
            continue
        groups = [targets[i : i + 2] for i in range(0, len(targets), 2)] if name == "CX" else [(q,) for q in targets]
        for qs in groups:
            if name == "CX":
                u = _on(n, qs[0], p0) + _on(n, qs[0], p1) @ _on(n, qs[1], _dense.X)
            else:
                u = _on(n, qs[0], one[name])
            if arg is not None:
                u = _on(n, measured[arg], p0) + _on(n, measured[arg], p1) @ u
            rho = u @ rho @ u.conj().T
            for q in qs:
                rho = sum(k @ rho @ k.conj().T for k in (_on(n, q, m) for m in kraus))

    return [float(np.real(np.trace(rho @ _on(n, 0, m) @ _on(n, n - 1, m)))) for m in (_dense.X, _dense.Y, _dense.Z)]


def flip(basis, gamma, gates=8):
    if basis == "Z":
        return 1 - (1 - gamma) ** (gates + 1)

    return (1 - gamma) * (1 - math.sqrt(1 - gamma) ** (gates + 1)) / 2


class Never(Decoder):
    """Predicts no flip: its failure rate is the chance the observable flipped."""

    def decode(self, shots):
        return np.zeros_like(shots.observables)


# Accelerate (numpy's BLAS on a Mac) leaves false divide, overflow and invalid flags after these products
@np.errstate(divide="ignore", over="ignore", invalid="ignore")
def direct(experiment, p, shots, seed, chunk=100_000):
    c = experiment.noise(Depolarize(p))
    dem = c.dem()
    h, prior, ell = dem.check_matrix()
    rng = np.random.default_rng(seed)
    fails = 0
    for start in range(0, shots, chunk):
        n = min(chunk, shots - start)
        e = (rng.random((n, len(dem))) < prior).astype(np.float32)
        syn = ((e @ h.T.astype(np.float32)) % 2).astype(np.uint8)
        obs = ((e @ ell.T.astype(np.float32)) % 2).astype(np.uint8)
        raw = {
            "records": b"",
            "weights": b"",
            "detectors": _abi.pack(syn).tobytes(),
            "observables": _abi.pack(obs).tobytes(),
        }
        fails += int(mwpm(Shots._from_raw(c, raw, n)).fails)

    return fails


@functools.cache
def counted(d, p, chain, basis, seeds):
    """(rate, stderr) by fault count on 100k shots of a surface memory, for each of `seeds` seeds."""
    noise = Depolarize(p) + Level((0.5, 1.5), start=(0.5, 0.5), range=0) if chain else Depolarize(p)
    c = surface(d).memory(d)[basis].noise(noise)
    assert c.program().path() == "frame"

    return c, np.array([rate(c, mwpm, 100_000, seed=s) for s in range(seeds)])


class Expect(Case):
    def test_covers_exact(self):
        """<XXX> of a GHZ state under Depolarize(p), <ZZZ> of its Hadamard twin, and the repeater's end pair under GAD (against the density matrix) are each within 7 of their error bars of the exact value, flat and stratified."""
        p = 0.03

        def run(basis):
            want = (1 - 4 * p / 3) * (1 - 16 * p / 15) ** 2 * ((1 - 4 * p / 3) ** 3 if basis == "Z" else 1)
            c = ghz(basis).noise(Depolarize(p))
            for stratify in (False, True):
                got, err = c.expect(basis * 3, shots=200_000, seed=11, stratify=stratify, error=True)
                self.assertGreater(err, 0.0)
                self.assertLessEqual(
                    abs(got - want),
                    K * err,
                    f"stratify={stratify}: {got} +- {err} is not {want}",
                )

        self.both(run)
        gamma, p = 0.02, 0.9
        for hops in (1, 2):
            want = dense_pair(hops, gamma, p)
            pair = repeater(hops).noise(GAD(gamma=gamma, p=p))
            for stratify in (None, False):
                with self.subTest(hops=hops, stratify=stratify):
                    got = [
                        pair.expect(
                            name,
                            on=(0, 2 * hops - 1),
                            shots=200_000,
                            seed=hops,
                            stratify=stratify,
                            error=True,
                        )
                        for name in ("XX", "YY", "ZZ")
                    ]
                    for name, (g, e), w in zip(("XX", "YY", "ZZ"), got, want):
                        self.assertLessEqual(
                            abs(g - w),
                            K * e + 1e-12,
                            f"<{name}> = {g} +- {e} is not {w}",
                        )
                    fid = (1 + got[0][0] - got[1][0] + got[2][0]) / 4
                    sd = sum(e for _g, e in got) / 4
                    self.assertLessEqual(abs(fid - (1 + want[0] - want[1] + want[2]) / 4), K * sd)

    def test_bar_tracks_spread(self):
        """On a damped Bell pair at 2000 shots, read in X and in Z, the stratified error bar over 2000 seeds averages the spread of the estimates within a factor 1.6, its 95% intervals cover their mean at least 90% of the time, and no bar falls under a tenth of the spread (a stratum past one that reads keeps the Wilson bound of none)."""
        c = Circuit(2).H(0).CX(0, 1).tick(10e-6).noise(AD(t1=50e-6))

        def check(basis):
            runs = np.array([c.expect(basis * 2, shots=2000, seed=s, error=True, stratify=True) for s in range(2000)])
            spread = runs[:, 0].std(ddof=1)
            self.assertTrue(1 / 1.6 < runs[:, 1].mean() / spread < 1.6, runs[:, 1].mean() / spread)
            cover = float(np.mean(np.abs(runs[:, 0] - runs[:, 0].mean()) <= Z95 * runs[:, 1]))
            self.assertGreater(cover, 0.90)
            self.assertGreater(runs[:, 1].min(), 0.1 * spread)  # measured: 0.33 at the least

        self.both(check)


class Rate(Case):
    def test_signed_rate(self):
        """Under exact GAD the signed rate (by fault count on the frame) over 2000 seeds averages the closed form within 7 standard errors, its bar averages the spread within 15%, and its 95% interval covers the closed form 90 to 99% of the time."""

        def run(basis):
            c = damped(basis).noise(GAD(0.05))
            want = flip(basis, 0.05)
            runs = np.array([rate(c, Never(), 1000, seed=s) for s in range(2000)])
            spread = float(runs[:, 0].std(ddof=1))
            self.assertLessEqual(
                abs(runs[:, 0].mean() - want),
                K * spread / math.sqrt(len(runs)),
                f"{runs[:, 0].mean()} is not {want}",
            )
            self.assertTrue(
                0.85 < float(runs[:, 1].mean()) / spread < 1.15,
                float(runs[:, 1].mean()) / spread,
            )
            cover = float(np.mean(np.abs(runs[:, 0] - want) <= Z95 * runs[:, 1]))
            self.assertTrue(0.90 < cover < 0.99, cover)

        self.both(run)

    def test_by_count(self):
        """On the frame path the rate by fault count agrees with a direct count of 5 million shots within 7 joint standard errors at d = 3 and 5, with and without a hidden chain (a level each qubit holds for the shot). Over 40 seeds its bar is the spread within a factor 2.5, at d = 5 and p = 3e-4 too, where a flat count sees no failure."""
        for d, p, chain, bases in (
            (3, 3e-3, False, BASES),
            (3, 3e-3, True, BASES),
            (5, 2e-3, False, "Z"),
            (5, 1e-3, True, "Z"),
        ):
            for basis in bases:
                with self.subTest(d=d, p=p, chain=chain, basis=basis):
                    c, runs = counted(d, p, chain, basis, 8)
                    got, se = runs[:, 0].mean(), math.sqrt((runs[:, 1] ** 2).sum()) / len(runs)
                    batch = c.sample(5_000_000, seed=99, records=False)
                    flat, fe = _flat(batch.weights, mwpm(batch).wrong)
                    self.assertLess(
                        abs(got - flat),
                        K * math.hypot(se, fe),
                        f"by count {got:.4e} +- {se:.1e}, flat {flat:.4e} +- {fe:.1e}",
                    )
        for d, p, chain in ((5, 3e-4, False), (5, 1e-3, True), (3, 1e-3, False)):
            with self.subTest(d=d, p=p, chain=chain):
                _c, runs = counted(d, p, chain, "Z", 40)
                # measured over blocks of 40 seeds: this ratio is 0.86 to 1.3, its log spread 0.1, so a factor 2.5 is 8 of it
                ratio = float(np.sqrt((runs[:, 1] ** 2).mean())) / float(runs[:, 0].std(ddof=1))
                self.assertTrue(0.4 < ratio < 2.5, f"reported stderr / spread = {ratio:.3f}")


class Split(Case):
    def test_matches_direct(self):
        """Where direct Monte Carlo is feasible the splitting estimate of mwpm's failure rate equals a direct count of a million shots within 7 combined standard errors."""
        exp = surface(3).memory(1)

        def run(basis):
            est, rel, decodes = rare(
                exp[basis],
                Depolarize,
                p_top=0.08,
                p_target=0.03,
                levels=4,
                seed=1,
                top_shots=20_000,
            )
            n = 1_000_000
            k = direct(exp[basis], 0.03, n, seed=2)
            se = math.hypot(est * rel, math.sqrt(k * (n - k) / n) / n)
            self.assertLessEqual(
                abs(est - k / n),
                K * se,
                f"split {est:.4g} (rel {rel:.2%}) vs direct {k / n:.4g}",
            )
            self.assertGreater(decodes, 20_000)

        self.both(run)

    @slow
    def test_deep_tail(self):
        """At p = 0.002 the estimate is plausible and more than 8x under the p = 0.01 estimate (LER ~ p^2 at d = 3)."""
        exp = surface(3).memory(1)

        def run(basis):
            deep, rel, _decodes = rare(exp[basis], Depolarize, p_top=0.05, p_target=0.002, levels=7, seed=1)
            shallow = rare(exp[basis], Depolarize, p_top=0.05, p_target=0.01, levels=5, seed=1)[0]
            self.assertTrue(1e-7 < deep < 1e-3, f"deep rate {deep:.3e}")
            self.assertLess(rel, 0.5)
            self.assertGreater(shallow / deep, 8.0, f"p=0.01 {shallow:.3e} vs p=0.002 {deep:.3e}")

        self.both(run)


class Stratified(Case):
    def test_beats_flat(self):
        """Under exact AD (signed shots) a Bell pair's <ZZ>, and <XX> of the pair turned by H on both, agree flat and stratified within 7 joint error bars, the stratified bar the smaller. At d = 5 and p = 3e-4 the rate by fault count scatters over 40 seeds at least 5 times less than a direct count of as many shots does by the binomial law."""

        def run(basis):
            c = Circuit(2).H(0).CX(0, 1)
            for _ in range(6):
                c.X(0, 1)
            if basis == "X":
                c.H(0, 1)
            c = c.noise(AD(1e-6))
            flat = c.expect(basis * 2, shots=20_000, seed=21, stratify=False, error=True)
            strat = c.expect(basis * 2, shots=20_000, seed=21, error=True)
            self.assertLess(strat[1], flat[1], f"stratified {strat} vs flat {flat}")
            self.assertLessEqual(abs(strat[0] - flat[0]), K * math.hypot(flat[1], strat[1]))

        self.both(run)
        _c, runs = counted(5, 3e-4, False, "Z", 40)
        binomial = math.sqrt(runs[:, 0].mean() / 100_000)
        self.assertLess(5 * runs[:, 0].std(ddof=1), binomial)  # measured: 17 to 24 times less
