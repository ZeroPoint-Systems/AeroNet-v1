from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


AGENTS = (
    {"id": 0, "start": (-2.5, 0.0), "goal": (0.0, 2.5), "mass": 0.792,
     "inertia": (0.0030361626154343435, 0.0026361626154343433, 0.005347956544)},
    {"id": 1, "start": (2.5, 0.0), "goal": (0.0, -2.5), "mass": 1.270,
     "inertia": (0.006036162615434344, 0.005536162615434344, 0.010047956544)},
    {"id": 2, "start": (0.0, -2.5), "goal": (-2.5, 0.0), "mass": 0.792,
     "inertia": (0.0030361626154343435, 0.0026361626154343433, 0.005347956544)},
    {"id": 3, "start": (0.0, 2.5), "goal": (2.5, 0.0), "mass": 1.270,
     "inertia": (0.006036162615434344, 0.005536162615434344, 0.010047956544)},
)
MISSIONS = {
    "ring_waypoints": ((0.0, 2.5), (0.0, -2.5), (-2.5, 0.0), (2.5, 0.0)),
    "ring_hover": ((-2.5, 0.0), (2.5, 0.0), (0.0, -2.5), (0.0, 2.5)),
    "radial_outbound": ((-3.4, 0.0), (3.4, 0.0), (0.0, -3.4), (0.0, 3.4)),
}


def generate_launch_description():
    arguments = [
        DeclareLaunchArgument("network_topology", default_value="ring"),
        DeclareLaunchArgument("mission", default_value="ring_waypoints"),
        DeclareLaunchArgument("controller_state_source", default_value="estimated"),
        DeclareLaunchArgument("enable_cbf", default_value="true"),
        DeclareLaunchArgument("enable_remote_fusion", default_value="true"),
        DeclareLaunchArgument("enable_relative_sensor", default_value="true"),
        DeclareLaunchArgument("enable_remote_ci", default_value="true"),
        DeclareLaunchArgument("relative_sensor_node_count", default_value="4"),
        DeclareLaunchArgument("remote_ci_node_count", default_value="4"),
        DeclareLaunchArgument("enable_network", default_value="true"),
        DeclareLaunchArgument("packet_loss_probability", default_value="0.0"),
        DeclareLaunchArgument("latency_ms", default_value="0.0"),
        DeclareLaunchArgument("bandwidth_bytes_per_s", default_value="0.0"),
        DeclareLaunchArgument("partition_start_s", default_value="-1.0"),
        DeclareLaunchArgument("partition_duration_s", default_value="0.0"),
        DeclareLaunchArgument("network_seed", default_value="7"),
        DeclareLaunchArgument("sensor_seed", default_value="7"),
        DeclareLaunchArgument("network_telemetry_path", default_value="/tmp/aeronet_network_events.csv"),
    ]
    def launch_nodes(context):
        mission_name = LaunchConfiguration("mission").perform(context)
        if mission_name not in MISSIONS:
            raise RuntimeError(f"unsupported multi-UAV mission: {mission_name}")
        state_source = LaunchConfiguration("controller_state_source").perform(context)
        if state_source not in ("estimated", "truth"):
            raise RuntimeError("controller_state_source must be 'estimated' or 'truth'")
        use_cbf = LaunchConfiguration("enable_cbf").perform(context).lower() in ("1", "true", "yes")
        use_remote_fusion = LaunchConfiguration("enable_remote_fusion").perform(context).lower() in ("1", "true", "yes")
        use_relative_sensor = LaunchConfiguration("enable_relative_sensor").perform(context).lower() in ("1", "true", "yes")
        use_remote_ci = LaunchConfiguration("enable_remote_ci").perform(context).lower() in ("1", "true", "yes")
        relative_sensor_node_count = int(LaunchConfiguration("relative_sensor_node_count").perform(context))
        remote_ci_node_count = int(LaunchConfiguration("remote_ci_node_count").perform(context))
        sensor_seed = int(LaunchConfiguration("sensor_seed").perform(context))
        if not 0 <= relative_sensor_node_count <= len(AGENTS) or not 0 <= remote_ci_node_count <= len(AGENTS):
            raise RuntimeError("fusion node counts must lie between zero and the fleet size")
        if not 0 <= sensor_seed <= 2_147_480_000:
            raise RuntimeError("sensor_seed must be a non-negative 32-bit seed")
        use_network = LaunchConfiguration("enable_network").perform(context).lower() in ("1", "true", "yes")
        nodes = []
        for agent, goal in zip(AGENTS, MISSIONS[mission_name]):
            agent = {**agent, "goal": goal}
            index = agent["id"]
            prefix = f"/uav_{index}"
            common_sensor = {"use_sim_time": True, "sigma_position_m": 0.005,
                             "sigma_attitude_rad": 0.005}
            nodes.extend([
                Node(package="aeronet_flight_control", executable="imu_sensor_node",
                     namespace=f"uav_{index}", name=f"imu_sensor_{index}", output="screen",
                     parameters=[{"use_sim_time": True, "input_topic": f"{prefix}/imu",
                                  "output_topic": f"{prefix}/imu/measured",
                                  "sigma_gyro_radps": 0.005, "sigma_accel_mps2": 0.05,
                                  "gyro_bias_walk": 1e-4, "accel_bias_walk": 5e-4,
                                  "seed": sensor_seed + 1000 + index}]),
                Node(package="aeronet_flight_control", executable="mocap_sensor_node",
                     namespace=f"uav_{index}", name=f"mocap_sensor_{index}", output="screen",
                     parameters=[{**common_sensor, "truth_topic": f"{prefix}/odom",
                                  "measurement_topic": f"{prefix}/mocap/pose",
                                  "seed": sensor_seed + 2000 + index}]),
                Node(package="aeronet_flight_control", executable="barometer_sensor_node",
                     namespace=f"uav_{index}", name=f"barometer_sensor_{index}", output="screen",
                     parameters=[{"use_sim_time": True, "truth_topic": f"{prefix}/odom",
                                  "measurement_topic": f"{prefix}/barometer",
                                  "pressure_noise_std_pa": 1.5,
                                  "bias_random_walk_pa_per_sqrt_s": 0.05,
                                  "seed": sensor_seed + 3000 + index}]),
                Node(package="aeronet_flight_control", executable="mekf_state_estimator_node",
                     namespace=f"uav_{index}", name=f"state_estimator_{index}", output="screen",
                     parameters=[{**common_sensor, "imu_topic": f"{prefix}/imu/measured",
                                  "pose_topic": f"{prefix}/mocap/pose",
                                  "barometer_topic": f"{prefix}/barometer",
                                  "output_topic": f"{prefix}/estimated_odom",
                                  "vehicle_id": f"uav_{index}",
                                  "sigma_gyro_radps": 0.005, "sigma_accel_mps2": 0.05,
                                  "barometer_bias_random_walk_pa_per_sqrt_s": 0.05}]),
                Node(package="aeronet_flight_control", executable="se3_flight_controller_node",
                     namespace=f"uav_{index}", name=f"flight_controller_{index}", output="screen",
                     parameters=[{
                         "use_sim_time": True,
                         "odom_topic": f"{prefix}/{'estimated_odom' if state_source == 'estimated' else 'odom'}",
                         "imu_topic": f"{prefix}/imu/measured",
                         "motor_topic": f"{prefix}/command/motor_speed",
                         "wrench_topic": f"{prefix}/wrench_cmd",
                         "local_rx_topic": f"{prefix}/local_rx",
                         "mass": agent["mass"], "ixx": agent["inertia"][0],
                         "iyy": agent["inertia"][1], "izz": agent["inertia"][2],
                         "wc_pos": 2.8, "wc_att": 12.0, "rate_hz": 250.0,
                         "arm_xy": 0.15556, "k_thrust": 8.54858e-6,
                         "c_torque": 0.016, "max_motor_rad_s": 1100.0,
                         "multi_agent_mode": True, "enable_cbf": use_cbf, "hover_z": 1.2,
                         "goal_x": agent["goal"][0], "goal_y": agent["goal"][1],
                         "r_safe_eff": 1.4, "cbf_gain": 2.5,
                         "state_timeout_s": 0.2,
                     }]),
            ])

            if use_remote_fusion and use_remote_ci and index < remote_ci_node_count:
                nodes.append(
                    Node(package="aeronet_flight_control", executable="remote_state_ci_node",
                         namespace=f"uav_{index}", name=f"remote_state_ci_{index}", output="screen",
                         parameters=[{"use_sim_time": True, "vehicle_id": f"uav_{index}",
                                      "own_state_topic": f"{prefix}/state_estimate",
                                      "remote_state_topic": f"{prefix}/remote_state_rx",
                                      "relative_observation_topic": f"{prefix}/relative_state_rx",
                                      "fused_state_topic": f"{prefix}/fused_remote_estimate",
                                      "control_remote_topic": f"{prefix}/local_rx",
                                      "max_pair_skew_s": 0.05, "max_source_age_s": 0.5,
                                      "acceleration_spectral_density": 0.25}]))

        if use_remote_fusion and use_relative_sensor and relative_sensor_node_count > 0:
            nodes.append(Node(
                package="aeronet_flight_control", executable="relative_state_sensor_node",
                name="relative_state_sensor_fleet", output="screen",
                parameters=[{"use_sim_time": True, "vehicle_count": len(AGENTS),
                             "observer_count": relative_sensor_node_count,
                             "seed": sensor_seed + 4000,
                             "position_sigma_m": 0.03, "velocity_sigma_mps": 0.10,
                             "max_range_m": 30.0, "rate_hz": 20.0,
                             "output_topic_prefix": "/uav_"}]))

        if use_network:
            nodes.append(Node(
                package="aeronet_flight_control", executable="aeronet_network_emulator_node",
                name="aeronet_network_emulator", output="screen",
                parameters=[{
                    "use_sim_time": True, "agent_count": len(AGENTS),
                    "topology": LaunchConfiguration("network_topology"),
                    "packet_loss_probability": LaunchConfiguration("packet_loss_probability"),
                    "latency_ms": LaunchConfiguration("latency_ms"),
                    "bandwidth_bytes_per_s": LaunchConfiguration("bandwidth_bytes_per_s"),
                    "partition_start_s": LaunchConfiguration("partition_start_s"),
                    "partition_duration_s": LaunchConfiguration("partition_duration_s"),
                    "seed": LaunchConfiguration("network_seed"),
                    "telemetry_path": LaunchConfiguration("network_telemetry_path"),
                    "publish_rate_hz": 20.0,
                }]))
        return nodes
    return LaunchDescription(arguments + [OpaqueFunction(function=launch_nodes)])
