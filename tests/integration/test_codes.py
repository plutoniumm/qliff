"""Codes end to end: every family's memory decoded below predicting nothing, the graphlike split against stim's, logical gates and surgery under noise, magic states injected and checked."""

import math
import time
import warnings

import numpy as np

from qliff.codes import (
    bacon_shor,
    bivariate_bicycle,
    cdsc,
    cultivate,
    from_stabilisers,
    hex_color,
    hypergraph_product,
    inject,
    kagome,
    magic_error,
    stack,
    surface,
    surgery,
    triangular,
)
from qliff.decoders import bposd, correlated, mwpm, tesseract
from qliff.dem import Dem
from qliff.forensics.faults import distance
from qliff.noise import SI1000, Depolarize, Pauli, Readout

from .._demcodes import (
    BB_A,
    BB_B,
    EDGES,
    FIVE,
    REP,
    RING3,
    by_hand,
    logical_states,
    si1000,
    stim_dem,
)
from ..harness import BASES, Case, needs, slow


def stim_split(dem, sdem) -> Dem:
    """
    `dem` split as stim's decompose_errors splits it, at `dem`'s rates: each mechanism
    as the parts of stim's first line with its signature (one stim has no line for stays
    whole); a hyperedge stim could not split is left out, as graphlike() leaves out one
    it cannot cover.
    """
    first: dict = {}
    for inst in sdem.flattened():
        if inst.type != "error":
            continue
        parts, part = [], ([], [])
        for t in [*inst.targets_copy(), None]:
            if t is None or t.is_separator():
                parts.append((tuple(sorted(part[0])), tuple(sorted(part[1]))))
                part = ([], [])
            elif t.is_relative_detector_id():
                part[0].append(t.val)
            elif t.is_logical_observable_id():
                part[1].append(t.val)
        dets, obs = set(), set()
        for d, o in parts:
            dets ^= set(d)
            obs ^= set(o)
        first.setdefault((tuple(sorted(dets)), tuple(sorted(obs))), sorted(parts))

    rows = []
    for m in range(len(dem)):
        key = (tuple(dem.dets(m).tolist()), tuple(dem.obss(m).tolist()))
        parts = first.get(key, [key])
        if all(len(d) <= 2 for d, _o in parts):
            rows += [(m, d, o) for d, o in parts]
    ptr = lambda xs: np.cumsum([0] + [len(x) for x in xs])  # noqa: E731
    dets, obs = [r[1] for r in rows], [r[2] for r in rows]

    return Dem(
        dem.num_detectors, dem.num_observables, dem.p[[r[0] for r in rows]], ptr(dets),
        [i for x in dets for i in x], ptr(obs), [i for x in obs for i in x], [r[0] for r in rows],
    )  # fmt: skip


def noise(p: float, eta: float | None = None):
    if eta is None:
        return Depolarize(p) + Readout(p)
    heavy, light = p * eta / (1 + eta) / 3, p / (1 + eta) / 12
    two = {a + b: heavy if set(a + b) <= set("IZ") else light for a in "IXYZ" for b in "IXYZ" if a + b != "II"}

    return Pauli.biased(p, eta, "Z") + Pauli(**two) + Readout(p)


def experiments(d: int) -> list:
    rot, unrot = surface(d), surface(d, rotated=False)

    return [
        ("H", "X", [rot], [("H", 0)], "X", "Z"), ("H", "Z", [rot], [("H", 0)], "Z", "X"),
        ("S", "X", [unrot], [("S", 0), ("S", 0)], "X", "X"), ("S", "Z", [unrot], [("S", 0)], "Z", "Z"),
        ("CX", "X", [rot] * 2, [("CX", 0, 1)], "X", "X"), ("CX", "Z", [rot] * 2, [("CX", 0, 1)], "Z", "Z"),
        ("CZ", "X", [unrot] * 2, [("CZ", 0, 1)], "XZ", "XZ"), ("CZ", "Z", [unrot] * 2, [("CZ", 0, 1)], "ZX", "ZX"),
    ]  # fmt: skip


def memory(d: int, tiles, rounds: int, basis: str):
    g = surgery._Grid(d)

    return surgery._run(
        g,
        dict.fromkeys(tiles, basis),
        [([g.lone(t) for t in tiles], rounds)],
        dict.fromkeys(tiles, basis),
        [[(t, basis)] for t in tiles],
    )


def per_round(fails: float, shots: int, rounds: int) -> float:
    return (1 - (1 - 2 * fails / shots) ** (1 / rounds)) / 2


def trivial(shots) -> int:
    return int(shots.observables.any(axis=1).sum())


class Memories(Case):
    def test_memories_decode(self):
        """Every family's memory under Depolarize, decoded by mwpm, tesseract or bposd, fails on fewer than half the shots that predicting no flip fails (fewer than all of them for the [[5, 1, 3]], [[18, 4]] and 2 x 3 hypergraph product codes), in both bases where the memory has something to decode."""
        rows = (
            # name, code, rounds, p, shots, decoder, bases, factor; the bounds sit 7 sigma or more from the rates seen
            ("surface 3", surface(3), 3, 0.01, 10_000, mwpm, BASES, 0.5),
            ("surface 3 odd edge", surface(3, edge="odd"), 3, 0.01, 10_000, mwpm, BASES, 0.5),
            ("xzzx 3", surface(3).deform("H", on="odd"), 3, 0.01, 10_000, mwpm, BASES, 0.5),
            ("surface 3 unrotated", surface(3, rotated=False), 3, 0.01, 10_000, mwpm, BASES, 0.5),
            ("repetition by hand", from_stabilisers(REP), 3, 0.04, 8000, tesseract, "Z", 0.5),
            ("surface by hand", from_stabilisers(by_hand(surface(3))), 2, 0.01, 12_000, tesseract, BASES, 0.5),
            ("five", from_stabilisers(FIVE), 3, 0.002, 100_000, tesseract, BASES, 1.0),
            ("hex_color 3", hex_color(3), 2, 0.004, 1000, bposd, BASES, 0.5),
            ("triangular 3", triangular(3), 2, 0.004, 1000, bposd, BASES, 0.5),
            ("kagome 3", kagome(3), 2, 0.004, 1000, bposd, BASES, 0.5),
            ("hypergraph_product ring", hypergraph_product(RING3), 2, 0.01, 2000, bposd, BASES, 0.5),
            ("hypergraph_product 2 x 3", hypergraph_product([[1, 1, 0], [0, 1, 1]], [[1, 1]]), 2, 0.01, 20_000, bposd, BASES, 1.0),
            ("bivariate_bicycle 3x3", bivariate_bicycle(3, 3, BB_A, BB_B), 1, 0.01, 4000, bposd, BASES, 1.0),
            ("bacon_shor 3", bacon_shor(3), 1, 0.004, 10_000, bposd, BASES, 0.5),
            ("bacon_shor 4", bacon_shor(4), 1, 0.004, 10_000, bposd, BASES, 0.5),
            ("bacon_shor 3 S on all", bacon_shor(3).deform("S", on="all"), 1, 0.004, 10_000, bposd, BASES, 0.5),
        )  # fmt: skip
        for name, code, rounds, p, n, decoder, bases, factor in rows:
            shots = code.memory(rounds).noise(Depolarize(p)).sample(n, seed=3)
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                res = decoder(shots)
            for basis in bases:
                with self.subTest(code=name, basis=basis):
                    self.assertLess(res[basis].fails, factor * trivial(shots[basis]))

    def test_larger_distance_fails_less(self):
        """d = 5 fails on fewer shots than d = 3, both bases: the surface code under mwpm (rounds = d, Depolarize(0.002), 200,000 shots) and Bacon-Shor under bposd (one round, Depolarize(0.004), 300,000 shots)."""
        surf = {d: mwpm(surface(d).memory(d).noise(Depolarize(0.002)).sample(200_000, seed=d)).fails for d in (3, 5)}
        bs = {d: bposd(bacon_shor(d).memory(1).noise(Depolarize(0.004)).sample(300_000, seed=3)).fails for d in (3, 5)}
        for name, fails in (("surface", surf), ("bacon_shor", bs)):
            for basis in BASES:
                with self.subTest(code=name, basis=basis):
                    self.assertLess(fails[5][basis], fails[3][basis])

    @needs("stim")
    def test_graphlike_fails_no_more_than_stims_split(self):
        """mwpm on `graphlike()` fails no more shots than on stim's decompose_errors split of the same map at the same rates (surface d = 5 x 5 rounds, Depolarize(0.005), 200,000 paired shots, 6 sigma), both bases."""
        exp = surface(5).memory(5)
        for basis in BASES:
            with self.subTest(basis=basis):
                c = exp[basis].noise(Depolarize(5e-3))
                d = c.dem()
                theirs = stim_split(
                    d,
                    stim_dem(
                        c.program(),
                        decompose_errors=True,
                        ignore_decomposition_failures=True,
                    ),
                )
                shots = c.sample(200_000, seed=11)
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", UserWarning)
                    ours, stims = mwpm(shots).wrong, mwpm(shots, prior=theirs).wrong
                a, b = int((ours & ~stims).sum()), int((stims & ~ours).sum())
                self.assertLessEqual(
                    a - b,
                    6.0 * math.sqrt(a + b) + 1.0,
                    f"{a} fail on ours alone, {b} on stim's",
                )


class Gates(Case):
    def test_logical_states_decode(self):
        """Under noise mwpm decodes a stack's logical states below half of predicting nothing: the 3 x 3 graph state of XZZX patches changing round by round under depolarising noise, both bases, and the GHZ and cluster states over 4 patches under SI1000."""
        dev = stack([cdsc(3, pattern=["xzzx", "zxxz"])] * 9)
        shots = dev.graph(EDGES, rounds=2).noise(noise(0.001)).sample(4000, seed=5)
        got = mwpm(shots).fails
        for basis in BASES:
            with self.subTest(graph=basis):
                self.assertLess(got[basis], trivial(shots[basis]) / 2)
        for read, c in logical_states().items():
            with self.subTest(read=read):
                shots = c.noise(si1000(0.001)).sample(4000, seed=7)
                self.assertLess(mwpm(shots).fails, trivial(shots) / 2)

    @slow
    def test_gates_distance_error(self):
        """Each gate at d = 3 under SI1000 noise (p = 0.001), 3 rounds before, between and after, both bases: circuit distance (forensics.faults) 3, and the best logical error of mwpm, correlated and bposd (a check's image picks up checks measured after it, so its read faults are hyperedges) under 3x mwpm's on a memory of the same rounds, 40,000 shots each."""
        # d = 3 only; at d = 5 only bposd falls below d = 3 (S and CZ have hyperedges mwpm and correlated
        # miss), and bposd plus the distance search there ran for hours
        d, shots = 3, 40_000

        def rate(c, decoder) -> float:
            s = c.noise(si1000(0.001)).sample(shots, seed=8)

            return float((decoder(s).predictions != s.observables).any(axis=1).mean())

        print("\ngate basis | distance | mwpm | correlated | bposd | memory, same rounds (mwpm) | s")
        for gate, basis, patches, steps, prep, read in experiments(d):
            dev = stack(patches)
            c, t0 = dev.chain(steps, prep, d, read), time.time()
            found = distance(c.noise(si1000(0.001)))
            rates = [rate(c, dec) for dec in (mwpm, correlated, bposd)]
            memory = rate(dev.chain([], prep, d * (len(steps) + 1), prep), mwpm)
            print(
                f"{gate} {basis} | {found.weight} | "
                + " | ".join(f"{r:.2e}" for r in [*rates, memory])
                + f" | {time.time() - t0:.0f}",
                flush=True,
            )
            with self.subTest(gate=gate, basis=basis):
                self.assertEqual(found.weight, d)
                self.assertLess(min(rates), 3 * memory)

    @slow
    def test_bias(self):
        """The 3 x 3 graph state at d = 3 and 5 (d rounds each side of the CNOTs): logical error per stabiliser for surface, fixed XZZX and XZZX / ZXXZ alternating patches, depolarising and Z-biased (eta 10, 100), mwpm; XZZX beats surface at eta 100."""
        kinds = {
            "surface": surface,
            "xzzx": cdsc,
            "xzzx/zxxz": lambda d: cdsc(d, pattern=["xzzx", "zxxz"]),
        }
        etas = (None, 10, 100)
        print("\nd, p, patches | depol | eta 10 | eta 100")
        for d, p in ((3, 0.001), (3, 0.003), (5, 0.003)):
            row = {}
            for name, make in kinds.items():
                g = stack([make(d)] * 9).graph(EDGES, rounds=d)
                for eta in etas:
                    shots = g.noise(noise(p, eta)).sample(20000, seed=6)
                    res = mwpm(shots)
                    row[name, eta] = float(
                        np.concatenate(
                            [(res[b].predictions != shots[b].observables).mean(axis=0) for b in BASES]
                        ).mean()
                    )
                print(f"{d}, {p}, {name} | " + " | ".join(f"{row[name, eta]:.2e}" for eta in etas))
            self.assertLess(row["xzzx", 100], row["surface", 100])


class Surgery(Case):
    @slow
    def test_logical(self):
        """Logical error of the ZZ merge and the CNOT against plain memory of their patches for as many rounds (rounds = d, one round apart between steps), SI1000 at 1e-3 at d = 3 and 5, and a stand-in chip (a 12 x 10 lattice device) at d = 3, under mwpm. Each is within 3x of its memory."""
        from .._kit import lattice

        print("\nnoise, d, build, basis | rounds | fails / shots: build, memory")
        for label, d, noise in (
            ("si1000", 3, si1000()),
            ("si1000", 5, si1000()),
            ("lattice", 3, None),
        ):
            for name, exp, tiles, rounds in (
                ("merge", surgery.merge(d), [(0, 0), (0, 1)], d + 2),
                ("cnot", surgery.cnot(d), [(0, 0), (0, 1), (1, 1)], 2 * d + 3),
            ):
                for basis in BASES:
                    mem = memory(d, tiles, rounds, basis)
                    pair = [exp[basis], mem]
                    if noise is None:
                        dev = lattice().positive()
                        noisy = [x.noise(dev.place(x)) for x in pair]
                    else:
                        noisy = [x.noise(noise) for x in pair]
                    n = 20000 if d == 3 else 100000
                    got = [mwpm(x.sample(n, seed=4)).fails for x in noisy]
                    print(f"{label}, {d}, {name}, {basis} | {rounds} | {got[0]} {got[1]} / {n}")
                    with self.subTest(noise=label, d=d, build=name, basis=basis):
                        self.assertLess(got[0], 3 * got[1] + 20)

    @slow
    def test_concat(self):
        """2 x 2 grid of d = 2 patches joined by surgery into a d = 2 outer surface code against a flat d = 4 surface code on as many rounds, SI1000 at 1e-3, both bases: circuit distance and logical error per round under BP-OSD and tesseract."""
        print("\ncode, basis | distance | rounds | per round: bposd, tesseract")
        outer = 3
        for basis in BASES:
            g = surgery._Grid(4)
            flat = surgery._run(
                g,
                {(0, 0): basis},
                [([g.lone((0, 0))], 4 * outer)],
                {(0, 0): basis},
                [[((0, 0), basis)]],
            )
            for name, c in (
                ("concat 2x2", surgery.concat(rounds=outer, basis=basis)),
                ("flat d=4", flat),
            ):
                noisy = c.noise(si1000())
                w = distance(noisy).weight
                shots = noisy.sample(20000, seed=5)
                rates = [per_round(dec(shots).fails, len(shots), 4 * outer) for dec in (bposd, tesseract)]
                print(f"{name}, {basis} | {w} | {4 * outer} | {rates[0]:.2e} {rates[1]:.2e}")
                with self.subTest(code=name, basis=basis):
                    self.assertGreaterEqual(w, 2)


class Magic(Case):
    def test_noiseless_states_are_perfect(self):
        """Noiseless, every shot is kept and the kept state is the T (or S) state, within 7 sigma: injection at d = 3, 5, cultivation without a check (the encoder and the reads), and the S-proxy's checks exactly."""
        for name, circuits, magic, shots in [
            ("inject d=3", inject(3), "T", 400_000),
            ("inject d=5", inject(5), "T", 200_000),
            ("cultivate 0", cultivate(checks=0), "T", 400_000),
            ("cultivate S", cultivate(checks=2, magic="S"), "S", 20_000),
            ("inject S", inject(3, magic="S"), "S", 20_000),
        ]:
            with self.subTest(name):
                kept, dk, err, de = magic_error(circuits, shots, seed=3, magic=magic)
                self.assertLess(abs(kept - 1), 7 * dk + 1e-9)
                self.assertLess(abs(err), 7 * de + 1e-9)

    def test_noiseless_check_keeps_the_T_state(self):
        """The T check itself, noiseless, within 7 sigma: 15 T gates, so only a coarse bound (2^15 samples per sample)."""
        kept, dk, err, de = magic_error(cultivate(checks=1), 4_000_000, seed=5)
        self.assertLess(abs(kept - 1), 7 * dk)
        self.assertLess(abs(err), 7 * de)

    @slow
    def test_at_1e3(self):
        """p = 1e-3, SI1000 and uniform depolarizing: kept share and infidelity of kept states, each run sized to a time budget."""
        budget = 20.0
        rows = []
        p = 1e-3
        uniform = Depolarize(p) + Depolarize(p).idle() + Pauli(x=p).at("measure") + Pauli(x=p).at("reset")
        for noise, model in (("si1000", SI1000(p)), ("uniform", uniform)):
            for name, make, magic in [
                ("inject d=3", lambda m: inject(3, magic=m), "T"),
                ("inject d=5", lambda m: inject(5, magic=m), "T"),
                ("cultivate T", lambda m: cultivate(magic=m), "T"),
                ("cultivate S-proxy", lambda m: cultivate(magic=m), "S"),
            ]:
                circuits = make(magic).noise(model)
                t = time.perf_counter()
                magic_error(circuits, 1 << 18, seed=1, magic=magic)
                rate = (1 << 18) * len(circuits) / (time.perf_counter() - t)
                shots = max(1 << 18, int(rate * budget / 2))
                kept, dk, err, de = magic_error(circuits, shots, seed=2, magic=magic)
                rows.append(
                    f"{noise:8s} {name:18s} shots {shots:.2e} ({rate:.2e}/s)  kept {kept:.4f} +- {dk:.4f}  error {err:.3e} +- {de:.1e}"
                )
                print(rows[-1], flush=True)
                self.assertTrue(0 < kept <= 1 + 7 * dk)
