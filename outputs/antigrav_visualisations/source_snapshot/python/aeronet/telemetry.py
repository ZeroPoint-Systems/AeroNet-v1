"""Typed, provenance-preserving telemetry primitives for AeroNet.

All timestamps are seconds in simulation time unless a field says otherwise.
This module deliberately does not infer units or replace missing measurements
with ground truth.
"""

from __future__ import annotations

import csv
import json
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Iterable, Mapping


@dataclass(frozen=True, slots=True)
class TelemetryRecord:
    experiment_id: str
    run_id: str
    vehicle_id: str
    vehicle_type: str
    stream_id: str
    sensor_type: str
    simulation_time_s: float
    wall_time_unix_s: float
    frame_id: str
    units: Mapping[str, str]
    measured: Mapping[str, float]
    estimated: Mapping[str, float] | None = None
    ground_truth: Mapping[str, float] | None = None
    uncertainty: Mapping[str, float] | None = None
    sensor_healthy: bool = True
    provenance: str = "simulated"
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for name in ("experiment_id", "run_id", "vehicle_id", "vehicle_type",
                     "stream_id", "sensor_type", "frame_id", "provenance"):
            if not getattr(self, name):
                raise ValueError(f"{name} must be non-empty")
        for name in ("simulation_time_s", "wall_time_unix_s"):
            value = getattr(self, name)
            if not math.isfinite(value) or value < 0:
                raise ValueError(f"{name} must be finite and non-negative")
        for layer in (self.measured, self.estimated, self.ground_truth, self.uncertainty):
            if layer is None:
                continue
            if not layer:
                raise ValueError("present telemetry layers must not be empty")
            if any(not isinstance(k, str) or not k for k in layer):
                raise ValueError("channel names must be non-empty strings")
            if any(not math.isfinite(float(v)) for v in layer.values()):
                raise ValueError("telemetry values must be finite")
        if not self.units or any(not key or not unit for key, unit in self.units.items()):
            raise ValueError("each telemetry channel must have an explicit unit")
        channels = set(self.measured)
        for layer in (self.estimated, self.ground_truth, self.uncertainty):
            if layer is not None:
                channels.update(layer)
        if channels != set(self.units):
            raise ValueError("units must be supplied for every channel and no others")
        if self.uncertainty is not None and any(float(v) < 0 for v in self.uncertainty.values()):
            raise ValueError("uncertainties must be non-negative")

    def as_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible record without collapsing evidence layers."""
        return asdict(self)


@dataclass(frozen=True, slots=True)
class QualityIssue:
    code: str
    message: str
    record_index: int | None = None


def check_stream(records: Iterable[TelemetryRecord]) -> list[QualityIssue]:
    """Check ordering and stream identity; asynchronous streams stay separate."""
    issues: list[QualityIssue] = []
    previous: dict[tuple[str, str, str, str], float] = {}
    for index, record in enumerate(records):
        key = (record.experiment_id, record.run_id, record.vehicle_id, record.stream_id)
        if key in previous and record.simulation_time_s <= previous[key]:
            issues.append(QualityIssue(
                "non_monotonic_time",
                f"simulation time {record.simulation_time_s} is not after {previous[key]} for {key}",
                index,
            ))
        previous[key] = record.simulation_time_s
        if not record.sensor_healthy:
            issues.append(QualityIssue("sensor_unhealthy", record.stream_id, index))
        if record.provenance == "simulated" and record.ground_truth is None:
            # Missing truth may be intentional (e.g. a physical sensor log); expose it.
            issues.append(QualityIssue("ground_truth_absent", record.stream_id, index))
    return issues


def write_jsonl(path: str | Path, records: Iterable[TelemetryRecord]) -> int:
    """Write lossless structured records and return the number written."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with target.open("w", encoding="utf-8", newline="\n") as handle:
        for record in records:
            handle.write(json.dumps(record.as_dict(), sort_keys=True, allow_nan=False) + "\n")
            count += 1
    return count


def write_csv(path: str | Path, records: Iterable[TelemetryRecord]) -> int:
    """Write one row per sample; evidence layers are JSON cells, never merged."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fields = ["experiment_id", "run_id", "vehicle_id", "vehicle_type", "stream_id",
              "sensor_type", "simulation_time_s", "wall_time_unix_s", "frame_id", "units",
              "measured", "estimated", "ground_truth", "uncertainty", "sensor_healthy",
              "provenance", "metadata"]
    count = 0
    with target.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for record in records:
            row = record.as_dict()
            for key in ("measured", "estimated", "ground_truth", "uncertainty", "metadata"):
                row[key] = json.dumps(row[key], sort_keys=True, allow_nan=False)
            writer.writerow(row)
            count += 1
    return count
