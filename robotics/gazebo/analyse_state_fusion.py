"""Compare recorded remote and fused estimates with time-aligned Gazebo truth."""

from __future__ import annotations

import argparse
import csv
import json
import math
from bisect import bisect_left
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


STATE_COLUMNS = (
    "truth_x_m", "truth_y_m", "truth_z_m",
    "truth_vx_mps", "truth_vy_mps", "truth_vz_mps",
)


def analyse(run: Path) -> list[dict[str, float | int | str]]:
    data = run / "data"
    truth: dict[int, list[tuple[float, list[float]]]] = defaultdict(list)
    with (data / "fleet_telemetry.csv").open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            agent = int(row["agent_id"])
            truth[agent].append((float(row["time_sim_s"]), [float(row[k]) for k in STATE_COLUMNS]))
    times = {agent: [sample[0] for sample in rows] for agent, rows in truth.items()}
    errors: dict[tuple[str, int], list[float]] = defaultdict(list)
    ages: dict[tuple[str, int], list[float]] = defaultdict(list)
    with (data / "state_estimates.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            record = json.loads(line)
            kind = record["record_type"]
            if kind not in ("remote_state", "fused_state") or not record["valid"]:
                continue
            target = int(record["target_vehicle_id"].rsplit("_", 1)[-1])
            t = float(record["stamp_s"])
            index = bisect_left(times[target], t)
            choices = [i for i in (index - 1, index) if 0 <= i < len(times[target])]
            nearest = min(choices, key=lambda i: abs(times[target][i] - t))
            if abs(times[target][nearest] - t) > 0.03:
                continue
            estimate = record["position_enu_m"] + record["velocity_enu_mps"]
            residual = [a - b for a, b in zip(estimate, truth[target][nearest][1])]
            errors[(kind, target)].append(math.sqrt(sum(value * value for value in residual) / 6.0))
            ages[(kind, target)].append(float(record["data_age_s"]))

    rows = []
    for (kind, target), values in sorted(errors.items()):
        rows.append({
            "estimate_kind": kind,
            "target_vehicle": target,
            "matched_records": len(values),
            "six_state_component_rmse": math.sqrt(float(np.mean(np.square(values)))),
            "median_component_error": float(np.median(values)),
            "p95_component_error": float(np.quantile(values, 0.95)),
            "mean_declared_data_age_s": float(np.mean(ages[(kind, target)])),
        })
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    args = parser.parse_args()
    run = args.run.resolve()
    rows = analyse(run)
    if not rows:
        raise SystemExit("no valid remote or fused estimates could be matched to truth")
    output = run / "analysis"
    output.mkdir(exist_ok=True)
    with (output / "state_fusion_metrics.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    kinds = ("remote_state", "fused_state")
    targets = sorted({int(row["target_vehicle"]) for row in rows})
    fig, ax = plt.subplots(figsize=(8.4, 4.8), constrained_layout=True)
    width = 0.36
    x = np.arange(len(targets))
    for offset, kind in enumerate(kinds):
        subset = {int(r["target_vehicle"]): float(r["six_state_component_rmse"])
                  for r in rows if r["estimate_kind"] == kind}
        values = [subset.get(target, np.nan) for target in targets]
        ax.bar(x + (offset - 0.5) * width, values, width, label=kind.replace("_", " "))
    ax.set_xticks(x, [f"UAV {target}" for target in targets])
    ax.set_ylabel("Six-state component RMSE (m, m s$^{-1}$)")
    ax.set_title("Remote and fused state estimates against time-aligned simulation truth")
    ax.grid(axis="y", alpha=0.25)
    ax.legend(frameon=False)
    for extension in ("png", "pdf"):
        fig.savefig(output / f"state_fusion_rmse.{extension}", dpi=180)
    plt.close(fig)
    summary = {
        "run_id": run.name,
        "matching_tolerance_s": 0.03,
        "metric": "root mean square of six position and velocity component residuals",
        "records": rows,
        "interpretation": "single-run simulation diagnostic; not an inferential comparison",
    }
    (output / "state_fusion_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"run": str(run), "output": str(output), "groups": len(rows)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
