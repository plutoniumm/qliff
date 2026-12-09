"""
`qliff tune`: short runs that find this machine's speed settings and save them, so each later import starts with them.
It sets the thread count and the scales of the cost model behind `device="auto"`.
"""

from __future__ import annotations

import datetime
import json
import os
import subprocess
import sys
import time

# seconds for every probe together, under the 2 minutes a tune may take with its imports
BUDGET = 100.0
GAIN = 0.93


def path() -> str:
    """
    The settings file: under `$XDG_CACHE_HOME/qliff` when it is set, else under the OS cache folder.
    """
    base = os.environ.get("XDG_CACHE_HOME")
    if not base:
        home = os.path.expanduser("~")
        if sys.platform == "darwin":
            base = os.path.join(home, "Library", "Caches")
        elif os.name == "nt":
            base = os.environ.get("LOCALAPPDATA", home)
        else:
            base = os.path.join(home, ".cache")

    return os.path.join(base, "qliff", "tune.json")


def _cores() -> int:
    # as rayon counts them: a Slurm job's CPUs, not the node's
    return len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 1


def key() -> dict:
    """
    What the saved settings hold for: the CPU, its logical cores and the qliff version (the core matches the GPU).
    """
    from ._core import __version__
    from ._status import _cpu

    return {
        "cpu": _cpu(),
        "cores": _cores(),
        "version": __version__,
    }


def saved() -> dict | None:
    """
    The saved settings when they were made on this machine and qliff version, else None.
    """
    try:
        if sys.platform == "emscripten" or not os.path.exists(path()):
            return None

        with open(path()) as f:
            got = json.load(f)

        return got if got.get("key") == key() else None
    except Exception:
        return None


def load() -> dict | None:
    """
    Apply the saved settings at import, before rayon starts: the thread count (a set RAYON_NUM_THREADS wins) and the
    GPU numbers (a set QLIFF_GPU wins, as it does over the cost model). Never raises.
    """
    got = saved()
    if not got:
        return None

    try:
        from . import _core

        g = got.get("gpu") or {}
        threads = 0 if "RAYON_NUM_THREADS" in os.environ else got.get("threads") or 0
        one = [1.0] * 4
        _core.tune(
            threads,
            g.get("name") or "",
            g.get("shot", one),
            g.get("frame", one),
            list(g.get("fails") or {}),
            g.get("bp", one),
        )
    except Exception:
        return None

    return got


NEVER = 1 << 60


def _counts() -> list[int]:
    from ._status import _run

    logical, more = _cores(), set()
    if sys.platform == "darwin":
        got = [_run("sysctl", "-n", k) for k in ("hw.physicalcpu", "hw.nperflevels", "hw.perflevel0.physicalcpu")]
        more.add(int(got[0] or logical))
        if got[1].isdigit() and int(got[1]) > 1 and got[2].isdigit():
            more.add(int(got[2]))
    elif hasattr(os, "sched_getaffinity"):
        mine = os.sched_getaffinity(0)
        cores = {}
        for c in mine:
            try:
                with open(f"/sys/devices/system/cpu/cpu{c}/topology/thread_siblings_list") as f:
                    cores[c] = f.read().strip()
            except OSError:
                cores[c] = str(c)
        more.add(len(set(cores.values())))
        try:
            with open("/sys/devices/cpu_core/cpus") as f:
                perf = _cpus(f.read())
            more.add(len({cores[c] for c in mine & perf}))
        except OSError:
            pass

    return [logical] + sorted({n for n in more if 0 < n < logical}, reverse=True)


def _cpus(text: str) -> set[int]:
    out = set()
    for part in text.strip().split(","):
        a, _, b = part.partition("-")
        out.update(range(int(a), int(b or a) + 1))

    return out


def _child(what: str, env: dict, timeout: float, arg=None) -> dict:
    # a child process: rayon's pool size is fixed per process, and a failing GPU takes only the child
    cmd = [sys.executable, "-m", "qliff._tune", what, json.dumps(arg)]
    out = ""
    try:
        done = subprocess.run(cmd, env={**os.environ, **env}, capture_output=True, text=True, timeout=max(timeout, 1))
        out = done.stdout
    except subprocess.TimeoutExpired as e:
        out = e.stdout.decode() if isinstance(e.stdout, bytes) else e.stdout or ""
    got = {}
    for row in out.splitlines():
        if row.startswith("{"):
            got.update(json.loads(row))

    return got


BUSY = 0.5  # tune refuses past this share of all cores or of the GPU: other work would skew its timings


def busy(wait: float = 0.5) -> tuple[float, float | None]:
    """
    How busy the machine is now, in [0, 1]: the CPU over all its cores (sampled over `wait` seconds), and the GPU
    where the driver reports it (NVIDIA, Apple), else None.
    """
    cpu = _cpu_busy(wait)
    gpu = None
    try:
        if sys.platform == "darwin":
            out = subprocess.run(
                ["ioreg", "-r", "-d", "1", "-c", "IOAccelerator"], capture_output=True, text=True, timeout=5
            ).stdout
            got = [int(x) for x in __import__("re").findall(r'"Device Utilization %"=(\d+)', out)]
            gpu = max(got) / 100 if got else None
        else:
            out = subprocess.run(
                ["nvidia-smi", "--query-gpu=utilization.gpu", "--format=csv,noheader,nounits"],
                capture_output=True,
                text=True,
                timeout=5,
            ).stdout.split()
            gpu = max(int(x) for x in out) / 100 if out else None
    except (OSError, subprocess.SubprocessError, ValueError):
        pass

    return cpu, gpu


def _cpu_busy(wait: float) -> float:
    def linux():
        with open("/proc/stat") as f:
            v = [int(x) for x in f.readline().split()[1:]]

        return v[3] + v[4], sum(v)

    def windows():
        import ctypes

        t = [ctypes.c_ulonglong() for _ in range(3)]
        ctypes.windll.kernel32.GetSystemTimes(*map(ctypes.byref, t))
        idle, kernel, user = (x.value for x in t)

        return idle, kernel + user

    for read in (linux, windows) if sys.platform != "win32" else (windows,):
        try:
            i0, t0 = read()
            time.sleep(wait)
            i1, t1 = read()

            return 1 - (i1 - i0) / max(t1 - t0, 1)
        except (OSError, AttributeError):
            continue
    try:
        return min(os.getloadavg()[0] / (os.cpu_count() or 1), 1.0)
    except OSError:
        return 0.0


def tune(budget: float = BUDGET, write: bool = True, say=print) -> dict:
    """
    Run the probes and save what they find (`path()`), in under `budget` seconds. Returns the saved settings.
    """
    from statistics import geometric_mean

    from ._status import _paint, _table

    if sys.platform == "emscripten":
        say("nothing to tune in a browser: one thread, no GPU")

        return {}

    cpu, gpu = busy()
    if cpu > BUSY or (gpu or 0) > BUSY:
        n = os.cpu_count() or 1
        what = f"CPU {cpu:.0%} busy ({cpu * n * 100:.0f}% of {n * 100}%)" if cpu > BUSY else f"GPU {gpu:.0%} busy"
        say(
            f"{_paint('✗', '31')} {what} · tune needs under {BUSY:.0%} to time fairly · run it when the machine is quieter"
        )

        return {}

    t0 = time.perf_counter()
    end = t0 + budget
    counts = _counts()
    live = say is print and sys.stdout.isatty()
    if live:
        sys.stdout.write(_paint("measuring…", "2"))
        sys.stdout.flush()
    times, sizes = {}, None
    for n in counts:
        env = {
            "RAYON_NUM_THREADS": str(n),
            "QLIFF_GPU": "cpu",
        }
        got = _child("threads", env, min(30, end - time.perf_counter()), sizes)
        if not got.get("times"):
            break
        sizes = sizes or got["sizes"]
        times[n] = got["times"]
    default = counts[0]
    base = times.get(default)
    score = {n: geometric_mean([t[k] / base[k] for k in t]) for n, t in times.items()} if base else {}
    best = min(score, key=score.get, default=default)
    threads = best if score.get(best, 1) < GAIN else None

    out = {
        "key": key(),
        "date": datetime.date.today().isoformat(),
        "threads": threads,
        "gpu": None,
    }
    short = False
    if os.environ.get("QLIFF_GPU") not in ("0", "cpu"):
        got = _child("gpu", {"RAYON_NUM_THREADS": str(threads or default)}, end - time.perf_counter())
        if got.get("name") and ("shot" in got or "frame" in got):
            out["gpu"] = _gpu(got)
        short = [k for k in ("frame", "shot") if got.get("name") and k not in got]
        if got.get("fails"):
            out["gpu"] = {**(out["gpu"] or {}), "fails": got["fails"]}
    took = time.perf_counter() - t0
    out["seconds"] = round(took, 1)
    if write:
        os.makedirs(os.path.dirname(path()), exist_ok=True)
        with open(path(), "w") as f:
            json.dump(out, f, indent=1)
    if live:
        sys.stdout.write("\r\033[K")
    where = path().replace(os.path.expanduser("~"), "~", 1)
    last = (
        f"{_paint('✓', '32')} tuned in {took:.1f} s · saved {where}"
        if write
        else f"{_paint('✓', '32')} tuned in {took:.1f} s"
    )
    if short:
        which = " and ".join(f"the {k} sampler's" for k in short)
        last = f"{_paint('!', '33')} {which} GPU test runs did not finish · built-in settings kept for them\n" + last
    if write:
        load()
    say(_table(threads or default, last))

    return out


def _gpu(got: dict) -> dict:
    g = {"name": got["name"], "from": {}}
    for kind in ("shot", "frame", "bp"):
        if kind not in got:
            continue
        (n1, c1, g1, p1), (n2, c2, g2, p2) = got[kind]["rows"]
        per = max(g2 - g1, 0.05 * g2) / max(p2[2] - p1[2], 1e-12)
        fixed = max(g1 - per * p1[2], 0.0) / p1[1]
        compile = max(got[kind].get("compile", 0.0), 0.0) / p2[3] if p2[3] else 1.0
        s = [c2 / p2[0], fixed, per, compile]
        g[kind] = [round(x, 4) for x in s]
        g["from"][kind] = _from(p2, n2, s)

    return g


def _from(parts, n: int, s=(1.0, 1.0, 1.0, 1.0)) -> int | None:
    gain = 0.8 * s[0] * parts[0] / n - s[2] * parts[2] / n

    return int(s[1] * parts[1] / gain) if gain > 0 else None


def built_in(kinds) -> dict:
    """
    The shots from which auto takes the GPU under the built-in numbers, for each of `kinds` ("frame", "shot", "bp") on
    its probe program (None: never). Each comes from one auto run, cached beside the settings file for this machine,
    qliff version, GPU and thread count.
    """
    from . import _core

    mine = {**key(), "gpu": _core.frame_gpu() or _core.shot_gpu() or _core.bp_gpu(), "threads": _core.machine()[2]}
    file = os.path.join(os.path.dirname(path()), "built_in.json")
    try:
        with open(file) as f:
            got = json.load(f)
        kept = got["from"] if got.get("key") == mine else {}
    except Exception:
        kept = {}
    todo = [k for k in kinds if k not in kept]
    if todo:
        kept.update(_built_in(todo))
        try:
            os.makedirs(os.path.dirname(file), exist_ok=True)
            with open(file, "w") as f:
                json.dump({"key": mine, "from": kept}, f, indent=1)
        except OSError:
            pass

    return {k: kept[k] for k in kinds}


def _built_in(kinds) -> dict:
    from . import _core

    shot, frame = _programs()
    program = frame.program()
    runs = {
        "frame": (lambda n: _core.frame_sample(program, n, 1, device="auto"), 1 << 15),
        "shot": (lambda n: _core.shot_sample(shot, n, 1, device="auto"), 25_000),
    }
    if "bp" in kinds:
        dec, packed = _bp_case((1 << 11,))
        runs["bp"] = (lambda n: dec.decode(packed[n], n), 1 << 11)
    out = {}
    for kind in kinds:
        run, n = runs[kind]
        run(n)
        out[kind] = _from(_core.gpu_cost(), n)

    return out


def _times(f, k=3, cap=2.0):
    out, t0 = [], time.perf_counter()
    while len(out) < k and (not out or time.perf_counter() - t0 < cap):
        t = time.perf_counter()
        f()
        out.append(time.perf_counter() - t)

    return sorted(out)


def _best(f, k=3, cap=2.0):
    return _times(f, k, cap)[0]


def _mid(f, k=7, cap=1.0):
    # the mean of all but the two slowest, since a display's GPU runs a call in one of two times
    ts = _times(f, k, cap)
    ts = ts[: max(len(ts) - 2, 1)]

    return sum(ts) / len(ts)


def _programs():
    from .codes import surface
    from .noise import ZZ, Depolarize, Leakage, Stark

    shot = surface(3).memory(3, basis="Z").noise(Depolarize(1e-3) + Stark(0.05) + ZZ(0.02) + Leakage(2e-3))
    frame = surface(5).memory(5, basis="Z").noise(Depolarize(1e-3))

    return shot.program(), frame


def _threads(sizes):
    from . import _core
    from .decoders import mwpm

    shot, frame = _programs()
    program = frame.program()
    jobs = {
        "shot sampler": lambda n: _core.shot_sample(shot, n, 1, device="cpu"),
        "frame sampler": lambda n: _core.frame_sample(program, n, 1, device="cpu"),
    }
    decode = {}

    def match(n):
        if n not in decode:
            decode[n] = frame.sample(n, seed=1)
        mwpm(decode[n])

    jobs["mwpm"] = match
    sizes = sizes or {}
    times = {}
    for name, f in jobs.items():
        n = sizes.get(name)
        if n is None:
            # the first call starts the pool and builds the plan: not a size's time
            n = 1024
            f(n)
            while n < 1 << 24 and _best(lambda: f(n), 1) < 0.05:
                n *= 4
            sizes[name] = n
        f(n)
        times[name] = _best(lambda: f(n))

    return {"sizes": sizes, "times": times}


def _probe(kind, run, sizes, compile=False):
    from . import _core

    out, before = {}, _core.gpu_note()
    t = time.perf_counter()
    run(sizes[0], "gpu")
    first = time.perf_counter() - t
    if compile:
        out["compile"] = first - _best(lambda: run(sizes[0], "gpu"))
    rows = []
    for n in sizes:
        gpu = _mid(lambda: run(n, "gpu"))
        parts = _core.gpu_cost()
        rows.append((n, _best(lambda: run(n, "cpu")), gpu, parts))
    if _core.gpu_note() != before:
        return {}

    out["rows"] = rows

    return {kind: out}


def _gpu_probes(_):
    from . import _core
    from ._status import check

    t = time.perf_counter()
    name = _core.shot_gpu()
    print(
        json.dumps(
            {
                "name": name,
                "open": time.perf_counter() - t,
                "note": _core.gpu_note(),
            }
        ),
        flush=True,
    )
    if not name:
        return

    failed = {}

    def moved():
        nonlocal name
        now = _core.shot_gpu()
        if now == name:
            return False

        failed[name], name = _core.gpu_note(), now
        print(json.dumps({"fails": failed, "name": now}), flush=True)

        return True

    # a small frame launch first, so a GPU that fails a real kernel costs a fraction of a second
    while name:
        check()
        if not moved():
            break
    if not name:
        return

    shot, frame = _programs()
    program = frame.program()
    got = _probe("frame", lambda n, d: _core.frame_sample(program, n, 1, device=d), (1 << 21, 1 << 24))
    if moved():
        return

    print(json.dumps(got), flush=True)
    got = _probe("shot", lambda n, d: _core.shot_sample(shot, n, 1, device=d), (25_000, 1 << 18), True)
    if moved():
        return

    print(json.dumps(got), flush=True)
    got = _bp_probe()
    if moved():
        return
    print(json.dumps(got), flush=True)


def _bp_case(sizes):
    from . import _abi, _core
    from .codes import surface
    from .noise import Depolarize

    s = surface(11).memory(11, basis="Z").noise(Depolarize(1e-3)).sample(max(sizes), seed=1)

    return _core.bp(s.dem.core, max_iter=30), {n: _abi.pack(s.detectors[:n]).tobytes() for n in sizes}


def _bp_probe():
    from . import _core

    name = _core.bp_gpu()
    if not name or name.startswith("CUDA"):
        return {}

    sizes = (1 << 9, 1 << 11)
    dec, packed = _bp_case(sizes)

    def run(n, d):
        old = os.environ.get("QLIFF_GPU")
        os.environ["QLIFF_GPU"] = d
        try:
            dec.decode(packed[n], n)
        finally:
            if old is None:
                del os.environ["QLIFF_GPU"]
            else:
                os.environ["QLIFF_GPU"] = old

    return _probe("bp", run, sizes, True)


if __name__ == "__main__":
    import warnings

    warnings.filterwarnings("ignore")
    what, arg = sys.argv[1], json.loads(sys.argv[2])
    if what == "threads":
        print(json.dumps(_threads(arg)), flush=True)
    else:
        _gpu_probes(arg)
