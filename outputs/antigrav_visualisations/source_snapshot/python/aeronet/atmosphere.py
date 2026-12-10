"""Reproducible lower-troposphere atmosphere and wind models.

The thermodynamic profile uses the ISA tropospheric lapse-rate equations with
explicit weather perturbations. Turbulence is a seeded Ornstein-Uhlenbeck
velocity process (a useful stochastic surrogate, not a validated Dryden model).
All wind vectors use local ENU axes; altitude is metres above the model datum.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

G0_MPS2 = 9.80665
R_D_J_KG_K = 287.05287
R_V_J_KG_K = 461.495
T0_K = 288.15
P0_PA = 101325.0
LAPSE_K_PER_M = 0.0065
TROPOPAUSE_M = 11000.0


@dataclass(frozen=True)
class AtmosphericState:
    simulation_time_s: float
    altitude_m: float
    temperature_k: float
    pressure_pa: float
    relative_humidity: float
    density_kg_m3: float
    wind_velocity_enu_mps: tuple[float, float, float]


@dataclass(frozen=True)
class AtmosphereConfig:
    temperature_offset_k: float = 0.0
    pressure_scale: float = 1.0
    humidity_fraction: float = 0.5
    diurnal_temperature_amplitude_k: float = 0.0
    diurnal_period_s: float = 86400.0
    pressure_variation_fraction: float = 0.0
    humidity_variation_fraction: float = 0.0

    def __post_init__(self) -> None:
        if not all(np.isfinite(v) for v in (self.temperature_offset_k,
                                             self.pressure_scale,
                                             self.humidity_fraction,
                                             self.diurnal_temperature_amplitude_k,
                                             self.diurnal_period_s,
                                             self.pressure_variation_fraction,
                                             self.humidity_variation_fraction)):
            raise ValueError("atmosphere configuration values must be finite")
        if self.pressure_scale <= 0 or self.diurnal_period_s <= 0:
            raise ValueError("pressure scale and diurnal period must be positive")
        if not 0.0 <= self.humidity_fraction <= 1.0:
            raise ValueError("humidity_fraction must lie in [0, 1]")
        if abs(self.pressure_variation_fraction) >= 1.0:
            raise ValueError("pressure variation magnitude must be less than one")
        if abs(self.humidity_variation_fraction) > 1.0:
            raise ValueError("humidity variation magnitude must not exceed one")


class AtmosphereModel:
    """ISA troposphere with explicit weather offsets and supplied ENU wind."""

    def __init__(self, config: AtmosphereConfig = AtmosphereConfig()):
        self.config = config

    def sample(self, altitude_m: float, simulation_time_s: float,
               position_enu_m: tuple[float, float, float] | np.ndarray,
               wind_velocity_enu_mps: tuple[float, float, float] = (0.0, 0.0, 0.0)) -> AtmosphericState:
        if not np.isfinite(altitude_m) or not 0.0 <= altitude_m <= TROPOPAUSE_M:
            raise ValueError("ISA model supports altitude from 0 to 11,000 m")
        if not np.isfinite(simulation_time_s) or simulation_time_s < 0:
            raise ValueError("simulation_time_s must be finite and non-negative")
        base_temperature = T0_K - LAPSE_K_PER_M * altitude_m
        p_isa = P0_PA * (base_temperature / T0_K) ** (G0_MPS2 / (R_D_J_KG_K * LAPSE_K_PER_M))
        phase = 2.0 * np.pi * simulation_time_s / self.config.diurnal_period_s
        temperature = base_temperature + self.config.temperature_offset_k
        temperature += self.config.diurnal_temperature_amplitude_k * np.sin(phase)
        pressure = p_isa * self.config.pressure_scale
        pressure *= 1.0 + self.config.pressure_variation_fraction * np.sin(phase)
        humidity = self.config.humidity_fraction + self.config.humidity_variation_fraction * np.sin(phase)
        if not 0.0 <= humidity <= 1.0:
            raise ValueError("time-varying relative humidity left the physical range [0, 1]")
        if temperature <= 0 or pressure <= 0:
            raise ValueError("weather configuration produced non-physical temperature or pressure")

        # Buck saturation vapour pressure over liquid water, valid near ordinary
        # atmospheric temperatures; clamp only round-off at the dry/saturated ends.
        temp_c = temperature - 273.15
        saturation_pa = 611.21 * np.exp((18.678 - temp_c / 234.5) * (temp_c / (257.14 + temp_c)))
        vapour_pa = min(humidity * saturation_pa, pressure * 0.99)
        density = ((pressure - vapour_pa) / (R_D_J_KG_K * temperature)
                   + vapour_pa / (R_V_J_KG_K * temperature))
        position = np.asarray(position_enu_m, dtype=float)
        wind = np.asarray(wind_velocity_enu_mps, dtype=float)
        if position.shape != (3,) or not np.all(np.isfinite(position)):
            raise ValueError("position must be a finite ENU three-vector")
        if wind.shape != (3,) or not np.all(np.isfinite(wind)):
            raise ValueError("wind velocity must be a finite ENU three-vector")
        return AtmosphericState(
            simulation_time_s=float(simulation_time_s), altitude_m=float(altitude_m),
            temperature_k=float(temperature), pressure_pa=float(pressure),
            relative_humidity=float(humidity),
            density_kg_m3=float(density), wind_velocity_enu_mps=tuple(map(float, wind)),
        )
