"""Robustness and vulnerability analysis: refined stability radii and guarded invariant indices."""

import numpy as np
from scipy import linalg, optimize


def row_stability_radius(A_cl: np.ndarray, row_idx: int,
                         w_grid: np.ndarray | None = None) -> float:
    """Compute row-wise complex stability radius with Brent local refinement around grid peak."""
    if w_grid is None:
        w_grid = np.concatenate([[0.0], np.geomspace(1e-3, 500.0, 1500)])
    n = A_cl.shape[0]
    e_k = np.zeros(n)
    e_k[row_idx] = 1.0
    I_n = np.eye(n, dtype=complex)

    def eval_norm(w: float) -> float:
        return float(linalg.norm(linalg.solve(1j * w * I_n - A_cl, e_k), 2))

    vals = np.array([eval_norm(float(w)) for w in w_grid])
    idx = int(np.argmax(vals))
    mx = float(vals[idx])
    if 0 < idx < len(w_grid) - 1:
        res = optimize.minimize_scalar(
            lambda w: -eval_norm(float(w)),
            bounds=(float(w_grid[idx - 1]), float(w_grid[idx + 1])),
            method="bounded",
        )
        mx = max(mx, float(-res.fun))
    return 1.0 / mx if mx > 0.0 else np.inf


def unstructured_stability_radius(A_cl: np.ndarray,
                                  w_grid: np.ndarray | None = None) -> float:
    if w_grid is None:
        w_grid = np.concatenate([[0.0], np.geomspace(1e-3, 500.0, 1500)])
    n = A_cl.shape[0]
    I_n = np.eye(n, dtype=complex)

    def min_sv(w: float) -> float:
        return float(linalg.svdvals(1j * w * I_n - A_cl)[-1])

    vals = np.array([min_sv(float(w)) for w in w_grid])
    idx = int(np.argmin(vals))
    mn = float(vals[idx])
    if 0 < idx < len(w_grid) - 1:
        res = optimize.minimize_scalar(
            lambda w: min_sv(float(w)),
            bounds=(float(w_grid[idx - 1]), float(w_grid[idx + 1])),
            method="bounded",
        )
        mn = min(mn, float(res.fun))
    return mn


def modal_vulnerability_index(A_cl: np.ndarray, Deltas: list[np.ndarray],
                              F_ol: np.ndarray, min_biorthog: float = 1e-8) -> float:
    """Theorem AN-T5: GL_n x GL_p-invariant Modal Vulnerability Index (guarded for defective modes)."""
    n = A_cl.shape[0]
    p = len(Deltas)
    evals, L, R = linalg.eig(A_cl, left=True, right=True)
    for i in range(n):
        for j in range(i + 1, n):
            if abs(evals[i] - evals[j]) < 1e-8:
                raise ValueError("Repeated eigenvalues detected; modal sensitivity is ill-defined.")
    G_mod = np.zeros((p, p), dtype=complex)
    for m in range(n):
        if abs(np.real(evals[m])) < 1e-12:
            raise ValueError("Marginally stable eigenvalue detected; G_modal diverges.")
        lm = L[:, m].conj()
        rm = R[:, m]
        ov = lm @ rm
        if abs(ov) < min_biorthog:
            raise ValueError("Near-defective eigenvector pair detected in modal_vulnerability_index.")
        lm = lm / ov
        s_vec = np.array([lm @ D @ rm for D in Deltas])
        G_mod += np.outer(s_vec.conj(), s_vec) / (np.abs(np.real(evals[m])) ** 2)
    G_mod = np.real(G_mod)
    return float(np.max(np.real(linalg.eigvals(linalg.solve(F_ol, G_mod)))))


def resolvent_vulnerability_index(A_cl: np.ndarray, Deltas: list[np.ndarray],
                                  F_ol: np.ndarray,
                                  w_grid: np.ndarray | None = None) -> float:
    if w_grid is None:
        w_grid = np.concatenate([[0.0], np.geomspace(1e-2, 200.0, 400)])
    n = A_cl.shape[0]
    I_n = np.eye(n, dtype=complex)
    v_max = 0.0
    for w in w_grid:
        R_w = linalg.inv(1j * w * I_n - A_cl)
        M = np.column_stack([(R_w @ D).ravel() for D in Deltas])
        G_w = np.real(M.conj().T @ M)
        v_max = max(v_max, float(np.max(np.real(linalg.eigvals(linalg.solve(F_ol, G_w))))))
    return v_max
