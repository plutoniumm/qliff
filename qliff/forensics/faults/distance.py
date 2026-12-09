"""
The fault distance of a noisy circuit: the fewest faults (mechanisms of its `Dem`) that flip an observable and no
detector, and where each fault sits (`explain`). With no detector every fault that flips an observable is unseen, and
with no observable nothing is a logical error.
"""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np

from ... import _abi
from ..._util import Check, intp
from ...both import Both
from .leaks import leaks

_PAULI = {3: 1, 4: 3, 5: 2}  # branch opcode -> its X bit | Z bit << 1
_LETTER = "IXZY"
_K_MEAS, _K_NOISE, _M, _MR = 1, 2, 0, 1


def _where(circuit, with_op: bool = False) -> list[list[dict]]:
    """
    Per mechanism of `circuit.dem()`, the faults in the circuit that make it: each noise
    site branch and each record flip whose signature it is, in circuit words (`with_op`: each
    also names its row of the program's ops, `op`).
    """
    from ..._lower import schedule

    dem, program = circuit.dem(), circuit.program()
    s, sites = dem._structure, circuit.sites
    arrays = program.arrays()

    def get(key, dtype, shape=(-1,)):
        return _abi.from_bytes(bytes(arrays[key]), dtype, shape)

    ops = get("ops", "u4", (-1, 4))
    table_ptr, branch_ptr = get("table_ptr", "u4"), get("branch_ptr", "u4")
    branch_ops, twirl = get("branch_ops", "u4", (-1, 2)), get("twirl", "u4")
    site_ptr, branch_mech = (_abi.from_bytes(b, t) for b, t in zip(s.branch_mech(), ("u4", "i4")))
    rec_mech = _abi.from_bytes(s.flip_mech(), "i4")
    kind, code = ops[:, 0] & 0xFF, (ops[:, 0] >> 8) & 0xFF
    noise = np.flatnonzero(kind == _K_NOISE)
    own = ops[noise, 3]
    meas = np.flatnonzero((kind == _K_MEAS) & np.isin(code, (_M, _MR)))

    names = [name for name, _t, _a in circuit.instructions]
    tick = np.cumsum([name == "TICK" for name in names]).tolist()
    sc = schedule(circuit)
    layer = {}
    for r, a, b, at in zip(sc.instr.tolist(), sc.a.tolist(), sc.b.tolist(), sc.layer.tolist()):
        layer.setdefault((r, a), at)
        layer.setdefault((r, b), at)

    def place(row, qubits) -> dict:
        if row is None:

            return dict(row=None, gate=None, qubits=qubits, tick=tick[-1] if tick else 0, layer=None)

        return dict(row=row, gate=names[row], qubits=qubits, tick=tick[row], layer=layer.get((row, qubits[0])))

    def pauli(t: int, j: int, qubits) -> str:
        b = table_ptr[t] + j
        xz = [0, 0]
        for op, slot in branch_ops[branch_ptr[b] : branch_ptr[b + 1]].tolist():
            if op not in _PAULI:
                return "the gate fails"

            xz[slot] ^= _PAULI[op]

        return " ".join(f"{_LETTER[v]}{q}" for v, q in zip(xz, qubits) if v)

    out: list[list[dict]] = [[] for _ in range(len(dem))]
    for i in np.flatnonzero(branch_mech >= 0).tolist():
        site = int(np.searchsorted(site_ptr, i, side="right")) - 1
        piece, row, qubits = sites[site]
        t = int(own[site])
        tb = table_ptr[t + 1] - table_ptr[t]
        pure = all(o in _PAULI for o in branch_ops[branch_ptr[table_ptr[t]] : branch_ptr[table_ptr[t + 1]], 0].tolist())
        if not pure and t < len(twirl):
            t, tb = int(twirl[t]), table_ptr[twirl[t] + 1] - table_ptr[twirl[t]]
        j = i - site_ptr[site]
        fault = pauli(t, j, qubits) if site_ptr[site + 1] - site_ptr[site] == tb else "the gate fails"
        out[branch_mech[i]].append(
            dict(
                place(row, qubits),
                fault=fault,
                piece=None if piece is None else repr(piece),
                **({"op": int(noise[site])} if with_op else {}),
            )
        )
    for r in np.flatnonzero(rec_mech >= 0).tolist():
        op = meas[r]
        row = int(sites.op_instr[op])
        fault = f"record {r} reads flipped"
        out[rec_mech[r]].append(
            dict(place(row, (int(ops[op, 1]),)), fault=fault, piece="readout", **({"op": int(op)} if with_op else {}))
        )

    # failing resets (`noise.Reset`) and crosstalk rows stay unnamed: the core does not expose their mechanisms
    return out


def explain(circuit, m: int) -> list[dict]:
    """
    List the faults in a noisy circuit that make mechanism `m` of its `Dem`.

    Each fault is a dict in circuit words: `row` (its row in `circuit.instructions`, None after the last one),
    `gate` (that row's name), `qubits`, `tick` (the ticks before it), `layer` (its layer in the schedule), `fault`
    (a Pauli such as "X0 Z1", "record 4 reads flipped", or "the gate fails"), and `piece` (the noise piece).

    **Parameters**

    - `circuit` (Circuit): a circuit with noise attached.
    - `m` (int): a mechanism index of `circuit.dem()`, from 0 to `len(circuit.dem()) - 1`.

    **Returns**

    `list[dict]`: one dict per fault that makes mechanism `m`.

    **Raises**

    - `ValueError`: `m` is not a mechanism index of `circuit.dem()`.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.forensics.faults import explain
    from qliff.noise import Depolarize

    bell = Circuit(2).H(0).CX(0, 1).M(0, 1).detector(-1, -2)
    noisy = bell.noise(Depolarize(1e-3))
    print([f["fault"] for f in explain(noisy, 0)])
    ```
    """
    if not 0 <= m < len(circuit.dem()):
        Check.fail(
            "m",
            f"be a mechanism index of circuit.dem(), from 0 to {len(circuit.dem()) - 1}",
            m,
            f"Pass m from 0 to {len(circuit.dem()) - 1}.",
        )

    return _where(circuit)[m]


def distance(source, *, method: str = "auto"):
    """
    Find the fewest faults of a noisy circuit that flip an observable and no detector. "exact" counts whole faults and a
    leak (`leaks`) as one fault, and "graph" counts graphlike parts with no leaks, as stim's `shortest_graphlike_error`
    does.

    **Parameters**

    - `source` (Circuit, Dem, or Both): a circuit with noise attached, its `Dem`, or a Both of them. A `Dem` has no
      leaks and no fault places.
    - `method` (str, default "auto"): "exact", "graph", or "auto" (the same as "exact").

    **Returns**

    `SimpleNamespace` or None (a Both for a Both): None when no fault set flips an observable unseen. Its fields:

    - `weight` (int): the fault distance.
    - `mechanisms` (list[int]): the mechanisms of the set, as indices of the `Dem`.
    - `detectors`, `observables` (list[list[int]]): what each of those mechanisms flips.
    - `faults` (list[list[dict]] or None): per mechanism, where it comes from (as `explain` gives it). None for a
      `Dem`.
    - `leaks` (list[dict]): the leaks in the set: where each begins, its `index` in `leaks(circuit)`, and the
      `detectors` and `observables` it flips.
    - `pauli` (int): the weight without leaks. `weight < pauli` means a leak lowers the distance.
    - `exact` (bool): False when a solve ran out of time and kept its best set so far.

    **Raises**

    - `ValueError`: `method` is not "auto", "graph", or "exact".

    **Example**

    ```python run
    from qliff.codes import repetition
    from qliff.forensics.faults import distance
    from qliff.noise import Depolarize, Readout

    memory = repetition(3).memory(2).noise(Depolarize(1e-3) + Readout(1e-3))
    found = distance(memory)
    print({basis: (d.weight, d.mechanisms) for basis, d in found.items()})
    ```
    """
    if isinstance(source, Both):
        return Both({basis: distance(c, method=method) for basis, c in source.items()})

    Check.one_of(method, "method", ("auto", "graph", "exact"))
    circuit = None if hasattr(source, "det_ptr") else source
    dem = source if circuit is None else circuit.dem()
    found = (_graph if method == "graph" else _exact)(dem)
    pauli, used, exact = None if found is None else found[0], [], True
    lk = None if circuit is None or method == "graph" else leaks(circuit, shots=1)
    if lk is not None and len(lk.p) and dem.num_observables:
        better = _milp(dem, np.flatnonzero(dem.p > 0), lk.reach, below=pauli)
        if better is not None:
            found, used, exact = (found, [], False) if better[0] is None else (better[:2], better[2], better[3])
    if found is None:
        return None

    weight, mechs = found
    where = _where(circuit) if circuit is not None else None
    nd = dem.num_detectors

    return SimpleNamespace(
        weight=weight,
        mechanisms=mechs,
        detectors=[dem.dets(m).tolist() for m in mechs],
        observables=[dem.obss(m).tolist() for m in mechs],
        faults=None if where is None else [where[m] for m in mechs],
        leaks=[
            dict(
                lk.places[L],
                index=L,
                detectors=np.flatnonzero(v[:nd]).tolist(),
                observables=np.flatnonzero(v[nd:]).tolist(),
            )
            for L, v in used
        ],
        pauli=pauli,
        exact=exact,
    )


def _masks(dem) -> np.ndarray:
    counts = np.diff(dem.obs_ptr)

    return np.bincount(
        intp(np.repeat(np.arange(len(dem)), intp(counts))), 1 << dem.obs.astype(np.int64), len(dem)
    ).astype(np.int64)


def _graph(dem, extra=None):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra

    g = dem if dem.is_graphlike() else dem.graphlike()
    parents = g.origin if g is not dem and len(g.origin) else np.arange(len(g))
    live = np.flatnonzero(g.p > 0)
    k, nd = g.num_observables, g.num_detectors
    if not k or not len(live):
        return None

    masks = _masks(g)
    alone = [m for m in live.tolist() if not len(g.dets(m)) and masks[m]]
    if alone:
        return 1, [int(parents[alone[0]])]

    # 2^k graph copies and a Dijkstra per detector: fine up to about 1e4 detectors, stim's bounded search past that
    width = 1 << k
    edge = {}
    for m in live.tolist():
        d = g.dets(m).tolist()
        if d:
            u, v = d[0], d[1] if len(d) == 2 else nd
            for a in range(width):
                i, j = u * width + a, v * width + (a ^ int(masks[m]))
                key = (min(i, j), max(i, j))
                if key not in edge or (extra is not None and extra[m] < extra[edge[key]]):
                    edge[key] = m
    ij = np.array(list(edge), dtype=np.int64).reshape(-1, 2)
    w = np.ones(len(ij)) if extra is None else 1.0 + extra[list(edge.values())]
    n = (nd + 1) * width
    graph = coo_matrix((w, (ij[:, 0], ij[:, 1])), shape=(n, n)).tocsr()
    src = np.arange(nd + 1) * width
    dist, pred = dijkstra(graph, directed=False, indices=src, return_predecessors=True)
    to = dist[np.arange(nd + 1)[:, None], src[:, None] + np.arange(1, width)]
    if not np.isfinite(to).any():
        return None

    u, a = np.unravel_index(np.argmin(to), to.shape)
    path, j = [], src[u] + a + 1
    while j != src[u]:
        i = pred[u, j]
        path.append(edge[(min(i, j), max(i, j))])
        j = i

    return len(path), sorted(int(parents[m]) for m in path)


def _exact(dem):
    live = np.flatnonzero(dem.p > 0)
    if not dem.num_observables or not len(live):
        return None

    masks = _masks(dem)
    alone = [m for m in live.tolist() if not len(dem.dets(m)) and masks[m]]
    if alone:
        return 1, [alone[0]]

    found = _blocks(dem, live, masks)

    return found if found is not None else _milp(dem, live)


def _blocks(dem, live: np.ndarray, masks: np.ndarray):
    """
    The exact weight by the matching graph where it can tell, with the detectors split into blocks that no graphlike
    part links. The shortest cycle of block pieces is a lower bound, and the weight when whole faults make it, else
    None.
    """
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    from ...dem import Dem

    nd = dem.num_detectors
    g = dem if dem.is_graphlike() else dem.graphlike()
    two = np.array([g.dets(e) for e in range(len(g)) if len(g.dets(e)) == 2], dtype=np.int64).reshape(-1, 2)
    links = coo_matrix((np.ones(len(two)), (two[:, 0], two[:, 1])), shape=(nd, nd))
    _n, block = connected_components(links, directed=False)
    obs = {}
    if g is not dem:
        gm = _masks(g)
        for e in np.flatnonzero(gm).tolist():
            m, d = int(g.origin[e]), g.dets(e)
            c = int(block[d[0] if len(d) else dem.dets(int(g.origin[e]))[0]])
            obs.setdefault(m, {}).setdefault(c, 0)
            obs[m][c] ^= int(gm[e])
    sigs: dict = {}
    for m in live.tolist():
        d = dem.dets(m)
        at = obs.get(m, {})
        if np.bitwise_xor.reduce([0, *at.values()]) != masks[m]:
            at = {int(block[d[0]]): int(masks[m])} if masks[m] else {}
        for c in set(block[d].tolist()) | set(at):
            sig = (tuple(d[block[d] == c].tolist()), at.get(c, 0))
            whole = m if sig == (tuple(d.tolist()), int(masks[m])) else -1
            if sigs.get(sig, -1) < 0:
                sigs[sig] = whole
    keys = list(sigs)
    if any(len(dets) > 2 for dets, _o in keys):
        return None

    lens = [len(dets) for dets, _o in keys]
    bits = [[o for o in range(dem.num_observables) if mask >> o & 1] for _d, mask in keys]
    pieces = Dem(nd, dem.num_observables, np.ones(len(keys)), np.cumsum([0, *lens]),
                 [q for dets, _o in keys for q in dets], np.cumsum([0, *map(len, bits)]), sum(bits, []))  # fmt: skip
    whole = np.array([sigs[k] for k in keys])
    found = _graph(pieces, extra=(whole < 0) / (2.0 * ((nd + 1) << dem.num_observables)))
    if found is None or (whole[found[1]] < 0).any():
        return None

    return found[0], sorted(whole[found[1]].tolist())


def _milp(dem, live: np.ndarray, reach=(), below=None, time_limit: float = 600.0):
    # min sum x + sum y over binary x (faults), y (leaks), z (a leak's basis vectors, z <= y) with H [x z] = 0 and L_o
    # [x z] = 1 (mod 2), written H x - 2 s = 0 and L_o x - 2 t = 1 with integer slacks s, t. One HiGHS solve per
    # observable. -> (weight, mechanisms, [(leak, what it flips)], exact) or None
    from scipy.optimize import Bounds, LinearConstraint, milp
    from scipy.sparse import coo_matrix, hstack, identity, vstack

    nd = dem.num_detectors
    dets = [dem.dets(m) for m in live] + [np.flatnonzero(v[:nd]) for B in reach for v in B]
    obss = [dem.obss(m) for m in live] + [np.flatnonzero(v[nd:]) for B in reach for v in B]
    owner = np.repeat(np.arange(len(reach)), intp([len(B) for B in reach])).astype(np.int64)
    n, nz, ny = len(live), len(owner), len(reach)
    N = n + nz
    rows = np.concatenate([np.zeros(0, np.int64), *dets]).astype(np.int64)
    cols = np.repeat(np.arange(N), intp([len(d) for d in dets]))
    used, rows = np.unique(rows, return_inverse=True)
    h = coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(used), N))
    deg = np.bincount(intp(rows), minlength=len(used))
    nu = len(used)
    # z_j - y_owner <= 0, and the weight below `below`
    link = coo_matrix(
        (np.r_[np.ones(nz), -np.ones(nz)], (np.r_[np.arange(nz), np.arange(nz)], np.r_[n + np.arange(nz), N + owner])),
        shape=(nz, N + ny + nu + 1),
    )
    cost = np.concatenate([np.ones(n), np.zeros(nz), np.ones(ny), np.zeros(nu + 1)])
    best, timed = None, False
    # slow past about 1e3 faults (the parity rows relax badly), so `_blocks` answers first where it can
    for o in range(dem.num_observables):
        lo = np.array([o in ob for ob in obss], dtype=float)
        if not lo.any():
            continue
        top = hstack([h, coo_matrix((nu, ny)), -2 * identity(nu), coo_matrix((nu, 1))])
        a = vstack([top, coo_matrix(np.concatenate([lo, np.zeros(ny + nu), [-2]])[None, :])]).tocsr()
        bound = np.concatenate([np.zeros(nu), [1]])
        cons = [LinearConstraint(a, bound, bound)]
        if nz:
            cons.append(LinearConstraint(link, -np.inf, 0))
        top_w = below if best is None else min(best[0], below or best[0])
        if top_w is not None:
            cons.append(LinearConstraint(cost[None, :], 0, top_w - 1))
        hi = np.concatenate([np.ones(N + ny), deg // 2, [lo.sum() // 2]])
        res = milp(
            cost,
            constraints=cons,
            integrality=np.ones(len(cost)),
            bounds=Bounds(0, hi),
            options=dict(time_limit=time_limit),
        )
        timed |= res.status == 1
        if res.x is not None and res.status in (0, 1) and (best is None or round(res.fun) < best[0]):
            x = res.x > 0.5
            got = []
            for L in np.flatnonzero(x[N : N + ny]).tolist():
                z = x[n:N] & (owner == L)
                got.append((L, np.bitwise_xor.reduce(np.concatenate([B for B in reach])[z], axis=0)))
            best = (round(res.fun), sorted(live[np.flatnonzero(x[:n])].tolist()), got, res.status == 0)
    if best is not None and timed:
        best = best[:3] + (False,)

    return (None, None, [], False) if best is None and timed and reach else best if best is None or reach else best[:2]
