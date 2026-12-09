"""
`qliff status`: the machine facts that decide qliff's speed, and a table of where each part runs. The GPU rows come
from each part's own device check in the core (`frame_gpu`, `shot_gpu`, `bp_gpu`), so they say what actually runs.
"""

from __future__ import annotations

import os
import sys
import platform
import subprocess
import warnings

from . import _core, _tune
from ._cpu import v3
from ._util import see


def _run(*cmd) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def _cpu() -> str:
    if platform.system() == "Darwin":
        return _run("sysctl", "-n", "machdep.cpu.brand_string") or platform.machine()

    arm = {}
    try:
        with open("/proc/cpuinfo") as f:
            for line in f:
                if line.lower().startswith(("model name", "hardware")):
                    return line.split(":", 1)[1].strip()

                # an ARM core names no model, only implementer and part codes (0x41 0xd4f: Neoverse V2)
                if line.startswith(("CPU implementer", "CPU part")):
                    arm.setdefault(line.split(":")[0].strip(), line.split(":", 1)[1].strip())
                if len(arm) == 2:
                    return f"ARM implementer {arm['CPU implementer']} part {arm['CPU part']}"
    except OSError:
        pass

    return platform.processor() or platform.machine()


def _ram() -> tuple[float, float | None]:
    # (total, free) in GB; free is what a new process can take (Linux MemAvailable, macOS free + inactive pages)
    page = os.sysconf("SC_PAGE_SIZE")
    total = page * os.sysconf("SC_PHYS_PAGES") / 2**30
    free = None
    try:
        with open("/proc/meminfo") as f:
            free = next(int(x.split()[1]) / 2**20 for x in f if x.startswith("MemAvailable"))
    except (OSError, StopIteration):
        stat = _run("vm_stat")
        if stat:
            pages = {
                k.strip(): int(v.strip(" .")) for k, v in (x.split(":", 1) for x in stat.splitlines()[1:] if ":" in x)
            }
            free = page * sum(pages.get(k, 0) for k in ("Pages free", "Pages inactive", "Pages speculative")) / 2**30

    return total, free


def _paint(text: str, code: str) -> str:
    if not code or os.environ.get("NO_COLOR") or not sys.stdout.isatty():
        return text

    return f"\033[{code}m{text}\033[0m"


def _gpu(raw: str) -> str:
    if raw.startswith("CUDA"):
        got = _run("nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader").splitlines()

        return (got[0].replace(", ", " · ") if got else "NVIDIA GPU") + " · CUDA"

    if raw.endswith("wgpu GL"):
        return raw

    if "Integrated" in raw and platform.system() == "Darwin":
        return f"{_cpu()} · Metal · shared RAM"

    return ("integrated" if "Integrated" in raw else "discrete") + " · wgpu"


def _short(x: int) -> str:
    for size, unit in ((1e6, "M"), (1e3, "k")):
        if x >= size:
            return f"{float(f'{x / size:.2g}'):g}{unit}"

    return str(x)


def _where(on: bool, cut) -> str:
    if not on:
        return "CPU"

    if os.environ.get("QLIFF_GPU") in ("gpu", "1") or cut == 0:
        return "GPU"

    if cut >= _tune.NEVER:
        return "CPU"

    return f"GPU from {_short(cut)} shots, else CPU"


def check():
    """
    One small frame launch on the GPU: a GPU that opens but fails a real kernel (a lost Vulkan device) is retired
    for the process, and `_core.gpu_note()` says why.
    """
    from .codes import surface
    from .noise import Depolarize

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        program = surface(3).memory(3, basis="Z").noise(Depolarize(1e-3)).program()
    _core.frame_sample(program, 1 << 15, 1, records=False, device="gpu")


def status() -> str:
    """
    Return this machine's CPU, RAM and GPU, then a table of where each part of qliff runs.

    `qliff status` in a shell prints the same table.

    **Returns**

    `str`: the table, one line per fact.

    **Example**

    ```python run
    from qliff import status

    print(status().splitlines()[0])
    ```
    """
    return _table()


def _table(threads: int | None = None, last: str | None = None) -> str:
    built, has, running = _core.machine()
    total, free = _ram()
    ask = os.environ.get("QLIFF_GPU", "")
    off = ask in ("0", "cpu")
    saved = _tune.saved()
    g = (saved or {}).get("gpu") or {}
    fails = {} if off else dict(g.get("fails") or {})
    name = None if off else _core.frame_gpu() or _core.shot_gpu()
    while name:
        check()
        now = _core.frame_gpu()
        if now == name:
            break
        fails[name], name = _core.gpu_note(), now
    sampler, bp, shot = _core.frame_gpu(), _core.bp_gpu(), _core.shot_gpu()
    cuda = bool(bp) and bp.startswith("CUDA")
    raw = sampler or shot or bp
    g = g if raw and g.get("name") == raw else {}
    at = g.get("from", {})
    left = [k for k, on in (("frame", sampler), ("shot", shot), ("bp", bp and not cuda)) if on and k not in at]
    if left and not off and ask not in ("gpu", "1"):
        at = at | _tune.built_in(left)
    tuned = lambda k: _tune.NEVER if at.get(k) is None else at[k]
    rows = [
        ("Pauli sampling, records", _where(bool(sampler) and not off, _core.frame_records_from)),
        ("Pauli sampling, no records", _where(bool(sampler) and not off, tuned("frame"))),
        ("other sampling", _where(bool(shot) and not off, tuned("shot"))),
        # BP's f64 CUDA path runs only when QLIFF_GPU asks for it
        ("BP decoders", _where(bool(bp) and not off, _tune.NEVER if cuda else tuned("bp"))),
        # BP's device stands in for TN's, as opening TN's compiles a test sweep
        ("TN decoder", "CPU, GPU when max_bond is 8 or less" if cuda and not off else "CPU"),
        ("other decoders", "CPU"),
        ("DEM", "CPU"),
    ]
    if off:
        gpu = f"off · QLIFF_GPU={ask}"
    elif raw:
        gpu = _gpu(raw) + ("" if cuda else " · no f64")
    else:
        gpu = f"{_gpu(next(iter(fails)))} · failed a test launch, not used" if fails else "none"
    w = max(len(name) for name, _ in rows) + 2
    out = [
        _paint(f"qliff {_core.__version__}", "1"),
        f"CPU  {_cpu()} · {built} build · {os.cpu_count()} cores · {threads or running} threads",
        f"RAM  {total:.0f} GB" + ("" if free is None else f" · {free:.0f} GB free"),
        f"GPU  {gpu}",
        "",
        _paint(f"{'':<{w}}runs on", "2"),
    ]
    out += [f"{name:<{w}}{where}" for name, where in rows]
    out.append("")
    if v3() and built not in ("AVX2", "AVX-512"):
        out.append(
            f"{_paint('!', '33')} this build targets {built}, the CPU has {has} · the wheel's AVX2 build runs faster"
        )
    for why in dict.fromkeys([*fails.values(), _core.gpu_note()]):
        if why:
            out.append(f"{_paint('!', '33')} {why}")
    if last:
        out.append(last)
    else:
        out.append(
            f"{_paint('✓', '32')} tuned {saved['date']}" if saved else f"{_paint('!', '33')} not tuned · run qliff tune"
        )

    return "\n".join(out)


_told = False


def warn_gpu():
    """
    Warn once when a GPU that is there ran nothing (the core's note says why): a sampler that fell back to the CPU
    says so.
    """
    global _told
    note = None if _told else _core.gpu_note()
    if note:
        _told = True
        warnings.warn(
            f"qliff: {note}. Pass device='cpu' to skip the GPU, or run qliff status to see this machine's facts.{see('machine#fix-a-gpu-that-idles')}",
            RuntimeWarning,
            stacklevel=3,
        )
