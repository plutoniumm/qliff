"""Leakage, Loss, Coupler, Off and Dead, exactly: the program each writes, its rules at chances of 0 and 1, _LeakySimulator gate by gate, refusals, lost masks on Shots and Sim, and the map of a failed gate."""

import os
import random
import tempfile
import warnings
from collections import Counter

import numpy as np

from qliff import Circuit, Shots, _abi, _core
from qliff.codes import surface
from qliff.decoders import Decoder, mwpm
from qliff.devices import Device
from qliff.errors import Unsupported
from qliff.noise import (
    AD,
    Coupler,
    Dead,
    Depolarize,
    Drift,
    Leakage,
    Level,
    Loss,
    Off,
    Readout,
)
from qliff.noise.decomp import rotation_cores
from qliff.noise.leakage import _LeakageModel, _LeakySimulator
from qliff.sim import Sim
from qliff.simulator import GATES_1, GATES_2, Simulator

from .._kit import lattice, pairs
from .._nleak import (
    array,
    check,
    coupled,
    coupler_law,
    held,
    hop_twice,
    kicked,
    kinds,
    kinds_law,
    leak_ops,
    one,
    pair,
    partners,
)
from ..harness import BASES, Case, f32, zoo

PAIR_B, PAIR_A, ANY, LOSS, MISS = (
    0,
    1,
    3,
    4,
    9,
)


def tile(row, n):
    return np.tile(row, (n, 1))


def twice(basis, excited=True):
    c = Circuit(1)
    if excited:
        c.X(0)
    if basis == "X":
        return c.H(0).MX(0).Z(0).MX(0)

    return c.M(0).X(0).M(0)


def same_bytes(a, b) -> bool:
    return {k: bytes(v) for k, v in a.arrays().items()} == {k: bytes(v) for k, v in b.arrays().items()}


def without(c, pair):
    out = Circuit(c.num_qubits)
    for name, targets, arg in c.instructions:
        if name in ("CX", "CZ", "SWAP"):
            t = list(targets)
            keep = [q for i in range(0, len(t), 2) for q in t[i : i + 2] if set(t[i : i + 2]) != set(pair)]
            if keep:
                out.append(name, keep, arg)
        else:
            out.append(name, targets, arg)
    for recs in c.detectors:
        out.detector(*recs)
    for i, recs in c.observables:
        out.observable(i, *recs)

    return out


def leaked(seed=0, **kw):
    sim = _LeakySimulator(3, seed=seed, model=_LeakageModel(**kw))
    sim._set_leak(1, True)

    return sim


class LeakageTests(Case):
    def test_program_arrays(self):
        """The program carries the numbers given: ways in, their rates, [seep, read1, reset_clear] per qubit, kick tables."""

        def run(basis):
            rounds = 3
            piece = Leakage(
                0.02,
                seep=0.1,
                read1=0.3,
                reset_clear=0.7,
                measure=0.05,
                phi=0.4,
                twirl=True,
                site="control",
            )
            p = check(basis, rounds).noise(piece).program()
            self.assertTrue(p.has_leak)
            self.assertEqual(p.path(), "shot")
            rate = array(p, "leak_rate", "f4")
            leak = leak_ops(p)
            how = leak[:, 0] >> 8
            at_pair, meas = leak[how == PAIR_A], leak[how == 2]
            self.assertEqual(len(at_pair), 2 * rounds, "one way in before every pair gate")
            self.assertEqual(set(at_pair[:, 1].tolist()), {1}, "the control leaks")
            self.assertTrue(np.allclose(rate[at_pair[:, 3]], f32(0.02), rtol=1e-15))
            self.assertEqual(len(meas), rounds - 1)
            self.assertTrue(np.allclose(rate[meas[:, 3]], f32(0.05), rtol=1e-15))
            self.assertEqual(len(leak), 3 * rounds - 1)
            self.assertTrue(np.allclose(array(p, "leak_q", "f8", (-1, 3)), [0.1, 0.3, 0.7]))

            kick = array(p, "leak_kick", "u4", (-1, 2))
            ptr, w = array(p, "table_ptr", "u4"), array(p, "branch_w", "f4")
            bptr, bops = array(p, "branch_ptr", "u4"), array(p, "branch_ops", "u4", (-1, 2))
            for col, pauli in (
                (0, 3),
                (1, 5),
            ):
                for t in kick[:, col].tolist():
                    self.assertEqual(ptr[t + 1] - ptr[t], 1)
                    self.assertAlmostEqual(float(w[ptr[t]]), f32(np.sin(0.2) ** 2))
                    self.assertEqual(bops[bptr[ptr[t]] : bptr[ptr[t] + 1]].tolist(), [[pauli, 0]])

            p = check(basis, rounds).noise(piece.set(twirl=False)).program()
            ptr, w = array(p, "table_ptr", "u4"), array(p, "branch_w", "f4")
            t = int(array(p, "leak_kick", "u4", (-1, 2))[0, 1])
            self.assertTrue(np.allclose(w[ptr[t] : ptr[t + 1]], [x for x, _core in rotation_cores(0.4)[1:]]))

            persist = check(basis).noise(Leakage(0.02, persist=False, seep=0.3)).program()
            self.assertTrue(
                np.allclose(array(persist, "leak_q", "f8", (-1, 3))[:, 0], 1.0),
                "persist=False is seep 1",
            )

        self.both(run)

    def test_aiming(self):
        """Leakage has a way in before every pair gate and Loss one after every gate on each of its qubits. after(), at(), idle(), on() and zone() move them, and two Loss pieces that refill alike are one loss."""

        def run(basis):
            c, gate = check(basis), "CX" if basis == "X" else "CZ"
            ways = lambda noise, c=c: leak_ops(c.noise(noise).program())  # noqa: E731
            self.assertEqual((len(ways(Leakage(0.1))), len(ways(Leakage(0.1).after(gate)))), (6, 6))
            self.assertFalse(c.noise(Leakage(0.1).after("H")).program().has_leak)
            self.assertEqual(
                ways(Leakage(0.1).on(2))[:, 2].tolist(),
                [2, 2, 2],
                "the target of every second gate",
            )
            on = ways(Leakage(0.1).on((0, 1)))
            self.assertEqual(
                (len(on), {tuple(sorted(r)) for r in on[:, 1:3].tolist()}),
                (3, {(0, 1)}),
            )

            c = check(basis, 2)
            ways = lambda noise: leak_ops(c.noise(noise).program(), LOSS)  # noqa: E731
            prep = 2 if basis == "Z" else 4
            self.assertEqual(len(ways(Loss(0.1))), prep + 12 + (2 if basis == "X" else 0))
            self.assertEqual(len(ways(Loss(0.1).after("2q"))), 8)
            self.assertEqual(len(ways(Loss(0.1).at("measure"))), 4)
            self.assertEqual(len(ways(Loss(0.1).at("reset"))), 2)
            on = ways(Loss(0.1).on(1))
            self.assertEqual((len(on), set(on[:, 1].tolist())), (8, {1}))
            self.assertGreater(len(ways(Loss(per_second=10.0))), 0)
            self.assertEqual(
                len(ways(Loss(0.1).idle())),
                0,
                "a rate is per operation: idle time takes per_second",
            )
            self.assertEqual(
                len(ways(Loss(0.1, refill=0.5).after("2q") + Loss(0.2, refill=0.5).at("measure"))),
                8 + 4,
            )

            c = Circuit(3).X(0, 1, 2)
            if basis == "X":
                c.H(0, 1, 2)
            for _ in range(2):
                c.CZ(1, 0).tick().CZ(1, 2).tick()
            c.M(0, 1, 2)
            self.assertEqual(
                len(leak_ops(c.noise(Loss(0.1).zone()).program())),
                12,
                "4 layers of one gate, 3 qubits in play at each",
            )
            self.assertEqual(len(leak_ops(c.noise(Loss(0.1).after("2q")).program())), 8)
            p = c.noise(Loss(0.1).zone().on(0)).program()
            way = leak_ops(p)
            self.assertEqual(
                (len(way), set(way[:, 1].tolist())),
                (4, {0}),
                "qubit 0 waits through layers 2 and 4",
            )
            self.assertTrue(np.array_equal(array(p, "leak_rate", "f4")[way[:, 3]], np.full(4, f32(0.1))))

        self.both(run)

    def test_numbers_land_on_their_ways_in(self):
        """Every number lands on its own ways in: a rate per pair or per leaking qubit, a site per pair, `blind` and `start`, and per_second as 1 - exp(-per_second dt) beside a gate's rate."""

        def run(basis):
            grid = np.zeros((4, 4))
            grid[2, 3] = 0.4
            for rate in ({(0, 1): 0.0, (2, 3): 0.4}, grid, [0.0, 0.0, 0.0, 0.4]):
                p = pair(basis, 2).noise(Leakage(rate)).program()
                way = leak_ops(p)
                self.assertEqual(way[:, 1:3].tolist(), [[2, 3]], "a rate of 0 writes no way in")
                self.assertEqual(float(array(p, "leak_rate", "f4")[way[0, 3]]), f32(0.4))
            hows = lambda noise: sorted(
                (leak_ops(pair(basis).noise(noise).program())[:, 0] >> 8).tolist()
            )  # noqa: E731
            self.assertEqual(hows(Leakage(0.3, site="either")), [PAIR_B, PAIR_A])
            self.assertEqual(hows(Leakage(0.3, site={(0, 1): 0})), [PAIR_A])
            for noise, n in ((Leakage(blind=0.2), 2), (Leakage(start=0.25), 2)):
                p = pair(basis, excited=(False, False)).noise(noise).program()
                way = leak_ops(p)
                self.assertEqual(
                    ((way[:, 0] >> 8).tolist(), sorted(way[:, 1].tolist())),
                    ([ANY] * n, [0, 1]),
                )
                self.assertTrue(
                    np.array_equal(
                        array(p, "leak_rate", "f4")[way[:, 3]],
                        np.full(n, f32(max(noise.blind, noise.start))),
                    )
                )
            slow = Circuit(1).X(0).tick().X(0).tick().X(0).M(0)
            way = leak_ops(slow.noise(Leakage(per_second=1e3)).program())
            self.assertTrue(len(way) > 0 and set((way[:, 0] >> 8).tolist()) == {ANY})

            c = Circuit(2).X(0, 1)
            if basis == "X":
                c.H(0, 1)
            c.tick(2e-3)
            if basis == "X":
                c.H(0, 1)
            p = c.M(0, 1).noise(Loss(per_second=[100.0, 0.0]).idle()).program()
            way = leak_ops(p, LOSS)
            self.assertEqual(way[:, 1].tolist(), [0])
            self.assertEqual(float(array(p, "leak_rate", "f4")[way[0, 3]]), f32(-np.expm1(-0.2)))
            p = Circuit(2).X(0, 1).M(0, 1).noise(Loss([0.1, 0.0], per_second=[0.0, 1e6]).after("X")).program()
            way = leak_ops(p, LOSS)
            self.assertEqual(way[:, 1].tolist(), [0, 1])
            self.assertTrue(
                np.array_equal(
                    array(p, "leak_rate", "f4")[way[:, 3]],
                    f32([0.1, -np.expm1(-1e6 * 30e-9)]),
                )
            )

        self.both(run)

    def test_a_zero_rate_writes_nothing(self):
        """Leakage(0), Loss(0) and a Coupler at rate 0 leave the circuit's program bytes alone."""

        def run(basis):
            c = surface(3).memory(2, basis=basis)
            for noise in (
                Leakage(0.0, phi=0.3),
                Loss(0.0, refill=0.5),
                Coupler(0.0, 1e-6, zz=0.01),
            ):
                with self.subTest(noise=repr(noise)):
                    self.assertTrue(same_bytes(c.noise(noise).program(), c.program()))

        self.both(run)

    def test_ways_in(self):
        """At rate 1 a pair gate leaks the named qubit of a pair in |11> and the other falls to |0>, and never leaks one in |00>. `either` leaks the target first, a dict by pair the qubit it names, `blind` both whatever their state, and `start` a qubit before its first op."""

        def run(basis):
            for site, leaker in (("target", 1), ("control", 0)):
                for read1 in (0.0, 1.0):
                    want = np.zeros(2)
                    want[leaker] = read1
                    rec = pair(basis).noise(Leakage(1.0, read1=read1, site=site)).sample(256, seed=8).records
                    self.assertTrue(np.array_equal(rec, tile(want, 256)), (site, read1))
                rec = (
                    pair(basis, excited=(False, False))
                    .noise(Leakage(1.0, read1=1.0, site=site))
                    .sample(256, seed=9)
                    .records
                )
                self.assertEqual(int(rec.sum()), 0, "nothing leaks from |00>")
            for noise, want in (
                (Leakage(1.0, site="either", read1=1.0), [0, 1]),
                (Leakage(1.0, site={(0, 1): 0}, read1=1.0), [1, 0]),
            ):
                self.assertTrue(
                    np.array_equal(
                        pair(basis).noise(noise).sample(256, seed=1).records,
                        tile(want, 256),
                    )
                )
            rec = pair(basis, excited=(False, False)).noise(Leakage(blind=1.0, read1=1.0)).sample(256, seed=3).records
            self.assertTrue(np.array_equal(rec, tile([1, 1], 256)), "blind leaks both from |00>")
            rec = one(basis).noise(Leakage(start=1.0, read1=0.0)).sample(256, seed=4).records
            self.assertEqual(int(rec.sum()), 0, "out from the start: its 1 reads read1 = 0")

        self.both(run)

    def test_reads_and_clears(self):
        """`measure=1` leaks a qubit that reads 1 and never one that reads 0, `persist=False` returns it at the end of its gate, R and MR return it with `reset_clear`, and an M with `clear`, all at chances of 0 and 1."""

        def run(basis):
            rec = twice(basis).noise(Leakage(0.0, measure=1.0, read1=1.0)).sample(256, seed=5).records
            self.assertTrue(
                np.array_equal(rec, tile([1, 1], 256)),
                "read 1, leaked, reads read1 = 1",
            )
            rec = twice(basis, excited=False).noise(Leakage(0.0, measure=1.0, read1=0.0)).sample(256, seed=6).records
            self.assertTrue(np.array_equal(rec, tile([0, 1], 256)), "a 0 never leaks")
            for persist in (False, True):
                leaks = pair(basis).noise(Leakage(1.0, persist)).sample(256, seed=11, truth=True).truth.leaks
                self.assertEqual(len(leaks), 256)
                self.assertTrue(
                    bool(((leaks[:, 3] >= 0) == (not persist)).all()),
                    f"persist={persist}",
                )
            for clear in (0.0, 1.0):
                for c, want in (
                    (Circuit(1).R(0).X(0).M(0), [clear]),
                    (Circuit(1).MR(0).X(0).M(0), [0, clear]),
                ):
                    rec = c.noise(Leakage(start=1.0, read1=0.0, reset_clear=clear)).sample(256, seed=7).records
                    self.assertTrue(
                        np.array_equal(rec, tile(want, 256)),
                        (c.instructions[0][0], clear),
                    )

        self.both(run)

    def test_clear_at_measure(self):
        """clear= returns a leaked qubit at an M as at a reset (reset_clear alone leaves it out): its next read sees |0>."""
        c = Circuit(2).X(0, 1).CZ(0, 1).M(1).M(1)
        for clear, second in ((None, 1), (0.0, 1), (1.0, 0)):
            rec = (
                c.noise(Leakage(1.0, read1=1.0, **({} if clear is None else {"clear": clear})))
                .sample(256, seed=14)
                .records
            )
            self.assertTrue(np.array_equal(rec, tile([1, second], 256)), f"clear={clear}")

    def test_classes_follow_their_own_rules(self):
        """Two Leakage pieces, or Loss beside them, are two kinds of stay: each qubit that is out follows the rules of the piece that took it out, and its stay ends with `seep` per pair gate (at 1 after the first, at 0 never)."""

        def run(basis):
            c = Circuit(2)
            if basis == "X":
                c.H(0, 1).H(0, 1)
            c.M(0, 1).R(0, 1).M(0, 1)
            noise = Leakage(start=1.0, read1=0.0, reset_clear=1.0).on(0) + Leakage(
                start=1.0, read1=1.0, reset_clear=0.0
            ).on(1)
            rec = c.noise(noise).sample(512, seed=7).records
            self.assertTrue(np.array_equal(rec, tile([0, 1, 0, 1], 512)))
            self.assertEqual(
                len(array(c.noise(noise).program(), "leak_q", "<f8")),
                2 * 2 * 3,
                "2 classes x 2 qubits",
            )
            three = check(basis, 2)
            for noise in (
                Loss(0.1) + Leakage(0.1),
                Leakage(0.1) + Loss(0.1),
                Loss(0.1, refill=0.5) + Loss(0.1).at("measure"),
            ):
                self.assertEqual(
                    len(array(three.noise(noise).program(), "leak_q", "<f8")),
                    2 * 3 * 3,
                    repr(noise),
                )
            c = Circuit(2)
            for _ in range(6):
                (c.CX if basis == "X" else c.CZ)(0, 1)
            c.M(0)
            for seep in (0, 1):
                rec = c.noise(Leakage(start=1.0, read1=0.0, seep=seep).on(0)).sample(256, seed=8).records
                self.assertTrue(np.array_equal(rec, tile([seep], 256)), f"seep={seep}")

        self.both(run)

    def test_hops(self):
        """`hop=1` moves the leak to an excited partner (|2, 1> -> |1, 2>), keeps it beside an unexcited one, and returns a leaked CX target in |->. Carried along, a hopped leak hops back, and `onward=0` makes it a class of its own that stays."""

        def run(basis):
            for excited, want in ((True, [1, 0]), (False, [0, 0])):
                c = pair(basis, excited=(False, excited))
                rec = c.noise(Leakage(start=1.0, read1=0.0, hop=1.0).on(0)).sample(256, seed=10).records
                self.assertTrue(np.array_equal(rec, tile(want, 256)), excited)
            c = Circuit(2).X(0)
            c = (c.CX(0, 1).H(1) if basis == "X" else c.CZ(0, 1)).M(0, 1)
            rec = c.noise(Leakage(start=1.0, read1=0.0, hop=1.0).on(1)).sample(256, seed=20).records
            self.assertTrue(np.array_equal(rec, tile([0, 1], 256)))
            c = hop_twice(basis)
            for onward, want in ((None, [0, 1]), (1.0, [0, 1]), (0.0, [1, 0])):
                rec = c.noise(Leakage(start=1.0, read1=0.0, hop=1.0, onward=onward).on(0)).sample(256, seed=30).records
                self.assertTrue(np.array_equal(rec, tile(want, 256)), onward)
            self.assertEqual(
                array(
                    c.noise(Leakage(start=1.0, hop=0.4, onward=0.0).on(0)).program(),
                    "leak_hop_to",
                    "<u4",
                ).tolist(),
                [1, 1],
            )
            self.assertEqual(
                len(
                    array(
                        c.noise(Leakage(start=1.0, hop=0.4).on(0)).program(),
                        "leak_hop_to",
                        "<u4",
                    )
                ),
                0,
            )

        self.both(run)

    def test_kicks(self):
        """A kick's table is the turn by `phi` then the axis Pauli with f = (1 - exp(-spread^2 / 2)) / 2. An angle drawn per stay is held for every kick of it, an angle by pair turns that partner only, and quarter turns, spreads and twirls give plain shots where other angles are signed."""

        def run(basis):
            for phi, spread in ((0.0, 0.7), (np.pi, 1.1), (np.pi / 2, float("inf"))):
                f = -0.5 * np.expm1(-0.5 * spread * spread)
                want = {0.0: [f, 0, 0], np.pi: [1 - f, 0, 0], np.pi / 2: [0, 1 - f, f]}[phi]
                c = kicked(basis, 2).noise(Leakage(start=1.0, phi=phi, spread=spread).on(0))
                p = c.program()
                ptr, w = array(p, "table_ptr", "u4"), array(p, "branch_w", "f4")
                t = int(array(p, "leak_kick", "u4", (-1, 2))[0, int(basis == "Z")])
                self.assertTrue(
                    np.allclose(w[ptr[t] : ptr[t + 1]], want, rtol=1e-6, atol=0),
                    (phi, spread),
                )
                self.assertTrue(
                    bool((c.sample(64, seed=12).weights == 1.0).all()),
                    "a spread is a mix of Paulis: no sign",
                )
            piece = Leakage(start=1.0, phi=np.pi / 2, spread=0.3)
            self.assertIs(piece.positive(), piece)

            shots = kicked(basis, 2).noise(Leakage(start=1.0, phi={0.0: 0.5, np.pi: 0.5}).on(0)).sample(256, seed=19)
            self.assertEqual(int(shots.records.sum()), 0)
            self.assertTrue(bool((shots.weights == 1.0).all()))
            piece = Leakage(start=1.0, phi={np.pi / 2: 0.8, 0.0: 0.2}, hop=0.5)
            self.assertIs(piece.positive(), piece)
            self.assertEqual(
                len(array(kicked(basis, 2).noise(piece).program(), "leak_pick", "<f8")),
                4,
            )

            c = partners(basis)
            for phi in (
                {(1, 0): np.pi, (1, 2): 0.0},
                {(0, 1): 0.0, (1, 0): np.pi, (2, 1): 0.0},
            ):
                rec = c.noise(Leakage(start=1.0, phi=phi).on(1)).sample(512, seed=42).records
                self.assertTrue(np.array_equal(rec, tile([1, 0], 512)), phi)
            quarter = Leakage(phi={(1, 0): np.pi / 2, (1, 2): 0.0})
            self.assertIs(quarter.positive(), quarter)
            p = c.noise(Leakage(start=np.array([0.0, 1.0, 0.0]), phi={(1, 0): np.pi, (1, 2): 0.5})).program()
            self.assertEqual(
                len(array(p, "leak_kick_pair", "u4")) // 4,
                4,
                "q1 with q0 and q2, q0 and q2 with q1",
            )

            kw = dict(rate=0.1, seep=0.1, phi=0.3, site="control")
            self.assertTrue(Leakage(**kw).twirl().twirled)
            self.assertIs(Leakage(0.1).positive().twirled, False)
            c = check(basis)
            self.assertTrue(bool((c.noise(Leakage(**kw).twirl()).sample(2000, seed=18).weights == 1.0).all()))
            self.assertGreater(
                float(np.abs(c.noise(Leakage(**kw)).sample(2000, seed=18).weights - 1.0).max()),
                0.0,
            )

        self.both(run)

    def test_modifiers_reach_rates(self):
        """A hidden level named on Leakage (`Level(of="leakage")`) writes its leak modulation, and `Drift(of="loss")` scales a loss rate known ahead so it climbs over the run."""

        def run(basis):
            c = one(basis, "X", "X")
            self.assertIn(
                "leak_mod",
                c.noise(Leakage(start=0.05) + Level((0.5, 1.5), start=(0.5, 0.5), of="leakage")).program().arrays(),
            )
            c = Circuit(1)
            for _ in range(10):
                c.X(0).tick()
            if basis == "X":
                c.H(0).H(0)
            rate = array(
                c.M(0).noise(Loss(0.01) + Drift(1.0, of="loss")).program(),
                "leak_rate",
                "<f4",
            )
            self.assertTrue(bool((np.diff(rate) > 0).all()) and rate[-1] > 1.1 * rate[0], rate)
            self.assertGreaterEqual(rate[0], 0.01)

        self.both(run)

    def test_dem_leaves_leakage_out(self):
        """The detector error model of a noise with leakage is that of the noise without it."""

        def run(basis):
            c, dep = surface(3).memory(2, basis=basis), Depolarize(0.01)
            ha, pa, oa = c.noise(dep + Leakage(0.05, phi=0.3)).dem().check_matrix()
            hb, pb, ob = c.noise(dep).dem().check_matrix()
            self.assertTrue(np.array_equal(ha, hb) and np.array_equal(oa, ob))
            self.assertTrue(np.allclose(pa, pb))

        self.both(run)


class LossTests(Case):
    def test_lost_until_refilled(self):
        """A lost qubit reads 0 under a flag in `lost` at every later read, takes no gate and gives its partner none, and comes back only at an R or MR with `refill` (a damping or readout reset loads no trap)."""

        def run(basis):
            shots = one(basis).noise(Loss(0.3).at("measure")).sample(2000, seed=4)
            self.assertTrue(np.array_equal(shots.records, 1 - shots.lost))
            self.assertEqual(set(shots.counts()), {"1", "2"})
            none = one(basis).sample(8)
            self.assertEqual(
                (none.lost.shape, int(none.lost.sum())),
                ((8, 1), 0),
                "nothing lost: a table of zeros",
            )
            c = Circuit(1).X(0)
            if basis == "X":
                c.H(0)
            c.M(0).M(0).R(0).M(0)
            for refill in (0, 1):
                lost = c.noise(Loss(1.0, refill=refill).after("X")).sample(256, seed=5).lost
                self.assertTrue(
                    np.array_equal(lost, tile([1, 1, 1 - refill], 256)),
                    f"refill={refill}",
                )
            c = Circuit(2).X(1)
            c = (c.H(0).CZ(1, 0).H(0) if basis == "X" else c.CX(1, 0)).M(0, 1)
            self.assertEqual(int(c.sample(64, seed=6).records[:, 0].sum()), 64)
            shots = c.noise(Loss(1.0).after("X")).sample(64, seed=6)
            self.assertTrue(
                np.array_equal(shots.records, tile([0, 0], 64)) and np.array_equal(shots.lost, tile([0, 1], 64))
            )
            for extra in (AD(1e-12).positive(), Readout(0.5, state=1.0)):
                c = one(basis, "Z", "Z").noise(Loss(1.0, refill=1.0).after("X") + extra)
                self.assertEqual(
                    int(c.sample(200, seed=11, records=True).lost.sum()),
                    200,
                    repr(extra),
                )
            c = Circuit(1).X(0).R(0)
            c = (c.H(0) if basis == "X" else c).M(0)
            self.assertEqual(
                int(c.noise(Loss(1.0, refill=1.0).after("X")).sample(200, seed=11).lost.sum()),
                0,
            )

        self.both(run)

    def test_unflagged_and_beside_leakage(self):
        """`unflagged`: an atom out with no flag reads `read1` and is refilled by a reset. Loss and Leakage share a circuit, each with its own rules."""

        def run(basis):
            c = Circuit(2).X(0)
            if basis == "X":
                c.H(0, 1).H(0, 1)
            c.M(0, 1).R(0, 1).M(0, 1)
            noise = Loss(unflagged=1.0, read1=1.0, refill=1.0).at("measure").on(0) + Loss(1.0).at("measure").on(1)
            shots = c.noise(noise).sample(256, seed=14)
            self.assertTrue(np.array_equal(shots.lost, tile([0, 1, 0, 1], 256)))
            self.assertTrue(np.array_equal(shots.records[:, [0, 2]], tile([1, 1], 256)))
            shots = c.noise(Loss(1.0).at("measure").on(1) + Leakage(start=1.0, read1=0.0).on(0)).sample(256, seed=15)
            self.assertTrue(np.array_equal(shots.lost, tile([0, 1, 0, 1], 256)))
            self.assertTrue(np.array_equal(shots.records[:, 0], np.zeros(256)))

        self.both(run)

    def test_by_state_and_flags(self):
        """`Loss(one=r)` loses only |1>, keeps a survivor's state, and is signed unless `exact=False` or `positive()`. A false flag hides a read as 0, a missed flag lets a lost atom read `read1`, and a lost atom is flagged by the loss rule alone."""

        def run(basis):
            if basis == "Z":
                for prep, lost in ((True, 1), (False, 0)):
                    shots = (
                        (Circuit(1).X(0) if prep else Circuit(1))
                        .M(0)
                        .noise(Loss(one=1.0).at("measure"))
                        .sample(256, seed=34)
                    )
                    self.assertTrue(np.array_equal(shots.lost, tile([lost], 256)), f"|{int(prep)}>")
                for prep in (True, False):
                    shots = (
                        (Circuit(1).X(0) if prep else Circuit(1))
                        .M(0)
                        .noise(Loss(0.1, one=0.3).at("measure"))
                        .sample(2000, seed=34)
                    )
                    self.assertTrue(
                        bool((shots.records[shots.lost[:, 0] == 0, 0] == int(prep)).all()),
                        "a survivor keeps its state",
                    )
            plus = Circuit(1).H(0).X(0).H(0).M(0)
            for piece, signed in (
                (Loss(one=0.3).after("X").on(0), True),
                (Loss(one=0.3, exact=False).after("X").on(0), False),
            ):
                self.assertEqual(piece.signed, signed)
                self.assertEqual(
                    bool((plus.noise(piece).sample(2000, seed=35).weights == 1.0).all()),
                    not signed,
                )
            self.assertFalse(Loss(one=0.3).positive().signed)
            c = Circuit(1).H(0)
            if basis == "X":
                c.H(0)
            shots = c.M(0).M(0).noise(Loss(false_flag=0.2)).sample(2000, seed=36)
            both = (shots.lost == 0).all(1)
            self.assertTrue(bool((shots.records[both, 0] == shots.records[both, 1]).all()))
            self.assertTrue(
                bool((shots.records[shots.lost == 1] == 0).all()),
                "a flagged record reads 0",
            )
            c = Circuit(1).X(0)
            if basis == "X":
                c.H(0).H(0)
            c.M(0).M(0).M(0)
            for missed, flagged in ((0.0, 1), (1.0, 0)):
                shots = c.noise(Loss(1.0, missed=missed, read1=1.0).at("measure").on(0)).sample(256, seed=37)
                self.assertTrue(
                    np.array_equal(shots.lost, tile([flagged] * 3, 256)),
                    f"missed={missed}",
                )
            self.assertTrue(bool((shots.records == 1).all()), "a missed read reads read1")
            shots = c.noise(Loss(1.0, false_flag=0.5).at("measure").on(0)).sample(1024, seed=38)
            self.assertTrue(bool((shots.lost == 1).all()), "no second coin of false_flag")

        self.both(run)

    def test_truth_and_expect(self):
        """The truth names each loss like a leak (it never comes back without a refill), and a lost qubit adds 0 to <P>."""

        def run(basis):
            shots = one(basis).noise(Loss(0.25).at("measure")).sample(4000, seed=12, truth=True)
            leaks = shots.truth.leaks
            self.assertEqual(len(leaks), int(shots.lost.sum()))
            self.assertTrue(bool(((leaks[:, 1] == 0) & (leaks[:, 3] == -1)).all()))
            self.assertTrue(np.array_equal(np.sort(leaks[:, 0]), np.flatnonzero(shots.lost[:, 0])))
            bare = Circuit(1).X(0)
            bare = bare.H(0) if basis == "X" else bare
            for c, want in ((bare, -1.0), (bare.noise(Loss(1.0).after("X")), 0.0)):
                self.assertEqual(c.expect(basis, shots=2000, seed=13, error=True), (want, 0.0))

        self.both(run)


class ShotsTests(Case):
    def test_detectors_are_the_parity_of_what_was_read(self):
        """A detector or observable that names a lost record is flagged and is the parity of its other records; two that miss the same record XOR to the parity around it."""

        def run(basis):
            c = check(basis, rounds=3).noise(Loss(0.2, refill=1.0).on(1))
            shots = c.sample(4000, seed=14)
            rec, lost = shots.records.astype(bool), shots.lost.astype(bool)
            quiet = c.bare().sample(1, seed=0).records[0]
            for name, groups in (
                ("detectors", c.detectors),
                ("observables", [r for _i, r in c.observables]),
            ):
                for j, g in enumerate(groups):
                    g = list(g)
                    self.assertTrue(np.array_equal(getattr(shots, "lost_" + name)[:, j], lost[:, g].any(axis=1)))
                    want = (rec[:, g] & ~lost[:, g]).sum(axis=1) % 2 ^ int(quiet[g].sum() % 2)
                    self.assertTrue(np.array_equal(getattr(shots, name)[:, j], want), f"{name} {j}")
            alone = lost[:, 1] & (lost.sum(axis=1) == 1)
            self.assertGreater(int(alone.sum()), 20)
            self.assertEqual(int((shots.detectors[alone, 1] ^ shots.detectors[alone, 2]).sum()), 0)

        self.both(run)

    def test_a_machines_shots(self):
        """`Shots(circuit, records, lost=mask)` is the simulated shots' twin, with the same tables and masks and one mask per basis for a both-bases experiment. An outcome of 2 in the records is refused."""

        def run(basis):
            c = check(basis, 2).noise(Loss(0.1))
            sim = c.sample(2000, seed=15)
            outcomes = sim.records + 2 * sim.lost
            real = Shots(c, outcomes == 1, lost=outcomes == 2)
            for name in (
                "records",
                "detectors",
                "observables",
                "lost",
                "lost_detectors",
                "lost_observables",
            ):
                self.assertTrue(np.array_equal(getattr(real, name), getattr(sim, name)), name)
            self.assertEqual(real.counts(), sim.counts())
            junk = Shots(c, np.where(outcomes == 2, 1, outcomes), lost=outcomes == 2)
            self.assertTrue(np.array_equal(junk.detectors, sim.detectors))
            for bad in (
                dict(records=outcomes),
                dict(records=outcomes == 1, lost=np.zeros((2000, 1))),
            ):
                with self.subTest(**{k: v.shape for k, v in bad.items()}), self.assertRaises(ValueError):
                    Shots(c, **bad)
            half = sim[::2]
            self.assertTrue(
                np.array_equal(half.lost, sim.lost[::2])
                and np.array_equal(half.lost_detectors, sim.lost_detectors[::2])
            )

        self.both(run)
        exp = surface(3).memory(2).noise(Loss(0.01))
        sim = exp.sample(400, seed=16)
        real = Shots(exp, {b: sim[b].records for b in exp}, lost={b: sim[b].lost for b in exp})
        for b in exp:
            self.assertTrue(
                np.array_equal(real[b].lost, sim[b].lost) and np.array_equal(real[b].detectors, sim[b].detectors)
            )

    def test_decoders_are_given_the_mask(self):
        """A decoder that does not read the mask refuses shots that lost a record a detector names, and decodes them post-selected or read as 0 by name. A decoder that reads the mask is handed it."""

        class Reads(Decoder):
            reads_lost = True

            def decode(self, shots):
                self.seen = shots.lost_detectors

                return np.zeros((len(shots), shots.observables.shape[1]), np.uint8)

        def run(basis):
            shots = surface(3).memory(3, basis=basis).noise(Depolarize(1e-3) + Loss(2e-3)).sample(4000, seed=17)
            self.assertGreater(int(shots.lost_detectors.sum()), 0)
            with self.assertRaises(Unsupported) as e:
                mwpm(shots)
            self.assertIn("zero_lost", str(e.exception))
            kept = shots[~shots.lost.any(axis=1)]
            self.assertEqual(int(kept.lost_detectors.sum()), 0)
            zero = shots.zero_lost()
            self.assertEqual((len(zero), int(zero.lost.sum())), (len(shots), 0))
            self.assertTrue(np.array_equal(zero.detectors, shots.detectors))
            for s in (kept, zero):
                self.assertEqual(len(mwpm(s).predictions), len(s))
            reader = Reads()
            reader(shots)
            self.assertTrue(np.array_equal(reader.seen, shots.lost_detectors))

        self.both(run)

    def test_sim_carries_the_mask(self):
        """`Sim` keeps a lost qubit between pieces and `sim.lost` flags its records, piece by piece; a reset refills only where the piece's noise says so."""

        def run(basis):
            prep = Circuit(2).X(0, 1)
            prep = prep.H(0, 1) if basis == "X" else prep
            read = Circuit(2).H(0, 1).M(0, 1) if basis == "X" else Circuit(2).M(0, 1)
            sim = Sim(2, 500, seed=18)
            sim.run(prep.noise(Loss(1.0).on(1)))
            self.assertEqual(sim.lost.shape, (500, 0))
            rec = sim.run(read)
            self.assertTrue(np.array_equal(sim.lost, tile([0, 1], 500)))
            self.assertTrue(np.array_equal(rec, tile([1, 0], 500)))
            sim.run(Circuit(2).R(1))
            sim.run(read)
            self.assertEqual(int(sim.lost[:, 1].sum()), 500)
            sim.run(Circuit(2).R(1).noise(Loss(0.0, refill=1.0)), on=np.arange(250))
            sim.run(read)
            self.assertTrue(np.array_equal(sim.lost[:, 1], np.arange(500) >= 250))
            sim.run(read, on=np.arange(100))
            self.assertEqual((sim.lost.shape, int(sim.lost.sum())), ((100, 2), 0))

        self.both(run)


class CouplerTests(Case):
    def test_prices_each_gate_at_p_excited(self):
        """`Coupler` prices each gate on the pair at the brute-force P(excited) in the program and in the map, for one kind and for two kinds of their own lifetimes. Two kinds of one lifetime are one kind of the summed rate, and a coupler that forgets at once never spoils a gate."""

        def run(basis):
            gates, rate, flip = 6, 0.2, 0.3
            c = coupled(basis, gates)
            spoil = {"zi" if basis == "X" else "xi": flip}
            noise = Coupler(rate, float("inf"), **spoil)
            _p1, seen = coupler_law(gates, rate, flip)
            program = c.noise(noise).program()
            self.assertEqual(program.path(), "frame")
            self.assertTrue(np.allclose(_abi.from_bytes(program.mean_multipliers(), "<f8"), seen))
            read = c.detector(-1).noise(noise)
            _mech, w, src, exact = read.dem()._structure.terms(read.program())
            w, src = _abi.from_bytes(w, "<f8"), _abi.from_bytes(src, "<i4")
            self.assertTrue(
                np.allclose(w[np.argsort(src)], f32(flip) * seen) and not exact,
                (w, seen),
            )
            self.assertEqual(
                int(c.noise(Coupler(rate, 1e-15, **spoil)).sample(4096, seed=33).records.sum()),
                0,
            )

            rates, memory = (0.15, 0.1), (150e-9, 2e-6)
            rhos = kinds(c, memory)
            self.assertTrue(all(0.0 < r[0] < 0.6 and 0.9 < r[1] < 1.0 for r in rhos), rhos)
            program = c.noise(Coupler(list(rates), list(memory), **spoil)).program()
            self.assertEqual(program.path(), "frame")
            self.assertTrue(
                np.allclose(
                    _abi.from_bytes(program.mean_multipliers(), "<f8"),
                    kinds_law(gates, rates, rhos, flip)[1],
                )
            )
            one_kind = c.noise(Coupler(0.25, 150e-9, **spoil)).program().mean_multipliers()
            two = c.noise(Coupler([0.15, 0.1], [150e-9, 150e-9], **spoil)).program().mean_multipliers()
            self.assertTrue(
                np.allclose(
                    _abi.from_bytes(one_kind, "<f8"),
                    _abi.from_bytes(two, "<f8"),
                    rtol=0,
                    atol=1e-12,
                )
            )

        self.both(run)


class OffTests(Case):
    def test_a_dead_gate_is_the_circuit_without_it(self):
        """p = 1 leaves the gate out of the program, nothing else: the program and its shots are those of the circuit with the gate taken out by hand, bit for bit, on the frame path; every member of the zoo, both bases."""
        for name, exp in zoo().items():
            for basis, c in exp.items() if hasattr(exp, "items") else [("Z", exp)]:
                with self.subTest(code=name, basis=basis):
                    at = pairs(c)[len(pairs(c)) // 2]
                    dead, hand = c.noise(Off(1).on(at)), without(c, at)
                    self.assertEqual(
                        bytes(dead.program().arrays()["ops"]),
                        bytes(hand.program().arrays()["ops"]),
                    )
                    self.assertEqual(dead.program().path(), "frame")
                    np.testing.assert_array_equal(
                        dead.sample(500, seed=3).records,
                        hand.sample(500, seed=3).records,
                    )

    def test_its_gate_error_goes_with_it(self):
        """The pair error the other pieces put right after a gate is scaled by 1 - p on that gate only; one-qubit sites and other gates keep theirs; of= narrows it; both bases."""
        for basis in BASES:
            with self.subTest(basis=basis):
                c = surface(3).memory(2)[basis]
                at = pairs(c)[3]
                for p in (0.25, 1.0):
                    for of, scaled in ((None, True), ("readout", False)):
                        noisy = c.noise(Off(p, of=of).on(at) + Depolarize(0.01, 0.1))
                        a = noisy.program().arrays()
                        ops = _abi.from_bytes(a["ops"], "u4", (-1, 4))
                        w, tp = _abi.from_bytes(a["branch_w"], "f4"), _abi.from_bytes(a["table_ptr"], "u4")
                        tables = ops[(ops[:, 0] & 0xFF) == 2, 3]
                        seen = Counter()
                        for i, t in enumerate(tables.tolist()):
                            piece, _row, qubits = noisy.sites[i]
                            total = w[tp[t] : tp[t + 1]].sum()
                            # the Off table keeps f64 weights (no slot holds a gate's inverse); the rest are 16-bit rows
                            if piece.key == "off":
                                self.assertAlmostEqual(total, p)
                            elif len(qubits) == 2:
                                here = sorted(qubits) == sorted(at)
                                self.assertAlmostEqual(
                                    total,
                                    15 * f32((0.1 * (1 - p) if here and scaled else 0.1) / 15),
                                    msg=(qubits, here),
                                )
                                seen[here] += 1
                            else:
                                self.assertAlmostEqual(total, 3 * f32(0.01 / 3))
                        self.assertEqual(seen[True], 2, "one gate on that pair a round")
                        self.assertGreater(seen[False], 2)

    def test_real_records_fold_as_the_samplers_do(self):
        """Records folded into detectors (real data) agree with the samplers' own bit for bit under a gate that does not happen, at p = 1, p < 1 and p past 1/2 (ibm_kingston's dead couplers). A cz beside a data qubit in a Z state fails as a Z drawn in the frame: no shot is named for a replay."""
        for basis in BASES:
            c = held(basis)
            for noise in (
                Off(1.0).on((0, 1)),
                Off({(0, 1): 1.0, (1, 2): 0.3}) + Depolarize(0.02),
                Off({(0, 1): 0.7, (1, 2): 0.3}) + Depolarize(0.02),
            ):
                with self.subTest(basis=basis, noise=repr(noise)):
                    s = c.noise(noise).sample(4000, seed=3, records=True)
                    real = Shots(c.noise(noise), s.records)
                    np.testing.assert_array_equal(real.detectors, s.detectors)
                    np.testing.assert_array_equal(real.observables, s.observables)
            prog = c.noise(Off({(0, 1): 0.3, (1, 2): 0.7}) + Depolarize(0.02) + Readout(0.01)).program()
            raw = _core.frame_sample(
                prog,
                4000,
                3,
                records=False,
                detectors=True,
                observables=True,
                truth=False,
            )
            self.assertEqual(len(_abi.from_bytes(raw["redo"], np.uint32)), 0, basis)

    def test_a_qubits_gate_by_its_chip_qubit(self):
        """Off({(q,): p}) fails the one-qubit gates of qubit q alone: at p = 1 the gate leaves the program, at p <= 1/2 a Pauli gate fails as that Pauli at p in the map, and past 1/2 it leaves the program and happens at 1 - p. A pair dict leaves one-qubit gates alone, in both bases."""
        for basis in BASES:
            c = Circuit(2)
            for name in (["X"] if basis == "Z" else ["H", "Z", "H"]):
                c.append(name, [0, 1])
            c.append("M", [0, 1])
            c.detector(0)
            c.detector(1)
            gate = "X" if basis == "Z" else "Z"
            on1 = lambda p: int(
                (((p[:, 0] & 0xFF) == 0) & (p[:, 1] == 1)).sum()
            )  # noqa: E731  one-qubit gates on qubit 1
            bare = on1(array(c.program(), "ops", "u4", (-1, 4)))
            for p in (1.0, 0.7, 0.3):
                with self.subTest(basis=basis, p=p):
                    noisy = c.noise(Off({(1,): p}).after(gate))
                    self.assertEqual(noisy.program().path(), "frame")
                    self.assertEqual(
                        on1(array(noisy.program(), "ops", "u4", (-1, 4))),
                        bare - (p > 0.5),
                    )
                    rec = noisy.sample(256, seed=2, records=True).records
                    self.assertTrue(rec[:, 0].all())
                    if p == 1:
                        self.assertFalse(rec[:, 1].any())
                    else:
                        self.assertAlmostEqual(
                            max(prob for prob, *_ in noisy.dem().mechanisms),
                            f32(min(p, 1 - p)),
                            places=9,
                        )
            self.assertTrue(c.noise(Off({(0, 1): 1.0})).sample(256, seed=1, records=True).records.all())

    def test_the_checks_that_become_coins(self):
        """At p = 1 the checks the dead gate makes coins are named (dem.gauge) with a warning, and no mechanism names one but where the map reads a product of them (dem.products), in both bases."""
        from qliff import dem as _dem

        for basis in BASES:
            with self.subTest(basis=basis):
                c = surface(3).memory(3)[basis]
                dead = c.noise(Off(1).on(pairs(c)[5]) + Depolarize(1e-3, 3e-3) + Readout(0.005))
                _dem._STRUCTURES.clear()
                with warnings.catch_warnings(record=True) as w:
                    warnings.simplefilter("always")
                    dem = dead.dem()
                gauge = dem.gauge.tolist()
                self.assertTrue(gauge and any("coins without noise" in str(x.message) for x in w))
                self.assertLessEqual(
                    set(dem.det.tolist()) & set(gauge),
                    set(dem.products),
                    "no mechanism names a coin but a product's",
                )

    def test_a_dead_gate_is_the_gate_left_out(self):
        """At p = 1 the sampler and the map see the circuit without the gate: the same shots, the same map (gauge, products, every mechanism with p > 0) and the same mwpm fails, in both bases."""
        noise = Depolarize(1e-3, 3e-3) + Readout(0.005)
        for basis in BASES:
            with self.subTest(basis=basis):
                c = surface(3).memory(3)[basis]
                at = pairs(c)[0]
                dead, hand = c.noise(Off(1).on(at) + noise), without(c, at).noise(noise)
                a, b = dead.dem(), hand.dem()
                self.assertTrue(a.products, "a dead gate leaves a product of coins that stays put")
                np.testing.assert_array_equal(a.gauge, b.gauge)
                self.assertEqual(
                    {k: v.tolist() for k, v in a.products.items()},
                    {k: v.tolist() for k, v in b.products.items()},
                )
                live = lambda d: {m[1:]: m[0] for m in d.mechanisms if m[0] > 0}  # noqa: E731
                self.assertEqual(live(a).keys(), live(b).keys())
                np.testing.assert_allclose([live(a)[k] for k in live(b)], list(live(b).values()), rtol=1e-12)
                s, t = dead.sample(4000, seed=3), hand.sample(4000, seed=3)
                np.testing.assert_array_equal(s.detectors, t.detectors)
                self.assertEqual(mwpm(s).fails, mwpm(t).fails)

    def test_numbers_and_device(self):
        """p is found, not searched: vary and fit's numbers leave it, set re-rates it, without removes it; a device holds it per coupler with its source and date and saves it."""
        piece = Off(1).on((0, 1))
        noise = piece + Depolarize(0.01)
        self.assertEqual(len(piece.numbers()), 0)
        self.assertEqual(noise.vary(0.5, seed=1).pieces[0].p, 1.0)
        self.assertEqual(noise.set(off=0.5).pieces[0].p, 0.5)
        self.assertEqual(noise.set(off={(0, 1): 0.25}).pieces[0].p, {(0, 1): 0.25})
        self.assertEqual(len(noise.without("off")), 1)
        chip = lattice()
        dev = chip.positive().off((66, 67), source="found from the shots")
        self.assertEqual(dev.pieces[-1].p, {(66, 67): 1.0})
        self.assertEqual(dev.sources[-1]["numbers"], "off.p")
        self.assertEqual(dev.sources[-1]["date"], chip.date)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "dev.json")
            dev.save(path)
            back = Device.load(path)
        self.assertEqual(back.pieces[-1].p, {(66, 67): 1.0})
        self.assertEqual(back.sources[-1], dev.sources[-1])


class DeadTests(Case):
    def test_a_dead_qubits_map(self):
        """`Dead` has no numbers to search, and with its state random too every check a fault on it reaches is a coin of the map (a product of 1 - 2p that is 0), in both bases."""
        told = Depolarize(2e-3, 8e-3) + Readout(0.01) + Level((1.0, 3.0), share=0.5)
        exp, q = surface(3).memory(3), 4
        self.assertEqual(len(Dead((q,)).numbers()), 0)
        for basis in BASES:
            with self.subTest(basis=basis):
                c = exp[basis]
                read = [x for name, t, _a in c.instructions if name in ("M", "MR") for x in t]
                mine = {j for j, x in enumerate(read) if x == q}
                own = [d for d, recs in enumerate(c.detectors) if set(recs) & mine]
                dem = c.noise(told + Dead((q,), state=(q,))).dem()
                law = np.ones(dem.num_detectors)
                for k in range(len(dem.p)):
                    law[dem.det[dem.det_ptr[k] : dem.det_ptr[k + 1]]] *= 1.0 - 2.0 * dem.p[k]
                self.assertTrue(set(own) < set(np.flatnonzero(np.abs(law) < 1e-9).tolist()))


class DeviceTests(Case):
    def test_a_number_file_gives_the_same_program_back(self):
        """A device holds the leakage, loss and coupler numbers (per pair, per qubit, a law of angles, an angle by pair, a zone, a hop that changes class, kinds of coupler, loss by state and its flags) with its source and date. Its number file gives the same program back, in both bases."""
        rate = np.zeros(3)
        rate[1] = 0.02
        spoil = lambda basis: {"zi" if basis == "X" else "xi": 0.3}  # noqa: E731
        devices = (
            (
                kicked,
                3,
                lambda b: (
                    Leakage(
                        rate,
                        site={(1, 0): 0, (1, 2): 2},
                        phi={np.pi / 2: 0.8, 0.0: 0.2},
                        hop=0.2,
                        start=rate,
                    ),
                    Loss(1e-3, unflagged=1e-3, refill=1.0).zone(),
                ),
            ),
            (
                kicked,
                3,
                lambda b: (
                    Leakage(start=0.1, hop=0.3, onward=np.array([0.0, 0.1, 0.0])),
                    Coupler({(0, 1): 0.01}, 2e-6, zz=0.1),
                    Loss(1e-3, one=2e-3, false_flag=1e-3, missed=0.05).zone(),
                ),
            ),
            (coupled, 6, lambda b: (Coupler([0.15, 0.1], [150e-9, 2e-6], **spoil(b)),)),
            (
                lambda b, _n: partners(b),
                0,
                lambda b: (
                    Leakage(
                        start=np.array([0.0, 1.0, 0.0]),
                        phi={(1, 0): np.pi, (1, 2): 0.5},
                    ),
                ),
            ),
        )

        def run(basis):
            for i, (circuit, n, numbers) in enumerate(devices):
                with self.subTest(device=i), tempfile.TemporaryDirectory() as d:
                    dev = Device(*numbers(basis), name="test", source="test", date="2026-11-15")
                    path = os.path.join(d, "d.json")
                    dev.save(path)
                    c = circuit(basis, n)
                    a = c.noise(dev).program()
                    self.assertTrue(same_bytes(a, c.noise(Device.load(path)).program()))
                    if i == 1:
                        self.assertGreater(len(bytes(a.arrays()["leak_hop_to"])), 0)
                        self.assertGreater(
                            len(leak_ops(a, MISS)),
                            0,
                            "a missed flag is a way in at each read (LEAK_MISS)",
                        )

        self.both(run)


class LeakySimulatorTests(Case):
    def test_leaked_is_inert(self):
        """A leaked qubit takes no gate while its neighbours do, and measuring it still adds one record bit."""

        def run(basis):
            sim = leaked()
            sim.X(0, 1, 2)
            if basis == "X":
                sim.H(0, 1, 2)
            bits = sim.MX(0, 1, 2) if basis == "X" else sim.M(0, 1, 2)
            self.assertEqual([bits[0], bits[2]], [1, 1], "healthy qubits must flip")
            self.assertEqual(len(sim.record), 3, "one record bit per measured qubit")
            self.assertEqual(sim.leaked, [1], "q1 must still be flagged leaked")

        self.both(run)

    def test_rules(self):
        """readout pins P(measure 1 | leaked), MR and R clear the flag with reset_clear 1 and never with 0, measure = 1 leaks a qubit that reads 1 (an MR brings it back at once), a qubit seeps back in |1>, and only the twirled kick is Pauli."""
        self.assertEqual((leaked(readout=1.0).M(1), leaked(readout=0.0).M(1)), (1, 0))
        for op in ("MR", "R"):
            for clear, left in ((1.0, []), (0.0, [1])):
                sim = leaked(reset_clear=clear)
                getattr(sim, op)(1)
                self.assertEqual(sim.leaked, left, f"{op} at reset_clear={clear}")
        sim = _LeakySimulator(2, seed=0, model=_LeakageModel(measure=1.0))
        self.assertEqual((sim.X(0).M(0, 1), sim.leaked), ([1, 0], [0]))
        sim = _LeakySimulator(1, seed=0, model=_LeakageModel(measure=1.0))
        self.assertEqual((sim.X(0).MR(0), sim.leaked), (1, []))
        bits = set()
        for seed in range(20):
            sim = leaked(seed)
            sim._set_leak(1, False)
            bits.add(sim.M(1))
        self.assertEqual(bits, {1})
        coherent, twirl = _LeakageModel(phi=0.2), _LeakageModel(phi=0.2, kick="TWIRL")
        self.assertEqual(sorted(coherent.channels()), ["X", "Z"])
        self.assertFalse(
            coherent.is_pauli or coherent.channels()["Z"].is_pauli,
            "a coherent kick is not Pauli",
        )
        self.assertTrue(twirl.is_pauli)

    def test_matches_plain_sim(self):
        """At leak=0 the leaky simulator tracks a plain one gate for gate, with weight 1."""
        for trial in range(8):
            rng = random.Random(trial)
            n = rng.randint(3, 8)
            plain = Simulator(n, seed=trial)
            leaky = _LeakySimulator(n, seed=trial, model=_LeakageModel(phi=0.4, reset_clear=0.5))
            for _step in range(80):
                roll = rng.random()
                if roll < 0.55:
                    op = (rng.choice(sorted(GATES_1)), rng.randrange(n))
                elif roll < 0.85:
                    a = rng.randrange(n)
                    op = (rng.choice(sorted(GATES_2)), a, (a + 1) % n)
                else:
                    op = (rng.choice(("M", "MR", "R")), rng.randrange(n))
                for sim in (plain, leaky):
                    getattr(sim, op[0])(*op[1:])
            self.assertEqual(plain.record, leaky.record, f"trial {trial}: records")
            self.assertEqual(plain.canon(), leaky.canon(), f"trial {trial}: states")
            self.assertEqual(leaky.weight, 1.0, f"trial {trial}: weight")


class RefusalTests(Case):
    def test_refuses_what_it_cannot_honour(self):
        """Each piece refuses what it cannot honour, at construction or compile: a chance outside 0 to 1, a site or pair it cannot name, an aim it would ignore, kinds that do not match, a signed kick asked to be positive, and an estimator that replays shots."""
        for build in (
            lambda: Leakage(0.1, site="middle"),
            lambda: Coupler(0.1, 1e-6, x=0.1),
            lambda: Off(1.5),
            lambda: Dead((1,), state=(2,)),
        ):
            with self.assertRaises(ValueError):
                build()
        for kw in (
            {"leak": -0.1},
            {"seep": 2.0},
            {"readout": 5.0},
            {"kick": "PAULI"},
            {"reset_clear": 1.5},
            {"measure": -1.0},
        ):
            with self.subTest(model=kw), self.assertRaises(ValueError):
                _LeakageModel(**kw)
        for piece in (
            Leakage(0.1, phi=0.3, site="control"),
            Leakage(phi={(1, 0): 1.0, (1, 2): 0.0}),
        ):
            with self.subTest(piece=repr(piece)), self.assertRaises(Unsupported):
                piece.positive()

        def run(basis):
            spoil = {"zi" if basis == "X" else "xi": 0.3}
            bad = [
                (check(basis), p)
                for p in (
                    Leakage(1.5),
                    Leakage(0.1, read1=-0.1),
                    Leakage(0.1, measure=2.0),
                    Leakage(0.1, seep=1.1),
                )
            ]
            bad += [
                (check(basis), p)
                for p in (
                    Leakage(0.1).idle(),
                    Leakage(0.1).at("reset"),
                    Leakage(0.1).at("measure"),
                    Leakage(0.1, measure=0.1).on((0, 1)),
                )
            ]
            bad += [
                (pair(basis), Leakage(0.3, site={(0, 1): 5})),
                (partners(basis), Leakage(start=1.0, phi={(1, 0): np.pi}).on(1)),
            ]
            bad += [
                (check(basis, 2), p)
                for p in (
                    Loss(1.5),
                    Loss(-0.1),
                    Loss(0.1, refill=2.0),
                    Loss(per_second=-1.0),
                    Loss(unflagged=1.5),
                    Loss(0.1, read1=-1.0),
                )
            ]
            bad += [
                (coupled(basis, 6), Coupler(*rm, **spoil))
                for rm in (
                    ([0.1, 0.1], 1e-6),
                    ([0.1], [1e-6, 2e-6]),
                    ([0.6, 0.6], [1e-6, 2e-6]),
                )
            ]
            for c, piece in bad:
                with self.subTest(piece=repr(piece)), self.assertRaises(ValueError):
                    c.noise(piece).program()
            with self.assertRaises(Unsupported):
                check(basis, 2).noise(Depolarize(0.01) + Loss(0.1)).expect("ZII", stratify=True)

        self.both(run)


class EmptyTests(Case):
    def test_an_empty_piece_refuses(self):
        """Leakage and Loss with every rate 0 and every other setting at its default refuse, as they would land nothing; a setting given alone (a kick, a refill) is a rule a longer run reads, and stays."""
        for empty in (
            Leakage,
            lambda: Loss(0.0),
            lambda: Leakage(read1=np.array([0.5, 0.5])),
        ):
            with self.subTest(empty), self.assertRaisesRegex(ValueError, "rate above 0"):
                empty()
        for kept in (
            Leakage(0.0, phi=0.3),
            Loss(0.0, refill=1.0),
            Loss(one=1.0),
            Leakage(start=0.1),
        ):
            self.assertIsNotNone(kept)
