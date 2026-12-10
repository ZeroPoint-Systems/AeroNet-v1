import numpy as np
import pytest

from aerospace.experiments.motor_response_parity import simulate_trace


@pytest.mark.parametrize("dt", [0.001, 0.0025, 0.005])
def test_python_motor_state_matches_gazebo_sim8_filter_equation(dt):
    trace = simulate_trace(dt)
    assert np.all(np.diff(trace["time_s"]) > 0.0)
    assert trace["max_abs_error_rad_s"] < 1e-9
    assert trace["rmse_rad_s"] < 1e-10
    # The zero command starts at 0.45 s, leaving five time constants before
    # the 0.55 s endpoint; 300*exp(-5) is approximately 2.02 rad/s.
    assert trace["python_rad_s"][-1, 0] < 3.0


def test_motor_response_rejects_non_dividing_time_step():
    with pytest.raises(ValueError, match="divide the campaign duration"):
        simulate_trace(0.003)
