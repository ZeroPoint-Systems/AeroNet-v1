"""GNSS pseudorange observations from supplied satellite states."""

from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np


SPEED_OF_LIGHT_MPS = 299_792_458.0


def satellite_elevation_deg(
    receiver_ecef_m: np.ndarray,
    satellite_ecef_m: np.ndarray,
    latitude_rad: float,
    longitude_rad: float,
) -> float:
    """Calculate geometric elevation using the supplied geodetic location."""
    receiver = np.asarray(receiver_ecef_m, dtype=float)
    satellite = np.asarray(satellite_ecef_m, dtype=float)
    if (not np.isfinite(latitude_rad) or not np.isfinite(longitude_rad)
            or abs(latitude_rad) > math.pi / 2.0 or abs(longitude_rad) > math.pi):
        raise ValueError("Geodetic angles must be finite and in range")
    if receiver.shape != (3,) or satellite.shape != (3,):
        raise ValueError("ECEF positions must be three-vectors")
    if not np.all(np.isfinite(receiver)) or not np.all(np.isfinite(satellite)):
        raise ValueError("ECEF positions must be finite")
    delta = satellite - receiver
    distance = float(np.linalg.norm(delta))
    if distance <= 0.0:
        raise ValueError("Satellite and receiver positions must differ")
    up = np.array([
        math.cos(latitude_rad) * math.cos(longitude_rad),
        math.cos(latitude_rad) * math.sin(longitude_rad),
        math.sin(latitude_rad),
    ])
    sine_elevation = float(np.clip(np.dot(delta, up) / distance, -1.0, 1.0))
    return math.degrees(math.asin(sine_elevation))


def select_visible_satellites(
    receiver_ecef_m: np.ndarray,
    satellite_positions_ecef_m: dict[str, np.ndarray],
    latitude_rad: float,
    longitude_rad: float,
    minimum_elevation_deg: float = 10.0,
) -> tuple[set[str], dict[str, float]]:
    if not -90.0 <= minimum_elevation_deg <= 90.0:
        raise ValueError("minimum_elevation_deg must be between -90 and 90")
    elevations = {
        satellite_id: satellite_elevation_deg(
            receiver_ecef_m, position, latitude_rad, longitude_rad
        )
        for satellite_id, position in satellite_positions_ecef_m.items()
    }
    visible = {
        satellite_id for satellite_id, elevation in elevations.items()
        if elevation >= minimum_elevation_deg
    }
    return visible, elevations


@dataclass
class GNSSReceiver:
    pseudorange_std_m: float = 2.0
    pseudorange_rate_std_mps: float = 0.1
    initial_clock_bias_s: float = 0.0
    initial_clock_drift_sps: float = 0.0
    clock_bias_walk_s_per_sqrt_s: float = 1.0e-9
    clock_drift_walk_sps_per_sqrt_s: float = 1.0e-11
    seed: int = 0

    def __post_init__(self) -> None:
        scales = (
            self.pseudorange_std_m,
            self.pseudorange_rate_std_mps,
            self.clock_bias_walk_s_per_sqrt_s,
            self.clock_drift_walk_sps_per_sqrt_s,
        )
        if any(not np.isfinite(value) or value < 0.0 for value in scales):
            raise ValueError("Noise scales must be finite and non-negative")
        if not np.isfinite(self.initial_clock_bias_s) or not np.isfinite(self.initial_clock_drift_sps):
            raise ValueError("Initial receiver clock state must be finite")
        self._clock_bias_s = float(self.initial_clock_bias_s)
        self._clock_drift_sps = float(self.initial_clock_drift_sps)
        self._last_time_s: float | None = None
        self._rng = np.random.default_rng(self.seed)

    def measure(
        self,
        time_s: float,
        receiver_position_ecef_m: np.ndarray,
        receiver_velocity_ecef_mps: np.ndarray,
        satellite_positions_ecef_m: dict[str, np.ndarray],
        satellite_velocities_ecef_mps: dict[str, np.ndarray],
        visible_satellite_ids: set[str],
        satellite_clock_bias_s: dict[str, float] | None = None,
        satellite_clock_drift_sps: dict[str, float] | None = None,
        path_delay_m: dict[str, float] | None = None,
        available: bool = True,
    ) -> dict:
        if not np.isfinite(time_s) or time_s < 0.0:
            raise ValueError("time_s must be finite and non-negative")
        if self._last_time_s is not None and time_s <= self._last_time_s:
            raise ValueError("GNSS measurement times must increase")
        receiver_position = np.asarray(receiver_position_ecef_m, dtype=float)
        receiver_velocity = np.asarray(receiver_velocity_ecef_mps, dtype=float)
        if receiver_position.shape != (3,) or receiver_velocity.shape != (3,):
            raise ValueError("Receiver ECEF position and velocity must be three-vectors")
        if not np.all(np.isfinite(receiver_position)) or not np.all(np.isfinite(receiver_velocity)):
            raise ValueError("Receiver ECEF state must be finite")

        dt = 0.0 if self._last_time_s is None else time_s - self._last_time_s
        self._clock_bias_s += self._clock_drift_sps * dt
        self._clock_bias_s += self._rng.normal(
            0.0, self.clock_bias_walk_s_per_sqrt_s * math.sqrt(dt)
        )
        self._clock_drift_sps += self._rng.normal(
            0.0, self.clock_drift_walk_sps_per_sqrt_s * math.sqrt(dt)
        )
        self._last_time_s = float(time_s)

        if not available:
            return {
                "time_s": float(time_s), "frame": "ECEF", "status": "outage",
                "units": {"time_s": "s", "pseudorange_m": "m", "pseudorange_rate_mps": "m/s"},
                "measurements": [],
            }

        sat_bias = satellite_clock_bias_s or {}
        sat_drift = satellite_clock_drift_sps or {}
        delays = path_delay_m or {}
        measurements = []
        for satellite_id in sorted(visible_satellite_ids):
            if satellite_id not in satellite_positions_ecef_m or satellite_id not in satellite_velocities_ecef_mps:
                raise ValueError(f"Missing satellite state for {satellite_id}")
            position = np.asarray(satellite_positions_ecef_m[satellite_id], dtype=float)
            velocity = np.asarray(satellite_velocities_ecef_mps[satellite_id], dtype=float)
            if position.shape != (3,) or velocity.shape != (3,):
                raise ValueError(f"Satellite state for {satellite_id} must use three-vectors")
            if not np.all(np.isfinite(position)) or not np.all(np.isfinite(velocity)):
                raise ValueError(f"Satellite state for {satellite_id} must be finite")
            path = float(delays.get(satellite_id, 0.0))
            if not np.isfinite(path) or path < 0.0:
                raise ValueError("Path delays must be finite and non-negative")
            line = position - receiver_position
            distance = float(np.linalg.norm(line))
            if distance <= 0.0:
                raise ValueError(f"Satellite {satellite_id} coincides with the receiver")
            line_of_sight = line / distance
            satellite_bias = float(sat_bias.get(satellite_id, 0.0))
            satellite_drift = float(sat_drift.get(satellite_id, 0.0))
            if not np.isfinite(satellite_bias) or not np.isfinite(satellite_drift):
                raise ValueError(f"Satellite clock data for {satellite_id} must be finite")
            range_rate = float(np.dot(line_of_sight, velocity - receiver_velocity))
            range_rate += SPEED_OF_LIGHT_MPS * (
                self._clock_drift_sps - satellite_drift
            )
            pseudorange = distance + SPEED_OF_LIGHT_MPS * (
                self._clock_bias_s - satellite_bias
            ) + path
            measurements.append({
                "satellite_id": satellite_id,
                "pseudorange_m": float(pseudorange + self._rng.normal(0.0, self.pseudorange_std_m)),
                "pseudorange_rate_mps": float(
                    range_rate + self._rng.normal(0.0, self.pseudorange_rate_std_mps)
                ),
                "pseudorange_std_m": float(self.pseudorange_std_m),
                "pseudorange_rate_std_mps": float(self.pseudorange_rate_std_mps),
            })
        return {
            "time_s": float(time_s), "frame": "ECEF", "status": "valid",
            "units": {"time_s": "s", "pseudorange_m": "m", "pseudorange_rate_mps": "m/s"},
            "measurements": measurements,
        }


def solve_pseudorange_position(
    measurements: list[dict],
    satellite_positions_ecef_m: dict[str, np.ndarray],
    initial_position_ecef_m: np.ndarray,
    satellite_clock_bias_s: dict[str, float] | None = None,
    maximum_iterations: int = 12,
    position_tolerance_m: float = 1.0e-5,
) -> dict:
    """Weighted least-squares position and receiver-clock estimate."""
    if len(measurements) < 4:
        raise ValueError("At least four pseudorange measurements are required")
    if (not isinstance(maximum_iterations, int) or maximum_iterations < 1
            or not np.isfinite(position_tolerance_m) or position_tolerance_m <= 0.0):
        raise ValueError("Iteration limit and position tolerance must be positive")
    sat_positions = []
    ranges = []
    standard_deviations = []
    sat_bias = satellite_clock_bias_s or {}
    for measurement in measurements:
        satellite_id = measurement["satellite_id"]
        if satellite_id not in satellite_positions_ecef_m:
            raise ValueError(f"Missing satellite position for {satellite_id}")
        sat_positions.append(np.asarray(satellite_positions_ecef_m[satellite_id], dtype=float))
        clock_bias = float(sat_bias.get(satellite_id, 0.0))
        if not np.isfinite(clock_bias):
            raise ValueError(f"Satellite clock bias for {satellite_id} must be finite")
        ranges.append(float(measurement["pseudorange_m"]) + SPEED_OF_LIGHT_MPS * clock_bias)
        standard_deviations.append(float(measurement["pseudorange_std_m"]))
    sat_positions = np.asarray(sat_positions, dtype=float)
    ranges = np.asarray(ranges, dtype=float)
    standard_deviations = np.asarray(standard_deviations, dtype=float)
    position = np.asarray(initial_position_ecef_m, dtype=float).copy()
    if position.shape != (3,) or not np.all(np.isfinite(position)):
        raise ValueError("Initial position must be a finite ECEF three-vector")
    if sat_positions.shape != (len(measurements), 3) or not np.all(np.isfinite(sat_positions)):
        raise ValueError("Satellite positions must be finite ECEF three-vectors")
    if not np.all(np.isfinite(ranges)) or np.any(standard_deviations <= 0.0):
        raise ValueError("Pseudoranges must be finite and standard deviations positive")

    clock_bias_m = 0.0
    design = np.empty((len(measurements), 4), dtype=float)
    weights = 1.0 / standard_deviations**2
    converged = False
    for _ in range(maximum_iterations):
        delta = position[None, :] - sat_positions
        geometric_ranges = np.linalg.norm(delta, axis=1)
        if np.any(geometric_ranges <= 0.0):
            raise ValueError("Initial estimate coincides with a satellite")
        design[:, :3] = delta / geometric_ranges[:, None]
        design[:, 3] = 1.0
        residual = ranges - geometric_ranges - clock_bias_m
        normal = design.T @ (weights[:, None] * design)
        if np.linalg.matrix_rank(normal) < 4:
            raise ValueError("Satellite geometry is rank deficient")
        covariance = np.linalg.inv(normal)
        update = covariance @ design.T @ (weights * residual)
        position += update[:3]
        clock_bias_m += float(update[3])
        if float(np.linalg.norm(update)) <= position_tolerance_m:
            converged = True
            break

    if not converged:
        raise RuntimeError(
            f"Pseudorange solution did not converge in {maximum_iterations} iterations"
        )

    delta = position[None, :] - sat_positions
    final_ranges = np.linalg.norm(delta, axis=1)
    design[:, :3] = delta / final_ranges[:, None]
    design[:, 3] = 1.0
    residual = ranges - final_ranges - clock_bias_m
    geometry = design.T @ design
    if np.linalg.matrix_rank(geometry) < 4:
        raise ValueError("Satellite geometry is rank deficient")
    geometry_covariance = np.linalg.inv(geometry)
    covariance = np.linalg.inv(design.T @ (weights[:, None] * design))
    return {
        "position_ecef_m": position,
        "receiver_clock_bias_m": clock_bias_m,
        "residual_rms_m": float(np.sqrt(np.mean(residual**2))),
        "pdop": float(np.sqrt(np.trace(geometry_covariance[:3, :3]))),
        "gdop": float(np.sqrt(np.trace(geometry_covariance))),
        "covariance": covariance,
        "iterations": _ + 1,
    }


def solve_pseudorange_velocity(
    measurements: list[dict],
    satellite_positions_ecef_m: dict[str, np.ndarray],
    satellite_velocities_ecef_mps: dict[str, np.ndarray],
    estimated_position_ecef_m: np.ndarray,
    satellite_clock_drift_sps: dict[str, float] | None = None,
) -> dict:
    """Estimate ECEF velocity and receiver clock drift from range rates."""
    if len(measurements) < 4:
        raise ValueError("At least four pseudorange-rate measurements are required")
    position = np.asarray(estimated_position_ecef_m, dtype=float)
    if position.shape != (3,) or not np.all(np.isfinite(position)):
        raise ValueError("Estimated position must be a finite ECEF three-vector")
    sat_drift = satellite_clock_drift_sps or {}
    design = np.empty((len(measurements), 4), dtype=float)
    corrected_rates = np.empty(len(measurements), dtype=float)
    standard_deviations = np.empty(len(measurements), dtype=float)
    for row, measurement in enumerate(measurements):
        satellite_id = measurement["satellite_id"]
        if satellite_id not in satellite_positions_ecef_m or satellite_id not in satellite_velocities_ecef_mps:
            raise ValueError(f"Missing satellite state for {satellite_id}")
        satellite_position = np.asarray(satellite_positions_ecef_m[satellite_id], dtype=float)
        satellite_velocity = np.asarray(satellite_velocities_ecef_mps[satellite_id], dtype=float)
        if (satellite_position.shape != (3,) or satellite_velocity.shape != (3,)
                or not np.all(np.isfinite(satellite_position))
                or not np.all(np.isfinite(satellite_velocity))):
            raise ValueError(f"Satellite state for {satellite_id} must be finite ECEF three-vectors")
        delta = satellite_position - position
        distance = float(np.linalg.norm(delta))
        if distance <= 0.0:
            raise ValueError(f"Satellite {satellite_id} coincides with the estimated receiver")
        line_of_sight = delta / distance
        design[row, :3] = -line_of_sight
        design[row, 3] = 1.0
        satellite_drift = float(sat_drift.get(satellite_id, 0.0))
        if not np.isfinite(satellite_drift):
            raise ValueError(f"Satellite clock drift for {satellite_id} must be finite")
        corrected_rates[row] = (
            float(measurement["pseudorange_rate_mps"])
            - float(np.dot(line_of_sight, satellite_velocity))
            + SPEED_OF_LIGHT_MPS * satellite_drift
        )
        standard_deviations[row] = float(measurement["pseudorange_rate_std_mps"])
    if (not np.all(np.isfinite(corrected_rates)) or not np.all(np.isfinite(standard_deviations))
            or np.any(standard_deviations <= 0.0)):
        raise ValueError("Range rates must be finite and standard deviations positive")
    weights = 1.0 / standard_deviations**2
    normal = design.T @ (weights[:, None] * design)
    if np.linalg.matrix_rank(normal) < 4:
        raise ValueError("Satellite velocity geometry is rank deficient")
    covariance = np.linalg.inv(normal)
    estimate = covariance @ design.T @ (weights * corrected_rates)
    return {
        "velocity_ecef_mps": estimate[:3],
        "receiver_clock_drift_mps": float(estimate[3]),
        "receiver_clock_drift_sps": float(estimate[3] / SPEED_OF_LIGHT_MPS),
        "covariance": covariance,
    }
