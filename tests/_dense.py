import math

import numpy as np

I = np.eye(2, dtype=complex)
X = np.array([[0, 1], [1, 0]], dtype=complex)
Y = np.array([[0, -1j], [1j, 0]], dtype=complex)
Z = np.array([[1, 0], [0, -1]], dtype=complex)
H = (X + Z) / math.sqrt(2)
S = np.diag([1, 1j]).astype(complex)


def _rot(pauli: np.ndarray, t: float) -> np.ndarray:
    return math.cos(t / 2) * I - 1j * math.sin(t / 2) * pauli


def rx(t: float) -> np.ndarray:
    return _rot(X, t)


def ry(t: float) -> np.ndarray:
    return _rot(Y, t)


def rz(t: float) -> np.ndarray:
    return _rot(Z, t)


CX = np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1], [0, 0, 1, 0]], dtype=complex)


def rzz(t: float) -> np.ndarray:
    return math.cos(t / 2) * np.eye(4) - 1j * math.sin(t / 2) * np.kron(Z, Z)


def expect(psi: np.ndarray, *paulis: np.ndarray) -> float:
    op = paulis[0]
    for p in paulis[1:]:
        op = np.kron(op, p)

    return float(np.real(psi.conj() @ op @ psi))
