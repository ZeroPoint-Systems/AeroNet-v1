"""MIL-F-8785C Dryden continuous atmospheric turbulence and battery voltage-sag models."""

from __future__ import annotations

import numpy as np


class DrydenTurbulence3D:
    """Discrete-time forming-filter approximation of 3D Dryden wind turbulence."""

    def __init__(
        self,
        altitude_m: float = 20.0,
        airspeed_mps: float = 6.0,
        sigma_u: float = 0.6,
        sigma_v: float = 0.6,
        sigma_w: float = 0.35,
        seed: int = 123,
    ) -> None:
        self.h = max(3.0, float(altitude_m))
        self.V = max(1.0, float(airspeed_mps))
        self.Lu = self.h / ((0.177 + 0.0027 * self.h) ** 1.2)
        self.Lv = self.Lu
        self.Lw = self.h
        self.sigma_u = float(sigma_u)
        self.sigma_v = float(sigma_v)
        self.sigma_w = float(sigma_w)
        self.rng = np.random.default_rng(seed)
        self.u_g = 0.0
        self.v_state = np.zeros(2)
        self.w_state = np.zeros(2)

    def step(self, dt: float) -> np.ndarray:
        """Advance Dryden turbulence filters by dt seconds and return [u_g, v_g, w_g] m/s."""
        eta = self.rng.normal(size=3) / np.sqrt(max(dt, 1e-6))

        # Longitudinal first-order forming filter
        tau_u = self.Lu / self.V
        k_u = self.sigma_u * np.sqrt(2.0 * tau_u)
        self.u_g += ((-self.u_g + k_u * eta[0]) / tau_u) * dt

        # Lateral second-order forming filter
        tau_v = self.Lv / self.V
        kv = self.sigma_v * np.sqrt(tau_v / np.pi)
        dv0 = self.v_state[1]
        dv1 = -(2.0 / tau_v) * self.v_state[1] - (1.0 / (tau_v ** 2)) * self.v_state[0] + kv * eta[1]
        self.v_state[0] += dv0 * dt
        self.v_state[1] += dv1 * dt
        v_g = self.v_state[0] / (tau_v ** 2) + np.sqrt(3.0) * self.v_state[1] / tau_v

        # Vertical second-order forming filter
        tau_w = self.Lw / self.V
        kw = self.sigma_w * np.sqrt(tau_w / np.pi)
        dw0 = self.w_state[1]
        dw1 = -(2.0 / tau_w) * self.w_state[1] - (1.0 / (tau_w ** 2)) * self.w_state[0] + kw * eta[2]
        self.w_state[0] += dw0 * dt
        self.w_state[1] += dw1 * dt
        w_g = self.w_state[0] / (tau_w ** 2) + np.sqrt(3.0) * self.w_state[1] / tau_w

        return np.array([self.u_g, v_g, w_g], dtype=float)


class BatteryVoltageSagModel:
    """LiPo 4S equivalent-circuit voltage sag and thrust-derating model."""

    def __init__(
        self,
        v_nom: float = 16.8,
        v_min: float = 13.2,
        r_internal: float = 0.035,
        capacity_ah: float = 2.2,
    ) -> None:
        self.v_nom = float(v_nom)
        self.v_min = float(v_min)
        self.r_int = float(r_internal)
        self.cap_coulombs = float(capacity_ah) * 3600.0
        self.soc = 1.0

    def step(self, total_thrust_n: float, dt: float) -> tuple[float, float]:
        """Advance discharge by dt and return (terminal_voltage, thrust_scale_factor)."""
        current_a = max(1.0, 2.2 * total_thrust_n)
        self.soc = max(0.05, self.soc - (current_a * dt) / self.cap_coulombs)
        v_oc = self.v_min + (self.v_nom - self.v_min) * (0.2 + 0.8 * self.soc)
        v_term = max(self.v_min, v_oc - current_a * self.r_int)
        thrust_scale = np.clip(v_term / self.v_nom, 0.7, 1.05)
        return float(v_term), float(thrust_scale)
