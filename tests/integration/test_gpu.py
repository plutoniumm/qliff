"""The frame and per-shot samplers on a GPU (crates/frame/src/gpu.rs, crates/shot/src/run/kernel.rs) against the CPU ones, both bases: the CPU's law (bit for bit where no coin is left, and on common random numbers); skipped without a GPU."""

import os
import random
import unittest
import warnings

import numpy as np

from qliff import Circuit, _abi, _core
from qliff.codes import surface
from qliff.noise import ZZ, Depolarize, Leakage, Readout, Reset, Stark

from .._kit import frame
from ..harness import BASES, Case

SHOTS = 1 << 16


def fell_back(before):
    """Skip the test when a GPU launch failed since `before` (the core's note then) and the CPU ran it instead."""
    if _core.gpu_note() != before:
        raise unittest.SkipTest(f"the GPU fell back to the CPU: {_core.gpu_note()}")


def cpu_gpu(program, shots: int, seed: int = 1, **want) -> tuple:
    """The CPU path's tables, then the GPU's (`QLIFF_GPU=gpu`: whatever the size)."""
    before = _core.gpu_note()
    try:
        os.environ["QLIFF_GPU"] = "cpu"
        cpu = frame(program, shots, seed, **want)
        os.environ["QLIFF_GPU"] = "gpu"
        gpu = frame(program, shots, seed, **want)
    finally:
        del os.environ["QLIFF_GPU"]
    fell_back(before)
    return cpu, gpu


def worst_z(a: np.ndarray, b: np.ndarray) -> float:
    """The largest |z| between two samples' column means and pair coincidences."""
    a, b = a.astype(np.float64), b.astype(np.float64)
    stats = [(a, b)] + [(a[:, i : i + 1] * a[:, i:], b[:, i : i + 1] * b[:, i:]) for i in range(a.shape[1])]
    z = 0.0
    for x, y in stats:
        mx, my = x.mean(0), y.mean(0)
        se = np.sqrt((mx * (1 - mx) + my * (1 - my)) / len(x)) + 1e-12
        z = max(z, float(np.max(np.abs(mx - my) / se)))

    return z


class FrameGpu(Case):
    def setUp(self):
        if _core.frame_gpu() is None:
            self.skipTest("no GPU")

    def test_same_law_as_the_cpu(self):
        """Depolarising and readout faults: every rate and pair coincidence of detectors and observables
        within 5.5 sigma of the CPU's; a seed gives the same shots twice."""
        for basis in BASES:
            with self.subTest(basis=basis):
                program = surface(3).memory(3, basis=basis).noise(Depolarize(0.02) + Readout(0.03)).program()
                cpu, gpu = cpu_gpu(program, 2 * SHOTS)
                again = cpu_gpu(program, 2 * SHOTS)[1]
                for name in ("detectors", "observables"):
                    np.testing.assert_array_equal(again[name], gpu[name], name)
                    self.assertFalse(np.array_equal(gpu[name], cpu[name]), name)
                    self.assertLess(worst_z(cpu[name], gpu[name]), 5.5, name)

    def test_the_cpu_keeps_what_the_gpu_cannot_draw(self):
        """An asymmetric readout without records is the CPU's: the same tables with the GPU on or off."""
        for basis in BASES:
            with self.subTest(basis=basis):
                program = surface(3).memory(3, basis=basis).noise(Depolarize(0.01) + Readout(0.01, 0.03)).program()
                cpu, gpu = cpu_gpu(program, SHOTS)
                np.testing.assert_array_equal(gpu["detectors"], cpu["detectors"])


def random_clifford(n: int = 10, layers: int = 6, seed: int = 1) -> Circuit:
    """H, S and CX at random on `n` qubits, every qubit measured after each layer (MR on every other layer)."""
    rng = random.Random(seed)
    c = Circuit(n)
    for layer in range(layers):
        for q in range(n):
            if rng.random() < 0.5:
                getattr(c, rng.choice("HS"))(q)
        qs = rng.sample(range(n), n)
        for a, b in zip(qs[::2], qs[1::2]):
            c.CX(a, b)
        (c.MR if layer % 2 else c.M)(*range(n))

    return c


class FrameWalk(Case):
    def setUp(self):
        if _core.frame_gpu() is None:
            self.skipTest("no GPU")

    def test_same_law_as_the_cpu(self):
        """Records on the GPU (crates/frame/src/gpu/walk.rs): depolarising faults, an uneven readout and a reset that
        fails, shots not a multiple of 32. Every rate and pair coincidence of records, detectors and observables is
        within 5.5 sigma of the CPU's, and a seed gives the same shots twice."""
        for basis in BASES:
            with self.subTest(basis=basis):
                noise = Depolarize(0.02) + Readout(0.01, 0.03) + Reset(0.02)
                program = surface(3).memory(3, basis=basis).noise(noise).program()
                cpu, gpu = cpu_gpu(program, 2 * SHOTS + 13, records=True)
                again = cpu_gpu(program, 2 * SHOTS + 13, records=True)[1]
                for name in ("records", "detectors", "observables"):
                    np.testing.assert_array_equal(again[name], gpu[name], name)
                    self.assertFalse(np.array_equal(gpu[name], cpu[name]), name)
                    self.assertLess(worst_z(cpu[name], gpu[name]), 5.5, name)

    def test_random_outcomes_everywhere(self):
        """A random Clifford circuit, its outcomes random almost everywhere: every record rate and pair coincidence
        within 5.5 sigma of the CPU's."""
        program = random_clifford().noise(Depolarize(0.01)).program()
        cpu, gpu = cpu_gpu(program, 2 * SHOTS, records=True)
        self.assertFalse(np.array_equal(gpu["records"], cpu["records"]), "the walk ran on the CPU")
        self.assertLess(worst_z(cpu["records"], gpu["records"]), 5.5, "records")

    def test_auto_takes_records_from_a_million_shots(self):
        """With records, auto samples on the CPU below `_core.frame_records_from` (1e6) shots and on the GPU from
        it; device="gpu" takes the GPU at any size and device="cpu" never."""
        n = _core.frame_records_from
        for basis in BASES:
            with self.subTest(basis=basis):
                program = surface(3).memory(3, basis=basis).noise(Depolarize(0.01)).program()
                before = _core.gpu_note()

                def run(shots, device):
                    return bytes(_core.frame_sample(program, shots, 5, records=True, device=device)["records"])

                small, big = run(n - 32, "auto"), run(n, "auto")
                tiny = run(1000, "gpu")
                fell_back(before)
                self.assertEqual(small, run(n - 32, "cpu"), "auto below the cut")
                self.assertNotEqual(big, run(n, "cpu"), "auto from the cut")
                self.assertNotEqual(tiny, run(1000, "cpu"), "gpu at 1000 shots")


class Tables(Case):
    def test_tables_are_read_only_buffers_that_outlive_their_dict(self):
        """`frame_sample`'s tables are the core's own buffers (`_core.Table`), on the CPU and on the GPU: a read-only buffer of the packed rows, the same bytes as `bytes(t)`, alive while a view holds it, in both bases."""
        for basis in BASES:
            for gpu in ("cpu", "gpu"):
                with self.subTest(basis=basis, gpu=gpu):
                    program = surface(3).memory(3, basis=basis).noise(Depolarize(0.01)).program()
                    os.environ["QLIFF_GPU"] = gpu
                    before = _core.gpu_note()
                    try:
                        raw = _core.frame_sample(program, SHOTS, 3)
                    finally:
                        del os.environ["QLIFF_GPU"]
                    fell_back(before)
                    t = raw["detectors"]
                    self.assertIsInstance(t, _core.Table)
                    self.assertEqual(len(t), SHOTS * ((program.n_detectors + 7) // 8))
                    view = memoryview(t)
                    self.assertTrue(view.readonly)
                    with self.assertRaises(TypeError):
                        view[0] = 1
                    want = bytes(t)
                    del raw, t
                    self.assertEqual(view.tobytes(), want)
                    np.testing.assert_array_equal(np.frombuffer(view, np.uint8), np.frombuffer(want, np.uint8))
                    self.assertEqual(
                        len(_core.frame_sample(program, 10, 3, observables=False)["observables"]),
                        0,
                    )


@unittest.skipUnless(_core.shot_gpu(), "no GPU")
class TestShotGpu(Case):
    def setUp(self):
        warnings.simplefilter("ignore")

    def fell_back(self, before):
        """Skip when a GPU launch failed since `before` (the core's note then) and the CPU ran it instead."""
        if _core.gpu_note() != before:
            self.skipTest(f"the GPU fell back to the CPU: {_core.gpu_note()}")

    def _program(self, basis):
        return (
            surface(3).memory(3, basis=basis).noise(Depolarize(1e-3) + Stark(0.05) + ZZ(0.02) + Leakage(2e-3)).program()
        )

    def test_coupled_bytes(self):
        """Coupled shots and their replays: the GPU's records, detectors and observables are the CPU's byte for byte."""
        for basis in BASES:
            with self.subTest(basis=basis):
                p = self._program(basis)
                ptr = np.arange(2001, dtype=np.uint64).tobytes()
                faults = (
                    np.stack(
                        [
                            np.sort(np.random.default_rng(1).integers(0, p.n_sites, 2000)),
                            np.zeros(2000, int),
                        ],
                        1,
                    )
                    .astype(np.uint32)
                    .tobytes()
                )
                for call in (
                    lambda device: _core.shot_coupled(p, 2000, 5, records=True, device=device),
                    lambda device: _core.shot_coupled_replay(
                        p,
                        np.arange(2000, dtype=np.uint32).tobytes(),
                        ptr,
                        faults,
                        5,
                        records=True,
                        device=device,
                    ),
                ):
                    before = _core.gpu_note()
                    a, b = call("cpu"), call("gpu")
                    self.fell_back(before)
                    for k in ("records", "detectors", "observables"):
                        self.assertEqual(a[k], b[k], k)

    def test_sample_law(self):
        """Plain shots: every detector's rate on the GPU within 5 sigma of the CPU's, and the logical rate too."""
        for basis in BASES:
            with self.subTest(basis=basis):
                p, n = self._program(basis), 40_000
                rates, before = [], _core.gpu_note()
                for device in ("cpu", "gpu"):
                    raw = _core.shot_sample(p, n, 3, device=device)
                    d = _abi.table(raw["detectors"], n, p.n_detectors)
                    o = _abi.table(raw["observables"], n, p.n_observables)
                    rates.append(
                        np.concatenate(
                            [
                                np.unpackbits(d, axis=1, bitorder="little")[:, : p.n_detectors].mean(0),
                                np.unpackbits(o, axis=1, bitorder="little")[:, : p.n_observables].mean(0),
                            ]
                        )
                    )
                self.fell_back(before)
                pooled = (rates[0] + rates[1]) / 2
                z = np.abs(rates[0] - rates[1]) / np.sqrt(np.maximum(pooled * (1 - pooled), 1e-12) * 2 / n)
                self.assertLess(z.max(), 5.0)
