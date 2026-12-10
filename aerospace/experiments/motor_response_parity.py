"""Numerical comparison of AeroNet motor dynamics with Gazebo Sim 8's filter law.

This is a source-equation parity campaign. It does not replace measurement of
Gazebo's simulated joint velocity, which is captured by the SITL logger.
"""

from __future__ import annotations

import csv
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from aerospace.actuators.motor_dynamics import QuadrotorActuators


PROFILE = ((0.0, 500.0), (0.15, 900.0), (0.30, 300.0), (0.45, 0.0))
TIME_STEPS_S = (0.001, 0.0025, 0.005)
DURATION_S = 0.55


def gazebo_filter_step(speed: np.ndarray, target: np.ndarray, dt: float,
                       tau_up: float, tau_down: float) -> np.ndarray:
    """Independent transcription of gz-sim8 FirstOrderFilter::UpdateFilter."""
    tau = np.where(target > speed, tau_up, tau_down)
    decay = np.exp(-dt / tau)
    return decay * speed + (1.0 - decay) * target


def simulate_trace(dt: float) -> dict[str, np.ndarray | float]:
    """Run one four-motor command profile through both response equations."""
    if not np.isfinite(dt) or dt <= 0 or not np.isclose(DURATION_S / dt, round(DURATION_S / dt)):
        raise ValueError("dt must be positive and divide the campaign duration")
    actuator = QuadrotorActuators()
    times = np.arange(round(DURATION_S / dt) + 1, dtype=float) * dt
    commands = np.zeros_like(times)
    starts = np.asarray([event[0] for event in PROFILE])
    levels = np.asarray([event[1] for event in PROFILE])
    commands[:] = levels[np.maximum(0, np.searchsorted(starts, times, side="right") - 1)]
    python_speed = np.zeros(4, dtype=float)
    gazebo_speed = np.zeros(4, dtype=float)
    python_trace = np.zeros((times.size, 4), dtype=float)
    gazebo_trace = np.zeros((times.size, 4), dtype=float)
    for i in range(1, times.size):
        target = np.full(4, commands[i], dtype=float)
        thrust = actuator.thrust_from_motor_speeds(target)
        python_speed = actuator.step_motor_speeds(python_speed, thrust, dt)
        gazebo_speed = gazebo_filter_step(
            gazebo_speed, target, dt, actuator.tau_motor,
            float(actuator.tau_motor_down),
        )
        python_trace[i] = python_speed
        gazebo_trace[i] = gazebo_speed
    error = python_trace - gazebo_trace
    return {
        "dt_s": dt,
        "time_s": times,
        "command_rad_s": commands,
        "python_rad_s": python_trace,
        "gazebo_filter_rad_s": gazebo_trace,
        "max_abs_error_rad_s": float(np.max(np.abs(error))),
        "rmse_rad_s": float(np.sqrt(np.mean(error**2))),
    }


def run_campaign(output_root: Path | None = None) -> Path:
    """Write unique CSV, figure, and manifest outputs for the numerical campaign."""
    root = Path(__file__).resolve().parents[2]
    if output_root is None:
        run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        output_root = root / "outputs" / "motor_characterisation" / run_id
    output_root.mkdir(parents=True, exist_ok=False)
    data_dir = output_root / "data"
    figure_dir = output_root / "figures"
    data_dir.mkdir()
    figure_dir.mkdir()

    started = time.monotonic()
    traces = [simulate_trace(dt) for dt in TIME_STEPS_S]
    csv_path = data_dir / "motor_step_response.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow([
            "dt_s", "t_sim_s", "command_rad_s", "motor_index",
            "python_speed_rad_s", "gazebo_filter_speed_rad_s", "difference_rad_s",
        ])
        for trace in traces:
            for i, t in enumerate(trace["time_s"]):
                for motor in range(4):
                    python_speed = float(trace["python_rad_s"][i, motor])
                    gazebo_speed = float(trace["gazebo_filter_rad_s"][i, motor])
                    writer.writerow([
                        trace["dt_s"], float(t), float(trace["command_rad_s"][i]), motor,
                        python_speed, gazebo_speed, python_speed - gazebo_speed,
                    ])

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(len(traces), 1, figsize=(10, 8), sharex=True)
    for ax, trace in zip(axes, traces):
        ax.step(trace["time_s"], trace["command_rad_s"], where="post",
                color="0.65", linewidth=1.0, label="command")
        ax.plot(trace["time_s"], trace["python_rad_s"][:, 0],
                label="AeroNet Python", linewidth=1.8)
        ax.plot(trace["time_s"], trace["gazebo_filter_rad_s"][:, 0],
                linestyle="--", label="Gazebo Sim 8 filter equation", linewidth=1.4)
        ax.set_ylabel(f"rad/s\nΔt={trace['dt_s'] * 1000:g} ms")
        ax.grid(True, alpha=0.25)
    axes[0].legend(loc="upper right")
    axes[-1].set_xlabel("Simulated time (s)")
    fig.suptitle("Four-rotor command profile: numerical motor-filter parity")
    fig.tight_layout()
    figure_path = figure_dir / "motor_step_response.png"
    fig.savefig(figure_path, dpi=180)
    plt.close(fig)

    actuator = QuadrotorActuators()
    manifest = {
        "experiment_id": "motor_response_source_equation_parity",
        "evidence_level": "numerically_verified",
        "comparison_scope": "Python actuator update versus Gazebo Sim 8 source filter equation; no Gazebo process was run",
        "simulated_duration_per_time_step_s": DURATION_S,
        "time_steps_s": list(TIME_STEPS_S),
        "command_profile_time_speed_rad_s": [list(event) for event in PROFILE],
        "motor_time_constant_up_s": actuator.tau_motor,
        "motor_time_constant_down_s": actuator.tau_motor_down,
        "maximum_motor_speed_rad_s": actuator.f_rotor_max**0.5 / actuator.k_thrust**0.5,
        "responses": [{
            "dt_s": trace["dt_s"],
            "samples": int(len(trace["time_s"])),
            "max_abs_error_rad_s": trace["max_abs_error_rad_s"],
            "rmse_rad_s": trace["rmse_rad_s"],
        } for trace in traces],
        "wall_duration_s": time.monotonic() - started,
        "python_source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "output_files": [str(csv_path.relative_to(output_root)), str(figure_path.relative_to(output_root))],
    }
    (output_root / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    sums = []
    for path in sorted(p for p in output_root.rglob("*") if p.is_file() and p.name != "SHA256SUMS"):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        sums.append(f"{digest}  {path.relative_to(output_root)}")
    (output_root / "SHA256SUMS").write_text("\n".join(sums) + "\n", encoding="utf-8")
    return output_root


if __name__ == "__main__":
    print(run_campaign())
