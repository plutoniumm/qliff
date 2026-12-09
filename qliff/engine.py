"""
Low-level hooks into qliff's compiler, samplers and detector error model for packages built on qliff, each under a name
kept for every 1.x release. The Rust functions take and give little-endian bytes, with bit tables packed shot-major in
little bit order (`Shots.packed`).
"""

from __future__ import annotations

from ._core import (  # noqa: F401  (core kernels, under the core's names)
    Law,
    Program,
    dem_key,
    frame_pairs,
    frame_parities,
    frame_ticks,
    law_dense,
    shot_leak_candidate_probability,
)
from ._lower import lower, schedule  # noqa: F401
from ._sample import coupled  # noqa: F401

__all__ = [
    "Law",
    "Program",
    "aimed",
    "channels",
    "check_keys",
    "coupled",
    "dem_key",
    "fresh",
    "frame_pairs",
    "frame_parities",
    "frame_ticks",
    "from_tables",
    "law_dense",
    "lower",
    "paulis",
    "placed",
    "reads_together",
    "schedule",
    "shot_leak_candidate_probability",
    "structure",
    "tables",
    "waits_beside_reads",
    "widths",
    "with_detectors",
    "with_pieces",
]


def structure(dem):
    """
    The core's structure of a map (`Dem`), which prices its causes at other rates without a new compile.
    """
    return dem._structure


def with_detectors(circuit, detectors):
    """
    A copy of `circuit`, its noise too, with these detectors (lists of record indices) and caches of its own.
    """
    from .dem import _with_detectors

    return _with_detectors(circuit, detectors)


def with_pieces(noise, pieces):
    """
    A copy of `noise` holding these pieces in place of its own, a device's chip data and dates kept.
    """
    return noise._with(pieces)


def check_keys(noise, keys) -> None:
    """
    Raise a ValueError unless each of `keys` names a piece of `noise` or a place (`"gate"`, `"measure"`, ...).
    """
    noise._known(keys)


def aimed(piece, **where):
    """
    A copy of `piece` with these fields of its aim (`Where`: `events`, `gates`, `qubits`, ...) replaced.
    """
    return piece._but(**where)


def placed(noise, n_qubits: int):
    """
    The noise as a circuit of `n_qubits` qubits sees it: a device on its chip qubits (`Device.at`, `place` or its
    stored patch), any other noise as it is.
    """
    return noise._placed(n_qubits) if hasattr(noise, "_placed") else noise


def channels(circuit) -> dict:
    """
    The circuit's channel instructions, as {instruction index: (argument, Channel)}.
    """
    return circuit._channels


def tables(shots) -> dict:
    """
    The packed bit tables `shots` holds, by name (`"records"`, `"detectors"`, `"observables"`, `"lost"`); read only.
    """
    return shots._packed


def widths(shots) -> dict:
    """
    The column count of each table of `shots`: {"records", "detectors", "observables"}.
    """
    return dict(shots._bits)


def from_tables(circuit, packed: dict, shots: int, weights=None):
    """
    `Shots` of `circuit` from packed bit tables (as `tables` gives them), `shots` rows each, with these weights.
    """
    from .shots import Shots

    out = Shots(circuit)
    out._packed = dict(packed)
    out._shots = int(shots)
    out._set_weights(weights)

    return out


def fresh(decoder):
    """
    A copy of a built-in decoder with no built graph of its own, for one thread of many.
    """
    import copy

    out = copy.copy(decoder)
    out._built = {}

    return out


def paulis(out, at, a, b, labels, w, after: bool, s=None) -> None:
    """
    Write Pauli faults into a piece's `out`: at rows `at` on qubits `a` (and `b`), one weight per label of `labels`.
    """
    from .noise.pauli import _put

    _put(out, at, a, b, labels, w, after, s)


def reads_together(s):
    """
    Every two reads of one layer of nearby qubits that each end their qubit's state, in a schedule (`readout`'s pairs).
    """
    from .noise.readout import _together

    return _together(s)


def waits_beside_reads(s):
    """
    The idle windows of a schedule that wait through a read of a coupled neighbour, and how many reads each waits.
    """
    from .noise.rotation import _beside_reads

    return _beside_reads(s)
