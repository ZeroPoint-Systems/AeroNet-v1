"""System identification estimators: SVD-based OLS/ridge regression and recursive least squares."""

import numpy as np
from scipy import linalg


def ols_fit(X: np.ndarray, Y: np.ndarray) -> np.ndarray:
    W, _, _, _ = linalg.lstsq(X, Y)
    return W


def ridge_fit(X: np.ndarray, Y: np.ndarray, lam: float = 1e-3) -> np.ndarray:
    """SVD-based ridge regression avoiding normal-equation condition-number squaring."""
    if lam < 0.0:
        raise ValueError("Regularisation parameter lam must be non-negative.")
    U, s, Vt = linalg.svd(X, full_matrices=False)
    filt = s / (s ** 2 + lam)
    if Y.ndim == 1:
        return Vt.T @ (filt * (U.T @ Y))
    return Vt.T @ (filt[:, None] * (U.T @ Y))


def rls_update(w: np.ndarray, P: np.ndarray, phi: np.ndarray, y: float,
               forgetting: float = 1.0) -> tuple[np.ndarray, np.ndarray]:
    """Single-step recursive least squares update with forgetting factor."""
    if not (0.0 < forgetting <= 1.0):
        raise ValueError("Forgetting factor must lie in (0, 1].")
    phi = phi.reshape(-1, 1)
    denom = forgetting + float((phi.T @ P @ phi).item())
    if denom <= 1e-15:
        raise ValueError("Singular RLS denominator.")
    gain = (P @ phi) / denom
    err = y - float((phi.T @ w).item())
    w_new = w + gain.ravel() * err
    P_new = (P - gain @ phi.T @ P) / forgetting
    return w_new, P_new
