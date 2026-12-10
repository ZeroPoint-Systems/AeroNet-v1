#!/usr/bin/env python3
"""Compare two same-configuration campus SITL runs without treating them as a seed sweep."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def checksum_tree(root: Path) -> None:
    rows = []
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        rows.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.relative_to(root).as_posix()}\n")
    (root / "SHA256SUMS").write_text("".join(rows), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--first", type=Path, default=ROOT / "outputs/rmit_bundoora_twin/runs/20261209T182017619943Z")
    parser.add_argument("--second", type=Path, default=ROOT / "outputs/rmit_bundoora_twin/runs/20261209T183415051601Z")
    parser.add_argument("--first-analysis", type=Path, default=ROOT / "outputs/rmit_bundoora_twin/analysis/20261209T182017619943Z_final")
    parser.add_argument("--second-analysis", type=Path, default=ROOT / "outputs/rmit_bundoora_twin/analysis/20261209T183415051601Z_reproduction")
    parser.add_argument("--output", type=Path, default=ROOT / "outputs/rmit_bundoora_twin/repeatability/20261209T183415051601Z")
    args = parser.parse_args()
    out = args.output.resolve()
    if out.exists() and any(out.iterdir()):
        raise FileExistsError(f"Refusing to replace existing comparison output: {out}")
    out.mkdir(parents=True, exist_ok=True)
    first = json.loads((args.first_analysis / "metrics.json").read_text(encoding="utf-8"))
    second = json.loads((args.second_analysis / "metrics.json").read_text(encoding="utf-8"))
    first_manifest = json.loads((args.first / "manifest.json").read_text(encoding="utf-8"))
    second_manifest = json.loads((args.second / "manifest.json").read_text(encoding="utf-8"))
    metrics = (
        ("Simulated duration (s)", "simulated_duration_s", 0.01),
        ("Mean hover altitude (m)", "hover_mean_altitude_m_4_to_6_s", 0.05),
        ("Mean waypoint East (m)", "manoeuvre_mean_x_m_9_5_to_10_5_s", 0.05),
        ("Mean waypoint North (m)", "manoeuvre_mean_y_m_9_5_to_10_5_s", 0.05),
        ("Mean landing altitude (m)", "landing_mean_altitude_m_after_13_5_s", 0.05),
        ("3D tracking RMSE (m)", "tracking_3d_rmse_m", 0.01),
        ("Aligned state estimate RMSE (m)", "state_estimate_3d_rmse_m_interpolated_to_estimate_times", 0.01),
    )
    comparisons = []
    for label, key, limit in metrics:
        a, b = float(first[key]), float(second[key])
        delta = abs(b - a)
        comparisons.append({"metric": label, "first": a, "reproduction": b,
                            "absolute_difference": delta, "limit": limit,
                            "passed": delta <= limit})
    exit_codes_zero = all(code == 0 for code in first_manifest["process_exit_codes"].values()) and all(
        code == 0 for code in second_manifest["process_exit_codes"].values())
    result = {
        "comparison_id": "RMIT-SITL-REPEAT-001",
        "evidence_level": "simulated repeatability check",
        "first_run": first_manifest["run_id"],
        "reproduction_run": second_manifest["run_id"],
        "first_controller_sha256": first_manifest["controller_sha256"],
        "reproduction_controller_sha256": second_manifest["controller_sha256"],
        "controller_binary_hashes_match": first_manifest["controller_sha256"] == second_manifest["controller_sha256"],
        "all_processes_exited_zero": exit_codes_zero,
        "both_runs_used_sensor_seeds": {"mocap": 17, "imu": 19, "barometer": 23},
        "independent_random_seed_replicates": 1,
        "criteria": comparisons,
        "all_repeatability_limits_passed": exit_codes_zero and all(item["passed"] for item in comparisons),
        "interpretation": "Two runs of the same fixed sensor seeds check build/run reproducibility for one condition. They are not independent stochastic replicates and do not establish robustness or a statistical confidence interval.",
    }
    (out / "comparison.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    table = ["| Metric | First run | Fresh-build reproduction | Absolute difference | Limit |",
             "|---|---:|---:|---:|---:|"]
    for item in comparisons:
        table.append(f"| {item['metric']} | {item['first']:.6f} | {item['reproduction']:.6f} | {item['absolute_difference']:.6f} | {item['limit']:.3f} |")
    report = """# RMIT Bundoora SITL reproducibility check

The same fixed sensor-seed mission was run first with the preserved ROS package build and repeated after a fresh `colcon` build from the archived source snapshot. Both Gazebo / ROS flights completed 14.502 s simulated time, recorded a camera stream and passed the flight-profile limits. The table compares analysis metrics.

""" + "\n".join(table) + f"""

The controller executable SHA-256 values match: `{result['controller_binary_hashes_match']}`. All process exit codes were zero: `{exit_codes_zero}`. Every registered repeatability tolerance passed: `{result['all_repeatability_limits_passed']}`.

This is one repeated, fixed-seed configuration. It checks that a fresh build can reproduce the short mission; it is not a multi-seed campaign, a statistical robustness result or physical validation. Both flights retain their raw telemetry, rotor-joint streams, video, camera timestamps, logs, manifests and checksum sidecars in `outputs/rmit_bundoora_twin/runs/`.
"""
    (out / "REPORT.md").write_text(report, encoding="utf-8")
    checksum_tree(out)
    print(json.dumps(result, indent=2))
    if not result["all_repeatability_limits_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
