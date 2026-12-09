"""Crosstalk and Drift, exactly: who is a spectator, frames, places, shapes, limits, read off the written sites and the map."""

import warnings

import numpy as np

from qliff import Circuit
from qliff._abi import NONE
from qliff._lower import schedule
from qliff.noise import AD, Crosstalk, Dephase, Depolarize, Drift
from qliff.noise.base import Layout, Noise, Out

from ..harness import Case, f32, swap_xz
from .._nhidden import laid, read

P = 0.03
CONJ = {"H": "H", "X": "Z", "Z": "X", "SWAP": "SWAP"}


def twin(c):
    t = Circuit(c.num_qubits).H(*range(c.num_qubits))
    for name, targets, arg in c.instructions:
        if name == "TICK":
            t.tick(arg)
        elif name == "CX":
            t.CX(*(targets[k ^ 1] for k in range(len(targets))))
        elif name == "M":
            t.H(*targets).M(*targets).H(*targets)
        else:
            getattr(t, CONJ[name])(*targets)
    for d in c.detectors:
        t.detector(*d)

    return t


def basis(c, b):
    return c if b == "Z" else twin(c)


def written(c, noise):
    s = schedule(c)
    out = Out(s)
    (noise if isinstance(noise, Noise) else Noise(noise)).lower(s, out)

    return s, out.faults_


def pairs(c, noise):
    _s, blocks = written(c, noise)

    return {
        (int(a), int(b)): (int(at), blk.ops, tuple(w))
        for blk in blocks
        if blk.b is not None and blk.after
        for at, a, b, w in zip(blk.at, blk.a, blk.b, blk.weights.tolist())
    }


def mechanisms(c, noise):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        return [(p, d) for p, d, _o in c.noise(noise).dem().mechanisms]


def chain(k=3, gap=1e-6):
    c = Circuit(1)
    for i in range(k):
        c.X(0).M(0).tick(gap)
        c.detector(-1, -2) if i else c.detector(-1)

    return c


def multiplier(drift, t, duration):
    over = duration if drift.over is None else drift.over
    g = {
        "linear": t / over,
        "exp": np.expm1(t / over),
        "step": (t >= drift.params["at"]) * 1.0,
    }[drift.shape]

    return 1.0 + drift.strength * g


class CrosstalkTests(Case):
    def assertMechanisms(self, got, want):
        self.assertEqual([d for _p, d in got], [d for _p, d in want])
        np.testing.assert_allclose([p for p, _d in got], [p for p, _d in want], rtol=1e-9)

    def test_frames(self):
        """Two parallel CX: spectators 1 and 2 flip together at `strength`, X on the target and Z on the control (at the gates alone: in X 0 and 1 wait together while 2 and 3 take their H). Two parallel CZ: the spectators take ZZ, which flips an X readout of both together and a Z readout never."""
        cx = read(Circuit(4).H(2, 3).tick().CX(0, 1, 2, 3).tick().H(2, 3), 0, 1, 2, 3)

        def check(b):
            self.assertMechanisms(
                mechanisms(basis(cx, b), laid(Crosstalk(0.2).after("2q"))),
                [(f32(0.2), (1, 2))],
            )
            c = Circuit(4)
            if b == "X":
                c.H(1, 2)
            c.tick().CZ(0, 1, 2, 3).tick()
            if b == "X":
                c.H(1, 2)
            read(c, 0, 1, 2, 3)
            self.assertEqual(pairs(c, laid(Crosstalk(0.2)))[(1, 2)][1], (((5, 0), (5, 1)),))
            self.assertMechanisms(
                mechanisms(c, laid(Crosstalk(0.2))),
                [] if b == "Z" else [(f32(0.2), (1, 2))],
            )

        self.both(check)

    def test_who_is_a_spectator(self):
        """Never partners of one gate, never across layers, never past the range; the site follows the later gate."""

        def check(b):
            c = basis(read(Circuit(4).CX(0, 1, 2, 3), 0, 1, 2, 3), b)
            s = schedule(c)
            got = pairs(c, laid(Crosstalk(0.1)))
            self.assertEqual(set(got), {(1, 2)})
            self.assertEqual(got[(1, 2)][0], int(np.flatnonzero(s.b != NONE).max()))
            self.assertEqual(set(pairs(c, laid(Crosstalk(0.1, range=2)))), {(0, 2), (1, 2), (1, 3)})
            self.assertEqual(
                set(pairs(c, laid(Crosstalk(0.1, range=3)))),
                {(0, 2), (0, 3), (1, 2), (1, 3)},
            )
            apart = basis(read(Circuit(4).CX(0, 1).tick().CX(2, 3), 0, 1, 2, 3), b)
            self.assertEqual(pairs(apart, laid(Crosstalk(0.1, range=3).after("2q"))), {})

        self.both(check)

    def test_layout_decides_neighbours(self):
        """A device's layout decides who is a neighbour; without one it is the graph of the circuit's own gates."""

        def check(b):
            c = basis(read(Circuit(4).CX(0, 1, 2, 3), 0, 1, 2, 3), b)
            ring = Layout(4, [(0, 1), (2, 3), (3, 0)])
            self.assertEqual(set(pairs(c, laid(Crosstalk(0.1), ring))), {(0, 3)})
            self.assertEqual(pairs(c, Crosstalk(0.1)), {})
            own = basis(read(Circuit(4).CX(1, 2).tick().CX(0, 1, 2, 3), 0, 1, 2, 3), b)
            self.assertEqual(set(pairs(own, Crosstalk(0.1))), {(1, 2)})

        self.both(check)

    def test_strength_shape_and_per_pair(self):
        """Weights are strength * falloff(distance) for each shape; a per-pair dict sets each pair and leaves the rest out."""

        def check(b):
            c = basis(read(Circuit(4).CX(0, 1, 2, 3), 0, 1, 2, 3), b)
            for shape in ("exp", "gauss", "power", lambda x: 1.0 / (1.0 + x)):
                piece = Crosstalk(0.4, range=2, shape=shape)
                got = pairs(c, laid(piece))
                for pair, d in (
                    ((1, 2), 1.0),
                    ((0, 2), 2.0),
                    ((1, 3), 2.0),
                    ((0, 3), 3.0),
                ):
                    self.assertAlmostEqual(got[pair][2][0], 0.4 * float(piece.falloff(d)))
            got = pairs(c, laid(Crosstalk({(2, 1): 0.3, (0, 3): 0.2}, range=3)))
            self.assertEqual(set(got), {(1, 2), (0, 3)})
            self.assertAlmostEqual(got[(1, 2)][2][0], 0.3)
            self.assertAlmostEqual(got[(0, 3)][2][0], 0.2)
            with self.assertRaises(ValueError):
                written(c, laid(Crosstalk(2.0)))

        self.both(check)

    def test_after_and_on(self):
        """after() narrows the gates, on() the pairs; re-aimed at measure or reset, Crosstalk is refused, not ignored."""

        def check(b):
            line = Layout(6, [(k, k + 1) for k in range(5)])
            c = basis(read(Circuit(6).CX(0, 1, 2, 3).SWAP(4, 5), *range(6)), b)
            self.assertEqual(set(pairs(c, laid(Crosstalk(0.1), line))), {(1, 2), (3, 4)})
            self.assertEqual(set(pairs(c, laid(Crosstalk(0.1).after("CX"), line))), {(1, 2)})
            self.assertEqual(set(pairs(c, laid(Crosstalk(0.1).on(2, 3, 4), line))), {(3, 4)})
            self.assertEqual(set(pairs(c, laid(Crosstalk(0.1).on((2, 1)), line))), {(1, 2)})
            for piece in (Crosstalk(0.1).at("measure"), Crosstalk(0.1).at("reset")):
                with self.subTest(piece=repr(piece)), self.assertRaisesRegex(
                    ValueError, "two-qubit gates or in idle time"
                ):
                    written(c, laid(piece, line))

        self.both(check)

    def test_literal_and_depolarize(self):
        """'XX' and 'YY' are that Pauli on every pair; 'depolarize' is the 15 two-qubit Paulis at strength / 15."""

        def check(b):
            c = basis(read(Circuit(4).CX(0, 1, 2, 3), 0, 1, 2, 3), b)
            self.assertEqual(
                pairs(c, laid(Crosstalk(0.3, pauli="XX")))[(1, 2)][1:],
                ((((3, 0), (3, 1)),), (0.3,)),
            )
            self.assertEqual(
                pairs(c, laid(Crosstalk(0.3, pauli="YY")))[(1, 2)][1:],
                ((((4, 0), (4, 1)),), (0.3,)),
            )
            _at, ops, w = pairs(c, laid(Crosstalk(0.3, pauli="depolarize")))[(1, 2)]
            self.assertEqual(len(set(ops)), 15)
            np.testing.assert_allclose(w, 0.02)

        self.both(check)

    def test_place_when_layers_interleave(self):
        """
        When one qubit's next op is listed before the other's gate of the layer, each qubit's
        Pauli moves through exactly the ops it commutes with: the frame ZZ goes before the
        later gate (it commutes with it), YY after the H the earlier qubit meets (H Y H = -Y);
        either acts as if right after both gates. depolarize commutes with neither gate nor H
        and has no place: an error.
        """
        c = read(Circuit(4).Z(0, 1).H(2, 3).CX(0, 1).H(1).CX(2, 3).H(1).H(2, 3), 0, 1, 2, 3)

        def check(b):
            cb = basis(c, b)
            s = schedule(cb)
            two = np.flatnonzero(s.b != NONE)
            self.assertEqual(s.layer[two[0]], s.layer[two[1]])
            for pauli, row in (("ZZ", two[0]), ("YY", two[1])):
                with self.subTest(pauli=pauli):
                    noise = laid(Crosstalk(0.2, pauli=pauli).after("2q"))
                    got = pairs(cb, noise)
                    self.assertEqual(set(got), {(1, 2)})
                    self.assertEqual(got[(1, 2)][0], int(row))
                    self.assertMechanisms(mechanisms(cb, noise), [(f32(0.2), (1, 2))])
            with self.assertRaisesRegex(ValueError, "commute"):
                written(cb, laid(Crosstalk(0.2, pauli="depolarize")))

        self.both(check)

    def test_place_when_the_later_qubit_was_busy_late(self):
        """
        The memories' case: q1 is a CX target and its next CX has it as control, so its X may
        not pass that; q2's gate of the same layer is listed after it and after q2's own gate
        of the layer before. q2's Z goes back past both of its CX (it is their control), and the
        pair lands right after q1's gate, acting as if after both: q1's flip reaches q4 through their CX.
        """
        c = read(Circuit(6).H(2, 3, 5).tick().X(1).CX(0, 1).CX(1, 4).CX(2, 5).CX(2, 3).H(2, 3, 5), *range(6))
        near = Layout(6, [(1, 2)])

        def check(b):
            cb = basis(c, b)
            s = schedule(cb)
            two = np.flatnonzero(s.b != NONE)
            self.assertEqual(len(two), 4)
            self.assertEqual(s.layer[two[0]], s.layer[two[3]])
            self.assertLess(s.layer[two[2]], s.layer[two[3]])
            got = pairs(cb, laid(Crosstalk(0.2), near))
            self.assertEqual(set(got), {(1, 2)})
            self.assertEqual(got[(1, 2)][0], int(two[0]))
            self.assertMechanisms(mechanisms(cb, laid(Crosstalk(0.2), near)), [(f32(0.2), (1, 2, 4))])

        self.both(check)

    def test_idle_rate(self):
        """idle(): two neighbours that both wait through a pair gate's layer (one step of it) flip together at `strength` (ZZ an X readout, XX a Z one); the busy qubits never."""
        c = read(Circuit(4).X(0, 1, 2, 3).tick().CX(0, 1).tick().X(0, 1, 2, 3), 0, 1, 2, 3)

        def check(b):
            for pauli in ("ZZ", "XX"):
                got = mechanisms(basis(c, b), laid(Crosstalk(0.2, pauli=pauli).idle()))
                self.assertMechanisms(got, [] if (pauli == "ZZ") == (b == "Z") else [(f32(0.2), (2, 3))])

        self.both(check)

    def test_idle_per_unit_time(self):
        """
        In idle time the strength is a pair's error over one step of the pair gates (`step`: here a CX, 100 ns), and the
        same rate acts per unit time: a pair waiting t takes XX at (1 - (1 - 2p)^(t / step)) / 2, the 15 at (15/16)(1 -
        (1 - 16 p / 15)^(t / step)). A wait cut in parts by ticks takes one site a part, and their lambdas multiply to the
        one of the whole wait: the total over a wait is the rate per unit time times the wait, however it is cut. The map
        prices XX on 2 and 3 at (1 - lambda) / 2 of the whole wait.
        """
        p, apart = 0.05, Layout(4, [(0, 1), (2, 3)])
        for wait, parts in ((0.0, 1), (5e-8, 1), (2.5e-7, 3), (1e-6, 4)):
            c = Circuit(4).X(0, 1, 2, 3).tick().CX(0, 1).tick()
            for _ in range(parts):
                c.X(0, 1).tick(wait / parts)
            c = read(c.CX(0, 1).tick().X(0, 1, 2, 3), 0, 1, 2, 3)
            held = 2e-7 + parts * 3e-8 + wait
            for pauli, f in (("XX", 2.0), ("depolarize", 16 / 15)):
                with self.subTest(wait=wait, parts=parts, pauli=pauli):
                    piece = laid(Crosstalk(p, pauli=pauli), apart)
                    self.assertAlmostEqual(Crosstalk(p).step(schedule(c.noise(piece))), 1e-7)
                    _s, blocks = written(c.noise(piece), piece)
                    w = np.concatenate(
                        [blk.weights.sum(axis=1) for blk in blocks if blk.b is not None and (blk.a == 2).all()]
                    )
                    self.assertGreaterEqual(len(w), 2 + parts)
                    lam = 1.0 - f * p
                    np.testing.assert_allclose(np.prod(1.0 - f * w), lam ** (held / 1e-7), rtol=1e-6)
                    if pauli == "XX":
                        got = [(q, d) for q, d in mechanisms(c, piece) if 2 in d]
                        self.assertEqual([d for _q, d in got], [(2, 3)])
                        self.assertAlmostEqual(
                            got[0][0] / ((1.0 - lam ** (held / 1e-7)) / 2),
                            1.0,
                            places=5,
                        )

    def test_spill(self):
        """spill(): a CX spills a fully random pair error onto each of its qubits' idle neighbours at strength * falloff, the 15 Paulis at equal odds; 0 and 3, three hops apart, wait together through the CX: one step of it."""
        c = read(Circuit(4).X(0, 1, 2, 3).tick().CX(1, 2).tick().X(0, 1, 2, 3), 0, 1, 2, 3)

        def check(b):
            got = pairs(basis(c, b), laid(Crosstalk(0.3, range=2, shape="exp").spill("CX")))
            want = {(1, 0): 1, (1, 3): 2, (2, 0): 2, (2, 3): 1, (0, 3): 3}
            self.assertEqual(set(got), set(want))
            for pair, hops in want.items():
                self.assertEqual(len(set(got[pair][1])), 15)
                np.testing.assert_allclose(got[pair][2], 0.3 * np.exp(-hops / 2) / 15)

        self.both(check)

    def test_zero_writes_nothing(self):
        """Crosstalk(0) and Drift(0) write nothing, at the gates and in idle time: the program's bytes are those without them."""

        def check(b):
            c = Circuit(4).X(0, 1, 2, 3).tick().CX(0, 1).tick().CX(0, 1, 2, 3).tick()
            c = basis(read(c.X(0, 1, 2, 3), 0, 1, 2, 3), b)
            _s, both = written(c, laid(Crosstalk(0.1)))
            self.assertEqual(len([blk for blk in both if blk.b is not None and len(blk.at)]), 2)
            self.assertEqual(c.noise(laid(Crosstalk(0.0))).program().n_sites, 0)
            want = c.noise(laid(Depolarize(2e-3))).program().arrays()
            got = c.noise(laid(Depolarize(2e-3) + Crosstalk(0.0) + Drift(0.0))).program().arrays()
            self.assertEqual(
                {k: bytes(v) for k, v in got.items()},
                {k: bytes(v) for k, v in want.items()},
            )

        self.both(check)

    def test_vary(self):
        """vary(0.5) moves each strength, a per-pair dict pair by pair, within 50%."""
        for piece in (
            Crosstalk(0.01),
            Crosstalk({(0, 1): 0.01, (1, 2): 0.02}),
            Drift(2.0),
        ):
            with self.subTest(piece=repr(piece)):
                old, new = piece.numbers(), Noise(piece).vary(0.5, seed=7).numbers()
                ratio = new / old
                self.assertTrue(((ratio >= 0.5 - 1e-12) & (ratio <= 1.5 + 1e-12)).all())
                self.assertTrue((new != old).any())

    def test_one_coin(self):
        """Hadamard conjugation: literal XX becomes the ZZ of a CZ's frame, YY stays YY, the CX frame swaps with the reversed CX."""

        def branches(program):
            a = program.arrays()
            return (
                np.frombuffer(bytes(a["branch_ops"]), "<u4").tolist(),
                np.frombuffer(bytes(a["branch_w"]), "<f4").tolist(),
            )

        def prog(c, pauli):
            return c.noise(laid(Crosstalk(0.1, pauli=pauli))).program()

        cz = read(Circuit(4).CZ(0, 1, 2, 3), 0, 1, 2, 3)
        cx = read(Circuit(4).CX(0, 1, 2, 3), 0, 1, 2, 3)
        xc = read(Circuit(4).CX(1, 0, 3, 2), 0, 1, 2, 3)
        self.assertEqual(branches(swap_xz(prog(cz, "XX"))), branches(prog(cz, "ZZ")))
        self.assertEqual(branches(swap_xz(prog(cz, "YY"))), branches(prog(cz, "YY")))
        self.assertEqual(branches(swap_xz(prog(cx, "ZZ"))), branches(prog(xc, "ZZ")))


class DriftTests(Case):
    def test_shapes(self):
        """Gate k's error weights are p/3 * (1 + strength * g(t_k)) for linear, exp, step and a negative strength; a step leaves the sites before `at` at their rate and puts those from `at` on at 1 + strength."""

        def check(b):
            c = basis(chain(), b)
            s = schedule(c)
            gates = s.t0[(s.kind == 0) & np.isin(s.code, (3, 5))]
            between = (gates[0] + gates[1]) / 2
            for drift in (
                Drift(3.0),
                Drift(1.0, "exp", over=2e-6),
                Drift(4.0, "step", at=1.5e-6),
                Drift(4.0, "step", at=between),
                Drift(-0.8),
            ):
                with self.subTest(drift=repr(drift)):
                    _s, blocks = written(c, Depolarize(P).after("X", "Z") + drift)
                    t = s.t0[np.concatenate([blk.at for blk in blocks])]
                    np.testing.assert_allclose(t, gates)
                    w = np.concatenate([blk.weights for blk in blocks])
                    np.testing.assert_allclose(
                        w,
                        np.broadcast_to(P / 3 * multiplier(drift, t, s.duration)[:, None], w.shape),
                    )
            self.assertEqual((int((gates < between).sum()), int((gates >= between).sum())), (1, 2))

        self.both(check)

    def test_on_and_of(self):
        """Drift(...).on(1) turns qubit 1 bad, a pair site with it too, and leaves qubit 0 at its rate; of= scales only the pieces it names."""

        def check(b):
            c = basis(read(Circuit(2).X(0, 1), 0, 1), b)
            _s, blocks = written(c, Depolarize(P).after("X", "Z") + Drift(4.0, "step").on(1))
            qubit = np.concatenate([blk.a for blk in blocks])
            w = np.concatenate([blk.weights for blk in blocks])
            self.assertEqual(sorted(qubit.tolist()), [0, 1])
            np.testing.assert_allclose(w, np.where(qubit == 1, 5.0, 1.0)[:, None] * np.full(w.shape, P / 3))
            cx = basis(read(Circuit(2).CX(0, 1), 0, 1), b)
            _s, blocks = written(cx, Depolarize(0.0, P) + Drift(4.0, "step").on(1))
            ((pair,),) = [blk.weights for blk in blocks if blk.b is not None]
            np.testing.assert_allclose(pair, 5.0 * P / 15)
            noise = Depolarize(P).after("X", "Z") + Dephase(P).after("X", "Z") + Drift(1.0, "step", of="dephase")
            _s, blocks = written(basis(chain(), b), noise)
            self.assertEqual(
                {blk.piece.key for blk in blocks if len(blk.at)},
                {"depolarize", "dephase"},
            )
            for blk in blocks:
                np.testing.assert_allclose(blk.weights, P / 3 if blk.piece.key == "depolarize" else 2 * P)

        self.both(check)

    def test_limits(self):
        """A drift past rate 1 or below 0 is an error naming the piece; a strength below -1 is refused."""
        with self.assertRaises(ValueError):
            Drift(-1.5)

        def check(b):
            c = basis(chain(), b)
            with self.assertRaisesRegex(ValueError, "Depolarize"):
                written(c, Depolarize(0.3).after("X", "Z") + Drift(100.0, "step"))
            with self.assertRaises(ValueError):
                written(c, Depolarize(P).after("X", "Z") + Drift(-1.0, over=1e-6))

        self.both(check)

    def test_signed_tables_are_refused(self):
        """
        A signed table scaled by m is (1 - m) id + m E, not the channel at m times its rate
        (exact AD past m = 1 is not completely positive):
        refused where the drift reaches it. T1 as a reset drifts exactly: its rates times m.
        """

        def check(b):
            c = basis(chain(), b)
            s = schedule(c)
            with self.assertRaisesRegex(ValueError, "signed"):
                written(c, AD(1e-4) + Drift(1.0))
            written(c, AD(1e-4) + Drift(1.0, "step", at=2 * s.duration))
            _s, plain = written(c, AD(1e-4).positive())
            _s, drifted = written(c, AD(1e-4).positive() + Drift(1.0))
            self.assertEqual(len(plain), len(drifted))
            for p, d in zip(plain, drifted):
                t = np.append(s.t0, s.duration)[p.at]
                np.testing.assert_allclose(
                    d.weights,
                    p.weights * multiplier(Drift(1.0), t, s.duration)[:, None],
                )

        self.both(check)
