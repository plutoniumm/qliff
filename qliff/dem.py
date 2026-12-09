"""
`Dem`: the detector error model, independent mechanisms that each flip some detectors and observables.
`circuit.dem()` builds it in one backward sweep, pricing damping and resets exactly and twirling nothing.

**Example**

```python run
from qliff.codes import surface
from qliff.noise import Depolarize

dem = surface(3).memory(3, basis="Z").noise(Depolarize(0.01)).dem()
print(dem)
print(dem.mechanisms[0])
```
"""

from __future__ import annotations

import copy
import re
import warnings

import numpy as np

from . import _abi, _core
from ._util import Check, intp, see

# a random parity passes as fixed with prob 2^(1 - shots)
_SHOTS = 64
_STRUCTURES: dict = {}
_KEEP = 64
# one line of stim's text format: name, optional [tag], optional (args), targets
_LINE = re.compile(r"(\w+)(?:\[[^\]]*\])?(?:\(([^)]*)\))?\s*(.*)")


class Dem:
    """
    A detector error model: mechanisms that each fire independently with a chance and flip some detectors and
    observables. A circuit's map sorts them by (detectors, observables), so two maps of one circuit line up index for
    index.

    **Parameters**

    - `num_detectors` (int): the number of detectors.
    - `num_observables` (int): the number of observables.
    - `p` (float array (mechanisms,)): each mechanism's chance to fire.
    - `det_ptr` (int array (mechanisms + 1,)): where each mechanism's detectors start in `det`.
    - `det` (int array): every mechanism's detectors, one after another, ascending in each.
    - `obs_ptr` (int array (mechanisms + 1,)): where each mechanism's observables start in `obs`.
    - `obs` (int array): every mechanism's observables, one after another, ascending in each.
    - `origin` (int array (mechanisms,), or None, default None): each row's parent mechanism in a
      graphlike map. None for a map whose rows are independent.

    **Example**

    ```python run
    from qliff import Dem

    dem = Dem(2, 1, [0.1, 0.2], [0, 1, 3], [0, 0, 1], [0, 0, 1], [0])
    print(dem)
    print(dem.mechanisms)
    ```
    """

    def __init__(self, num_detectors, num_observables, p, det_ptr, det, obs_ptr, obs, origin=None):
        self.num_detectors = int(num_detectors)
        """int: the number of detectors."""
        self.num_observables = int(num_observables)
        """int: the number of observables."""
        self.p = np.asarray(p, dtype=np.float64)
        """float64 array (mechanisms,): each mechanism's chance to fire."""
        self.det_ptr = np.asarray(det_ptr, dtype=np.uint32)
        """uint32 array (mechanisms + 1,): mechanism m's detectors are `det[det_ptr[m] : det_ptr[m + 1]]`."""
        self.det = np.asarray(det, dtype=np.uint32)
        """uint32 array: every mechanism's detectors, one after another."""
        self.obs_ptr = np.asarray(obs_ptr, dtype=np.uint32)
        """uint32 array (mechanisms + 1,): mechanism m's observables are `obs[obs_ptr[m] : obs_ptr[m + 1]]`."""
        self.obs = np.asarray(obs, dtype=np.uint32)
        """uint32 array: every mechanism's observables, one after another."""
        self.origin = np.zeros(0, np.uint32) if origin is None else np.asarray(origin, np.uint32)
        """uint32 array: each row's parent mechanism in a graphlike map, else empty."""
        self.twirled = False
        """bool: True for the map of a circuit whose noise was twirled by name (`noise.twirl()`)."""
        self.gauge = np.zeros(0, dtype=np.int64)
        """
        int64 array: the detectors that are coins without noise, such as a check beside a gate
        that never happens. Alone, such a detector says nothing about a fault.
        """
        self.products: dict = {}
        """
        dict {coin: coins}: each product of coins (from `gauge`) that stays put over noiseless runs,
        keyed by its first coin. The map reads that product at that coin.
        """
        self._core = None
        self._structure = None
        self._graphlike = None

    @property
    def core(self) -> _core.Dem:
        """
        `_core.Dem`: the map on the Rust side, built and checked once.
        """
        if self._core is None:
            self._core = _core.Dem(
                self.num_detectors,
                self.num_observables,
                _abi.to_bytes(self.p, "f8"),
                _abi.to_bytes(self.det_ptr, "u4"),
                _abi.to_bytes(self.det, "u4"),
                _abi.to_bytes(self.obs_ptr, "u4"),
                _abi.to_bytes(self.obs, "u4"),
                _abi.to_bytes(self.origin, "u4"),
            )

        return self._core

    @classmethod
    def _from_core(cls, core: _core.Dem) -> Dem:
        a = core.arrays()
        out = cls(
            core.n_detectors,
            core.n_observables,
            _abi.from_bytes(a["p"], "f8"),
            _abi.from_bytes(a["det_ptr"], "u4"),
            _abi.from_bytes(a["det"], "u4"),
            _abi.from_bytes(a["obs_ptr"], "u4"),
            _abi.from_bytes(a["obs"], "u4"),
            _abi.from_bytes(a["origin"], "u4"),
        )
        out._core = core

        return out

    def __len__(self) -> int:
        return len(self.p)

    def dets(self, m: int) -> np.ndarray:
        """
        The detectors mechanism `m` flips, ascending.

        **Parameters**

        - `m` (int): the mechanism's index.

        **Returns**

        uint32 array: the detectors.

        **Example**

        ```python run
        from qliff import Dem

        dem = Dem.from_text("error(0.1) D0\\nerror(0.2) D0 D1 L0\\n")
        print(dem.dets(1))
        ```
        """
        return self.det[self.det_ptr[m] : self.det_ptr[m + 1]]

    def obss(self, m: int) -> np.ndarray:
        """
        The observables mechanism `m` flips, ascending.

        **Parameters**

        - `m` (int): the mechanism's index.

        **Returns**

        uint32 array: the observables.

        **Example**

        ```python run
        from qliff import Dem

        dem = Dem.from_text("error(0.1) D0\\nerror(0.2) D0 D1 L0\\n")
        print(dem.obss(1))
        ```
        """
        return self.obs[self.obs_ptr[m] : self.obs_ptr[m + 1]]

    @property
    def mechanisms(self) -> list[tuple[float, tuple[int, ...], tuple[int, ...]]]:
        """
        list of (p, detectors, observables): every mechanism as a tuple, in order.

        **Example**

        ```python run
        from qliff import Dem

        dem = Dem.from_text("error(0.1) D0\\nerror(0.2) D0 D1 L0\\n")
        print(dem.mechanisms)
        ```
        """
        return [
            (float(self.p[m]), tuple(self.dets(m).tolist()), tuple(self.obss(m).tolist())) for m in range(len(self))
        ]

    def with_p(self, p) -> Dem:
        """
        The same mechanisms at other chances, such as a fitted map.

        **Parameters**

        - `p` (float array (mechanisms,)): each mechanism's new chance to fire.

        **Returns**

        `Dem`: a new map that keeps `gauge`, `products` and `twirled`.

        **Example**

        ```python run
        from qliff import Dem

        dem = Dem.from_text("error(0.1) D0\\nerror(0.2) D0 D1 L0\\n")
        print(dem.with_p([0.01, 0.02]).mechanisms)
        ```
        """
        out = Dem(
            self.num_detectors, self.num_observables, p, self.det_ptr, self.det,
            self.obs_ptr, self.obs, self.origin,
        )  # fmt: skip
        out.twirled, out._structure, out.gauge, out.products = self.twirled, self._structure, self.gauge, self.products

        return out

    def read(self, det: np.ndarray) -> np.ndarray:
        """
        Shots' detection events as this map reads them.

        A product of coins (`products`) reads at its first coin, and every other coin
        (`gauge`) reads as 0.

        **Parameters**

        - `det` (uint8 array (shots, detectors)): the detection events.

        **Returns**

        uint8 array (shots, detectors): `det` itself when the map has no coins.

        **Example**

        ```python run
        import numpy as np
        from qliff import Circuit
        from qliff.noise import Depolarize

        c = Circuit(2).H(0).CX(0, 1).M(0, 1)
        c.detector(0).detector(1)
        dem = c.noise(Depolarize(0.01)).dem()
        print(dem.read(np.array([[1, 1], [1, 0]], np.uint8)))
        ```
        """
        if not len(self.gauge):
            return det

        out = det.copy()
        out[:, self.gauge] = 0
        for at, coins in self.products.items():
            out[:, at] = np.bitwise_xor.reduce(det[:, coins], axis=1)

        return out

    def check_matrix(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        The map as matrices: (H, priors, L).

        **Returns**

        tuple: `H` (uint8 (detectors, mechanisms)), 1 where a mechanism flips a detector.
        `priors` (float64 (mechanisms,)), a copy of `p`. `L` (uint8 (observables,
        mechanisms)), 1 where a mechanism flips an observable.

        **Example**

        ```python run
        from qliff import Dem

        dem = Dem.from_text("error(0.1) D0\\nerror(0.2) D0 D1 L0\\n")
        h, priors, l = dem.check_matrix()
        print(h)
        print(l)
        ```
        """
        # dense: return scipy.sparse when a qLDPC model outgrows it
        h = np.zeros((self.num_detectors, len(self)), dtype=np.uint8)
        obs = np.zeros((self.num_observables, len(self)), dtype=np.uint8)
        h[self.det, np.repeat(np.arange(len(self)), intp(np.diff(self.det_ptr)))] = 1
        obs[self.obs, np.repeat(np.arange(len(self)), intp(np.diff(self.obs_ptr)))] = 1

        return h, self.p.copy(), obs

    def weights(self, clip: float = 0.0) -> np.ndarray:
        """
        Each mechanism's weight, ln((1 - p) / p), with p clipped to [clip, 1 - clip].

        **Parameters**

        - `clip` (float, default 0.0): the clip on p. At 0.0, a p of 0 weighs infinity.

        **Returns**

        float64 array (mechanisms,): the weights.

        **Example**

        ```python run
        from qliff import Dem

        dem = Dem.from_text("error(0.1) D0\\nerror(0.2) D0 D1 L0\\n")
        print(dem.weights())
        ```
        """
        p = np.clip(self.p, clip, 1.0 - clip)

        return np.log((1.0 - p) / p)

    def max_degree(self) -> int:
        """
        The most detectors one mechanism flips.

        **Returns**

        int: 0 for a map with no mechanism.

        **Example**

        ```python run
        from qliff import Dem

        dem = Dem.from_text("error(0.1) D0\\nerror(0.2) D0 D1 L0\\n")
        print(dem.max_degree())
        ```
        """
        return int(np.diff(self.det_ptr).max(initial=0))

    def is_graphlike(self) -> bool:
        """
        True when no mechanism flips more than two detectors.

        **Example**

        ```python run
        from qliff import Dem

        dem = Dem.from_text("error(0.1) D0 D1\\nerror(0.1) D2\\nerror(0.01) D0 D1 D2\\n")
        print(dem.is_graphlike(), dem.graphlike().is_graphlike())
        ```
        """
        return self.max_degree() <= 2

    @classmethod
    def of(cls, circuit) -> Dem:
        """
        The map of a noisy circuit, each fault priced exactly by what it does to the noiseless circuit. A pair of
        faults whose price depends on a state the earlier one changed (a decay, or an uneven readout, reset or
        crosstalk row) is priced to second order in the rates.

        **Parameters**

        - `circuit` (Circuit): the circuit, with its noise attached.

        **Returns**

        `Dem`: the map. It names the coins without noise in `gauge` and `products`, with a warning.

        **Raises**

        - `Unsupported`: the noise holds a coherent rotation. Decode it with
          `qliff.decoders.coherent`, or twirl it by name with `noise.twirl()`.

        **Example**

        ```python run
        from qliff import Dem
        from qliff.codes import surface
        from qliff.noise import Depolarize

        print(Dem.of(surface(3).memory(3, basis="X").noise(Depolarize(0.01))))
        ```
        """
        program = circuit.program()
        key = _core.dem_key(program)
        hit = _STRUCTURES.get(key)
        cold = hit is None
        if cold:
            hit = _structure(circuit, program)
            while len(_STRUCTURES) >= _KEEP:
                _STRUCTURES.pop(next(iter(_STRUCTURES)))
            _STRUCTURES[key] = hit
        s, gauge, products = hit
        out = cls._from_core(s.dem(program))
        if cold:
            _warn_blind(circuit, out)
        out.twirled, out._structure, out.gauge, out.products = circuit.twirled, s, gauge, products

        return out

    def graphlike(self) -> Dem:
        """
        The map cut into edges of at most two detectors, for `mwpm`, `uf` and `correlated`. A fault splits along its X
        and Z parts where its site allows it (as stim's decompose_errors does), and any other hyperedge becomes its
        likeliest cover by kept edges, or is left out with a warning when it has none.

        **Returns**

        `Dem`: each row's parent in `origin`, each part at its parent's p. The map itself when
        it already has `origin`.

        **Example**

        ```python run
        from qliff import Dem

        dem = Dem.from_text("error(0.1) D0 D1\\nerror(0.1) D2\\nerror(0.01) D0 D1 D2\\n")
        g = dem.graphlike()
        print(g.mechanisms)
        print(g.origin)
        ```
        """
        if len(self.origin):
            return self

        if self._graphlike is not None:
            return self._graphlike

        out = Dem._from_core(_core.dem_graphlike(self.core, self._structure))
        out.twirled, out.gauge, out.products = self.twirled, self.gauge, self.products
        dropped = len(self) - len(np.unique(out.origin))
        if dropped:
            warnings.warn(
                f"dem.graphlike() leaves out {dropped} of {len(self)} mechanisms: each flips more than two "
                "detectors and has no cover by this map's edges. Decode on the full map with "
                "tesseract(shots) or bposd(shots)." + see("dem#make-a-dem-graphlike"),
                UserWarning,
                stacklevel=2,
            )

        return out

    def text(self) -> str:
        """
        The map in stim's text format, as `error(p) D0 D1 L0` lines.

        A graphlike map writes each parent once, its parts joined by `^`.

        **Returns**

        str: the text, ending in a newline.

        **Example**

        ```python run
        from qliff import Dem

        dem = Dem.from_text("error(0.1) D0\\nerror(0.2) D0 D1 L0\\n")
        print(dem.text())
        ```
        """
        if len(self.origin):
            groups = np.split(np.arange(len(self)), np.flatnonzero(np.diff(self.origin)) + 1)
        else:
            groups = [[m] for m in range(len(self))]

        def part(m) -> str:
            return " ".join([f"D{d}" for d in self.dets(m).tolist()] + [f"L{o}" for o in self.obss(m).tolist()])

        lines = [f"error({float(self.p[g[0]])!r}) " + " ^ ".join(part(m) for m in g) for g in groups if len(g)]
        if self.num_detectors:
            lines.append(f"detector D{self.num_detectors - 1}")
        if self.num_observables:
            lines.append(f"logical_observable L{self.num_observables - 1}")

        return "\n".join(lines) + "\n"

    @classmethod
    def from_text(cls, text: str) -> Dem:
        """
        A map from the text of a flat stim detector error model, such as a vendor's map.

        Parts joined by `^` are merged, and lines that flip the same detectors and observables
        combine as independent causes.

        **Parameters**

        - `text` (str): the model's text. Comments after `#` are skipped.

        **Returns**

        `Dem`: the map, its mechanisms sorted.

        **Raises**

        - `ValueError`: the text holds `repeat` or `shift_detectors`, a line that is not error,
          detector or logical_observable, a target that is not Dk, Lk or ^, or an error line
          with no probability.

        **Example**

        ```python run
        from qliff import Dem

        dem = Dem.from_text("error(0.1) D0\\nerror(0.2) D0 D1 L0\\nerror(0.1) D0\\n")
        print(dem.mechanisms)
        ```
        """
        merged: dict = {}
        nd = no = 0
        for raw in str(text).splitlines():
            line = raw.split("#", 1)[0].strip()
            if not line:
                continue

            m = _LINE.fullmatch(line)
            name = m.group(1) if m else line
            if name in ("repeat", "shift_detectors") or "{" in line or "}" in line:
                Check.fail("Dem.from_text(text)", "be a flat model", line, "Flatten it in stim first: dem.flattened().")
            if m is None or name not in ("error", "detector", "logical_observable"):
                Check.fail(
                    "Dem.from_text(text) line",
                    "start with error, detector or logical_observable",
                    line,
                    "Drop that line.",
                )

            dets, obs = set(), set()
            for t in m.group(3).split():
                if t == "^":
                    continue
                if t[:1] not in ("D", "L") or not t[1:].isdigit():
                    Check.fail("Dem.from_text(text) target", "be Dk, Lk or ^", t, f"Write it as D3 or L0 in {line!r}.")
                k = int(t[1:])
                if t[0] == "D":
                    dets ^= {k}
                    nd = max(nd, k + 1)
                else:
                    obs ^= {k}
                    no = max(no, k + 1)
            if name == "error" and m.group(2) is None:
                Check.fail(
                    "Dem.from_text(text) error line", "give its probability", line, "Write it as error(0.01) D0 D1."
                )
            if name == "error" and (dets or obs):
                key, p = (tuple(sorted(dets)), tuple(sorted(obs))), float(m.group(2))
                q = merged.get(key, 0.0)
                merged[key] = q + p - 2.0 * q * p

        keys = sorted(merged)
        ptr = lambda lists: np.cumsum([0] + [len(x) for x in lists])  # noqa: E731
        flat = lambda lists: [i for x in lists for i in x]  # noqa: E731
        dets, obs = [k[0] for k in keys], [k[1] for k in keys]

        return cls(nd, no, [merged[k] for k in keys], ptr(dets), flat(dets), ptr(obs), flat(obs))

    def __repr__(self) -> str:
        coins = f", {len(self.gauge)} coins without noise" if len(self.gauge) else ""

        return (
            f"Dem({len(self)} mechanisms, {self.num_detectors} detectors{coins}, "
            f"{self.num_observables} observables{', twirled' * self.twirled})"
        )


def _warn_blind(circuit, dem: Dem) -> None:
    if not circuit.noisy:
        return

    if not len(dem):
        blind = "no fault reaches a detector or observable"
    elif dem.num_observables and not len(dem.obs):
        blind = "no fault flips an observable"
    else:
        return
    warnings.warn(
        f"this circuit has noise but {blind}, so its logical error rate is 0 at any "
        "rate. Check that the noise acts on the axis its detectors read." + see("both#see-why-both-matter"),
        UserWarning,
        stacklevel=4,
    )


def _gauges(gauge) -> None:
    if len(gauge):
        shown = ", ".join(map(str, list(gauge)[:8])) + (" ..." if len(gauge) > 8 else "")
        warnings.warn(
            f"detectors {shown} are coins without noise: a gate never happens, or a detector reads a "
            "Pauli outside the stabilizer group. The map names them in dem.gauge, reads the products "
            "that stay put (dem.products), and reads the rest as 0." + see("dem#handle-gauge-detectors"),
            UserWarning,
            stacklevel=4,
        )


def _structure(circuit, program) -> tuple:
    """
    (the _core.DemStructure the map is priced from, the coins, {first coin: the coins of a product that stays put}).
    With products, the structure is the circuit's with each product's detector at its first coin, cached under the
    program's own key.
    """
    s = _core.DemStructure(program)
    gauge = np.asarray(s.gauge(), dtype=np.int64)
    _gauges(gauge)
    known = {frozenset(d) for d in circuit.detectors}
    found = (
        [(c, r) for c in _coin_products(circuit, gauge) if (r := _records(circuit, c)) and r not in known]
        if len(gauge)
        else []
    )
    if found:
        dets = list(circuit.detectors)
        for coins, records in found:
            dets[int(coins[0])] = tuple(sorted(records))
        other = _with_detectors(circuit, dets)
        other._lowered_as = circuit
        s = _core.DemStructure(other.program())

    return s, gauge, {int(c[0]): c for c, _r in found}


def _records(circuit, coins) -> frozenset:
    records: set = set()
    for d in coins:
        records ^= set(circuit.detectors[d])

    return frozenset(records)


def _coin_products(circuit, gauge) -> list[np.ndarray]:
    """
    A basis of the products of the coin detectors `gauge` that stay put over noiseless runs: each the coins it
    multiplies, ascending, no two sharing a first coin.
    """
    gauge = np.asarray(gauge, dtype=np.int64)
    cols, _ = noiseless(circuit.program(), 64 + len(gauge))
    coins = _dense([_image(cols, circuit.detectors[d]) for d in gauge])
    # Gauss-Jordan over GF(2) on [coins | which coins]: a row whose coins cancel names a product
    g, n = len(gauge), coins.shape[1]
    m = np.concatenate([coins, np.eye(g, dtype=np.uint8)], axis=1)
    m = m[_eliminate(m, range(n)) :]
    _eliminate(m, range(n, n + g))

    return [gauge[np.flatnonzero(row[n:])] for row in m]


def noiseless(program, runs: int) -> tuple[list[int], int]:
    """
    What a compiled program fixes without noise: an int per record, whose XOR over a set of records is 0 exactly when
    their parity is the same in every run, and the records that read 1. Where the exact run refuses (a Clifford
    conditioned on a coin record), `runs` sampled runs stand in, and a parity that is not fixed passes with chance
    2^(1 - runs).

    **Parameters**

    - `program` (`_core.Program`): the compiled circuit, from `circuit.program()`.
    - `runs` (int): the sampled runs to use where the exact run refuses.

    **Returns**

    tuple (cols, ones): `cols` is a list of int, one per record. `ones` is an int whose bit j
    is set when record j reads 1 in one run.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.dem import noiseless

    c = Circuit(2).H(0).CX(0, 1).M(0, 1)
    print(noiseless(c.program(), 64))
    ```
    """
    try:
        bits, ptr, coins = _core.dem_coins(program)
    except _core.Unsupported:
        n = program.n_records
        rec = _abi.unpack(_abi.table(_core.dem_noiseless(program, runs, 0), runs, n), n)
        # per record its bit over the runs XOR the first run's (bit s is run s)
        cols = [int.from_bytes(np.packbits(col, bitorder="little").tobytes(), "little") for col in (rec ^ rec[0]).T]

        return cols, _mask(rec[0])

    ptr, coins = np.frombuffer(ptr, "<u4"), np.frombuffer(coins, "<u4")
    cols = [0] * (len(ptr) - 1)
    for j in np.flatnonzero(np.diff(ptr)).tolist():
        for c in coins[ptr[j] : ptr[j + 1]].tolist():
            cols[j] |= 1 << c

    return cols, _mask(np.frombuffer(bits, np.uint8))


def _mask(bits) -> int:
    return int.from_bytes(np.packbits(np.asarray(bits, np.uint8), bitorder="little").tobytes(), "little")


def _image(cols, records) -> int:
    out = 0
    for r in records:
        out ^= cols[r]

    return out


def _dense(ints) -> np.ndarray:
    size = (max((v.bit_length() for v in ints), default=0) + 7) // 8
    raw = np.frombuffer(b"".join(v.to_bytes(size, "little") for v in ints), np.uint8).reshape(len(ints), size)
    out = np.unpackbits(raw, axis=1, bitorder="little")

    return out[:, out.any(axis=0)]


def _eliminate(m, cols) -> int:
    rank = 0
    for col in cols:
        hit = rank + np.flatnonzero(m[rank:, col])
        if len(hit):
            m[[rank, hit[0]]] = m[[hit[0], rank]]
            rest = np.flatnonzero(m[:, col])
            m[rest[rest != rank]] ^= m[rank]
            rank += 1
            if rank == len(m):
                break

    return rank


def _with_detectors(circuit, detectors):
    out = copy.copy(circuit)
    out._shared = dict(num_qubits=circuit.num_qubits, num_measurements=circuit.num_measurements)
    out._programs, out._dem = {}, None
    out.detectors = list(detectors)

    return out


def _random_parities(circuit, groups) -> list[int]:
    if not groups:
        return []

    cols, _ = noiseless(circuit.program(), _SHOTS)

    return [i for i, recs in enumerate(groups) if _image(cols, recs)]
