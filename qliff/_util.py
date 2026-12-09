from __future__ import annotations

import functools
import math
from collections.abc import Iterable, Sized

import numpy as np

from ._core import __version__

DOCS = f"https://qliff.dev/{'.'.join(__version__.split('.')[:2])}/"

# a rate this far outside [0, 1] is float rounding, not a mistake
_TOL = 1e-12


class Check:
    """
    Argument checks. Each raises ValueError as one line: "{name} must {rule}, got {value!r}. {fix}".
    """

    @staticmethod
    def fail(name: str, must: str, value: object, fix: str = "") -> None:
        tail = f" {fix}" if fix else ""
        raise ValueError(f"{name} must {must}, got {value!r}.{tail}")

    @staticmethod
    def one_of(value: object, name: str, allowed: Iterable, fix: str = "") -> None:
        options = tuple(allowed)
        if value not in options:
            listed = ", ".join(repr(o) for o in options)
            if not fix and name.isidentifier():
                fix = f"Pass {name}={options[0]!r}."
            Check.fail(name, f"be one of {listed}", value, fix)

    @staticmethod
    def number(value: object, name: str, fix: str = "") -> float:
        try:
            v = float(value)
        except (TypeError, ValueError):
            v = math.nan

        if not math.isfinite(v):
            Check.fail(name, "be a finite number", value, fix)

        return v

    @staticmethod
    def prob(value: object, name: str, fix: str = "") -> float:
        v = Check.number(value, name, fix)
        if not -_TOL <= v <= 1.0 + _TOL:
            if not fix and name.isidentifier():
                fix = f"Pass {name}=1 or less." if v > 1 else f"Pass {name}=0 or more."
            Check.fail(name, "be a probability from 0 to 1", value, fix)

        return min(max(v, 0.0), 1.0)

    @staticmethod
    def at_least(value: object, name: str, low: float, fix: str = "") -> float:
        v = Check.number(value, name, fix)
        if v < low:
            if not fix and name.isidentifier():
                fix = f"Pass {name}={low:g} or more."
            Check.fail(name, f"be at least {low:g}", value, fix)

        return v

    @staticmethod
    def count(items: Sized, want: int, name: str, fix: str = "") -> None:
        if len(items) != want:
            Check.fail(
                name,
                f"have {want} {'entry' if want == 1 else 'entries'}",
                len(items),
                fix,
            )

    @staticmethod
    def nonempty(items: Sized, name: str, fix: str = "") -> None:
        if not len(items):
            Check.fail(name, "have at least one entry", items, fix)

    @staticmethod
    def qubits(targets: Iterable[int], n: int, name: str = "qubit", fix: str = "") -> None:
        for q in targets:
            if not 0 <= q < n:
                Check.fail(name, f"be from 0 to {n - 1}", q, fix)

    @staticmethod
    def pairs(targets: tuple[int, ...], name: str, fix: str = "") -> None:
        if len(targets) % 2:
            Check.fail(name, "take (control, target) pairs", targets, fix)

        for a, b in zip(targets[::2], targets[1::2]):
            if a == b:
                Check.fail(name, "act on two different qubits", (a, b), fix)

    @staticmethod
    def pauli(circuit: object, name: str, fix: str = "") -> None:
        bad = circuit.nonpauli()
        if bad is not None:
            Check.fail(name, "have only Pauli noise", bad, fix)


def see(page: str) -> str:
    """
    The sentence that ends a message whose fix needs more than its line, space first: "Pass reach=4." +
    see("devices#place-a-circuit").
    """
    path, anchor = page.split("#")

    return f" See {DOCS}{path}.html#{anchor}"


def matmul(*factors) -> np.ndarray:
    """
    The product of `factors`, left to right, without numpy's false warnings. Accelerate (numpy's BLAS on a Mac) leaves
    the divide, overflow and invalid flags set after products of finite floats.
    """
    # a real overflow is as quiet: rates and weights are bounded, and callers check results
    with np.errstate(divide="ignore", over="ignore", invalid="ignore"):
        return functools.reduce(np.matmul, factors)


def intp(a) -> np.ndarray:
    """
    `a` as numpy's index integers: np.repeat, np.bincount and reduceat take no int64 where intp is int32 (Pyodide).
    """
    return np.asarray(a).astype(np.intp, copy=False)
