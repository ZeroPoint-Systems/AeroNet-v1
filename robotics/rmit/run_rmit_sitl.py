"""Closed-loop Gazebo Harmonic 4-rotor SITL flight, full telemetry CSV, and real Gazebo camera MP4."""

from __future__ import annotations

import csv
import hashlib
import json
import os
import signal
import subprocess
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from run_integrity import write_checksum_sidecar
import rclpy
from actuator_msgs.msg import Actuators
from geometry_msgs.msg import PoseWithCovarianceStamped, WrenchStamped
from nav_msgs.msg import Odometry
from rclpy.executors import SingleThreadedExecutor
from rclpy.node import Node
from rclpy.parameter import Parameter
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import FluidPressure, Image, Imu, JointState


class FullSitlLogger(Node):
    def __init__(self, mp4_path: Path, snap_path: Path) -> None:
        super().__init__(
            "aeronet_sitl_logger",
            parameter_overrides=[Parameter("use_sim_time", Parameter.Type.BOOL, True)],
        )
        self.rows: list[tuple] = []
        # Keep each stream's timestamp beside its latest value so merged rows
        # reveal asynchronous arrival instead of implying synchrony.
        self.latest_imu = (None,) * 7
        self.latest_estimate = (None,) * 11
        self.latest_mocap = (None,) * 8
        self.latest_barometer = (None, None, None)
        self.latest_motors = (None, None, None, None, None)
        self.latest_wrench = (None, None, None, None, None)
        self.motor_joint_state_rows: list[tuple] = []
        self.t_start_sim: float | None = None

        self.mp4_path = mp4_path
        self.snap_path = snap_path
        self.ffmpeg_proc: subprocess.Popen | None = None
        self.frame_count = 0
        self.snap_saved = False
        self.camera_times_sim: list[float] = []
        self.estimated_sample_count = 0
        self.mocap_sample_count = 0
        self.barometer_sample_count = 0
        self.imu_sample_count = 0
        self.motor_joint_state_count = 0

        self.create_subscription(Odometry, "/aeronet/odom", self._on_odom, 50)
        self.create_subscription(Odometry, "/aeronet/estimated_odom", self._on_estimate, 50)
        self.create_subscription(
            PoseWithCovarianceStamped, "/aeronet/mocap/pose", self._on_mocap,
            qos_profile_sensor_data,
        )
        self.create_subscription(Imu, "/aeronet/imu", self._on_imu, qos_profile_sensor_data)
        self.create_subscription(
            FluidPressure, "/aeronet/barometer", self._on_barometer,
            qos_profile_sensor_data,
        )
        self.create_subscription(Actuators, "/aeronet/command/motor_speed", self._on_motors, 50)
        self.create_subscription(JointState, "/aeronet/joint_states", self._on_joint_states, 50)
        self.create_subscription(WrenchStamped, "/aeronet/wrench_cmd", self._on_wrench, 50)
        self.create_subscription(Image, "/aeronet/arena_cam/image", self._on_image, 10)

    def _on_imu(self, msg: Imu) -> None:
        t_sim = msg.header.stamp.sec + 1e-9 * msg.header.stamp.nanosec
        self.imu_sample_count += 1
        self.latest_imu = (
            t_sim,
            msg.angular_velocity.x,
            msg.angular_velocity.y,
            msg.angular_velocity.z,
            msg.linear_acceleration.x,
            msg.linear_acceleration.y,
            msg.linear_acceleration.z,
        )

    def _on_motors(self, msg: Actuators) -> None:
        if len(msg.velocity) >= 4:
            t_sim = msg.header.stamp.sec + 1e-9 * msg.header.stamp.nanosec
            self.latest_motors = (t_sim, *(float(msg.velocity[i]) for i in range(4)))

    def _on_joint_states(self, msg: JointState) -> None:
        t_sim = msg.header.stamp.sec + 1e-9 * msg.header.stamp.nanosec
        indices = {name: i for i, name in enumerate(msg.name)}
        rotor_names = tuple(f"rotor_{i}_joint" for i in range(4))
        if any(name not in indices for name in rotor_names):
            return
        if any(indices[name] >= len(msg.velocity) for name in rotor_names):
            return
        command = self.latest_motors
        measured = tuple(float(msg.velocity[indices[name]]) for name in rotor_names)
        # SDF rotor 0/1 rotate CCW and 2/3 CW; retain signed joint speed and
        # also expose positive rotor-speed magnitudes for command comparison.
        magnitudes = (measured[0], measured[1], -measured[2], -measured[3])
        self.motor_joint_state_rows.append((
            t_sim, command[0], *command[1:], *measured, *magnitudes,
        ))
        self.motor_joint_state_count += 1

    def _on_wrench(self, msg: WrenchStamped) -> None:
        t_sim = msg.header.stamp.sec + 1e-9 * msg.header.stamp.nanosec
        self.latest_wrench = (
            t_sim,
            msg.wrench.force.z,
            msg.wrench.torque.x,
            msg.wrench.torque.y,
            msg.wrench.torque.z,
        )

    def _on_odom(self, msg: Odometry) -> None:
        t_sim = msg.header.stamp.sec + 1e-9 * msg.header.stamp.nanosec
        if t_sim <= 0.0:
            return
        if self.t_start_sim is None:
            self.t_start_sim = t_sim
        p = msg.pose.pose.position
        q = msg.pose.pose.orientation
        v = msg.twist.twist.linear
        self.rows.append((
            t_sim - self.t_start_sim,
            p.x, p.y, p.z,
            v.x, v.y, v.z,
            q.x, q.y, q.z, q.w,
            *self.latest_imu,
            *self.latest_mocap,
            *self.latest_barometer,
            *self.latest_estimate,
            *self.latest_motors,
            *self.latest_wrench,
        ))

    def _on_estimate(self, msg: Odometry) -> None:
        t_sim = msg.header.stamp.sec + 1e-9 * msg.header.stamp.nanosec
        p = msg.pose.pose.position
        q = msg.pose.pose.orientation
        v = msg.twist.twist.linear
        self.latest_estimate = (
            t_sim, p.x, p.y, p.z, v.x, v.y, v.z, q.x, q.y, q.z, q.w,
        )
        self.estimated_sample_count += 1

    def _on_mocap(self, msg: PoseWithCovarianceStamped) -> None:
        t_sim = msg.header.stamp.sec + 1e-9 * msg.header.stamp.nanosec
        p = msg.pose.pose.position
        q = msg.pose.pose.orientation
        self.latest_mocap = (t_sim, p.x, p.y, p.z, q.x, q.y, q.z, q.w)
        self.mocap_sample_count += 1

    def _on_barometer(self, msg: FluidPressure) -> None:
        t_sim = msg.header.stamp.sec + 1e-9 * msg.header.stamp.nanosec
        self.latest_barometer = (t_sim, msg.fluid_pressure, msg.variance)
        self.barometer_sample_count += 1

    def _on_image(self, msg: Image) -> None:
        if msg.encoding not in ("rgb8", "bgr8") or msg.width == 0 or msg.height == 0:
            return
        arr = np.frombuffer(msg.data, dtype=np.uint8).reshape((msg.height, msg.width, 3))
        if msg.encoding == "bgr8":
            arr = arr[:, :, ::-1]
        if not self.snap_saved:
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
                    "ffmpeg", "-n",
                    "-f", "rawvideo", "-vcodec", "rawvideo",
                    "-s", f"{msg.width}x{msg.height}", "-pix_fmt", "rgb24",
                    "-r", "20", "-i", "-", "-an",
                    "-vcodec", "libx264", "-pix_fmt", "yuv420p", "-preset", "fast", "-crf", "20",
                    str(self.mp4_path),
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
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
    world = Path(os.environ.get(
        "AERONET_CAMPUS_WORLD",
        root / "outputs" / "rmit_bundoora_twin" / "generated_v5" / "rmit_bundoora.sdf",
    )).expanduser().resolve()
    resource_paths = [str(world.parent / "models")]
    resource_paths.extend(filter(None, os.environ.get("GZ_SIM_RESOURCE_PATH", "").split(os.pathsep)))
    os.environ["GZ_SIM_RESOURCE_PATH"] = os.pathsep.join(resource_paths)
    bridge_cfg = root / "robotics" / "gazebo" / "config" / "ros_gz_bridge.yaml"
    ros_gz_prefix = Path(subprocess.check_output(
        ["ros2", "pkg", "prefix", "ros_gz_bridge"], text=True
    ).strip())
    bridge_bin = ros_gz_prefix / "lib" / "ros_gz_bridge" / "parameter_bridge"
    if not bridge_bin.is_file():
        raise FileNotFoundError(f"Gazebo ROS bridge executable not found: {bridge_bin}")
    controller_path = os.environ.get("AERONET_CONTROLLER")
    if not controller_path:
        raise FileNotFoundError("Set AERONET_CONTROLLER to the built SE(3) controller executable")
    ctrl_bin = Path(controller_path).expanduser()
    mocap_bin = Path(os.environ.get(
        "AERONET_MOCAP_SENSOR", ctrl_bin.parent / "mocap_sensor_node"
    )).expanduser()
    estimator_bin = Path(os.environ.get(
        "AERONET_STATE_ESTIMATOR", ctrl_bin.parent / "mekf_state_estimator_node"
    )).expanduser()
    imu_sensor_bin = Path(os.environ.get(
        "AERONET_IMU_SENSOR", ctrl_bin.parent / "imu_sensor_node"
    )).expanduser()
    barometer_sensor_bin = Path(os.environ.get(
        "AERONET_BAROMETER_SENSOR", ctrl_bin.parent / "barometer_sensor_node"
    )).expanduser()
    if not ctrl_bin.is_file():
        raise FileNotFoundError(
            f"controller executable not found: {ctrl_bin}; set AERONET_CONTROLLER"
        )
    for executable in (mocap_bin, estimator_bin, imu_sensor_bin, barometer_sensor_bin):
        if not executable.is_file():
            raise FileNotFoundError(f"navigation executable not found: {executable}")
    wall_timeout_s = float(os.environ.get("AERONET_SITL_WALL_TIMEOUT_S", "60"))
    if not np.isfinite(wall_timeout_s) or wall_timeout_s <= 0.0:
        raise ValueError("AERONET_SITL_WALL_TIMEOUT_S must be finite and positive")
    sensor_seeds = {
        "mocap": int(os.environ.get("AERONET_MOCAP_SEED", "17")),
        "imu": int(os.environ.get("AERONET_IMU_SEED", "19")),
        "barometer": int(os.environ.get("AERONET_BAROMETER_SEED", "23")),
    }
    if any(seed < 0 for seed in sensor_seeds.values()):
        raise ValueError("Sensor seeds must be non-negative integers")

    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    run_started = time.monotonic()
    out_base = root / "outputs" / "rmit_bundoora_twin" / "runs" / run_id
    out_base.mkdir(parents=True, exist_ok=False)
    csv_path = out_base / "data" / "flight_telemetry.csv"
    mp4_path = out_base / "video" / "gazebo_flight.mp4"
    snap_path = out_base / "figures" / "gazebo_arena_snapshot.png"
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    logs_dir = out_base / "logs"
    logs_dir.mkdir()
    process_logs = []
    process_exit_codes: dict[str, int | None] = {}

    def launch(name: str, command: list[str]) -> subprocess.Popen:
        handle = (logs_dir / f"{name}.log").open("w", encoding="utf-8")
        process_logs.append(handle)
        return subprocess.Popen(
            command, stdout=handle, stderr=subprocess.STDOUT, start_new_session=True
        )

    gz_proc = launch("gazebo", ["gz", "sim", "-s", "-r", str(world)])
    bridge_proc = launch("bridge", [
        str(bridge_bin), "--ros-args", "-p",
        f"config_file:={bridge_cfg}",
    ])
    mocap_proc = launch("mocap_sensor", [
        str(mocap_bin), "--ros-args", "-p", "use_sim_time:=true",
        "-p", f"seed:={sensor_seeds['mocap']}",
    ])
    estimator_proc = launch("state_estimator", [
        str(estimator_bin), "--ros-args", "-p", "use_sim_time:=true"
    ])
    imu_sensor_proc = launch("imu_sensor", [
        str(imu_sensor_bin), "--ros-args", "-p", "use_sim_time:=true",
        "-p", f"seed:={sensor_seeds['imu']}",
    ])
    barometer_sensor_proc = launch("barometer_sensor", [
        str(barometer_sensor_bin), "--ros-args", "-p", "use_sim_time:=true",
        "-p", f"seed:={sensor_seeds['barometer']}",
    ])
    ctrl_proc = launch("controller", [
        str(ctrl_bin), "--ros-args", "-p", "use_sim_time:=true",
        "-p", "odom_topic:=/aeronet/estimated_odom",
    ])

    rclpy.init()
    node = FullSitlLogger(mp4_path, snap_path)
    executor = SingleThreadedExecutor()
    executor.add_node(node)
    executor_errors: list[str] = []
    stop_logger = threading.Event()

    def spin_logger() -> None:
        try:
            while not stop_logger.is_set():
                executor.spin_once(timeout_sec=0.1)
        except Exception as error:
            executor_errors.append(repr(error))

    spin_thread = threading.Thread(target=spin_logger, daemon=True)
    spin_thread.start()
    try:
        t_wall_end = time.monotonic() + wall_timeout_s
        while time.monotonic() < t_wall_end:
            for name, process in (
                ("Gazebo", gz_proc), ("bridge", bridge_proc),
                ("MoCap sensor", mocap_proc), ("state estimator", estimator_proc),
                ("IMU sensor", imu_sensor_proc), ("barometer sensor", barometer_sensor_proc),
                ("controller", ctrl_proc),
            ):
                if process.poll() is not None:
                    raise RuntimeError(f"{name} exited with {process.returncode}; inspect {logs_dir}")
            time.sleep(0.02)
            if node.rows and node.rows[-1][0] >= 14.5:
                break
    finally:
        stop_logger.set()
        executor.wake()
        spin_thread.join(timeout=5.0)
        executor_stopped = not spin_thread.is_alive()
        executor.shutdown(timeout_sec=0.0)
        node.close_video()
        for p in (ctrl_proc, estimator_proc, barometer_sensor_proc, imu_sensor_proc,
                  mocap_proc, bridge_proc, gz_proc):
            if p.poll() is None:
                try:
                    os.killpg(p.pid, signal.SIGINT)
                except ProcessLookupError:
                    pass
        processes = {
            "controller": ctrl_proc,
            "state_estimator": estimator_proc,
            "imu_sensor": imu_sensor_proc,
            "barometer_sensor": barometer_sensor_proc,
            "mocap_sensor": mocap_proc,
            "bridge": bridge_proc,
            "gazebo": gz_proc,
        }
        for name, p in processes.items():
            try:
                p.wait(timeout=12 if name == "gazebo" else 5)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                p.wait(timeout=5)
        process_exit_codes = {name: process.returncode for name, process in processes.items()}
        for handle in process_logs:
            handle.close()
        node.destroy_node()
        rclpy.shutdown()

    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "t_odom_sim_s", "truth_px_world_m", "truth_py_world_m", "truth_pz_world_m",
            "truth_vx_body_mps", "truth_vy_body_mps", "truth_vz_body_mps", "truth_qx", "truth_qy", "truth_qz", "truth_qw",
            "t_imu_measured_sim_s", "wx_body_radps", "wy_body_radps", "wz_body_radps",
            "ax_specific_mps2", "ay_specific_mps2", "az_specific_mps2",
            "t_mocap_sim_s", "mocap_px_world_m", "mocap_py_world_m", "mocap_pz_world_m",
            "mocap_qx", "mocap_qy", "mocap_qz", "mocap_qw",
            "t_barometer_sim_s", "pressure_measured_pa", "pressure_variance_pa2",
            "t_estimate_sim_s", "est_px_world_m", "est_py_world_m", "est_pz_world_m",
            "est_vx_world_mps", "est_vy_world_mps", "est_vz_world_mps",
            "est_qx", "est_qy", "est_qz", "est_qw",
            "t_motor_sim_s", "m0_radps", "m1_radps", "m2_radps", "m3_radps",
            "t_wrench_sim_s", "thrust_n", "tx_nm", "ty_nm", "tz_nm",
        ])
        w.writerows(node.rows)

    camera_times_path = out_base / "data" / "camera_frame_times.csv"
    with camera_times_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["frame_index", "simulation_time_s"])
        w.writerows(enumerate(node.camera_times_sim))

    motor_states_path = out_base / "data" / "motor_joint_states.csv"
    with motor_states_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([
            "t_joint_state_sim_s", "t_motor_command_sim_s",
            "command_m0_radps", "command_m1_radps", "command_m2_radps", "command_m3_radps",
            "joint_m0_signed_radps", "joint_m1_signed_radps",
            "joint_m2_signed_radps", "joint_m3_signed_radps",
            "joint_m0_magnitude_radps", "joint_m1_magnitude_radps",
            "joint_m2_magnitude_radps", "joint_m3_magnitude_radps",
        ])
        w.writerows(node.motor_joint_state_rows)

    simulated_duration_s = node.rows[-1][0] if node.rows else 0.0
    target_reached = simulated_duration_s >= 14.5
    manifest = {
        "experiment_id": "rmit_bundoora_campus_quadrotor_sitl",
        "run_id": run_id,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "wall_duration_s": time.monotonic() - run_started,
        "wall_timeout_s": wall_timeout_s,
        "completion_reason": "target_simulation_time_reached" if target_reached else "wall_timeout",
        "world_path": str(world),
        "world_sha256": hashlib.sha256(world.read_bytes()).hexdigest(),
        "bridge_config_path": str(bridge_cfg),
        "bridge_config_sha256": hashlib.sha256(bridge_cfg.read_bytes()).hexdigest(),
        "bridge_executable_path": str(bridge_bin),
        "bridge_executable_sha256": hashlib.sha256(bridge_bin.read_bytes()).hexdigest(),
        "controller_path": str(ctrl_bin),
        "controller_sha256": hashlib.sha256(ctrl_bin.read_bytes()).hexdigest(),
        "mocap_sensor_path": str(mocap_bin),
        "mocap_sensor_sha256": hashlib.sha256(mocap_bin.read_bytes()).hexdigest(),
        "state_estimator_path": str(estimator_bin),
        "state_estimator_sha256": hashlib.sha256(estimator_bin.read_bytes()).hexdigest(),
        "imu_sensor_path": str(imu_sensor_bin),
        "imu_sensor_sha256": hashlib.sha256(imu_sensor_bin.read_bytes()).hexdigest(),
        "barometer_sensor_path": str(barometer_sensor_bin),
        "barometer_sensor_sha256": hashlib.sha256(barometer_sensor_bin.read_bytes()).hexdigest(),
        "runner_path": str(Path(__file__).resolve()),
        "runner_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "airframe_manifest_path": str(root / "robotics" / "aeronet_ros2_ws" / "src" / "aeronet_flight_control" / "config" / "quadrotor_x500.json"),
        "airframe_manifest_sha256": hashlib.sha256((root / "robotics" / "aeronet_ros2_ws" / "src" / "aeronet_flight_control" / "config" / "quadrotor_x500.json").read_bytes()).hexdigest(),
        "ros_distribution": os.environ.get("ROS_DISTRO", "unknown"),
        "ros_domain_id": int(os.environ.get("ROS_DOMAIN_ID", "0")),
        "sample_count": len(node.rows),
        "imu_sample_count": node.imu_sample_count,
        "mocap_sample_count": node.mocap_sample_count,
        "barometer_sample_count": node.barometer_sample_count,
        "motor_joint_state_count": node.motor_joint_state_count,
        "estimated_sample_count": node.estimated_sample_count,
        "process_exit_codes": process_exit_codes,
        "logger_executor_stopped": executor_stopped,
        "logger_executor_errors": executor_errors,
        "sensor_model_parameters": {
            "mocap": {
                "topic": "/aeronet/mocap/pose",
                "position_white_noise_std_m": 0.005,
                "attitude_white_noise_std_rad": 0.005,
                "seed": sensor_seeds["mocap"],
                "source": "/aeronet/odom through the simulated MoCap sensor",
            },
            "imu": {
                "ideal_topic": "/aeronet/imu/ideal",
                "measured_topic": "/aeronet/imu",
                "gyro_white_noise_std_radps": 0.005,
                "accelerometer_white_noise_std_mps2": 0.05,
                "gyro_bias_random_walk_radps_per_sqrt_s": 1e-4,
                "accelerometer_bias_random_walk_mps2_per_sqrt_s": 5e-4,
                "seed": sensor_seeds["imu"],
            },
            "barometer": {
                "topic": "/aeronet/barometer",
                "pressure_noise_std_pa": 1.5,
                "bias_random_walk_pa_per_sqrt_s": 0.05,
                "seed": sensor_seeds["barometer"],
                "truth_source_for_simulated_measurement": "/aeronet/odom",
        "truth_velocity_frame": "base_link (Odometry.child_frame_id)",
                "reference_pressure_pa": 101325.0,
                "reference_pressure_std_pa": 10.0,
            },
        },
        "controller_state_inputs": {
            "position_velocity_attitude": "/aeronet/estimated_odom",
            "body_rate_feedback": "/aeronet/imu angular_velocity",
            "barometric_altitude_fusion": "/aeronet/barometer to vertical position",
            "direct_ground_truth_topic_subscribed": False,
            "truth_source_for_simulated_measurements": "/aeronet/odom",
        },
        "camera_frame_count": node.frame_count,
        "simulated_duration_s": simulated_duration_s,
        "evidence_level": "simulated",
        "telemetry_csv": str(csv_path.relative_to(out_base)),
        "camera_times_csv": str(camera_times_path.relative_to(out_base)),
        "motor_joint_states_csv": str(motor_states_path.relative_to(out_base)),
        "video_path": str(mp4_path.relative_to(out_base)),
    }
    (out_base / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    write_checksum_sidecar(out_base)

    hover_rows = [r for r in node.rows if 4.0 <= r[0] <= 6.0]
    manoeuvre_rows = [r for r in node.rows if 9.5 <= r[0] <= 10.5]
    land_rows = [r for r in node.rows if r[0] >= 13.5]

    z_hover = float(np.mean([r[3] for r in hover_rows])) if hover_rows else float("nan")
    x_man = float(np.mean([r[1] for r in manoeuvre_rows])) if manoeuvre_rows else float("nan")
    y_man = float(np.mean([r[2] for r in manoeuvre_rows])) if manoeuvre_rows else float("nan")
    z_land = float(np.mean([r[3] for r in land_rows])) if land_rows else float("nan")

    mp4_info = {}
    if mp4_path.exists():
        probe = subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration,size", "-of", "json", str(mp4_path)],
            text=True,
        )
        mp4_info = json.loads(probe)["format"]

    print(
        f"GAZEBO_4ROTOR_SITL | samples={len(node.rows)} | cam_frames={node.frame_count} "
        f"| z_hover={z_hover:.3f} (ref 1.200) | xy_man=({x_man:.3f},{y_man:.3f}) (ref 1.000,0.500) "
        f"| z_land={z_land:.3f} | mp4={mp4_info}"
    )
    assert len(node.rows) > 200
    assert node.estimated_sample_count > 200, "Estimator did not publish a sustained state stream"
    assert node.motor_joint_state_count > 200, "Gazebo rotor joint-state stream was not sustained"
    assert all(code == 0 for code in process_exit_codes.values()), process_exit_codes
    assert executor_stopped and not executor_errors, {
        "executor_stopped": executor_stopped, "errors": executor_errors
    }
    assert abs(z_hover - 1.20) < 0.15, f"Hover error too large: {z_hover}"
    assert abs(x_man - 1.00) < 0.25 and abs(y_man - 0.50) < 0.25, f"Manoeuvre error: ({x_man},{y_man})"
    assert z_land < 0.20, f"Landing error too large: {z_land}"


if __name__ == "__main__":
    main()
