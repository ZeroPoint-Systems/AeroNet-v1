#!/usr/bin/env python3
"""Summarise a completed seeded RMIT SITL campaign with descriptive intervals."""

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


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CAMPAIGN = ROOT / "outputs/rmit_bundoora_twin/campaigns/sensor_noise_seed_sweep_20261210"
T_CRITICAL_95_DF4 = 2.7764451051977987


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def values(rows: list[dict[str, str]], key: str) -> np.ndarray:
    return np.asarray([float(row[key]) if row.get(key) else np.nan for row in rows])


def checksum_tree(root: Path) -> None:
    lines = []
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        lines.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.relative_to(root).as_posix()}\n")
    (root / "SHA256SUMS").write_text("".join(lines), encoding="utf-8")


def metrics_for(run_path: Path, seeds: dict[str, int]) -> dict[str, object]:
    manifest = json.loads((run_path / "manifest.json").read_text(encoding="utf-8"))
    rows = read_csv(run_path / "data/flight_telemetry.csv")
    t = values(rows, "t_odom_sim_s")
    position = np.column_stack([values(rows, f"truth_p{axis}_world_m") for axis in "xyz"])
    velocity = np.column_stack([values(rows, f"truth_v{axis}_body_mps") for axis in "xyz"])
    estimate_t = values(rows, "t_estimate_sim_s")
    estimate = np.column_stack([values(rows, f"est_p{axis}_world_m") for axis in "xyz"])
    valid = np.isfinite(estimate_t) & np.isfinite(estimate).all(axis=1)
    estimate_t, estimate = estimate_t[valid], estimate[valid]
    order = np.argsort(estimate_t)
    estimate_t, estimate = estimate_t[order], estimate[order]
    estimate_t, unique = np.unique(estimate_t, return_index=True)
    estimate = estimate[unique]
    truth_aligned = np.column_stack([np.interp(estimate_t, t, position[:, i]) for i in range(3)])
    estimate_rmse = float(np.sqrt(np.mean(np.sum((estimate - truth_aligned) ** 2, axis=1))))

    reference = np.zeros_like(position)
    s = np.clip(t / 3.0, 0, 1)
    reference[:, 2] = np.where(t < 3.0, 0.06 + 1.14 * (3 * s**2 - 2 * s**3), 1.2)
    move = (t >= 6) & (t < 10)
    q = np.clip((t - 6) / 4.0, 0, 1)
    blend = 3 * q**2 - 2 * q**3
    reference[move, 0] = blend[move]
    reference[move, 1] = 0.5 * blend[move]
    land = t >= 10
    q_land = np.clip((t[land] - 10) / 4.0, 0, 1)
    reference[land, 0] = 1.0
    reference[land, 1] = 0.5
    reference[land, 2] = 1.2 - 1.14 * (3 * q_land**2 - 2 * q_land**3)
    tracking_rmse = float(np.sqrt(np.mean(np.sum((position - reference) ** 2, axis=1))))
    hover = (t >= 4.0) & (t <= 6.0)
    manoeuvre = (t >= 9.5) & (t <= 10.5)
    landing = t >= 13.5
    speed = np.linalg.norm(velocity, axis=1)
    settled_speed = float(np.nanmax(speed[t >= 0.1]))
    joint_rows = read_csv(run_path / "data/motor_joint_states.csv")
    metrics = {
        "run_id": manifest["run_id"],
        "run_path": run_path.relative_to(ROOT).as_posix(),
        "seeds": seeds,
        "simulated_duration_s": float(manifest["simulated_duration_s"]),
        "wall_duration_s": float(manifest["wall_duration_s"]),
        "truth_rows": len(rows),
        "estimate_samples": manifest["estimated_sample_count"],
        "rotor_joint_samples": len(joint_rows),
        "camera_frames": manifest["camera_frame_count"],
        "hover_mean_altitude_m": float(np.nanmean(position[hover, 2])),
        "waypoint_mean_east_m": float(np.nanmean(position[manoeuvre, 0])),
        "waypoint_mean_north_m": float(np.nanmean(position[manoeuvre, 1])),
        "landing_mean_altitude_m": float(np.nanmean(position[landing, 2])),
        "tracking_3d_rmse_m": tracking_rmse,
        "state_estimate_3d_rmse_m": estimate_rmse,
        "max_truth_speed_after_100_ms_mps": settled_speed,
        "initial_truth_speed_mps": float(speed[0]),
        "process_exit_codes": manifest["process_exit_codes"],
    }
    metrics["passed_profile"] = (
        metrics["simulated_duration_s"] >= 14.5
        and metrics["truth_rows"] > 200
        and metrics["rotor_joint_samples"] > 200
        and 1.05 <= metrics["hover_mean_altitude_m"] <= 1.35
        and 0.75 <= metrics["waypoint_mean_east_m"] <= 1.25
        and 0.25 <= metrics["waypoint_mean_north_m"] <= 0.75
        and metrics["landing_mean_altitude_m"] < 0.20
        and all(code == 0 for code in manifest["process_exit_codes"].values())
    )
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--campaign", type=Path, default=DEFAULT_CAMPAIGN)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    campaign = args.campaign.resolve()
    protocol = json.loads((campaign / "protocol.json").read_text(encoding="utf-8"))
    state = json.loads((campaign / "campaign_state.json").read_text(encoding="utf-8"))
    if state.get("status") != "completed" or len(state.get("completed_replicates", [])) != protocol["independent_seed_count"]:
        raise RuntimeError("Campaign did not finish every preregistered seed set")
    output = args.output.resolve() if args.output else campaign / "analysis_final"
    if output.exists() and any(output.iterdir()):
        raise FileExistsError(f"Refusing to replace existing campaign analysis: {output}")
    output.mkdir(parents=True, exist_ok=True)
    runs = [metrics_for(ROOT / record["run_path"], record["seed_set"])
            for record in state["completed_replicates"]]
    metric_keys = (
        "hover_mean_altitude_m", "waypoint_mean_east_m", "waypoint_mean_north_m",
        "landing_mean_altitude_m", "tracking_3d_rmse_m", "state_estimate_3d_rmse_m",
        "max_truth_speed_after_100_ms_mps",
    )
    summaries = {}
    for key in metric_keys:
        data = np.asarray([float(row[key]) for row in runs])
        mean = float(np.mean(data))
        sd = float(np.std(data, ddof=1))
        half_width = T_CRITICAL_95_DF4 * sd / math.sqrt(len(data))
        summaries[key] = {"mean": mean, "sample_sd": sd,
                          "descriptive_95_percent_t_interval": [mean - half_width, mean + half_width],
                          "minimum": float(np.min(data)), "maximum": float(np.max(data))}
    all_pass = all(bool(row["passed_profile"]) for row in runs)
    report = {
        "campaign_id": protocol["campaign_id"],
        "evidence_level": "simulated campaign",
        "independent_sensor_seed_sets": len(runs),
        "aggregate_simulated_duration_s": float(sum(float(row["simulated_duration_s"]) for row in runs)),
        "aggregate_wall_duration_s": float(sum(float(row["wall_duration_s"]) for row in runs)),
        "all_replicates_passed_profile": all_pass,
        "replicate_metrics": runs,
        "across_seed_metrics": summaries,
        "interval_method": "Student t interval for a mean, df=4, t(0.975)=2.776445; descriptive small-sample interval only",
        "limitations": [
            "Only the three simulated sensor-noise seeds vary; dynamics, controller, world, wind, mission and step size are fixed.",
            "Five replicates are too few to establish general stochastic robustness or tail-risk guarantees.",
            "The initial odometry velocity transient is present in all runs and remains unexplained.",
            "The campus model is an open-data flat-terrain 2.5D scene with assumed building heights.",
            "These simulations are not physical flight or an accuracy validation of the campus data.",
        ],
    }
    (output / "campaign_summary.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    with (output / "replicate_metrics.csv").open("w", newline="", encoding="utf-8") as stream:
        fields = ["run_id", "mocap_seed", "imu_seed", "barometer_seed", "truth_rows",
                  "estimate_samples", "rotor_joint_samples", "camera_frames", *metric_keys,
                  "passed_profile"]
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in runs:
            writer.writerow({"run_id": row["run_id"], "mocap_seed": row["seeds"]["mocap"],
                             "imu_seed": row["seeds"]["imu"], "barometer_seed": row["seeds"]["barometer"],
                             **{key: row[key] for key in fields if key in row}})

    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    plot_groups = [
        ("hover_mean_altitude_m", "Hover mean altitude (m)", 1.2),
        ("landing_mean_altitude_m", "Landing mean altitude (m)", 0.06),
        ("tracking_3d_rmse_m", "3D tracking RMSE (m)", None),
        ("state_estimate_3d_rmse_m", "Aligned estimate RMSE (m)", None),
    ]
    for ax, (key, title, target) in zip(axes.flat, plot_groups):
        data = [float(row[key]) for row in runs]
        ax.scatter(np.arange(1, len(data) + 1), data, s=45, color="#236a91")
        ax.plot(np.arange(1, len(data) + 1), data, color="#82aabf", linewidth=1)
        if target is not None:
            ax.axhline(target, linestyle="--", color="#c64b40", linewidth=1, label="Reference")
            ax.legend(fontsize=8)
        ax.set_title(title)
        ax.set_xlabel("Sensor-seed replicate")
        ax.set_xticks(np.arange(1, len(data) + 1))
        ax.grid(alpha=0.25)
    fig.suptitle("RMIT Bundoora SITL: fixed-condition sensor-seed sweep")
    fig.tight_layout()
    fig.savefig(output / "sensor_seed_metrics.png", dpi=180)
    plt.close(fig)

    paragraphs = [
        "# RMIT Bundoora sensor-noise seed campaign",
        "",
        f"The preregistered campaign completed {len(runs)} sensor-seed sets for {report['aggregate_simulated_duration_s']:.3f} s aggregate simulation time and {report['aggregate_wall_duration_s']:.1f} s aggregate wall time. All replicate profile criteria passed: **{all_pass}**.",
        "",
        "Only the MoCap, IMU and barometer random-number seeds changed. Vehicle dynamics, controller, world, mission, wind and 2 ms step were held fixed.",
        "",
        "| Metric | Mean | Sample SD | Descriptive 95% t interval | Range |",
        "|---|---:|---:|---:|---:|",
    ]
    labels = {
        "hover_mean_altitude_m": "Hover mean altitude (m)",
        "waypoint_mean_east_m": "Waypoint East mean (m)",
        "waypoint_mean_north_m": "Waypoint North mean (m)",
        "landing_mean_altitude_m": "Landing mean altitude (m)",
        "tracking_3d_rmse_m": "3D tracking RMSE (m)",
        "state_estimate_3d_rmse_m": "Time-aligned estimate RMSE (m)",
        "max_truth_speed_after_100_ms_mps": "Maximum truth speed after 100 ms (m/s)",
    }
    for key in metric_keys:
        item = summaries[key]
        ci = item["descriptive_95_percent_t_interval"]
        paragraphs.append(f"| {labels[key]} | {item['mean']:.5f} | {item['sample_sd']:.5f} | [{ci[0]:.5f}, {ci[1]:.5f}] | [{item['minimum']:.5f}, {item['maximum']:.5f}] |")
    paragraphs.extend(["", "The 95% intervals use a Student t multiplier with four degrees of freedom. They are descriptive for five runs and do not establish high-confidence tail guarantees. All runs retain the large initial odometry velocity sample; its cause remains unresolved. The world is still a flat-terrain OSM extrusion with assumed building heights. No campus weather, GNSS reception, obstruction-calibrated sensing or physical flight is represented.", "", "Raw telemetry, joint states, camera videos, per-run logs, seed values and manifests remain in the run folders listed in `campaign_state.json`. The protocol and analysis source are retained with the campaign.", ""])
    (output / "REPORT.md").write_text("\n".join(paragraphs), encoding="utf-8")
    checksum_tree(output)
    print(json.dumps({"output": str(output), "all_replicates_passed_profile": all_pass,
                      "replicates": len(runs), "across_seed_metrics": summaries}, indent=2))


if __name__ == "__main__":
    main()
