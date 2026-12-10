import numpy as np
import pytest

from aerospace.estimation.mekf_se3 import MultiplicativeEKF15


def test_navigation_reset_recovers_pose_velocity_and_uncertainty():
    estimator = MultiplicativeEKF15(np.zeros(3), np.zeros(3), np.eye(3))
    estimator.b_g[:] = 0.01
    estimator.p[:] = [0.0, 0.0, -4.0]
    estimator.v[:] = [1.0, 2.0, 3.0]
    estimator.P[0, 9] = estimator.P[9, 0] = 1e-4

    position = np.array([1.0, -2.0, 1.2])
    velocity = np.array([0.2, -0.1, 0.8])
    estimator.reset_navigation_state(position, np.eye(3), velocity, 0.005, 0.005, 0.25)

    assert np.allclose(estimator.p, position)
    assert np.allclose(estimator.v, velocity)
    assert np.allclose(estimator.b_g, np.full(3, 0.01))
    assert np.allclose(np.diag(estimator.P)[:9], [0.005**2] * 3 + [0.25**2] * 3 + [0.005**2] * 3)
    assert np.allclose(estimator.P[:9, 9:], 0.0)
    assert np.allclose(estimator.P, estimator.P.T, atol=1e-12)
    assert np.min(np.linalg.eigvalsh(estimator.P)) >= -1e-12


@pytest.mark.parametrize("position,rotation,velocity", [
    ([np.nan, 0.0, 0.0], np.eye(3), np.zeros(3)),
    ([0.0, 0.0, 0.0], np.zeros((3, 3)), np.zeros(3)),
    ([0.0, 0.0, 0.0], np.eye(3), [np.inf, 0.0, 0.0]),
])
def test_navigation_reset_rejects_invalid_state(position, rotation, velocity):
    estimator = MultiplicativeEKF15(np.zeros(3), np.zeros(3), np.eye(3))
    with pytest.raises(ValueError):
        estimator.reset_navigation_state(position, rotation, velocity, 0.005, 0.005)
