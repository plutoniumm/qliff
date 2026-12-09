"""
The test harness. One convention:

* a test file is `tests/<order>/test_<area>.py`, the order one of three: `algo` (exact and
  deterministic: known answers, identities, golden bytes), `integration` (end-to-end runs) and
  `stats` (few laws, bounds wide enough never to fail by chance); its cases subclass `Case` (a
  `unittest.TestCase` with the helpers below); one docstring line per test says what it checks
  (it becomes the report table);
* `./do test` runs everything: the Rust unit tests, then `python -m tests` (every
  `tests/<order>/test_*.py`). `python -m tests circuit noise` runs just those areas, and
  `python -m tests algo` one order. Files run `QLIFF_JOBS` at a time, each in its own process
  (default: one per 8 cores). `MDR_OUT=docs/tests` also writes one markdown report per file,
  `<order>-<area>.md`;
* every test of a code, a decoder or a noise piece runs in both bases: loop
  `for basis in BASES` under `self.subTest(basis=basis)`, or use `Case.both`;
* a test that needs a reference tool is marked `@needs("stim")` and skips without
  it; a long one is marked `@slow` and runs only under `QLIFF_SLOW=1`.

The reporter below came with qliff 0.5 (test/MDR.py, itself from qudit).
"""

from __future__ import annotations

import importlib.util
import os
import sys
import time
import traceback
import unittest
from pathlib import Path

import numpy as np

OUT_DIR = os.environ.get("MDR_OUT")
BASES = ("X", "Z")
ORDERS = ("algo", "integration", "stats")
HERE = Path(__file__).parent

load = unittest.defaultTestLoader.loadTestsFromTestCase


def f32(x):
    """`x` as the error table stores it: the f32 rate (every rate crosses to the core as f32)."""
    out = np.asarray(x, dtype=np.float64).astype(np.float32).astype(np.float64)

    return float(out) if out.ndim == 0 else out


def needs(*modules: str):
    """Skip unless every module imports (a reference tool: stim, pymatching, ldpc, ...)."""
    missing = [m for m in modules if importlib.util.find_spec(m) is None]

    return unittest.skipIf(missing, f"needs {', '.join(missing)}")


slow = unittest.skipUnless(os.environ.get("QLIFF_SLOW"), "slow: set QLIFF_SLOW=1")


def native(why: str):
    """Skip under Pyodide (wasm: one thread, no subprocess, no GPU, 4 GB at most), naming what the test needs."""
    return unittest.skipIf(sys.platform == "emscripten", f"native: {why}")


def zoo(noise=None) -> dict:
    """
    The five kinds of circuit every noise piece and every general decoder is tested on,
    as {name: experiment}. The four codes are both-bases memories
    (`Both`); the fifth is not a code. `noise` is attached to each when given.
    """
    from qliff import Circuit
    from qliff.codes import bivariate_bicycle, hex_color, repetition, surface

    ghz = Circuit(4).H(0).CX(0, 1).CX(1, 2).CX(2, 3).tick().M(0, 1, 2, 3)
    ghz.detector(0, 1).detector(1, 2).detector(2, 3)
    out = {
        "surface": surface(3).memory(3),
        "repetition": repetition(5).memory(3),
        "colour": hex_color(3).memory(2),
        "qldpc": bivariate_bicycle().memory(2),
        "ghz": ghz,
    }

    return out if noise is None else {k: v.noise(noise) for k, v in out.items()}


def swap_xz(program):
    """
    `program` conjugated by a Hadamard on every qubit: X and Z swapped everywhere, in
    the gates, the measurements and the noise. Its shots must have the statistics of
    the original's (X and Z are one coin).
    """
    from qliff import _abi, _core

    a = {k: bytes(v) for k, v in program.arrays().items()}
    ops = _abi.from_bytes(a["ops"], "u4", (-1, 4))
    h = lambda q: [0 | 0 << 8, q, _abi.NONE, 0]  # noqa: E731  K_GATE, OP_H
    rows = [h(q) for q in range(program.n_qubits)]
    for op in ops.tolist():
        if op[0] & 0xFF in (0, 1):
            qs = [q for q in op[1:3] if q != _abi.NONE] if op[0] & 0xFF == 0 else [op[1]]
            rows += [h(q) for q in qs] + [op] + [h(q) for q in qs]
        else:
            rows.append(op)
    a["ops"] = _abi.to_bytes(rows, "u4")
    bops = _abi.from_bytes(a["branch_ops"], "u4", (-1, 2)).copy()
    x, z = bops[:, 0] == 3, bops[:, 0] == 5
    bops[x, 0], bops[z, 0] = 5, 3
    if np.isin(bops[:, 0], (3, 4, 5), invert=True).any():
        raise NotImplementedError("swap_xz: Pauli branches only (use noise.positive() pieces without resets)")
    a["branch_ops"] = _abi.to_bytes(bops, "u4")

    return _core.Program(program.n_qubits, a)


class Case(unittest.TestCase):
    """Base test case: stabiliser assertions, both-bases and statistics helpers."""

    def both(self, check) -> None:
        """Run `check(basis)` for X and for Z, each its own sub-test."""
        for basis in BASES:
            with self.subTest(basis=basis):
                check(basis)

    def assertRate(self, k, n, p, sigmas: float = 5.0, msg=None):
        """k successes in n trials are within `sigmas` of probability p."""
        sd = max((n * p * (1.0 - p)) ** 0.5, 1.0)
        self.assertLessEqual(
            abs(k - n * p),
            sigmas * sd,
            msg or f"{k}/{n} is not {p:.4g} within {sigmas} sigma",
        )

    def assertSameStatistics(self, a, b, sigmas: float = 5.0, msg=None):
        """Two (shots, n) 0/1 arrays have the same column rates and pair correlations."""
        a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
        self.assertEqual(a.shape[1], b.shape[1], "different numbers of columns")
        # 0/1 entries cannot overflow: the matmul warnings are Accelerate's spurious FP flags
        with np.errstate(all="ignore"):
            pairs = (a.T @ a / len(a), b.T @ b / len(b))
        for name, fa, fb in (("rate", a.mean(0), b.mean(0)), ("pair", *pairs)):
            sd = np.sqrt(fa * (1 - fa) / len(a) + fb * (1 - fb) / len(b)) + 1e-12
            worst = float(np.max(np.abs(fa - fb) / sd, initial=0.0))
            self.assertLessEqual(worst, sigmas, msg or f"{name} statistics differ by {worst:.1f} sigma")

    def assertExpectation(self, got, want, atol=1e-9, msg=None):
        """Assert an expectation value matches within an absolute tolerance."""
        self.assertLessEqual(
            abs(float(got) - float(want)),
            atol,
            msg or f"expectation {got} != {want} (atol={atol})",
        )


class _Reporter(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.records = []

    @staticmethod
    def _doc(test):
        return (test._testMethodDoc or "").strip()

    @staticmethod
    def _exc(err):
        return "".join(traceback.format_exception_only(err[0], err[1])).strip()

    def addSuccess(self, test):
        super().addSuccess(test)
        self.records.append((test._testMethodName, self._doc(test), "pass", ""))

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.records.append((test._testMethodName, self._doc(test), "fail", self._exc(err)))

    def addError(self, test, err):
        super().addError(test, err)
        self.records.append((test._testMethodName, self._doc(test), "error", self._exc(err)))

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.records.append((test._testMethodName, self._doc(test), "skip", reason))


class Exam:
    """A named group of questions that runs to a markdown report + console summary."""

    def __init__(self, name, desc, file):
        self.name = name
        self.desc = desc
        self.file = None
        if OUT_DIR:
            os.makedirs(OUT_DIR, exist_ok=True)
            self.file = os.path.join(OUT_DIR, file)

    def run(self, suite) -> int:
        result = _Reporter()
        t0 = time.perf_counter()
        suite(result)
        dt = time.perf_counter() - t0
        if self.file:
            self._write(result, dt)

        npass = sum(1 for r in result.records if r[2] == "pass")
        ntot = len(result.records)
        ok = result.wasSuccessful()
        print(
            f"{'PASS' if ok else 'FAIL'}  {self.name}: {npass}/{ntot} in {dt * 1000:.0f}ms"
            + (f"  -> {os.path.relpath(self.file)}" if self.file else "")
        )
        if not ok:
            for nm, _doc, st, detail in result.records:
                if st in ("fail", "error"):
                    print(f"      {st.upper()} {nm}: {detail}")
        return 0 if ok else 1

    def _write(self, result, dt):
        emoji = {
            "pass": "✅ pass",
            "fail": "❌ fail",
            "error": "⚠️ error",
            "skip": "⏭️ skip",
        }
        npass = sum(1 for r in result.records if r[2] == "pass")
        lines = [
            f"# {self.name}",
            "",
            self.desc,
            "",
            f"**{npass}/{len(result.records)} passed** in {dt * 1000:.0f}ms",
            "",
            "| Test | What it does | Result |",
            "| ---- | ------------ | ------ |",
        ]
        for nm, doc, st, _detail in result.records:
            what = " ".join(doc.split())
            what = (what.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("|", "\\|")) or "—"
            lines.append(f"| `{nm}` | {what} | {emoji.get(st, '?')} |")

        failures = [(nm, detail) for nm, _doc, st, detail in result.records if st in ("fail", "error") and detail]
        if failures:
            lines += ["", "## Failures", ""]
            for nm, detail in failures:
                lines += [f"### `{nm}`", "", "```", detail, "```", ""]

        with open(self.file, "w") as f:
            f.write("\n".join(lines))


def run_file(f: Path) -> int:
    """Run one test file in this process and print its summary line; 1 if it failed."""
    name = f"tests.{f.parent.name}.{f.stem}"
    try:
        suite = unittest.defaultTestLoader.loadTestsFromName(name)
    except Exception:
        print(f"FAIL  {f.parent.name}/{f.stem[5:]}: could not be loaded\n{traceback.format_exc()}")
        return 1
    doc = (sys.modules[name].__doc__ or "").strip().split("\n")[0]

    return Exam(f"{f.parent.name}/{f.stem[5:]}", doc, f"{f.parent.name}-{f.stem[5:]}.md").run(suite)


def main(argv=None) -> int:
    """
    `python -m tests [order | area ...]`: run tests/<order>/test_*.py (or just the named orders and
    areas), QLIFF_JOBS files at a time (default: a file per 8 cores), each in its own process.
    """
    areas = list(sys.argv[1:] if argv is None else argv)
    if areas[:1] == ["--file"]:
        return run_file(HERE / areas[1])
    files = sorted(f for order in ORDERS for f in (HERE / order).glob("test_*.py"))
    if areas:
        files = [
            f for f in files if any(a in (f.parent.name, f.stem[5:]) or f.stem.startswith(f"test_{a}_") for a in areas)
        ]
    cores = os.cpu_count() or 1
    jobs = 1 if sys.platform == "emscripten" else int(os.environ.get("QLIFF_JOBS", max(1, cores // 8)))
    if jobs <= 1 or len(files) <= 1:
        failed = sum(run_file(f) for f in files)
    else:
        import subprocess
        from concurrent.futures import ThreadPoolExecutor

        files.sort(key=lambda f: -f.stat().st_size)
        env = {
            **os.environ,
            "RAYON_NUM_THREADS": os.environ.get("RAYON_NUM_THREADS", str(max(1, cores // jobs))),
        }

        def one(f):
            cmd = [sys.executable, "-m", "tests", "--file", str(f.relative_to(HERE))]
            out = subprocess.run(cmd, cwd=HERE.parent, env=env, capture_output=True, text=True)
            print(
                out.stdout + out.stderr[-4000:] * bool(out.returncode),
                end="",
                flush=True,
            )

            return int(out.returncode != 0)

        with ThreadPoolExecutor(jobs) as pool:
            failed = sum(pool.map(one, files))

    print(f"{len(files) - failed}/{len(files)} test files passed")

    return 1 if failed else 0
