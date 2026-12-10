import numpy as np
import pytest

from aerospace.sensors.imu_noise import IMUNoiseModel


def test_zero_noise_preserves_signal_and_requires_monotonic_time():
    model = IMUNoiseModel(0.0, 0.0, 0.0, 0.0, seed=5)
    omega = np.array([0.1, -0.2, 0.3])
    specific_force = np.array([1.0, 2.0, 9.81])
    measured_omega, measured_force = model.measure(0.0, omega, specific_force)
    assert np.array_equal(measured_omega, omega)
    assert np.array_equal(measured_force, specific_force)
    with pytest.raises(ValueError, match="must increase"):
        model.measure(0.0, omega, specific_force)


def test_seed_reproduces_noise_and_bias_walk():
    first = IMUNoiseModel(seed=31)
    repeat = IMUNoiseModel(seed=31)
    samples = []
    repeated = []
    for stamp in (0.0, 0.01, 0.02):
        samples.append(first.measure(stamp, np.zeros(3), np.zeros(3)))
        repeated.append(repeat.measure(stamp, np.zeros(3), np.zeros(3)))
    for a, b in zip(samples, repeated):
        assert np.array_equal(a[0], b[0])
        assert np.array_equal(a[1], b[1])


def test_white_noise_variance_matches_configured_scale():
    model = IMUNoiseModel(
        sigma_gyro_radps=0.02,
        sigma_accel_mps2=0.2,
        gyro_bias_walk=0.0,
        accel_bias_walk=0.0,
        seed=47,
    )
    gyro = []
    accel = []
    for index in range(5000):
        w, a = model.measure(index * 0.01, np.zeros(3), np.zeros(3))
        gyro.append(w[0])
        accel.append(a[0])
    assert abs(np.mean(gyro)) < 0.001
    assert abs(np.std(gyro, ddof=1) - 0.02) < 0.001
    assert abs(np.mean(accel)) < 0.01
    assert abs(np.std(accel, ddof=1) - 0.2) < 0.01
