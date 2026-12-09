"""
Quantum error-correcting codes and their memory experiments. A code factory such as `surface(3)` takes no noise
and no basis, and `code.memory(rounds)` gives the memory experiment in both logical bases, as a `Both` of circuits.

**Example**

```python run
from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import Depolarize

shots = surface(3).memory(3).noise(Depolarize(0.01)).sample(1000, seed=1)
print(mwpm(shots).fails)
```
"""

from .adapt import Adaptive, Env, PathShots, Seen
from .base import Code
from .families import (
    bacon_shor,
    bivariate_bicycle,
    from_gauges,
    from_stabilisers,
    hex_color,
    hypergraph_product,
    kagome,
    triangular,
)
from . import surgery
from .magic import cultivate, inject, magic_error
from .stack import Varying, cdsc, stack
from .surface import repetition, surface, toric

__all__ = [
    "Code",
    "surface",
    "repetition",
    "toric",
    "cdsc",
    "stack",
    "Varying",
    "Env",
    "Adaptive",
    "Seen",
    "PathShots",
    "surgery",
    "inject",
    "cultivate",
    "magic_error",
    "hex_color",
    "triangular",
    "kagome",
    "bacon_shor",
    "hypergraph_product",
    "bivariate_bicycle",
    "from_stabilisers",
    "from_gauges",
]
