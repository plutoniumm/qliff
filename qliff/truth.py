"""
Read the truth of sampled shots (`Shots.truth`) in the terms a learning decoder trains in. Which bits of a leaked shot
to keep depends on the code, so that choice stays with the caller.

**Example**

```python run
from qliff.codes import surface
from qliff.noise import Depolarize
from qliff.truth import by_piece

c = surface(3).memory(2, basis="Z").noise(Depolarize(0.01))
print(by_piece(c.sample(100, seed=1, truth=True)))
```
"""

from __future__ import annotations

import numpy as np

from . import _abi
from ._util import Check, intp, see
from .both import Both, at

_K_NOISE = 2
_PAULI = (3, 4, 5)  # X, Y, Z as branch opcodes


def mechanisms(shots, dem=None):
    """
    Return the mechanisms of a detector error model each shot fired an odd number of times, as a `Both` for
    both-bases shots. For a shot not in `shots.truth.lost`, the XOR of its mechanisms is its detector row and its
    observable row.

    **Parameters**

    - `shots` (Shots, or a both-bases result): shots sampled with `truth=True`.
    - `dem` (Dem or None, default None): the map whose mechanism numbers to use. None uses
      the circuit's own map, `shots.circuit.dem()`.

    **Returns**

    `tuple[np.ndarray, np.ndarray]`: (ptr, ids). Shot s fired the mechanisms
    `ids[ptr[s]:ptr[s + 1]]`, ascending. `ptr` is int64 with shots + 1 entries, `ids` is int32.

    **Raises**

    - `ValueError`: the shots kept no truth, or `dem` lacks a mechanism the shots fired.

    **Example**

    ```python run
    from qliff.codes import surface
    from qliff.noise import Depolarize
    from qliff.truth import mechanisms

    c = surface(3).memory(2, basis="Z").noise(Depolarize(0.01))
    ptr, ids = mechanisms(c.sample(100, seed=1, truth=True))
    print(ids[ptr[3] : ptr[4]].tolist())
    ```
    """
    if isinstance(shots, Both):
        return Both({b: mechanisms(s, at(dem, b)) for b, s in shots.items()})

    t, circuit = _truth(shots), shots.circuit
    program, mine = circuit.program(), circuit.dem()
    s = mine._structure
    site_ptr, mech = (_abi.from_bytes(x, d).astype(np.int64) for x, d in zip(s.branch_mech(), ("u4", "i4")))
    n = len(shots)
    shot = np.repeat(np.arange(n), intp(np.diff(t.fault_ptr)))
    site = t.faults[:, 0].astype(np.int64)
    k = _dem_branch(program, site, t.faults[:, 1].astype(np.int64))
    m = np.full(len(site), -1, dtype=np.int64)
    ok = k >= 0
    m[ok] = mech[site_ptr[site[ok]] + k[ok]]

    if len(t.flips):
        shot = np.concatenate([shot, t.flips[:, 0].astype(np.int64)])
        m = np.concatenate([m, _abi.from_bytes(s.flip_mech(), "i4").astype(np.int64)[t.flips[:, 1]]])

    keep = m >= 0
    width = max(int(m.max(initial=-1)) + 1, 1)
    key, count = np.unique(shot[keep] * width + m[keep], return_counts=True)
    key = key[count % 2 == 1]
    owner, ids = key // width, key % width
    if dem is not None:
        ids = _onto(mine, dem)[ids]
        if (ids < 0).any():
            Check.fail(
                "dem",
                f"hold every mechanism these shots fired ({len(np.unique(key[ids < 0] % width))} missing)",
                dem,
                "Pass the map of the circuit they were sampled from, shots.circuit.dem(), or none.",
            )
        ids = ids[np.lexsort((ids, owner))]

    return np.searchsorted(owner, np.arange(n + 1)).astype(np.int64), ids.astype(np.int32)


def by_piece(shots, per_shot: bool = False) -> dict:
    """
    Count the faults the shots fired by the noise piece they came from, a channel instruction counting under
    `"channel"`. Record flips are not noise sites, so they are not counted, and both-bases shots give a `Both`.

    **Parameters**

    - `shots` (Shots, or a both-bases result): shots sampled with `truth=True`.
    - `per_shot` (bool, default False): True counts each shot on its own.

    **Returns**

    `dict`: {piece name: number of faults}, or {piece name: int64 array of one count per
    shot} when `per_shot` is True.

    **Raises**

    - `ValueError`: the shots kept no truth.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.noise import Depolarize, Readout
    from qliff.truth import by_piece

    c = Circuit(2).H(0).CX(0, 1).M(0, 1).noise(Depolarize(0.1) + Readout(0.05))
    shots = c.sample(5, seed=1, truth=True)
    print(by_piece(shots), by_piece(shots, per_shot=True))
    ```
    """
    if isinstance(shots, Both):
        return Both({b: by_piece(s, per_shot) for b, s in shots.items()})

    t, sites = _truth(shots), shots.circuit.sites
    names = ["channel" if p is None else p.key for p in sites.pieces]
    used = np.unique(sites.piece)
    keys = list(dict.fromkeys(names[i] for i in used))
    col = np.zeros(len(names), dtype=np.int64)
    col[used] = [keys.index(names[i]) for i in used]
    c = col[sites.piece[t.faults[:, 0].astype(np.int64)]]
    if not per_shot:
        return dict(zip(keys, np.bincount(intp(c), minlength=len(keys)).tolist()))

    n, w = len(shots), len(keys)
    shot = np.repeat(np.arange(n), intp(np.diff(t.fault_ptr)))

    return dict(zip(keys, np.bincount(intp(shot * w + c), minlength=n * w).reshape(n, w).T))


def frames(shots) -> tuple[np.ndarray, np.ndarray]:
    """
    Return the X and Z parts of each shot's Pauli frame on every qubit at every tick.

    Both-bases shots give a `Both`.

    **Parameters**

    - `shots` (Shots, or a both-bases result): shots sampled with `truth=True`.

    **Returns**

    `tuple[np.ndarray, np.ndarray]`: (fx, fz), each a uint8 array (shots, ticks, qubits) of 0 and 1.

    **Raises**

    - `ValueError`: the shots kept no truth.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.noise import Depolarize
    from qliff.truth import frames

    c = Circuit(2).H(0).tick().CX(0, 1).tick().M(0, 1).noise(Depolarize(0.1))
    fx, fz = frames(c.sample(10, seed=1, truth=True))
    print(fx.shape, fx[9].tolist())
    ```
    """
    if isinstance(shots, Both):
        return Both({b: frames(s) for b, s in shots.items()})

    t, n = _truth(shots), shots.circuit.num_qubits

    return tuple(np.unpackbits(f, axis=2, count=n, bitorder="little") for f in (t.fx, t.fz))


def _truth(shots):
    if shots.truth is None:
        Check.fail(
            "shots.truth",
            "be kept at sampling",
            None,
            "Sample with circuit.sample(shots, truth=True), and read it before you take a subset (shots[:n] drops it)."
            + see("truth#keep-the-truth"),
        )

    return shots.truth


def _dem_branch(program, site, branch) -> np.ndarray:
    """
    Each fault's branch number in its site's DEM table, or -1 for a branch that is not a Pauli (its shot is lost). The
    DEM table is the site's own when that holds Paulis only, else the Pauli table beside it.
    """
    if not len(site):
        return np.zeros(0, dtype=np.int64)

    a = program.arrays()
    ops = _abi.from_bytes(a["ops"], "u4", (-1, 4))
    table = ops[(ops[:, 0] & 0xFF) == _K_NOISE, 3].astype(np.int64)
    tptr = _abi.from_bytes(a["table_ptr"], "u4").astype(np.int64)
    bptr = _abi.from_bytes(a["branch_ptr"], "u4").astype(np.int64)
    bops = _abi.from_bytes(a["branch_ops"], "u4", (-1, 2)).astype(np.int64)
    twirl = _abi.from_bytes(a["twirl"], "u4").astype(np.int64)
    n_t, n_b = len(tptr) - 1, len(bptr) - 1
    if not len(twirl):
        twirl = np.arange(n_t)

    # every branch's Pauli as 4 bits (x0, z0, x1, z1), any other op spoils it
    code, slot = bops[:, 0], bops[:, 1]
    owner = np.repeat(np.arange(n_b), intp(np.diff(bptr)))
    pauli = np.zeros(n_b, dtype=np.int64)
    np.bitwise_xor.at(
        pauli, owner, ((code != 5).astype(np.int64) << 2 * slot) | ((code != 3).astype(np.int64) << 2 * slot + 1)
    )
    clean = np.ones(n_b, dtype=bool)
    clean[owner[~np.isin(code, _PAULI)]] = False

    tab = np.repeat(np.arange(n_t), intp(np.diff(tptr)))
    pos = np.full((n_t, 16), -1, dtype=np.int64)
    pos[tab[clean], pauli[clean]] = (np.arange(n_b) - tptr[tab])[clean]
    own = np.ones(n_t, dtype=bool)
    own[tab[~clean]] = False
    model = np.where(own, np.arange(n_t), twirl)

    g = tptr[table[site]] + branch
    k = pos[model[table[site]], pauli[g]]

    return np.where(clean[g], k, -1)


def _onto(mine, dem) -> np.ndarray:
    if len(mine) == len(dem) and all(
        np.array_equal(getattr(mine, f), getattr(dem, f)) for f in ("det_ptr", "det", "obs_ptr", "obs")
    ):
        return np.arange(len(mine))

    # one Python pass over both maps per call: cache by dem if a training loop labels against a foreign map
    def sigs(d):
        return [(d.dets(i).tobytes(), d.obss(i).tobytes()) for i in range(len(d))]

    row = {sig: i for i, sig in enumerate(sigs(dem))}

    return np.array([row.get(sig, -1) for sig in sigs(mine)], dtype=np.int64)
