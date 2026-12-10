"""Generate mission metrics and a six-panel diagnostic figure from a fleet run."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np


GOALS = {
    "ring_waypoints": [(0.0, 2.5), (0.0, -2.5), (-2.5, 0.0), (2.5, 0.0)],
    "ring_hover": [(-2.5, 0.0), (2.5, 0.0), (0.0, -2.5), (0.0, 2.5)],
    "radial_outbound": [(-3.4, 0.0), (3.4, 0.0), (0.0, -3.4), (0.0, 3.4)],
}
COLOURS = ("#1769aa", "#d64f28", "#238b57", "#8c4d9e")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    args = parser.parse_args()
    run = args.run.expanduser().resolve()
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    rows = list(csv.DictReader((run / manifest["telemetry_csv"]).open(encoding="utf-8")))
    if not rows:
        raise RuntimeError("run has no fleet telemetry rows")
    profile = manifest.get("mission_profile", "ring_waypoints")
    goals = GOALS[profile]
    fig, axes = plt.subplots(2, 3, figsize=(17.2, 9.4), constrained_layout=True)
    ax_xy, ax_alt, ax_err, ax_sep, ax_motor, ax_net = axes.flat
    metrics = []
    all_xy = []

    for i, colour in enumerate(COLOURS):
        agent = [r for r in rows if int(r["agent_id"]) == i]
        t = np.asarray([float(r["time_sim_s"]) for r in agent])
        px = np.asarray([float(r["truth_x_m"]) for r in agent])
        py = np.asarray([float(r["truth_y_m"]) for r in agent])
        pz = np.asarray([float(r["truth_z_m"]) for r in agent])
        est_x = np.asarray([float(r["estimate_x_m"]) if r["estimate_x_m"] else np.nan for r in agent])
        est_y = np.asarray([float(r["estimate_y_m"]) if r["estimate_y_m"] else np.nan for r in agent])
        est_z = np.asarray([float(r["estimate_z_m"]) if r["estimate_z_m"] else np.nan for r in agent])
        mocap_x = np.asarray([float(r["mocap_x_m"]) if r.get("mocap_x_m") not in (None, "", "nan") else np.nan for r in agent])
        mocap_y = np.asarray([float(r["mocap_y_m"]) if r.get("mocap_y_m") not in (None, "", "nan") else np.nan for r in agent])
        ex = est_x - px
        ey = est_y - py
        pos_error = np.hypot(ex, ey)
        position_error_3d = np.sqrt(ex**2 + ey**2 + (est_z - pz)**2)
        mocap_error = np.hypot(mocap_x - px, mocap_y - py)
        valid = np.isfinite(pos_error)
        gx, gy = goals[i]
        tail = t >= max(0.0, manifest["requested_simulation_duration_s"] - 1.0)
        final_error = float(np.hypot(np.mean(px[tail]) - gx, np.mean(py[tail]) - gy)) if tail.any() else float("nan")
        max_error = float(np.nanmax(pos_error)) if valid.any() else float("nan")
        rmse = float(np.sqrt(np.nanmean(pos_error**2))) if valid.any() else float("nan")
        valid_3d = np.isfinite(position_error_3d)
        max_error_3d = float(np.nanmax(position_error_3d)) if valid_3d.any() else float("nan")
        rmse_3d = float(np.sqrt(np.nanmean(position_error_3d**2))) if valid_3d.any() else float("nan")
        metrics.append({"agent_id": i, "samples": len(agent), "horizontal_position_rmse_m": rmse,
                        "maximum_horizontal_position_error_m": max_error,
                        "position_3d_rmse_m": rmse_3d, "maximum_position_3d_error_m": max_error_3d,
                        "maximum_altitude_m": float(np.max(pz)),
                        "final_window_horizontal_goal_error_m": final_error,
                        "final_window_mean_altitude_m": float(np.mean(pz[tail])) if tail.any() else float("nan"),
                        "imu_samples": manifest.get("sample_counts_by_stream_and_agent", {}).get("imu", [0] * 4)[i],
                        "motor_samples": manifest.get("sample_counts_by_stream_and_agent", {}).get("motor", [0] * 4)[i]})

        ax_xy.plot(px, py, color=colour, linewidth=1.9, label=f"UAV {i}")
        all_xy.extend(zip(px, py))
        estimate_valid = np.isfinite(est_x) & np.isfinite(est_y)
        ax_xy.plot(est_x[estimate_valid], est_y[estimate_valid], color=colour, linewidth=1.1,
                   linestyle="--", alpha=0.72, label="Estimated track" if i == 0 else None)
        ax_xy.scatter([px[0]], [py[0]], marker="o", color=colour, s=35, zorder=4)
        ax_xy.scatter([gx], [gy], marker="*", color=colour, s=120, edgecolor="black", linewidth=0.35,
                      zorder=5, label=f"UAV {i} goal")
        ax_xy.annotate(f"UAV {i} start", (px[0], py[0]), xytext=(4, 5), textcoords="offset points", fontsize=7)
        ax_alt.plot(t, pz, color=colour, label=f"UAV {i}")
        ax_err.plot(t[valid], pos_error[valid], color=colour, label=f"UAV {i}")
        mocap_valid = np.isfinite(mocap_error)
        if mocap_valid.any():
            ax_err.plot(t[mocap_valid], mocap_error[mocap_valid], color=colour,
                        linestyle=":", linewidth=1.0, alpha=0.8)
        motor_speed = np.asarray([float(r["motor_0_radps"]) if r["motor_0_radps"] else np.nan for r in agent])
        ax_motor.plot(t[np.isfinite(motor_speed)], motor_speed[np.isfinite(motor_speed)],
                      color=colour, label=f"UAV {i}")

    pylon_x = np.asarray([-3.6, 3.6, -3.6, 3.6])
    pylon_y = np.asarray([-3.6, -3.6, 3.6, 3.6])
    ax_xy.scatter(pylon_x, pylon_y, marker="s", s=35, facecolors="none", edgecolors="#555555",
                  label="Arena pylons", zorder=2)
    bounds = np.concatenate((np.asarray(all_xy), np.column_stack((pylon_x, pylon_y))))
    margin = 0.6
    ax_xy.set(title="Ground-truth and estimated tracks", xlabel="East position (m)", ylabel="North position (m)",
              xlim=(float(bounds[:, 0].min() - margin), float(bounds[:, 0].max() + margin)),
              ylim=(float(bounds[:, 1].min() - margin), float(bounds[:, 1].max() + margin)), aspect="equal")
    ax_xy.grid(alpha=0.24); ax_xy.legend(ncol=2, fontsize=7, frameon=True)

    ax_alt.axhspan(0.9, 1.5, color="#79b98c", alpha=0.16, label="mission altitude tolerance")
    ax_alt.axhline(1.2, color="#333333", linestyle="--", linewidth=1, label="1.2 m setpoint")
    ax_alt.set(title="Altitude response", xlabel="Simulation time (s)", ylabel="Altitude (m)")
    ax_alt.grid(alpha=0.24); ax_alt.legend(ncol=2, fontsize=8)

    ax_err.set(title="Horizontal position error", xlabel="Simulation time (s)", ylabel="Error against truth (m)")
    ax_err.grid(alpha=0.24)
    ax_err.legend(handles=[Line2D([], [], color="#333333", label="Estimate vs truth"),
                           Line2D([], [], color="#333333", linestyle=":", label="MoCap vs truth")],
                  fontsize=8)

    by_time: dict[float, dict[int, tuple[float, float]]] = {}
    for row in rows:
        t = round(float(row["time_sim_s"]), 6)
        by_time.setdefault(t, {})[int(row["agent_id"])] = (float(row["truth_x_m"]), float(row["truth_y_m"]))
    separation_rows = []
    for t, positions in sorted(by_time.items()):
        for i in range(4):
            for j in range(i + 1, 4):
                if i in positions and j in positions:
                    distance = float(np.linalg.norm(np.asarray(positions[i]) - np.asarray(positions[j])))
                    separation_rows.append({"time_sim_s": t, "agent_i": i, "agent_j": j,
                                            "separation_m": distance})
    for pair in sorted({(r["agent_i"], r["agent_j"]) for r in separation_rows}):
        pair_rows = [r for r in separation_rows if (r["agent_i"], r["agent_j"]) == pair]
        ax_sep.plot([r["time_sim_s"] for r in pair_rows], [r["separation_m"] for r in pair_rows],
                    linewidth=1.1, label=f"{pair[0]}–{pair[1]}")
    ax_sep.axhline(1.4, color="#9c2f2f", linestyle="--", linewidth=1, label="1.4 m safety radius")
    ax_sep.set(title="Pairwise horizontal separation", xlabel="Simulation time (s)", ylabel="Separation (m)")
    ax_sep.grid(alpha=0.24); ax_sep.legend(ncol=2, fontsize=7)

    ax_motor.set(title="Rotor 0 command", xlabel="Simulation time (s)", ylabel="Command speed (rad s$^{-1}$)")
    ax_motor.grid(alpha=0.24); ax_motor.legend(ncol=2, fontsize=8)

    network_path = run / manifest["network_events_csv"]
    if network_path.exists():
        with network_path.open(encoding="utf-8") as stream:
            events = list(csv.DictReader(stream))
        event_names = sorted({row["event"] for row in events})
        for name, colour in zip(event_names, ("#1769aa", "#238b57", "#d64f28", "#8c4d9e", "#777777")):
            selected = [row for row in events if row["event"] == name]
            if selected:
                times = np.asarray([float(row["time_sim_s"]) for row in selected])
                ax_net.step(times, np.arange(1, len(times) + 1), where="post", label=name, color=colour)
    ax_net.set(title="Network events (cumulative by event type)", xlabel="Simulation time (s)", ylabel="Events")
    ax_net.grid(alpha=0.24); ax_net.legend(fontsize=8)
    fig.suptitle(f"AeroNet four-UAV mission diagnostics — {profile} — {manifest['result_status']}", fontsize=15)

    figures = run / "figures"
    figures.mkdir(exist_ok=True)
    fig.savefig(figures / "fleet_mission_diagnostics.png", dpi=300, bbox_inches="tight")
    fig.savefig(figures / "fleet_mission_diagnostics.pdf", bbox_inches="tight")
    plt.close(fig)
    with (run / "data/agent_metrics.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(metrics[0]))
        writer.writeheader(); writer.writerows(metrics)
    with (run / "data/separation_metrics.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=["time_sim_s", "agent_i", "agent_j", "separation_m"])
        writer.writeheader(); writer.writerows(separation_rows)
    minimum_separation = min((r["separation_m"] for r in separation_rows), default=float("nan"))
    figure_paths = ["figures/fleet_mission_diagnostics.png", "figures/fleet_mission_diagnostics.pdf"]
    manifest["analysis_outputs"] = {
        "figure_paths": figure_paths,
        "agent_metrics_csv": "data/agent_metrics.csv",
        "separation_metrics_csv": "data/separation_metrics.csv",
        "minimum_pairwise_separation_m": minimum_separation,
        "analysis_script": "robotics/gazebo/analyse_multi_uav_sitl.py",
        "analysis_status": "reproducible_from_recorded_run_data",
    }
    (run / "manifest.json").write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    checksums = []
    for path in sorted(file for file in run.rglob("*") if file.is_file() and file.name != "checksums.sha256"):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        checksums.append(f"{digest}  {path.relative_to(run)}")
    (run / "checksums.sha256").write_text("\n".join(checksums) + "\n", encoding="utf-8")
    print(json.dumps({"run": str(run), "result_status": manifest["result_status"],
                      "figures": figure_paths,
                      "agent_metrics": metrics}, indent=2, allow_nan=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
