"""Run a controlled four-rotor Gazebo motor step and retain joint telemetry."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import signal
import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import rclpy
from actuator_msgs.msg import Actuators
from rclpy.node import Node
from rclpy.parameter import Parameter
from sensor_msgs.msg import JointState


PROFILES = (
    ((0.10, 0.0), (0.20, 350.0), (0.40, 450.0), (0.60, 250.0), (0.80, 0.0)),
    ((0.10, 0.0), (0.20, 300.0), (0.40, 500.0), (0.60, 100.0), (0.80, 0.0)),
    ((0.10, 0.0), (0.20, 250.0), (0.40, 400.0), (0.60, 300.0), (0.80, 0.0)),
    ((0.10, 0.0), (0.20, 400.0), (0.40, 200.0), (0.60, 450.0), (0.80, 0.0)),
)
DURATION_S = 1.0


class MotorStepLogger(Node):
    def __init__(self) -> None:
        super().__init__(
            "aeronet_motor_step_experiment",
            parameter_overrides=[Parameter("use_sim_time", Parameter.Type.BOOL, True)],
        )
        self.publisher = self.create_publisher(Actuators, "/aeronet/command/motor_speed", 10)
        self.create_subscription(JointState, "/aeronet/joint_states", self.on_joint_state, 100)
        self.origin_ns: int | None = None
        self.last_command_ns: int | None = None
        self.last_command = [0.0] * 4
        self.joint_rows: list[tuple[float, ...]] = []
        self.command_rows: list[tuple[float, ...]] = []
        self.finished = False
        self.create_timer(0.005, self.tick)

    def sim_time_ns(self) -> int:
        return self.get_clock().now().nanoseconds

    def tick(self) -> None:
        now_ns = self.sim_time_ns()
        if now_ns <= 0:
            return
        if self.origin_ns is None:
            self.origin_ns = now_ns
        elapsed = (now_ns - self.origin_ns) * 1e-9
        values = []
        for profile in PROFILES:
            value = 0.0
            for event_time, event_value in profile:
                if elapsed >= event_time:
                    value = event_value
            values.append(value)
        msg = Actuators()
        msg.velocity = values
        self.publisher.publish(msg)
        self.last_command = values
        self.last_command_ns = now_ns
        self.command_rows.append((elapsed, *values))
        if elapsed >= DURATION_S:
            self.finished = True

    def on_joint_state(self, msg: JointState) -> None:
        now_ns = msg.header.stamp.sec * 1_000_000_000 + msg.header.stamp.nanosec
        if now_ns <= 0:
            return
        indices = {name: i for i, name in enumerate(msg.name)}
        names = tuple(f"rotor_{i}_joint" for i in range(4))
        if any(name not in indices or indices[name] >= len(msg.velocity) for name in names):
            return
        if self.origin_ns is None:
            self.origin_ns = now_ns
        t_joint = (now_ns - self.origin_ns) * 1e-9
        signed = tuple(float(msg.velocity[indices[name]]) for name in names)
        if self.last_command_ns is None:
            command_t = float("nan")
        else:
            command_t = (self.last_command_ns - self.origin_ns) * 1e-9
        magnitudes = (signed[0], signed[1], -signed[2], -signed[3])
        self.joint_rows.append((t_joint, command_t, *self.last_command, *signed, *magnitudes))


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_rotor_slowdown(world: Path) -> float:
    root = ET.parse(world).getroot()
    values = [float(node.text) for node in root.iter("rotorVelocitySlowdownSim") if node.text]
    if not values or any(value != values[0] for value in values):
        raise ValueError("World must define one consistent rotorVelocitySlowdownSim value")
    if not math.isfinite(values[0]) or values[0] <= 0.0:
        raise ValueError("rotorVelocitySlowdownSim must be finite and positive")
    return values[0]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--world", type=Path, required=True)
    parser.add_argument("--bridge-config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    world = args.world.resolve()
    bridge_config = args.bridge_config.resolve()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError(output)
    if not world.is_file() or not bridge_config.is_file():
        raise FileNotFoundError("World and bridge configuration must exist")
    slowdown = read_rotor_slowdown(world)
    output.mkdir(parents=True)
    logs = output / "logs"
    data = output / "data"
    logs.mkdir()
    data.mkdir()

    ros_gz_prefix = Path(subprocess.check_output(
        ["ros2", "pkg", "prefix", "ros_gz_bridge"], text=True
    ).strip())
    bridge = ros_gz_prefix / "lib" / "ros_gz_bridge" / "parameter_bridge"
    processes: list[subprocess.Popen] = []
    handles = []

    def launch(label: str, command: list[str]) -> subprocess.Popen:
        handle = (logs / f"{label}.log").open("w", encoding="utf-8")
        handles.append(handle)
        process = subprocess.Popen(
            command, stdout=handle, stderr=subprocess.STDOUT, start_new_session=True
        )
        processes.append(process)
        return process

    started = time.monotonic()
    gz = launch("gazebo", ["gz", "sim", "-s", "-r", str(world)])
    bridge_proc = launch("bridge", [
        str(bridge), "--ros-args", "-p", f"config_file:={bridge_config}"
    ])
    rclpy.init()
    node = MotorStepLogger()
    try:
        deadline = time.monotonic() + 30.0
        while not node.finished and time.monotonic() < deadline:
            if gz.poll() is not None or bridge_proc.poll() is not None:
                raise RuntimeError("Gazebo or bridge exited during the motor step")
            rclpy.spin_once(node, timeout_sec=0.01)
        if not node.finished:
            raise TimeoutError("Motor-step simulation did not reach 1.0 simulated seconds")
        # Allow the final zero-speed command to propagate through the motor filter.
        settle_deadline = time.monotonic() + 2.0
        while node.joint_rows and node.joint_rows[-1][0] < DURATION_S + 0.08 and time.monotonic() < settle_deadline:
            rclpy.spin_once(node, timeout_sec=0.01)
        if len(node.joint_rows) < 100:
            raise RuntimeError(f"Insufficient joint telemetry: {len(node.joint_rows)} samples")
    finally:
        node.destroy_node()
        rclpy.shutdown()
        for process in reversed(processes):
            if process.poll() is None:
                try:
                    os.killpg(process.pid, signal.SIGINT)
                except ProcessLookupError:
                    pass
        for process in processes:
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait(timeout=3)
        for handle in handles:
            handle.close()

    command_path = data / "motor_commands.csv"
    with command_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["t_command_sim_s", "command_m0_radps", "command_m1_radps",
                         "command_m2_radps", "command_m3_radps"])
        writer.writerows(node.command_rows)
    joints_path = data / "motor_joint_states.csv"
    with joints_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow([
            "t_joint_state_sim_s", "t_last_command_sim_s", "command_m0_radps",
            "command_m1_radps", "command_m2_radps", "command_m3_radps",
            "joint_0_signed_radps", "joint_1_signed_radps", "joint_2_signed_radps",
            "joint_3_signed_radps", "joint_0_magnitude_radps", "joint_1_magnitude_radps",
            "joint_2_magnitude_radps", "joint_3_magnitude_radps",
        ])
        writer.writerows(node.joint_rows)
    manifest = {
        "experiment_id": "gazebo_controlled_motor_step",
        "run_id": output.name,
        "evidence_level": "simulated",
        "ros_distribution": os.environ.get("ROS_DISTRO", "unknown"),
        "gazebo_version": subprocess.check_output(["gz", "sim", "--version"], text=True).strip(),
        "world_path": str(world),
        "world_sha256": sha256(world),
        "bridge_config_path": str(bridge_config),
        "bridge_config_sha256": sha256(bridge_config),
        "rotor_velocity_slowdown_sim": slowdown,
        "command_profile_relative_time_speed_radps_by_rotor": [
            [list(event) for event in profile] for profile in PROFILES
        ],
        "duration_sim_s": DURATION_S,
        "joint_sample_count": len(node.joint_rows),
        "command_sample_count": len(node.command_rows),
        "process_exit_codes": {"gazebo": gz.returncode, "bridge": bridge_proc.returncode},
        "wall_duration_s": time.monotonic() - started,
        "runner_path": str(Path(__file__).resolve()),
        "runner_sha256": sha256(Path(__file__).resolve()),
        "outputs": [str(command_path.relative_to(output)), str(joints_path.relative_to(output))],
        "notes": "Joint speeds are simulation-slowed by the SDF factor. Multiply magnitudes by the recorded slowdown factor to compare to motor commands.",
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    checksums = []
    for path in sorted(p for p in output.rglob("*") if p.is_file() and p.name != "SHA256SUMS"):
        checksums.append(f"{sha256(path)}  {path.relative_to(output)}")
    (output / "SHA256SUMS").write_text("\n".join(checksums) + "\n", encoding="utf-8")
    print(f"MOTOR_STEP | joint_samples={len(node.joint_rows)} | commands={len(node.command_rows)} | output={output}")


if __name__ == "__main__":
    main()
