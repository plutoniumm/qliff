"""
qliff's errors. A wrong argument raises `ValueError`, with a message of one line:
"{name} must {rule}, got {value!r}. {fix}".

**Example**

```python run
from qliff import Circuit

try:
    Circuit(2).CX(0, 0)
except ValueError as e:
    print(e)
```
"""

from ._core import QliffError, Unsupported

__all__ = ["QliffError", "Unsupported", "NoPrior", "unbuilt"]


class NoPrior(QliffError):
    """
    Raised when a decoder gets shots with no noise attached and no `prior=`.

    **Parameters**

    - `message` (str): what failed and the fix.

    **Example**

    ```python run
    from qliff.codes import surface
    from qliff.decoders import mwpm
    from qliff.errors import NoPrior

    try:
        mwpm(surface(3).memory(2, basis="Z").sample(10, seed=1))
    except NoPrior as e:
        print(e)
    ```
    """


def unbuilt(what: str, package: str):
    """
    Raise `Unsupported` for a part of qliff that is not built yet.

    **Parameters**

    - `what` (str): the part, as the user calls it.
    - `package` (str): the package that builds it.

    **Raises**

    - `Unsupported`: always.
    """
    raise Unsupported(f"{what} is not built yet (package {package!r}). Use another path for now.")
