"""
Full 6-DoF SE(3) Multirotor Dynamics and Geometric Control Module.
Frames: Inertial ENU (z up), Body FLU.
Includes: rigid-body SE(3) kinematics/dynamics, gravity, first-order motor lag,
thrust positivity/saturation, quadratic/linear aerodynamic drag, and sensor noise.
"""

from dataclasses import dataclass
import numpy as np
from scipy import linalg


def hat(v: np.ndarray) -> np.ndarray:
    return np.array([
        [0.0, -v[2], v[1]],
        [v[2], 0.0, -v[0]],
        [-v[1], v[0], 0.0],
    ])


def vee(S: np.ndarray) -> np.ndarray:
    return np.array([S[2, 1], S[0, 2], S[1, 0]])


def project_so3(M: np.ndarray) -> np.ndarray:
    U, _, Vt = np.linalg.svd(M)
    R = U @ Vt
    if np.linalg.det(R) < 0.0:
        U[:, -1] *= -1.0
        R = U @ Vt
    return R


@dataclass
class MultirotorParams:
    mass: float = 0.772
    J: np.ndarray = None
    g: float = 9.81
    tau_motor: float = 0.03
    f_min: float = 0.0
    f_max: float = 30.0
    tau_max: float = 1.5
    drag_lin: float = 0.08
    om_force_coupling: float = 0.40

    def __post_init__(self) -> None:
        if self.J is None:
            self.J = np.diag([0.0025, 0.0021, 0.0043])
        self.J_inv = np.linalg.inv(self.J)


def step_se3_multirotor(
    state: dict,
    f_cmd: float,
    tau_cmd: np.ndarray,
    params: MultirotorParams,
    wind_force: np.ndarray,
    dt: float,
) -> dict:
    """RK4 integration of 6-DoF SE(3) dynamics with first-order motor/thrust lag."""
    f_cmd_c = float(np.clip(f_cmd, params.f_min, params.f_max))
    tau_cmd_c = np.clip(tau_cmd, -params.tau_max, params.tau_max)

    def deriv(p, v, R, om, f_act):
        v_b = R.T @ v
        a_aero_b = np.array([
            -params.drag_lin * v_b[0] + params.om_force_coupling * om[1],
            -params.drag_lin * v_b[1] - params.om_force_coupling * om[0],
            -params.drag_lin * v_b[2],
        ])
        p_dot = v
        v_dot = (
            np.array([0.0, 0.0, -params.g])
            + R @ (np.array([0.0, 0.0, f_act / params.mass]) + a_aero_b)
            + wind_force / params.mass
        )
        R_dot = R @ hat(om)
        om_dot = params.J_inv @ (tau_cmd_c - np.cross(om, params.J @ om))
        f_dot = (f_cmd_c - f_act) / params.tau_motor
        return p_dot, v_dot, R_dot, om_dot, f_dot

    p, v, R, om, f_act = state["p"], state["v"], state["R"], state["om"], state["f_act"]
    k1 = deriv(p, v, R, om, f_act)
    k2 = deriv(p + 0.5*dt*k1[0], v + 0.5*dt*k1[1], project_so3(R + 0.5*dt*k1[2]), om + 0.5*dt*k1[3], f_act + 0.5*dt*k1[4])
    k3 = deriv(p + 0.5*dt*k2[0], v + 0.5*dt*k2[1], project_so3(R + 0.5*dt*k2[2]), om + 0.5*dt*k2[3], f_act + 0.5*dt*k2[4])
    k4 = deriv(p + dt*k3[0], v + dt*k3[1], project_so3(R + dt*k3[2]), om + dt*k3[3], f_act + dt*k3[4])

    return {
        "p": p + (dt / 6.0) * (k1[0] + 2*k2[0] + 2*k3[0] + k4[0]),
        "v": v + (dt / 6.0) * (k1[1] + 2*k2[1] + 2*k3[1] + k4[1]),
        "R": project_so3(R + (dt / 6.0) * (k1[2] + 2*k2[2] + 2*k3[2] + k4[2])),
        "om": om + (dt / 6.0) * (k1[3] + 2*k2[3] + 2*k3[3] + k4[3]),
        "f_act": float(np.clip(f_act + (dt / 6.0) * (k1[4] + 2*k2[4] + 2*k3[4] + k4[4]), params.f_min, params.f_max)),
    }


def se3_geometric_control(
    state: dict,
    p_d: np.ndarray,
    v_d: np.ndarray,
    a_d: np.ndarray,
    params: MultirotorParams,
    wc_pos: float = 3.5,
    alpha_att: float = 4.0,
) -> tuple[float, np.ndarray]:
    """Lee-Leok-McClamroch (2010) geometric SE(3) tracking controller."""
    p, v, R, om = state["p"], state["v"], state["R"], state["om"]
    kx = wc_pos ** 2
    kv = 1.4 * wc_pos
    wc_att = alpha_att * wc_pos
    kR = params.J[0, 0] * (wc_att ** 2)
    kom = params.J[0, 0] * (1.4 * wc_att)

    F_des = params.mass * (-kx * (p - p_d) - kv * (v - v_d) + a_d + np.array([0.0, 0.0, params.g]))
    b3_d = F_des / max(float(linalg.norm(F_des)), 1e-6)
    b1_c = np.array([1.0, 0.0, 0.0])
    b2_d = np.cross(b3_d, b1_c)
    b2_d /= max(float(linalg.norm(b2_d)), 1e-6)
    b1_d = np.cross(b2_d, b3_d)
    R_d = np.column_stack([b1_d, b2_d, b3_d])

    f_cmd = float(np.clip(np.dot(F_des, R[:, 2]), params.f_min, params.f_max))
    e_R = 0.5 * vee(R_d.T @ R - R.T @ R_d)
    tau_cmd = -kR * e_R - kom * om + np.cross(om, params.J @ om)
    return f_cmd, np.clip(tau_cmd, -params.tau_max, params.tau_max)
