"""
`Window(decoder, ticks, keep)`: sliding-window decoding with any decoder, over the detectors' time order. A detector's
tick is that of its last record and a mechanism's that of its first detector, and the kept mechanisms' flips of later
detectors go forward as observables the decoder reports.
"""

from __future__ import annotations

import time
from types import SimpleNamespace

import numpy as np

from .. import _abi, _core
from .._util import Check, intp, see
from ..circuit import csr
from ..dem import Dem
from ..errors import NoPrior, Unsupported
from ..shots import Shots
from ..simulator import CLIFFORD_OPS
from .base import Decoder
from .coherent import Coherent


class Window(Decoder):
    """
    Sliding-window decoding with any decoder, over the detectors' time order.

    Each window decodes `ticks` ticks, keeps what it says of the first `keep`, and slides by `keep`. Call it as
    `Window(decoder, ticks)(shots)`.

    **Parameters**

    - `decoder` (Decoder): the decoder each window runs, such as `mwpm`. Not `coherent`.
    - `ticks` (int, ticks): the ticks each window decodes, 1 or more.
    - `keep` (int or None, ticks, default None): the ticks each window keeps before it slides, from 1 to
      `ticks`. None keeps half of `ticks`, at least 1.
    - `**options`: settings passed to `decoder` in every window.

    **Raises**

    - `ValueError`: `ticks` or `keep` is below 1, or `keep` is past `ticks`.
    - `Unsupported`: `decoder` is `coherent`. On a call: a `prior=`, or a circuit with a gate
      conditioned on a record.
    - `NoPrior`: on a call, the shots' circuit has no noise attached.

    **Example**

    ```python run
    from qliff.codes import surface
    from qliff.decoders import Window, mwpm
    from qliff.noise import Depolarize

    shots = surface(3).memory(5).noise(Depolarize(0.01)).sample(1000, seed=1)
    print(Window(mwpm, ticks=2, keep=1)(shots).fails)
    ```
    """

    def __init__(self, decoder, ticks: int, keep: int | None = None, **options):
        if isinstance(decoder, Coherent):
            raise Unsupported(
                "Window(decoder=coherent) cannot run: coherent reads the whole circuit, not a map a window "
                "can cut. Call coherent(shots) without a Window."
            )
        self.decoder, self.options = decoder, options
        self.ticks = int(Check.at_least(ticks, "ticks", 1))
        """int (ticks): the ticks each window decodes."""
        self.keep = max(self.ticks // 2, 1) if keep is None else int(Check.at_least(keep, "keep", 1))
        """int (ticks): the ticks each window keeps before it slides."""
        if self.keep > self.ticks:
            Check.fail("keep", f"be at most ticks={self.ticks}", keep, f"Pass keep={self.ticks} or less.")
        self._plans: dict = {}
        self._maps: dict = {}

    def _plan(self, circuit) -> _Plan:
        hit = self._plans.get(id(circuit))
        if hit is None or hit.circuit is not circuit:
            if len(self._plans) >= 4:
                self._plans.pop(next(iter(self._plans)))
            hit = self._plans[id(circuit)] = _Plan(circuit)

        return hit

    def stream(self, circuit, shots: int) -> Stream:
        """
        A `Stream` that takes the detection events of `circuit` a slice at a time.

        **Parameters**

        - `circuit` (Circuit): the circuit, with its noise attached.
        - `shots` (int): the number of shots each feed carries.

        **Returns**

        `Stream`: feed it events with `Stream.feed`.

        **Raises**

        - `NoPrior`: `circuit` has no noise attached.
        - `Unsupported`: `circuit` has a gate conditioned on a record.

        **Example**

        ```python run
        from qliff.codes import surface
        from qliff.decoders import Window, mwpm
        from qliff.noise import Depolarize

        circuit = surface(3).memory(5, basis="Z").noise(Depolarize(0.01))
        events = circuit.sample(1000, seed=1).detectors
        stream = Window(mwpm, ticks=2, keep=1).stream(circuit, 1000)
        print([(t0, t1) for t0, t1, _flips in stream.feed(events[:, :20])])
        ```
        """
        return Stream(self, self._plan(circuit), shots)

    def decode(self, shots):
        """
        Decode the shots window by window (see `Decoder.decode`).
        """
        if shots._prior is not None:
            raise Unsupported(
                f"Window cannot decode with prior=, got {shots._prior!r}: it builds each window's map from "
                "the noise on the circuit. Drop prior= and attach the noise with circuit.noise(noise)."
                + see("decoders#decode-in-windows")
            )
        s = self.stream(shots.circuit, len(shots))
        packed, nd = shots.packed("detectors"), shots._bits["detectors"]
        out = np.zeros((len(shots), s.plan.k), np.uint8)
        step = 8 * max(1, (1 << 22) // max(1, len(shots)) // 8)  # about 4M events a slice
        for lo in range(0, max(nd, 1), step):
            hi = min(nd, lo + step)
            for _t0, _t1, flips in s.feed(_abi.unpack(packed[:, lo // 8 : (hi + 7) // 8], hi - lo)):
                out ^= flips

        return out

    def __repr__(self) -> str:
        return f"Window({self.decoder!r}, ticks={self.ticks}, keep={self.keep})"


class Stream:
    """
    Decoding as the detection events come in: `Window.stream` makes one.

    Each slice of ticks it commits gives that slice's part of the observable prediction, final.

    **Parameters**

    - `window` (Window): the window it runs.
    - `plan` (_Plan): what the window needs of the circuit, which `Window.stream` builds.
    - `shots` (int): the number of shots each feed carries.

    **Example**

    ```python run
    from qliff.codes import surface
    from qliff.decoders import Window, mwpm
    from qliff.noise import Depolarize

    circuit = surface(3).memory(5, basis="Z").noise(Depolarize(0.01))
    events = circuit.sample(1000, seed=1).detectors
    stream = Window(mwpm, ticks=2, keep=1).stream(circuit, 1000)
    for lo in range(0, events.shape[1], 8):
        for t0, t1, flips in stream.feed(events[:, lo : lo + 8]):
            print(t0, t1, flips.sum())
    ```
    """

    def __init__(self, window: Window, plan: _Plan, shots: int):
        self.window, self.plan, self.n = window, plan, int(shots)
        self.t, self.done, self.got, self.base = 0, False, 0, 0
        self.buf = np.zeros((self.n, 0), np.uint8)
        """uint8 array (shots, detectors): the events and forward flips of the detectors no window has finished."""
        self.latency: list[float] = []
        """list of float (seconds): per committed slice, the time it took once its last event was in."""
        self._next = None

    def _cover(self, hi: int) -> None:
        more = hi - self.base - self.buf.shape[1]
        if more > 0:
            self.buf = np.concatenate([self.buf, np.zeros((self.n, more), np.uint8)], axis=1)

    def feed(self, events) -> list:
        """
        Take the next detectors' events, and decode every window they complete.

        **Parameters**

        - `events` (array (shots, m) of 0 and 1): the events of the next `m` detectors, in
          detector order.

        **Returns**

        list of (t0, t1, flips): one per slice of ticks [t0, t1) committed since the last feed.
        `flips` (shots, observables) is that slice's part of the prediction. XOR them all for
        the whole prediction.

        **Raises**

        - `ValueError`: `events` does not have one row per shot, or runs past the circuit's
          detectors.

        **Example**

        ```python run
        from qliff.codes import surface
        from qliff.decoders import Window, mwpm
        from qliff.noise import Depolarize

        circuit = surface(3).memory(5, basis="Z").noise(Depolarize(0.01))
        events = circuit.sample(1000, seed=1).detectors
        stream = Window(mwpm, ticks=2, keep=1).stream(circuit, 1000)
        print([(t0, t1) for t0, t1, _flips in stream.feed(events)])
        ```
        """
        events = np.asarray(events, dtype=np.uint8)
        if events.ndim != 2 or len(events) != self.n:
            Check.fail(
                "events", f"have shape ({self.n}, detectors), one row per shot", events.shape,
                "Pass shots.detectors[:, lo:hi].",
            )  # fmt: skip
        m = events.shape[1]
        if self.got + m > self.plan.nd:
            Check.fail(
                "events", f"stop at the circuit's {self.plan.nd} detectors", self.got + m,
                f"Pass events[:, :{self.plan.nd - self.got}].",
            )  # fmt: skip
        self._cover(self.got + m)
        self.buf[:, self.got - self.base : self.got - self.base + m] ^= events
        self.got += m
        out = []
        while not self.done:
            if self._next is None:
                self._next = self.plan.window(self.window, self.t)
            win, at = self._next
            ids = at + win.ids
            if ids.size and ids[-1] >= self.got:
                break
            clock = time.perf_counter()
            k = self.plan.k
            syn = self.buf[:, ids - self.base]
            syn[:, win.zero] = 0
            if ids.size:
                pred = self.window.decoder(_shots(win.dem, syn), **self.window.options).predictions
            else:
                pred = np.zeros((self.n, win.dem.num_observables), np.uint8)
            if win.fwd.size:
                self._cover(at + int(win.fwd[-1]) + 1)
                self.buf[:, at + win.fwd - self.base] ^= pred[:, k:]
            t0, self.t = self.t, self.plan.S if win.last else self.t + self.window.keep
            self.done, self._next = win.last, None
            drop = min(self.plan.first_id(self.t), self.base + self.buf.shape[1]) - self.base
            if drop > 0:
                self.buf, self.base = self.buf[:, drop:], self.base + drop
            out.append((t0, self.t, np.ascontiguousarray(pred[:, :k])))
            self.latency.append(time.perf_counter() - clock)

        return out


class _Win(SimpleNamespace):
    """
    One window's map, `dem`: `ids` are its detectors and `fwd` the later ones its kept part flips, counted from the
    slice's first detector. `zero` are the window's coins (read as 0).
    """


class _Plan:
    """
    What windows need of a circuit, once: each record's and detector's tick, where each tick's
    instructions start, and the observables' frames at every tick (`_core.dem_obs_frames`).
    """

    def __init__(self, circuit):
        if not circuit.noisy:
            raise NoPrior(
                "Window needs noise attached to the circuit to build its maps, got a circuit with none. "
                "Attach it with circuit.noise(noise) before you sample." + see("decoders#decode-in-windows")
            )
        self.circuit, self.ins = circuit, circuit.instructions
        starts, rt, tick = [0], [], 0
        for i, (name, targets, arg) in enumerate(self.ins):
            if name == "TICK":
                tick += 1
                starts.append(i + 1)
            elif name in ("M", "MR"):
                rt += [tick] * len(targets)
            elif arg is not None and name in CLIFFORD_OPS:
                raise Unsupported(
                    f"Window cannot cut a circuit with feed-forward, got {name} conditioned on a record. "
                    "Call the decoder without a Window."
                )
        starts.append(len(self.ins))
        self.S, self.starts = len(starts) - 1, starts
        rec_tick = np.asarray(rt, dtype=np.int64)
        self.rec_start = np.searchsorted(rec_tick, np.arange(self.S + 1))
        self.ptr, self.flat = (np.asarray(x, dtype=np.int64) for x in csr(circuit.detectors))
        self.nd = len(self.ptr) - 1
        has = np.diff(self.ptr) > 0
        self.tau, self.low = np.zeros(self.nd, np.int64), np.zeros(self.nd, np.int64)
        if has.any():
            self.tau[has] = np.maximum.reduceat(rec_tick[self.flat], intp(self.ptr[:-1][has]))
            self.low[has] = np.minimum.reduceat(self.flat, intp(self.ptr[:-1][has]))
        # about 50 B a detector: int32, or a plan that rolls forward, if a run outgrows it
        self.order = np.argsort(self.tau, kind="stable")
        self.sorted = self.tau[self.order]
        self.sufmin = np.minimum.accumulate(self.order[::-1])[::-1]
        self.top = int(self.tau.max(initial=-1))
        merged: dict = {}
        for idx, recs in circuit.observables:
            merged[idx] = merged.get(idx, set()) ^ set(recs)
        self.k = 1 + max(merged, default=-1)
        self.obs = [np.array(sorted(merged.get(o, ())), dtype=np.int64) for o in range(self.k)]
        self.n = circuit.num_qubits
        self.bits = 2 * self.n * self.k
        frames = np.frombuffer(_core.dem_obs_frames(circuit.program()), dtype=np.uint8)
        self.frames = frames.reshape(self.S - 1, _abi.width(self.bits)) if self.bits else None
        self.reach = 1

    def first_id(self, t: int) -> int:
        i = int(np.searchsorted(self.sorted, t))

        return self.nd if i == self.nd else int(self.sufmin[i])

    def ids(self, lo: int, hi: int) -> np.ndarray:
        return np.sort(self.order[np.searchsorted(self.sorted, lo) : np.searchsorted(self.sorted, hi)])

    def window(self, win: Window, t: int) -> tuple[_Win, int]:
        """
        (the window of ticks [t, t + ticks), the global id its ids count from): the slice runs from
        2 reach before t, so that every detector it holds from reach before t on has all its
        faults inside (checked: none is a coin from |0> or from |+>), to past what the kept part flips.
        """
        last = t + win.ticks > self.top
        while True:
            a = max(0, t - 2 * self.reach)
            # the kept part's later detectors are taken to lie within reach ahead too
            b = self.S if last else min(self.S, max(t + win.ticks, t + win.keep + self.reach))
            inc = self.ids(0 if a == 0 else t - self.reach, b)
            if a and inc.size and self.low[inc].min() < self.rec_start[a]:
                self.reach *= 2
                continue
            got = self._build(win, t, a, b, inc, last)
            if got is not None:
                return got, int(inc[0]) if inc.size else 0
            self.reach *= 2

    def _build(self, win: Window, t: int, a: int, b: int, inc: np.ndarray, last: bool) -> _Win | None:
        r0, r1 = self.rec_start[a], self.rec_start[b]
        lens = self.ptr[inc + 1] - self.ptr[inc]
        at = np.repeat(self.ptr[inc] - np.cumsum(lens) + lens, intp(lens)) + np.arange(int(lens.sum()))
        recs, tau = self.flat[at] - r0, self.tau[inc] - t
        obs = [r[(r >= r0) & (r < r1)] - r0 for r in self.obs]
        frame = None
        if b < self.S and self.bits:
            frame = np.unpackbits(self.frames[b - 1], count=self.bits, bitorder="little").reshape(self.n, 2, self.k)
        graph = bool(getattr(win.decoder, "graphlike", False))
        rel = inc - inc[0] if inc.size else inc
        key = (tuple(self.ins[self.starts[a] : self.starts[b]]), a == 0, last, t - a, b - t, win.ticks, win.keep, graph,
               recs.tobytes(), lens.tobytes(), tau.tobytes(), rel.tobytes(), tuple(o.tobytes() for o in obs),
               None if frame is None else frame.tobytes())  # fmt: skip
        hit = win._maps.get(key)
        if hit is not None:
            return hit

        cut = self._slice(a, b, recs, lens, obs, frame, False)
        for noise in self.circuit.noises:
            cut = cut.noise(noise)
        program = cut.program()
        s = _core.DemStructure(program)
        gauge = np.asarray(s.gauge(), dtype=np.int64)
        if a and gauge.size:
            return None

        if a and len(_core.DemStructure(self._slice(a, b, recs, lens, obs, frame, True).program()).gauge()):
            return None

        dem = Dem._from_core(s.dem(program))
        if graph:
            dem = Dem._from_core(_core.dem_graphlike(dem.core, s))
        out = _cut(dem, tau, win.ticks, win.keep, last, self.k)
        inw = (tau >= 0) & (tau < win.ticks)
        out.ids, out.fwd = rel[inw], rel[out.later]
        out.zero = (np.cumsum(inw) - 1)[gauge[inw[gauge]]]
        if len(win._maps) >= 64:
            win._maps.pop(next(iter(win._maps)))
        win._maps[key] = out

        return out

    def _slice(self, a, b, recs, lens, obs, frame, plus: bool):
        """
        Ticks [a, b) of the circuit, bare, with the slice's detectors and observables. `plus` starts every qubit in |+>,
        and past b each observable is read where its frame says.
        """
        from ..circuit import Circuit, Tuples  # circular import

        out = Circuit(self.n)
        if plus:
            out.append("H", range(self.n))
            out.tick()
        for name, targets, arg in self.ins[self.starts[a] : self.starts[b]]:
            out.append(name, targets, arg)
        ends: list = [[] for _ in obs]
        if frame is not None:
            # an X there flips the observable, so read Z (a Z: read X, both: read Y)
            x, z = frame[:, 0, :], frame[:, 1, :]
            qs = np.flatnonzero((x | z).any(axis=1))
            for q in qs:
                if len({(x[q, o], z[q, o]) for o in range(self.k) if x[q, o] | z[q, o]}) > 1:
                    raise Unsupported(
                        f"Window cannot cut at tick {b}: two observables read qubit {q} in two bases. "
                        "Call the decoder without a Window."
                    )
            first = [(x[q] & z[q]).any() for q in qs]
            ys = [int(q) for q, y in zip(qs, first) if y]
            turn = [int(q) for q, y in zip(qs, first) if y or not x[q].any()]
            if ys:
                out.append("S", ys)
            if turn:
                out.append("H", turn)
            m0 = out.num_measurements
            if len(qs):
                out.append("M", qs.tolist())
            for i, q in enumerate(qs):
                for o in np.flatnonzero(x[q] | z[q]):
                    ends[o].append(m0 + i)
        ptr = np.zeros(len(lens) + 1, dtype=np.int64)
        np.cumsum(lens, out=ptr[1:])
        out.detectors = Tuples(ptr, recs)
        for o, r in enumerate(obs):
            out.observable(o, *r.tolist(), *ends[o])

        return out


def _cut(dem: Dem, tau: np.ndarray, w: int, c: int, last: bool, k: int) -> _Win:
    """
    A window's map from its slice's (`tau`: each slice detector's tick from t): the rows whose first detector is in [0,
    w), on the detectors in [0, w). A row that starts before c (any, `last`) keeps its observables and flips, as
    observables k.., the detectors from c on that kept rows reach (`later`), and the others flip none.
    """
    inw = (tau >= 0) & (tau < w)
    later = np.zeros(len(tau), bool) if last else tau >= c
    fwd, picked = np.zeros(len(tau), bool), []
    for m in range(len(dem)):
        d = dem.dets(m)
        first = tau[d].min() if len(d) else -1
        if 0 <= first < w:
            picked.append((m, first))
            if first < c:
                fwd[d[later[d]]] = True
    wl, fl = np.cumsum(inw) - 1, k + np.cumsum(fwd) - 1
    parted = len(dem.origin) > 0
    rows: dict = {}
    kept: list = []
    for m, first in picked:
        d = dem.dets(m)
        dets = tuple(wl[d[inw[d]]].tolist())
        obs = tuple(dem.obss(m).tolist()) + tuple(fl[d[fwd[d]]].tolist()) if last or first < c else ()
        if parted:
            kept.append((int(dem.origin[m]), dets, obs, float(dem.p[m])))
        else:
            q = rows.get((dets, obs), 0.0)
            rows[(dets, obs)] = q + dem.p[m] - 2.0 * q * dem.p[m]
    if parted:
        kept.sort()
        origin = np.unique([r[0] for r in kept], return_inverse=True)[1] if kept else []
        keys, p = [(r[1], r[2]) for r in kept], [r[3] for r in kept]
    else:
        keys = sorted(rows)
        p, origin = [rows[x] for x in keys], None
    ptr = lambda lists: np.cumsum([0] + [len(x) for x in lists])  # noqa: E731
    flat = lambda lists: [i for x in lists for i in x]  # noqa: E731
    dets, obs = [x[0] for x in keys], [x[1] for x in keys]
    out = Dem(int(inw.sum()), k + int(fwd.sum()), p, ptr(dets), flat(dets), ptr(obs), flat(obs), origin)

    return _Win(dem=out, last=last, later=fwd)


def _shots(dem: Dem, syn: np.ndarray) -> Shots:
    stand = SimpleNamespace(num_measurements=0, detectors=range(dem.num_detectors), noisy=True,
                            observables=[(dem.num_observables - 1, ())] if dem.num_observables else [])  # fmt: skip
    out = Shots(stand)
    out._packed["detectors"] = _abi.pack(syn)
    out._shots, out._prior = len(syn), dem

    return out
