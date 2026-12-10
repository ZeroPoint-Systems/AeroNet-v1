import numpy as np
import pytest

from aerospace.sensors.gnss_pseudorange import (
    GNSSReceiver,
    SPEED_OF_LIGHT_MPS,
    select_visible_satellites,
    solve_pseudorange_position,
    solve_pseudorange_velocity,
)


def _synthetic_satellites(receiver):
    directions = np.array([
        [1.0, 0.1, 0.2],
        [-0.2, 1.0, 0.3],
        [0.2, -0.3, 1.0],
        [-1.0, -0.7, -0.5],
        [0.5, -1.0, -0.4],
        [-0.6, 0.2, 1.0],
    ])
    directions /= np.linalg.norm(directions, axis=1)[:, None]
    positions = {f"G{index:02d}": receiver + direction * 2.1e7
                 for index, direction in enumerate(directions)}
    velocities = {key: np.zeros(3) for key in positions}
    return positions, velocities


def test_pseudoranges_solve_position_and_clock_without_returning_truth():
    truth = np.array([6_378_137.0, 20.0, -10.0])
    velocity = np.array([0.0, 0.0, 0.0])
    satellites, satellite_velocities = _synthetic_satellites(truth)
    receiver = GNSSReceiver(
        pseudorange_std_m=0.01,
        pseudorange_rate_std_mps=0.01,
        initial_clock_bias_s=2.0e-6,
        initial_clock_drift_sps=1.0e-8,
        clock_bias_walk_s_per_sqrt_s=0.0,
        clock_drift_walk_sps_per_sqrt_s=0.0,
        seed=3,
    )
    satellite_bias = {key: (index + 1) * 1e-7 for index, key in enumerate(satellites)}
    observation = receiver.measure(
        0.0, truth, velocity, satellites, satellite_velocities, set(satellites),
        satellite_clock_bias_s=satellite_bias,
    )
    solution = solve_pseudorange_position(
        observation["measurements"], satellites, truth + np.array([80.0, -55.0, 30.0]),
        satellite_clock_bias_s=satellite_bias,
    )
    assert np.linalg.norm(solution["position_ecef_m"] - truth) < 0.1
    assert abs(solution["receiver_clock_bias_m"] - SPEED_OF_LIGHT_MPS * 2e-6) < 0.1
    assert solution["pdop"] > 0.0
    assert "receiver_position_ecef_m" not in observation
    assert "receiver_velocity_ecef_mps" not in observation


def test_clock_drift_and_satellite_clock_corrections_have_expected_signs():
    receiver_position = np.array([6_378_137.0, 0.0, 0.0])
    satellite_position = receiver_position + np.array([2.0e7, 3.0e6, 4.0e6])
    positions = {f"G{i}": satellite_position + np.array([0.0, i * 1000.0, 0.0]) for i in range(4)}
    velocities = {key: np.zeros(3) for key in positions}
    model = GNSSReceiver(
        pseudorange_std_m=0.0,
        pseudorange_rate_std_mps=0.0,
        initial_clock_bias_s=2e-6,
        initial_clock_drift_sps=1e-7,
        clock_bias_walk_s_per_sqrt_s=0.0,
        clock_drift_walk_sps_per_sqrt_s=0.0,
    )
    model.measure(0.0, receiver_position, np.zeros(3), positions, velocities, set(positions))
    obs = model.measure(
        1.0, receiver_position, np.zeros(3), positions, velocities, set(positions),
        satellite_clock_bias_s={key: 1e-6 for key in positions},
    )
    actual = obs["measurements"][0]["pseudorange_m"]
    geometric = np.linalg.norm(positions["G0"] - receiver_position)
    assert np.isclose(actual, geometric + SPEED_OF_LIGHT_MPS * (2e-6 + 1e-7 - 1e-6))
    assert "path_delay_m" not in obs["measurements"][0]


def test_visibility_elevation_mask_and_outage_are_explicit():
    receiver = np.array([6_378_137.0, 0.0, 0.0])
    satellites = {
        "up": receiver + np.array([2.0e7, 0.0, 0.0]),
        "horizon": receiver + np.array([0.0, 2.0e7, 0.0]),
        "below": receiver + np.array([-2.0e7, 0.0, 0.0]),
    }
    visible, elevations = select_visible_satellites(
        receiver, satellites, latitude_rad=0.0, longitude_rad=0.0, minimum_elevation_deg=10.0
    )
    assert visible == {"up"}
    assert np.isclose(elevations["up"], 90.0)
    assert np.isclose(elevations["horizon"], 0.0)

    model = GNSSReceiver(clock_bias_walk_s_per_sqrt_s=0.0)
    result = model.measure(
        0.0, receiver, np.zeros(3), satellites,
        {key: np.zeros(3) for key in satellites}, set(), available=False,
    )
    assert result["status"] == "outage"
    assert result["measurements"] == []
    assert result["units"]["pseudorange_m"] == "m"


def test_solver_rejects_insufficient_and_rank_deficient_geometry():
    with pytest.raises(ValueError, match="four pseudorange"):
        solve_pseudorange_position([], {}, np.zeros(3))

    receiver = np.array([6_378_137.0, 0.0, 0.0])
    satellites = {f"G{i}": receiver + np.array([2.0e7, i * 1000.0, 0.0]) for i in range(4)}
    measurements = [
        {"satellite_id": key, "pseudorange_m": np.linalg.norm(position - receiver),
         "pseudorange_std_m": 1.0}
        for key, position in satellites.items()
    ]
    with pytest.raises(ValueError, match="rank deficient"):
        solve_pseudorange_position(measurements, satellites, receiver)


def test_position_solver_rejects_iteration_limit_without_convergence():
    truth = np.array([6_378_137.0, 20.0, -10.0])
    satellites, satellite_velocities = _synthetic_satellites(truth)
    receiver = GNSSReceiver(
        pseudorange_std_m=0.01,
        pseudorange_rate_std_mps=0.01,
        clock_bias_walk_s_per_sqrt_s=0.0,
        clock_drift_walk_sps_per_sqrt_s=0.0,
    )
    observation = receiver.measure(
        0.0, truth, np.zeros(3), satellites, satellite_velocities, set(satellites)
    )

    with pytest.raises(RuntimeError, match="did not converge in 1 iterations"):
        solve_pseudorange_position(
            observation["measurements"], satellites, np.zeros(3), maximum_iterations=1
        )


def test_range_rates_recover_velocity_and_receiver_clock_drift():
    receiver_position = np.array([6_378_137.0, 20.0, -10.0])
    receiver_velocity = np.array([4.0, -2.0, 1.0])
    receiver_clock_drift = 2.0e-8
    satellites, _ = _synthetic_satellites(receiver_position)
    satellite_velocities = {
        key: np.array([index * 100.0, -index * 35.0, index * 18.0])
        for index, key in enumerate(satellites)
    }
    satellite_drifts = {key: (index - 2) * 1e-10 for index, key in enumerate(satellites)}
    receiver = GNSSReceiver(
        pseudorange_std_m=0.02,
        pseudorange_rate_std_mps=0.01,
        initial_clock_drift_sps=receiver_clock_drift,
        clock_bias_walk_s_per_sqrt_s=0.0,
        clock_drift_walk_sps_per_sqrt_s=0.0,
        seed=11,
    )
    observation = receiver.measure(
        0.0, receiver_position, receiver_velocity, satellites, satellite_velocities,
        set(satellites), satellite_clock_drift_sps=satellite_drifts,
    )
    solution = solve_pseudorange_velocity(
        observation["measurements"], satellites, satellite_velocities, receiver_position,
        satellite_clock_drift_sps=satellite_drifts,
    )
    assert np.linalg.norm(solution["velocity_ecef_mps"] - receiver_velocity) < 0.1
    assert abs(solution["receiver_clock_drift_sps"] - receiver_clock_drift) < 1e-9
