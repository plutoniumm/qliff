"""
The dash's capture layer (docs/.vitepress/theme/dash/capture.py) under CPython: what it keeps of each sample and
decode call a program makes. Run from the repo root after `./do develop`: python docs/test/dash_capture.py
"""

import importlib.util
import pathlib
import sys
import unittest
import warnings

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))  # the repo root, for qliff
spec = importlib.util.spec_from_file_location("dash_capture", HERE.parent / ".vitepress/theme/dash/capture.py")
capture = importlib.util.module_from_spec(spec)
sys.modules["dash_capture"] = capture
spec.loader.exec_module(capture)

SURFACE = """from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import Depolarize
s = surface(3).memory(3).noise(Depolarize(0.01)).sample(5000, seed=1)
mwpm(s)
"""


def run(code, **limits):
    # the user's code as the dash runs it: fresh globals, compiled as "<exec>"
    capture.reset()
    capture.install(limits)
    g = {"__name__": "__main__"}
    exec(compile(code, "<exec>", "exec"), g)
    return capture.payload(), g


def table(call, name):
    w = (call["widths"][name] + 7) // 8
    return np.frombuffer(call["tables"][name], np.uint8).reshape(call["kept"], w)


class Capture(unittest.TestCase):
    def test_sample_and_decode_captured(self):
        p, _ = run(SURFACE)
        samples = [c for c in p["calls"] if c["kind"] == "sample"]
        decodes = [c for c in p["calls"] if c["kind"] == "decode"]
        self.assertEqual(sorted(c["basis"] for c in samples), ["X", "Z"])
        self.assertEqual(len(decodes), 2)
        for c in samples:
            self.assertEqual((c["shots"], c["kept"]), (5000, 1000))
            self.assertEqual(c["capped"], [])
            self.assertEqual(c["line"], 4)
        for d in decodes:
            of = p["calls"][d["of"]]
            self.assertEqual((of["kind"], of["basis"]), ("sample", d["basis"]))
            self.assertEqual(d["decoder"], "mwpm")
            self.assertEqual(len(d["predictions"]), 1000)  # one observable: one byte per kept row
            self.assertEqual(len(d["fails"]), 1000)

    def test_kept_rows_match_the_call(self):
        p, g = run(SURFACE)
        for c in p["calls"]:
            if c["kind"] == "sample":
                mine = g["s"][c["basis"]]
                for name in ("detectors", "observables"):
                    self.assertTrue(np.array_equal(table(c, name), mine.packed(name)[:1000]), (c["basis"], name))
                t = c["truth"]
                ptr = np.frombuffer(t["fault_ptr"], "<u4")
                self.assertEqual(len(ptr), 1001)
                self.assertEqual(len(np.frombuffer(t["faults"], "<u4")), 2 * ptr[-1])
                # every fired (site, branch) has its mechanism, and the mechanisms exist
                faults = {tuple(f) for f in np.frombuffer(t["faults"], "<u4").reshape(-1, 2).tolist()}
                mapped = {(s, b): m for s, b, m, _p in c["dem"]["of_fault"]}
                # each fault's Pauli, a letter per qubit of its site
                for s, _b, _m, pauli in c["dem"]["of_fault"]:
                    self.assertEqual(len(pauli), len(c["sites"][s][2]), pauli)
                    self.assertTrue(set(pauli) <= set("IXYZ") and set(pauli) != {"I"}, pauli)
                self.assertEqual(faults, set(mapped))
                self.assertTrue(all(-1 <= m < len(c["dem"]["mechanisms"]) for m in mapped.values()))

    def test_lines(self):
        code = """from qliff import Circuit
from qliff.codes import surface
from qliff.noise import Depolarize
c = (Circuit(2).H(0)
     .CX(0, 1)
     .M(0, 1))
c.noise(Depolarize(0.01)).sample(10, seed=1)
exp = surface(3).memory(2, basis="Z")
exp.noise(Depolarize(0.01)).sample(10, seed=1)
"""
        p, _ = run(code)
        small, big = p["calls"]
        self.assertEqual([(i[0], i[3]) for i in small["instructions"]], [("H", 4), ("CX", 5), ("M", 6)])
        self.assertEqual(small["line"], 7)
        self.assertEqual({i[3] for i in big["instructions"]}, {8})
        self.assertEqual(big["line"], 9)

    def test_caps(self):
        code = """from qliff import Circuit
from qliff.noise import Depolarize
Circuit(200).H(*range(200)).M(*range(200)).noise(Depolarize(0.01)).sample(10, seed=1)
"""
        p, _ = run(code)
        (c,) = p["calls"]
        self.assertIn("qubits", c["capped"])
        self.assertNotIn("truth", c)
        self.assertEqual(c["kept"], 10)

        # room for one call's truth: the latest one loses it
        one = capture._size(run(SURFACE)[0]["calls"][0])
        p, _ = run(SURFACE, size=int(1.5 * one))
        first, second = [c for c in p["calls"] if c["kind"] == "sample"]
        self.assertIn("truth", first)
        self.assertNotIn("truth", second)
        self.assertIn("size", second["capped"])

    def test_error_keeps_earlier_calls(self):
        code = """from qliff import Circuit
from qliff.noise import Depolarize
Circuit(2).H(0).CX(0, 1).M(0, 1).noise(Depolarize(0.01)).sample(100, seed=1)
1 / 0
"""
        with self.assertRaises(ZeroDivisionError):
            run(code)
        (c,) = capture.payload()["calls"]
        self.assertEqual((c["kind"], c["shots"]), ("sample", 100))

    def test_user_dem_still_warns(self):
        # qliff warns once, on a map's first build: the capture's own build must not take that warning from the user
        code = """from qliff import Circuit
from qliff.noise import Depolarize
c = Circuit(3).H(1).CX(1, 2).M(1, 2).noise(Depolarize(0.02))
c.sample(10, seed=1)
"""
        for mine, warned in ((code + "c.dem()\n", True), (code, False)):
            with warnings.catch_warnings(record=True) as got:
                warnings.simplefilter("always")
                run(mine.replace("0.02", "0.03" if warned else "0.04"))  # a cold build each time
            self.assertEqual(any("no fault reaches" in str(w.message) for w in got), warned, mine)

    def test_separate_run_decoder_truth(self):
        # a leaky program samples on another path with truth: its decode call keeps the observables it read
        code = """from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import Depolarize, Leakage
s = surface(3).memory(2, basis="Z").noise(Depolarize(0.01) + Leakage(0.01)).sample(3000, seed=2)
mwpm(s)
"""
        p, g = run(code)
        sample, dec = p["calls"]
        self.assertIn("separate run", sample["capped"])
        self.assertEqual(dec["observables"], g["s"].packed("observables")[: dec["kept"]].tobytes())

    def test_no_calls(self):
        p, _ = run("x = 1 + 1\n")
        self.assertEqual(p["calls"], [])


if __name__ == "__main__":
    unittest.main()
