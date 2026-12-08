import pytest

from simulation.environment import AtmosphereConfig, AtmosphereModel


def test_isa_sea_level_reference_and_humidity_density_effect():
    dry = AtmosphereModel(AtmosphereConfig(humidity_fraction=0.0)).sample(0, 0, (0, 0, 0))
    humid = AtmosphereModel(AtmosphereConfig(humidity_fraction=0.8)).sample(0, 0, (0, 0, 0))
    assert dry.temperature_k == pytest.approx(288.15)
    assert dry.pressure_pa == pytest.approx(101325.0)
    assert dry.density_kg_m3 == pytest.approx(1.225, abs=0.002)
    assert humid.density_kg_m3 < dry.density_kg_m3


def test_altitude_and_weather_time_are_explicit():
    model = AtmosphereModel(AtmosphereConfig(
        diurnal_temperature_amplitude_k=2.0, diurnal_period_s=100.0,
        pressure_variation_fraction=0.01, humidity_variation_fraction=0.1,
    ))
    ground = model.sample(0, 0, (0, 0, 0))
    elevated = model.sample(1000, 0, (0, 0, 1000), (4, 1, 0.2))
    warm = model.sample(0, 25, (0, 0, 0))
    assert elevated.pressure_pa < ground.pressure_pa
    assert elevated.density_kg_m3 < ground.density_kg_m3
    assert warm.temperature_k == pytest.approx(ground.temperature_k + 2)
    assert warm.pressure_pa > ground.pressure_pa
    assert warm.relative_humidity > ground.relative_humidity
    assert elevated.wind_velocity_enu_mps == (4, 1, 0.2)


def test_invalid_altitude_humidity_and_wind_are_rejected():
    with pytest.raises(ValueError):
        AtmosphereConfig(humidity_fraction=1.1)
    with pytest.raises(ValueError):
        AtmosphereModel().sample(12000, 0, (0, 0, 12000))
    with pytest.raises(ValueError):
        AtmosphereModel().sample(10, 0, (0, 0, 10), (0, 0))
