"""Compare Gazebo motor commands and slowed joint speeds with the Python filter."""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def load_python_actuator(source_root: Path):
    source_root = source_root.resolve()
    if str(source_root) not in sys.path:
        sys.path.insert(0, str(source_root))
    from aerospace.actuators.motor_dynamics import QuadrotorActuators
    return QuadrotorActuators()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def rms(values: list[float]) -> float:
    return math.sqrt(sum(value * value for value in values) / len(values)) if values else math.nan


def predict(times: list[float], events_by_rotor: list[list[tuple[float, float]]],
            actuator, time_offset_s: float = 0.0) -> np.ndarray:
    """Replay the source Python actuator model at observed sample times."""
    if not times:
        return np.empty((0, 4), dtype=float)
    events = sorted(
        (time + time_offset_s, rotor, target)
        for rotor, rotor_events in enumerate(events_by_rotor)
        for time, target in rotor_events
    )
    speed = np.zeros(4, dtype=float)
    target_speed = np.zeros(4, dtype=float)
    event_index = 0
    current_time = times[0]
    while event_index < len(events) and events[event_index][0] <= current_time:
        _, rotor, target = events[event_index]
        target_speed[rotor] = target
        event_index += 1
    result = [speed.copy()]
    for sample_time in times[1:]:
        cursor = current_time
        while event_index < len(events) and events[event_index][0] <= sample_time:
            event_time, rotor, next_target = events[event_index]
            dt = max(0.0, event_time - cursor)
            if dt > 0.0:
                thrust = actuator.thrust_from_motor_speeds(target_speed)
                speed = actuator.step_motor_speeds(speed, thrust, dt)
            cursor = max(cursor, event_time)
            target_speed[rotor] = next_target
            event_index += 1
        dt = max(0.0, sample_time - cursor)
        if dt > 0.0:
            thrust = actuator.thrust_from_motor_speeds(target_speed)
            speed = actuator.step_motor_speeds(speed, thrust, dt)
        result.append(speed.copy())
        current_time = sample_time
    return np.asarray(result)


def event_stream(rows: list[dict[str, str]], time_key: str,
                 value_key: str) -> list[tuple[float, float]]:
    events: list[tuple[float, float]] = []
    seen: set[tuple[float, float]] = set()
    for row in rows:
        try:
            event = (float(row[time_key]), float(row[value_key]))
        except (ValueError, KeyError):
            continue
        if not all(math.isfinite(value) for value in event):
            continue
        if not events or event[1] != events[-1][1]:
            if event not in seen:
                events.append(event)
                seen.add(event)
    return events


def analyse_step(run: Path, output: Path, actuator) -> dict:
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    slowdown = float(manifest["rotor_velocity_slowdown_sim"])
    joint_rows = read_csv(run / "data" / "motor_joint_states.csv")
    command_rows = read_csv(run / "data" / "motor_commands.csv")
    usable = [row for row in joint_rows if row.get("t_joint_state_sim_s")]
    times = [float(row["t_joint_state_sim_s"]) for row in usable]
    events_by_rotor = [
        event_stream(command_rows, "t_command_sim_s", f"command_m{rotor}_radps")
        for rotor in range(4)
    ]
    zero_offset_model = predict(times, events_by_rotor, actuator)
    metrics: dict[str, dict] = {}
    aligned_by_rotor: list[list[list[float]]] = []
    for rotor in range(4):
        command_key = f"command_m{rotor}_radps"
        measured_key = f"joint_{rotor}_magnitude_radps"
        commands = [float(row[command_key]) for row in usable]
        raw = [float(row[measured_key]) for row in usable]
        measured = [value * slowdown for value in raw]
        model = zero_offset_model[:, rotor].tolist()
        offset_candidates = [index / 1000.0 for index in range(21)]
        best_offset = min(
            offset_candidates,
            key=lambda offset: rms([
                a - b for a, b in zip(
                    measured, predict(times, events_by_rotor, actuator, offset)[:, rotor]
                )
            ]),
        )
        offset_model = predict(times, events_by_rotor, actuator, best_offset)[:, rotor].tolist()
        metrics[str(rotor)] = {
            "samples": len(times),
            "raw_joint_vs_command_rmse_radps": rms([a - b for a, b in zip(raw, commands)]),
            "slowdown_corrected_joint_vs_command_rmse_radps": rms([a - b for a, b in zip(measured, commands)]),
            "python_model_vs_slowdown_corrected_joint_rmse_radps": rms([a - b for a, b in zip(model, measured)]),
            "python_model_vs_slowdown_corrected_joint_max_abs_error_radps": max(
                (abs(a - b) for a, b in zip(model, measured)), default=math.nan
            ),
            "diagnostic_best_fixed_time_offset_s": best_offset,
            "python_model_vs_joint_rmse_after_diagnostic_offset_radps": rms([
                a - b for a, b in zip(measured, offset_model)
            ]),
        }
        aligned_by_rotor.append([
            [t, c, r, m, p, q] for t, c, r, m, p, q in zip(
                times, commands, raw, measured, model, offset_model
            )
        ])
    output.mkdir(parents=True, exist_ok=False)
    with (output / "controlled_step_comparison.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow([
            "rotor_index", "t_sim_s", "command_radps", "raw_joint_magnitude_radps",
            "slowdown_corrected_joint_speed_radps", "python_model_zero_offset_radps",
            "python_model_diagnostic_offset_radps",
        ])
        for rotor, rotor_rows in enumerate(aligned_by_rotor):
            writer.writerows([[rotor, *row] for row in rotor_rows])
    fig, axes = plt.subplots(4, 1, figsize=(10, 11), sharex=True)
    for rotor, (ax, rotor_rows) in enumerate(zip(axes, aligned_by_rotor)):
        rotor_times = [row[0] for row in rotor_rows]
        ax.step(rotor_times, [row[1] for row in rotor_rows], where="post",
                color="0.35", label="Command")
        ax.plot(rotor_times, [row[3] for row in rotor_rows], color="#1676b8",
                label="Gazebo joint × slowdown")
        ax.plot(rotor_times, [row[4] for row in rotor_rows], ":", color="#888888",
                label="Python model, zero offset")
        ax.plot(rotor_times, [row[5] for row in rotor_rows], "--", color="#dc6b19",
                label="Python model, diagnostic offset")
        ax.set_ylabel(f"Rotor {rotor}\nrad/s")
        ax.grid(True, alpha=0.25)
    axes[0].legend(ncol=2, fontsize=9)
    axes[-1].set_xlabel("Simulation time (s)")
    fig.suptitle("Gazebo controlled four-rotor motor steps")
    fig.tight_layout()
    fig.savefig(output / "controlled_step_response.png", dpi=180)
    plt.close(fig)
    profile_rows = read_csv(run / "data" / "motor_commands.csv")
    result = {
        "evidence_level": "simulated",
        "comparison": "Gazebo joint-state motor step replayed through aerospace.actuators.motor_dynamics.QuadrotorActuators",
        "time_offset_method": "Diagnostic grid search from 0 to 20 ms in 1 ms increments; fitted on the same trace and not an independent latency measurement",
        "rotor_velocity_slowdown_sim": slowdown,
        "tau_up_s": actuator.tau_motor,
        "tau_down_s": actuator.tau_motor_down,
        "command_profile_by_rotor": {
            str(rotor): [list(event) for event in event_stream(
                profile_rows, "t_command_sim_s", f"command_m{rotor}_radps"
            )]
            for rotor in range(4)
        },
        "rotors": metrics,
    }
    (output / "controlled_step_metrics.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result


def analyse_sitl(run: Path, slowdown: float, actuator) -> dict:
    rows = read_csv(run / "data" / "motor_joint_states.csv")
    rows = [row for row in rows if row.get("t_joint_state_sim_s") and row.get("t_motor_command_sim_s")]
    times = [float(row["t_joint_state_sim_s"]) for row in rows]
    events_by_rotor = [
        event_stream(rows, "t_motor_command_sim_s", f"command_m{rotor}_radps")
        for rotor in range(4)
    ]
    model_trace = predict(times, events_by_rotor, actuator)
    result = {}
    for rotor in range(4):
        command_key = f"command_m{rotor}_radps"
        command = [float(row[command_key]) for row in rows]
        raw = [float(row[f"joint_m{rotor}_magnitude_radps"]) for row in rows]
        measured = [value * slowdown for value in raw]
        model = model_trace[:, rotor].tolist()
        result[str(rotor)] = {
            "samples": len(rows),
            "raw_joint_vs_command_rmse_radps": rms([a - b for a, b in zip(raw, command)]),
            "slowdown_corrected_joint_vs_command_rmse_radps": rms([a - b for a, b in zip(measured, command)]),
            "python_model_vs_slowdown_corrected_joint_rmse_radps": rms([a - b for a, b in zip(model, measured)]),
        }
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--step-run", type=Path, required=True)
    parser.add_argument("--sitl-run", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--source-root", type=Path)
    args = parser.parse_args()
    source_root = args.source_root or (args.step_run.parent / "source_snapshot")
    actuator = load_python_actuator(source_root)
    metrics = analyse_step(args.step_run, args.output, actuator)
    if args.sitl_run:
        metrics["closed_loop_sitl"] = analyse_sitl(
            args.sitl_run, float(metrics["rotor_velocity_slowdown_sim"]), actuator
        )
        (args.output / "closed_loop_sitl_metrics.json").write_text(
            json.dumps(metrics["closed_loop_sitl"], indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    print(json.dumps(metrics, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
