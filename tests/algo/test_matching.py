"""
mwpm, correlated matching and uf, exact: mwpm against PyMatching 2 up to ties, correlated against PyMatching's
correlated decoder where no two answers tie, uf's corrections against their syndromes and mwpm on single faults,
one thread against many. Both bases. Rows between the same ends across different observables are the one place
mwpm and PyMatching differ on purpose (mwpm: the lightest error set; PyMatching: one merged edge): checked apart.
"""

import hashlib
import os
import subprocess
import sys
import warnings

import numpy as np

from qliff import Both, Dem, _abi, _core
from qliff.decoders import correlated, mwpm, uf

from .._decoders import core, graph, stim_memory
from .._stim import correlated_reference, memory, reference, rows
from ..harness import BASES, HERE, Case, needs, slow, zoo


def parallel(g) -> int:
    """How many rows of `g` join ends that another row joins across other observables. There mwpm
    keeps the lightest row (once a row likelier than not is taken as fired) and PyMatching merges
    them all into one edge with the first row's observables."""
    ends = [dets for dets, _ in rows(g)]

    return len(ends) - len(set(ends))


def decode(g, dets):
    """qliff's mwpm on (shots, detectors) of 0/1: (predictions, the weight of each shot's matching)."""
    packed, n = _abi.pack(dets).tobytes(), len(dets)

    return core("mwpm", g, dets), _abi.from_bytes(_core.mwpm_weight(g.core, packed, n), "f8")


def jitter(g):
    """The same graph with every rate moved by up to half: no two matchings weigh the same."""
    return g.with_p(g.p * np.random.default_rng(5).uniform(0.5, 1.5, len(g)))


def jitter_parents(g):
    """The same model with every parent's rate moved by up to half, its parts together: no two answers weigh the same."""
    _, parent = np.unique(g.origin, return_inverse=True)

    return g.with_p(g.p * np.random.default_rng(20).uniform(0.5, 1.5, parent.max() + 1)[parent])


def lightest(g) -> list:
    """
    Every syndrome's lightest set of rows, by trying every set: per syndrome (bit d = detector d),
    (its weight in ln((1 - p) / p), the observable masks of the sets that weigh it).
    """
    table = [
        (
            sum(1 << d for d in dets),
            sum(1 << o for o in obs),
            float(np.log((1 - p) / p)),
        )
        for p, dets, obs in g.mechanisms
    ]
    best = [(np.inf, set()) for _ in range(1 << g.num_detectors)]
    for chosen in range(1 << len(table)):
        syndrome, obs, weight = 0, 0, 0.0
        for k, (s, o, w) in enumerate(table):
            if chosen >> k & 1:
                syndrome, obs, weight = syndrome ^ s, obs ^ o, weight + w
        if weight < best[syndrome][0] - 1e-9:
            best[syndrome] = (weight, {obs})
        elif weight < best[syndrome][0] + 1e-9:
            best[syndrome][1].add(obs)

    return best


def sides(x) -> list:
    return list(x.items()) if isinstance(x, Both) else [("", x)]


def correction(g, dets):
    """uf's correction of each shot: (shots, mechanisms of g) of 0/1."""
    out = _core.uf_correction(g.core, _abi.pack(dets).tobytes(), len(dets))

    return _abi.unpack(_abi.from_bytes(out, np.uint8), len(g)) if len(g) else np.zeros((len(dets), 0), np.uint8)


def digest() -> str:
    """A hash of mwpm's and uf's answers on fixed shots, both bases; the thread test runs it in a second process."""
    h = hashlib.sha256()
    for basis in BASES:
        g, dets = memory("surface", basis, 7, 5e-3, 4_000)
        for part in (*decode(g, dets), core("uf", g, dets)):
            h.update(np.ascontiguousarray(part).tobytes())

    return h.hexdigest()


class MwpmTests(Case):
    def check(self, g, dets, unique=False):
        """
        Equal up to ties, PyMatching reading the model as it is: the weight of our matching equals
        PyMatching's on every shot (so where the predictions differ, the two matchings weigh the
        same); with `unique` weights the predictions are equal too. A shot with no matching at all
        predicts no flip. Returns our predictions.

        A model with rows between the same ends across different observables (`parallel`, none of
        them likelier than not: for those see test_parallel_rows) is where the two differ on
        purpose. There the equality is with PyMatching handed the likelier row, and on the model as
        it is PyMatching's matching is never the heavier: a merged edge is likelier than each row.
        """
        mine, weight = decode(g, dets)
        ok = np.isfinite(weight)
        self.assertFalse(mine[~ok].any(), "a shot with no matching predicted a flip")
        if ok.any():
            merged = parallel(g) > 0
            theirs, their_weight = reference(g, likelier=merged).decode_batch(dets[ok], return_weights=True)
            np.testing.assert_allclose(
                weight[ok],
                their_weight,
                rtol=1e-9,
                atol=1e-9,
                err_msg="the matching is not the lightest",
            )
            differ = int(np.any(mine[ok] != theirs[:, : g.num_observables], axis=1).sum())
            if unique:
                # 1 in 10,000 left for the rare exact tie that survives the jitter
                self.assertLessEqual(
                    differ,
                    len(dets) // 10_000,
                    "predictions differ where no two matchings tie",
                )
            if merged:
                _, lighter = reference(g).decode_batch(dets[ok], return_weights=True)
                slack = 1e-6 * (1.0 + np.abs(weight[ok]))
                self.assertTrue(
                    (lighter <= weight[ok] + slack).all(),
                    "PyMatching's merged rows outweigh the likelier row alone",
                )

        return mine

    def memories(self, shots):
        for code in ("surface", "repetition"):
            for d in (3, 5, 7, 9, 11):
                for p in (1e-3, 1e-2):
                    for basis in BASES:
                        with self.subTest(code=code, d=d, p=p, basis=basis):
                            g, dets = memory(code, basis, d, p, shots)
                            self.assertEqual(
                                parallel(g),
                                0,
                                "rows between the same ends across different observables",
                            )
                            self.check(g, dets)
                            self.check(jitter(g), dets, unique=True)

    @needs("stim", "pymatching")
    def test_stim_memories(self):
        """mwpm on stim's surface and repetition memories (d = 3 to 11, p = 1e-3 and 1e-2, 5,000 shots) has PyMatching's weight on every shot and its predictions up to ties, both bases."""
        self.memories(5_000)

    @slow
    @needs("stim", "pymatching")
    def test_stim_memories_long(self):
        """The same on 100,000 shots per basis."""
        self.memories(100_000)

    @needs("stim", "pymatching")
    def test_zoo(self):
        """qliff.decoders.mwpm(shots) on the five kinds of circuit gives PyMatching's answer on the graphlike model, both bases."""
        from qliff.noise import Depolarize

        for name, exp in zoo(Depolarize(2e-3)).items():
            shots = exp.sample(2_000, seed=3)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                result = mwpm(shots)
                for basis, s in sides(shots):
                    with self.subTest(circuit=name, basis=basis):
                        r = result[basis] if basis else result
                        np.testing.assert_array_equal(r.predictions, self.check(s.dem.graphlike(), s.detectors))

    @needs("stim", "pymatching")
    def test_parallel_rows(self):
        """Rows between the same ends across different observables, none, one or both of them likelier than not: on every syndrome the weight and the flips of the lightest set of rows, found by trying every set. PyMatching merges such rows and is shown to answer otherwise."""
        models = (
            "error(0.10) D0\nerror(0.09) D0 L0\nerror(0.42) D0 D1\nerror(0.20) D1 L0",
            "error(0.8) D0 D1 L0\nerror(0.4) D0 D1\nerror(0.01) D0\nerror(0.01) D1",
            "error(0.8) D0 D1 L0\nerror(0.7) D0 D1 L1\nerror(0.1) D0\nerror(0.1) D1",
        )
        for text in models:
            with self.subTest(model=text):
                g = Dem.from_text(text)
                self.assertGreater(parallel(g), 0)
                dets = np.array(
                    [[s >> d & 1 for d in range(g.num_detectors)] for s in range(1 << g.num_detectors)],
                    np.uint8,
                )
                mine, weight = decode(g, dets)
                for s, (best, masks) in enumerate(lightest(g)):
                    self.assertAlmostEqual(
                        weight[s],
                        best,
                        places=5,
                        msg=f"syndrome {s:b}: not the lightest set of rows",
                    )
                    self.assertIn(
                        sum(int(bit) << o for o, bit in enumerate(mine[s])),
                        masks,
                        f"syndrome {s:b}: not a lightest set's flips",
                    )
        g = Dem.from_text(models[0])
        dets = np.array([[1, 0]], np.uint8)
        theirs, their_weight = reference(g).decode_batch(dets, return_weights=True)
        self.assertEqual(
            (decode(g, dets)[0][0, 0], theirs[0, 0]),
            (1, 0),
            "PyMatching no longer merges such rows: mwpm's rule can go",
        )
        self.assertAlmostEqual(their_weight[0], np.log(0.828 / 0.172), places=5)

    @needs("stim")
    def test_threads(self):
        """One thread and many give the same mwpm predictions and weights and the same uf predictions, byte for byte."""
        one = subprocess.run(
            [
                sys.executable,
                "-c",
                "from tests.algo.test_matching import digest; print(digest())",
            ],
            cwd=HERE.parent,
            env={**os.environ, "RAYON_NUM_THREADS": "1"},
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertEqual(one.stdout.strip(), digest())


class CorrelatedTests(Case):
    def test_pair_nearer_the_boundary(self):
        """Two detectors matched to each other, either one nearer the boundary than its partner: the first pass's path search stops at the boundary, and with no parent in common the answers are mwpm's."""
        for near, far in ((0, 1), (1, 0)):
            with self.subTest(near=near):
                g = Dem.from_text(f"error(0.2) D{near} L0\nerror(0.01) D0 D1\nerror(0.0001) D{far}").graphlike()
                dets = np.array([[1, 1], [1, 0], [0, 1], [0, 0]], np.uint8)
                mine = core("correlated", g, dets)
                np.testing.assert_array_equal(mine, core("mwpm", g, dets))
                np.testing.assert_array_equal(mine[:, 0], [0, 1, 1, 0])

    @needs("stim", "pymatching")
    def test_no_ties_no_difference(self):
        """With every rate moved a little no two answers tie, and correlated predicts what PyMatching's correlated decoder does on all but 1 shot in 1,000: stim's surface memories d = 3 and 5 and, through qliff.decoders.correlated, qliff's own d = 5 memory, both bases."""
        from qliff.codes import surface
        from qliff.noise import Depolarize

        cases = [
            (
                f"stim d={d}",
                basis,
                *stim_memory("surface", basis, d, 5e-3, 5_000, seed=20)[:2],
            )
            for d in (3, 5)
            for basis in BASES
        ]
        shots = surface(5).memory(5).noise(Depolarize(1e-2)).sample(5_000, seed=20)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            result = correlated(shots)
        for basis in BASES:
            s = shots[basis]
            np.testing.assert_array_equal(result[basis].predictions, core("correlated", graph(s.dem), s.detectors))
            cases.append(("qliff d=5", basis, s.dem, s.detectors))
        for name, basis, dem, dets in cases:
            with self.subTest(memory=name, basis=basis):
                g, ref = correlated_reference(jitter_parents(graph(dem)))
                mine = core("correlated", g, dets)
                theirs = ref.decode_batch(dets, enable_correlations=True)
                differ = int((mine != theirs[:, : g.num_observables]).any(axis=1).sum())
                self.assertLessEqual(
                    differ,
                    len(dets) // 1_000,
                    f"{differ} shots differ where no two answers tie",
                )
                self.assertTrue(
                    (mine != core("mwpm", g, dets)).any(),
                    "the second pass changed no shot",
                )


def cases():
    for code in ("surface", "repetition"):
        for d in (3, 5, 7):
            for p in (1e-3, 1e-2):
                for basis in BASES:
                    yield code, d, p, basis


class UfTests(Case):
    def assertValid(self, g, dets, pred):
        """Every correction flips exactly its shot's detectors, and crosses exactly the observables predicted."""
        fix = correction(g, dets).astype(np.float32)
        h, _, obs = g.check_matrix()
        np.testing.assert_array_equal(
            (fix @ h.T.astype(np.float32)) % 2,
            dets,
            err_msg="a correction does not give back its syndrome",
        )
        np.testing.assert_array_equal(
            (fix @ obs.T.astype(np.float32)) % 2,
            pred,
            err_msg="a prediction is not its correction's",
        )

    @needs("stim")
    def test_valid(self):
        """Every uf correction gives back its syndrome and its prediction's observables: stim's surface and repetition memories (d = 3, 5, 7, p = 1e-3 and 1e-2, 5,000 shots), both bases."""
        for code, d, p, basis in cases():
            with self.subTest(code=code, d=d, p=p, basis=basis):
                full, dets, _ = stim_memory(code, basis, d, p, 5_000, seed=1)
                g = graph(full)
                self.assertValid(g, dets, core("uf", g, dets))

    def test_zoo(self):
        """qliff.decoders.uf(shots) on the graphlike members of the zoo (surface, repetition, a GHZ circuit) is the core decoder's answer, and every correction gives back its syndrome, both bases."""
        from qliff.noise import Depolarize

        for name, exp in zoo(Depolarize(2e-3)).items():
            if name not in ("surface", "repetition", "ghz"):
                continue  # the colour and qLDPC models have hyperedges no graph holds
            shots = exp.sample(2_000, seed=3)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                ours = uf(shots)
            for basis, s in sides(shots):
                with self.subTest(circuit=name, basis=basis):
                    g, r = graph(s.dem), ours[basis] if basis else ours
                    np.testing.assert_array_equal(r.predictions, core("uf", g, s.detectors))
                    self.assertValid(g, s.detectors, r.predictions)

    @needs("stim")
    def test_single_faults(self):
        """
        On every single fault of the model, alone, uf predicts what mwpm does wherever union-find
        promises it, a fault of graph weight at most (d - 1) / 2: at d = 3 every fault of at most 2
        detectors, at d = 5 every fault, among them the hyperedges graphlike() splits into two edges.
        Surface and repetition, both bases. (A two-edge fault at d = 3 is past that promise.)
        """
        for code in ("surface", "repetition"):
            for d in (3, 5):
                for basis in BASES:
                    with self.subTest(code=code, d=d, basis=basis):
                        full, _, _ = stim_memory(code, basis, d, 1e-3, 1, seed=1)
                        g = graph(full)
                        h = full.check_matrix()[0].T[full.p > 0]
                        dets = np.ascontiguousarray(h if d == 5 else h[h.sum(axis=1) <= 2])
                        np.testing.assert_array_equal(core("uf", g, dets), core("mwpm", g, dets))

    def test_padding_bits_are_refused(self):
        """Detection events with a padding bit set (3 detectors, one byte 0xFF) are a QliffError for uf and uf_correction, not a shot with no correction."""
        from qliff.errors import QliffError
        from qliff.noise import Depolarize

        g = graph(zoo(Depolarize(1e-3))["ghz"].dem())
        self.assertEqual(g.num_detectors, 3)
        with self.assertRaises(QliffError):
            _core.uf(g.core).decode(b"\xff", 1)
        with self.assertRaises(QliffError):
            _core.uf_correction(g.core, b"\xff", 1)
