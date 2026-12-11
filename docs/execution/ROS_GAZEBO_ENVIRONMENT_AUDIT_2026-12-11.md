# ROS 2 and Gazebo environment audit

**Date:** 2026-12-11
**Record:** ASJ

## Host findings

The active Linux host is Ubuntu 26.04.1. `ros2`, `gz`, `colcon`, `cmake`,
`pkg-config`, Eigen headers and `/opt/ros` are absent. Windows `where.exe`
also found no ROS 2, Gazebo, colcon or CMake executables. The host has GCC
15.2.0. Installing CMake and Eigen with `apt-get install` failed because the
session has no root privileges. No host files were changed by that attempt.

The official Gazebo compatibility page recommends Ubuntu 24.04, ROS 2 Jazzy
and Gazebo Harmonic for this pairing. Ubuntu 26.04 is outside that tested
pairing. Sources: [Gazebo ROS installation and compatibility table](https://gazebosim.org/docs/harmonic/ros_installation/)
and [Gazebo platform guidance](https://gazebosim.org/docs/harmonic/).

## Isolated build environment

Docker Engine 29.9.2 is available. The pinned base image
`ros:jazzy-ros-base@sha256:c7f97b40c5f31c00622bad14535a1fda6cc4d650f3c4c1b21e898cb68e68f75c`
was pulled successfully. A project Dockerfile installs CMake, Ninja, Eigen,
colcon, rosdep and the Jazzy `ros_gz` integration packages:
`docker/ros_jazzy_harmonic/Dockerfile`.

The image built successfully as `aeronet-jazzy-harmonic` from the digest-pinned
base. The installed versions recorded in
`outputs/build_environment/tool_versions.txt` include ROS 2 Jazzy, Gazebo Sim
8.15.0, Eigen 3.4.0 and `ros-jazzy-ros-gz` 1.0.25. APT package versions are
not pinned in the Dockerfile, so a future rebuild may resolve newer repository
packages.

## Required in-container acceptance checks

1. Build `simulation/cpp/core` in Release mode: passed, 39 build steps; all
   seven CTest targets passed. Full transcript:
   `outputs/build_environment/native_cpp_verification.log`.
2. Build `aeronet_flight_control` with colcon: passed. Transcript:
   `outputs/build_environment/ros_colcon_build.log`.
3. Rebuild in a single ephemeral container and resolve installed ROS
   executables with `ros2 pkg executables`; passed. Six executables were
   registered, including `mekf_state_estimator_node` and
   `se3_flight_controller_node`. See
   `outputs/build_environment/ros_install_lookup.log`.
   A separate bounded startup registered `/aeronet_se3_flight_controller`
   in the ROS graph; see `outputs/build_environment/ros_graph_smoke_retry.log`.
4. `gz sdf -k` accepted the flight arena, multi-UAV arena and generated RMIT
   world. The multi-UAV world ran headlessly for the 12-second bounded check;
   the process was stopped by the expected timeout. Logs are in
   `outputs/build_environment/sdf_parse.log` and
   `outputs/build_environment/gazebo_headless_startup.log`.
5. Tool versions and exact command logs are retained under
   `outputs/build_environment/`.

This validates compilation, registered unit tests, SDF parsing and bounded
headless world startup. It does not establish an end-to-end ROS/Gazebo mission,
validate vehicle physics against measured aircraft data, or demonstrate that
multi-agent estimation messages change receiving estimates. Those remain
separate integration and physical-model validation requirements. The host
itself remains without native ROS/Gazebo installations; the reproducible
execution environment is container-based.

An initial ROS graph smoke command had incorrect shell job grouping and ran
the lookup before an install space existed. The failed trace is retained as
`outputs/build_environment/ros_graph_smoke.log`; the corrected sequential
command passed as recorded above.
