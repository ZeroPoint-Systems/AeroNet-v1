"""Property and convergence tests for the SO(3)/SE(3) module."""

import os
import sys

import numpy as np
import pytest
from scipy.integrate import solve_ivp

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from aerospace.rigid_body.lie_groups import (  # noqa: E402
    adjoint_se3, compose, exp_se3, exp_so3, geodesic_distance, hat, inverse,
    left_jacobian_so3, left_jacobian_so3_inv, log_se3, log_so3,
    orthogonality_defect, rigid_body_step_rkmk4, vee)

RNG = np.random.default_rng(20261207)
from aerospace.rigid_body.so3_se3 import quat_to_rotmat, rotmat_to_quat  # noqa: E402


def random_rotvec(max_angle: float) -> np.ndarray:
    axis = RNG.normal(size=3)
    axis /= np.linalg.norm(axis)
    return axis * RNG.uniform(0.0, max_angle)


def numerical_jacobian(f, x, h=1e-6):
    cols = []
    for i in range(len(x)):
        e = np.zeros_like(x)
        e[i] = h
        cols.append((f(x + e) - f(x - e)) / (2.0 * h))
    return np.column_stack(cols)


@pytest.mark.parametrize("max_angle", [1e-9, 1e-5, 0.5, 3.0, np.pi - 1e-5])
def test_exp_log_roundtrip_and_group_properties(max_angle):
    for _ in range(200):
        phi = random_rotvec(max_angle)
        R = exp_so3(phi)
        assert orthogonality_defect(R) < 1e-14
        assert abs(np.linalg.det(R) - 1.0) < 1e-14
        assert np.linalg.norm(log_so3(R) - phi) < 1e-8 * max(1.0, np.linalg.norm(phi)) + 1e-13


def test_log_at_exactly_pi_returns_valid_axis_angle():
    for _ in range(50):
        n = RNG.normal(size=3)
        n /= np.linalg.norm(n)
        R = exp_so3(np.pi * n)
        phi = log_so3(R)
        assert abs(np.linalg.norm(phi) - np.pi) < 1e-9
        assert np.linalg.norm(exp_so3(phi) - R) < 1e-9


def test_rotation_matrix_quaternion_roundtrip_including_pi():
    for angle in (0.0, 0.4, 1.7, np.pi - 1e-10, np.pi):
        R = exp_so3(random_rotvec(angle))
        q = rotmat_to_quat(R)
        assert np.isclose(np.linalg.norm(q), 1.0)
        assert np.allclose(quat_to_rotmat(q), R, atol=1e-10)


def test_rotation_matrix_to_quaternion_rejects_non_rotation():
    with pytest.raises(ValueError, match="orthogonal"):
        rotmat_to_quat(np.diag([1.0, 1.0, 2.0]))


def test_left_jacobian_matches_numerical_derivative_and_inverse():
    for _ in range(50):
        phi = random_rotvec(3.0)
        J = left_jacobian_so3(phi)
        assert np.linalg.norm(J @ left_jacobian_so3_inv(phi) - np.eye(3)) < 1e-12
        # d/dt exp(phi + t dphi) exp(phi)^T = hat(J dphi) at t = 0 (left trivialisation)
        dphi = RNG.normal(size=3)
        h = 1e-6
        lhs = (exp_so3(phi + h * dphi) - exp_so3(phi - h * dphi)) / (2 * h) @ exp_so3(phi).T
        assert np.linalg.norm(lhs - hat(J @ dphi)) < 1e-8


def test_se3_exp_log_composition_inverse_and_adjoint():
    for _ in range(100):
        xi = np.concatenate([RNG.normal(size=3), random_rotvec(3.0)])
        R, p = exp_se3(xi)
        assert np.linalg.norm(log_se3(R, p) - xi) < 1e-9
        Ri, pi = compose((R, p), inverse((R, p)))
        assert np.linalg.norm(Ri - np.eye(3)) < 1e-13 and np.linalg.norm(pi) < 1e-13
        Ad = adjoint_se3((R, p))
        # T exp(xi2) T^-1 == exp(Ad_T xi2)
        xi2 = np.concatenate([RNG.normal(size=3), random_rotvec(1.5)])
        lhs = compose(compose((R, p), exp_se3(xi2)), inverse((R, p)))
        rhs = exp_se3(Ad @ xi2)
        assert np.linalg.norm(lhs[0] - rhs[0]) < 1e-12 and np.linalg.norm(lhs[1] - rhs[1]) < 1e-12


def reference_solution(R0, w0, inertia, T):
    J_inv = np.linalg.inv(inertia)

    def rhs(_, y):
        R = y[:9].reshape(3, 3)
        w = y[9:]
        return np.concatenate([(R @ hat(w)).ravel(), J_inv @ (-np.cross(w, inertia @ w))])

    sol = solve_ivp(rhs, (0.0, T), np.concatenate([R0.ravel(), w0]), method="DOP853",
                    rtol=1e-13, atol=1e-14)
    return sol.y[:9, -1].reshape(3, 3), sol.y[9:, -1]


def test_rkmk4_torque_free_convergence_and_invariants():
    inertia = np.diag([0.0025, 0.0021, 0.0043])
    R0 = exp_so3(np.array([0.3, -0.2, 0.5]))
    w0 = np.array([4.0, 1.5, -2.0])
    T = 2.0
    R_ref, w_ref = reference_solution(R0, w0, inertia, T)
    errors = []
    for n in (50, 100, 200, 400):
        dt = T / n
        R, w = R0.copy(), w0.copy()
        for _ in range(n):
            R, w = rigid_body_step_rkmk4(R, w, inertia, np.zeros(3), dt)
        errors.append(geodesic_distance(R, R_ref))
        assert orthogonality_defect(R) < 1e-13
        assert abs(0.5 * w @ inertia @ w - 0.5 * w0 @ inertia @ w0) < 1e-8
    orders = [np.log2(errors[i] / errors[i + 1]) for i in range(3)]
    assert min(orders) > 3.5, f"observed orders {orders}"
