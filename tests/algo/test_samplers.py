"""The frame and per-shot samplers, exact: same seed same bytes and golden digests, truth that explains every shot, replays bit for bit, T1 resets in the frame against density matrices, refusals, the coupled sampler's coin rules."""

import hashlib
import os
import subprocess
import sys

import numpy as np
from scipy.stats import binom

import qliff.dem
from qliff import Both, Circuit, Dem, Shots, Sim, _abi, _core, _sample
from qliff._seed import derive
from qliff._util import intp
from qliff.codes import surface
from qliff.errors import QliffError, Unsupported
from qliff.noise import (
    AD,
    GAD,
    Depolarize,
    Leakage,
    Level,
    Loss,
    Pauli,
    Readout,
    Reset,
)
from qliff.shots import Truth
from qliff.truth import by_piece, frames, mechanisms

from .._kit import frame
from .._samplers import PATHS, bits, check, repeater, sample, xor
from ..harness import BASES, HERE, Case, f32, native, slow, zoo

PULL = {"H": {"X": "Z", "Y": "Y", "Z": "X"}, "S": {"X": "Y", "Y": "X", "Z": "Z"}}
PULL["S_DAG"] = PULL["S"]
# sha256 of `frame_digest("X") + frame_digest("Z")`, of `shot_digest()` and of `seed_digest()`, the same on arm64 and x86-64
GOLDEN = {
    "frame": "62e75ee3385e329d87a24e635d5ce4317a39b8eb8aa9118679e0b727d75ecd4c",
    "shot": "4fe3d1663c563c4fecd04219a38ddbc2e631da04f65c6df4ae4c99460e5194b0",
    "seed": "fd7b12ed3962047ed8b3aec444d9e200d3c2ad16915ef05f31befd83fb8d02d3",
}


def memory(basis: str, noise=None):
    c = surface(3).memory(3, basis=basis)

    return c if noise is None else c.noise(noise)


def frame_digest(basis: str) -> str:
    """Everything one seeded frame call returns, hashed. Called here and in a fresh one-thread process."""
    program = memory(basis, Depolarize(0.01) + Readout(0.01, 0.03)).program()
    raw = _core.frame_sample(program, 5000, 11, records=True, truth=True)
    h = hashlib.sha256()
    for part in (raw, raw["truth"]):
        for key in sorted(part):
            if isinstance(part[key], bytes):
                h.update(key.encode() + part[key])

    return h.hexdigest()


def shot_digest(seed=21) -> str:
    """
    A hash of everything the per-shot sampler hands back for one seed: a signed, leaky sample
    with its truth, over several chunks, an estimate, and a `Sim` run piece by piece.
    """
    h = hashlib.sha256()
    noise = GAD(0.03, 0.8) + Leakage(0.1, seep=0.2, measure=0.1, phi=0.5)
    program = check("X", excited=True).noise(noise).program()
    raw = _core.shot_sample(program, 1000, seed, records=True, truth=True)
    for key in ("records", "detectors", "observables", "weights"):
        h.update(raw[key])
    for key in sorted(raw["truth"]):
        h.update(raw["truth"][key])
    mean, err = _core.shot_estimate(program, bytes([1, 0, 1]), bytes(3), 1000, seed)
    h.update(repr((mean, err)).encode())
    sim = Sim(3, 1000, seed=seed)
    for _ in range(3):
        h.update(sim.run(check("Z", excited=True).noise(noise.twirl("leakage").positive())).tobytes())

    return h.hexdigest()


def seed_digest() -> str:
    """The seed rule's u64s for a few seeds and tags, hashed."""
    keys = [
        (0,),
        (1, "sample"),
        (7, "sample", "leaky"),
        (2**63, "redo"),
        (-5, "clock", 3),
    ]

    return hashlib.sha256(b"".join(derive(*k).to_bytes(8, "little") for k in keys)).hexdigest()


def digests() -> dict:
    return {
        "frame": hashlib.sha256((frame_digest("X") + frame_digest("Z")).encode()).hexdigest(),
        "shot": shot_digest(),
        "seed": seed_digest(),
    }


def signed_program():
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
        "branch_w": _abi.to_bytes([-0.1], "f4"),
        "branch_ptr": _abi.to_bytes([0, 1], "u4"),
        "branch_ops": _abi.to_bytes([[1, 0]], "u4"),
    }

    return _core.Program(2, arrays)


def parities(rec, circuit):
    groups = [*circuit.detectors, *(r for _i, r in circuit.observables)]

    return np.stack([rec[:, list(g)].sum(axis=1) % 2 for g in groups], axis=1).astype(np.uint8)


def zoo_circuits(noise):
    for name, exp in zoo(noise).items():
        for basis, c in exp.items() if isinstance(exp, Both) else [("", exp)]:
            yield f"{name} {basis}".strip(), c


def pick(dem: Dem, rows) -> Dem:
    d, o = [dem.dets(m) for m in rows], [dem.obss(m) for m in rows]
    ptr = lambda xs: np.cumsum([0] + [len(x) for x in xs])  # noqa: E731
    cat = lambda xs: np.concatenate(xs) if xs else np.zeros(0, np.uint32)  # noqa: E731

    return Dem(
        dem.num_detectors,
        dem.num_observables,
        dem.p[rows],
        ptr(d),
        cat(d),
        ptr(o),
        cat(o),
    )


def read_after_last_tick(circuit) -> dict:
    """
    {record: (qubit, Pauli)}: every record measured after the last tick, with the Pauli
    it reads pulled back to that tick through the one-qubit gates in between.
    """
    ins = circuit.instructions
    last = max(i for i, (name, _t, _a) in enumerate(ins) if name == "TICK")
    rest = ins[last + 1 :]
    assert {name for name, _t, _a in rest} <= {
        "M",
        *PULL,
    }, "only one-qubit Cliffords and M after the last tick"
    rec = circuit.num_measurements - sum(len(t) for name, t, _a in rest if name == "M")
    gates, out = {}, {}
    for name, targets, _a in rest:
        for q in targets:
            if name != "M":
                gates.setdefault(q, []).append(name)
                continue
            p = "Z"
            for g in reversed(gates.get(q, [])):
                p = PULL[g][p]
            out[rec] = (int(q), p)
            rec += 1

    return out


class PoolTests(Case):
    def test_qliff_starts_the_pool_with_its_own_stacks(self):
        """import qliff starts rayon's pool itself (`_core.pool`: each thread's stack deep enough for many callers' jobs nested at once, a Rust test of crates/core checks the room), so a second start is refused; a fit's simulations and decodes from a Python thread per core then nest in it without the 2 MiB overflow that crashed a fit on 96 cores, both bases decoded from 16 threads at once here."""
        from concurrent.futures import ThreadPoolExecutor

        from qliff.decoders import mwpm

        self.assertFalse(_core.pool())
        exp = surface(3).memory(3)
        shots = exp.noise(Depolarize(0.01)).sample(2000, seed=3)
        with ThreadPoolExecutor(16) as pool:
            got = list(pool.map(lambda b: mwpm(shots[b]).wrong.sum(), [*BASES] * 8))
        self.assertEqual(got[:2] * 8, got)


class Bytes(Case):
    @native("a subprocess")
    def test_same_seed_same_bytes(self):
        """
        The same program, shots and seed give the same bytes from the frame sampler (both bases) and
        the per-shot sampler, called again and in a fresh process held to one thread
        (RAYON_NUM_THREADS=1). Another seed gives other bytes.
        """
        mine = digests()
        self.assertEqual(mine, digests())
        code = "from tests.algo.test_samplers import digests; print(repr(digests()))"
        env = {
            **os.environ,
            "RAYON_NUM_THREADS": "1",
            "PYTHONPATH": os.pathsep.join([str(HERE.parent), *sys.path]),
        }
        run = subprocess.run(
            [sys.executable, "-c", code],
            cwd=HERE.parent,
            env=env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stdout.strip(), repr(mine))
        self.assertNotEqual(mine["shot"], shot_digest(22))
        for basis in BASES:
            with self.subTest(basis=basis):
                program = memory(basis, Depolarize(0.01)).program()
                a, b, c = (frame(program, 3000, seed=s)["detectors"] for s in (1, 1, 2))
                np.testing.assert_array_equal(a, b)
                self.assertTrue((a != c).any(), "another seed is another stream")

    def test_golden_digests(self):
        """The frame sampler's, the per-shot sampler's and the seed rule's bytes for one program and seed are the digests the arm64 and x86 builds agreed on."""
        self.assertEqual(digests(), GOLDEN)


class TruthTests(Case):
    def assertExplains(self, shots, dem=None):
        """
        Every shot not lost: the XOR of its mechanisms is its detector row and its
        observable row; mechanisms ascending; a shot with no fault and no record flip has none.
        """
        t, n = shots.truth, len(shots)
        ptr, ids = mechanisms(shots, dem)
        self.assertEqual((ptr.shape, int(ptr[0]), int(ptr[-1])), ((n + 1,), 0, len(ids)))
        shot = np.repeat(np.arange(n), intp(np.diff(ptr)))
        self.assertTrue(
            (np.diff(ids.astype(np.int64))[np.diff(shot) == 0] > 0).all(),
            "ascending, no repeats",
        )
        h, _, obs = (shots.circuit.dem() if dem is None else dem).check_matrix()
        keep = np.setdiff1d(np.arange(n), t.lost)
        self.assertGreater(len(keep), 0)
        for matrix, table in ((h, shots.detectors), (obs, shots.observables)):
            np.testing.assert_array_equal(xor(ptr, ids, matrix)[keep], table[keep])
        quiet = np.diff(t.fault_ptr) == 0
        quiet[t.flips[:, 0].astype(np.int64)] = False
        np.testing.assert_array_equal(np.diff(ptr)[quiet], 0)

        return ptr, ids

    def test_mechanisms_explain_the_shots(self):
        """
        On every zoo circuit, both bases, frame and shot path, under Pauli noise and a record
        flip: no shot is lost, a shot's faults come in circuit order, and its mechanisms (record
        flips among them) XOR to its detectors and observables.
        """
        for name, c in zoo_circuits(Depolarize(0.01) + Readout(0.02)):
            self.assertEqual(c.program().path(), "frame")
            for path in PATHS:
                with self.subTest(circuit=name, path=path):
                    shots = sample(c, 1000, 1, path)
                    t = shots.truth
                    self.assertEqual(len(t.lost), 0)
                    self.assertGreater(len(t.flips), 0)
                    shot = np.repeat(np.arange(1000), intp(np.diff(t.fault_ptr)))
                    self.assertTrue(
                        (np.diff(t.faults[:, 0].astype(np.int64))[np.diff(shot) == 0] >= 0).all(),
                        "faults out of circuit order",
                    )
                    ptr, _ids = self.assertExplains(shots)
                    self.assertGreater(int(ptr[-1]), 0)

    def test_another_map(self):
        """
        `dem=` with the circuit's own map gives the same labels, also once its structure has left
        the cache, and a reordered map gives them in its own order and still explains every shot,
        both bases. A map missing a fired mechanism is refused.
        """

        def check(basis):
            c = memory(basis, Depolarize(0.01))
            shots = sample(c, 1000, 3, "frame")
            ptr, ids = mechanisms(shots)
            dem = c.dem()
            for got, want in zip(mechanisms(shots, dem), (ptr, ids)):
                np.testing.assert_array_equal(got, want)
            qliff.dem._STRUCTURES.clear()
            self.assertExplains(shots)
            rptr, _rids = self.assertExplains(shots, pick(dem, np.arange(len(dem))[::-1]))
            np.testing.assert_array_equal(rptr, ptr)
            top = int(np.bincount(ids).argmax())
            with self.assertRaises(ValueError):
                mechanisms(shots, pick(dem, np.delete(np.arange(len(dem)), top)))

        self.both(check)

    def test_by_piece(self):
        """
        `by_piece` sums to the number of faults, puts a `Readout` state flip under "readout", and
        per shot adds up to each shot's faults, both bases and both paths. A state flip is a reset,
        so the shots with one are exactly the lost ones.
        """

        def check(basis):
            c, n = memory(basis, Depolarize(0.01) + Readout(0.02, state=1.0)), 2000
            for path in PATHS:
                shots = sample(c, n, 4, path)
                t = shots.truth
                by = by_piece(shots)
                self.assertEqual(set(by), {"depolarize", "readout"})
                self.assertEqual(sum(by.values()), len(t.faults))
                per = by_piece(shots, per_shot=True)
                self.assertEqual({k: int(v.sum()) for k, v in per.items()}, by)
                np.testing.assert_array_equal(sum(per.values()), np.diff(t.fault_ptr))
                np.testing.assert_array_equal(np.sort(t.lost), np.flatnonzero(per["readout"]))

        self.both(check)

    def test_frame_at_the_last_tick(self):
        """
        On every zoo circuit, both bases, both paths: the frame at the last tick, pushed
        through the final measurements, predicts every detector and observable read
        after that tick alone.
        """
        for name, c in zoo_circuits(Depolarize(0.02).after("2q")):
            reads = read_after_last_tick(c)
            ticks = sum(1 for ins in c.instructions if ins[0] == "TICK")
            obs: dict = {}
            for i, recs in c.observables:
                obs.setdefault(i, []).extend(recs)
            for path in PATHS:
                with self.subTest(circuit=name, path=path):
                    shots = sample(c, 1000, 5, path)
                    fx, fz = frames(shots)
                    self.assertEqual(fx.shape, (1000, ticks, c.num_qubits))
                    self.assertEqual(fz.shape, fx.shape)
                    self.assertTrue(set(np.unique(fx)) | set(np.unique(fz)) <= {0, 1})
                    x, z = fx[:, -1].astype(np.uint8), fz[:, -1].astype(np.uint8)
                    bit = {
                        "Z": x,
                        "X": z,
                        "Y": x ^ z,
                    }
                    flip = {r: bit[p][:, q] for r, (q, p) in reads.items()}
                    checked = 0
                    for table, groups in (
                        (shots.detectors, list(c.detectors)),
                        (shots.observables, [obs[i] for i in sorted(obs)]),
                    ):
                        for j, recs in enumerate(groups):
                            if len(recs) and set(recs) <= flip.keys():
                                want = np.bitwise_xor.reduce(np.array([flip[r] for r in recs]), axis=0)
                                np.testing.assert_array_equal(want, table[:, j])
                                checked += 1
                    self.assertGreater(checked, 0)
                    self.assertTrue(x.any() or z.any())

    def test_states_follow_a_level(self):
        """
        A `Level` with memory inf keeps one level per shot across every mark, levels differ between
        shots, and labels stay exact, both bases and both paths. With a short memory the level moves
        between ticks.
        """

        def check(basis):
            for path in PATHS:
                shots = sample(
                    memory(basis, Depolarize(0.01) + Level((0.5, 1.5), start=(0.5, 0.5))),
                    500,
                    6,
                    path,
                )
                st = shots.truth.states
                self.assertEqual(st.shape[:2], (500, shots.circuit.program().n_marks))
                self.assertGreaterEqual(st.shape[2], 1)
                np.testing.assert_array_equal(st, np.repeat(st[:, :1], st.shape[1], axis=1))
                self.assertGreater(len(np.unique(st[:, 0, 0])), 1, "a fresh level every shot")
                self.assertLess(int(st.max()), 2)
                self.assertEqual(len(shots.truth.lost), 0)
                self.assertExplains(shots)
                c = memory(
                    basis,
                    Depolarize(0.01) + Level((0.5, 1.5), start=(0.5, 0.5), memory=1e-9),
                )
                st = sample(c, 500, 7, path).truth.states
                self.assertTrue(
                    (st[:, 1:] != st[:, :-1]).any(),
                    "a short memory moves between ticks",
                )

        self.both(check)

    def test_truth_layout_and_leaks(self):
        """
        The truth arrays have the shapes of `Truth`, a shot's faults are in circuit order, leak
        rows come by shot, each closes after it opens, a qubit leaks again only after it came
        back, a leaked shot is in `lost`, and every unlost shot is still explained. Both bases,
        on a check and a surface memory, on the leaky split and the shot path.
        """

        def check_(basis):
            noise = Leakage(0.2, seep=0.2, twirl=True) + Depolarize(0.02)
            for name, c, shots in (
                ("check", check(basis, excited=True).noise(noise), 600),
                (
                    "memory",
                    memory(basis, Leakage(0.2, seep=0.2, twirl=True) + Depolarize(0.005)),
                    1000,
                ),
            ):
                for path in (
                    "frame",
                    "shot",
                ):
                    with self.subTest(circuit=name, path=path):
                        program = c.program()
                        s = sample(c, shots, 8, path)
                        t = s.truth
                        self.assertEqual(
                            t.fx.shape,
                            (shots, program.n_marks, _abi.width(program.n_qubits)),
                        )
                        self.assertEqual(t.fz.shape, t.fx.shape)
                        self.assertEqual(
                            (len(t.fault_ptr), t.fault_ptr[0], t.fault_ptr[-1]),
                            (shots + 1, 0, len(t.faults)),
                        )
                        self.assertTrue(np.all(np.diff(t.fault_ptr) >= 0) and np.all(t.faults[:, 0] < program.n_sites))
                        shot = np.repeat(np.arange(shots), intp(np.diff(t.fault_ptr)))
                        self.assertTrue(
                            (np.diff(t.faults[:, 0].astype(np.int64))[np.diff(shot) == 0] > 0).all(),
                            "a shot's faults are in circuit order",
                        )
                        lk = t.leaks
                        self.assertGreater(len(lk), 0)
                        self.assertTrue(
                            (np.diff(lk[:, 0]) >= 0).all() and lk[:, 0].max() < shots,
                            "rows by shot",
                        )
                        self.assertTrue(
                            ((lk[:, 3] == -1) | (lk[:, 3] > lk[:, 2])).all(),
                            "a leak closes after it opens",
                        )
                        lk = lk[np.lexsort((lk[:, 2], lk[:, 1], lk[:, 0]))]
                        a, b = lk[:-1], lk[1:]
                        same = (a[:, 0] == b[:, 0]) & (a[:, 1] == b[:, 1])
                        self.assertTrue(
                            ((a[same, 3] >= 0) & (b[same, 2] > a[same, 3])).all(),
                            "out again only after back",
                        )
                        self.assertTrue(np.isin(lk[:, 0], t.lost).all(), "a leaked shot is lost")
                        self.assertTrue(np.all(np.diff(t.lost.astype(np.int64)) > 0))
                        self.assertExplains(s)

        self.both(check_)

    def test_reset_branches_lose_shots(self):
        """
        With T1 as a real reset the frame path gives every table, records too, and `lost` is
        exactly the shots in which a reset branch fired, in both bases.
        """

        def check(basis):
            shots = 3000
            program = memory(basis, AD(t1=100e-6).positive()).program()
            self.assertEqual(program.path(), "frame")
            got = frame(program, shots, seed=10, records=True, truth=True)
            self.assertEqual(got["records"].shape, (shots, program.n_records))
            t = got["truth"]
            a = {k: bytes(v) for k, v in program.arrays().items()}
            ops = _abi.from_bytes(a["ops"], "u4", (-1, 4))
            table = ops[(ops[:, 0] & 0xFF) == 2, 3]
            table_ptr, branch_ptr = _abi.from_bytes(a["table_ptr"], "u4"), _abi.from_bytes(a["branch_ptr"], "u4")
            codes = _abi.from_bytes(a["branch_ops"], "u4", (-1, 2))[:, 0]
            resets = np.array([(codes[i:j] == 9).any() for i, j in zip(branch_ptr[:-1], branch_ptr[1:])])
            fired = resets[table_ptr[table[t.faults[:, 0]]] + t.faults[:, 1]]
            shot = np.repeat(np.arange(shots), intp(np.diff(t.fault_ptr)))
            np.testing.assert_array_equal(t.lost, np.unique(shot[fired]))
            self.assertTrue(0 < len(t.lost) < shots)

        self.both(check)


class FrameTests(Case):
    def test_teleportation(self):
        """Teleportation with `when=` stays on the frame path and delivers the state every shot, in X and in Z."""

        def check(basis):
            c = Circuit(3).X(0)
            if basis == "X":
                c.H(0)
            c.H(1).CX(1, 2).CX(0, 1).H(0).M(0, 1).X(2, when=-1).Z(2, when=-2)
            if basis == "X":
                c.H(2)
            c.M(2)
            program = c.program()
            self.assertEqual(program.path(), "frame")
            records = frame(program, 4000, seed=7, records=True)["records"]
            self.assertTrue(records[:, 2].all(), "the state must arrive in every shot")
            self.assertTrue(
                all(0 < k < 4000 for k in records[:, :2].sum(axis=0).tolist()),
                "the two reads are coins",
            )

        self.both(check)

    def test_coin_parities_fold_as_records_say(self):
        """
        A detector or an observable that is random without noise is its records XOR the
        seed-0 noiseless shot's: under a record flip that is not symmetric the frame path's
        tables are `Shots(circuit, records)` bit for bit, read in Z and in X.
        """

        def check(basis):
            c = Circuit(4).H(0).CX(0, 1).H(2).CX(2, 3)
            if basis == "X":
                c.H(0, 1, 2, 3)
            c = c.M(0, 1, 2, 3).detector(0, 1).detector(2, 3).observable(0, 0).observable(1, 2).noise(Readout(0.0, 0.4))
            self.assertEqual(c.program().path(), "frame")
            ours = c.sample(20_000, seed=1)
            folded = Shots(c, ours.records)
            np.testing.assert_array_equal(ours.detectors, folded.detectors)
            np.testing.assert_array_equal(ours.observables, folded.observables)

        self.both(check)

    def test_no_shot_is_replayed(self):
        """
        T1 as a real reset names no shot for a replay: on a d = 5 surface memory over 17 rounds with
        1e-2 resets per qubit per round, both bases, with an even and an uneven readout, and with a
        gate on a record (two |+> reset at 1/2 and read, X on qubit 0 if its record is 1, read
        again: 0 in every shot).
        """
        for basis in BASES:
            for readout in ((0.01, 0.01), (0.01, 0.03)):
                with self.subTest(basis=basis, readout=readout):
                    prog, rate = memory_at(basis, 1e-2, readout=readout)
                    self.assertAlmostEqual(rate / 1e-2, 1.0, delta=0.1)
                    raw = _core.frame_sample(prog, 2000, 7, truth=True)
                    self.assertFalse(raw["redo"])
                    self.assertGreater(
                        len(_abi.from_bytes(raw["truth"]["lost"], np.uint32)),
                        0.99 * 2000,
                    )
        ops = [
            [0, 0, _abi.NONE, 0],
            [0, 1, _abi.NONE, 0],
            [2, 0, _abi.NONE, 0],
            [2, 1, _abi.NONE, 0],
            [1, 0, 0, 0],
            [1, 1, 0, 0],
        ]
        ops += [
            [3 << 8, 0, _abi.NONE, 1],
            [1, 0, 0, 0],
        ]
        arrays = dict(
            ops=(ops, "u4"),
            table_ptr=([0, 1], "u4"),
            branch_w=([0.5], "f4"),
            branch_ptr=([0, 1], "u4"),
            branch_ops=([[9, 0]], "u4"),
        )
        prog = _core.Program(2, {k: _abi.to_bytes(v, t) for k, (v, t) in arrays.items()})
        self.assertEqual(prog.path(), "frame")
        raw = _core.frame_sample(prog, 20_000, 0, records=True)
        self.assertFalse(raw["redo"])
        self.assertFalse(bits(raw, prog, 20_000, ("records",))[:, 2].any(), "a 1 is flipped back")


def reset_rate(prog) -> float:
    """Expected number of fired reset branches per shot, from the tables."""
    a = prog.arrays()
    ops = _abi.from_bytes(a["ops"], np.uint32, (-1, 4))
    table_ptr, branch_ptr = _abi.from_bytes(a["table_ptr"], np.uint32), _abi.from_bytes(a["branch_ptr"], np.uint32)
    codes, w = _abi.from_bytes(a["branch_ops"], np.uint32, (-1, 2))[:, 0], _abi.from_bytes(
        a["branch_w"], np.float32
    ).astype(np.float64)
    resets = np.array([(codes[i:j] == 9).any() for i, j in zip(branch_ptr[:-1], branch_ptr[1:])])
    per_table = np.array([w[i:j][resets[i:j]].sum() for i, j in zip(table_ptr[:-1], table_ptr[1:])])

    return float(per_table[ops[(ops[:, 0] & 0xFF) == 2, 3]].sum())


def memory_at(basis: str, rate: float, d: int = 5, rounds: int = 17, readout: tuple | None = None):
    """A surface memory under positive `AD` with `rate` resets per qubit per round (and a readout) -> (program, the rate it has)."""
    t1, got = 100e-6, 0.0
    for _ in range(2):  # a reset's chance is 1 - exp(-t / t1): one correction lands within a percent
        noise = AD(t1=t1).positive()
        prog = surface(d).memory(rounds, basis=basis).noise(noise + Readout(*readout) if readout else noise).program()
        got = reset_rate(prog) / (prog.n_qubits * rounds)
        t1 *= got / rate

    return prog, got


class ShotTests(Case):
    def test_signed_weights(self):
        """
        Under GAD and exact AD both samplers sign each shot with |weight| the product of every
        site's gamma from the tables, and the per-shot sampler's detectors are its records folded,
        both bases.
        """

        def run(basis):
            for noise in (GAD(0.03, 0.8), AD(50e-6)):
                c = check(basis).noise(noise)
                program = c.program()
                self.assertTrue(program.has_signed)
                a = program.arrays()
                ops = _abi.from_bytes(a["ops"], "u4", (-1, 4))
                ptr, w = _abi.from_bytes(a["table_ptr"], "u4"), _abi.from_bytes(a["branch_w"], "f4").astype(np.float64)
                gamma = np.prod(
                    [
                        abs(1 - w[ptr[t] : ptr[t + 1]].sum()) + np.abs(w[ptr[t] : ptr[t + 1]]).sum()
                        for t in ops[(ops[:, 0] & 0xFF) == 2, 3]
                    ]
                )
                self.assertGreater(gamma, 1.0)
                for sampler in (_core.frame_sample, _core.shot_sample):
                    raw = sampler(program, 2000, 1, records=True)
                    np.testing.assert_allclose(
                        np.abs(_abi.from_bytes(raw["weights"], "f8")),
                        gamma,
                        rtol=1e-12,
                        err_msg=sampler.__name__,
                    )
                    np.testing.assert_array_equal(
                        bits(raw, program, 2000),
                        parities(bits(raw, program, 2000, ("records",)), c),
                    )

        self.both(run)

    def test_exact_estimates(self):
        """
        `estimate` is exact where nothing is random: the two-hop repeater's pair, fixed by the
        swap's outcomes, reads 1, -1 and 1 in XX, YY and ZZ with no error bar. A qubit still leaked
        at the end reads 1 - 2 read1 in either basis.
        """
        program = repeater(2).program()
        for x, z, want in ((1, 0, 1.0), (1, 1, -1.0), (0, 1, 1.0)):
            px, pz = bytes([x, 0, 0, x]), bytes([z, 0, 0, z])
            self.assertEqual(_core.shot_estimate(program, px, pz, 500, 17), (want, 0.0))
        for basis in BASES:
            with self.subTest(basis=basis):
                c = Circuit(2).X(0, 1)
                c = c.H(1).CX(0, 1) if basis == "X" else c.CZ(0, 1)
                mean, err = _core.shot_estimate(
                    c.noise(Leakage(1.0, read1=0.9)).program(),
                    bytes([0, basis == "X"]),
                    bytes([0, basis == "Z"]),
                    500,
                    27,
                )
                self.assertAlmostEqual(mean, -0.8, places=12)
                self.assertLess(err, 1e-6)

    def test_replay(self):
        """
        Replaying each shot's fired faults gives its detectors back bit for bit (no faults, no
        events), with truth=True its own record flips (a detector fires exactly where they say), and
        given a Pauli each final state's value (-1, 0 or 1) and the sign of the shot's weight. Both
        bases.
        """

        def run(basis):
            program = check(basis).noise(Depolarize(0.05)).program()
            shots = 2000
            raw = _core.shot_sample(program, shots, 18, truth=True)
            truth = raw["truth"]
            self.assertEqual(truth["lost"], b"", "Pauli faults: the frame is the whole story")
            again = _core.shot_replay(program, truth["fault_ptr"], truth["faults"], 19)
            self.assertEqual(again["detectors"], raw["detectors"])
            self.assertEqual(again["observables"], raw["observables"])
            self.assertTrue(np.any(bits(raw, program, shots)))
            quiet = _core.shot_replay(program, _abi.to_bytes(np.zeros(11), "u8"), b"", 20)
            self.assertFalse(np.any(bits(quiet, program, 10)))

            c = (Circuit(1).H(0).MX(0) if basis == "X" else Circuit(1).M(0)).detector(-1)
            flip = c.noise(Readout(0.5)).program()
            nothing = _abi.to_bytes(np.zeros(shots + 1), "u8")
            again = _core.shot_replay(flip, nothing, b"", 31, truth=True)
            t = Truth._from_raw(again["truth"], shots, flip.n_marks, flip.n_qubits, flip.n_chains)
            flipped = np.zeros(shots, dtype=np.uint8)
            flipped[t.flips[:, 0]] = 1
            np.testing.assert_array_equal(bits(again, flip, shots, ("detectors",))[:, 0], flipped)
            self.assertTrue(0 < len(t.flips) < shots)
            self.assertIsNone(_core.shot_replay(flip, nothing, b"", 31)["truth"])

        self.both(run)
        program = repeater(1).noise(GAD(0.1, 0.8)).program()
        raw = _core.shot_sample(program, 2000, 33, truth=True)
        w = _abi.from_bytes(raw["weights"], "f8")
        ptr, faults = raw["truth"]["fault_ptr"], raw["truth"]["faults"]
        for x, z in ((1, 0), (1, 1), (0, 1)):
            again = _core.shot_replay(
                program,
                ptr,
                faults,
                35,
                detectors=False,
                observables=False,
                px=bytes([x, x]),
                pz=bytes([z, z]),
            )
            v = _abi.from_bytes(again["values"], "f8")
            self.assertEqual(len(v), 2000)
            self.assertTrue(
                np.isin(v, (-1.0, 0.0, 1.0)).all(),
                "a stabiliser state reads a Pauli as -1, 0 or 1",
            )
            np.testing.assert_array_equal(_abi.from_bytes(again["weights"], "f8"), np.sign(w))
        self.assertNotIn("values", _core.shot_replay(program, ptr, faults, 35))

    def test_feed_forward_after_a_flip_is_lost(self):
        """A `when=` gate right after the record flip it reads puts the shot in `lost`: its frame lacks the misapplied Pauli."""

        def run(basis):
            c = (
                Circuit(2).H(1).M(0).Z(1, when=-1).tick().MX(1)
                if basis == "X"
                else Circuit(2).M(0).X(1, when=-1).tick().M(1)
            )
            program = c.noise(Readout(1.0, 0.0)).program()
            raw = _core.shot_sample(program, 8, 37, records=True, truth=True)
            np.testing.assert_array_equal(bits(raw, program, 8, ("records",)), np.ones((8, 2), dtype=np.uint8))
            t = Truth._from_raw(raw["truth"], 8, program.n_marks, program.n_qubits, program.n_chains)
            np.testing.assert_array_equal(t.flips, [[shot, 0] for shot in range(8)])
            np.testing.assert_array_equal(t.lost, np.arange(8))

        self.both(run)

    def test_leak_candidates_at_their_rate(self):
        """The leaky split's share of candidate shots is the closed form: 1 - (1 - r)^6 for a leak rate r at six pair gates, both bases."""

        def run(basis):
            program = (
                check(basis, excited=True)
                .noise(Leakage(0.02, seep=0.1, phi=0.5, twirl=True) + Depolarize(0.01))
                .program()
            )
            self.assertAlmostEqual(
                _core.shot_leak_candidate_probability(program),
                1.0 - (1.0 - f32(0.02)) ** 6,
            )

        self.both(run)


class Refusals(Case):
    def test_refusals(self):
        """
        What a sampler cannot do is refused, not done wrongly: the frame sampler a program that
        needs the per-shot one (a signed table with a Clifford branch), `mechanisms`, `by_piece`
        and `frames` shots without truth (both bases), a replay of a site the program lacks or
        of half a Pauli or one on too many qubits, an estimate of a Pauli of the wrong length.
        """
        program = signed_program()
        self.assertEqual(program.path(), "shot")
        with self.assertRaises(Unsupported):
            _core.frame_sample(program, 10, 0)
        for basis in BASES:
            shots = memory(basis, Depolarize(0.01)).sample(10, seed=9)
            for f in (mechanisms, by_piece, frames):
                with self.subTest(basis=basis, reader=f.__name__), self.assertRaises(ValueError):
                    f(shots)
        program = check("Z").noise(Depolarize(0.05)).program()
        with self.assertRaises(QliffError):
            _core.shot_replay(
                program,
                _abi.to_bytes([0, 1], "u8"),
                _abi.to_bytes([[program.n_sites, 0]], "u4"),
                0,
            )
        two = repeater(1).noise(GAD(0.1, 0.8)).program()
        raw = _core.shot_sample(two, 10, 33, truth=True)
        ptr, faults = raw["truth"]["fault_ptr"], raw["truth"]["faults"]
        with self.assertRaises(QliffError):
            _core.shot_replay(two, ptr, faults, 35, px=bytes(2))
        with self.assertRaises(QliffError):
            _core.shot_replay(two, ptr, faults, 35, px=bytes(3), pz=bytes(3))
        with self.assertRaises(QliffError):
            _core.shot_estimate(repeater(2).program(), bytes(3), bytes(4), 10, 0)


GATES = {
    "H": 0,
    "S": 1,
    "S_DAG": 2,
    "X": 3,
    "Y": 4,
    "Z": 5,
    "CX": 6,
    "CZ": 7,
    "SWAP": 8,
}
MEAS = {"M": 0, "MR": 1, "R": 2}
BRANCHES = {
    "T": [[[5, 0]], [[9, 0]], [[9, 0], [3, 0]]], "T1": [[[9, 0]]], "P": [[[3, 0]]], "Q": [[[4, 0]]],
    "TT": [[[9, 0]], [[9, 1]], [[9, 0], [9, 1]]],
}  # fmt: skip
ROWS = ((0.1, 0.4), (0.4, 0.1), (0.0, 1.0), (1.0, 0.0), (0.25, 0.25))
READ = ((0.05, 0.3), (0.3, 0.05))
TAIL = 1e-9  # a record string's count past its exact binomial tail at this: once in 1e9 strings by chance
SQ = 0.5**0.5

BELL = [("H", 0), ("CX", 0, 1)]
EVEN4 = [("H", 0), ("CX", 0, 1), ("CX", 0, 2), ("CX", 0, 3)] + [("H", q) for q in range(4)]
EVEN3 = [("H", 0), ("CX", 0, 1), ("CX", 0, 2)] + [("H", q) for q in range(3)]
X_READ = [("H", 0), ("H", 1), ("M", 0), ("M", 1)]


def round_of(q0: int, q1: int, anc: int):
    return [("CX", q0, anc), ("CX", q1, anc), ("MR", anc)]


CASES = {
    "2 a pair in one round, closed on Z Z": (2, BELL + [("T", 0), ("T", 1), ("M", 0), ("M", 1)]),
    "2 the same pair read in X: closed, nothing looks": (2, BELL + [("T", 0), ("T", 1)] + X_READ),
    "2 the request: a measurement between, the later reset fixed": (2, BELL + [("T", 0), ("M", 0), ("T", 1), ("M", 1)]),
    "2 measured out between: Z1 dies at the X measurement": (
        2, BELL + [("T", 0), ("H", 1), ("M", 1), ("H", 1), ("T", 1), ("H", 1), ("M", 1), ("H", 0), ("M", 0)]),
    "2 rounds apart, Z basis: the check's sign is fixed, they meet": (
        3, BELL + round_of(0, 1, 2) + [("T", 0)] + 2 * round_of(0, 1, 2) + [("T", 1)] + round_of(0, 1, 2) + [("M", 0), ("M", 1)]),
    "2 rounds apart, X basis: the check's sign is a coin, they cannot": (
        3, [("H", 0), ("H", 1)] + round_of(0, 1, 2) + [("T", 0)] + 2 * round_of(0, 1, 2) + [("T", 1)] + round_of(0, 1, 2) + X_READ),
    "2 one qubit twice, a gate between": (2, [("H", 0), ("T", 0), ("CX", 0, 1), ("T", 0), ("M", 0), ("M", 1)]),
    "2 one qubit twice, nothing between: one reset": (2, BELL + [("T", 0), ("T", 0), ("M", 0), ("M", 1)]),
    "2 Pauli branches between the two": (2, BELL + [("T", 0), ("P", 0), ("P", 1), ("T", 1), ("M", 0), ("M", 1)]),
    "1 fixed places only, the sign a coin": (2, BELL + [("M", 0), ("T", 0), ("M", 0), ("M", 1)]),
    "2 three close what no two do": (3, EVEN3 + [("T", q) for q in range(3)] + [("M", q) for q in range(3)]),
    "2 four on a weight-4 check close what no three do": (4, EVEN4 + [("T", q) for q in range(4)] + [("M", q) for q in range(4)]),
}  # fmt: skip


def unitary(n: int, code: int, a: int, b: int) -> np.ndarray:
    """The gate as a matrix; qubit q is bit q of the index."""
    dim = 1 << n
    u = np.zeros((dim, dim), complex)
    for j in range(dim):
        ja, jb = j >> a & 1, (j >> b & 1) if b < n else 0
        if code == GATES["H"]:
            u[j, j], u[j ^ 1 << a, j] = SQ * (1 - 2 * ja), SQ
        elif code in (GATES["S"], GATES["S_DAG"]):
            u[j, j] = (1j if code == GATES["S"] else -1j) ** ja
        elif code == GATES["X"]:
            u[j ^ 1 << a, j] = 1
        elif code == GATES["Y"]:
            u[j ^ 1 << a, j] = 1j * (1 - 2 * ja)
        elif code == GATES["Z"]:
            u[j, j] = 1 - 2 * ja
        elif code == GATES["CX"]:
            u[j ^ ja << b, j] = 1
        elif code == GATES["CZ"]:
            u[j, j] = 1 - 2 * (ja & jb)
        else:
            u[j ^ (ja ^ jb) << a ^ (ja ^ jb) << b, j] = 1

    return u


def random_circuit(rng, sites: int = 5, records: int = 7) -> tuple:
    """
    2 to 4 qubits, entangled first (half the time with T1 resets on several qubits whose <Z> is
    random, so that several constraints live at once, and then a failing reset among them, which
    meets a Z the live constraints fix), then gates, M / MR / R (an R or MR fails by state with a
    row of ROWS 80% of the time, an M or MR reads through a row of READ half the time),
    feed-forward and up to `sites` noise sites. -> (n, body, the last readout of each qubit: its
    row or None).
    """
    n = int(rng.integers(2, 5))
    ops, n_sites, n_rec = [], 0, 0
    pair = lambda: [int(q) for q in rng.choice(n, 2, replace=False)]  # noqa: E731

    def meas(name: str, q: int) -> tuple:
        ro = int(rng.integers(len(READ))) if name != "R" and rng.random() < 0.5 else None
        rs = int(rng.integers(len(ROWS))) if name != "M" and rng.random() < 0.8 else None

        return (name, q, ro, rs)

    for _ in range(int(rng.integers(0, 2 * n + 1))):
        ops.append(
            (str(rng.choice(["CX", "CZ"])), *pair())
            if rng.random() < 0.5
            else (str(rng.choice(["H", "H", "S"])), int(rng.integers(n)))
        )
    if rng.random() < 0.5:
        ops += [("H", q) for q in range(n)] + [
            (str(rng.choice(["CX", "CZ"])), *pair()) for _ in range(int(rng.integers(0, 3)))
        ]
        struck = rng.choice(n, min(n, int(rng.integers(2, 4))), replace=False)
        ops += [("T1", int(q)) for q in struck]
        n_sites = len(struck)
        if rng.random() < 0.7:
            ops.append((str(rng.choice(["CX", "CZ"])), *pair()))
            name = str(rng.choice(["R", "MR"]))
            ops.append((name, int(rng.integers(n)), None, int(rng.integers(len(ROWS)))))
            n_rec += name == "MR"
    for _ in range(int(rng.integers(6, 20))):
        r, q = rng.random(), int(rng.integers(n))
        if r < 0.18:
            ops.append((str(rng.choice(["H", "H", "S", "S_DAG", "X", "Y", "Z"])), q))
        elif r < 0.42:
            ops.append((str(rng.choice(["CX", "CX", "CZ", "SWAP"])), *pair()))
        elif r < 0.72 and n_sites < sites:
            name = str(rng.choice(["T", "T1", "T1", "T1", "P", "Q", "TT"]))
            ops.append((name, *pair()) if name == "TT" else (name, q))
            n_sites += 1
        elif r < 0.84 and n_rec + n < records:
            ops.append(meas(str(rng.choice(["M", "MR"])), q))
            n_rec += 1
        elif r < 0.92:
            ops.append(meas("R", q))
        elif n_rec:
            ops.append(("IF", int(rng.integers(n_rec)), str(rng.choice(["X", "Y", "Z"])), q))

    return (
        n,
        ops,
        [int(rng.integers(len(READ))) if rng.random() < 0.5 else None for _ in range(n)],
    )


def random_circuits(count: int, seed: int):
    rng = np.random.default_rng(seed)
    for _ in range(count):
        n, body, last = random_circuit(rng)
        for basis in BASES:
            yield n, body + ([("H", q) for q in range(n)] if basis == "X" else []) + [
                ("M", q, last[q], None) for q in range(n)
            ]


def dense(n: int, ops: list, blind: bool = False) -> list:
    """
    Every fired set of `ops` -> [({site: branch}, {record string: probability})], by density
    matrices: readout rows flip the record alone, a failing reset leaves |1> with p01 or p10 by
    the outcome it met (with `blind`, the wrong law: at their mean whatever it met). Record r is
    bit r of a string.
    """
    dim, index = 1 << n, np.arange(1 << n)
    keep = [[(index >> q & 1) == bit for bit in (0, 1)] for q in range(n)]

    def by(rhos, u):
        with np.errstate(all="ignore"):  # Accelerate's spurious FP flags

            return u @ rhos @ u.conj().T

    def half(rhos, q, bit):
        k = keep[q][bit]

        return rhos * k[:, None] * k[None, :]

    def flip(rhos, q):
        return by(rhos, unitary(n, GATES["X"], q, n))

    def failed(part, q, bit, rs):
        if rs is None:
            return part

        p = sum(ROWS[rs]) / 2 if blind else ROWS[rs][bit]

        return (1 - p) * part + p * flip(part, q)

    def walk(i, recs, rhos, nrec, fired, site):
        while i < len(ops):
            name, *q = ops[i]
            i += 1
            if name in GATES:
                rhos = by(rhos, unitary(n, GATES[name], q[0], q[1] if len(q) > 1 else n))
            elif name == "IF":
                on = (recs >> q[0] & 1) == 1
                rhos = np.where(on[:, None, None], by(rhos, unitary(n, GATES[q[1]], q[2], n)), rhos)
            elif name in MEAS:
                a, ro, rs = q
                out_r, out_s = [], []
                for bit in (0, 1):
                    part = half(rhos, a, bit)
                    if name != "M":
                        part = failed(flip(part, a) if bit else part, a, bit, rs)
                    if name == "R":
                        out_r.append(recs)
                        out_s.append(part)
                        continue
                    wrong = READ[ro][bit] if ro is not None else 0.0
                    for got, share in ((bit, 1 - wrong), (1 - bit, wrong)):
                        out_r.append(recs | got << nrec)
                        out_s.append(share * part)
                recs, at = np.unique(np.concatenate(out_r), return_inverse=True)
                summed = np.zeros((len(recs), dim, dim), complex)
                np.add.at(summed, at, np.concatenate(out_s))
                alive = np.einsum("kii->k", summed).real > 1e-15
                recs, rhos, nrec = recs[alive], summed[alive], nrec + (name != "R")
            else:
                yield from walk(i, recs, rhos, nrec, fired, site + 1)
                for branch, ops_ in enumerate(BRANCHES[name]):
                    struck = rhos
                    for code, slot in ops_:
                        qb = q[slot]
                        struck = (
                            half(struck, qb, 0) + flip(half(struck, qb, 1), qb)
                            if code == 9
                            else by(struck, unitary(n, code, qb, n))
                        )
                    yield from walk(i, recs, struck, nrec, {**fired, site: branch}, site + 1)

                return

        yield fired, dict(zip(recs.tolist(), np.einsum("kii->k", rhos).real.tolist()))

    start = np.zeros((1, dim, dim), complex)
    start[0, 0, 0] = 1.0

    return list(walk(0, np.zeros(1, np.int64), start, 0, {}, 0))


def pinned(n: int, ops: list, fired: dict):
    """
    `ops` with exactly `fired` happening in every shot (those sites certain, the others gone),
    with its reset and readout rows -> a `_core.Program`.
    """
    rows, branches, site = [], [], 0
    for name, *q in ops:
        if name in GATES:
            rows.append([GATES[name] << 8, q[0], q[1] if len(q) > 1 else _abi.NONE, 0])
        elif name == "IF":
            rows.append([GATES[q[1]] << 8, q[2], _abi.NONE, 1 + q[0]])
        elif name in MEAS:
            a, ro, rs = q
            rows.append(
                [
                    1 | MEAS[name] << 8,
                    a,
                    0 if ro is None else 1 + ro,
                    0 if rs is None else 1 + rs,
                ]
            )
        else:
            if site in fired:
                rows.append([2, q[0], q[1] if len(q) > 1 else _abi.NONE, len(branches)])
                branches.append(BRANCHES[name][fired[site]])
            site += 1
    arrays = dict(
        ops=(np.reshape(rows, (-1, 4)), "u4"), table_ptr=(np.arange(len(branches) + 1), "u4"), branch_w=(np.ones(len(branches)), "f4"),
        branch_ptr=(np.cumsum([0] + [len(b) for b in branches]), "u4"), branch_ops=(np.reshape([o for b in branches for o in b], (-1, 2)), "u4"),
        readouts=(READ, "f4"), resets=(ROWS, "f4"),
    )  # fmt: skip

    return _core.Program(n, {k: _abi.to_bytes(v, t) for k, (v, t) in arrays.items()})


def wrong(dist: dict, values: np.ndarray, counts: np.ndarray, shots: int):
    """
    Why `counts` of the record strings `values` are not `shots` draws of `dist` ({record
    string: probability}), or None: a string `dist` never gives, or one whose count is past its
    exact binomial tail at TAIL either way.
    """
    law_ = sorted((v, p) for v, p in dist.items() if p > 1e-9)
    v, p = np.array([x for x, _ in law_]), np.array([y for _, y in law_])
    extra = np.setdiff1d(values, v)
    if extra.size:
        return f"record strings {extra.tolist()} come and are not allowed"

    k = np.zeros(len(v), np.int64)
    k[np.searchsorted(v, values)] = counts
    tail = np.minimum(binom.sf(k - 1, shots, p), binom.cdf(k, shots, p))
    if tail.min() < TAIL:
        j = int(tail.argmin())

        return f"string {v[j]} comes {k[j]} times in {shots} where its rate is {p[j]:.4g}"

    return None


class T1InTheFrame(Case):
    def fired_sets(self, circuits, blind_every: int = 4) -> tuple:
        """
        Every fired set of every circuit made certain and sampled by the frame sampler: each
        record string at the density matrix's rate, no shot named for a replay -> (sets, blind
        tried, blind caught): the state-blind law tried on every `blind_every`-th circuit (0: none).
        """
        sets = tried = caught = 0
        shots = 2048
        for i, (n, ops) in enumerate(circuits):
            truth = dense(n, ops)
            means = dense(n, ops, blind=True) if blind_every and i % blind_every == 0 else [None] * len(truth)
            for (fired, dist), mean in zip(truth, means):
                core = pinned(n, ops, fired)
                raw = _core.frame_sample(core, shots, 1000 * i + sets, records=True)
                rec = _abi.unpack(_abi.table(raw["records"], shots, core.n_records), core.n_records).astype(np.int64)
                values, counts = np.unique(rec @ (1 << np.arange(core.n_records)), return_counts=True)
                sets += 1

                self.assertFalse(raw["redo"], "a shot is named for a replay")

                self.assertIsNone(
                    wrong(dist, values, counts, shots),
                    f"fired {fired}: {n} qubits, {ops}",
                )
                if mean is not None:
                    tried += 1
                    caught += wrong(mean[1], values, counts, shots) is not None

        return sets, tried, caught

    def test_every_case_of_the_note(self):
        """
        The circuits of fired resets a frame alone gets wrong (pairs in one round and rounds apart, one
        qubit twice, three and four that close only together), each fired set made certain: every
        record string the frame sampler gives is one the density matrix allows, at its rate.
        """
        for name, (n, ops) in CASES.items():
            with self.subTest(case=name):
                self.fired_sets(
                    [
                        (
                            n,
                            [(o[0], *o[1:], None, None) if o[0] in MEAS else o for o in ops],
                        )
                    ],
                    blind_every=0,
                )

    def test_random_circuits(self):
        """
        80 random Clifford circuits on 2 to 4 qubits, each read out in both bases, with T1 resets
        (several live at once half the time), R and MR that fail by the state they meet (uneven
        rows, the two extremes, an even one), uneven readouts, feed-forward and Pauli sites: every
        fired set made certain and sampled by the frame sampler gives each record string at the
        density matrix's rate, and no shot is named for a replay. The state-blind law (each reset
        failing at its row's mean) is wrong on many of the fired sets: the check can fail.
        """
        sets, tried, caught = self.fired_sets(random_circuits(80, 5))

        self.assertGreater(sets, 8000)

        self.assertGreater(
            caught,
            tried // 20,
            "the state-blind law passes too: the check bites nothing",
        )

    @slow
    def test_many_random_circuits(self):
        """The same on 600 circuits."""
        sets, tried, caught = self.fired_sets(random_circuits(600, 1))

        self.assertGreater(sets, 50_000)

        self.assertGreater(caught, tried // 20)


def coin(basis: str, kind: str):
    c = Circuit(2).R(0, 1)
    if kind == "reset":
        c = c.H(0).H(0) if basis == "X" else c
        noise = lambda q: Reset(q, q)  # noqa: E731
    elif kind == "loss":
        c = c.H(0) if basis == "X" else c.X(0)
        noise = lambda q: Loss(q).on(0) + Leakage(0.05).on(1)  # noqa: E731
    else:
        c = c.H(0).Z(0).H(0) if basis == "X" else c.X(0)
        pauli = (lambda q: Pauli(z=q).after("z")) if basis == "X" else (lambda q: Pauli(x=q).after("x"))
        noise = (lambda q: Readout(q)) if kind == "readout" else pauli  # noqa: E731

    c = c.S(1).RZ(1, 0.2) if kind == "shot path" else c.S(1)

    return c.M(0, 1), noise


class CouplingTests(Case):
    def test_a_coin_only_grows(self):
        """One coin that flips a record (a Pauli fault on the frame path and on the per-shot path, a readout error, a reset that fails) or loses its atom (leakage in the frame, beside a leak on another qubit): at a larger rate the shots it strikes hold those of a smaller one, both bases."""

        def check(basis):
            for kind in ("frame", "shot path", "readout", "reset", "loss"):
                c, noise = coin(basis, kind)
                quiet = c.sample(1, seed=0, records=True).records[0, 0]

                def struck(q):
                    s = _sample.coupled(c.noise(noise(q)), 20_000, seed=5, records=True)
                    return s.lost[:, 0] == 1 if kind == "loss" else s.records[:, 0] != quiet

                struck = [struck(q) for q in (0.01, 0.0101, 0.012, 0.03)]
                self.assertTrue(struck[0].sum() > 100, kind)
                for small, large in zip(struck, struck[1:]):
                    self.assertEqual(int((small & ~large).sum()), 0, kind)

        self.both(check)

    def test_another_rate_leaves_a_coin_alone(self):
        """Two coins on two qubits: moving one's rate and the other's readout error leaves the first qubit's records as they were, shot for shot."""

        def check(basis):
            c = Circuit(2).R(0, 1)
            c = c.H(0, 1).Z(0, 1).H(0, 1) if basis == "X" else c.X(0, 1)
            letter = "z" if basis == "X" else "x"
            noise = (
                lambda p1, r1: Pauli(**{letter: 0.02}).after(letter).on(0)
                + Pauli(**{letter: p1}).after(letter).on(1)
                + Readout(r1).on(1)
            )  # noqa: E731
            c = c.M(0, 1)
            a = _sample.coupled(c.noise(noise(0.01, 0.001)), 20_000, seed=6, records=True).records
            b = _sample.coupled(c.noise(noise(0.03, 0.05)), 20_000, seed=6, records=True).records
            np.testing.assert_array_equal(a[:, 0], b[:, 0])
            self.assertGreater(int((a[:, 1] != b[:, 1]).sum()), 300)

        self.both(check)
