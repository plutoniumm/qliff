"""qliff's rules (one coin, general pieces and decoders, tunable noise, same seed same bytes, plain errors), as things that pass or fail."""

import hashlib
import inspect
import os
import re
import subprocess
import sys
import warnings
from pathlib import Path

import numpy as np

import qliff
import qliff.codes
import qliff.decoders
import qliff.devices
import qliff.engine
import qliff.expect
import qliff.forensics
import qliff.noise
import qliff.rare
import qliff.sweep
import qliff.truth
from qliff import Both, Circuit, Shots, _abi, _core
from qliff.codes import surface
from qliff.decoders import Result, mwpm
from qliff.errors import NoPrior
from qliff.noise import (
    AD,
    Crosstalk,
    Dephase,
    Depolarize,
    Leakage,
    Modifier,
    Noise,
    Pauli,
    Piece,
    Readout,
)

from ..harness import BASES, Case, native, swap_xz, zoo
from .._kit import lattice, members, pieces

ROOT = Path(__file__).resolve().parents[2]

SURFACE = """\
from qliff import Circuit, Shots, Sim, Replay, Both, Dem, Simulator, PauliString
from qliff.noise import AD, GAD, Dephase, Depolarize, Pauli, Readout, Leakage, Crosstalk, Drift, Turn
from qliff.noise import Level, Detune, Clock
from qliff.noise import Noise, Piece, Modifier
from qliff.codes import surface, repetition, toric, hex_color, triangular, kagome, bacon_shor
from qliff.codes import hypergraph_product, bivariate_bicycle, from_stabilisers, from_gauges, Code
from qliff.devices import Device
from qliff.decoders import mwpm, correlated, bp, bposd, uf, trellis, tesseract, mld, tn, Decoder
from qliff.decoders import color, coherent
from qliff.forensics import detect
import qliff.expect, qliff.rare, qliff.sweep, qliff.truth
from qliff import rate, sweep, rare
"""
PUBLIC = (qliff, qliff.noise, qliff.codes, qliff.devices, qliff.decoders, qliff.forensics, qliff.engine,
          qliff.expect, sys.modules["qliff.rare"], sys.modules["qliff.sweep"], qliff.truth)  # fmt: skip
PARTS = {"data", "ancilla", "ancillas", "round", "rounds", "distance", "d"}
DECODER_CRATES = ("uf", "mwpm", "correlated", "bp", "tesseract", "trellis", "tn")
DECODERS = (
    "uf",
    "mwpm",
    "correlated",
    "bp",
    "bposd",
    "bplsd",
    "trellis",
    "tesseract",
    "mld",
    "tn",
)
SMALL = ("surface", "repetition", "ghz")
MUST = re.compile(r"\S must .+, got .+")


def acting(piece) -> Noise:
    return piece + Depolarize(0.002) if isinstance(piece, Modifier) else Noise(piece)


def other(piece) -> Piece:
    return Dephase(0.003) if piece.key == "depolarize" else Depolarize(0.002)


def code_words(names) -> list:
    return sorted({n for n in names if PARTS & set(n.lower().split("_"))})


def _inside(text: str, i: int) -> str:
    depth = 0
    for j in range(i, len(text)):
        depth += (text[j] in "([{") - (text[j] in ")]}")
        if not depth:
            return text[i + 1 : j]

    return text[i + 1 :]


def _top(text: str) -> list:
    parts, depth, start = [], 0, 0
    for j, ch in enumerate(text):
        depth += (ch in "([{") - (ch in ")]}")
        if ch == "," and not depth:
            parts.append(text[start:j])
            start = j + 1

    return parts + [text[start:]]


def rust_names(text: str):
    """
    (identifier, offset) for every function, function parameter and struct field
    declared in a Rust source, comments and the test module left out.
    """
    text = re.sub(
        r"//[^\n]*|/\*.*?\*/",
        lambda m: re.sub(r"[^\n]", " ", m.group()),
        text,
        flags=re.S,
    )
    # the test module comes last in every crate; cut at it. Parse properly if one ever does not
    text = text.split("#[cfg(test)]")[0]
    for m in re.finditer(r"\bfn\s+(\w+)[^(]*\(", text):
        yield m.group(1), m.start()
        for part in _top(_inside(text, m.end() - 1)):
            if ":" in part:
                yield from (
                    (w, m.start()) for w in re.findall(r"\w+", part.split(":", 1)[0]) if w not in ("mut", "ref")
                )
    for m in re.finditer(r"\bstruct\s+\w+[^{;(]*\{", text):
        for part in _top(_inside(text, m.end() - 1)):
            field = re.match(r"\s*(?:#\[.*?\]\s*)*(?:pub(?:\(\w+\))?\s+)?(\w+)\s*:", part, re.S)
            if field:
                yield field.group(1), m.start()


def surface_functions():
    """(name, function) for every public function and method of the surface's modules."""
    for mod in PUBLIC:
        for name in getattr(mod, "__all__", [n for n in dir(mod) if not n.startswith("_")]):
            obj = getattr(mod, name)
            if inspect.ismodule(obj) or not callable(obj):
                continue
            if inspect.isroutine(obj):
                yield f"{mod.__name__}.{name}", obj
                continue
            cls = obj if inspect.isclass(obj) else type(obj)
            for attr in dir(cls):
                f = getattr(cls, attr, None)
                if (not attr.startswith("_") or attr in ("__init__", "__call__")) and inspect.isroutine(f):
                    yield f"{mod.__name__}.{name}.{attr}", f


def frame(program, shots: int, seed: int) -> np.ndarray:
    raw = _core.frame_sample(program, shots, seed, records=False, detectors=True, observables=True)
    nd, no = program.n_detectors, program.n_observables

    return np.hstack(
        [
            _abi.unpack(_abi.table(raw["detectors"], shots, nd), nd),
            _abi.unpack(_abi.table(raw["observables"], shots, no), no),
        ]
    )


def site_table(circuit):
    """(piece name, instruction, qubits, branch weights) per noise site, and the program's arrays."""
    program = circuit.program()
    a = {k: bytes(v) for k, v in program.arrays().items()}
    ops = _abi.from_bytes(a["ops"], np.uint32, (-1, 4))
    ptr = _abi.from_bytes(a["table_ptr"], np.uint32)
    w = _abi.from_bytes(a["branch_w"], np.float32).astype(np.float64)
    sites = circuit.sites
    rows = []
    for i, t in enumerate(ops[(ops[:, 0] & 0xFF) == 2, 3].tolist()):
        piece, instr, qubits = sites[i]
        rows.append(
            (
                getattr(piece, "key", None),
                instr,
                qubits,
                w[ptr[t] : ptr[t + 1]].tobytes(),
            )
        )

    return rows, a


def digest(basis: str) -> str:
    """One hash of the bytes of a frame, a signed (shot) and a leaky (split) sample, seed 7."""
    h = hashlib.blake2b(digest_size=16)
    c = surface(3).memory(3, basis=basis)
    for noise in (Depolarize(0.01), AD(100e-6), Leakage(0.01)):
        s = c.noise(noise).sample(3000, seed=7, records=True)
        for name in ("records", "detectors", "observables"):
            h.update(np.ascontiguousarray(s.packed(name)).tobytes())
        h.update(s.weights.tobytes())

    return h.hexdigest()


class Easy(Case):
    def test_surface_imports(self):
        """Every public name of `SURFACE` imports."""
        for line in SURFACE.splitlines():
            with self.subTest(line=line):
                exec(line, {})

    def test_ships_no_number_files(self):
        """qliff ships no calibrations: no number file (JSON) is in the package."""
        self.assertEqual(sorted(p.name for p in (ROOT / "qliff").rglob("*.json")), [])

    def test_import_needs_numpy_only(self):
        """`import qliff` loads no scipy, as the browser (Pyodide with numpy alone) needs; `qliff.forensics` and its `faults` come on first use."""
        code = "import sys, qliff; assert 'scipy' not in sys.modules; qliff.forensics.faults.distance; print('ok')"
        run = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(run.stdout.strip(), "ok", run.stderr)


class Tunable(Case):
    def assertSameShots(self, a, b, shots=200, seed=11):
        sa, sb = a.sample(shots, seed=seed, records=True), b.sample(shots, seed=seed, records=True)
        for name in ("records", "detectors", "observables"):
            self.assertEqual(sa.packed(name).tobytes(), sb.packed(name).tobytes(), f"{name} differ")
        self.assertEqual(sa.weights.tobytes(), sb.weights.tobytes(), "weights differ")

    def test_removing_a_piece(self):
        """
        A piece removed, alone or with every piece of a sum,
        gives the noiseless circuit's shots bit for bit (same seed); removed from a sum,
        the rest's shots.
        """

        def check(basis):
            c = surface(3).memory(2, basis=basis)
            for label, p in pieces().items():
                with self.subTest(piece=label):
                    rest = other(p)
                    both = p + rest
                    self.assertSameShots(c.noise(Noise(p).without(p.key)), c)
                    self.assertSameShots(c.noise(both.without(p.key)), c.noise(rest))
                    self.assertSameShots(c.noise(both.without(p.key, rest.key)), c)

        self.both(check)

    def test_removing_the_device(self):
        """
        A device with every piece removed gives the noiseless shots bit
        for bit; a piece added to a device and removed again gives the device's.
        """

        def check(basis):
            c = surface(5).memory(2, basis=basis)
            dev = lattice().place(c)
            keys = {p.key for p in dev}
            self.assertNotIn("crosstalk", keys)
            self.assertSameShots(c.noise(dev.without(*keys)), c)
            self.assertSameShots(c.noise((dev + Crosstalk(1e-3)).without("crosstalk")), c.noise(dev))

        self.both(check)

    def test_all_removed_compiles_to_noiseless(self):
        """A noise with every piece removed, and a device with every piece removed, compile to the noiseless program's bytes."""

        def check(basis):
            for c, noise in (
                (surface(3).memory(2, basis=basis), Noise(*pieces().values())),
                (
                    surface(5).memory(2, basis=basis),
                    lattice().place(surface(5).memory(1)),
                ),
            ):
                with self.subTest(noise=type(noise).__name__):
                    empty = noise.without(*{p.key for p in noise})
                    self.assertEqual(len(empty), 0)
                    self.assertEqual(site_table(c.noise(empty))[1], site_table(c)[1])

        self.both(check)

    def test_set_changes_that_piece_only(self):
        """
        `set` re-rates one piece of a sum: the program changes, every site
        stays where it was, and the other piece's sites keep their weights. (A modifier
        has no sites of its own and is left out.)
        """

        def check(basis):
            c = surface(3).memory(2, basis=basis)
            for label, p in pieces().items():
                if isinstance(p, Modifier) or not p.rates:
                    continue
                with self.subTest(piece=label):
                    rest = other(p)
                    noise = p + rest
                    before, a = site_table(c.noise(noise))
                    after, b = site_table(c.noise(noise.set(**{p.key: 1.5 * p.params[p.rates[0]]})))
                    self.assertNotEqual(a, b, "set changed nothing")
                    self.assertEqual([r[:3] for r in before], [r[:3] for r in after])
                    self.assertEqual(
                        [r for r in before if r[0] == rest.key],
                        [r for r in after if r[0] == rest.key],
                    )

        self.both(check)


class General(Case):
    @native("9 GB of memory at its peak on imu, 16 threads (wasm has 4 GB)")
    def test_every_piece_on_the_zoo(self):
        """
        Every piece qliff.noise exports, on every member of
        zoo() (surface, repetition, colour, qLDPC, a circuit that is not a code), in
        both bases, compiles, samples and builds a DEM. No
        DEM says it is twirled.
        """
        exported = {getattr(qliff.noise, n) for n in qliff.noise.__all__}
        classes = {c for c in exported if isinstance(c, type) and issubclass(c, Piece) and c not in (Piece, Modifier)}
        self.assertEqual(
            {type(p) for p in pieces().values()},
            classes,
            "a piece is missing from pieces()",
        )
        for label, p in pieces().items():
            for name, exp in members().items():
                for basis, c in exp.items():
                    with self.subTest(piece=label, member=name, basis=basis), warnings.catch_warnings():
                        warnings.simplefilter("ignore")
                        noisy = c.noise(acting(p))
                        noisy.program()
                        s = noisy.sample(16, seed=3)
                        self.assertEqual(s.detectors.shape, (16, len(c.detectors)))
                        self.assertEqual(noisy.dem().num_detectors, len(c.detectors))
                        self.assertFalse(noisy.dem().twirled)

    def test_every_decoder_on_the_zoo(self):
        """
        Every general decoder, on every member of zoo() it can take
        (all; exact contraction the small ones), in both bases, returns a Result.
        """
        cheap = {
            "bp": {"max_iter": 20},
            "bposd": {"max_iter": 20},
            "bplsd": {"max_iter": 20},
            "trellis": {"beam": 16},
            "tesseract": {"beam": 5, "pqlimit": 20_000},
        }
        shots = {
            name: exp.noise(Depolarize(0.005)).sample(4 if name == "qldpc" else 32, seed=4)
            for name, exp in members().items()
        }
        for dname in DECODERS:
            decoder = getattr(qliff.decoders, dname)
            for name in SMALL if dname in ("mld", "tn") else shots:
                for basis, s in shots[name].items():
                    with self.subTest(decoder=dname, member=name, basis=basis), warnings.catch_warnings():
                        warnings.simplefilter("ignore")
                        r = decoder(s, **cheap.get(dname, {}))
                        self.assertIsInstance(r, Result)
                        self.assertEqual(r.predictions.shape, s.observables.shape)

    def test_pieces_name_no_code_part(self):
        """
        No piece has a parameter, field or method named after a code's
        parts (data, ancilla, round, distance, d): inspect.signature and attributes.
        """
        for label, p in pieces().items():
            cls = type(p)
            names = [
                *inspect.signature(cls).parameters,
                *p.params,
                *(n for n in dir(cls) if not n.startswith("_")),
            ]
            with self.subTest(piece=label):
                self.assertEqual(code_words(names), [])

    def test_decoder_crates_name_no_code_part(self):
        """
        No general decoder crate declares a function, parameter or field
        named after a code's parts (data, ancilla, round, distance, d).
        """
        for crate in DECODER_CRATES:
            for path in sorted((ROOT / "crates" / crate / "src").glob("*.rs")):
                text = path.read_text()
                bad = [f"{n} (line {text.count(chr(10), 0, at) + 1})" for n, at in rust_names(text) if code_words([n])]
                with self.subTest(file=str(path.relative_to(ROOT))):
                    self.assertEqual(bad, [])


class OneCoin(Case):
    def test_swap_xz_keeps_statistics(self):
        """
        One coin: for each Pauli piece, swap_xz(program) (every gate,
        measurement and fault conjugated by H) samples with the statistics of the
        program, on memory circuits in both bases.
        """
        for p in (
            Depolarize(0.01),
            Pauli(x=0.01, z=0.002),
            Pauli(xz=0.006),
            Dephase(0.01),
        ):
            for basis, c in surface(3).memory(3).items():
                with self.subTest(piece=repr(p), basis=basis):
                    program = c.noise(p).program()
                    # some 650 rates and pairs a run, 8 runs: 8 sigma keeps a chance failure under 1e-9
                    self.assertSameStatistics(
                        frame(swap_xz(program), 20_000, 1),
                        frame(program, 20_000, 2),
                        sigmas=8,
                    )

    def test_swap_xz_starts_in_plus(self):
        """One coin: swap_xz of a circuit with no leading reset (a GHZ) starts its qubits in |+>, so its detectors keep the original's statistics."""
        for p in (Depolarize(0.05), Pauli(x=0.05)):
            program = zoo()["ghz"].noise(p).program()
            with self.subTest(piece=repr(p)):
                self.assertSameStatistics(
                    frame(swap_xz(program), 20_000, 1),
                    frame(program, 20_000, 2),
                    sigmas=8,
                )

    def test_no_basis_default(self):
        """One coin: no public function has a basis or memory parameter defaulting to one basis."""
        seen = 0
        for name, f in surface_functions():
            try:
                params = inspect.signature(f).parameters
            except (TypeError, ValueError):
                continue
            for p in params.values():
                if p.name in ("basis", "bases", "memory"):
                    seen += 1
                    with self.subTest(function=name, parameter=p.name):
                        self.assertFalse(
                            isinstance(p.default, str) and p.default.upper() in BASES,
                            p.default,
                        )
        self.assertGreater(seen, 0, "no basis parameter found: the walk is broken")

    def test_memory_gives_both(self):
        """One coin: code.memory(rounds) is a Both of circuits, X then Z, for every code of zoo(); basis= gives one."""
        for name, exp in zoo().items():
            if not isinstance(exp, Both):
                continue
            with self.subTest(member=name):
                self.assertEqual(list(exp), list(BASES))
                self.assertTrue(all(isinstance(c, Circuit) for c in exp.values()))
        for basis in BASES:
            self.assertIsInstance(surface(3).memory(2, basis=basis), Circuit)


class Determinism(Case):
    @native("a subprocess")
    def test_same_seed_same_bytes(self):
        """
        The same seed gives the same bytes, again and in a fresh process
        held to one thread (RAYON_NUM_THREADS=1), on the frame, shot and leaky paths.
        """

        def check(basis):
            mine = digest(basis)
            self.assertEqual(mine, digest(basis))
            env = {
                **os.environ,
                "RAYON_NUM_THREADS": "1",
                "PYTHONPATH": os.pathsep.join([str(ROOT), *sys.path]),
            }
            code = f"from tests.integration.test_contract import digest; print(digest({basis!r}))"
            run = subprocess.run(
                [sys.executable, "-c", code],
                cwd=ROOT,
                env=env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(run.stdout.strip(), mine)

        self.both(check)


class Signed(Case):
    def test_exact_ad_is_weighted(self):
        """
        Exact AD gives weights that are not all one, and counts() sums to
        the shot count in expectation (7 sigma); positive() gives all ones.
        """

        def check(basis):
            c, n = surface(3).memory(2, basis=basis), 4000
            s = c.noise(AD(200e-6)).sample(n, seed=5)
            w = s.weights
            self.assertTrue(s.weighted and (w != 1.0).any())
            self.assertLessEqual(abs(sum(s.counts().values()) - n), 7.0 * w.std() * n**0.5 + 1e-9)
            plain = c.noise(AD(200e-6).positive()).sample(n, seed=5)
            self.assertTrue((plain.weights == 1.0).all())

        self.both(check)


class Errors(Case):
    def test_no_prior(self):
        """A decoder on shots with no noise and no prior raises NoPrior, saying to pass prior=."""

        def check(basis):
            shots = surface(3).memory(2, basis=basis).sample(16, seed=1)
            with self.assertRaises(NoPrior) as e:
                mwpm(shots)
            self.assertIn("prior=", str(e.exception))

        self.both(check)

    def test_messages_say_must_got(self):
        """A wrong argument raises a ValueError reading "X must ..., got ..."."""

        def check(basis):
            c = surface(3).memory(2, basis=basis)
            noisy = c.noise(Depolarize(0.01)).sample(8, seed=1)
            wrong = surface(3).memory(3, basis=basis).noise(Depolarize(0.01)).dem()
            cases = {
                "a pair gate on one qubit": lambda: Circuit(2).CX(0, 0),
                "a record that is not there": lambda: Circuit(1).X(0, when=-1),
                "negative shots": lambda: c.sample(-1),
                "no rounds": lambda: surface(3).memory(0),
                "an unknown basis": lambda: surface(3).memory(2, basis="Y"),
                "an unknown place": lambda: Depolarize(0.01).at("nowhere"),
                "an unknown piece": lambda: (Depolarize(0.01) + Readout(0.01)).without("nope"),
                "a piece with targets": lambda: c.noise(Depolarize(0.01), 3),
                "records of the wrong width": lambda: Shots(c, np.zeros((4, 1), np.uint8)),
                "a rate over one": lambda: c.noise(Readout(1.5)).program(),
                "a prior of another circuit": lambda: mwpm(noisy, prior=wrong),
            }
            for what, f in cases.items():
                with self.subTest(case=what):
                    with self.assertRaises(ValueError) as e:
                        f()
                    self.assertRegex(str(e.exception), MUST)

        self.both(check)
