"""
`Turn`, `Stark` and `ZZ`: coherent rotations in stabiliser form. The walk (`crates/dem/src/turn.rs`) merges turns into
sums of Pauli amplitudes, each sum's site fires its branches at |amplitude|^2, and the cross terms between sites become
pair events, to fourth order in the amplitudes.
"""

from __future__ import annotations

import math
import warnings

import numpy as np

from .._abi import NONE
from .._util import Check, intp, see
from .. import _abi, _core
from .base import K_GATE, K_MEAS, MR, PAULI_OPS, Out, Piece, Schedule, M, per_pair, per_qubit
from .correlated import Correlated
from .damping import places, put
from .drift import walk

# P_e with e = 4 a + b (a on the first qubit, b on the second, each I X Y Z), and U = sum_e c_e P_e
_ONE = (np.eye(2), np.array([[0, 1], [1, 0]]), np.array([[0, -1j], [1j, 0]]), np.diag([1.0, -1.0]))
_P16 = np.array([np.kron(_ONE[e >> 2], _ONE[e & 3]) for e in range(16)])
_TIMES = np.einsum("cij,ajk,bki->abc", _P16, _P16, _P16) / 4.0  # P_a P_b = sum_c _TIMES[a, b, c] P_c
_PAIR_GEN = np.array([_P16[15], _P16[12], _P16[3], (_P16[5] + _P16[10]) / 2.0])
_PAIR_SUP = (1 << 14, 1 << 11, 1 << 2, (1 << 4) | (1 << 9))


def _walk(s: Schedule, circuit, key, q0, q1, sup, rel: bool) -> dict:
    """
    The walk (`crates/dem/src/turn.rs`): node table, sites, relations, as arrays. `rel`: find
    the relations too (up to four elements, cross terms to fourth order in the amplitudes).
    """
    from .._sample import _groups

    ops = (int(s.num_qubits), s.kind.astype(np.uint8).tobytes(), s.code.astype(np.uint8).tobytes(),
           *(np.asarray(v, np.uint32).tobytes() for v in (s.a, s.b, s.cond)))  # fmt: skip
    groups = (
        []
        if circuit is None
        else [list(map(int, g)) for name in ("detectors", "observables") for g in _groups(circuit, name)]
    )
    ptr = np.concatenate([[0], np.cumsum([len(g) for g in groups])]).astype(np.uint32)
    rec = np.array([r for g in groups for r in g], np.uint32)
    turns = (np.asarray(key, np.int64).tobytes(), np.asarray(q0, np.uint32).tobytes(), np.asarray(q1, np.uint32).tobytes(),
             np.asarray(sup, np.uint16).tobytes())  # fmt: skip
    raw = _core.turn_walk(ops, turns, (ptr.tobytes(), rec.tobytes()), 4 if rel else 0, 4)
    u32 = lambda k: np.frombuffer(raw[k], np.uint32).astype(np.int64)  # noqa: E731
    u16 = lambda k: np.frombuffer(raw[k], np.uint16).astype(np.int64)  # noqa: E731
    out = dict(kind=np.frombuffer(raw["kind"], np.uint8).astype(np.int64), maps=np.frombuffer(raw["maps"], np.int8).reshape(-1, 16).astype(np.int64),
               site_mask=u16("site_mask"), site_all=u16("site_all"), rel_tau=np.frombuffer(raw["rel_tau"], np.uint8).astype(np.int64),
               combo_pq=np.frombuffer(raw["combo_pq"], np.uint8).astype(np.int64), combo_m=np.frombuffer(raw["combo_m"], np.uint8).astype(np.int64),
               combo_empty=np.frombuffer(raw["combo_empty"], np.uint8).astype(bool))  # fmt: skip
    for k in ("na", "nb", "ma", "mb", "site_turn", "site_node", "rel_ptr", "rel_site", "combo_rel"):
        out[k] = u32(k)
    # elements of one syndrome add as amplitudes, i^phase each (0: the identity)
    rep = np.frombuffer(raw["site_rep"], np.uint8).reshape(-1, 16).astype(np.int64)
    ph = np.frombuffer(raw["site_phase"], np.uint8).reshape(-1, 16).astype(np.int64)
    onto = np.zeros((len(rep), 16, 16), complex)
    onto[:, 0, 0] = 1.0
    s_, e_ = np.nonzero(rep[:, 1:] > 0)
    onto[s_, e_ + 1, rep[s_, e_ + 1]] = 1j ** ph[s_, e_ + 1]
    s_, e_ = np.nonzero(rep[:, 1:] == 0)
    onto[s_, e_ + 1, 0] = 1j ** ph[s_, e_ + 1]
    out["onto"] = onto

    return out


def amps(w: dict, cturn: np.ndarray) -> np.ndarray:
    """
    Every node of a walk as its 16 Pauli amplitudes at P points, from the turn amplitudes `cturn` (turns, P, 16). A part
    node is the rotation about one element with that amplitude's size, and a product multiplies its two operands mapped
    into its frame.
    """
    kind, a, b, ma, mb, maps = (w[k] for k in ("kind", "na", "nb", "ma", "mb", "maps"))
    depth = np.zeros(len(kind), np.int64)
    for i in np.flatnonzero(kind).tolist():
        depth[i] = 1 + max(depth[a[i]], depth[b[i]] if kind[i] == 2 else 0)
    n = 4 if not cturn[..., 4:].any() and not maps[1:, 4:].any() and np.abs(maps[1:]).max(initial=0) < 4 else 16
    q = np.zeros((len(kind), cturn.shape[1], n), complex)
    t = kind == 0
    q[t] = cturn[a[t]][..., :n]
    times = _TIMES[:n, :n, :n]

    onto = np.zeros((len(maps), n, n))
    onto[:, 0, 0] = 1.0
    k_, e_ = np.nonzero(maps[:, 1:n])
    onto[k_, e_ + 1, np.abs(maps[k_, e_ + 1])] = np.sign(maps[k_, e_ + 1])

    def mapped(v, m):
        return np.einsum("kpe,ker->kpr", v, onto[m])

    for d in range(1, int(depth.max(initial=0)) + 1):
        i = np.flatnonzero((depth == d) & (kind == 1))
        if len(i):
            c = np.take_along_axis(q[a[i]], b[i][:, None, None], axis=2)[..., 0]
            phi = np.angle(1j * c)
            phi = np.where(phi > np.pi / 2, phi - np.pi, np.where(phi <= -np.pi / 2, phi + np.pi, phi))
            q[i] = 0.0
            q[i, :, 0] = np.sqrt(np.maximum(1.0 - np.abs(c) ** 2, 0.0))
            for k_, (ii, bb) in enumerate(zip(i.tolist(), b[i].tolist())):
                q[ii, :, bb] = c[k_] * np.exp(-1j * phi[k_])
        i = np.flatnonzero((depth == d) & (kind == 2))
        if len(i):
            q[i] = np.einsum("kpi,kpj,ijl->kpl", mapped(q[a[i]], ma[i]), mapped(q[b[i]], mb[i]), times)

    return q if n == 16 else np.concatenate([q, np.zeros((*q.shape[:2], 16 - n), complex)], axis=2)


def _cturn(theta, axis, pair) -> np.ndarray:
    """
    The 16 amplitudes of each turn: for one qubit, angle theta (turns, P) about axis (turns, 3)
    (rows of pair NaN), and for two, exp(-i H / 2) with H = pair . (ZZ, ZI, IZ, (XX + YY) / 2).
    """
    out = np.zeros((*theta.shape, 16), complex)
    one = np.isnan(pair[:, 0])
    out[one, :, 0] = np.cos(theta[one] / 2.0)
    out[one, :, 1:4] = -1j * np.sin(theta[one] / 2.0)[..., None] * axis[one][:, None, :]
    two = np.flatnonzero(~one)
    if len(two):
        rows, inv = np.unique(pair[two], axis=0, return_inverse=True)
        for r, row in enumerate(rows):
            val, vec = np.linalg.eigh(np.einsum("d,dij->ij", row, _PAIR_GEN))
            u = (vec * np.exp(-0.5j * val)) @ vec.conj().T
            out[two[inv.ravel() == r]] = (np.einsum("eij,ji->e", _P16, u) / 4.0)[None, None, :]

    return out


def _closure(w: dict, tops) -> np.ndarray:
    kind, a, b = w["kind"], w["na"], w["nb"]
    seen, todo = set(), list(tops)
    while todo:
        i = todo.pop()
        if i not in seen:
            seen.add(i)
            todo += [a[i], b[i]] if kind[i] == 2 else [a[i]] if kind[i] == 1 else []

    return np.array(sorted(seen), np.int64)


class Turn(Correlated, Piece):
    """
    A coherent over-rotation: every gate turns its qubits a little too far about an axis. On top of the mean turn
    come a slow part drawn per shot and a fast part drawn per gate, both about the same axis.

    **Parameters**

    - `mu` (float, array, or rows, radians): the mean turn. For one axis: an angle, or an array by
      device qubit. For several axes: a rotation vector of those components, one for all or one row
      per device qubit. A qubit turns by the vector's length about its direction.
    - `axis` (str): "X", "Y" or "Z", or several of them, such as "XZ" or "XYZ". Give a qubit one
      `Turn`: two on one qubit are walked apart.
    - `sigma` (float, or array by device qubit, default 0.0, radians): the spread of the slow part,
      normal, drawn per shot.
    - `fast` (float, or array by device qubit, default 0.0, radians): the spread of the fast part,
      normal, drawn at every gate. With several axes it may give one spread per axis instead, as
      `mu` gives its vector: one for all, or one row per device qubit, each about its own axis.
    - `memory` (float, default inf, seconds): the correlation time of the slow part. `math.inf` holds
      it for the shot.
    - `levels` (int, default 8): how many levels stand in for the slow part's normal law, 1 or more.
    - `step` (str or float, default "tick"): when the slow part may be redrawn: "tick", "layer", or
      seconds.
    - `pair` (four floats, or dict {(qa, qb): four floats}, default 0.0, radians): (zz, zi, iz, sw).
      Each two-qubit gate is followed by exp(-i H / 2), H = zz ZZ + zi ZI + iz IZ + sw (XX + YY) / 2
      on (its first qubit, its second): a wrong conditional phase, a phase on each qubit, and a
      partial swap of |01> and |10>. One row for all gates, or a dict by device pair.

    **Raises**

    - `ValueError`: `axis` does not name one to three different axes of X, Y and Z, `memory` is below
      0, or `levels` is below 1.
    - `ValueError` (at compile): `mu` has the wrong shape, an angle is not finite, `sigma` or `fast`
      is below 0 or sits on a qubit with no axis, `pair` is not four finite numbers, or a `pair` dict
      lacks a gated pair.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.noise import Turn

    # each X turns 0.3 radians too far: a flip with chance sin^2(0.15)
    c = Circuit(1).X(0).M(0)
    print(c.noise(Turn(0.3, "X")).sample(1000, seed=1).counts())
    ```
    """

    rates = ("mu", "sigma", "fast", "pair")
    """The parameters that a fit tunes and `vary` jitters."""

    def __init__(self, mu, axis: str, sigma=0.0, fast=0.0, memory=math.inf, *, levels=8, step="tick", pair=0.0):
        axis = axis if isinstance(axis, str) else "".join(axis)
        if not (axis and len(set(axis)) == len(axis) and set(axis) <= set("XYZ")):
            Check.fail(
                "Turn(axis=...)",
                "name one to three different axes of X, Y and Z",
                axis,
                'Pass axis="X", or axis="XZ" for a rotation vector.',
            )
        if not memory >= 0.0:
            Check.fail(
                "memory",
                "be 0 seconds or more",
                memory,
                "Pass memory=0 or more (math.inf holds the slow part for the shot).",
            )
        if int(levels) < 1:
            Check.fail("levels", "be at least 1", levels, "Pass levels=8.")
        Piece.__init__(
            self, mu=mu, axis=axis, sigma=sigma, fast=fast, memory=memory, levels=levels, step=step, pair=pair
        )

    def _numbers(self, q, s: Schedule) -> tuple:
        k, mu = len(self.axis), np.asarray(self.mu, dtype=np.float64)
        if mu.ndim not in ((0, 1) if k == 1 else (1, 2)) or (k > 1 and mu.shape[-1] != k):
            Check.fail("Turn(mu=...)", "be one angle, or one per device qubit" if k == 1 else f"be a vector of {k}, or one row of {k} per device qubit, for axis={self.axis!r}",
                       mu.shape, "Pass mu with one number for each letter of axis.")  # fmt: skip
        mu = (
            per_qubit(mu, q, s)[:, None]
            if k == 1
            else np.broadcast_to(mu, (len(q), k)) if mu.ndim == 1 else mu[s.chip[q]]
        )
        v = np.zeros((len(q), 3))
        v[:, ["XYZ".index(c) for c in self.axis]] = mu
        theta = v[:, "XYZ".index(self.axis)] if k == 1 else np.sqrt((v * v).sum(axis=1))
        axis = np.where(theta[:, None] != 0.0, v / np.where(theta == 0.0, 1.0, theta)[:, None], 0.0)
        if k == 1:
            axis[:, "XYZ".index(self.axis)] = 1.0
        sigma, fast = per_qubit(self.sigma, q, s), np.asarray(self.fast, dtype=np.float64)
        # sigma stays one spread about the mean axis: one per axis needs a levels^3 grid per qubit in _slow
        if k > 1 and (fast.ndim == 2 or (fast.ndim == 1 and fast.shape[0] == k)):
            got = fast if fast.ndim == 1 else fast[s.chip[q]]
            fast = np.zeros((len(q), 3))
            fast[:, ["XYZ".index(c) for c in self.axis]] = got
        else:
            fast = per_qubit(fast, q, s)
        if not (
            np.isfinite(theta).all() and (sigma >= 0).all() and (fast >= 0).all() and np.isfinite(sigma).all()
            and np.isfinite(fast).all()
        ):  # fmt: skip
            Check.fail("Turn(mu=..., sigma=..., fast=...)", "be finite radians, with sigma and fast 0 or more", (self.mu, self.sigma, self.fast),
                       "Pass finite angles in radians, with sigma=0 or more and fast=0 or more.")  # fmt: skip
        if (~axis.any(axis=1) & ((sigma > 0) | ((fast > 0) if fast.ndim == 1 else False))).any():
            Check.fail("Turn(sigma=..., fast=...)", "turn about a qubit's own axis, which needs a mean turn or one axis", (self.mu, self.axis),
                       'Give the qubit a mu other than 0, or pass one axis such as axis="Z".')  # fmt: skip

        return theta, axis, sigma, fast

    def _pairs(self, s: Schedule) -> tuple:
        rows = np.flatnonzero((s.kind == K_GATE) & (s.b != NONE) & (s.cond == 0))
        p = self.pair
        if not isinstance(p, dict) and not np.any(np.asarray(p, dtype=np.float64)):
            return rows[:0], np.zeros((0, 4))

        a, b = s.a[rows], s.b[rows]
        if isinstance(p, dict):
            out = np.empty((len(rows), 4))
            for i, (qa, qb) in enumerate(zip(s.chip[a].tolist(), s.chip[b].tolist())):
                hit = p.get((qa, qb))
                if hit is None:
                    hit = p.get((qb, qa))
                    if hit is None:
                        Check.fail(
                            "Turn(pair=...)",
                            "name every pair a two-qubit gate acts on",
                            (qa, qb),
                            f"Add {(qa, qb)}: (zz, zi, iz, sw) to the pair dict.",
                        )
                    hit = np.asarray(hit, np.float64)[[0, 2, 1, 3]]  # the pair the other way: ZI and IZ swap
                out[i] = hit
        else:
            out = np.broadcast_to(np.asarray(p, np.float64), (len(rows), 4)).copy()
        if out.shape[1:] != (4,) or not np.isfinite(out).all():
            Check.fail(
                "Turn(pair=...)",
                "be four finite numbers (zz, zi, iz, sw) for each gate",
                np.shape(p),
                "Pass pair=(zz, zi, iz, sw), or a dict of such rows by device pair.",
            )
        if self.where.qubits is not None:
            keep = np.isin(a, self.where.qubits) & np.isin(b, self.where.qubits)
            rows, out = rows[keep], out[keep]

        return rows, out

    def lower(self, s: Schedule, out: Out) -> None:
        """
        Write this piece's faults into `out` (see `Piece.lower`).
        """
        ops = tuple(((3 + a, 0),) for a in range(3))
        turns = list(self._turns(s))
        for at, q, after, ang in turns:
            theta, axis, sigma, fast = self._numbers(q, s)
            theta = theta if ang is None else ang
            # fast turn f about n: N = n . (X, Y, Z) with p = (1 - exp(-fast^2 / 2)) / 2, as Paulis P with p n_P^2.
            # Twirled: P with E[sin^2(theta / 2)] n_P^2.
            if fast.ndim == 2:
                # per axis a, twirled: (1 - cos(theta n_a) e^(-(f_a^2 + sigma^2 n_a^2) / 2)) / 2
                # per axis a, not twirled: (1 - e^(-f_a^2 / 2)) / 2
                var = fast * fast + (sigma * sigma * self.twirled)[:, None] * axis * axis
                p = (
                    (1.0 - np.cos(theta[:, None] * axis) * np.exp(-var / 2.0)) / 2.0
                    if self.twirled
                    else -np.expm1(-var / 2.0) / 2.0
                )
                put(out, at, q, None, ops, p, None, after)
                continue
            var = fast * fast + sigma * sigma * self.twirled
            p = (1.0 - np.cos(theta) * np.exp(-var / 2.0)) / 2.0 if self.twirled else -np.expm1(-var / 2.0) / 2.0
            put(out, at, q, None, ops, p[:, None] * axis * axis, None, after)
        prow, pval = self._pairs(s)
        if self.twirled:
            if len(prow):
                c = _cturn(np.zeros((len(prow), 1)), np.zeros((len(prow), 3)), pval)[:, 0]
                put(out, prow, s.a[prow], s.b[prow], PAULI_OPS[15], np.abs(c[:, 1:]) ** 2, None, True)

            return

        theta, axis, sigma, _fast = self._numbers(np.arange(s.num_qubits), s)
        support = (axis != 0.0) & ((theta != 0.0) | (sigma > 0.0))[:, None]
        tk, tq, ta = [], [], []
        for at, q, after, ang in turns:
            tk.append(3 * np.asarray(at, np.int64) + 2 * after)
            tq.append(np.asarray(q, np.int64))
            ta.append(theta[q] if ang is None else np.asarray(ang, np.float64))
        tk, tq = (np.concatenate(v) if v else np.zeros(0, np.int64) for v in (tk, tq))
        ta = np.concatenate(ta) if ta else np.zeros(0)
        sup1 = (support[tq] * np.array([1, 2, 4])).sum(axis=1)
        keep = (sup1 > 0) & ((ta != 0.0) | (sigma[tq] > 0.0))
        tk, tq, ta, sup1 = tk[keep], tq[keep], ta[keep], sup1[keep]
        psup = np.array([sum(m for m, v in zip(_PAIR_SUP, row) if v != 0.0) for row in pval], np.int64)
        live = psup > 0
        prow, pval, psup = prow[live], pval[live], psup[live]
        key = np.concatenate([3 * prow + 2, tk])
        q0 = np.concatenate([s.a[prow], tq])
        q1 = np.concatenate([s.b[prow], np.full(len(tq), NONE, np.int64)])
        sup = np.concatenate([psup, sup1])
        nt2 = len(prow)
        if not len(key):
            return

        memo = ("turn", key.tobytes(), q0.tobytes(), q1.tobytes(), sup.tobytes())
        if memo not in out.memo:
            if len(out.memo) >= 8:
                out.memo.clear()
            out.memo[memo] = _walk(s, getattr(out, "circuit", None), key, q0, q1, sup, rel=(sigma == 0.0).all())
        w = out.memo[memo]
        if not len(w["site_turn"]):
            return

        tq_all = np.where(np.arange(len(key)) >= nt2, q0, 0)
        pair = np.full((len(key), 4), np.nan)
        pair[:nt2] = pval
        th = np.concatenate([np.zeros(nt2), ta])
        c = amps(w, _cturn(th[:, None], axis[tq_all], pair))[:, 0]
        st, node = w["site_turn"], w["site_node"]
        mask = w["site_mask"]
        two = q1[st] != NONE
        c = np.einsum("se,ser->sr", c[node], w["onto"])
        wt = np.abs(c) ** 2
        bits = (mask[:, None] >> np.arange(15)) & 1
        wt = np.where(bits.astype(bool), wt[:, 1:], 0.0)
        chain = np.full(len(st), -1)
        if (sigma > 0.0).any():
            chain, wt = self._slow(s, out, w, key, q0, q1, nt2, theta, axis, sigma, pair, wt)
        corr = None if (sigma > 0.0).any() or not len(w["rel_ptr"]) > 1 else _relations(out, w, c, wt, key, q1)
        self._write(s, out, key, q0, q1, st, two, wt, chain, corr)

    def _turns(self, s: Schedule):
        for at, q, after, _dt in places(self, s):
            yield at, q, after, None

    def _slow(self, s, out, w, key, q0, q1, nt2, theta, axis, sigma, pair, wt):
        # a view's levels: E[sum |c_P|^2] given the lead qubit's slow draw
        kind = w["kind"]
        owner = np.where((kind == 0) & (w["na"] >= nt2), q0[np.minimum(w["na"], len(q0) - 1)], -1)
        x, wl = np.polynomial.hermite_e.hermegauss(int(self.levels))
        wl = wl / wl.sum()
        st, node = w["site_turn"], w["site_node"]
        chain = np.full(len(st), -1)
        leads = {}
        for i, top in enumerate(node.tolist()):
            every = _closure(w, [top])
            o = owner[every]
            spread = np.bincount(intp(o[o >= 0]), minlength=len(sigma)) * sigma
            slow = np.flatnonzero(spread > 0.0)
            if len(slow):
                order = slow[np.argsort(-spread[slow], kind="stable")]
                # the other qubits average on 3 nodes each (2 past 6 qubits), and past 10 the lightest sit at their mean
                leads.setdefault((int(order[0]), tuple(order[1:11].tolist())), []).append(i)
        chains = {lead: out.chains(1, np.ones(len(wl)), wl) for lead in sorted({k[0] for k in leads})}
        if math.isfinite(self.memory):
            # a sum reads the draw at its end: exact while memory is much longer than a sum's span
            for ch in chains.values():
                self._walk(s, out, ch, 1, lambda gap: self.rho(gap) * np.eye(len(wl)) + (1.0 - self.rho(gap)) * wl)
        views = {}
        for (lead, rest), idx in leads.items():
            xs, ws = np.polynomial.hermite_e.hermegauss(3 if len(rest) <= 6 else 2)
            ws = ws / ws.sum()
            grid = np.stack(np.meshgrid(x, *[xs] * len(rest), indexing="ij"), axis=-1).reshape(-1, 1 + len(rest))
            weight = np.prod(np.stack(np.meshgrid(wl, *[ws] * len(rest), indexing="ij"), axis=-1), axis=-1).reshape(
                len(x), -1
            )
            weight = weight / weight.sum(axis=1, keepdims=True)
            every = _closure(w, node[idx].tolist())
            sub = {k: w[k][every] for k in ("kind", "ma", "mb")}
            k_ = sub["kind"]
            sub["na"] = np.where(k_ > 0, np.searchsorted(every, w["na"][every]), np.arange(len(every)))
            sub["nb"] = np.where(k_ == 2, np.searchsorted(every, w["nb"][every]), w["nb"][every])
            sub["maps"] = w["maps"]
            tn = w["na"][every]
            o = owner[every]
            ang = np.repeat(np.where(o >= 0, theta[np.maximum(o, 0)], 0.0)[:, None], len(grid), axis=1)
            for col, qq in enumerate((lead, *rest)):
                ang[o == qq] += sigma[qq] * grid[:, col]
            ct = _cturn(ang, axis[np.maximum(o, 0)], pair[np.where(k_ == 0, tn, 0)])
            ct[k_ != 0] = 0.0
            got = amps(sub, ct)[np.searchsorted(every, node[idx])]
            got = np.einsum("kpe,ker->kpr", got, w["onto"][idx])
            for i, amp in zip(idx, got):
                cols = np.flatnonzero((w["site_mask"][i] >> np.arange(15)) & 1)
                level = np.array(
                    [((np.abs(amp[:, 1 + e]) ** 2).reshape(len(x), -1) * weight).sum(axis=1) for e in cols]
                )
                total = level.sum(axis=0)
                if not total.max() > 0.0:
                    continue
                wt[i] = 0.0
                wt[i, cols] = level @ wl / (total @ wl)
                tag = (lead, *np.round(total, 15).tolist())
                if tag not in views:
                    views[tag] = out.views([chains[lead]], total)
                chain[i] = views[tag]

        return chain, wt

    def _write(self, s, out, key, q0, q1, st, two, wt, chain, corr):
        at, after = key[st] // 3, key[st] % 3 == 2
        for shape in (False, True):
            for side in (False, True):
                sel = np.flatnonzero((two == shape) & (after == side))
                if not len(sel):
                    continue
                ops = PAULI_OPS[15] if shape else PAULI_OPS[3]
                cols = slice(0, 15) if shape else slice(0, 3)
                b = q1[st[sel]] if shape else None
                fixed, held = sel[chain[sel] < 0], sel[chain[sel] >= 0]
                if corr is None:
                    put(
                        out,
                        at[fixed],
                        q0[st[fixed]],
                        None if b is None else q1[st[fixed]],
                        ops,
                        wt[fixed][:, cols],
                        None,
                        side,
                    )
                else:
                    corr.write(out, fixed, at, q0[st], q1[st], ops, wt[:, cols], side, shape)
                if len(held):
                    cs = wt[held][:, cols].any(axis=0)
                    out.faults(at[held], q0[st[held]], None if b is None else q1[st[held]], ops=tuple(o for o, k in zip(ops, cs) if k),
                               weights=wt[held][:, cols][:, cs], after=side, chains=chain[held][:, None])  # fmt: skip
        if corr is not None:
            corr.switches(out, at, after, q0[st], q1[st], two)


def _relations(out: Out, w: dict, c: np.ndarray, wt: np.ndarray, key: np.ndarray, q1: np.ndarray):
    """
    The interference the sites leave out: each cross term of a relation, priced at the mean numbers, splits between its
    ket and bra error sets by their probabilities, so each stays >= 0. A set of one branch moves its site's weight, a
    set of two becomes a pair event (the later site's law given the earlier one's branch), and larger sets (sixth order)
    are left out.
    """
    st, mask = w["site_turn"], w["site_mask"]
    ns = len(st)
    ptr, rsite = w["rel_ptr"], w["rel_site"]
    crel, cm, cpq = w["combo_rel"], w["combo_m"], w["combo_pq"]
    live = ~w["combo_empty"]
    sz = np.diff(ptr)[crel]
    off = np.concatenate([[0], np.cumsum(2 * sz)])[:-1]
    j = np.arange(4)
    valid = j[None, :] < sz[:, None]
    S = np.where(valid, rsite[np.minimum(ptr[crel][:, None] + j, len(rsite) - 1)], 0)
    P = np.where(valid, cpq[np.minimum(off[:, None] + 2 * j, len(cpq) - 1)], 0)
    Q = np.where(valid, cpq[np.minimum(off[:, None] + 2 * j + 1, len(cpq) - 1)], 0)
    # a relation's term: Re(i^m prod_k c_k(P_k) c_k(Q_k)^*), ket elements P, bra elements Q
    term = np.real(np.prod(np.where(valid, c[S, P] * np.conj(c[S, Q]), 1.0), axis=1) * 1j**cm) * live

    def branch(E):
        return valid & (E > 0) & ((mask[S] >> np.maximum(E - 1, 0)) & 1 == 1)

    inA, inB = branch(P), branch(Q)
    wA = np.where(inA, wt[S, np.maximum(P - 1, 0)], 1.0).prod(axis=1)
    wB = np.where(inB, wt[S, np.maximum(Q - 1, 0)], 1.0).prod(axis=1)
    share = np.where(wA + wB > 0.0, wA / np.where(wA + wB > 0.0, wA + wB, 1.0), 0.5)
    single, dropped = np.zeros_like(wt), 0.0
    pk, pt = [], []
    for inE, E, t in ((inA, P, term * share), (inB, Q, term * (1.0 - share))):
        # every set takes part, even at a term of 0, so a fit moves numbers without a new compile
        n = inE.sum(axis=1) * live
        r = np.flatnonzero(n == 1)
        col = np.argmax(inE[r], axis=1)
        np.add.at(single, (S[r, col], E[r, col] - 1), t[r])
        r = np.flatnonzero(n == 2)
        cols = np.argsort(~inE[r], axis=1, kind="stable")[:, :2]
        pk.append(np.stack([S[r, cols[:, 0]], E[r, cols[:, 0]], S[r, cols[:, 1]], E[r, cols[:, 1]]], axis=1))
        pt.append(t[r])
        dropped += float(np.abs(t[n >= 3]).sum())
    base = np.maximum(wt + single, 0.0)
    two = q1[st] != NONE
    rank = np.empty(ns, np.int64)
    rank[np.lexsort((np.arange(ns), two, key[st]))] = np.arange(ns)
    pk, pt = np.concatenate(pk), np.concatenate(pt)
    first = rank[pk[:, 0]] < rank[pk[:, 2]]
    lead = np.where(first[:, None], pk[:, :2], pk[:, 2:])
    follow = np.where(first[:, None], pk[:, 2:], pk[:, :2])
    wk = base[lead[:, 0], lead[:, 1] - 1]
    # a pair event t more likely: the leader fires t more often, and the follower reads t / w_k more where it did
    more = np.zeros_like(base)
    np.add.at(more, (lead[:, 0], lead[:, 1] - 1), np.where(wk > 0.0, pt, 0.0))
    keys, inv = np.unique(
        np.stack([lead[:, 0], follow[:, 0], lead[:, 1], follow[:, 1]], axis=1), axis=0, return_inverse=True
    )
    lift = np.zeros(len(keys))
    np.add.at(lift, inv.ravel(), np.where(wk > 0.0, pt / np.where(wk > 0.0, wk, 1.0), 0.0))
    base = np.maximum(base + more, 0.0)
    klb, at = np.unique(keys[:, :3], axis=0, return_inverse=True)
    law = base[klb[:, 1]].copy()
    np.add.at(law, (at.ravel(), keys[:, 3] - 1), lift)
    law = np.maximum(law, 0.0)
    # a law past 1 (fourth order runs out at very large angles) is scaled to 1
    base /= np.maximum(base.sum(axis=1, keepdims=True), 1.0)
    law /= np.maximum(law.sum(axis=1, keepdims=True), 1.0)

    return _Corr(out, base, klb, law, two, dropped)


class _Corr:
    """
    The pair events as hidden chains: a leading site sets a chain of 1 + its branches to 1 + the branch that fired, and
    a follower reads its view "not b" with gain 1 - mu_b, while a switch site reads "b" for what scaling cannot give.
    The chains and couplings are the walk's, and only the gains and tables carry the numbers.
    """

    def __init__(self, out, base, klb, law, two, dropped):
        self.base, self.two, self.dropped = base, two, dropped
        k, l, b = klb.T if len(klb) else (np.zeros(0, np.int64),) * 3
        self.chain, nots, ons = {}, {}, {}
        for shape, n in ((False, 4), (True, 16)):
            mine = np.unique(k[two[k] == shape])
            if not len(mine):
                continue
            first = out.chains(len(mine), np.ones(n))
            self.chain.update(zip(mine.tolist(), range(first, first + len(mine))))
            kb = np.unique(klb[two[k] == shape][:, [0, 2]], axis=0)
            of = [self.chain[i] for i in kb[:, 0].tolist()]
            hot = np.zeros((len(kb), n))
            hot[np.arange(len(kb)), kb[:, 1]] = 1.0
            v_not, v_on = out.views(of, 1.0 - hot), out.views(of, hot)
            for r, (kk, bb) in enumerate(kb.tolist()):
                nots[(kk, bb)], ons[(kk, bb)] = v_not + r, v_on + r
        on = base[l] > 0.0
        ratio = np.where(on, law / np.where(on, base[l], 1.0), np.inf)
        mu = np.where(on.any(axis=1), np.clip(ratio.min(axis=1), 0.0, 1.0), 1.0)
        rest = np.maximum(law - mu[:, None] * base[l], 0.0)
        self.couple: dict = {}
        for kk, ll, bb, m in zip(k.tolist(), l.tolist(), b.tolist(), mu.tolist()):
            self.couple.setdefault(ll, []).append((nots[(kk, bb)], 1.0 - m))
        self.switch = (
            (l, np.array([ons[(kk, bb)] for kk, bb in zip(k.tolist(), b.tolist())], np.int64), rest) if len(k) else None
        )

    def write(self, out, sel, at, q0, q1, ops, wt, side, shape):
        if not len(sel):
            return
        width = max((len(self.couple.get(i, ())) for i in sel.tolist()), default=0)
        chains, gains = np.full((len(sel), max(width, 1)), -1), np.zeros((len(sel), max(width, 1)))
        for r, i in enumerate(sel.tolist()):
            for c, (v, g) in enumerate(self.couple.get(i, ())):
                chains[r, c], gains[r, c] = v, g
        fire = np.array([self.chain.get(i, -1) for i in sel.tolist()])
        out.faults(at[sel], q0[sel], q1[sel] if shape else None, ops=ops, weights=self.base[sel][:, 0 : 15 if shape else 3], after=side,
                   chains=chains if width else None, gains=gains if width else None, fire=(fire, -1) if (fire >= 0).any() else None)  # fmt: skip

    def switches(self, out, at, after, q0, q1, two):
        if self.switch is None:
            return
        l, view, table = self.switch
        fire = np.array([self.chain.get(i, -1) for i in l.tolist()])
        for shape in (False, True):
            for side in (False, True):
                r = np.flatnonzero((two[l] == shape) & (after[l] == side))
                if not len(r):
                    continue
                f = fire[r]
                out.faults(at[l[r]], q0[l[r]], q1[l[r]] if shape else None, ops=PAULI_OPS[15] if shape else PAULI_OPS[3],
                           weights=table[r][:, : 15 if shape else 3], after=side, chains=view[r][:, None],
                           fire=(f, -1) if (f >= 0).any() else None)  # fmt: skip


BITS = 8
_KEEP = (
    1,
    2,
    3,
    4,
    5,
    7,
)  # S, S_DAG, X, Y, Z, CZ keep a read qubit's Z a bit (X and Y flip it), as does a CX it controls


def known(s: Schedule) -> tuple[np.ndarray, ...]:
    """
    Per qubit, the spans of time its Z is a bit a measurement read: (qubit, from, to, the
    M or MR that read it, flipped since), from the read's start (the coupling commutes
    with it) to the first op that moves its Z (an R holds it to its own end, an MR is a
    span of its own). An X or Y on it starts a span flipped.
    """
    out, open_ = [], {}

    def end(q, t):
        src, t0, flip = open_.pop(q)
        if t > t0:
            out.append((q, t0, t, src, flip))

    for i, (kind, code, a, b, cond, t0, dt) in enumerate(
        zip(*(x.tolist() for x in (s.kind, s.code, s.a, s.b, s.cond, s.t0, s.dt)))
    ):
        if kind == K_MEAS:
            if a in open_:
                end(a, t0 + dt if code not in (M, MR) else t0)
            if code in (M, MR):
                open_[a] = (i, t0, 0)
                if code == MR:
                    end(a, t0 + dt)
            continue
        for q in (a,) if b == NONE else (a, b):
            if q in open_:
                if cond != 0 or not (code in _KEEP or (code == 6 and q == a)):
                    end(q, t0)
                elif code in (3, 4):
                    src, _t0, flip = open_[q]
                    end(q, t0)
                    open_[q] = (src, t0, 1 - flip)
    for q in list(open_):
        end(q, s.duration)

    return tuple(np.asarray(x) for x in zip(*out)) if out else tuple(np.zeros(0, dtype=np.int64) for _ in range(5))


def odds(s: Schedule, rows) -> np.ndarray:
    """
    P(outcome 1) of the measurements at op rows `rows` without noise: 0 or 1 where the
    circuit fixes it, else 0.5, since a stabiliser circuit's record is a fixed bit or a fair
    coin (`qliff.dem.noiseless`).
    """
    ops = np.zeros((s.num_ops, 4), dtype=np.uint32)
    ops[:, 0] = s.kind.astype(np.uint32) | (s.code.astype(np.uint32) << 8)
    ops[:, 1] = s.a
    meas = s.kind == K_MEAS
    ops[:, 2] = np.where(meas, 0, s.b)
    ops[:, 3] = np.where(meas, 0, s.cond)
    from ..dem import noiseless

    cols, ones = noiseless(_core.Program(s.num_qubits, {"ops": _abi.to_bytes(ops, "<u4")}), 64)
    rec = np.array([0.5 if c else float(ones >> j & 1) for j, c in enumerate(cols)])
    record = np.cumsum(meas & (s.code != 2)) - 1

    return rec[record[np.asarray(rows, dtype=np.int64)]]


class ZZ(Piece):
    """
    Static ZZ: the coupling two coupled qubits keep while their coupler is off. Beside a coupled neighbor in |1>,
    a waiting qubit turns by zeta * t about Z, while the neighbor's Z is a bit a measurement read.

    **Parameters**

    - `zeta` (float, (n, n) array, or dict {(qa, qb): float}, radians per second): the coupling, 2 pi
      times the shift in Hz. One number for all coupled pairs, an array by device qubits, or a dict
      by device pair. A pair the dict lacks gets 0.

    **Raises**

    - `ValueError` (at compile): `zeta` is not finite, `on()` names pairs, the piece is re-aimed away
      from idle time, or one stretch of a qubit's Z waits beside more than 8 measurements.
    - `UserWarning` (warned, not raised): a measurement runs before the op that ends a wait but is
      listed after it, so the wait is left out.

    **Example**

    ```python run
    import math
    from qliff import Circuit
    from qliff.noise import ZZ

    # qubit 0 waits in |+> beside qubit 1, read as 1, then is read in X
    c = Circuit(2).CZ(0, 1).X(1).H(0).tick().M(1).tick(1e-6).H(0).M(0)
    print(c.noise(ZZ(2 * math.pi * 60e3)).sample(1000, seed=1).counts())
    ```
    """

    events = ("idle",)
    """Where it lands: in idle time beside a read neighbor."""
    rates = ("zeta",)
    """The parameters that a fit tunes and `vary` jitters."""

    def __init__(self, zeta):
        super().__init__(zeta=zeta)

    def lower(self, s: Schedule, out: Out) -> None:
        """
        Write this piece's faults into `out` (see `Piece.lower`).
        """
        self.stays("in idle time beside a coupled neighbor (aim it with on(qubits))")
        if self.where.pairs is not None:
            Check.fail(
                "ZZ(...).on(...)",
                "name the qubits that turn, not pairs",
                self.where.pairs,
                "Pass qubits: ZZ(zeta).on(0, 1).",
            )
        key = ("zz", id(s.layout), s.chip.tobytes(), self.where.qubits)
        if key not in out.memo:
            if len(out.memo) >= 8:
                out.memo.clear()
            out.memo[key] = (s.layout, self._places(s))
        places = out.memo[key][1]
        if places is None:
            return

        (sid, src, a, b, sign, overlap, flip), (close, sq), p1 = places
        if isinstance(self.zeta, dict):
            zeta = {tuple(int(q) for q in k): float(v) for k, v in self.zeta.items()}
            z = np.array(
                [zeta.get((x, y), zeta.get((y, x), 0.0)) for x, y in zip(s.chip[a].tolist(), s.chip[b].tolist())]
            )
        else:
            z = per_pair(self.zeta, a, b, s)
        if not np.isfinite(z).all():
            Check.fail("ZZ(zeta=...)", "be a finite number of radians per second", float(z[~np.isfinite(z)][0]),
                       "Pass zeta in radians per second: 2 * math.pi times the shift in Hz.")  # fmt: skip
        turn = sign * z * overlap  # radians where the read `src` found 1 (0 where `flip`: the bit flipped since)

        # one Z site per stretch at sin^2(Phi(m) / 2), Phi(m) = c + sum_k a_k m_k over the bits m_k it reads
        pair, which = np.unique(sid * (s.num_ops + 1) + src, return_inverse=True)
        lean = np.bincount(intp(which), turn * (1 - 2 * flip), len(pair))
        stretch, k_src = pair // (s.num_ops + 1), pair % (s.num_ops + 1)
        c = np.bincount(intp(sid), turn * flip, len(close))
        rows, chains, top = [], [], []
        for st in np.unique(stretch).tolist():
            hit = np.flatnonzero(stretch == st)
            if len(hit) > BITS:
                Check.fail(f"ZZ on qubit {int(sq[stretch[hit[0]]])}", f"read at most {BITS} measurements in one stretch of its Z", len(hit),
                           "Put an op that moves the qubit's Z, such as an H, inside that long wait.")  # fmt: skip
            bits = (np.arange(2 ** len(hit))[:, None] >> np.arange(len(hit))) & 1
            f = np.sin((c[st] + bits @ lean[hit]) / 2.0) ** 2
            if not f.max() > 0.0:
                continue
            p = p1[k_src[hit]]
            init = np.prod(np.where(bits == 1, p, 1.0 - p), axis=1)
            chain = out.chains(1, f / f.max(), init / init.sum())
            for k, r in enumerate(k_src[hit].tolist()):
                out.peeks([r], chain, int(s.a[r]), k)
            rows.append(int(stretch[hit[0]])), chains.append(chain), top.append(f.max())
        if rows:
            rows = np.asarray(rows)
            out.faults(close[rows], sq[rows], ops=(((5, 0),),), weights=np.asarray(top)[:, None], after=False,
                       chains=np.asarray(chains)[:, None])  # fmt: skip

    def _places(self, s: Schedule):
        kq, k0, k1, ksrc, kflip = known(s)
        if not len(kq):
            return None

        d = s.layout.distance("graph")[np.ix_(s.chip, s.chip)]
        near = d == 1
        np.fill_diagonal(near, False)
        win, sid, sgn, sq, close = walk(s, self.where.qubits)
        by = {int(q): np.flatnonzero(kq == q) for q in np.unique(kq)}

        def spans(q, t0, t1):
            j = by.get(q)
            if j is None:
                return np.zeros(0, dtype=np.int64)

            lo = np.searchsorted(k1[j], t0, side="right")
            hi = np.searchsorted(k0[j], t1, side="left")

            return j[lo:hi]

        cols, late = [[] for _ in range(7)], []
        for w, st, sg in zip(win.tolist(), sid.tolist(), sgn.tolist()):
            if close[st] < 0:
                continue
            q, t0 = int(s.idle_q[w]), float(s.idle_t0[w])
            t1 = t0 + float(s.idle_dt[w])
            mid = (t0 + t1) / 2
            if len(spans(q, mid, mid)):
                continue  # its own Z is a bit: a turn is a phase
            for n in np.flatnonzero(near[q]).tolist():
                for j in spans(n, t0, t1).tolist():
                    lap = min(t1, k1[j]) - max(t0, k0[j])
                    if lap > 5e-16:  # time is on a 1 fs grid
                        if ksrc[j] > close[st]:
                            # listed after the op that ends the wait though it runs first: no program place sees both
                            late.append(lap)
                            continue
                        for col, v in zip(cols, (st, ksrc[j], q, n, sg, lap, kflip[j])):
                            col.append(v)
        if late:
            warnings.warn(f"ZZ leaves out {len(late)} waits ({sum(late) * 1e6:.3g} us of {(sum(late) + sum(cols[5])) * 1e6:.3g} us) beside a "
                          "measurement that runs before the op that ends the wait but is listed after it. Put a tick() before "
                          "that op to keep them." + see("timing#place-ops-in-layers"), UserWarning, stacklevel=5)  # fmt: skip
        if not cols[0]:
            return None

        st, src, a, b, sg, lap, flip = (np.asarray(c) for c in cols)

        return (st, src, a, b, sg, lap, flip), (close, sq), _odds_by_row(s, src)


def _odds_by_row(s: Schedule, src: np.ndarray) -> np.ndarray:
    p = np.zeros(s.num_ops + 1)
    u = np.unique(src)
    p[u] = odds(s, u)

    return p


class Stark(Turn):
    """
    The measurement-induced Stark shift: a read turns each coupled neighbor that waits through it by `phi` about Z.
    A wait beside part of a read turns by that part, and the turns are coherent, walked as in `Turn`.

    **Parameters**

    - `phi` (float, array by device qubit, or dict {qubit: float}, radians per read): the turn of the
      waiting qubit. A dict is by device qubit, and a qubit it lacks gets 0.

    **Raises**

    - `ValueError` (at compile): `phi` is not finite.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.noise import Stark

    # qubit 0 waits in |+> through a read of qubit 1, then is read in X
    c = Circuit(2).CZ(0, 1).H(0).tick().M(1).tick().H(0).M(0)
    print(c.noise(Stark(0.3)).sample(1000, seed=1).counts())
    ```
    """

    events = ("idle",)
    """Where it lands: in idle time beside a read."""
    rates = ("phi",)
    """The parameters that a fit tunes and `vary` jitters."""

    def __init__(self, phi):
        Turn.__init__(self, 0.0, "Z")
        self.params = {"phi": phi, **{k: v for k, v in self.params.items() if k != "mu"}}
        """The parameters: `phi` and the `Turn` settings it keeps."""

    def _numbers(self, q, s: Schedule) -> tuple:
        q = np.asarray(q)
        if isinstance(self.phi, dict):
            theta = np.array([float(self.phi.get(int(c), 0.0)) for c in s.chip[q].tolist()])
        else:
            theta = per_qubit(self.phi, q, s)
        if not np.isfinite(theta).all():
            Check.fail("Stark(phi=...)", "be finite radians", self.phi, "Pass phi in radians per read.")
        axis = np.zeros((len(q), 3))
        axis[:, 2] = 1.0

        return theta, axis, np.zeros(len(q)), np.zeros(len(q))

    def _turns(self, s: Schedule):
        theta = self._numbers(np.arange(s.num_qubits), s)[0]
        if not theta.any():
            return
        w, n = _beside_reads(s)
        side = np.zeros(len(w), bool) if s.idle_after is None else s.idle_after[w].astype(bool)
        for x in (False, True):
            k = w[side == x]
            if len(k):
                yield s.idle_at[k], s.idle_q[k], x, theta[s.idle_q[k]] * n[side == x]


def _beside_reads(s: Schedule) -> tuple:
    near = s.layout.distance("graph")[np.ix_(s.chip, s.chip)] == 1
    np.fill_diagonal(near, False)
    reads = np.flatnonzero((s.kind == K_MEAS) & np.isin(s.code, (M, MR)))
    live = np.flatnonzero(s.idle_at < s.num_ops)
    t0, t1 = s.idle_t0, s.idle_t0 + s.idle_dt
    by = {}
    for q in np.unique(s.idle_q[live]).tolist():
        j = live[s.idle_q[live] == q]
        by[q] = j[np.argsort(t0[j], kind="stable")]
    parts = np.zeros(len(s.idle_q))
    for r in reads.tolist():
        r0, rdt = float(s.t0[r]), float(s.dt[r])
        for q in np.flatnonzero(near[s.a[r]]).tolist():
            j = by.get(q)
            if j is None:
                continue
            j = j[np.searchsorted(t1[j], r0, side="right") : np.searchsorted(t0[j], r0 + rdt, side="left")]
            if rdt > 0.0:
                lap = np.minimum(t1[j], r0 + rdt) - np.maximum(t0[j], r0)
                parts[j] += np.where(lap > 5e-16, lap, 0.0) / rdt
            else:
                parts[j[(t0[j] <= r0) & (r0 < t1[j])]] += 1.0
    w = np.flatnonzero(parts > 0.0)

    return w, parts[w]
