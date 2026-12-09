"""
Helpers the decoder tests share across orders: stim's memories with their observables, the core decoders on raw shots, the code-capacity models bp is tested on, and ldpc's answers on them.
"""

from __future__ import annotations

import os
import warnings
from contextlib import contextmanager

import numpy as np

from qliff import _abi, _core
from qliff._seed import derive
from qliff.dem import Dem
from qliff.noise import Depolarize, Pauli, Readout, Reset

from ._stim import hadamard
from .harness import BASES


def stim_memory(code, basis, d, p, shots, seed, decompose=True):
    """
    stim's surface or repetition memory, d rounds, circuit noise p: (its model as a Dem, detection events, observable flips).
    """
    import stim

    name = f"surface_code:rotated_memory_{basis.lower()}" if code == "surface" else "repetition_code:memory"
    circuit = stim.Circuit.generated(
        name,
        distance=d,
        rounds=d,
        after_clifford_depolarization=p,
        before_round_data_depolarization=p,
        before_measure_flip_probability=p,
        after_reset_flip_probability=p,
    )
    if code == "repetition" and basis == "X":
        circuit = hadamard(circuit)
    dets, obs = circuit.compile_detector_sampler(seed=seed).sample(shots, separate_observables=True)
    dem = Dem.from_text(str(circuit.detector_error_model(decompose_errors=decompose).flattened()))

    return dem, dets.astype(np.uint8), obs.astype(np.uint8)


def graph(dem):
    """
    The graphlike model uf, mwpm and correlated decode.
    """
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")

        return dem.graphlike()


def core(name, g, dets):
    """
    The `_core` decoder `name` on (shots, detectors) of 0/1: its predictions.
    """
    n, k = len(dets), g.num_observables
    pred, _ = getattr(_core, name)(g.core).decode(_abi.pack(dets).tobytes(), n)

    return _abi.unpack(_abi.from_bytes(pred, np.uint8), k) if k else np.zeros((n, 0), np.uint8)


def wrong(predictions, obs):
    """
    Where predictions (more columns allowed: PyMatching pads to one observable) miss the observables.
    """
    return (np.asarray(predictions)[:, : obs.shape[1]] != obs).any(axis=1)


def si1000(p):
    """
    SI1000-like: two-qubit gates p, one-qubit gates and idling p/10, a reset 2p, a read 5p.
    """
    return Depolarize(p / 10, p2=p) + Pauli(x=p / 30, y=p / 30, z=p / 30).idle() + Reset(2 * p) + Readout(5 * p)


CLIP = 1e-12  # the decoders clip priors so; ldpc is handed the same numbers
P = 0.05
SHOTS = 4000
HAMMING = np.array([[1, 0, 1, 0, 1, 0, 1], [0, 1, 1, 0, 0, 1, 1], [0, 0, 0, 1, 1, 1, 1]], np.uint8)


def codes():
    from qliff.codes import bivariate_bicycle, hypergraph_product, surface

    return {
        "surface d=5": surface(5),
        "hypergraph product of Hamming(7)": hypergraph_product(HAMMING),
        "[[72, 12, 6]]": bivariate_bicycle(),
    }


def capacity(code, basis, rng, p=P) -> Dem:
    """
    The code's check matrix as a model: a mechanism per data qubit, the error that flips the basis's
    logicals (Z in "X", X in "Z") at a rate around p; every check a detector, every logical an observable.
    """
    see = "XY" if basis == "X" else "ZY"
    logical = code.logical.X if basis == "X" else code.logical.Z
    rows: dict = {}
    for q in range(code.num_qubits):
        dets = tuple(i for i, check in enumerate(code.checks) if any(c == q and s in see for c, s in check))
        obs = tuple(k for k, op in enumerate(logical) if (op.x if basis == "X" else op.z)[q])
        a, b = rows.get((dets, obs), 0.0), p * rng.uniform(0.5, 1.5)
        rows[(dets, obs)] = a + b - 2 * a * b
    keys = sorted(rows)
    ptr = lambda lists: np.cumsum([0] + [len(x) for x in lists])  # noqa: E731
    flat = lambda lists: np.array([i for x in lists for i in x], np.uint32)  # noqa: E731
    dets, obs = [k[0] for k in keys], [k[1] for k in keys]

    return Dem(
        len(code.checks),
        len(logical),
        [rows[k] for k in keys],
        ptr(dets),
        flat(dets),
        ptr(obs),
        flat(obs),
    )


def mod2(a, b):
    """
    a @ b.T over GF(2), through BLAS.
    """
    return (a.astype(np.float32) @ b.T.astype(np.float32) % 2).astype(np.uint8)


def sample(dem, shots, rng):
    """
    (detectors, observables) of shots drawn from the model itself.
    """
    h, p, o = dem.check_matrix()
    e = (rng.random((shots, len(p))) < p).astype(np.uint8)

    return mod2(e, h), mod2(e, o)


@contextmanager
def gpu(mode):
    """
    QLIFF_GPU = mode inside ("cpu": the CPU path, "gpu": the GPU at any batch).
    """
    old = os.environ.get("QLIFF_GPU")
    os.environ["QLIFF_GPU"] = mode
    try:
        yield
    finally:
        if old is None:
            del os.environ["QLIFF_GPU"]
        else:
            os.environ["QLIFF_GPU"] = old


def corrections(dem, det, **settings):
    """
    qliff's correction of each shot, (shots, mechanisms), at the decoders' own defaults.
    """
    raw = _core.bp_corrections(dem.core, _abi.pack(det).tobytes(), len(det), **settings)

    return _abi.unpack(_abi.from_bytes(raw, np.uint8), len(dem))


def ldpc_corrections(dem, det, osd, max_iter=0, min_sum=False, lsd_order=None):
    """
    ldpc's correction of each shot on the same check matrix and priors, (shots, mechanisms).
    """
    import ldpc
    from scipy.sparse import csr_matrix

    h, p, _ = dem.check_matrix()
    keep = p > 0
    pcm = csr_matrix(h[:, keep])
    kw = dict(
        error_channel=np.clip(p[keep], CLIP, 1 - CLIP).tolist(),  # ldpc 2.4.1 refuses an ndarray here
        max_iter=max_iter,
        bp_method="minimum_sum" if min_sum else "product_sum",
    )
    if lsd_order is not None:
        # the method first: ldpc's lsd_method setter puts LSD_0's order 0 over the order given
        dec = ldpc.BpLsdDecoder(pcm, **kw)
        dec.lsd_method, dec.lsd_order = ("lsd_cs" if lsd_order else "lsd_0"), lsd_order
    elif osd:
        dec = ldpc.BpOsdDecoder(pcm, osd_method="osd_cs", osd_order=7, **kw)
    else:
        dec = ldpc.BpDecoder(pcm, ms_scaling_factor=1.0, input_vector_type="syndrome", **kw)
    out = np.zeros((len(det), len(p)), np.uint8)
    for s, row in enumerate(det):
        out[s, keep] = dec.decode(row)

    return out


def capacity_cases(tag, p=P):
    """
    (name, basis, model, detectors, observables) of every code in both bases, shots drawn from the model.
    """
    for name, code in codes().items():
        for basis in BASES:
            rng = np.random.default_rng(derive(15, tag, name, basis))
            dem = capacity(code, basis, rng, p)
            yield name, basis, dem, *sample(dem, SHOTS, rng)
