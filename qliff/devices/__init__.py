"""
Device models: a `Device` is a `Noise` with a chip's own numbers per qubit and pair, its couplers and its gate times.

qliff ships no calibrations: build a device from your own numbers, or read one from its number file with `Device.load`.

```python run
from qliff import Circuit
from qliff.devices import Device
from qliff.noise import Depolarize, Readout
from qliff.noise.base import Layout

line = Device(Depolarize(1e-4, {(0, 1): 3e-3, (1, 2): 5e-3}), Readout(0.01, 0.03), name="lab.line3",
              layout=Layout(3, [(0, 1), (1, 2)]), source="our calibration", date="2026-11-14")
c = Circuit(2).H(0).CX(0, 1).M(0, 1)
print(c.noise(line).sample(1000, seed=1).counts())
```
"""

from .base import Device

__all__ = ["Device"]
