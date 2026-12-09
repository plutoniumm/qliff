"""Circuit: building, when=, ticks, attached noise, the program cache, sample and its seeds, folding real records; Both, Shots, Noise algebra, the wire format, Sim and Replay."""

import re
from pathlib import Path

import numpy as np

import qliff
from qliff import Both, Circuit, Dem, Replay, Shots, Sim, Simulator, _abi, _core
from qliff.decoders import Decoder, mwpm
from qliff.errors import NoPrior, QliffError, Unsupported
from qliff.noise import (
    AD,
    GAD,
    Crosstalk,
    Depolarize,
    Drift,
    Leakage,
    Level,
    Noise,
    Piece,
    Readout,
)
from qliff.noise.base import Layout
from qliff.noise.channel import PauliChannel

from ..harness import Case
from .._core import FLIP, read, reset, rounds

meas = read


def prep(c, basis, *qubits):
    return c.H(*qubits) if basis == "X" else c


def pair(basis):
    c = Circuit(2)
    if basis == "Z":
        c.X(0).CX(0, 1).M(0, 1)
    else:
        c.H(0, 1).Z(0).CX(1, 0).MX(0, 1)

    return c.detector(0, 1).detector(0).observable(0, 1)


def mr(c, basis, q):
    if basis == "Z":
        return c.MR(q)

    return c.MX(q).R(q).H(q)


def case_one(basis, shot_path):
    c = Circuit(3 if shot_path else 2)
    if basis == "X":
        c.H(0, 1)
    getattr(c, FLIP[basis])(0)
    mr(c, basis, 0)
    (c.CX(0, 1) if basis == "Z" else c.CX(1, 0))
    meas(c, basis, 0)
    meas(c, basis, 1)

    return c.H(2, when=-1) if shot_path else c


def case_two(basis, shot_path):
    c = Circuit(4 if shot_path else 3)
    if basis == "X":
        c.H(0, 1, 2)
    getattr(c, FLIP[basis])(0)
    getattr(c, FLIP[basis])(1)
    mr(c, basis, 0)
    mr(c, basis, 1)
    c.H(2).H(2)
    meas(c, basis, 0)
    meas(c, basis, 1)
    meas(c, basis, 2)

    return c.H(3, when=-1) if shot_path else c


def bell_program(p=0.1):
    ops = [
        [0 | 0 << 8, 0, _abi.NONE, 0],
        [0 | 6 << 8, 0, 1, 0],
        [2, 0, _abi.NONE, 0],
        [1, 0, 0, 0],
        [1, 1, 0, 0],
    ]
    arrays = {
        "ops": _abi.to_bytes(ops, "u4"),
        "table_ptr": _abi.to_bytes([0, 1], "u4"),
        "branch_w": _abi.to_bytes([p], "f4"),
        "branch_ptr": _abi.to_bytes([0, 1], "u4"),
        "branch_ops": _abi.to_bytes([[3, 0]], "u4"),
        "det_ptr": _abi.to_bytes([0, 2], "u4"),
        "det_rec": _abi.to_bytes([0, 1], "u4"),
        "obs_ptr": _abi.to_bytes([0], "u4"),
    }

    return _core.Program(2, arrays)


class Signed(Piece):
    """Before every measurement: -Z with weight -0.1, a reset with weight 0.1 (identity 1.0)."""

    def lower(self, s, out):
        at = self.pick(s, "measure")
        w = np.tile([-0.1, 0.1], (len(at), 1))
        twirl = np.tile([0.05, 0.0, 0.0], (len(at), 1))
        out.faults(at, s.a[at], ops=(((5, 0),), ((9, 0),)), weights=w, after=False, twirl=twirl)


class Leaky(Piece):
    """Right before each measurement the measured qubit leaks with probability `rate`; a leaked qubit reads 1."""

    events = ("measure",)

    def lower(self, s, out):
        at = self.pick(s, "measure")
        out.leaks(at, s.a[at], how=3, rate=np.full(len(at), self.rate))
        out.leak_rules(seep=0.0, read1=1.0, reset_clear=1.0)


class Smoke(Case):
    def test_version(self):
        """`import qliff` works and its version matches Cargo.toml [workspace.package]."""
        cargo = (Path(__file__).resolve().parents[2] / "Cargo.toml").read_text()
        expected = re.search(r'(?m)^version\s*=\s*"([^"]+)"', cargo).group(1)
        self.assertEqual(qliff.__version__, expected, msg=f"__version__ must be {expected}")


class CircuitTests(Case):
    def test_bell_matches_direct(self):
        """A Bell circuit reproduces the directly-built Bell state."""
        c = Circuit().append("H", 0).append("CX", [0, 1])
        self.assertEqual(
            c.run(seed=1).canon(),
            Simulator(2).H(0).CX(0, 1).canon(),
            msg="circuit Bell must match",
        )

    def test_fluent_matches_append(self):
        """Fluent gate methods build the same instructions as append."""
        fluent = Circuit(2).H(0).CX(0, 1).M(0, 1)
        low = Circuit(2).append("H", 0).append("CX", [0, 1]).append("M", [0, 1])
        self.assertEqual(fluent.instructions, low.instructions, msg="fluent must equal append")

    def test_custom_channel_round_trips(self):
        """A custom Channel put on a qubit with channel(channel, q) is sampled like a built-in one, in both bases."""

        def check(basis):
            c = prep(Circuit(1), basis, 0).append(FLIP[basis], 0)
            c = c.channel(PauliChannel({FLIP[basis]: 1.0}), 0)
            record = meas(c, basis, 0).sample(1, seed=0).records[0]
            self.assertEqual(record.tolist(), [0], msg="a certain flip must undo the first")

        self.both(check)

    def test_reset_collapses_partner(self):
        """H(0) CX(0,1) R(0) collapses the Bell partner at random: a seeded Simulator leaves qubit 1 in |0> or |1> (peek +-1, both over 64 seeds), and 256 sampled shots of M(1) read both values."""
        peeks = {Simulator(2, seed=seed).H(0).CX(0, 1).R(0).peek("IZ") for seed in range(64)}
        self.assertEqual(peeks, {1, -1})
        recs = Circuit(2).H(0).CX(0, 1).R(0).M(1).sample(256, seed=1).records
        self.assertEqual(set(recs[:, 0].tolist()), {0, 1})

    def test_infers_num_qubits(self):
        """num_qubits grows to cover the targets used."""
        c = Circuit().append("H", 0).append("CX", [0, 3])
        self.assertEqual(c.num_qubits, 4, msg="num_qubits must cover target index 3")

    def test_run_rejects_noise(self):
        """run() is for noiseless circuits: it raises on a channel instruction and on attached noise."""
        with self.assertRaises(ValueError, msg="run must reject a channel"):
            Circuit(1).append("DEPOLARIZE1", [0], 0.1).run()
        with self.assertRaises(ValueError, msg="run must reject attached noise"):
            Circuit(1).H(0).noise(Depolarize(0.01)).run()

    def test_observable_index_is_whole_and_not_negative(self):
        """A negative or fractional observable index raises at the call, before Shots or fold could wrap it into another column."""
        c = Circuit(2).R(0, 1).M(0, 1)
        for bad in (-1, 1.5):
            with self.assertRaisesRegex(ValueError, r"observable\(index\)", msg=str(bad)):
                c.observable(bad, -1)
        self.assertEqual(c.observables, [])
        c.observable(np.int64(1), -1)
        self.assertEqual(c.observables, [(1, (1,))])

    def test_no_dict_names(self):
        """A Circuit has no method named like a dict's, so it can live in a Both."""
        for name in ("copy", "update", "get", "pop", "keys", "items", "values"):
            self.assertFalse(
                hasattr(Circuit(1), name),
                msg=f"Circuit.{name} would be shadowed in a Both",
            )

    def test_bad_targets(self):
        """Out-of-range qubits, a repeated or unpaired CX target, a wrong-width Pauli, a record before any measurement and a bad when= raise ValueError."""
        sim = Simulator(2)
        calls = {
            "M(7)": lambda: sim.M(7),
            "H(5)": lambda: sim.H(5),
            "CX(0, 0)": lambda: sim.CX(0, 0),
            "CX(0)": lambda: sim.CX(0),
            "measure ZZZ": lambda: sim.measure("ZZZ"),
            "peek Z": lambda: sim.peek("Z"),
            "circuit CX(1, 1)": lambda: Circuit(2).CX(1, 1),
            "detector(-5)": lambda: Circuit(1).M(0).detector(-5),
            "when before any measurement": lambda: Circuit(1).X(0, when=-1),
            "when past the records": lambda: Circuit(1).M(0).X(0, when=1),
            "a conditioned measurement": lambda: Circuit(1).M(0).M(0, when=-1),
            "a conditioned MX": lambda: Circuit(1).M(0).MX(0, when=-1),
            "a conditioned reset": lambda: Circuit(1).M(0).R(0, when=-1),
            "append a float record": lambda: Circuit(1).M(0).append("X", 0, 0.0),
        }
        for label, call in calls.items():
            with self.assertRaises(ValueError, msg=f"{label} must raise"):
                call()


class WhenTests(Case):
    def test_when_resolves_to_an_absolute_record(self):
        """when=-1 stores the absolute index of the latest record as the gate's arg; a composite passes it to each primitive."""
        c = Circuit(2).M(0, 1).X(0, when=-1).Z(1, when=0).SX(0, when=-2)
        self.assertEqual(c.instructions[1:3], [("X", (0,), 1), ("Z", (1,), 0)])
        self.assertEqual(c.instructions[3:], [("H", (0,), 0), ("S", (0,), 0), ("H", (0,), 0)])
        self.assertEqual(c.num_measurements, 2, msg="a conditioned gate records nothing")

    def test_teleport_corrects_every_shot(self):
        """Teleportation with X(when=) and Z(when=) delivers the state on every shot, sampled and run, in both bases; Pauli feed-forward stays on the frame path."""

        def check(basis):
            for bit in (0, 1):
                c = prep(Circuit(3), basis, 0)
                if bit:
                    c.append(FLIP[basis], 0)
                c.H(1).CX(1, 2).CX(0, 1).H(0).M(0, 1)
                c.X(2, when=-1).Z(2, when=-2)
                meas(c, basis, 2).detector(-1)
                self.assertEqual(
                    c.program().path(),
                    "frame",
                    msg="Pauli feed-forward must stay on the frame path",
                )
                shots = c.sample(500, seed=3)
                self.assertTrue(
                    np.all(shots.records[:, 2] == bit),
                    msg=f"teleported {basis} bit {bit}",
                )
                self.assertTrue(
                    np.all(shots.detectors == 0),
                    msg="the teleported bit is a silent detector",
                )
                for seed in range(8):
                    self.assertEqual(c.run(seed=seed).record[2], bit, msg=f"run, seed {seed}")

        self.both(check)

    def test_conditioned_clifford_takes_the_shot_path(self):
        """A conditioned X or Z keeps the frame path. A conditioned H or S sends the program to the shot path, where it acts only on the shots whose record is 1 (there qubit 1 reads a coin), in both bases."""
        for gate in ("X", "Z"):
            self.assertEqual(
                Circuit(2).H(0).M(0).append(gate, 1, 0).M(1).program().path(),
                "frame",
                msg=gate,
            )
        for gate in ("H", "S"):
            self.assertEqual(
                Circuit(2).H(0).M(0).append(gate, 1, 0).M(1).program().path(),
                "shot",
                msg=gate,
            )

        def check(basis):
            c = prep(Circuit(2).H(0).M(0), basis, 1).H(1, when=-1)
            rec = meas(c, basis, 1).sample(512, seed=5).records
            self.assertTrue(np.all(rec[rec[:, 0] == 0, 1] == 0), msg="no H when the record is 0")
            self.assertEqual(
                set(rec[rec[:, 0] == 1, 1].tolist()),
                {0, 1},
                msg="a coin where the H acts",
            )

        self.both(check)


class TickTests(Case):
    def test_tick(self):
        """tick() and tick(duration) add TICK instructions (append("TICK") too); run skips them; a negative wait raises; each is a mark of the program."""
        c = Circuit(1).H(0).tick().M(0).tick(2e-6).append("TICK", (), None)
        self.assertEqual(
            [i for i in c.instructions if i[0] == "TICK"],
            [("TICK", (), None), ("TICK", (), 2e-6), ("TICK", (), None)],
        )
        self.assertEqual(list(c.noise_locations()), [], msg="a tick is not noise")
        self.assertFalse(c.noisy)
        self.assertEqual(len(c.run(seed=0).record), 1)
        self.assertEqual(c.program().n_marks, 3)
        with self.assertRaises(ValueError):
            Circuit(1).tick(-1.0)


class AttachTests(Case):
    def test_attaching_shares_the_instructions(self):
        """noise(x) returns a new circuit on the same instruction list; the original stays noiseless; appends through either are seen by both."""
        c = Circuit(2).H(0).CX(0, 1).M(0, 1)
        n = c.noise(Depolarize(0.01))
        self.assertIsNot(n, c)
        self.assertIs(n.instructions, c.instructions)
        self.assertIs(n.detectors, c.detectors)
        self.assertEqual(c.noises, ())
        self.assertFalse(c.noisy)
        self.assertTrue(n.noisy)
        self.assertIsInstance(n.noises[0], Noise)
        two = n.noise(Depolarize(0.02) + Depolarize(0.03))
        self.assertEqual((len(n.noises), len(two.noises)), (1, 2))
        n.M(1)
        self.assertEqual(
            (c.num_measurements, len(c.instructions)),
            (3, 4),
            msg="the original sees the append",
        )
        c.detector(-1, -2)
        self.assertEqual(n.detectors, [(2, 1)])

    def test_channel_with_targets_is_an_instruction(self):
        """channel(channel, *targets) appends the channel to this circuit; noise() with a piece and targets, or anything else, raises."""
        c = Circuit(1).H(0)
        self.assertIs(c.channel(PauliChannel({"Z": 0.1}), 0), c)
        self.assertEqual(c.instructions[-1][0], "PAULICHANNEL")
        self.assertTrue(c.noisy)
        self.assertEqual(c.noises, ())
        with self.assertRaises(ValueError):
            c.noise(Depolarize(0.01), 0)
        with self.assertRaises(ValueError):
            c.noise(0.01)

    def test_both_attaches_per_basis(self):
        """A Both of circuits attaches the noise to each side."""
        exp = Both(X=meas(prep(Circuit(1), "X", 0), "X", 0), Z=meas(Circuit(1), "Z", 0))
        noisy = exp.noise(Depolarize(0.01))
        self.assertEqual(list(noisy), ["X", "Z"])
        self.assertTrue(all(c.noisy for c in noisy.values()))
        self.assertFalse(any(c.noisy for c in exp.values()))


class ProgramCacheTests(Case):
    def test_program_cache(self):
        """program() is cached; an instruction, a detector or an observable invalidates it; a noisy copy compiles its own; padding is cached apart."""
        c = Circuit(2).H(0).CX(0, 1).M(0, 1)
        p = c.program()
        self.assertIs(c.program(), p)
        c.detector(0, 1)
        q = c.program()
        self.assertIsNot(q, p, msg="a detector must invalidate")
        self.assertEqual(q.n_detectors, 1)
        c.observable(0, 0, 1)
        p = c.program()
        self.assertEqual(p.n_observables, 1)
        n = c.noise(Piece())
        self.assertIsNot(n.program(), p)
        self.assertIs(c.program(), p, msg="attaching must leave the original's cache alone")
        padded = c.program(5)
        self.assertEqual(padded.n_qubits, 5)
        self.assertIs(c.program(5), padded)
        self.assertIs(c.program(), p)
        n.M(0)
        self.assertIsNot(
            c.program(),
            p,
            msg="an append through the copy must invalidate the original",
        )
        self.assertEqual(c.program().n_records, 3)


class SampleTests(Case):
    def test_shapes(self):
        """sample returns Shots with records, detectors and observables of the right shapes, plain weights, in both bases."""

        def check(basis):
            shots = pair(basis).sample(100, seed=1)
            self.assertIsInstance(shots, Shots)
            self.assertEqual(len(shots), 100)
            self.assertEqual(
                (shots.records.shape, shots.detectors.shape, shots.observables.shape),
                ((100, 2), (100, 2), (100, 1)),
            )
            self.assertTrue(np.all(shots.records == 1))
            self.assertTrue(
                np.all(shots.detectors == 0) and np.all(shots.observables == 0),
                msg="noiseless: silent",
            )
            self.assertFalse(shots.weighted)
            np.testing.assert_array_equal(shots.weights, np.ones(100))
            self.assertEqual(
                len(pair(basis).sample(1e2, seed=1)),
                100,
                msg="a float count that is whole is fine",
            )

        self.both(check)

    def test_bad_arguments(self):
        """A fractional or negative shot count, or records= that is not None / True / False, raises ValueError."""
        c = pair("Z")
        for kw in (dict(shots=1.5), dict(shots=-1), dict(shots=4, records="yes")):
            with self.assertRaises(ValueError, msg=str(kw)):
                c.sample(**kw)

    def test_one_shot_by_index(self):
        """shots[i] (a Python or numpy int, negative too) is the one-shot Shots of row i, in both bases."""

        def check(basis):
            shots = meas(prep(Circuit(1), FLIP[basis], 0), basis, 0).sample(8, seed=3)
            for i in (3, np.int64(-1)):
                one = shots[i]
                self.assertEqual(len(one), 1)
                np.testing.assert_array_equal(one.records, shots.records[[i]])
                np.testing.assert_array_equal(one.weights, [1.0])

        self.both(check)

    def test_with_prior_keeps_the_truth(self):
        """A prior given to a decoder keeps the shots' truth: decode() sees the labels, in both bases."""

        class Peek(Decoder):
            def decode(self, shots):
                self.seen = shots.truth
                return np.zeros((len(shots), 1), np.uint8)

        def check(basis):
            c = pair(basis).noise(Depolarize(0.01))
            shots = c.sample(10, seed=1, truth=True)
            self.assertIsNotNone(shots.truth)
            self.assertIs(shots.with_prior(c.dem()).truth, shots.truth)
            peek = Peek()
            peek(shots, prior=c.dem())
            self.assertIs(peek.seen, shots.truth)

        self.both(check)

    def test_seeds(self):
        """The same seed gives the same records on the frame path, on the per-shot path and in run(), and another seed differs; a Bell pair reads alike and both values appear; Both.sample(seed=1) gives each basis its own stream."""

        def check(basis):
            for shot_path in (False, True):
                c = meas(Circuit(3).H(0).CX(0, 1), basis, 0, 1)
                if shot_path:
                    c.H(2, when=-1)
                self.assertEqual(c.program().path(), "shot" if shot_path else "frame")
                a = c.sample(256, seed=7).records
                np.testing.assert_array_equal(a, c.sample(256, seed=7).records)
                self.assertFalse(np.array_equal(a, c.sample(256, seed=8).records))
                np.testing.assert_array_equal(a[:, 0], a[:, 1], err_msg="a Bell pair reads alike")
                self.assertEqual(set(a[:, 0].tolist()), {0, 1})
                self.assertEqual(c.run(seed=42).record, c.run(seed=42).record)

        self.both(check)
        c = Circuit(1).H(0).M(0)
        both = Both(X=c, Z=c).sample(256, seed=1)
        self.assertFalse(
            np.array_equal(both["X"].records, both["Z"].records),
            msg="X and Z must not share a stream",
        )
        again = Both(X=c, Z=c).sample(256, seed=1)
        np.testing.assert_array_equal(again["X"].records, both["X"].records)

    def test_records_modes(self):
        """records=False leaves the records out (reading them raises Unsupported); records=True and None keep them on the frame path."""

        def check(basis):
            c = pair(basis)
            lean = c.sample(10, seed=2, records=False)
            self.assertEqual(lean.detectors.shape, (10, 2))
            with self.assertRaises(Unsupported):
                lean.records
            for records in (None, True):
                self.assertEqual(c.sample(10, seed=2, records=records).records.shape, (10, 2))

        self.both(check)

    def test_signed_weights(self):
        """A signed piece of a Pauli and a reset (-Z at -0.1, a reset at +0.1) runs on the frame path with signed weights: every |weight| is gamma = 1.2, some are negative, and some branch undoes the flip, in both bases."""

        def check(basis):
            c = meas(prep(Circuit(1), basis, 0).append(FLIP[basis], 0), basis, 0).noise(Signed())
            self.assertEqual(c.program().path(), "frame")
            shots = c.sample(2000, seed=5)
            w = shots.weights
            self.assertTrue(shots.weighted)
            self.assertTrue(np.allclose(np.abs(w), 1.2), msg="every |weight| is gamma = 1.2")
            self.assertTrue(np.any(w < 0), msg="the -Z branch must make some weights negative")
            self.assertTrue(np.any(shots.records[:, 0] == 0), msg="some branch must undo the flip")

        self.both(check)

    def test_leaky_split_keeps_rows_aligned(self):
        """With a leaky piece the split keeps the shot count, mixes the leaky shots in, and keeps records, faults, leaks and lost aligned row by row, in both bases."""

        def check(basis):
            c = prep(Circuit(2), basis, 0, 1).append(f"{FLIP[basis]}_ERROR", 1, 0.3)
            c = meas(c, basis, 0, 1).noise(Leaky(rate=0.2).on(0))
            self.assertTrue(c.program().has_leak)
            n = 3000
            shots = c.sample(n, seed=11, truth=True)
            self.assertEqual((len(shots), shots.records.shape), (n, (n, 2)))
            truth = shots.truth
            leaked = np.zeros(n, bool)
            leaked[truth.leaks[:, 0]] = True
            np.testing.assert_array_equal(
                shots.records[:, 0] == 1,
                leaked,
                err_msg="record 0 is 1 iff the shot leaked",
            )
            np.testing.assert_array_equal(
                np.sort(truth.lost),
                np.flatnonzero(leaked),
                err_msg="lost = the leaked shots",
            )
            fired = np.diff(truth.fault_ptr) > 0
            np.testing.assert_array_equal(
                shots.records[:, 1] == 1,
                fired,
                err_msg="record 1 is 1 iff a fault fired",
            )
            self.assertEqual(len(truth.fault_ptr), n + 1)
            self.assertTrue(0 < fired.sum() < n)
            self.assertTrue(
                0 < leaked[: n // 2].sum() < leaked.sum(),
                msg="leaky shots must be shuffled in",
            )

        self.both(check)

    def test_deferred_records(self):
        """A measure-and-reset followed by gates on its qubit, and one followed by a gate elsewhere, record what the eager order does, on the frame path and on the per-shot path, in both bases."""
        cases = ((case_one, [1, 0, 0]), (case_two, [1, 1, 0, 0, 0]))

        def check(basis):
            for build, want in cases:
                for shot_path in (False, True):
                    c = build(basis, shot_path)
                    self.assertEqual(c.program().path(), "shot" if shot_path else "frame")
                    records = c.sample(16, seed=123).records
                    self.assertEqual(
                        records.tolist(),
                        [want] * 16,
                        f"{build.__name__} shot_path={shot_path}",
                    )

        self.both(check)


class RealRecordsTests(Case):
    def test_fold_by_hand(self):
        """Shots(circuit, records): detectors and observables are each group's record parity XOR its noiseless parity, in both bases, with or without noise attached."""

        def check(basis):
            c = pair(basis)
            rec = np.random.default_rng(5).integers(0, 2, (50, 2), dtype=np.uint8)
            dets = np.stack([rec[:, 0] ^ rec[:, 1], rec[:, 0] ^ 1], axis=1)
            obs = (rec[:, 1] ^ 1)[:, None]
            for circuit in (c, c.noise(Depolarize(0.01))):
                shots = Shots(circuit, rec)
                np.testing.assert_array_equal(shots.records, rec)
                np.testing.assert_array_equal(shots.detectors, dets)
                np.testing.assert_array_equal(shots.observables, obs)

        self.both(check)

    def test_fold_matches_the_sampler(self):
        """Folding a noisy sample's own records gives the sampler's detectors and observables, in both bases. An observable index named twice is one column (the XOR of both lists), and one never named is a column of zeros (I01)."""

        def check(basis):
            c = pair(basis)
            c.append(f"{FLIP[basis]}_ERROR", 0, 0.2)
            c = meas(c, basis, 0, 1)
            c.detector(-2, -4).detector(-1, -3).observable(1, -1)
            c.observable(0, -2).observable(3, -1)
            self.assertEqual(c.program().n_observables, 4)
            shots = c.sample(500, seed=4, records=True)
            again = Shots(c, shots.records)
            np.testing.assert_array_equal(again.detectors, shots.detectors)
            np.testing.assert_array_equal(again.observables, shots.observables)
            self.assertTrue(shots.detectors.any(), msg="the noise must fire some detectors")
            r, o = shots.records, shots.observables
            np.testing.assert_array_equal(o[:, 0], r[:, 0] ^ r[:, 1] ^ r[:, 2] ^ 1)
            np.testing.assert_array_equal(o[:, 2], 0)
            np.testing.assert_array_equal(o[:, 3], r[:, 3] ^ 1)

        self.both(check)


class WireTests(Case):
    def test_program_round_trip(self):
        """A Program built from bytes reports its sizes and gives the same bytes back. A negative weight on a Pauli branch keeps it on the frame path, its shots signed."""
        prog = bell_program()
        self.assertEqual(
            (prog.n_qubits, prog.n_records, prog.n_sites, prog.n_detectors),
            (2, 2, 1, 1),
        )
        self.assertEqual(prog.path(), "frame")
        again = _core.Program(2, prog.arrays())
        self.assertEqual(
            {k: bytes(v) for k, v in again.arrays().items()},
            {k: bytes(v) for k, v in prog.arrays().items()},
        )
        self.assertEqual((bell_program(-0.1).path(), bell_program(-0.1).has_signed), ("frame", True))

    def test_program_refuses_bad_input(self):
        """A qubit outside the circuit, or an unknown array name, is a QliffError (a ValueError)."""
        with self.assertRaises(QliffError):
            _core.Program(1, bell_program().arrays())
        with self.assertRaises(ValueError):
            _core.Program(2, {"nope": b""})

    def test_program_refuses_what_the_samplers_read_two_ways(self):
        """A chain start that is no distribution, or a coupled table whose weights sum past 1, is a QliffError, for an X and a Z table."""
        ops = [[2, 0, _abi.NONE, 0], [1, 0, 0, 0]]
        for letter in (3, 5):
            for w, init in (
                ([0.3], [2.0, 2.0]),
                ([0.3], [0.25, 0.25]),
                ([0.6, 0.6], [1.0, 0.0]),
            ):
                arrays = dict(
                    ops=(ops, "u4"), table_ptr=([0, len(w)], "u4"), branch_w=(w, "f4"),
                    branch_ptr=(list(range(len(w) + 1)), "u4"), branch_ops=([[letter, 0]] * len(w), "u4"),
                    chain_spec=([0], "u4"), spec_ptr=([0, 2], "u4"), spec_level=([1.0, 3.0], "f8"),
                    spec_init=(init, "f8"), site_mod=([1], "u4"), mod_ptr=([0, 1], "u4"),
                    mod_chain=([0], "u4"), mod_gain=([1.0], "f8"),
                )  # fmt: skip
                with self.subTest(letter=letter, w=w, init=init), self.assertRaises(QliffError):
                    _core.Program(1, {k: _abi.to_bytes(v, t) for k, (v, t) in arrays.items()})

    def test_decoders_refuse_padding_bits(self):
        """Syndrome bytes with a padding bit set are a QliffError for every decoder, never a panic and never a silent no-flip."""
        dem = Dem(3, 1, [0.1, 0.2], [0, 1, 3], [0, 1, 2], [0, 1, 1], [0])
        for name in (
            "uf",
            "mwpm",
            "bp",
            "bposd",
            "bplsd",
            "tesseract",
            "trellis",
            "mld",
            "tn",
        ):
            decoder = getattr(_core, name)(dem.core)
            with self.subTest(decoder=name):
                self.assertEqual(len(decoder.decode(bytes([0b0111]), 1)[0]), 1)
                with self.assertRaises(QliffError):
                    decoder.decode(bytes([0b1001]), 1)

    def test_pack_takes_an_empty_table(self):
        """pack of a table with no rows keeps its width (numpy cannot guess it); unpack is its inverse there too."""
        self.assertEqual(_abi.pack(np.zeros((0, 13), np.uint8)).shape, (0, 2))
        self.assertEqual(_abi.unpack(_abi.pack(np.zeros((0, 13), np.uint8)), 13).shape, (0, 13))
        self.assertEqual(_abi.pack([[1, 0, 1]]).tolist(), [[5]])

    def test_dem_round_trip(self):
        """Dem -> core -> Dem keeps every array; a model out of order is refused."""
        dem = Dem(3, 1, [0.1, 0.2], [0, 1, 3], [0, 1, 2], [0, 1, 1], [0])
        back = Dem._from_core(dem.core)
        self.assertEqual(back.mechanisms, [(0.1, (0,), (0,)), (0.2, (1, 2), ())])
        self.assertTrue(dem.is_graphlike())
        with self.assertRaises(QliffError):
            Dem(3, 0, [0.1, 0.2], [0, 2, 3], [1, 2, 0], [0, 0, 0], []).core


class BothTests(Case):
    def test_broadcast(self):
        """An attribute or a call on a Both goes to each side; a Both argument is split by basis."""
        both = Both(X="abc", Z="xyz")
        self.assertEqual(both.upper(), {"X": "ABC", "Z": "XYZ"})
        self.assertEqual(both.replace(Both(X="a", Z="x"), "_"), {"X": "_bc", "Z": "_yz"})
        self.assertEqual(list(both), ["X", "Z"])

    def test_decoder_answers_per_basis(self):
        """A user's decoder called on a Both of shots is called once per basis."""
        c = Circuit(2).H(0).CX(0, 1).M(0, 1)
        c.detector(0, 1).observable(0, 1)
        shots = Shots(
            Both(X=c, Z=c),
            Both(X=np.zeros((4, 2), np.uint8), Z=np.ones((6, 2), np.uint8)),
        )
        self.assertEqual({b: len(s) for b, s in shots.items()}, {"X": 4, "Z": 6})

        class Zero(Decoder):
            def decode(self, shots):
                return np.zeros((len(shots), 1), np.uint8)

        result = Zero()(shots)
        self.assertEqual(
            {b: r.predictions.shape for b, r in result.items()},
            {"X": (4, 1), "Z": (6, 1)},
        )


class ShotsTests(Case):
    def test_real_records(self):
        """Shots(circuit, records) packs the records, counts each record string and slices."""
        c = Circuit(2).H(0).CX(0, 1).M(0, 1)
        rec = np.array([[0, 0], [1, 1], [1, 1]], np.uint8)
        shots = Shots(c, rec)
        self.assertEqual(len(shots), 3)
        self.assertEqual(shots.counts(), {"00": 1, "11": 2})
        np.testing.assert_array_equal(shots[1:].records, rec[1:])
        np.testing.assert_array_equal(shots.packed("records"), [[0], [3], [3]])

    def test_no_prior_says_so(self):
        """A decoder on shots with no noise attached and no prior= raises NoPrior."""
        c = Circuit(2).H(0).CX(0, 1).M(0, 1)
        with self.assertRaises(NoPrior):
            mwpm(Shots(c, np.zeros((2, 2), np.uint8)))


class NoiseTests(Case):
    def test_algebra(self):
        """Pieces add; without / only / set / vary / positive give new noises and leave the old one alone."""
        noise = AD(t1=80e-6) + Readout(0.01) + Leakage(1e-3)
        self.assertIsInstance(noise, Noise)
        self.assertEqual([p.key for p in noise], ["ad", "readout", "leakage"])
        self.assertEqual([p.key for p in noise.without("leakage")], ["ad", "readout"])
        self.assertEqual([p.key for p in noise.only("idle")], ["ad"])
        self.assertEqual(noise.set(readout=0.02).pieces[1].p10, 0.02)
        self.assertEqual(noise.pieces[1].p01, 0.01)
        self.assertFalse(noise.positive().pieces[0].exact)
        self.assertFalse(noise.positive().twirled, "positive() is never a twirl")
        with self.assertRaises(ValueError):
            noise.without("nope")

    def test_vary_and_numbers(self):
        """vary moves every rate by at most rel; numbers / with_numbers are inverse."""
        noise = Depolarize(np.full(4, 1e-3)) + Readout(0.01, 0.03)
        near = noise.vary(0.5, seed=1)
        x, y = noise.numbers(), near.numbers()
        self.assertEqual(len(x), 6)
        self.assertTrue(np.all(np.abs(y / x - 1.0) <= 0.5) and np.any(y != x))
        np.testing.assert_array_equal(noise.with_numbers(y).numbers(), y)
        np.testing.assert_array_equal(noise.vary(0.5, seed=1).numbers(), y)

    def test_aiming_and_correlated_vocabulary(self):
        """after / idle / on re-aim a copy; every correlated piece takes strength, range, memory, shape."""
        p = Depolarize(1e-3)
        self.assertEqual(p.after("cx").tags, {"depolarize", "gate", "cx"})
        self.assertEqual(p.on(3, 4).where.qubits, (3, 4))
        self.assertEqual(p.where.qubits, None)
        talk = Crosstalk(1e-4, range=2.0, shape="gauss")
        np.testing.assert_allclose(talk.falloff([0.0, 2.0, np.inf]), [1.0, np.exp(-0.5), 0.0])
        self.assertEqual(
            (AD(1e-4) + Level((1.0, 2.0), memory=1e-3, of="ad") + Drift(2.0)).set(level=dict(range=3)).pieces[1].range,
            3,
        )

    def test_layout_distance(self):
        """Graph distance counts couplers; unconnected qubits are infinitely far."""
        d = Layout(4, [(0, 1), (1, 2)]).distance()
        self.assertEqual((d[0, 2], d[2, 0], d[0, 0]), (2.0, 2.0, 0.0))
        self.assertTrue(np.isinf(d[0, 3]))


class SimTests(Case):
    def test_a_chain_keeps_its_levels(self):
        """A piece whose hidden chain has other levels under the same number is another noise: refused, not run as the old chain."""

        def run(basis):
            piece = read(getattr(reset(Circuit(1), basis, 0), basis)(0), basis, 0)
            sim = Sim(1, 16, seed=14)
            level = lambda top: Level((1.0, top), start=(0.5, 0.5))  # noqa: E731
            sim.run(piece.noise(Depolarize(0.1) + level(3.0)))
            with self.assertRaises(ValueError):
                sim.run(piece.noise(Depolarize(0.1) + level(2.0)))
            self.assertEqual(sim.run(piece.noise(Depolarize(0.1) + level(3.0))).shape, (16, 1))

        self.both(run)

    def test_on_runs_only_those_shots(self):
        """`on=` (indices or a mask) moves the listed shots only; the others keep their state and their random stream."""

        def run(basis):
            flip = getattr(Circuit(1), FLIP[basis])(0)
            sim = Sim(1, 8, seed=9)
            sim.run(reset(Circuit(1), basis, 0))
            self.assertEqual(sim.run(flip, on=[1, 5]).shape, (2, 0))
            mask = np.zeros(8, dtype=bool)
            mask[[0, 1]] = True
            sim.run(flip, on=mask)
            for bad in (
                [5, 1],
                [1, 1],
                np.ones(3, dtype=bool),
                [0.0, 2.0],
                [-1, 2],
                [[1, 5]],
                3,
            ):
                with self.assertRaises(ValueError):
                    sim.run(flip, on=bad)
            np.testing.assert_array_equal(sim.run(read(Circuit(1), basis, 0))[:, 0], [1, 0, 0, 0, 0, 1, 0, 0])
            self.assertEqual(sim.run(read(Circuit(1), basis, 0), on=[]).shape, (0, 1))
            np.testing.assert_array_equal(sim.run(read(Circuit(1), basis, 0), on=[4, 5])[:, 0], [0, 1])
            np.testing.assert_array_equal(
                sim.run(read(Circuit(1), basis, 0), on=np.array([5], dtype=np.uint8)),
                [[1]],
            )

            coin = read(reset(Circuit(1), FLIP[basis], 0), basis, 0)
            a, b = Sim(1, 64, seed=10), Sim(1, 64, seed=10)
            b.run(coin, on=np.arange(0, 64, 2))
            tossed = a.run(coin)
            np.testing.assert_array_equal(tossed[1::2], b.run(coin)[1::2])
            self.assertTrue(0 < tossed.sum() < 64)
            with self.assertRaises(ValueError):
                sim.run(coin, on=[8])
            with self.assertRaises(ValueError):
                sim.run(Circuit(2).H(1))

        self.both(run)

    def test_shots_part_ways(self):
        """Each shot's own record picks its next piece: a correction applied by mask follows the record in every shot."""

        def run(basis):
            toss = read(reset(reset(Circuit(2), FLIP[basis], 0), basis, 1), basis, 0)
            sim = Sim(2, 200, seed=11)
            r = sim.run(toss)[:, 0].astype(bool)
            self.assertTrue(r.any() and not r.all())
            sim.run(getattr(Circuit(2), FLIP[basis])(1), on=r)
            sim.run(getattr(Circuit(2), basis)(1), on=~r)
            np.testing.assert_array_equal(sim.run(read(Circuit(2), basis, 1))[:, 0], r)

        self.both(run)

    def test_signed_noise_is_refused(self):
        """A Sim hands back records alone, so a noise that needs signed weights is refused; its positive() form runs."""

        def run(basis):
            piece = rounds(basis)[1]
            sim = Sim(3, 16, seed=12)
            with self.assertRaises(Unsupported):
                sim.run(piece.noise(GAD(0.1, 0.8)))
            self.assertEqual(sim.run(piece.noise(GAD(0.1, 0.8).positive())).shape, (16, 1))

        self.both(run)

    def test_replay(self):
        """Replay hands stored records back piece by piece, each shot from its own place, and refuses to read past the end."""
        stored = np.random.default_rng(13).integers(0, 2, (5, 6), dtype=np.uint8)
        for basis in (
            "X",
            "Z",
        ):
            with self.subTest(basis=basis):
                two, one = read(Circuit(2), basis, 0, 1), read(Circuit(1), basis, 0)
                machine = Replay(stored)
                for bad in (
                    [3, 0],
                    [1, 1],
                    np.ones(4, dtype=bool),
                ):
                    with self.assertRaises(ValueError):
                        machine.run(one, on=bad)
                np.testing.assert_array_equal(machine.run(two), stored[:, :2])
                np.testing.assert_array_equal(machine.run(one), stored[:, 2:3])
                np.testing.assert_array_equal(machine.run(two, on=[0, 3]), stored[[0, 3], 3:5])
                np.testing.assert_array_equal(machine.run(one, on=[1, 2, 4]), stored[[1, 2, 4], 3:4])
                with self.assertRaises(ValueError):
                    machine.run(two, on=[0])
                np.testing.assert_array_equal(machine.run(one, on=[0, 3]), stored[[0, 3], 5:6])
                with self.assertRaises(ValueError):
                    machine.run(one, on=[3])
                self.assertEqual(machine.run(Circuit(1).H(0)).shape, (5, 0))
