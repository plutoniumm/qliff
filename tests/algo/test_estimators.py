"""Estimators, exact: noiseless expectations, a rate off the frame path as its direct count, Both and sweep seeds, the Wilson interval's known values and exact coverage, clamped, split's refusals and fixed seed, stratum masses, and the control variate."""

import math
import warnings

import numpy as np

from qliff import Both
from qliff._seed import derive
from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.expect import Z95, _combine, _cv_stratum, _loo_beta, _strata, _wilson_stderr
from qliff.noise import AD, GAD, Depolarize, Off
from qliff import rare
from qliff.sweep import clamped, rate, sweep, wilson

from .._faults import damped, ghz, repeater
from ..harness import BASES, Case


class Expect(Case):
    def test_noiseless_exact(self):
        """Without noise a stabiliser reads exactly +-1 and a Pauli outside the group exactly 0, flat and stratified, `on` placing the letters. The two-hop repeater's fixed pair reads XX 1, YY -1, ZZ 1."""

        def run(basis):
            c = ghz(basis)
            other = "Z" if basis == "X" else "X"
            for stratify in (False, True):
                self.assertEqual(c.expect(basis * 3, stratify=stratify, error=True), (1.0, 0.0))
                self.assertEqual(c.expect("-" + basis * 3, stratify=stratify), -1.0)
                self.assertEqual(c.expect(other * 2, on=(0, 2), stratify=stratify), 1.0)
                self.assertEqual(c.expect(other + "II", stratify=stratify), 0.0)

        self.both(run)
        pair = repeater(2)
        for name, want in (("XX", 1.0), ("YY", -1.0), ("ZZ", 1.0)):
            self.assertEqual(pair.expect(name, on=(0, 3), shots=500, error=True), (want, 0.0))

    def test_error_and_checks(self):
        """error=True returns (value, stderr) and the default a float of the same value. A Pauli that is not Hermitian, an `on` of the wrong length, a qubit twice or out of range raise ValueError."""

        def run(basis):
            c = ghz(basis).noise(Depolarize(0.01))
            v = c.expect(basis * 3, shots=1000, seed=1)
            self.assertIsInstance(v, float)
            got = c.expect(basis * 3, shots=1000, seed=1, error=True)
            self.assertEqual((len(got), got[0]), (2, v))
            self.assertGreater(got[1], 0.0)
            for pauli, on in (
                ("+i" + basis, None),
                (basis * 2, (0,)),
                (basis * 2, (1, 1)),
                (basis, (5,)),
            ):
                with self.assertRaises(ValueError):
                    c.expect(pauli, on=on)

        self.both(run)

    def test_warns_on_lost_mass(self):
        """A budget too small to reach every stratum leaves quasi-probability mass unsampled, a bias no error bar shows, so the stratified expect warns: 2 shots do, 2000 do not."""

        def run(basis):
            c = damped(basis).noise(GAD(0.05))
            for shots, want in ((2, 1), (2000, 0)):
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always")
                    c.expect("Z", shots=shots, seed=0, stratify=True)
                lost = [w for w in caught if w.category is RuntimeWarning and "mass" in str(w.message)]
                self.assertEqual(len(lost), want, f"{shots} shots")

        self.both(run)

    def test_combine(self):
        """The stratified error bar is the spread of the strata that vary: strata whose shots all read 0 below the first that reads add nothing (the old per-stratum Wilson floor made it 16 times too large). One past it adds the Wilson bound of none, as its sample spread of 0 is not its true one."""
        pk = np.array([0.5, 0.35, 0.149, 0.001])
        strata = np.repeat(np.arange(4), [4000, 3000, 2000, 1000])
        values = np.zeros(len(strata))
        values[strata == 3] = np.random.default_rng(0).random(1000) < 0.05
        got, err = _combine(pk, pk, 1.0, np.ones(len(strata)), strata, values)
        self.assertAlmostEqual(got, 0.001 * values[strata == 3].mean())
        self.assertAlmostEqual(
            err,
            0.001 * values[strata == 3].std(ddof=1) / math.sqrt(1000),
            delta=0.05 * err,
        )
        pk = np.array([0.5, 0.4, 0.1])
        strata = np.repeat(np.arange(3), [1000, 1000, 10])
        values = np.zeros(len(strata))
        values[strata == 1] = np.random.default_rng(0).random(1000) < 0.05
        _got, err = _combine(pk, pk, 1.0, np.ones(len(strata)), strata, values)
        self.assertGreater(err, 0.1 * _wilson_stderr(0, 10))

    def test_masses_are_exact(self):
        """The per-stratum signed quasi-probability masses of a program sum to 1 (trace preservation), for Pauli noise and exact damping alike."""
        for name, piece in (("depolarize", Depolarize(0.05)), ("ad", AD(20e-6))):
            for basis in BASES:
                with self.subTest(piece=name, basis=basis):
                    st = _strata(surface(3).memory(1)[basis].noise(piece).program())
                    self.assertLess(abs(float(st.mass.sum()) - 1.0), 1e-9)
                    self.assertLess(abs(float(st.pk.sum()) - 1.0), 1e-9)

    def test_control_variate(self):
        """The leave-one-out coefficient for shot i is Cov(s w, s) / Var(s) over every other shot, which keeps the control variate unbiased. Where a stratum's signs cancel, the control variate still gives a finite part and variance."""
        s = np.array([1.0, -1.0, 1.0, -1.0, 1.0, 1.0])
        sw = s * np.array([1.0, 0.0, 0.0, 1.0, 1.0, 0.0])
        beta = _loo_beta(sw, s)
        for i in range(s.size):
            keep = np.arange(s.size) != i
            si, swi = s[keep], sw[keep]
            want = (float((swi * si).mean()) - float(swi.mean()) * si.mean()) / (1.0 - si.mean() ** 2)
            self.assertAlmostEqual(beta[i], want, places=12, msg=f"shot {i}")
        s = np.array([1.0, 1.0, -1.0, -1.0])
        self.assertEqual(float(s.sum()), 0.0)
        contribution, variance = _cv_stratum(2.0, 0.0, s, np.array([1.0, 0.0, 0.0, 0.0]))
        self.assertTrue(np.isfinite(contribution))
        self.assertTrue(np.isfinite(variance))


class Rate(Case):
    def test_direct_count(self):
        """Off the frame path (exact AD beside a gate that fails: signed shots the frame does not replay) the rate is the weighted failure count of mwpm over the same shots and its stderr their spread."""
        exp = surface(3).memory(2).noise(Depolarize(0.01) + AD(50e-6) + Off(1e-3).after("CX"))

        def run(basis):
            c = exp[basis]
            self.assertEqual(c.program().path(), "shot")
            got, err = rate(c, mwpm, 4000, seed=3)
            batch = c.sample(4000, seed=3, records=False)
            y = batch.weights * mwpm(batch).wrong
            self.assertAlmostEqual(got, float(y.mean()), places=12)
            self.assertAlmostEqual(err, float(y.std(ddof=1)) / math.sqrt(4000), delta=0.1 * err)

        self.both(run)

    def test_both_and_sweep(self):
        """A both-bases experiment gives a Both of (rate, stderr), X then Z, each side under its own derived seed. sweep gives (value, rate, stderr) per value under the one seed, more noise failing more."""
        exp = surface(3).memory(2)
        noisy = exp.noise(Depolarize(0.01))
        got = rate(noisy, mwpm, 1000, seed=5)
        self.assertIsInstance(got, Both)
        self.assertEqual(list(got), list(BASES))
        for basis in BASES:
            self.assertEqual(
                got[basis],
                rate(noisy[basis], mwpm, 1000, seed=derive(5, "basis", basis)),
            )
        got = sweep(exp, Depolarize, [0.005, 0.03], mwpm, 2000, seed=4)
        self.assertIsInstance(got, Both)
        for basis in BASES:
            rows = got[basis]
            self.assertEqual([r[0] for r in rows], [0.005, 0.03])
            self.assertLess(rows[0][1], rows[1][1])
            seed = derive(4, "basis", basis)
            self.assertEqual(
                rows[1][1:],
                rate(exp[basis].noise(Depolarize(0.03)), mwpm, 2000, seed=seed),
            )

    def test_stderr_at_zero_failures(self):
        """At a failure rate far under one in the shots taken the rate is near 0 and its stderr positive (the Wilson floor where nothing failed), on the frame path and off it."""
        exp = surface(3).memory(1)

        def run(basis):
            for noise in (
                Depolarize(1e-6),
                Depolarize(1e-6) + AD(1e-3) + Off(1e-6).after("CX"),
            ):
                got, err = rate(exp[basis].noise(noise), mwpm, 2000, seed=2)
                self.assertLess(abs(got), 1e-6)
                self.assertGreater(err, 0.0)

        self.both(run)


def coverage(n, p) -> float:
    # the exact chance the 95% Wilson interval of k ~ Binomial(n, p) holds p
    k = np.arange(n + 1)
    pmf = np.array([math.comb(n, j) * p**j * (1 - p) ** (n - j) for j in k])
    lo, hi = wilson(k, n)

    return float(pmf[(lo <= p) & (p <= hi)].sum())


class Wilson(Case):
    def test_wilson(self):
        """wilson(5, 10) and wilson(0, 10) are the textbook 95% intervals, n = 0 gives (0, 1), arrays work elementwise, and none in 2000 keeps an upper bound under 0.01. Far from k = 0 the half-width over z is the binomial stderr to 2%, and the exact coverage is near 95%."""
        lo, hi = wilson(5, 10)
        self.assertAlmostEqual(lo, 0.236594, places=5)
        self.assertAlmostEqual(hi, 0.763406, places=5)
        lo, hi = wilson(0, 10)
        self.assertAlmostEqual(lo, 0.0, places=12)
        self.assertAlmostEqual(hi, 0.277535, places=5)
        self.assertEqual(wilson(3, 0), (0.0, 1.0))
        lo, hi = wilson([0, 5], [10, 10])
        np.testing.assert_allclose(hi, [0.277535, 0.763406], atol=1e-5)
        lo, hi = wilson(0, 2000)
        self.assertLess(lo, 1e-9)
        self.assertTrue(0.0 < hi < 0.01)
        lo, hi = wilson(100, 1000)
        naive = math.sqrt(0.1 * 0.9 / 1000)
        self.assertLess(abs(float(hi - lo) / (2 * Z95) - naive) / naive, 0.02)
        for n, p in ((200, 0.05), (500, 0.02)):
            self.assertTrue(0.92 < coverage(n, p) < 0.99, (n, p, coverage(n, p)))

    def test_clamped(self):
        """clamped clips a negative estimate and its interval into [0, 1] and leaves an in-range one as it is."""
        got, lo, hi = clamped(-0.0974, 0.0896)
        self.assertEqual((got, lo), (0.0, 0.0))
        self.assertGreater(hi, 0.0)
        got, lo, hi = clamped(0.25, 0.01)
        self.assertAlmostEqual(got, 0.25, places=12)
        self.assertAlmostEqual(hi - lo, 2 * Z95 * 0.01, places=12)


class Split(Case):
    def test_seed_and_refusals(self):
        """A fixed seed gives the same estimate twice, and a both-bases experiment a Both. A ladder that rises or has one rate, and a top rate that never fails in top_shots, raise ValueError."""
        exp = surface(3).memory(1)
        kw = dict(
            p_top=0.08,
            p_target=0.04,
            levels=3,
            top_shots=5_000,
            burn=200,
            samples=2_000,
            seed=42,
        )
        first = rare(exp, Depolarize, **kw)
        self.assertIsInstance(first, Both)
        self.assertEqual(first, rare(exp, Depolarize, **kw))
        for basis in BASES:
            with self.subTest(basis=basis):
                for ladder in ([0.01, 0.02], [0.02]):
                    with self.assertRaises(ValueError):
                        rare(
                            exp[basis],
                            Depolarize,
                            ladder,
                            top_shots=1000,
                            burn=10,
                            samples=100,
                        )
                with self.assertRaises(ValueError):
                    rare(
                        exp[basis],
                        Depolarize,
                        [1e-5, 5e-6],
                        top_shots=100,
                        burn=10,
                        samples=100,
                    )
