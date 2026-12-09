"""
The one decoder interface, Python side: `Decoder`, `Result` and `Builtin`.

To write your own decoder, subclass `Decoder`: [write a decoder](/decoders#write-a-decoder).
"""

from __future__ import annotations

import numpy as np

from .. import _abi, _core
from .._util import Check, see
from ..both import Both, at
from ..errors import QliffError, Unsupported

__all__ = ["Decoder", "Result", "Builtin"]


class Result:
    """
    What a decoder says about some shots: its predictions, and its logits when it has them.

    **Parameters**

    - `shots` (Shots): the shots it decoded, of one basis.
    - `predictions` (array (shots, observables) of 0 and 1): 1 where the decoder says the
      observable flipped.
    - `logits` (float array (shots, observables), or None, default None): the log-odds that each
      observable flipped, positive for a flip. None when the decoder has no soft output.

    **Example**

    ```python run
    from qliff.codes import surface
    from qliff.decoders import mwpm
    from qliff.noise import Depolarize

    shots = surface(3).memory(3).noise(Depolarize(0.01)).sample(1000, seed=1)
    out = mwpm(shots)
    print(out.fails, out.rate)
    print(out["Z"].predictions.shape)
    ```
    """

    def __init__(self, shots, predictions, logits=None):
        n, k = len(shots), shots._bits["observables"]
        self.shots = shots
        """`Shots`: the shots the decoder read."""
        self.predictions = np.asarray(predictions, dtype=np.uint8).reshape(n, k)
        """uint8 array (shots, observables): 1 where the decoder says the observable flipped."""
        self.logits = None if logits is None else np.asarray(logits, dtype=np.float32).reshape(n, k)
        """float32 array (shots, observables), or None: the log-odds of a flip, positive for a flip."""

    @classmethod
    def of(cls, shots, out) -> Result:
        """
        A `Result` from what a `Decoder.decode` returns.

        A float array is read as logits, and its positive entries as the predictions.

        **Parameters**

        - `shots` (Shots): the shots that were decoded.
        - `out` (Result, array, or tuple): a `Result`, predictions (shots, observables) of 0
          and 1, logits (a float array), or a (predictions, logits) pair.

        **Returns**

        `Result`: `out` itself when it is one.

        **Example**

        ```python run
        import numpy as np
        from qliff.codes import surface
        from qliff.decoders import Result
        from qliff.noise import Depolarize

        shots = surface(3).memory(3, basis="X").noise(Depolarize(0.01)).sample(4, seed=1)
        out = Result.of(shots, np.array([[2.0], [-1.0], [-3.0], [0.5]]))
        print(out.predictions.ravel())
        ```
        """
        if isinstance(out, Result):
            return out

        if isinstance(out, tuple):
            return cls(shots, *out)

        out = np.asarray(out)
        if out.dtype.kind == "f":
            return cls(shots, out > 0.0, out)

        return cls(shots, out)

    @property
    def wrong(self) -> np.ndarray:
        """
        bool array (shots,): True where the prediction misses the truth in any observable.
        """
        return np.any(self.predictions != self.shots.observables, axis=1)

    @property
    def fails(self) -> float:
        """
        float: how many shots the decoder got wrong, or the sum of their weights for shots that carry signed weights.
        """
        if not self.shots.weighted:
            return float(self.wrong.sum())

        # not `weights @ wrong`: numpy 2.2 matmul on Accelerate raises spurious float flags
        return float(self.shots.weights[self.wrong].sum())

    @property
    def rate(self) -> float:
        """
        float: `fails` over the number of shots.
        """
        return self.fails / max(len(self.shots), 1)

    def __repr__(self) -> str:
        return f"Result({self.fails:g} fails in {len(self.shots)} shots)"


class Decoder:
    """
    The base of every decoder: subclass it and define `decode` to write your own.

    Call any decoder as `decoder(shots, prior=None, **options)`:

    **Parameters**

    - `shots` (Shots or Both): the shots to decode.
    - `prior` (Dem, Both of Dem, or None, default None): the map to decode with. None uses
      `shots.dem`, the map of the noise attached to the shots' circuit.
    - `**options`: the decoder's own settings, passed on to `decode`.

    **Returns**

    `Result`, or a `Both` of them when `shots` is a `Both`.

    **Raises**

    - `NoPrior`: the shots' circuit has no noise attached, and `prior` is None.
    - `Unsupported`: some shots have a detector or an observable that misses a lost record,
      and `reads_lost` is False.

    **Example**

    ```python run
    import numpy as np
    from qliff.codes import surface
    from qliff.decoders import Decoder
    from qliff.noise import Depolarize

    class Nothing(Decoder):
        def decode(self, shots):
            return np.zeros((len(shots), shots.observables.shape[1]), np.uint8)

    shots = surface(3).memory(3).noise(Depolarize(0.01)).sample(1000, seed=1)
    print(Nothing()(shots).fails)
    ```
    """

    reads_lost = False
    """
    bool: True when `decode` reads `shots.lost_detectors` and `shots.lost_observables`, the
    bits that miss a lost record. A decoder with False refuses shots that have them.
    """

    def decode(self, shots, **options):
        """
        Decode shots of one basis: define this in your subclass.

        Yours sees the detectors as they fired, while the built-in decoders read them as `shots.dem.read` gives them.

        **Parameters**

        - `shots` (Shots): shots of one basis. `shots.dem` is the prior.
        - `**options`: the settings the call got.

        **Returns**

        Predictions (shots, observables) of 0 and 1, logits (a float array, positive for a
        flip), a (predictions, logits) pair, or a `Result`.

        **Raises**

        - `NotImplementedError`: the subclass does not define it.
        """
        raise NotImplementedError

    def decode_paths(self, shots, **options):
        """
        Decode the shots of an adaptive run (`PathShots`), each path with its own map.

        The default decodes each path's shots in turn (`PathShots.by_path`).

        **Parameters**

        - `shots` (`PathShots`): the shots, of one basis.
        - `**options`: the settings the call got.

        **Returns**

        What `decode` returns, for every shot.
        """
        n, k = len(shots), shots._bits["observables"]
        pred, logits = np.zeros((n, k), np.uint8), None
        for idx, part in shots.by_path():
            got = self(part, **options)
            pred[idx] = got.predictions
            if got.logits is not None:
                logits = np.zeros((n, k), np.float32) if logits is None else logits
                logits[idx] = got.logits

        return Result(shots, pred, logits)

    def __call__(self, shots, prior=None, **options):
        if isinstance(shots, Both):
            return Both({b: self(s, prior=at(prior, b), **options) for b, s in shots.items()})

        if prior is None and hasattr(shots, "by_path"):
            return Result.of(shots, self.decode_paths(shots, **options))

        if prior is not None:
            shots = shots.with_prior(prior)
        if not self.reads_lost and "lost" in getattr(shots, "_packed", ()):
            hit = shots.lost_detectors.any(axis=1) | shots.lost_observables.any(axis=1)
            if hit.any():
                raise Unsupported(
                    f"{getattr(self, 'name', type(self).__name__)} cannot read lost records, got {int(hit.sum())} of {len(shots)} shots with a "
                    "detector or an observable that misses one. Pass shots[~shots.lost.any(axis=1)] to drop "
                    "those shots, or shots.zero_lost() to read a lost record as 0."
                    + see("leakage#decode-shots-with-losses")
                )

        return Result.of(shots, self.decode(shots, **options))


class Builtin(Decoder):
    """
    A decoder in Rust, by its name in `qliff._core`: `uf`, `mwpm` and the other built-in decoders are instances of it.

    **Parameters**

    - `name` (str): the decoder's function in `qliff._core`, such as "mwpm".
    - `graphlike` (bool, default False): build it on `prior.graphlike()`, the map cut into edges.
    - `**defaults`: the settings it uses when a call does not give them. A call's settings win.

    **Example**

    ```python run
    from qliff.codes import surface
    from qliff.decoders.base import Builtin
    from qliff.noise import Depolarize

    wide = Builtin("tesseract", beam=40)
    shots = surface(3).memory(3).noise(Depolarize(0.01)).sample(1000, seed=1)
    print(wide(shots).fails)
    ```
    """

    def __init__(self, name: str, graphlike: bool = False, **defaults):
        self.name = name
        """str: the decoder's function in `qliff._core`."""
        self.graphlike = graphlike
        """bool: True when it decodes on `prior.graphlike()`."""
        self.defaults = defaults
        """dict: the settings it uses when a call does not give them."""
        self._built: dict = {}

    def build(self, dem, **options) -> _core.RustDecoder:
        """
        The Rust decoder for this map and these settings, built once and kept for the last 8.

        **Parameters**

        - `dem` (Dem): the map to build it on. A graphlike decoder builds on `dem.graphlike()`.
        - `**options`: the decoder's settings.

        **Returns**

        `_core.RustDecoder`: its `decode(packed detectors, shots)` gives packed predictions and logits.
        """
        key = (id(dem), tuple(sorted(options.items())))
        hit = self._built.get(key)
        if hit is None or hit[0] is not dem:
            if len(self._built) >= 8:
                self._built.pop(next(iter(self._built)))
            model = dem.graphlike() if self.graphlike else dem
            try:
                rust = getattr(_core, self.name)(model.core, **options)
            except (Unsupported, QliffError) as e:
                raise type(e)(f"{e}{see('decoders#know-each-decoder-s-limits')}") from None
            hit = self._built[key] = (dem, rust)

        return hit[1]

    def decode(self, shots, **options) -> Result:
        """
        Decode shots of one basis in Rust (see `Decoder.decode`).
        """
        dem = shots.dem
        if dem.num_detectors != shots._bits["detectors"]:
            Check.fail(
                "prior",
                f"have the shots' {shots._bits['detectors']} detectors",
                dem.num_detectors,
                "Pass prior=circuit.dem() of the circuit the shots come from.",
            )

        rust = self.build(dem, **{**self.defaults, **options})
        n, k = len(shots), shots._bits["observables"]
        packed = shots.packed("detectors")
        if len(getattr(dem, "gauge", ())):
            # a coin by the circuit is read as 0, a product of coins that stays put at its first coin
            packed = _abi.pack(dem.read(shots.detectors))
        pred, logits = rust.decode(packed.tobytes(), n)

        return Result(
            shots,
            _abi.unpack(_abi.from_bytes(pred, np.uint8), k) if k else np.zeros((n, 0), np.uint8),
            _abi.from_bytes(logits, np.float32) if logits else None,
        )

    def decode_paths(self, shots, **options) -> Result:
        """
        Decode an adaptive run's shots in Rust where the decoder has a grouped form (`mwpm`, `uf`, `correlated`):
        each path's map joined from its slices, the paths in parallel. Else as `Decoder.decode_paths`.
        """
        fast = getattr(_core, f"{self.name}_paths", None)
        if fast is None or options or self.defaults:
            return super().decode_paths(shots, **options)

        cores, parents, picks, group = shots._grouped(self.graphlike)
        n, k = len(shots), shots._bits["observables"]
        pred, logits = fast(
            cores, *(_abi.to_bytes(a, "u4") for a in (parents, picks, group)), shots.packed("detectors").tobytes(), n
        )

        return Result(
            shots,
            _abi.unpack(_abi.from_bytes(pred, np.uint8), k) if k else np.zeros((n, 0), np.uint8),
            _abi.from_bytes(logits, np.float32) if logits else None,
        )

    def __repr__(self) -> str:
        return f"qliff.decoders.{self.name}"
