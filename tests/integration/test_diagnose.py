"""Fault diagnosis end to end on shots of a known truth, both bases: a planted bad pair comes out on top and a clean copy shows nothing, and `sources` names a qubit whose errors were scaled."""

from qliff import Circuit
from qliff.codes import surface
from qliff.noise import Depolarize

from ..harness import Case

PLAIN = Depolarize(2e-3) + Depolarize(2e-3).at("measure")


def ghz_mirror(basis: str, n: int = 6) -> Circuit:
    c = Circuit(n)
    if basis == "X":
        c.H(*range(n))
    c.H(0)
    for q in range(n - 1):
        c.CX(q, q + 1)
    c.tick()
    for q in reversed(range(n - 1)):
        c.CX(q, q + 1)
    c.H(0)
    if basis == "X":
        c.H(*range(n))
    c.tick().M(*range(n))
    for q in range(n):
        c.detector(q)

    return c


def first_pair(c) -> tuple:
    from qliff.circuit import GATES_2

    return next(tuple(on[:2]) for name, on, _ in c.instructions if name in GATES_2)


class DiagnoseTests(Case):
    def test_a_bad_pair_on_top_and_a_clean_copy_quiet(self):
        """One pair's two-qubit error 5x on a surface code memory and on a plain circuit (a GHZ state made and unmade), both bases: `diagnose` puts that pair's faults and qubits on top past 5 sigma and the rest under 4 or 5. A copy against itself shows no z past 3.5 by place and none past 4.5 by fault."""
        from qliff.forensics.faults import diagnose

        def check_(basis):
            for exp, shots in (
                (surface(3).memory(3, basis), 100_000),
                (ghz_mirror(basis), 200_000),
            ):
                pair = first_pair(exp)
                bad = Depolarize(0.0, 8e-3).after("2q").on(pair)
                out = diagnose(exp.noise(PLAIN + bad).sample(shots, seed=1), PLAIN, seed=2)
                hurt = {d for p, d, _ in exp.noise(bad).dem().mechanisms if d and p > 0}
                by = {tuple(f["dets"]): f for f in out["faults"]}
                hit = {q for d in hurt if d in by for q in by[d]["qubits"]}
                self.assertIn(tuple(out["faults"][0]["dets"]), hurt)
                self.assertGreater(out["faults"][0]["z"], 5)
                top = out["qubits"][0]
                self.assertIn(int(top["place"]), hit)
                self.assertGreater(top["z"], 5)
                self.assertTrue({int(q) for q in out["pairs"][0]["place"].split("-")} <= hit)
                for r in out["qubits"]:
                    if int(r["place"]) not in hit:
                        self.assertLess(abs(r["z"]), 4, r)
                for f in out["faults"]:
                    if tuple(f["dets"]) not in hurt:
                        self.assertLess(abs(f["z"]), 5, f)

                out = diagnose(exp.noise(PLAIN).sample(shots, seed=3), PLAIN, seed=4)
                for at in ("qubits", "pairs", "kinds"):
                    self.assertLess(max(abs(r["z"]) for r in out[at]), 3.5, (at, out[at][0]))
                self.assertLess(abs(out["faults"][0]["z"]), 4.5, out["faults"][0])

        self.both(check_)

    def test_sources_planted(self):
        """One qubit's errors 3x, X and Z shots together: `sources` names that qubit (where its faults happen, not the qubits reading them), its factor within 4 sigma of 3, and with that factor nothing is left past the bar."""
        from qliff.forensics.faults import Scale, sources

        exp = surface(3).memory(3)
        q = first_pair(exp["Z"])[1]
        chip = exp.noise(PLAIN + Scale(3.0).on(q)).sample(100_000, seed=1)
        out = sources(chip, PLAIN, seed=2)
        self.assertEqual(out["picked"], [q], out["places"][:3])
        f, sd, _z = out["step"][q]
        self.assertLess(abs(f - 3.0), 4 * sd, (f, sd))
        again = sources(chip, PLAIN + Scale(f).on(q), kept=[q], seed=3)
        self.assertEqual(again["picked"], [], again["places"][:3])
        self.assertLess(abs(again["step"][q][0] - 1.0), 4 * again["step"][q][1], again["step"])
