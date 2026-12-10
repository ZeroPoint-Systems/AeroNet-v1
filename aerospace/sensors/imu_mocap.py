"""IMU and motion-capture sensor noise and bias models."""

import numpy as np


class SensorSuite:
    def __init__(self, pos_std: float = 0.002, vel_std: float = 0.01,
                 gyro_std: float = 0.005, gyro_bias_std: float = 0.002, seed: int = 0) -> None:
        self.pos_std = pos_std
        self.vel_std = vel_std
        self.gyro_std = gyro_std
        self.rng = np.random.default_rng(seed)
        self.gyro_bias = self.rng.normal(0.0, gyro_bias_std, size=3)

    def measure(self, p: np.ndarray, v: np.ndarray, R: np.ndarray, om: np.ndarray) -> dict:
        return {
            "p": p + self.rng.normal(0.0, self.pos_std, size=3),
            "v": v + self.rng.normal(0.0, self.vel_std, size=3),
            "R": R,
            "om": om + self.gyro_bias + self.rng.normal(0.0, self.gyro_std, size=3),
        }
