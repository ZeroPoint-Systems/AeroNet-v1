"""Information engine: Fisher information, Girsanov KL bounds, and cooperative FIM."""

from math import comb
import numpy as np
from scipy import linalg


def fisher_information_matrix(X: np.ndarray, sigma_w: float = 1.0) -> np.ndarray:
    return (X.T @ X) / (sigma_w ** 2)


def vieta_routh_threshold(r: int, k: int, j: int, omega_c: float) -> float:
    """Sufficient Vieta-Routh destabilisation threshold for upper-triangular (k, j), j > k.

    Returns C(r, j-1-k) * omega_c**-(j-1-k). Perturbing entry (k, j) by -eps with
    eps >= this value destabilises the repeated-pole closed loop (spectral
    abscissa >= 0). This is a SUFFICIENCY bound, not an exact threshold.

    Numerical check (audit 2026-12-07, repeated poles at -omega_c, negative
    perturbation sign): the true minimal destabilising eps is <= this value in
    every case tested. It equals it for k in {0, 1} with j = k + 1, but is
    strictly smaller otherwise, including j = k + 1 when k = r - 2 (ratio 0.8 at
    r = 4, 0.64 at r = 5 for k = r - 2). Do not describe it as exact.
    """
    if not (0 <= k < j < r):
        raise ValueError("Requires 0 <= k < j < r.")
    m = j - 1 - k
    return float(comb(r, m) * (omega_c ** (-m)))


def girsanov_kl_rate(Sigma_w: np.ndarray, Delta_A: np.ndarray, Sigma_x: np.ndarray) -> float:
    """Coordinate-invariant unit-time KL rate 0.5 * Tr(Sigma_w^{-1} Delta_A Sigma_x Delta_A^T)."""
    return 0.5 * float(np.trace(linalg.solve(Sigma_w, Delta_A @ Sigma_x @ Delta_A.T)))


def minimax_horizon_lower_bound(r: int, k: int, omega_c: float, sigma_w: float,
                                v_r1: float, delta: float) -> float:
    """Theorem AN-T2: minimum required horizon T for (omega_c, delta)-PAC static control.

    T * v^2 >= 2 sigma_w^2 log(1/(4 delta)) / eps^2, with eps the Vieta threshold
    C(r, r-2-k) * omega_c**-(r-2-k). Equivalently the right-hand side grows like
    omega_c**(2(r-2-k)) / C(r, r-2-k)**2 (omega_c in the NUMERATOR). Derivation:
    Girsanov gives KL = eps^2 T v^2 / (2 sigma_w^2); Bretagnolle-Huber gives
    error >= (1/4) exp(-KL), so error <= delta forces KL >= log(1/(4 delta)).
    Requires sigma_w > 0 on the perturbed row (otherwise the path laws are
    mutually singular and the bound is vacuous).
    """
    if not (0.0 < delta < 0.25):
        raise ValueError("Requires delta in (0, 0.25).")
    if not (sigma_w > 0.0 and v_r1 > 0.0):
        raise ValueError("Requires sigma_w > 0 and v_r1 > 0.")
    eps = vieta_routh_threshold(r, k, r - 1, omega_c)
    return float((2.0 * (sigma_w ** 2) * np.log(1.0 / (4.0 * delta))) / ((v_r1 ** 2) * (eps ** 2)))


def cooperative_fim_correlated(M: int, rho: float, F_single: np.ndarray) -> np.ndarray:
    """Theorem MA-T2: collective Fisher information under equicorrelated noise rho.

    Valid for identical excitation across agents. The equicorrelation matrix
    (1-rho) I + rho 11^T is positive definite iff -1/(M-1) < rho < 1 (any rho
    for M = 1). Negative rho is admissible and yields factor > M.
    """
    if M < 1:
        raise ValueError("Requires M >= 1.")
    if M > 1 and not (-1.0 / (M - 1.0) < rho < 1.0):
        raise ValueError("Requires -1/(M-1) < rho < 1 for positive-definite correlation.")
    if M == 1 and not (rho < 1.0):
        raise ValueError("Requires rho < 1.")
    factor = M / (1.0 + (M - 1.0) * rho)
    return factor * F_single
