"""
Noise pieces you attach to a circuit with `circuit.noise(...)`. A `Noise` is a sum of pieces, and you can use a
piece alone, drop it from a sum, or give it new numbers.

```python run
from qliff import Circuit
from qliff.noise import Depolarize, Readout

c = Circuit(1).X(0).M(0)
noise = Depolarize(0.01) + Readout(0.05)
print(c.noise(noise).sample(1000, seed=1).counts())
print(c.noise(noise.without("readout")).sample(1000, seed=1).counts())
```

To write your own piece, subclass `Piece` and see `qliff.noise.base` and `qliff.noise.channel`.
"""

from .base import Modifier, Noise, Piece
from .correlated import Level
from .crosstalk import Crosstalk
from .damping import AD, GAD
from .drift import Clock, Detune, Drift
from .leakage import Coupler, Leakage
from .loss import Loss
from .off import Dead, Off
from .pauli import SI1000, Dephase, Depolarize, Flipped, Pauli
from .readout import Readout
from .reset import Reset
from .rotation import ZZ, Stark, Turn

__all__ = [
    "Flipped",
    "AD",
    "GAD",
    "Dephase",
    "Depolarize",
    "Pauli",
    "Readout",
    "Reset",
    "Leakage",
    "Coupler",
    "Loss",
    "Off",
    "Crosstalk",
    "Dead",
    "Drift",
    "Clock",
    "Detune",
    "ZZ",
    "Stark",
    "Turn",
    "Level",
    "SI1000",
    "Noise",
    "Piece",
    "Modifier",
]
