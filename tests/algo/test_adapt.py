"""Adaptive memories: a rule that keeps one schedule is today's `cdsc(..., pattern=[...])`, record for record and decode for decode, in both bases."""

import numpy as np

from qliff import Circuit, Shots, Sim
from qliff.codes import cdsc
from qliff.codes.adapt import WORDS
from qliff.decoders import Decoder, correlated, mwpm, uf
from qliff.noise import Pauli, Readout

from ..harness import BASES, Case

PATTERN = ["xzzx", "zxxz", "xy", "surface"]
NOISE = Pauli.biased(0.01, 20, "Z").after("H", "S", "S_DAG", "CX", "CZ") + Readout(0.01)


def cut(circuit):
    """The circuit cut where a closed loop cuts it: after each round's measurements, then the readout."""
    pieces, now = [], Circuit(circuit.num_qubits)
    for name, targets, arg in circuit.instructions:
        now.append(name, targets, arg)
        if name == "MR":
            pieces.append(now)
            now = Circuit(circuit.num_qubits)

    return [*pieces, now]


class Fixed(Case):
    def test_one_schedule_is_todays_memory(self):
        """A rule that returns the schedule PATTERN gives the records, detection events, observables and mwpm predictions of cdsc(5, pattern=PATTERN), its rounds run through a Sim of the same seed."""
        rounds, n, seed = 6, 2000, 7
        rule = lambda seen: PATTERN[seen.round % len(PATTERN)]  # noqa: E731
        for basis in BASES:
            with self.subTest(basis=basis):
                today = cdsc(5, pattern=PATTERN).memory(rounds, basis).noise(NOISE)
                sim = Sim(today.num_qubits, n, seed=seed)
                records = np.concatenate([sim.run(piece.noise(NOISE)) for piece in cut(today)], axis=1)
                old = Shots(today, records)

                shots = cdsc(5).adapt(rule, rounds=rounds, basis=basis).noise(NOISE).sample(n, seed=seed)
                np.testing.assert_array_equal(shots.records, records)
                np.testing.assert_array_equal(shots.detectors, old.detectors)
                np.testing.assert_array_equal(shots.observables, old.observables)
                self.assertEqual(np.unique(shots.paths, axis=0).shape, (1, rounds))
                np.testing.assert_array_equal(mwpm(shots).predictions, mwpm(old).predictions)

    def test_paths_at_once_are_each_path_in_turn(self):
        """mwpm, uf and correlated on every path at once (in Rust) predict what decoding each path's shots in turn does, on 500 shots of random paths."""
        words = np.array(WORDS)
        rule = lambda seen: words[
            np.random.default_rng(seen.round).integers(0, len(words), len(seen.paths))
        ]  # noqa: E731
        shots = cdsc(3).adapt(rule, rounds=4).noise(NOISE).sample(500, seed=3)
        for basis in BASES:
            with self.subTest(basis=basis):
                s = shots[basis]
                self.assertGreater(len(np.unique(s.paths, axis=0)), 100)
                for decoder in (mwpm, uf, correlated):
                    np.testing.assert_array_equal(
                        decoder(s).predictions,
                        Decoder.decode_paths(decoder, s).predictions,
                    )
