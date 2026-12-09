"""Adaptive memories, wide statistical bounds: under strong Z bias a rule that leaves XZZX only for shots in trouble fails no more often than the best fixed layout, in both bases."""

import numpy as np

from qliff.codes import cdsc
from qliff.decoders import mwpm
from qliff.noise import Pauli, Readout

from ..harness import BASES, Case

NOISE = Pauli.biased(0.01, 100, "Z").after("CX", "CZ") + Readout(0.01)
SHOTS = 20_000


def burst(seen):
    """xzzx; a shot whose last round fired more than 6 detectors turns to zxxz for good."""
    if seen.round == 0:
        return "xzzx"

    names = np.array([c.name for c in seen.layouts])[seen.paths[:, -1]]

    return np.where((seen.detectors[:, -1].sum(axis=1) > 6) | (names == "cdsc zxxz"), "zxxz", "xzzx")


class Bias(Case):
    def test_adaptive_is_no_worse_than_the_best_fixed_layout(self):
        """At d = 5, 10 rounds, p = 0.01 on each qubit of a pair gate (bias 100 to Z): the burst rule moves many shots, and its failures summed over bases are within 1.5 times the best fixed layout's, 5 sigma over."""
        rate = {}
        for name, rule in (
            ("surface", lambda s: "surface"),
            ("xzzx", lambda s: "xzzx"),
            ("zxxz", lambda s: "zxxz"),
            ("burst", burst),
        ):
            shots = cdsc(5).adapt(rule, rounds=10).noise(NOISE).sample(SHOTS, seed=5)
            rate[name] = sum(mwpm(shots).rate.values())
            if name == "burst":
                for basis in BASES:
                    with self.subTest(basis=basis):
                        moved = (shots[basis].paths != shots[basis].paths[:, :1]).any(axis=1).mean()
                        self.assertGreater(moved, 0.05)
        best = min(rate[k] for k in ("surface", "xzzx", "zxxz"))
        sigma = np.sqrt(2 * best / SHOTS)
        self.assertLess(rate["burst"], 1.5 * best + 5 * sigma, rate)
        self.assertLess(rate["burst"], rate["surface"] / 3, rate)
