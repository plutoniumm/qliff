"""The detector error model: the backward sweep against a forward oracle and stim, pricing, state-dependent prices, graphlike, text, gauges, flip circuits and model shapes."""

import warnings

import numpy as np

import qliff.dem
from qliff import Circuit, _abi, _core
from qliff.codes import hex_color, kagome, repetition, surface, toric, triangular
from qliff.decoders import mwpm
from qliff.dem import Dem, _random_parities
from qliff.errors import Unsupported
from qliff.noise import Dephase, Depolarize, Pauli, Readout, Reset
from qliff.noise.channel import blind_axis, channel_arg, make_channel

from .._demcodes import first_order, stim_dem, window
from ..harness import BASES, Case, needs, f32, swap_xz, zoo


def of(program) -> Dem:
    return Dem._from_core(_core.DemStructure(program).dem(program))


def model(dem) -> dict:
    return {(d, o): p for p, d, o in dem.mechanisms if p > 0}


def ghz() -> Circuit:
    c = Circuit(4).H(0).CX(0, 1).CX(1, 2).CX(2, 3).tick().M(0, 1, 2, 3)

    return c.detector(0, 1).detector(1, 2).detector(2, 3)


def feed_forward() -> Circuit:
    c = Circuit(3).H(0).CX(0, 1).tick().M(0).X(1, when=-1).tick().CX(1, 2).M(1, 2)

    return c.detector(-2).detector(-1).observable(0, -1)


def cases(noise) -> dict:
    out = {}
    for name, exp in (
        ("repetition", repetition(5).memory(3)),
        ("surface", surface(3).memory(2)),
    ):
        for basis in BASES:
            out[f"{name} {basis}"] = exp[basis].noise(noise).program()
    for name, c in (("ghz", ghz()), ("feed-forward", feed_forward())):
        p = c.noise(noise).program()
        out[f"{name} Z"], out[f"{name} X"] = p, swap_xz(p)

    return out


def oracle(program) -> dict:
    """
    {(detectors, observables): p} by brute force: every branch of every site and every
    readout flip pushed forward to the end alone, records parity-checked, then priced by
    the rule (within a site add, across sites p + q - 2pq). Symmetric readouts only.
    """
    a = {k: bytes(v) for k, v in program.arrays().items()}
    u4 = lambda k, w=None: _abi.from_bytes(a[k], "u4", (-1,) if w is None else (-1, w))  # noqa: E731
    ops = u4("ops", 4).tolist()
    tptr, bptr, bops, twirls = (
        u4("table_ptr"),
        u4("branch_ptr"),
        u4("branch_ops", 2).tolist(),
        u4("twirl"),
    )
    bw = _abi.from_bytes(a["branch_w"], "f4").astype(np.float64)
    readouts = _abi.from_bytes(a["readouts"], "f4", (-1, 2)).astype(np.float64)
    mult = _abi.from_bytes(program.mean_multipliers(), "f8")
    groups = []
    for ptr, rec in (("det_ptr", "det_rec"), ("obs_ptr", "obs_rec")):
        p, r = u4(ptr), u4(rec).tolist()
        groups.append([r[p[i] : p[i + 1]] for i in range(len(p) - 1)])
    n = program.n_qubits

    def push(start, x, z, flips, r):
        for kc, qa, qb, c in ops[start:]:
            kind, code = kc & 0xFF, kc >> 8
            if kind == 0 and c:
                if c - 1 in flips:
                    x[qa] ^= code != 5
                    z[qa] ^= code != 3
            elif kind == 0 and code == 0:
                x[qa], z[qa] = z[qa], x[qa]
            elif kind == 0 and code in (1, 2):
                z[qa] ^= x[qa]
            elif kind == 0 and code == 6:
                x[qb] ^= x[qa]
                z[qa] ^= z[qb]
            elif kind == 0 and code == 7:
                z[qa] ^= x[qb]
                z[qb] ^= x[qa]
            elif kind == 0 and code == 8:
                x[qa], x[qb], z[qa], z[qb] = x[qb], x[qa], z[qb], z[qa]
            elif kind == 1:
                if code != 2:
                    if x[qa]:
                        flips.add(r)
                    r += 1
                if code != 0:
                    x[qa] = z[qa] = 0

        return tuple(tuple(i for i, recs in enumerate(g) if sum(q in flips for q in recs) % 2) for g in groups)

    out: dict = {}

    def add(key, w):
        q = out.get(key, 0.0)
        out[key] = q + w - 2.0 * q * w

    site, r = 0, 0
    for i, (kc, qa, qb, c) in enumerate(ops):
        kind, code = kc & 0xFF, kc >> 8
        if kind == 2:
            t = int(twirls[c]) if len(twirls) else c
            local: dict = {}
            for b in range(tptr[t], tptr[t + 1]):
                x, z = [0] * n, [0] * n
                for opc, slot in bops[bptr[b] : bptr[b + 1]]:
                    q = qa if slot == 0 else qb
                    x[q] ^= opc != 5
                    z[q] ^= opc != 3
                key = push(i + 1, x, z, set(), r)
                if key != ((), ()):
                    local[key] = local.get(key, 0.0) + bw[b]
            for key, w in local.items():
                add(key, w * mult[site])
            site += 1
        elif kind == 1 and code != 2:
            if qb:
                p01, p10 = readouts[qb - 1]
                assert p01 == p10, "the oracle prices symmetric readouts only"
                key = push(i + 1, [0] * n, [0] * n, {r}, r + 1)
                if key != ((), ()):
                    add(key, p01)
            r += 1

    return {k: p for k, p in out.items() if p > 0}


def stim_model(dem) -> dict:
    out: dict = {}
    for inst in dem.flattened():
        if inst.type != "error":
            continue
        dets, obs = set(), set()
        for t in inst.targets_copy():
            if t.is_relative_detector_id():
                dets ^= {t.val}
            elif t.is_logical_observable_id():
                obs ^= {t.val}
        key, p = (tuple(sorted(dets)), tuple(sorted(obs))), inst.args_copy()[0]
        q = out.get(key, 0.0)
        out[key] = q + p - 2.0 * q * p

    return {k: p for k, p in out.items() if p > 0}


def stim_edges(dem) -> set:
    out = set()
    for inst in dem.flattened():
        if inst.type != "error" or inst.args_copy()[0] <= 0:
            continue
        part: tuple = ([], [])
        for t in [*inst.targets_copy(), None]:
            if t is None or t.is_separator():
                if len(part[0]) <= 2:
                    out.add((tuple(sorted(part[0])), tuple(sorted(part[1]))))
                part = ([], [])
            elif t.is_relative_detector_id():
                part[0].append(t.val)
            elif t.is_logical_observable_id():
                part[1].append(t.val)

    return out


def zoo_programs(noise) -> dict:
    out = {}
    for name, exp in zoo(noise).items():
        for basis in BASES if isinstance(exp, dict) else ("",):
            out[f"{name} {basis}"] = (exp[basis] if basis else exp).program()

    return out


def hidden(basis: str, kind: str) -> Circuit:
    z = basis == "Z"
    c = Circuit(2) if z else Circuit(2).H(0, 1)
    c.append("X_ERROR" if z else "Z_ERROR", [0], 0.1)
    c.CX(0, 1) if z else c.CX(1, 0)
    read = c.M if z else c.MX
    read(1)
    if kind == "decay":
        read(0)
        read(0)

        return c.detector(-3).detector(-3, -2).detector(-2, -1)
    c.R(0) if z else c.H(0).R(0).H(0)
    read(0)

    return c.detector(-2).detector(-1)


def seen(code) -> dict:
    return {
        b: Pauli(**{letter: 0.02}).after("2q").on(*range(code.num_qubits)) for b, letter in (("Z", "x"), ("X", "z"))
    }


def flip_circuit(basis, p):
    c = Circuit(1)
    if basis == "Z":
        c.M(0).append("X_ERROR", [0], p).M(0)
    else:
        c.H(0).MX(0).append("Z_ERROR", [0], p).MX(0)
    c.detector(-1, -2)
    c.observable(0, -1)

    return c


def repetition_round(basis, p):
    c = Circuit(5)
    if basis == "Z":
        c.append("X_ERROR", [1], p).append("CX", [0, 3, 1, 3, 1, 4, 2, 4])
    else:
        c.H(0, 1, 2).append("Z_ERROR", [1], p).H(3, 4).append("CX", [3, 0, 3, 1, 4, 1, 4, 2]).H(3, 4)
    c.append("MR", [3, 4])
    c.detector(-2).detector(-1)

    return c


class DemTests(Case):
    def assertModel(self, got: dict, want: dict, rtol: float = 0.0, atol: float = 1e-12, msg=""):
        self.assertEqual(sorted(got), sorted(want), f"{msg}: the mechanisms differ")
        bad = [k for k in want if abs(got[k] - want[k]) > atol + rtol * want[k]]
        self.assertEqual(bad, [], f"{msg}: probabilities differ at {bad[:3]}")

    def test_matches_forward_oracle(self):
        """The one backward sweep equals a forward push of every branch and readout flip, priced by the rule, on codes in both bases, a GHZ and feed-forward."""
        for name, program in cases(Depolarize(0.01) + Readout(0.02)).items():
            with self.subTest(case=name):
                self.assertModel(model(of(program)), oracle(program), msg=name)

    def test_one_coin(self):
        """A program and its X <-> Z conjugate have one model, mechanism for mechanism."""
        for name, program in cases(Depolarize(0.01) + Readout(0.02)).items():
            with self.subTest(case=name):
                a, b = of(program), of(swap_xz(program))
                self.assertEqual(a.mechanisms, b.mechanisms, name)

    @needs("stim")
    def test_matches_stim_one_branch_noise(self):
        """With one branch per site the model equals stim's to 1e-12 on every zoo circuit and on feed-forward (a record that conditions a Pauli flips what that Pauli flips), both bases."""
        noise = Dephase(0.01) + Pauli(x=0.02).idle() + Pauli(x=0.005).at("measure")
        ff = feed_forward().noise(noise).program()
        for name, program in {
            **zoo_programs(noise),
            "feed-forward Z": ff,
            "feed-forward X": swap_xz(ff),
        }.items():
            with self.subTest(case=name):
                self.assertModel(model(of(program)), stim_model(stim_dem(program)), msg=name)

    @needs("stim")
    def test_matches_stim_depolarizing(self):
        """Under depolarizing noise the mechanisms equal stim's; p agrees to O(p) (stim makes the disjoint branches independent, qliff adds them)."""
        for name, program in zoo_programs(Depolarize(1e-3)).items():
            with self.subTest(case=name):
                self.assertModel(
                    model(of(program)),
                    stim_model(stim_dem(program)),
                    rtol=1e-2,
                    msg=name,
                )

    @needs("stim")
    def test_graphlike_matches_stim_decomposition(self):
        """`graphlike()` of a surface code has the edges of stim's decompose_errors=True and drops nothing, both bases."""
        exp = surface(3).memory(3)
        for basis in BASES:
            with self.subTest(basis=basis):
                c = exp[basis].noise(Depolarize(1e-3))
                with warnings.catch_warnings():
                    warnings.simplefilter("error", UserWarning)
                    g = c.dem().graphlike()
                ours = {(tuple(g.dets(m).tolist()), tuple(g.obss(m).tolist())) for m in range(len(g)) if g.p[m] > 0}
                theirs = stim_edges(
                    stim_dem(
                        c.program(),
                        decompose_errors=True,
                        ignore_decomposition_failures=True,
                    )
                )
                self.assertEqual(ours, theirs)
                self.assertTrue(g.is_graphlike())

    def test_graphlike_of_a_map_at_other_rates(self):
        """A map at other rates (`with_p`, as a fit returns it) splits as the circuit's own map does, each part at its parent's new p, both bases."""
        exp = surface(3).memory(2)
        for basis in BASES:
            with self.subTest(basis=basis):
                d = exp[basis].noise(Depolarize(1e-3)).dem()
                a, b = d.graphlike(), d.with_p(2.0 * d.p).graphlike()
                for f in ("origin", "det_ptr", "det", "obs_ptr", "obs"):
                    self.assertTrue(np.array_equal(getattr(a, f), getattr(b, f)), f)
                self.assertTrue(np.array_equal(b.p, 2.0 * a.p))

    def test_graphlike_parts_rebuild_the_parent(self):
        """Each parent's parts XOR to it and carry its p; origin is ascending; both bases."""
        exp = surface(3).memory(2)
        for basis in BASES:
            with self.subTest(basis=basis):
                d = exp[basis].noise(Depolarize(1e-3)).dem()
                g = d.graphlike()
                self.assertTrue(np.all(np.diff(g.origin.astype(np.int64)) >= 0))
                for m in np.unique(g.origin).tolist():
                    rows = np.flatnonzero(g.origin == m)
                    dets = np.bitwise_xor.reduce([np.isin(np.arange(d.num_detectors), g.dets(k)) for k in rows])
                    self.assertEqual(np.flatnonzero(dets).tolist(), d.dets(m).tolist())
                    self.assertTrue(np.all(g.p[rows] == d.p[m]))

    def test_reprice_equals_fresh_build(self):
        """A structure built at one rate and priced at another equals a cold build there, `dem()` re-prices from the cache, and the two models line up index for index, both bases."""
        exp = surface(3).memory(2)
        told = Depolarize(1e-3) + Dephase(2e-3) + Readout(0.01)
        for basis in BASES:
            with self.subTest(basis=basis):
                a, b = (
                    exp[basis].noise(told).program(),
                    exp[basis].noise(told.vary(0.5, seed=1)).program(),
                )
                self.assertEqual(_core.dem_key(a), _core.dem_key(b))
                cold = of(b)
                warm = Dem._from_core(_core.DemStructure(a).dem(b))
                self.assertTrue(np.array_equal(cold.p, warm.p))
                self.assertFalse(np.array_equal(cold.p, of(a).p))
                qliff.dem._STRUCTURES.clear()
                exp[basis].noise(told).dem()
                again = exp[basis].noise(told.vary(0.5, seed=1)).dem()
                self.assertEqual(len(qliff.dem._STRUCTURES), 1)
                self.assertTrue(np.array_equal(again.p, cold.p))
                first = exp[basis].noise(told).dem()
                for f in ("det_ptr", "det", "obs_ptr", "obs"):
                    self.assertTrue(np.array_equal(getattr(first, f), getattr(again, f)), f)

    def test_mean_multipliers_enter_the_price(self):
        """A site on a chain that sits at x1 or x3 with equal odds is priced at twice its weight, both bases."""
        ops = [
            [0, 0, _abi.NONE, 0],
            [6 << 8, 0, 1, 0],
            [3, 0, 1, 0],
            [2, 0, _abi.NONE, 0],
            [1, 0, 0, 0],
            [1, 1, 0, 0],
        ]
        arrays = dict(
            ops=(ops, "u4"), table_ptr=([0, 1], "u4"), branch_w=([0.1], "f4"), branch_ptr=([0, 1], "u4"),
            branch_ops=([[3, 0]], "u4"), det_ptr=([0, 2], "u4"), det_rec=([0, 1], "u4"), chain_spec=([0], "u4"),
            spec_ptr=([0, 2], "u4"), spec_level=([1.0, 3.0], "f8"), spec_init=([1.0, 0.0], "f8"),
            mat_ptr=([0, 4], "u4"), mats=([0.5, 0.5, 0.0, 1.0], "f8"), site_mod=([1], "u4"),
            mod_ptr=([0, 1], "u4"), mod_chain=([0], "u4"), mod_gain=([1.0], "f8"),
        )  # fmt: skip
        program = _core.Program(2, {k: _abi.to_bytes(v, t) for k, (v, t) in arrays.items()})
        for basis, p in (("Z", program), ("X", swap_xz(program))):
            with self.subTest(basis=basis):
                self.assertEqual(of(p).mechanisms, [(2 * f32(0.1), (0,), ())])  # the weight as stored, f32

    def test_asymmetric_readout_follows_the_noiseless_outcome(self):
        """A readout flip costs P(0 | 1) on a record that is always 1 and the mean on a coin, both bases."""
        for basis in BASES:
            with self.subTest(basis=basis):
                c = Circuit(2).X(0).M(0).H(1).M(1).M(1) if basis == "Z" else Circuit(2).H(0).Z(0).MX(0).MX(1).MX(1)
                c.detector(-3).detector(-2, -1)
                d = c.noise(Readout(0.01, 0.03)).dem()
                self.assertEqual([m[1:] for m in d.mechanisms], [((0,), ()), ((1,), ())])
                m = 0.5 * (f32(0.01) + f32(0.03))
                self.assertTrue(np.allclose(d.p, [f32(0.03), m + m - 2.0 * m * m], rtol=0, atol=1e-15))

    def test_refuses_a_conditioned_clifford(self):
        """A Clifford conditioned on a record makes errors nonlinear: Unsupported, for an H and an S, both bases."""
        for basis in BASES:
            for gate in ("H", "S"):
                with self.subTest(basis=basis, gate=gate):
                    c = Circuit(2).M(0) if basis == "Z" else Circuit(2).H(0).MX(0).H(1)
                    getattr(c, gate)(1, when=-1)
                    (c.M if basis == "Z" else c.MX)(1)
                    c.detector(-1)
                    with self.assertRaises(Unsupported):
                        c.noise(Depolarize(0.01)).dem()

    def test_text_round_trip(self):
        """`from_text(text())` is the model again, decomposed or not, both bases."""
        exp = surface(3).memory(2)
        for basis in BASES:
            with self.subTest(basis=basis):
                d = exp[basis].noise(Depolarize(1e-3) + Readout(0.01)).dem()
                for m in (d, d.graphlike()):
                    back = Dem.from_text(m.text())
                    self.assertEqual(back.mechanisms, d.mechanisms)
                    self.assertEqual(
                        (back.num_detectors, back.num_observables),
                        (d.num_detectors, d.num_observables),
                    )

    def test_text_reads_stim_lines(self):
        """`from_text` joins ^ parts, combines repeats, counts declared detectors and refuses loops."""
        d = Dem.from_text(
            "error(0.1) D0 D1\nerror(0.2) D1 L0  # a comment\nerror(0.05) D0 ^ D0 D2\n"
            "error[tag](0.1) D1 D0\ndetector(1, 2, 0) D3\n"
        )
        self.assertEqual(
            d.mechanisms,
            [
                (0.1 + 0.1 - 2.0 * 0.1 * 0.1, (0, 1), ()),
                (0.2, (1,), (0,)),
                (0.05, (2,), ()),
            ],
        )
        self.assertEqual((d.num_detectors, d.num_observables), (4, 1))
        for bad in (
            "repeat 2 {\nerror(0.1) D0\n}",
            "shift_detectors 1",
            "error(0.1) Q0",
            "error D0",
        ):
            with self.subTest(text=bad), self.assertRaises(ValueError):
                Dem.from_text(bad)

    @needs("stim")
    def test_text_reads_a_stim_model(self):
        """A model stim wrote reads back as stim's own API sees it once flattened, and is refused with its loops, both bases."""
        import stim

        for basis in BASES:
            with self.subTest(basis=basis):
                c = stim.Circuit.generated(
                    f"surface_code:rotated_memory_{basis.lower()}",
                    distance=3,
                    rounds=3,
                    after_clifford_depolarization=1e-3,
                )
                dem = c.detector_error_model(decompose_errors=True)
                with self.assertRaises(ValueError):
                    Dem.from_text(str(dem))
                d = Dem.from_text(str(dem.flattened()))
                self.assertModel(model(d), stim_model(dem), rtol=1e-6, atol=0.0, msg=basis)
                self.assertEqual(d.num_detectors, dem.num_detectors)

    def test_gauge_detectors(self):
        """The noiseless runs and the sweep find the parity a coin decides, and `dem()` names it (dem.gauge) and leaves it out of every mechanism, both bases."""
        for basis in BASES:
            with self.subTest(basis=basis):
                c = Circuit(2).M(0).H(1).M(1) if basis == "Z" else Circuit(2).H(0).MX(0).MX(1)
                c.detector(-2).detector(-1)
                self.assertEqual(_random_parities(c, c.detectors), [1])
                self.assertEqual(
                    _core.DemStructure(c.program()).gauge(),
                    [1],
                    "the sweep finds it too, exactly",
                )
                with warnings.catch_warnings(record=True):
                    warnings.simplefilter("always")
                    d = c.noise(Depolarize(0.01)).dem()
                self.assertEqual(d.gauge.tolist(), [1])
                self.assertNotIn(1, d.det.tolist(), "the coin is in no mechanism")


class State(Case):
    def test_a_hidden_cause_takes_the_earlier_faults_price(self):
        """A decay after a read and an uneven reset, on a qubit the noiseless circuit leaves in |0> and an earlier flip at p puts in |1>, cost exactly p times the decay and the reset's mean over the two states, both bases."""
        p = f32(0.1)
        rows = (
            ("decay", Readout(0.0, decay=0.2), 2, p * f32(0.2)),
            ("reset", Reset(0.01, 0.3), 1, (1 - p) * f32(0.01) + p * f32(0.3)),
        )
        for basis in BASES:
            for kind, piece, det, want in rows:
                with self.subTest(basis=basis, kind=kind):
                    got = hidden(basis, kind).noise(piece).dem().mechanisms
                    self.assertEqual([m[1:] for m in got], [((0,), ()), ((det,), ())])
                    np.testing.assert_allclose([m[0] for m in got], [p, want], rtol=1e-12, atol=0)

    def test_no_state_no_change(self):
        """Noise whose prices ask no state (Pauli tables, an even readout) is priced as before, both bases: nothing is held (no pair, every share 0), and `terms` held at that is `terms`."""
        exp = surface(3).memory(3)

        def check(basis):
            circuit = exp[basis].noise(Depolarize(0.004) + Readout(0.02))
            s, program = circuit.dem()._structure, circuit.program()
            kept = _abi.from_bytes(s.shares(program), "f8")
            self.assertFalse(kept.any())
            plain, held = s.terms(program), s.terms(program, _abi.to_bytes(kept, "f8"))
            self.assertEqual(plain, held)
            self.assertTrue(plain[3], "the law is the program's own")
            np.testing.assert_allclose(first_order(circuit), circuit.dem().p, rtol=1e-12, atol=1e-15)

        self.both(check)

    def test_held_shares_make_a_cause_its_own_sites(self):
        """What a fit rests on, both bases: held at the shares of a start, two numbers that share no site move no cause in common (a decay of one ancilla and the gate error), where at the shares the rates make every decay behind a gate moves with the gate error; and held at its own shares a noise is priced as it is."""
        exp, noise = window()
        n = exp["Z"].num_qubits

        def check(basis):
            circuit = exp[basis]
            s = circuit.noise(noise).dem()._structure

            def causes(piece, held=None):
                return _abi.from_bytes(s.terms(circuit.noise(piece).program(), held)[1], "f8")

            start = circuit.noise(noise).program()
            held = s.shares(start)
            np.testing.assert_allclose(causes(noise, held), causes(noise), rtol=0, atol=1e-15)
            more_gate = Depolarize(0.004) + Readout(0.01, 0.02, decay=np.full(n, 0.03))
            decay = np.full(n, 0.03)
            decay[n - 1] = 0.06
            more_decay = Depolarize(0.002) + Readout(0.01, 0.02, decay=decay)
            base = causes(noise, held)
            gate, one = (
                causes(more_gate, held) != base,
                causes(more_decay, held) != base,
            )
            self.assertTrue(gate.any() and one.any())
            self.assertFalse((gate & one).any(), "held: no cause moves with both numbers")
            free_gate, free_one = causes(more_gate) != causes(noise), causes(more_decay) != causes(noise)
            self.assertTrue(
                (free_gate & free_one).any(),
                "not held: the decay's price follows the gate error",
            )

        self.both(check)


class Shapes(Case):
    def test_flip_circuit(self):
        """One fault between two readings of a qubit is one mechanism, detector 0 and observable 0 at p, which check_matrix returns as aligned arrays. Sampled, the detector and the observable are (shots, 1) and fire together, never at p = 0 and always at p = 1, both bases."""

        def run(basis):
            dem = flip_circuit(basis, 0.1).dem()
            self.assertEqual([(dets, obs) for _p, dets, obs in dem.mechanisms], [((0,), (0,))])
            h, priors, obs_mat = dem.check_matrix()
            self.assertEqual((h.tolist(), obs_mat.tolist()), ([[1]], [[1]]))
            self.assertLess(abs(priors[0] - f32(0.1)), 1e-9)
            for p in (0.0, 0.2, 1.0):
                s = flip_circuit(basis, p).sample(1000, seed=2)
                self.assertEqual(
                    (s.detectors.shape, s.observables.shape),
                    ((1000, 1), (1000, 1)),
                    f"p={p}",
                )
                np.testing.assert_array_equal(s.detectors, s.observables)
                if p in (0.0, 1.0):
                    self.assertEqual(float(s.detectors.mean()), p)

        self.both(run)

    def test_multi_branch_channel_sums(self):
        """A channel's branches are exclusive, so two that flip the same detector add: DEPOLARIZE1's X and Y both flip a Z reading (Z and Y a X reading), so the mechanism is exactly 2p/3; X and Z."""

        def run(basis):
            for p in (0.01, 0.1, 0.6):
                c = Circuit(1)
                if basis == "X":
                    c.H(0)
                c.append("DEPOLARIZE1", [0], p)
                c.MX(0) if basis == "X" else c.M(0)
                c.detector(-1)
                mechs = c.dem().mechanisms
                self.assertEqual(len(mechs), 1, f"p={p}")
                self.assertLess(abs(mechs[0][0] - 2.0 * f32(p / 3.0)), 1e-12, f"p={p}")

        self.both(run)

    def test_graphlike_edge_two_detectors(self):
        """A fault on a data qubit that two checks share is one mechanism over both detectors, and the graphlike model keeps it as the edge (0, 1); X and Z."""

        def run(basis):
            dem = repetition_round(basis, 0.05).dem()
            self.assertEqual([(dets, p) for p, dets, _o in dem.mechanisms], [((0, 1), f32(0.05))])
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                edges = [dets for _p, dets, _o in dem.graphlike().mechanisms]
            self.assertEqual(edges, [(0, 1)])

        self.both(run)

    def test_graphlike_by_family(self):
        """Single-fault noise is graphlike on the repetition and surface codes, and Pauli noise of the letter a memory sees is graphlike on every family but the hex colour code. Two-qubit depolarising makes hyperedges on the surface, unrotated and toric codes, which mwpm decodes through the graphlike split. Every model spans the circuit's detectors, both bases."""
        dep = dict.fromkeys(BASES, Depolarize(0.06))
        cases = [
            ("repetition", repetition(5), dep, True),
            (
                "surface",
                surface(3),
                dict.fromkeys(BASES, Pauli(x=0.01, y=0.02, z=0.03)),
                True,
            ),
            ("surface 2q", surface(3), dep, False),
            ("unrotated 2q", surface(3, rotated=False), dep, False),
            ("toric 2q", toric(3), dep, False),
        ]
        for name, code, graphlike in (
            ("repetition", repetition(3), True), ("surface", surface(3), True), ("unrotated", surface(3, rotated=False), True),
            ("toric", toric(3), True), ("hex_color", hex_color(3), False), ("triangular", triangular(3), True),
            ("kagome", kagome(3), True),
        ):  # fmt: skip
            cases.append((f"{name} seen letter", code, seen(code), graphlike))
        for name, code, noise, graphlike in cases:
            exp = code.memory(3)
            for basis in BASES:
                with self.subTest(code=name, basis=basis):
                    c = exp[basis].noise(noise[basis])
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore")
                        dem = c.dem()
                        self.assertTrue(dem.graphlike().is_graphlike())
                    self.assertGreater(len(dem), 0)
                    self.assertEqual(dem.is_graphlike(), graphlike)
                    self.assertEqual(dem.num_detectors, len(c.detectors))
                    if name.endswith("2q"):
                        res = mwpm(c.sample(50, seed=1))
                        self.assertEqual(res.predictions.shape, (50, len(c.observables)))

    def test_channel_arg_shapes(self):
        """channel_arg leaves a bare scalar alone on every channel (the factory splits it), and a {label: rate} dict builds the channel with exactly those rates."""
        for ch in ("PAULI_CHANNEL_1", "DEPOLARIZE1", "DEPOLARIZE2", "X_ERROR"):
            self.assertEqual(channel_arg(ch, 0.06), 0.06, ch)
        arg = channel_arg("DEPOLARIZE1", {"Z": 0.05})
        self.assertEqual(make_channel("DEPOLARIZE1", arg).rates, dict(X=0.0, Y=0.0, Z=0.05))

    def test_blind_axis_table(self):
        """blind_axis names the basis a channel is invisible in from its live branches: Z_ERROR and pz-only PAULI_CHANNEL_1 are Z-blind, RZ / RX keep their axis, mixed and zero-rate channels are blind to nothing."""
        table = {
            ("Z_ERROR", 0.01): "Z",
            ("X_ERROR", 0.01): "X",
            ("RZ", 0.3): "Z",
            ("RX", 0.3): "X",
            ("PAULI_CHANNEL_1", (0.0, 0.0, 0.01)): "Z",
            ("PAULI_CHANNEL_1", (0.01, 0.0, 0.0)): "X",
            ("PAULI_CHANNEL_1", (0.0, 0.01, 0.0)): None,
            ("DEPOLARIZE1", 0.01): None,
            ("DEPOLARIZE2", 0.01): None,
            ("AMPLITUDE_DAMP", 0.1): None,
            ("Z_ERROR", 0.0): None,
            ("RZ", 0.0): None,
        }
        for key, want in table.items():
            with self.subTest(channel=key):
                self.assertEqual(blind_axis(*key), want)


if __name__ == "__main__":
    import sys

    from ..harness import main

    sys.exit(main())
