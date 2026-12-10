import numpy as np
import pytest

from aeronet.atmosphere import AtmosphereConfig, AtmosphereModel
from aerospace.actuators.motor_dynamics import QuadrotorActuators
from aerospace.aerodynamics.drag_models import AeroDragModel
from aerospace.environment.wind_models import WindField
from aerospace.multirotor.quadrotor_6dof import QuadrotorVehicle


def test_sea_level_isa_and_moist_air_density_are_plausible():
    dry = AtmosphereModel(AtmosphereConfig(humidity_fraction=0.0)).sample(0.0, 0.0, (0, 0, 0))
    moist = AtmosphereModel(AtmosphereConfig(humidity_fraction=0.8)).sample(0.0, 0.0, (0, 0, 0))
    assert dry.temperature_k == pytest.approx(288.15)
    assert dry.pressure_pa == pytest.approx(101325.0)
    assert dry.density_kg_m3 == pytest.approx(1.225, abs=0.002)
    assert moist.density_kg_m3 < dry.density_kg_m3


def test_pressure_density_decrease_with_altitude_and_temperature_changes_with_time():
    model = AtmosphereModel(AtmosphereConfig(
        diurnal_temperature_amplitude_k=2.0, diurnal_period_s=100.0,
        pressure_variation_fraction=0.01, humidity_variation_fraction=0.1,
    ))
    low = model.sample(0, 0, (0, 0, 0))
    high = model.sample(1000, 0, (0, 0, 1000))
    later = model.sample(0, 25, (0, 0, 0))
    assert high.pressure_pa < low.pressure_pa
    assert high.density_kg_m3 < low.density_kg_m3
    assert later.temperature_k == pytest.approx(low.temperature_k + 2.0)
    assert later.pressure_pa > low.pressure_pa
    assert later.relative_humidity > low.relative_humidity


def test_seeded_wind_repeats_and_atmosphere_preserves_enu_wind():
    first = WindField(steady_wind=np.array([3.0, 0.0, 0.0]), turb_std=0.5,
                      tau_turb=2.0, seed=7)
    second = WindField(steady_wind=np.array([3.0, 0.0, 0.0]), turb_std=0.5,
                       tau_turb=2.0, seed=7)
    a = [first.sample(k * 0.1, 0.1) for k in range(8)]
    b = [second.sample(k * 0.1, 0.1) for k in range(8)]
    assert np.allclose(a, b)
    assert np.linalg.norm(a[0] - np.array([3.0, 0.0, 0.0])) < 2.0
    ambient = AtmosphereModel().sample(20.0, 0.7, (0, 0, 20), a[-1])
    assert np.allclose(ambient.wind_velocity_enu_mps, a[-1])


def test_invalid_weather_inputs_are_rejected():
    with pytest.raises(ValueError):
        AtmosphereConfig(humidity_fraction=1.1)
    with pytest.raises(ValueError):
        AtmosphereModel().sample(12000, 0, (0, 0, 12000))


def test_multirotor_drag_uses_air_relative_velocity():
    aero = AeroDragModel(lin_drag=np.array([0.1, 0.1, 0.1]),
                         quad_drag=np.zeros(3), om_force_coupling=0.0)
    vehicle = QuadrotorVehicle(
        mass=2.0, actuators=QuadrotorActuators(tau_motor=1e-9), aero=aero,
    )
    state = vehicle.initial_hover_state()
    state["v"] = np.array([4.0, 0.0, 0.0])
    args = (state, 2 * vehicle.g, np.zeros(3), np.zeros(3), 0.01)
    no_wind = vehicle.step(*args)
    matched_wind = vehicle.step(*args, wind_velocity_enu_mps=np.array([4.0, 0.0, 0.0]))
    assert matched_wind["v"][0] > no_wind["v"][0]
    assert matched_wind["v"][0] == pytest.approx(4.0, abs=1e-9)
