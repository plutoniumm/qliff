"""
`Circuit`: the gates, noise, measurements, detectors and observables of one experiment.

**Example**

```python run
from qliff import Circuit

c = Circuit(2).H(0).CX(0, 1).M(0, 1)
print(c.sample(1000, seed=1).counts())
```
"""

from __future__ import annotations

import array
import copy
import math
from collections.abc import Iterable, Iterator, Sequence
from itertools import chain, repeat
from typing import Self

import numpy as np

from ._abi import NONE, to_bytes
from ._types import Instruction, Targets
from ._util import Check, intp
from .noise.base import K_GATE, K_MEAS, M, MR, R, Noise, Piece
from .noise.channel import CHANNEL_META, Channel, make_channel
from .simulator import (
    CLIFFORD_OPS,
    COMPOSITE_GATES,
    GATE_OPCODE,
    GATES_2,
    MEAS,
    Simulator,
    _flat,
)

# T and T_DAG as RZ(+-pi/4), a signed mix of I, Z, S and S_DAG
_TURNS = {
    "T": math.pi / 4,
    "T_DAG": -math.pi / 4,
}

_RUN_WORD = {
    **{g: K_GATE | c << 8 for g, c in GATE_OPCODE.items()},
    "M": K_MEAS | M << 8,
    "MR": K_MEAS | MR << 8,
    "R": K_MEAS | R << 8,
}


class Tuples(Sequence):
    """
    A list of tuples kept as two flat arrays, where row `i` is `flat[ptr[i]:ptr[i + 1]]`. The tuples are made on first
    use, and `csr()` hands over the arrays without making them.

    **Parameters**

    - `ptr` (numpy array of int, length rows + 1): where each row starts in `flat`, then the end.
    - `flat` (numpy array): every row's entries, one after the other.

    **Example**

    ```python run
    import numpy as np
    from qliff.circuit import Tuples

    rows = Tuples(np.array([0, 2, 3]), np.array([5, 6, 7]))
    print(rows, len(rows), rows[1])
    ```
    """

    __slots__ = ("_csr", "_list")

    def __init__(self, ptr: np.ndarray, flat: np.ndarray):
        self._csr, self._list = (ptr, flat), None

    def csr(self) -> tuple[np.ndarray, np.ndarray]:
        """
        Return the rows as the two arrays `(ptr, flat)`, without making the tuples.
        """
        if self._list is not None and len(self._csr[0]) != len(self._list) + 1:
            self._csr = csr(self._list, self._csr[1].dtype)

        return self._csr

    def _rows(self) -> list[tuple]:
        if self._list is None:
            ptr, flat = self._csr
            lens = np.diff(ptr)
            out = np.empty(len(lens), dtype=object)
            for w in np.unique(lens).tolist():
                at = np.flatnonzero(lens == w)
                cols = flat[ptr[at, None] + np.arange(w)].T.tolist()
                out[at] = np.fromiter(zip(*cols) if w else repeat((), len(at)), dtype=object, count=len(at))
            self._list = out.tolist()

        return self._list

    def __len__(self) -> int:
        return len(self._csr[0]) - 1 if self._list is None else len(self._list)

    def __getitem__(self, i):
        return self._rows()[i]

    def __iter__(self):
        return iter(self._rows())

    def __eq__(self, other) -> bool:
        return self._rows() == (other._rows() if isinstance(other, Tuples) else other)

    __hash__ = None

    def __add__(self, other) -> list:
        return self._rows() + list(other)

    def __iadd__(self, other) -> Self:
        self._rows().extend(other)

        return self

    def append(self, row: tuple) -> None:
        """
        Add one row at the end, as `list.append` does.
        """
        self._rows().append(row)

    def extend(self, rows) -> None:
        """
        Add these rows at the end, as `list.extend` does.
        """
        self._rows().extend(rows)

    def __repr__(self) -> str:
        return repr(self._rows())


def csr(rows, dtype=np.int64) -> tuple[np.ndarray, np.ndarray]:
    """
    Pack a list of tuples into two flat arrays `(ptr, flat)`: row `i` is `flat[ptr[i]:ptr[i + 1]]`.

    **Parameters**

    - `rows` (list of tuples, or `Tuples`): the rows. A `Tuples` hands over its arrays as they are.
    - `dtype` (numpy dtype, default `np.int64`): the type of `flat`. `ptr` is always int64.

    **Returns**

    `tuple[numpy.ndarray, numpy.ndarray]`: `(ptr, flat)`.

    **Example**

    ```python run
    from qliff.circuit import csr

    ptr, flat = csr([(5, 6), (7,), ()])
    print(ptr, flat)
    ```
    """
    if isinstance(rows, Tuples):
        return rows.csr()

    ptr = np.zeros(len(rows) + 1, dtype=np.int64)
    np.cumsum(np.fromiter(map(len, rows), np.int64, len(rows)), out=ptr[1:])

    return ptr, np.fromiter(chain.from_iterable(rows), dtype, int(ptr[-1]))


class Circuit:
    """
    A list of instructions (gates, noise channels, measurements), with detectors and observables over the records.
    Each call that adds something returns the circuit, and each gate, measurement and noise channel has a method of
    its own name:

    - Gates take qubits, and `when=` for a record that conditions the gate (-1 for the last record): `H`, `S`,
      `S_DAG`, `X`, `Y`, `Z`, `SX`, `SX_DAG`, `T`, `T_DAG`, `CX`, `CNOT`, `CZ`, `SWAP`.
    - Measurements and resets take qubits: `M`, `MX`, `MY`, `MZ`, `MR`, `R`.
    - Noise channels take `(targets, arg)`: `X_ERROR`, `Y_ERROR`, `Z_ERROR`, `DEPOLARIZE1`, `DEPOLARIZE2`,
      `PAULI_CHANNEL_1`, `PAULI_CHANNEL_2`, `RX`, `RY`, `RZ`, `AMPLITUDE_DAMP` (see `append`).

    **Parameters**

    - `num_qubits` (int, default 0): the qubits to start with. A target past the last qubit adds qubits up to it.

    **Example**

    ```python run
    from qliff import Circuit

    c = Circuit(2).H(0).CX(0, 1).X_ERROR(1, 0.1).M(0, 1)
    c.detector(-1, -2)
    print(c, c.sample(1000, seed=1).detectors.mean())
    ```
    """

    def __init__(self, num_qubits: int = 0):
        self._shared: dict = {}
        self.num_qubits = int(num_qubits)
        self.num_measurements = 0
        self.instructions: list[Instruction] = []
        """
        Every instruction as a `(name, targets, arg)` tuple, in order.
        """
        self.detectors: list[Targets] = []
        """
        Each detector's records, as indices from 0.
        """
        self.detector_coords: list[tuple[float, float, float]] = []
        """
        Each detector's `(x, y, t)`, when the code that built the circuit gives them, else empty.
        """
        self.observables: list[tuple[int, Targets]] = []
        """
        One `(index, records)` tuple per `observable` call, with records as indices from 0.
        """
        self.noises: tuple[Noise, ...] = ()
        """
        The noise attached with `noise(x)`, in order.
        """
        self.delays: dict[int, float] = {}
        """
        Each delayed gate's start after its layer starts, in seconds, by instruction row (see `delay`).
        """
        self._channels: dict[int, tuple[object, Channel]] = {}
        self._programs: dict = {}
        self._dem = None
        self._initial = None

    # shared, so appending through a noisy copy keeps the original's counts right
    @property
    def num_qubits(self) -> int:
        """
        The qubit count. It grows to cover every target, and noisy copies share it.
        """
        return self._shared["num_qubits"]

    @num_qubits.setter
    def num_qubits(self, n: int) -> None:
        self._shared["num_qubits"] = n

    @property
    def num_measurements(self) -> int:
        """
        The records so far: one per qubit that `M`, `MR`, `MX`, `MY` or `MZ` reads.
        """
        return self._shared["num_measurements"]

    @num_measurements.setter
    def num_measurements(self, n: int) -> None:
        self._shared["num_measurements"] = n

    def append(
        self,
        name: str,
        targets: int | Iterable[int] = (),
        arg: object = None,
    ) -> Self:
        """
        Add one instruction by name: a gate, a measurement, a noise channel or `"TICK"`. `T` and `T_DAG` become `RZ`
        turns by pi/4 and -pi/4, and a one-qubit channel on several targets puts one channel on each.

        **Parameters**

        - `name` (str): the instruction, in any case, as `"CX"` or `"x_error"`.
        - `targets` (int or iterable of int, default ()): the qubits. A two-qubit gate takes them in pairs.
        - `arg` (default None): for a gate, None or the record (an index from 0) that conditions it. For a
          channel, its parameter: a probability for `X_ERROR` and `DEPOLARIZE1`, an angle in radians for `RX`,
          or a `Channel`. For `"TICK"`, a duration in seconds or None.

        **Returns**

        `Circuit`: this circuit.

        **Raises**

        - `ValueError`: an unknown name, a two-qubit gate with an odd number of targets or one qubit twice, a
          conditioned measurement, reset or `T`, a record that is not an earlier one, or the wrong number of
          targets for a channel.

        **Example**

        ```python run
        from qliff import Circuit

        c = Circuit().append("H", 0).append("CX", [0, 1]).append("DEPOLARIZE1", [0, 1], 0.01)
        print(c, c.instructions[:2])
        ```
        """
        self._packed()
        name = name.upper()
        if name == "TICK":
            return self.tick(arg)

        targets = tuple(map(int, targets)) if hasattr(targets, "__iter__") else (int(targets),)
        if targets:
            top = max(targets) + 1
            if top > self.num_qubits:
                self.num_qubits = top

        if name in _TURNS:
            if arg is not None:
                Check.fail(
                    f"{name}(when=...)",
                    f"be None, as a conditioned {name} is not a mix of Cliffords",
                    arg,
                    "Drop when=.",
                )

            # every T takes the shot path, even where its Pauli twirl is exact
            return self.append("RZ", targets, _TURNS[name])

        if name in COMPOSITE_GATES:
            prims = COMPOSITE_GATES[name]
            if arg is not None:
                if "M" in prims:
                    Check.fail(
                        f"{name}(when=...)", "be None, as a measurement cannot be conditioned", arg, "Drop when=."
                    )
                self._when(arg)
            self.instructions += [(prim, (q,), arg) for q in targets for prim in prims]
            self.num_measurements += prims.count("M") * len(targets)

            return self

        if name in CLIFFORD_OPS:
            if name in GATES_2:
                Check.pairs(targets, name)
            if arg is not None:
                if name in MEAS:
                    Check.fail(
                        f"{name}(when=...)",
                        "be None, as a measurement or reset cannot be conditioned",
                        arg,
                        "Drop when=.",
                    )
                self._when(arg)
            if name in ("M", "MR"):
                self.num_measurements += len(targets)
            self.instructions.append((name, targets, arg))

            return self

        channel = make_channel(name, arg)
        # as a noise location, the noiseless reference would skip a Clifford-angle rotation
        gates = getattr(channel, "clifford", None)
        if gates is not None:
            for q in targets:
                for gate in gates:
                    self.append(gate, q)

            return self

        if channel.arity == 1 and len(targets) > 1:
            for q in targets:
                self._channels[len(self.instructions)] = (arg, channel)
                self.instructions.append((name, (q,), arg))

            return self

        Check.count(targets, channel.arity, f"{name} targets", f"Pass {channel.arity} qubits to {name}.")
        self._channels[len(self.instructions)] = (arg, channel)
        self.instructions.append((name, targets, arg))

        return self

    def delay(self, seconds: float) -> Self:
        """
        Start the last gate `seconds` after its layer starts, as a pulse inside a wait (a decoupling echo).

        The layer lasts at least until that gate ends.

        **Parameters**

        - `seconds` (float, seconds): the wait from the layer's start to the gate's start.

        **Returns**

        `Circuit`: this circuit.

        **Raises**

        - `ValueError`: the last instruction is not a gate, or `seconds` is below 0.

        **Example**

        ```python run
        from qliff import Circuit

        c = Circuit(1).tick(1e-6).X(0).delay(4e-7).tick()
        print(c.delays)
        ```
        """
        if not self.instructions or self.instructions[-1][0] not in GATE_OPCODE:
            Check.fail(
                "circuit.delay(seconds)",
                "follow a gate",
                self.instructions[-1][0] if self.instructions else None,
                "Add a gate first, as circuit.X(0).delay(1e-7).",
            )
        self.__dict__.setdefault("delays", {})[len(self.instructions) - 1] = Check.at_least(seconds, "seconds", 0.0)

        return self

    def _when(self, arg: object) -> None:
        if type(arg) is not int or not 0 <= arg < self.num_measurements:
            Check.fail(
                "arg",
                (
                    f"be an earlier record, from 0 to {self.num_measurements - 1}"
                    if self.num_measurements
                    else "name an earlier measurement"
                ),
                arg,
                (
                    f"Pass arg={self.num_measurements - 1} for the last record."
                    if self.num_measurements
                    else "Measure first, as circuit.M(0)."
                ),
            )

    def tick(self, duration: float | None = None) -> Self:
        """
        Add a layer boundary for every qubit, and a wait of `duration` seconds when given.

        A tick is also a mark at which `Shots.truth` keeps the Pauli frame.

        **Parameters**

        - `duration` (float, seconds, or None, default None): the wait. None adds no wait.

        **Returns**

        `Circuit`: this circuit.

        **Raises**

        - `ValueError`: `duration` is below 0.

        **Example**

        ```python run
        from qliff import Circuit

        c = Circuit(2).H(0).tick().CX(0, 1).tick(1e-6).M(0, 1)
        print(c.instructions)
        ```
        """
        if duration is not None:
            duration = Check.at_least(duration, "duration", 0.0)
        self.instructions.append(("TICK", (), duration))

        return self

    def _packed(self) -> array.array | None:
        """
        Every instruction's targets in one uint32 array, packed as they are appended so the compiler need not walk
        millions of ints. None after a target that is no qubit.
        """
        p = self._shared.get("packed")
        if p is None or p[0] is not self.instructions or p[1] > len(self.instructions):
            p = self._shared["packed"] = [self.instructions, 0, array.array("I")]
        if p[2] is not None and p[1] < len(self.instructions):
            try:
                for i in range(p[1], len(self.instructions)):
                    p[2].extend(self.instructions[i][1])
            except (OverflowError, TypeError):
                p[2] = None
            p[1] = len(self.instructions)

        return p[2]

    def noise(self, x, *targets: int) -> Self:
        """
        Return a copy of this circuit with noise `x` attached, placed by its own rules when the circuit compiles. The
        copy shares the instructions with this circuit, so an instruction added to one shows in both.

        **Parameters**

        - `x` (`Noise`, a noise piece, or a device): the noise. Aim a piece at some qubits with `piece.on(...)`.

        **Returns**

        `Circuit`: the noisy copy.

        **Raises**

        - `ValueError`: `x` is none of these, or a piece comes with targets.

        **Example**

        ```python run
        from qliff import Circuit
        from qliff.noise import Depolarize

        c = Circuit(2).H(0).CX(0, 1).M(0, 1)
        noisy = c.noise(Depolarize(0.01))
        print(c.noisy, noisy.noisy, noisy.sample(1000, seed=1).counts())
        ```
        """
        if not isinstance(x, (Noise, Piece)):
            Check.fail(
                "circuit.noise(x)",
                "be a Noise, a piece or a device",
                x,
                "Pass a piece, as circuit.noise(Depolarize(0.01)), or add a channel with circuit.channel(channel, *targets).",
            )
        if targets:
            Check.fail(
                "circuit.noise(piece, *targets)",
                "take no targets",
                targets,
                f"Use circuit.noise({x!r}.on({', '.join(map(str, targets))})).",
            )

        out = copy.copy(self)
        out.noises = self.noises + (x if isinstance(x, Noise) else Noise(x),)
        out._programs, out._dem = {}, None

        return out

    def channel(self, channel: Channel, *targets: int) -> Self:
        """
        Add one channel on `targets` here, in place.

        **Parameters**

        - `channel` (`Channel`): the channel, an object from `qliff.noise.channel`, such as `PauliChannel({"X": 0.1})`.
        - `targets` (int): the qubits it acts on.

        **Returns**

        `Circuit`: this circuit.

        **Raises**

        - `ValueError`: `channel` is not a `Channel`, or it gets the wrong number of targets.

        **Example**

        ```python run
        from qliff import Circuit
        from qliff.noise.channel import PauliChannel

        c = Circuit(1).H(0).channel(PauliChannel({"Z": 0.1}), 0).H(0).M(0)
        print(c.sample(1000, seed=1).counts())
        ```
        """
        if not isinstance(channel, Channel):
            Check.fail(
                "circuit.channel(channel)",
                "be a Channel",
                channel,
                "Pass a channel from qliff.noise.channel, as PauliChannel({'X': 0.1}), or attach noise with circuit.noise(x).",
            )

        return self.append(type(channel).__name__, targets, channel)

    def bare(self) -> Self:
        """
        Return a copy of this circuit with no noise attached. Channel instructions stay.

        **Returns**

        `Circuit`: the copy. It shares the instructions with this circuit.
        """
        out = copy.copy(self)
        out.noises, out._programs, out._dem = (), {}, None

        return out

    def initial(self, states, shares=None) -> Self:
        """
        Return a copy of this circuit whose shots begin from several bitstrings, each made by an `X` on each qubit at 1
        before the first instruction. The detectors and observables mean the same for every bitstring, and `dem` is
        the map from 0s.

        **Parameters**

        - `states` (array (k, num_qubits) of 0 and 1): the bitstrings, one row each.
        - `shares` (array of k numbers above 0, or None, default None): each bitstring's share of the shots, as
          counts or fractions. None gives each bitstring the same share.

        **Returns**

        `Circuit`: the copy. It shares the instructions with this circuit.

        **Raises**

        - `ValueError`: `states` has not one column per qubit or holds a value other than 0 and 1, or `shares`
          has not one positive entry per bitstring.

        **Example**

        ```python run
        from qliff import Circuit

        c = Circuit(2).CX(0, 1).M(0, 1).initial([[0, 0], [1, 0]], [3, 1])
        shots = c.sample(8, seed=1)
        print(shots.initial.tolist(), shots.records.tolist()[-1])
        ```
        """
        states = np.atleast_2d(np.asarray(states))
        if states.ndim != 2 or states.shape[1] != self.num_qubits or not np.isin(states, (0, 1)).all():
            Check.fail("states", f"be rows of {self.num_qubits} bits, one per qubit", states.shape,
                       f"Pass one row of 0 and 1 per bitstring, {self.num_qubits} entries each.")  # fmt: skip
        shares = np.ones(len(states)) if shares is None else np.asarray(shares, dtype=np.float64)
        if shares.shape != (len(states),) or not (shares > 0).all():
            Check.fail("shares", f"be {len(states)} numbers above 0, one per bitstring", shares,
                       "Pass the shots of each bitstring, as shares=[5000, 5000].")  # fmt: skip
        out = copy.copy(self)
        out._initial, out._programs, out._dem = (states.astype(np.uint8), shares / shares.sum()), {}, None

        return out

    @property
    def twirled(self) -> bool:
        """
        True when some noise here is a Pauli twirl of what it was, from `noise.twirl()`.
        """
        return any(n.twirled for n in self.noises)

    @property
    def noisy(self) -> bool:
        """
        True when noise is attached or a channel instruction is present.
        """
        return bool(self.noises or self._channels)

    def _resolve(self, recs: tuple) -> Targets:
        m = self.num_measurements
        flat = _flat(recs)
        if flat and not (-m <= min(flat) and max(flat) < m):
            Check.fail(
                "record",
                f"be from {-m} to {m - 1}" if m else "name an earlier measurement",
                next(r for r in flat if not -m <= r < m),
                "Pass -1 for the last record." if m else "Measure first, as circuit.M(0).",
            )

        return tuple(map(m.__rmod__, flat))

    def detector(self, *recs: int) -> Self:
        """
        Declare a detector: records whose parity is fixed when there is no noise.

        **Parameters**

        - `recs` (int): the records, as indices from 0 or counted back from the last record (-1), as in stim.

        **Returns**

        `Circuit`: this circuit.

        **Raises**

        - `ValueError`: a record that is not made yet.

        **Example**

        ```python run
        from qliff import Circuit

        c = Circuit(2).H(0).CX(0, 1).M(0, 1).detector(-1, -2)
        print(c.detectors)
        ```
        """
        self.detectors.append(self._resolve(recs))

        return self

    def observable(self, index: int, *recs: int) -> Self:
        """
        Add records to observable `index`. Two calls with one index give the XOR of their records.

        **Parameters**

        - `index` (int): the observable, from 0.
        - `recs` (int): the records, as indices from 0 or counted back from the last record (-1).

        **Returns**

        `Circuit`: this circuit.

        **Raises**

        - `ValueError`: `index` is not a whole number of 0 or more, or a record is not made yet.

        **Example**

        ```python run
        from qliff import Circuit

        c = Circuit(1).X_ERROR(0, 0.2).M(0).observable(0, -1)
        print(c.observables, c.sample(1000, seed=1).observables.mean())
        ```
        """
        i = int(index)
        if i != index or i < 0:
            Check.fail(
                "observable(index)", "be a whole number, 0 or more", index, "Pass index=0 for the first observable."
            )
        self.observables.append((i, self._resolve(recs)))

        return self

    def noise_locations(self) -> Iterator[tuple[int, str, Targets, Channel]]:
        """
        Yield `(row, name, targets, channel)` for each channel instruction, in order, with `row` the index in
        `instructions`. Attached noise is not listed, since it is placed at compile time.

        **Returns**

        iterator of `(int, str, tuple of int, Channel)`.

        **Example**

        ```python run
        from qliff import Circuit

        c = Circuit(1).X_ERROR(0, 0.1).H(0).AMPLITUDE_DAMP(0, 0.2)
        print([(row, name, targets) for row, name, targets, _ in c.noise_locations()])
        ```
        """
        for i, (name, targets, arg) in enumerate(self.instructions):
            if name in CLIFFORD_OPS or name == "TICK":
                continue

            cached = self._channels.get(i)
            if cached is None or cached[0] is not arg:
                cached = self._channels[i] = (arg, make_channel(name, arg))

            yield i, name, targets, cached[1]

    def nonpauli(self) -> str | None:
        """
        Return the name of the first channel instruction that is not Pauli noise, or None when there is none.

        Attached noise is not looked at.

        **Returns**

        `str` or None.

        **Example**

        ```python run
        from qliff import Circuit

        print(Circuit(1).X_ERROR(0, 0.1).AMPLITUDE_DAMP(0, 0.2).nonpauli())
        ```
        """
        for _i, name, _targets, channel in self.noise_locations():
            if not channel.is_pauli:
                return name

        return None

    def program(self, num_qubits: int | None = None):
        """
        Compile this circuit, with every attached noise placed, into the core's `Program`.

        The result is kept until an instruction, a detector or an observable is added.

        **Parameters**

        - `num_qubits` (int or None, default None): compile as part of a longer run on this many qubits. None
          uses the circuit's own `num_qubits`.

        **Returns**

        `qliff._core.Program`: what the samplers and `dem()` read.

        **Raises**

        - `ValueError`: `num_qubits` is below the circuit's, or a noise piece cannot be placed on this circuit.
        """
        key = (
            len(self.instructions),
            len(self.detectors),
            len(self.observables),
            self.num_qubits,
            self.noises,
            len(getattr(self, "delays", ())),
        )
        hit = self._programs.get(num_qubits)
        if hit is None or hit[0] != key:
            from ._lower import lower

            hit = self._programs[num_qubits] = (key, lower(self, num_qubits))

        return hit[1]

    @property
    def sites(self) -> list:
        """
        The noise sites of the compiled circuit (reading them compiles it): `sites[i]` is `(piece, row, qubits)`.
        `piece` is None for a channel instruction, and `row` is the instruction the site sits by (None at the end).
        """
        self.program()

        return self._sites

    @sites.setter
    def sites(self, value) -> None:
        self._sites = value

    @property
    def structure_key(self) -> str:
        """
        A key that is equal for two circuits whose programs differ in their rates only.
        """
        return self.sites.key

    def sample(
        self,
        shots: int,
        *,
        seed: int | None = None,
        truth: bool = False,
        records: bool | None = None,
        device: str | None = None,
    ):
        """
        Sample `shots` runs of this circuit with its noise.

        **Parameters**

        - `shots` (int): the number of shots, 0 or more.
        - `seed` (int or None, default None): the seed. None draws a fresh one.
        - `truth` (bool, default False): also keep what fired in each shot, as `Shots.truth`.
        - `records` (bool or None, default None): keep the measurement records. None keeps them when the Pauli
          frame sampler can make them, True always (on the per-shot sampler if it must), False never.
        - `device` (str or None, default None): `"auto"` runs on the GPU where that is faster for this program
          and shot count, `"cpu"` never, and `"gpu"` whenever there is one. None reads `QLIFF_GPU` (auto
          when it is not set).

        **Returns**

        `Shots`: the detectors, observables and records of each shot.

        **Raises**

        - `ValueError`: `shots` is not a whole number of 0 or more, or `records` or `device` is not one of the
          values above.

        **Example**

        ```python run
        from qliff import Circuit
        from qliff.noise import Depolarize

        c = Circuit(2).H(0).CX(0, 1).M(0, 1)
        print(c.noise(Depolarize(0.01)).sample(1000, seed=1).counts())
        ```
        """
        from ._sample import sample

        return sample(self, shots, seed, truth, records, device)

    def expect(
        self,
        pauli,
        on=None,
        *,
        shots: int = 10_000,
        seed: int | None = None,
        stratify: bool | None = None,
        error: bool = False,
    ) -> float:
        """
        Estimate the expectation value of `pauli` on the final state, unbiased under any noise.

        **Parameters**

        - `pauli` (`PauliString` or str): the Pauli, as `"ZZ"` or `"-XY"`.
        - `on` (int or list of int, or None, default None): the qubits its letters sit on. None means 0, 1, and so on.
        - `shots` (int, default 10000): the shots to average over.
        - `seed` (int or None, default None): the seed. None draws a fresh one.
        - `stratify` (bool or None, default None): stratify by fault count. None does so only when the noise is
          not Pauli.
        - `error` (bool, default False): return the standard error too.

        **Returns**

        `float`, or `(float, float)` with `error=True`: the value, and its standard error.

        **Raises**

        - `ValueError`: `on` has a wrong length, names a qubit twice or a qubit the circuit lacks, or `shots` is
          below 1.

        **Example**

        ```python run
        from qliff import Circuit
        from qliff.noise import Depolarize

        c = Circuit(2).H(0).CX(0, 1)
        print(c.expect("ZZ"), c.noise(Depolarize(0.01)).expect("ZZ", shots=1000, seed=1))
        ```
        """
        from .expect import expect

        return expect(self, pauli, on, shots=shots, seed=seed, stratify=stratify, error=error)

    def dem(self):
        """
        Return the detector error model of the noise on this circuit. The model is kept until the circuit changes.

        **Returns**

        `Dem`: one mechanism per set of detectors and observables a fault flips, with its chance.

        **Raises**

        - `Unsupported`: the noise holds a coherent rotation, which has no such model.

        **Example**

        ```python run
        from qliff import Circuit
        from qliff.noise import Depolarize

        c = Circuit(2).H(0).CX(0, 1).M(0, 1).detector(-1, -2)
        print(c.noise(Depolarize(0.01)).dem())
        ```
        """
        from .dem import Dem

        program = self.program()
        if self._dem is None or self._dem[0] is not program:
            self._dem = (program, Dem.of(self))

        return self._dem[1]

    def run(self, seed: int | None = None) -> Simulator:
        """
        Run this circuit once with no noise and return its final state.

        **Parameters**

        - `seed` (int or None, default None): the seed for random measurement outcomes. None draws a fresh one.

        **Returns**

        `Simulator`: the final state, with the measurement record in `record`.

        **Raises**

        - `ValueError`: noise is attached or a channel instruction is present.

        **Example**

        ```python run
        from qliff import Circuit

        sim = Circuit(2).H(0).CX(0, 1).M(0, 1).run(seed=1)
        print(sim.record, sim.canon())
        ```
        """
        if self.noisy:
            bad = self.noises[0] if self.noises else next(self.noise_locations())[1]
            Check.fail(
                "circuit.run()", "get a circuit with no noise", bad, "Use circuit.sample(shots) for a noisy circuit."
            )

        return self._run(seed)

    def _run(self, seed: int | None) -> Simulator:
        hit = self._shared.get("run")
        if hit is None or hit[0] != len(self.instructions):
            hit = self._shared["run"] = (len(self.instructions), self._run_ops())
        sim = Simulator(self.num_qubits, seed)
        sim._t.run_ops(hit[1])

        return sim

    def _run_ops(self) -> bytes:
        # [kind | code << 8, a, b, 1 + the record a gate waits on, or 0] per gate and measurement
        a, b, words, conds, counts = [], [], [], [], []
        for name, targets, arg in self.instructions:
            word = _RUN_WORD.get(name)
            if word is None:
                continue
            k = len(a)
            if name in GATES_2:
                a += targets[::2]
                b += targets[1::2]
            else:
                a += targets
                b += [NONE] * len(targets)
            words.append(word)
            conds.append(0 if arg is None else arg + 1)
            counts.append(len(a) - k)
        ops = np.empty((len(a), 4), dtype=np.uint32)
        ops[:, 0] = np.repeat(np.array(words, dtype=np.uint32), intp(counts))
        ops[:, 1], ops[:, 2] = a, b
        ops[:, 3] = np.repeat(np.array(conds, dtype=np.uint32), intp(counts))

        return to_bytes(ops, "<u4")

    def __getstate__(self) -> dict:
        return {**self.__dict__, "_programs": {}, "_dem": None}

    def __len__(self) -> int:
        return len(self.instructions)

    def __iter__(self) -> Iterator[Instruction]:
        return iter(self.instructions)

    def __repr__(self) -> str:
        noise = f", {len(self.noises)} noise" if self.noises else ""

        return f"Circuit({self.num_qubits} qubits, {len(self.instructions)} ops{noise}{', twirled' * self.twirled})"


# plain closures: a partialmethod builds a partial on every call, half the cost of c.H(q)
def _gate(name: str):
    def gate(self, *targets: int, when: int | None = None) -> Circuit:
        if when is not None:
            when = self._resolve((when,))[0]

        return self.append(name, _flat(targets), when)

    return gate


def _channel(name: str):
    def channel(self, targets: int | Iterable[int] = (), arg: object = None) -> Circuit:
        return self.append(name, targets, arg)

    return channel


for _name in CLIFFORD_OPS | COMPOSITE_GATES.keys() | _TURNS.keys():
    setattr(Circuit, _name, _gate(_name))
for _name in CHANNEL_META:
    setattr(Circuit, _name, _channel(_name))
