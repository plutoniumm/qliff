"""
The Pyodide check: the same work natively (`python -m tests.pyodide_run`) and in wasm (`node tests/pyodide.mjs`),
one JSON line a step (its digest and seconds); the two runs' digests must match. `--suite tests.algo.test_dem ...` runs
those test modules instead, one JSON line a test (its outcome, why, and seconds), to compare native and wasm.
"""

import hashlib
import json
import sys
import time

import numpy as np

from qliff.codes import surface
from qliff.decoders import (
    bp,
    bplsd,
    bposd,
    correlated,
    mld,
    mwpm,
    tesseract,
    tn,
    trellis,
    uf,
)
from qliff.noise import AD, Depolarize, Readout

QUIET = Depolarize(0.004) + Readout(0.01)


def digest(x) -> str:
    h = hashlib.sha256()
    for a in x if isinstance(x, (list, tuple)) else [x]:
        h.update(np.ascontiguousarray(a).tobytes() if isinstance(a, np.ndarray) else repr(a).encode())

    return h.hexdigest()[:16]


def step(name, f):
    t = time.perf_counter()
    out = f()
    print(
        json.dumps(
            {
                "step": name,
                "digest": digest(out),
                "s": round(time.perf_counter() - t, 4),
            }
        ),
        flush=True,
    )

    return out


def main(heavy: bool = True):
    for basis in "XZ":
        exp = surface(3).memory(3, basis)
        noisy = exp.noise(QUIET)
        shots = step(f"{basis} sample frame", lambda: noisy.sample(20_000, seed=1))
        step(
            f"{basis} digest frame",
            lambda: [shots.detectors, shots.observables, shots.records],
        )
        step(
            f"{basis} sample shot (AD)",
            lambda: [exp.noise(AD(50e-6) + QUIET).sample(2_000, seed=2).detectors],
        )
        step(f"{basis} dem", lambda: noisy.dem().text())
        for name, dec in (("uf", uf), ("mwpm", mwpm), ("correlated", correlated), ("bp", bp), ("bposd", bposd),
                          ("bplsd", bplsd), ("trellis", trellis), ("tesseract", tesseract), ("mld", mld), ("tn", tn)):  # fmt: skip
            step(f"{basis} {name}", lambda: [dec(shots).predictions])
        step(
            f"{basis} expect",
            lambda: exp.noise(AD(50e-6) + QUIET).expect(basis * 3, on=(0, 1, 2), shots=4_000, seed=3, error=True),
        )
    step(
        "both mwpm fails",
        lambda: mwpm(surface(3).memory(3).noise(QUIET).sample(20_000, seed=1)).fails,
    )


RANK = {
    "ok": 0,
    "skip": 1,
    "fail": 2,
    "error": 3,
}


def suite(names):
    import traceback
    import unittest

    seen, start = {}, {}

    class Log(unittest.TestResult):
        def mark(self, test, what, why=""):
            if RANK[what] >= RANK[seen.get(test.id(), ("ok",))[0]]:
                seen[test.id()] = (what, why)

        def startTest(self, test):
            start[test.id()] = time.perf_counter()
            seen.setdefault(test.id(), ("ok", ""))

        def stopTest(self, test):
            what, why = seen[test.id()]
            print(
                json.dumps(
                    {
                        "test": test.id(),
                        "is": what,
                        "why": why,
                        "s": round(time.perf_counter() - start[test.id()], 2),
                    }
                ),
                flush=True,
            )

        def addSkip(self, test, why):
            self.mark(test, "skip", why)

        def addFailure(self, test, err):
            self.mark(test, "fail", self._exc_info_to_string(err, test)[-800:])

        def addError(self, test, err):
            self.mark(test, "error", self._exc_info_to_string(err, test)[-800:])

        def addSubTest(self, test, sub, err):
            if err is not None:
                (self.addFailure if issubclass(err[0], test.failureException) else self.addError)(test, err)

        def addUnexpectedSuccess(self, test):
            self.mark(test, "fail", "unexpected success")

    for name in names:
        try:
            tests = unittest.defaultTestLoader.loadTestsFromName(name)
        except Exception:
            print(
                json.dumps(
                    {
                        "test": name,
                        "is": "error",
                        "why": traceback.format_exc()[-800:],
                        "s": 0,
                    }
                ),
                flush=True,
            )
            continue
        tests.run(Log())


if __name__ == "__main__":
    if sys.argv[1:2] == ["--suite"]:
        suite(sys.argv[2:])
    else:
        main(heavy="--light" not in sys.argv)
