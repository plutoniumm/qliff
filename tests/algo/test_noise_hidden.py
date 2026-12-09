"""Level, Detune and Clock, exactly: the program's chains, couplings and their fall-off, steps, structure keys, numbers, refusals, the map told the mean, and the shape numbers a fit can search."""

import math
import os
import tempfile

import numpy as np

from qliff import Circuit, Sim, _abi, _core
from qliff._lower import lower, schedule
from qliff.noise import (
    AD,
    Clock,
    Depolarize,
    Detune,
    Leakage,
    Level,
    Off,
    Pauli,
    Readout,
    Reset,
)
from qliff.noise.base import Layout
from qliff.noise.correlated import expm

from ..harness import Case, f32
from .._nhidden import (
    SHAPES,
    WAIT,
    arrays,
    falloff,
    fault,
    given,
    line,
    probe,
    sites,
)


def stepped(a):
    return int(a["ops"][(a["ops"][:, 0] & 0xFF) == 3][:, 2].sum())


def key(noise, n=4):
    return _core.dem_key(lower(probe("Z", n, [range(n)] * 2).noise(line(noise, n)), exact=True))


class ChainTests(Case):
    def assertNear(self, got: dict, want: dict):
        self.assertEqual(sorted(got), sorted(want))
        np.testing.assert_allclose([got[k] for k in sorted(got)], [want[k] for k in sorted(want)], atol=1e-12)

    def test_shape_range_cutoff_metric(self):
        """The couplings in the program are the fall-off of each shape (exp, gauss, step, power, a function) at each distance, and nothing below `cutoff`: a Level's gains. metric="euclid" measures the range between positions, "graph" in couplers."""
        n, reach, cutoff = 8, 2.0, 0.05
        dist = np.abs(np.arange(n)[:, None] - np.arange(n)[None, :])
        hops = np.arange(n, dtype=np.float64)

        def check(basis):
            c = probe(basis, n, [range(n)])
            for shape in SHAPES:
                f = falloff(shape, dist, reach, cutoff)
                self.assertTrue(
                    (f == 0).any(),
                    "the cutoff must cut something for this test to see it",
                )
                words = dict(range=reach, shape=given(shape), cutoff=cutoff)

                a = arrays(
                    c.noise(
                        line(
                            fault(basis, 1e-3) + Level((1.0, 2.0), start=(0.5, 0.5), **words),
                            n,
                        )
                    )
                )
                for qa, _qb, _w, near, _fire in sites(a):
                    self.assertNear(near, {k: f[qa, k] for k in range(n) if f[qa, k] > 0})

            one = probe(basis, n, [(0,)])
            for metric, d in (("graph", hops), ("euclid", 0.5 * hops)):
                noise = line(
                    fault(basis, 1e-3)
                    + Level(
                        (1.0, 2.0),
                        start=(0.5, 0.5),
                        range=2,
                        metric=metric,
                        cutoff=0.05,
                    ),
                    n,
                    pitch=0.5,
                )
                ((_qa, _qb, _w, near, _fire),) = sites(arrays(one.noise(noise)))
                f = falloff("exp", d, 2, 0.05)
                self.assertNear(near, {k: f[k] for k in range(n) if f[k] > 0})

        self.both(check)

    def test_range_zero_and_infinite(self):
        """range 0 couples a site to its own qubit's chain only; an infinite range to the one chain the whole chip shares."""
        n = 4

        def check(basis):
            c = probe(basis, n, [range(n)])
            a = arrays(c.noise(fault(basis, 1e-3) + Level((1.0, 2.0), start=(0.5, 0.5), range=0)))
            self.assertEqual(len(a["chain_spec"]), n)
            for qa, _qb, _w, near, _fire in sites(a):
                self.assertEqual(near, {qa: 1.0})
            a = arrays(c.noise(fault(basis, 1e-3) + Level((1.0, 2.0), start=(0.5, 0.5), range=math.inf)))
            self.assertEqual(len(a["chain_spec"]), 1)
            for _qa, _qb, _w, near, _fire in sites(a):
                self.assertEqual(near, {0: 1.0})

        self.both(check)

    def test_two_qubit_site(self):
        """A two-qubit fault site feels both its qubits' sources at half gain."""

        def check(basis):
            c = Circuit(2)
            c.CX(0, 1) if basis == "Z" else c.H(0, 1).CX(1, 0).H(0, 1)
            c.tick().M(0, 1).detector(0).detector(1)
            level = Level((1.0, 2.0), start=(0.5, 0.5), range=0)
            pairs = [s for s in sites(arrays(c.noise(Depolarize(0.01) + level))) if s[1] != _abi.NONE]
            self.assertEqual(len(pairs), 1)
            self.assertEqual(pairs[0][3], {0: 0.5, 1: 0.5})

        self.both(check)

    def test_step_settings(self):
        """step="layer" moves the chains at every layer, step=seconds at every multiple of it, with the matrix of that gap."""
        n = 2

        def check(basis):
            c = probe(basis, n, [range(n)] * 2)
            s = schedule(c)
            level = lambda step: Level((1.0, 2.0), start=(0.5, 0.5), memory=WAIT, range=0, step=step)  # noqa: E731
            a = arrays(c.noise(fault(basis, 0.1) + level("layer")))
            self.assertEqual(stepped(a), n * len(np.unique(s.layer)))
            a = arrays(c.noise(fault(basis, 0.1) + level(WAIT / 4)))
            self.assertEqual(stepped(a), n * int(s.duration / (WAIT / 4)))
            rho = math.exp(-0.25)
            np.testing.assert_allclose(a["mats"], (rho * np.eye(2) + (1 - rho) / 2).ravel())

        self.both(check)

    def test_shared_row_steps_in_time_order(self):
        """Two ticks with no op between share a row: the step that takes the whole wait runs first there, the gap-0 one after it."""

        def check(basis):
            c = Circuit(1)
            c.X(0) if basis == "Z" else c.H(0).Z(0)
            c.tick(WAIT).tick()
            if basis == "X":
                c.H(0)
            c.M(0).detector(-1)
            s = schedule(c)
            self.assertEqual(len(np.unique(s.tick_at)), 1)
            a = arrays(c.noise(fault(basis, 0.1) + Level((1.0, 2.0), start=(0.5, 0.5), memory=WAIT, range=0)))
            steps = a["ops"][(a["ops"][:, 0] & 0xFF) == 3]
            mats = a["mats"].reshape(-1, 2, 2)
            self.assertEqual(len(steps), 2)
            rho = math.exp(-float(s.t0[s.tick_at[0]]) / WAIT)
            np.testing.assert_allclose(mats[steps[0, 3]], rho * np.eye(2) + (1 - rho) / 2, atol=1e-9)
            np.testing.assert_allclose(mats[steps[1, 3]], np.eye(2), atol=1e-12)

        self.both(check)

    def test_zero_writes_nothing(self):
        """A piece that changes nothing writes nothing, so the program's bytes are those without it (I13): Level and Clock levels all 1, and Detune at sigma 0."""
        nothing = (
            Level((1, 1), start=(0.5, 0.5)),
            Clock((1.0, 1.0), order=(0, 1)),
            Detune(0.0),
        )

        def check(basis):
            c = probe(basis, 3, [range(3)] * 2)
            want = arrays(c.noise(line(fault(basis, 0.1), 3)))
            for extra in nothing:
                with self.subTest(piece=repr(extra)):
                    got = arrays(c.noise(line(fault(basis, 0.1) + extra, 3)))
                    for key, value in want.items():
                        np.testing.assert_array_equal(got[key], value, err_msg=key)

        self.both(check)

    def test_bounds_and_aim(self):
        """A level that would push a fault rate past 1 saturates there and compiles. on() for a piece aimed with of= is refused."""

        def check(basis):
            c = probe(basis, 5, [range(5)])
            c.noise(fault(basis, 0.5) + Level((1.0, 50.0), start=(0.5, 0.5))).program()
            with self.assertRaisesRegex(ValueError, "of="):
                c.noise(fault(basis, 0.1) + Level((1.0, 2.0), start=(0.5, 0.5)).on(1)).program()

        self.both(check)

    def test_steps_need_their_marks(self):
        """step="tick" on a circuit without ticks, or step="layer" on one that lists a layer's ops after a later layer's, would drop or misplace the steps: refused. A Level with memory=inf never steps and needs neither."""

        def check(basis):
            flat = Circuit(2)
            flat.X(0, 1) if basis == "Z" else flat.H(0, 1).Z(0, 1).H(0, 1)
            flat.M(0, 1).detector(0).detector(1)
            level = lambda **words: Level((1.0, 2.0), start=(0.5, 0.5), **words)  # noqa: E731
            with self.assertRaisesRegex(ValueError, "tick"):
                flat.noise(Depolarize(0.01) + level(memory=1e-6)).program()
            flat.noise(Depolarize(0.01) + level()).program()
            mixed = Circuit(3).CX(0, 1).H(0).H(2).tick().M(0, 1, 2)
            self.assertTrue((np.diff(schedule(mixed).layer.astype(int)) < 0).any())
            with self.assertRaisesRegex(ValueError, "layer"):
                mixed.noise(Depolarize(0.01) + level(memory=1e-6, step="layer")).program()
            self.assertFalse((np.diff(schedule(probe(basis, 2, [range(2)])).layer.astype(int)) < 0).any())
            probe(basis, 2, [range(2)]).noise(fault(basis, 0.01) + level(memory=1e-6, step="layer")).program()

        self.both(check)

    def test_truth_gives_the_hidden_states(self):
        """truth=True keeps every chain's state at every tick: a Level with memory=inf is drawn once per shot and held, and every level is drawn."""
        n, t, k, shots = 3, 4, 5, 2000

        def check(basis):
            level = Level(np.linspace(0.5, 1.5, k), start=np.full(k, 1 / k), range=0)
            c = probe(basis, n, [range(n)] * t).noise(fault(basis, 0.1) + level)
            states = c.sample(shots, seed=14, truth=True).truth.states
            self.assertEqual(states.shape, (shots, t, n))
            self.assertTrue((states == states[:, :1]).all())
            self.assertEqual(np.unique(states).tolist(), list(range(k)))

        self.both(check)


class MeanTests(Case):
    def test_dem_is_told_the_mean(self):
        """The map prices a site at its mean rate: a Level's sites are at their mean multiplier (a device-wide and a per-qubit Level multiply), and an onset's at the mean at that time."""
        g, gw, l, lw = (1, 4), (0.8, 0.2), (0.5, 3), (0.7, 0.3)
        a, b = 0.2 / WAIT, 0.1 / WAIT

        def check(basis):
            c = probe(basis, 1, [[0]] * 3)
            np.testing.assert_allclose(
                c.noise(fault(basis, 0.01) + Level((1, 50), start=(0.98, 0.02))).dem().p,
                [f32(0.01) * 1.98] * 3,
                rtol=1e-9,
            )
            onset = c.noise(fault(basis, 0.01) + Level((1, 5), moves=[[0, a], [b, 0]])).dem()
            want = [f32(0.01) * (1 + 4 * expm(np.array([[-a, a], [b, -b]]) * WAIT * r)[0, 1]) for r in range(3)]
            np.testing.assert_allclose(onset.p, want, rtol=1e-6)
            two = probe(basis, 4, [range(4)]).noise(
                line(
                    fault(basis, 0.05) + Level(g, start=gw) + Level(l, start=lw, range=0),
                    4,
                )
            )
            self.assertEqual(two.program().n_chains, 1 + 4)
            np.testing.assert_allclose(two.dem().p, f32(0.05) * np.dot(g, gw) * np.dot(l, lw), rtol=1e-9)

        self.both(check)


class LevelTests(Case):
    def test_a_level_reaches_every_error(self):
        """A level that names no pieces reaches record flips, resets that fail by state and crosstalk flips: every record row follows the level, and the map prices each row at its mean, 3 p."""
        p = 0.02
        level = Level((1.0, 5.0), start=(0.5, 0.5))

        def check(basis):
            c = Circuit(3)
            if basis == "X":
                c.H(0, 1, 2)
            read = c.MX if basis == "X" else c.M
            read(0, 1, 2).R(2)
            if basis == "X":
                c.H(2)
            read(2)
            for r in range(4):
                c.detector(r)
            noisy = c.noise(Readout(p, cross1={(0, 1): p}, cross0={(0, 1): p}) + Reset(p) + level)
            program = noisy.program()
            self.assertEqual(program.path(), "frame")
            self.assertTrue(
                _abi.from_bytes(program.arrays()["rec_mod"], "u4").all(),
                "every record row follows the level",
            )
            q = 3 * f32(p)
            np.testing.assert_allclose(
                sorted(noisy.dem().p),
                [q, q, 2 * q - 2 * q * q, 2 * q - 2 * q * q],
                rtol=1e-12,
            )

        self.both(check)

    def test_a_neighbourhood(self):
        """Level(range=r): one level per qubit, felt within reach, so qubits 3 apart share no level and fault independently."""
        n = 5

        def check(basis):
            noise = fault(basis, 0.1) + Level((1, 5), start=(0.8, 0.2), range=1, shape="step")
            near = [s[3] for s in sites(arrays(probe(basis, n, [range(n)]).noise(line(noise, n))))]
            self.assertEqual(near, [{k: 1.0 for k in range(n) if abs(k - q) <= 1} for q in range(n)])

        self.both(check)

    def test_aimed_at_gates(self):
        """Level(...).after("CZ") couples the sites of CZ gates only; the one-qubit gate errors of the same piece stay static."""
        c = Circuit(2).H(0).CZ(0, 1).H(1).M(0, 1)
        c.detector(0).detector(1)
        c = c.noise(Depolarize(1e-3) + Level((1, 9), start=(0.9, 0.1)).after("CZ"))
        coupled = [(qa, qb) for qa, qb, _w, chains, _f in sites(arrays(c)) if chains]
        self.assertEqual(coupled, [(0, 1)])
        with self.assertRaisesRegex(ValueError, "gates"):
            probe("Z", 2, [()]).noise(Level((1, 2)).idle()).program()
        with self.assertRaisesRegex(ValueError, "on"):
            probe("Z", 2, [()]).noise(Level((1, 2)).on(0)).program()

    def test_refusals(self):
        """memory= and moves= together, negative levels, a moves table of the wrong size, and a Level of other levels than (0, 1) on a signed table: each refused with the name."""
        c = probe("Z", 1, [[0]])
        for bad, word in (
            (dict(memory=1.0, moves=[[0, 1], [1, 0]]), "memory"),
            (dict(levels=(1, -2)), "levels"),
            (dict(moves=[[0, 1]]), "moves"),
        ):
            with self.assertRaisesRegex(ValueError, word):
                c.noise(fault("Z", 0.1) + Level(**{"levels": (1, 2), **bad})).program()
        damped = Circuit(1).R(0).X(0).tick(10e-6).M(0)
        damped.detector(-1)
        damped.noise(AD(20e-6) + Level((0, 1), start=(0.7, 0.3), of="ad")).program()
        with self.assertRaisesRegex(ValueError, "signed"):
            damped.noise(AD(20e-6) + Level((0.5, 1), of="ad")).program()

    def test_held_by_a_device(self):
        """A device holds a Level (levels by qubit, by=) and a Detune (sigma by qubit) and gives them back from its number file, the same shots; a qubit's own row of levels reaches it, at its mean in the map."""
        from qliff.devices import Device

        rows = np.array([[1.0, 2.0], [1.0, 9.0], [1.0, 1.0]])
        dev = Device(Pauli(x=0.05).after("Z"), Level(rows, start=(0.5, 0.5), range=0, by="pauli"), Detune(np.array([1e5, 2e5, 3e5])),
                     name="toy", layout=Layout(3, [(0, 1), (1, 2)]), source="a test", date="2026-11-14")  # fmt: skip
        path = os.path.join(tempfile.mkdtemp(), "toy.json")
        dev.save(path)
        c = probe("Z", 3, [range(3)])
        back = Device.load(path)
        a, b = (c.noise(d).sample(2000, seed=20).detectors for d in (dev, back))
        np.testing.assert_array_equal(a, b)
        for d in (dev, back):
            np.testing.assert_allclose(c.noise(d).dem().p, f32(0.05) * rows.mean(axis=1), rtol=1e-12)


class DetuneTests(Case):
    def test_waits_add_until_the_z_moves(self):
        """Detune: waits around Z, S-free diagonal gates and a CZ add into one turn, and an X flips the sign of what follows. The map prices the read at E[sin^2(delta T / 2)] = (1 - exp(-sigma^2 T^2 / 2)) / 2."""
        sig, (t1, t2, t3) = 2e5, (1e-6, 2e-6, 0.5e-6)
        for gate, net in (("Z", t1 + t2 + t3), ("X", t1 - t2 - t3)):
            c = Circuit(2).R(0, 1).H(0).tick(t1)
            getattr(c, gate)(0)
            c.tick(t2).CZ(0, 1).tick(t3).H(0).M(0)
            c.detector(-1)
            ((p, dets, _obs),) = c.noise(Detune(sig)).dem().mechanisms
            self.assertEqual(dets, (0,))
            self.assertAlmostEqual(
                p / ((1 - math.exp(-((sig * net) ** 2) / 2)) / 2),
                1.0,
                places=9,
                msg=gate,
            )

    def test_a_flip_grows_as_the_wait_squared(self):
        """Detune: one qubit read after waits t, 2t and t is priced at E[sin^2(delta T / 2)] each time, which grows faster than linear in the wait."""
        sig, t = 3e5, 1e-6
        c = Circuit(1)
        for wait in (t, 2 * t, t):
            c.R(0).H(0).tick(wait).H(0).M(0)
            c.detector(-1)
        p = [(1 - math.exp(-((sig * w) ** 2) / 2)) / 2 for w in (t, 2 * t)]
        np.testing.assert_allclose(c.noise(Detune(sig)).dem().p, [p[0], p[1], p[0]], rtol=1e-9)
        self.assertGreater(p[1], 3.5 * p[0])

    def test_law_and_per_qubit(self):
        """Detune(law=(sizes, odds)) gives the user's offsets; a per-qubit sigma reaches each qubit; sigma 0 writes nothing. With memory=, each tick redraws the offset with the matrix rho I + (1 - rho) w of the gap since the last."""
        t = 1e-6
        c = Circuit(2).R(0, 1).H(0, 1).tick(t).H(0, 1).M(0, 1)
        c.detector(-2).detector(-1)
        law = c.noise(Detune(4e5, law=((0, 1), (0.8, 0.2)))).dem()
        np.testing.assert_allclose(law.p, [0.2 * math.sin(4e5 * t / 2) ** 2] * 2, rtol=1e-12)
        ((p, dets, _obs),) = c.noise(Detune(np.array([0.0, 4e5]))).dem().mechanisms
        self.assertEqual(dets, (1,))
        self.assertAlmostEqual(p / ((1 - math.exp(-((4e5 * t) ** 2) / 2)) / 2), 1.0, places=9)
        self.assertEqual(c.noise(Detune(0.0)).program().n_chains, 0)
        ramsey = Circuit(1)
        for _ in range(3):
            ramsey.R(0).H(0).tick(t).H(0).M(0)
            ramsey.detector(-1)
        a = arrays(ramsey.noise(Detune(4e5, memory=2 * t)))
        sched = schedule(ramsey)
        gaps = np.diff(np.concatenate([[0.0], sched.t0[sched.tick_at]]))
        steps = a["ops"][(a["ops"][:, 0] & 0xFF) == 3]
        w = a["spec_init"][:8]
        self.assertEqual(len(steps), len(gaps))
        for (_kind, _chain, _count, mat), gap in zip(steps.tolist(), gaps):
            rho = math.exp(-gap / (2 * t))
            np.testing.assert_allclose(
                a["mats"].reshape(-1, 8, 8)[mat],
                rho * np.eye(8) + (1 - rho) * w,
                atol=1e-12,
            )

    def test_law_round_trips_a_number_file(self):
        """Detune(law=(sizes, odds)) saved and loaded again (the law comes back as an array) gives the same program, both bases."""
        from qliff.devices import Device

        d = Device(
            Detune(4e5, law=((0, 1), (0.8, 0.2))),
            name="t",
            source="test",
            date="2026-11-15",
        )
        path = os.path.join(tempfile.mkdtemp(), "d.json")
        d.save(path)
        back = Device.load(path)

        def check(basis):
            c = Circuit(1).R(0)
            c = (c.H(0) if basis == "X" else c).tick(1e-6)
            c = (c.H(0) if basis == "X" else c).M(0)
            a, b = c.noise(d).program().arrays(), c.noise(back).program().arrays()
            self.assertEqual({k: bytes(v) for k, v in a.items()}, {k: bytes(v) for k, v in b.items()})

        self.both(check)


class ClockTests(Case):
    def test_the_map_of_the_long_run_and_of_one_shot(self):
        """circuit.dem() prices the long run's share of each state; clock.shot(i) prices shot i, as a Level named for the clock."""
        p, q = 0.01, f32(0.01)  # the fault's rate as stored; the clock's levels are the state table's (f64)

        def check(basis):
            c = probe(basis, 3, [range(3)] * 4)
            known = Clock((2.0, 0.5, 1.0), order=(0, 1, 2))
            np.testing.assert_allclose(c.noise(fault(basis, p) + known).dem().p, q * 3.5 / 3, rtol=1e-12)
            for i, level in ((0, 2.0), (4, 0.5), (8, 1.0)):
                np.testing.assert_allclose(
                    c.noise(fault(basis, p) + known.shot(i)).dem().p,
                    q * level,
                    rtol=1e-12,
                )
            onset, back = 0.01, 0.09
            moving = Clock((1.0, 50.0), moves=[[0, onset], [back, 0]], period=1.0)
            np.testing.assert_allclose(
                c.noise(fault(basis, p) + moving).dem().p,
                q * (1 + 49 * onset / (onset + back)),
                rtol=1e-9,
            )
            np.testing.assert_allclose(c.noise(fault(basis, p) + moving.shot(0)).dem().p, q, rtol=1e-12)
            on = expm(np.array([[-onset, onset], [back, -back]]) * 3.0)[0, 1]
            np.testing.assert_allclose(
                c.noise(fault(basis, p) + moving.shot(3)).dem().p,
                q * (1 + 49 * on),
                rtol=1e-9,
            )
            self.assertEqual(known.shot(4).key, "clock")
            np.testing.assert_allclose(
                arrays(c.noise(fault(basis, p) + known.shot(4)))["spec_init"],
                [0.0, 1.0, 0.0],
            )

        self.both(check)

    def test_the_leaky_split_and_the_replay_keep_each_shots_state(self):
        """Shots split by leakage, and shots a gate that fails struck (replayed), keep the clock state of their index."""
        order = (0, 1, 1, 0, 2)

        def check(basis):
            for extra in (Leakage(per_second=0.02), Off(0.3, of=()).after("H")):
                clock = Clock((2.0, 0.5, 1.0), order=order, of="pauli")
                c = probe(basis, 3, [range(3)] * 4).H(0).H(0).noise(fault(basis, 0.01) + clock + extra)
                s = c.sample(5000, seed=6, truth=True)
                k = s.truth.states[:, 0, c.sites.clocks[0][0]]
                np.testing.assert_array_equal(k, np.resize(order, 5000), err_msg=repr(extra))

        self.both(check)

    def test_seeds_and_refusals(self):
        """One seed, one run; the clock refuses what it cannot run: a Sim piece, a law it cannot hold; it reaches record flips (a level reaches every error), the map at the long run's share."""
        c = probe("Z", 3, [range(3)] * 4).noise(
            fault("Z", 0.05) + Clock((1.0, 3.0), start=(0.5, 0.5), memory=2.0, period=1.0)
        )
        a, b = c.sample(2000, seed=7).detectors, c.sample(2000, seed=7).detectors
        np.testing.assert_array_equal(a, b)
        self.assertFalse(np.array_equal(a, c.sample(2000, seed=8).detectors))
        with self.assertRaises(ValueError):
            Sim(3, 4, seed=1).run(c)
        read = probe("X", 3, [range(3)]).noise(Readout(0.01) + Clock((1.0, 2.0), order=(0, 1), of="readout"))
        self.assertTrue(read.program().arrays()["rec_mod"], "the clock moves the record flips")
        np.testing.assert_allclose(read.dem().p, f32(0.01) * 1.5, rtol=1e-12)
        for bad in (
            lambda: Clock((1.0, 2.0), memory=1.0),
            lambda: Clock((1.0, 2.0), moves=[[0, 1], [1, 0]]),
            lambda: Clock((1.0, 2.0), order=(0, 1), memory=1.0, period=1.0),
            lambda: Clock((1.0, 2.0), memory=1.0, moves=[[0, 1], [1, 0]], period=1.0),
            lambda: c.noise(Clock((1.0, 2.0), order=(0, 2))).program(),
            lambda: c.noise(Clock(np.ones(257) * 2)).program(),
            lambda: c.noise(Clock((1.0, 2.0)).on(0)).program(),
        ):
            with self.assertRaises(ValueError):
                bad()


class ShapeTests(Case):
    def test_level_share(self):
        """share= is the second level's share of shots: it equals start=(1 - share, share), moves the chain's start, and is refused with a start, with three levels, or outside (0, 1)."""
        n = 3
        c = probe("Z", n, [range(n)] * 2)
        for s in (0.05, 0.3):
            a = arrays(c.noise(line(fault("Z", 1e-3) + Level((1.0, 2.0), share=s), n)))
            b = arrays(c.noise(line(fault("Z", 1e-3) + Level((1.0, 2.0), start=(1 - s, s)), n)))
            np.testing.assert_array_equal(a["spec_init"], b["spec_init"])
            np.testing.assert_allclose(a["spec_init"], [1 - s, s])
        for bad in (dict(levels=(1.0, 2.0), start=(0.5, 0.5), share=0.1), dict(levels=(1.0, 2.0, 3.0), share=0.1),
                    dict(levels=(1.0, 2.0), share=0.0), dict(levels=(1.0, 2.0), share=1.0)):  # fmt: skip
            with self.assertRaises(ValueError):
                c.noise(line(fault("Z", 1e-3) + Level(**bad), n)).program()
        c.noise(line(fault("Z", 1e-3) + Level((1.0, 2.0, 3.0), start=(0.5, 0.3, 0.2)), n)).program()
        self.assertEqual(
            key(fault("Z", 1e-3) + Level((1.0, 2.0), share=0.05)),
            key(fault("Z", 1e-3) + Level((1.0, 2.0), share=0.4)),
        )
