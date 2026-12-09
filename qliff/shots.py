"""
Shots: what a circuit did, shot by shot. `Circuit.sample` makes them from a simulation, and `Shots(circuit, records)`
from a machine's records.

**Example**

```python run
from qliff import Circuit
from qliff.noise import Depolarize

c = Circuit(2).H(0).CX(0, 1).M(0, 1)
shots = c.noise(Depolarize(0.01)).sample(1000, seed=1)
print(shots.counts())
```
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from . import _abi
from ._util import Check, intp, see
from .both import Both
from .errors import NoPrior, Unsupported


@dataclass
class Truth:
    """
    What really happened in each shot: the faults it fired, its Pauli frame, its leaks. Sample with
    `Circuit.sample(shots, truth=True)` and read `shots.truth`.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.noise import Depolarize

    c = Circuit(2).H(0).CX(0, 1).M(0, 1).noise(Depolarize(0.1))
    truth = c.sample(100, seed=1, truth=True).truth
    print(len(truth.faults), truth.of(8).tolist())
    ```
    """

    fault_ptr: np.ndarray
    """
    int64 array of shots + 1 entries: shot s fired the rows `faults[fault_ptr[s]:fault_ptr[s + 1]]`.
    """
    faults: np.ndarray
    """
    uint32 array (faults, 2): one (site, branch) row per fired fault, in circuit order, where `site` indexes
    `circuit.sites` and `branch` counts the channel's non-identity branches from 0.
    """
    fx: np.ndarray
    """
    uint8 array (shots, marks, ceil(qubits / 8)) of packed bits: the X part of the Pauli frame on every qubit at every
    mark (a `Circuit.tick()`). `qliff.truth.frames` unpacks it.
    """
    fz: np.ndarray
    """
    uint8 array (shots, marks, ceil(qubits / 8)) of packed bits: the Z part of the Pauli frame, as `fx`.
    """
    leaks: np.ndarray
    """
    int64 array (leaks, 4): one (shot, qubit, op where it leaked, op where it returned or -1) row per leak.
    """
    states: np.ndarray
    """
    uint8 array (shots, marks, chains): the hidden state of every correlated-noise chain at every mark.
    """
    lost: np.ndarray
    """
    uint32 array of the shots whose frame is not the whole story: a leak, a reset branch or
    a signed branch fired in them. On the per-shot path, also a `when=` gate after a fault or a record flip.
    """
    flips: np.ndarray = field(default_factory=lambda: np.zeros((0, 2), np.uint32))
    """
    uint32 array (flips, 2): one (shot, record) row per record flip that fired (`Readout`),
    by shot then record. A record flip is not a noise site, so it is not in `faults`.
    """

    @classmethod
    def _from_raw(cls, raw: dict, shots: int, marks: int, qubits: int, chains: int):
        w = _abi.width(qubits)
        leaks = _abi.from_bytes(raw["leaks"], np.uint64, (-1, 4)).astype(np.int64)

        return cls(
            _abi.from_bytes(raw["fault_ptr"], np.uint64).astype(np.int64),
            _abi.from_bytes(raw["faults"], np.uint32, (-1, 2)),
            _abi.from_bytes(raw["fx"], np.uint8, (shots, marks, w)),
            _abi.from_bytes(raw["fz"], np.uint8, (shots, marks, w)),
            leaks,
            _abi.from_bytes(raw["states"], np.uint8, (shots, marks, chains)),
            _abi.from_bytes(raw["lost"], np.uint32),
            _abi.from_bytes(raw.get("flips", b""), np.uint32, (-1, 2)),
        )

    def of(self, shot: int) -> np.ndarray:
        """
        Return the (site, branch) rows of the faults shot `shot` fired, in circuit order.

        **Parameters**

        - `shot` (int): the shot number.

        **Returns**

        `np.ndarray`: uint32, shape (faults, 2).
        """
        return self.faults[self.fault_ptr[shot] : self.fault_ptr[shot + 1]]


class Shots:
    """
    What a circuit did, shot by shot: its records, detectors and observables, each a (shots, n) uint8 array of 0 and
    1. Under noise that is not a mix of Clifford operations, each shot carries a signed weight, and every count is a
    weighted sum.

    **Parameters**

    - `circuit` (Circuit, or a both-bases experiment): the circuit the shots ran. For a
      both-bases experiment, pass `records` and `lost` as {basis: array}, and you get a `Both`.
    - `records` (array (shots, circuit.num_measurements) of 0 and 1, or None, default None):
      the measured bits, one row per shot. None is for qliff's own samplers.
    - `weights` (array of float, or None, default None): one signed weight per shot. None
      means every weight is 1.
    - `truth` (Truth or None, default None): what really happened in each shot, as
      `Circuit.sample(shots, truth=True)` keeps it.
    - `lost` (array of 0 and 1 the shape of `records`, or None, default None): 1 where the
      measurement found no atom, a neutral-atom machine's third outcome. None means no
      record is lost.
    - `initial` (array of int, or None, default None): for a circuit with initial bitstrings
      (`Circuit.initial`), the row each shot began from, with `records` as measured. None
      reads `records` as from 0s.

    **Raises**

    - `ValueError`: `records` has not one column per measurement or holds a value other
      than 0 and 1, `lost` has another shape than `records` or comes without them, or
      `weights` has not one entry per shot.

    **Example**

    ```python run
    from qliff import Circuit, Shots

    c = Circuit(2).H(0).CX(0, 1).M(0, 1)
    shots = Shots(c, [[0, 0], [1, 1], [1, 1]])
    print(len(shots), shots.counts())
    ```
    """

    def __new__(cls, circuit=None, records=None, **kwargs):
        if isinstance(circuit, Both):
            lost, initial = kwargs.pop("lost", None), kwargs.pop("initial", None)

            return Both({
                b: Shots(c, records[b], lost=None if lost is None else lost[b],
                         initial=None if initial is None else initial[b], **kwargs)
                for b, c in circuit.items()
            })  # fmt: skip

        return super().__new__(cls)

    def __init__(self, circuit, records=None, *, weights=None, truth=None, lost=None, initial=None):
        self.circuit = circuit
        """
        The circuit the shots ran (`Circuit`).
        """
        self.truth = truth
        """
        What really happened in each shot (`Truth`), or None when it was not kept.
        """
        self.initial = None
        """
        (shots,) int64 array: the row of `Circuit.initial`'s bitstrings each shot began from, or None when every
        shot began from 0s. `records` read each shot as from 0s, its bitstring's flips taken out.
        """
        self._prior = None
        self._bits = {
            "records": circuit.num_measurements,
            "detectors": len(circuit.detectors),
            "observables": 1 + max((index for index, _recs in circuit.observables), default=-1),
        }
        self._packed: dict = {}
        self._unpacked: dict = {}
        self._weights = None
        if records is not None:
            records = np.asarray(records)
            if records.ndim != 2 or records.shape[1] != self._bits["records"]:
                Check.fail("records", f"have shape (shots, {self._bits['records']})", records.shape,
                           f"Pass one row per shot and one column per measurement ({self._bits['records']}).")  # fmt: skip
            # packed as it came, an outcome of 2 would read 1
            if records.dtype != bool and records.size and (records.max() > 1 or records.min() < 0):
                Check.fail("records", "be 0 or 1", records.max().item() if records.max() > 1 else records.min().item(),
                           "Pass lost atoms (outcome 2) in lost=, as in Shots(circuit, r == 1, lost=r == 2).")  # fmt: skip
            states = getattr(circuit, "_initial", None)
            if initial is not None and states is None:
                Check.fail("initial", "go with a circuit that has initial bitstrings", initial.__class__.__name__,
                           "Pass circuit.initial(states, shares) as the circuit, or drop initial=.")  # fmt: skip
            if initial is not None:
                initial = np.asarray(initial)
                if initial.shape != (len(records),) or not np.isin(initial, np.arange(len(states[0]))).all():
                    Check.fail("initial", f"hold one row of the {len(states[0])} bitstrings per shot", initial.shape,
                               f"Pass one index from 0 to {len(states[0]) - 1} per shot.")  # fmt: skip
                from ._sample import _variant

                flips = np.stack([_variant(circuit, k)[1] for k in range(len(states[0]))])
                records = records.astype(np.uint8) ^ flips[initial]
                self.initial = initial.astype(np.int64)
            if lost is not None:
                lost = np.asarray(lost)
                if lost.shape != records.shape:
                    Check.fail("lost", f"have the shape of records, {records.shape}", lost.shape,
                               "Pass one entry per record: 1 where the atom was lost.")  # fmt: skip
                lost = lost.astype(bool)
                if lost.any():
                    records = records.astype(bool) & ~lost
                    self._packed["lost"] = _abi.pack(lost)
            self._packed["records"] = _abi.pack(records)
            self._set_weights(weights)
        elif lost is not None:
            Check.fail("records", "be given with lost=", None, "Pass Shots(circuit, records, lost=mask).")

    def _set_weights(self, weights) -> None:
        n = len(self)
        if weights is not None and len(weights):
            self._weights = np.asarray(weights, dtype=np.float64)
            Check.count(self._weights, n, "weights", "Pass one weight per shot.")

    @classmethod
    def _from_raw(cls, circuit, raw: dict, shots: int, truth=None) -> Shots:
        self = cls(circuit, truth=truth)
        for name, bits in self._bits.items():
            tab = _abi.table(raw[name], shots, bits)
            if tab is not None:
                self._packed[name] = tab
        gone = _abi.table(raw.get("lost", b""), shots, self._bits["records"])
        if gone is not None and gone.any():
            self._packed["lost"] = gone
        self._shots = shots
        self._set_weights(_abi.from_bytes(raw["weights"], np.float64))

        return self

    def __len__(self) -> int:
        if hasattr(self, "_shots"):
            return self._shots

        return len(next(iter(self._packed.values())))

    def packed(self, name: str) -> np.ndarray:
        """
        Return one table packed 8 bits to a byte, the layout the Rust decoders read.

        Bit j of a shot sits at bit j & 7 of byte j >> 3.

        **Parameters**

        - `name` (str): `"records"`, `"detectors"` or `"observables"`.

        **Returns**

        `np.ndarray`: uint8, shape (shots, ceil(n / 8)).

        **Raises**

        - `ValueError`: `name` is not one of the three tables.
        - `Unsupported`: the shots were sampled with `records=False`, and `name` is `"records"`.

        **Example**

        ```python run
        from qliff import Circuit, Shots

        shots = Shots(Circuit(2).M(0, 1), [[1, 0], [1, 1]])
        print(shots.packed("records").tolist())
        ```
        """
        Check.one_of(name, "name", self._bits)
        if name not in self._packed:
            if "records" not in self._packed:
                raise Unsupported(
                    f"shots.packed({name!r}) cannot read {name} from shots sampled with records=False. "
                    "Sample with circuit.sample(shots, records=True) to keep them." + see("sampling#skip-the-records")
                )

            from ._sample import fold

            dets, obs = fold(self.circuit, self._packed["records"])
            self._packed.setdefault("detectors", dets)
            self._packed.setdefault("observables", obs)

        return self._packed[name]

    def _table(self, name: str) -> np.ndarray:
        if name not in self._unpacked:
            self._unpacked[name] = _abi.unpack(self.packed(name), self._bits[name])

        return self._unpacked[name]

    @property
    def records(self) -> np.ndarray:
        """
        (shots, records) uint8 array of 0 and 1: the measured bits, record 0 first. A lost record reads 0.
        """
        return self._table("records")

    @property
    def detectors(self) -> np.ndarray:
        """
        (shots, detectors) uint8 array of 0 and 1: the detection events, against the noiseless run.
        """
        return self._table("detectors")

    @property
    def observables(self) -> np.ndarray:
        """
        (shots, observables) uint8 array of 0 and 1: the observable flips, against the noiseless run.
        """
        return self._table("observables")

    def _lost(self, name: str) -> np.ndarray:
        key = "lost " + name
        if key not in self._unpacked:
            if "lost" not in self._packed:
                self._unpacked[key] = np.zeros((len(self), self._bits[name]), dtype=np.uint8)
            else:
                from ._sample import touched

                gone = _abi.unpack(self._packed["lost"], self._bits["records"])
                self._unpacked[key] = gone if name == "records" else touched(self.circuit, gone, name)

        return self._unpacked[key]

    @property
    def lost(self) -> np.ndarray:
        """
        (shots, records) uint8 array of 0 and 1: 1 where the measurement found no atom.
        That record reads 0 in `records` and is left out of every parity.
        """
        return self._lost("records")

    @property
    def lost_detectors(self) -> np.ndarray:
        """
        (shots, detectors) uint8 array of 0 and 1: 1 where the detector misses a lost record,
        so its bit is the parity of the rest.
        """
        return self._lost("detectors")

    @property
    def lost_observables(self) -> np.ndarray:
        """
        (shots, observables) uint8 array of 0 and 1: 1 where the observable misses a lost record.
        """
        return self._lost("observables")

    def zero_lost(self) -> Shots:
        """
        Return the same shots with the lost mask dropped, so a lost record reads 0 like any other 0. A decoder that
        does not read the masks (`Decoder.reads_lost`) takes these.

        **Returns**

        `Shots`: the same shots and truth, with no lost mask.

        **Example**

        ```python run
        from qliff import Circuit, Shots

        shots = Shots(Circuit(2).M(0, 1), [[1, 0], [0, 1]], lost=[[0, 1], [0, 0]])
        print(shots.counts(), shots.zero_lost().counts())
        ```
        """
        out = self[:]
        out._packed.pop("lost", None)
        out.truth = self.truth

        return out

    @property
    def weights(self) -> np.ndarray:
        """
        (shots,) float64 array: each shot's signed weight, all ones unless the noise is not a mix of Clifford operations.
        """
        return np.ones(len(self)) if self._weights is None else self._weights

    @property
    def weighted(self) -> bool:
        """
        True when the shots carry their own weights, False for the all-ones default (bool).
        """
        return self._weights is not None

    @property
    def dem(self):
        """
        The detector error model a decoder reads (`Dem`): the one given with `with_prior`,
        else the map of the noise attached to the circuit. Raises `NoPrior` when there is neither.
        """
        if self._prior is not None:
            return self._prior

        if not getattr(self.circuit, "noisy", False):
            raise NoPrior(
                "shots.dem cannot be built: the shots' circuit has no noise attached. "
                "Pass prior=dem to the decoder, or build the shots as Shots(circuit.noise(noise), records)."
                + see("decoders#run-a-decoder")
            )

        return self.circuit.dem()

    def with_prior(self, dem) -> Shots:
        """
        Return the same shots, decoded against `dem` from now on.

        **Parameters**

        - `dem` (Dem): the detector error model a decoder reads as its prior.

        **Returns**

        `Shots`: the same shots and truth, with `dem` as their prior.

        **Example**

        ```python run
        from qliff import Shots
        from qliff.codes import surface
        from qliff.noise import Depolarize

        c = surface(3).memory(2, basis="Z")
        shots = Shots(c, [[0] * c.num_measurements] * 4)
        print(shots.with_prior(c.noise(Depolarize(0.01)).dem()).dem)
        ```
        """
        out = self[:]
        out._prior = dem
        out.truth = self.truth

        return out

    def __getitem__(self, pick) -> Shots:
        """
        A subset of the shots: a slice, a mask or indices (`shots[:4096]` is a half).
        """
        if isinstance(pick, str):
            Check.fail(
                "shots[...]",
                "take a slice, a mask or shot numbers",
                pick,
                f"Read a basis from a both-bases result, as result[{pick!r}].",
            )
        if isinstance(pick, (int, np.integer)):
            pick = [pick]

        out = Shots.__new__(Shots)
        out.__dict__.update(self.__dict__)
        out._packed = {k: v[pick] for k, v in self._packed.items()}
        out._unpacked = {}
        out._weights = None if self._weights is None else self._weights[pick]
        out._shots = len(np.arange(len(self))[pick])
        out.initial = None if getattr(self, "initial", None) is None else self.initial[pick]
        out.__dict__.pop("_parts", None)
        # a subset drops the truth: slice its CSR here if a caller needs it
        out.truth = None

        return out

    def _starts(self) -> list:
        if getattr(self, "initial", None) is None:
            return [(None, self)]

        if "_parts" not in self.__dict__:
            from ._sample import _variant

            parts = []
            for k in np.unique(self.initial).tolist():
                v, flips = _variant(self.circuit, k)
                for x in self.circuit.noises:
                    v = v.noise(x)
                g = self[self.initial == k]
                g.circuit, g.initial = v, None
                if "records" in g._packed:
                    g._packed["records"] = g._packed["records"] ^ np.packbits(flips, bitorder="little")
                parts.append((k, g))
            self._parts = parts

        return self._parts

    def counts(self) -> dict[str, float]:
        """
        Count the shots by their records, as {bitstring: weighted number of shots}, record 0 leftmost. A lost record
        is a 2, as the machines that report one write it.

        **Returns**

        `dict[str, float]`: an int count per bitstring, or a sum of weights for weighted shots.

        **Example**

        ```python run
        from qliff import Circuit

        c = Circuit(2).H(0).CX(0, 1).M(0, 1)
        print(c.sample(100, seed=1).counts())
        ```
        """
        table = self.records + 2 * self.lost if "lost" in self._packed else self.records
        rows, inverse = np.unique(table, axis=0, return_inverse=True)
        totals = np.bincount(intp(inverse.reshape(-1)), weights=self.weights, minlength=len(rows))
        if not self.weighted:
            totals = totals.astype(np.int64)

        return {"".join(map(str, row)): total.item() for row, total in zip(rows, totals)}

    def __repr__(self) -> str:
        return f"Shots({len(self)} shots, {self._bits['detectors']} detectors)"
