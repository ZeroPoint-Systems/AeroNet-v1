"""Optimal Experiment Design, Self-Normalised Martingale Bounds, and SINDy.

Provides:
  - D-optimal, A-optimal, and E-optimal multisine excitation synthesis for LTI systems.
  - Self-normalised martingale confidence ellipsoid radii (Abbasi-Yadkori / Pena-Klass-Lai).
  - Sequentially Thresholded Least Squares (STLSQ / SINDy) for nonlinear dynamics.
"""

from __future__ import annotations

import numpy as np
from scipy import linalg, optimize


def steady_state_multisine_gramian(
    A: np.ndarray,
    B: np.ndarray,
    amplitudes: np.ndarray,
    freqs: np.ndarray,
) -> np.ndarray:
    """Compute steady-state state covariance Sigma_x under multisine input u(t)=sum a_k sin(w_k t)."""
    n = A.shape[0]
    I_n = np.eye(n, dtype=complex)
    Sigma_x = np.zeros((n, n), dtype=float)
    for amp, w in zip(amplitudes, freqs):
        H = np.linalg.solve(1j * w * I_n - A, B)
        Sigma_x += 0.5 * (amp ** 2) * np.real(H @ H.conj().T)
    return 0.5 * (Sigma_x + Sigma_x.T)


def synthesize_optimal_multisine(
    A: np.ndarray,
    B: np.ndarray,
    freqs: np.ndarray,
    power_budget: float = 1.0,
    criterion: str = "D",
    reg: float = 1e-8,
) -> tuple[np.ndarray, np.ndarray]:
    """Synthesise power-constrained multisine amplitudes optimising D-, A-, or E-criterion.

    Returns (optimal_amplitudes, resulting_state_gramian).
    """
    m = len(freqs)
    if m == 0:
        raise ValueError("freqs must be non-empty")

    # Parameterise amplitudes on sphere ||a||_2^2 = power_budget via softmax weights
    def weights_to_amps(z: np.ndarray) -> np.ndarray:
        e = np.exp(z - np.max(z))
        p = e / np.sum(e)
        return np.sqrt(power_budget * p)

    n = A.shape[0]
    I_reg = reg * np.eye(n)

    def objective(z: np.ndarray) -> float:
        amps = weights_to_amps(z)
        S = steady_state_multisine_gramian(A, B, amps, freqs) + I_reg
        evals = np.linalg.eigvalsh(S)
        evals = np.maximum(evals, 1e-14)
        if criterion == "D":
            return -float(np.sum(np.log(evals)))
        if criterion == "A":
            return float(np.sum(1.0 / evals))
        if criterion == "E":
            return -float(evals[0])
        raise ValueError(f"Unknown criterion {criterion!r}; expected 'D', 'A', or 'E'")

    res = optimize.minimize(objective, np.zeros(m), method="BFGS")
    amps_opt = weights_to_amps(res.x)
    gram_opt = steady_state_multisine_gramian(A, B, amps_opt, freqs)
    return amps_opt, gram_opt


def self_normalized_confidence_radius(
    V_t: np.ndarray,
    lam: float,
    sigma_w: float,
    delta: float = 0.05,
    theta_norm_bound: float = 5.0,
) -> float:
    """Compute Abbasi-Yadkori / Pena-Klass-Lai self-normalised ellipsoid radius beta_t.

    Guarantees ||theta_hat - theta*||_{V_t} <= beta_t with probability >= 1 - delta.
    """
    d = V_t.shape[0]
    V_reg = 0.5 * (V_t + V_t.T)
    sign, logdet_V = np.linalg.slogdet(V_reg)
    if sign <= 0:
        raise ValueError("V_t must be strictly positive definite")
    logdet_V0 = d * np.log(lam)
    inside = max(0.0, 0.5 * (logdet_V - logdet_V0) + np.log(1.0 / delta))
    return float(sigma_w * np.sqrt(2.0 * inside) + np.sqrt(lam) * theta_norm_bound)


def sindy_stlsq(
    X: np.ndarray,
    dX: np.ndarray,
    threshold: float = 0.05,
    poly_order: int = 2,
    include_trig: bool = False,
    max_iter: int = 10,
) -> tuple[np.ndarray, list[str]]:
    """Sequentially Thresholded Least Squares (SINDy) for dx/dt = Theta(x) Xi."""
    n_samples, n_vars = X.shape
    cols = [np.ones(n_samples)]
    names = ["1"]

    for i in range(n_vars):
        cols.append(X[:, i])
        names.append(f"x{i}")

    if poly_order >= 2:
        for i in range(n_vars):
            for j in range(i, n_vars):
                cols.append(X[:, i] * X[:, j])
                names.append(f"x{i}*x{j}")

    if include_trig:
        for i in range(n_vars):
            cols.append(np.sin(X[:, i]))
            names.append(f"sin(x{i})")
            cols.append(np.cos(X[:, i]))
            names.append(f"cos(x{i})")

    Theta = np.column_stack(cols)
    Xi, _, _, _ = linalg.lstsq(Theta, dX)
    n_targets = dX.shape[1]

    for _ in range(max_iter):
        small = np.abs(Xi) < threshold
        Xi[small] = 0.0
        for col_idx in range(n_targets):
            active = ~small[:, col_idx]
            if np.any(active):
                Xi[active, col_idx], _, _, _ = linalg.lstsq(Theta[:, active], dX[:, col_idx])

    return Xi, names
