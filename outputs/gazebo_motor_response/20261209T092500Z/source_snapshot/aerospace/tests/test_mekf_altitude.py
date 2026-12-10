import numpy as np
import pytest

from aerospace.estimation.mekf_se3 import MultiplicativeEKF15


def make_filter():
    covariance = np.eye(15) * 0.1
    covariance[2, 5] = covariance[5, 2] = 0.04
    return MultiplicativeEKF15(np.zeros(3), np.zeros(3), np.eye(3), P0=covariance)


def test_altitude_update_reduces_vertical_uncertainty_and_updates_correlated_velocity():
    estimator = make_filter()
    prior_z_variance = estimator.P[2, 2]
    prior_vz_variance = estimator.P[5, 5]
    estimator.update_altitude(2.0, 0.01)
    assert estimator.p[2] > 0.0
    assert estimator.v[2] > 0.0
    assert estimator.P[2, 2] < prior_z_variance
    assert estimator.P[5, 5] < prior_vz_variance
    assert np.allclose(estimator.P, estimator.P.T, atol=1e-12)
    assert np.min(np.linalg.eigvalsh(estimator.P)) >= -1e-12


def test_pressure_update_estimates_correlated_bias_and_bias_random_walk():
    estimator = make_filter()
    initial_bias_variance = estimator.P[15, 15]
    estimator.update_barometric_pressure(101330.0, 101325.0, -12.0, 2.25)
    assert estimator.barometer_bias_pa > 0.0
    assert estimator.P[15, 15] < initial_bias_variance
    before_propagation = estimator.P[15, 15]
    estimator.propagate_imu(
        np.zeros(3), np.array([0.0, 0.0, 9.81]), 1.0,
        sigma_g=0.0, sigma_a=0.0, sigma_bg=0.0, sigma_ba=0.0,
    )
    assert estimator.P[15, 15] > before_propagation
    assert np.allclose(estimator.P, estimator.P.T, atol=1e-12)
    assert np.min(np.linalg.eigvalsh(estimator.P)) >= -1e-12


@pytest.mark.parametrize("altitude,variance", [(float("nan"), 1.0), (1.0, 0.0), (1.0, -1.0)])
def test_altitude_update_rejects_invalid_measurements(altitude, variance):
    with pytest.raises(ValueError):
        make_filter().update_altitude(altitude, variance)
