"""
`Both`: one value per logical basis, X and Z, which qliff returns where a basis is a choice and none is given. Anything
asked of a `Both` is asked of each side.

**Example**

```python run
from qliff.codes import surface
from qliff.noise import Depolarize

shots = surface(3).memory(2).noise(Depolarize(0.01)).sample(1000, seed=1)
print(shots.detectors.shape)
```
"""

from __future__ import annotations

from ._seed import derive


def at(value, basis: str):
    """
    Return the side of `value` for `basis` when `value` is a `Both`, else `value` itself.

    **Parameters**

    - `value`: a `Both`, or a value both sides share.
    - `basis` (str): `"X"` or `"Z"`.

    **Example**

    ```python run
    from qliff import Both
    from qliff.both import at

    print(at(Both({"X": 1, "Z": 2}), "Z"), at(5, "Z"))
    ```
    """
    return value[basis] if isinstance(value, Both) else value


class Both(dict):
    """
    A dict `{"X": ..., "Z": ...}` that passes each attribute and call on to both sides, splitting an argument that is
    a `Both` by basis and giving each basis its own stream from an int `seed=`. A dict method (`keys`, `items`,
    `values`, `get`, `copy`, `update`, `pop`) is the dict's.

    **Parameters**

    Those of `dict`: a mapping or keywords, with keys `"X"` and `"Z"`.

    **Example**

    ```python run
    from qliff import Both

    words = Both({"X": "ab", "Z": "cd"})
    print(words.upper())
    ```
    """

    def __getattr__(self, name: str):
        if name.startswith("_"):
            raise AttributeError(name)

        sides = {basis: getattr(value, name) for basis, value in self.items()}
        if not sides or not all(callable(f) for f in sides.values()):
            return Both(sides)

        def each(*args, **kwargs):
            out = Both()
            for basis, f in sides.items():
                kw = {k: at(v, basis) for k, v in kwargs.items()}
                if isinstance(kw.get("seed"), int):
                    kw["seed"] = derive(kw["seed"], "basis", basis)
                out[basis] = f(*(at(a, basis) for a in args), **kw)

            return out

        return each
