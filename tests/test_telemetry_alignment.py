import pytest

from robotics.gazebo.telemetry_alignment import synchronized_minimum_separation


def test_minimum_separation_uses_timestamps_for_asynchronous_streams():
    a = [(0.0, 0.0, 0.0, 0.0), (2.0, 2.0, 0.0, 0.0)]
    b = [(0.5, 1.0, 1.0, 0.0), (1.5, 1.0, -1.0, 0.0)]
    distance, time_s, pair = synchronized_minimum_separation({"a": a, "b": b})
    assert distance == pytest.approx(0.0)
    assert time_s == pytest.approx(1.0)
    assert pair == ("a", "b")


def test_minimum_separation_refuses_bad_or_non_overlapping_streams():
    with pytest.raises(ValueError, match="strictly increasing"):
        synchronized_minimum_separation({
            "a": [(0.0, 0, 0, 0), (0.0, 1, 0, 0)],
            "b": [(0.0, 0, 1, 0), (1.0, 0, 1, 0)],
        })
    with pytest.raises(ValueError, match="no overlapping"):
        synchronized_minimum_separation({
            "a": [(0.0, 0, 0, 0), (1.0, 1, 0, 0)],
            "b": [(2.0, 0, 1, 0), (3.0, 0, 1, 0)],
        })
