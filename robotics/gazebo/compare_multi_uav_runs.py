"""Compare two recorded four-UAV runs from matched mission configurations."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

COLOURS = ("#1769aa", "#d64f28", "#238b57", "#8c4d9e")


def load_run(path: Path):
    manifest = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
    with (path / manifest["telemetry_csv"]).open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    return manifest, rows


def scalar(row, name):
    value = row.get(name, "")
    return float(value) if value not in (None, "", "nan") else np.nan


def minimum_separations(rows):
    by_time = defaultdict(dict)
    for row in rows:
        time_s = round(float(row["time_sim_s"]), 6)
        by_time[time_s][int(row["agent_id"])] = np.array(
            [float(row["truth_x_m"]), float(row["truth_y_m"])])
    times, distances = [], []
    for time_s, positions in sorted(by_time.items()):
        pairs = [np.linalg.norm(positions[i] - positions[j])
                 for i in positions for j in positions if i < j]
        if pairs:
            times.append(time_s)
            distances.append(min(pairs))
    return np.asarray(times), np.asarray(distances)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cbf_run", type=Path)
    parser.add_argument("no_cbf_run", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    cbf_path, ablation_path = args.cbf_run.resolve(), args.no_cbf_run.resolve()
    cbf_manifest, cbf_rows = load_run(cbf_path)
    ablation_manifest, ablation_rows = load_run(ablation_path)
    for field in ("mission_profile", "network"):
        if cbf_manifest[field] != ablation_manifest[field]:
            raise ValueError(f"runs differ in controlled field {field}")
    if cbf_manifest["cbf_enabled"] is not True or ablation_manifest["cbf_enabled"] is not False:
        raise ValueError("comparison expects one CBF run and one no-CBF run")

    output = args.output.resolve()
    figures = output / "figures"
    data = output / "data"
    figures.mkdir(parents=True, exist_ok=True)
    data.mkdir(parents=True, exist_ok=True)
    methods = (("CBF enabled", cbf_manifest, cbf_rows, "-"),
               ("CBF disabled", ablation_manifest, ablation_rows, "--"))
    figure, axes = plt.subplots(2, 2, figsize=(13.5, 9.0), constrained_layout=True)
    ax_xy, ax_alt, ax_ecdf, ax_sep = axes.flat
    summary = []

    for method, manifest, rows, linestyle in methods:
        per_agent = {i: [row for row in rows if int(row["agent_id"]) == i] for i in range(4)}
        for agent_id, colour in enumerate(COLOURS):
            agent = per_agent[agent_id]
            t = np.asarray([float(r["time_sim_s"]) for r in agent])
            truth_x = np.asarray([float(r["truth_x_m"]) for r in agent])
            truth_y = np.asarray([float(r["truth_y_m"]) for r in agent])
            truth_z = np.asarray([float(r["truth_z_m"]) for r in agent])
            estimate = np.column_stack([[scalar(r, f"estimate_{axis}_m") for r in agent]
                                        for axis in "xyz"])
            truth = np.column_stack((truth_x, truth_y, truth_z))
            error = np.linalg.norm(estimate - truth, axis=1)
            valid = np.isfinite(error)
            horizontal = np.linalg.norm(estimate[:, :2] - truth[:, :2], axis=1)
            tail = t >= max(0.0, float(manifest["requested_simulation_duration_s"]) - 1.0)
            mission = manifest["mission_metrics"][agent_id]
            summary.append({
                "run_id": manifest["run_id"], "method": method, "agent_id": agent_id,
                "result_status": manifest["result_status"], "goal_reached": mission["goal_reached"],
                "horizontal_rmse_m": float(np.sqrt(np.nanmean(horizontal**2))),
                "position_3d_rmse_m": float(np.sqrt(np.nanmean(error[valid]**2))),
                "maximum_position_3d_error_m": float(np.nanmax(error[valid])),
                "final_goal_error_m": mission["horizontal_goal_error_m"],
                "final_mean_altitude_m": mission["final_window_mean_altitude_m"],
            })
            ax_xy.plot(truth_x, truth_y, color=colour, linestyle=linestyle,
                       linewidth=1.6, alpha=0.82,
                       label=f"{method}, UAV {agent_id}")
            ax_alt.plot(t, truth_z, color=colour, linestyle=linestyle,
                        linewidth=1.25, alpha=0.85)
            if valid.any():
                sorted_error = np.sort(error[valid])
                probability = np.arange(1, len(sorted_error) + 1) / len(sorted_error)
                ax_ecdf.plot(sorted_error, probability, color=colour, linestyle=linestyle,
                             linewidth=1.35, alpha=0.85,
                             label=f"{method}, UAV {agent_id}")
        times, minimum = minimum_separations(rows)
        ax_sep.plot(times, minimum, linestyle=linestyle, linewidth=1.5,
                    color="#1769aa" if method == "CBF enabled" else "#d64f28",
                    label=method)

    ax_xy.set(title="Ground-truth fleet paths", xlabel="East position (m)", ylabel="North position (m)",
              aspect="equal")
    ax_xy.grid(alpha=0.25); ax_xy.legend(fontsize=7, ncol=2)
    ax_alt.axhspan(0.9, 1.5, color="#79b98c", alpha=0.14, label="mission altitude limits")
    ax_alt.set(title="Altitude response by agent", xlabel="Simulation time (s)", ylabel="Altitude (m)")
    altitude_legend = [Line2D([], [], color=colour, label=f"UAV {i}")
                       for i, colour in enumerate(COLOURS)]
    altitude_legend.extend((Line2D([], [], color="#333333", linestyle="-", label="CBF enabled"),
                            Line2D([], [], color="#333333", linestyle="--", label="CBF disabled"),
                            Line2D([], [], color="#79b98c", linewidth=5, alpha=0.3,
                                   label="mission altitude limits")))
    ax_alt.grid(alpha=0.25); ax_alt.legend(handles=altitude_legend, fontsize=7, ncol=2)
    ax_ecdf.set(title="Three-dimensional estimation error ECDF", xlabel="Position error (m)", ylabel="Empirical probability")
    ax_ecdf.grid(alpha=0.25); ax_ecdf.legend(fontsize=6, ncol=2)
    ax_sep.axhline(1.4, color="#9c2f2f", linestyle=":", label="1.4 m reference radius")
    ax_sep.set(title="Minimum fleet separation", xlabel="Simulation time (s)", ylabel="Horizontal distance (m)")
    ax_sep.grid(alpha=0.25); ax_sep.legend(fontsize=8)
    network = cbf_manifest["network"]
    figure.suptitle(
        f"Ring-waypoint CBF ablation | loss={network['packet_loss_probability']:.0%}, "
        f"latency={network['latency_ms']:.0f} ms, network seed={network['seed']}\n"
        "Single matched pair; Gazebo physics and sensor streams are simulated",
        fontsize=12)
    figure.savefig(figures / "cbf_ablation_comparison.png", dpi=300, bbox_inches="tight")
    figure.savefig(figures / "cbf_ablation_comparison.pdf", bbox_inches="tight")
    plt.close(figure)

    with (data / "agent_comparison.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    report = {
        "comparison_id": "ring_waypoints_cbf_packet_loss_latency_seed19",
        "evidence_level": "simulated",
        "cbf_run": str(cbf_path), "no_cbf_run": str(ablation_path),
        "controlled_network": network,
        "same_mission_and_network_configuration": True,
        "independent_replicates": 1,
        "statistical_claim": False,
        "output_figures": ["figures/cbf_ablation_comparison.png", "figures/cbf_ablation_comparison.pdf"],
        "metrics_csv": "data/agent_comparison.csv",
        "interpretation": (
            "Descriptive matched-run ablation only. It does not establish that CBF caused a failure "
            "or that packet loss caused the observed outcome."
        ),
    }
    (output / "manifest.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    checksums = []
    for path in sorted(file for file in output.rglob("*")
                       if file.is_file() and file.name != "checksums.sha256"):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        checksums.append(f"{digest}  {path.relative_to(output)}")
    (output / "checksums.sha256").write_text("\n".join(checksums) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
