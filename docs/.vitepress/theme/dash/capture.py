"""
The dash's capture (docs/dash.md): every `Circuit.sample` and decoder call the user's code makes is kept with what
qliff knows about it, under the caps. Dash-only; the page loads it in the Pyodide worker before the user's code.
"""

import secrets
import sys
from types import SimpleNamespace

import numpy as np

import qliff
from qliff import Circuit, _abi
from qliff._lower import schedule
from qliff.both import Both
from qliff.decoders import Decoder
from qliff.errors import Unsupported
from qliff.truth import mechanisms

LIMITS = {"shots": 1000, "qubits": 128, "size": 50_000_000}
NONE = 0xFFFFFFFF
# frames between the user's code and a hooked call: Both's fan-out, Decoder's per-basis call of itself, and these hooks
SKIP = ("qliff.both", "qliff.decoders.base", __name__)
# a call's parts, dropped in this order when the payload passes its size
HEAVY = ("truth", "dem", "tables", "sites", "layers", "instructions", "predictions", "fails")

_limits = dict(LIMITS)
_state = {"calls": [], "size": 0, "top": None}


def install(limits: dict | None = None) -> None:
    """Wrap `Circuit.__init__`, `Circuit.sample` and `Decoder.__call__`; again from the originals when installed before."""
    _limits.update(LIMITS, **(limits or {}))
    for cls, name, make in ((Circuit, "__init__", _init), (Circuit, "sample", _sample), (Decoder, "__call__", _decode)):
        now = cls.__dict__[name]
        orig = getattr(now, "__wrapped__", now)
        hook = make(orig)
        hook.__wrapped__ = orig
        setattr(cls, name, hook)


def reset() -> None:
    """Forget the calls kept so far; call it before each run."""
    _state.update(calls=[], size=0, top=None)


def payload() -> dict:
    """The calls kept so far, with qliff's version."""
    return {"v": qliff.__version__, "calls": _state["calls"]}


def _line():
    # the line the user's code is on: its outermost "<exec>" frame, found once per run
    top = _state["top"]
    if top is None:
        f = sys._getframe(1)
        while f is not None:
            if f.f_code.co_filename == "<exec>":
                top = f
            f = f.f_back
        _state["top"] = top
    return None if top is None else top.f_lineno


def _user(f) -> bool:
    # whether the user's code made this call, past Both's and Decoder's own frames
    while f is not None and f.f_globals.get("__name__") in SKIP:
        f = f.f_back
    return f is not None and f.f_code.co_filename == "<exec>"


class _Lines(list):
    """A circuit's instruction list that keeps, in `lines`, the user-code line that added each instruction."""

    def _mark(self):
        lines = self.__dict__.setdefault("lines", [])
        if len(lines) < len(self):
            lines += [_line()] * (len(self) - len(lines))

    def append(self, x):
        super().append(x)
        self._mark()

    def extend(self, x):
        super().extend(x)
        self._mark()

    def __iadd__(self, x):
        super().__iadd__(x)
        self._mark()
        return self


def _init(orig):
    def __init__(self, *args, **kwargs):
        orig(self, *args, **kwargs)
        self.instructions = _Lines(self.instructions)

    return __init__


def _sample(orig):
    def sample(self, shots, *, seed=None, truth=False, records=None, **kw):
        caller = sys._getframe(1)
        if not _user(caller):
            return orig(self, shots, seed=seed, truth=truth, records=records, **kw)
        # the seed the capture's own run repeats, drawn when the user gave none; kept as text (a u64 is past a JS number)
        seed = secrets.randbits(63) if seed is None else seed
        out = orig(self, shots, seed=seed, truth=truth, records=records, **kw)
        basis = caller.f_locals.get("basis") if caller.f_globals.get("__name__") == "qliff.both" else None
        call = _add({"kind": "sample", "line": _line(), "basis": basis, "shots": len(out), "seed": str(seed),
                     "qubits": self.num_qubits, "capped": []})  # fmt: skip
        out._dash = call["id"]  # what a decoder call on these shots points at
        try:
            _keep_sample(call, self, out, seed, records, kw, orig)
        except Exception as e:  # the capture never breaks the user's run
            call["error"] = f"{type(e).__name__}: {e}"
        _fit(call)
        return out

    return sample


def _decode(orig):
    def __call__(self, shots, prior=None, **options):
        out = orig(self, shots, prior, **options)
        if isinstance(shots, Both) or not _user(sys._getframe(1)):
            return out
        of = getattr(shots, "_dash", None)
        src = None if of is None else _state["calls"][of]
        kept = src["kept"] if src and "kept" in src else min(len(shots), _limits["shots"])
        call = _add({"kind": "decode", "line": _line(), "decoder": getattr(self, "name", type(self).__name__), "of": of,
                     "basis": src and src["basis"], "shots": len(shots), "kept": kept, "capped": []})  # fmt: skip
        try:
            pred = out.predictions[:kept]
            # the observables it read: the sample call's kept rows come from the capture's own run, which on some
            # paths ("separate run") are other shots
            call.update(width=pred.shape[1], failed=out.fails, predictions=_abi.pack(pred).tobytes(),
                        fails=_abi.pack(out.wrong[:kept, None]).tobytes(),
                        observables=np.ascontiguousarray(shots.packed("observables")[:kept]).tobytes())  # fmt: skip
        except Exception as e:
            call["error"] = f"{type(e).__name__}: {e}"
        _fit(call)
        return out

    return __call__


def _add(call: dict) -> dict:
    # first, so a call whose capture fails halfway still shows
    call["id"] = len(_state["calls"])
    _state["calls"].append(call)
    return call


def _keep_sample(call, circuit, out, seed, records, kw, orig):
    n, lim = len(out), _limits
    kept = min(n, lim["shots"])
    call.update(_structure(circuit), widths=dict(out._bits))
    src = out
    if circuit.num_qubits > lim["qubits"]:
        call["capped"].append("qubits")
    elif _state["size"] >= lim["size"]:
        call["capped"].append("size")
    else:
        # the same shots as the call's first ones: streams are cut in units of 64 shots, and a short last unit
        # draws its own (so 1,000 of 1,000 is a run of 1,000, and 1,000 of 5,000 one of 1,024)
        src = orig(circuit, min(n, -(-kept // 64) * 64), seed=seed, truth=True, records=records, **kw)
        if not all(np.array_equal(src.packed(t)[:kept], out.packed(t)[:kept]) for t in ("detectors", "observables")):
            call["capped"].append("separate run")
        call["truth"] = _truth(src.truth, kept, circuit)
    call["kept"] = kept
    call["tables"] = {}
    for name in out._bits:
        try:
            call["tables"][name] = np.ascontiguousarray(src.packed(name)[:kept]).tobytes()
        except Unsupported:  # records=False: no records
            pass
    try:
        call["dem"] = _dem(circuit, call.get("truth"))
    except Exception as e:  # a circuit with no map (non-Pauli noise the map refuses)
        call["dem"] = None
        call["error"] = f"dem: {type(e).__name__}: {e}"


def _structure(circuit) -> dict:
    ins = circuit.instructions
    lines = getattr(ins, "lines", [])
    instructions = [[name, list(t), _arg(arg), lines[i] if i < len(lines) else None] for i, (name, t, arg) in enumerate(ins)]

    # layers from the schedule (ops, not instructions); an instruction with no op (a noise channel) joins the
    # layer of the op before it
    s, n = schedule(circuit), max(len(ins), 1)
    layer, instr = s.layer.astype(np.int64), s.instr.astype(np.int64)
    layers = [[] for _ in range(int(layer.max(initial=-1)) + 1)]
    for k in np.unique(layer * n + instr).tolist():
        layers[k // n].append(k % n)
    last = np.full(len(ins), -1, np.int64)
    np.maximum.at(last, instr, layer)
    at = 0
    for i, (name, _t, _a) in enumerate(ins):
        if last[i] >= 0:
            at = int(last[i])
        elif name != "TICK" and layers:
            layers[at].append(i)
    for row in layers:
        row.sort()

    si = circuit.sites
    pieces = ["channel" if p is None else getattr(p, "key", type(p).__name__) for p in si.pieces]
    sites = [[p, r, [a] if b == NONE else [a, b]] for p, r, a, b in zip(si.piece.tolist(), si.instr.tolist(), si.a.tolist(), si.b.tolist())]

    return {"instructions": instructions, "layers": layers, "pieces": pieces, "sites": sites}


def _arg(a):
    if a is None or isinstance(a, (bool, int, float, str)):
        return a
    if isinstance(a, np.generic):
        return a.item()
    return type(a).__name__


def _u4(a) -> bytes:
    return np.ascontiguousarray(a, "<u4").tobytes()


def _truth(t, kept: int, circuit) -> dict:
    # the first `kept` shots; leaks name instruction rows, not program ops
    ptr = t.fault_ptr[: kept + 1]
    op = circuit.sites.op_instr.astype(np.int64)
    leaks = t.leaks[t.leaks[:, 0] < kept].astype(np.int64)

    def row(o):
        return np.where((o >= 0) & (o < len(op)), op[np.clip(o, 0, max(len(op) - 1, 0))] if len(op) else -1, -1)

    leaks = np.stack([leaks[:, 0], leaks[:, 1], row(leaks[:, 2]), row(leaks[:, 3])], axis=1) if len(leaks) else leaks
    return {
        "fault_ptr": _u4(ptr), "faults": _u4(t.faults[: int(ptr[-1])]),
        "fx": t.fx[:kept].tobytes(), "fz": t.fz[:kept].tobytes(), "marks": int(t.fx.shape[1]),
        "leaks": np.ascontiguousarray(leaks, "<i4").tobytes(), "flips": _u4(t.flips[t.flips[:, 0] < kept]),
        "states": t.states[:kept].tobytes(), "chains": int(t.states.shape[2]),
    }  # fmt: skip


def _dem(circuit, truth) -> dict:
    # The map warns once, on its first build, and the capture's build is that first one: its warning shows here as
    # the user's own dem() would show it. A circuit with no detectors and no observables gets no map (nothing to
    # show, and a warning the user never asked for); its faults keep their Paulis.
    mapped = bool(len(circuit.detectors) or len(circuit.observables))
    d = circuit.dem() if mapped else None
    dets = np.split(np.asarray(d.det), np.asarray(d.det_ptr)[1:-1]) if d is not None and len(d) else []
    obss = np.split(np.asarray(d.obs), np.asarray(d.obs_ptr)[1:-1]) if d is not None and len(d) else []
    p = np.asarray(d.p).tolist() if d is not None else []
    out = {"mechanisms": [[x, a.tolist(), b.tolist()] for x, a, b in zip(p, dets, obss)]}
    if truth is None:
        return out

    # each fired (site, branch), then each record's flip, as a shot of its own: qliff.truth.mechanisms names its one
    # mechanism (none for a branch the map has no row for)
    faults = np.unique(np.frombuffer(truth["faults"], "<u4").reshape(-1, 2), axis=0)
    r, f = circuit.num_measurements, len(faults)
    one = SimpleNamespace(
        fault_ptr=np.concatenate([np.arange(f + 1), np.full(r, f)]).astype(np.int64), faults=faults,
        flips=np.stack([f + np.arange(r), np.arange(r)], axis=1).astype(np.uint32),
    )  # fmt: skip
    m = [-1] * (f + r)
    if mapped:
        ptr, ids = mechanisms(_Alone(circuit, one, f + r))
        m = np.where(np.diff(ptr) > 0, ids[np.minimum(ptr[:-1], max(len(ids) - 1, 0))] if len(ids) else -1, -1).tolist()
    paulis = _paulis(circuit, faults)
    out["of_fault"] = [[s, b, m[i], paulis[i]] for i, (s, b) in enumerate(faults.tolist())]
    out["of_flip"] = m[f:]
    return out


def _paulis(circuit, faults) -> list:
    # each (site, branch)'s Pauli, a letter per qubit of its site ("XI"), from the program's branch table (as
    # qliff.truth._dem_branch reads it); "" for a branch that is not a Pauli (a reset, a leak)
    a = circuit.program().arrays()
    ops = _abi.from_bytes(a["ops"], "u4", (-1, 4))
    table = ops[(ops[:, 0] & 0xFF) == 2, 3].astype(np.int64)  # each site's table (op kind 2: noise)
    tptr, bptr = (_abi.from_bytes(a[k], "u4").astype(np.int64) for k in ("table_ptr", "branch_ptr"))
    bops = _abi.from_bytes(a["branch_ops"], "u4", (-1, 2))
    qubits = circuit.sites.b
    out = []
    for s, b in faults.tolist():
        g = tptr[table[s]] + b
        xz = [0, 0, 0, 0]  # x0, z0, x1, z1
        for code, slot in bops[bptr[g] : bptr[g + 1]].tolist():
            if code not in (3, 4, 5):  # X, Y, Z
                xz = None
                break
            xz[2 * slot] ^= code != 5
            xz[2 * slot + 1] ^= code != 3
        n = 1 if qubits[s] == NONE else 2
        out.append("" if xz is None else "".join("IXZY"[xz[2 * k] + 2 * xz[2 * k + 1]] for k in range(n)))
    return out


class _Alone:
    # a stand-in for Shots that `qliff.truth.mechanisms` reads: a circuit, a truth and a length
    def __init__(self, circuit, truth, n):
        self.circuit, self.truth, self._n = circuit, truth, n

    def __len__(self):
        return self._n


def _size(x) -> int:
    # bytes as they are; anything else about 8 bytes in the page's memory
    if isinstance(x, bytes):
        return len(x)
    if isinstance(x, dict):
        return sum(_size(v) for v in x.values()) + 8 * len(x)
    if isinstance(x, (list, tuple)):
        return sum(_size(v) for v in x) + 8 * len(x)
    return 8


def _fit(call: dict) -> None:
    # the latest call gives up its heaviest parts first while the payload is past its size
    size = _size(call)
    for k in HEAVY:
        if _state["size"] + size <= _limits["size"]:
            break
        if k in call:
            del call[k]
            if "size" not in call["capped"]:
                call["capped"].append("size")
            size = _size(call)
    _state["size"] += size
