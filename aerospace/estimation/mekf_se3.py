"""15-state navigation MEKF with an augmented barometer-bias state.

State representation:
  - p     in R^3 : inertial position
  - v     in R^3 : inertial velocity
  - R     in SO(3): body-to-inertial rotation (3-DoF attitude error delta_theta)
  - b_g   in R^3 : gyroscope bias
  - b_a   in R^3 : accelerometer bias
  - b_p   in R   : barometer pressure bias

Error-state vector: [dp, dv, dtheta, db_g, db_a, db_p] in R^16.
All covariance updates use the Joseph form for guaranteed symmetry and PSD preservation.
"""

from __future__ import annotations

import numpy as np
from aerospace.rigid_body.so3_se3 import exp_so3, hat as hat_so3, vee as vee_so3


class MultiplicativeEKF15:
    """15-state error-state MEKF fusing 6-axis IMU propagation with MoCap/GPS updates."""

    def __init__(
        self,
        p0: np.ndarray,
        v0: np.ndarray,
        R0: np.ndarray,
        b_g0: np.ndarray | None = None,
        b_a0: np.ndarray | None = None,
        P0: np.ndarray | None = None,
        gravity: float = 9.81,
        barometer_bias_random_walk_pa_per_sqrt_s: float = 0.05,
    ) -> None:
        self.p = np.asarray(p0, dtype=float).copy()
        self.v = np.asarray(v0, dtype=float).copy()
        self.R = np.asarray(R0, dtype=float).copy()
        self.b_g = np.zeros(3) if b_g0 is None else np.asarray(b_g0, dtype=float).copy()
        self.b_a = np.zeros(3) if b_a0 is None else np.asarray(b_a0, dtype=float).copy()
        self.g = float(gravity)
        self.e3 = np.array([0.0, 0.0, 1.0])
        self.barometer_bias_pa = 0.0
        self.barometer_bias_random_walk = float(barometer_bias_random_walk_pa_per_sqrt_s)
        if (not np.isfinite(self.barometer_bias_random_walk)
                or self.barometer_bias_random_walk < 0.0):
            raise ValueError("Barometer bias random walk must be finite and non-negative")

        if P0 is None:
            covariance = np.diag([
                0.05, 0.05, 0.05,
                0.05, 0.05, 0.05,
                0.02, 0.02, 0.02,
                1e-3, 1e-3, 1e-3,
                1e-2, 1e-2, 1e-2,
            ])
            self.P = np.zeros((16, 16))
            self.P[:15, :15] = covariance
            self.P[15, 15] = 100.0
        else:
            covariance = np.asarray(P0, dtype=float)
            if covariance.shape not in ((15, 15), (16, 16)):
                raise ValueError("P0 must be a 15 by 15 or 16 by 16 covariance")
            if not np.all(np.isfinite(covariance)) or not np.allclose(
                covariance, covariance.T, atol=1e-12
            ):
                raise ValueError("P0 must be finite and symmetric")
            if covariance.shape == (15, 15):
                self.P = np.zeros((16, 16))
                self.P[:15, :15] = covariance
                self.P[15, 15] = 100.0
            else:
                self.P = covariance.copy()

    def propagate_imu(
        self,
        omega_meas: np.ndarray,
        accel_meas: np.ndarray,
        dt: float,
        sigma_g: float = 0.005,
        sigma_a: float = 0.05,
        sigma_bg: float = 1e-4,
        sigma_ba: float = 5e-4,
    ) -> None:
        """Propagate nominal state and augmented error covariance from IMU measurements."""
        w = np.asarray(omega_meas, dtype=float) - self.b_g
        a_b = np.asarray(accel_meas, dtype=float) - self.b_a

        # Midpoint SO(3) integration
        dR = exp_so3(w * dt)
        R_mid = self.R @ exp_so3(0.5 * w * dt)
        a_inertial = R_mid @ a_b - self.g * self.e3

        self.p = self.p + self.v * dt + 0.5 * a_inertial * (dt ** 2)
        self.v = self.v + a_inertial * dt
        self.R = self.R @ dR

        # Continuous-time error-state Jacobian F_c (16x16)
        Fc = np.zeros((16, 16))
        Fc[0:3, 3:6] = np.eye(3)
        Fc[3:6, 6:9] = -self.R @ hat_so3(a_b)
        Fc[3:6, 12:15] = -self.R
        Fc[6:9, 6:9] = -hat_so3(w)
        Fc[6:9, 9:12] = -np.eye(3)

        # Second-order discretisation F = I + Fc*dt + 0.5*(Fc*dt)^2
        F = np.eye(16) + Fc * dt + 0.5 * (Fc @ Fc) * (dt ** 2)

        Qc = np.zeros((16, 16))
        Qc[:15, :15] = np.diag([
            1e-9, 1e-9, 1e-9,
            sigma_a ** 2, sigma_a ** 2, sigma_a ** 2,
            sigma_g ** 2, sigma_g ** 2, sigma_g ** 2,
            sigma_bg ** 2, sigma_bg ** 2, sigma_bg ** 2,
            sigma_ba ** 2, sigma_ba ** 2, sigma_ba ** 2,
        ])
        Qc[15, 15] = self.barometer_bias_random_walk**2
        Qd = 0.5 * (F @ Qc @ F.T + Qc) * dt
        self.P = F @ self.P @ F.T + Qd
        self.P = 0.5 * (self.P + self.P.T)

    def _inject_and_joseph_update(self, H: np.ndarray, y: np.ndarray, R_meas: np.ndarray) -> None:
        S = H @ self.P @ H.T + R_meas
        K = np.linalg.solve(S, H @ self.P).T
        dx = K @ y
        I_KH = np.eye(self.P.shape[0]) - K @ H
        self.P = I_KH @ self.P @ I_KH.T + K @ R_meas @ K.T
        self.P = 0.5 * (self.P + self.P.T)

        # Inject error state into nominal manifold
        self.p += dx[0:3]
        self.v += dx[3:6]
        self.R = self.R @ exp_so3(dx[6:9])
        # Polar re-orthogonalisation guard
        U, _, Vt = np.linalg.svd(self.R)
        self.R = U @ Vt
        if np.linalg.det(self.R) < 0:
            U[:, -1] *= -1.0
            self.R = U @ Vt
        self.b_g += dx[9:12]
        self.b_a += dx[12:15]
        self.barometer_bias_pa += float(dx[15])

    def update_mocap_pose(
        self,
        p_meas: np.ndarray,
        R_meas_pose: np.ndarray,
        sigma_p: float = 0.005,
        sigma_rot: float = 0.005,
    ) -> None:
        """Fuse 6-DoF MoCap position and attitude measurements."""
        H = np.zeros((6, 16))
        H[0:3, 0:3] = np.eye(3)
        H[3:6, 6:9] = np.eye(3)

        # Right-invariant attitude residual R^T * R_meas = exp(dtheta)
        R_err = self.R.T @ R_meas_pose
        tr = np.clip(0.5 * (np.trace(R_err) - 1.0), -1.0, 1.0)
        ang = float(np.arccos(tr))
        if ang < 1e-8:
            dtheta = vee_so3(0.5 * (R_err - R_err.T))
        else:
            dtheta = (ang / (2.0 * np.sin(ang))) * vee_so3(R_err - R_err.T)

        y = np.concatenate([np.asarray(p_meas, dtype=float) - self.p, dtheta])
        Rm = np.diag([sigma_p ** 2] * 3 + [sigma_rot ** 2] * 3)
        self._inject_and_joseph_update(H, y, Rm)

    def reset_navigation_state(
        self,
        p_meas: np.ndarray,
        R_meas: np.ndarray,
        v_meas: np.ndarray,
        sigma_p: float,
        sigma_rot: float,
        sigma_v: float = 0.25,
    ) -> None:
        """Reinitialise navigation states after persistent absolute-pose divergence."""
        position = np.asarray(p_meas, dtype=float)
        rotation = np.asarray(R_meas, dtype=float)
        velocity = np.asarray(v_meas, dtype=float)
        if position.shape != (3,) or velocity.shape != (3,) or rotation.shape != (3, 3):
            raise ValueError("Navigation reset requires 3-vectors and a 3 by 3 rotation")
        if not all(np.all(np.isfinite(value)) for value in (position, rotation, velocity)):
            raise ValueError("Navigation reset values must be finite")
        if (not np.isfinite(sigma_p) or sigma_p <= 0.0
                or not np.isfinite(sigma_rot) or sigma_rot <= 0.0
                or not np.isfinite(sigma_v) or sigma_v <= 0.0):
            raise ValueError("Navigation reset uncertainties must be finite and positive")
        if not np.allclose(rotation.T @ rotation, np.eye(3), atol=1e-6) or np.linalg.det(rotation) <= 0.0:
            raise ValueError("Navigation reset attitude must be a proper rotation")

        self.p = position.copy()
        self.v = velocity.copy()
        self.R = rotation.copy()
        navigation_indices = np.arange(9)
        self.P[navigation_indices, :] = 0.0
        self.P[:, navigation_indices] = 0.0
        self.P[0:3, 0:3] = np.eye(3) * sigma_p ** 2
        self.P[3:6, 3:6] = np.eye(3) * sigma_v ** 2
        self.P[6:9, 6:9] = np.eye(3) * sigma_rot ** 2

    def update_position(
        self,
        p_meas: np.ndarray,
        sigma_p: float = 0.02,
        measurement_covariance: np.ndarray | None = None,
    ) -> None:
        """Fuse a position measurement with scalar or full covariance."""
        position = np.asarray(p_meas, dtype=float)
        if position.shape != (3,) or not np.all(np.isfinite(position)):
            raise ValueError("Position measurement must be a finite three-vector")
        H = np.zeros((3, 16))
        H[0:3, 0:3] = np.eye(3)
        y = position - self.p
        if measurement_covariance is None:
            if not np.isfinite(sigma_p) or sigma_p <= 0.0:
                raise ValueError("sigma_p must be finite and positive")
            Rm = (sigma_p ** 2) * np.eye(3)
        else:
            Rm = np.asarray(measurement_covariance, dtype=float)
            if Rm.shape != (3, 3) or not np.all(np.isfinite(Rm)):
                raise ValueError("Position covariance must be a finite 3 by 3 matrix")
            if not np.allclose(Rm, Rm.T, atol=1e-12):
                raise ValueError("Position covariance must be symmetric")
            if np.min(np.linalg.eigvalsh(Rm)) <= 0.0:
                raise ValueError("Position covariance must be positive definite")
        self._inject_and_joseph_update(H, y, Rm)

    def update_altitude(self, altitude_m: float, variance_m2: float) -> None:
        """Fuse an ENU vertical-position measurement."""
        if not np.isfinite(altitude_m):
            raise ValueError("Altitude measurement must be finite")
        if not np.isfinite(variance_m2) or variance_m2 <= 0.0:
            raise ValueError("Altitude variance must be finite and positive")
        H = np.zeros((1, 16))
        H[0, 2] = 1.0
        residual = np.array([float(altitude_m) - self.p[2]])
        self._inject_and_joseph_update(H, residual, np.array([[float(variance_m2)]]))

    def update_barometric_pressure(
        self,
        measured_pressure_pa: float,
        expected_pressure_pa: float,
        pressure_gradient_pa_per_m: float,
        measurement_variance_pa2: float,
    ) -> None:
        """Fuse absolute pressure while estimating its slowly varying sensor bias."""
        values = (measured_pressure_pa, expected_pressure_pa, pressure_gradient_pa_per_m,
                  measurement_variance_pa2)
        if not all(np.isfinite(value) for value in values):
            raise ValueError("Barometer update values must be finite")
        if measured_pressure_pa <= 0.0 or expected_pressure_pa <= 0.0:
            raise ValueError("Absolute pressure values must be positive")
        if pressure_gradient_pa_per_m >= 0.0:
            raise ValueError("Pressure gradient must be negative with increasing altitude")
        if measurement_variance_pa2 <= 0.0:
            raise ValueError("Barometer measurement variance must be positive")
        H = np.zeros((1, 16))
        H[0, 2] = pressure_gradient_pa_per_m
        H[0, 15] = 1.0
        residual = np.array([
            measured_pressure_pa - expected_pressure_pa - self.barometer_bias_pa
        ])
        self._inject_and_joseph_update(
            H, residual, np.array([[measurement_variance_pa2]])
        )
