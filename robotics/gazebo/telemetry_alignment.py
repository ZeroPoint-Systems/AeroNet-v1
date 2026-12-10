"""Timestamp-aware comparisons for asynchronous vehicle telemetry streams."""

from __future__ import annotations

from itertools import combinations
from typing import Mapping, Sequence

import numpy as np


def _validated_track(records: Sequence[Sequence[float]]) -> tuple[np.ndarray, np.ndarray]:
    data = np.asarray(records, dtype=float)
    if data.ndim != 2 or data.shape[1] < 4 or data.shape[0] < 2:
        raise ValueError("a track requires at least two [time, x, y, z, ...] records")
    times, positions = data[:, 0], data[:, 1:4]
    if not np.all(np.isfinite(data)):
        raise ValueError("track records must be finite")
    if np.any(np.diff(times) <= 0):
        raise ValueError("track timestamps must be strictly increasing")
    return times, positions


def _position_at(times: np.ndarray, positions: np.ndarray, query_s: float) -> np.ndarray:
    return np.array([np.interp(query_s, times, positions[:, axis]) for axis in range(3)])


def synchronized_minimum_separation(
    trajectories: Mapping[str, Sequence[Sequence[float]]],
) -> tuple[float, float, tuple[str, str]]:
    """Find closest approach on common time intervals using linear interpolation.

    Between the union of source timestamps, each linearly interpolated path is
    linear. The relative position is therefore linear on each interval, and
    its minimum Euclidean norm is obtained by a clamped projection.
    """
    if len(trajectories) < 2:
        raise ValueError("at least two vehicle tracks are required")
    tracks = {name: _validated_track(records) for name, records in trajectories.items()}
    if any(not name for name in tracks):
        raise ValueError("vehicle identifiers must be non-empty")

    best_distance = float("inf")
    best_time = float("nan")
    best_pair: tuple[str, str] | None = None
    for name_a, name_b in combinations(sorted(tracks), 2):
        times_a, pos_a = tracks[name_a]
        times_b, pos_b = tracks[name_b]
        start = max(times_a[0], times_b[0])
        end = min(times_a[-1], times_b[-1])
        if end < start:
            continue
        knots = np.unique(np.concatenate((
            np.array([start, end]),
            times_a[(times_a >= start) & (times_a <= end)],
            times_b[(times_b >= start) & (times_b <= end)],
        )))
        for t0, t1 in zip(knots[:-1], knots[1:]):
            rel0 = _position_at(times_a, pos_a, t0) - _position_at(times_b, pos_b, t0)
            rel1 = _position_at(times_a, pos_a, t1) - _position_at(times_b, pos_b, t1)
            delta = rel1 - rel0
            denom = float(delta @ delta)
            fraction = 0.0 if denom == 0.0 else float(np.clip(-(rel0 @ delta) / denom, 0.0, 1.0))
            distance = float(np.linalg.norm(rel0 + fraction * delta))
            time_s = float(t0 + fraction * (t1 - t0))
            if distance < best_distance:
                best_distance, best_time, best_pair = distance, time_s, (name_a, name_b)
        if len(knots) == 1:
            distance = float(np.linalg.norm(
                _position_at(times_a, pos_a, start) - _position_at(times_b, pos_b, start)
            ))
            if distance < best_distance:
                best_distance, best_time, best_pair = distance, float(start), (name_a, name_b)

    if best_pair is None:
        raise ValueError("vehicle tracks have no overlapping time interval")
    return best_distance, best_time, best_pair
