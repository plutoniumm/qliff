"""
Find the record parities a circuit fixes without noise (`fixed`), put a detector on each (`detect`), and find which
detectors one fault can flip together (`near`). It works on any circuit a stabiliser simulator runs, with no code or
basis.
"""

from __future__ import annotations

import copy
import warnings

import numpy as np

from ..both import Both
from ..dem import noiseless
from ..noise import Depolarize

# extra noiseless runs for when the exact pass refuses: a parity that is not fixed passes with probability 2^-64
RUNS = 64
# the rate is arbitrary: only which detectors each single Pauli fault flips together is read
EVERY = Depolarize(1e-3) + Depolarize(1e-3).at("measure", "reset", "start")


def runs(circuit) -> tuple[list[int], int]:
    """
    Run `circuit` without noise -> (cols, ones). `cols` holds an int per record that XORs to 0 over a set of records
    exactly when their parity is fixed, and `ones` is a bitmask (bit j is record j) of the records that are 1 in one run.
    """
    program = circuit.bare().program()

    return noiseless(program, program.n_records + RUNS)


def fixed(cols) -> list[int]:
    """
    A basis of the record parities every run gives alike, as bitmasks over the records
    (bit j is record j): one per record that the records before it determine, with
    those records. Two circuits that fix the same parities give the same list.
    """
    basis: dict = {}
    out = []
    for j, v in enumerate(cols):
        combo = 1 << j
        while v:
            p = v.bit_length() - 1
            if p not in basis:
                basis[p] = (v, combo)
                break
            v, combo = v ^ basis[p][0], combo ^ basis[p][1]
        else:
            out.append(combo)

    return out


def image(cols, m: int) -> int:
    out = 0
    for j in bits(m):
        out ^= cols[j]

    return out


def bits(m: int) -> list[int]:
    out = []
    while m:
        low = m & -m
        out.append(low.bit_length() - 1)
        m ^= low

    return out


def mask(records) -> int:
    return sum(1 << int(j) for j in records)


def detecting(circuit, masks):
    out = copy.copy(circuit)
    out._shared = dict(num_qubits=circuit.num_qubits, num_measurements=circuit.num_measurements)
    out._programs, out._dem = {}, None
    out.detectors = [tuple(bits(m)) for m in masks]
    out.detector_coords = []

    return out


def detect(circuit):
    """
    Put a detector on every record parity that `circuit` fixes without noise, for a circuit that names no detectors,
    such as a GHZ state or a mirror circuit. A circuit that already has detectors comes back as it is.

    **Parameters**

    - `circuit` (`Circuit`, `Both`, or list of `Circuit`): the circuit to read. A `Both` or a list gives one result for
      each entry.

    **Returns**

    `Circuit` (or `Both`, or list): a copy of `circuit` with a detector for each record that earlier records determine,
    on that record and those earlier records.

    **Example**

    ```python run
    from qliff import Circuit
    from qliff.forensics import detect

    ghz = Circuit(3).H(0).CX(0, 1).CX(1, 2).M(0, 1, 2)
    print(detect(ghz).detectors)
    ```
    """
    if isinstance(circuit, Both):
        return Both({b: detect(c) for b, c in circuit.items()})

    if isinstance(circuit, (list, tuple)):
        return [detect(c) for c in circuit]

    if len(circuit.detectors):
        return circuit

    return detecting(circuit, fixed(runs(circuit)[0]))


def near(circuit):
    """
    (detectors x detectors) sparse matrix of 0 and 1: 1 where some single Pauli fault flips both. Two
    detectors with a 0 share no fault, so under any noise made of independent faults
    they fire independently, whatever its rates.
    """
    from scipy.sparse import csr_array

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        dem = circuit.bare().noise(EVERY).dem()
    h = csr_array(
        (np.ones(len(dem.det), np.int32), dem.det.astype(np.int64), dem.det_ptr.astype(np.int64)),
        shape=(len(dem), dem.num_detectors),
    )
    out = (h.T @ h).tocsr()
    out.data[:] = 1

    return out
