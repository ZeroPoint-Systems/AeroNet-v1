#!/usr/bin/env python3
"""Generate figures from the native multirotor allocation sweep CSV."""

import argparse
import csv
from pathlib import Path

import matplotlib.pyplot as plt


def load_rows(path):
    with path.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    if not rows:
        raise ValueError("allocation CSV contains no data rows")
    for row in rows:
        for key in ("desired_thrust_N", "achieved_thrust_N", "residual_norm",
                    "desired_roll_Nm", "desired_yaw_Nm"):
            row[key] = float(row[key])
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input_csv", type=Path)
    parser.add_argument("output_directory", type=Path)
    args = parser.parse_args()
    args.output_directory.mkdir(parents=True, exist_ok=True)
    rows = load_rows(args.input_csv)
    colours = {"quad": "#245b8f", "hex": "#d06432"}

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.2), constrained_layout=True)
    for vehicle in ("quad", "hex"):
        selected = [r for r in rows if r["vehicle"] == vehicle]
        axes[0].scatter([r["desired_thrust_N"] for r in selected],
                        [r["achieved_thrust_N"] for r in selected],
                        s=22, alpha=.8, label=vehicle, color=colours[vehicle])
        axes[1].scatter([r["desired_roll_Nm"] for r in selected],
                        [r["residual_norm"] for r in selected],
                        s=22, alpha=.8, label=vehicle, color=colours[vehicle])
    axes[0].plot([0, 16], [0, 16], color="black", linewidth=1, linestyle="--")
    axes[0].set(xlabel="Requested total thrust (N)", ylabel="Allocated total thrust (N)",
                title="Thrust tracking")
    axes[1].set(xlabel="Requested roll moment (N m)", ylabel="Wrench residual norm",
                title="Allocation residual")
    for axis in axes:
        axis.grid(True, alpha=.25)
        axis.legend(frameon=False)
    fig.suptitle("Bounded rotor allocation; synthetic quadrotor and hexacopter parameters")
    fig.savefig(args.output_directory / "allocation_tracking.png", dpi=220)
    fig.savefig(args.output_directory / "allocation_tracking.svg")
    plt.close(fig)

    fig, axis = plt.subplots(figsize=(6.6, 4.2), constrained_layout=True)
    groups = [[r["residual_norm"] for r in rows if r["vehicle"] == vehicle]
              for vehicle in ("quad", "hex")]
    axis.boxplot(groups, labels=["Quadrotor", "Hexacopter"], showmeans=True)
    axis.set(ylabel="Wrench residual norm", title="Residual distribution across 27 commands")
    axis.grid(True, axis="y", alpha=.25)
    fig.savefig(args.output_directory / "allocation_residual_distribution.png", dpi=220)
    fig.savefig(args.output_directory / "allocation_residual_distribution.svg")
    plt.close(fig)

    for vector_file in args.output_directory.glob("*.svg"):
        lines = vector_file.read_text(encoding="utf-8").splitlines()
        vector_file.write_text("\n".join(line.rstrip() for line in lines) + "\n",
                               encoding="utf-8")


if __name__ == "__main__":
    main()
