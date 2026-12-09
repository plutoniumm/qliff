"""Fault analysis (qliff.forensics.faults): the fault distance against stim and a full MILP, the malignant sets against brute force, leaks as faults, and witnesses named in circuit words, in both bases."""

import multiprocessing
import time
import warnings

import numpy as np

from qliff import Circuit, Shots, _abi
from qliff.codes import from_stabilisers, repetition, surface
from qliff.codes.base import Code
from qliff.decoders import mld, mwpm
from qliff.dem import Dem
from qliff.forensics.faults import budget, distance, explain, leaks, malignant
from qliff.forensics.faults.distance import _milp
from qliff.noise import Depolarize, Leakage, Readout

from ..harness import BASES, Case, needs, slow

warnings.filterwarnings("ignore", category=RuntimeWarning, module="qliff.noise.pauli")
NOISE = Depolarize(1e-3) + Readout(1e-3)


def uniform(p):
    """Every gate, reset, idle step and readout at the one rate p."""
    return Depolarize(p) + Depolarize(p).at("reset") + Depolarize(p).idle() + Readout(p)


def hooked(d: int) -> Code:
    """The rotated surface code with the corner order of both kinds swapped (NW, NE, SW, SE <-> NW, SW, NE, SE): its hooks run along the logical."""
    c = surface(d)
    slots = [[{1: 2, 2: 1}.get(s, s) for s in row] for row in c.slots]

    return Code(
        c.num_qubits,
        c.checks,
        logical_x=[[(q, "X") for q in range(d)]],
        logical_z=[[(q * d, "Z") for q in range(d)]],
        slots=slots,
    )


def bell(basis: str, check: bool = True, same: bool = False) -> Circuit:
    """A Bell pair: its ZZ (basis Z) or XX (X) parity checked through qubit 2 as the detector, the data read in the other basis, that parity the observable. `same`: read the checked parity, which is then detector and observable both."""
    c = Circuit(3).R(0, 1, 2).H(0).CX(0, 1).tick()
    if basis == "X":
        c.H(2).CX(2, 0).CX(2, 1).H(2)
    else:
        c.CX(0, 2).CX(1, 2)
    c.M(2).tick()
    if (basis == "Z") != same:
        c.H(0, 1)
    c.M(0, 1)
    if check:
        c.detector(-3)
    if same:
        c.detector(-2, -1)

    return c.observable(0, -2, -1)


def unread(basis):
    """A Bell pair read in `basis`: an observable and no detector."""
    c = Circuit(2).H(0).CX(0, 1)
    c = c.H(0, 1) if basis == "X" else c

    return c.tick().M(0, 1).observable(0, -1, -2)


def ghz(basis):
    """A three-qubit GHZ state with one parity check on an extra qubit, read in `basis`."""
    c = Circuit(4).H(0).CX(0, 1).CX(1, 2)
    c = c.H(0, 1, 2).H(3).CX(3, 0).CX(3, 1).H(3) if basis == "X" else c.CX(0, 3).CX(1, 3)
    c = c.tick().M(3)
    c = c.H(0, 1, 2) if basis == "X" else c

    return c.tick().M(0, 1, 2).detector(-4).detector(-4, -3, -2).observable(0, -2, -1)


def flips_nothing(dem, mechs) -> tuple:
    det = np.bitwise_xor.reduce([np.isin(np.arange(dem.num_detectors), dem.dets(m)) for m in mechs])
    obs = np.bitwise_xor.reduce([np.isin(np.arange(dem.num_observables), dem.obss(m)) for m in mechs])

    return det.any(), obs.any()


def wrong(c, syn, obs) -> np.ndarray:
    raw = {
        "records": b"",
        "weights": b"",
        "detectors": _abi.pack(syn).tobytes(),
        "observables": _abi.pack(obs).tobytes(),
    }

    return mwpm(Shots._from_raw(c, raw, len(syn))).wrong


def brute(c) -> tuple:
    """Every single fault and every pair of faults decoded one by one: the singles mwpm gets wrong, and the pairs it gets wrong that hold none of them."""
    h, p, obs = c.dem().check_matrix()
    live = np.flatnonzero(p > 0)
    H, L = h.T[live].astype(np.uint8), obs.T[live].astype(np.uint8)
    one = wrong(c, H, L)
    i, j = np.triu_indices(len(live), 1)
    i, j = i[~(one[i] | one[j])], j[~(one[i] | one[j])]
    two = wrong(c, H[i] ^ H[j], L[i] ^ L[j])

    return {(m,) for m in live[one]}, {(a, b) for a, b in zip(live[i[two]], live[j[two]])}


class Distance(Case):
    def test_known(self):
        """A repetition memory has d against bit flips and 1 against phase flips, a surface memory d (by whole faults and on the matching graph), and the hook order 2 at d = 3 and 3 at d = 5. A Both gives a Both."""
        cases = [(repetition(d).memory(d), {"X": 1, "Z": d}, False) for d in (3, 5)]
        cases += [(surface(d).memory(d), {"X": d, "Z": d}, True) for d in (3, 5, 7)]
        cases += [(hooked(d).memory(d), {"X": w, "Z": w}, False) for d, w in ((3, 2), (5, 3))]
        for i, (exp, want, graph) in enumerate(cases):
            for basis in BASES:
                with self.subTest(case=i, basis=basis):
                    c = exp[basis].noise(NOISE)
                    self.assertEqual(distance(c).weight, want[basis])
                    if graph:
                        self.assertEqual(distance(c, method="graph").weight, want[basis])
        got = distance(surface(3).memory(3).noise(NOISE))
        self.assertEqual({b: r.weight for b, r in got.items()}, {"X": 3, "Z": 3})

    def test_witness(self):
        """The returned faults flip no detector and an observable, and each is named by row, gate, qubits, tick and layer."""
        for c in (surface(5).memory(5), hooked(3).memory(3)):
            for basis in BASES:
                with self.subTest(basis=basis):
                    noisy = c[basis].noise(NOISE)
                    got = distance(noisy)
                    self.assertEqual(flips_nothing(noisy.dem(), got.mechanisms), (False, True))
                    for m, faults in zip(got.mechanisms, got.faults):
                        self.assertTrue(faults)
                        self.assertEqual(faults, explain(noisy, m))
                        for f in faults:
                            name, targets, _arg = noisy.instructions[f["row"]]
                            self.assertEqual(f["gate"], name)
                            self.assertTrue(set(f["qubits"]) <= set(targets), (f, targets))
                            self.assertIsInstance(f["tick"], int)
                            self.assertIsNotNone(f["layer"])
                            self.assertTrue(f["fault"])

    def test_plain(self):
        """A plain Bell pair has one fault the check cannot see (Z on a qubit read in X, or X read in Z), also with no detector. It has none when the detector is the observable, and a circuit with no observable or no noise gives None."""
        for basis in BASES:
            with self.subTest(basis=basis):
                c = bell(basis).noise(NOISE)
                got = distance(c)
                self.assertEqual(got.weight, 1)
                faults = got.faults[0]
                unseen = "Z" if basis == "Z" else "X"
                self.assertTrue(
                    any(unseen in f["fault"] or "Y" in f["fault"] for f in faults),
                    faults,
                )
                self.assertEqual(distance(bell(basis, check=False).noise(NOISE)).weight, 1)
                self.assertIsNone(distance(bell(basis, same=True).noise(NOISE)))
                self.assertIsNone(distance(bell(basis)))
        self.assertIsNone(distance(Circuit(1).R(0).M(0).detector(-1).noise(NOISE)))

    def test_record_flip(self):
        """A readout fault is named as its record, at the measurement that makes it."""
        c = bell("Z", check=False).noise(Readout(0.01))
        got = distance(c)
        self.assertEqual(got.weight, 1)
        f = got.faults[0][0]
        self.assertEqual((f["gate"], f["piece"]), ("M", "readout"))
        self.assertIn("record", f["fault"])

    def test_blocks_match_milp(self):
        """The block bound gives the weight a full MILP over every fault gives, both bases."""
        for i, c in enumerate((surface(3).memory(3), hooked(3).memory(3), repetition(3).memory(3))):
            for basis in BASES:
                with self.subTest(case=i, basis=basis):
                    dem = c[basis].noise(NOISE).dem()
                    self.assertEqual(distance(dem).weight, _milp(dem, np.flatnonzero(dem.p > 0))[0])

    def test_milp_fallback(self):
        """A hyperedge whose pieces stay hyperedges goes to the MILP: D0 D1 D2 L0 with D0 D2 and D1 is 3."""
        dem = Dem.from_text(
            "error(0.1) D0 D1 D2 L0\nerror(0.1) D0 D1\nerror(0.1) D2\nerror(0.1) D0 D2\nerror(0.1) D1\n"
        )
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            got = distance(dem)
        self.assertEqual(got.weight, 3)
        self.assertEqual(flips_nothing(dem, got.mechanisms), (False, True))
        self.assertIsNone(got.faults)

    @needs("stim")
    def test_stim(self):
        """Equal to stim's shortest_graphlike_error (graph) and search_for_undetectable_logical_errors (whole faults) on the same circuits, both bases."""
        from .._stim import to_stim

        exps = [
            repetition(5).memory(5),
            surface(3).memory(3),
            surface(5).memory(5),
            hooked(3).memory(3),
            hooked(5).memory(5),
        ]
        for exp in exps:
            for basis in BASES:
                c = exp[basis].noise(NOISE)
                s = to_stim(c.program())
                with self.subTest(n=c.num_qubits, basis=basis):
                    self.assertEqual(
                        distance(c, method="graph").weight,
                        len(s.shortest_graphlike_error()),
                    )
                    self.assertEqual(distance(c).weight, len(_search(s)))

    @slow
    @needs("stim")
    def test_stim_d7(self):
        """surface(7).memory(7): equal to stim's search (20 s a basis in stim), both bases."""
        from .._stim import to_stim

        for basis in BASES:
            with self.subTest(basis=basis):
                c = surface(7).memory(7)[basis].noise(NOISE)
                self.assertEqual(distance(c).weight, len(_search(to_stim(c.program()))))


def _search(s):
    return s.search_for_undetectable_logical_errors(
        dont_explore_detection_event_sets_with_size_above=4,
        dont_explore_edges_with_degree_above=4,
        dont_explore_edges_increasing_symptom_degree=False,
    )


class Malignant(Case):
    def setUp(self):
        warnings.simplefilter("ignore", RuntimeWarning)  # numpy on Accelerate: spurious matmul flags

    def test_brute_force(self):
        """The sets of one and two faults mwpm gets wrong are those found by decoding every single fault and every pair. Their budget is the sum of their chances' products, and each pair is counted once per member."""
        # (circuit, single faults fool mwpm, fewest pairs that do): surface d = 3 is one-fault tolerant (arXiv
        # 2501.14380) and takes under 10 s; a repetition code has distance 1 against phase flips; the GHZ check catches some
        cases = {
            "surface 3": (
                lambda b: surface(3).memory(3, b),
                {"X": False, "Z": False},
                1001,
            ),
            "repetition 3": (
                lambda b: repetition(3).memory(3, b),
                {"X": True, "Z": False},
                1,
            ),
            "ghz": (ghz, {"X": True, "Z": True}, 0),
        }
        for name, (make, single, pairs) in cases.items():
            for basis in BASES:
                with self.subTest(name, basis=basis):
                    c = make(basis).noise(uniform(1e-3))
                    t = time.perf_counter()
                    got = [malignant(c, mwpm, weight=w) for w in (1, 2)]
                    self.assertLess(time.perf_counter() - t, 10.0)
                    one, two = brute(c)
                    self.assertEqual({tuple(s) for s in got[0].tolist()}, one)
                    self.assertEqual({tuple(s) for s in got[1].tolist()}, two)
                    self.assertEqual(bool(one), single[basis])
                    self.assertLess(len(one), len(c.dem()))
                    self.assertGreaterEqual(len(two), 0 if single[basis] else pairs)
                    p = c.dem().p
                    for sets in got:
                        b = budget(c, sets)
                        self.assertAlmostEqual(b.rate, float(np.prod(p[sets], axis=1).sum()), delta=1e-15)
                        np.testing.assert_array_equal(b.counts, np.bincount(sets.ravel(), minlength=len(p)))

    def test_no_detectors(self):
        """A Bell pair with no detector: the malignant faults are exactly those that flip the observable, no pair is new, and the budget is their chances' sum."""

        def check(basis):
            c = unread(basis).noise(uniform(1e-3))
            dem = c.dem()
            flips = [m for m in range(len(dem)) if len(dem.obss(m)) and dem.p[m] > 0]
            sets = malignant(c, mwpm, weight=1)
            self.assertEqual(sets[:, 0].tolist(), flips)
            self.assertEqual(len(malignant(c, mwpm, weight=2)), 0)
            self.assertAlmostEqual(budget(c, sets).rate, float(dem.p[flips].sum()))

        self.both(check)

    def test_steane_bare_not_fault_tolerant(self):
        """Steane [[7,1,3]] memory with one bare ancilla a check: single faults fool even the exact decoder, each a twin of another with the same detectors and another observable (the flags of arXiv 2501.14380's gadgets are what fixes this)."""
        rows = [(0, 1, 2, 3), (1, 2, 4, 5), (2, 3, 5, 6)]
        steane = from_stabilisers(["".join(P if q in r else "I" for q in range(7)) for P in "XZ" for r in rows])

        def check(basis):
            c = steane.memory(1, basis).noise(uniform(1e-3))
            dem = c.dem()
            sets = malignant(c, mld, weight=1)
            self.assertGreater(len(sets), 0)
            for m in sets[:, 0]:
                twins = [k for k in range(len(dem)) if dem.mechanisms[k][1] == dem.mechanisms[m][1] and k != m]
                self.assertTrue(any(dem.mechanisms[k][2] != dem.mechanisms[m][2] for k in twins))

        self.both(check)

    def test_dem_and_both(self):
        """A Dem gives what its circuit gives; a Both gives a Both, one side per basis."""
        exp = surface(3).memory(3).noise(uniform(1e-3))
        both = malignant(exp, mwpm, weight=2)
        self.assertEqual(set(both), {"X", "Z"})
        self.assertTrue(np.array_equal(both["Z"], malignant(exp["Z"].dem(), mwpm, weight=2)))
        self.assertEqual(budget(exp, both)["X"].rate, budget(exp["X"], both["X"]).rate)


P, RATE, SHOTS = 1e-3, 1e-3, 1_000_000
CODES = {
    "surface 3": (surface, 3, 3),
    "repetition 5": (repetition, 5, 5),
}
LIVES = {
    "one gate": dict(persist=False),
    "seep 0.1": dict(seep=0.1),
    "seep 0.1, resets keep it": dict(seep=0.1, reset_clear=0.0),
}


def leak(life):
    """Leakage at pair gates from |11> at RATE and whatever the state at RATE / 4 (a Z memory of a repetition code never sits in |11>)."""
    return Leakage(RATE, blind=RATE / 4, **LIVES[life])


def expected(name, basis):
    """The Pauli distance: d, but 1 for a repetition code against phase flips."""
    return 1 if name.startswith("repetition") and basis == "X" else CODES[name][1]


def rate(circuit, n):
    """(rate, one sigma) of mwpm failing on n shots."""
    f = mwpm(circuit.sample(n, seed=1)).fails

    return f / n, max(f, 1) ** 0.5 / n


def certified(test, circuit, d):
    """The set `distance` names flips an observable and no detector, leaks' flips included."""
    dem = circuit.dem()
    det, obs = np.zeros(dem.num_detectors, np.uint8), np.zeros(dem.num_observables, np.uint8)
    for m in d.mechanisms:
        det[dem.dets(m)] ^= 1
        obs[dem.obss(m)] ^= 1
    for lk in d.leaks:
        det[lk["detectors"]] ^= 1
        obs[lk["observables"]] ^= 1
    test.assertFalse(det.any())
    test.assertTrue(obs.any())
    test.assertEqual(d.weight, len(d.mechanisms) + len(d.leaks))


def row(name, basis, life):
    """One case: the distances, the budget and its leak share, the sampled rates with and without leaks."""
    make, d, rounds = CODES[name]
    bare = make(d).memory(rounds, basis)
    pauli, leaky = bare.noise(uniform(P)), bare.noise(uniform(P) + leak(life))
    t = time.perf_counter()
    dist = distance(leaky)
    t_dist = time.perf_counter() - t
    t = time.perf_counter()
    b = [budget(leaky, malignant(leaky, mwpm, weight=w)) for w in (1, 2)]
    t_mal = time.perf_counter() - t
    total, share = sum(x.rate for x in b), sum(x.leak for x in b)

    return dict(name=name, d=d, basis=basis, life=life, pauli=dist.pauli, weight=dist.weight, exact=dist.exact, used=len(dist.leaks),
                n_leaks=len(leaks(leaky, shots=1).p), predicted=total, share=share, leaky=rate(leaky, SHOTS), clean=rate(pauli, SHOTS),
                t_dist=t_dist, t_mal=t_mal, dist=dist)  # fmt: skip


class Leaks(Case):
    def test_small(self):
        """Repetition d = 3: leaks reach detectors, the distance's set is a real one, and the leaks hold a share of the budget."""

        def check(basis):
            c = repetition(3).memory(2, basis).noise(uniform(P) + Leakage(RATE, blind=RATE, seep=0.1))
            lk = leaks(c, shots=8)
            self.assertEqual(lk.draws.shape[:2], (len(lk.p), 8))
            self.assertTrue(any(len(r) for r in lk.reach))
            d = distance(c)
            self.assertEqual(d.pauli, 1 if basis == "X" else 3)
            certified(self, c, d)
            b = [budget(c, malignant(c, mwpm, weight=w, shots=8), shots=8) for w in (1, 2)]
            self.assertGreater(sum(x.leak for x in b), 0.0)
            self.assertLessEqual(b[1].leak, b[1].rate)
            self.assertEqual(len(b[1].leaks), len(lk.p))
            self.assertIsNone(leaks(repetition(3).memory(2, basis).noise(uniform(P))))

        self.both(check)

    @slow
    def test_report(self):
        """Surface d = 3 and repetition d = 5 with leaks of three lifetimes, both bases: the distance with and without leaks, the leaks' share of the malignant-set rate, and the predicted rate against sampled with and without leakage."""
        cases = [(name, basis, life) for name in CODES for basis in BASES for life in LIVES]
        with multiprocessing.get_context("spawn").Pool(9) as pool:
            rows = pool.starmap(row, cases)
        print(
            f"\n{'case':38} {'d':>2} {'d_leak':>6} {'leaks':>5} {'pred':>9} {'share':>6} {'sampled':>17} {'no leak':>17} {'gap':>9} {'t_d':>5} {'t_m':>5}"
        )
        for r in rows:
            (s, ds), (c, dc) = r["leaky"], r["clean"]
            print(f"{r['name'] + ' ' + r['basis'] + ' ' + r['life']:38} {r['pauli']:>2} {r['weight']:>5}{'' if r['exact'] else '?'} {r['n_leaks']:>5} "
                  f"{r['predicted']:9.3g} {r['share'] / max(r['predicted'], 1e-300):6.0%} {s:9.3g}+-{ds:.1g} {c:9.3g}+-{dc:.1g} {s - c:9.3g} {r['t_dist']:5.0f} {r['t_mal']:5.0f}")  # fmt: skip
        for r in rows:
            with self.subTest(case=(r["name"], r["basis"], r["life"])):
                make, d, rounds = CODES[r["name"]]
                self.assertEqual(r["pauli"], expected(r["name"], r["basis"]))
                self.assertLessEqual(r["weight"], r["pauli"])
                certified(
                    self,
                    make(d).memory(rounds, r["basis"]).noise(uniform(P) + leak(r["life"])),
                    r["dist"],
                )
                (s, ds), (c, dc) = r["leaky"], r["clean"]
                pauli_only = r["predicted"] - r["share"]
                if r["share"] > 0 and s - c > 4 * (ds + dc):
                    self.assertLess(abs(r["predicted"] - s), abs(pauli_only - s))
