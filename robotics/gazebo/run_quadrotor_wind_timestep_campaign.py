"""Run a deterministic 6-DoF waypoint and uniform-wind convergence campaign."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform
import sys
import time
from pathlib import Path

import numpy as np


DT_VALUES_S = (0.01, 0.005, 0.0025, 0.00125)
DURATION_S = 3.0
WAYPOINT_TIME_S = 1.0
INITIAL = np.array([0.0, 0.0, 1.2])
WAYPOINT = np.array([1.0, 0.5, 1.2])
WIND_CASES = {"calm": np.array([0.0, 0.0, 0.0])}
for speed in (1.5, 3.0, 4.5):
    label = f"{speed:g}mps"
    WIND_CASES.update({
        f"east_{label}": np.array([speed, 0.0, 0.0]),
        f"west_{label}": np.array([-speed, 0.0, 0.0]),
        f"north_{label}": np.array([0.0, speed, 0.0]),
        f"south_{label}": np.array([0.0, -speed, 0.0]),
    })


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cubic_reference(t: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Cubic smoothstep from the start to a fixed waypoint in one second."""
    u = min(max(t / WAYPOINT_TIME_S, 0.0), 1.0)
    if u <= 0.0 or u >= 1.0:
        return WAYPOINT.copy() if u >= 1.0 else INITIAL.copy(), np.zeros(3), np.zeros(3)
    s = 3.0 * u**2 - 2.0 * u**3
    sd = (6.0 * u - 6.0 * u**2) / WAYPOINT_TIME_S
    sdd = (6.0 - 12.0 * u) / WAYPOINT_TIME_S**2
    delta = WAYPOINT - INITIAL
    return INITIAL + s * delta, sd * delta, sdd * delta


def simulate_case(vehicle, wind: np.ndarray, dt: float) -> dict[str, np.ndarray | float | int]:
    intervals = round(DURATION_S / dt)
    if not math.isclose(intervals * dt, DURATION_S, rel_tol=0.0, abs_tol=1e-12):
        raise ValueError(f"dt={dt} does not divide the fixed duration")
    times = np.arange(intervals + 1, dtype=float) * dt
    state = vehicle.initial_hover_state(INITIAL.copy())
    positions = np.empty((intervals + 1, 3), dtype=float)
    velocities = np.empty_like(positions)
    refs = np.empty_like(positions)
    rotations = np.empty((intervals + 1, 3, 3), dtype=float)
    speeds = np.empty((intervals + 1, 4), dtype=float)
    saturated_steps = 0
    max_tilt = 0.0
    positions[0], velocities[0], rotations[0] = state["p"], state["v"], state["R"]
    refs[0] = cubic_reference(0.0)[0]
    speeds[0] = state["motor_speeds"]
    zero_force = np.zeros(3)
    for index in range(intervals):
        t = times[index]
        p_ref, v_ref, a_ref = cubic_reference(t)
        f_cmd, tau_cmd = vehicle.geometric_control(state, p_ref, v_ref, a_ref)
        requested = vehicle.actuators.allocate(f_cmd, tau_cmd)
        if np.any(requested <= vehicle.actuators.f_rotor_min + 1e-12) or np.any(
            requested >= vehicle.actuators.f_rotor_max - 1e-12
        ):
            saturated_steps += 1
        state = vehicle.step(
            state, f_cmd, tau_cmd, zero_force, dt,
            wind_velocity_enu_mps=wind,
        )
        positions[index + 1] = state["p"]
        velocities[index + 1] = state["v"]
        rotations[index + 1] = state["R"]
        refs[index + 1] = cubic_reference(times[index + 1])[0]
        speeds[index + 1] = state["motor_speeds"]
        max_tilt = max(max_tilt, math.acos(float(np.clip(state["R"][2, 2], -1.0, 1.0))))
    position_error = positions - refs
    return {
        "time_s": times,
        "position_m": positions,
        "velocity_mps": velocities,
        "reference_position_m": refs,
        "rotation": rotations,
        "motor_speeds_radps": speeds,
        "position_rmse_m": float(np.sqrt(np.mean(np.sum(position_error**2, axis=1)))),
        "final_position_error_m": float(np.linalg.norm(position_error[-1])),
        "max_position_error_m": float(np.max(np.linalg.norm(position_error, axis=1))),
        "max_tilt_rad": max_tilt,
        "min_altitude_m": float(np.min(positions[:, 2])),
        "max_altitude_m": float(np.max(positions[:, 2])),
        "saturated_control_steps": saturated_steps,
    }


def attitude_error(a: np.ndarray, b: np.ndarray) -> float:
    relative = np.swapaxes(a, -1, -2) @ b
    cosine = np.clip((np.trace(relative, axis1=-2, axis2=-1) - 1.0) / 2.0, -1.0, 1.0)
    return float(np.sqrt(np.mean(np.arccos(cosine) ** 2)))


def make_campaign_figure(trajectory_path: Path, figures: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    tracks: dict[str, dict[float, dict[str, list[float]]]] = {}
    with trajectory_path.open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            case = row["wind_case"]
            dt = float(row["dt_s"])
            track = tracks.setdefault(case, {}).setdefault(dt, {"x": [], "y": []})
            track["x"].append(float(row["x_m"]))
            track["y"].append(float(row["y_m"]))
    fig, axes = plt.subplots(4, 4, figsize=(16, 15), sharex=True, sharey=True)
    axes = list(axes.flat)
    for ax, (wind_name, wind) in zip(axes, WIND_CASES.items()):
        for dt in DT_VALUES_S:
            trace = tracks[wind_name][dt]
            ax.plot(trace["x"], trace["y"], label=f"dt={dt * 1000:g} ms")
        ax.plot([INITIAL[0], WAYPOINT[0]], [INITIAL[1], WAYPOINT[1]],
                "k--", label="reference")
        ax.set_title(f"{wind_name}: ENU wind {wind.tolist()} m/s")
        ax.set_xlabel("East (m)")
        ax.set_ylabel("North (m)")
        ax.grid(True, alpha=0.25)
        ax.set_aspect("equal", adjustable="box")
    for ax in axes[len(WIND_CASES):]:
        ax.set_visible(False)
    axes[0].legend(fontsize=8)
    fig.suptitle("6-DoF quadrotor waypoint tracking across a uniform-wind envelope")
    fig.tight_layout()
    fig.savefig(figures / "wind_waypoint_timestep_convergence.png", dpi=180)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-root", type=Path, required=True,
                        help="Root containing the preserved aerospace source directory")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--postprocess-existing", action="store_true",
                        help="Finish figures and provenance for saved trajectory data without rerunning")
    args = parser.parse_args()
    source_root = args.source_root.resolve()
    sys.path.insert(0, str(source_root))
    from aerospace.multirotor.quadrotor_6dof import QuadrotorVehicle

    output = args.output.resolve()
    data = output / "data"
    figures = output / "figures"
    if args.postprocess_existing:
        if not output.is_dir() or (output / "manifest.json").exists() or (output / "SHA256SUMS").exists():
            raise FileExistsError("Post-processing requires an incomplete output without a manifest/checksum")
        trajectory_path = data / "waypoint_trajectories.csv"
        mission_path = data / "mission_metrics.json"
        convergence_path = data / "timestep_convergence.json"
        if not all(path.is_file() for path in (trajectory_path, mission_path, convergence_path)):
            raise FileNotFoundError("Saved trajectory and metric data are incomplete")
        figures.mkdir(parents=True, exist_ok=True)
        make_campaign_figure(trajectory_path, figures)
        parameters = source_root / "robotics/aeronet_ros2_ws/src/aeronet_flight_control/config/quadrotor_x500.json"
        model_path = source_root / "aerospace/multirotor/quadrotor_6dof.py"
        summary = {
            "experiment_id": "quadrotor_uniform_wind_waypoint_timestep_convergence",
            "run_id": output.name,
            "evidence_level": "numerically_simulated",
            "recovered_after_postprocessing_failure": True,
            "simulation_data_complete": True,
            "wall_duration_s": None,
            "model_scope": "Python 6-DoF quadrotor, geometric feedback, motor lag and air-relative aerodynamic drag",
            "environment_scope": "uniform prescribed ENU wind; no campus geometry, turbulence, sensor noise or measured weather",
            "mission": {
                "initial_position_enu_m": INITIAL.tolist(),
                "waypoint_enu_m": WAYPOINT.tolist(),
                "trajectory": "one-second cubic smoothstep, then two-second hold",
                "duration_s": DURATION_S,
            },
            "wind_cases_enu_mps": {key: value.tolist() for key, value in WIND_CASES.items()},
            "time_steps_s": list(DT_VALUES_S),
            "aggregate_simulated_duration_s": DURATION_S * len(WIND_CASES) * len(DT_VALUES_S),
            "run_count": len(WIND_CASES) * len(DT_VALUES_S),
            "fine_reference_dt_s": min(DT_VALUES_S),
            "airframe_parameter_manifest_sha256": sha256(parameters),
            "quadrotor_model_sha256": sha256(model_path),
            "campaign_script_sha256": sha256(Path(__file__).resolve()),
            "python_version": platform.python_version(),
            "numpy_version": np.__version__,
            "limitations": [
                "The fine-step trajectory is a numerical reference, not independent physical truth.",
                "Wind is uniform and prescribed; it is not an RMIT campus weather model.",
                "No fabricated aircraft, measured motor data or theorem validation is represented.",
            ],
        }
        (output / "manifest.json").write_text(
            json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        sums = [
            f"{sha256(path)}  {path.relative_to(output)}"
            for path in sorted(path for path in output.rglob("*") if path.is_file() and path.name != "SHA256SUMS")
        ]
        (output / "SHA256SUMS").write_text("\n".join(sums) + "\n", encoding="utf-8")
        print(json.dumps({
            "manifest": summary,
            "mission_metrics": json.loads(mission_path.read_text()),
            "timestep_convergence": json.loads(convergence_path.read_text()),
        }, indent=2, sort_keys=True))
        return

    output.mkdir(parents=True, exist_ok=False)
    data.mkdir()
    figures.mkdir()
    started = time.monotonic()
    vehicle = QuadrotorVehicle()
    results: dict[tuple[str, float], dict] = {}
    summary_rows = []
    trajectories_path = data / "waypoint_trajectories.csv"
    with trajectories_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow([
            "wind_case", "dt_s", "t_s", "x_m", "y_m", "z_m",
            "vx_mps", "vy_mps", "vz_mps", "ref_x_m", "ref_y_m", "ref_z_m",
            "rotor0_radps", "rotor1_radps", "rotor2_radps", "rotor3_radps",
        ])
        for wind_name, wind in WIND_CASES.items():
            for dt in DT_VALUES_S:
                trace = simulate_case(vehicle, wind, dt)
                results[(wind_name, dt)] = trace
                for i, t in enumerate(trace["time_s"]):
                    writer.writerow([
                        wind_name, dt, t, *trace["position_m"][i],
                        *trace["velocity_mps"][i], *trace["reference_position_m"][i],
                        *trace["motor_speeds_radps"][i],
                    ])
                summary_rows.append({
                    "wind_case": wind_name,
                    "wind_enu_mps": wind.tolist(),
                    "dt_s": dt,
                    "simulated_duration_s": DURATION_S,
                    "sample_count": len(trace["time_s"]),
                    "position_rmse_m": trace["position_rmse_m"],
                    "final_position_error_m": trace["final_position_error_m"],
                    "max_position_error_m": trace["max_position_error_m"],
                    "max_tilt_rad": trace["max_tilt_rad"],
                    "altitude_range_m": [trace["min_altitude_m"], trace["max_altitude_m"]],
                    "saturated_control_steps": trace["saturated_control_steps"],
                })

    fine_dt = min(DT_VALUES_S)
    convergence_rows = []
    for wind_name in WIND_CASES:
        fine = results[(wind_name, fine_dt)]
        for dt in DT_VALUES_S:
            coarse = results[(wind_name, dt)]
            stride = round(dt / fine_dt)
            ref_positions = fine["position_m"][::stride]
            ref_velocities = fine["velocity_mps"][::stride]
            ref_rotations = fine["rotation"][::stride]
            position_difference = coarse["position_m"] - ref_positions
            velocity_difference = coarse["velocity_mps"] - ref_velocities
            convergence_rows.append({
                "wind_case": wind_name,
                "dt_s": dt,
                "reference_dt_s": fine_dt,
                "position_rmse_vs_fine_m": float(np.sqrt(np.mean(np.sum(position_difference**2, axis=1)))),
                "position_max_abs_norm_vs_fine_m": float(np.max(np.linalg.norm(position_difference, axis=1))),
                "velocity_rmse_vs_fine_mps": float(np.sqrt(np.mean(np.sum(velocity_difference**2, axis=1)))),
                "attitude_rmse_vs_fine_rad": attitude_error(coarse["rotation"], ref_rotations),
            })
    (data / "mission_metrics.json").write_text(
        json.dumps(summary_rows, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (data / "timestep_convergence.json").write_text(
        json.dumps(convergence_rows, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    make_campaign_figure(trajectories_path, figures)

    parameters = source_root / "robotics/aeronet_ros2_ws/src/aeronet_flight_control/config/quadrotor_x500.json"
    model_path = source_root / "aerospace/multirotor/quadrotor_6dof.py"
    summary = {
        "experiment_id": "quadrotor_uniform_wind_waypoint_timestep_convergence",
        "run_id": output.name,
        "evidence_level": "numerically_simulated",
        "model_scope": "Python 6-DoF quadrotor, geometric feedback, motor lag and air-relative aerodynamic drag",
        "environment_scope": "uniform prescribed ENU wind; no campus geometry, turbulence, sensor noise or measured weather",
        "mission": {
            "initial_position_enu_m": INITIAL.tolist(),
            "waypoint_enu_m": WAYPOINT.tolist(),
            "trajectory": "one-second cubic smoothstep, then two-second hold",
            "duration_s": DURATION_S,
        },
        "wind_cases_enu_mps": {key: value.tolist() for key, value in WIND_CASES.items()},
        "time_steps_s": list(DT_VALUES_S),
        "aggregate_simulated_duration_s": DURATION_S * len(WIND_CASES) * len(DT_VALUES_S),
        "run_count": len(WIND_CASES) * len(DT_VALUES_S),
        "fine_reference_dt_s": fine_dt,
        "airframe_parameter_manifest_sha256": sha256(parameters),
        "quadrotor_model_sha256": sha256(model_path),
        "python_version": platform.python_version(),
        "numpy_version": np.__version__,
        "wall_duration_s": time.monotonic() - started,
        "limitations": [
            "The fine-step trajectory is a numerical reference, not independent physical truth.",
            "Wind is uniform and prescribed; it is not an RMIT campus weather model.",
            "No fabricated aircraft, measured motor data or theorem validation is represented.",
        ],
    }
    (output / "manifest.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    sums = []
    for path in sorted(item for item in output.rglob("*") if item.is_file() and item.name != "SHA256SUMS"):
        sums.append(f"{sha256(path)}  {path.relative_to(output)}")
    (output / "SHA256SUMS").write_text("\n".join(sums) + "\n", encoding="utf-8")
    print(json.dumps({"manifest": summary, "mission_metrics": summary_rows,
                      "timestep_convergence": convergence_rows}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
