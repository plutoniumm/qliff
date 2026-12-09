"""
Read a circuit's faults and rewrite it. `detect` puts a detector on each parity a circuit fixes, `faults` finds the
faults that matter, and `rewrite` gives a circuit with the same results and fewer gates or a lower logical error.

**Example**

```python run
from qliff import Circuit
from qliff.forensics import detect

circuit = detect(Circuit(3).H(0).CX(0, 1).CX(1, 2).M(0, 1, 2))
print(circuit.detectors)
```
"""

from . import faults
from ._parity import detect

__all__ = ["detect", "faults"]
