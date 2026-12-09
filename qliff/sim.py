"""
Sim: shots that keep their state between pieces of a circuit, for a closed loop that reads records and writes the next
piece. `Replay` hands back stored records instead, and anything with `run(circuit, on=None) -> records` can stand in, a
real machine too.

**Example**

```python run
from qliff import Circuit, Sim

sim = Sim(1, 4, seed=1)
print(sim.run(Circuit(1).H(0).M(0)).ravel())
print(sim.run(Circuit(1).M(0)).ravel())
```
"""

from __future__ import annotations

import numpy as np

from . import _abi, _core
from ._seed import derive
from ._util import Check


def _pick(shots: int, on) -> np.ndarray:
    # rows come back in ascending shot order, so indices in any other order are refused, never sorted
    if on is None:
        return np.arange(shots, dtype=np.uint32)

    on = np.asarray(on)
    if on.dtype == bool:
        if on.shape != (shots,):
            Check.fail(
                "on",
                f"be a mask with one entry per shot ({shots})",
                on.shape,
                f"Pass a bool array of shape ({shots},), or shot numbers.",
            )

        return np.flatnonzero(on).astype(np.uint32)

    if on.size == 0:  # an empty list is float64 to numpy

        return np.zeros(0, dtype=np.uint32)

    if on.ndim != 1 or on.dtype.kind not in "iu" or on[0] < 0 or on[-1] >= shots or not (on[1:] > on[:-1]).all():
        Check.fail("on", f"be a mask of {shots} entries, or shot numbers from 0 to {shots - 1}, ascending, each once", on,
                   "Sort the shot numbers and drop repeats with np.unique(on).")  # fmt: skip

    return on.astype(np.uint32)


class Sim:
    """
    Shots of an n-qubit register that keep their state from one `run` to the next.

    Each shot starts in |0...0> and keeps its own tableau, leaked and lost qubits, hidden
    noise states and random stream.

    **Parameters**

    - `num_qubits` (int): the number of qubits.
    - `shots` (int): the number of shots.
    - `seed` (int or None, default None): the seed of the shots' random streams. None draws a fresh seed.

    **Example**

    ```python run
    from qliff import Circuit, Sim

    sim = Sim(2, 3, seed=1)
    print(sim.run(Circuit(2).H(0).CX(0, 1).M(0, 1)).tolist())
    ```
    """

    def __init__(self, num_qubits: int, shots: int, seed: int | None = None):
        self.num_qubits = int(num_qubits)
        """
        The number of qubits (int).
        """
        self.shots = int(shots)
        """
        The number of shots (int).
        """
        self._state = _core.SimState(self.num_qubits, self.shots, derive(seed, "sim"))
        self.lost = np.zeros((0, 0), dtype=np.uint8)
        """
        (shots run, records) uint8 array of 0 and 1 beside the records the last `run` returned: 1 where the measurement
        found no atom (`qliff.noise.Loss`), and that record reads 0.
        """

    def run(self, circuit, on=None) -> np.ndarray:
        """
        Run `circuit`, with the noise attached to it, on every shot or on the shots `on`.

        **Parameters**

        - `circuit` (Circuit): the next piece, on at most `num_qubits` qubits.
        - `on` (array of bool, array of int, or None, default None): the shots to run, when
          shots have parted ways. A bool mask has one entry per shot. Shot numbers come
          ascending, each once. None runs every shot.

        **Returns**

        `np.ndarray`: uint8, shape (shots run, circuit.num_measurements), the records of this
        piece, row i for the i-th shot run.

        **Raises**

        - `ValueError`: `circuit` has more than `num_qubits` qubits, or `on` is neither a mask of
          `shots` entries nor ascending shot numbers below `shots`.

        **Example**

        ```python run
        from qliff import Circuit, Sim

        sim = Sim(1, 4, seed=1)
        print(sim.run(Circuit(1).H(0).M(0)).ravel())
        print(sim.run(Circuit(1).X(0).M(0), on=[0, 2]).ravel())
        ```
        """
        if circuit.num_qubits > self.num_qubits:
            Check.fail("circuit.num_qubits", f"be at most {self.num_qubits}, the qubits of this Sim", circuit.num_qubits,
                       f"Make the Sim with Sim({circuit.num_qubits}, shots).")  # fmt: skip

        program = circuit.program(self.num_qubits)
        idx = _pick(self.shots, on)
        buf, gone = self._state.run_lost(program, _abi.to_bytes(idx, "u4"))
        n = program.n_records
        self.lost = np.zeros((len(idx), n), dtype=np.uint8)
        if not n:

            return np.zeros((len(idx), 0), dtype=np.uint8)

        gone = _abi.table(gone, len(idx), n)
        if gone.any():
            self.lost = _abi.unpack(gone, n)

        return _abi.unpack(_abi.table(buf, len(idx), n), n)


class Replay:
    """
    Stored records handed back piece by piece, in place of a `Sim` or a machine.

    **Parameters**

    - `records` (array (shots, records) of 0 and 1): the records of a real run, in measurement order.

    **Example**

    ```python run
    from qliff import Circuit, Replay

    machine = Replay([[0, 1], [1, 1]])
    print(machine.run(Circuit(1).M(0)).ravel())
    print(machine.run(Circuit(1).M(0), on=[1]).ravel())
    ```
    """

    def __init__(self, records):
        self.records = np.asarray(records, dtype=np.uint8)
        """
        (shots, records) uint8 array: the stored records.
        """
        self.shots = len(self.records)
        """
        The number of shots (int).
        """
        self._pos = np.zeros(self.shots, dtype=np.int64)

    def run(self, circuit, on=None) -> np.ndarray:
        """
        Hand back the next `circuit.num_measurements` records of every shot, or of the shots `on`.

        **Parameters**

        - `circuit` (Circuit): the piece the records belong to. Only its `num_measurements` is read.
        - `on` (array of bool, array of int, or None, default None): the shots, as in `Sim.run`.
          None hands back every shot's records.

        **Returns**

        `np.ndarray`: uint8, shape (shots run, circuit.num_measurements), row i for the i-th shot run.

        **Raises**

        - `ValueError`: a shot has fewer records left than `circuit` measures, or `on` is not
          valid as in `Sim.run`.

        **Example**

        ```python run
        from qliff import Circuit, Replay

        machine = Replay([[0, 1, 1], [1, 1, 0]])
        machine.run(Circuit(1).M(0))
        print(machine.run(Circuit(2).M(0, 1)).tolist())
        ```
        """
        idx = _pick(self.shots, on)
        n = circuit.num_measurements
        left = self.records.shape[1] - int(self._pos[idx].max(initial=0))
        if n > left:
            Check.fail("circuit.num_measurements", f"be at most {left}, the records left in this Replay", n,
                       "Pass a circuit that measures fewer qubits, or give Replay more records.")  # fmt: skip

        cols = self._pos[idx, None] + np.arange(n)
        self._pos[idx] += n

        return self.records[idx[:, None], cols]
