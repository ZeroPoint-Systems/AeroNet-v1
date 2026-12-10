import numpy as np
import pytest

from aerospace.estimation.gnss_fusion import fuse_gnss_position_solution
from aerospace.estimation.mekf_se3 import MultiplicativeEKF15
from aerospace.rigid_body.geodesy import (
    ecef_covariance_to_enu,
    ecef_position_to_enu,
    ecef_to_enu_rotation,
    geodetic_to_ecef,
)
from aerospace.sensors.gnss_pseudorange import GNSSReceiver, solve_pseudorange_position


def test_geodetic_origin_and_local_enu_axes():
    latitude = np.deg2rad(-37.72)
    longitude = np.deg2rad(145.05)
    origin = geodetic_to_ecef(latitude, longitude, 100.0)
    rotation = ecef_to_enu_rotation(latitude, longitude)
    enu_position = np.array([14.0, -8.0, 3.0])
    ecef_position = origin + rotation.T @ enu_position

    assert np.allclose(ecef_position_to_enu(ecef_position, origin, latitude, longitude), enu_position)
    assert np.allclose(ecef_position_to_enu(origin, origin, latitude, longitude), np.zeros(3))


def test_covariance_rotation_preserves_spectrum_and_trace():
    latitude = np.deg2rad(-37.72)
    longitude = np.deg2rad(145.05)
    covariance = np.array([[4.0, 0.4, 0.1], [0.4, 2.0, -0.2], [0.1, -0.2, 1.0]])
    converted = ecef_covariance_to_enu(covariance, latitude, longitude)

    assert np.allclose(np.linalg.eigvalsh(converted), np.linalg.eigvalsh(covariance))
    assert np.isclose(np.trace(converted), np.trace(covariance))


def test_wls_gnss_solution_fuses_as_enu_measurement_with_covariance():
    latitude = np.deg2rad(-37.72)
    longitude = np.deg2rad(145.05)
    origin = geodetic_to_ecef(latitude, longitude, 120.0)
    rotation = ecef_to_enu_rotation(latitude, longitude)
    measured_enu = np.array([5.0, -3.0, 2.0])
    covariance_ecef = np.diag([4.0, 9.0, 16.0])
    solution = {
        "position_ecef_m": origin + rotation.T @ measured_enu,
        "covariance": np.pad(covariance_ecef, ((0, 1), (0, 1)), constant_values=0.0),
    }
    solution["covariance"][3, 3] = 1.0
    estimator = MultiplicativeEKF15(
        p0=measured_enu + np.array([2.0, -1.0, 1.5]),
        v0=np.zeros(3),
        R0=np.eye(3),
        P0=np.diag([100.0] * 3 + [1.0] * 12),
    )
    prior_error = np.linalg.norm(estimator.p - measured_enu)

    record = fuse_gnss_position_solution(
        estimator, solution, origin, latitude, longitude
    )

    assert record["frame"] == "ENU"
    assert record["source"] == "gnss_pseudorange_wls"
    assert np.allclose(record["position_enu_m"], measured_enu, atol=1e-8)
    assert np.linalg.norm(estimator.p - measured_enu) < prior_error
    assert np.linalg.eigvalsh(estimator.P).min() > -1e-10


def test_gnss_fusion_rejects_invalid_solution_covariance():
    latitude = np.deg2rad(-37.72)
    longitude = np.deg2rad(145.05)
    origin = geodetic_to_ecef(latitude, longitude, 0.0)
    estimator = MultiplicativeEKF15(np.zeros(3), np.zeros(3), np.eye(3))
    solution = {"position_ecef_m": origin, "covariance": np.eye(3)}

    with pytest.raises(ValueError, match="4 by 4"):
        fuse_gnss_position_solution(estimator, solution, origin, latitude, longitude)


def test_pseudorange_measurement_to_wls_to_mekf_pipeline():
    latitude = np.deg2rad(-37.72)
    longitude = np.deg2rad(145.05)
    origin = geodetic_to_ecef(latitude, longitude, 120.0)
    true_enu = np.array([12.0, -7.0, 4.0])
    rotation = ecef_to_enu_rotation(latitude, longitude)
    truth_ecef = origin + rotation.T @ true_enu
    directions = np.array([
        [1.0, 0.1, 0.2], [-0.2, 1.0, 0.3], [0.2, -0.3, 1.0],
        [-1.0, -0.7, -0.5], [0.5, -1.0, -0.4], [-0.6, 0.2, 1.0],
    ])
    directions /= np.linalg.norm(directions, axis=1)[:, None]
    satellites = {
        f"G{index:02d}": truth_ecef + direction * 2.1e7
        for index, direction in enumerate(directions)
    }
    satellite_velocities = {key: np.zeros(3) for key in satellites}
    receiver = GNSSReceiver(
        pseudorange_std_m=0.1,
        pseudorange_rate_std_mps=0.1,
        initial_clock_bias_s=2e-6,
        clock_bias_walk_s_per_sqrt_s=0.0,
        clock_drift_walk_sps_per_sqrt_s=0.0,
        seed=4,
    )
    observation = receiver.measure(
        0.0, truth_ecef, np.zeros(3), satellites, satellite_velocities, set(satellites)
    )
    solution = solve_pseudorange_position(
        observation["measurements"], satellites, origin + np.array([50.0, -40.0, 20.0])
    )
    estimator = MultiplicativeEKF15(
        p0=true_enu + np.array([8.0, -6.0, 3.0]),
        v0=np.zeros(3),
        R0=np.eye(3),
        P0=np.diag([100.0] * 3 + [1.0] * 12),
    )

    fused = fuse_gnss_position_solution(
        estimator, solution, origin, latitude, longitude
    )

    assert np.linalg.norm(fused["position_enu_m"] - true_enu) < 0.2
    assert np.linalg.norm(estimator.p - true_enu) < np.linalg.norm(
        true_enu + np.array([8.0, -6.0, 3.0]) - true_enu
    )
