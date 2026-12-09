"""The tools around qliff: `qliff status` names every part, and `qliff tune` saves this machine's settings for the next import."""

import json
import os
import subprocess
import sys
import tempfile
from unittest import mock

import qliff
from qliff import _tune

from ..harness import Case, native

PARTS = (
    "CPU ",
    " build · ",
    "RAM ",
    "threads",
    "GPU ",
    "Pauli sampling, records",
    "Pauli sampling, no records",
    "other sampling",
    "BP decoders",
    "TN decoder",
    "other decoders",
    "DEM",
)


def run(code: str, cache: str, **env) -> str:
    base = {k: v for k, v in os.environ.items() if k != "RAYON_NUM_THREADS"}
    return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True,
                          env={**base, "XDG_CACHE_HOME": cache, **env}).stdout  # fmt: skip


class StatusTests(Case):
    def test_names_each_part(self):
        """status() names the CPU, RAM, threads, GPU and each part, on the machine as it is."""
        out = qliff.status()
        for part in PARTS:
            self.assertIn(part, out)

    @native("a subprocess")
    def test_gpu_off(self):
        """`python -m qliff status` with QLIFF_GPU=cpu: the GPU line says off, and the table has every part on the CPU."""
        out = subprocess.run([sys.executable, "-m", "qliff", "status"], capture_output=True, text=True, check=True,
                             env={**os.environ, "QLIFF_GPU": "cpu"}).stdout  # fmt: skip
        for part in PARTS:
            self.assertIn(part, out)
        self.assertIn("GPU  off · QLIFF_GPU=cpu", out)
        rows = [line for line in out.splitlines() if line.startswith(PARTS[5:])]
        self.assertEqual(len(rows), len(PARTS[5:]))
        for row in rows:
            self.assertTrue(row.endswith("  CPU"), row)


class TuneTests(Case):
    def test_saves_and_reads_back(self):
        """
        A tune on the CPU alone (a small budget) saves a file that a new import reads and status shows; a set
        RAYON_NUM_THREADS wins over it, and a file of another CPU is ignored.
        """
        with tempfile.TemporaryDirectory() as cache:
            file = os.path.join(cache, "qliff", "tune.json")
            with mock.patch.dict(os.environ, {"XDG_CACHE_HOME": cache, "QLIFF_GPU": "cpu"}), \
                    mock.patch.object(_tune, "busy", lambda: (0.0, None)):  # fmt: skip
                got = _tune.tune(budget=20, say=lambda _: None)
                self.assertEqual(_tune.path(), file)
            self.assertTrue(os.path.exists(file))
            self.assertLess(got["seconds"], 20)
            self.assertIn(
                f"tuned {got['date']}",
                run("import qliff; print(qliff.status())", cache),
            )

            with open(file) as f:
                saved = json.load(f)
            saved["threads"] = 3
            saved["gpu"] = {
                "name": "an old GPU",
                "shot": [1.0] * 4,
                "frame": [1.0] * 4,
                "bp_cut": 4096,
            }
            with open(file, "w") as f:
                json.dump(saved, f)
            threads = "import qliff; print(qliff._core.machine()[2])"
            self.assertEqual(run(threads, cache).strip(), "3")
            self.assertEqual(run(threads, cache, RAYON_NUM_THREADS="2").strip(), "2")

            saved["key"]["cpu"] = "another CPU"
            with open(file, "w") as f:
                json.dump(saved, f)
            self.assertNotEqual(run(threads, cache).strip(), "3")
            self.assertIn("not tuned", run("import qliff; print(qliff.status())", cache))

    def test_refuses_when_busy(self):
        """A machine past half busy (CPU over all cores, or the GPU) gets no tune and no file: its timings would be skewed."""
        with tempfile.TemporaryDirectory() as cache:
            for load in ((0.63, None), (0.1, 0.8)):
                said = []
                with mock.patch.dict(os.environ, {"XDG_CACHE_HOME": cache}), mock.patch.object(
                    _tune, "busy", lambda: load
                ):
                    self.assertEqual(_tune.tune(budget=20, say=said.append), {})
                self.assertIn("busy", said[0])
                self.assertFalse(os.path.exists(os.path.join(cache, "qliff", "tune.json")))
        cpu, gpu = _tune.busy(0.1)
        self.assertTrue(0.0 <= cpu <= 1.0 and (gpu is None or 0.0 <= gpu <= 1.0))

    def test_a_failing_gpu_is_left_unused(self):
        """
        A saved GPU that failed its test launch (`"fails"`, by name): the next import leaves it unused, so status
        shows it by name as not used, why, and every part on the CPU (a wgpu GPU's GL backend may take its place).
        """
        from qliff import _core

        name = _core.frame_gpu()
        if not name:
            self.skipTest("no GPU")
        with tempfile.TemporaryDirectory() as cache:
            os.makedirs(os.path.join(cache, "qliff"))
            with open(os.path.join(cache, "qliff", "tune.json"), "w") as f:
                json.dump(
                    {
                        "key": _tune.key(),
                        "date": "2026-11-27",
                        "threads": None,
                        "gpu": {"fails": {name: "a test launch failed"}},
                    },
                    f,
                )
            out = run("import qliff; print(qliff.status())", cache)
        self.assertIn("a test launch failed", out)
        if "wgpu GL" in out:
            return
        self.assertIn("failed a test launch, not used", out)
        for part in ("Pauli sampling", "other sampling", "BP decoders"):
            self.assertTrue(
                next(line for line in out.splitlines() if line.startswith(part)).endswith("  CPU"),
                part,
            )
