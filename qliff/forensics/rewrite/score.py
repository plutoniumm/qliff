"""
The shared score of a rewrite, for any Clifford circuit (`score`), by target: "outputs" (the chance any named output
comes out wrong), "distribution" (the chance the whole output law changes), or "cost" (gates, depth, duration).
`confirm` samples two circuits on the same seeds and decodes them.
"""

from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np

from ... import _abi
from ..._lower import schedule
from ...both import Both, at
from ...circuit import Circuit
from ...decoders import correlated, mwpm
from ...pauli import as_observable
from ...simulator import CLIFFORD_OPS, GATES_1, GATES_2
from ..._util import Check, see
from ..faults import budget, distance, malignant
from ..faults.leaks import SHOTS as DRAWS
from ..faults.malignant import _wrong

SAMPLES = 1 << 20
SHOTS = 1 << 17
_TARGETS = ("outputs", "distribution", "cost")


def _split(circuit, noise):
    parts = [*circuit.noises, *([] if noise is None else [noise])]
    total = parts[0] if parts else None
    for p in parts[1:]:
        total = total + p

    return circuit.bare(), total, tuple(circuit.noises)


def _dressed(circuit, noises):
    for n in noises:
        circuit = circuit.noise(n)

    return circuit


def _both(rewrite, circuit, *args, **options) -> tuple:
    out = {
        b: rewrite(c, *(at(v, b) for v in args), **{k: at(v, b) for k, v in options.items()})
        for b, c in circuit.items()
    }

    return Both({b: o[0] for b, o in out.items()}), Both({b: o[1] for b, o in out.items()})


class Score(NamedTuple):
    """
    The score of one circuit for one target: its chance of a wrong output, and what it costs. `score` returns one, and
    the fields from `weight` to `over2` are None for a circuit with no detectors.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.forensics.rewrite import score
    from qliff.noise import Depolarize, Readout

    ghz = Circuit(3).H(0).CX(0, 1).CX(1, 2).M(0, 1, 2).observable(0, -1, -2)
    s = score(ghz, Depolarize(2e-3) + Readout(5e-3))
    print(f"{s.value:.4f}", s.gates, s.gates2, s.depth)
    ```
    """

    value: float
    """`float`: what a search lowers: `rate`, else `sampled`, for "outputs" and "distribution", and `depth` for "cost"."""
    rate: float | None
    """`float` or None: the leading-order chance the target comes out wrong, from the fault sets the decoder gets wrong."""
    error: float
    """`float`: the sampling error of `rate` (0 when every set is counted whole)."""
    sampled: float | None
    """`float` or None: the chance the target comes out wrong, from shots."""
    serror: float
    """`float`: the error of `sampled`."""
    weight: int | None
    """`int` or None: the most faults in a set counted for `rate`, ceil(distance / 2)."""
    distance: int | None
    """`int` or None: the circuit's fault distance (`distance` of its `Dem`)."""
    mean: float | None
    """`float` or None: the mean number of detectors each mechanism of the `Dem` flips."""
    most: int | None
    """`int` or None: the most detectors one mechanism flips."""
    over2: float | None
    """`float` or None: the share of mechanisms that flip more than two detectors."""
    gates: int
    """`int`: the gates, a two-qubit gate counted once per pair."""
    gates2: int
    """`int`: the two-qubit gates."""
    depth: int
    """`int`: the layers of the circuit's schedule."""
    duration: float
    """`float` (seconds): how long the schedule runs."""


class Rates(NamedTuple):
    """
    Two circuits' error rates on the same seeds with their error bars, and the paired difference a - b. `confirm`
    returns these, and the paired difference cancels the noise the two share, so `ediff` is often smaller than `ea`.

    **Example**

    ```python run
    from qliff.forensics.rewrite import Rates

    r = Rates(0.012, 0.001, 0.010, 0.001, 0.002, 0.0004)
    print(r.diff > 2 * r.ediff)
    ```
    """

    a: float
    """`float`: the rate of the first circuit."""
    ea: float
    """`float`: the error bar of `a`."""
    b: float
    """`float`: the rate of the second circuit."""
    eb: float
    """`float`: the error bar of `b`."""
    diff: float
    """`float`: the paired difference a - b, shot by shot. Above 0 means the second circuit does better."""
    ediff: float
    """`float`: the error bar of `diff`."""


def _copy(circuit, observables, detectors=(), tick: bool = False) -> Circuit:
    c = Circuit(circuit.num_qubits)
    for row in circuit.instructions:
        c.append(*row)
    if tick:
        c.tick()
    c.detectors, c.observables = [tuple(t) for t in detectors], [(i, tuple(t)) for i, t in enumerate(observables)]
    c.detector_coords = list(circuit.detector_coords) if detectors is circuit.detectors else []

    return c


def law(circuit) -> tuple:
    """
    Give the ideal output law of a circuit's reads, which is uniform over an affine space. Two circuits with the same
    law read the same records with the same chances, noiselessly, and the circuit's noise is left out.

    **Parameters**

    - `circuit` (Circuit): the circuit.

    **Returns**

    `tuple`: (basis, offset). `basis` is the reduced GF(2) basis of the space as ints, bit `r` for record `r`, and
    `offset` is the reduced offset, an int. With no reads, the final state's canonical stabilizers as strings.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.forensics.rewrite import law

    ghz = Circuit(3).H(0).CX(0, 1).CX(1, 2).M(0, 1, 2)
    print(law(ghz), law(Circuit(2).H(0).CX(0, 1)))
    ```
    """
    m = circuit.num_measurements
    clean = Circuit(circuit.num_qubits)
    for name, targets, arg in circuit.instructions:
        if name in CLIFFORD_OPS:
            clean.append(name, targets, arg)
    if not m:
        return tuple(clean.run().canon())

    # a direction of the span is missed with probability 2^-64
    r = clean.sample(m + 64, seed=0, records=True).records.astype(np.uint8)
    w = 1 << np.arange(m, dtype=object)
    rows = [int((row * w).sum()) for row in r ^ r[0]]
    basis = _rref(rows)

    return basis, _reduce(basis, int((r[0] * w).sum()))


def _same_law(a, b) -> bool:
    return a.num_measurements == b.num_measurements and law(a) == law(b)


def _rref(rows: list[int]) -> tuple[int, ...]:
    # reduced row echelon form, unique per span, so two laws compare with ==
    piv: dict[int, int] = {}
    for cur in rows:
        while cur:
            lead = cur.bit_length() - 1
            if lead not in piv:
                piv[lead] = cur
                break
            cur ^= piv[lead]
    out: dict[int, int] = {}
    for lead in sorted(piv):
        r = piv[lead]
        for low, row in out.items():
            if r >> low & 1:
                r ^= row
        out[lead] = r

    return tuple(out[k] for k in sorted(out))


def _reduce(basis: tuple[int, ...], v: int) -> int:
    for row in basis:
        if v >> (row.bit_length() - 1) & 1:
            v ^= row

    return v


def _fixed_parities(basis: tuple[int, ...], m: int) -> list[tuple]:
    pivots = {row.bit_length() - 1: row for row in basis}
    out = []
    for f in range(m):
        if f in pivots:
            continue
        out.append((f, *[p for p, row in pivots.items() if row >> f & 1]))

    return out


def _drawn(dem, decoder, w: int, samples: int, seed: int) -> tuple[float, float]:
    # w mechanisms drawn in proportion to p: a distinct set S comes w! prod(p) / P^w of the time, so the bad sets' rate
    # is P^w / w! times the share of draws that are bad and distinct. Leaks are not drawn.
    p = dem.p
    P = float(p.sum())
    if P == 0.0:
        return 0.0, 0.0

    h, _, obs = dem.check_matrix()
    D1, O1 = _abi.pack(h.T), _abi.pack(obs.T)
    idx = np.random.default_rng(seed).choice(len(p), size=(samples, w), p=p / P)
    distinct = np.all(np.diff(np.sort(idx, axis=1), axis=1) > 0, axis=1)
    bad = _wrong(dem, dem, decoder, np.bitwise_xor.reduce(D1[idx], axis=1), np.bitwise_xor.reduce(O1[idx], axis=1))
    f, c = float(np.mean(bad & distinct)), P**w / math.factorial(w)

    return c * f, c * math.sqrt(f * (1.0 - f) / samples)


def _decoded(noisy, decoder, samples: int, seed: int, draws: int) -> tuple:
    found = distance(noisy.dem())  # the Pauli distance: the leak one is a slow MILP on large circuits
    far = None if found is None else int(found.weight)
    w = 0 if far is None else (far + 1) // 2
    rate = sum(
        budget(noisy, malignant(noisy, decoder, weight=k, shots=draws), shots=draws).rate
        for k in range(1, min(w, 2) + 1)
    )
    error = 0.0
    if w > 2:
        # weights 3 to w - 1 are skipped: a min-weight decoder corrects them, except a split hyperedge
        drawn, error = _drawn(noisy.dem(), decoder, w, samples, seed)
        rate += drawn

    return float(rate), float(error), w, far


def _paulis(outputs, n: int) -> np.ndarray:
    rows = []
    for o in outputs:
        p = as_observable(o.lstrip("+-i") if isinstance(o, str) else o)
        x, z = np.zeros(n, np.uint8), np.zeros(n, np.uint8)
        x[: len(p.x)], z[: len(p.z)] = p.x, p.z
        rows.append(np.concatenate([x, z]))

    return np.asarray(rows, dtype=np.uint8).reshape(-1, 2 * n)


def _rate(bad: np.ndarray) -> tuple[float, float]:
    return (float(bad.mean()), float(bad.std() / math.sqrt(len(bad)))) if len(bad) else (0.0, 0.0)


def _weighed(shots, bad: np.ndarray) -> np.ndarray:
    return bad * shots.weights if shots.weighted else bad.astype(np.float64)


def _bad_frames(circuit, noise, paulis: np.ndarray, shots: int, seed: int) -> np.ndarray:
    n = circuit.num_qubits
    sh = _copy(circuit, (), tick=True).noise(noise).sample(shots, seed=seed, truth=True)
    t = sh.truth
    fx = np.unpackbits(t.fx[:, -1, :], axis=1, bitorder="little")[:, :n].astype(np.int64)
    fz = np.unpackbits(t.fz[:, -1, :], axis=1, bitorder="little")[:, :n].astype(np.int64)
    # a frame X^a Z^b anticommutes with X^x Z^z iff a.z + b.x is odd

    return _weighed(
        sh, np.any((fx @ paulis[:, n:].T.astype(np.int64) + fz @ paulis[:, :n].T.astype(np.int64)) & 1, axis=1)
    )


def _bad_reads(circuit, noise, parities: list, shots: int, seed: int) -> np.ndarray:
    m = circuit.num_measurements
    if not parities:
        return np.zeros(shots)

    basis, offset = law(circuit)
    H = np.zeros((m, len(parities)), np.int64)
    for j, t in enumerate(parities):
        H[list(t), j] ^= 1
    want = (_bits(offset, m).astype(np.int64) @ H) & 1
    sh = circuit.noise(noise).sample(shots, seed=seed, records=True)

    return _weighed(sh, np.any(((sh.records.astype(np.int64) @ H) & 1) != want, axis=1))


def _bits(v: int, m: int) -> np.ndarray:
    return np.array([v >> i & 1 for i in range(m)], dtype=np.uint8)


def _named(circuit, target: str, outputs):
    if target == "distribution":
        found = law(circuit)
        if not circuit.num_measurements:
            return "paulis", _paulis(found, circuit.num_qubits)

        return "parities", _fixed_parities(found[0], circuit.num_measurements)

    if outputs is None:
        return "observables", None

    if len(outputs) and isinstance(outputs[0], str):
        return "paulis", _paulis(outputs, circuit.num_qubits)

    return "parities", [tuple(t) for t in outputs]


def _bad(circuit, noise, target: str, outputs, shots: int, seed: int) -> np.ndarray:
    kind, named = _named(circuit, target, outputs)
    if kind == "paulis":
        return _bad_frames(circuit, noise, named, shots, seed)

    if kind == "parities":
        return _bad_reads(circuit, noise, named, shots, seed)

    return _bad_reads(circuit, noise, [t for _, t in circuit.observables], shots, seed)


def _counts(circuit, noise) -> tuple[int, int, int, float]:
    gates = gates2 = 0
    for name, targets, _arg in circuit.instructions:
        if name in GATES_2:
            gates2 += len(targets) // 2
        elif name in GATES_1:
            gates += len(targets)
    s = schedule(circuit if noise is None else circuit.noise(noise))
    depth = int(s.layer.max()) + 1 if len(s.layer) else 0
    duration = float((s.t0 + s.dt).max()) if len(s.t0) else 0.0

    return gates + gates2, gates2, depth, duration


def score(circuit, noise=None, *, target: str = "outputs", outputs=None, decoder=mwpm, samples: int = SAMPLES,
          shots: int = SHOTS, seed: int = 0, draws: int = DRAWS) -> Score:  # fmt: skip
    """
    Score a circuit under its own noise plus `noise` for a target. "outputs" is the chance any named output comes out
    wrong (from the fault sets the decoder gets wrong, `malignant`), "distribution" the chance the whole output law
    changes, and "cost" counts gates, depth, and duration with no noise.

    **Parameters**

    - `circuit` (Circuit or Both): the circuit.
    - `noise` (Noise or None, default None): noise added to the circuit's own. None uses the circuit's own only.
    - `target` (str, default "outputs"): "outputs", "distribution", or "cost".
    - `outputs` (list or None, default None): for "outputs", the record parities (tuples of record indices) or the
      Paulis on the final state (strings) to score. None uses the circuit's observables.
    - `decoder` (callable, default `mwpm`): the decoder whose malignant sets make the rate.
    - `samples` (int, default 1048576): the fault sets drawn when a set needs more than two faults.
    - `shots` (int, default 131072): the shots for a target the map does not price (Paulis, or the whole law).
    - `seed` (int, default 0): the seed of those draws and shots.
    - `draws` (int, default 32): each leak's draws in the malignant sets.

    **Returns**

    `Score` (a Both for a Both).

    **Raises**

    - `ValueError`: `target` is not "outputs", "distribution", or "cost".
    - `ValueError`: no noise is given or attached, for a target other than "cost".

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.forensics.rewrite import score
    from qliff.noise import Depolarize, Readout

    ghz = Circuit(3).H(0).CX(0, 1).CX(1, 2).M(0, 1, 2).observable(0, -1, -2)
    noise = Depolarize(2e-3) + Readout(5e-3)
    print(f"{score(ghz, noise).value:.4f}", score(ghz, target="cost").depth)
    ```
    """
    if isinstance(circuit, Both):
        kw = dict(target=target, decoder=decoder, samples=samples, shots=shots, seed=seed, draws=draws)

        return Both({b: score(c, at(noise, b), outputs=at(outputs, b), **kw) for b, c in circuit.items()})

    Check.one_of(target, "target", _TARGETS)
    circuit, noise, _own = _split(circuit, noise)
    gates, gates2, depth, duration = _counts(circuit, noise)
    rate = sampled = weight = far = mean = most = over2 = None
    error = serror = 0.0
    if target != "cost":
        if noise is None:
            Check.fail(
                "noise",
                f"be given or attached to the circuit for target={target!r}",
                noise,
                "Pass score(circuit, Depolarize(1e-3)), or use target='cost'." + see("rewrite#score-a-circuit"),
            )
        kind, named = _named(circuit, target, outputs)
        if kind == "paulis":
            sampled, serror = _rate(_bad_frames(circuit, noise, named, shots, seed))
        else:
            src = circuit if named is None else _copy(circuit, named, circuit.detectors if target == "outputs" else ())
            rate, error, weight, far = _decoded(src.noise(noise), decoder, samples, seed, draws)
            if target == "distribution" and shots:
                sampled, serror = _rate(_bad_reads(circuit, noise, named, shots, seed))
        if circuit.detectors:
            noisy = circuit.noise(noise)
            if far is None or target != "outputs" or named is not None:
                found = distance(noisy.dem())
                far = None if found is None else int(found.weight)
            h, p, _ = noisy.dem().check_matrix()
            col = np.asarray(h, dtype=np.int64).sum(axis=0)[p > 0]
            mean, most, over2 = (
                (float(col.mean()), int(col.max()), float(np.mean(col > 2))) if len(col) else (0.0, 0, 0.0)
            )
        else:
            weight = far = None
    value = float(depth) if target == "cost" else rate if rate is not None else sampled

    return Score(
        float(value),
        rate,
        float(error),
        sampled,
        float(serror),
        weight,
        far,
        mean,
        most,
        over2,
        gates,
        gates2,
        depth,
        duration,
    )


def _wrongs(shots, decoder) -> np.ndarray:
    wrong = decoder(shots).wrong.astype(np.float64)

    return wrong * shots.weights if shots.weighted else wrong


def confirm(a, b, noise=None, *, shots: int = SHOTS, seed: int = 0, decoders=(mwpm, correlated), target: str = "outputs",
            outputs=None) -> dict:  # fmt: skip
    """
    Compare two circuits by sampling both on the same seeds under `a`'s own noise plus `noise`, leaving out `b`'s
    noise. With detectors each decoder decodes both, and with no detectors, a target other than "outputs", or
    `outputs` given, it reads `score`'s target instead.

    **Parameters**

    - `a`, `b` (Circuit or Both): the two circuits.
    - `noise` (Noise or None, default None): noise added to `a`'s own.
    - `shots` (int, default 131072): the shots of each circuit.
    - `seed` (int, default 0): the seed both circuits share.
    - `decoders` (tuple of callables, default (`mwpm`, `correlated`)): the decoders to decode with.
    - `target` (str, default "outputs"): "outputs" or "distribution", as in `score`.
    - `outputs` (list or None, default None): the outputs to read, as in `score`.

    **Returns**

    `dict` (a Both for a Both): {decoder name: `Rates`}, or {target: `Rates`} when it reads the target.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.forensics.rewrite import confirm
    from qliff.noise import Depolarize, Readout

    line = Circuit(3).H(0).CX(0, 1).CX(1, 2).M(0, 1, 2).observable(0, -1, -2)
    star = Circuit(3).H(0).CX(0, 1).CX(0, 2).M(0, 1, 2).observable(0, -1, -2)
    r = confirm(line, star, Depolarize(2e-3) + Readout(5e-3), shots=20_000)["outputs"]
    print(f"{r.a:.4f} {r.b:.4f} {r.diff:+.4f}")
    ```
    """
    if isinstance(a, Both):
        kw = dict(shots=shots, seed=seed, decoders=decoders, target=target)

        return Both({k: confirm(c, b[k], at(noise, k), outputs=at(outputs, k), **kw) for k, c in a.items()})

    a, noise, _own = _split(a, noise)
    b = b.bare()

    if not a.detectors or target != "outputs" or outputs is not None:
        xa, xb = (_bad(c, noise, target, outputs, shots, seed).astype(np.float64) for c in (a, b))
        n = math.sqrt(shots)

        return {target: Rates(xa.mean(), xa.std() / n, xb.mean(), xb.std() / n, (xa - xb).mean(), (xa - xb).std() / n)}

    sa, sb = a.noise(noise).sample(shots, seed=seed), b.noise(noise).sample(shots, seed=seed)
    out = {}
    for decoder in decoders:
        xa, xb = _wrongs(sa, decoder), _wrongs(sb, decoder)
        n = math.sqrt(len(xa))
        out[decoder.name] = Rates(
            xa.mean(), xa.std() / n, xb.mean(), xb.std() / n, (xa - xb).mean(), (xa - xb).std() / n
        )

    return out
