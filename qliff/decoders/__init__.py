"""
Decoders: each one reads `Shots` and returns a `Result`, its guess of which observables flipped.

A decoder decodes with the map of the noise attached to the shots' circuit, or with the map you pass as `prior=`.

**Example**

```python run
from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import Depolarize

shots = surface(3).memory(3).noise(Depolarize(0.01)).sample(1000, seed=1)
print(mwpm(shots).fails)
```
"""

from .base import Builtin as _Builtin
from .base import Decoder, Result
from .coherent import coherent
from .color import color
from .window import Stream, Window

uf = _Builtin("uf", graphlike=True)
"""
Union-find decoding (Delfosse and Nickerson, arXiv 1709.06218) on the map's graphlike form.

Call it as `uf(shots, prior=None)`: it has no settings of its own.

**Returns**

`Result`: predictions, no logits. A `Both` of them when `shots` is a `Both`.

**Example**

```python run
from qliff.codes import surface
from qliff.decoders import uf
from qliff.noise import Depolarize

shots = surface(3).memory(3).noise(Depolarize(0.01)).sample(1000, seed=1)
print(uf(shots).fails)
```
"""

mwpm = _Builtin("mwpm", graphlike=True)
"""
Minimum-weight perfect matching by sparse blossom (Higgott and Gidney, arXiv 2303.15933), as PyMatching 2 runs it.

Call it as `mwpm(shots, prior=None)`: it has no settings of its own.

**Returns**

`Result`: predictions, no logits. A `Both` of them when `shots` is a `Both`.

**Example**

```python run
from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import Depolarize

shots = surface(3).memory(3).noise(Depolarize(0.01)).sample(1000, seed=1)
print(mwpm(shots).fails)
```
"""

correlated = _Builtin("correlated", graphlike=True)
"""
Two-pass correlated matching (Fowler, arXiv 1310.0863), as PyMatching 2.3 runs it with `enable_correlations`.

A first matching lifts the chance of each edge that fires together with an edge it used, and a second matching
on the lifted weights gives the answer. Call it as `correlated(shots, prior=None)`: it has no settings of its own.

**Returns**

`Result`: predictions, no logits. A `Both` of them when `shots` is a `Both`.

**Example**

```python run
from qliff.codes import surface
from qliff.decoders import correlated
from qliff.noise import Depolarize

shots = surface(3).memory(3).noise(Depolarize(0.01)).sample(1000, seed=1)
print(correlated(shots).fails)
```
"""

bp = _Builtin("bp")
"""
Belief propagation on the map's hypergraph, with a flooding schedule, as the ldpc package runs it.

Call it as `bp(shots, prior=None, **settings)`. It runs on the CPU, eight shots at a time per core, or on a GPU
as `QLIFF_GPU` asks (float64 on CUDA, float32 on a Mac).

**Parameters**

- `max_iter` (int, default 100): the most rounds of messages. 0 uses the number of mechanisms, as ldpc does.
- `min_sum` (bool, default False): send min-sum messages in place of product-sum ones.

**Returns**

`Result`: predictions and logits. A logit is the log-odds that the observable flipped under
BP's marginals: infinite when BP is certain, 0 when its messages contradict each other.

**Example**

```python run
from qliff.codes import surface
from qliff.decoders import bp
from qliff.noise import Depolarize

shots = surface(3).memory(3).noise(Depolarize(0.01)).sample(1000, seed=1)
print(bp(shots, max_iter=30).fails)
```
"""

bposd = _Builtin("bposd")
"""
Belief propagation, then ordered-statistics decoding where BP's answer misses the syndrome.

It runs as the ldpc package's `BpOsdDecoder` with product-sum messages and the combination
sweep (`osd_cs`). Call it as `bposd(shots, prior=None, **settings)`.

**Parameters**

- `max_iter` (int, default 100): the most rounds of BP messages. 0 uses the number of mechanisms, as ldpc does.
- `osd_order` (int, default 7): the order of the combination sweep.

**Returns**

`Result`: predictions, no logits. A `Both` of them when `shots` is a `Both`.

**Example**

```python run
from qliff.codes import surface
from qliff.decoders import bposd
from qliff.noise import Depolarize

shots = surface(3).memory(3).noise(Depolarize(0.01)).sample(1000, seed=1)
print(bposd(shots, osd_order=4).fails)
```
"""

bplsd = _Builtin("bplsd")
"""
Belief propagation, then localized statistics decoding where BP's answer misses the syndrome.

It runs as the ldpc package's `BpLsdDecoder` with product-sum messages: the combination
sweep runs in each cluster on its own. Call it as `bplsd(shots, prior=None, **settings)`.

**Parameters**

- `max_iter` (int, default 100): the most rounds of BP messages. 0 uses the number of mechanisms, as ldpc does.
- `lsd_order` (int, default 0): the order of the combination sweep in each cluster.

**Returns**

`Result`: predictions, no logits. A `Both` of them when `shots` is a `Both`.

**Example**

```python run
from qliff.codes import surface
from qliff.decoders import bplsd
from qliff.noise import Depolarize

shots = surface(3).memory(3).noise(Depolarize(0.01)).sample(1000, seed=1)
print(bplsd(shots).fails)
```
"""

trellis = _Builtin("trellis")
"""
The trellis decoder of Google's tesseract-decoder: one sweep over the mechanisms that keeps the likeliest states.

A beam that never cuts is exact maximum likelihood. Call it as `trellis(shots, prior=None, **settings)`.

**Parameters**

- `beam` (int, default 1024): the states kept after each mechanism, 1 or more.

**Returns**

`Result`: predictions and logits, ln(P(flip) / P(no flip)) per observable.

**Raises**

- `QliffError`: `beam` is 0, or `prior` is a graphlike map (`dem.graphlike()`).

**Example**

```python run
from qliff.codes import surface
from qliff.decoders import trellis
from qliff.noise import Depolarize

shots = surface(3).memory(3).noise(Depolarize(0.01)).sample(1000, seed=1)
print(trellis(shots, beam=256).fails)
```
"""

tesseract = _Builtin("tesseract")
"""
A* search for the likeliest set of mechanisms on the map's hypergraph, as Google's tesseract-decoder runs it.

It runs the library's long-beam preset: beam climbing over the detector beam and several
detector orders. Call it as `tesseract(shots, prior=None, **settings)`.

**Parameters**

- `beam` (int, default 20): the detector beam, at most 65535. A node with more fired detectors
  than the fewest seen plus `beam` is dropped. Beam climbing tries each beam up to this one.
- `pqlimit` (int, default 1000000): the most nodes one search pushes. A shot with no answer by
  then reads as no flip.
- `orders` (int, default 21): the detector orders beam climbing tries, 1 to 65536.
- `soft` (bool, default False): also search the other class of each observable, to give logits.

**Returns**

`Result`: predictions, and logits when `soft=True`.

**Raises**

- `QliffError`: `beam` or `orders` is out of range, or `prior` is a graphlike map
  (`dem.graphlike()`).
- `Unsupported`: a mechanism flips more detectors than the search can hold.

**Example**

```python run
from qliff.codes import surface
from qliff.decoders import tesseract
from qliff.noise import Depolarize

shots = surface(3).memory(3).noise(Depolarize(0.01)).sample(1000, seed=1)
print(tesseract(shots, beam=40).fails)
```
"""

mld = _Builtin("mld")
"""
Exact maximum-likelihood decoding: it contracts the map's tensor network and picks the likeliest class.

It sweeps the mechanisms in one order and holds every open bond's weights, so it fits a small map only. Call it
as `mld(shots, prior=None)`: it has no settings of its own.

**Returns**

`Result`: predictions and logits, the log ratio of each observable's flip and no-flip weights.

**Raises**

- `Unsupported`: the sweep peaks past rank 24, or the map has more than 24 observables. Use
  `tn` for a map that peaks too high.
- `QliffError`: `prior` is a graphlike map (`dem.graphlike()`).

**Example**

```python run
from qliff.codes import surface
from qliff.decoders import mld
from qliff.noise import Depolarize

shots = surface(3).memory(3).noise(Depolarize(0.01)).sample(1000, seed=1)
print(mld(shots).fails)
```
"""

tn = _Builtin("tn")
"""
Tensor-network decoding: the sweep of `mld`, held as a matrix product state with its bonds cut at `max_bond`.

A larger `max_bond` is closer to exact and slower. Call it as `tn(shots, prior=None,
**settings)`.

**Parameters**

- `max_bond` (int, default 16): the largest bond the matrix product state keeps, 1 or more.

**Returns**

`Result`: predictions and logits, the log ratio of each observable's flip and no-flip weights.

**Raises**

- `QliffError`: `max_bond` is 0, or `prior` is a graphlike map (`dem.graphlike()`).
- `Unsupported`: the map has more than 24 observables.

**Example**

```python run
from qliff.codes import surface
from qliff.decoders import tn
from qliff.noise import Depolarize

shots = surface(3).memory(3).noise(Depolarize(0.01)).sample(1000, seed=1)
print(tn(shots, max_bond=8).fails)
```
"""

__all__ = [
    "Decoder",
    "Result",
    "uf",
    "mwpm",
    "correlated",
    "bp",
    "bposd",
    "bplsd",
    "trellis",
    "tesseract",
    "mld",
    "tn",
    "color",
    "coherent",
    "Window",
    "Stream",
]
