"""
Sampling, Python side: pick the path, split leaky batches and wrap the result. Also fold a
machine's records into detection events.
"""

from __future__ import annotations

import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from functools import partial

import numpy as np

from . import _abi, _core
from ._seed import derive
from ._status import warn_gpu
from ._util import Check, intp
from .circuit import csr
from .shots import Shots, Truth


def sample(
    circuit,
    shots: int,
    seed: int | None = None,
    truth: bool = False,
    records: bool | None = None,
    device: str | None = None,
):
    """
    `Circuit.sample` -> `Shots`, on the frame path when the program allows it, the leaky split when it has leakage, else
    the per-shot path.
    """
    Check.one_of(device, "device", (None, "auto", "cpu", "gpu"), "Pass device='auto'.")
    n = int(shots)
    if n != shots or n < 0:
        Check.fail(
            "shots", "be a whole number, 0 or more", shots, "Pass a whole number of shots, as circuit.sample(1000)."
        )
    Check.one_of(records, "records", (None, True, False))
    if getattr(circuit, "_initial", None) is not None:
        if truth:
            Check.fail("truth", "be False for a circuit with initial bitstrings", truth,
                       "Sample each bitstring's circuit on its own for its truth.")  # fmt: skip

        return _mixed(circuit, n, seed, lambda c, m, s: sample(c, m, s, False, records, device))

    program = circuit.program()
    given = _clock(circuit, n, seed)
    if program.has_leak and not truth:
        # what the frame refuses (peeks, gates that fail) goes to the leaky split before any shot runs
        try:
            raw = _core.frame_sample(
                program,
                n,
                derive(seed, "sample"),
                records=records is not False,
                detectors=True,
                observables=True,
                truth=False,
                **_given(given),
                device=device,
            )
        except _core.Unsupported:
            raw = _split(program, n, seed, records, truth, given, device)
    elif program.has_leak:
        raw = _split(program, n, seed, records, truth, given, device)
    else:
        raw = _call(program, n, derive(seed, "sample"), records, truth, given, device)[0]
    t = Truth._from_raw(raw["truth"], n, program.n_marks, program.n_qubits, program.n_chains) if truth else None
    warn_gpu()

    return Shots._from_raw(circuit, raw, n, truth=t)


def tilted(circuit, shots: int, seed: int, tilt: float, device: str | None = None):
    """
    `sample`'s detectors and observables on the frame path with every fault site's odds of a fault times `tilt` ->
    (`Shots`, uint32 base faults per shot, uint32 excess faults hidden chains fired per shot). Raises `Unsupported`
    where the frame does not hold the program.
    """
    program = circuit.program()
    given = _clock(circuit, shots, seed)
    raw = _core.frame_tilted(program, shots, derive(seed, "sample"), tilt, **_given(given), device=device)
    raw = _redo(program, raw, shots, derive(seed, "sample"), given=given, device=device)

    return (
        Shots._from_raw(circuit, raw, shots),
        _abi.from_bytes(raw["faults"], np.uint32),
        _abi.from_bytes(raw["excess"], np.uint32),
    )


def coupled(circuit, shots: int, seed: int | None = None, records: bool | None = None, device: str | None = None):
    """
    `sample` on common random numbers, for fitting by simulation: the same seed at slightly other rates gives almost the
    same shots. Every coin is a stream of its own, the shots it strikes only grow with its rate, and there is no truth.
    """
    n = int(shots)
    if n != shots or n < 0:
        Check.fail(
            "shots", "be a whole number, 0 or more", shots, "Pass a whole number of shots, as circuit.sample(1000)."
        )
    Check.one_of(records, "records", (None, True, False))
    Check.one_of(device, "device", (None, "auto", "cpu", "gpu"), "Pass device='auto'.")
    if getattr(circuit, "_initial", None) is not None:
        return _mixed(circuit, n, seed, lambda c, m, s: coupled(c, m, s, records, device))

    program, rec = circuit.program(), records is not False
    given, seed = _clock(circuit, n, seed), derive(seed, "sample")
    if program.has_leak:
        try:
            raw = _core.frame_coupled(program, n, seed, records=rec, **_given(given), device=device)
            warn_gpu()

            return Shots._from_raw(circuit, raw, n)
        except _core.Unsupported:
            pass
    if program.has_leak and _core.shot_leak_candidate_probability(program) < 1.0:
        raw = _coupled(program.without_leak(), n, seed, rec, given, device)
        slow = _core.shot_coupled(
            program, n, seed, records=rec, only_leak_candidates=True, **_given(given), device=device
        )
        raw = _put(program, raw, n, _abi.from_bytes(slow["rows"], np.uint32), slow, rec)
    else:
        raw = _coupled(program, n, seed, rec, given, device)
    warn_gpu()

    return Shots._from_raw(circuit, raw, n)


def _variant(circuit, k: int) -> tuple:
    from .circuit import Circuit

    states = circuit._initial[0]
    key = ("initial", len(circuit.instructions), states.tobytes(), k)
    hit = circuit._shared.get(key)
    if hit is None:
        ones = np.flatnonzero(states[k]).tolist()
        v = Circuit(circuit.num_qubits)
        if ones:
            v.X(*ones).tick()
        shift = len(v.instructions)
        for name, targets, arg in circuit.instructions:
            v.append(name, targets, arg)
        v.detectors, v.observables, v.detector_coords = circuit.detectors, circuit.observables, circuit.detector_coords
        v.delays = {row + shift: s for row, s in circuit.delays.items()}
        flips = np.array(v._run(0).record, np.uint8) ^ np.array(circuit._run(0).record, np.uint8)
        hit = circuit._shared[key] = (v, flips)

    return hit


def _mixed(circuit, shots: int, seed, draw):
    states, shares = circuit._initial
    counts = np.floor(shares * shots).astype(np.int64)
    counts[np.argsort(counts - shares * shots, kind="stable")[: shots - counts.sum()]] += 1
    parts = []
    for k in [k for k in range(len(states)) if counts[k]] or [0]:
        v, flips = _variant(circuit, k)
        for x in circuit.noises:
            v = v.noise(x)
        part = draw(v, int(counts[k]), derive(seed, "initial", k))
        if "records" in part._packed:
            part._packed["records"] = part._packed["records"] ^ np.packbits(flips, bitorder="little")
        parts.append(part)
    out = Shots(circuit)
    for name in set.intersection(*(set(p._packed) - {"lost"} for p in parts)):
        out._packed[name] = np.concatenate([p._packed[name] for p in parts])
    if any("lost" in p._packed for p in parts):
        width = (circuit.num_measurements + 7) // 8
        out._packed["lost"] = np.concatenate(
            [p._packed.get("lost", np.zeros((len(p), width), np.uint8)) for p in parts]
        )
    if any(p._weights is not None for p in parts):
        out._weights = np.concatenate([p.weights for p in parts])
    out._shots, out.initial = int(shots), np.repeat(np.arange(len(states)), counts)

    return out


def _coupled(program, shots: int, seed: int, records: bool, given, device: str | None = None) -> dict:
    if program.path() == "shot":
        return _core.shot_coupled(program, shots, seed, records=records, **_given(given), device=device)

    raw = _core.frame_coupled(program, shots, seed, records=records, **_given(given), device=device)
    idx = _abi.from_bytes(raw["redo"], np.uint32)
    if len(idx):
        again = _core.shot_coupled_replay(
            program,
            raw["redo"],
            raw["redo_ptr"],
            raw["redo_faults"],
            seed,
            records=records,
            **_given(given, idx),
            device=device,
        )
        raw = _put(program, raw, shots, idx, again, records)

    return raw


def _put(program, raw: dict, shots: int, idx: np.ndarray, part: dict, records: bool) -> dict:
    out = dict(raw)
    for name, bits in (("detectors", program.n_detectors), ("observables", program.n_observables)) + (
        (("records", program.n_records),) if records else ()
    ):
        tab = _abi.table(raw[name], shots, bits).copy()
        tab[idx] = _abi.table(part[name], len(idx), bits)
        out[name] = tab.tobytes()
    gone = _abi.table(part.get("lost", b""), len(idx), program.n_records)
    if gone is not None and gone.any():
        lost = _abi.table(raw.get("lost", b""), shots, program.n_records)
        lost = np.zeros((shots, _abi.width(program.n_records)), np.uint8) if lost is None else lost.copy()
        lost[idx] = gone
        out["lost"] = lost.tobytes()
    if part["weights"]:
        w = _abi.from_bytes(raw["weights"], np.float64).copy() if raw["weights"] else np.ones(shots)
        w[idx] = _abi.from_bytes(part["weights"], np.float64)
        out["weights"] = w.tobytes()

    return out


def _clock(circuit, shots: int, seed):
    clocks = getattr(circuit.sites, "clocks", ())
    if not clocks:
        return None

    rng = np.random.default_rng(derive(seed, "clock"))

    return np.array([c for c, _p in clocks], np.uint32), np.stack([p.states(shots, rng) for _c, p in clocks], axis=1)


def _given(given, rows=None) -> dict:
    if given is None:
        return {}

    chains, states = given

    return {
        "given_chains": chains.tobytes(),
        "given_states": np.ascontiguousarray(states if rows is None else states[rows]).tobytes(),
    }


def _call(program, shots: int, seed: int, records, truth: bool, given=None, device: str | None = None):
    sampler = _core.shot_sample if program.path() == "shot" else _core.frame_sample
    raw = sampler(
        program,
        shots,
        seed,
        records=records is not False,
        detectors=True,
        observables=True,
        truth=truth,
        **_given(given),
        device=device,
    )

    if program.path() != "shot":
        raw = _redo(program, raw, shots, seed, truth, records is not False, given, device)

    return raw, records is not False


def _redo(
    program,
    raw: dict,
    shots: int,
    seed: int,
    truth: bool = False,
    records: bool = False,
    given=None,
    device: str | None = None,
) -> dict:
    # the frame cannot apply a failing gate's Clifford branch, so the shots it struck are replayed
    idx = _abi.from_bytes(raw["redo"], np.uint32)
    if len(idx):
        again = _core.shot_replay(
            program,
            raw["redo_ptr"],
            raw["redo_faults"],
            derive(seed, "redo"),
            records=records,
            truth=truth,
            **_given(given, idx),
            device=device,
        )
        tables = (("detectors", program.n_detectors), ("observables", program.n_observables))
        for name, bits in tables + ((("records", program.n_records),) if records else ()):
            tab = _abi.table(raw[name], shots, bits).copy()
            tab[idx] = _abi.table(again[name], len(idx), bits)
            raw[name] = tab.tobytes()
        if truth:
            raw["truth"] = _retruth(program, raw["truth"], again["truth"], idx.astype(np.int64), shots)

    return raw


def _retruth(program, old: dict, new: dict, idx: np.ndarray, shots: int) -> dict:
    # a replay pins only the noise sites: record flips, coins and chain steps are drawn afresh
    marks, w, chains = program.n_marks, _abi.width(program.n_qubits), program.n_chains
    out = dict(old)
    for key, shape in (("fx", (marks, w)), ("fz", (marks, w)), ("states", (marks, chains))):
        tab = _abi.from_bytes(old[key], np.uint8, (shots, *shape)).copy()
        tab[idx] = _abi.from_bytes(new[key], np.uint8, (len(idx), *shape))
        out[key] = tab.tobytes()
    flips = _abi.from_bytes(old["flips"], np.uint32, (-1, 2)).astype(np.int64)
    add = _abi.from_bytes(new["flips"], np.uint32, (-1, 2)).astype(np.int64)
    add[:, 0] = idx[add[:, 0]]
    flips = np.concatenate([flips[~np.isin(flips[:, 0], idx)], add])
    out["flips"] = _abi.to_bytes(flips[np.lexsort((flips[:, 1], flips[:, 0]))], np.uint32)
    lost = _abi.from_bytes(old["lost"], np.uint32).astype(np.int64)
    again = idx[_abi.from_bytes(new["lost"], np.uint32).astype(np.int64)]
    out["lost"] = _abi.to_bytes(np.union1d(lost[~np.isin(lost, idx)], again), np.uint32)

    return out


def _split(program, shots: int, seed, records, truth: bool, given=None, device: str | None = None) -> dict:
    q = _core.shot_leak_candidate_probability(program)
    if q >= 1.0:
        return _call(program, shots, derive(seed, "sample"), records, truth, given, device)[0]

    rng = np.random.default_rng(derive(seed, "split"))
    slow = int(rng.binomial(shots, q))
    order = rng.permutation(shots)
    back = np.argsort(order)
    # both parts run at once (each call drops the GIL), or in turn under Pyodide, which cannot start a thread
    leaky = partial(
        _core.shot_sample, program, slow, derive(seed, "sample", "leaky"), records=records is not False,
        detectors=True, observables=True, truth=truth, only_leak_candidates=True, **_given(given, back[:slow]), device=device,
    )  # fmt: skip
    with nullcontext() if sys.platform == "emscripten" else ThreadPoolExecutor(1) as pool:
        leaky = pool.submit(leaky) if pool else leaky()
        rest = None if given is None else (given[0], given[1][back[slow:]])
        fast = _call(program.without_leak(), shots - slow, derive(seed, "sample"), records, truth, rest, device)[0]
        leaky = leaky.result() if pool else leaky

    return _merge(program, [(leaky, slow), (fast, shots - slow)], order, truth)


def _merge(program, parts, order, truth: bool) -> dict:
    out = {}
    for name, bits in (
        ("records", program.n_records),
        ("detectors", program.n_detectors),
        ("observables", program.n_observables),
    ):
        tabs = [_abi.table(raw[name], n, bits) for raw, n in parts]
        out[name] = b"" if any(t is None for t in tabs) else _abi.to_bytes(np.concatenate(tabs)[order], np.uint8)

    gone = [_abi.table(raw.get("lost", b""), n, program.n_records) for raw, n in parts]
    out["lost"] = b""
    if any(t is not None and t.any() for t in gone):
        w = _abi.width(program.n_records)
        gone = [np.zeros((n, w), np.uint8) if t is None else t for t, (_raw, n) in zip(gone, parts)]
        out["lost"] = _abi.to_bytes(np.concatenate(gone)[order], np.uint8)

    ws = [raw["weights"] for raw, _n in parts]
    out["weights"] = b""
    if any(ws):
        w = [_abi.from_bytes(b, np.float64) if b else np.ones(n) for b, (_raw, n) in zip(ws, parts)]
        out["weights"] = _abi.to_bytes(np.concatenate(w)[order], np.float64)
    out["truth"] = _merge_truth(program, [(raw["truth"], n) for raw, n in parts], order) if truth else None

    return out


def _merge_truth(program, parts, order) -> dict:
    marks, w, chains = program.n_marks, _abi.width(program.n_qubits), program.n_chains
    count, faults, fx, fz, states, leaks, lost, flips = [], [], [], [], [], [], [], []
    off = 0
    for t, n in parts:
        count.append(np.diff(_abi.from_bytes(t["fault_ptr"], np.uint64).astype(np.int64)))
        faults.append(_abi.from_bytes(t["faults"], np.uint32, (-1, 2)))
        fx.append(_abi.from_bytes(t["fx"], np.uint8, (n, marks, w)))
        fz.append(_abi.from_bytes(t["fz"], np.uint8, (n, marks, w)))
        states.append(_abi.from_bytes(t["states"], np.uint8, (n, marks, chains)))
        lk = _abi.from_bytes(t["leaks"], np.uint64, (-1, 4)).astype(np.int64)
        lk[:, 0] += off
        leaks.append(lk)
        lost.append(_abi.from_bytes(t["lost"], np.uint32).astype(np.int64) + off)
        fl = _abi.from_bytes(t["flips"], np.uint32, (-1, 2)).astype(np.int64)
        fl[:, 0] += off
        flips.append(fl)
        off += n

    count = np.concatenate(count)
    start = np.cumsum(count) - count
    new = count[order]
    ptr = np.concatenate(([0], np.cumsum(new)))
    rows = np.concatenate(faults)[np.arange(ptr[-1]) + np.repeat(start[order] - ptr[:-1], intp(new))]
    back = np.argsort(order)
    lk = np.concatenate(leaks)
    lk[:, 0] = back[lk[:, 0]]
    lk = lk[np.argsort(lk[:, 0], kind="stable")]
    fl = np.concatenate(flips)
    fl[:, 0] = back[fl[:, 0]]
    fl = fl[np.lexsort((fl[:, 1], fl[:, 0]))]

    return {
        "fault_ptr": _abi.to_bytes(ptr, np.uint64),
        "faults": _abi.to_bytes(rows, np.uint32),
        "fx": _abi.to_bytes(np.concatenate(fx)[order], np.uint8),
        "fz": _abi.to_bytes(np.concatenate(fz)[order], np.uint8),
        "leaks": _abi.to_bytes(lk, np.uint64),
        "states": _abi.to_bytes(np.concatenate(states)[order], np.uint8),
        "lost": _abi.to_bytes(np.sort(back[np.concatenate(lost)]), np.uint32),
        "flips": _abi.to_bytes(fl, np.uint32),
    }


def fold(circuit, records):
    """
    Packed records (shots, ceil(n_records / 8)) -> packed (detectors, observables): each detector's record parity XOR
    its noiseless parity. This is how real records become detection events.
    """
    obs = _groups(circuit, "observables")
    key = ("fold", len(circuit.instructions), len(circuit.detectors), len(circuit.observables))
    ref = circuit._shared.get(key)
    dead = _sure_off(circuit)
    if dead is not None:
        from .simulator import Simulator

        sim = Simulator(circuit.num_qubits, 0)
        sim._t.run_ops(dead.program().arrays()["ops"])
        one = np.array(sim.record, dtype=np.uint8).reshape(1, -1)
        ref = (_parity(one, circuit.detectors), _parity(one, obs))
    elif ref is None:
        # any noiseless shot will do: a detector's parity is the same in all of them
        one = np.array(circuit._run(0).record, dtype=np.uint8).reshape(1, -1)
        ref = circuit._shared[key] = (_parity(one, circuit.detectors), _parity(one, obs))
    bits = _abi.unpack(records, circuit.num_measurements)

    return tuple(
        np.packbits(_parity(bits, groups) ^ r, axis=1, bitorder="little")
        for groups, r in zip((circuit.detectors, obs), ref)
    )


def _sure_off(circuit):
    from .noise.off import Off

    def sure(p):
        return {k: 1.0 for k, v in p.items() if v > 0.5} if isinstance(p, dict) else (1.0 if p > 0.5 else None)

    out = circuit.bare()
    for noise in getattr(circuit, "noises", ()):
        offs = [p.set(p=sure(p.params["p"])) for p in noise.pieces if isinstance(p, Off) and sure(p.params["p"])]
        if offs:
            out = out.noise(noise._with(offs))

    return out if out.noises else None


def _groups(circuit, name: str) -> list:
    if name == "detectors":
        return circuit.detectors

    obs: list[list] = [[] for _ in range(1 + max((index for index, _recs in circuit.observables), default=-1))]
    for index, recs in circuit.observables:
        obs[index] += recs

    return obs


def touched(circuit, lost: np.ndarray, name: str) -> np.ndarray:
    """
    (shots, records) bit mask of lost records -> (shots, n) uint8: 1 where a detector
    (`name` "detectors") or an observable ("observables") names a lost record.
    """
    return _parity(lost, _groups(circuit, name), np.bitwise_or)


def _parity(bits: np.ndarray, groups, fold=np.bitwise_xor) -> np.ndarray:
    ptr, flat = csr(groups)
    # a zero column at the end keeps every start in range for reduceat
    cols = np.concatenate([bits[:, flat], np.zeros((len(bits), 1), np.uint8)], axis=1)
    out = fold.reduceat(cols, intp(ptr[:-1]), axis=1)
    out[:, ptr[1:] == ptr[:-1]] = 0  # reduceat gives an empty group its next column

    return out
