"""Seeded white-noise and random-walk model for a three-axis IMU."""

from __future__ import annotations

import numpy as np


class IMUNoiseModel:
    def __init__(
        self,
        sigma_gyro_radps: float = 0.005,
        sigma_accel_mps2: float = 0.05,
        gyro_bias_walk: float = 1e-4,
        accel_bias_walk: float = 5e-4,
        seed: int = 19,
    ) -> None:
        values = (sigma_gyro_radps, sigma_accel_mps2, gyro_bias_walk, accel_bias_walk)
        if any(not np.isfinite(value) or value < 0.0 for value in values):
            raise ValueError("IMU noise and bias walk values must be finite and non-negative")
        self.sigma_gyro = float(sigma_gyro_radps)
        self.sigma_accel = float(sigma_accel_mps2)
        self.gyro_bias_walk = float(gyro_bias_walk)
        self.accel_bias_walk = float(accel_bias_walk)
        self.rng = np.random.default_rng(seed)
        self.gyro_bias = np.zeros(3)
        self.accel_bias = np.zeros(3)
        self.last_time: float | None = None

    def measure(
        self,
        timestamp_s: float,
        angular_velocity_radps: np.ndarray,
        specific_force_mps2: np.ndarray,
    ) -> tuple[np.ndarray, np.ndarray]:
        if not np.isfinite(timestamp_s) or timestamp_s < 0.0:
            raise ValueError("IMU time must be finite and non-negative")
        omega = np.asarray(angular_velocity_radps, dtype=float)
        acceleration = np.asarray(specific_force_mps2, dtype=float)
        if (omega.shape != (3,) or acceleration.shape != (3,)
                or not np.all(np.isfinite(omega)) or not np.all(np.isfinite(acceleration))):
            raise ValueError("IMU inputs must be finite three-vectors")
        if self.last_time is not None and timestamp_s <= self.last_time:
            raise ValueError("IMU sample times must increase")
        dt = 0.0 if self.last_time is None else timestamp_s - self.last_time
        self.last_time = float(timestamp_s)
        self.gyro_bias += self.rng.normal(0.0, self.gyro_bias_walk * np.sqrt(dt), size=3)
        self.accel_bias += self.rng.normal(0.0, self.accel_bias_walk * np.sqrt(dt), size=3)
        measured_omega = omega + self.gyro_bias + self.rng.normal(
            0.0, self.sigma_gyro, size=3
        )
        measured_acceleration = acceleration + self.accel_bias + self.rng.normal(
            0.0, self.sigma_accel, size=3
        )
        return measured_omega, measured_acceleration
