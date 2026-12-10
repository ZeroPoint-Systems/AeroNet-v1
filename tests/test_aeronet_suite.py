"""Comprehensive unit, property, regression, and integration tests for AeroNet."""

import os
import subprocess
import sys
import numpy as np
import pytest
from scipy import linalg

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "python")))

from aeronet import (
    integrator_chain,
    aeroelastic_two_mode,
    multirotor_lateral_chain,
    rotary_inverted_pendulum,
    controllability_matrix,
    ols_fit,
    ridge_fit,
    rls_update,
    girsanov_kl_rate,
    minimax_horizon_lower_bound,
    vieta_routh_threshold,
    cooperative_fim_correlated,
    place_poles_gain,
    lqr_gain,
    spectral_abscissa,
    row_stability_radius,
    modal_vulnerability_index,
    resolvent_vulnerability_index,
    graph_laplacian,
    simulate_swarm,
    evaluate_swarm_robustness,
)
from aeronet.safety import analytical_cbf_filter
from aeronet.cpp_bridge import (
    cpp_core_available,
    cpp_girsanov_kl_rate,
    cpp_row_stability_radius,
    cpp_spectral_abscissa,
)
from aeronet.experiment_design import (
    self_normalized_confidence_radius,
    sindy_stlsq,
    synthesize_optimal_multisine,
)


def test_canonical_and_physical_models():
    sys_r4 = integrator_chain(4)
    assert np.linalg.matrix_rank(controllability_matrix(sys_r4.A, sys_r4.B)) == 4
    sys_quad = multirotor_lateral_chain()
    assert np.linalg.matrix_rank(controllability_matrix(sys_quad.A, sys_quad.B)) == 4
    sys_pend = rotary_inverted_pendulum()
    assert np.linalg.matrix_rank(controllability_matrix(sys_pend.A, sys_pend.B)) == 4
    assert spectral_abscissa(sys_pend.A) > 0.0


def test_property_similarity_and_girsanov_invariance():
    rng = np.random.default_rng(11)
    sys_r4 = integrator_chain(4)
    T = rng.normal(size=(4, 4))
    sys_t = sys_r4.transform(T)
    K = place_poles_gain(sys_r4.A, sys_r4.B, np.array([-2.0, -2.5, -3.0, -3.5]))
    A_cl = sys_r4.A - sys_r4.B @ K
    A_cl_t = T @ A_cl @ linalg.inv(T)
    assert abs(spectral_abscissa(A_cl) - spectral_abscissa(A_cl_t)) < 1e-10

    M1 = rng.normal(size=(4, 4))
    M2 = rng.normal(size=(4, 4))
    Sw = M1.T @ M1 + 0.1 * np.eye(4)
    Sx = M2.T @ M2 + 0.1 * np.eye(4)
    dA = rng.normal(size=(4, 4))
    kl0 = girsanov_kl_rate(Sw, dA, Sx)
    kl_t = girsanov_kl_rate(T @ Sw @ T.T, T @ dA @ linalg.inv(T), T @ Sx @ T.T)
    assert abs(kl0 - kl_t) / kl0 < 1e-12


def test_modal_vulnerability_invariance():
    rng = np.random.default_rng(22)
    sys_r4 = integrator_chain(4)
    K = place_poles_gain(sys_r4.A, sys_r4.B, np.array([-4.0, -5.0, -6.0, -7.0]))
    A_cl = sys_r4.A - sys_r4.B @ K
    Deltas = [np.eye(4)[1:2].T @ np.eye(4)[j:j+1] for j in range(4)]
    M = rng.normal(size=(4, 4))
    F_ol = M.T @ M + 0.05 * np.eye(4)
    v0 = modal_vulnerability_index(A_cl, Deltas, F_ol)

    T = rng.normal(size=(4, 4))
    P = rng.normal(size=(4, 4))
    T_inv = linalg.inv(T)
    Deltas_TP = [sum(P[i, j] * (T @ Deltas[i] @ T_inv) for i in range(4)) for j in range(4)]
    v_tp = modal_vulnerability_index(T @ A_cl @ T_inv, Deltas_TP, P.T @ F_ol @ P)
    assert abs(v0 - v_tp) / v0 < 1e-6


def test_regression_vieta_routh_and_resolvent_bound():
    wc = 3.0
    for r in [2, 3, 4, 5]:
        sys_r = integrator_chain(r)
        K_rep = place_poles_gain(sys_r.A, sys_r.B, -wc * np.ones(r))
        A_cl = sys_r.A - sys_r.B @ K_rep
        for k in range(r - 1):
            for j in range(k + 1, r):
                eps = vieta_routh_threshold(r, k, j, wc)
                E = np.zeros((r, r))
                E[k, j] = -1.01 * eps
                assert spectral_abscissa(A_cl + E) > 0.0

    # Exact ratio 1.0000 between V_Hinf^{-1/2} and r_C^{(1)}
    sys_r4 = integrator_chain(4)
    K4 = place_poles_gain(sys_r4.A, sys_r4.B, -4.0 * np.array([1.0, 1.2, 1.5, 1.8]))
    A_cl4 = sys_r4.A - sys_r4.B @ K4
    Deltas = [np.outer(np.eye(4)[1], np.eye(4)[j]) for j in range(4)]
    v_hinf = resolvent_vulnerability_index(A_cl4, Deltas, np.eye(4))
    r1 = row_stability_radius(A_cl4, 1)
    assert abs(r1 - (1.0 / np.sqrt(v_hinf))) / r1 < 1e-3


def test_regression_aeroelastic_collapse():
    sys_ae = aeroelastic_two_mode(omega_f=8.0, zeta=0.02)
    r_at_2 = row_stability_radius(sys_ae.A - sys_ae.B @ np.array([[4.0, 2.8, 0.0, 0.0]]), 1)
    r_at_8 = row_stability_radius(sys_ae.A - sys_ae.B @ np.array([[64.0, 11.2, 0.0, 0.0]]), 1)
    assert r_at_2 > 2.4 and r_at_8 < 0.8


def test_identification_and_rls():
    rng = np.random.default_rng(7)
    X = rng.normal(size=(200, 3))
    w_true = np.array([1.5, -2.0, 0.5])
    y = X @ w_true
    assert np.allclose(ols_fit(X, y), w_true, atol=1e-10)
    assert np.allclose(ridge_fit(X, y, 1e-8), w_true, atol=1e-7)
    w_rls = np.zeros(3)
    P = 100.0 * np.eye(3)
    for i in range(len(X)):
        w_rls, P = rls_update(w_rls, P, X[i], y[i])
    # Exact algebraic equivalence: RLS with P0 = (1/lam)*I equals ridge_fit(X, y, lam).
    assert np.allclose(w_rls, ridge_fit(X, y, 0.01), atol=1e-10)


def test_swarm_consensus_cbf_and_correlated_fim():
    A_2d = np.array([[0, 1, 0, 0], [0, 0, 0, 0], [0, 0, 0, 1], [0, 0, 0, 0]], dtype=float)
    B_2d = np.array([[0, 0], [1, 0], [0, 0], [0, 1]], dtype=float)
    K_2d = np.array([[4, 3, 0, 0], [0, 0, 4, 3]], dtype=float)
    adj = np.ones((4, 4)) - np.eye(4)
    L = graph_laplacian(adj)
    offs = [np.array([0, 0, 0, 0.]), np.array([2, 0, 0, 0.]), np.array([0, 0, 2, 0.]), np.array([2, 0, 2, 0.])]
    x0s = [o + np.array([0.4 * (i - 1.5), 0, -0.3 * i, 0]) for i, o in enumerate(offs)]
    res = simulate_swarm([A_2d]*4, [B_2d]*4, [K_2d]*4, x0s, offs, L, coupling_gain=0.3,
                         dt=0.01, steps=600, min_safe_dist=0.5, cbf_gain=2.0, packet_loss_prob=0.05)
    assert res["final_formation_rmse"] < 0.05
    assert res["safety_violations"] == 0

    rob = evaluate_swarm_robustness([A_2d]*4, [B_2d]*4, [K_2d]*4, L, coupling_gain=0.3)
    assert rob["collective_abscissa"] < -1.0

    # Theorem MA-T2: correlated FIM saturation
    F_s = np.eye(2)
    F_indep = cooperative_fim_correlated(10, 0.0, F_s)
    F_corr = cooperative_fim_correlated(10, 0.5, F_s)
    assert np.isclose(F_indep[0, 0], 10.0)
    assert np.isclose(F_corr[0, 0], 10.0 / 5.5)

    # Analytical CBF filter protects obstacle boundary
    u_safe = analytical_cbf_filter(np.array([0.6, 0.0]), np.array([-2.0, 0.0]),
                                   np.array([-5.0, 0.0]), np.array([0.0, 0.0]), r_safe=0.5)
    assert u_safe[0] > -5.0


def _core_test_command():
    """Locate the compiled C++ core test portably (D-10: no hard-coded host path).

    POSIX: run the binary beside this repo. Windows: translate the repo path with `wslpath`
    and run through WSL (distro overridable with AERONET_WSL_DISTRO).
    """
    repo = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    binary = os.path.join(repo, "core", "test_core")
    if os.name == "posix":
        return [binary]
    distro = os.environ.get("AERONET_WSL_DISTRO", "Ubuntu-24.04")
    wsl_path = subprocess.run(["wsl", "-d", distro, "--", "wslpath", "-a", binary.replace("\\", "/")],
                              capture_output=True, text=True, check=True).stdout.strip()
    return ["wsl", "-d", distro, "--", wsl_path]


def test_cross_validate_cpp20_core():
    """Verify compiled C++20 core agrees with Python row stability radius."""
    cmd = _core_test_command()
    if os.name == "posix" and not os.path.isfile(cmd[0]):
        pytest.skip("build core/test_core to run C++ cross-validation")
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    assert "core C++20 tests PASSED" in res.stdout
    sys_r4 = integrator_chain(4)
    K = place_poles_gain(sys_r4.A, sys_r4.B, np.array([-2.0, -2.5, -3.0, -3.5]))
    A_cl = sys_r4.A - sys_r4.B @ K
    r0_py = row_stability_radius(A_cl, 0)
    # Recorded regression value from an earlier C++ run (NOT an independent reference; the live
    # independent comparison is test_cpp_shared_library_bridge, which calls the C++ core directly).
    assert abs(r0_py - 0.510145) < 5e-3


def test_regression_defects_fixed():
    """Regression tests for DEF-02 through DEF-06."""
    # DEF-02: place_poles_gain must NOT use shortcut if B != e_{r-1}
    A_shift = np.diag(np.ones(3), 1)
    B_other = np.array([[0.0], [1.0], [0.0], [1.0]])
    K_other = place_poles_gain(A_shift, B_other, np.array([-1.0, -2.0, -3.0, -4.0]))
    assert abs(spectral_abscissa(A_shift - B_other @ K_other) + 1.0) < 1e-4

    # DEF-03: SVD ridge_fit handles ill-conditioned X without squaring condition number
    rng = np.random.default_rng(1)
    u = rng.normal(size=(100, 1))
    X_ill = np.hstack([u, u + 1e-7 * rng.normal(size=(100, 1))])
    y_ill = 2.0 * X_ill[:, 0] + 3.0 * X_ill[:, 1]
    w_svd = ridge_fit(X_ill, y_ill, lam=1e-10)
    assert np.isfinite(w_svd).all()

    # DEF-05: modal_vulnerability_index rejects repeated eigenvalues
    sys_r4 = integrator_chain(4)
    K_rep = place_poles_gain(sys_r4.A, sys_r4.B, -2.0 * np.ones(4))
    with pytest.raises(ValueError):
        modal_vulnerability_index(sys_r4.A - sys_r4.B @ K_rep, [np.eye(4)], np.eye(4))

    # DEF-06: analytical_cbf_filter reports infeasibility when saturated or degenerate
    u_out, info = analytical_cbf_filter(
        np.array([0.0, 0.0]), np.array([0.0, 0.0]),
        np.array([0.0, 0.0]), np.array([0.0, 0.0]),
        r_safe=1.0, return_info=True
    )
    assert info["feasible"] is False


def test_cpp_shared_library_bridge():
    """Verify Python ctypes bridge invokes compiled C++20 libaeronet_core.so accurately."""
    if not cpp_core_available():
        pytest.skip("build core/libaeronet_core.so to test the ctypes bridge")
    sys_r4 = integrator_chain(4)
    K = place_poles_gain(sys_r4.A, sys_r4.B, np.array([-2.0, -2.5, -3.0, -3.5]))
    A_cl = sys_r4.A - sys_r4.B @ K

    absc_cpp = cpp_spectral_abscissa(A_cl)
    absc_py = spectral_abscissa(A_cl)
    assert abs(absc_cpp - absc_py) < 1e-6

    r0_cpp = cpp_row_stability_radius(A_cl, 0)
    r0_py = row_stability_radius(A_cl, 0)
    assert abs(r0_cpp - r0_py) < 1e-3

    Sw = 0.25 * np.eye(4)
    dA = np.zeros((4, 4))
    dA[0, 1] = 0.15
    dA[2, 0] = -0.08
    Sx = np.diag([1.2, 0.8, 0.5, 0.4])
    kl_cpp = cpp_girsanov_kl_rate(Sw, dA, Sx)
    kl_py = girsanov_kl_rate(Sw, dA, Sx)
    assert abs(kl_cpp - kl_py) < 1e-10


def test_optimal_experiment_design_martingale_and_sindy():
    sys_r4 = integrator_chain(4)
    K = place_poles_gain(sys_r4.A, sys_r4.B, np.array([-1.5, -2.0, -2.5, -3.0]))
    A_cl = sys_r4.A - sys_r4.B @ K
    freqs = np.array([0.5, 1.5, 3.0, 6.0])
    amps_d, gram_d = synthesize_optimal_multisine(A_cl, sys_r4.B, freqs, power_budget=4.0, criterion="D")
    assert np.isclose(np.sum(amps_d ** 2), 4.0, atol=1e-6)
    assert np.all(np.linalg.eigvalsh(gram_d) > 0.0)

    V_t = 0.01 * np.eye(4) + 50.0 * gram_d
    beta = self_normalized_confidence_radius(V_t, lam=0.01, sigma_w=0.05, delta=0.05)
    assert np.isfinite(beta) and beta > 0.0

    # SINDy nonlinear damped pendulum recovery: dx0 = x1, dx1 = -4*sin(x0) - 0.5*x1
    t = np.linspace(0.0, 10.0, 2000)
    x0 = np.cos(1.8 * t) * np.exp(-0.25 * t)
    x1 = -1.8 * np.sin(1.8 * t) * np.exp(-0.25 * t) - 0.25 * x0
    X = np.column_stack([x0, x1])
    dX = np.column_stack([x1, -4.0 * np.sin(x0) - 0.5 * x1])
    Xi, names = sindy_stlsq(X, dX, threshold=0.1, poly_order=1, include_trig=True)
    idx_x1 = names.index("x1")
    idx_sin = names.index("sin(x0)")
    assert abs(Xi[idx_x1, 0] - 1.0) < 1e-6
    assert abs(Xi[idx_sin, 1] + 4.0) < 1e-3
    assert abs(Xi[idx_x1, 1] + 0.5) < 1e-3
