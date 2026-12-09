"""
Wheel smoke test, run by cibuildwheel and after local builds: import qliff, run a Bell pair, and sample a Bell circuit.
"""

import glob
import os
import subprocess
import sys

import qliff

sim = qliff.Simulator(2)
sim.H(0)
sim.CX(0, 1)

stabs = sim.stabilizers()
assert stabs == ["+XX", "+ZZ"], stabs

a, b = sim.M(0), sim.M(1)
assert a == b, (a, b)

bell = qliff.Circuit(2).H(0).CX(0, 1).M(0, 1).detector(0, 1)
shots = bell.sample(256, seed=0)
assert (shots.records[:, 0] == shots.records[:, 1]).all() and not shots.detectors.any()

print(f"qliff {qliff.__version__} smoke OK: {stabs}, M -> {a}{b}, 256 Bell shots")

# a wheel with two cores (qliff/_cpu.py): both must give the same bytes for the same seeds
SAME = """
import hashlib, importlib.util, sys
spec = importlib.util.spec_from_file_location("qliff._core", sys.argv[1])
core = importlib.util.module_from_spec(spec)
sys.modules["qliff._core"] = core
spec.loader.exec_module(core)
from qliff.codes import surface
from qliff.noise import AD, Depolarize
shots = surface(3).memory(3, "Z").noise(Depolarize(5e-3) + AD(1e-4)).sample(4096, seed=1)
det = shots.packed("detectors")
w = core.tn_weights(shots.dem.core, det[:64].tobytes(), 64, max_bond=4)
print(core.machine()[0], hashlib.sha256(det.tobytes() + shots.packed("observables").tobytes() + bytes(w)).hexdigest())
"""
cores = sorted(glob.glob(os.path.join(os.path.dirname(qliff.__file__), "_core*")))
if len(cores) > 1 and qliff._cpu.v3():
    got = [subprocess.run([sys.executable, "-c", SAME, c], capture_output=True, text=True, check=True).stdout.split() for c in cores]
    assert len({h for _, h in got}) == 1, got
    print(f"same bytes on the {' and '.join(b for b, _ in got)} builds")

