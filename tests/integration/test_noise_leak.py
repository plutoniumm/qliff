"""A dead gate end to end: decoders that read its coins, fit with it in the start, and Off.find naming it from shots alone, both bases."""

import warnings

import numpy as np

from qliff import _abi, _core
from qliff.codes import surface
from qliff.decoders import bp, bposd, correlated, mwpm, tesseract, trellis, uf
from qliff.dem import Dem
from qliff.noise import Depolarize, Off, Readout

from .._kit import pairs
from ..harness import BASES, Case

TOLD = Depolarize(1e-3, 3e-3) + Readout(0.005)


class OffTests(Case):
    def test_decoders_read_the_coins(self):
        """With a dead gate every decoder reads the coins as the map does (dem.read) and beats the map of a gate that works. The products of the coins round the gate are what save mwpm: a map of the coins alone, read as 0, fails far more."""
        for basis in BASES:
            with self.subTest(basis=basis):
                c = surface(3).memory(3)[basis]
                dead = c.noise(Off(1).on(pairs(c)[5]) + TOLD)
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    dem = dead.dem()
                s = dead.sample(4000, seed=2)
                told = c.noise(TOLD).dem()
                zeroed = dem.read(s.detectors)
                for dec in (mwpm, correlated, uf, bp, bposd, tesseract, trellis):
                    knows = dec(s)
                    pred, _logits = dec.build(dem, **dec.defaults).decode(_abi.pack(zeroed).tobytes(), len(s))
                    np.testing.assert_array_equal(
                        knows.predictions,
                        _abi.unpack(_abi.from_bytes(pred, np.uint8), 1).reshape(-1, 1),
                    )
                    self.assertLess(
                        knows.fails,
                        dec(s, prior=told).fails,
                        f"{dec} is misled by the map of a gate that works",
                    )
                dead = c.noise(Off(1).on(pairs(c)[0]) + TOLD)
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    coins_only = Dem._from_core(_core.DemStructure(dead.program()).dem(dead.program()))
                    coins_only.gauge = dead.dem().gauge
                s = dead.sample(20000, seed=3)
                self.assertLess(3 * mwpm(s).fails, mwpm(s, prior=coins_only).fails)
