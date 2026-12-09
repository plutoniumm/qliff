"""
qliff: a Clifford stabilizer simulator with any noise, not only Pauli noise. Build a `Circuit`, attach noise with
`circuit.noise(...)`, sample it to get `Shots`, and give the shots to a decoder from `qliff.decoders`.

**Example**

```python run
from qliff import rate
from qliff.codes import surface
from qliff.decoders import mwpm
from qliff.noise import Depolarize

noisy = surface(3).memory(3, basis="Z").noise(Depolarize(0.01))
print(mwpm(noisy.sample(1000, seed=1)).rate, rate(noisy, shots=1000, seed=1))
```
"""

from . import _cpu

_cpu.load()  # the core build this CPU runs, before anything imports the core

from ._tune import load  # noqa: E402

load()  # `qliff tune`'s settings, before anything starts rayon's pool
from . import _core  # noqa: E402

_core.pool()

from . import codes, decoders, devices, errors, noise  # noqa: E402
from ._core import __version__  # noqa: E402
from ._status import status  # noqa: E402
from .both import Both  # noqa: E402
from .circuit import Circuit  # noqa: E402
from .dem import Dem  # noqa: E402
from .pauli import PauliString  # noqa: E402
from .rare import rare  # noqa: E402
from .shots import Shots, Truth  # noqa: E402
from .sim import Replay, Sim  # noqa: E402
from .simulator import Simulator, expectation  # noqa: E402
from .sweep import rate, sweep  # noqa: E402

__all__ = [
    "__version__",
    "status",
    "Circuit",
    "Shots",
    "Truth",
    "Sim",
    "Replay",
    "Both",
    "Dem",
    "Simulator",
    "PauliString",
    "expectation",
    "rate",
    "sweep",
    "rare",
    "noise",
    "codes",
    "devices",
    "decoders",
    "forensics",
    "errors",
]


def __getattr__(name: str):
    # `qliff.forensics` on first use: a plain `import qliff` stays light
    if name == "forensics":
        import importlib

        return importlib.import_module(f".{name}", __name__)
    raise AttributeError(f"module 'qliff' has no attribute {name!r}")
