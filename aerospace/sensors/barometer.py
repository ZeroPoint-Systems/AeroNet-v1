"""Tropospheric pressure profile and stochastic pressure sensor model."""

from __future__ import annotations

from dataclasses import dataclass
import math

import numpy as np


G0_MPS2 = 9.80665
R_D_J_KG_K = 287.05287
T0_K = 288.15
P0_PA = 101325.0
LAPSE_K_PER_M = 0.0065
TROPOPAUSE_M = 11000.0
MIN_PRESSURE_ALTITUDE_M = -1000.0


@dataclass(frozen=True)
class PressureReading:
    time_s: float
    pressure_pa: float
    variance_pa2: float


@dataclass(frozen=True)
class TropospherePressure:
    sea_level_pressure_pa: float = P0_PA
    sea_level_temperature_k: float = T0_K
    lapse_rate_k_per_m: float = LAPSE_K_PER_M
    pressure_scale: float = 1.0
    pressure_variation_fraction: float = 0.0
    pressure_period_s: float = 86400.0

    def __post_init__(self) -> None:
        values = (
            self.sea_level_pressure_pa, self.sea_level_temperature_k,
            self.lapse_rate_k_per_m, self.pressure_scale,
            self.pressure_variation_fraction, self.pressure_period_s,
        )
        if not all(np.isfinite(value) for value in values):
            raise ValueError("Atmospheric pressure parameters must be finite")
        if (self.sea_level_pressure_pa <= 0.0 or self.sea_level_temperature_k <= 0.0
                or self.lapse_rate_k_per_m < 0.0 or self.pressure_scale <= 0.0
                or abs(self.pressure_variation_fraction) >= 1.0
                or self.pressure_period_s <= 0.0):
            raise ValueError("Atmospheric pressure parameters are outside their physical range")

    def pressure(self, altitude_m: float, time_s: float) -> float:
        if not np.isfinite(altitude_m) or not 0.0 <= altitude_m <= TROPOPAUSE_M:
            raise ValueError("Altitude must lie between 0 and 11,000 m")
        if not np.isfinite(time_s) or time_s < 0.0:
            raise ValueError("Time must be finite and non-negative")
        temperature = self.sea_level_temperature_k - self.lapse_rate_k_per_m * altitude_m
        if temperature <= 0.0:
            raise ValueError("Atmospheric temperature must remain positive")
        if self.lapse_rate_k_per_m == 0.0:
            exponent = G0_MPS2 * altitude_m / (R_D_J_KG_K * temperature)
            base_pressure = self.sea_level_pressure_pa * math.exp(-exponent)
        else:
            base_pressure = self.sea_level_pressure_pa * (
                temperature / self.sea_level_temperature_k
            ) ** (G0_MPS2 / (R_D_J_KG_K * self.lapse_rate_k_per_m))
        phase = 2.0 * math.pi * time_s / self.pressure_period_s
        weather_scale = 1.0 + self.pressure_variation_fraction * math.sin(phase)
        return float(base_pressure * self.pressure_scale * weather_scale)

    def pressure_gradient(self, altitude_m: float, time_s: float) -> float:
        pressure = self.pressure(altitude_m, time_s)
        temperature = self.sea_level_temperature_k - self.lapse_rate_k_per_m * altitude_m
        return float(-pressure * G0_MPS2 / (R_D_J_KG_K * temperature))


class BarometerSensor:
    def __init__(
        self,
        pressure_noise_std_pa: float = 1.5,
        bias_random_walk_pa_per_sqrt_s: float = 0.05,
        seed: int = 23,
    ) -> None:
        if (not np.isfinite(pressure_noise_std_pa) or pressure_noise_std_pa < 0.0
                or not np.isfinite(bias_random_walk_pa_per_sqrt_s)
                or bias_random_walk_pa_per_sqrt_s < 0.0):
            raise ValueError("Barometer noise scales must be finite and non-negative")
        self.pressure_noise_std_pa = float(pressure_noise_std_pa)
        self.bias_random_walk_pa_per_sqrt_s = float(bias_random_walk_pa_per_sqrt_s)
        self._rng = np.random.default_rng(seed)
        self._bias_pa = 0.0
        self._last_time_s: float | None = None

    def measure(self, time_s: float, ambient_pressure_pa: float) -> PressureReading:
        if not np.isfinite(time_s) or time_s < 0.0:
            raise ValueError("Time must be finite and non-negative")
        if not np.isfinite(ambient_pressure_pa) or ambient_pressure_pa <= 0.0:
            raise ValueError("Ambient pressure must be finite and positive")
        if self._last_time_s is not None and time_s <= self._last_time_s:
            raise ValueError("Barometer measurement times must increase")
        dt = 0.0 if self._last_time_s is None else time_s - self._last_time_s
        self._bias_pa += self._rng.normal(
            0.0, self.bias_random_walk_pa_per_sqrt_s * math.sqrt(dt)
        )
        self._last_time_s = float(time_s)
        pressure = ambient_pressure_pa + self._bias_pa + self._rng.normal(
            0.0, self.pressure_noise_std_pa
        )
        if pressure <= 0.0:
            raise RuntimeError("Barometer noise produced non-positive absolute pressure")
        return PressureReading(
            time_s=float(time_s), pressure_pa=float(pressure),
            variance_pa2=self.pressure_noise_std_pa**2,
        )


def pressure_to_altitude(
    pressure_pa: float,
    sea_level_pressure_pa: float = P0_PA,
    sea_level_temperature_k: float = T0_K,
    lapse_rate_k_per_m: float = LAPSE_K_PER_M,
) -> float:
    values = (pressure_pa, sea_level_pressure_pa, sea_level_temperature_k, lapse_rate_k_per_m)
    if not all(np.isfinite(value) for value in values):
        raise ValueError("Pressure-altitude inputs must be finite")
    if pressure_pa <= 0.0 or sea_level_pressure_pa <= 0.0 or sea_level_temperature_k <= 0.0:
        raise ValueError("Pressure and reference temperature must be positive")
    if lapse_rate_k_per_m <= 0.0:
        raise ValueError("A positive lapse rate is required for troposphere inversion")
    exponent = R_D_J_KG_K * lapse_rate_k_per_m / G0_MPS2
    temperature_ratio = (pressure_pa / sea_level_pressure_pa) ** exponent
    altitude = sea_level_temperature_k / lapse_rate_k_per_m * (1.0 - temperature_ratio)
    if not MIN_PRESSURE_ALTITUDE_M <= altitude <= TROPOPAUSE_M:
        raise ValueError("Pressure maps outside the supported troposphere")
    return float(altitude)


def pressure_altitude_variance(
    pressure_pa: float,
    pressure_variance_pa2: float,
    sea_level_pressure_pa: float = P0_PA,
    sea_level_pressure_variance_pa2: float = 0.0,
    sea_level_temperature_k: float = T0_K,
    lapse_rate_k_per_m: float = LAPSE_K_PER_M,
) -> float:
    altitude = pressure_to_altitude(
        pressure_pa, sea_level_pressure_pa, sea_level_temperature_k, lapse_rate_k_per_m
    )
    if (not np.isfinite(pressure_variance_pa2) or pressure_variance_pa2 <= 0.0
            or not np.isfinite(sea_level_pressure_variance_pa2)
            or sea_level_pressure_variance_pa2 < 0.0):
        raise ValueError("Pressure variances must be finite and valid")
    temperature = sea_level_temperature_k - lapse_rate_k_per_m * altitude
    dh_dp = -R_D_J_KG_K * temperature / (G0_MPS2 * pressure_pa)
    exponent = R_D_J_KG_K * lapse_rate_k_per_m / G0_MPS2
    dh_dp0 = (sea_level_temperature_k / lapse_rate_k_per_m * exponent
              * (pressure_pa / sea_level_pressure_pa) ** exponent / sea_level_pressure_pa)
    return float(dh_dp**2 * pressure_variance_pa2 + dh_dp0**2 * sea_level_pressure_variance_pa2)
