import csv
import json
from dataclasses import replace

import pytest

from aeronet2.telemetry import TelemetryRecord, check_stream, write_csv, write_jsonl


def sample(t=0.1, *, measured=None, truth=None, units=None):
    return TelemetryRecord(
        experiment_id="exp-1", run_id="run-1", vehicle_id="uav-1",
        vehicle_type="quadrotor", stream_id="imu", sensor_type="imu",
        simulation_time_s=t, wall_time_unix_s=1000 + t, frame_id="body_frd",
        units=units or {"specific_force_x": "m/s^2", "accel_x": "m/s^2"},
        measured=measured or {"specific_force_x": 0.2},
        estimated={"accel_x": 0.1}, ground_truth=truth or {"accel_x": 0.0},
        uncertainty={"accel_x": 0.02}, provenance="simulated",
    )


def test_record_keeps_measurement_estimate_and_truth_separate():
    record = sample()
    data = record.as_dict()
    assert data["measured"] != data["estimated"]
    assert data["ground_truth"] != data["estimated"]
    assert data["frame_id"] == "body_frd" and data["units"]["accel_x"] == "m/s^2"


@pytest.mark.parametrize("kwargs", [
    {"t": -1},
    {"measured": {"x": float("nan")}, "units": {"x": "m"}},
    {"truth": {"x": float("inf")}, "units": {"x": "m", "specific_force_x": "m/s^2"}},
])
def test_invalid_values_are_rejected(kwargs):
    with pytest.raises(ValueError):
        sample(**kwargs)


def test_stream_check_does_not_merge_independent_streams():
    records = [sample(0.2), sample(0.1), sample(0.1)]
    records[2] = replace(records[2], stream_id="gnss", sensor_type="gnss",
                         units={"east": "m"}, measured={"east": 1.0},
                         estimated=None, ground_truth=None, uncertainty=None,
                         provenance="observed")
    issues = check_stream(records)
    assert [issue.code for issue in issues] == ["non_monotonic_time"]


def test_jsonl_and_csv_round_trip_preserve_layers(tmp_path):
    record = sample()
    jsonl = tmp_path / "nested" / "telemetry.jsonl"
    csv_path = tmp_path / "telemetry.csv"
    assert write_jsonl(jsonl, [record]) == 1
    assert write_csv(csv_path, [record]) == 1
    decoded = json.loads(jsonl.read_text().splitlines()[0])
    assert decoded["ground_truth"] == {"accel_x": 0.0}
    with csv_path.open(newline="") as handle:
        row = next(csv.DictReader(handle))
    assert json.loads(row["estimated"]) == {"accel_x": 0.1}
    assert row["provenance"] == "simulated"
