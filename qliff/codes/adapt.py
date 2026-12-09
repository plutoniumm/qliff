"""
Adaptive memories: each round, every shot measures the deformation a rule picks from that shot's own syndromes.
`code.env(noise, rounds=, shots=)` runs the rounds one step at a time for a trainer, `code.adapt(rule, rounds=)` runs
a finished rule, and both decode each shot with the error model of its own path.

**Example**

```python run
from qliff.codes import cdsc
from qliff.decoders import mwpm
from qliff.noise import Pauli

noise = Pauli.biased(0.01, 100, "Z").after("CX", "CZ")
env = cdsc(3).env(noise, rounds=3, shots=1000, seed=1)
seen = env.reset()
for t in range(3):
    seen = env.step("xzzx" if t == 0 else ["xzzx", "zxxz"] * 1000)
print(env.finish(mwpm).mean())
```
"""

from __future__ import annotations

import numpy as np

from .. import _abi
from .._seed import derive
from .._util import Check, intp
from ..both import Both
from ..errors import NoPrior
from ..shots import Shots
from ._memory import CLIFFORDS, _frame, _rounds, images
from .stack import _GATES, _deformed, _op, _shift, _turn

WORDS = ("surface", "xzzx", "zxxz", "xy")
"""The layout words a step takes, as `cdsc`'s `pattern` names them."""

_NAMES = np.array(list(CLIFFORDS))  # a Clifford's number: its place in CLIFFORDS
_IMAGES = list(CLIFFORDS.values())
_AT = {1: 0, 2: 2, 3: 1}  # a corner letter (1 X, 2 Z, 3 Y) -> its place in an images string "XYZ"


def _flips() -> np.ndarray:
    # [a, b, letter]: 1 when the gates that turn a qubit from Clifford a to b (`stack._shift`) negate a's image of letter
    rules = {
        "H": {
            "X": (0, "Z"),
            "Y": (1, "Y"),
            "Z": (0, "X"),
        },
        "S": {
            "X": (0, "Y"),
            "Y": (1, "X"),
            "Z": (0, "Z"),
        },
    }
    out = np.zeros((6, 6, 4), np.uint8)
    for i, a in enumerate(_IMAGES):
        for j, b in enumerate(_IMAGES):
            v = dict(zip(a, b))
            for c, at in _AT.items():
                sign, p = 0, a[at]
                for g in _GATES["".join(v[x] for x in "XYZ")]:
                    s, p = rules[g][p]
                    sign ^= s

                assert p == b[at], f"the gates take Pauli {a[at]} to {p}, not to {b[at]}"
                out[i, j, c] = sign

    return out


_FLIP = _flips()


def _plain(code):
    img = images(code)
    if all(s == "XYZ" for s in img):
        return code

    back = {s: name for name, s in CLIFFORDS.items()}
    out = code.deform({q: back["".join("XYZ"[s.index(p)] for p in "XYZ")] for q, s in enumerate(img)})
    out.name = ""

    return out


class Seen:
    """
    What a rule sees before a round: every shot's detection events and records so far. Rows are shots, X ones first when
    the run holds both bases, and round t's entry j is check j.

    **Example**

    ```python run
    from qliff.codes import cdsc
    from qliff.noise import Pauli

    env = cdsc(3).env(Pauli.biased(0.01, 100, "Z"), rounds=2, shots=4, seed=1, basis="Z")
    seen = env.step("xzzx")
    print(seen.round, seen.detectors.shape, seen.paths.tolist())
    ```
    """

    def __init__(self, detectors, records, paths, basis, layouts):
        self.detectors = detectors
        """uint8 array (shots, rounds so far, checks): 1 where check j's detector fired in round t, 0 where it is no detector (round 0 of a check the preparation leaves random)."""
        self.records = records
        """uint8 array (shots, rounds so far, checks): check j's record in round t."""
        self.paths = paths
        """int32 array (shots, rounds so far): each shot's layout per round, as an index into `layouts`."""
        self.basis = basis
        """str array (shots,): each shot's basis, "X" or "Z"."""
        self.layouts = layouts
        """list of `Code`: the layouts named so far, in the order first named."""

    @property
    def round(self) -> int:
        """
        int: the rounds run so far, the number of the round to pick next.
        """
        return self.detectors.shape[1]

    def __repr__(self) -> str:
        return f"Seen({len(self.paths)} shots, {self.round} rounds)"


class _Models:
    """
    What every run of one code, noise and round count shares: the layouts, the pieces of circuit, the signs a turn
    gives each check and logical, and the slices of the error model, each made once.
    """

    def __init__(self, code, noises: tuple, rounds: int):
        self.base, self.noises, self.rounds = _plain(code), noises, rounds
        self.layouts: list = []
        self._ids: dict = {}
        self._img: list = []
        b = self.base
        if b.detect != [[i] for i in range(len(b._corners[0]))]:
            Check.fail("code.detect", "make every check a detector, as an adaptive memory compares each check round to round", b.detect,
                       "Use a code whose detectors are its checks, as cdsc(5).")  # fmt: skip
        self.n, self.m = b.num_qubits, len(b._corners[0])
        self.pos = b._plan.odds[1]
        count, dq = b._plan.qubits
        self.cut = np.concatenate([[0], np.cumsum(count)]).astype(np.int64)
        self.dq = np.asarray(dq, np.int64)
        lens, qubits, letters = b._corners
        self.corners = (np.repeat(np.arange(self.m), intp(lens)), np.asarray(qubits), np.asarray(letters))
        self._frames: dict = {}
        self._pieces: dict = {}
        self._signs: dict = {}
        self._slices: dict = {}
        self._cores: dict = {}

    def _add(self, code) -> int:
        img = np.array([_IMAGES.index(s) for s in images(code)], np.uint8)
        key = img.tobytes()
        if key not in self._ids:
            self._ids[key] = len(self.layouts)
            self.layouts.append(code)
            self._img.append(img)

        return self._ids[key]

    def ids(self, actions, rows: int) -> np.ndarray:
        """
        Each row's layout number, adding the layouts not seen before.
        """
        if isinstance(actions, dict):
            return np.full(rows, self._add(_deformed(self.base, actions, None)), np.int32)

        a = np.asarray(actions)
        if a.ndim == 0 and a.dtype.kind == "U":
            return np.full(rows, self._word(str(a)), np.int32)

        if a.ndim == 1 and len(a) == rows and a.dtype.kind == "U":
            words, inv = np.unique(a, return_inverse=True)

            return np.array([self._word(w) for w in words.tolist()], np.int32)[inv.reshape(-1)]

        if a.shape == (rows, self.n) and a.dtype.kind == "U":
            sort = np.argsort(_NAMES)
            at = np.minimum(np.searchsorted(_NAMES, a, sorter=sort), len(_NAMES) - 1)
            num = sort[at]
            if (_NAMES[num] != a).any():
                bad = a[_NAMES[num] != a][0]
                Check.one_of(
                    str(bad),
                    "actions Clifford",
                    tuple(CLIFFORDS),
                    "Name each qubit's Clifford as code.deform takes it, as 'H'.",
                )
            rows_, inv = np.unique(num.astype(np.uint8), axis=0, return_inverse=True)
            made = [
                self._add(_deformed(self.base, {q: _NAMES[c] for q, c in enumerate(r.tolist()) if c}, None))
                for r in rows_
            ]

            return np.array(made, np.int32)[inv.reshape(-1)]

        Check.fail("actions", f"be a layout word, a {{qubit: Clifford}} dict, {rows} words, or a ({rows}, {self.n}) array of Clifford names", a.shape,
                   "Pass one word per shot, as ['xzzx'] * shots.")  # fmt: skip

    def _word(self, word: str) -> int:
        Check.one_of(word, "actions word", WORDS, "Pass a layout word, as 'xzzx'.")

        return self._add(_deformed(self.base, word, None))

    def frame(self, basis: str, i: int):
        """
        (letter per data qubit, closed per check, tracked logicals) of layout i in `basis`.
        """
        key = (basis, i)
        if key not in self._frames:
            code = self.layouts[i] if i >= 0 else self.base
            k = len(code._pairs[0])
            tracked = [_op(x, z, b) for x, z, b in zip(*code._pairs, basis * k if len(basis) == 1 else basis)]
            letters, closed = _frame(self.n, code._plan.items, code._plan.on, tracked)
            if i >= 0 and not np.array_equal(closed, self.frame(basis, -1)[1]):
                Check.fail(
                    "layout",
                    "fix the checks the undeformed code fixes",
                    code,
                    "Deform with one-qubit Cliffords on the data only.",
                )
            self._frames[key] = (letters, closed, tracked)

        return self._frames[key]

    def piece(self, basis: str, a: int, b: int):
        """
        The noisy piece after layout a (-1: the start) into layout b (-1: the readout), compiled once.
        """
        from ..circuit import Circuit

        key = (basis if a < 0 or b < 0 else "", a, b)
        if key not in self._pieces:
            c = Circuit(self.n + self.m)
            if b < 0:
                c.tick()
                _turn(c, self.frame(basis, a)[0], undo=True)
                c.append("M", range(self.n))
            else:
                if a < 0:
                    c.append("R", range(self.n + self.m))
                    _turn(c, self.frame(basis, b)[0])
                else:
                    _shift(c, self.layouts[a], self.layouts[b])
                c.instructions += _rounds(self.layouts[b], 1, True)[0]
                c.num_measurements += self.m
            for x in self.noises:
                c = c.noise(x)
            self._pieces[key] = c

        return self._pieces[key]

    def signs(self, basis: str, a: int, b: int) -> tuple:
        """
        (per check, per logical): 1 where turning layout a into b negates it, so its record flips without noise.
        """
        key = (basis, a, b)
        if key not in self._signs:
            row, q, letter = self.corners
            flip = _FLIP[self._img[a][q], self._img[b][q], letter]
            checks = np.bitwise_xor.reduceat(flip, np.flatnonzero(np.r_[True, row[1:] != row[:-1]]))
            logical = []
            for op in self.frame(basis, -1)[2]:
                qs = np.array([q_ for q_, _p in op], np.int64)
                cs = np.array([{"X": 1, "Z": 2, "Y": 3}[p] for _q, p in op], np.int64)
                logical.append(
                    int(np.bitwise_xor.reduce(_FLIP[self._img[a][qs], self._img[b][qs], cs])) if len(qs) else 0
                )
            self._signs[key] = (checks.astype(np.uint8), np.array(logical, np.uint8))

        return self._signs[key]

    def circuit(self, basis: str, path) -> object:
        """
        The memory of one path (a layout number per round), its pieces joined by a tick, with its detectors.
        """
        from ..circuit import Circuit

        path = [int(i) for i in path]
        rounds, n, m, pos = len(path), self.n, self.m, self.pos.tolist()
        closed = np.flatnonzero(self.frame(basis, -1)[1]).tolist()
        c = Circuit(n + m)
        c.instructions += self.piece(basis, -1, path[0]).instructions
        for a, b in zip(path, path[1:]):
            c.tick()
            c.instructions += self.piece(basis, a, b).instructions
        c.instructions += self.piece(basis, path[-1], -1).instructions
        c.num_measurements = rounds * m + n
        for j in closed:
            c.detector(pos[j])
        for t in range(1, rounds):
            for j in range(m):
                c.detector(t * m + pos[j], (t - 1) * m + pos[j])
        data, cut, dq = rounds * m, self.cut.tolist(), self.dq.tolist()
        for j in closed:
            c.detector(data - m + pos[j], *(data + q for q in dq[cut[j] : cut[j + 1]]))
        for i, op in enumerate(self.frame(basis, -1)[2]):
            c.observable(i, *(data + q for q, _p in op))
        for x in self.noises:
            c = c.noise(x)

        return c

    def _round_of(self, basis: str) -> np.ndarray:
        c0, m, rounds = int(self.frame(basis, -1)[1].sum()), self.m, self.rounds
        d = np.arange(2 * c0 + (rounds - 1) * m)

        return np.where(d < c0, 0, np.minimum(1 + (d - c0) // m, rounds))

    def _build(self, basis: str, path) -> None:
        # slice t: the mechanisms whose first detector is in round t, decided by the layouts of rounds t - 1 and t alone
        dem = self.circuit(basis, path).dem()
        split, rnd = dem.graphlike(), self._round_of(basis)
        lens = np.diff(dem.det_ptr.astype(np.int64))
        at = np.minimum(dem.det_ptr[:-1].astype(np.int64), max(len(dem.det) - 1, 0))
        # a mechanism that flips only observables goes with round 0's slice
        first = np.where(lens > 0, rnd[dem.det[at]] if len(dem.det) else 0, 0)
        parent = first[split.origin.astype(np.int64)]
        for key in self._keys(basis, path):
            if key not in self._slices:
                mine, rows = np.flatnonzero(first == key[1]), np.flatnonzero(parent == key[1])
                self._slices[key] = (_rows(dem, mine), (*_rows(split, rows), np.searchsorted(mine, split.origin[rows])))

    def dem(self, basis: str, path):
        """
        The error model of one path, stitched from its slices: its `graphlike()` is the slices' graphlike parts.
        """
        from ..dem import Dem

        keys = self._keys(basis, path)
        if any(k not in self._slices for k in keys):
            self.need(basis, np.asarray(path)[None])
        whole, split = zip(*(self._slices[k] for k in keys))
        nd, nk = len(self._round_of(basis)), len(self.frame(basis, -1)[2])
        out = Dem(*_joined(whole, nd, nk))
        offset = np.cumsum([0] + [len(w[0]) for w in whole[:-1]])
        out._graphlike = Dem(*_joined(split, nd, nk), np.concatenate([s[5] + o for s, o in zip(split, offset)]))

        return out

    def need(self, basis: str, paths: np.ndarray) -> None:
        """
        Make the slices `paths` (one row per path) read and are not cached yet.
        """
        for path in paths.tolist():
            for key in self._keys(basis, path):
                if key not in self._slices:
                    self._build(basis, self._holding(*key[1:]))

    def table(self, basis: str, paths: np.ndarray, graphlike: bool) -> tuple:
        """
        The slices `paths` read, for a decoder that joins them itself (`qliff_glue::decode_paths`): (each slice as a
        `_core.Dem`, each slice's parent count, per path its slices' places in that list).
        """
        from .. import _core

        self.need(basis, paths)
        nd, nk = len(self._round_of(basis)), len(self.frame(basis, -1)[2])
        keys = [k for path in paths.tolist() for k in self._keys(basis, path)]
        uniq = list(dict.fromkeys(keys))
        place = {k: i for i, k in enumerate(uniq)}
        cores = []
        for k in uniq:
            hit = self._cores.get((k, graphlike))
            if hit is None:
                whole, split = self._slices[k]
                rows, origin = (split[:5], split[5]) if graphlike else (whole, np.zeros(0))
                lens = lambda x: np.concatenate([[0], np.cumsum(x)])  # noqa: E731
                arrays = (rows[0], lens(rows[1]), rows[2], lens(rows[3]), rows[4], origin)
                hit = self._cores[(k, graphlike)] = _core.Dem(
                    nd, nk, *(_abi.to_bytes(a, t) for a, t in zip(arrays, ("f8", "u4", "u4", "u4", "u4", "u4")))
                )
            cores.append(hit)
        parents = np.array([len(self._slices[k][0][0]) for k in uniq], np.uint32)

        return cores, parents, np.array([place[k] for k in keys], np.uint32)

    def _keys(self, basis: str, path) -> list:
        r = self.rounds

        return [
            (basis, 0, -1, path[0]),
            *((basis, t, path[t - 1], path[t]) for t in range(1, r)),
            (basis, r, path[-1], -1),
        ]

    def _holding(self, t: int, a: int, b: int) -> list:
        if t == 0 or t == self.rounds:
            return [b if t == 0 else a] * self.rounds

        return [a if (t - 1 - s) % 2 == 0 else b for s in range(self.rounds)]


def _rows(dem, keep: np.ndarray) -> tuple:
    dl, ol = np.diff(dem.det_ptr.astype(np.int64)), np.diff(dem.obs_ptr.astype(np.int64))
    take = lambda ptr, flat, lens: flat[
        np.repeat(ptr[:-1][keep].astype(np.int64), intp(lens[keep])) + _within(lens[keep])
    ]  # noqa: E731

    return (dem.p[keep], dl[keep], take(dem.det_ptr, dem.det, dl), ol[keep], take(dem.obs_ptr, dem.obs, ol))


def _within(lens: np.ndarray) -> np.ndarray:
    ends = np.cumsum(lens)

    return np.arange(ends[-1] if len(ends) else 0) - np.repeat(ends - lens, intp(lens))


def _joined(parts, nd: int, nk: int) -> tuple:
    cat = lambda i: np.concatenate([p[i] for p in parts])  # noqa: E731
    ptr = lambda lens: np.concatenate([[0], np.cumsum(lens)])  # noqa: E731

    return nd, nk, cat(0), ptr(cat(1)), cat(2), ptr(cat(3)), cat(4)


class _Run:
    """
    One basis of a run: its Sim, and each shot's records, events and path so far.
    """

    def __init__(self, models: _Models, basis: str, shots: int, seed):
        from ..sim import Sim

        self.models, self.basis, self.shots = models, basis, shots
        self.sim = Sim(models.n + models.m, shots, seed=seed)
        self.records, self.events = [], []
        self.path = np.zeros((shots, 0), np.int32)
        self.flips = np.zeros((shots, len(models.frame(basis, -1)[2])), np.uint8)

    def _each(self, a: np.ndarray, b: np.ndarray, out: int):
        keys = (a.astype(np.int64) + 1) << 32 | (b.astype(np.int64) + 1)
        kinds, inv = np.unique(keys, return_inverse=True)
        inv = inv.reshape(-1)
        order = np.argsort(inv, kind="stable")
        cuts = np.searchsorted(inv[order], np.arange(len(kinds) + 1))
        rec = np.zeros((self.shots, out), np.uint8)
        groups = []
        for g, key in enumerate(kinds.tolist()):
            on = order[cuts[g] : cuts[g + 1]]
            pa, pb = (key >> 32) - 1, (key & 0xFFFFFFFF) - 1
            # a lost atom (Sim.lost) reads 0 and is not kept: keep the masks when a run needs Loss
            rec[on] = self.sim.run(self.models.piece(self.basis, pa, pb), on=on)
            groups.append((on, pa, pb))

        return rec, groups

    def step(self, ids: np.ndarray) -> None:
        md, t = self.models, self.path.shape[1]
        if t == md.rounds:
            Check.fail(
                "env.step(actions)",
                f"run at most rounds={md.rounds} rounds before env.finish(decoder)",
                t + 1,
                "Call env.finish(decoder), then env.reset().",
            )
        prev = self.path[:, -1] if t else np.full(self.shots, -1, np.int32)
        rec, groups = self._each(prev, ids, md.m)
        checks = rec[:, md.pos]
        if t:
            events = checks ^ self.records[-1]
            for on, a, b in groups:
                sc, sl = md.signs(self.basis, a, b)
                events[on] ^= sc
                self.flips[on] ^= sl
        else:
            events = checks & md.frame(self.basis, -1)[1]
        self.records.append(checks)
        self.events.append(events)
        self.path = np.concatenate([self.path, ids[:, None]], axis=1)

    def finish(self) -> PathShots:
        md, t = self.models, self.path.shape[1]
        if t < md.rounds:
            Check.fail(
                "env.finish(decoder)",
                f"come after rounds={md.rounds} steps",
                t,
                f"Call env.step(actions) {md.rounds - t} more times first.",
            )
        data, _ = self._each(self.path[:, -1], np.full(self.shots, -1, np.int32), md.n)
        closed = md.frame(self.basis, -1)[1]
        last = self.records[-1]
        reads = np.bitwise_xor.reduceat(
            np.concatenate([data[:, md.dq], np.zeros((self.shots, 1), np.uint8)], axis=1), intp(md.cut[:-1]), axis=1
        )
        reads[:, md.cut[1:] == md.cut[:-1]] = 0
        dets = np.concatenate([self.events[0][:, closed], *self.events[1:], (last ^ reads)[:, closed]], axis=1)
        tracked = md.frame(self.basis, -1)[2]
        obs = (
            np.stack([np.bitwise_xor.reduce(data[:, [q for q, _p in op]], axis=1) for op in tracked], axis=1)
            ^ self.flips
        )
        order = np.argsort(md.pos)
        records = np.concatenate([*(r[:, order] for r in self.records), data], axis=1)

        return PathShots._made(records, dets, obs, self.path, md, self.basis)


class PathShots(Shots):
    """
    The shots of an adaptive memory: `Shots` whose every shot keeps its own path of layouts and is decoded with that
    path's error model. `circuit` is None, since each path is a circuit of its own.

    **Example**

    ```python run
    from qliff.codes import cdsc
    from qliff.decoders import mwpm
    from qliff.noise import Pauli

    exp = cdsc(3).adapt(lambda seen: "xzzx" if seen.round % 2 else "xy", rounds=2).noise(Pauli.biased(0.01, 100, "Z"))
    shots = exp.sample(1000, seed=1)
    print(shots["Z"].paths[:2].tolist(), mwpm(shots).fails)
    ```
    """

    @classmethod
    def _made(cls, records, dets, obs, path, models, basis):
        out = cls.__new__(cls)
        out.circuit, out.truth, out._prior, out._weights, out._unpacked = (None, None, None, None, {})
        out._bits = {
            "records": records.shape[1],
            "detectors": dets.shape[1],
            "observables": obs.shape[1],
        }
        out._packed = {
            "records": _abi.pack(records),
            "detectors": _abi.pack(dets),
            "observables": _abi.pack(obs),
        }
        out._shots = len(records)
        out.paths = path
        """int32 array (shots, rounds): each shot's layout per round, as an index into `layouts`."""
        out.layouts = models.layouts
        """list of `Code`: the layouts the paths name."""
        out.basis = basis
        """str: the basis of these shots, "X" or "Z"."""
        out._models = models

        return out

    @property
    def dem(self):
        """
        The map given with `with_prior`. Without one, each path has a map of its own: read them with `by_path()`.
        """
        if self._prior is not None:
            return self._prior

        raise NoPrior(
            "shots.dem of an adaptive run has one map per path. Decode with decoder(shots), or read each with shots.by_path()."
        )

    def by_path(self):
        """
        Split the shots by path, each part with its path's error model as its prior.

        **Returns**

        Iterator of (int array, `Shots`): each distinct path's shot numbers, and those shots with that path's map as
        `dem`. Each map's `graphlike()` is made of each round's graphlike slice.

        **Raises**

        - `NoPrior`: the run has no noise attached.
        """
        paths, inv = self._paths()
        order = np.argsort(inv, kind="stable")
        cuts = np.searchsorted(inv[order], np.arange(len(paths) + 1))
        self._models.need(self.basis, paths)
        for g, path in enumerate(paths.tolist()):
            idx = order[cuts[g] : cuts[g + 1]]
            part = Shots.__getitem__(self, idx)
            for name in ("paths", "layouts", "basis", "_models"):
                del part.__dict__[name]
            part._prior = self._models.dem(self.basis, path)
            yield idx, part

    def _paths(self) -> tuple:
        if not self._models.noises:
            raise NoPrior(
                "shots.by_path() cannot build a map: the run has no noise attached. Run exp.noise(noise).sample(shots)."
            )

        paths, inv = np.unique(self.paths, axis=0, return_inverse=True)

        return paths, inv.reshape(-1)

    def _grouped(self, graphlike: bool) -> tuple:
        paths, inv = self._paths()

        return (*self._models.table(self.basis, paths, graphlike), inv.astype(np.uint32))

    def __getitem__(self, pick) -> PathShots:
        """
        A subset of the shots, each with its path (see `Shots.__getitem__`).
        """
        out = Shots.__getitem__(self, pick)
        out.__class__ = PathShots
        out.paths = self.paths[[pick] if isinstance(pick, (int, np.integer)) else pick]

        return out

    def __repr__(self) -> str:
        return f"PathShots({len(self)} shots, {len(np.unique(self.paths, axis=0))} paths)"


class Env:
    """
    An adaptive memory run one round at a time: `reset`, then `step` with each shot's layout, then `finish`. Between
    rounds each data qubit turns from its last layout to its new one, as `Varying` does.

    **Parameters**

    - `code` (`Code`): the code. The layouts deform the code its deformation starts from (`surface` for `cdsc`).
    - `noise` (`Noise`, a noise piece, a device, or None): the noise of every round.
    - `rounds` (int): the rounds of checks, at least 1.
    - `shots` (int): the shots per basis.
    - `seed` (int or None, default None): the seed. Reset k (from 0) runs on `seed`, then on seeds derived from
      it. None draws fresh ones.
    - `basis` (str or None, default None): "X" or "Z". None runs both, X shots first.

    **Example**

    ```python run
    from qliff.codes import cdsc
    from qliff.decoders import mwpm
    from qliff.noise import Pauli

    env = cdsc(3).env(Pauli.biased(0.01, 100, "Z"), rounds=2, shots=500, seed=1)
    seen = env.reset()
    for t in range(2):
        seen = env.step("xzzx")
    print(env.finish(mwpm).mean())
    ```
    """

    def __init__(
        self, code, noise, *, rounds: int, shots: int, seed: int | None = None, basis: str | None = None, _models=None
    ):
        rounds = int(Check.at_least(rounds, "rounds", 1))
        self.shots = int(Check.at_least(shots, "shots", 1))
        """int: the shots per basis."""
        if basis is not None:
            Check.one_of(basis, "basis", ("X", "Z"), "Pass basis='X', or leave basis out for both.")
        self.bases = (basis,) if basis else ("X", "Z")
        """tuple of str: the bases run, X first."""
        self.seed = seed
        """int or None: the seed."""
        noises = () if noise is None else (noise,)
        self._models = _models or _Models(code, noises, rounds)
        self._resets = 0
        self._runs = None
        self.finished = None
        """`PathShots`, or a `Both` of them: the shots of the last finished run, None before `finish`."""

    @property
    def rounds(self) -> int:
        """
        int: the rounds of checks.
        """
        return self._models.rounds

    @property
    def layouts(self) -> list:
        """
        list of `Code`: the layouts named so far, in the order first named. `Seen.paths` index it.
        """
        return self._models.layouts

    def reset(self) -> Seen:
        """
        Start new shots, each in no round yet.

        **Returns**

        `Seen`: no rounds yet.
        """
        k, self._resets = self._resets, self._resets + 1
        seed = self.seed if k == 0 or self.seed is None else derive(self.seed, "reset", k)
        sides = {b: (seed if len(self.bases) == 1 or seed is None else derive(seed, "basis", b)) for b in self.bases}
        self._runs = [_Run(self._models, b, self.shots, s) for b, s in sides.items()]
        self.finished = None

        return self._seen()

    def step(self, actions) -> Seen:
        """
        Run the next round, each shot in its own layout.

        **Parameters**

        - `actions`: the layouts, one of:
          - a word, "surface", "xzzx", "zxxz" or "xy", or a {qubit: Clifford} dict, for every shot;
          - one word per shot (list or array);
          - a (shots, n) array of Clifford names, one per data qubit, as `Code.deform` takes them.

          Shots count over every basis run, X ones first.

        **Returns**

        `Seen`: every shot's detection events and records so far.

        **Raises**

        - `ValueError`: `actions` has another shape or word, or all `rounds` rounds have run.
        """
        if self._runs is None:
            self.reset()
        ids = self._models.ids(actions, self.shots * len(self._runs))
        for i, run in enumerate(self._runs):
            run.step(ids[i * self.shots : (i + 1) * self.shots])

        return self._seen()

    def finish(self, decoder) -> np.ndarray:
        """
        Read out the data and decode each shot with its own path's error model.

        **Parameters**

        - `decoder` (`Decoder`): the decoder, as `mwpm`.

        **Returns**

        float64 array (shots,): 1 where the decoder gets every logical right, else 0. X shots first. The shots are
        in `finished`.

        **Raises**

        - `ValueError`: fewer than `rounds` steps have run.
        """
        self._close()

        return np.concatenate([1.0 - decoder(s).wrong for s in self._sides()])

    def _close(self) -> None:
        if self._runs is None:
            self.reset()
        shots = {run.basis: run.finish() for run in self._runs}
        self.finished = Both(shots) if len(shots) > 1 else next(iter(shots.values()))
        self._runs = None

    def _sides(self) -> list:
        return list(self.finished.values()) if isinstance(self.finished, Both) else [self.finished]

    def _seen(self) -> Seen:
        m = self._models.m
        per = lambda r, xs: (np.stack(xs, axis=1) if xs else np.zeros((r.shots, 0, m), np.uint8))  # noqa: E731
        runs = self._runs

        return Seen(
            np.concatenate([per(r, r.events) for r in runs]),
            np.concatenate([per(r, r.records) for r in runs]),
            np.concatenate([r.path for r in runs]),
            np.repeat(np.array([r.basis for r in runs]), self.shots),
            self._models.layouts,
        )

    def __repr__(self) -> str:
        return f"Env({self.rounds} rounds, {self.shots} shots, bases {''.join(self.bases)})"


class Adaptive:
    """
    A memory whose rule picks each shot's layout for each round from that shot's syndromes so far. It runs the engine
    of `Env`, with `rule` as the policy.

    **Parameters**

    - `code` (`Code`): the code, as for `Env`.
    - `rule` (callable): `rule(seen) -> actions`, called once a round with the `Seen` of every shot. It returns
      what `Env.step` takes.
    - `rounds` (int): the rounds of checks, at least 1.
    - `basis` (str or None, default None): "X" or "Z". None gives both.

    **Example**

    ```python run
    from qliff.codes import cdsc
    from qliff.decoders import mwpm
    from qliff.noise import Pauli

    exp = cdsc(3).adapt(lambda seen: "xzzx", rounds=3).noise(Pauli.biased(0.01, 100, "Z"))
    print(mwpm(exp.sample(1000, seed=1)).fails)
    ```
    """

    def __init__(self, code, rule, *, rounds: int, basis: str | None = None):
        if not callable(rule):
            Check.fail("rule", "be callable, rule(seen) -> actions", rule, "Pass a function, as lambda seen: 'xzzx'.")
        self.code, self.rule, self.basis = code, rule, basis
        self.rounds = int(Check.at_least(rounds, "rounds", 1))
        """int: the rounds of checks."""
        self.noises: tuple = ()
        """tuple: the noise attached with `noise(x)`, in order."""
        self._models = None

    def noise(self, x) -> Adaptive:
        """
        Return a copy with noise `x` attached to every round, as `Circuit.noise` does.

        **Parameters**

        - `x` (`Noise`, a noise piece, or a device): the noise.

        **Returns**

        `Adaptive`: the noisy copy.
        """
        out = Adaptive(self.code, self.rule, rounds=self.rounds, basis=self.basis)
        out.noises = self.noises + (x,)

        return out

    def sample(self, shots: int, seed: int | None = None):
        """
        Run `shots` shots per basis, the rule picking every round's layouts.

        **Parameters**

        - `shots` (int): the shots per basis.
        - `seed` (int or None, default None): the seed. None draws a fresh one.

        **Returns**

        `PathShots`, or a `Both` of them when `basis` is None.
        """
        if self._models is None:
            self._models = _Models(self.code, self.noises, self.rounds)
        env = Env(self.code, None, rounds=self.rounds, shots=shots, seed=seed, basis=self.basis, _models=self._models)
        seen = env.reset()
        for _ in range(self.rounds):
            seen = env.step(self.rule(seen))
        env._close()

        return env.finished

    def __repr__(self) -> str:
        return f"Adaptive({self.rounds} rounds, rule {getattr(self.rule, '__name__', 'custom')})"
