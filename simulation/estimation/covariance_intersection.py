"""Random-walk Kalman filtering with covariance-intersection peer fusion.

The implementation assumes that local and peer estimates describe the same
state in the same frame. CI avoids assuming independent estimation errors;
it does not establish consistency when an input covariance is itself
inconsistent, nor does this class align delayed or differently framed data.
"""

from __future__ import annotations

import math

import numpy as np
from numpy.typing import ArrayLike

from simulation.estimation.covariance_intersection_core import fuse_gaussians
from simulation.sensing.observation import Observation


class CovarianceIntersectionEstimator:
    """Linear random-walk estimator whose peer updates use covariance intersection.

    `process_noise_covariance` is the continuous-time random-walk spectral
    density; `predict(dt)` adds ``Q * dt``. The CI weight is selected by a
    deterministic grid search minimising covariance trace (or log determinant).
    """

    def __init__(
        self,
        initial_mean: ArrayLike,
        initial_covariance: ArrayLike,
        process_noise_covariance: ArrayLike,
        *,
        criterion: str = "trace",
        grid_size: int = 1001,
    ) -> None:
        mean = np.asarray(initial_mean, dtype=float)
        covariance = np.asarray(initial_covariance, dtype=float)
        process_noise = np.asarray(process_noise_covariance, dtype=float)
        if mean.ndim == 2 and 1 in mean.shape:
            mean = mean.reshape(-1)
        if mean.ndim != 1 or mean.size == 0 or not np.all(np.isfinite(mean)):
            raise ValueError("initial_mean must be a finite non-empty vector")
        expected = (mean.size, mean.size)
        if covariance.shape != expected or process_noise.shape != expected:
            raise ValueError(f"covariances must both have shape {expected}")
        if not np.all(np.isfinite(covariance)) or not np.all(np.isfinite(process_noise)):
            raise ValueError("covariances must contain only finite values")
        if not np.allclose(covariance, covariance.T, rtol=1e-9, atol=1e-12):
            raise ValueError("initial_covariance must be symmetric")
        if not np.allclose(process_noise, process_noise.T, rtol=1e-9, atol=1e-12):
            raise ValueError("process_noise_covariance must be symmetric")
        covariance = (covariance + covariance.T) / 2.0
        process_noise = (process_noise + process_noise.T) / 2.0
        try:
            np.linalg.cholesky(covariance)
        except np.linalg.LinAlgError as exc:
            raise ValueError("initial_covariance must be positive definite") from exc
        if np.linalg.eigvalsh(process_noise).min() < -1e-12:
            raise ValueError("process_noise_covariance must be positive semidefinite")
        if criterion not in ("trace", "logdet"):
            raise ValueError("criterion must be 'trace' or 'logdet'")
        if not isinstance(grid_size, int) or grid_size < 2:
            raise ValueError("grid_size must be an integer of at least 2")

        self._mean = mean.copy()
        self._covariance = covariance
        self._process_noise = process_noise
        self._criterion = criterion
        self._grid_size = grid_size
        self._last_fusion_weight: float | None = None

    @property
    def last_fusion_weight(self) -> float | None:
        """Weight assigned to the local estimate by the most recent CI update."""
        return self._last_fusion_weight

    def predict(self, dt: float) -> None:
        if not math.isfinite(dt) or dt < 0:
            raise ValueError("dt must be finite and non-negative")
        self._covariance += self._process_noise * dt

    def update(self, observation: Observation) -> None:
        value = np.asarray(observation.value, dtype=float)
        noise = np.asarray(observation.covariance, dtype=float)
        dimension = self._mean.size
        if value.shape != (dimension,) or noise.shape != (dimension, dimension):
            raise ValueError("observation dimension does not match estimator state")
        innovation_covariance = self._covariance + noise
        gain = np.linalg.solve(innovation_covariance, self._covariance.T).T
        self._mean += gain @ (value - self._mean)
        residual_map = np.eye(dimension) - gain
        self._covariance = (
            residual_map @ self._covariance @ residual_map.T
            + gain @ noise @ gain.T
        )
        self._covariance = (self._covariance + self._covariance.T) / 2.0

    def incorporate_peer_estimate(
        self, sender_id: str, mean: ArrayLike, covariance: ArrayLike
    ) -> None:
        if not sender_id:
            raise ValueError("sender_id must be a non-empty string")
        fused_mean, fused_covariance, weight = fuse_gaussians(
            self._mean,
            self._covariance,
            mean,
            covariance,
            criterion=self._criterion,
            grid_size=self._grid_size,
        )
        self._mean = fused_mean
        self._covariance = fused_covariance
        self._last_fusion_weight = weight

    def estimate(self) -> np.ndarray:
        return self._mean.copy()

    def covariance(self) -> np.ndarray:
        return self._covariance.copy()
