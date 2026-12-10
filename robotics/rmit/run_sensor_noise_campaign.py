#!/usr/bin/env python3
"""Run a fixed-condition campus SITL campaign across independent sensor seeds."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RUNNER = ROOT / "robotics/rmit/run_rmit_sitl.py"
WORLD = ROOT / "outputs/rmit_bundoora_twin/generated_v5/rmit_bundoora.sdf"
SEED_SETS = (
    {"mocap": 101, "imu": 211, "barometer": 307},
    {"mocap": 103, "imu": 223, "barometer": 311},
    {"mocap": 107, "imu": 227, "barometer": 313},
    {"mocap": 109, "imu": 229, "barometer": 317},
    {"mocap": 113, "imu": 233, "barometer": 331},
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path,
                        default=ROOT / "outputs/rmit_bundoora_twin/campaigns/sensor_noise_seed_sweep_20261210")
    parser.add_argument("--world", type=Path, default=WORLD)
    parser.add_argument("--first-domain-id", type=int, default=101)
    args = parser.parse_args()
    output = args.output.resolve()
    world = args.world.resolve()
    if output.exists() and any(output.iterdir()):
        raise FileExistsError(f"Refusing to replace existing campaign output: {output}")
    if not world.is_file():
        raise FileNotFoundError(world)
    controller = Path(os.environ.get("AERONET_CONTROLLER", ""))
    if not controller.is_file():
        raise FileNotFoundError("Set AERONET_CONTROLLER to the built SE(3) controller executable")
    output.mkdir(parents=True, exist_ok=True)
    logs = output / "run_logs"
    logs.mkdir()
    protocol = {
        "campaign_id": "RMIT-SITL-SENSOR-NOISE-001",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "question": "Do hover, local waypoint tracking and landing limits hold across five fixed-condition sensor-noise seed sets?",
        "evidence_level": "planned simulated campaign",
        "vehicle": "existing Gazebo quadrotor with ROS 2 sensor-estimator-controller chain",
        "world_path": str(world),
        "world_sha256": sha256(world),
        "controller_path": str(controller.resolve()),
        "controller_sha256": sha256(controller),
        "fixed_sensor_model": {
            "mocap_position_white_noise_std_m": 0.005,
            "mocap_attitude_white_noise_std_rad": 0.005,
            "imu_gyro_white_noise_std_radps": 0.005,
            "imu_accelerometer_white_noise_std_mps2": 0.05,
            "imu_gyro_bias_walk_radps_per_sqrt_s": 0.0001,
            "imu_accelerometer_bias_walk_mps2_per_sqrt_s": 0.0005,
            "barometer_pressure_noise_std_pa": 1.5,
            "barometer_bias_walk_pa_per_sqrt_s": 0.05,
        },
        "independent_seed_sets": list(SEED_SETS),
        "simulation_step_s": 0.002,
        "mission": "take-off to 1.20 m; hold; smooth waypoint to (1.0,0.5,1.2) m; land",
        "acceptance": {
            "minimum_simulated_duration_s": 14.5,
            "minimum_truth_rows": 200,
            "minimum_rotor_joint_rows": 200,
            "hover_mean_altitude_m": [1.05, 1.35],
            "waypoint_mean_east_m": [0.75, 1.25],
            "waypoint_mean_north_m": [0.25, 0.75],
            "landing_mean_altitude_max_m": 0.20,
            "all_process_exit_codes_zero": True,
        },
        "random_seed_scope": "Only simulated MoCap, IMU and barometer noise seeds vary. Initial conditions, controller, world, model parameters, mission and simulation step remain fixed.",
        "independent_seed_count": len(SEED_SETS),
    }
    (output / "protocol.json").write_text(json.dumps(protocol, indent=2) + "\n", encoding="utf-8")
    state = {"campaign_id": protocol["campaign_id"], "protocol_path": "protocol.json", "completed_replicates": [], "failure": None}
    state_path = output / "campaign_state.json"
    state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")

    existing_runs = {path.name for path in (ROOT / "outputs/rmit_bundoora_twin/runs").iterdir() if path.is_dir()}
    for index, seeds in enumerate(SEED_SETS, start=1):
        domain = args.first_domain_id + index - 1
        env = os.environ.copy()
        env.update({
            "AERONET_CAMPUS_WORLD": str(world),
            "AERONET_MOCAP_SEED": str(seeds["mocap"]),
            "AERONET_IMU_SEED": str(seeds["imu"]),
            "AERONET_BAROMETER_SEED": str(seeds["barometer"]),
            "AERONET_SITL_WALL_TIMEOUT_S": env.get("AERONET_SITL_WALL_TIMEOUT_S", "180"),
            "ROS_DOMAIN_ID": str(domain),
            "ROS_LOG_DIR": f"/tmp/aeronet_rmit_campaign_ros_{domain}",
        })
        print(f"Replicate {index}/{len(SEED_SETS)}: seeds={seeds}, ROS_DOMAIN_ID={domain}", flush=True)
        result = subprocess.run([sys.executable, str(RUNNER)], cwd=ROOT, env=env,
                                capture_output=True, text=True)
        (logs / f"replicate_{index:02d}.log").write_text(
            result.stdout + ("\nSTDERR\n" + result.stderr if result.stderr else ""), encoding="utf-8")
        current_runs = {path.name for path in (ROOT / "outputs/rmit_bundoora_twin/runs").iterdir() if path.is_dir()}
        created = sorted(current_runs - existing_runs)
        existing_runs = current_runs
        if result.returncode != 0 or len(created) != 1:
            state["failure"] = {"replicate": index, "return_code": result.returncode,
                                "new_run_directories": created,
                                "stdout": result.stdout[-4000:], "stderr": result.stderr[-4000:]}
            state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
            print(json.dumps(state["failure"], indent=2), flush=True)
            raise SystemExit(result.returncode or 1)
        run_dir = ROOT / "outputs/rmit_bundoora_twin/runs" / created[0]
        run_manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        state["completed_replicates"].append({
            "replicate": index,
            "run_id": run_manifest["run_id"],
            "run_path": run_dir.relative_to(ROOT).as_posix(),
            "seed_set": seeds,
            "ros_domain_id": domain,
            "return_code": result.returncode,
            "simulated_duration_s": run_manifest["simulated_duration_s"],
            "process_exit_codes": run_manifest["process_exit_codes"],
        })
        state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
        print(result.stdout.strip(), flush=True)
    state["status"] = "completed"
    state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(state, indent=2), flush=True)


if __name__ == "__main__":
    main()
