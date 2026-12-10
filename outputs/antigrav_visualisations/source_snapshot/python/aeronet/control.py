"""Control synthesis: pole placement, LQR, and closed-loop spectral abscissa."""

import numpy as np
from scipy import linalg
from scipy.signal import place_poles


def place_poles_gain(A: np.ndarray, B: np.ndarray, poles: np.ndarray) -> np.ndarray:
    A = np.asarray(A, dtype=float)
    B = np.asarray(B, dtype=float)
    poles = np.asarray(poles, dtype=complex)
    if A.ndim != 2 or A.shape[0] != A.shape[1]:
        raise ValueError("A must be a square 2D matrix.")
    n = A.shape[0]
    if B.ndim != 2 or B.shape[0] != n:
        raise ValueError("B row count must match A.")
    if len(poles) != n:
        raise ValueError("Number of poles must equal state dimension n.")

    e_last = np.zeros((n, 1))
    e_last[-1, 0] = 1.0
    if B.shape == (n, 1) and np.allclose(A, np.diag(np.ones(n - 1), 1)) and np.allclose(B, e_last):
        return np.real(np.poly(poles)[1:][::-1]).reshape(1, n)
    return place_poles(A, B, poles).gain_matrix


def lqr_gain(A: np.ndarray, B: np.ndarray, Q: np.ndarray, R: np.ndarray) -> np.ndarray:
    P = linalg.solve_continuous_are(A, B, Q, R)
    return linalg.solve(R, B.T @ P)


def spectral_abscissa(A: np.ndarray) -> float:
    return float(np.max(np.real(linalg.eigvals(A))))
