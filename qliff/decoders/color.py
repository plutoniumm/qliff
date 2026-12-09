"""
`color`: exact minimum-weight decoding of color codes, hyperedges included. It searches the map's hyperedges, as on the
6.6.6 code that `mwpm` cannot take.
"""

from __future__ import annotations

import heapq
import itertools
import math

import numpy as np

from .._util import Check
from ..dem import Dem
from ._propagate import reduce_by, row_reduce
from ._tn import BatchDecoder
from .base import Decoder

# Precomputed lookup cap, as a combination count.
_TABLE_BUDGET = 200_000
_MAX_NODES = 20_000
_MAX_PEEL = 64


def _low(state: int) -> int:
    return (state & -state).bit_length() - 1


class _ColorDecoder(BatchDecoder):
    """
    Exact minimum-weight decoder over a `Dem`, hyperedges included: A* over residual syndromes (ints, bit d = detector
    d) under an admissible, consistent bound, so the first explanation popped is the cheapest. A syndrome outside the
    mechanisms' span, or unexplained within `max_nodes` pops, is unresolved.
    """

    def __init__(self, dem: Dem, max_nodes: int = _MAX_NODES):
        super().__init__(dem.num_detectors, dem.num_observables)
        self.max_nodes = max_nodes
        costs = np.maximum(dem.weights(1e-15), 0.0)
        self.mechs = [
            (sum(1 << d for d in dets), sum(1 << o for o in obs), float(cost), dets)
            for (p, dets, obs), cost in zip(dem.mechanisms, costs)
            if dets and p > 0.0
        ]
        self.det_index: list[list[int]] = [[] for _ in range(dem.num_detectors)]
        for m, (_mask, _bits, _cost, dets) in enumerate(self.mechs):
            for d in dets:
                self.det_index[d].append(m)
        for mechs in self.det_index:
            mechs.sort(key=lambda m: self.mechs[m][2])

        # admissible, consistent bound: each residual detector's cheapest share of a mechanism's cost
        self.share = [min((self.mechs[m][2] / len(self.mechs[m][3]) for m in ms), default=0.0) for ms in self.det_index]
        self.basis = row_reduce([mask for mask, _bits, _cost, _dets in self.mechs])
        n = len(self.mechs)
        depth = 2 if math.comb(n, 2) <= _TABLE_BUDGET else int(n <= _TABLE_BUDGET)
        self.table = self._build_table(depth)

    def _build_table(self, depth: int) -> dict[int, tuple[float, int]]:
        # syndrome -> cheapest (cost, observable bits) over <= depth mechanisms
        table: dict[int, tuple[float, int]] = {0: (0.0, 0)}

        for w in range(1, depth + 1):
            for combo in itertools.combinations(self.mechs, w):
                dets = bits = 0
                cost = 0.0
                for mask, mbits, mcost, _dets in combo:
                    dets ^= mask
                    bits ^= mbits
                    cost += mcost

                hit = table.get(dets)
                if hit is None or cost < hit[0]:
                    table[dets] = (cost, bits)

        return table

    def _greedy(self, syndrome: int) -> tuple[float, int] | None:
        """
        Peel the cheapest mechanism per removed detector until the residual is in the table, taking a step that does not
        shrink it only into an unseen state. Returns an upper bound to prune against, or None when it stalls.
        """
        state = syndrome
        bits = 0
        cost = 0.0
        seen = {syndrome}

        for _step in range(_MAX_PEEL):
            hit = self.table.get(state)
            if hit is not None:
                return cost + hit[0], bits ^ hit[1]

            pick = None
            for m in self.det_index[_low(state)]:
                mask, mbits, mcost, _dets = self.mechs[m]
                nxt = state ^ mask
                if nxt in seen:
                    continue

                gain = (state & mask).bit_count() - (mask & ~state).bit_count()
                score = (0, mcost / gain) if gain > 0 else (1, mcost)
                if pick is None or score < pick[0]:
                    pick = (score, nxt, mbits, mcost)

            if pick is None:
                return None

            _score, state, mbits, mcost = pick
            seen.add(state)
            bits ^= mbits
            cost += mcost

        return None

    def _decode_one(self, syndrome: np.ndarray) -> list[int] | None:
        start = int.from_bytes(np.packbits(syndrome, bitorder="little").tobytes(), "little")
        if reduce_by(self.basis, start):
            return None

        share = self.share
        seed = self._greedy(start)
        best_cost, best_bits = seed if seed is not None else (math.inf, None)

        order = itertools.count()
        bound = sum(share[d] for d in np.flatnonzero(syndrome).tolist())
        heap = [(bound, 0.0, next(order), start, 0, bound)]
        settled: dict[int, float] = {start: 0.0}

        for _pop in range(self.max_nodes):
            if not heap:
                break

            rank, cost, _tie, state, bits, bound = heapq.heappop(heap)
            if rank >= best_cost:
                break

            if settled.get(state, math.inf) < cost:
                continue

            hit = self.table.get(state)
            if hit is not None and cost + hit[0] < best_cost:
                best_cost, best_bits = cost + hit[0], bits ^ hit[1]
            if not state:
                continue

            for m in self.det_index[_low(state)]:
                mask, mbits, mcost, dets = self.mechs[m]
                step = cost + mcost
                if step >= best_cost:
                    break

                nxt = state ^ mask
                if settled.get(nxt, math.inf) <= step:
                    continue

                moved = bound
                for d in dets:
                    moved += -share[d] if state >> d & 1 else share[d]
                ahead = step + moved
                if ahead >= best_cost:
                    continue

                settled[nxt] = step
                heapq.heappush(heap, (ahead, step, next(order), nxt, bits ^ mbits, moved))

        if best_bits is None:
            return None

        return [(best_bits >> o) & 1 for o in range(self.num_observables)]


class Color(Decoder):
    """
    Exact minimum-weight decoding of color-code shots, by A* search over the prior's mechanisms.

    It reads hyperedges, so it takes the 6.6.6 code, which `mwpm` cannot. Call it as `color(shots, prior=None,
    max_nodes=20000)`.

    **Parameters**

    - `max_nodes` (int, default 20000): the A* pops per syndrome before the search gives up. A
      syndrome it gives up on reads as no flip, with a warning.

    **Returns**

    `Result`: predictions, no logits. A `Both` of them when `shots` is a `Both`.

    **Raises**

    - `ValueError`: `prior` does not have the shots' number of detectors.

    **Example**

    ```python run
    from qliff.codes import hex_color
    from qliff.decoders import color
    from qliff.noise import Depolarize

    shots = hex_color(3).memory(2).noise(Depolarize(0.001)).sample(500, seed=7)
    print(color(shots).fails)
    ```
    """

    def __init__(self):
        self._built: dict = {}

    def decode(self, shots, max_nodes: int = _MAX_NODES):
        """
        Decode shots of one basis (see `Decoder.decode`).
        """
        dem = shots.dem
        if dem.num_detectors != shots._bits["detectors"]:
            Check.fail(
                "prior",
                f"have the shots' {shots._bits['detectors']} detectors",
                dem.num_detectors,
                "Pass prior=circuit.dem() of the circuit the shots come from.",
            )

        key = (id(dem), max_nodes)
        hit = self._built.get(key)
        if hit is None or hit[0] is not dem:
            if len(self._built) >= 8:
                self._built.pop(next(iter(self._built)))
            hit = self._built[key] = (dem, _ColorDecoder(dem, max_nodes))

        return hit[1].decode_batch(dem.read(shots.detectors))


color = Color()
"""The `Color` decoder: call it as `color(shots)`."""
