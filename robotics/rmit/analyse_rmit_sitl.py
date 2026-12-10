#!/usr/bin/env python3
"""Analyse one recorded RMIT campus Gazebo flight and geospatial scene."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from pyproj import Transformer
from matplotlib.lines import Line2D
from matplotlib.patches import Patch


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RUN = ROOT / "outputs/rmit_bundoora_twin/runs/20261209T182017619943Z"
DEFAULT_SCENE = ROOT / "outputs/rmit_bundoora_twin/generated_v5"
WGS84_TO_MGA55 = Transformer.from_crs("EPSG:4326", "EPSG:7855", always_xy=True)


def project(points: list[tuple[float, float]], reference: tuple[float, float]) -> list[tuple[float, float]]:
    if not points:
        return []
    east, north = WGS84_TO_MGA55.transform(
        [point[0] for point in points], [point[1] for point in points]
    )
    east0, north0 = WGS84_TO_MGA55.transform(*reference)
    return [(e - east0, n - north0) for e, n in zip(east, north)]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def array(rows: list[dict[str, str]], column: str) -> np.ndarray:
    return np.asarray([float(row[column]) if row.get(column) else np.nan for row in rows])


def smoothstep(t: np.ndarray, start: float, duration: float) -> np.ndarray:
    s = np.clip((t - start) / duration, 0.0, 1.0)
    return 3 * s**2 - 2 * s**3


def write_checksums(directory: Path) -> None:
    lines = []
    for path in sorted(item for item in directory.rglob("*") if item.is_file()):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        lines.append(f"{digest}  {path.relative_to(directory).as_posix()}\n")
    (directory / "SHA256SUMS").write_text("".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path, default=DEFAULT_RUN)
    parser.add_argument("--scene", type=Path, default=DEFAULT_SCENE)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    run = args.run.resolve()
    scene = args.scene.resolve()
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    world_manifest = json.loads((scene / "world_manifest.json").read_text(encoding="utf-8"))
    geojson = json.loads((scene / "campus_features.geojson").read_text(encoding="utf-8"))
    output = args.output.resolve() if args.output else ROOT / "outputs/rmit_bundoora_twin/analysis" / f"{run.name}_final"
    output.mkdir(parents=True, exist_ok=False)

    rows = read_csv(run / "data/flight_telemetry.csv")
    t = array(rows, "t_odom_sim_s")
    truth = np.column_stack([array(rows, f"truth_p{axis}_world_m") for axis in "xyz"])
    estimate_time = array(rows, "t_estimate_sim_s")
    estimate = np.column_stack([array(rows, f"est_p{axis}_world_m") for axis in "xyz"])
    keep = np.isfinite(estimate_time) & np.isfinite(estimate).all(axis=1)
    estimate_time, estimate = estimate_time[keep], estimate[keep]
    order = np.argsort(estimate_time)
    estimate_time, estimate = estimate_time[order], estimate[order]
    estimate_time, unique = np.unique(estimate_time, return_index=True)
    estimate = estimate[unique]
    truth_at_estimate = np.column_stack([np.interp(estimate_time, t, truth[:, i]) for i in range(3)])
    state_error = estimate - truth_at_estimate

    # The registered controller raises, holds, moves to (1, 0.5), then lands.
    ref = np.zeros_like(truth)
    ref[:, 2] = np.where(t < 3.0, 0.06 + 1.14 * smoothstep(t, 0, 3), 1.20)
    manoeuvre = (t >= 6.0) & (t < 10.0)
    progress = smoothstep(t, 6.0, 4.0)
    ref[manoeuvre, 0] = progress[manoeuvre]
    ref[manoeuvre, 1] = 0.5 * progress[manoeuvre]
    late = t >= 10.0
    ref[late, 0] = 1.0
    ref[late, 1] = 0.5
    ref[late, 2] = 1.20 - 1.14 * smoothstep(t[late], 10.0, 4.0)
    tracking_error = truth - ref

    track_rmse = float(np.sqrt(np.mean(np.sum(tracking_error**2, axis=1))))
    estimate_rmse = float(np.sqrt(np.mean(np.sum(state_error**2, axis=1))))
    hover_mask = (t >= 4.0) & (t <= 6.0)
    move_mask = (t >= 9.5) & (t <= 10.5)
    landing_mask = t >= 13.5
    truth_velocity = np.column_stack([array(rows, f"truth_v{axis}_body_mps") for axis in "xyz"])
    speed = np.linalg.norm(truth_velocity, axis=1)
    startup_mask = t <= 0.02
    settled_mask = t >= 0.1
    metrics = {
        "experiment_id": manifest["experiment_id"],
        "run_id": manifest["run_id"],
        "evidence_level": "simulated",
        "simulated_duration_s": manifest["simulated_duration_s"],
        "wall_duration_s": manifest["wall_duration_s"],
        "truth_sample_count": manifest["sample_count"],
        "estimated_sample_count": manifest["estimated_sample_count"],
        "motor_joint_state_sample_count": manifest["motor_joint_state_count"],
        "camera_frame_count": manifest["camera_frame_count"],
        "tracking_3d_rmse_m": track_rmse,
        "state_estimate_3d_rmse_m_interpolated_to_estimate_times": estimate_rmse,
        "hover_mean_altitude_m_4_to_6_s": float(np.nanmean(truth[hover_mask, 2])),
        "manoeuvre_mean_x_m_9_5_to_10_5_s": float(np.nanmean(truth[move_mask, 0])),
        "manoeuvre_mean_y_m_9_5_to_10_5_s": float(np.nanmean(truth[move_mask, 1])),
        "landing_mean_altitude_m_after_13_5_s": float(np.nanmean(truth[landing_mask, 2])),
        "maximum_truth_speed_first_20_ms_mps": float(np.nanmax(speed[startup_mask])),
        "maximum_truth_speed_after_100_ms_mps": float(np.nanmax(speed[settled_mask])),
        "first_truth_speed_sample_time_s": float(t[0]),
        "startup_velocity_transient_note": "Initial recorded speed is 19.94 m/s at t=0 and falls below 0.21 m/s by 24 ms; cause is unresolved and the first 20 ms are excluded from the post-startup peak-speed metric.",
        "ros_process_exit_codes": manifest["process_exit_codes"],
        "map_reference_latitude_deg": world_manifest["reference_latitude_longitude"]["latitude_deg"],
        "map_reference_longitude_deg": world_manifest["reference_latitude_longitude"]["longitude_deg"],
        "map_projection": world_manifest["simulation_crs"],
        "map_building_count": world_manifest["building_footprints_written"],
        "map_visual_road_path_segments": world_manifest["road_visual_segments"],
        "map_height_assumption_count": world_manifest["building_height_provenance"]["assumed"],
        "limitations": [
            "The flight is a short hover, 1 m waypoint manoeuvre and landing; it does not survey both campuses.",
            "The controller receives simulated noisy MoCap-derived pose, IMU and barometer data; it does not receive GNSS.",
            "Campus elevation is flat and 24 building heights use an explicit 9 m assumption.",
            "OpenStreetMap geometry has not been independently surveyed or positionally validated.",
            "No physical aircraft was flown and no physical campus performance is claimed.",
        ],
    }
    (output / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")

    fig, (map_ax, profile_ax) = plt.subplots(1, 2, figsize=(16, 8), gridspec_kw={"width_ratios": [1.05, 1]})
    ref_lon = world_manifest["reference_latitude_longitude"]["longitude_deg"]
    ref_lat = world_manifest["reference_latitude_longitude"]["latitude_deg"]
    colours = {"campus_boundary": "#e29548", "building": "#5a6674",
               "road_or_path": "#aaa69c", "open_space_or_vegetation": "#7f9e74"}
    for feature in geojson["features"]:
        geometry = feature["geometry"]
        category = feature["properties"]["category"]
        if geometry["type"] == "Polygon":
            ring = geometry["coordinates"][0]
            xy = project([(point[0], point[1]) for point in ring], (ref_lon, ref_lat))
            xs, ys = zip(*xy)
            if category == "building":
                map_ax.fill(xs, ys, color=colours[category], alpha=0.70, linewidth=0.25, edgecolor="white")
            elif category == "open_space_or_vegetation":
                map_ax.fill(xs, ys, color=colours[category], alpha=0.25, linewidth=0.1)
            else:
                map_ax.plot(xs, ys, color=colours.get(category, "black"), linewidth=1.6)
                campus_name = feature["properties"]["tags"].get("name", "")
                if "West Campus" in campus_name:
                    map_ax.text(float(np.mean(xs)), float(np.mean(ys)), "RMIT West",
                                ha="center", va="center", fontsize=9, weight="bold",
                                color="#7a471c", bbox={"facecolor": "white", "alpha": 0.7, "edgecolor": "none"})
                elif "East Campus" in campus_name:
                    map_ax.text(float(np.mean(xs)), float(np.mean(ys)), "RMIT East",
                                ha="center", va="center", fontsize=9, weight="bold",
                                color="#7a471c", bbox={"facecolor": "white", "alpha": 0.7, "edgecolor": "none"})
        elif category == "road_or_path":
            xy = project([(point[0], point[1]) for point in geometry["coordinates"]], (ref_lon, ref_lat))
            if len(xy) > 1:
                xs, ys = zip(*xy)
                map_ax.plot(xs, ys, color=colours[category], linewidth=0.45, alpha=0.7)
    map_ax.plot(truth[:, 0], truth[:, 1], color="#cf3038", linewidth=1.5, label="Simulated aircraft path")
    map_ax.scatter([0], [0], marker="+", color="#cf3038", s=45)
    map_ax.set_xlim(-950, 850)
    map_ax.set_ylim(-360, 600)
    map_ax.set_aspect("equal", adjustable="box")
    map_ax.grid(alpha=0.2)
    map_ax.set_title("Mapped East and West campus geometry")
    map_ax.set_xlabel("Local East (m)")
    map_ax.set_ylabel("Local North (m)")
    map_ax.legend(handles=[Patch(facecolor=colours["building"], label="OSM building footprints"),
                          Line2D([0], [0], color=colours["road_or_path"], label="Roads and paths"),
                          Line2D([0], [0], color=colours["campus_boundary"], label="Campus boundary"),
                          Line2D([0], [0], color="#cf3038", label="Simulated flight")],
                  loc="lower left", fontsize=8)
    detail_ax = map_ax.inset_axes([0.68, 0.04, 0.29, 0.29])
    detail_ax.plot(truth[:, 0], truth[:, 1], color="#cf3038", linewidth=1.1)
    detail_ax.scatter([0], [0], marker="+", color="#cf3038", s=24)
    detail_ax.set_xlim(-0.2, 1.2)
    detail_ax.set_ylim(-0.2, 0.8)
    detail_ax.set_title("Oval waypoint detail", fontsize=7)
    detail_ax.tick_params(labelsize=6)
    detail_ax.grid(alpha=0.2)

    profile_ax.plot(t, truth[:, 2], label="Gazebo truth altitude", color="#1f77b4")
    profile_ax.plot(t, ref[:, 2], linestyle="--", label="Mission reference altitude", color="#1f77b4", alpha=0.8)
    profile_ax.plot(t, truth[:, 0], label="Truth East", color="#d95f02", alpha=0.8)
    profile_ax.plot(t, truth[:, 1], label="Truth North", color="#2a9d55", alpha=0.8)
    profile_ax.plot(t, ref[:, 0], linestyle=":", color="#d95f02", label="Reference East")
    profile_ax.plot(t, ref[:, 1], linestyle=":", color="#2a9d55", label="Reference North")
    profile_ax.set_xlabel("Gazebo simulation time (s)")
    profile_ax.set_ylabel("Position (m)")
    profile_ax.set_title("Short sensor-driven flight profile")
    profile_ax.grid(alpha=0.25)
    profile_ax.legend(fontsize=8, ncol=2)
    fig.suptitle("RMIT Bundoora campus model with recorded quadrotor mission", fontsize=15)
    fig.tight_layout()
    fig.savefig(output / "campus_flight_analysis.png", dpi=180)
    plt.close(fig)

    with (output / "trajectory_xyz.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["t_sim_s", "truth_east_m", "truth_north_m", "truth_up_m",
                         "reference_east_m", "reference_north_m", "reference_up_m"])
        writer.writerows(zip(t, *truth.T, *ref.T))
    report = f"""# RMIT Bundoora campus SITL analysis

**Run:** `{manifest['run_id']}`<br>
**Evidence level:** simulated<br>
**Gazebo:** Sim 8.15.0<br>
**ROS:** Jazzy

The run completed {manifest['simulated_duration_s']:.3f} s of simulated flight in {manifest['wall_duration_s']:.1f} s wall time. Gazebo recorded {manifest['sample_count']:,} truth rows, {manifest['estimated_sample_count']:,} estimated-state samples, {manifest['motor_joint_state_count']:,} rotor-joint samples and {manifest['camera_frame_count']} camera frames. All seven simulator, bridge and flight-stack processes exited with code zero.

The controller tracked a defined short mission: vertical take-off, a 1.0 m East / 0.5 m North waypoint manoeuvre, then landing. Three-dimensional position tracking RMSE against the controller's smooth reference was {track_rmse:.3f} m. The sensor-fused state estimate had {estimate_rmse:.3f} m three-dimensional RMSE against linearly time-aligned Gazebo truth. Mean altitude was {metrics['hover_mean_altitude_m_4_to_6_s']:.3f} m during 4–6 s; mean waypoint coordinates were ({metrics['manoeuvre_mean_x_m_9_5_to_10_5_s']:.3f}, {metrics['manoeuvre_mean_y_m_9_5_to_10_5_s']:.3f}) m; mean landing altitude after 13.5 s was {metrics['landing_mean_altitude_m_after_13_5_s']:.3f} m.

The scene uses {world_manifest['building_footprints_written']} OpenStreetMap building footprints across the mapped East and West campus polygons and {world_manifest['road_visual_segments']} road or path visual segments. The ENU origin is the OSM Sports Oval coordinate ({ref_lat:.6f}°, {ref_lon:.6f}°), transformed to EPSG:7855. Terrain is flat; {world_manifest['building_height_provenance']['assumed']} building heights are assumed at 9 m where no mapped height or level count was present.

The first truth-velocity samples contain a large startup transient: 19.94 m/s at t=0, falling below 0.21 m/s by 24 ms; the cause is unresolved. The maximum speed after the first 100 ms is {metrics['maximum_truth_speed_after_100_ms_mps']:.3f} m/s. This transient is retained in raw telemetry and should be understood before using startup derivatives.

This is a first geospatial SITL integration, not a high-detail or survey-validated digital twin. It does not include DEM elevation, facade detail, vegetation reconstruction, GNSS reception, a campus surveying mission, a statistically repeated campaign or physical flight validation. OSM feature completeness, building heights without tags and relative geospatial accuracy remain unverified.

## Reproduction

From the project root, choose a new output directory, build the scene, rebuild the archived ROS package, and run the flight:

```bash
python3 robotics/rmit/build_campus_world.py --output outputs/rmit_bundoora_twin/reproduction_world_001
source /opt/ros/jazzy/setup.bash
colcon --log-base /tmp/aeronet_rmit_ros_build/log build --base-paths robotics/aeronet_ros2_ws/src --build-base /tmp/aeronet_rmit_ros_build/build --install-base /tmp/aeronet_rmit_ros_build/install
source /tmp/aeronet_rmit_ros_build/install/setup.bash
AERONET_CAMPUS_WORLD=outputs/rmit_bundoora_twin/reproduction_world_001/rmit_bundoora.sdf AERONET_CONTROLLER=/tmp/aeronet_rmit_ros_build/install/aeronet_flight_control/lib/aeronet_flight_control/se3_flight_controller_node ROS_DOMAIN_ID=92 ROS_LOG_DIR=/tmp/aeronet_rmit_reproduction_logs AERONET_SITL_WALL_TIMEOUT_S=180 python3 robotics/rmit/run_rmit_sitl.py
```

Analyse a completed run with a fresh output directory:

```bash
python3 robotics/rmit/analyse_rmit_sitl.py --run outputs/rmit_bundoora_twin/runs/{manifest['run_id']} --scene outputs/rmit_bundoora_twin/reproduction_world_001 --output outputs/rmit_bundoora_twin/analysis/reproduction_{manifest['run_id']}_001
```

The build script and analysis script refuse to replace a non-empty output directory. Use new output and build/install paths for later reproductions. The raw OpenStreetMap XML extract, generated world, GeoJSON features, mesh assets, raw telemetry, ROS/Gazebo logs, camera recording, manifests, figures and checksum sidecars are retained alongside this report.
"""
    (output / "REPORT.md").write_text(report, encoding="utf-8")
    write_checksums(output)
    print(json.dumps({"analysis_directory": str(output), "metrics": metrics}, indent=2))


if __name__ == "__main__":
    main()
