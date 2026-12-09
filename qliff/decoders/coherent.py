"""
`coherent`: maximum likelihood over a circuit's Kraus operators, for noise that is not Pauli.

A fault path picks one Pauli term per location and has amplitude (product of Kraus coefficients) * i^k * (-1)^(reads),
where i^k is the propagated Pauli's phase and `reads` are the record bits its Z part is read on.
"""

from __future__ import annotations

import math
import warnings
from dataclasses import dataclass

import numpy as np

from .. import _abi
from .._util import Check, see
from ..circuit import Circuit
from ..errors import Unsupported
from ..noise.channel import GeneralizedDamping
from ._propagate import (
    NAME,
    _scan,
    flatten,
    incidence_map,
    noiseless_records,
    odd_parity,
    propagate,
    reduce_by,
    row_reduce,
)
from ._tn import TensorNetworkDecoder, unique_rows
from .base import Decoder

# amplitude cutoff (probability 1e-24)
_DUST = 1e-12
_PAULI_CODES = (3, 4, 5)  # X, Y, Z in a branch table
# damping branches as opcodes: Z, reset to |0>, reset to |1> (reset, then X)
_Z, _R0, _R1 = (5,), (9,), (9, 3)


@dataclass
class _Term:
    loc: int
    kraus: int
    value: complex
    checks: frozenset
    flips: frozenset
    reads: frozenset
    random_read: bool
    hits: tuple
    supported: bool


def _mask(recs) -> int:
    out = 0
    for r in recs:
        out ^= 1 << r

    return out


def _hidden_checks(circuit: Circuit, measured: list[int]) -> list[tuple[int, ...]]:
    """
    Record parities outside the detector and observable span: a sparse basis of record
    innovations (each record XOR its qubit's previous record).
    """
    last: dict[int, int] = {}
    innovations = []
    for m, q in enumerate(measured):
        innovations.append((m,) if q not in last else (last[q], m))
        last[q] = m

    declared = [*circuit.detectors, *(recs for _idx, recs in circuit.observables)]
    basis = row_reduce([_mask(recs) for recs in declared])
    hidden = []
    for inv in innovations:
        rest = reduce_by(basis, _mask(inv))
        if rest:
            basis.append(rest)
            hidden.append(inv)

    return hidden


def _coupled_pair(terms: list[_Term]) -> tuple[int, int] | None:
    # coupled: a shared reordering phase, or one reads a record the other flips
    pairs = ((a.loc, b.loc) for a in terms if a.reads for b in terms if b.loc != a.loc and len(a.reads & b.flips) % 2)
    hit = next(((t.loc, t.hits[0][0]) for t in terms if t.hits), None)

    return hit or next(pairs, None)


def _site_kraus(arrays: dict, channels: dict, piece, row, table: int, qubits) -> tuple[list, bool]:
    """
    (Kraus operators as [[(amplitude, [(gate, (qubit,))])]], is it Pauli) of one noise site. A piece's all-Pauli table
    gives sqrt(weight) each, and damping (`AD`, `GAD`) is rebuilt from its table's weights.
    """
    if piece is None:
        channel = channels[row]

        return channel.kraus_branches(qubits), channel.is_pauli

    ptr = _abi.from_bytes(arrays["table_ptr"], np.uint32)
    first, last = int(ptr[table]), int(ptr[table + 1])
    w = _abi.from_bytes(arrays["branch_w"], np.float32).astype(np.float64)[first:last]
    bptr = _abi.from_bytes(arrays["branch_ptr"], np.uint32)
    bops = _abi.from_bytes(arrays["branch_ops"], np.uint32, (-1, 2))
    words = [bops[bptr[b] : bptr[b + 1]] for b in range(first, last)]
    identity = 1.0 - float(w.sum())
    if identity >= -_DUST and (w >= -_DUST).all() and all(o[0] in _PAULI_CODES for word in words for o in word):
        kraus = [[(complex(math.sqrt(max(identity, 0.0))), [])]]
        for weight, word in zip(w, words):
            ops = [(NAME[int(c)], (qubits[int(s)],)) for c, s in word]
            kraus.append([(complex(math.sqrt(max(float(weight), 0.0))), ops)])

        return kraus, True

    # damping weights: (mu - lam) / 2 on Z and the two resets' shares (GeneralizedDamping.branches)
    shape = [tuple(int(c) for c, _slot in word) for word in words]
    if len(qubits) == 1 and shape and set(shape) <= {_Z, _R0, _R1} and len(set(shape)) == len(shape):
        got = dict(zip(shape, w.tolist()))
        down, up = got.get(_R0, 0.0), got.get(_R1, 0.0)
        mu = 1.0 - down - up
        # plain damping sits on the CP edge (lam^2 = a e), which float32 weights can step past
        edge = math.sqrt(max((1.0 + mu) ** 2 - (down - up) ** 2, 0.0)) / 2.0
        lam = min(mu - 2.0 * got.get(_Z, 0.0), edge)

        return GeneralizedDamping(lam, mu, down - up).kraus_branches(qubits), False

    raise Unsupported(
        f"coherent cannot read the Kraus operators of {piece!r}: its table is a signed mix of Cliffords, "
        "not Paulis or damping. Put the channel on as an instruction: circuit.channel(channel, q)."
        + see("decoders#know-each-decoder-s-limits")
    )


def _circuit_sources(circuit: Circuit) -> tuple[list, str, list[str]]:
    """
    (sources, mode, reasons) for TensorNetworkDecoder: one source per noise site, the
    reduction its Kraus operators need, and why the network is not exact.
    """
    ops, noise, arrays = flatten(circuit)
    n = circuit.num_qubits
    before, terminal, measured = _scan(ops, n)
    incidence = {
        "d": incidence_map(circuit.detectors),
        "o": incidence_map(recs for _idx, recs in circuit.observables),
        "h": incidence_map(_hidden_checks(circuit, measured)),
    }
    channels = {i: channel for i, _name, _targets, channel in circuit.noise_locations()}
    sites = []
    pauli = True
    for (loc, table, qubits), (piece, row, _q) in zip(noise, circuit.sites):
        kraus, is_pauli = _site_kraus(arrays, channels, piece, row, table, qubits)
        pauli = pauli and is_pauli
        kraus = [[t for t in op if abs(t[0]) > _DUST] for op in kraus]
        sites.append((loc, [op for op in kraus if op]))

    zsites = {}
    for loc, kraus in sites:
        zs = {qs[0] for op in kraus for _amp, word in op for g, qs in word if g != "X"}
        if zs:
            zsites[loc] = zs

    rows = None
    grouped = []
    for loc, kraus in sites:
        terms = []
        for a, op in enumerate(kraus):
            for amp, word in op:
                flips, reads, k, hits, ok = propagate(ops, n, loc, word, before[loc], terminal, zsites)
                read = np.zeros(1, dtype=np.uint8)
                if reads:
                    rows = noiseless_records(circuit) if rows is None else rows
                    read = rows[:, sorted(reads)].sum(axis=1) & 1
                checks = frozenset((kind, c) for kind, inc in incidence.items() for c in odd_parity(inc, flips))
                value = complex(amp) * 1j**k * (-1.0) ** int(read[0])
                terms.append(_Term(loc, a, value, checks, flips, reads, bool(np.ptp(read)), hits, ok))
        grouped.append(terms)

    every = [t for terms in grouped for t in terms]
    single = all(len(kraus) <= 1 for _loc, kraus in sites)
    if pauli:
        mode = "diag"
    elif single and not any(c[0] == "h" for t in every for c in t.checks):
        mode = "amp"
    else:
        mode = "chi"

    reasons = []
    if mode != "diag":
        lost = next((t.loc for t in every if not t.supported), None)
        free = next((t.loc for t in every if t.random_read), None)
        pair = _coupled_pair(every)
        if lost is not None:
            reasons.append(f"a fault at op {lost} outlives the measurements")
        if free is not None:
            reasons.append(f"a branch at op {free} reads a random record")
        if pair is not None:
            reasons.append(f"the noise at ops {pair[0]} and {pair[1]} couples")

    for what, present in (
        ("readout errors", len(arrays["readouts"]) > 0),
        ("resets that fail by state", len(arrays["resets"]) > 0),
        ("hidden-state (correlated) noise", len(arrays["chain_spec"]) > 0),
        ("leakage", len(arrays["leak_rate"]) > 0),
        ("conditioned gates", any(c for _name, _targets, c in ops)),
    ):
        if present:
            reasons.append(f"{what} are not modeled")

    kinds = ("d", "o", "h") if mode == "chi" else ("d", "o")
    sources = []
    for (_loc, kraus), terms in zip(sites, grouped):
        checks = sorted({c for t in terms for c in t.checks if c[0] in kinds})
        stack = np.zeros((len(kraus),) + (2,) * len(checks), dtype=complex)
        for t in terms:
            stack[(t.kraus, *[int(c in t.checks) for c in checks])] += t.value
        sources.append((checks, stack))

    return sources, mode, reasons


def _kernel(cols: list[int]) -> list[int]:
    piv: dict[int, tuple[int, int]] = {}
    out = []
    for c, v in enumerate(cols):
        combo = 1 << c
        for bit in sorted(piv, reverse=True):
            if v >> bit & 1:
                v ^= piv[bit][0]
                combo ^= piv[bit][1]
        if v:
            piv[v.bit_length() - 1] = (v, combo)
        else:
            out.append(combo)

    return out


def _differences(sources: list) -> list:
    """
    The "chi" network rewritten exactly with the ket as bra + difference: a site's pair of Pauli terms is a bra flip
    pattern and a difference. The differences are summed over the GF(2) kernel of their flips, one shared "z" leg per
    kernel vector, and a difference no other site can cancel drops out.
    """
    sites = []
    for checks, stack in sources:
        bra = [j for j, c in enumerate(checks) if c[0] != "h"]
        table: dict = {}  # difference (checks it flips) -> {bra bits: chi weight}
        for op in stack:
            # argwhere, not nonzero: a site that flips no check has a 0-d op
            nz = [tuple(f) for f in np.argwhere(op)]
            for f in nz:
                key = tuple(int(f[j]) for j in bra)
                for g in nz:
                    delta = frozenset(checks[j] for j in range(len(checks)) if f[j] != g[j])
                    row = table.setdefault(delta, {})
                    row[key] = row.get(key, 0.0) + op[f] * np.conj(op[g])
        sites.append(([checks[j] for j in bra], table))

    items: dict = {}
    cols = [(q, d) for q, (_b, table) in enumerate(sites) for d in table if d]
    vecs = [sum(1 << items.setdefault(c, len(items)) for c in d) for _q, d in cols]
    # the elimination's basis, not a sparse one: a wide nonlocal kernel gives many "z" legs (MemoryError past 24)
    kernel = _kernel(vecs)
    mine = [[c for c, (q2, _d) in enumerate(cols) if q2 == q] for q in range(len(sites))]
    out = []
    for q, (bra, table) in enumerate(sites):
        uses = [j for j, k in enumerate(kernel) if any(k >> c & 1 for c in mine[q])]
        legs = list(bra) + [("z", j) for j in uses]  # a "z" leg is a kernel bit's value, shared, not a parity
        data = np.zeros((2,) * len(legs), dtype=complex)
        for z in np.ndindex(*(2,) * len(uses)):
            hot = [c for c in mine[q] if sum(kernel[j] >> c & 1 for j, b in zip(uses, z) if b) & 1]
            if len(hot) > 1:
                continue
            for key, w in table[cols[hot[0]][1] if hot else frozenset()].items():
                data[(*key, *z)] += w
        out.append((legs, data))

    return out


class _Sweep:
    """
    The decoder's network contracted site by site, every syndrome of a batch at once, as a dense array over the running
    parities of the open checks. Sites go in the greedy order that keeps the fewest checks open.
    """

    def __init__(self, sources: list, num_detectors: int, num_observables: int, amp: bool):
        self.amp, self.n_obs, self.n_det = amp, num_observables, num_detectors
        sites = [([leg[1:3] for leg in t.legs], t.data) for t in sources]
        left = {}
        for checks, _data in sites:
            for c in checks:
                left[c] = left.get(c, 0) + 1
        self.touched = {c[1] for c in left if c[0] == "d"}
        todo, opened, self.steps, self.peak = list(range(len(sites))), set(), [], 0
        while todo:

            def after(q):
                checks = sites[q][0]
                ends = sum(left[c] == 1 and c[0] != "o" for c in checks)

                return len(opened | set(checks)) - ends

            q = min(todo, key=after)
            todo.remove(q)
            checks, data = sites[q]
            self.peak = max(self.peak, len(opened | set(checks)))
            for c in checks:
                left[c] -= 1
            close = [c for c in checks if left[c] == 0 and c[0] != "o"]
            entries = [(tuple(f), data[tuple(f)]) for f in np.argwhere(data)]
            self.steps.append((checks, entries, close))
            opened = (opened | set(checks)) - set(close)
        if self.peak > 24:
            raise MemoryError(
                f"coherent cannot hold its sweep, got 2^{self.peak} weights a shot, at most 2^24. Decode a "
                "smaller circuit, or pass coherent(shots, memory_budget=2**24)."
                + see("decoders#know-each-decoder-s-limits")
            )
        self.dtype = np.result_type(np.float64, *(t.data.dtype for t in sources))

    def weights(self, det: np.ndarray) -> np.ndarray:
        """
        (shots, 2^observables) class weights for these syndromes, observable 0 the top bit.
        """
        b, rows = len(det), np.arange(len(det))
        state, opened, scale = np.ones((b,), dtype=self.dtype), [], np.zeros(b, dtype=np.int64)
        for checks, entries, close in self.steps:
            have = [c for c in checks if c in opened]
            new = [c for c in checks if c not in opened]
            out = np.zeros(state.shape + (2,) * len(new), dtype=self.dtype)
            for f, v in entries:
                bit = dict(zip(checks, f))
                t = state
                flip = tuple(1 + opened.index(c) for c in have if bit[c] and c[0] != "z")
                if flip:
                    t = np.flip(t, axis=flip)
                at = (slice(None), *(bit[c] if c[0] == "z" and c in bit else slice(None) for c in opened))
                out[(*at, *(bit[c] for c in new))] += v * t[at]
            state, opened = out, opened + new
            for c in close:
                ax = 1 + opened.index(c)
                if c[0] == "z":
                    state = state.sum(axis=ax)
                else:
                    pin = det[:, c[1]] if c[0] == "d" else np.zeros(b, dtype=np.intp)
                    state = np.moveaxis(state, ax, 1)[rows, pin.astype(np.intp)]
                opened.remove(c)
            # a power of two per shot keeps long products in range, exactly
            top = np.abs(state.reshape(b, -1)).max(axis=1)
            e = np.frexp(np.where(top > 0, top, 1.0))[1]
            state = state * np.ldexp(1.0, -e).reshape((-1,) + (1,) * (state.ndim - 1))
            scale += e
        for o in range(self.n_obs):
            if ("o", o) not in opened:
                state = np.stack([state, np.zeros_like(state)], axis=-1)
                opened.append(("o", o))
        state = np.transpose(state, [0] + [1 + opened.index(("o", o)) for o in range(self.n_obs)]).reshape(b, -1)
        w = np.abs(state) ** 2 if self.amp else state.real
        w = np.ldexp(w, (2 * scale if self.amp else scale)[:, None])
        lone = [d for d in range(self.n_det) if d not in self.touched]
        if lone:
            w[det[:, lone].any(axis=1)] = 0.0

        return w


class _CoherentDecoder(TensorNetworkDecoder):
    """
    Tensor-network ML decoder over a circuit's Kraus operators (see _circuit_sources).
    `exactness` is "exact" or "approximate", and an approximate build warns why.
    """

    def __init__(
        self,
        circuit: Circuit,
        max_bond: int | None = None,
        memory_budget: int | None = None,
    ):
        sources, mode, reasons = _circuit_sources(circuit)
        free = max_bond is None and memory_budget is None
        if mode == "chi" and free:
            sources, mode = _differences(sources), "raw"
        super().__init__(
            sources,
            len(circuit.detectors),
            len(circuit.observables),
            mode,
            max_bond,
            memory_budget,
        )
        self._sweep = _Sweep(self._sources, self.num_detectors, self.num_observables, mode == "amp") if free else None
        self.exactness = "approximate" if reasons else "exact"
        if reasons:
            warnings.warn(
                "coherent is APPROXIMATE on this circuit: "
                + ", ".join(reasons)
                + ". Its class weights are not the true posterior, so read its logits as a guess."
                + see("decoders#know-each-decoder-s-limits"),
                UserWarning,
                stacklevel=3,
            )

    def _reduce(self, stack: np.ndarray) -> np.ndarray:
        return stack if self.mode == "raw" else super()._reduce(stack)

    def class_weights(self, syndrome: np.ndarray) -> np.ndarray:
        if self._sweep is None:
            return super().class_weights(syndrome)

        syndrome = np.asarray(syndrome, dtype=np.uint8)
        self._fill(syndrome[None])

        return self._weights[syndrome.tobytes()]

    def decode_batch(self, detection_events: np.ndarray) -> np.ndarray:
        if self._sweep is not None and self.num_observables:
            self._fill(np.ascontiguousarray(detection_events, dtype=np.uint8))

        return super().decode_batch(detection_events)

    def _fill(self, det: np.ndarray) -> None:
        first = unique_rows(np.ascontiguousarray(det))[0] if det.shape[1] else [0]
        new = [s for s in first if det[s].tobytes() not in self._weights]
        per = max(1, (64 << 20) // (16 << self._sweep.peak))
        for at in range(0, len(new), per):
            rows = det[new[at : at + per]]
            for row, w in zip(rows, self._sweep.weights(rows)):
                self._weights[row.tobytes()] = w


class Coherent(Decoder):
    """
    Maximum likelihood over the circuit's Kraus operators, so it decodes noise that is not Pauli as it is.

    It reads `shots.circuit`, not a map, and ignores `prior=`. Its cost grows exponentially with the noise's reach,
    so use it on small circuits.

    **Parameters**

    Call it as `coherent(shots, max_bond=None, memory_budget=None)`:

    - `max_bond` (int or None, default None): cap each bond of the contraction at this size, 1
      or more. It trades accuracy for speed. None keeps every bond.
    - `memory_budget` (int or None, default None, entries): the most entries the largest
      intermediate may hold. Bonds are sliced to fit it, exactly and more slowly.

    **Returns**

    `Result`: predictions and logits, the log-odds of a flip per observable. A `Both` of them
    when `shots` is a `Both`.

    **Raises**

    - `ValueError`: `max_bond` is below 1.
    - `Unsupported`: a noise piece's table is a signed mix of Cliffords, not Paulis or damping.
    - `MemoryError`: the sweep would hold more than 2^24 weights a shot.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.decoders import coherent

    c = Circuit(5).RX([0, 1, 2], 0.3).CX(0, 3).CX(1, 3).CX(1, 4).CX(2, 4).M(3, 4).M(0, 1, 2)
    c.detector(0).detector(1).detector(0, 2, 3).detector(1, 3, 4).observable(0, 2)
    print(round(coherent(c.sample(1000, seed=1)).fails, 2))
    ```
    """

    def __init__(self):
        self._built: dict = {}

    def build(self, circuit: Circuit, max_bond=None, memory_budget=None) -> _CoherentDecoder:
        """
        The network decoder for this circuit and these settings, built once and kept for the last 8.

        **Parameters**

        - `circuit` (Circuit): the circuit, with its noise.
        - `max_bond` (int or None, default None): as for the call.
        - `memory_budget` (int or None, default None, entries): as for the call.

        **Returns**

        `_CoherentDecoder`: its `exactness` is "exact" or "approximate".

        **Raises**

        - `ValueError`: `max_bond` is below 1.
        """
        if max_bond is not None:
            Check.at_least(max_bond, "max_bond", 1)
        program = circuit.program()
        key = (id(circuit), max_bond, memory_budget)
        hit = self._built.get(key)
        if hit is None or hit[0] is not circuit or hit[1] is not program:
            if len(self._built) >= 8:
                self._built.pop(next(iter(self._built)))
            hit = self._built[key] = (circuit, program, _CoherentDecoder(circuit, max_bond, memory_budget))

        return hit[2]

    def decode(self, shots, max_bond: int | None = None, memory_budget: int | None = None):
        """
        Decode shots of one basis from their circuit (see `Decoder.decode`).
        """
        decoder = self.build(shots.circuit, max_bond, memory_budget)
        det = np.ascontiguousarray(shots.detectors, dtype=np.uint8)
        preds = decoder.decode_batch(det)
        k = decoder.num_observables
        if not k or not det.shape[1]:
            return preds

        # a broadcast sum, not `@`: numpy 2.2 matmul on Accelerate raises spurious float flags
        first, inverse = unique_rows(det)
        w = np.array([decoder.class_weights(det[s]) for s in first])[:, :, None]
        bit = (np.arange(2**k)[:, None] >> (k - 1 - np.arange(k))) & 1
        tiny = 1e-300
        logits = np.log(np.maximum((w * bit).sum(axis=1), tiny)) - np.log(np.maximum((w * (1 - bit)).sum(axis=1), tiny))

        return preds, logits[inverse]


coherent = Coherent()
"""The `Coherent` decoder: call it as `coherent(shots)`."""
