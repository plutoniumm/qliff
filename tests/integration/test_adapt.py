"""Adaptive memories end to end: a rule that reads the syndromes runs 10 rounds of cdsc(5), and each shot decodes on its own path's map, in both bases."""

import numpy as np

from qliff.codes import cdsc, surface
from qliff.decoders import mwpm, uf
from qliff.noise import Pauli, Readout

from ..harness import BASES, Case

NOISE = Pauli.biased(0.01, 100, "Z").after("CX", "CZ") + Readout(0.01)
LAYOUTS = np.array(["xzzx", "zxxz"])


def busy(seen):
    """xzzx, then per shot the other layout after a round with more than two detection events."""
    if seen.round == 0:
        return "xzzx"

    hot = seen.detectors[:, -1].sum(axis=1) > 2

    return LAYOUTS[(seen.paths[:, -1] + hot) % len(LAYOUTS)]


class Loop(Case):
    def test_env_loop(self):
        """The env loop runs 10 rounds on 4,096 shots a basis under Z-biased noise: every reward is 0 or 1, most are 1, and Adaptive with the same rule and seed gives the same shots."""
        env = cdsc(5).env(NOISE, rounds=10, shots=4096, seed=1)
        seen = env.reset()
        for _ in range(10):
            seen = env.step(busy(seen))
        reward = env.finish(mwpm)
        self.assertEqual(seen.detectors.shape, (8192, 10, 24))
        self.assertEqual(reward.shape, (8192,))
        self.assertLessEqual(set(np.unique(reward).tolist()), {0.0, 1.0})
        again = cdsc(5).adapt(busy, rounds=10).noise(NOISE).sample(4096, seed=1)
        for i, basis in enumerate(BASES):
            with self.subTest(basis=basis):
                shots = env.finished[basis]
                self.assertEqual(shots.paths.shape, (4096, 10))
                self.assertGreater(len(np.unique(shots.paths, axis=0)), 100)
                self.assertGreater(reward[4096 * i : 4096 * (i + 1)].mean(), 0.9)
                np.testing.assert_array_equal(again[basis].records, shots.records)

    def test_each_path_decodes(self):
        """mwpm and uf on each path's map fail far less often than predicting no flip, and a (shots, n) array of Clifford names is the layout of its word."""
        exp = cdsc(5).adapt(busy, rounds=10).noise(NOISE)
        shots = exp.sample(4096, seed=2)
        for basis in BASES:
            with self.subTest(basis=basis):
                s = shots[basis]
                nothing = s.observables.any(axis=1).mean()
                for decoder in (mwpm, uf):
                    self.assertLess(decoder(s).rate, nothing / 3)
        env = cdsc(3).env(NOISE, rounds=2, shots=4, seed=1, basis="Z")
        env.step(np.array([["H" if p else "I" for p in surface(3).parity]] * 4))
        self.assertEqual(env.step("xzzx").paths.tolist(), [[0, 0]] * 4)
