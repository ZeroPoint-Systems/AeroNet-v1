"""Run the four-vehicle Gazebo arena with per-agent telemetry and camera evidence."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import rclpy
from actuator_msgs.msg import Actuators
from aeronet_state_msgs.msg import RelativeStateObservation, StateEstimate
from geometry_msgs.msg import PoseWithCovarianceStamped
from geometry_msgs.msg import WrenchStamped
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import FluidPressure, Image, Imu


class FleetRecorder(Node):
    def __init__(self, out: Path, camera_fps: int = 20) -> None:
        super().__init__("aeronet_multi_uav_recorder")
        self.out = out
        self.sim_time = 0.0
        self.rows: list[list[float | int | str]] = []
        self.agents = range(4)
        self.truth: dict[int, Odometry] = {}
        self.estimate: dict[int, Odometry] = {}
        self.imu: dict[int, Imu] = {}
        self.mocap: dict[int, PoseWithCovarianceStamped] = {}
        self.barometer: dict[int, FluidPressure] = {}
        self.motor: dict[int, Actuators] = {}
        self.counts = {name: [0] * 4 for name in (
            "truth", "estimate", "mocap", "barometer", "imu", "motor",
            "own_state", "remote_state", "fused_state", "relative_observation")}
        self.state_records: list[dict] = []
        self.relative_records: list[dict] = []
        self.wrench_records: list[list[float | int | str]] = []
        self.frames = 0
        self.snapshot_saved = False
        self.camera_times: list[tuple[int, float]] = []
        self.video = None
        self.camera_fps = camera_fps
        self.create_subscription(Clock, "/clock", self._on_clock, 10)
        for i in self.agents:
            self.create_subscription(Odometry, f"/uav_{i}/odom", lambda m, i=i: self._state("truth", i, m), 20)
            self.create_subscription(Odometry, f"/uav_{i}/estimated_odom", lambda m, i=i: self._state("estimate", i, m), 20)
            self.create_subscription(PoseWithCovarianceStamped, f"/uav_{i}/mocap/pose", lambda m, i=i: self._sensor("mocap", i, m), qos_profile_sensor_data)
            self.create_subscription(FluidPressure, f"/uav_{i}/barometer", lambda m, i=i: self._sensor("barometer", i, m), qos_profile_sensor_data)
            self.create_subscription(Imu, f"/uav_{i}/imu/measured", lambda m, i=i: self._sensor("imu", i, m), qos_profile_sensor_data)
            self.create_subscription(Actuators, f"/uav_{i}/command/motor_speed", lambda m, i=i: self._sensor("motor", i, m), 20)
            self.create_subscription(WrenchStamped, f"/uav_{i}/wrench_cmd", lambda m, i=i: self._wrench(i, m), 100)
            self.create_subscription(StateEstimate, f"/uav_{i}/state_estimate",
                                     lambda m, i=i: self._typed_state("own_state", i, m), 40)
            self.create_subscription(StateEstimate, f"/uav_{i}/remote_state_rx",
                                     lambda m, i=i: self._typed_state("remote_state", i, m), 100)
            self.create_subscription(StateEstimate, f"/uav_{i}/fused_remote_estimate",
                                     lambda m, i=i: self._typed_state("fused_state", i, m), 40)
            self.create_subscription(RelativeStateObservation, f"/uav_{i}/relative_state_rx",
                                     lambda m, i=i: self._relative(i, m), 100)
        self.create_subscription(Image, "/aeronet/arena_cam/image", self._image, 5)
        self.create_timer(0.05, self._sample)

    @staticmethod
    def _time(stamp) -> float:
        return float(stamp.sec) + 1e-9 * float(stamp.nanosec)

    def _on_clock(self, msg: Clock) -> None:
        self.sim_time = self._time(msg.clock)

    def _state(self, kind: str, agent: int, msg: Odometry) -> None:
        getattr(self, kind)[agent] = msg
        self.counts[kind][agent] += 1

    def _sensor(self, kind: str, agent: int, msg) -> None:
        getattr(self, kind)[agent] = msg
        self.counts[kind][agent] += 1

    def _typed_state(self, kind: str, agent: int, msg: StateEstimate) -> None:
        stamp = self._time(msg.header.stamp)
        self.counts[kind][agent] += 1
        self.state_records.append({
            "record_type": kind,
            "simulation_time_s": self.sim_time,
            "recorded_age_s": self.sim_time - stamp,
            "stamp_s": stamp,
            "frame_id": msg.header.frame_id,
            "sequence_number": msg.sequence_number,
            "source_vehicle_id": msg.source_vehicle_id,
            "target_vehicle_id": msg.target_vehicle_id,
            "estimator_id": msg.estimator_id,
            "estimate_kind": msg.estimate_kind,
            "valid": msg.valid,
            "valid_for_s": msg.valid_for_s,
            "data_age_s": msg.data_age_s,
            "position_enu_m": [msg.position_enu_m.x, msg.position_enu_m.y, msg.position_enu_m.z],
            "velocity_enu_mps": [msg.velocity_enu_mps.x, msg.velocity_enu_mps.y, msg.velocity_enu_mps.z],
            "covariance_position_velocity_row_major": list(msg.covariance_position_velocity),
            "provenance": list(msg.provenance),
            "source_estimator_ids": list(msg.source_estimator_ids),
        })

    def _relative(self, observer: int, msg: RelativeStateObservation) -> None:
        self.counts["relative_observation"][observer] += 1
        stamp = self._time(msg.header.stamp)
        self.relative_records.append({
            "simulation_time_s": self.sim_time,
            "recorded_age_s": self.sim_time - stamp,
            "stamp_s": stamp,
            "frame_id": msg.header.frame_id,
            "sequence_number": msg.sequence_number,
            "observer_vehicle_id": msg.observer_vehicle_id,
            "target_vehicle_id": msg.target_vehicle_id,
            "sensor_id": msg.sensor_id,
            "valid": msg.valid,
            "valid_for_s": msg.valid_for_s,
            "data_age_s": msg.data_age_s,
            "relative_position_enu_m": [msg.relative_position_enu_m.x,
                                         msg.relative_position_enu_m.y,
                                         msg.relative_position_enu_m.z],
            "relative_velocity_enu_mps": [msg.relative_velocity_enu_mps.x,
                                           msg.relative_velocity_enu_mps.y,
                                           msg.relative_velocity_enu_mps.z],
            "covariance_position_velocity_row_major": list(msg.covariance_position_velocity),
            "measurement_model": msg.measurement_model,
        })

    def _wrench(self, agent: int, msg: WrenchStamped) -> None:
        wrench = msg.wrench
        self.wrench_records.append([
            self._time(msg.header.stamp), self.sim_time, agent, msg.header.frame_id,
            wrench.force.x, wrench.force.y, wrench.force.z,
            wrench.torque.x, wrench.torque.y, wrench.torque.z,
        ])

    def _sample(self) -> None:
        for i in self.agents:
            truth = self.truth.get(i)
            est = self.estimate.get(i)
            imu = self.imu.get(i)
            motors = self.motor.get(i)
            if truth is None:
                continue
            p, v, q = truth.pose.pose.position, truth.twist.twist.linear, truth.pose.pose.orientation
            ep = est.pose.pose.position if est else None
            ev = est.twist.twist.linear if est else None
            eq = est.pose.pose.orientation if est else None
            w = imu.angular_velocity if imu else None
            a = imu.linear_acceleration if imu else None
            mocap = self.mocap.get(i)
            mp = mocap.pose.pose.position if mocap else None
            mq = mocap.pose.pose.orientation if mocap else None
            barometer = self.barometer.get(i)
            values = [self.sim_time, i, p.x, p.y, p.z, v.x, v.y, v.z,
                      q.x, q.y, q.z, q.w]
            values += ([self._time(est.header.stamp), ep.x, ep.y, ep.z, ev.x, ev.y, ev.z,
                        eq.x, eq.y, eq.z, eq.w] if est else [np.nan] * 11)
            values += ([self._time(imu.header.stamp), w.x, w.y, w.z, a.x, a.y, a.z]
                       if imu else [np.nan] * 7)
            values += ([self._time(mocap.header.stamp), mp.x, mp.y, mp.z, mq.x, mq.y, mq.z, mq.w]
                       if mocap else [np.nan] * 8)
            values += ([self._time(barometer.header.stamp), barometer.fluid_pressure, barometer.variance]
                       if barometer else [np.nan] * 3)
            speeds = list(motors.velocity[:4]) if motors and len(motors.velocity) >= 4 else [np.nan] * 4
            values += ([self._time(motors.header.stamp), *speeds] if motors and len(speeds) == 4 else [np.nan] * 5)
            self.rows.append(values)

    def _image(self, msg: Image) -> None:
        if msg.encoding not in ("rgb8", "bgr8") or not msg.width or not msg.height:
            return
        image = np.frombuffer(msg.data, dtype=np.uint8).reshape(msg.height, msg.width, 3)
        if msg.encoding == "bgr8":
            image = image[:, :, ::-1]
        if not self.snapshot_saved:
            snapshot = self.out / "figures" / "arena_overview_first_frame.png"
            snapshot.parent.mkdir(parents=True, exist_ok=True)
            import matplotlib.pyplot as plt
            plt.imsave(snapshot, image)
            self.snapshot_saved = True
        if self.video is None:
            path = self.out / "video" / "arena_overview.mp4"
            path.parent.mkdir(parents=True, exist_ok=True)
            import cv2
            codec = cv2.VideoWriter_fourcc(*"mp4v")
            self.video = cv2.VideoWriter(str(path), codec, self.camera_fps,
                                         (int(msg.width), int(msg.height)))
            if not self.video.isOpened():
                self.video.release()
                self.video = None
                raise RuntimeError("OpenCV could not initialise the MP4 video writer")
        self.video.write(np.ascontiguousarray(image[:, :, ::-1]))
        self.camera_times.append((self.frames, self._time(msg.header.stamp)))
        self.frames += 1

    def close_video(self) -> int | None:
        if self.video is None:
            return None
        self.video.release()
        return 0


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git_output(root: Path, *args: str) -> str:
    command = ["git", "-c", f"safe.directory={root}", *args]
    result = subprocess.run(command, cwd=root, text=True, capture_output=True, check=False)
    return result.stdout.strip() if result.returncode == 0 else ""


def version_output(*command: str) -> str:
    result = subprocess.run(command, text=True, capture_output=True, check=False)
    return (result.stdout or result.stderr).strip().splitlines()[0] if result.returncode == 0 else "unavailable"


def main() -> int:
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--duration", type=float, default=14.5)
    parser.add_argument("--wall-timeout", type=float, default=180.0)
    parser.add_argument("--shutdown-timeout", type=float, default=60.0,
                        help="Seconds allowed for each process to exit after SIGINT")
    parser.add_argument("--topology", choices=("ring", "line", "star", "fully_connected"), default="ring")
    parser.add_argument("--loss", type=float, default=0.0)
    parser.add_argument("--latency-ms", type=float, default=0.0)
    parser.add_argument("--bandwidth", type=float, default=0.0, help="Per-link byte/s; zero is unlimited")
    parser.add_argument("--partition-start", type=float, default=-1.0)
    parser.add_argument("--partition-duration", type=float, default=0.0)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--mission", choices=("ring_waypoints", "ring_hover", "radial_outbound"), default="ring_waypoints")
    parser.add_argument("--controller-state-source", choices=("estimated", "truth"), default="estimated",
                        help="Use fused estimator odometry or simulator truth for controller odometry; truth is diagnostic only")
    parser.add_argument("--no-cbf", action="store_true", help="Disable decentralised collision-avoidance feedback for an ablation run")
    parser.add_argument("--no-remote-fusion", action="store_true", help="Disable relative sensing and CI nodes for an integration ablation")
    parser.add_argument("--no-relative-sensor", action="store_true", help="Disable relative-state sensor publishers while retaining CI receivers")
    parser.add_argument("--no-remote-ci", action="store_true", help="Disable CI receivers while retaining relative-state sensor publishers")
    parser.add_argument("--relative-sensor-nodes", type=int, default=4, help="Number of relative sensor processes, from zero to four")
    parser.add_argument("--remote-ci-nodes", type=int, default=4, help="Number of CI receiver processes, from zero to four")
    parser.add_argument("--no-network", action="store_true", help="Disable the network emulator for a runtime-load ablation")
    parser.add_argument("--world", type=Path, default=root / "robotics/gazebo/worlds/aeronet_multi_uav_arena.sdf")
    parser.add_argument("--output-root", type=Path,
                        default=Path(os.environ.get("AERONET_OUTPUT_ROOT", root / "outputs/multi_uav/runs")))
    args = parser.parse_args()
    if (args.duration <= 0 or args.wall_timeout <= 0 or args.shutdown_timeout <= 0
            or not 0 <= args.loss <= 1
            or not 0 <= args.relative_sensor_nodes <= 4 or not 0 <= args.remote_ci_nodes <= 4):
        parser.error("duration and timeout must be positive; loss and fusion node counts are out of range")
    world = args.world.resolve()
    bridge_config = root / "robotics/gazebo/config/ros_gz_multi_bridge.yaml"
    for path in (world, bridge_config):
        if not path.is_file():
            parser.error(f"required input is missing: {path}")

    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    out = args.output_root.expanduser().resolve() / run_id
    (out / "logs").mkdir(parents=True, exist_ok=False)
    (out / "data").mkdir()
    started = time.monotonic()
    procs: dict[str, subprocess.Popen] = {}
    handles = []
    exits: dict[str, int | None] = {}

    def launch(name: str, command: list[str]) -> subprocess.Popen:
        handle = (out / "logs" / f"{name}.log").open("w", encoding="utf-8")
        handles.append(handle)
        procs[name] = subprocess.Popen(command, stdout=handle, stderr=subprocess.STDOUT, start_new_session=True)
        return procs[name]

    prefix = Path(subprocess.check_output(["ros2", "pkg", "prefix", "ros_gz_bridge"], text=True).strip())
    bridge = prefix / "lib/ros_gz_bridge/parameter_bridge"
    domain = os.environ.get("ROS_DOMAIN_ID", "0")
    recorder: FleetRecorder | None = None
    ros_initialised = False
    video_exit = None
    try:
        rclpy.init()
        ros_initialised = True
        recorder = FleetRecorder(out)
        launch("gazebo", ["gz", "sim", "-s", "-r", str(world)])
        time.sleep(2)
        launch("bridge", [str(bridge), "--ros-args", "-p", f"config_file:={bridge_config}"])
        network_csv = out / "data/network_events.csv"
        launch("fleet", ["ros2", "launch", "aeronet_flight_control", "multi_uav_launch.py",
                          f"mission:={args.mission}", f"enable_cbf:={str(not args.no_cbf).lower()}",
                          f"controller_state_source:={args.controller_state_source}",
                          f"enable_remote_fusion:={str(not args.no_remote_fusion).lower()}",
                          f"enable_relative_sensor:={str(not (args.no_remote_fusion or args.no_relative_sensor)).lower()}",
                          f"enable_remote_ci:={str(not (args.no_remote_fusion or args.no_remote_ci)).lower()}",
                          f"relative_sensor_node_count:={args.relative_sensor_nodes}",
                          f"remote_ci_node_count:={args.remote_ci_nodes}",
                          f"enable_network:={str(not args.no_network).lower()}",
                          f"network_topology:={args.topology}", f"packet_loss_probability:={args.loss}",
                          f"latency_ms:={args.latency_ms}", f"bandwidth_bytes_per_s:={args.bandwidth}",
                          f"partition_start_s:={args.partition_start}",
                          f"partition_duration_s:={args.partition_duration}", f"network_seed:={args.seed}",
                          f"sensor_seed:={args.seed}",
                          f"network_telemetry_path:={network_csv}"])
        end_wall = time.monotonic() + args.wall_timeout
        executor = rclpy.executors.SingleThreadedExecutor()
        executor.add_node(recorder)
        while time.monotonic() < end_wall and recorder.sim_time < args.duration:
            executor.spin_once(timeout_sec=0.05)
            exited = [(n, p.returncode) for n, p in procs.items() if p.poll() is not None]
            if exited:
                raise RuntimeError(f"processes exited before target simulation time: {exited}")
        executor.remove_node(recorder)
        executor.shutdown()
    except Exception as exc:
        (out / "failure.txt").write_text(f"{type(exc).__name__}: {exc}\n", encoding="utf-8")
    finally:
        if recorder is not None:
            video_exit = recorder.close_video()
        for name in ("fleet", "bridge", "gazebo"):
            process = procs.get(name)
            if process and process.poll() is None:
                try:
                    os.killpg(process.pid, signal.SIGINT)
                except ProcessLookupError:
                    pass
        for name, process in procs.items():
            try:
                process.wait(timeout=args.shutdown_timeout)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait(timeout=5)
            exits[name] = process.returncode
        if ros_initialised:
            rclpy.shutdown()
        if recorder is not None:
            recorder.destroy_node()
        for handle in handles:
            handle.close()

    columns = ["time_sim_s", "agent_id", "truth_x_m", "truth_y_m", "truth_z_m", "truth_vx_mps", "truth_vy_mps", "truth_vz_mps", "truth_qx", "truth_qy", "truth_qz", "truth_qw",
               "estimate_time_sim_s", "estimate_x_m", "estimate_y_m", "estimate_z_m", "estimate_vx_mps", "estimate_vy_mps", "estimate_vz_mps", "estimate_qx", "estimate_qy", "estimate_qz", "estimate_qw",
               "imu_time_sim_s", "gyro_x_radps", "gyro_y_radps", "gyro_z_radps", "accel_x_mps2", "accel_y_mps2", "accel_z_mps2",
               "mocap_time_sim_s", "mocap_x_m", "mocap_y_m", "mocap_z_m", "mocap_qx", "mocap_qy", "mocap_qz", "mocap_qw",
               "barometer_time_sim_s", "pressure_pa", "pressure_variance_pa2",
               "motor_time_sim_s", "motor_0_radps", "motor_1_radps", "motor_2_radps", "motor_3_radps"]
    with (out / "data/fleet_telemetry.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream); writer.writerow(columns); writer.writerows(recorder.rows if recorder else [])
    with (out / "data/camera_frame_times.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream); writer.writerow(["frame_index", "time_sim_s"]); writer.writerows(recorder.camera_times if recorder else [])
    with (out / "data/controller_wrench.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["message_time_sim_s", "record_time_sim_s", "agent_id", "frame_id",
                         "force_x_n", "force_y_n", "force_z_n", "torque_x_nm",
                         "torque_y_nm", "torque_z_nm"])
        writer.writerows(recorder.wrench_records if recorder else [])
    typed_paths = {
        "state_estimates_jsonl": "data/state_estimates.jsonl",
        "relative_observations_jsonl": "data/relative_observations.jsonl",
    }
    for key, records in (("state_estimates_jsonl", recorder.state_records if recorder else []),
                         ("relative_observations_jsonl", recorder.relative_records if recorder else [])):
        with (out / typed_paths[key]).open("w", encoding="utf-8") as stream:
            for record in records:
                stream.write(json.dumps(record, allow_nan=False, separators=(",", ":")) + "\n")
    if not network_csv.exists():
        network_csv.write_text(
            "time_sim_s,source,target,event,payload_bytes,latency_s,queue_depth\n",
            encoding="utf-8",
        )
    manifest = {
        "experiment_id": f"four_uav_{args.mission}",
        "run_id": run_id,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "evidence_level": "simulated",
        "world": str(world), "world_sha256": sha256(world),
        "bridge_config": str(bridge_config), "bridge_config_sha256": sha256(bridge_config),
        "source_revision": git_output(root, "rev-parse", "HEAD"),
        "source_file_sha256": {
            path.relative_to(root).as_posix(): sha256(path)
            for path in (
                root / "simulation/cpp/core/include/aeronet/control/multirotor_allocator.hpp",
                root / "simulation/cpp/core/src/multirotor_allocator.cpp",
                root / "robotics/aeronet_ros2_ws/src/aeronet_flight_control/src/se3_flight_controller_node.cpp",
                root / "robotics/aeronet_ros2_ws/src/aeronet_flight_control/src/network_emulator_node.cpp",
                root / "robotics/aeronet_ros2_ws/src/aeronet_flight_control/src/remote_state_ci_node.cpp",
                root / "robotics/aeronet_ros2_ws/src/aeronet_flight_control/src/relative state sensor node.cpp",
                root / "robotics/aeronet_ros2_ws/src/aeronet_flight_control/scripts/relative_state_sensor_node.py",
                root / "robotics/aeronet_ros2_ws/src/aeronet_state_msgs/msg/StateEstimate.msg",
                root / "robotics/aeronet_ros2_ws/src/aeronet_state_msgs/msg/RelativeStateObservation.msg",
                root / "robotics/aeronet_ros2_ws/src/aeronet_state_msgs/CMakeLists.txt",
                root / "robotics/aeronet_ros2_ws/src/aeronet_flight_control/CMakeLists.txt",
                root / "simulation/cpp/core/include/aeronet/estimation/covariance_intersection.hpp",
                root / "simulation/cpp/core/src/covariance_intersection.cpp",
                root / "robotics/aeronet_ros2_ws/src/aeronet_flight_control/launch/multi_uav_launch.py",
                root / "robotics/aeronet_ros2_ws/src/aeronet_flight_control/scripts/mekf_state_estimator_node.py",
                root / "robotics/aeronet_ros2_ws/src/aeronet_flight_control/src/mekf state estimator node.cpp",
                root / "aerospace/estimation/mekf_se3.py",
                root / "robotics/gazebo/run_multi_uav_sitl.py",
                world,
                bridge_config,
            )
        },
        "source_tree_changes_present": bool(git_output(
            root, "status", "--short", "--", "simulation/cpp/core",
            "robotics/aeronet_ros2_ws/src/aeronet_flight_control",
            "robotics/aeronet_ros2_ws/src/aeronet_state_msgs",
            "aerospace/estimation/mekf_se3.py", "robotics/gazebo/run_multi_uav_sitl.py")),
        "software_versions": {
            "python": sys.version.split()[0],
            "numpy": np.__version__,
            "ros_distro": os.environ.get("ROS_DISTRO", "unknown"),
            "gazebo_sim": version_output("gz", "sim", "--version"),
            "gcc": version_output("g++", "--version"),
        },
        "ros_domain_id": int(domain), "requested_simulation_duration_s": args.duration,
        "observed_simulation_time_s": recorder.sim_time if recorder else 0.0,
        "wall_duration_s": time.monotonic() - started,
        "process_shutdown_timeout_s": args.shutdown_timeout,
        "sensor_seed": args.seed,
        "mission_profile": args.mission, "cbf_enabled": not args.no_cbf,
        "controller_state_source": args.controller_state_source,
        "remote_fusion_enabled": not args.no_remote_fusion,
        "network_enabled": not args.no_network,
        "network": {"topology": args.topology, "packet_loss_probability": args.loss, "latency_ms": args.latency_ms,
                    "bandwidth_bytes_per_s_per_link": args.bandwidth, "partition_start_s": args.partition_start,
                    "partition_duration_s": args.partition_duration, "seed": args.seed},
        "sample_counts_by_stream_and_agent": recorder.counts if recorder else {},
        "telemetry_rows": len(recorder.rows) if recorder else 0,
        "state_estimate_records": len(recorder.state_records) if recorder else 0,
        "relative_observation_records": len(recorder.relative_records) if recorder else 0,
        "camera_frames": recorder.frames if recorder else 0, "video_exit_code": video_exit,
        "process_exit_codes": exits,
        "telemetry_csv": "data/fleet_telemetry.csv", "network_events_csv": "data/network_events.csv",
        "controller_wrench_csv": "data/controller_wrench.csv",
        **typed_paths,
        "camera_times_csv": "data/camera_frame_times.csv", "video": "video/arena_overview.mp4",
    }
    goals = {
        "ring_waypoints": [(0.0, 2.5), (0.0, -2.5), (-2.5, 0.0), (2.5, 0.0)],
        "ring_hover": [(-2.5, 0.0), (2.5, 0.0), (0.0, -2.5), (0.0, 2.5)],
        "radial_outbound": [(-3.4, 0.0), (3.4, 0.0), (0.0, -3.4), (0.0, 3.4)],
    }[args.mission]
    metrics = []
    for agent, (goal_x, goal_y) in enumerate(goals):
        agent_rows = [row for row in (recorder.rows if recorder else []) if int(row[1]) == agent and row[0] >= max(0.0, args.duration - 1.0)]
        if agent_rows:
            px = float(np.mean([float(row[2]) for row in agent_rows]))
            py = float(np.mean([float(row[3]) for row in agent_rows]))
            pz = float(np.mean([float(row[4]) for row in agent_rows]))
            error = float(np.hypot(px - goal_x, py - goal_y))
        else:
            px = py = pz = error = None
        metrics.append({"agent_id": agent, "goal_x_m": goal_x, "goal_y_m": goal_y,
                        "final_window_mean_x_m": px, "final_window_mean_y_m": py,
                        "final_window_mean_altitude_m": pz, "horizontal_goal_error_m": error,
                        "goal_reached": bool(error is not None and error <= 0.5 and 0.9 <= pz <= 1.5)})
    manifest["mission_metrics"] = metrics
    manifest["mission_success_criteria"] = {
        "final_window_s": 1.0, "horizontal_goal_error_max_m": 0.5,
        "altitude_range_m": [0.9, 1.5], "all_agents_must_pass": True,
    }
    mission_complete = bool(
        recorder and recorder.sim_time >= args.duration and all(v == 0 for v in exits.values())
        and all(metric["goal_reached"] for metric in metrics)
    )
    manifest["result_status"] = "completed" if mission_complete else "mission_failure"
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    checksum_lines = []
    for file in sorted(p for p in out.rglob("*") if p.is_file() and p.name != "checksums.sha256"):
        checksum_lines.append(f"{sha256(file)}  {file.relative_to(out)}")
    (out / "checksums.sha256").write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(out), "status": manifest["result_status"], "sim_time_s": recorder.sim_time if recorder else 0.0,
                      "rows": len(recorder.rows) if recorder else 0, "camera_frames": recorder.frames if recorder else 0, "process_exit_codes": exits}, indent=2))
    return 0 if mission_complete else 1


if __name__ == "__main__":
    raise SystemExit(main())
