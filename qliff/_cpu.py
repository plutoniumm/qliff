"""
The core build this CPU runs: an x86-64 wheel holds `_core` (every x86-64 CPU) and `_core_v3` (x86-64-v3: AVX2, FMA,
BMI2), and a CPU that has x86-64-v3 loads `_core_v3`. Both give the same bits for the same seed (`tools/smoke.py`).
"""

import os
import platform
import subprocess
import sys

# what x86-64-v2 and v3 add to the baseline, in Linux's /proc/cpuinfo names (pni is SSE3, abm is LZCNT)
V3 = {"cx16", "lahf_lm", "popcnt", "pni", "ssse3", "sse4_1", "sse4_2"}
V3 |= {"avx", "avx2", "bmi1", "bmi2", "f16c", "fma", "abm", "movbe", "xsave"}


def v3() -> bool:
    """
    True when this CPU and its OS run x86-64-v3 code.
    """
    if platform.machine().lower() not in ("x86_64", "amd64"):
        return False

    try:
        if sys.platform == "linux":
            with open("/proc/cpuinfo") as f:
                return V3 <= set(next(x for x in f if x.startswith("flags")).split(":", 1)[1].split())

        if sys.platform == "darwin":
            keys = ("machdep.cpu.features", "machdep.cpu.leaf7_features", "machdep.cpu.extfeatures")
            got = subprocess.run(["sysctl", "-n", *keys], capture_output=True, text=True, timeout=5).stdout.split()

            return {"AVX2", "BMI1", "BMI2", "FMA", "F16C", "LZCNT", "MOVBE", "POPCNT", "SSE4.2"} <= set(got)

        if sys.platform == "win32":
            import ctypes

            # Windows reports AVX2 (40), not BMI2 or FMA, which every AVX2 CPU has
            return bool(ctypes.windll.kernel32.IsProcessorFeaturePresent(40))
    except (OSError, StopIteration, subprocess.SubprocessError):
        pass

    return False


def load() -> None:
    """
    Load `_core_v3` as `qliff._core` where the CPU runs it and the wheel has it. A core loaded already stays.
    """
    if "qliff._core" in sys.modules or not v3():
        return

    here = os.path.dirname(__file__)
    found = [f for f in os.listdir(here) if f.startswith("_core_v3.")]
    if not found:
        return

    import importlib.util

    # the file's init function is PyInit__core, which the name qliff._core asks for
    spec = importlib.util.spec_from_file_location("qliff._core", os.path.join(here, found[0]))
    core = importlib.util.module_from_spec(spec)
    sys.modules["qliff._core"] = core
    spec.loader.exec_module(core)
    sys.modules["qliff"]._core = core
