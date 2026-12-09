"""
Rewrite any Clifford circuit to lower its output error, scored on the circuit itself. Each rewrite takes
`(circuit, noise=None)`, scores the circuit under its own noise plus `noise`, and returns `(circuit, report)`.

**Example**

```python run
from qliff import Circuit
from qliff.forensics.rewrite import equivalent, resynth

c = Circuit(2).H(0).S(0).H(0).S(0).CX(0, 1).CX(0, 1).CX(0, 1).M(0, 1)
better, report = resynth(c)
print(report.before.two, report.after.two, equivalent(c, better))
```
"""

from .echo import echo
from .extra import Added, extra, seat
from .leak import leak
from .moves import moves
from .resynth import resynth
from .score import Rates, Score, confirm, law, score
from .search import Annealed, anneal, equivalent
from .twirl import twirl

__all__ = ["resynth", "anneal", "extra", "echo", "twirl", "leak", "moves", "seat"]
__all__ += ["score", "confirm", "equivalent", "law", "Score", "Rates", "Annealed", "Added"]
