"""
Find the faults of any noisy Clifford circuit and what they cost. The tools read only the circuit's detectors,
observables, and noise, and count its leaks as faults too.

**Example**

```python run
from qliff.codes import repetition
from qliff.forensics.faults import distance
from qliff.noise import Depolarize, Readout

memory = repetition(3).memory(2).noise(Depolarize(1e-3) + Readout(1e-3))
print({basis: found.weight for basis, found in distance(memory).items()})
```
"""

from .diagnose import Scale, diagnose, sources
from .distance import distance, explain
from .leaks import Leaks, leaks
from .malignant import Budget, budget, malignant

__all__ = ["distance", "explain", "leaks", "Leaks", "malignant", "budget", "Budget", "diagnose", "sources", "Scale"]
