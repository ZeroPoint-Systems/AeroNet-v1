"""Environmental wind field and AR(1) Dryden-like turbulence generator."""

import numpy as np


class WindField:
    def __init__(self, steady_wind: np.ndarray | None = None, gust_amp: float = 0.15,
                 turb_std: float = 0.05, tau_turb: float = 0.5, seed: int = 0) -> None:
        self.steady = np.zeros(3) if steady_wind is None else np.asarray(steady_wind, dtype=float)
        self.gust_amp = gust_amp
        self.turb_std = turb_std
        self.tau_turb = tau_turb
        self.rng = np.random.default_rng(seed)
        self.turb_state = np.zeros(3)

    def sample(self, t: float, dt: float, agent_idx: int = 0) -> np.ndarray:
        alpha = np.exp(-dt / self.tau_turb)
        self.turb_state = alpha * self.turb_state + self.turb_std * np.sqrt(1.0 - alpha ** 2) * self.rng.normal(size=3)
        gust = np.array([
            self.gust_amp * np.sin(1.2 * t + 0.7 * agent_idx),
            0.7 * self.gust_amp * np.cos(0.9 * t + 0.3 * agent_idx),
            0.0,
        ])
        return self.steady + gust + self.turb_state
