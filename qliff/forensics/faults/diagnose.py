"""
Fault diagnosis: per fault set of a simulated copy's map, the signed gap between a machine's shots and the copy in x =
-ln(1 - 2q), read off every parity row (arXiv:2601.22286 Eq. 6) and summed by place with a z. `sources` names the qubits
whose rates the gaps ask to change, and `Scale` is that factor as a number a fit can search.
"""

from __future__ import annotations

import numpy as np

from ... import _abi, _core
from ..._sample import coupled
from ..._seed import derive
from ..._util import Check
from ...both import Both
from ...noise.base import Modifier
from ...noise.drift import Drift


def _ticks(circuit) -> np.ndarray:
    tick, of = 0, [0]
    for name, targets, _arg in circuit.instructions:
        if name == "TICK":
            tick += 1
        elif name in ("M", "MR"):
            of += [tick] * len(targets)

    return np.unique(np.asarray(of)[[1 + max(recs, default=-1) for recs in circuit.detectors]], return_inverse=True)[
        1
    ].reshape(-1)


_KINDS = (
    "first read",
    "last read",
    "one detector",
    "same qubit, next read",
    "same read, two qubits",
    "next read, two qubits",
    "3+ detectors",
)
DRAW = 4
FOOT = 16
_SPAN = (0.2, 5.0)  # a factor outside this means something the copy lacks, not off rates
BLOCKS = 32  # jackknife blocks: sigma counts shared shots and slow drift
_GATES = (
    "depolarize",
    "pauli",
    "ad",
    "gad",
    "dephase",
    "reset",
    "readout",
)


class Scale(Drift):
    """
    A factor on the rates of some pieces, on the qubits you aim it at with `.on(q)`. It is a `Drift` step at time 0
    whose number is the factor, so a fit can search its log where it cannot search a `Drift` strength of 0 or less.

    **Parameters**

    - `factor` (float, default 1.0): the factor on the rates, 0 or more.
    - `of` (tuple of str, default ("depolarize", "pauli", "ad", "gad", "dephase", "reset", "readout")): the keys
      of the pieces whose rates it scales: a qubit's gate, wait, start, reset and read errors.

    **Raises**

    - `ValueError`: `factor` is below 0.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.forensics.faults import Scale
    from qliff.noise import Depolarize

    bell = Circuit(2).H(0).CX(0, 1).M(0, 1).detector(-1, -2)
    model = Depolarize(1e-3)
    for noise in (model, model + Scale(3.0).on(1)):
        print(f"{bell.noise(noise).dem().p.sum():.2e}")
    ```
    """

    rates = ("factor",)
    """`tuple[str]`: the names of the numbers a fit tunes and `vary` jitters: the factor."""

    def __init__(self, factor=1.0, *, of=_GATES):
        Check.at_least(factor, "Scale(factor)", 0.0, "Pass a factor of 0 or more, as in Scale(2.0).")
        Modifier.__init__(self, of, factor=factor, shape="step", over=None, at=0.0)

    @property
    def strength(self) -> float:
        """
        `float`: the factor less 1, the `Drift` strength: 0 leaves the rates as they are.
        """
        return self.params["factor"] - 1.0


def diagnose(shots, noise, *, draw: int = DRAW, seed: int = 0, blocks: int = BLOCKS) -> dict:
    """
    Compare a machine's shots with their circuit run under a model, fault set by fault set. A fault set's gap is the
    shots' x = -ln(1 - 2q) less the model's, read off every parity row (arXiv:2601.22286 Eq. 6), and a gap above 0
    means the shots hold more of that fault than the model.

    **Parameters**

    - `shots` (Shots or Both): a machine's shots, which know their circuit.
    - `noise` (Noise): the model to run the shots' circuit with, in place of any noise it has.
    - `draw` (int, default 4): the model's shots per real shot.
    - `seed` (int, default 0): the seed of the model's shots.
    - `blocks` (int, default 32): the jackknife blocks.

    **Returns**

    `dict`: each list sorted by |z|, largest first.

    - `"faults"`: one dict per fault set: `side` (the basis of a Both, else None), `dets`, `mechs` (its mechanisms),
      `qubits` (the qubits that read its detectors), `kind`, `x0` (the model's x), `gap`, `sigma`, and `z`. The
      `kind` says where its detectors sit in read layers and reading qubits: "first read", "last read", "one
      detector", "same qubit, next read", "same read, two qubits", "next read, two qubits", or "3+ detectors".
    - `"qubits"`, `"pairs"`, `"kinds"`: the gaps summed by place: `place` (a qubit "3", a pair "1-2", or a kind),
      `gap`, `x0`, `sigma`, `z`, and `faults` (the fault sets summed).
    - `"fit"`: per side, the parity `rows` used, the fault `sets`, and the sets `seen` by some row.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.forensics.faults import diagnose
    from qliff.noise import Depolarize

    c = Circuit(4).H(0).CX(0, 1).CX(1, 2).CX(2, 3).tick().CX(2, 3).CX(1, 2).CX(0, 1).H(0).tick().M(0, 1, 2, 3)
    for q in range(4):
        c.detector(q)
    model = Depolarize(2e-3)
    chip = c.noise(model + Depolarize(0.0, 2e-2).after("2q").on(1, 2)).sample(20_000, seed=1)
    top = diagnose(chip, model, seed=2)["qubits"][0]
    print(top["place"], round(top["z"]))
    ```
    """
    sides = list(shots.items()) if isinstance(shots, Both) else [(None, shots)]
    faults, fit, sums = [], {}, {"qubits": {}, "pairs": {}, "kinds": {}}
    for side, real in sides:
        circuit = real.circuit.bare().noise(noise)
        dem = circuit.dem()
        sets, mechs, x0, X, fit[str(side)] = _gaps(dem, real, circuit.sample(draw * len(real), seed=seed), blocks)
        reader, layer = _readers(real.circuit), _ticks(real.circuit)
        first, last = int(layer.min()), int(layer.max())
        sig = np.sqrt(_jack(X, blocks))
        at = {"qubits": {}, "pairs": {}, "kinds": {}}
        for j, dets in enumerate(sets):
            qs = sorted({int(reader[d]) for d in dets} - {-1})
            kind = _KINDS[_kind(dets, layer, reader, first, last)]
            g = float(X[j, 0])
            faults.append(
                dict(
                    side=side,
                    dets=list(dets),
                    mechs=mechs[j],
                    qubits=qs,
                    kind=kind,
                    x0=x0[j],
                    gap=g,
                    sigma=float(sig[j]),
                    z=g / sig[j] if sig[j] > 0 else 0.0,
                )
            )
            if np.isfinite(g):
                for q in qs:
                    at["qubits"].setdefault(str(q), []).append(j)
                for i, a in enumerate(qs):
                    for b in qs[i + 1 :]:
                        at["pairs"].setdefault(f"{a}-{b}", []).append(j)
                at["kinds"].setdefault(kind, []).append(j)
        for name, by in at.items():
            for label, js in by.items():
                v = X[js].sum(axis=0)[None]
                t = sums[name].setdefault(label, [0.0, 0.0, 0.0, 0])
                t[0], t[1], t[2], t[3] = (
                    t[0] + v[0, 0],
                    t[1] + sum(x0[j] for j in js),
                    t[2] + _jack(v, blocks)[0],
                    t[3] + len(js),
                )
    out = dict(faults=sorted(faults, key=lambda f: -abs(f["z"]) if np.isfinite(f["z"]) else 0.0), fit=fit)
    for name, by in sums.items():
        rows = [
            dict(place=k, gap=g, x0=b, sigma=float(np.sqrt(v)), z=g / np.sqrt(v) if v > 0 else 0.0, faults=n)
            for k, (g, b, v, n) in by.items()
        ]
        out[name] = sorted(rows, key=lambda r: -abs(r["z"]))

    return out


def sources(
    shots,
    noise,
    *,
    of=_GATES,
    kept=(),
    skip=(),
    draw: int = DRAW,
    seed: int = 0,
    blocks: int = BLOCKS,
    most: int = 5,
    bar=None,
) -> dict:
    """
    Find the qubits whose rates the shots ask the model to change, and the factor each needs. It picks qubits one at a
    time by largest |z| past `bar` with a factor from 0.2 to 5, drops a pick the later ones explain, and solves the
    kept and picked qubits together.

    **Parameters**

    - `shots` (Shots or Both): a machine's shots, which know their circuit.
    - `noise` (Noise): the model to run the shots' circuit with, in place of any noise it has.
    - `of` (tuple of str, default `Scale`'s): the keys of the pieces whose rates a factor scales.
    - `kept` (iterable of int, default ()): qubits that are always in the solve, such as ones already scaled.
    - `skip` (iterable of int, default ()): qubits that are never picked.
    - `draw` (int, default 4): the model's shots per real shot.
    - `seed` (int, default 0): the seed of the model's shots.
    - `blocks` (int, default 32): the jackknife blocks of consecutive shots.
    - `most` (int, default 5): the most qubits it picks.
    - `bar` (float or None, default None): the |z| a pick must pass. None uses max(4, sqrt(2 ln N)) for N qubits.

    **Returns**

    `dict`:

    - `"places"`: one dict per qubit not kept, by |z|: `place` (the qubit), `scale` (its factor less 1, given the
      kept qubits), `sigma`, and `z`.
    - `"picked"`: the qubits picked, in order.
    - `"step"`: {qubit: (factor, sigma, z)} for the kept and picked qubits, solved together.
    - `"bar"`: the bar used.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.forensics.faults import Scale, sources
    from qliff.noise import Depolarize

    c = Circuit(4).H(0).CX(0, 1).CX(1, 2).CX(2, 3).tick().CX(2, 3).CX(1, 2).CX(0, 1).H(0).tick().M(0, 1, 2, 3)
    for q in range(4):
        c.detector(q)
    model = Depolarize(2e-3)
    chip = c.noise(model + Scale(3.0).on(2)).sample(20_000, seed=3)
    found = sources(chip, model, seed=2)
    print(found["picked"], round(found["step"][2][0], 1))
    ```
    """
    sides = list(shots.items()) if isinstance(shots, Both) else [(None, shots)]
    places = sorted({q for _s, x in sides for q in range(x.circuit.num_qubits)})
    G, H = 0.0, []
    for _side, real in sides:
        bare = real.circuit.bare()
        circuit = bare.noise(noise)
        dem = circuit.dem()
        _sets, _mechs, _x0, _A, w, D, rows = _system(dem, real, circuit.sample(draw * len(real), seed=seed), blocks)

        def b(c):
            # common random numbers: copies at other rates differ only where those rates do
            x = coupled(c, FOOT * len(real), seed=derive(seed, "footprint"))
            v, _B, _v, good = _rows(_packed(dem, x), len(x), rows, x.weights if x.weighted else None, 2)

            return v, good

        b0, g0 = b(circuit)
        cols = []
        for q in places:
            v, good = b(bare.noise(noise + Scale(0.5, of=of).on(q)))
            cols.append(np.where(g0 & good, 2.0 * (b0 - v), 0.0))
        with np.errstate(all="ignore"):  # Accelerate raises spurious FP flags on these products
            a = np.column_stack(cols) * w[:, None] ** 0.5
            G = G + a.T @ a
            H.append((a * w[:, None] ** 0.5).T @ D)
    live = [i for i in range(len(places)) if G[i, i] > 0]
    bar = max(4.0, float(np.sqrt(2.0 * np.log(max(len(live), 2))))) if bar is None else bar

    def solve(S):
        M = np.linalg.pinv(G[np.ix_(S, S)])
        R = [M @ h[S] for h in H]
        c, sd = sum(r[:, 0] for r in R), np.sqrt(sum(_jack(r, blocks) for r in R))

        return c, sd, np.where(sd > 1e-9, c / np.maximum(sd, 1e-300), 0.0)

    chosen = [places.index(k) for k in kept if k in places and places.index(k) in live]
    rows = []
    for i in live:
        if i not in chosen:
            c, sd, z = solve(chosen + [i])
            rows.append(dict(place=places[i], scale=float(c[-1]), sigma=float(sd[-1]), z=float(z[-1])))
    picked = []
    while len(picked) < most:
        best = (None, 0.0)
        for i in live:
            if i not in chosen and places[i] not in skip:
                c, _sd, z = solve(chosen + [i])
                if _SPAN[0] <= 1.0 + c[-1] <= _SPAN[1] and abs(z[-1]) > abs(best[1]):
                    best = (i, z[-1])
        if best[0] is None or abs(best[1]) <= bar:
            break
        chosen.append(best[0])
        picked.append(places[best[0]])
    while picked:
        _c, _sd, z = solve(chosen)
        k = min((k for k, i in enumerate(chosen) if places[i] in picked), key=lambda k: abs(z[k]))
        if abs(z[k]) > bar:
            break
        picked.remove(places[chosen.pop(k)])
    c, sd, z = solve(chosen) if chosen else ([], [], [])
    step = {places[i]: (1.0 + float(c[k]), float(sd[k]), float(z[k])) for k, i in enumerate(chosen)}

    return dict(places=sorted(rows, key=lambda r: -abs(r["z"])), picked=picked, step=step, bar=bar)


def _gaps(dem, real, copy, blocks):
    from scipy import sparse
    from scipy.sparse.linalg import splu

    sets, mechs, x0, A, w, D, _rows_ = _system(dem, real, copy, blocks)
    F = (A.T @ sparse.diags(w) @ A).tocsc()
    seen = np.flatnonzero(F.diagonal() > 0)
    F = F[seen][:, seen]
    # a tiny ridge: sets the rows cannot tell apart get a huge sigma, not an error
    X = np.full((len(sets), D.shape[1]), np.nan)
    X[seen] = splu((F + sparse.diags(1e-9 * F.diagonal())).tocsc()).solve(np.asarray(A[:, seen].T @ (w[:, None] * D)))
    fit = dict(rows=int(len(w)), sets=len(sets), seen=len(seen))

    return sets, mechs, x0.tolist(), X, fit


def _rowsets(dem):
    key = [tuple(sorted(dem.dets(m).tolist())) for m in range(len(dem))]
    sets = sorted({k for k in key if k})
    gauge = set(np.asarray(dem.gauge).tolist())
    rows = {(d,) for d in range(dem.num_detectors)}
    for k in sets:
        rows.update((a, b) for i, a in enumerate(k) for b in k[i + 1 :])
        if len(k) > 2:
            rows.add(k)

    return key, sets, sorted(r for r in rows if not gauge & set(r))


def _system(dem, real, copy, blocks):
    from scipy import sparse

    key, sets, rows = _rowsets(dem)
    col = {k: j for j, k in enumerate(sets)}
    mechs, x0 = [[] for _ in sets], np.zeros(len(sets))
    for m, k in enumerate(key):
        if k:
            mechs[col[k]].append(m)
            x0[col[k]] += -np.log(max(1.0 - 2.0 * float(dem.p[m]), 1e-12))
    by = {}
    for j, k in enumerate(sets):
        for d in k:
            by.setdefault(d, []).append(j)
    ri, ci = [], []
    for i, s in enumerate(rows):
        cnt = {}
        for d in s:
            for j in by.get(d, ()):
                cnt[j] = cnt.get(j, 0) + 1
        ri += [i for j, c in cnt.items() if c & 1]
        ci += [j for j, c in cnt.items() if c & 1]
    A = sparse.csr_matrix((np.ones(len(ri)), (ri, ci)), shape=(len(rows), len(sets)))
    br, Br, vr, okr = _rows(_packed(dem, real), len(real), rows, None, blocks)
    bs, Bs, vs, oks = _rows(_packed(dem, copy), len(copy), rows, copy.weights if copy.weighted else None, blocks)
    ok = okr & oks
    A, w = A[ok], 1.0 / (vr + vs)[ok]
    d = (br - bs)[ok]
    D = np.column_stack([d, (Br - bs[:, None])[ok], (br[:, None] - Bs)[ok]])

    return sets, mechs, x0, A, w, D, [r for r, k in zip(rows, ok) if k]


def _packed(dem, shots) -> tuple:
    if not len(dem.gauge):
        return np.ascontiguousarray(shots.packed("detectors")).tobytes(), dem.num_detectors

    det = dem.read(shots.detectors)

    return np.packbits(det, axis=1, bitorder="little").tobytes(), det.shape[1]


def _rows(table, n, rows, wt, blocks):
    # b = -ln E[(-1)^parity] per row, on all shots and with each block left out, and its variance
    lam, out, m = _signs(table, n, rows, wt, blocks)
    ok = (lam > 0.1) & (out.min(axis=1) > 0.05)
    b = -np.log(np.where(ok, lam, 1.0))
    B = -np.log(np.where(ok[:, None], out, 1.0))
    v = np.where(ok, (1.0 - lam**2) / np.maximum(m * lam**2, 1e-300), np.inf)

    return b, B, v, ok


def _signs(table, n, rows, wt, blocks):
    edges = -(-np.arange(blocks + 1) * n // blocks)
    flat = np.fromiter((d for r in rows for d in r), np.uint32)
    ptr = np.cumsum([0] + [len(r) for r in rows]).astype(np.uint32)
    w = None if wt is None else np.asarray(wt, np.float64)
    counted = _core.frame_parities(
        *table, b"", 0, n, _abi.to_bytes(ptr, np.uint32), _abi.to_bytes(flat, np.uint32),
        weights=None if w is None else _abi.to_bytes(w, np.float64), edges=_abi.to_bytes(edges, np.uint64),
    )  # fmt: skip
    _odd, _read, odd_b, read_b = (np.frombuffer(b, np.float64) for b in counted)
    Wk = (
        np.diff(edges).astype(np.float64)
        if w is None
        else np.array([w[lo:hi].sum() for lo, hi in zip(edges[:-1], edges[1:])])
    )
    S = read_b.reshape(len(rows), blocks) - 2.0 * odd_b.reshape(len(rows), blocks)

    return (
        S.sum(axis=1) / Wk.sum(),
        (S.sum(axis=1)[:, None] - S) / (Wk.sum() - Wk),
        float(n) if w is None else w.sum() ** 2 / np.square(w).sum(),
    )


def _jack(X, blocks):
    K = blocks
    r, c = X[:, 1 : K + 1], X[:, K + 1 :]

    return (
        (K - 1)
        / K
        * (
            np.square(r - r.mean(axis=1, keepdims=True)).sum(axis=1)
            + np.square(c - c.mean(axis=1, keepdims=True)).sum(axis=1)
        )
    )


def _readers(circuit) -> np.ndarray:
    reader = [q for name, on, _arg in circuit.instructions if name in ("M", "MR") for q in on]

    return np.array([reader[max(r)] if len(r) else -1 for r in circuit.detectors], dtype=np.int64)


def _kind(dets, layer, reader, first, last) -> int:
    L, Q = {int(layer[d]) for d in dets}, {int(reader[d]) for d in dets}
    if last in L:
        return 1

    if L == {first}:
        return 0

    if len(dets) == 1:
        return 2

    if len(dets) > 2:
        return 6

    return 3 if len(Q) == 1 else 4 if len(L) == 1 else 5
