"""Generate heterogeneous 4-UAV Gazebo Harmonic SDF + bridge YAML and run closed-loop multi-agent flight."""

from __future__ import annotations

import csv
import hashlib
import json
import random
import signal
import subprocess
import time
import os
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import rclpy
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.parameter import Parameter
from sensor_msgs.msg import Image

ROOT_DIR = Path(__file__).resolve().parents[2]
import sys
sys.path.insert(0, str(ROOT_DIR))
from robotics.gazebo.models.detailed_uav_builder import write_detailed_multi_uav_world  # noqa: E402
from robotics.gazebo.telemetry_alignment import synchronized_minimum_separation  # noqa: E402


def generate_multi_uav_sdf(out_sdf: Path) -> None:
    write_detailed_multi_uav_world(out_sdf)


def generate_bridge_yaml(out_yaml: Path) -> None:
    lines = []
    for k in range(4):
        lines.append(f"""- ros_topic_name: "/uav_{k}/odom"
  gz_topic_name: "/uav_{k}/odom"
  ros_type_name: "nav_msgs/msg/Odometry"
  gz_type_name: "gz.msgs.Odometry"
  direction: GZ_TO_ROS

- ros_topic_name: "/uav_{k}/imu"
  gz_topic_name: "/uav_{k}/imu"
  ros_type_name: "sensor_msgs/msg/Imu"
  gz_type_name: "gz.msgs.IMU"
  direction: GZ_TO_ROS

- ros_topic_name: "/uav_{k}/command/motor_speed"
  gz_topic_name: "/uav_{k}/command/motor_speed"
  ros_type_name: "actuator_msgs/msg/Actuators"
  gz_type_name: "gz.msgs.Actuators"
  direction: ROS_TO_GZ
""")
    lines.append("""- ros_topic_name: "/aeronet/arena_cam/image"
  gz_topic_name: "/aeronet/arena_cam/image"
  ros_type_name: "sensor_msgs/msg/Image"
  gz_type_name: "gz.msgs.Image"
  direction: GZ_TO_ROS

- ros_topic_name: "/clock"
  gz_topic_name: "/clock"
  ros_type_name: "rosgraph_msgs/msg/Clock"
  gz_type_name: "gz.msgs.Clock"
  direction: GZ_TO_ROS
""")
    out_yaml.write_text("\n".join(lines), encoding="utf-8")


class MultiUavRelayAndLogger(Node):
    """Decentralised lossy/delayed comm relay + per-agent CSV + Gazebo camera MP4."""

    def __init__(self, mp4_path: Path, snap_path: Path, packet_loss: float = 0.05, comm_range: float = 12.0) -> None:
        super().__init__(
            "aeronet_multi_uav_relay",
            parameter_overrides=[Parameter("use_sim_time", Parameter.Type.BOOL, True)],
        )
        self.rng = random.Random(42)
        self.packet_loss = packet_loss
        self.comm_range = comm_range
        self.latest_odom: dict[int, Odometry] = {}
        self.logs: dict[int, list[tuple]] = {k: [] for k in range(4)}
        self.t0_sim: float | None = None
        self.rx_pubs = {}
        for k in range(4):
            self.create_subscription(Odometry, f"/uav_{k}/odom", lambda msg, idx=k: self._on_odom(idx, msg), 30)
            self.rx_pubs[k] = self.create_publisher(Odometry, f"/uav_{k}/local_rx", 30)

        self.mp4_path = mp4_path
        self.snap_path = snap_path
        self.ffmpeg_proc: subprocess.Popen | None = None
        self.frame_count = 0
        self.snap_saved = False
        self.camera_times_sim: list[float] = []
        self.create_subscription(Image, "/aeronet/arena_cam/image", self._on_image, 10)

    def _on_odom(self, k: int, msg: Odometry) -> None:
        t_sim = msg.header.stamp.sec + 1e-9 * msg.header.stamp.nanosec
        if t_sim <= 0.0:
            return
        if self.t0_sim is None:
            self.t0_sim = t_sim
        self.latest_odom[k] = msg
        p = msg.pose.pose.position
        v = msg.twist.twist.linear
        q = msg.pose.pose.orientation
        self.logs[k].append((t_sim - self.t0_sim, p.x, p.y, p.z, v.x, v.y, v.z, q.x, q.y, q.z, q.w))

        # Relay ONLY within comm_range and subject to packet_loss
        for j, other in self.latest_odom.items():
            if j == k:
                continue
            po = other.pose.pose.position
            d = ((p.x - po.x) ** 2 + (p.y - po.y) ** 2 + (p.z - po.z) ** 2) ** 0.5
            if d <= self.comm_range and self.rng.random() >= self.packet_loss:
                fwd = Odometry()
                fwd.header = other.header
                fwd.header.frame_id = f"uav_{j}"
                fwd.pose = other.pose
                fwd.twist = other.twist
                self.rx_pubs[k].publish(fwd)

    def _on_image(self, msg: Image) -> None:
        if msg.encoding not in ("rgb8", "bgr8") or msg.width == 0:
            return
        arr = np.frombuffer(msg.data, dtype=np.uint8).reshape((msg.height, msg.width, 3))
        if msg.encoding == "bgr8":
            arr = arr[:, :, ::-1]
        if not self.snap_saved and self.frame_count >= 50:
            self.snap_path.parent.mkdir(parents=True, exist_ok=True)
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            plt.imsave(self.snap_path, arr)
            self.snap_saved = True
        if self.ffmpeg_proc is None:
            self.mp4_path.parent.mkdir(parents=True, exist_ok=True)
            self.ffmpeg_proc = subprocess.Popen(
                [
                    "ffmpeg", "-n", "-f", "rawvideo", "-vcodec", "rawvideo",
                    "-s", f"{msg.width}x{msg.height}", "-pix_fmt", "rgb24",
                    "-r", "20", "-i", "-", "-an",
                    "-vcodec", "libx264", "-pix_fmt", "yuv420p", "-preset", "fast", "-crf", "20",
                    str(self.mp4_path),
                ],
                stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
            )
        if self.ffmpeg_proc.stdin is not None:
            self.ffmpeg_proc.stdin.write(arr.tobytes())
            self.camera_times_sim.append(
                msg.header.stamp.sec + 1e-9 * msg.header.stamp.nanosec
            )
            self.frame_count += 1

    def close_video(self) -> None:
        if self.ffmpeg_proc is not None:
            if self.ffmpeg_proc.stdin is not None:
                self.ffmpeg_proc.stdin.flush()
                self.ffmpeg_proc.stdin.close()
            self.ffmpeg_proc.wait(timeout=30)


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    controller_path = os.environ.get("AERONET_CONTROLLER")
    if not controller_path:
        raise FileNotFoundError("Set AERONET_CONTROLLER to the built SE(3) controller executable")
    ctrl_bin = Path(controller_path).expanduser()
    if not ctrl_bin.is_file():
        raise FileNotFoundError(
            f"controller executable not found: {ctrl_bin}; set AERONET_CONTROLLER"
        )
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    out_base = root / "outputs" / "gazebo_multi_uav_4agent" / run_id
    out_base.mkdir(parents=True, exist_ok=False)
    inputs_dir = out_base / "inputs"
    inputs_dir.mkdir()
    sdf_path = inputs_dir / "aeronet_multi_uav_arena.sdf"
    bridge_path = inputs_dir / "ros_gz_multi_bridge.yaml"
    generate_multi_uav_sdf(sdf_path)
    generate_bridge_yaml(bridge_path)

    mp4_path = out_base / "video" / "gazebo_multi_uav.mp4"
    snap_path = out_base / "figures" / "gazebo_multi_uav_snapshot.png"
    data_dir = out_base / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    logs_dir = out_base / "logs"
    logs_dir.mkdir()
    process_logs = []

    def launch(name: str, command: list[str]) -> subprocess.Popen:
        handle = (logs_dir / f"{name}.log").open("w", encoding="utf-8")
        process_logs.append(handle)
        return subprocess.Popen(command, stdout=handle, stderr=subprocess.STDOUT)

    gz_proc = launch("gazebo", ["gz", "sim", "-s", "-r", str(sdf_path)])
    bridge_proc = launch("bridge", [
        "ros2", "run", "ros_gz_bridge", "parameter_bridge", "--ros-args", "-p",
        f"config_file:={bridge_path}",
    ])

    # 4 independent namespaced C++20 SE(3) controllers (wc_att matched to tau_m)
    uav_cfgs = [
        (0, 0.792, 0.0025, 0.0021, 0.0043, 1.5, 2.5, 0.0, 2.5, 13.0),
        (1, 1.270, 0.0055, 0.0050, 0.0090, 1.5, -2.5, 0.0, 2.0, 8.5),
        (2, 0.792, 0.0025, 0.0021, 0.0043, 1.5, 0.0, 2.5, 2.5, 13.0),
        (3, 1.270, 0.0055, 0.0050, 0.0090, 1.5, 0.0, -2.5, 2.0, 8.5),
    ]
    ctrls = []
    for k, mass, ixx, iyy, izz, hz, gx, gy, wc_p, wc_a in uav_cfgs:
        ctrls.append(launch(f"controller_uav_{k}", [
            str(ctrl_bin), "--ros-args",
            "-r", f"__ns:=/uav_{k}",
            "-p", "use_sim_time:=true",
            "-p", "multi_agent_mode:=true",
            "-p", f"mass:={mass}",
            "-p", f"wc_pos:={wc_p}", "-p", f"wc_att:={wc_a}",
            "-p", f"ixx:={ixx}", "-p", f"iyy:={iyy}", "-p", f"izz:={izz}",
            "-p", f"hover_z:={hz}",
            "-p", f"goal_x:={gx}", "-p", f"goal_y:={gy}",
            "-p", "r_safe_eff:=1.50",
            "-p", f"odom_topic:=/uav_{k}/odom",
            "-p", f"imu_topic:=/uav_{k}/imu",
            "-p", f"motor_topic:=/uav_{k}/command/motor_speed",
            "-p", f"wrench_topic:=/uav_{k}/wrench_cmd",
            "-p", f"local_rx_topic:=/uav_{k}/local_rx",
        ]))

    rclpy.init()
    node = MultiUavRelayAndLogger(mp4_path, snap_path)
    try:
        t_end = time.monotonic() + 36.0
        while time.monotonic() < t_end:
            for name, process in [("Gazebo", gz_proc), ("bridge", bridge_proc)]:
                if process.poll() is not None:
                    raise RuntimeError(f"{name} exited with {process.returncode}; inspect {logs_dir}")
            for k, process in enumerate(ctrls):
                if process.poll() is not None:
                    raise RuntimeError(
                        f"controller uav_{k} exited with {process.returncode}; inspect {logs_dir}"
                    )
            rclpy.spin_once(node, timeout_sec=0.02)
            if all(node.logs[k] and node.logs[k][-1][0] >= 12.0 for k in range(4)):
                break
    finally:
        node.close_video()
        for p in [*ctrls, bridge_proc, gz_proc]:
            if p.poll() is None:
                p.send_signal(signal.SIGINT)
        for p in [*ctrls, bridge_proc, gz_proc]:
            try:
                p.wait(timeout=3)
            except subprocess.TimeoutExpired:
                p.kill()
        for handle in process_logs:
            handle.close()
        node.destroy_node()
        rclpy.shutdown()

    for k in range(4):
        with (data_dir / f"uav_{k}.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["t_sim_s", "px_enu_m", "py_enu_m", "pz_enu_m",
                        "vx_enu_mps", "vy_enu_mps", "vz_enu_mps", "qx", "qy", "qz", "qw"])
            w.writerows(node.logs[k])

    camera_times_path = data_dir / "camera_frame_times.csv"
    with camera_times_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["frame_index", "simulation_time_s"])
        w.writerows(enumerate(node.camera_times_sim))

    if any(not node.logs[k] for k in range(4)):
        raise RuntimeError("incomplete campaign: at least one vehicle produced no odometry")
    min_sep, min_sep_time_s, min_sep_pair = synchronized_minimum_separation(
        {f"uav_{k}": node.logs[k] for k in range(4)}
    )

    end_pos = {f"uav_{k}": [round(v, 3) for v in node.logs[k][-1][1:4]] for k in range(4)}
    mp4_info = {}
    if mp4_path.exists():
        probe = subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration,size", "-of", "json", str(mp4_path)],
            text=True,
        )
        mp4_info = json.loads(probe)["format"]
    summary = {
        "run_id": run_id,
        "min_sep_m": round(min_sep, 4),
        "min_sep_time_s": min_sep_time_s,
        "min_sep_pair": min_sep_pair,
        "end_pos": end_pos,
        "cam_frames": node.frame_count,
        "mp4": mp4_info,
    }
    (out_base / "results").mkdir(parents=True, exist_ok=True)
    (out_base / "results" / "results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    manifest = {
        "experiment_id": "gazebo_multi_uav_4agent",
        "run_id": run_id,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "world_path": str(sdf_path.relative_to(out_base)),
        "world_sha256": hashlib.sha256(sdf_path.read_bytes()).hexdigest(),
        "bridge_config_path": str(bridge_path.relative_to(out_base)),
        "bridge_config_sha256": hashlib.sha256(bridge_path.read_bytes()).hexdigest(),
        "controller_path": str(ctrl_bin),
        "vehicle_count": 4,
        "vehicle_type_claim": "four-rotor multirotors",
        "camera_frame_count": node.frame_count,
        "simulated_duration_s_by_vehicle": {
            f"uav_{k}": node.logs[k][-1][0] if node.logs[k] else 0.0 for k in range(4)
        },
        "evidence_level": "simulated",
        "results_path": "results/results.json",
        "process_logs_dir": "logs/",
    }
    (out_base / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print("GAZEBO_MULTI_UAV_4AGENT |", json.dumps(summary))
    assert min_sep >= 0.60, f"Multi-UAV collision/too close: min_sep={min_sep:.4f}"
    assert all(end_pos[f"uav_{k}"][2] > 1.1 for k in range(4)), f"UAV failed to stay airborne: {end_pos}"


if __name__ == "__main__":
    main()
