"""
How often decoders fail, against each other and against predicting nothing, on the same shots: uf no better
than mwpm, correlated matching as PyMatching's, bposd and bplsd as ldpc's, the hypergraph decoders better than
mwpm, windows close to the whole run. Both bases. Each comparison counts only the shots one side gets wrong and
the other does not, so the shots both or neither get wrong cancel.
"""

import warnings

import numpy as np

from qliff import Circuit
from qliff.codes import hex_color, repetition, surface
from qliff.decoders import (
    Window,
    bp,
    bplsd,
    bposd,
    coherent,
    color,
    correlated,
    mld,
    mwpm,
    tesseract,
    tn,
    trellis,
    uf,
)
from qliff.noise import AD, Depolarize

from .._decoders import (
    P,
    capacity_cases,
    core,
    corrections,
    gpu,
    graph,
    ldpc_corrections,
    mod2,
    si1000,
    stim_memory,
    wrong,
)
from .._stim import correlated_reference
from ..harness import BASES, Case, needs, slow, zoo

# A law that two sides fail alike (or one no more) holds to WIDE standard deviations of what only one side
# gets wrong: by chance it fails below 3e-12 a comparison, so a test of a hundred stays below 1e-9. A
# decoder that beats another does so by BY of them, at shots where it measured 9.5 or more: 6.5 away
WIDE, BY = 7.0, 3.0


def paired(a, b, w=None):
    """(what only `a` gets wrong, what only `b` gets wrong, the standard deviation of their difference); `w` weighs signed shots."""
    w = np.ones(len(a)) if w is None else w

    return (
        float(w[a & ~b].sum()),
        float(w[b & ~a].sum()),
        max(float((w[a != b] ** 2).sum()) ** 0.5, 1.0),
    )


def nothing(shots):
    """Where predicting no flip is wrong."""
    return shots.observables.any(axis=1)


def damped(basis):
    """A 3-qubit repetition memory, one round of checks, its logical in |1> (|+> in X) through a 10 us wait under AD(T1 = 40 us)."""
    c = Circuit(5)
    c.H(0, 1, 2) if basis == "X" else c.X(0, 1, 2)
    c.tick(10e-6)
    if basis == "Z":
        c.CX(0, 3).CX(1, 3).CX(1, 4).CX(2, 4).M(3, 4)
    else:
        c.H(3, 4).CX(3, 0).CX(3, 1).CX(4, 1).CX(4, 2).H(3, 4).M(3, 4).H(0, 1, 2)
    c.M(0, 1, 2).detector(0).detector(1).detector(0, 2, 3).detector(1, 3, 4).observable(0, 2)

    return c


class DecoderStats(Case):
    def assertAlike(self, a, b, w=None, msg=""):
        mine, theirs, sd = paired(a, b, w)
        self.assertLessEqual(
            abs(mine - theirs),
            WIDE * sd,
            f"{msg}: only one side fails {mine} and {theirs}",
        )

    def assertNoWorse(self, a, b, w=None, msg=""):
        mine, theirs, sd = paired(a, b, w)
        self.assertLessEqual(
            mine - theirs,
            WIDE * sd,
            f"{msg}: only the first fails {mine}, only the second {theirs}",
        )

    def assertBeats(self, a, b, w=None, msg=""):
        mine, theirs, sd = paired(a, b, w)
        self.assertGreater(
            theirs - mine,
            BY * sd,
            f"{msg}: only the first fails {mine}, only the second {theirs}",
        )

    @needs("stim")
    def test_uf_against_mwpm(self):
        """On stim's surface and repetition memories (d = 3, 5, 7, p = 1e-3 and 1e-2, 50,000 shots) uf fails no fewer shots than mwpm beyond noise and at most 1.5 times as many, both bases."""
        for code in ("surface", "repetition"):
            for d in (3, 5, 7):
                for p in (1e-3, 1e-2):
                    for basis in BASES:
                        with self.subTest(code=code, d=d, p=p, basis=basis):
                            full, dets, obs = stim_memory(code, basis, d, p, 50_000, seed=2)
                            g = graph(full)
                            ours, theirs = wrong(core("uf", g, dets), obs), wrong(core("mwpm", g, dets), obs)
                            self.assertNoWorse(theirs, ours, msg="uf beats mwpm")
                            k, m = int(ours.sum()), int(theirs.sum())
                            self.assertLessEqual(
                                k,
                                1.5 * m + WIDE * max(k, 1) ** 0.5,
                                f"uf fails {k} shots, mwpm {m}",
                            )

    @needs("stim", "pymatching")
    def test_correlated_against_pymatching(self):
        """On stim's surface memories as they are (many ties; d = 3 and 5, p = 5e-3 and 1e-2, 5,000 shots) correlated fails as often as PyMatching's correlated decoder, both bases."""
        for d, p in ((3, 5e-3), (5, 5e-3), (5, 1e-2)):
            for basis in BASES:
                with self.subTest(d=d, p=p, basis=basis):
                    full, dets, obs = stim_memory("surface", basis, d, p, 5_000, seed=20)
                    g, ref = correlated_reference(graph(full))
                    theirs = ref.decode_batch(dets, enable_correlations=True)
                    self.assertAlike(
                        wrong(core("correlated", g, dets), obs),
                        wrong(theirs, obs),
                        msg="correlated against PyMatching's",
                    )

    @needs("ldpc", "scipy")
    def test_bp_against_ldpc(self):
        """On code-capacity models (4,000 shots) bposd at max_iter 0 and bplsd LSD-0 fail as often as ldpc's, bplsd LSD-CS 7 no more often, and at a fifth of the noise bplsd as often as bposd, both bases."""
        self.enterContext(gpu("cpu"))  # ldpc's arithmetic: the GPU's tanh and ln break near-ties their own way
        for name, basis, dem, det, obs in capacity_cases("bp"):
            o = dem.check_matrix()[2]
            fails = lambda c: (mod2(c, o) != obs).any(1)  # noqa: E731
            with self.subTest(code=name, basis=basis, decoder="bposd"):
                # at max_iter 0 saturated messages tie log-ratios at +-inf, which ldpc's unstable sort orders
                # its own way: OSD then takes other columns, so no shot-by-shot answer is ldpc's to match
                self.assertAlike(
                    fails(corrections(dem, det, max_iter=0, osd_order=7)),
                    fails(ldpc_corrections(dem, det, True)),
                    msg="bposd",
                )
            for order in (0, 7):
                with self.subTest(code=name, basis=basis, decoder=f"bplsd {order}"):
                    mine, theirs = fails(corrections(dem, det, max_iter=2, lsd_order=order)), fails(
                        ldpc_corrections(dem, det, False, 2, lsd_order=order)
                    )
                    # LSD-CS fails less: ldpc re-runs a dense OSD on each cluster, qliff searches the cluster's own elimination
                    (self.assertAlike if order == 0 else self.assertNoWorse)(mine, theirs, msg=f"bplsd {order}")
        for name, basis, dem, det, obs in capacity_cases("bplsd", P / 5):
            with self.subTest(code=name, basis=basis, against="bposd"):
                o = dem.check_matrix()[2]
                lsd, osd = corrections(dem, det, lsd_order=0), corrections(dem, det, osd_order=7)
                self.assertAlike(
                    (mod2(lsd, o) != obs).any(1),
                    (mod2(osd, o) != obs).any(1),
                    msg="bplsd against bposd",
                )

    def test_beats(self):
        """Decoders that read more beat simpler ones by 3 sigma, both bases: correlated, tesseract and mld beat mwpm on depolarising noise (a Y error is one mechanism), and color, coherent (on an AD piece, exact and positive) and bposd (on the [[72, 12, 6]] memory) beat predicting nothing."""
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            cases = []
            shots = surface(5).memory(5).noise(Depolarize(1e-2)).sample(60_000, seed=20)
            two, one = correlated(shots), mwpm(shots)
            cases += [(f"correlated {b}", two[b].wrong, one[b].wrong, None) for b in BASES]
            shots = surface(3).memory(3).noise(Depolarize(0.01)).sample(150_000, seed=14)
            matching = mwpm(shots)
            for decoder in (tesseract, mld):
                out = decoder(shots)
                cases += [(f"{decoder.name} {b}", out[b].wrong, matching[b].wrong, None) for b in BASES]
            shots = hex_color(3).memory(2).noise(Depolarize(1e-3)).sample(3_000, seed=7)
            out = color(shots)
            cases += [(f"color {b}", out[b].wrong, nothing(shots[b]), None) for b in BASES]
            for b in BASES:
                c = damped(b)
                for exact in (True, False):
                    s = c.noise(AD(40e-6, exact=exact)).sample(20_000, seed=1)
                    cases.append(
                        (
                            f"coherent exact={exact} {b}",
                            coherent(s).wrong,
                            nothing(s),
                            s.weights if s.weighted else None,
                        )
                    )
            shots = zoo(Depolarize(1e-3))["qldpc"].sample(600, seed=5)
            out = bposd(shots, max_iter=50)
            cases += [(f"bposd qldpc {b}", out[b].wrong, nothing(shots[b]), None) for b in BASES]
        for name, a, b, w in cases:
            with self.subTest(case=name):
                self.assertBeats(a, b, w, msg=name)

    def test_windows_cost_little(self):
        """Every built-in decoder and color in windows (ticks, keep = 4, 2) fails within half again as many shots as on the whole run, beyond noise: repetition d=3, 8 rounds, SI1000-like noise, 4,000 shots, both bases."""
        for basis in BASES:
            shots = repetition(3).memory(8, basis=basis).noise(si1000(0.01)).sample(4_000, seed=5)
            for dec in (
                uf,
                mwpm,
                correlated,
                bp,
                bposd,
                bplsd,
                trellis,
                tesseract,
                mld,
                tn,
                color,
            ):
                with self.subTest(basis=basis, decoder=repr(dec)), warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    got, whole = Window(dec, 4, 2)(shots), dec(shots)
                    mine, theirs, sd = paired(got.wrong, whole.wrong)
                    self.assertLessEqual(
                        abs(mine - theirs),
                        0.5 * whole.fails + WIDE * sd,
                        f"{got.fails} against {whole.fails} on the whole run",
                    )

    @slow
    def test_trellis_against_tesseract(self):
        """At beam 1024 on surface d = 5 x 5 rounds (p = 5e-3, 2,000 shots) trellis fails no more often than tesseract beyond noise, both bases."""
        shots = surface(5).memory(5).noise(Depolarize(5e-3)).sample(2_000, seed=18)
        beam, search = trellis(shots), tesseract(shots)
        self.both(lambda b: self.assertNoWorse(beam[b].wrong, search[b].wrong, msg="trellis against tesseract"))
