"""Aerodynamic drag and angular-rate force coupling models."""

from dataclasses import dataclass
import numpy as np


@dataclass
class AeroDragModel:
    lin_drag: np.ndarray = None
    quad_drag: np.ndarray = None
    om_force_coupling: float = 0.40

    def __post_init__(self) -> None:
        if self.lin_drag is None:
            self.lin_drag = np.array([0.08, 0.08, 0.12], dtype=float)
        if self.quad_drag is None:
            self.quad_drag = np.array([0.015, 0.015, 0.025], dtype=float)

    def body_specific_force(self, v_body: np.ndarray, omega_body: np.ndarray) -> np.ndarray:
        a_drag = -self.lin_drag * v_body - self.quad_drag * np.abs(v_body) * v_body
        a_coup = np.array([
            self.om_force_coupling * omega_body[1],
            -self.om_force_coupling * omega_body[0],
            0.0,
        ], dtype=float)
        return a_drag + a_coup
