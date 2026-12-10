"""Full 6-DoF SE(3) quadrotor simulator with 4-rotor allocation, motor lag, drag, and geometric control."""

from dataclasses import dataclass, field
import numpy as np
from aerospace.rigid_body.so3_se3 import hat, vee, project_so3
from aerospace.actuators.motor_dynamics import QuadrotorActuators
from aerospace.aerodynamics.drag_models import AeroDragModel
from aerospace.airframes.quadrotor_parameters import load_quadrotor_parameters


_AIRFRAME = load_quadrotor_parameters()["derived"]


@dataclass
class QuadrotorVehicle:
    mass: float = _AIRFRAME["mass_kg"]
    J: np.ndarray = field(default_factory=lambda: np.asarray(_AIRFRAME["inertia_at_com_kg_m2"], dtype=float))
    g: float = 9.81
    actuators: QuadrotorActuators = field(default_factory=QuadrotorActuators)
    aero: AeroDragModel = field(default_factory=AeroDragModel)

    def __post_init__(self) -> None:
        self.J_inv = np.linalg.inv(self.J)

    def initial_hover_state(self, p0: np.ndarray | None = None) -> dict:
        f_each = (self.mass * self.g) / 4.0
        rotor_thrust = np.full(4, f_each, dtype=float)
        return {
            "p": np.zeros(3) if p0 is None else np.asarray(p0, dtype=float),
            "v": np.zeros(3),
            "R": np.eye(3),
            "om": np.zeros(3),
            "f_rotors": rotor_thrust,
            "motor_speeds": self.actuators.motor_speeds_from_thrust(rotor_thrust),
        }

    def step(self, state: dict, f_total_cmd: float, tau_cmd: np.ndarray,
             wind_force: np.ndarray, dt: float,
             wind_velocity_enu_mps: np.ndarray | None = None) -> dict:
        """Advance the 6-DoF model; optional wind velocity sets air-relative drag.

        ``wind_force`` is retained as a separate external force disturbance for
        compatibility. ENU wind velocity affects aerodynamic drag only.
        """
        f_rot_cmd = self.actuators.allocate(f_total_cmd, tau_cmd)
        motor_speeds = state.get("motor_speeds", self.actuators.motor_speeds_from_thrust(state["f_rotors"]))
        motor_speeds_next = self.actuators.step_motor_speeds(motor_speeds, f_rot_cmd, dt)
        f_rot_next = self.actuators.thrust_from_motor_speeds(motor_speeds_next)
        f_act, tau_act = self.actuators.wrench_from_rotors(f_rot_next)
        wind_velocity = (np.zeros(3) if wind_velocity_enu_mps is None
                         else np.asarray(wind_velocity_enu_mps, dtype=float))
        if wind_velocity.shape != (3,) or not np.all(np.isfinite(wind_velocity)):
            raise ValueError("wind_velocity_enu_mps must be a finite ENU three-vector")

        def deriv(p, v, R, om):
            v_b = R.T @ (v - wind_velocity)
            a_aero_b = self.aero.body_specific_force(v_b, om)
            p_dot = v
            v_dot = (
                np.array([0.0, 0.0, -self.g])
                + R @ (np.array([0.0, 0.0, f_act / self.mass]) + a_aero_b)
                + wind_force / self.mass
            )
            R_dot = R @ hat(om)
            om_dot = self.J_inv @ (tau_act - np.cross(om, self.J @ om))
            return p_dot, v_dot, R_dot, om_dot

        p, v, R, om = state["p"], state["v"], state["R"], state["om"]
        k1 = deriv(p, v, R, om)
        k2 = deriv(p + 0.5*dt*k1[0], v + 0.5*dt*k1[1], project_so3(R + 0.5*dt*k1[2]), om + 0.5*dt*k1[3])
        k3 = deriv(p + 0.5*dt*k2[0], v + 0.5*dt*k2[1], project_so3(R + 0.5*dt*k2[2]), om + 0.5*dt*k2[3])
        k4 = deriv(p + dt*k3[0], v + dt*k3[1], project_so3(R + dt*k3[2]), om + dt*k3[3])

        return {
            "p": p + (dt / 6.0) * (k1[0] + 2*k2[0] + 2*k3[0] + k4[0]),
            "v": v + (dt / 6.0) * (k1[1] + 2*k2[1] + 2*k3[1] + k4[1]),
            "R": project_so3(R + (dt / 6.0) * (k1[2] + 2*k2[2] + 2*k3[2] + k4[2])),
            "om": om + (dt / 6.0) * (k1[3] + 2*k2[3] + 2*k3[3] + k4[3]),
            "f_rotors": f_rot_next,
            "motor_speeds": motor_speeds_next,
        }

    def geometric_control(self, meas: dict, p_d: np.ndarray, v_d: np.ndarray, a_d: np.ndarray,
                          wc_pos: float = 2.5, alpha_att: float = 5.0) -> tuple[float, np.ndarray]:
        p, v, R, om = meas["p"], meas["v"], meas["R"], meas["om"]
        kx = wc_pos ** 2
        kv = 1.5 * wc_pos
        wc_att = alpha_att * wc_pos
        kR = self.J[0, 0] * (wc_att ** 2)
        kom = self.J[0, 0] * (1.4 * wc_att)

        F_des = self.mass * (-kx * (p - p_d) - kv * (v - v_d) + a_d + np.array([0.0, 0.0, self.g]))
        b3_d = F_des / max(float(np.linalg.norm(F_des)), 1e-6)
        b1_c = np.array([1.0, 0.0, 0.0])
        b2_d = np.cross(b3_d, b1_c)
        b2_d /= max(float(np.linalg.norm(b2_d)), 1e-6)
        b1_d = np.cross(b2_d, b3_d)
        R_d = np.column_stack([b1_d, b2_d, b3_d])

        f_total_cmd = float(np.dot(F_des, R[:, 2]))
        e_R = 0.5 * vee(R_d.T @ R - R.T @ R_d)
        tau_cmd = -kR * e_R - kom * om + np.cross(om, self.J @ om)
        return f_total_cmd, tau_cmd
