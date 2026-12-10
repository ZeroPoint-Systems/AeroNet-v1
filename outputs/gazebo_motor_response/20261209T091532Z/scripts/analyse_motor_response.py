"""Compare Gazebo motor commands and slowed joint speeds with the Python filter."""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


TAU_UP_S = 0.02
TAU_DOWN_S = 0.02


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def rms(values: list[float]) -> float:
    return math.sqrt(sum(value * value for value in values) / len(values)) if values else math.nan


def predict(times: list[float], events: list[tuple[float, float]]) -> list[float]:
    """Replay the Python exact-ZOH speed update at observed sample times."""
    if not times:
        return []
    events = sorted(events)
    value = 0.0
    target = 0.0
    event_index = 0
    current_time = times[0]
    while event_index < len(events) and events[event_index][0] <= current_time:
        target = events[event_index][1]
        event_index += 1
    result = [value]
    for sample_time in times[1:]:
        cursor = current_time
        while event_index < len(events) and events[event_index][0] <= sample_time:
            event_time, next_target = events[event_index]
            dt = max(0.0, event_time - cursor)
            tau = TAU_UP_S if next_target >= value else TAU_DOWN_S
            decay = math.exp(-dt / tau)
            value = decay * value + (1.0 - decay) * target
            cursor = max(cursor, event_time)
            target = next_target
            event_index += 1
        dt = max(0.0, sample_time - cursor)
        tau = TAU_UP_S if target >= value else TAU_DOWN_S
        decay = math.exp(-dt / tau)
        value = decay * value + (1.0 - decay) * target
        result.append(value)
        current_time = sample_time
    return result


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


def analyse_step(run: Path, output: Path) -> dict:
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    slowdown = float(manifest["rotor_velocity_slowdown_sim"])
    joint_rows = read_csv(run / "data" / "motor_joint_states.csv")
    command_rows = read_csv(run / "data" / "motor_commands.csv")
    usable = [row for row in joint_rows if row.get("t_joint_state_sim_s")]
    times = [float(row["t_joint_state_sim_s"]) for row in usable]
    metrics: dict[str, dict] = {}
    aligned: list[list[float]] = []
    for rotor in range(4):
        command_key = "command_all_rotors_radps"
        measured_key = f"joint_{rotor}_magnitude_radps"
        commands = [float(row[command_key]) for row in usable]
        raw = [float(row[measured_key]) for row in usable]
        measured = [value * slowdown for value in raw]
        events = event_stream(command_rows, "t_command_sim_s", command_key)
        model = predict(times, events)
        metrics[str(rotor)] = {
            "samples": len(times),
            "raw_joint_vs_command_rmse_radps": rms([a - b for a, b in zip(raw, commands)]),
            "slowdown_corrected_joint_vs_command_rmse_radps": rms([a - b for a, b in zip(measured, commands)]),
            "python_model_vs_slowdown_corrected_joint_rmse_radps": rms([a - b for a, b in zip(model, measured)]),
            "python_model_vs_slowdown_corrected_joint_max_abs_error_radps": max(
                (abs(a - b) for a, b in zip(model, measured)), default=math.nan
            ),
        }
        if rotor == 0:
            aligned = [[t, c, r, m, p] for t, c, r, m, p in zip(times, commands, raw, measured, model)]
    output.mkdir(parents=True, exist_ok=False)
    with (output / "controlled_step_comparison.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow([
            "t_sim_s", "command_radps", "raw_joint_magnitude_radps",
            "slowdown_corrected_joint_speed_radps", "python_model_radps",
        ])
        writer.writerows(aligned)
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.step(times, [row[1] for row in aligned], where="post", color="0.35", label="Command")
    ax.plot(times, [row[3] for row in aligned], color="#1676b8", label="Gazebo joint × slowdown")
    ax.plot(times, [row[4] for row in aligned], "--", color="#dc6b19", label="Python exact-ZOH model")
    ax.set(xlabel="Simulation time (s)", ylabel="Rotor speed (rad/s)",
           title="Gazebo controlled four-rotor motor step")
    ax.grid(True, alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output / "controlled_step_response.png", dpi=180)
    plt.close(fig)
    result = {
        "evidence_level": "simulated",
        "comparison": "Gazebo joint-state motor step replayed through the Python exact-ZOH motor-speed equation",
        "rotor_velocity_slowdown_sim": slowdown,
        "tau_up_s": TAU_UP_S,
        "tau_down_s": TAU_DOWN_S,
        "command_profile": [list(event) for event in event_stream(command_rows, "t_command_sim_s", command_key)],
        "rotors": metrics,
    }
    (output / "controlled_step_metrics.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result


def analyse_sitl(run: Path, slowdown: float) -> dict:
    rows = read_csv(run / "data" / "motor_joint_states.csv")
    rows = [row for row in rows if row.get("t_joint_state_sim_s") and row.get("t_motor_command_sim_s")]
    times = [float(row["t_joint_state_sim_s"]) for row in rows]
    result = {}
    for rotor in range(4):
        command_key = f"command_m{rotor}_radps"
        command_events = event_stream(rows, "t_motor_command_sim_s", command_key)
        command = [float(row[command_key]) for row in rows]
        raw = [float(row[f"joint_m{rotor}_magnitude_radps"]) for row in rows]
        measured = [value * slowdown for value in raw]
        model = predict(times, command_events)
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
    args = parser.parse_args()
    metrics = analyse_step(args.step_run, args.output)
    if args.sitl_run:
        metrics["closed_loop_sitl"] = analyse_sitl(
            args.sitl_run, float(metrics["rotor_velocity_slowdown_sim"])
        )
        (args.output / "closed_loop_sitl_metrics.json").write_text(
            json.dumps(metrics["closed_loop_sitl"], indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    print(json.dumps(metrics, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
