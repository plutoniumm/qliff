"""
Whole-device runs: one surface memory with
every noise piece on at once, both bases, where the frame sampler (its struck shots replayed) and the
per-shot sampler agree, the leaky split agrees with every shot, the map's signatures are the
samples' detectors shot by shot and its rates the sampled ones at first order, a compile at
other rates reuses the structure, and every pair of pieces compiles and samples or is refused by
name; a gate that fails under T1 as a reset, its shots replayed bit for bit; two `Level`s on
one leak rate.
"""

import itertools
import math
import re

import numpy as np

from qliff import Circuit, Shots, _abi, _core, _lower, _sample
from qliff._seed import derive
from qliff._util import intp
from qliff.codes import surface
from qliff.dem import Dem
from qliff.errors import Unsupported
from qliff.noise import AD, Depolarize, Leakage, Level, Off, Readout, Reset
from qliff.shots import Truth
from qliff.truth import mechanisms

from .._kit import pairs as _pairs
from .._kit import pieces
from .._samplers import EXP, device, quiet, xor
from ..harness import BASES, Case

N = 40_000


def _truth(raw: dict, shots: int, prog) -> Truth:
    return Truth._from_raw(raw["truth"], shots, prog.n_marks, prog.n_qubits, prog.n_chains)


def _struck(t: Truth, off: np.ndarray) -> np.ndarray:
    return np.unique(np.repeat(np.arange(len(t.fault_ptr) - 1), intp(np.diff(t.fault_ptr)))[off[t.faults[:, 0]]])


def _flips(t: Truth, records: int) -> np.ndarray:
    out = np.zeros((len(t.fault_ptr) - 1, records), np.uint8)
    out[t.flips[:, 0].astype(np.int64), t.flips[:, 1].astype(np.int64)] = 1

    return out


def _lost(t: Truth) -> np.ndarray:
    return np.isin(np.arange(len(t.fault_ptr) - 1), t.lost)


class GateThatFailsUnderT1(Case):
    def test_the_shots_it_redoes(self):
        """
        A gate that fails with p = 0.3 on two couplers of a surface memory, under T1 as a real reset,
        a failing reset and a readout whose two rates differ, both bases: the frame sampler names
        exactly the shots a fault of that gate struck, each with all of its faults in order, as many
        as Binomial(shots, 1 - 0.7^k) says; the shots `Circuit.sample` hands back are the frame's
        where nothing struck and the replay's where it did (records, detectors, observables, truth
        frames, flips, lost), every one with the detectors of its records; and the struck shots,
        and the others, have the per-shot sampler's statistics of records, detectors, observables
        and record flips, with every struck shot in `lost`.
        """
        n, seed = 20_000, 7
        for basis in BASES:
            with self.subTest(basis=basis):
                c = surface(3).memory(2)[basis]
                noisy = c.noise(
                    AD(t1=30e-6).positive() + Off(0.3).on(*_pairs(c)[1:3]) + Readout(0.01, 0.03) + Reset(0.02, 0.1)
                )
                prog = noisy.program()
                self.assertEqual(prog.path(), "frame")
                off = np.array([piece.key == "off" for piece, _row, _q in noisy.sites])
                sizes = (
                    ("records", prog.n_records),
                    ("detectors", prog.n_detectors),
                    ("observables", prog.n_observables),
                )
                table = lambda raw, name, k, bits: _abi.unpack(_abi.table(raw[name], k, bits), bits)  # noqa: E731
                own = derive(seed, "sample")
                frame = _core.frame_sample(prog, n, own, records=True, truth=True)
                tf = _truth(frame, n, prog)
                struck, quiet = _struck(tf, off), np.setdiff1d(np.arange(n), _struck(tf, off))
                redo = _abi.from_bytes(frame["redo"], np.uint32)

                np.testing.assert_array_equal(
                    redo,
                    struck,
                    "the shots named for a replay are those the gate's fault struck",
                )
                rptr = _abi.from_bytes(frame["redo_ptr"], np.uint64).astype(np.int64)
                np.testing.assert_array_equal(np.diff(rptr), np.diff(tf.fault_ptr)[struck])
                np.testing.assert_array_equal(
                    _abi.from_bytes(frame["redo_faults"], np.uint32, (-1, 2)),
                    np.concatenate([tf.of(s) for s in struck]),
                )

                self.assertRate(len(redo), n, 1 - 0.7 ** int(off.sum()))

                s = noisy.sample(n, seed=seed, truth=True)
                again = _core.shot_replay(
                    prog,
                    frame["redo_ptr"],
                    frame["redo_faults"],
                    derive(own, "redo"),
                    records=True,
                    truth=True,
                )
                ta = _truth(again, len(struck), prog)
                for name, bits in sizes:
                    got = getattr(s, name)

                    np.testing.assert_array_equal(
                        got[struck],
                        table(again, name, len(struck), bits),
                        f"{name} of the struck shots",
                    )

                    np.testing.assert_array_equal(
                        got[quiet],
                        table(frame, name, n, bits)[quiet],
                        f"{name} of the others",
                    )

                np.testing.assert_array_equal(Shots(noisy, s.records).detectors, s.detectors)
                np.testing.assert_array_equal(s.truth.fault_ptr, tf.fault_ptr)
                np.testing.assert_array_equal(s.truth.faults, tf.faults)
                for name, of in (
                    ("fx", lambda t: t.fx),
                    ("fz", lambda t: t.fz),
                    ("flips", lambda t: _flips(t, prog.n_records)),
                    ("lost", _lost),
                ):
                    got = of(s.truth)

                    np.testing.assert_array_equal(got[struck], of(ta), f"truth {name} of the struck shots")

                    np.testing.assert_array_equal(got[quiet], of(tf)[quiet], f"truth {name} of the others")

                self.assertTrue(
                    _lost(s.truth)[struck].all(),
                    "a shot a Clifford branch struck is in lost",
                )

                slow = _core.shot_sample(
                    prog,
                    n,
                    8,
                    records=True,
                    detectors=True,
                    observables=True,
                    truth=True,
                )
                ts = _truth(slow, n, prog)
                hit = _struck(ts, off)
                self.assertSameStatistics(
                    np.isin(np.arange(n), struck)[:, None],
                    np.isin(np.arange(n), hit)[:, None],
                )
                theirs = np.hstack([table(slow, name, n, bits) for name, bits in sizes] + [_flips(ts, prog.n_records)])
                ours = np.hstack([getattr(s, name) for name, _bits in sizes] + [_flips(s.truth, prog.n_records)])
                for rows, other in (
                    (struck, hit),
                    (quiet, np.setdiff1d(np.arange(n), hit)),
                ):

                    self.assertSameStatistics(ours[rows], theirs[other])

                self.assertTrue(_lost(ts)[hit].all())


class TwoLevelsOnOneLeak(Case):
    def test_both_reach_one_leak_rate(self):
        """
        `Level((1, 3), start=(0.5, 0.5))` and a rare `Level((0.2, 5))` of mean 1, both named on one Leakage
        (a leaked start at r = 0.05 on two qubits; one out reads 1, one in reads 0): every leak site is coupled to both
        chains, at gain 1; a qubit is out at r E[L] E[W] and both are at r^2 E[L^2] E[W^2] (the
        two levels independent, each shared by the two qubits, from the program's own levels);
        the law of either piece alone is many sigma off; both bases.
        """
        r, n = 0.05, 20_000

        def check(basis):
            c = Circuit(2).H(0, 1) if basis == "X" else Circuit(2)
            for _ in range(8):
                c.X(0, 1)
            if basis == "X":
                c.H(0, 1)
            c.M(0, 1)
            noisy = c.noise(
                Leakage(read1=1.0, start=r)
                + Level((1, 3), start=(0.5, 0.5), of="leakage")
                + Level((0.2, 5), start=(5 / 6, 1 / 6), of="leakage")
            )
            a = noisy.program().arrays()
            get = lambda k, t="u4": _abi.from_bytes(bytes(a[k]), t)  # noqa: E731
            mods, ptr = get("leak_mod"), get("mod_ptr")
            self.assertEqual(len(mods), 2)
            spec, sptr, level, init = (
                get("chain_spec"),
                get("spec_ptr"),
                get("spec_level", "f8"),
                get("spec_init", "f8"),
            )
            moments = []
            for m in mods.tolist():
                self.assertGreater(m, 0, "a leak site with no chain")
                chains = get("mod_chain")[ptr[m - 1] : ptr[m]]
                np.testing.assert_array_equal(get("mod_gain", "f8")[ptr[m - 1] : ptr[m]], 1.0)
                sizes = sorted(int(sptr[spec[k] + 1] - sptr[spec[k]]) for k in chains.tolist())

                self.assertEqual(
                    sizes,
                    [2, 2],
                    "the leak rate follows both Levels' two states",
                )
                moments = [
                    [(init[sl] * level[sl] ** j).sum() for j in (1, 2)]
                    for sl in (slice(sptr[spec[k]], sptr[spec[k] + 1]) for k in chains.tolist())
                ]
            (l1, l2), (w1, w2) = sorted(moments, key=lambda x: -x[0])
            self.assertAlmostEqual(w1, 1.0, places=12)
            self.assertLess(
                r * 3 * level.max(),
                1.0,
                "no multiplier reaches the cap: the law below is exact",
            )

            rec = noisy.sample(n, seed=11).records
            for q in range(2):
                self.assertRate(int(rec[:, q].sum()), n, r * l1 * w1)
            both = int((rec[:, 0] & rec[:, 1]).sum())

            self.assertRate(both, n, r * r * l2 * w2)
            for alone in (r * r * l2, r * r * w2):
                self.assertGreater(
                    abs(both - n * alone),
                    10 * math.sqrt(n * alone),
                    "the check cannot tell one piece from both",
                )

        self.both(check)


def tables(raw: dict, program, shots: int) -> np.ndarray:
    sizes = (
        ("records", program.n_records),
        ("detectors", program.n_detectors),
        ("observables", program.n_observables),
    )

    return np.hstack([_abi.unpack(_abi.table(raw[k], shots, b), b) for k, b in sizes])


def kinds(program) -> np.ndarray:
    return np.bincount(
        intp(_abi.from_bytes(bytes(program.arrays()["ops"]), "u4", (-1, 4))[:, 0] & 0xFF),
        minlength=7,
    )[:7]


def raw(program) -> dict:
    return {k: bytes(v) for k, v in program.arrays().items()}


class Together(Case):
    def assertHoldsEveryPiece(self, c, noise):
        """Every piece writes into the program (it changes without it) and the round-5 parts are all there."""
        noisy = c.noise(noise)
        program = quiet(noisy.program)
        whole = raw(program)
        for key in dict.fromkeys(p.key for p in noise.pieces):
            self.assertNotEqual(
                raw(quiet(c.noise(noise.without(key)).program)),
                whole,
                f"{key} writes nothing",
            )
        k = kinds(program)
        self.assertTrue((k[2:5] > 0).all() and k[6] > 0, f"sites, steps, leak sites and peeks: {k}")
        self.assertLess(k[0], kinds(c.program())[0], "the dead gate is still in the program")
        for name in ("xtalk", "leak_hop_to", "resets"):
            self.assertGreater(len(whole.get(name, b"")), 0, name)
        ops = np.frombuffer(whole["ops"], "<u4").reshape(-1, 4)[:, 0]
        self.assertTrue(
            ((ops & 0xFF == 4) & (ops >> 8 & 0xFF == 9)).any(),
            "a missed flag is a way in at each read (LEAK_MISS)",
        )
        self.assertTrue(noisy.sites.clocks)
        self.assertTrue(program.has_leak)
        self.assertEqual(program.without_leak().path(), "frame")

    def test_frame_and_per_shot_agree(self):
        """
        The program without its leak ops (every other piece on), both bases: the frame sampler
        (the shots the flaky gate struck replayed) and the per-shot sampler agree on every
        record, detector and observable and every pair of them, each given the clock's states.
        """

        def check(basis):
            c = EXP[basis]
            self.assertHoldsEveryPiece(c, device(c))
            noisy = c.noise(device(c))
            program = quiet(noisy.program).without_leak()
            frame = _sample._call(program, N, 11, True, False, _sample._clock(noisy, N, 1))[0]
            self.assertGreater(
                len(frame["redo"]),
                0,
                "no shot was replayed: the flaky gate is not in it",
            )
            shot = _core.shot_sample(
                program,
                N,
                12,
                records=True,
                detectors=True,
                observables=True,
                **_sample._given(_sample._clock(noisy, N, 2)),
            )

            self.assertSameStatistics(tables(frame, program, N), tables(shot, program, N))

        self.both(check)

    def test_split_and_every_shot_agree(self):
        """
        The whole device, both bases: `Circuit.sample` (the leaky split: frame path for the shots
        with no leak or loss candidate) and the per-shot sampler on every shot agree on records,
        detectors, observables, and which records, detectors and observables are lost, and on
        every pair of them.
        """

        def check(basis):
            c = EXP[basis]
            noisy = c.noise(device(c))
            program = quiet(noisy.program)
            q = _core.shot_leak_candidate_probability(program)
            self.assertTrue(0.05 < q < 0.95, q)
            split = noisy.sample(N, seed=21, records=True)
            raw_ = _core.shot_sample(
                program,
                N,
                22,
                records=True,
                detectors=True,
                observables=True,
                **_sample._given(_sample._clock(noisy, N, 23)),
            )
            every = Shots._from_raw(noisy, raw_, N)
            cols = lambda s: np.hstack(
                [
                    s.records,
                    s.detectors,
                    s.observables,
                    s.lost,
                    s.lost_detectors,
                    s.lost_observables,
                ]
            )  # noqa: E731
            self.assertGreater(int(split.lost.sum()), 0)

            self.assertSameStatistics(cols(split), cols(every))

        self.both(check)


def map_rates(dem) -> np.ndarray:
    h, p, _obs = dem.check_matrix()

    return (1.0 - np.prod(np.where(h.astype(bool), 1.0 - 2.0 * p, 1.0), axis=1)) / 2.0


class TheMap(Case):
    def test_signatures(self):
        """
        The device without leakage and loss (the map leaves both out), both bases:
        every shot whose frame is the whole story has the XOR of its fired mechanisms as its
        detectors (the dead gate's coins aside) and observables; without noise the coins are fair
        and nothing else fires.
        """
        m = 200_000

        def check(basis):
            c = EXP[basis]
            noisy = c.noise(device(c).without("leakage", "loss"))
            dem = quiet(noisy.dem)
            self.assertGreater(len(dem.gauge), 0, "the dead gate makes no coin")
            shots = noisy.sample(m, seed=31, truth=True)
            h, _p, obs = dem.check_matrix()
            keep = np.setdiff1d(np.arange(len(c.detectors)), dem.gauge)
            whole = ~np.isin(np.arange(m), shots.truth.lost)
            ptr, ids = mechanisms(shots)
            self.assertGreater(whole.sum(), 20_000, "too few shots whose frame is the whole story")

            np.testing.assert_array_equal(xor(ptr, ids, h)[whole][:, keep], shots.detectors[whole][:, keep])

            np.testing.assert_array_equal(xor(ptr, ids, obs)[whole], shots.observables[whole])
            bare = (
                c.noise(next(p for p in noisy.noises[0].pieces if p.key == "off" and p.p == 1.0))
                .sample(20_000, seed=32)
                .detectors
            )
            self.assertFalse(bare[:, keep].any())
            for g in dem.gauge.tolist():
                self.assertRate(int(bare[:, g].sum()), 20_000, 0.5)

        self.both(check)

    def test_rates_are_exact_at_first_order(self):
        """
        The device without leakage and loss, both bases, at two scales u and 2u of every fault's
        probability: the map is exact for one fault and prices a hidden level at its mean,
        so the sampled rate minus the map's, D(s) = b s^2 + c s^3, has no
        first-order part, and (4 D(u) - D(2u)) / 2 = -2 c u^3 is zero within 5 sigma at every
        detector. The check bites: a map that prices the clock's first state for every shot (the
        crosstalk 1.5x) is far off at first order.
        """
        u, chunk, chunks = 0.25, 500_000, 8

        def gaps(basis, s):
            c = EXP[basis]
            noise = device(c, s).without("leakage", "loss")
            noisy = c.noise(noise)
            dem = quiet(noisy.dem)
            clock = next(p for p in noise.pieces if p.key == "clock")
            wrong = quiet(c.noise(noise.without("clock") + clock.shot(0)).dem)
            keep = np.setdiff1d(np.arange(len(c.detectors)), dem.gauge)
            got = np.mean(
                [noisy.sample(chunk, seed=int(1000 * s) + k).detectors.mean(axis=0) for k in range(chunks)],
                axis=0,
            )
            sd = np.sqrt(got * (1.0 - got) / (chunk * chunks))

            return (
                (got - map_rates(dem))[keep],
                (got - map_rates(wrong))[keep],
                sd[keep],
                keep,
            )

        def check(basis):
            (d1, w1, s1, keep), (d2, w2, s2, _k) = gaps(basis, u), gaps(basis, 2 * u)
            first, bad, sd = (
                (4 * d1 - d2) / 2,
                (4 * w1 - w2) / 2,
                np.sqrt(16 * s1**2 + s2**2) / 2,
            )
            j = int(np.abs(first / sd).argmax())

            self.assertLess(
                abs(first[j] / sd[j]),
                5.0,
                f"detector {keep[j]}: first-order gap {first[j]:.3g}, sigma {sd[j]:.2g}",
            )

            self.assertGreater(
                np.abs(bad / sd).max(),
                10.0,
                "the wrong map passes too: the check bites nothing",
            )

        self.both(check)


class Recompile(Case):
    def test_other_rates_reuse_the_structure(self):
        """
        The whole device at other rates (vary), both bases: one plan for all of them, the structure
        key unchanged, each program byte for byte a cold compile's, and the map re-priced from one
        structure equal to a cold build at those rates.
        """
        import qliff.dem

        def check(basis):
            c = EXP[basis]
            told = device(c)
            made, plan = [], _lower._plan

            def counted(*args):
                made.append(1)
                return plan(*args)

            def cold(c, noise):
                from qliff import Circuit

                fresh = Circuit(c.num_qubits)
                fresh.instructions, fresh.detectors, fresh.observables = (
                    list(c.instructions),
                    c.detectors,
                    c.observables,
                )
                fresh.num_measurements = c.num_measurements
                n = len(made)
                out = raw(quiet(fresh.noise(noise).program))
                del made[n:]

                return out

            first = c.noise(told)
            quiet(first.program)
            key = first.structure_key
            qliff.dem._STRUCTURES.clear()
            quiet(first.dem)
            _lower._plan = counted
            try:
                for i, noise in enumerate([told.vary(0.5, seed=1), told.vary(0.5, seed=2), told]):
                    again = c.noise(noise)
                    got = raw(quiet(again.program))
                    self.assertEqual(len(made), 0, f"noise {i} planned again")
                    self.assertEqual(again.structure_key, key)
                    self.assertEqual(_core.dem_key(again.program()), _core.dem_key(first.program()))
                    warm = quiet(again.dem)
                    self.assertEqual(
                        len(qliff.dem._STRUCTURES),
                        1,
                        f"noise {i}: a second map structure",
                    )
                    self.assertEqual(got, cold(c, noise), f"noise {i}")
                    n = len(made)
                    built = Dem._from_core(qliff.dem._structure(again, again.program())[0].dem(again.program()))
                    del made[n:]
                    np.testing.assert_array_equal(warm.p, built.p)
                    if i < 2:
                        self.assertFalse(
                            np.array_equal(warm.p, quiet(first.dem).p),
                            f"noise {i} prices as the told one",
                        )
            finally:
                _lower._plan = plan

        self.both(check)


def names(piece) -> tuple:
    return piece.key, type(piece).__name__


class Pairs(Case):
    EXTRA = {
        "AD tphi": AD(50e-6, 30e-6),
        "Readout cross": Readout(
            0.01,
            0.02,
            cross1=0.02,
            cross0=0.005,
            hit1=1e-3,
            hit0=1e-3,
            line=np.arange(17) % 2,
        ),
        "Leakage hop": Leakage(5e-3, hop=0.3, onward=0.0, start=5e-3, seep=0.05),
    }

    def test_every_pair(self):
        """
        Every pair of pieces (the contract's one of each, and the round-5 forms), both bases, on a
        surface memory beside Depolarize (a modifier's target in both): it compiles and samples 16
        shots, and keeps every step, leak site, mark and peek the larger of its two alone writes;
        or it is refused by a message that names both pieces.
        """
        every, base = {**pieces(), **self.EXTRA}, Depolarize(0.002)

        def check(basis):
            c = EXP[basis]
            alone = {label: kinds(quiet(c.noise(p + base).program)) for label, p in every.items()}
            refused = []
            for (la, a), (lb, b) in itertools.combinations(every.items(), 2):
                noise = a + b + base
                try:
                    noisy = c.noise(noise)
                    quiet(noisy.sample, 16, seed=3)
                except (ValueError, Unsupported) as e:
                    said = str(e)
                    for p, label in ((a, la), (b, lb)):
                        self.assertTrue(
                            any(re.search(rf"\b{re.escape(n)}\b", said, re.I) for n in names(p)),
                            f"{la} + {lb}: the refusal does not name {label}: {said}",
                        )
                    refused.append((la, lb))
                    continue
                got, want = (
                    kinds(noisy.program())[3:7],
                    np.maximum(alone[la], alone[lb])[3:7],
                )
                self.assertTrue(
                    (got >= want).all(),
                    f"{la} + {lb}: steps, leak sites, marks, peeks {got.tolist()} against {want.tolist()} alone",
                )
            self.assertGreater(len(refused), 0, "no pair is refused: the check names nothing")

        self.both(check)
