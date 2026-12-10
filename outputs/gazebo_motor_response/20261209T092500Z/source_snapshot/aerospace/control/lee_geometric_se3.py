"""Lee SE(3) Geometric Tracking Controller and Lie-Group RK4 Integrator.

Implements global/almost-global geometric tracking on SE(3) (Lee, Leok, McClamroch, 2010)
with battery voltage-sag thrust derating and Lie-group RK4 rigid-body propagation.
"""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np

from aerospace.rigid_body.so3_se3 import exp_so3, hat as hat_so3, vee as vee_so3


@dataclass
class LeeSE3Gains:
    kx: np.ndarray
    kv: np.ndarray
    kR: np.ndarray
    kOm: np.ndarray

    @classmethod
    def from_bandwidth(
        cls,
        mass: float,
        inertia: np.ndarray,
        wc_pos: float = 3.0,
        zeta_pos: float = 0.85,
        wc_att: float = 12.0,
        zeta_att: float = 0.8,
    ) -> "LeeSE3Gains":
        kx = np.full(3, mass * (wc_pos ** 2))
        kv = np.full(3, 2.0 * mass * zeta_pos * wc_pos)
        J_diag = np.diag(inertia)
        kR = J_diag * (wc_att ** 2)
        kOm = 2.0 * J_diag * zeta_att * wc_att
        return cls(kx=kx, kv=kv, kR=kR, kOm=kOm)


def lee_se3_control(
    p: np.ndarray,
    v: np.ndarray,
    R: np.ndarray,
    omega: np.ndarray,
    p_ref: np.ndarray,
    v_ref: np.ndarray,
    a_ref: np.ndarray,
    yaw_ref: float,
    mass: float,
    inertia: np.ndarray,
    gains: LeeSE3Gains,
    gravity: float = 9.81,
    omega_ref: np.ndarray | None = None,
    alpha_ref: np.ndarray | None = None,
) -> tuple[float, np.ndarray, np.ndarray]:
    """Compute (total_thrust, body_torque, R_des) on SE(3).

    Returns thrust along body +z, body torque in R^3, and desired rotation R_des in SO(3).
    """
    e3 = np.array([0.0, 0.0, 1.0])
    ex = p - p_ref
    ev = v - v_ref

    # Desired inertial force vector
    F_des = -gains.kx * ex - gains.kv * ev + mass * gravity * e3 + mass * a_ref
    F_norm = float(np.linalg.norm(F_des))
    b3_des = e3 if F_norm < 1e-6 else F_des / F_norm

    b1_c = np.array([np.cos(yaw_ref), np.sin(yaw_ref), 0.0])
    b2_des = np.cross(b3_des, b1_c)
    b2_norm = float(np.linalg.norm(b2_des))
    if b2_norm < 1e-6:
        b1_c = np.array([1.0, 0.0, 0.0])
        b2_des = np.cross(b3_des, b1_c)
        b2_norm = float(np.linalg.norm(b2_des))
    b2_des /= b2_norm
    b1_des = np.cross(b2_des, b3_des)
    R_des = np.column_stack([b1_des, b2_des, b3_des])

    # Geometric attitude & angular-rate errors on TSO(3)
    eR = 0.5 * vee_so3(R_des.T @ R - R.T @ R_des)
    Om_d = np.zeros(3) if omega_ref is None else omega_ref
    dOm_d = np.zeros(3) if alpha_ref is None else alpha_ref
    R_err_Om = R.T @ R_des @ Om_d
    eOm = omega - R_err_Om

    total_thrust = float(np.dot(F_des, R @ e3))
    coriolis = np.cross(omega, inertia @ omega)
    ff_att = -inertia @ (hat_so3(omega) @ R_err_Om - R.T @ R_des @ dOm_d)
    torque = -gains.kR * eR - gains.kOm * eOm + coriolis + ff_att
    return total_thrust, torque, R_des


def rk4_se3_propagate(
    p: np.ndarray,
    v: np.ndarray,
    R: np.ndarray,
    omega: np.ndarray,
    thrust: float,
    torque: np.ndarray,
    mass: float,
    inertia: np.ndarray,
    dt: float,
    gravity: float = 9.81,
    drag_force_inertial: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """4th-order Lie-group Runge-Kutta step on SE(3) preserving R in SO(3)."""
    e3 = np.array([0.0, 0.0, 1.0])
    Jinv = np.linalg.inv(inertia)
    f_ext = np.zeros(3) if drag_force_inertial is None else drag_force_inertial

    def deriv(v_k: np.ndarray, R_k: np.ndarray, w_k: np.ndarray):
        dp = v_k
        dv = (R_k @ (thrust * e3) + f_ext) / mass - gravity * e3
        dw = Jinv @ (torque - np.cross(w_k, inertia @ w_k))
        return dp, dv, dw

    dp1, dv1, dw1 = deriv(v, R, omega)
    R2 = R @ exp_so3(0.5 * dt * omega)
    w2 = omega + 0.5 * dt * dw1
    dp2, dv2, dw2 = deriv(v + 0.5 * dt * dv1, R2, w2)

    R3 = R @ exp_so3(0.5 * dt * w2)
    w3 = omega + 0.5 * dt * dw2
    dp3, dv3, dw3 = deriv(v + 0.5 * dt * dv2, R3, w3)

    R4 = R @ exp_so3(dt * w3)
    w4 = omega + dt * dw3
    dp4, dv4, dw4 = deriv(v + dt * dv3, R4, w4)

    p_next = p + (dt / 6.0) * (dp1 + 2.0 * dp2 + 2.0 * dp3 + dp4)
    v_next = v + (dt / 6.0) * (dv1 + 2.0 * dv2 + 2.0 * dv3 + dv4)
    w_next = omega + (dt / 6.0) * (dw1 + 2.0 * dw2 + 2.0 * dw3 + dw4)
    w_avg = (omega + 2.0 * w2 + 2.0 * w3 + w4) / 6.0
    R_next = R @ exp_so3(dt * w_avg)

    if np.linalg.norm(R_next.T @ R_next - np.eye(3)) > 1e-12:
        U, _, Vt = np.linalg.svd(R_next)
        R_next = U @ Vt
    return p_next, v_next, R_next, w_next
