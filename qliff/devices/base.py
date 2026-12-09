"""
`Device`: a `Noise` that knows its chip, and the JSON number file it reads and writes. Every number carries its source
and its date (ISO 8601).
"""

from __future__ import annotations

import copy
import inspect
import json
import re
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

import numpy as np

from .._abi import NONE
from .._util import Check, see
from ..noise.base import Layout, Modifier, Noise, Piece, Where, _pieces

BUDGET = 200_000
TRUST = ("A", "B", "C", "guess")


class Device(Noise):
    """
    A noise model with a chip's numbers per qubit and pair: use it wherever a `Noise` goes.

    A device only adds noise, and never rewrites a circuit.

    **Parameters**

    - `*pieces` (Piece): the noise pieces, with numbers by chip qubit and chip pair.
    - `name` (str, default ""): the device's name, as "lab.toy".
    - `layout` (Layout or None, default None): the chip's couplers and qubit positions.
      None puts no limit on which pairs a two-qubit gate may act on.
    - `times` (dict or None, default None): the seconds each op takes, by "1q", "2q", "M",
      "MR", "R" or a gate name. Each is one number, one per chip qubit, or {(a, b): seconds}.
      An op left out takes qliff's default time.
    - `habits` (dict or None, default None): how the chip runs a circuit, for you to mirror
      in circuit options. {"reset": False} means it measures a qubit without resetting it,
      as `memory(rounds, reset=False)` does.
    - `patches` (dict {qubit count: list of chip qubits} or None, default None): where the
      device seats a circuit of that many qubits when you do not place it.
    - `source` (str, default ""): where the numbers came from.
    - `date` (str, default ""): when the numbers were measured, in ISO 8601.
    - `sources` (list of dict, default ()): the numbers whose source or date is not the
      device's. Each entry has "numbers" (as "depolarize.p2" or "times.2q"), "source" and
      "date", and can have "at" (the chip qubits or couplers it covers) and "trust".
    - `starting_point` (bool, default False): True for a preset built from published
      numbers, not from one calibration. Each entry of `sources` then needs a "trust" mark:
      "A" same machine and campaign, "B" same machine, "C" same platform, "guess" no
      published value.

    **Raises**

    - `ValueError`: `date` or an entry's "date" is not ISO 8601, an entry names no number
      of the device or has no "source", or an entry's "trust" is not "A", "B", "C" or "guess".

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.devices import Device
    from qliff.noise import Depolarize
    from qliff.noise.base import Layout

    chip = Device(Depolarize(0.001, p2=0.01), name="toy", layout=Layout(3, [(0, 1), (1, 2)]),
                  source="a made-up chip", date="2026-01-01")
    c = Circuit(2).H(0).CX(0, 1).M(0, 1)
    print(c.noise(chip.at([1, 2])).sample(1000, seed=1).counts())
    ```
    """

    def __init__(self, *pieces, name: str = "", layout: Layout | None = None, times=None,
                 habits=None, patches=None, source: str = "", date: str = "", sources=(),
                 starting_point: bool = False):  # fmt: skip
        super().__init__(*pieces, times=times)
        self.name = name
        """
        The device's name (str), as "lab.toy".
        """
        self.layout = layout
        """
        The chip's couplers and qubit positions (Layout), or None for no limit on pairs.
        """
        self.habits = dict(habits or {})
        """
        How the chip runs a circuit (dict), for you to mirror in circuit options, as {"reset": False}.
        """
        self.patches = {int(k): [int(q) for q in v] for k, v in (patches or {}).items()}
        """
        Where the device seats a circuit you do not place (dict {qubit count: list of chip qubits}).
        """
        self.source = source
        """
        Where the numbers came from (str).
        """
        self.date = _date(date, "date") if date else ""
        """
        When the numbers were measured (str, ISO 8601).
        """
        self.sources = [dict(e) for e in sources]
        """
        The numbers whose source or date is not the device's (list of dict), as in a number file.
        """
        self.starting_point = bool(starting_point)
        """
        True when the device is a starting point for a fit, built from published numbers (bool).
        """
        params = {f"{p.key}.{k}" for p in self.pieces for k in p.params} | {f"times.{k}" for k in self.times}
        for i, e in enumerate(self.sources):
            Check.one_of(e.get("numbers"), f'sources[{i}]["numbers"]', sorted(params),
                         'Name a number of this device, as "<piece>.<parameter>" or "times.<op>".')  # fmt: skip
            if not e.get("source"):
                Check.fail(f'sources[{i}]["source"]', "say where these numbers came from", e.get("source"),
                           f'Add "source": "<paper, file or link>" to sources[{i}].')  # fmt: skip
            _date(e.get("date"), f'sources[{i}]["date"]')
            if self.starting_point or "trust" in e:
                Check.one_of(e.get("trust"), f'sources[{i}]["trust"]', TRUST,
                             f'Add "trust" to sources[{i}]: "A" same machine and campaign, "B" same machine, "C" same platform, "guess" no published value.' + see("devices#read-a-starting-point"))  # fmt: skip
        self.chip = None
        """
        The chip qubit each circuit qubit sits on (numpy uint32 array), set by `at` and
        `place`. None until placed.
        """

    def at(self, qubits) -> Device:
        """
        Seat the circuit on chip qubits: circuit qubit i sits on chip qubit `qubits[i]`.

        **Parameters**

        - `qubits` (list of int): one chip qubit per circuit qubit, no two the same.

        **Returns**

        `Device`: a copy of this device, placed.

        **Raises**

        - `ValueError`: a chip qubit is not on the layout, or one appears twice.

        **Example**

        ```python run
        from qliff import Circuit
        from qliff.devices import Device
        from qliff.noise import Depolarize, Readout
        from qliff.noise.base import Layout

        line = Device(Depolarize(1e-3, 1e-2), Readout([0.01, 0.02, 0.05]), layout=Layout(3, [(0, 1), (1, 2)]))
        c = Circuit(2).H(0).CX(0, 1).M(0, 1)
        print(c.noise(line.at([2, 1])).sample(1000, seed=1).counts())
        ```
        """
        qubits = [int(q) for q in qubits]
        if self.layout is not None:
            Check.qubits(
                qubits, self.layout.num_qubits, "each of device.at(qubits)", "Pass chip qubits of this device's layout."
            )
        if len(set(qubits)) < len(qubits):
            Check.fail("device.at(qubits)", "name each chip qubit once, one per circuit qubit", qubits,
                       "Drop the repeated chip qubit.")  # fmt: skip
        out = copy.copy(self)
        out.chip = np.asarray(qubits, dtype=np.uint32)

        return out

    def place(self, circuit) -> Device:
        """
        Seat a circuit with a coupler under every two-qubit gate.

        The stored patch for that many qubits is tried first, then a search of the layout. For a code,
        seat its memory circuit: `device.place(code.memory(1))`.

        **Parameters**

        - `circuit` (Circuit or Both of circuits): the circuit. A `Both` is seated so that both
          circuits fit.

        **Returns**

        `Device`: a copy of this device, placed (see `at`).

        **Raises**

        - `ValueError`: the device has no layout, or no patch fits within 200,000 tries.

        **Example**

        ```python run
        from qliff.codes import repetition
        from qliff.devices import Device
        from qliff.noise import Depolarize
        from qliff.noise.base import Layout

        line = Device(Depolarize(1e-3), layout=Layout(6, [(q, q + 1) for q in range(5)]))
        print(line.place(repetition(3).memory(1)).chip.tolist())
        ```
        """
        if self.layout is None:
            Check.fail("device.place(circuit)", "be called on a device with a layout", self.name or "unnamed",
                       "Seat the circuit with device.at(chip qubits) instead." + see("devices#place-a-circuit"))  # fmt: skip
        exp = circuit
        circuits = list(exp.values()) if isinstance(exp, dict) else [exp]
        n = max(c.num_qubits for c in circuits)
        pairs = {tuple(e) for c in circuits for e in Layout.of(c).edges.tolist()}
        stored = self.patches.get(n)
        if stored is not None and all(self.layout.coupled(stored[a], stored[b]) for a, b in pairs):
            return self.at(stored)

        near: list[set] = [set() for _ in range(self.layout.num_qubits)]
        for a, b in self.layout.edges.tolist():
            near[a].add(b)
            near[b].add(a)
        for within in ([stored] if stored is not None else []) + [None]:
            found = _embed(n, pairs, near, within)
            if found is not None:
                return self.at(found)

        Check.fail(
            "device.place(circuit)",
            f"find chip qubits of {self.name or 'the device'} with a coupler under every two-qubit gate "
            f"of a circuit of this many qubits (searched {BUDGET} placements)",
            n,
            "Seat the circuit by hand with device.at(chip qubits)." + see("devices#place-a-circuit"),
        )

    def _placed(self, n_qubits: int, pairs=None) -> Device:
        """
        The device as a circuit of `n_qubits` qubits sees it: where `at` or `place` put it, else on its stored patch,
        else on chip qubits 0, 1, 2 and on. It refuses a circuit with more qubits than the device seats, or `pairs`
        (arrays a, b of two-qubit gates) off its couplers.
        """
        n = int(n_qubits)
        patch = None if self.chip is not None else self.patches.get(n)
        dev = self if patch is None else self.at(patch)
        seats = dev.layout.num_qubits if dev.layout is not None else None
        if dev.chip is not None:
            seats = len(dev.chip)
        if seats is not None and seats < n:
            Check.fail(
                f"{self.name or 'the device'}'s chip qubits",
                f"seat all {n} circuit qubits",
                seats if dev.chip is None else dev.chip.tolist(),
                (
                    "Pass device.at(qubits) one chip qubit per circuit qubit."
                    if dev.chip is not None
                    else f"Use a circuit of at most {seats} qubits, or a device with more chip qubits."
                )
                + see("devices#place-a-circuit"),
            )
        if pairs is not None and dev.layout is not None:
            chip = np.arange(n) if dev.chip is None else dev.chip
            a, b = chip[np.asarray(pairs[0])].astype(np.int64), chip[np.asarray(pairs[1])].astype(np.int64)
            m, e = dev.layout.num_qubits, dev.layout.edges
            off = ~np.isin(np.minimum(a, b) * m + np.maximum(a, b), e[:, 0] * m + e[:, 1])
            if off.any():
                i, name = int(np.flatnonzero(off)[0]), self.name or "device"
                Check.fail(
                    f"circuit.noise({name})",
                    f"put every two-qubit gate on a coupler of {name}",
                    (int(a[i]), int(b[i])),
                    f"Seat the circuit with {name}.place(circuit), or by hand with {name}.at(chip qubits).{see('devices#place-a-circuit')}",
                )

        return dev

    def lower(self, s, out) -> None:
        """
        Write this device's pieces into `out` (see `Noise.lower`).

        **Raises**

        - `ValueError`: the device seats fewer qubits than the circuit has, a two-qubit gate
          acts on chip qubits with no coupler, or a piece's `on()` names a qubit the circuit
          does not have.
        """
        two = s.b != NONE
        dev = self._placed(s.num_qubits, (s.a[two], s.b[two]))
        # on() names circuit qubits, not chip qubits
        for p in dev.pieces:
            named = [q for q in (p.where.qubits or ()) + sum(p.where.pairs or (), ()) if not 0 <= q < s.num_qubits]
            if named:
                seats = (
                    ""
                    if dev.chip is None
                    else f" (this device seats chip qubits {dev.chip.tolist()} on circuit qubits 0, 1, 2...)"
                )
                Check.fail(f"{type(p).__name__}(...).on(...)", f"name circuit qubits of this {s.num_qubits}-qubit circuit", named[0],
                           f"Pass on() circuit qubits from 0 to {s.num_qubits - 1}, not chip qubits{seats}.{see('devices#place-a-circuit')}")  # fmt: skip
        Noise.lower(dev, s, out)

    def __add__(self, other) -> Device:
        out = Noise.__add__(self, other)
        if isinstance(other, Device):
            _one_day(out, other)

        return out

    def __radd__(self, other) -> Device:
        out = self._with(_pieces(other) + self.pieces)
        out.times = {**getattr(other, "times", {}), **self.times}

        return out

    @classmethod
    def load(cls, path) -> Device:
        """
        Read a device from its number file, the JSON that `save` writes.

        **Parameters**

        - `path` (str or Path): the number file.

        **Returns**

        `Device`: the device the file holds.

        **Raises**

        - `ValueError`: the file has no "source", its "date" is not ISO 8601, or a piece
          is not one of `qliff.noise`.

        **Example**

        ```python run
        from qliff.devices import Device
        from qliff.noise import Depolarize

        Device(Depolarize(1e-3), name="lab.toy", source="our calibration", date="2026-11-14").save("toy.json")
        print(Device.load("toy.json").name)
        ```
        """
        numbers = json.loads(Path(path).read_text())

        return cls.from_numbers(numbers)

    @classmethod
    def from_numbers(cls, numbers: dict) -> Device:
        """
        Build a device from the contents of a number file, as a dict.

        **Parameters**

        - `numbers` (dict): the parsed JSON of a number file.

        **Returns**

        `Device`: the device it holds, with the file's `stats` (a dict, as a fit wrote them) when it has them.

        **Raises**

        - `ValueError`: as `load`.

        **Example**

        ```python run
        import json

        from qliff.devices import Device
        from qliff.noise import Depolarize
        from qliff.noise.base import Layout

        line = Device(Depolarize(1e-3), layout=Layout(3, [(0, 1), (1, 2)]), source="our calibration", date="2026-11-14")
        line.save("line.json")
        with open("line.json") as f:
            numbers = json.load(f)
        print(Device.from_numbers(numbers).layout.num_qubits)
        ```
        """
        lay = numbers.get("layout")
        _provenance(numbers.get("source"), numbers.get("date"))

        out = cls(
            *(_piece(entry) for entry in numbers.get("pieces", ())),
            name=numbers.get("name", ""),
            layout=None if lay is None else Layout(lay["n"], lay.get("edges", ()), lay.get("xy")),
            times={k: _dec(v) for k, v in (numbers.get("times") or {}).items()},
            habits=numbers.get("habits"),
            patches=numbers.get("patches"),
            source=numbers["source"],
            date=numbers["date"],
            sources=numbers.get("sources", ()),
            starting_point=numbers.get("starting_point", False),
        )
        if numbers.get("stats") is not None:
            out.stats = numbers["stats"]

        return out

    def save(self, path) -> None:
        """
        Write this device's number file, without where it is placed.

        `source` and `date` must be set, and a fitted device also writes its `stats`.

        **Parameters**

        - `path` (str or Path): where to write the JSON.

        **Raises**

        - `ValueError`: `source` is empty, `date` is not ISO 8601, or a piece holds a value
          that is not a number, an array, a per-pair dict or a name.

        **Example**

        ```python run
        from qliff.devices import Device
        from qliff.noise import Depolarize

        toy = Device(Depolarize(1e-3), name="lab.toy", source="our calibration", date="2026-11-14")
        toy.save("toy.json")
        print(Device.load("toy.json").date == toy.date)
        ```
        """
        _provenance(self.source, self.date)
        lay = self.layout
        numbers = {
            "name": self.name,
            "source": self.source,
            "date": self.date,
            "sources": self.sources,
            **({"starting_point": True} if self.starting_point else {}),
            "layout": (
                None
                if lay is None
                else {
                    "n": lay.num_qubits,
                    "edges": lay.edges,
                    "xy": lay.xy,
                }
            ),
            "times": {k: _enc(v) for k, v in self.times.items()},
            "habits": self.habits,
            "patches": {str(k): v for k, v in self.patches.items()},
            "pieces": [_entry(p) for p in self.pieces],
            **({"stats": _stats(self.stats)} if getattr(self, "stats", None) is not None else {}),
        }
        text = json.dumps(numbers, indent=1, default=_plain)
        text = re.sub(r"\[[^\[\]{}\"]*\]", lambda m: json.dumps(json.loads(m.group())), text)
        Path(path).write_text(text + "\n")

    def off(self, *pairs, p: float = 1.0, source: str = "", date: str | None = None) -> Device:
        """
        Make the gates on these chip couplers fail to happen with chance `p`, dead at 1.

        The device gains an `Off` piece, and a `sources` entry for "off.p" with its source
        and date.

        **Parameters**

        - `*pairs` (tuple of two int): the chip couplers, as (66, 67).
        - `p` (float, default 1.0): the chance that a gate on one of them does not happen.
        - `source` (str, default ""): where you learned it.
        - `date` (str or None, default None): when, in ISO 8601. None uses the device's `date`.

        **Returns**

        `Device`: a copy of this device with the `Off` piece added.

        **Raises**

        - `ValueError`: no coupler is given, or the date is not ISO 8601.

        **Example**

        ```python run
        from qliff.devices import Device
        from qliff.noise import Depolarize
        from qliff.noise.base import Layout

        line = Device(Depolarize(1e-3), layout=Layout(3, [(0, 1), (1, 2)]), source="our calibration", date="2026-11-14")
        dead = line.off((1, 2), source="a coupler down in the day's calibration")
        print(dead.sources[-1])
        ```
        """
        from ..noise import Off

        if not pairs:
            Check.fail("device.off(*pairs)", "name at least one chip coupler", pairs,
                       'Pass a coupler, as device.off((0, 1), source="...").')  # fmt: skip
        out = self + Off({tuple(int(q) for q in pair): p for pair in pairs})
        out.sources = [*self.sources, {"numbers": "off.p", "at": [list(pair) for pair in pairs], "source": source,
                                       "date": _date(date or self.date, "device.off(date=...)"),}]  # fmt: skip

        return out

    def signed(self) -> np.ndarray:
        """
        Mark the chip qubits whose damping gives signed weights.

        With `AD(t1, tphi)` those are the qubits with T2 > T1.

        **Returns**

        `numpy.ndarray` of bool: one entry per chip qubit, True where the damping is signed.

        **Example**

        ```python run
        from qliff.devices import Device
        from qliff.noise import AD
        from qliff.noise.base import Layout

        line = Device(AD([80e-6, 90e-6, 70e-6], [100e-6, 300e-6, 100e-6]), layout=Layout(3, [(0, 1), (1, 2)]))
        print(line.signed().sum(), "of", line.layout.num_qubits)
        ```
        """
        # a coherent leak kick is signed wherever it lands, so only damping pieces mark qubits
        marks = [np.atleast_1d(p.signed) for p in self.pieces if hasattr(type(p), "signed")]
        hit = np.zeros(
            self.layout.num_qubits if self.layout is not None else max((len(m) for m in marks), default=1), dtype=bool
        )
        for m in marks:
            if len(m) == 1:
                hit |= m[0]
            else:
                hit[: len(m)] |= m[: len(hit)]

        return hit

    def __repr__(self) -> str:
        hit = self.signed()
        seats = np.arange(len(hit)) if self.chip is None or len(hit) == 1 else self.chip[self.chip < len(hit)]
        q = sorted(seats[hit[seats]].tolist())
        says = (
            f"signed (T2 > T1) on qubits {q}"
            if 0 < len(q) < len(seats)
            else "signed on every qubit" if q else "no qubit signed"
        )
        said = f"a starting point for a fit on {self.date}, not the machine: " if self.starting_point else ""

        return f"Device({self.name or 'unnamed'}: {said}{super().__repr__()}; {says})"


def _stats(stats) -> dict:
    return stats if isinstance(stats, dict) else stats.plain()


def _date(value, name: str) -> str:
    try:
        datetime.fromisoformat(value)
    except (TypeError, ValueError):
        Check.fail(name, "be an ISO 8601 date, when the numbers were measured", value,
                   "Pass a date as '2026-06-10' or '2026-06-10T05:58:04Z'.")  # fmt: skip

    return value


def _provenance(source, date) -> None:
    if not source:
        Check.fail("source", "say where the numbers came from", source,
                   'Pass Device(..., source="<paper, file or link>"), or add "source" to the number file.')  # fmt: skip
    _date(date, "date")


def _one_day(out: Device, other: Device) -> None:
    if out.date != other.date:
        Check.fail("device + other", "hold numbers of one date", (out.date, other.date),
                   "Add devices of one date, or fit the other numbers on that day." + see("devices#add-a-piece"))  # fmt: skip
    if other.source and other.source != out.source:
        out.source = f"{out.source}; {other.source}" if out.source else other.source
    out.sources = out.sources + other.sources


def _embed(n: int, pairs, near: list, within=None) -> list[int] | None:
    """
    Chip qubits for circuit qubits 0..n-1, distinct, with every pair in `pairs` on a coupler
    (`near`: each chip qubit's neighbors), only qubits of `within` when given. None when there
    is none, or none within BUDGET tries.
    """
    # backtracking, most constrained qubit first: fine for a few hundred qubits, a VF2-class search past that
    adj: list[set] = [set() for _ in range(n)]
    for a, b in pairs:
        adj[a].add(b)
        adj[b].add(a)
    free = set(range(len(near))) if within is None else set(within)
    room = {h: len(near[h] & free) for h in free}
    todo = [q for q in range(n) if adj[q]]
    f: dict[int, int] = {}
    used: set[int] = set()
    tries = [0]

    def go() -> bool:
        if len(f) == len(todo):
            return True

        tries[0] += 1
        if tries[0] > BUDGET:
            return False

        v = max((q for q in todo if q not in f), key=lambda q: (sum(u in f for u in adj[q]), len(adj[q]), -q))
        seats = [near[f[u]] for u in adj[v] if u in f]
        pool = set.intersection(*seats) if seats else free
        for h in sorted(pool):
            if h in free and h not in used and room[h] >= len(adj[v]):
                f[v] = h
                used.add(h)
                if go():
                    return True

                del f[v]
                used.discard(h)
            if tries[0] > BUDGET:
                return False

        return False

    if not go():
        return None

    rest = iter(sorted(free - used))
    for q in range(n):
        if q not in f:
            f[q] = next(rest, None)
            if f[q] is None:
                return None

    return [f[q] for q in range(n)]


def _enc(v):
    # a per-pair dict as [[a, b, value], ...], arrays and numpy numbers through _plain
    if isinstance(v, dict):
        return [[int(a), int(b), float(x)] for (a, b), x in sorted(v.items())]

    return v


def _dec(v):
    if (
        isinstance(v, list)
        and v
        and all(isinstance(r, list) and len(r) == 3 and type(r[0]) is int and type(r[1]) is int for r in v)
    ):
        return {(r[0], r[1]): r[2] for r in v}

    if isinstance(v, list):
        try:
            return np.asarray(v, dtype=np.float64)
        except (TypeError, ValueError):
            return v

    return v


def _plain(v):
    if isinstance(v, (np.ndarray, np.generic)):
        return v.tolist()

    Check.fail("device.save(path)", "write only numbers, arrays, per-pair dicts and names", type(v).__name__,
               "Give the piece numbers, numpy arrays or {(a, b): number} dicts.")  # fmt: skip


def _entry(p: Piece) -> dict:
    entry = {
        "piece": type(p).__name__,
        "params": {k: _enc(v) for k, v in p.params.items()},
        "where": {k: v for k, v in asdict(p.where).items() if v is not None},
    }
    if isinstance(p, Modifier) and p.of is not None:
        entry["of"] = sorted(p.of)
    if p.twirled:
        entry["twirled"] = True

    return entry


def _piece(entry: dict) -> Piece:
    from .. import noise

    cls = getattr(noise, str(entry.get("piece")), None)
    if not (isinstance(cls, type) and issubclass(cls, Piece)):
        Check.fail('"piece"', "name a piece of qliff.noise", entry.get("piece"),
                   'Use a class name of qliff.noise, as "Depolarize".')  # fmt: skip
    params = {k: _dec(v) for k, v in entry.get("params", {}).items()}
    # some pieces keep settings their constructor does not take (Crosstalk's memory and step), so params are set after
    sig = inspect.signature(cls).parameters
    kwargs = (
        params if any(p.kind is p.VAR_KEYWORD for p in sig.values()) else {k: v for k, v in params.items() if k in sig}
    )
    if "of" in entry:
        kwargs = {**kwargs, "of": entry["of"]}
    piece = cls(**kwargs)
    piece.params.update(params)
    if entry.get("twirled"):
        piece.twirled = True
    where = entry.get("where") or {}
    piece.where = Where(**{k: tuple(map(tuple, v)) if k == "pairs" else tuple(v) for k, v in where.items()})

    return piece
