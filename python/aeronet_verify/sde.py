"""Exact discretisation and likelihood machinery for linear SDEs  dx = A x dt + S dW.

All simulation here uses the exact (Van Loan) discrete transition, so there is no
Euler-Maruyama bias and no timestep-convergence error in the *sampled-data* model.
Convergence as dt -> 0 of the sampled-data KL to the continuous-time Girsanov KL is
a separate, testable property (see tests/test_verify_lrt.py).
"""

from __future__ import annotations

from typing import List, Tuple

import numpy as np
from scipy.linalg import cho_factor, cho_solve, expm


def van_loan(A: np.ndarray, Q: np.ndarray, dt: float) -> Tuple[np.ndarray, np.ndarray]:
    """Return (Ad, Qd) with Ad = expm(A dt) and Qd = int_0^dt e^{As} Q e^{A^T s} ds, Q = S S^T."""
    n = A.shape[0]
    M = np.zeros((2 * n, 2 * n))
    M[:n, :n] = -A
    M[:n, n:] = Q
    M[n:, n:] = A.T
    F = expm(M * dt)
    Ad = F[n:, n:].T
    Qd = Ad @ F[:n, n:]
    return Ad, 0.5 * (Qd + Qd.T)


def propagate_covariance(Ad: np.ndarray, Qd: np.ndarray, P0: np.ndarray, n_steps: int) -> List[np.ndarray]:
    """Covariance P_0..P_{n_steps} of the exact discrete model started from covariance P0."""
    out = [np.array(P0, dtype=float)]
    P = out[0]
    for _ in range(n_steps):
        P = Ad @ P @ Ad.T + Qd
        P = 0.5 * (P + P.T)
        out.append(P)
    return out


def _logdet(Q: np.ndarray) -> float:
    sign, val = np.linalg.slogdet(Q)
    if sign <= 0:
        raise np.linalg.LinAlgError("covariance is not positive definite")
    return float(val)


def sampled_kl(Ad0, Qd0, Ad1, Qd1, P_path: List[np.ndarray]) -> float:
    """KL(P0 || P1) of the sampled path x_0..x_N under zero-mean, same-initial-law models.

    P_path[n] is the state covariance at step n under hypothesis 0; the last entry is
    not used (KL sums over transitions n = 0..N-1). Closed form for Gaussian transitions:
      0.5 * [ tr(Q1^-1 Q0) - d + ln det Q1 - ln det Q0 + tr(D^T Q1^-1 D P_n) ],  D = Ad1 - Ad0.
    """
    d = Ad0.shape[0]
    Q1inv = np.linalg.inv(Qd1)
    D = Ad1 - Ad0
    const = float(np.trace(Q1inv @ Qd0)) - d + _logdet(Qd1) - _logdet(Qd0)
    W = D.T @ Q1inv @ D
    total = 0.0
    for P in P_path[:-1]:
        total += 0.5 * (const + float(np.trace(W @ P)))
    return total


def continuous_kl(A0: np.ndarray, A1: np.ndarray, Q: np.ndarray, P_path: List[np.ndarray], dt: float) -> float:
    """Girsanov KL(P0||P1) = 0.5 * int tr(dA^T Q^-1 dA P(t)) dt, trapezoid rule on P_path.

    Requires full-rank diffusion Q (otherwise path laws are mutually singular and KL = inf).
    """
    dA = A1 - A0
    W = dA.T @ np.linalg.inv(Q) @ dA
    vals = np.array([float(np.trace(W @ P)) for P in P_path])
    # ``trapezoid`` is the current NumPy spelling (2.x); ``trapz`` supports
    # the project's NumPy 1.26 minimum without changing the quadrature rule.
    integrate = np.trapezoid if hasattr(np, "trapezoid") else np.trapz
    return 0.5 * float(integrate(vals, dx=dt))


def _psd_sqrt(Q: np.ndarray) -> np.ndarray:
    w, V = np.linalg.eigh(Q)
    if w.min() <= 0:
        raise np.linalg.LinAlgError("covariance is not positive definite")
    return V * np.sqrt(w)


class GaussianTransition:
    """x' = Ad x + w, w ~ N(0, Qd). Vectorised over trials; precomputes factors."""

    def __init__(self, Ad: np.ndarray, Qd: np.ndarray):
        self.Ad, self.Qd = Ad, Qd
        self.L = _psd_sqrt(Qd)
        self._cho = cho_factor(Qd, lower=True)
        self.logdet = _logdet(Qd)

    def step(self, X: np.ndarray, rng: np.random.Generator) -> np.ndarray:
        Z = rng.standard_normal(X.shape)
        return X @ self.Ad.T + Z @ self.L.T

    def loglik(self, X: np.ndarray, Xn: np.ndarray) -> np.ndarray:
        """Per-trial log density of Xn given X (up to the common -d/2 ln 2pi constant, which cancels in ratios)."""
        R = Xn - X @ self.Ad.T
        sol = cho_solve(self._cho, R.T).T
        return -0.5 * (np.einsum("ij,ij->i", R, sol) + self.logdet)
