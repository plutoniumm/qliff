"""
Malignant fault sets: every set of one or two mechanisms of a circuit's map that a fixed decoder gets wrong (the
fault-tolerance check of Aliferis, Gottesman and Preskill). A leak's draws are members too: member len(dem) + L * shots
+ k is draw k of leak L, priced p_L / shots.
"""

from __future__ import annotations

from typing import NamedTuple

import numpy as np

from ... import _abi
from ..._util import Check, intp
from ...both import Both, at
from ...decoders import mwpm
from ...dem import Dem
from ...shots import Shots
from .leaks import SHOTS, _ways, leaks

CHUNK = 1 << 16


class Budget(NamedTuple):
    """
    The error budget of a list of malignant sets: the logical rate they add up to, and where it sits. `budget` returns
    one.

    **Example**

    ```python run
    from qliff.codes import repetition
    from qliff.decoders import mwpm
    from qliff.forensics.faults import budget, malignant
    from qliff.noise import Depolarize, Readout

    memory = repetition(3).memory(2).noise(Depolarize(1e-3) + Readout(1e-3))
    found = budget(memory["Z"], malignant(memory["Z"], mwpm))
    print(f"{found.rate:.2e}", found.counts.argmax())
    ```
    """

    rate: float
    """`float`: the sum over the sets of the product of their chances, the leading-order logical rate."""
    counts: np.ndarray
    """`np.ndarray` of int: per mechanism, how many of the sets hold it (the hot spots)."""
    leak: float = 0.0
    """`float`: the part of `rate` from sets that hold a leak."""
    leaks: np.ndarray | None = None
    """`np.ndarray` of int, or None: per leak, how many sets hold a draw of it. None with no leakage."""


def _wrong(dem: Dem, prior: Dem, decoder, D: np.ndarray, O: np.ndarray) -> np.ndarray:
    if not dem.num_observables:
        return np.zeros(len(D), bool)

    truth = _abi.unpack(O, dem.num_observables)
    if not dem.num_detectors:

        return truth.any(axis=1)

    out = np.zeros(len(D), bool)
    for a in range(0, len(D), CHUNK):
        b = min(a + CHUNK, len(D))
        s = Shots.__new__(Shots)
        s.circuit, s.truth, s._prior, s._weights, s._unpacked = None, None, prior, None, {}
        s._bits = {
            "records": 0,
            "detectors": dem.num_detectors,
            "observables": dem.num_observables,
        }
        s._packed = {
            "detectors": D[a:b],
            "observables": O[a:b],
        }
        s._shots = b - a
        out[a:b] = np.any(decoder(s).predictions != truth[a:b], axis=1)

    return out


def _dem(source) -> Dem:
    return source if isinstance(source, Dem) else source.dem()


def _bad(dem, prior, decoder, DA, OA, DB, OB, i, j) -> np.ndarray:
    bad = np.zeros(len(i), bool)
    for a in range(0, len(i), CHUNK * 16):
        x, y = i[a : a + CHUNK * 16], j[a : a + CHUNK * 16]
        bad[a : a + len(x)] = _wrong(dem, prior, decoder, DA[x] ^ DB[y], OA[x] ^ OB[y])

    return bad


def malignant(source, decoder=mwpm, *, weight: int = 2, prior=None, shots: int = SHOTS) -> np.ndarray:
    """
    Find every set of one or two faults that a decoder gets wrong, leaving out a pair that holds a malignant single. A
    member is a mechanism of the source's `Dem`, or on a circuit with leakage, member `len(dem) + L * shots + k` is
    draw `k` of leak `L` (`leaks`).

    **Parameters**

    - `source` (Circuit, Dem, or Both): a circuit with noise attached, its `Dem`, or a Both of them.
    - `decoder` (callable, default `mwpm`): a decoder of `qliff.decoders`.
    - `weight` (int, default 2): the set size, 1 or 2.
    - `prior` (Dem, Both, or None, default None): the map the decoder decodes with. None uses the source's map.
    - `shots` (int, default 32): the draws of each leak on a circuit with leakage.

    **Returns**

    `np.ndarray` (n, weight) of int (a Both for a Both): the member indices of each malignant set.

    **Raises**

    - `ValueError`: `weight` is not 1 or 2.

    **Example**

    ```python run
    from qliff.codes import repetition
    from qliff.decoders import mwpm
    from qliff.forensics.faults import malignant
    from qliff.noise import Depolarize, Readout

    memory = repetition(3).memory(2).noise(Depolarize(1e-3) + Readout(1e-3))
    for weight in (1, 2):
        sets = malignant(memory, mwpm, weight=weight)
        print(weight, {basis: len(s) for basis, s in sets.items()})
    ```
    """
    if isinstance(source, Both):
        return Both(
            {b: malignant(c, decoder, weight=weight, prior=at(prior, b), shots=shots) for b, c in source.items()}
        )

    Check.one_of(weight, "weight", (1, 2), "Pass weight=1 or weight=2.")
    dem = _dem(source)
    prior = dem if prior is None else prior
    h, p, obs = dem.check_matrix()
    live = np.flatnonzero(p > 0)
    D1, O1 = _abi.pack(h.T[live]), _abi.pack(obs.T[live])
    alone = _wrong(dem, prior, decoder, D1, O1)
    lk = None if isinstance(source, Dem) else leaks(source, shots=shots)
    nd, M = dem.num_detectors, len(p)
    if lk is not None and len(lk.p):
        draw = lk.draws.reshape(-1, lk.draws.shape[-1])
        DL, OL = _abi.pack(draw[:, :nd]), _abi.pack(draw[:, nd:])
        lone = _wrong(dem, prior, decoder, DL, OL)
    else:
        lk, lone = None, np.zeros(0, bool)
    if weight == 1:
        return np.concatenate([live[alone], M + np.flatnonzero(lone)])[:, None]

    # all pair indices at once (16 bytes a pair): generate them in blocks past about 10^4 mechanisms
    i, j = np.triu_indices(len(live), 1)
    keep = ~(alone[i] | alone[j])
    i, j = i[keep], j[keep]
    bad = _bad(dem, prior, decoder, D1, O1, D1, O1, i, j)
    sets = [np.stack([live[i[bad]], live[j[bad]]], axis=1)]
    if lk is not None:
        gm, gl = np.flatnonzero(~alone), np.flatnonzero(~lone)
        step = max(1, (CHUNK * 16) // max(len(gm), 1))
        for a in range(0, len(gl), step):
            x = np.repeat(gl[a : a + step], len(gm))
            y = np.tile(gm, len(gl[a : a + step]))
            b = _bad(dem, prior, decoder, DL, OL, D1, O1, x, y)
            sets.append(np.stack([live[y[b]], M + x[b]], axis=1))
        n = len(lk.p)
        for k in range(shots):
            r = np.arange(n) * shots + k
            r = r[~lone[r]]
            x, y = np.triu_indices(len(r), 1)
            b = _bad(dem, prior, decoder, DL, OL, DL, OL, r[x], r[y])
            sets.append(M + np.stack([r[x][b], r[y][b]], axis=1))

    return np.concatenate(sets).astype(np.int64)


def budget(source, sets, *, shots: int = SHOTS) -> Budget:
    """
    Price the malignant sets of `malignant` at a source's map: the logical rate they add up to. Another circuit or
    `Dem` with the same mechanisms prices the same sets at other rates, with no new decoding.

    **Parameters**

    - `source` (Circuit, Dem, or Both): the circuit with noise attached, or the `Dem`, whose chances price the sets.
    - `sets` (np.ndarray or Both): the sets from `malignant`.
    - `shots` (int, default 32): the leak draws that `malignant` used.

    **Returns**

    `Budget` (a Both for a Both).

    **Raises**

    - `ValueError`: `sets` holds a leak member while `source` has no leakage.

    **Example**

    ```python run
    from qliff.codes import repetition
    from qliff.decoders import mwpm
    from qliff.forensics.faults import budget, malignant
    from qliff.noise import Depolarize, Readout

    memory = repetition(3).memory(2)
    low, high = memory.noise(Depolarize(1e-3) + Readout(1e-3)), memory.noise(Depolarize(2e-3) + Readout(2e-3))
    sets = malignant(low, mwpm)
    before, after = budget(low, sets), budget(high, sets)
    print({basis: f"{before[basis].rate:.2e} -> {after[basis].rate:.2e}" for basis in sets})
    ```
    """
    if isinstance(source, Both):
        return Both({b: budget(c, at(sets, b), shots=shots) for b, c in source.items()})

    p = _dem(source).p
    sets = np.asarray(sets, dtype=np.int64)
    found = None if isinstance(source, Dem) else _ways(source)
    big = sets >= len(p)
    if found is None and big.any():
        Check.fail(
            "sets",
            f"hold only mechanism indices below {len(p)} when source has no leakage",
            int(sets.max()),
            "Call budget(circuit, sets) with the circuit you passed to malignant.",
        )
    pe = np.concatenate([p, np.repeat(np.zeros(0) if found is None else found[0][1] / shots, intp(shots))])
    # two leaks' draws are paired k with k: each pair stands for 1/shots of their joint draws
    price = np.prod(pe[sets], axis=1) * np.where(big.all(axis=1) & (sets.shape[1] == 2), shots, 1)
    counts = np.bincount(intp(np.ravel(sets)), minlength=len(pe))
    leak = None if found is None else counts[len(p) :].reshape(-1, shots).sum(axis=1)

    return Budget(float(price.sum()), counts[: len(p)], float(price[big.any(axis=1)].sum()), leak)
