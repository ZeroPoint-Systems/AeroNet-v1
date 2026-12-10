"""Four-rotor X-configuration propulsion allocation and first-order BLDC motor dynamics."""

from dataclasses import dataclass
import numpy as np
from aerospace.airframes.quadrotor_parameters import load_quadrotor_parameters


_PARAMETERS = load_quadrotor_parameters()
_PROPULSION = _PARAMETERS["propulsion"]
_DERIVED = _PARAMETERS["derived"]


@dataclass
class QuadrotorActuators:
    arm_length: float = _DERIVED["arm_diagonal_m"]
    # These two constants retain the historical field names. In this force-
    # domain mixer, only their ratio is used; k_thrust is the Gazebo motor
    # coefficient and k_torque = k_thrust * moment_constant.
    k_thrust: float = _PROPULSION["motor_constant_n_per_rad_s2"]
    k_torque: float = (_PROPULSION["motor_constant_n_per_rad_s2"]
                       * _PROPULSION["moment_constant_nm_per_n"])
    tau_motor: float = _PROPULSION["time_constant_up_s"]
    tau_motor_down: float | None = _PROPULSION["time_constant_down_s"]
    f_rotor_min: float = _PROPULSION["minimum_rotor_thrust_n"]
    f_rotor_max: float = _DERIVED["maximum_rotor_thrust_n"]

    def __post_init__(self) -> None:
        if self.tau_motor_down is None:
            self.tau_motor_down = self.tau_motor
        if self.tau_motor <= 0.0 or self.tau_motor_down <= 0.0:
            raise ValueError("Motor time constants must be positive")
        c_tau = self.k_torque / self.k_thrust
        rotors = sorted(_PARAMETERS["rotors"], key=lambda rotor: rotor["index"])
        self.M_alloc = np.zeros((4, 4), dtype=float)
        self.M_alloc[0, :] = 1.0
        for column, rotor in enumerate(rotors):
            x, y, _ = rotor["position_xyz_m"]
            spin_sign = 1.0 if rotor["turning_direction"] == "cw" else -1.0
            self.M_alloc[1:, column] = (y, -x, spin_sign * c_tau)
        self.M_inv = np.linalg.inv(self.M_alloc)

    def allocate(self, f_total: float, tau_cmd: np.ndarray) -> np.ndarray:
        """Map desired [f_total, tau_x, tau_y, tau_z] to saturated individual rotor thrusts."""
        wrench = np.array([f_total, tau_cmd[0], tau_cmd[1], tau_cmd[2]], dtype=float)
        f_rotors = self.M_inv @ wrench
        return np.clip(f_rotors, self.f_rotor_min, self.f_rotor_max)

    def wrench_from_rotors(self, f_rotors: np.ndarray) -> tuple[float, np.ndarray]:
        w = self.M_alloc @ f_rotors
        return float(w[0]), w[1:4]

    def motor_speeds_from_thrust(self, f_rotors: np.ndarray) -> np.ndarray:
        thrust = np.clip(np.asarray(f_rotors, dtype=float), self.f_rotor_min, self.f_rotor_max)
        return np.sqrt(thrust / self.k_thrust)

    def thrust_from_motor_speeds(self, motor_speeds: np.ndarray) -> np.ndarray:
        speeds = np.clip(np.asarray(motor_speeds, dtype=float), 0.0,
                         np.sqrt(self.f_rotor_max / self.k_thrust))
        return self.k_thrust * speeds**2

    def step_motor_speeds(self, motor_speeds: np.ndarray,
                          thrust_command: np.ndarray, dt: float) -> np.ndarray:
        if not np.isfinite(dt) or dt <= 0.0:
            raise ValueError("dt must be finite and positive")
        speed = np.asarray(motor_speeds, dtype=float)
        if speed.shape != (4,) or not np.all(np.isfinite(speed)):
            raise ValueError("motor_speeds must be a finite four-vector")
        target = self.motor_speeds_from_thrust(thrust_command)
        time_constant = np.where(target >= speed, self.tau_motor, self.tau_motor_down)
        fraction = -np.expm1(-dt / time_constant)
        return np.clip(speed + fraction * (target - speed), 0.0,
                       np.sqrt(self.f_rotor_max / self.k_thrust))
