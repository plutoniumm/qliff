"""
What the rewrites share: a circuit rebuilt with instructions put in, its output error by sampling on common seeds
against the ideal (by `target`), and the guard that a rewrite keeps the ideal output law and the distance.
"""

from __future__ import annotations

import numpy as np

from ..._util import Check, see
from ...both import Both
from ...circuit import Circuit
from ...devices.base import Device
from ...noise.base import K_MEAS, MR, Layout, M
from .score import _TARGETS, Rates, _both, _same_law

DECODERS = ("mwpm", "correlated")


def bare(noisy):
    """
    (the circuit with no noise, the noises it had) of a noisy circuit.
    """
    return noisy.bare(), noisy.noises


def dressed(circuit, noises):
    """
    `circuit` with `noises` attached, in order.
    """
    for n in noises:
        circuit = circuit.noise(n)

    return circuit


def rebuilt(circuit, put: dict) -> tuple[Circuit, dict]:
    """
    `circuit` (no noise) with `put[row]`, a list of (gate, targets, delay or None), appended after instruction `row`
    -> (the new circuit, {(row, k): its row}). Records, detectors and observables are kept: nothing put in is a read.
    """
    out, where, old = Circuit(circuit.num_qubits), {}, getattr(circuit, "delays", {})

    def add(row):
        for k, (name, targets, late) in enumerate(put.get(row, ())):
            out.append(name, targets)
            if late is not None:
                out.delay(late)
            where[row, k] = len(out.instructions) - 1

    add(-1)
    for i, (name, targets, arg) in enumerate(circuit.instructions):
        if name == "TICK":
            out.tick(arg)
        else:
            out.append(name, targets, arg)
        if i in old:
            out.delay(old[i])
        add(i)
    out.detectors, out.observables = [tuple(d) for d in circuit.detectors], list(circuit.observables)
    out.detector_coords = list(circuit.detector_coords)

    return out, where


def layout_of(layout) -> Layout:
    """
    The `Layout` of a rewrite's `layout=`: a Device with a layout, a Layout, or coupler pairs.
    """
    if isinstance(layout, Device):
        if layout.layout is None:
            Check.fail(
                "layout",
                "be a Device with a layout, a Layout, or a list of couplers",
                layout.name,
                "Pass layout=[(0, 1), (1, 2)] with the device's couplers." + see("rewrite#add-qubits-from-the-chip"),
            )

        return layout.layout

    if isinstance(layout, Layout):
        return layout

    edges = [tuple(int(q) for q in e) for e in layout]

    return Layout(1 + max(max(e) for e in edges), edges)


def laid(noisy):
    """
    The schedule of a noisy circuit with its device's seats (`schedule` leaves the chip to the device's lowering).
    """
    import dataclasses

    from ..._lower import _attached, schedule

    s, chip = schedule(noisy), _attached(noisy, noisy.num_qubits)[3]

    return s if chip is None else dataclasses.replace(s, chip=np.asarray(chip, np.uint32))


def layers(s) -> tuple[np.ndarray, np.ndarray]:
    """
    (start, end) in seconds of each layer of a schedule, from its ops (an empty layer: nan).
    """
    n = int(s.layer.max()) + 1 if s.num_ops else 0
    t0, t1 = np.full(n, np.inf), np.full(n, -np.inf)
    np.minimum.at(t0, s.layer, s.t0)
    np.maximum.at(t1, s.layer, s.t0 + s.dt)

    return np.where(np.isfinite(t0), t0, np.nan), np.where(np.isfinite(t1), t1, np.nan)


def coupled(s) -> np.ndarray:
    """
    Circuit qubit x circuit qubit: True where the layout couples them.
    """
    near = s.layout.distance("graph")[np.ix_(s.chip, s.chip)] == 1
    np.fill_diagonal(near, False)

    return near


def reads(s) -> np.ndarray:
    """
    The op rows of a schedule that read a qubit (M, MR).
    """
    return np.flatnonzero((s.kind == K_MEAS) & np.isin(s.code, (M, MR)))


def wrong(noisy, shots: int, seed: int, target: str = "outputs") -> dict:
    """
    {scorer: per-shot weight of an output error} of `shots` shots against the ideal (weights 1 unless signed), a sampled
    stand-in for `score`. "outputs" reads the observables (decoded by mwpm and correlated when the circuit has
    detectors, raw without, and every fixed parity without observables), and "distribution" flags any broken fixed
    parity, so it misses a law that stays on its support but leans.
    """
    from ... import decoders
    from .._parity import detect

    if target not in _TARGETS[:2]:
        raise ValueError(
            f"target must be one of 'outputs', 'distribution' to sample, got {target!r}. Pass target='outputs'."
        )
    qec = bool(len(noisy.detectors) and noisy.observables and target == "outputs")
    c = noisy if len(noisy.detectors) else detect(noisy)
    s = c.sample(shots, seed=seed)
    w = s.weights if s.weighted else np.ones(len(s))
    if qec:
        return {d: w * getattr(decoders, d)(s).wrong for d in DECODERS}

    ideal = c.bare().sample(1, seed=0)
    keys = ("observables",) if target == "outputs" and c.observables else ("detectors", "observables")
    bad = np.zeros(len(s), bool)
    for k in keys:
        if getattr(s, k).shape[1]:
            bad |= np.any(getattr(s, k) != getattr(ideal, k)[:1], axis=1)

    return {"raw": w * bad}


def tried(rewrite, base: dict, shots: int, seed: int, target: str) -> dict:
    """
    The `gain` of `rewrite()` (a noisy circuit) over `base`, or {"refused": why} when the rewrite or its noise fails to
    compile. A rewrite the model cannot run is not taken.
    """
    try:
        return gain(base, wrong(rewrite(), shots, seed, target))
    except ValueError as e:
        return {"refused": str(e)[:300]}


def rate(x: np.ndarray) -> list:
    """
    [mean, its standard error] of per-shot values.
    """
    return [float(x.mean()), float(x.std(ddof=1) / np.sqrt(len(x)))]


def gain(before: dict, after: dict) -> dict:
    """
    Per scorer: `Rates` of the output error before (a) and after (b), and the gain a - b with its error bar, read
    shot by shot on the same seeds (common random numbers: the difference's spread, not the sum of the two).
    """
    return {d: Rates(*rate(before[d]), *rate(after[d]), *rate(before[d] - after[d])) for d in before}


def averaged(g: dict) -> tuple[float, float]:
    """
    (gain, error bar) of a `gain` averaged over its scorers: what a rewrite is chosen by (refused: no gain).
    """
    if "refused" in g:
        return 0.0, float("inf")

    v = np.array([(g[d].diff, g[d].ediff) for d in g])

    return float(v[:, 0].mean()), float(np.sqrt((v[:, 1] ** 2).mean()))


def sampled(choose, circuit, noise, target: str, shots: int, seed: int, margin: float) -> tuple:
    """
    A rewrite chosen by sampling: `choose(noisy, shots, seed, margin, target)` on `circuit` (or a Both) under its
    own noise plus `noise` -> (the rewritten circuit, with its own noise only, rows).
    """
    if isinstance(circuit, Both):
        return _both(lambda c, n, *a: sampled(choose, c, n, *a), circuit, noise, target, shots, seed, margin)

    if noise is None:
        return choose(circuit, shots, seed, margin, target)

    out, rows = choose(circuit.noise(noise), shots, seed, margin, target)

    return dressed(out.bare(), circuit.noises), rows


def kept(before, after) -> dict:
    """
    That `after` keeps `before`'s ideal output law (`_same_law`: detectors and observables keep their values and
    meaning), and that its distance (graphlike, of the noisy circuits) is not lower.
    """
    from ..faults import distance

    same = _same_law(before, after)
    d0 = d1 = None
    if len(before.detectors) and before.observables:
        d0, d1 = (
            None if d is None else int(d.weight)
            for d in (distance(before, method="graph"), distance(after, method="graph"))
        )

    return {
        "same": bool(same),
        "distance": [d0, d1],
        "ok": bool(same) and (d0 is None or (d1 is not None and d1 >= d0)),
    }
