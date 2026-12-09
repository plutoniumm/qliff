"""The compiler: schedule, placement and pack of a circuit with its noise."""

import numpy as np

from qliff import Circuit, _abi, _core
from qliff._lower import lower, schedule
from qliff._util import intp
from qliff.noise import Drift, Leakage, Pauli, Readout
from qliff.noise.base import TIMES, Layout, Modifier, Noise, Piece, per_pair, per_qubit
from qliff.noise.channel import PauliChannel

from ..harness import Case, f32
from .._core import flip

NONE = _abi.NONE
XYZ = (((3, 0),), ((4, 0),), ((5, 0),))
ROWS = {
    "ops": 4,
    "branch_ops": 2,
    "mod_fire": 2,
    "leak_kick": 2,
    "readouts": 2,
    "leak_q": 3,
}
F8 = {"spec_level", "spec_init", "mats", "mod_gain", "leak_q"}
F4 = {"branch_w", "leak_rate", "readouts"}  # the error table's rates: f32


def arrays(program) -> dict:
    return {
        k: _abi.from_bytes(
            v,
            "f8" if k in F8 else "f4" if k in F4 else "u4",
            (-1, ROWS[k]) if k in ROWS else (-1,),
        )
        for k, v in program.arrays().items()
    }


def raw(program) -> dict:
    return {k: bytes(v) for k, v in program.arrays().items()}


def kinds(a) -> np.ndarray:
    return a["ops"][:, 0] & 0xFF


def table(a, t) -> list:
    return [
        (
            float(a["branch_w"][br]),
            tuple(
                map(
                    tuple,
                    a["branch_ops"][a["branch_ptr"][br] : a["branch_ptr"][br + 1]].tolist(),
                )
            ),
        )
        for br in range(a["table_ptr"][t], a["table_ptr"][t + 1])
    ]


def site_tables(a) -> list:
    return [table(a, t) for t in a["ops"][kinds(a) == 2, 3].tolist()]


def measure(c, basis, *qubits):
    return c.MX(*qubits) if basis == "X" else c.M(*qubits)


def tiny(basis) -> Circuit:
    c = Circuit(3)
    if basis == "X":
        c.H(0, 1, 2).CX(1, 0).CX(2, 1)
    else:
        c.CX(0, 1).CX(1, 2)
    c.tick()
    measure(c, basis, 0, 1, 2)

    return c.detector(0, 1).detector(1, 2)


def placed(c) -> list:
    a = arrays(c.program())
    out = []
    for i, branches in enumerate(site_tables(a)):
        piece, _row, qubits = c.sites[i]
        out.append(
            (
                None if piece is None else piece.key,
                qubits,
                tuple(round(w, 15) for w, _ops in branches),
            )
        )

    return out


class Dep(Piece):
    """X, Y, Z each p / 3 on every qubit of every gate (the fast way)."""

    rates = ("p",)

    def __init__(self, p):
        super().__init__(p=p)

    def lower(self, s, out):
        rows = self.pick(s, "gate")
        two = s.b[rows] != NONE
        at = np.concatenate([rows, rows[two]])
        q = np.concatenate([s.a[rows], s.b[rows][two]])
        o = np.argsort(at, kind="stable")
        at, q = at[o], q[o]
        out.faults(
            at,
            q,
            ops=XYZ,
            weights=np.repeat(per_qubit(self.p, q, s)[:, None] / 3, 3, axis=1),
        )


class Idle(Piece):
    """Z with p = (1 - exp(-dt / t2)) / 2 on every idle window."""

    events = ("idle",)
    rates = ("t2",)

    def __init__(self, t2):
        super().__init__(t2=t2)

    def lower(self, s, out):
        for at, q, after, dt in self.places(s):
            out.faults(
                at,
                q,
                ops=(((5, 0),),),
                weights=((1 - np.exp(-dt / self.t2)) / 2)[:, None],
                after=after,
            )


class Flips(Piece):
    """Record flips at every measurement."""

    events = ("measure",)
    rates = ("p01", "p10")

    def __init__(self, p01, p10):
        super().__init__(p01=p01, p10=p10)

    def lower(self, s, out):
        m = np.flatnonzero(s.is_measure())
        out.flips(m, np.full(len(m), self.p01), np.full(len(m), self.p10))


class Put(Piece):
    """One site of branch shape `shape` on qubit 0, before op `row` (after it when `late`)."""

    def __init__(self, row, shape, p=0.1, late=False, name="put"):
        super().__init__()
        self.row, self.shape, self.p_, self.late, self.name = row, shape, p, late, name

    def lower(self, s, out):
        out.faults(
            [self.row],
            [0],
            ops=self.shape,
            weights=[[self.p_] * len(self.shape)],
            after=self.late,
        )


class Nothing(Piece):
    """Writes nothing."""

    def lower(self, s, out):
        pass


class Double(Modifier):
    """Doubles the weights of the pieces it targets."""

    def modify(self, block, s, out):
        block.weights *= 2


class Hot(Piece):
    """Every gate's first qubit q coupled to chain q % 2 (gain 0.5); a fault there heats it."""

    def __init__(self, top=3.0, w=0.01):
        super().__init__(top=top, w=w)

    def lower(self, s, out):
        first = out.chains(2, levels=[1.0, self.top], init=[0.5, 0.5])
        m = out.matrix([[0.9, 0.1], [0.2, 0.8]])
        out.steps(s.tick_at, first, 2, m)
        rows = np.flatnonzero(s.is_gate())
        q = s.a[rows].astype(np.int64)
        weights = np.full((len(rows), 3), self.w)
        out.faults(
            rows,
            q,
            ops=XYZ,
            weights=weights,
            chains=(first + q % 2)[:, None],
            gains=0.5,
            fire=(first + q % 2, 1),
        )


class Leak(Piece):
    """Every two-qubit gate leaks its second qubit; with `rules`, a leaked qubit's partner takes X, Y, Z."""

    def __init__(self, rate, rules=True):
        super().__init__(rate=rate, rules=rules)

    def lower(self, s, out):
        rows = np.flatnonzero(s.is_gate(["2q"]))
        out.leaks(rows, s.a[rows], s.b[rows], how=0, rate=np.full(len(rows), self.rate))
        if self.rules:
            out.leak_rules(
                seep=0.1,
                read1=0.4,
                reset_clear=0.9,
                kick_x=(XYZ, np.full((s.num_qubits, 3), 0.01)),
            )


class PairDep(Piece):
    """ZZ at a per-pair rate after two-qubit gates, X at a per-qubit rate after one-qubit gates."""

    def __init__(self, pair, single):
        super().__init__(pair=pair, single=single)

    def lower(self, s, out):
        self.seen = s
        two = np.flatnonzero(s.is_gate(["2q"]))
        zz = (((5, 0), (5, 1)),)
        out.faults(
            two,
            s.a[two],
            s.b[two],
            ops=zz,
            weights=per_pair(self.pair, s.a[two], s.b[two], s)[:, None],
        )
        one = np.flatnonzero(s.is_gate(["1q"]))
        out.faults(
            one,
            s.a[one],
            ops=(((3, 0),),),
            weights=per_qubit(self.single, s.a[one], s)[:, None],
        )


class Mine(Piece):
    """A user's piece, the simple way: X at p after one-qubit gates, 2p after two-qubit gates."""

    events = ("gate",)
    rates = ("p",)

    def __init__(self, p):
        super().__init__(p=p)

    def channel(self, site):
        return PauliChannel({"X": self.p * len(site.qubits)})


class ScheduleTests(Case):
    def test_layers(self):
        """Parallel gates share a layer, a shared qubit forces the next, a tick starts a fresh one."""

        def check(basis):
            c = Circuit(4).H(0).H(1).CX(0, 1).H(2).tick().H(3)
            s = schedule(measure(c, basis, 3))
            self.assertEqual(s.layer[:5].tolist(), [0, 0, 1, 0, 2])
            self.assertEqual(s.layer[5:].tolist(), [3] if basis == "Z" else [3, 4, 5])
            self.assertEqual(s.tick_at.tolist(), [4])

        self.both(check)

    def test_wait(self):
        """A tick with a duration is a wait: the next op starts that much later and the qubit idles through it."""

        def check(basis):
            c = measure(Circuit(1).H(0).tick(1e-6), basis, 0)
            s = schedule(c)
            self.assertAlmostEqual(s.t0[1], TIMES["1q"] + 1e-6, places=15)
            self.assertEqual(s.idle_at.tolist(), [1])
            self.assertAlmostEqual(s.idle_dt[0], 1e-6, places=15)

        self.both(check)

    def test_feed_forward_waits_for_its_record(self):
        """A gate conditioned on a record goes in a layer after the measurement that writes it."""

        def check(basis):
            c = measure(Circuit(2), basis, 0).X(1, when=-1)
            s = schedule(c)
            self.assertGreater(s.layer[-1], s.layer[s.kind == 1].max())
            self.assertEqual(int(s.cond[-1]), 1)

        self.both(check)

    def test_idle_windows_fill_each_lifetime(self):
        """Per qubit, busy time + idle time = its lifetime: from its first op to the end of the circuit, or all of a Sim piece for every register qubit."""

        def check(basis):
            for c in (
                tiny(basis),
                measure(Circuit(3).H(0).CX(0, 1).tick(2e-7).H(2), basis, 1, 2).MR(0),
            ):
                for s in (schedule(c), schedule(c, n_qubits=c.num_qubits + 1)):
                    end = s.duration
                    for q in range(s.num_qubits):
                        mine = (s.a == q) | (s.b == q)
                        busy, idle = s.dt[mine].sum(), s.idle_dt[s.idle_q == q].sum()
                        born = 0.0 if s.piece else s.t0[mine].min()
                        self.assertAlmostEqual(
                            busy + idle,
                            end - born,
                            places=15,
                            msg=f"qubit {q}, piece {s.piece}",
                        )
                    self.assertTrue((s.idle_dt > 0).all())
                    self.assertTrue((np.diff(s.idle_at.astype(np.int64)) >= 0).all())

        self.both(check)

    def test_a_wait_is_cut_at_a_tick(self):
        """A wait that runs up to or through a tick is cut there: the part before the tick sits right after the last op before it (ahead of the mark), so the truth frame at that mark holds it; both bases."""
        from qliff.noise import Depolarize
        from qliff.truth import frames

        def check(basis):
            c = Circuit(2).R(0, 1).tick().M(1).tick()
            measure(c, basis, 0)
            s = schedule(c)
            wait = TIMES["M"]
            self.assertEqual(
                [(int(q), int(at), bool(f)) for q, at, f in zip(s.idle_q, s.idle_at, s.idle_after) if q == 0],
                [(0, int(s.tick_at[1]) - 1, True)],
            )
            self.assertAlmostEqual(float(s.idle_dt[s.idle_q == 0][0]), wait, places=15)
            noisy = c.noise(Depolarize(0.3).idle().on(0))
            k = kinds(arrays(noisy.program()))
            marks, sites = np.flatnonzero(k == 5), np.flatnonzero(k == 2)
            self.assertEqual(len(sites), 1)
            self.assertTrue(marks[0] < sites[0] < marks[1], "the wait's site sits ahead of mark 1")
            fx, fz = frames(noisy.sample(256, seed=1, truth=True))
            hit = (fx[:, :, 0] | fz[:, :, 0]).sum(axis=0)
            self.assertEqual(int(hit[0]), 0)
            self.assertGreater(int(hit[1]), 0)

            c = Circuit(2).H(0).H(1).H(1).tick().H(1).H(1).CX(0, 1)
            s = schedule(c)
            mine = [
                (int(at), bool(f), round(dt * 1e15))
                for q, at, f, dt in zip(s.idle_q, s.idle_at, s.idle_after, s.idle_dt)
                if q == 0
            ]
            one = round(TIMES["1q"] * 1e15)
            self.assertEqual(mine, [(2, True, one), (5, False, 2 * one)])
            c = Circuit(1).H(0).tick(1e-6).H(0)
            s = schedule(c)
            self.assertEqual((s.idle_at.tolist(), s.idle_after.tolist()), ([1], [False]))

        self.both(check)

    def test_a_piece_waits_from_its_start(self):
        """A Sim piece's qubits live on: each waits from the piece's start to its first op, and a register qubit the piece never uses waits all of it; the idle noise follows."""

        def check(basis):
            c = measure(Circuit(3).H(2), basis, 2)
            whole, s = schedule(c), schedule(c, n_qubits=4)
            self.assertEqual((whole.piece, s.piece, s.num_qubits), (False, True, 4))
            self.assertEqual(
                whole.idle_q.tolist(),
                [],
                "a whole circuit's qubit starts at its first op",
            )
            self.assertEqual(s.idle_q.tolist(), [0, 1, 3])
            self.assertEqual(s.idle_at.tolist(), [s.num_ops] * 3)
            np.testing.assert_allclose(s.idle_dt, s.duration, rtol=1e-12)

            c = measure(Circuit(2).H(0).H(0).H(0).CX(0, 1), basis, 0, 1)

            def windows(s):
                return {(int(q), int(at), round(dt * 1e15)) for q, at, dt in zip(s.idle_q, s.idle_at, s.idle_dt)}

            self.assertEqual(
                windows(schedule(c, n_qubits=2)) - windows(schedule(c)),
                {(1, 3, round(3 * TIMES["1q"] * 1e15))},
            )
            self.assertTrue(windows(schedule(c)) <= windows(schedule(c, n_qubits=2)))
            noisy = c.noise(Idle(1e-6))
            sites = [int((kinds(arrays(lower(noisy, n))) == 2).sum()) for n in (None, 2)]
            self.assertEqual(sites[1], sites[0] + 1)

        self.both(check)

    def test_times(self):
        """Default times, overridden ones, per-qubit ones, and the attached noises' merged in order."""

        def check(basis):
            c = Circuit(2).H(0).CX(0, 1).R(0)
            measure(c, basis, 1)
            s = schedule(c)
            self.assertEqual(s.dt[:3].tolist(), [TIMES["1q"], TIMES["2q"], TIMES["R"]])
            self.assertEqual(s.dt[s.kind == 1][-1], TIMES["M"])
            s = schedule(c, {"H": 5e-8, "2q": 2e-7, "M": np.array([1e-6, 3e-6])})
            self.assertEqual(s.dt[:3].tolist(), [5e-8, 2e-7, TIMES["R"]])
            self.assertEqual(s.dt[s.kind == 1][-1], 3e-6)
            later = c.noise(Noise(times={"H": 4e-8})).noise(Noise(times={"H": 6e-8}))
            self.assertEqual(schedule(later).dt[0], 6e-8)
            with self.assertRaises(ValueError):
                schedule(c, {"HH": 1e-9})

        self.both(check)

    def test_no_ops(self):
        """A circuit with no op (nothing at all, or ticks alone) lays out and compiles, with noise attached too: no rows, no sites."""
        for c in (Circuit(2), Circuit(2).tick().tick(1e-6)):
            s = schedule(c)
            self.assertEqual((s.num_ops, len(s.a), len(s.b), len(s.layout.edges)), (0, 0, 0, 0))
            p = lower(c.noise(Dep(0.01) + Idle(2e-5) + Flips(0.01, 0.01)))
            self.assertEqual((p.n_qubits, p.n_sites, p.n_records), (2, 0, 0))

    def test_cached_by_instructions_and_times(self):
        """Circuits sharing their instructions share the schedule; new times or a new instruction lay out again."""

        def check(basis):
            c = tiny(basis)
            one, two = c.noise(Dep(0.01)), c.noise(Dep(0.02))
            self.assertIs(schedule(one), schedule(two))
            self.assertIsNot(schedule(c, {"H": 1e-8}), schedule(c))
            first = schedule(c)
            c.H(0)
            self.assertIsNot(schedule(c), first)

        self.both(check)


class OpTests(Case):
    def test_op_rows(self):
        """CX(0, 1, 2, 3) is two ops; MX is H, M, H; MR and R; a when= gate carries 1 + its record."""
        ops = arrays(lower(Circuit(4).CX(0, 1, 2, 3)))["ops"].tolist()
        self.assertEqual(ops, [[6 << 8, 0, 1, 0], [6 << 8, 2, 3, 0]])
        ops = arrays(lower(Circuit(1).MX(0)))["ops"].tolist()
        self.assertEqual(ops, [[0, 0, NONE, 0], [1, 0, 0, 0], [0, 0, NONE, 0]])
        ops = arrays(lower(Circuit(1).M(0)))["ops"].tolist()
        self.assertEqual(ops, [[1, 0, 0, 0]])
        ops = arrays(lower(Circuit(1).MR(0).R(0)))["ops"].tolist()
        self.assertEqual(ops, [[1 | 1 << 8, 0, 0, 0], [1 | 2 << 8, 0, 0, 0]])
        ops = arrays(lower(Circuit(2).M(0).X(1, when=-1)))["ops"].tolist()
        self.assertEqual(ops, [[1, 0, 0, 0], [3 << 8, 1, NONE, 1]])

    def test_round_trip(self):
        """_core.Program(n, p.arrays()) gives the same bytes back."""

        def check(basis):
            p = lower(tiny(basis).noise(Dep(0.01) + Idle(1e-5) + Flips(0.01, 0.02) + Hot() + Leak(1e-3)))
            self.assertEqual(raw(_core.Program(p.n_qubits, p.arrays())), raw(p))

        self.both(check)

    def test_noise_off_is_noiseless(self):
        """A noise with no pieces, or pieces that write nothing, gives the noiseless program byte for byte."""

        def check(basis):
            c = tiny(basis)
            want = raw(lower(c))
            for noise in (
                Noise(),
                Noise(Nothing()),
                (Dep(0.01) + Idle(1e-5)).without("dep", "idle"),
            ):
                self.assertEqual(raw(lower(c.noise(noise))), want)
            self.assertEqual(lower(c).path(), "frame")

        self.both(check)

    def test_marks(self):
        """One K_MARK per tick, numbered in order, before the op the tick sits before."""

        def check(basis):
            c = tiny(basis).tick()
            a = arrays(lower(c))
            k = kinds(a)
            s = schedule(c)
            self.assertEqual(a["ops"][k == 5, 1].tolist(), [0, 1])
            self.assertEqual(
                np.flatnonzero(k == 5).tolist(),
                [int(t) + i for i, t in enumerate(s.tick_at)],
            )
            self.assertEqual(int(s.tick_at[-1]), s.num_ops)

        self.both(check)

    def test_detectors_and_observables(self):
        """Detectors and observables arrive as CSR; an observable named twice gathers both lists."""

        def check(basis):
            c = tiny(basis).observable(0, 0).observable(1, 2).observable(0, 1)
            a = arrays(lower(c))
            self.assertEqual(a["det_ptr"].tolist(), [0, 2, 4])
            self.assertEqual(a["det_rec"].tolist(), [0, 1, 1, 2])
            self.assertEqual(a["obs_ptr"].tolist(), [0, 2, 3])
            self.assertEqual(a["obs_rec"].tolist(), [0, 1, 2])

        self.both(check)


class PlaceTests(Case):
    def test_tables_are_deduplicated(self):
        """Uniform noise is one table; per-qubit rates give one table per qubit."""

        def check(basis):
            c = tiny(basis)
            a = arrays(lower(c.noise(Dep(0.01))))
            self.assertEqual(len(a["table_ptr"]) - 1, 1)
            self.assertEqual(
                table(a, 0),
                [
                    (f32(0.01 / 3), ((3, 0),)),
                    (f32(0.01 / 3), ((4, 0),)),
                    (f32(0.01 / 3), ((5, 0),)),
                ],
            )
            a = arrays(lower(c.noise(Dep(np.array([0.01, 0.02, 0.03])))))
            self.assertEqual(len(a["table_ptr"]) - 1, 3)

        self.both(check)

    def test_order_at_one_place(self):
        """After op i comes before "before op i + 1"; a channel instruction first there; then pieces in the order written."""

        def check(basis):
            c = Circuit(1).H(0).X_ERROR(0, 0.2)
            measure(c, basis, 0)
            noise = (
                Put(1, (((3, 0),),), name="a")
                + Put(0, (((4, 0),),), late=True, name="b")
                + Put(1, (((5, 0),),), name="c")
            )
            a = arrays(lower(c.noise(noise)))
            self.assertEqual(kinds(a)[:6].tolist(), [0, 2, 2, 2, 2, 0 if basis == "X" else 1])
            got = [[ops for _w, ops in t] for t in site_tables(a)]
            self.assertEqual(
                got,
                [
                    [((4, 0),)],
                    [((3, 0),), ((4, 0),), ((5, 0),)],
                    [((3, 0),)],
                    [((5, 0),)],
                ],
            )

        self.both(check)

    def test_user_piece_channel(self):
        """A piece written with channel(site) lands on every gate; a one-qubit channel at a CX on each qubit."""

        def check(basis):
            c = tiny(basis).noise(Mine(0.01))
            got = placed(c)
            gates = [t for name, t, _arg in c.instructions if name not in ("M", "TICK")]
            self.assertEqual(len(got), sum(len(t) for t in gates))
            for (key, qubits, weights), (_piece, row, _q) in zip(got, c.sites):
                self.assertEqual((key, len(qubits)), ("mine", 1))
                self.assertEqual(
                    weights,
                    (
                        round(f32(0.02 if c.instructions[row][0] == "CX" else 0.01), 15),
                        0.0,
                        0.0,
                    ),
                )

        self.both(check)

    def test_modifier_scales_its_targets(self):
        """A Modifier of= one piece doubles that piece's weights and leaves the others alone. A Drift scales its targets' record flips and leak rates too, and refuses a flip rate it would push past 1 (R08)."""

        def check(basis):
            c = tiny(basis)
            plain = placed(c.noise(Dep(0.03) + Idle(1e-5)))
            doubled = placed(c.noise(Dep(0.03) + Idle(1e-5) + Double(of="dep")))
            self.assertEqual(len(plain), len(doubled))
            for (k1, q1, w1), (k2, q2, w2) in zip(plain, doubled):
                self.assertEqual((k1, q1), (k2, q2))
                want = tuple(round(2 * w, 15) for w in w1) if k1 == "dep" else w1
                for x, y in zip(w2, want):
                    self.assertAlmostEqual(x, y, places=14)
            drift = Drift(1.0, shape="step", at=1e-4)
            ro = flip(basis).noise(Readout(0.01) + drift).program().arrays()["readouts"]
            np.testing.assert_allclose(_abi.from_bytes(ro, "f4", (-1, 2)), [[f32(0.02)] * 2] * 2, rtol=1e-15)
            c = measure(Circuit(2).CX(0, 1).tick(1e-3).CX(0, 1), basis, 0, 1)
            for noise, want in (
                (Leakage(0.01) + drift, [0.01, 0.02]),
                (
                    Leakage(0.01) + Drift(1.0, shape="step", at=1e-4, of="readout"),
                    [0.01] * 2,
                ),
            ):
                rates = _abi.from_bytes(c.noise(noise).program().arrays()["leak_rate"], "f4")
                np.testing.assert_allclose(rates, f32(want), rtol=1e-15)
            with self.assertRaisesRegex(ValueError, "stay a probability"):
                flip(basis).noise(Readout(0.6, 0.3) + drift).program()

        self.both(check)

    def test_chains_steps_modsets_fire(self):
        """Chains, their steps at the ticks, couplings (gains) and fire arrive as written."""

        def check(basis):
            c = tiny(basis).tick().noise(Hot())
            a = arrays(lower(c))
            k = kinds(a)
            self.assertEqual(a["chain_spec"].tolist(), [0, 0])
            self.assertEqual(a["spec_ptr"].tolist(), [0, 2])
            self.assertEqual(a["spec_level"].tolist(), [1.0, 3.0])
            self.assertEqual(a["spec_init"].tolist(), [0.5, 0.5])
            self.assertEqual(a["mat_ptr"].tolist(), [0, 4])
            self.assertEqual(a["mats"].tolist(), [0.9, 0.1, 0.2, 0.8])
            self.assertEqual((np.flatnonzero(k == 3) - 1).tolist(), np.flatnonzero(k == 5).tolist())
            self.assertEqual(a["ops"][k == 3, 1:].tolist(), [[0, 2, 0], [0, 2, 0]])
            sites = a["ops"][k == 2]
            self.assertEqual(len(a["site_mod"]), len(sites))
            for (_kc, q, _b, _t), m in zip(sites.tolist(), a["site_mod"].tolist()):
                self.assertGreater(m, 0)
                lo, hi = a["mod_ptr"][m - 1], a["mod_ptr"][m]
                self.assertEqual(a["mod_chain"][lo:hi].tolist(), [q % 2])
                self.assertEqual(a["mod_gain"][lo:hi].tolist(), [0.5])
                self.assertEqual(a["mod_fire"][m - 1].tolist(), [q % 2, 1])
            self.assertEqual(len(a["mod_ptr"]) - 1, 2)

        self.both(check)

    def test_flips(self):
        """Record flips land on the measurements' readout rows; two pieces' flips combine as p + q - 2pq."""

        def check(basis):
            c = tiny(basis)
            a = arrays(lower(c.noise(Flips(0.01, 0.02))))
            meas = a["ops"][kinds(a) == 1]
            self.assertEqual(meas[:, 2].tolist(), [1, 2, 3])
            self.assertEqual(a["readouts"].tolist(), [[f32(0.01), f32(0.02)]] * 3)
            a = arrays(lower(c.noise(Flips(0.01, 0.02) + Flips(0.03, 0.04))))
            self.assertEqual(
                a["readouts"].tolist(),
                [[f32(0.01 + 0.03 - 2 * 0.0003), f32(0.02 + 0.04 - 2 * 0.0008)]] * 3,
            )

        self.both(check)

    def test_leaks(self):
        """Leaks sit right before their gate; rates, rules and kick tables arrive; no rules means the defaults."""

        def check(basis):
            c = tiny(basis)
            a = arrays(lower(c.noise(Leak(1e-3))))
            k = kinds(a)
            at = np.flatnonzero(k == 4)
            self.assertEqual(len(at), 2)
            for i in at.tolist():
                op, gate = a["ops"][i].tolist(), a["ops"][i + 1].tolist()
                self.assertEqual(op[0], 4)
                self.assertEqual((gate[0], gate[1:3]), (6 << 8, op[1:3]))
            self.assertEqual(a["ops"][at, 3].tolist(), [0, 1])
            self.assertEqual(a["leak_rate"].tolist(), [f32(1e-3)] * 2)
            self.assertEqual(a["leak_q"].tolist(), [[0.1, 0.4, 0.9]] * 3)
            self.assertEqual(a["leak_kick"][:, 1].tolist(), [NONE] * 3)
            self.assertEqual(
                table(a, int(a["leak_kick"][0, 0])),
                [
                    (f32(0.01), ((3, 0),)),
                    (f32(0.01), ((4, 0),)),
                    (f32(0.01), ((5, 0),)),
                ],
            )
            p = lower(c.noise(Leak(1e-3, rules=False)))
            self.assertEqual(p.path(), "shot")
            self.assertEqual(arrays(p)["leak_q"].tolist(), [[0.0, 0.5, 1.0]] * 3)

        self.both(check)

    def test_device_view(self):
        """A noise with a chip sees its layout and numbering: per-qubit and per-pair numbers by chip qubit; an uncoupled pair is an error."""

        def check(basis):
            layout = Layout(20, [(10, 11), (11, 12)])
            piece = PairDep({(10, 11): 0.01, (12, 11): 0.02}, np.arange(20) / 1000 + 0.0005)
            noise = Noise(piece)
            noise.layout, noise.chip = layout, np.array([10, 11, 12])
            c = Circuit(3).H(0).CX(0, 1).CX(2, 1)
            measure(c, basis, 0, 1, 2)
            got = placed(c.noise(noise))
            self.assertEqual(
                got[:3],
                [("pairdep", qs, (round(f32(w), 15),)) for qs, w in (((0,), 0.0105), ((0, 1), 0.01), ((2, 1), 0.02))],
            )
            self.assertIs(piece.seen.layout, layout)
            self.assertEqual(piece.seen.chip.tolist(), [10, 11, 12])
            with self.assertRaisesRegex(ValueError, "pairdep.*coupled pair"):
                lower(measure(Circuit(3).CX(0, 2), basis, 0).noise(noise))

        self.both(check)

    def test_times_by_chip_qubit(self):
        """Per-qubit times are read through the attached noise's chip."""

        def check(basis):
            noise = Noise(times={"1q": np.arange(20) * 1e-9})
            noise.chip = np.array([10, 11, 12])
            c = measure(Circuit(3).H(0).H(2), basis, 1).noise(noise)
            self.assertEqual(schedule(c).dt[:2].tolist(), [10 * 1e-9, 12 * 1e-9])

        self.both(check)

    def test_sites(self):
        """circuit.sites says which piece, which instruction and which qubits each site is; a channel instruction's piece is None. sites.op_instr gives every program op its instruction row (I26)."""

        def check(basis):
            c = Circuit(2).H(0).X_ERROR(1, 0.1).CX(0, 1)
            measure(c, basis, 0, 1)
            c = c.noise(Dep(0.01))
            p = c.program()
            self.assertEqual(len(c.sites), p.n_sites)
            got = [(None if piece is None else piece.key, row, qubits) for piece, row, qubits in list(c.sites)[:4]]
            self.assertEqual(
                got,
                [("dep", 0, (0,)), (None, 1, (1,)), ("dep", 2, (0,)), ("dep", 2, (1,))],
            )
            self.assertEqual(c.sites.instr[:4].tolist(), [0, 1, 2, 2])
            plain = measure(Circuit(2).H(0).CX(0, 1), basis, 0, 1).noise(Dep(0.01))
            want = [0, 0, 1, 1, 1, 2, 2] if basis == "Z" else [0, 0, 1, 1, 1, 2, 2, 3, 4, 4, 5, 5, 6, 7, 7]
            self.assertEqual(plain.sites.op_instr.tolist(), want)
            self.assertEqual(len(want), len(arrays(plain.program())["ops"]))

        self.both(check)

    def test_structure_key(self):
        """The structure key ignores rates (uniform or per qubit) and sees where sites are and what shape they have."""

        def check(basis):
            c = tiny(basis)

            def key(noise):
                d = c.noise(noise)
                lower(d)
                return d.structure_key

            same = key(Dep(0.01) + Flips(0.01, 0.02))
            for noise in (
                Dep(0.02) + Flips(0.0, 0.1),
                Dep(0.0) + Flips(0.3, 0.3),
                Dep(np.array([0.01, 0.02, 0.03])) + Flips(0.01, 0.02),
            ):
                self.assertEqual(key(noise), same)
            others = {
                key(n)
                for n in (
                    Dep(0.01),
                    Dep(0.01).on(0) + Flips(0.01, 0.02),
                    Idle(1e-5) + Flips(0.01, 0.02),
                    Dep(0.01) + Flips(0.01, 0.02) + Idle(1e-5),
                )
            }
            self.assertNotIn(same, others)
            self.assertEqual(len(others), 4)

        self.both(check)

    def test_padding(self):
        """n_qubits lays a Sim piece out on the whole register: its per-qubit leak rules cover every register qubit; fewer than the circuit's qubits is an error. Leakage compiled as a piece writes its rules with no way in, and keeps the measure way in at a qubit's last op (R10)."""

        def check(basis):
            c = tiny(basis).noise(Leak(1e-3))
            p = lower(c, 7)
            self.assertEqual(p.n_qubits, 7)
            a = arrays(p)
            self.assertEqual(a["leak_q"].tolist(), [[0.1, 0.4, 0.9]] * 7)
            self.assertEqual(a["leak_kick"][:, 1].tolist(), [NONE] * 7)
            self.assertEqual(len(set(a["leak_kick"][:, 0].tolist())), 1)
            self.assertNotEqual(int(a["leak_kick"][0, 0]), NONE)
            self.assertEqual(c.program(7).n_qubits, 7)
            with self.assertRaises(ValueError):
                lower(c, 2)
            with self.assertRaises(ValueError):
                schedule(c, n_qubits=2)
            c = (Circuit(2).H(0) if basis == "X" else Circuit(2)).M(0).MR(1)
            c = c.noise(Leakage(0.01, read1=0.8, measure=0.2, reset_clear=0.5))
            whole, piece = c.program().arrays(), c.program(2).arrays()
            self.assertEqual(
                (len(whole["leak_q"]), len(whole["leak_rate"])),
                (0, 0),
                "a whole circuit: no way in, no rules",
            )
            np.testing.assert_allclose(_abi.from_bytes(piece["leak_q"], "f8", (-1, 3)), [[0.0, 0.8, 0.5]] * 2)
            np.testing.assert_allclose(_abi.from_bytes(piece["leak_rate"], "f4"), [f32(0.2)] * 2, rtol=1e-15)

        self.both(check)

    def test_a_piece_is_laid_out_on_the_register(self):
        """Hidden chains made per qubit are numbered over the Sim's register, so pieces of different widths with the same noise name the same chains."""
        from qliff.noise import Depolarize, Level

        moving = Level((1.0, 2.0), start=(0.5, 0.5), memory=1e-6, range=0)
        noise = moving + Level((1.0, 3.0), start=(0.5, 0.5), range=0) + Depolarize(0.01)

        def check(basis):
            wide = measure(Circuit(4).CX(0, 1).CX(2, 3).tick(), basis, 0, 1, 2, 3).noise(noise)
            narrow = measure(Circuit(2).CX(0, 1).tick(), basis, 0, 1).noise(noise)
            a, b = arrays(wide.program(4)), arrays(narrow.program(4))
            self.assertEqual(
                len(a["chain_spec"]),
                8,
                "four chains of the first level, then four of the second",
            )
            for k in ("chain_spec", "spec_ptr", "spec_level", "spec_init"):
                np.testing.assert_array_equal(a[k], b[k], err_msg=k)
            self.assertEqual(
                len(arrays(narrow.program())["chain_spec"]),
                4,
                "a whole circuit numbers its own qubits",
            )

        self.both(check)

    def test_a_piece_compile_keeps_the_sites(self):
        """Compiling as a Sim piece (program(n)) leaves circuit.sites and structure_key to the whole circuit, whose Truth.leaks rows they name."""
        from qliff.noise import Depolarize, Leakage

        def check(basis):
            c = measure(Circuit(2).CX(0, 1), basis, 0, 1).noise(Leakage(0.01, measure=0.01) + Depolarize(0.01))
            sites, key = c.sites, c.structure_key
            c.program(3)
            self.assertIs(c.sites, sites)
            self.assertEqual(c.structure_key, key)
            self.assertEqual(len(c.sites.op_instr), len(arrays(c.program())["ops"]))

        self.both(check)

    def test_errors_say_where(self):
        """Errors name the piece, the gate and the qubits. A re-aim a piece cannot honour is an error (I15)."""

        class Over(Hot):
            pass

        def check(basis):
            c = measure(Circuit(1).H(0), basis, 0)
            with self.assertRaisesRegex(
                ValueError,
                r"noise piece 'over' by H on qubits \(0,\) must have weights >= 0",
            ):
                lower(c.noise(Over(w=-0.01)))
            lower(c.noise(Over(top=100.0, w=0.01)))
            with self.assertRaisesRegex(ValueError, "noise piece 'zz'.*second qubit"):
                lower(c.noise(Put(0, (((5, 0), (5, 1)),), name="zz")))
            with self.assertRaisesRegex(ValueError, "noise piece 'far'.*op rows"):
                lower(c.noise(Put(99, (((3, 0),),), name="far")))
            bad = measure(Circuit(2), basis, 0)
            bad.instructions.append(("X", (1,), 5))
            with self.assertRaisesRegex(ValueError, r"X on qubits \(1,\).*when="):
                lower(bad)
            for reaim in (
                Readout(0.01).idle(),
                Pauli(x=0.1) + Drift(1.0).idle(),
            ):
                with self.assertRaisesRegex(ValueError, "must land"):
                    measure(Circuit(2).H(0).CX(0, 1), basis, 0, 1).noise(reaim).program()

        self.both(check)


class MemoryTests(Case):
    def test_memory_both_bases(self):
        """On a surface-code memory, in both bases: noise off is noiseless, uniform noise is a handful of tables, the key ignores rates."""
        from qliff.codes import surface

        exp = surface(3).memory(2)

        def check(basis):
            c = exp[basis]
            self.assertEqual(raw(lower(c.noise(Noise()))), raw(lower(c)))
            uniform = c.noise(Dep(0.01) + Idle(2e-5) + Flips(0.01, 0.01))
            a = arrays(lower(uniform))
            self.assertEqual(len(a["table_ptr"]) - 1, 1 + len(np.unique(schedule(c).idle_dt)))
            per = c.noise(Dep(np.linspace(0.001, 0.01, c.num_qubits)) + Idle(3e-5) + Flips(0.02, 0.0))
            p = lower(per)
            self.assertEqual(per.structure_key, uniform.structure_key)
            self.assertEqual(p.n_sites, len(per.sites))
            self.assertEqual(p.n_detectors, len(c.detectors))

        self.both(check)

    def test_a_recompile_at_other_rates_keeps_the_plan(self):
        """A re-compile at other rates reuses what the rates do not move (the op order, the sites, the key) and gives, byte for byte, the program of a compile from nothing; a noise that sits elsewhere plans anew."""
        from qliff import _lower
        from qliff.codes import surface
        from qliff.noise import AD, Crosstalk, Dephase, Depolarize, Leakage, Readout

        told = (
            Depolarize(1e-3) + Dephase(t2=100e-6) + AD(80e-6) + Readout(0.01, 0.02) + Leakage(1e-4) + Crosstalk(1e-3)
        ).positive()
        exp = surface(3).memory(3)

        def snap(c):
            program = lower(c)
            sites = c.sites

            return (
                raw(program),
                c.structure_key,
                [
                    x.tobytes()
                    for x in (
                        sites.piece,
                        sites.instr,
                        sites.a,
                        sites.b,
                        sites.op_instr,
                    )
                ],
            )

        def check(basis):
            c = exp[basis]
            made, plan = [], _lower._plan

            def counted(*args):
                made.append(1)

                return plan(*args)

            def cold(c, noise):
                fresh = Circuit(c.num_qubits)
                fresh.instructions, fresh.detectors, fresh.observables = (
                    list(c.instructions),
                    c.detectors,
                    c.observables,
                )
                fresh.num_measurements = c.num_measurements
                n = len(made)
                out = snap(fresh.noise(noise))
                del made[n:]

                return out

            _lower._plan = counted
            try:
                first = snap(c.noise(told))
                for i, noise in enumerate([told.vary(0.5, seed=1), told.vary(0.5, seed=2), told]):
                    got = snap(c.noise(noise))
                    self.assertEqual(len(made), 1, f"noise {i} planned again")
                    self.assertEqual(got, cold(c, noise), f"noise {i}")
                    self.assertEqual(got[1], first[1])
                ramp = np.linspace(1e-3, 2e-3, c.num_qubits)
                for i, p in enumerate([ramp, np.full(c.num_qubits, 1e-3), 2 * ramp]):
                    noise = Noise(Depolarize(p, p2=2e-3))
                    self.assertEqual(snap(c.noise(noise)), cold(c, noise), f"per qubit {i}")
                    self.assertEqual(len(made), 2, f"per qubit {i} planned again")
                for i, noise in enumerate([told.set(readout=0.0), told.vary(0.5, seed=3)]):
                    self.assertEqual(snap(c.noise(noise)), cold(c, noise), f"other noise {i}")
                    self.assertEqual(len(made), 3 + i)
                more = c.noise(told)
                more.detectors = c.detectors + [c.detectors[0]]
                self.assertEqual(len(arrays(lower(more))["det_ptr"]), len(c.detectors) + 2)
                self.assertEqual(len(made), 5)
            finally:
                _lower._plan = plan

        self.both(check)

    def test_a_modifier_that_moves_lowers_no_other_piece_again(self):
        """A re-compile where only a modifier's numbers move (a level's) lowers no other piece again, only the modifier pass runs again, a piece with chains of its own (Detune) included; each program is, byte for byte, that of a compile from nothing."""
        from qliff.codes import surface
        from qliff.noise import Depolarize, Detune, Level, Readout

        exp = surface(3).memory(3)
        told = Depolarize(1e-3) + Readout(0.01, 0.02) + Detune(2e3) + Level((1.0, 3.0), share=0.1)

        def check(basis):
            c = exp[basis]
            calls, lowers = [], {k: k.lower for k in (Depolarize, Readout, Detune)}

            def counted(k):
                def lower_(self, s, out):
                    calls.append(k.__name__)
                    return lowers[k](self, s, out)

                return lower_

            def cold(noise):
                fresh = Circuit(c.num_qubits)
                fresh.instructions, fresh.detectors, fresh.observables = (
                    list(c.instructions),
                    c.detectors,
                    c.observables,
                )
                fresh.num_measurements = c.num_measurements
                return raw(lower(fresh.noise(noise)))

            want = [
                cold(told.set(level=dict(levels=(1.0, x), share=y)))
                for x, y in ((3.0, 0.1), (5.0, 0.1), (3.0, 0.3), (5.0, 0.3))
            ]
            for k in lowers:
                k.lower = counted(k)
            try:
                for i, (x, y) in enumerate(((3.0, 0.1), (5.0, 0.1), (3.0, 0.3), (5.0, 0.3))):
                    self.assertEqual(
                        raw(lower(c.noise(told.set(level=dict(levels=(1.0, x), share=y))))),
                        want[i],
                        f"level {x}, share {y}",
                    )
            finally:
                for k, f in lowers.items():
                    k.lower = f
            self.assertEqual(sorted(calls), ["Depolarize", "Detune", "Readout"])

        self.both(check)

    def test_a_compiled_circuit_pickles_and_copies(self):
        """A compiled, sampled circuit pickles and deep-copies (what its compile keeps for the next one is left behind); the copy has the same sites and draws the same shots."""
        import copy
        import pickle

        from qliff.codes import surface
        from qliff.noise import Crosstalk, Depolarize, Readout

        exp = surface(3).memory(3)

        def check(basis):
            c = exp[basis].noise(Depolarize(1e-3) + Readout(0.01) + Crosstalk(1e-3))
            want = c.sample(20, seed=3).detectors
            for d in (pickle.loads(pickle.dumps(c)), copy.deepcopy(c)):
                np.testing.assert_array_equal(d.sample(20, seed=3).detectors, want)
                self.assertEqual(
                    [d.sites[i][1:] for i in range(len(d.sites))],
                    [c.sites[i][1:] for i in range(len(c.sites))],
                )

        self.both(check)

    def test_equal_rows_are_found_as_numpy_finds_them(self):
        """Rows of weights are grouped as np.unique groups them (which rows are equal, the groups in byte order): runs of equal rows, rows in no order, groups that merge."""
        from qliff import _lower

        rng = np.random.default_rng(1)

        def numpy_says(rows):
            keys = np.ascontiguousarray(rows).view(np.dtype((np.void, 8 * rows.shape[1]))).ravel()
            _, first, inv = np.unique(keys, return_index=True, return_inverse=True)

            return first.tolist(), inv.ravel().tolist()

        def mine(rows):
            first, inv = _lower._unique(rows)

            return first.tolist(), inv.tolist()

        for width in (1, 2, 3, 15, 30, 40):
            for k, distinct in ((1, 1), (50, 3), (300, 300), (2000, 37)):
                pool = rng.random((distinct, width)) * rng.choice([1.0, 0.0, 2.0**-40], size=(distinct, width))
                rows = pool[rng.integers(0, distinct, size=k)]
                self.assertEqual(mine(rows), numpy_says(rows))
                self.assertEqual(mine(rows * 1.5), numpy_says(rows * 1.5))
                runs = np.repeat(rows, intp(rng.integers(1, 4, size=k)), axis=0)
                self.assertEqual(mine(runs), numpy_says(runs))
                self.assertEqual(mine(rows * 0.0), numpy_says(rows * 0.0))
        self.assertEqual(mine(np.zeros((4, 0))), ([0], [0, 0, 0, 0]))


class KeptTests(Case):
    def test_a_compile_that_keeps_pieces_writes_is_a_fresh_one(self):
        """A fit's candidates (one number moved, a few, all, and the start again), compiled on two circuits in turn with every noise piece at once: each program, sampling and exact, has the bytes of a fresh compile on a copy of its circuit, where no piece's writes are kept."""
        import copy

        from .._samplers import EXP, device

        start = device(EXP["Z"])
        x0 = np.asarray(start.numbers(), np.float64)
        rng = np.random.default_rng(3)
        on = np.flatnonzero(x0 > 0)
        cands = [x0] + [x0 * np.where(np.arange(len(x0)) == j, 1.5, 1.0) for j in rng.choice(on, 12, replace=False)]
        cands += [
            x0 * np.where(np.isin(np.arange(len(x0)), rng.choice(on, 5, replace=False)), 1.01, 1.0),
            x0 * np.exp(0.05 * rng.standard_normal(len(x0))),
            x0,
        ]
        cands = [np.where(x0 == 1.0, 1.0, x) for x in cands]  # a chance at 1 (a reset that always clears) stays one
        for x in cands:
            noise = start.with_numbers(x)
            for basis in ("Z", "X"):
                fresh = copy.deepcopy(EXP[basis].bare())
                for exact in (True, False):
                    self.assertEqual(
                        raw(lower(EXP[basis].bare().noise(noise), exact=exact)),
                        raw(lower(fresh.noise(noise), exact=exact)),
                    )

    def test_coupling_rows_keep_their_own_width(self):
        """A compile keeps each block's coupling rows at that block's own number of chains: under Turn's pair events on a d = 2 surface memory (a few sites follow 100 chains, thousands follow one) a refit holds under 8 MB more, where rows padded to the widest held 20 to 30 MB (and a colour memory 9 GB), both bases."""
        import tracemalloc

        from qliff.codes import surface
        from qliff.noise import Turn

        def turn(z):
            return Turn(np.array([0.03, -0.02, z]), "XYZ", pair=(0.04, 0.01, -0.02, 0.03))

        def check(basis):
            c = surface(2).memory(2, basis=basis)
            c.noise(turn(0.04)).program()
            tracemalloc.start()
            try:
                c.noise(turn(0.05)).program()
                held = tracemalloc.get_traced_memory()[0]
            finally:
                tracemalloc.stop()
            self.assertLess(held, 8 << 20)

        self.both(check)

    def test_f32_steps_down_as_one_ulp_at_a_time(self):
        """A table whose f32 weights would sum past 1 comes out with the bits of stepping every weight down an ulp at a time until it does not (a bisection on the steps, not 10^5 passes over the table), -0.0, zeros and tables of negative weights as they were."""
        from qliff._lower import _f32

        def slow(w):
            v = np.asarray(w, dtype=np.float32)
            over = (w >= 0).all(axis=1) & (v.astype(np.float64).sum(axis=1) > 1.0)
            while over.any():
                v[over] = np.nextafter(v[over], np.float32(0))
                over &= v.astype(np.float64).sum(axis=1) > 1.0
            return v

        rng = np.random.default_rng(0)
        for trial in range(200):
            w = rng.random((int(rng.integers(1, 30)), int(rng.integers(1, 5))))
            w = (
                w
                / w.sum(axis=1, keepdims=True)
                * (1.0 + rng.choice([0.0, 1e-9, 1e-7, 1e-6, 1e-5, -1e-7], size=(len(w), 1)))
            )
            w[rng.random(w.shape) < 0.1], w[rng.random(w.shape) < 0.05] = 0.0, -0.0
            if trial % 7 == 0:
                w[0] = -w[0]
            self.assertEqual(_f32(w).tobytes(), slow(w).tobytes(), trial)
        self.assertLessEqual(float(_f32(np.full((4, 3), 0.4)).astype(np.float64).sum(axis=1).max()), 1.0)
