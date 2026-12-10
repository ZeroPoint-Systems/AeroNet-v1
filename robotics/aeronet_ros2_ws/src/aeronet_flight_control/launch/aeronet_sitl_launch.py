import json
from pathlib import Path

from launch import LaunchDescription
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    manifest = Path(get_package_share_directory("aeronet_flight_control")) / "config" / "quadrotor_x500.json"
    airframe = json.loads(manifest.read_text(encoding="utf-8"))
    propulsion = airframe["propulsion"]
    derived = airframe["derived_simulator_assembly"]
    inertia = derived["inertia_at_com_kg_m2"]
    sensor_parameters = {
        "use_sim_time": True,
        "sigma_position_m": 0.005,
        "sigma_attitude_rad": 0.005,
    }
    return LaunchDescription([
        Node(
            package="aeronet_flight_control",
            executable="imu_sensor_node",
            name="aeronet_imu_sensor",
            output="screen",
            parameters=[{
                "use_sim_time": True,
                "sigma_gyro_radps": 0.005,
                "sigma_accel_mps2": 0.05,
            }],
        ),
        Node(
            package="aeronet_flight_control",
            executable="mocap_sensor_node",
            name="aeronet_mocap_sensor",
            output="screen",
            parameters=[sensor_parameters],
        ),
        Node(
            package="aeronet_flight_control",
            executable="barometer_sensor_node",
            name="aeronet_barometer_sensor",
            output="screen",
            parameters=[{
                "use_sim_time": True,
                "pressure_noise_std_pa": 1.5,
                "bias_random_walk_pa_per_sqrt_s": 0.05,
                "seed": 23,
            }],
        ),
        Node(
            package="aeronet_flight_control",
            executable="mekf_state_estimator_node",
            name="aeronet_mekf_state_estimator",
            output="screen",
            parameters=[{
                **sensor_parameters,
                "sigma_gyro_radps": 0.005,
                "sigma_accel_mps2": 0.05,
                "barometer_bias_random_walk_pa_per_sqrt_s": 0.05,
            }],
        ),
        Node(
            package="aeronet_flight_control",
            executable="se3_flight_controller_node",
            name="aeronet_se3_flight_controller",
            output="screen",
            parameters=[{
                "use_sim_time": True,
                "odom_topic": "/aeronet/estimated_odom",
                "imu_topic": "/aeronet/imu",
                "mass": derived["mass_kg"],
                "wc_pos": 3.0,
                "wc_att": 12.0,
                "rate_hz": 250.0,
                "arm_xy": derived["arm_xy_m"],
                "k_thrust": propulsion["motor_constant_n_per_rad_s2"],
                "c_torque": propulsion["moment_constant_nm_per_n"],
                "max_motor_rad_s": propulsion["maximum_motor_speed_rad_s"],
                "ixx": inertia[0][0],
                "iyy": inertia[1][1],
                "izz": inertia[2][2],
            }],
        )
    ])
