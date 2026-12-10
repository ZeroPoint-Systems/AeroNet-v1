"""Render synchronised telemetry panels over an existing multi-UAV recording."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np

COLOURS = ((45, 105, 23), (40, 79, 214), (87, 139, 35), (158, 77, 140))
MILESTONES_S = (1.0, 2.5, 5.0, 9.5, 12.0)


def read_csv(path: Path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def interp(rows, time_s, field, time_field="time_sim_s"):
    times = np.asarray([float(row[time_field]) if row.get(time_field) not in (None, "", "nan") else np.nan
                        for row in rows])
    values = np.asarray([float(row[field]) if row.get(field) not in (None, "", "nan") else np.nan
                         for row in rows])
    valid = np.isfinite(times) & np.isfinite(values)
    times, values = times[valid], values[valid]
    order = np.argsort(times, kind="stable")
    times, values = times[order], values[order]
    times, indices = np.unique(times, return_index=True)
    values = values[indices]
    if len(times) < 2 or time_s < times[0] or time_s > times[-1]:
        return np.nan
    return float(np.interp(time_s, times, values))


def draw_panel(image, x, y, width, height, colour, lines):
    overlay = image.copy()
    cv2.rectangle(overlay, (x, y), (x + width, y + height), (18, 24, 31), -1)
    cv2.addWeighted(overlay, 0.78, image, 0.22, 0.0, image)
    cv2.rectangle(image, (x, y), (x + 4, y + height), colour, -1)
    for index, line in enumerate(lines):
        cv2.putText(image, line, (x + 12, y + 20 + 17 * index),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.43, (242, 245, 248), 1,
                    cv2.LINE_AA)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    args = parser.parse_args()
    run = args.run.expanduser().resolve()
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    frame_rows = read_csv(run / manifest["camera_times_csv"])
    telemetry_rows = read_csv(run / manifest["telemetry_csv"])
    grouped = {i: [r for r in telemetry_rows if int(r["agent_id"]) == i] for i in range(4)}
    source_video = run / manifest["video"]
    capture = cv2.VideoCapture(str(source_video))
    if not capture.isOpened():
        raise RuntimeError(f"cannot open source recording: {source_video}")
    fps = capture.get(cv2.CAP_PROP_FPS)
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    if not np.isfinite(fps) or fps <= 0 or width < 640 or height < 360:
        raise RuntimeError(f"unexpected source video format: {width}x{height} at {fps} fps")

    output_video = run / "video/arena_overview_telemetry.mp4"
    output_video.parent.mkdir(parents=True, exist_ok=True)
    writer = cv2.VideoWriter(str(output_video), cv2.VideoWriter_fourcc(*"mp4v"),
                             fps, (width, height))
    if not writer.isOpened():
        capture.release()
        raise RuntimeError("OpenCV could not create the annotated MP4")
    keyframe_dir = run / "figures/keyframes"
    keyframe_dir.mkdir(parents=True, exist_ok=True)
    saved_milestones = set()
    frame_index = 0

    while True:
        ok, frame = capture.read()
        if not ok:
            break
        if frame_index >= len(frame_rows):
            raise RuntimeError("recorded video contains more frames than its timestamp index")
        frame_time = float(frame_rows[frame_index]["time_sim_s"])
        header = frame.copy()
        cv2.rectangle(header, (0, 0), (width, 53), (18, 24, 31), -1)
        cv2.putText(header, "AERONET  /  FOUR-UAV SIMULATION", (20, 23),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.62, (240, 245, 250), 1, cv2.LINE_AA)
        network = manifest["network"]
        status = manifest["result_status"].replace("_", " ").upper()
        detail = (f"{manifest['mission_profile']}  |  {status}  |  "
                  f"loss {network['packet_loss_probability']:.0%}  |  "
                  f"latency {network['latency_ms']:.0f} ms")
        cv2.putText(header, detail, (20, 44), cv2.FONT_HERSHEY_SIMPLEX,
                    0.42, (196, 208, 218), 1, cv2.LINE_AA)
        cv2.putText(header, f"SIM {frame_time:06.2f} s", (width - 175, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
        frame = header

        panel_y = height - 105
        panel_width = width // 4
        for agent_id, rows in grouped.items():
            truth = np.asarray([interp(rows, frame_time, f"truth_{axis}_m") for axis in "xyz"])
            estimate = np.asarray([interp(rows, frame_time, f"estimate_{axis}_m", "estimate_time_sim_s")
                                   for axis in "xyz"])
            if np.all(np.isfinite(truth)) and np.all(np.isfinite(estimate)):
                error = np.linalg.norm(estimate - truth)
                estimate_stamp = interp(rows, frame_time, "estimate_time_sim_s")
                estimate_age_ms = 1000.0 * (frame_time - estimate_stamp)
                position_line = f"p {truth[0]:+.2f} {truth[1]:+.2f} {truth[2]:.2f} m"
                estimate_line = f"est {estimate[0]:+.2f} {estimate[1]:+.2f} {estimate[2]:.2f} m"
                error_line = f"3D error {error:.3f} m"
                age_line = f"estimate age {estimate_age_ms:+.1f} ms"
            elif np.all(np.isfinite(truth)):
                position_line = f"p {truth[0]:+.2f} {truth[1]:+.2f} {truth[2]:.2f} m"
                estimate_line, error_line, age_line = "estimator acquiring", "3D error --", "estimate age --"
            else:
                position_line, estimate_line, error_line, age_line = (
                    "state unavailable", "estimator unavailable", "3D error --", "estimate age --")
            x = agent_id * panel_width
            draw_panel(frame, x, panel_y, panel_width, 105, COLOURS[agent_id],
                       [f"UAV {agent_id}  |  GROUND TRUTH", position_line, estimate_line,
                        error_line, age_line])

        writer.write(frame)
        if frame_index == 0:
            cv2.imwrite(str(run / "figures/arena_overview_telemetry.png"), frame)
        for milestone in MILESTONES_S:
            if milestone not in saved_milestones and frame_time >= milestone:
                filename = f"mission_{milestone:04.1f}s.png"
                cv2.imwrite(str(keyframe_dir / filename), frame)
                saved_milestones.add(milestone)
        frame_index += 1

    capture.release()
    writer.release()
    if frame_index != len(frame_rows):
        raise RuntimeError(f"video/timestamp count mismatch: {frame_index} frames, {len(frame_rows)} timestamps")

    overlay_record = {
        "status": "rendered",
        "evidence_level": "simulated",
        "source_video": manifest["video"],
        "source_video_sha256": hashlib.sha256(source_video.read_bytes()).hexdigest(),
        "camera_timestamps_csv": manifest["camera_times_csv"],
        "telemetry_csv": manifest["telemetry_csv"],
        "alignment": "linear interpolation in simulation time; no extrapolation",
        "frame_count": frame_index,
        "frames_per_second": fps,
        "resolution_px": [width, height],
        "annotated_video": "video/arena_overview_telemetry.mp4",
        "first_frame_png": "figures/arena_overview_telemetry.png",
        "keyframes": [f"figures/keyframes/mission_{m:04.1f}s.png" for m in sorted(saved_milestones)],
        "original_video_preserved": True,
    }
    manifest["telemetry_overlay"] = overlay_record
    (run / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    checksums = []
    for path in sorted(file for file in run.rglob("*") if file.is_file() and file.name != "checksums.sha256"):
        checksums.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.relative_to(run)}")
    (run / "checksums.sha256").write_text("\n".join(checksums) + "\n", encoding="utf-8")
    print(json.dumps(overlay_record, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
