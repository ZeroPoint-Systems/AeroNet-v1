import numpy as np
import pytest

from aerospace.sensors.barometer import (
    BarometerSensor,
    TropospherePressure,
    pressure_altitude_variance,
    pressure_to_altitude,
)


def test_pressure_profile_matches_sea_level_and_troposphere_reference():
    profile = TropospherePressure()
    assert profile.pressure(0.0, 0.0) == pytest.approx(101325.0)
    assert profile.pressure(1000.0, 0.0) == pytest.approx(89874.56, abs=0.1)
    assert profile.pressure(1000.0, 0.0) < profile.pressure(0.0, 0.0)


def test_pressure_altitude_is_inverse_and_uncertainty_matches_finite_difference():
    profile = TropospherePressure()
    for height in (0.0, 5.0, 100.0, 1000.0, 8000.0):
        pressure = profile.pressure(height, 0.0)
        assert pressure_to_altitude(pressure) == pytest.approx(height, abs=2e-9)

    pressure = profile.pressure(250.0, 0.0)
    variance = 4.0
    analytic = pressure_altitude_variance(pressure, variance)
    step = 1e-3
    derivative = (pressure_to_altitude(pressure + step) -
                  pressure_to_altitude(pressure - step)) / (2.0 * step)
    assert analytic == pytest.approx(derivative**2 * variance, rel=1e-7)
    height = 250.0
    gradient = profile.pressure_gradient(height, 0.0)
    finite_difference = (profile.pressure(height + step, 0.0) -
                         profile.pressure(height - step, 0.0)) / (2.0 * step)
    assert gradient == pytest.approx(finite_difference, rel=1e-8)


def test_pressure_weather_variation_and_seeded_sensor_are_reproducible():
    profile = TropospherePressure(pressure_variation_fraction=0.01, pressure_period_s=100.0)
    assert profile.pressure(0.0, 25.0) > profile.pressure(0.0, 0.0)
    first = BarometerSensor(seed=31)
    second = BarometerSensor(seed=31)
    readings_a = [first.measure(t, profile.pressure(100.0, t)) for t in (0.0, 1.0, 2.0)]
    readings_b = [second.measure(t, profile.pressure(100.0, t)) for t in (0.0, 1.0, 2.0)]
    assert readings_a == readings_b
    assert all(item.variance_pa2 == pytest.approx(2.25) for item in readings_a)


def test_barometer_rejects_invalid_times_pressure_and_altitude():
    sensor = BarometerSensor()
    sensor.measure(0.0, 101325.0)
    with pytest.raises(ValueError):
        sensor.measure(0.0, 101325.0)
    with pytest.raises(ValueError):
        sensor.measure(1.0, 0.0)
    with pytest.raises(ValueError):
        TropospherePressure().pressure(12000.0, 1.0)
    with pytest.raises(ValueError):
        pressure_to_altitude(120000.0)


def test_altitude_variance_rejects_invalid_covariance():
    with pytest.raises(ValueError):
        pressure_altitude_variance(101325.0, 0.0)
