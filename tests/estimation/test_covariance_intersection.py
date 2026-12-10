import numpy as np
import pytest

from simulation.estimation.covariance_intersection import CovarianceIntersectionEstimator
from simulation.sensing.observation import Observation


def make_estimator(mean=0.0, variance=1.0):
    return CovarianceIntersectionEstimator(
        [mean], [[variance]], [[0.0]], grid_size=101
    )


def test_peer_fusion_is_no_more_confident_than_independent_kalman_fusion():
    estimator = make_estimator()
    estimator.incorporate_peer_estimate("agent-b", [2.0], [[1.0]])

    assert 0.0 <= estimator.last_fusion_weight <= 1.0
    assert estimator.covariance()[0, 0] == pytest.approx(1.0)
    assert estimator.covariance()[0, 0] > 0.5
    assert estimator.estimate()[0] == pytest.approx(2.0)


def test_local_observation_updates_mean_and_covariance():
    estimator = make_estimator()
    estimator.update(Observation("agent-a", 0.0, np.array([10.0]), np.array([[1.0]])))

    assert estimator.estimate()[0] == pytest.approx(5.0)
    assert estimator.covariance()[0, 0] == pytest.approx(0.5)


def test_prediction_scales_process_noise_with_time():
    estimator = CovarianceIntersectionEstimator([0.0], [[1.0]], [[0.2]])
    estimator.predict(2.0)

    assert estimator.covariance()[0, 0] == pytest.approx(1.4)


def test_invalid_time_step_and_sender_are_rejected():
    estimator = make_estimator()
    with pytest.raises(ValueError):
        estimator.predict(-0.1)
    with pytest.raises(ValueError):
        estimator.incorporate_peer_estimate("", [0.0], [[1.0]])


def test_estimate_accessors_return_copies():
    estimator = make_estimator()
    estimate = estimator.estimate()
    covariance = estimator.covariance()
    estimate[0] = 100.0
    covariance[0, 0] = 100.0

    assert estimator.estimate()[0] == pytest.approx(0.0)
    assert estimator.covariance()[0, 0] == pytest.approx(1.0)
