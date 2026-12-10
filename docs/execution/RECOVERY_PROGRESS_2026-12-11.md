# Antigrav recovery progress

**Date:** 11 December 2026

## Recovered C++ core

Located `/mnt/c/Users/Adil/Downloads/AeroNet Antigrav`, the Antigrav workspace
named by the existing session handover. It contains a C++20/Eigen numerical
core, C17 kernels, aerospace estimation and integration routines, plus a ROS 2
package and Gazebo assets. There is no `.git` repository in this workspace, so
its source revision and commit ancestry cannot be recovered. The original tree
was left unchanged.

Copied the C++ core and C kernels into `simulation/cpp/`, retaining upstream
relative paths and omitting compiled binaries. All recovered source checksums
pass against `simulation/cpp/SOURCE_PROVENANCE.sha256`. The copy is additive;
the Antigrav source remains intact.

Validation before copying:

- `cmake -S '/mnt/c/Users/Adil/Downloads/AeroNet Antigrav/core' -B /tmp/aeronet_antigrav_core_build -DCMAKE_BUILD_TYPE=Release` — configured successfully with GCC 13.3, CMake 3.28.3 and Eigen 3.4.0.
- `cmake --build /tmp/aeronet_antigrav_core_build --target aeronet_core --parallel 1` — static core built successfully.
- `cmake --build /tmp/aeronet_antigrav_core_build --target test_core test_core_comprehensive test_eigen_aerospace_core --parallel 1` — all three test executables built.
- `ctest --test-dir /tmp/aeronet_antigrav_core_build --output-on-failure` — 3/3 passed.

Primary-tree validation:

- `cmake -S simulation/cpp -B /tmp/aeronet_cpp_build -DCMAKE_BUILD_TYPE=Release && cmake --build /tmp/aeronet_cpp_build --parallel 1 && ctest --test-dir /tmp/aeronet_cpp_build --output-on-failure` — static and shared C++ libraries and four tests built; 4/4 CTest tests passed.
- `cd simulation/cpp && sha256sum -c SOURCE_PROVENANCE.sha256` — all 20 recovered source files matched.

The software includes numerical rigid-body, estimation and swarm primitives;
it does not yet constitute a validated multi-UAV aerospace simulator.

Next: build and run CTest from `simulation/cpp`, then reconcile the distinct
aircraft dynamics and ROS/Gazebo package as separate milestones. Preserve the
existing recorded SITL outputs and unresolved failures.

ASJ

## Recovered aerospace and ROS/Gazebo path

Recovered the Antigrav `aerospace/` package and
`robotics/aeronet_ros2_ws/src/aeronet_flight_control` into their domain paths.
Also recovered the package's Gazebo bridge configuration and worlds. The source
tree remains untouched; copied Python/ROS/Gazebo source and assets compared
equal to Antigrav (excluding Python bytecode caches). The aerospace suite passed
48 tests from the primary tree.

Built the active ROS 2 Jazzy package with:
`source /opt/ros/jazzy/setup.bash && colcon --log-base /tmp/aeronet_ros_build/log build --base-paths robotics/aeronet_ros2_ws/src --build-base /tmp/aeronet_ros_build/build --install-base /tmp/aeronet_ros_build/install --parallel-workers 2 --event-handlers console_direct+`
The C++ controller and four sensor/estimator executables installed successfully.

Ran `robotics/rmit/run_rmit_sitl.py` with ROS domain 118, the new install,
`AERONET_SITL_WALL_TIMEOUT_S=180`, and the existing `generated_v5` campus world.
Run `outputs/rmit_bundoora_twin/runs/20261210T174312053912Z/` completed 14.508 s
simulated in 72.180 s wall time. All seven processes exited zero. It recorded
2,334 truth rows, 7,996 estimates, 3,399 IMU samples, 2,279 simulated MoCap
samples, 2,281 barometer samples, 6,872 rotor-joint rows and 284 camera frames.
The video is 1280x720 at 20 fps for 14.2 s; the run checksum sidecar verifies.
This verifies a simulated ROS/Gazebo data path, not physical vehicle fidelity.

The fixed camera currently frames a largely static scene and does not show the
aircraft clearly. Preserve this run as integration evidence; improve camera
placement/tracking before using it as presentation footage. The MoCap and
barometer sources are simulator-truth-derived, as recorded in the manifest.

ASJ

## C++ multirotor dynamics

Added `aeronet::vehicles::MultirotorModel` on the recovered C++ SE(3) stepper.
It accepts explicit mass, inertia and rotor parameters; computes vertical rotor
thrust and arm/reaction moments; and advances each motor with an exact
first-order update using separate rise and fall time constants. Four- and
six-rotor symmetric configurations, single-rotor wrench signs, hover, motor
rise/fall and invalid time-step handling are covered.

Validation: `cmake --build /tmp/aeronet_cpp_build --parallel 1` completed and
`ctest --test-dir /tmp/aeronet_cpp_build --output-on-failure` passed 5/5 tests.
The constants in the new unit test are synthetic analytical fixtures, not
aircraft calibration. Aerodynamic drag, a control allocator and validation
against Gazebo or measured aircraft data remain outstanding.

ASJ
