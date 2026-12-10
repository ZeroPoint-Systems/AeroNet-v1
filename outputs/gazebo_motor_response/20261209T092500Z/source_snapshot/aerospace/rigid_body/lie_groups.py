"""SO(3) and SE(3) Lie-group operations and a Lie-group Runge-Kutta rigid-body integrator.

Conventions
-----------
Rotations act on column vectors. R maps body-frame vectors to the world frame.
SE(3) elements are pairs (R, p) representing the homogeneous matrix [[R, p], [0, 1]].
Twists are ordered [rho, phi] (translational, rotational), so exp_se3 returns
(exp_so3(phi), J_l(phi) rho). All angles are in radians.
"""

from __future__ import annotations

import numpy as np

_SMALL_ANGLE = 1e-4
_NEAR_PI = 1e-3


def hat(v: np.ndarray) -> np.ndarray:
    """Skew-symmetric matrix such that hat(a) @ b == cross(a, b)."""
    return np.array([[0.0, -v[2], v[1]],
                     [v[2], 0.0, -v[0]],
                     [-v[1], v[0], 0.0]])


def vee(S: np.ndarray) -> np.ndarray:
    """Inverse of hat for a skew-symmetric matrix."""
    return np.array([S[2, 1], S[0, 2], S[1, 0]])


def _so3_coefficients(theta: float) -> tuple[float, float, float]:
    """Return (sin t / t, (1 - cos t) / t^2, (t - sin t) / t^3) with series near zero."""
    t2 = theta * theta
    if theta < _SMALL_ANGLE:
        return (1.0 - t2 / 6.0 + t2 * t2 / 120.0,
                0.5 - t2 / 24.0 + t2 * t2 / 720.0,
                1.0 / 6.0 - t2 / 120.0 + t2 * t2 / 5040.0)
    return (np.sin(theta) / theta,
            (1.0 - np.cos(theta)) / t2,
            (theta - np.sin(theta)) / (t2 * theta))


def exp_so3(phi: np.ndarray) -> np.ndarray:
    """Rodrigues formula; phi is the rotation vector (axis * angle)."""
    a, b, _ = _so3_coefficients(float(np.linalg.norm(phi)))
    K = hat(phi)
    return np.eye(3) + a * K + b * (K @ K)


def log_so3(R: np.ndarray) -> np.ndarray:
    """Rotation vector with norm in [0, pi]; defined up to sign at exactly pi."""
    w = vee(R - R.T)
    s = 0.5 * float(np.linalg.norm(w))
    c = 0.5 * (float(np.trace(R)) - 1.0)
    theta = float(np.arctan2(s, c))
    if theta < _SMALL_ANGLE:
        return 0.5 * w * (1.0 + theta * theta / 6.0)
    if np.pi - theta > _NEAR_PI:
        return (theta / (2.0 * np.sin(theta))) * w
    nnT = (0.5 * (R + R.T) - c * np.eye(3)) / (1.0 - c)
    i = int(np.argmax(np.diag(nnT)))
    n = nnT[:, i] / np.sqrt(nnT[i, i])
    if np.dot(n, w) < 0.0:
        n = -n
    return theta * n


def left_jacobian_so3(phi: np.ndarray) -> np.ndarray:
    _, b, c = _so3_coefficients(float(np.linalg.norm(phi)))
    K = hat(phi)
    return np.eye(3) + b * K + c * (K @ K)


def left_jacobian_so3_inv(phi: np.ndarray) -> np.ndarray:
    theta = float(np.linalg.norm(phi))
    t2 = theta * theta
    if theta < _SMALL_ANGLE:
        d = 1.0 / 12.0 + t2 / 720.0
    else:
        d = (1.0 - 0.5 * theta / np.tan(0.5 * theta)) / t2
    K = hat(phi)
    return np.eye(3) - 0.5 * K + d * (K @ K)


def right_jacobian_so3_inv(phi: np.ndarray) -> np.ndarray:
    return left_jacobian_so3_inv(-phi)


def exp_se3(xi: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    rho, phi = xi[:3], xi[3:]
    return exp_so3(phi), left_jacobian_so3(phi) @ rho


def log_se3(R: np.ndarray, p: np.ndarray) -> np.ndarray:
    phi = log_so3(R)
    return np.concatenate([left_jacobian_so3_inv(phi) @ p, phi])


def compose(T1: tuple[np.ndarray, np.ndarray], T2: tuple[np.ndarray, np.ndarray]):
    return T1[0] @ T2[0], T1[0] @ T2[1] + T1[1]


def inverse(T: tuple[np.ndarray, np.ndarray]):
    R, p = T
    return R.T, -R.T @ p


def adjoint_se3(T: tuple[np.ndarray, np.ndarray]) -> np.ndarray:
    R, p = T
    Ad = np.zeros((6, 6))
    Ad[:3, :3] = R
    Ad[:3, 3:] = hat(p) @ R
    Ad[3:, 3:] = R
    return Ad


def geodesic_distance(R1: np.ndarray, R2: np.ndarray) -> float:
    """Angle of the relative rotation R1^T R2."""
    return float(np.linalg.norm(log_so3(R1.T @ R2)))


def orthogonality_defect(R: np.ndarray) -> float:
    return float(np.linalg.norm(R.T @ R - np.eye(3), ord="fro"))


def rigid_body_step_rkmk4(R: np.ndarray, omega: np.ndarray, inertia: np.ndarray,
                          torque: np.ndarray, dt: float) -> tuple[np.ndarray, np.ndarray]:
    """One Munthe-Kaas RK4 step of R' = R hat(omega), J omega' = tau - omega x J omega.

    The torque is held constant over the step. R remains on SO(3) to rounding error
    without projection.
    """
    J_inv = np.linalg.inv(inertia)

    def accel(w: np.ndarray) -> np.ndarray:
        return J_inv @ (torque - np.cross(w, inertia @ w))

    k1 = omega
    a1 = accel(omega)
    th2 = 0.5 * dt * k1
    w2 = omega + 0.5 * dt * a1
    k2 = right_jacobian_so3_inv(th2) @ w2
    a2 = accel(w2)
    th3 = 0.5 * dt * k2
    w3 = omega + 0.5 * dt * a2
    k3 = right_jacobian_so3_inv(th3) @ w3
    a3 = accel(w3)
    th4 = dt * k3
    w4 = omega + dt * a3
    k4 = right_jacobian_so3_inv(th4) @ w4
    a4 = accel(w4)
    theta = dt / 6.0 * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
    return R @ exp_so3(theta), omega + dt / 6.0 * (a1 + 2.0 * a2 + 2.0 * a3 + a4)
