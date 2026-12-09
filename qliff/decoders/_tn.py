"""
Tensor-network contraction and exact maximum-likelihood decoding, with `BatchDecoder`'s
per-syndrome memo. `coherent` and `color` build on it, and it knows no code.
"""

from __future__ import annotations

import math
import warnings
from collections import Counter
from itertools import product

import numpy as np

from .._util import Check
from ..dem import Dem


def unique_rows(det: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """
    (first row of each distinct syndrome, each row's index into them) of a C-contiguous
    uint8 (shots, detectors) array: each row as one void scalar, a 1-D unique, far
    cheaper than unique(axis=0).
    """
    void = det.view(np.dtype((np.void, det.shape[1])))
    _rows, first, inverse = np.unique(void, return_index=True, return_inverse=True)

    return first, inverse.reshape(-1)


class BatchDecoder:
    """
    (shots, detectors) uint8 -> (shots, observables) uint8, a subclass decoding one syndrome in `_decode_one`, memoized.
    None means unexplained: counted in `unresolved`, scored as no flip, and warned once per call.
    """

    def __init__(self, num_detectors: int, num_observables: int):
        self.num_detectors = num_detectors
        self.num_observables = num_observables
        self.unresolved = 0
        self._memo: dict = {}

    def decode_batch(self, detection_events: np.ndarray) -> np.ndarray:
        det = np.ascontiguousarray(detection_events, dtype=np.uint8)
        if det.shape[1] == 0 or self.num_observables == 0:
            return np.zeros((det.shape[0], self.num_observables), dtype=np.uint8)

        first, inverse = unique_rows(det)
        preds = np.zeros((len(first), self.num_observables), dtype=np.uint8)
        failed = np.zeros(len(first), dtype=bool)

        for u, s in enumerate(first):
            key = det[s].tobytes()
            if key not in self._memo:
                self._memo[key] = self._decode_one(det[s])
                self.unresolved += self._memo[key] is None
            failed[u] = self._memo[key] is None
            if not failed[u]:
                preds[u] = self._memo[key]

        missed = int(failed[inverse].sum())
        if missed:
            warnings.warn(
                f"{type(self).__name__} could not explain {missed} of {len(det)} syndromes, so it reads "
                "them as no flip. Check that the map's noise can make these syndromes.",
                UserWarning,
                stacklevel=3,
            )

        return preds[inverse]


# max_bond: SVD truncation before each pairwise merge (Bravyi, Suchara and Vargo), exact as max_bond -> inf

# warn past this many slice legs (2^legs repeats)
_LOUD_SLICES = 8
# a source tensor over more legs than this holds over 2^24 entries
_MAX_LEGS = 24


class Tensor:
    """
    A dense array with one hashable label per axis.
    """

    def __init__(self, data: np.ndarray, legs):
        self.data = np.asarray(data)
        self.legs = tuple(legs)
        Check.count(self.legs, self.data.ndim, "Tensor(legs=...)", "Pass one label per axis of data.")


def _contract_pair(a: Tensor, b: Tensor) -> Tensor:
    shared = [leg for leg in a.legs if leg in b.legs]
    ax_a = [a.legs.index(leg) for leg in shared]
    ax_b = [b.legs.index(leg) for leg in shared]
    rest = [leg for leg in a.legs + b.legs if leg not in shared]

    return Tensor(np.tensordot(a.data, b.data, axes=(ax_a, ax_b)), rest)


def _compress_bond(a: Tensor, b: Tensor, max_bond: int) -> tuple[Tensor, Tensor, float]:
    """
    Truncate the bond `a` and `b` share to `max_bond` singular values, sqrt(S) into
    each side. Returns (a, b, relative Frobenius weight dropped).
    """
    shared = [leg for leg in a.legs if leg in b.legs]
    bond = math.prod(a.data.shape[a.legs.index(leg)] for leg in shared)
    if bond <= max_bond:
        return a, b, 0.0

    a_rest = [leg for leg in a.legs if leg not in shared]
    b_rest = [leg for leg in b.legs if leg not in shared]
    a_mat = np.transpose(a.data, [a.legs.index(leg) for leg in a_rest + shared])
    b_mat = np.transpose(b.data, [b.legs.index(leg) for leg in shared + b_rest])
    u, s, vh = np.linalg.svd(a_mat.reshape(-1, bond) @ b_mat.reshape(bond, -1), full_matrices=False)
    k = min(max_bond, len(s))
    total = float(np.sum(s**2))
    err = math.sqrt(float(np.sum(s[k:] ** 2)) / total) if total > 0.0 else 0.0
    root = np.sqrt(s[:k])
    new = ("bond", id(a), id(b))
    a_shape = list(a_mat.shape[: len(a_rest)])
    b_shape = list(b_mat.shape[len(shared) :])

    return (
        Tensor((u[:, :k] * root).reshape(a_shape + [k]), a_rest + [new]),
        Tensor((root[:, None] * vh[:k]).reshape([k] + b_shape), [new] + b_rest),
        err,
    )


def _best_pair(leg_lists: list) -> tuple[int, int] | None:
    """
    The connected pair to contract next: fewest result legs, then fewest operand legs,
    then most shared. None when no pair shares a leg.
    """
    best = None
    for i in range(len(leg_lists)):
        seen = set(leg_lists[i])
        for j in range(i + 1, len(leg_lists)):
            shared = sum(1 for leg in leg_lists[j] if leg in seen)
            if shared == 0:
                continue

            size = len(leg_lists[i]) + len(leg_lists[j])
            cost = (size - 2 * shared, size, -shared)
            if best is None or cost < best[0]:
                best = (cost, i, j)

    return None if best is None else best[1:]


def _simulate_peak(leg_lists: list) -> tuple[int, set]:
    work = [set(ll) for ll in leg_lists]
    peak = max(work, key=len, default=set())

    while len(work) > 1:
        i, j = _best_pair(work) or (0, 1)
        merged = work.pop(j) ^ work.pop(i)
        work.append(merged)
        if len(merged) > len(peak):
            peak = merged

    return len(peak), peak


def _auto_slice(tensors: list[Tensor], open_legs: list, budget_rank: int) -> set:
    """
    Internal bonds to slice so the greedy peak holds <= 2^budget_rank entries: slice the
    peak's most shared bond until it fits (at most 30).
    """
    counts = Counter(leg for t in tensors for leg in t.legs)
    leg_lists = [t.legs for t in tensors]
    sliced: set = set()

    while len(sliced) < 30:
        rank, legs = _simulate_peak(leg_lists)
        cands = [leg for leg in legs if counts[leg] >= 2 and leg not in open_legs and leg not in sliced]
        if rank <= budget_rank or not cands:
            break

        leg = max(cands, key=lambda leg: (counts[leg], repr(leg)))
        sliced.add(leg)
        leg_lists = [tuple(x for x in ll if x != leg) for ll in leg_lists]

    if len(sliced) > _LOUD_SLICES:
        warnings.warn(
            f"memory_budget needs {len(sliced)} slice legs, so each contraction runs "
            f"2^{len(sliced)} times. Pass a larger memory_budget=, or max_bond= instead.",
            UserWarning,
            stacklevel=3,
        )

    return sliced


def _slice_tensor(t: Tensor, fixed: dict) -> Tensor:
    if not any(leg in fixed for leg in t.legs):
        return t

    idx = tuple(fixed.get(leg, slice(None)) for leg in t.legs)

    return Tensor(t.data[idx], [leg for leg in t.legs if leg not in fixed])


def _contract_core(
    tensors: list[Tensor], open_legs: list, max_bond: int | None, path: list | None = None
) -> tuple[np.ndarray, float, int]:
    """
    (data over open_legs, truncation drop, peak size), a rank-0 tensor being a factor. An empty `path` records the
    greedy merge order and a filled one replays it.
    """
    replay = bool(path)
    scale = 1.0
    work = []
    for t in tensors:
        if t.data.ndim:
            work.append(t)
        else:
            scale = scale * t.data.item()

    drop = 0.0
    peak = max((t.data.size for t in work), default=0)

    step = 0
    while len(work) > 1:
        if replay:
            i, j, linked = path[step]
        else:
            pair = _best_pair([t.legs for t in work])
            i, j = pair or (0, 1)
            linked = pair is not None
            if path is not None:
                path.append((i, j, linked))
        step += 1
        b = work.pop(j)
        a = work.pop(i)
        if max_bond is not None and linked:
            a, b, err = _compress_bond(a, b, max_bond)
            drop += err
        merged = _contract_pair(a, b)
        peak = max(peak, merged.data.size)
        work.append(merged)

    if not work:
        return np.asarray(scale), drop, peak

    res = work[0]
    data = np.transpose(res.data, [res.legs.index(leg) for leg in open_legs])

    return data * scale, drop, peak


def contract(
    tensors: list[Tensor],
    open_legs: list,
    max_bond: int | None = None,
    slice_legs: set | None = None,
    memory_budget: int | None = None,
    stats: dict | None = None,
    path: list | None = None,
) -> Tensor:
    """
    Contract the network to `open_legs`, summing every other leg, by greedy pairwise merges. `max_bond` truncates each
    merged bond by SVD, `memory_budget` (or `slice_legs`) slices to cap the peak exactly, `stats` receives the
    diagnostics, and `path` records the merge order once and replays it for networks with the same legs.
    """
    if slice_legs is None and memory_budget is not None:
        slice_legs = _auto_slice(tensors, open_legs, int(math.log2(memory_budget)))

    order = sorted(slice_legs or (), key=repr)
    acc = None
    drop = 0.0
    peak = 0

    for bits in product((0, 1), repeat=len(order)):
        fixed = dict(zip(order, bits))
        sub = [_slice_tensor(t, fixed) for t in tensors]
        piece, piece_drop, piece_peak = _contract_core(sub, open_legs, max_bond, path)
        acc = piece if acc is None else acc + piece
        drop += piece_drop
        peak = max(peak, piece_peak)

    if stats is not None:
        stats.update(truncation_drop=drop, peak_size=peak, slices=2 ** len(order))

    return Tensor(acc, open_legs)


def biased_copy(degree: int, p: float) -> np.ndarray:
    """
    COPY tensor over `degree` legs weighted 1-p on all-zero and p on all-one: a binary
    variable with its prior folded in.
    """
    t = np.zeros((2,) * degree)
    t[(0,) * degree] = 1.0 - p
    t[(1,) * degree] = p

    return t


def parity(degree: int, target: int) -> np.ndarray:
    # XOR node: 1 where the leg bits sum to `target` mod 2 (degree 0 is a scalar)
    return (np.indices((2,) * degree).sum(axis=0) % 2 == target % 2).astype(float)


def parity_nodes(legs: tuple, target: int, max_dense: int = 8) -> list[Tensor]:
    """
    XOR constraint over `legs`: one dense node up to `max_dense` legs, else a chain
    carrying the running parity on dimension-2 bonds (same value, linear size).
    """
    n = len(legs)
    if n <= max_dense:
        return [Tensor(parity(n, target), legs)]

    bonds = [("par", legs[0], i) for i in range(n - 1)]
    out = [Tensor(parity(2, 0), (legs[0], bonds[0]))]
    for i in range(1, n - 1):
        out.append(Tensor(parity(3, 0), (bonds[i - 1], legs[i], bonds[i])))

    return out + [Tensor(parity(2, target), (bonds[-1], legs[-1]))]


class TensorNetworkDecoder(BatchDecoder):
    """
    ML decoding by contraction over injected sources. A source is (checks, stack):
    checks are ("d", detector), ("o", observable) or ("h", hidden check) keys, and
    stack[a] holds Kraus operator A_a's amplitudes on their flip corners. `mode`
    reduces a stack: "diag" to sum_a |A_a|^2, "amp" to A_0 (scored |.|^2), and "chi" to
    sum_a A_a (x) conj(A_a) on bra and ket legs, hidden checks summed with equal
    bra and ket parity.
    """

    def __init__(
        self,
        sources: list,
        num_detectors: int,
        num_observables: int,
        mode: str,
        max_bond: int | None = None,
        memory_budget: int | None = None,
    ):
        super().__init__(num_detectors, num_observables)
        self.mode = mode
        self.max_bond = max_bond
        self.sides = ("b", "k") if mode == "chi" else ("",)
        self._incidence: dict[tuple, list[int]] = {}
        self._sources: list[Tensor] = []

        for i, (checks, stack) in enumerate(sources):
            legs = [(side, *c, i) for side in self.sides for c in checks]
            if len(legs) > _MAX_LEGS:
                raise MemoryError(
                    f"noise source {i} touches {len(legs)} legs, at most {_MAX_LEGS} "
                    f"(2^{len(legs)} entries). Decode a smaller circuit."
                )

            for c in checks:
                self._incidence.setdefault(c, []).append(i)
            self._sources.append(Tensor(self._reduce(stack), legs))

        self._static = list(self._sources)
        for o in range(num_observables):
            for side in self.sides:
                legs = [(side, "o", o, i) for i in self._incidence.get(("o", o), ())]
                self._static += parity_nodes((*legs, (side, "obs", o)), 0)
        for (kind, h), inc in self._incidence.items():
            if kind == "h":
                legs = [(side, "h", h, i) for side in self.sides for i in inc]
                self._static += parity_nodes(tuple(legs), 0)

        self._open = [(s, "obs", o) for s in self.sides for o in range(num_observables)]
        self._slice_legs = None
        self._weights: dict = {}
        # a syndrome changes the parity nodes' values, never their legs, so the merge order is found once per decoder
        self._path: list = []
        if memory_budget is not None:
            probe = self._static + self._detector_tensors(np.zeros(num_detectors))
            rank = int(math.log2(memory_budget))
            self._slice_legs = _auto_slice(probe, self._open, rank)

    def _reduce(self, stack: np.ndarray) -> np.ndarray:
        if self.mode == "diag":
            return np.sum(np.abs(stack) ** 2, axis=0)

        if self.mode == "amp":
            return stack[0]

        flat = stack.reshape(len(stack), -1)

        return (flat.T @ flat.conj()).reshape((2,) * (2 * (stack.ndim - 1)))

    def _detector_tensors(self, syndrome: np.ndarray) -> list[Tensor]:
        out = []
        for d in range(self.num_detectors):
            inc = self._incidence.get(("d", d), ())
            for side in self.sides:
                legs = tuple((side, "d", d, i) for i in inc)
                out += parity_nodes(legs, int(syndrome[d]))

        return out

    def class_weights(self, syndrome: np.ndarray) -> np.ndarray:
        """
        Weight of each logical class given `syndrome`, observable 0 the top bit.
        """
        syndrome = np.asarray(syndrome, dtype=np.uint8)
        key = syndrome.tobytes()
        if key not in self._weights:
            tensors = self._static + self._detector_tensors(syndrome)
            path = self._path or []
            w = contract(tensors, self._open, self.max_bond, self._slice_legs, path=path).data
            self._path = path
            if self.mode == "chi":
                w = np.real(np.diagonal(w.reshape(2**self.num_observables, -1)))
            else:
                w = w.reshape(-1)
                w = np.abs(w) ** 2 if self.mode == "amp" else np.real(w)
            self._weights[key] = w

        return self._weights[key]

    def _decode_one(self, syndrome: np.ndarray):
        w = self.class_weights(syndrome)
        if not np.any(w > 0.0):
            return None

        return np.unravel_index(int(np.argmax(w)), (2,) * self.num_observables)


class MaxLikelihoodDecoder(TensorNetworkDecoder):
    """
    Exact ML over a `Dem` ("mld", and "tn" with max_bond): mechanism p is
    the Kraus pair sqrt(1-p) on no flip, sqrt(p) on its checks.
    """

    def __init__(
        self,
        dem: Dem,
        max_bond: int | None = None,
        memory_budget: int | None = None,
    ):
        sources = []
        for p, dets, obs in dem.mechanisms:
            checks = [("d", d) for d in sorted(dets)] + [("o", o) for o in sorted(obs)]
            stack = np.zeros((2,) * (1 + len(checks)))
            stack[(0,) * stack.ndim] = math.sqrt(1.0 - p)
            stack[(1,) * stack.ndim] = math.sqrt(p)
            sources.append((checks, stack))

        super().__init__(
            sources,
            dem.num_detectors,
            dem.num_observables,
            "diag",
            max_bond,
            memory_budget,
        )
