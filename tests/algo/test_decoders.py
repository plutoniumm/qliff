"""
The decoders beyond matching, exact: bp, bposd and bplsd against ldpc and on a GPU against the CPU, tesseract and
trellis against tesseract-decoder and mld, mld and tn against brute force, coherent and color against dense
oracles, the Python contraction, window decoding, and a batch against its shots one by one. Both bases.
"""

import itertools
import math
import unittest
import warnings

import numpy as np

import qliff.decoders
from qliff import Both, Circuit, Dem, _abi, _core
from qliff.codes import bacon_shor, from_stabilisers, hex_color, repetition, surface
from qliff.decoders.base import Builtin
from qliff.decoders import (
    Result,
    Window,
    bp,
    bposd,
    coherent,
    color,
    mld,
    mwpm,
    tn,
    trellis,
)
from qliff.decoders._tn import (
    MaxLikelihoodDecoder,
    Tensor,
    contract,
    parity,
    parity_nodes,
)
from qliff.decoders.coherent import _CoherentDecoder as CoherentDecoder
from qliff.decoders.color import _ColorDecoder
from qliff.decoders.window import _cut
from qliff.errors import QliffError, Unsupported
from qliff.noise import Dephase, Depolarize, Pauli
from qliff.noise.channel import AmplitudeDamping
from qliff.noise.channel import Rotation as RotationChannel

from .. import _dense as dense
from .._decoders import (
    CLIP,
    capacity,
    capacity_cases,
    corrections,
    gpu,
    ldpc_corrections,
    mod2,
    si1000,
    stim_memory,
)
from ..harness import BASES, Case, needs, slow, zoo


def sides(x) -> list:
    return list(x.items()) if isinstance(x, Both) else [(None, x)]


def predict(dec, det, n_obs):
    """A core decoder's predictions on `det`, (shots, observables)."""
    out = dec.decode(_abi.pack(det).tobytes(), len(det))

    return _abi.unpack(_abi.from_bytes(out[0], np.uint8), n_obs)


# the GPU the decoders run on (CUDA with f64, a Mac's in f32), None without one
GPU = _core.bp_gpu()


class BpTests(Case):
    def test_corrections(self):
        """On the CPU (QLIFF_GPU=cpu) every bp, bposd and bplsd prediction is its correction's observables, every bposd and bplsd correction gives back its syndrome, and bp's logits are never NaN and have its predictions' sign: code-capacity models and a surface memory (d = 3, 3 rounds, Depolarize 3e-3), both bases."""
        self.enterContext(gpu("cpu"))
        cases = [(f"{name} {basis}", dem, det) for name, basis, dem, det, _ in capacity_cases("bp")]
        batch = surface(3).memory(3).noise(Depolarize(3e-3)).sample(2000, seed=7)
        cases += [(f"surface memory {basis}", s.dem, s.detectors) for basis, s in batch.items()]
        jobs = (
            ("bp", {}),
            ("bposd", {"osd_order": 7}),
            ("bposd", {"max_iter": 2, "osd_order": 7}),
            ("bplsd", {"lsd_order": 0}),
            ("bplsd", {"max_iter": 2, "lsd_order": 0}),
            ("bplsd", {"max_iter": 2, "lsd_order": 7}),
        )
        for name, dem, det in cases:
            h, _, o = dem.check_matrix()
            for job, kw in jobs:
                with self.subTest(case=name, decoder=job, **kw):
                    fix = corrections(dem, det, **kw)
                    pred, logits = getattr(_core, job)(dem.core, **kw).decode(_abi.pack(det).tobytes(), len(det))
                    pred = _abi.unpack(_abi.from_bytes(pred, np.uint8), dem.num_observables)
                    np.testing.assert_array_equal(pred, mod2(fix, o))
                    if job != "bp":
                        self.assertTrue(
                            (mod2(fix, h) == det).all(),
                            "a correction misses its syndrome",
                        )
                        continue

                    logits = _abi.from_bytes(logits, np.float32).reshape(len(det), -1)
                    self.assertFalse(np.isnan(logits).any(), "a NaN logit")
                    sure = logits != 0
                    self.assertTrue(((logits > 0) == pred)[sure].all())

    @needs("ldpc", "scipy")
    def test_against_ldpc(self):
        """bp (product-sum and min-sum) and bposd (osd_cs order 7, max_iter 2) equal ldpc's decoders up to ties on code-capacity models, both bases: the same correction or one of equal cost on 99.9% of shots, and no other difference changes a failure. At max_iter 2 no message can saturate (|b2c| <= 4 x 3.7 < 37), so both tools sort OSD's columns alike."""
        self.enterContext(gpu("cpu"))  # ldpc's arithmetic: the GPU's tanh and ln break near-ties their own way
        jobs = (
            ("bp product-sum", {"max_iter": 0}, (False, 0)),
            ("bp min-sum", {"max_iter": 20, "min_sum": True}, (False, 20, True)),
            ("bposd", {"max_iter": 2, "osd_order": 7}, (True, 2)),
        )
        for name, basis, dem, det, obs in capacity_cases("bp"):
            _, p, o = dem.check_matrix()
            cost = np.log(1 / np.clip(p, CLIP, 1 - CLIP))
            for job, kw, args in jobs:
                with self.subTest(code=name, basis=basis, decoder=job):
                    mine, theirs = corrections(dem, det, **kw), ldpc_corrections(dem, det, *args)
                    fail = [(mod2(c, o) != obs).any(1) for c in (mine, theirs)]
                    same = (mine == theirs).all(1)
                    tie = np.isclose(mine @ cost, theirs @ cost, rtol=1e-9, atol=0.0)
                    self.assertGreaterEqual(
                        (same | tie).mean(),
                        0.999,
                        f"{int((~(same | tie)).sum())} shots differ",
                    )
                    self.assertTrue(
                        (same | tie | (fail[0] == fail[1])).all(),
                        "a non-tie difference changes a failure",
                    )

    def test_bplsd_refuses_what_bposd_refuses(self):
        """bplsd refuses what bposd refuses, with the same error, both bases: syndromes of the wrong length, a negative order."""
        for basis in BASES:
            dem = capacity(surface(3), basis, np.random.default_rng(1))
            cases = {
                "too short": lambda make: make(dem.core).decode(b"", 1),
                "a negative order": lambda make: make(dem.core, 0, -1),
            }
            for what, f in cases.items():
                with self.subTest(basis=basis, case=what):
                    errors = []
                    for make in (_core.bposd, _core.bplsd):
                        with self.assertRaises(Exception) as e:
                            f(make)
                        errors.append(type(e.exception))
                    self.assertEqual(errors[0], errors[1])
                    self.assertTrue(issubclass(errors[0], (QliffError, OverflowError)), errors[0])


class OnGpu(Case):
    @unittest.skipUnless(GPU, "no GPU")
    def test_zoo_logits(self):
        """On the GPU, bp's logits on the zoo (Depolarize 1e-3, max_iter 50) are never NaN and have its predictions' sign, both bases."""
        self.enterContext(gpu("gpu"))
        for name, exp in zoo(Depolarize(1e-3)).items():
            batch = exp.sample(300, seed=5)
            for basis, b in sides(bp(batch, max_iter=50)):
                with self.subTest(circuit=name, basis=basis):
                    if b.logits is not None:
                        self.assertFalse(np.isnan(b.logits).any(), "a NaN logit")
                        sure = b.logits != 0
                        self.assertTrue(((b.logits > 0) == b.predictions)[sure].all())

    @unittest.skipUnless(GPU, "no GPU")
    def test_gpu_is_the_cpu(self):
        """On the GPU bp, bposd and bplsd predict as on the CPU (f64 on tanh(m / 2), src/lanes.rs), both bases: the code-capacity models and rotated surface memories d = 5 (Depolarize 3e-3) and d = 11 (Depolarize 1e-3, max_iter 100 and 10), fixed seeds. CUDA's f64 (ldpc's log domain) on 99.9% of shots: the same BP, only the last bits differ, and where they break a tie of log-ratios OSD's or LSD's column order follows. A Mac's f32 on every shot: each close call is solved on the CPU."""
        cases = [(f"{name} {basis}", dem, det, 0) for name, basis, dem, det, _ in capacity_cases("gpu")]
        for d, p, shots, max_iter in (
            (5, 3e-3, 4000, 0),
            (11, 1e-3, 1000, 100),
            (11, 1e-3, 1000, 10),
        ):
            for basis, b in surface(d).memory(d).noise(Depolarize(p)).sample(shots, seed=d).items():
                cases.append((f"surface d={d} memory {basis}", b.dem, b.detectors, max_iter))
        for name, dem, det, max_iter in cases:
            for job in ("bp", "bposd", "bplsd"):
                with self.subTest(case=name, decoder=job):
                    dec = getattr(_core, job)(dem.core, max_iter=max_iter)
                    got = []
                    for m in ("cpu", "gpu"):
                        with gpu(m):
                            got.append(predict(dec, det, dem.num_observables))
                    same = (got[0] == got[1]).all(1).mean()
                    self.assertGreaterEqual(
                        same,
                        0.999 if GPU.startswith("CUDA") else 1.0,
                        f"{int(round((1 - same) * len(det)))} shots differ",
                    )

    @unittest.skipUnless(GPU, "no GPU")
    def test_concurrent_gpu_decodes_are_the_cpus(self):
        """Twelve bposd decodes at once with the GPU asked for (a fit's threads) each predict as the CPU does on 99.9% of shots, both bases (surface d = 5, Depolarize 3e-3, 20000 shots): one runs on the device at a time, the rest on the CPU. Twelve at once ran the GH200 out of memory and returned wrong predictions with no error."""
        from concurrent.futures import ThreadPoolExecutor

        for basis, b in surface(5).memory(5).noise(Depolarize(3e-3)).sample(20000, seed=5).items():
            with self.subTest(basis=basis):
                dec, k = _core.bposd(b.dem.core), b.dem.num_observables
                with gpu("cpu"):
                    want = predict(dec, b.detectors, k)
                with gpu("gpu"), ThreadPoolExecutor(12) as pool:
                    got = list(pool.map(lambda _: predict(dec, b.detectors, k), range(12)))
                for g in got:
                    same = (g == want).all(1).mean()
                    self.assertGreaterEqual(
                        same,
                        0.999,
                        f"{int(round((1 - same) * len(want)))} shots differ",
                    )


PRESET = dict(beam=20, pqlimit=1_000_000, orders=21)
UNCUT = 1 << 30


def twin(dem):
    """
    (`dem` as tesseract_decoder reads it, that decoder under qliff's preset). The library
    parses stim's text, which keeps 16 digits of a rate, so the Dem returned has those
    rates: the two searches then see the same mechanisms, in the same order, at the same
    doubles, under the same detector orders.
    """
    import stim
    from tesseract_decoder import tesseract as lib

    n = dem.num_detectors
    live = (np.diff(dem.det_ptr) + np.diff(dem.obs_ptr)) > 0
    lines = [
        f"error({p!r}) " + " ".join([f"D{d}" for d in dets] + [f"L{o}" for o in obs])
        for p, dets, obs in dem.mechanisms
        if dets or obs
    ]
    lines += [f"detector D{n - 1}", f"logical_observable L{dem.num_observables - 1}"]
    model = stim.DetectorErrorModel(str(stim.DetectorErrorModel("\n".join(lines))))
    p = dem.p.copy()
    p[live] = [inst.args_copy()[0] for inst in model if inst.type == "error"]
    coins = _abi.from_bytes(_core.tesseract_orders(PRESET["orders"]), np.uint8)
    config = lib.TesseractConfig(
        dem=model,
        det_beam=PRESET["beam"],
        beam_climbing=True,
        no_revisit_dets=True,
        merge_errors=True,
        pqlimit=PRESET["pqlimit"],
        det_orders=[list(range(n))[:: -1 if coin else 1] for coin in coins],
    )

    return dem.with_p(p), lib.TesseractDecoder(config)


def versus(case, dem, detectors):
    """
    Decode `detectors` with qliff and with tesseract_decoder on the same model: equal up
    to ties. Where the two predictions differ, the two answers must cost the same.
    Returns the rows where they differ.
    """
    same, ref = twin(dem)
    packed = _abi.pack(detectors)
    pred, _ = _core.tesseract(same.core, **PRESET).decode(packed.tobytes(), len(detectors))
    mine = _abi.unpack(_abi.from_bytes(pred, np.uint8), dem.num_observables)
    theirs = np.asarray(ref.decode_batch(detectors.astype(bool)), dtype=np.uint8)
    differ = np.flatnonzero((mine != theirs).any(axis=1))
    if len(differ):
        costs = _core.tesseract_costs(same.core, packed[differ].tobytes(), len(differ), **PRESET)
        for row, cost in zip(differ, _abi.from_bytes(costs, "f8")):
            want = ref.cost_from_errors(ref.decode_to_errors(detectors[row].astype(bool)))
            case.assertFalse(ref.low_confidence_flag, f"shot {row}: the reference has no answer")
            case.assertAlmostEqual(
                cost,
                want,
                delta=1e-9 * max(1.0, abs(want)),
                msg=f"shot {row}: the predictions differ and the two answers do not cost the same",
            )

    return differ


def search(dem, detectors, **options):
    """
    `detectors` (0/1, one shot a row) decoded on `dem` by the core tesseract, under the preset
    unless `options` say otherwise: (predictions, logits or None).
    """
    packed = _abi.pack(np.asarray(detectors, np.uint8))
    pred, logits = _core.tesseract(dem.core, **{**PRESET, **options}).decode(packed.tobytes(), len(packed))

    return (
        _abi.unpack(_abi.from_bytes(pred, np.uint8), dem.num_observables),
        (_abi.from_bytes(logits, np.float32).reshape(len(packed), -1) if logits else None),
    )


def library():
    """
    The module of tesseract_decoder that holds its trellis decoder, or None: the pip
    package of 2026-11 has `src/tesseract_trellis.cc` in its sources and not in Python.
    """
    import tesseract_decoder as lib

    for mod in [lib] + [getattr(lib, name) for name in dir(lib) if not name.startswith("_")]:
        if hasattr(mod, "TesseractTrellisDecoder"):
            return mod

    return None


class TesseractTests(Case):
    def surface(self, shots, moved=(False, True)):
        for d, p in ((3, 5e-3), (5, 3e-3)):
            for basis in BASES:
                dem, detectors, _ = stim_memory("surface", basis, d, p, shots, seed=14, decompose=False)
                for move in moved:
                    with self.subTest(d=d, basis=basis, moved=move):
                        if move:
                            dem = dem.with_p(dem.p * np.random.default_rng(14).uniform(0.5, 1.5, len(dem)))
                        differ = versus(self, dem, detectors)
                        if move:
                            self.assertEqual(
                                len(differ),
                                0,
                                f"{len(differ)} shots differ, the first: {differ[:5]}",
                            )

    @needs("stim", "tesseract_decoder")
    def test_surface(self):
        """tesseract equals tesseract-decoder up to ties on stim's surface memories (not decomposed, d = 3 and 5, 1,000 shots), and on every shot once every rate is moved a little, both bases."""
        self.surface(1_000)

    @slow
    @needs("stim", "tesseract_decoder")
    def test_surface_long(self):
        """The same up to ties on 25,000 shots."""
        self.surface(25_000, moved=(False,))

    def codes(self, shots):
        exps = zoo(Depolarize(1e-3))
        for name, n in shots.items():
            sample = exps[name].sample(n, seed=14)
            for basis in BASES:
                with self.subTest(code=name, basis=basis):
                    versus(self, sample[basis].dem, sample[basis].detectors)

    @needs("stim", "tesseract_decoder")
    def test_colour_and_qldpc(self):
        """tesseract equals tesseract-decoder up to ties on a colour code (1,000 shots) and on the [[72, 12, 6]] bivariate-bicycle code (100 shots), both bases."""
        # about one qLDPC shot in a few thousand takes a minute or more in both decoders, and no
        # pqlimit bounds it alike for both (tie order differs); these 100 have none
        self.codes({"colour": 1_000, "qldpc": 100})

    @slow
    @needs("stim", "tesseract_decoder")
    def test_qldpc_long(self):
        """The same on 1,500 shots of the bivariate-bicycle code."""
        self.codes({"qldpc": 1_500})

    def test_likelier_than_not(self):
        """A mechanism with p > 1/2 is taken as fired and searched at 1 - p: the cheapest answer and its class, hard and soft alike, and a flip no detector sees is predicted."""
        dem = Dem.from_text(
            "error(0.26) D0 D1 D2 D3 L0\nerror(0.91) D0 D1 D3\nerror(0.45) D0 D3 L0\nerror(0.05) D1 D2 L0"
        )
        shot = [[0, 0, 1, 0]]
        (hard, _), (soft, logits) = search(dem, shot), search(dem, shot, soft=True)
        self.assertEqual((hard[0, 0], soft[0, 0]), (1, 1))
        costs = [
            np.log(0.74 / 0.26) + np.log(0.09 / 0.91),
            np.log(0.09 / 0.91) + np.log(0.55 / 0.45) + np.log(0.95 / 0.05),
        ]
        self.assertAlmostEqual(float(logits[0, 0]), costs[1] - costs[0], places=5)
        cost = _abi.from_bytes(
            _core.tesseract_costs(dem.core, _abi.pack(np.array(shot, np.uint8)).tobytes(), 1, **PRESET),
            "f8",
        )
        self.assertAlmostEqual(cost[0], costs[0], places=9)

        dem = Dem.from_text("error(0.9) L0\nerror(0.1) D0")
        shots = [[0], [1]]
        (hard, _), (soft, logits) = search(dem, shots), search(dem, shots, soft=True)
        np.testing.assert_array_equal(hard, [[1], [1]])
        np.testing.assert_array_equal(soft, [[1], [1]])
        np.testing.assert_allclose(logits, np.log(9), rtol=1e-6)

    @needs("stim")
    def test_out_of_budget_is_not_certain(self):
        """With soft=True under a pqlimit the other class's search cannot finish in, the logit is what the search knows (the cheapest node it left open), never the +-60 ceiling, both bases."""

        def check(basis):
            dem, detectors, _ = stim_memory("surface", basis, 5, 1e-3, 40, seed=14, decompose=False)
            pred, logits = search(dem, detectors, soft=True, pqlimit=100)
            self.assertLess(float(np.abs(logits).max()), 60.0)
            self.assertGreater(np.count_nonzero(logits), len(logits) // 2)
            np.testing.assert_array_equal(pred, logits > 0)

        self.both(check)

    def test_a_beam_is_a_trial(self):
        """Beam climbing runs a trial per beam: a beam past 65535 (tesseract-decoder's "no beam") is refused, and 65535 decodes."""
        dem = Dem.from_text("error(0.1) D0 L0\nerror(0.1) D0 D1\nerror(0.1) D1")
        with self.assertRaises(ValueError):
            _core.tesseract(dem.core, beam=65_536)
        np.testing.assert_array_equal(search(dem, [[1, 1], [1, 0]], beam=65_535)[0], [[0], [1]])


class TrellisTests(Case):
    def test_uncut_beam_is_mld(self):
        """With a beam that never cuts, trellis's logits are mld's to 1e-6 (plus two float32 steps) on surface d = 3 x 3 rounds, and its prediction is logit > 0, both bases."""
        shots = surface(3).memory(3).noise(Depolarize(0.02)).sample(16, seed=18)
        beam, exact = trellis(shots, beam=UNCUT), mld(shots)

        def check(basis):
            got, want = beam[basis].logits, exact[basis].logits
            self.assertEqual(got.shape, want.shape)
            np.testing.assert_allclose(got, want, rtol=2.4e-7, atol=1e-6)
            np.testing.assert_array_equal(beam[basis].predictions, got > 0)

        self.both(check)

    def test_graphlike_prior_is_refused(self):
        """A decomposed model (dem.graphlike(), whose parts of one hyperedge fire together) is refused, not decoded as independent rows, both bases."""
        shots = surface(3).memory(2).noise(Depolarize(0.01)).sample(4, seed=18)

        def check(basis):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                split = shots[basis].dem.graphlike()
            self.assertGreater(
                len(split),
                len(np.unique(split.origin)),
                "no hyperedge was split: the test tests nothing",
            )
            with self.assertRaisesRegex(QliffError, "graphlike"):
                trellis(shots[basis], prior=split)

        self.both(check)

    @needs("stim", "tesseract_decoder")
    def test_library_trellis(self):
        """Logits equal tesseract-decoder's own trellis decoder's to 1e-9 at beam 1024 on stim's surface memories (not decomposed, d = 3 and 5), both bases. Skipped while the package does not expose that decoder."""
        lib = library()
        if lib is None:
            self.skipTest("tesseract_decoder does not expose its trellis decoder")

        import stim

        for d, p in ((3, 5e-3), (5, 3e-3)):
            for basis in BASES:
                with self.subTest(d=d, basis=basis):
                    circuit = stim.Circuit.generated(
                        f"surface_code:rotated_memory_{basis.lower()}",
                        distance=d,
                        rounds=d,
                        after_clifford_depolarization=p,
                        before_round_data_depolarization=p,
                        before_measure_flip_probability=p,
                        after_reset_flip_probability=p,
                    )
                    model = stim.DetectorErrorModel(str(circuit.detector_error_model().flattened()))
                    dem = Dem.from_text(str(model))
                    detectors = circuit.compile_detector_sampler(seed=18).sample(200).astype(np.uint8)
                    packed = _abi.pack(detectors).tobytes()
                    mine = _abi.from_bytes(
                        _core.trellis_logits(dem.core, packed, len(detectors), 1024),
                        "f8",
                    )
                    # names follow the C++ library; no Python binding existed to check them
                    config = lib.TesseractTrellisConfig()
                    config.dem, config.beam_width = model, 1024
                    config.ranking_mode = lib.TesseractTrellisRankingMode.FutureDetcostRanked
                    ref = lib.TesseractTrellisDecoder(config)
                    for row, z in zip(detectors, mine):
                        ref.decode_shot(np.flatnonzero(row).tolist())
                        m0, m1 = ref.total_mass_obs0, ref.total_mass_obs1
                        if ref.low_confidence_flag or m0 + m1 == 0:
                            want = 0.0
                        else:
                            want = 60.0 if m0 == 0 else (-60.0 if m1 == 0 else float(np.clip(np.log(m1 / m0), -60, 60)))
                        self.assertAlmostEqual(z, want, delta=1e-9)


FIVE = ["XZZXI", "IXZZX", "XIXZZ", "ZXIXZ"]


def brute(dem) -> np.ndarray:
    """
    P(syndrome, class) for every syndrome and class, `[syndrome, class]` (bit d of the syndrome =
    detector d, bit o of the class = observable o): every mechanism convolved into a dense
    distribution over all detector and observable bits. No contraction, no sweep.
    """
    nd, k = dem.num_detectors, dem.num_observables
    assert nd + k <= 22, f"brute force needs a small model, this one has {nd} detectors"
    dist = np.zeros(1 << (nd + k))
    dist[0] = 1.0
    idx = np.arange(len(dist))
    for p, dets, obs in dem.mechanisms:
        mask = sum(1 << d for d in dets) | sum(1 << (nd + o) for o in obs)
        dist = (1.0 - p) * dist + p * dist[idx ^ mask]

    return dist.reshape(1 << k, 1 << nd).T


def weights(dem, detectors, max_bond=None) -> np.ndarray:
    """(shots, 2^observables) class weights from Rust: exact (mld), or with `max_bond` the truncated network (tn)."""
    buf = _core.tn_weights(dem.core, _abi.pack(detectors).tobytes(), len(detectors), max_bond=max_bond)

    return _abi.from_bytes(buf, "f8", (len(detectors), 1 << dem.num_observables))


def index(bits) -> np.ndarray:
    bits = np.asarray(bits, dtype=np.int64)

    return bits @ (1 << np.arange(bits.shape[1], dtype=np.int64))


def heaviest(case, predicted, w) -> None:
    """
    Each row's predicted class is a heaviest one of its class weights `w`, up to ties (within 1e-9 of
    the row's total: two sums of the same terms in another order); a row with no weight predicts no flip.
    """
    rows, total = np.arange(len(w)), w.sum(axis=1)
    ok = np.where(total > 0, w[rows, predicted] >= w.max(axis=1) - 1e-9 * total, predicted == 0)
    case.assertTrue(
        ok.all(),
        f"rows {np.flatnonzero(~ok)[:5]} predict a lighter class than the heaviest",
    )


class MaxLikelihoodTests(Case):
    def test_brute_force(self):
        """mld's class weights equal brute-force maximum likelihood to 1e-9 on every sampled shot of surface d = 3 and the five-qubit code (2 rounds, p = 0.02), its prediction is a heaviest class and its logits the log ratio of the marginals, both bases."""
        for name, exp in (
            ("surface", surface(3).memory(2)),
            ("five-qubit", from_stabilisers(FIVE).memory(2)),
        ):
            shots = exp.noise(Depolarize(0.02)).sample(300, seed=19)
            for basis, s in shots.items():
                with self.subTest(code=name, basis=basis):
                    dem = s.dem
                    want = brute(dem)[index(s.detectors)]
                    np.testing.assert_allclose(weights(dem, s.detectors), want, rtol=1e-9, atol=0)
                    res = mld(s)
                    heaviest(self, index(res.predictions), want)
                    live = want.sum(axis=1) > 0
                    classes = np.arange(want.shape[1])
                    with np.errstate(divide="ignore"):
                        for o in range(dem.num_observables):
                            on, off = (want[:, (classes >> o & 1) == b].sum(axis=1) for b in (1, 0))
                            np.testing.assert_allclose(
                                res.logits[live, o],
                                (np.log(on) - np.log(off))[live],
                                rtol=1e-5,
                                atol=1e-5,
                            )

    def test_every_syndrome(self):
        """On a repetition code (3 qubits, 1 round, p = 0.15) mld, tn at max_bond 8, and the Python contraction exact, at max_bond 8 and under a memory budget of 4 predict a brute-force maximum-likelihood class on every possible syndrome, both bases."""
        for basis, dem in repetition(3).memory(1).noise(Depolarize(0.15)).dem().items():
            nd = dem.num_detectors
            dets = ((np.arange(1 << nd)[:, None] >> np.arange(nd)) & 1).astype(np.uint8)
            want = brute(dem)
            for name, rust in (
                ("mld", _core.mld(dem.core)),
                ("tn", _core.tn(dem.core, max_bond=8)),
            ):
                with self.subTest(basis=basis, decoder=name):
                    heaviest(self, index(predict(rust, dets, dem.num_observables)), want)
            for kwargs in ({}, {"max_bond": 8}, {"memory_budget": 4}):
                with self.subTest(basis=basis, decoder="python", **kwargs):
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore")
                        heaviest(
                            self,
                            index(MaxLikelihoodDecoder(dem, **kwargs).decode_batch(dets)),
                            want,
                        )

    @needs("qliff.decoders._tn")
    def test_matches_05(self):
        """The Rust class weights equal qliff 0.5's tensor-network contraction (qliff.decoders._tn) to 1e-9 on surface d = 3 x 2 rounds, p = 0.01, 20 sampled shots, both bases."""
        shots = surface(3).memory(2).noise(Depolarize(0.01)).sample(20, seed=19)
        for basis, s in shots.items():
            with self.subTest(basis=basis):
                dem, k = s.dem, s.dem.num_observables
                ref = MaxLikelihoodDecoder(dem)
                theirs = [
                    ref.class_weights(row).reshape((2,) * k).transpose(range(k)[::-1]).reshape(-1)
                    for row in s.detectors
                ]
                np.testing.assert_allclose(weights(dem, s.detectors), np.array(theirs), rtol=1e-9, atol=0)

    def test_long_memory_does_not_underflow(self):
        """A repetition memory of 1,000 rounds (4,004 detectors, P(syndrome) far below what float64 holds), p = 0.02, 40 shots: every shot gets a finite logit, nonzero in Z and 0 in X (there the observable is a coin), and its prediction is its sign, both bases."""
        shots = repetition(5).memory(1000).noise(Depolarize(0.02)).sample(40, seed=19)
        ml = mld(shots)
        for basis, s in shots.items():
            with self.subTest(basis=basis):
                r = ml[basis]
                self.assertTrue(np.isfinite(r.logits).all(), "a shot decoded as no explanation")
                if basis == "Z":
                    self.assertTrue((r.logits != 0).all(), "a shot decoded as no explanation")
                else:
                    self.assertLess(float(np.abs(r.logits).max()), 1e-6)
                np.testing.assert_array_equal(r.predictions[:, 0], r.logits[:, 0] > 0)

    def test_unsupported_with_its_rank(self):
        """Models too wide to hold exactly are refused when mld is built, with their peak rank in the message, while tn takes them: the colour memory (rank 26, through qliff.decoders.mld) and the [[72, 12, 6]] memory, both bases."""
        exps = zoo(Depolarize(1e-3))
        with self.assertRaisesRegex(Unsupported, "peaks at rank 26"):
            mld(exps["colour"].sample(4, seed=19))
        for basis, dem in exps["qldpc"].dem().items():
            with self.subTest(basis=basis):
                with self.assertRaisesRegex(Unsupported, "peaks at rank"):
                    _core.mld(dem.core)
                self.assertEqual(_core.tn(dem.core, max_bond=4).n_observables, dem.num_observables)

    def test_wide_bond_is_mld(self):
        """tn at its default max_bond (16) and at 64 predicts what mld does on every shot of surface d = 3 x 3 rounds (p = 1e-3) and repetition d = 3 x 2 rounds (p = 0.05), both bases. A max_bond of 0 is refused."""
        for name, exp in (
            ("surface", surface(3).memory(3).noise(Depolarize(1e-3))),
            ("repetition", repetition(3).memory(2).noise(Depolarize(0.05))),
        ):
            shots = exp.sample(400, seed=19)
            exact = mld(shots)
            for options in ({}, {"max_bond": 64}):
                got = tn(shots, **options)
                for basis in BASES:
                    with self.subTest(code=name, basis=basis, **options):
                        np.testing.assert_array_equal(got[basis].predictions, exact[basis].predictions)
        with self.assertRaises(QliffError):
            tn(shots, max_bond=0)

    def test_tn_approaches_mld(self):
        """tn's class weights close in on mld's as max_bond grows (the mean error over 300 shots never rises from bond 1 to 2 to 4 to 32), and at 32 they are mld's to 1e-6 of each shot's total and predict a heaviest class; surface d = 3 x 1 round, both bases."""
        shots = surface(3).memory(1).noise(Depolarize(0.02)).sample(300, seed=19)
        for basis, s in shots.items():
            with self.subTest(basis=basis):
                exact = weights(s.dem, s.detectors)
                total = exact.sum(axis=1)
                errs = [
                    float(np.mean(np.abs(weights(s.dem, s.detectors, b) - exact).max(axis=1) / total))
                    for b in (1, 2, 4, 32)
                ]
                self.assertTrue(
                    all(b <= a + 1e-12 for a, b in zip(errs, errs[1:])),
                    f"error rises with the bond: {errs}",
                )
                self.assertLess(errs[-1], 1e-6, f"bond 32 is not exact: {errs}")
                heaviest(self, index(tn(s, max_bond=32).predictions), exact)

    def test_runs_at_distance_five(self):
        """tn at max_bond 8 decodes surface d = 5 x 2 rounds, 100 shots: a prediction and a logit (never NaN) per shot, and the prediction mld's (exact here, peak rank 14) on at least 99 of them, both bases."""
        shots = surface(5).memory(2).noise(Depolarize(0.005)).sample(100, seed=19)
        res, exact = tn(shots, max_bond=8), mld(shots)
        for basis, s in shots.items():
            with self.subTest(basis=basis):
                r = res[basis]
                self.assertEqual(r.predictions.shape, s.observables.shape)
                self.assertEqual(r.logits.shape, s.observables.shape)
                self.assertFalse(np.isnan(r.logits).any())
                self.assertGreaterEqual(
                    int((r.predictions == exact[basis].predictions).all(axis=1).sum()),
                    99,
                )


# per decoder: (options, shots) on each zoo member, "*" for the rest; None leaves a member out.
# The qLDPC memory gets a search budget: at its pqlimit one tesseract shot in a few thousand takes a minute.
ZOO = {
    "bp": {"*": ({"max_iter": 50}, 300)},
    "tesseract": {
        "*": ({"soft": True}, 24),
        "qldpc": ({"soft": True, "pqlimit": 1_000}, 24),
    },
    "trellis": {"*": ({"beam": 64}, 50), "qldpc": ({"beam": 64}, 4)},
    "mld": {"*": ({}, 200), "colour": None, "qldpc": None},
    "tn": {"*": ({}, 200), "colour": ({"max_bond": 4}, 20), "qldpc": None},
}


def scaled(dem, factor):
    return dem.with_p(np.clip(np.array([m[0] for m in dem.mechanisms]) * factor, 0.0, 0.5))


class ThroughTheApi(Case):
    def test_zoo_soft_output(self):
        """bp, tesseract (soft), trellis, mld and tn on the zoo give the same answer twice and no flip on a shot with no detection event, both bases. The prediction is logit > 0 (bp where its logit is not 0, mld and tn with one observable), and tesseract's and trellis's logits stay within +-60."""
        exps = zoo(Depolarize(1e-3))
        for dname, budget in ZOO.items():
            decoder = getattr(qliff.decoders, dname)
            for name, exp in exps.items():
                setting = budget.get(name, budget["*"])
                if setting is None:
                    continue
                options, n = setting
                shots = exp.sample(n, seed=19)
                out, again = decoder(shots, **options), decoder(shots, **options)
                for (basis, s), (_, r), (_, a) in zip(sides(shots), sides(out), sides(again)):
                    with self.subTest(decoder=dname, circuit=name, basis=basis):
                        k = s.observables.shape[1]
                        self.assertEqual(r.predictions.shape, s.observables.shape)
                        np.testing.assert_array_equal(r.predictions, a.predictions)
                        self.assertFalse(
                            r.predictions[~s.detectors.any(axis=1)].any(),
                            "a flip on a shot with no detection event",
                        )
                        if not k:
                            self.assertIsNone(r.logits)
                            continue

                        self.assertEqual(r.logits.shape, s.observables.shape)
                        np.testing.assert_array_equal(r.logits, a.logits)
                        self.assertFalse(np.isnan(r.logits).any(), "a NaN logit")
                        if dname in ("tesseract", "trellis"):
                            self.assertLessEqual(float(np.abs(r.logits).max(initial=0.0)), 60.0)
                        if dname in ("mld", "tn") and k > 1:
                            continue

                        sure = r.logits != 0 if dname == "bp" else np.ones_like(r.logits, bool)
                        np.testing.assert_array_equal(r.predictions[sure], (r.logits > 0)[sure])

    def test_batch_is_shot_by_shot(self):
        """A shot's answer does not depend on its batch, both bases: bposd (which decodes each distinct syndrome once) on 120 shots of surface d = 3 x 3 rounds, and trellis (buffers reused, chunks on many cores) on 600 shots of repetition d = 5 x 3 rounds, equal their first shots decoded one at a time."""
        cases = (
            (bposd, {}, surface(3).memory(3), 120, 120),
            (trellis, {"beam": 4}, repetition(5).memory(3), 600, 100),
        )
        for decoder, options, exp, n, alone in cases:
            shots = exp.noise(Depolarize(0.02)).sample(n, seed=3)
            for basis in BASES:
                with self.subTest(decoder=decoder.name, basis=basis), warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    s = shots[basis]
                    whole = decoder(s, **options)
                    one = [decoder(s[i : i + 1], **options) for i in range(alone)]
                    np.testing.assert_array_equal(
                        whole.predictions[:alone],
                        np.vstack([r.predictions for r in one]),
                    )
                    if whole.logits is not None:
                        np.testing.assert_array_equal(whole.logits[:alone], np.vstack([r.logits for r in one]))

    def test_one_decoder_across_maps(self):
        """One decoder object given the maps of two rates in turn decodes each like a fresh one (its cache keeps no stale map), and refuses a map of a different code, both bases."""

        def check(basis):
            shots = surface(3).memory(3, basis).noise(Depolarize(0.02)).sample(120, seed=3)
            dem = shots.dem
            reused = Builtin("bposd")
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                for factor in (0.5, 1.5, 0.5):
                    prior = scaled(dem, factor)
                    np.testing.assert_array_equal(
                        reused(shots, prior=prior).predictions,
                        Builtin("bposd")(shots, prior=prior).predictions,
                    )
                other = surface(5).memory(3, basis).noise(Depolarize(0.02)).dem()
                with self.assertRaises(ValueError, msg="a different code's map must be refused"):
                    reused(shots, prior=other)

        self.both(check)


_GATE1 = {"H": dense.H, "X": dense.X, "Z": dense.Z}


def _lift(u, q, n):
    out = np.eye(1, dtype=complex)
    for i in range(n):
        out = np.kron(out, u if i == q else dense.I)

    return out


def _lift_cx(a, t, n):
    m = np.zeros((1 << n, 1 << n), dtype=complex)
    for b in range(1 << n):
        ca = (b >> (n - 1 - a)) & 1
        m[b ^ ((1 << (n - 1 - t)) * ca), b] = 1.0

    return m


def _kraus(channel):
    if isinstance(channel, RotationChannel):
        return [{"X": dense.rx, "Y": dense.ry, "Z": dense.rz}[channel.axis](channel.theta)]
    p = channel.tau
    k1 = np.zeros((2, 2), dtype=complex)
    k1[0, 1] = np.sqrt(p)

    return [np.diag([1.0, np.sqrt(1.0 - p)]).astype(complex), k1]


def dense_records(circuit, noiseless=False) -> dict:
    n = circuit.num_qubits
    rho = np.zeros((1 << n, 1 << n), dtype=complex)
    rho[0, 0] = 1.0
    branches = [((), rho)]
    for name, targets, arg in circuit.instructions:
        steps = []
        if name in _GATE1:
            steps = [[_lift(_GATE1[name], q, n)] for q in targets]
        elif name == "CX":
            steps = [[_lift_cx(a, t, n)] for a, t in zip(targets[::2], targets[1::2])]
        elif name not in ("M", "R", "MR") and not noiseless:
            steps = [[_lift(k, q, n) for k in _kraus(arg)] for q in targets]
        for ks in steps:
            branches = [(r, sum(k @ x @ k.conj().T for k in ks)) for r, x in branches]
        for q in targets if name == "M" else ():
            p = [_lift(np.diag(d).astype(complex), q, n) for d in ([1.0, 0.0], [0.0, 1.0])]
            out = []
            for r, x in branches:
                for bit in (0, 1):
                    part = p[bit] @ x @ p[bit]
                    if abs(np.trace(part).real) > 1e-14:
                        out.append((r + (bit,), part))
            branches = out
    probs: dict = {}
    for r, x in branches:
        probs[r] = probs.get(r, 0.0) + float(np.trace(x).real)

    return probs


def parities(circuit, record) -> tuple:
    groups = [*circuit.detectors, *(recs for _idx, recs in circuit.observables)]

    return tuple(sum(record[i] for i in recs) % 2 for recs in groups)


# numpy 2.2 on Accelerate raises spurious divide / overflow flags in complex matmul (unitaries
# on a trace-1 state: nothing here is near a limit); the 1e-9 comparison is the guard
@np.errstate(all="ignore")
def posterior_gap(decoder, circuit):
    """(largest class-weight error against the dense posterior, live syndromes whose argmax is not a MAP class)."""
    (ref,) = {parities(circuit, r) for r, w in dense_records(circuit, noiseless=True).items() if w > 1e-12}
    truth: dict = {}
    for record, w in dense_records(circuit).items():
        flips = tuple(a ^ b for a, b in zip(parities(circuit, record), ref))
        sig, lam = flips[: decoder.num_detectors], flips[decoder.num_detectors :]
        truth.setdefault(sig, {})
        truth[sig][lam] = truth[sig].get(lam, 0.0) + w
    classes = list(itertools.product((0, 1), repeat=decoder.num_observables))
    worst, wrong = 0.0, 0
    for sig in itertools.product((0, 1), repeat=decoder.num_detectors):
        weights = decoder.class_weights(np.array(sig))
        want = truth.get(sig, {})
        worst = max(worst, *(abs(want.get(lam, 0.0) - w) for lam, w in zip(classes, weights)))
        pred = classes[int(np.argmax(weights))]
        if want and want.get(pred, 0.0) < max(want.values()) - 1e-9:
            wrong += 1

    return worst, wrong


def _checks(c, basis):
    if basis == "Z":
        c.CX(0, 3).CX(1, 3).CX(1, 4).CX(2, 4).M(3, 4)
    else:
        c.H(3, 4).CX(3, 0).CX(3, 1).CX(4, 1).CX(4, 2).H(3, 4).M(3, 4).H(0, 1, 2)
    c.M(0, 1, 2)

    return c


def repetition_memory(basis, theta, declare=True) -> Circuit:
    """
    A 3-qubit repetition memory with one round of checks, written by hand, with a coherent rotation
    on every data qubit about the axis that flips it. Z: the bit-flip code; X: its Hadamard dual (the
    phase-flip code). `declare=False` leaves the final data comparisons undeclared (hidden checks).
    """
    c = Circuit(5)
    if basis == "X":
        c.H(0, 1, 2)
    for q in range(3):
        c.channel(RotationChannel("X" if basis == "Z" else "Z", theta), q)
    _checks(c, basis).detector(0).detector(1)
    if declare:
        c.detector(0, 2, 3).detector(1, 3, 4)
    c.observable(0, 2)

    return c


def damped_memory(basis, p, flipped=False) -> Circuit:
    """
    The same memory with amplitude damping on every data qubit first, every check declared.
    `flipped` starts the logical qubit in |1> (|-> in the X memory).
    """
    c = Circuit(5)
    if basis == "X":
        c.H(0, 1, 2)
    if flipped:
        (c.X if basis == "Z" else c.Z)(0, 1, 2)
    for q in range(3):
        c.channel(AmplitudeDamping(p), q)
    _checks(c, basis).detector(0).detector(1).detector(0, 2, 3).detector(1, 3, 4)
    c.observable(0, 2)

    return c


def build(circuit, **options) -> CoherentDecoder:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return CoherentDecoder(circuit, **options)


def every_syndrome(circuit) -> np.ndarray:
    return np.array(list(itertools.product((0, 1), repeat=len(circuit.detectors))), dtype=np.uint8)


def decode_all(decoder, syndromes) -> np.ndarray:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return decoder.decode_batch(syndromes)


def trivial(shots) -> float:
    return float(shots.weights[shots.observables.any(axis=1)].sum())


class CoherentTests(Case):
    def test_posterior_matches_dense_oracle(self):
        """coherent's class weights match a dense density-matrix posterior to 1e-9 and its argmax is a MAP class, both bases: a rotation with every check declared (amplitude mode) and with the final checks undeclared (raw mode), and amplitude damping from |0> and from |1> (raw mode)."""

        def check(basis):
            cases = [
                (
                    f"rotation {theta} declared {declare}",
                    repetition_memory(basis, theta, declare),
                    "amp" if declare else "raw",
                )
                for declare in (True, False)
                for theta in (0.3, 0.9)
            ]
            cases += [
                (
                    f"damping {p} flipped {flipped}",
                    damped_memory(basis, p, flipped),
                    "raw",
                )
                for flipped in (False, True)
                for p in (0.2, 0.6)
            ]
            for label, circuit, mode in cases:
                decoder = build(circuit)
                worst, wrong = posterior_gap(decoder, circuit)
                self.assertEqual((decoder.mode, decoder.exactness), (mode, "exact"), label)
                self.assertLess(worst, 1e-9, f"posterior off by {worst:.2e} at {label}")
                self.assertEqual(wrong, 0, f"{wrong} syndromes mis-decoded at {label}")

        self.both(check)

    def test_damped_subsystem_code_sweeps_small(self):
        """Damping between two gauge rounds of Bacon-Shor: the uncapped decoder's class weights equal the doubled network's at d = 2, and at d = 3 its sweep holds 2^5 weights where the doubled network peaks at 2^22, both bases."""

        def damped(d, basis):
            c, ticks = bacon_shor(d).memory(2, basis=basis), 0
            out = Circuit(c.num_qubits)
            for name, targets, arg in c.instructions:
                ticks += name == "TICK"
                if name == "TICK" and ticks == 2:
                    out.AMPLITUDE_DAMP(list(range(d * d)), 0.3)
                out.append(name, targets, arg)
            for recs in c.detectors:
                out.detector(*recs)
            for i, recs in c.observables:
                out.observable(i, *recs)
            return out

        def check(basis):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                circuit = damped(2, basis)
                new, doubled = CoherentDecoder(circuit), CoherentDecoder(circuit, max_bond=2**30)
                self.assertEqual((new.mode, doubled.mode), ("raw", "chi"))
                for row in circuit.sample(50, seed=2).detectors:
                    np.testing.assert_allclose(
                        new.class_weights(row),
                        doubled.class_weights(row),
                        rtol=0,
                        atol=1e-12,
                    )
                self.assertLessEqual(CoherentDecoder(damped(3, basis))._sweep.peak, 5)

        self.both(check)

    def test_warns_outside_its_exact_regime(self):
        """A rotation whose Z part is read on a random record builds approximate and warns; a rotation that is only an X flip, and damping on a repetition memory in either basis, build exact and silent."""
        cases = {}
        for axis in "XYZ":
            c = Circuit(1).H(0).channel(RotationChannel(axis, 0.4), 0).M(0)
            c.observable(0, 0)
            cases[f"rotation {axis}"] = (c, axis == "X")
        for basis in BASES:
            cases[f"damping {basis}"] = (damped_memory(basis, 0.3), True)
        for label, (circuit, exact) in cases.items():
            with self.subTest(circuit=label):
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always")
                    decoder = CoherentDecoder(circuit)
                loud = any("APPROXIMATE" in str(w.message) for w in caught)
                self.assertEqual(decoder.exactness, "exact" if exact else "approximate")
                self.assertEqual(loud, not exact)

    def test_zero_rate_sources_are_scalars(self):
        """A noise site that cannot fire costs no legs: at rate 0 every source tensor is a scalar, both bases."""

        def check(basis):
            circuit = surface(3).memory(2, basis=basis).noise(Depolarize(0.0))
            decoder = build(circuit)
            self.assertEqual(sum(len(t.legs) for t in decoder._sources), 0)
            self.assertEqual(decoder.num_detectors, len(circuit.detectors))

        self.both(check)

    def test_matches_mld_on_pauli(self):
        """On Pauli noise with one branch per site the circuit-level decoder's class weights equal exact maximum likelihood over the detector error model on sampled syndromes, both bases. (Under `Depolarize` they differ at O(p), as they should: the network keeps a site's branches disjoint, the map prices its mechanisms as independent, I32.)"""
        exp = surface(2).memory(1).noise(Dephase(0.05) + Pauli(x=0.05).idle() + Pauli(x=0.03).at("measure"))
        for basis in BASES:
            with self.subTest(basis=basis):
                circuit = exp[basis]
                shots = circuit.sample(30, seed=11)
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    both = CoherentDecoder(circuit)
                    exact = MaxLikelihoodDecoder(circuit.dem())
                self.assertEqual(both.mode, "diag")
                for row in shots.detectors:
                    np.testing.assert_allclose(
                        both.class_weights(row),
                        exact.class_weights(row),
                        rtol=1e-6,
                        atol=1e-12,
                    )

    def test_results_and_logits(self):
        """`coherent` on a Both gives a Result per basis with predictions, logits whose sign is the prediction, and fails that sum the signed weights of the shots it gets wrong; an option it does not have is refused."""
        shots = Both({b: repetition_memory(b, 0.8).sample(400, seed=3) for b in BASES})
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            out = coherent(shots)
        self.assertEqual(list(out), list(BASES))
        for basis, res in out.items():
            with self.subTest(basis=basis):
                self.assertIsInstance(res, Result)
                self.assertEqual(res.predictions.shape, (400, 1))
                self.assertEqual(res.logits.shape, (400, 1))
                sure = res.logits[:, 0] != 0
                self.assertTrue(np.array_equal(res.predictions[sure, 0], res.logits[sure, 0] > 0))
                self.assertTrue(shots[basis].weighted)
                self.assertEqual(res.fails, float(shots[basis].weights[res.wrong].sum()))
                self.assertEqual(res.rate, res.fails / 400)
        with self.assertRaises(TypeError):
            coherent(shots, beam=4)

    def test_unexplained_syndrome_warns_once(self):
        """A syndrome no fault can make is scored as no flip, and warned once per call with the count, both bases."""

        def check(basis):
            circuit = repetition_memory(basis, 0.3)
            shots = circuit.sample(10, seed=1)
            shots._unpacked["detectors"] = np.array([[0, 0, 1, 0]] * 10, dtype=np.uint8)
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                out = coherent(shots)
            msgs = [str(w.message) for w in caught if "could not explain" in str(w.message)]
            self.assertEqual(len(msgs), 1)
            self.assertIn("10 of 10", msgs[0])
            self.assertFalse(out.predictions.any())

        self.both(check)

    def test_damping_no_flip_weight(self):
        """A damping site's weight on flipping nothing declared is the chance it does nothing visible: 1 on a Z memory started in |0>, 1 - p started in |1>. (The X memory's sources weigh differently by basis, which the posterior test covers.)"""
        for p in (0.2, 0.5):
            for flipped, want in ((False, 1.0), (True, 1.0 - p)):
                with self.subTest(p=p, flipped=flipped):
                    decoder = build(damped_memory("Z", p, flipped))
                    self.assertEqual(
                        decoder.mode,
                        "raw",
                        "damping decodes its chi network rewritten (raw)",
                    )
                    for tensor in decoder._sources:
                        self.assertAlmostEqual(
                            float(np.real(tensor.data[(0,) * tensor.data.ndim])),
                            want,
                            places=12,
                        )

    def test_knobs(self):
        """A wide bond cap on damping and a memory budget on Pauli noise decode every syndrome like the uncapped decoder, and coherent(shots, max_bond=..., memory_budget=...) predicts as coherent(shots), both bases."""

        def check(basis):
            cases = (
                (damped_memory(basis, 0.45), {"max_bond": 32}),
                (
                    repetition(3).memory(2, basis).noise(Depolarize(0.15).at("measure")),
                    {"memory_budget": 1 << 3},
                ),
            )
            for circuit, kwargs in cases:
                every = every_syndrome(circuit)
                np.testing.assert_array_equal(
                    decode_all(build(circuit, **kwargs), every),
                    decode_all(build(circuit), every),
                    str(kwargs),
                )
            shots = damped_memory(basis, 0.45).sample(300, seed=2)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                plain = coherent(shots).predictions
                for kwargs in ({"max_bond": 32}, {"memory_budget": 1 << 3}):
                    np.testing.assert_array_equal(coherent(shots, **kwargs).predictions, plain, str(kwargs))

        self.both(check)


class ColorTests(Case):
    def test_takes_a_prior(self):
        """`color(shots, prior=dem)` decodes with that map: a map where nothing can fire explains no syndrome, both bases. An option it does not have is refused."""

        def check(basis):
            circuit = hex_color(3).memory(2, basis=basis).noise(Depolarize(0.001))
            shots = circuit.sample(300, seed=2)
            dem = circuit.dem()
            same = color(shots, prior=dem)
            self.assertTrue(same.predictions.any())
            self.assertTrue(np.array_equal(same.predictions, color(shots).predictions))
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                dead = color(shots, prior=dem.with_p(np.zeros(len(dem))))
            self.assertFalse(dead.predictions.any())
            with self.assertRaises(TypeError):
                color(shots, beam=4)

        self.both(check)

    def test_is_minimum_weight(self):
        """On a small hyperedge map `color` predicts the observables of a cheapest fault set on every syndrome (brute force over all 2^M sets, up to ties), with its lookup table and with search alone. A syndrome no set explains (outside the span, or on a detector nothing touches) is scored as no flip and counted unresolved."""
        dem = Dem.from_text(
            "error(0.1) D0 D1 D2\nerror(0.05) D1 D3 D4 L0\nerror(0.2) D2\nerror(0.03) D0 L1\n"
            "error(0.08) D0 D3 D4 L0\nerror(0.12) D1 D2 L1\nerror(0.07) D3 D4 L1\nerror(0.01) L0\n"
            "error(0.04) D0 D2 D3 D4\ndetector D5\n"
        )
        cost = dem.weights()
        best: dict = {}
        for on in itertools.product((0, 1), repeat=len(dem)):
            dets, obs, c = set(), set(), 0.0
            for bit, (_p, d, o), w in zip(on, dem.mechanisms, cost):
                if bit:
                    dets ^= set(d)
                    obs ^= set(o)
                    c += w
            sig = tuple(int(i in dets) for i in range(dem.num_detectors))
            lam = tuple(int(i in obs) for i in range(dem.num_observables))
            low, lams = best.get(sig, (math.inf, set()))
            if c < low - 1e-9:
                best[sig] = (c, {lam})
            elif c < low + 1e-9:
                lams.add(lam)
        syndromes = np.array(list(itertools.product((0, 1), repeat=dem.num_detectors)), dtype=np.uint8)
        dead = [s for s in map(tuple, syndromes.tolist()) if s not in best]
        self.assertGreater(len(dead), 0)
        for table in (True, False):
            with self.subTest(table=table):
                decoder = _ColorDecoder(dem)
                if not table:
                    decoder.table = decoder._build_table(0)
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always")
                    preds = decoder.decode_batch(syndromes)
                self.assertEqual(decoder.unresolved, len(dead))
                self.assertTrue(any(f"{len(dead)} of {len(syndromes)}" in str(w.message) for w in caught))
                for sig, pred in zip(map(tuple, syndromes.tolist()), map(tuple, preds.tolist())):
                    want = best[sig][1] if sig in best else {(0,) * dem.num_observables}
                    self.assertIn(pred, want, f"syndrome {sig}")


def busiest(circuit, shots=40, seed=6):
    decoder = MaxLikelihoodDecoder(circuit.dem())
    syndrome = max(circuit.sample(shots, seed=seed).detectors, key=lambda row: int(row.sum()))

    return decoder._static + decoder._detector_tensors(syndrome), decoder._open


class ContractionTests(Case):
    def test_contract_matches_einsum(self):
        """Contracting a small star network agrees with a direct numpy einsum."""
        rng = np.random.default_rng(7)
        a, b, c = rng.random((2, 2, 2)), rng.random((2, 2)), rng.random((2, 2))
        got = contract(
            [Tensor(a, ("x", "y", "z")), Tensor(b, ("y", "p")), Tensor(c, ("z", "q"))],
            ["x", "p", "q"],
        ).data
        np.testing.assert_allclose(got, np.einsum("xyz,yp,zq->xpq", a, b, c))

    def test_parity_matches_oracle(self):
        """The dense XOR node and, past 8 legs, the chained factorisation both equal an independent XOR table at either target."""
        for degree in (3, 9, 12):
            for target in (0, 1):
                with self.subTest(degree=degree, target=target):
                    want = np.fromfunction(lambda *i, t=target: sum(i) % 2 == t, (2,) * degree, dtype=int)
                    legs = tuple(("leg", i) for i in range(degree))
                    nodes = parity_nodes(legs, target)
                    self.assertTrue(np.array_equal(parity(degree, target), want))
                    self.assertEqual(len(nodes) > 1, degree > 8)
                    np.testing.assert_allclose(contract(nodes, list(legs)).data, want)

    def test_truncation_and_slicing(self):
        """A bond cap covering the cut and slicing a shared leg leave a random network's contraction exact, while chi = 1 below the cut's rank changes it."""
        rng = np.random.default_rng(13)
        a = Tensor(rng.random((2, 2, 2, 2)), ("p", "x", "y", "z"))
        b = Tensor(rng.random((2, 2, 2, 2)), ("x", "y", "z", "q"))
        exact = contract([a, b], ["p", "q"]).data
        c = Tensor(rng.random((2, 2, 4)), ("a1", "a2", "s"))
        d = Tensor(rng.random((4, 2, 2)), ("s", "b1", "b2"))
        legs = ["a1", "a2", "b1", "b2"]
        full, cut = contract([c, d], legs).data, contract([c, d], legs, max_bond=1).data
        np.testing.assert_allclose(contract([a, b], ["p", "q"], max_bond=8).data, exact)
        np.testing.assert_allclose(contract([a, b], ["p", "q"], slice_legs={"x"}).data, exact)
        self.assertGreater(np.linalg.norm(full - cut) / np.linalg.norm(full), 0.01)

    def test_bond_cap(self):
        """On a depolarised surface-code network chi = 1 changes the class weights and reports dropped weight, while chi = 64 restores the exact contraction and drops nothing, both bases."""

        def run(basis):
            tensors, legs = busiest(surface(2).memory(1)[basis].noise(Depolarize(0.06)))
            exact = contract(tensors, legs).data
            tight, wide = {}, {}
            cut = contract(tensors, legs, max_bond=1, stats=tight).data
            full = contract(tensors, legs, max_bond=64, stats=wide).data
            norm = np.linalg.norm(exact)
            self.assertGreater(np.linalg.norm(exact - cut) / norm, 1e-3)
            self.assertGreater(tight["truncation_drop"], 0.0)
            self.assertLess(np.linalg.norm(exact - full) / norm, 1e-9)
            self.assertLess(wide["truncation_drop"], 1e-9)

        self.both(run)

    def test_memory_budget_bounds_the_peak(self):
        """A budget below the exact peak slices, and the largest intermediate then fits the budget, which a bond cap alone does not promise; the sliced contraction is the exact one, both bases."""

        def run(basis):
            tensors, legs = busiest(surface(2).memory(1)[basis].noise(Depolarize(0.06)))
            exact_stats, sliced = {}, {}
            exact = contract(tensors, legs, stats=exact_stats).data
            budget = max(4, exact_stats["peak_size"] // 4)
            got = contract(tensors, legs, memory_budget=budget, stats=sliced).data
            self.assertGreater(sliced["slices"], 1)
            self.assertLessEqual(sliced["peak_size"], budget)
            self.assertLess(sliced["peak_size"], exact_stats["peak_size"])
            np.testing.assert_allclose(got, exact, rtol=1e-9, atol=1e-12)

        self.both(run)

    def test_truncation_drop_is_no_bound(self):
        """`truncation_drop` is a diagnostic, not a bound on the error: on a damped repetition memory (coherent decoder, doubled network) a bond cap of 1 moves the class weights by more than the weight it reports dropping, for some syndrome. The Z memory's network has one live syndrome and no branching to cut, so only X can show it."""
        seen = {}
        for basis in BASES:
            decoder = build(damped_memory(basis, 0.3), max_bond=2**30)
            seen[basis] = []
            for syndrome in itertools.product((0, 1), repeat=decoder.num_detectors):
                tensors = decoder._static + decoder._detector_tensors(np.array(syndrome, dtype=np.uint8))
                exact = contract(tensors, decoder._open).data
                norm = np.linalg.norm(exact)
                if norm < 1e-12:
                    continue
                stats = {}
                approx = contract(tensors, decoder._open, max_bond=1, stats=stats).data
                seen[basis].append(float(np.linalg.norm(approx - exact) / norm) - stats["truncation_drop"])
        self.assertGreater(
            max(seen["X"]),
            1e-9,
            "no syndrome moved the weights by more than the reported drop",
        )

    def test_ml_class_weights_match_brute_force(self):
        """`MaxLikelihoodDecoder`'s class weights equal the sum over all 2^M fault configurations on a fixed model, every syndrome on one decoder (the merge order found on the first syndrome is replayed on the rest)."""
        dem = Dem.from_text(
            "error(0.1) D0 D1\nerror(0.2) D1 D2 L0\nerror(0.05) D0 L0\nerror(0.3) D2\nerror(0.15) D0 D2 L1\n"
        )
        decoder = MaxLikelihoodDecoder(dem)
        self.assertEqual(decoder._path, [])
        k = dem.num_observables
        for sig in itertools.product((0, 1), repeat=dem.num_detectors):
            want = np.zeros(2**k)
            for bits in itertools.product((0, 1), repeat=len(dem)):
                dets, obs, prob = set(), set(), 1.0
                for on, (p, d, o) in zip(bits, dem.mechanisms):
                    prob *= p if on else 1.0 - p
                    if on:
                        dets ^= set(d)
                        obs ^= set(o)
                if all((i in dets) == bool(s) for i, s in enumerate(sig)):
                    want[sum(1 << (k - 1 - o) for o in obs)] += prob
            np.testing.assert_allclose(decoder.class_weights(np.array(sig)), want, rtol=1e-12, atol=1e-15)
            self.assertTrue(decoder._path)


def projected(dem, keep):
    """The whole run's map on the detectors `keep` (a mask) alone, rows not merged."""
    on = keep[dem.det]
    row = np.repeat(np.arange(len(dem)), np.diff(dem.det_ptr))
    ptr = np.concatenate([[0], np.cumsum(np.bincount(row[on], minlength=len(dem)))])
    loc = np.cumsum(keep) - 1

    return Dem(
        int(keep.sum()),
        dem.num_observables,
        dem.p,
        ptr,
        loc[dem.det[on]],
        dem.obs_ptr,
        dem.obs,
    )


class WindowTests(Case):
    def test_maps_are_the_whole_runs_cut(self):
        """Every window's map, cut from its own slice of the circuit (the observables read at the slice's end), is the whole run's map cut the same way: the same rows, observables and later detectors the kept part flips, at the same rates to first order (under 1e-3 relative). Surface d=3 and repetition d=5, 8 rounds, ticks, keep = 3, 1 and 4, 2, both bases."""
        for name, code in (("surface", surface(3)), ("repetition", repetition(5))):
            for basis in BASES:
                circuit = code.memory(8, basis=basis).noise(si1000(0.002))
                whole = circuit.dem()
                for w, c in ((3, 1), (4, 2)):
                    with self.subTest(code=name, basis=basis, w=w, c=c):
                        win = Window(bp, w, c)
                        plan, t, n = win._plan(circuit), 0, 0
                        while True:
                            got, _at = plan.window(win, t)
                            b = plan.S if got.last else min(plan.S, max(t + w, t + c + plan.reach))
                            keep = plan.tau < b
                            want = _cut(
                                projected(whole, keep),
                                plan.tau[keep] - t,
                                w,
                                c,
                                got.last,
                                plan.k,
                            ).dem
                            g, x = got.dem.mechanisms, want.mechanisms
                            self.assertEqual(
                                [m[1:] for m in g],
                                [m[1:] for m in x],
                                f"window at tick {t}",
                            )
                            np.testing.assert_allclose([m[0] for m in g], [m[0] for m in x], rtol=1e-3)
                            n += len(g)
                            if got.last:
                                break
                            t += c
                        self.assertGreater(n, 0)

    def test_one_window_is_the_whole_run(self):
        """A window as long as the run decodes as its decoder does on the whole run, shot for shot (one window: the whole map, all of it kept): repetition d=5 and surface d=3, 6 rounds, both bases. coherent, which decodes amplitudes and no map, is refused, and `keep` defaults to half the ticks."""
        for code in (repetition(5), surface(3)):
            for basis in BASES:
                with self.subTest(code=code, basis=basis):
                    shots = code.memory(6, basis=basis).noise(si1000(0.01)).sample(2000, seed=1)
                    np.testing.assert_array_equal(
                        Window(mwpm, 100, 100)(shots).predictions,
                        mwpm(shots).predictions,
                    )
        with self.assertRaises(Unsupported):
            Window(coherent, 4, 2)
        self.assertEqual(Window(mwpm, 6).keep, 3)

    def test_stream_is_the_batch_slice_by_slice(self):
        """Fed the detection events in uneven slices, a stream commits slices before the last event is in, and the XOR of its committed slices is the batch answer: surface d=3, 12 rounds, ticks, keep = 4, 2, both bases."""
        rng = np.random.default_rng(7)
        for basis in BASES:
            with self.subTest(basis=basis):
                circuit = surface(3).memory(12, basis=basis).noise(si1000(0.003))
                shots = circuit.sample(500, seed=3)
                win = Window(mwpm, 4, 2)
                det = shots.detectors
                s, out, early = (
                    win.stream(circuit, len(shots)),
                    np.zeros_like(shots.observables),
                    False,
                )
                cuts = np.unique(np.concatenate([[0, det.shape[1]], rng.integers(0, det.shape[1], 9)]))
                for lo, hi in zip(cuts[:-1], cuts[1:]):
                    got = s.feed(det[:, lo:hi])
                    early |= bool(got) and hi < det.shape[1]
                    for _t0, _t1, flips in got:
                        out ^= flips
                self.assertTrue(early and s.done)
                np.testing.assert_array_equal(out, win(shots).predictions)
