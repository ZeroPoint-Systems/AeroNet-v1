from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node


def generate_launch_description():
    share = Path(get_package_share_directory("aeronet_flight_control"))
    world = LaunchConfiguration("world")
    world_default = str(share / "worlds" / "aeronet_multi_uav_arena.sdf")
    bridge_config = str(share / "gazebo_config" / "ros_gz_multi_bridge.yaml")
    multi_launch = str(share / "launch" / "multi_uav_launch.py")
    argument_defaults = {
        "world": world_default,
        "network_topology": "ring",
        "mission": "ring_waypoints",
        "enable_cbf": "true",
        "enable_remote_fusion": "true",
        "enable_network": "true",
        "packet_loss_probability": "0.0",
        "latency_ms": "0.0",
        "bandwidth_bytes_per_s": "0.0",
        "partition_start_s": "-1.0",
        "partition_duration_s": "0.0",
        "network_seed": "7",
        "network_telemetry_path": "/tmp/aeronet_network_events.csv",
    }
    return LaunchDescription([
        *(DeclareLaunchArgument(key, default_value=value)
          for key, value in argument_defaults.items()),
        ExecuteProcess(
            cmd=["gz", "sim", "-r", "-s", world],
            output="screen",
            name="gazebo_harmonic_server",
        ),
        Node(
            package="ros_gz_bridge",
            executable="parameter_bridge",
            name="aeronet_gazebo_ros_bridge",
            parameters=[{"config_file": bridge_config, "use_sim_time": True}],
            output="screen",
        ),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(multi_launch),
            launch_arguments={key: LaunchConfiguration(key)
                              for key in argument_defaults if key != "world"}.items(),
        ),
    ])
