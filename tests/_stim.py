"""
A Pauli `Program` as a stim circuit: the reference the frame sampler is tested against.
Not a test file; tests import `to_stim`.
"""

from __future__ import annotations

import warnings

import numpy as np

from qliff import Dem, _abi

_GATE = ("H", "S", "S_DAG", "X", "Y", "Z", "CX", "CZ", "SWAP")
_MEAS = ("M", "MR", "R")
_FEED = {
    3: "CX",
    4: "CY",
    5: "CZ",
}
_XZ = {3: 1, 4: 3, 5: 2}
_STIM = (0, 1, 3, 2)


def to_stim(program):
    """
    The `stim.Circuit` of a `_core.Program` whose noise is Pauli: gates, feed-forward,
    M / MR / R (a symmetric record flip is `M(p)`), a channel per noise site,
    `DETECTOR`, `OBSERVABLE_INCLUDE`. What stim cannot say (a reset branch, an
    asymmetric record flip, a hidden chain, leakage) raises NotImplementedError.

    Written the way a person would write it for stim, so a benchmark against it is
    fair: a uniform table is `DEPOLARIZE1 / 2` or `X_ERROR` (anything else is
    `PAULI_CHANNEL_1 / 2`), and the sites of a layer are one instruction (a Pauli
    channel commutes with every op on other qubits, so it is held until one of its
    qubits is used again).
    """
    import stim

    arrays = program.arrays()

    def get(key, dtype, shape=(-1,)):
        return _abi.from_bytes(bytes(arrays[key]), dtype, shape)

    ops = get("ops", "u4", (-1, 4)).tolist()
    table_ptr, branch_ptr = (
        get("table_ptr", "u4").tolist(),
        get("branch_ptr", "u4").tolist(),
    )
    weights, branch_ops = (
        get("branch_w", "f4"),
        get("branch_ops", "u4", (-1, 2)).tolist(),
    )
    readouts = get("readouts", "f4", (-1, 2))
    if get("site_mod", "u4").any():
        raise NotImplementedError("to_stim: a hidden chain has no stim twin")

    heads: dict = {}

    def head(table: int):
        if table not in heads:
            p = np.zeros(16)
            for b in range(table_ptr[table], table_ptr[table + 1]):
                pauli = [0, 0]
                for code, slot in branch_ops[branch_ptr[b] : branch_ptr[b + 1]]:
                    if code not in _XZ:
                        raise NotImplementedError("to_stim: Pauli branches only (a reset branch has no stim twin)")
                    pauli[slot] ^= _XZ[code]
                p[4 * _STIM[pauli[0]] + _STIM[pauli[1]]] += weights[b]
            one = not p.reshape(4, 4)[:, 1:].any()
            probs = p[4::4] if one else p[1:]
            live = probs[probs > 0]
            if not len(live):
                heads[table] = None
            elif one and len(live) == 1:
                heads[table] = (
                    f"{'XYZ'[int(np.argmax(probs))]}_ERROR({float(live[0])!r})",
                    one,
                )
            elif len(live) == len(probs) and np.allclose(live, live[0], rtol=1e-12, atol=0.0):
                heads[table] = (
                    f"DEPOLARIZE{1 if one else 2}({float(live.sum())!r})",
                    one,
                )
            else:
                args = ", ".join(repr(float(x)) for x in probs)
                heads[table] = (f"PAULI_CHANNEL_{1 if one else 2}({args})", one)

        return heads[table]

    lines: list[str] = []
    held: dict[str, list[int]] = {}
    busy: set[int] = set()

    def flush() -> None:
        lines.extend(f"{name} {' '.join(map(str, targets))}" for name, targets in held.items())
        held.clear()
        busy.clear()

    def emit(name: str, *qubits: int) -> None:
        if busy.intersection(qubits):
            flush()
        lines.append(f"{name} {' '.join(map(str, qubits))}")

    records = 0
    for word, a, b, c in ops:
        kind, code = word & 0xFF, (word >> 8) & 0xFF
        if kind == 0 and c:
            if code not in _FEED:
                raise NotImplementedError("to_stim: only a Pauli can be conditioned on a record")
            emit(f"{_FEED[code]} rec[{c - 1 - records}]", a)
        elif kind == 0:
            emit(_GATE[code], *([a] if b == _abi.NONE else [a, b]))
        elif kind == 1:
            flip = ""
            if b and code != 2:
                p01, p10 = readouts[b - 1].tolist()
                if p01 != p10:
                    raise NotImplementedError("to_stim: stim's record flip is symmetric")
                flip = f"({p01!r})" if p01 else ""
            emit(_MEAS[code] + flip, a)
            records += code != 2
        elif kind == 2:
            found = head(c)
            if found is not None:
                targets = [a] if found[1] else [a, b]
                held.setdefault(found[0], []).extend(targets)
                busy.update(targets)
        elif kind == 4:
            raise NotImplementedError("to_stim: leakage has no stim twin")

    flush()
    for name, ptr, rec in (
        ("DETECTOR", "det_ptr", "det_rec"),
        ("OBSERVABLE_INCLUDE", "obs_ptr", "obs_rec"),
    ):
        ptr, rec = get(ptr, "u4").tolist(), get(rec, "u4").tolist()
        for i in range(len(ptr) - 1):
            targets = " ".join(f"rec[{r - records}]" for r in rec[ptr[i] : ptr[i + 1]])
            lines.append(f"{name if name == 'DETECTOR' else f'{name}({i})'} {targets}")

    return stim.Circuit("\n".join(lines))


def hadamard(circuit):
    """
    A stim circuit with X and Z swapped everywhere: stim only writes the repetition memory in Z.
    """
    import stim

    swap = {
        "R": "RX",
        "M": "MX",
        "MR": "MRX",
        "X_ERROR": "Z_ERROR",
    }
    out = stim.Circuit()
    for op in circuit.flattened():
        targets = op.targets_copy()
        if op.name == "CX":
            targets = [t for pair in zip(targets[1::2], targets[::2]) for t in pair]
        out.append(swap.get(op.name, op.name), targets, op.gate_args_copy())

    return out


def memory(code, basis, d, p, shots, seed=1):
    """
    stim's memory experiment, d rounds: (the graphlike model mwpm decodes, `shots` shots of detection events).
    """
    import stim

    name = f"surface_code:rotated_memory_{basis.lower()}" if code == "surface" else "repetition_code:memory"
    circuit = stim.Circuit.generated(
        name,
        distance=d,
        rounds=d,
        after_clifford_depolarization=p,
        before_round_data_depolarization=p,
        before_measure_flip_probability=p,
        after_reset_flip_probability=p,
    )
    if code == "repetition" and basis == "X":
        circuit = hadamard(circuit)
    text = str(circuit.detector_error_model(decompose_errors=True).flattened())
    dets = circuit.compile_detector_sampler(seed=seed).sample(shots).astype(np.uint8)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")

        return Dem.from_text(text).graphlike(), dets


def rows(g) -> dict:
    """
    The rows of a graphlike model that a detector sees, {(detectors, observables): p}. Rows of one
    signature are independent causes of one mechanism (a decomposed model repeats them across parents).
    """
    out: dict = {}
    for p, dets, obs in g.mechanisms:
        if p > 0 and dets:
            q = out.get((dets, obs), 0.0)
            out[dets, obs] = q + p - 2.0 * q * p

    return out


def reference(g, likelier=False):
    """
    PyMatching on the model as it is, every row an error line: what becomes of rows between the
    same ends is PyMatching's own doing. With `likelier` it is handed only the likelier of such
    rows: mwpm's rule, where none of them is likelier than not.
    """
    import pymatching
    import stim

    kept = rows(g)
    if likelier:
        best: dict = {}
        for (dets, obs), p in kept.items():
            if dets not in best or p > kept[dets, best[dets]]:
                best[dets] = obs
        kept = {(dets, obs): kept[dets, obs] for dets, obs in best.items()}
    lines = [
        f"error({p!r}) " + " ".join([f"D{d}" for d in dets] + [f"L{o}" for o in obs]) for (dets, obs), p in kept.items()
    ]
    lines += [f"detector D{g.num_detectors - 1}"] if g.num_detectors else []
    lines.append(f"logical_observable L{max(g.num_observables, 1) - 1}")

    return pymatching.Matching.from_detector_error_model(stim.DetectorErrorModel("\n".join(lines)))


def correlated_reference(g):
    """
    (`g` as PyMatching reads it, PyMatching with correlations on that same split). `text()` writes a
    parent's parts joined by ^. PyMatching parses stim's print of the model, which keeps 16 digits of
    a rate, so the Dem returned has those rates: the two decoders weigh the same doubles.
    """
    import pymatching
    import stim

    model = stim.DetectorErrorModel(str(stim.DetectorErrorModel(g.text())))
    _, parent = np.unique(g.origin, return_inverse=True)
    p = np.array([inst.args_copy()[0] for inst in model if inst.type == "error"])[parent]

    return g.with_p(p), pymatching.Matching.from_detector_error_model(model, enable_correlations=True)
