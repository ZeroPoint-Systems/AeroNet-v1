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

Five plots were then produced from the frame-aligned CSV: horizontal trajectory,
altitude tracking, position error, estimated speed and four rotor-joint speeds.
Each is exported as PNG and SVG. A figure manifest hashes the source CSV,
generator and ten exports. The plots describe one simulation and contain no
statistical uncertainty intervals.

ASJ

## Frame-synchronous flight overlay

Added a renderer for the retained 14.4 s Gazebo camera run. It uses recorded
simulation-frame times, aligns truth, estimated state and motor speeds, writes
one telemetry row per frame, and leaves telemetry blank when the stream does
not cover a frame. The source recording remains unchanged. The generated
instrumented video has 288 frames at 20 fps, three PNG stills and a manifest
with source/output hashes. A visual check of the mid-flight frame shows the
quadrotor, telemetry panel and shadow.

The source has duplicated estimator and motor timestamps (234 and 126 rows);
the renderer records and averages those groups before interpolation. The first
camera frame precedes the first estimate by 2 ms, so the output marks its state
unavailable. This documents the processing convention but does not provide an
independent synchronisation validation. The camera remains fixed, the campus
buildings are distant, and the run has no network telemetry.

ASJ

## Native wrench allocator and measured output

Implemented a C++ bounded weighted least-squares allocator over squared rotor
speeds, with requested/achieved wrench, residual, iteration, convergence and
saturation fields. Added an executable deterministic quadrotor/hexacopter
sweep and CSV-derived PNG/SVG figures. The fixed analytical coefficients and
geometry are synthetic fixtures.

Validation: `cmake --build /tmp/aeronet_cpp_build --parallel 1` passed;
`ctest --test-dir /tmp/aeronet_cpp_build --output-on-failure` passed 6/6;
the executable produced 54 commands, all converged, with maximum wrench
residual 5.49e-9 and no saturation in the prescribed grid. The initial unscaled
run failed convergence on 36/54 commands and is retained in
`outputs/native_multirotor/failed_runs/`. The first figure attempt exposed an
installed Matplotlib API mismatch; the plotting script was corrected and all
four exports were generated. No flight dynamics or physical validation is
claimed.

ASJ

## Campus camera framing and clean shutdown

The 14.508 s run in `20261210T174312053912Z` exposed a camera-framing defect:
284 frames were recorded, but the view was static and did not show the UAV. A
separate trial used the multi-UAV arena's close camera pose. Its 14.502 s mission
completed and showed the UAV, but Gazebo required more than the previous 12 s
shutdown allowance and was killed with status -9. That failed run is preserved
as `20261210T175420418410Z`; its exact SDF is
`outputs/rmit_bundoora_twin/camera_trials/world_pose_trial_domain119.sdf`.

Backed up `build_campus_world.py` and `run_rmit_sitl.py` to `/tmp` before
editing; source and backup SHA-256 values matched (`64604ab7...a5dfd3` and
`0dd142ec...32a436`). The builder now accepts a static local XYZ/RPY camera
pose and records it in the world manifest. The Gazebo shutdown wait is 30 s.
Generated `outputs/rmit_bundoora_twin/generated_v6/` from the retained OSM
extract. It retains 37 footprints, 934 road/path visual segments, and its SDF
parses successfully. Every generated world file passes its `SHA256SUMS`.

The follow-up SITL run `20261210T175933500706Z` completed 14.502 s simulated
in 85.407 s wall time. All seven processes exited zero. It recorded 2,364
truth rows and 288 camera frames. The 1280x720, 20 fps recording is 14.4 s;
the UAV is visible with distant building geometry, and the run sidecar verifies.
This is a better instrumented single-UAV presentation view, not a campus-scale
or multi-camera visualisation. The image still lacks a telemetry overlay.

Validation commands:

- `python3 -B -c 'import ast; from pathlib import Path; ast.parse(Path("robotics/rmit/build_campus_world.py").read_text()); ast.parse(Path("robotics/rmit/run_rmit_sitl.py").read_text())'` — both edited scripts parsed.
- `python3 -B robotics/rmit/build_campus_world.py --osm outputs/rmit_bundoora_twin/source/openstreetmap_bundoora.xml --output outputs/rmit_bundoora_twin/generated_v6` — world generated.
- `gz sdf -k outputs/rmit_bundoora_twin/generated_v6/rmit_bundoora.sdf` — SDF accepted.
- `source /opt/ros/jazzy/setup.bash && source /tmp/aeronet_ros_build/install/setup.bash && AERONET_CAMPUS_WORLD=outputs/rmit_bundoora_twin/generated_v6/rmit_bundoora.sdf ROS_DOMAIN_ID=120 ROS_LOG_DIR=/tmp/aeronet_camera_final_logs AERONET_CONTROLLER=/tmp/aeronet_ros_build/install/aeronet_flight_control/lib/aeronet_flight_control/se3_flight_controller_node AERONET_SITL_WALL_TIMEOUT_S=180 python3 robotics/rmit/run_rmit_sitl.py` — 14.502 s simulated; all seven processes exited zero.
- `cd outputs/rmit_bundoora_twin/generated_v6 && sha256sum -c SHA256SUMS` and `cd outputs/rmit_bundoora_twin/runs/20261210T175933500706Z && sha256sum -c SHA256SUMS` — all listed files verified.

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
