"""Four examples of the 1.0 API, run as written, and what their comments promise."""

import ast
import contextlib
import io
import os
import sys
from types import SimpleNamespace

import numpy as np

from qliff.codes import surface
from qliff.noise import SI1000, Depolarize, Readout

from ..harness import BASES, Case

SLOW = bool(os.environ.get("QLIFF_SLOW"))
SHOTS = 1024 if SLOW else 4
BATCH = 512 if SLOW else 256

EXAMPLE_1 = """
from qliff.codes import surface
from qliff.decoders import mwpm, tesseract
from qliff.noise import SI1000

code = surface(5).deform("H", on="odd")      # the XZZX code
exp = code.memory(rounds=17)                 # X and Z memory; every X and Z check is a detector

shots = exp.noise(SI1000(1e-3)).sample(SHOTS)
mwpm(shots).fails                            # {"X": ..., "Z": ...}
tesseract(shots).fails                       # decodes on the full X+Z graph, Y errors included
"""

EXAMPLE_2 = """
from qliff import Circuit
from qliff.noise import GAD

def repeater(hops):
    n = 2 * hops
    c = Circuit(n)
    for i in range(0, n, 2):
        c.H(i).CX(i, i + 1)                    # a Bell pair on every link
    for i in range(1, n - 1, 2):               # swap at every station
        c.CX(i, i + 1).H(i).M(i, i + 1)
        c.Z(n - 1, when=-2).X(n - 1, when=-1)  # fix the far end from the last two outcomes
    return c

for hops in (1, 2, 4, 8, 16):
    pair = repeater(hops).noise(GAD(gamma=0.02, p=0.9))   # p: share of the damping toward |0>
    xx, yy, zz = (pair.expect(p, on=(0, 2 * hops - 1)) for p in ("XX", "YY", "ZZ"))
    print(hops, (1 + xx - yy + zz) / 4)        # fidelity of the end-to-end pair; under 0.5 is useless
"""

EXAMPLE_3 = """
from qliff import Shots
from qliff.codes import surface
from qliff.decoders import Decoder, mwpm, tesseract
from qliff.noise import SI1000

class V7(Decoder):                               # a neural decoder, used like any other
    def __init__(self, weights):
        self.model = load(weights)
    def decode(self, shots):                     # called once per basis
        return self.model(shots.detectors, prior=shots.dem)

v7 = V7("step_000241560.safetensors")
exp = surface(5).memory(rounds=17)

shots = exp.noise(SI1000(1e-3)).sample(SHOTS)
for decoder in (mwpm, tesseract, v7):
    print(decoder(shots).fails)

real = Shots(exp.noise(SI1000(1e-3)), my_records)  # the user's own arrays of the chip's outcomes, per basis;
print(v7(real).fails)                            # the told noise attached gives the prior
"""

EXAMPLE_4 = """
told = SI1000(1e-3)
prior = exp.noise(told).dem()
for step in range(steps):
    batch = exp.noise(told.vary(0.5)).sample(BATCH)
    for basis in batch:                          # "X", then "Z"
        v7.model.train(batch[basis].detectors, batch[basis].observables, prior=prior[basis])
"""


class Model:
    """The stand-in for a trained network: it predicts no flip, and notes every call."""

    def __init__(self):
        self.calls, self.trained = [], []

    def __call__(self, detectors, prior):
        self.calls.append((detectors, prior))

        return np.zeros((len(detectors), prior.num_observables), np.uint8)

    def train(self, detectors, observables, prior):
        self.trained.append((detectors, observables, prior))


def run(source: str, ns: dict) -> tuple[list, str]:
    """
    Run an example as a user pastes it into Python, statement by statement: the values
    its bare expressions show (`mwpm(shots).fails`), and what it prints.
    """
    shown, out = [], io.StringIO()
    hook = sys.displayhook
    sys.displayhook = lambda value: value is None or shown.append(value)
    try:
        with contextlib.redirect_stdout(out):
            for node in ast.parse(source).body:
                exec(compile(ast.Interactive(body=[node]), "<example>", "single"), ns)
    finally:
        sys.displayhook = hook

    return shown, out.getvalue()


class Examples(Case):
    def assertPerBasis(self, fails):
        self.assertIsInstance(fails, dict)
        self.assertEqual(list(fails), list(BASES))
        for value in fails.values():
            self.assertIsInstance(value, (int, float))
            self.assertTrue(np.isfinite(value))

    def test_example_1(self):
        """Example 1: an XZZX surface code under SI1000 noise, d = 5; mwpm and tesseract each give fails per basis, X then Z."""
        shown, _out = run(EXAMPLE_1, {"SHOTS": SHOTS})
        self.assertEqual(len(shown), 2)
        for fails in shown:
            self.assertPerBasis(fails)

    def test_example_2(self):
        """Example 2: the repeater's end-to-end fidelity under GAD falls with every hop and crosses 0.5."""
        _shown, out = run(EXAMPLE_2, {})
        rows = [line.split() for line in out.splitlines()]
        self.assertEqual([int(h) for h, _f in rows], [1, 2, 4, 8, 16])
        f = [float(x) for _h, x in rows]
        self.assertTrue(
            all(a > b for a, b in zip(f, f[1:])),
            f"fidelity does not fall with hops: {f}",
        )
        self.assertGreater(f[0], 0.5, f)
        self.assertLess(f[-1], 0.5, f)

    def test_example_3(self):
        """
        Example 3: a user decoder is called once per basis, X then Z, with
        that basis's prior, and is scored next to mwpm and tesseract on simulated shots
        and on real records (here sampled from a second noise).
        """
        model = Model()
        exp = surface(5).memory(rounds=17)
        machine = exp.noise(Depolarize(0.004) + Readout(0.01)).sample(SHOTS, seed=2, records=True)
        ns = {
            "SHOTS": SHOTS,
            "load": lambda weights: model,
            "my_records": {b: s.records for b, s in machine.items()},
        }
        shown, out = run(EXAMPLE_3, ns)

        self.assertEqual(shown, [])
        printed = [ast.literal_eval(line) for line in out.splitlines()]
        self.assertEqual(len(printed), 4)
        for fails in printed:
            self.assertPerBasis(fails)

        shots, real = ns["shots"], ns["real"]
        sides = [shots["X"], shots["Z"], real["X"], real["Z"]]
        self.assertEqual(len(model.calls), 4, "V7.decode is called once per basis")
        for (detectors, prior), side in zip(model.calls, sides):
            self.assertIs(detectors, side.detectors)
            self.assertIs(prior, side.dem)
        for fails, got in ((printed[2], shots), (printed[3], real)):
            for basis in BASES:
                s = got[basis]
                self.assertAlmostEqual(fails[basis], float(s.weights @ s.observables.any(axis=1)))

    def test_example_4(self):
        """
        Example 4: every batch iterates "X" then "Z", and prior[basis] is the
        told map of the basis whose detectors and observables go with it.
        """
        model = Model()
        ns = {
            "BATCH": BATCH,
            "steps": 2,
            "SI1000": SI1000,
            "exp": surface(5).memory(rounds=17),
            "v7": SimpleNamespace(model=model),
        }
        run(EXAMPLE_4, ns)

        prior, batch = ns["prior"], ns["batch"]
        self.assertEqual(list(batch), list(BASES))
        self.assertEqual(len(model.trained), 2 * ns["steps"])
        for i, (detectors, observables, p) in enumerate(model.trained):
            basis = BASES[i % 2]
            self.assertIs(p, prior[basis])
            self.assertEqual(detectors.shape, (BATCH, prior[basis].num_detectors))
            self.assertEqual(observables.shape, (BATCH, prior[basis].num_observables))
        self.assertIs(model.trained[-2][0], batch["X"].detectors)
        self.assertIs(model.trained[-1][0], batch["Z"].detectors)
