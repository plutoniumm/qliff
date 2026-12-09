"""Devices: number files both ways, placing a circuit on a chip, the errors of a circuit a device cannot carry, and the noise verbs that keep a device."""

import json
import tempfile
from pathlib import Path

import numpy as np

from qliff import Circuit
from qliff.codes import surface
from qliff.devices import Device
from qliff.noise import AD, Crosstalk, Dephase, Depolarize, Drift, Noise, Pauli, Readout
from qliff.noise.base import Layout

from .._kit import grid, lattice
from ..harness import Case


def chip(**options):
    """A small device on a 4 x 4 grid with numbers per qubit and per coupler."""
    lay = grid(4, 4)
    rng = np.random.default_rng(7)
    pairs = {tuple(e): float(x) for e, x in zip(lay.edges.tolist(), rng.uniform(1e-3, 1e-2, len(lay.edges)))}

    return Device(
        Depolarize(rng.uniform(1e-4, 1e-3, 16), pairs).at("gate", "reset"),
        AD(rng.uniform(50e-6, 150e-6, 16)),
        Dephase(t2=rng.uniform(50e-6, 150e-6, 16)),
        Readout(rng.uniform(0.005, 0.02, 16), rng.uniform(0.01, 0.03, 16)),
        name="test.grid",
        layout=lay,
        times={"1q": 30e-9, "2q": {k: 100e-9 for k in pairs}, "M": 1e-6},
        habits={"reset": False},
        **options,
    )


def prep(c, basis, qubits):
    """Each qubit in the basis's |0> or |+>."""
    c.R(*qubits)
    if basis == "X":
        c.H(*qubits)

    return c


def read(c, basis, qubits):
    """Each qubit measured in the basis, a detector on each record."""
    if basis == "X":
        c.H(*qubits)
    c.M(*qubits)
    for k in range(len(qubits)):
        c.detector(k - len(qubits))

    return c


def arrays(program):
    return {k: bytes(v) for k, v in program.arrays().items()}


def mechanisms(dem):
    """{(detectors, observables): p} of the mechanisms with p > 0."""
    return {
        (tuple(dem.dets(m).tolist()), tuple(dem.obss(m).tolist())): float(dem.p[m])
        for m in range(len(dem))
        if dem.p[m] > 0
    }


class Devices(Case):
    def test_round_trip(self):
        """save then load gives the same pieces, aims, numbers, layout, times, habits, patches, source, date and per-number sources, and the same program."""
        guess = [
            {
                "numbers": "readout.p01",
                "at": [3],
                "source": "a guess",
                "date": "2026-11-13",
            }
        ]
        dev = chip(patches={2: [5, 6]}, source="by hand", date="2026-11-14", sources=guess)
        dev = dev + Pauli(x=1e-3).on(0, 1) + Crosstalk(2e-3, 1.5) + Drift(0.1, of="depolarize")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "grid.json")
            dev.save(path)
            back = Device.load(path)

        for attr in ("name", "source", "date", "sources", "habits", "patches"):
            self.assertEqual(getattr(back, attr), getattr(dev, attr), attr)
        np.testing.assert_array_equal(back.layout.edges, dev.layout.edges)
        np.testing.assert_array_equal(back.layout.xy, dev.layout.xy)
        np.testing.assert_equal(back.times, dev.times)
        self.assertEqual([type(p) for p in back], [type(p) for p in dev])
        for a, b in zip(back, dev):
            with self.subTest(piece=b.key):
                self.assertEqual(a.where, b.where)
                np.testing.assert_equal(a.params, b.params)
                self.assertEqual(getattr(a, "of", None), getattr(b, "of", None))
        np.testing.assert_array_equal(back.numbers(), dev.numbers())

        def check(basis):
            c = read(
                prep(Circuit(2), basis, [0, 1]).CX(0, 1).tick(1e-6).CX(0, 1),
                basis,
                [0, 1],
            )
            self.assertEqual(arrays(c.noise(back).program()), arrays(c.noise(dev).program()))

        self.both(check)

    def test_at_maps_rates(self):
        """at([2]) gives circuit qubit 0 chip qubit 2's T1 and readout errors: the DEM of those numbers alone."""
        t1 = np.array([50e-6, 80e-6, 20e-6])
        p01, p10 = np.array([0.01, 0.02, 0.03]), np.array([0.04, 0.05, 0.06])
        dev = Device(AD(t1), Readout(p01, p10), layout=Layout(3, [(0, 1), (1, 2)]))

        def check(basis):
            c = read(prep(Circuit(1), basis, [0]).tick(2e-6), basis, [0])
            got, want = (
                c.noise(dev.at([2])).dem(),
                c.noise(AD(t1[2]) + Readout(p01[2], p10[2])).dem(),
            )
            self.assertEqual(mechanisms(got).keys(), mechanisms(want).keys())
            np.testing.assert_allclose(got.p, want.p, rtol=1e-12)

        self.both(check)

    def test_uncoupled_gate_is_an_error(self):
        """A two-qubit gate on chip qubits the device does not couple is an error naming `place`, on a small chip, on a 12 x 10 lattice (a d = 3 surface memory used bare too, before its per-pair gate times are read), and on a chip whose numbers are one for all (no per-pair number to miss), bare and placed."""
        line = Device(Depolarize(1e-3), Readout(0.01), layout=Layout(3, [(0, 1), (1, 2)]))

        def check(basis):
            c = read(prep(Circuit(2), basis, [0, 1]).CX(0, 1), basis, [0, 1])
            c.noise(chip().at([0, 1])).program()
            c.noise(lattice().at([0, 1])).program()
            c.noise(line).program()
            for dev in (chip().at([0, 5]), lattice().at([0, 2]), line.at([0, 2])):
                with self.assertRaisesRegex(ValueError, r"place\(circuit\)"):
                    c.noise(dev).program()
            with self.assertRaisesRegex(ValueError, r"test\.lattice\.place\(circuit\)"):
                surface(3).memory(1, basis=basis).noise(lattice()).program()
            far = read(prep(Circuit(3), basis, [0, 1, 2]).CX(0, 2), basis, [0, 1, 2])
            for dev in (line, line.at([0, 1, 2])):
                with self.assertRaisesRegex(ValueError, "coupler"):
                    far.noise(dev).program()

        self.both(check)

    def test_seats_every_circuit_qubit(self):
        """A device placed on fewer chip qubits than the circuit has, or used bare on a circuit wider than its chip, says so (a ValueError, not an IndexError), both bases."""
        small = Device(Depolarize(1e-3), AD(np.full(2, 1e-4)), layout=Layout(2, [(0, 1)]))

        def check(basis):
            c = read(prep(Circuit(3), basis, [0, 1, 2]).CX(0, 1), basis, [0, 1, 2])
            wide = read(prep(Circuit(130), basis, range(130)), basis, range(130))
            for circuit, dev in (
                (c, lattice().at([0, 1])),
                (c, small),
                (wide, lattice()),
            ):
                with self.assertRaisesRegex(ValueError, "seat all"):
                    circuit.noise(dev).program()

        self.both(check)

    def test_every_number_has_a_source_and_date(self):
        """A number file says where and when its numbers were measured (load and save refuse one that does not), and devices of two dates do not add."""
        dev = chip(source="by hand", date="2026-11-14")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "grid.json")
            dev.save(path)
            numbers = json.loads(path.read_text())
            for key, bad in (("date", ""), ("date", "last week"), ("source", "")):
                with self.subTest(key=key, value=bad), self.assertRaises(ValueError):
                    Device.from_numbers({**numbers, key: bad})
            with self.assertRaises(ValueError):
                chip(source="by hand").save(path)
        with self.assertRaises(ValueError):
            chip(
                source="by hand",
                date="2026-11-14",
                sources=[{"numbers": "leakage.rate", "source": "x", "date": "2026-11-14"}],
            )

        same = dev + chip(source="by hand", date="2026-11-14")
        self.assertEqual(same.date, "2026-11-14")
        with self.assertRaises(ValueError):
            dev + chip(source="by hand", date="2026-11-15")

    def test_place(self):
        """place(surface(3)) seats its memory on a grid with every two-qubit gate on a coupler, both bases."""
        dev = Device(Depolarize(1e-3), layout=grid(8, 8))
        seat = dev.place(surface(3).memory(1)).chip.tolist()
        self.assertEqual(len(set(seat)), 17)
        exp = surface(3).memory(2)

        def check(basis):
            for a, b in Layout.of(exp[basis]).edges.tolist():
                self.assertTrue(dev.layout.coupled(seat[a], seat[b]), (a, b))
            exp[basis].noise(dev.at(seat)).program()

        self.both(check)

    def test_stored_patch(self):
        """place tries the stored patch first; bare, a device puts a circuit of that size on it and any other on 0, 1, 2..."""
        lay = grid(8, 8)
        found = Device(layout=lay).place(surface(3).memory(1)).chip.tolist()
        self.assertLess(max(found), 56)
        moved = [q + 8 for q in found]
        p = np.linspace(1e-4, 6.4e-3, 64)
        pairs = {tuple(e): 0.01 + 1e-4 * i for i, e in enumerate(lay.edges.tolist())}
        dev = Device(Depolarize(p, pairs), Readout(p), layout=lay, patches={17: moved})
        self.assertEqual(dev.place(surface(3).memory(1)).chip.tolist(), moved)
        exp = surface(3).memory(2)

        def check(basis):
            self.assertEqual(
                arrays(exp[basis].noise(dev).program()),
                arrays(exp[basis].noise(dev.at(moved)).program()),
            )
            two = read(prep(Circuit(2), basis, [0, 1]).CX(0, 1), basis, [0, 1])
            self.assertEqual(
                arrays(two.noise(dev).program()),
                arrays(two.noise(dev.at([0, 1])).program()),
            )

        self.both(check)

    def test_noise_verbs_keep_the_device(self):
        """vary, set, without, only, positive, with_numbers and + (either side) keep a device, its chip data and where and when its numbers are from."""
        dev = chip(patches={2: [0, 1]}, source="by hand", date="2026-11-14").at(range(16))
        outs = {
            "vary": dev.vary(0.5, seed=1),
            "set": dev.set(readout=0.01),
            "without": dev.without("ad"),
            "only": dev.only("depolarize", "readout"),
            "positive": dev.positive(),
            "with_numbers": dev.with_numbers(dev.numbers() * 1.1),
            "device + piece": dev + Pauli(z=1e-3),
            "piece + device": Pauli(z=1e-3) + dev,
            "noise + device": Noise(Pauli(z=1e-3)) + dev,
        }
        for verb, out in outs.items():
            with self.subTest(verb=verb):
                self.assertIsInstance(out, Device)
                self.assertIs(out.layout, dev.layout)
                for attr in (
                    "name",
                    "source",
                    "date",
                    "sources",
                    "habits",
                    "patches",
                    "times",
                ):
                    self.assertEqual(getattr(out, attr), getattr(dev, attr), attr)
                np.testing.assert_array_equal(out.chip, dev.chip)
        self.assertEqual(outs["piece + device"].pieces[0].key, "pauli")
