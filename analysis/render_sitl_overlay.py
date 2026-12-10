#!/usr/bin/env python3
"""Render a telemetry overlay using recorded simulation-frame timestamps."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np


def load_stream(path, time_column, value_columns):
    times, values = [], []
    with path.open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            try:
                t = float(row[time_column])
                value = [float(row[column]) for column in value_columns]
            except (KeyError, TypeError, ValueError):
                continue
            if np.isfinite(t) and np.isfinite(value).all():
                times.append(t)
                values.append(value)
    order = np.argsort(times)
    t = np.asarray(times, dtype=float)[order]
    y = np.asarray(values, dtype=float)[order]
    unique_t, inverse, counts = np.unique(t, return_inverse=True, return_counts=True)
    if len(unique_t) < 2:
        raise ValueError(f"{time_column} must contain at least two distinct samples")
    if len(unique_t) != len(t):
        sums = np.zeros((len(unique_t), y.shape[1]), dtype=float)
        np.add.at(sums, inverse, y)
        y = sums / counts[:, None]
    else:
        y = y[np.searchsorted(t, unique_t)]
    return unique_t, y, int(len(t) - len(unique_t))


def interpolate(stream, time_s):
    t, values, _ = stream
    if time_s < t[0] or time_s > t[-1]:
        return None
    return np.asarray([np.interp(time_s, t, values[:, i])
                       for i in range(values.shape[1])])


def yaw_from_quaternion(qx, qy, qz, qw):
    return np.arctan2(2.0 * (qw * qz + qx * qy),
                      1.0 - 2.0 * (qy * qy + qz * qz))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("run_directory", type=Path)
    parser.add_argument("output_directory", type=Path)
    args = parser.parse_args()
    run = args.run_directory
    video_path = run / "video/gazebo_flight.mp4"
    telemetry_path = run / "data/flight_telemetry.csv"
    camera_times_path = run / "data/camera_frame_times.csv"
    for path in (video_path, telemetry_path, camera_times_path):
        if not path.is_file():
            raise FileNotFoundError(path)

    truth = load_stream(telemetry_path, "t_odom_sim_s",
                        ["truth_px_world_m", "truth_py_world_m", "truth_pz_world_m"])
    estimate = load_stream(telemetry_path, "t_estimate_sim_s",
                           ["est_px_world_m", "est_py_world_m", "est_pz_world_m",
                            "est_vx_world_mps", "est_vy_world_mps", "est_vz_world_mps",
                            "est_qx", "est_qy", "est_qz", "est_qw"])
    motors = load_stream(telemetry_path, "t_motor_sim_s",
                         ["m0_radps", "m1_radps", "m2_radps", "m3_radps"])
    frame_times = []
    with camera_times_path.open(newline="", encoding="utf-8") as stream:
        frame_times = [float(row["simulation_time_s"])
                       for row in csv.DictReader(stream)]
    if not frame_times or np.any(np.diff(frame_times) < 0):
        raise ValueError("camera timestamps are empty or out of order")

    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        raise RuntimeError(f"cannot read {video_path}")
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = capture.get(cv2.CAP_PROP_FPS)
    expected_frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    if expected_frames != len(frame_times):
        capture.release()
        raise ValueError(f"video has {expected_frames} frames but timestamp file has {len(frame_times)}")
    args.output_directory.mkdir(parents=True, exist_ok=True)
    video_out = args.output_directory / "gazebo_flight_instrumented.mp4"
    writer = cv2.VideoWriter(str(video_out), cv2.VideoWriter_fourcc(*"mp4v"),
                             fps, (width, height))
    if not writer.isOpened():
        capture.release()
        raise RuntimeError("cannot initialise MP4 output writer")

    csv_path = args.output_directory / "frame_telemetry.csv"
    screenshots = {0, len(frame_times) // 2, len(frame_times) - 1}
    with csv_path.open("w", newline="", encoding="utf-8") as output:
        fields = ["frame_index", "simulation_time_s", "estimate_x_m", "estimate_y_m",
                  "estimate_z_m", "estimate_speed_mps", "estimate_yaw_rad",
                  "truth_x_m", "truth_y_m", "truth_z_m", "position_error_m",
                  "motor_0_radps", "motor_1_radps", "motor_2_radps", "motor_3_radps"]
        csv_writer = csv.DictWriter(output, fieldnames=fields, lineterminator="\n")
        csv_writer.writeheader()
        for index, time_s in enumerate(frame_times):
            ok, frame = capture.read()
            if not ok:
                raise RuntimeError(f"video ended at frame {index}")
            est = interpolate(estimate, time_s)
            gt = interpolate(truth, time_s)
            motor = interpolate(motors, time_s)
            state_available = est is not None and gt is not None
            error = float(np.linalg.norm(est[:3] - gt)) if state_available else None
            speed = float(np.linalg.norm(est[3:6])) if est is not None else None
            yaw = float(yaw_from_quaternion(*est[6:10])) if est is not None else None

            panel = frame.copy()
            cv2.rectangle(panel, (18, 18), (640, 174), (12, 18, 24), -1)
            cv2.addWeighted(panel, .78, frame, .22, 0, frame)
            lines = [f"AERONET | RMIT BUNDOORA SIMULATION | t = {time_s:6.2f} s"]
            if est is None:
                lines.append("ESTIMATED STATE UNAVAILABLE AT THIS CAMERA TIME")
                lines.append("")
            else:
                lines.append(f"EST position [m]  E {est[0]:7.3f}  N {est[1]:7.3f}  U {est[2]:7.3f}")
                error_text = f"{error:6.3f} m" if error is not None else "unavailable"
                lines.append(f"EST speed {speed:6.3f} m/s   yaw {yaw:6.3f} rad   truth error {error_text}")
            motor_text = ("  ".join(f"M{i} {value:6.1f}" for i, value in enumerate(motor))
                          if motor is not None else "unavailable")
            lines.append("MOTOR speed [rad/s]  " + motor_text)
            lines.append("SIMULATED TELEMETRY | interpolated at recorded camera time")
            for line_index, line in enumerate(lines):
                colour = (235, 240, 244) if line_index < 4 else (120, 205, 230)
                cv2.putText(frame, line, (32, 45 + 29 * line_index),
                            cv2.FONT_HERSHEY_SIMPLEX, .62, colour, 1, cv2.LINE_AA)
            writer.write(frame)
            csv_writer.writerow({
                "frame_index": index, "simulation_time_s": f"{time_s:.9f}",
                "estimate_x_m": f"{est[0]:.9f}" if est is not None else "",
                "estimate_y_m": f"{est[1]:.9f}" if est is not None else "",
                "estimate_z_m": f"{est[2]:.9f}" if est is not None else "",
                "estimate_speed_mps": f"{speed:.9f}" if speed is not None else "",
                "estimate_yaw_rad": f"{yaw:.9f}" if yaw is not None else "",
                "truth_x_m": f"{gt[0]:.9f}" if gt is not None else "",
                "truth_y_m": f"{gt[1]:.9f}" if gt is not None else "",
                "truth_z_m": f"{gt[2]:.9f}" if gt is not None else "",
                "position_error_m": f"{error:.9f}" if error is not None else "",
                **{f"motor_{i}_radps": f"{value:.9f}" if motor is not None else ""
                   for i, value in enumerate(motor if motor is not None else range(4))},
            })
            if index in screenshots:
                cv2.imwrite(str(args.output_directory / f"frame_{index:04d}.png"), frame)
    capture.release()
    writer.release()

    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    generated = [video_out, csv_path] + [args.output_directory / f"frame_{i:04d}.png"
                                         for i in sorted(screenshots)]
    manifest = {
        "source_run": str(run), "source_video_sha256": digest(video_path),
        "source_telemetry_sha256": digest(telemetry_path),
        "source_camera_times_sha256": digest(camera_times_path),
        "frame_count": len(frame_times), "frame_rate_hz": fps,
        "timestamp_source": "camera_frame_times.csv simulation_time_s",
        "interpolation": "duplicate-time samples averaged, then linearly interpolated within each stream",
        "duplicate_samples_collapsed": {"truth": truth[2], "estimate": estimate[2], "motor": motors[2]},
        "overlay_fields": fields[2:],
        "outputs": {path.name: digest(path) for path in generated},
        "limitations": ["simulated only", "one fixed camera", "no communication telemetry in source run"],
    }
    (args.output_directory / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
