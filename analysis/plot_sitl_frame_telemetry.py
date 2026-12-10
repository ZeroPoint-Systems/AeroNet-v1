#!/usr/bin/env python3
"""Plot the frame-aligned telemetry exported by render_sitl_overlay.py."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


def read_rows(path):
    with path.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) < 3:
        raise ValueError("at least three camera-frame telemetry rows are required")
    columns = {}
    for key in rows[0]:
        if key == "frame_index":
            columns[key] = np.asarray([int(row[key]) for row in rows])
        else:
            columns[key] = np.asarray([float(row[key]) if row[key] else np.nan
                                       for row in rows])
    return columns


def export(fig, directory, stem):
    fig.savefig(directory / f"{stem}.png", dpi=240)
    fig.savefig(directory / f"{stem}.svg")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("frame_telemetry_csv", type=Path)
    parser.add_argument("output_directory", type=Path)
    parser.add_argument("--run-id", default="Gazebo RMIT simulated run")
    args = parser.parse_args()
    data = read_rows(args.frame_telemetry_csv)
    args.output_directory.mkdir(parents=True, exist_ok=True)
    time_s = data["simulation_time_s"]
    label = args.run_id

    fig, axis = plt.subplots(figsize=(6.4, 5.2), constrained_layout=True)
    axis.plot(data["truth_x_m"], data["truth_y_m"], label="Ground truth", linewidth=1.8)
    axis.plot(data["estimate_x_m"], data["estimate_y_m"], label="Estimated", linewidth=1.4)
    axis.set(xlabel="East position (m)", ylabel="North position (m)",
             title=f"Horizontal trajectory\n{label}")
    axis.set_aspect("equal", adjustable="datalim")
    axis.grid(True, alpha=.25)
    axis.legend(frameon=False)
    export(fig, args.output_directory, "horizontal_trajectory")

    fig, axis = plt.subplots(figsize=(8.0, 4.5), constrained_layout=True)
    axis.plot(time_s, data["truth_z_m"], label="Ground truth", linewidth=1.8)
    axis.plot(time_s, data["estimate_z_m"], label="Estimated", linewidth=1.4)
    axis.set(xlabel="Simulation time (s)", ylabel="Altitude (m)",
             title=f"Altitude tracking\n{label}")
    axis.grid(True, alpha=.25)
    axis.legend(frameon=False)
    export(fig, args.output_directory, "altitude_tracking")

    fig, axis = plt.subplots(figsize=(8.0, 4.5), constrained_layout=True)
    axis.plot(time_s, data["position_error_m"], color="#a63c3c", linewidth=1.4)
    axis.set(xlabel="Simulation time (s)", ylabel="Position error (m)",
             title=f"Ground-truth position error\n{label}")
    axis.grid(True, alpha=.25)
    export(fig, args.output_directory, "position_error")

    fig, axis = plt.subplots(figsize=(8.0, 4.5), constrained_layout=True)
    axis.plot(time_s, data["estimate_speed_mps"], color="#245b8f", linewidth=1.4)
    axis.set(xlabel="Simulation time (s)", ylabel="Estimated speed (m/s)",
             title=f"Estimated vehicle speed\n{label}")
    axis.grid(True, alpha=.25)
    export(fig, args.output_directory, "estimated_speed")

    fig, axis = plt.subplots(figsize=(8.0, 4.5), constrained_layout=True)
    for rotor in range(4):
        axis.plot(time_s, data[f"motor_{rotor}_radps"], linewidth=1.1,
                  label=f"Rotor {rotor + 1}")
    axis.set(xlabel="Simulation time (s)", ylabel="Rotor speed (rad/s)",
             title=f"Measured Gazebo joint speeds\n{label}")
    axis.grid(True, alpha=.25)
    axis.legend(frameon=False, ncol=2)
    export(fig, args.output_directory, "rotor_speeds")

    for vector_file in args.output_directory.glob("*.svg"):
        lines = vector_file.read_text(encoding="utf-8").splitlines()
        vector_file.write_text("\n".join(line.rstrip() for line in lines) + "\n",
                               encoding="utf-8")

    output_files = sorted(path for path in args.output_directory.iterdir()
                          if path.suffix in {".png", ".svg"})
    sha256 = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    manifest = {
        "run_id": label,
        "source_csv": args.frame_telemetry_csv.name,
        "source_csv_sha256": sha256(args.frame_telemetry_csv),
        "plot_script_sha256": sha256(Path(__file__)),
        "rows": len(time_s),
        "figures": {path.name: sha256(path) for path in output_files},
        "interpretation": "single simulated run; no statistical confidence intervals",
    }
    (args.output_directory / "figure_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
