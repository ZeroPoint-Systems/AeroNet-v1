# Robotics and Gazebo

This area contains ROS 2 control and sensor nodes, Gazebo worlds, and scripts
for closed-loop software-in-the-loop (SITL) experiments. It combines the
canonical tree's RMIT campus runners with the Antigrav ROS package and Gazebo
models. `recovery-map.md` records the source-by-source disposition;
`docs/execution/ROBOTICS_AUDIT.md` records model discrepancies and review
evidence.

## RMIT campus SITL

`aeronet_ros2_ws/src/aeronet_flight_control` builds the SE(3) controller and
installs the MoCap, IMU, barometer and multiplicative extended Kalman filter
nodes. `rmit/build_campus_world.py` extrudes selected OpenStreetMap footprints
into a flat-terrain scene. The world uses assumed building heights where map
tags are absent. Roads are visual context and are not collision geometry.
`rmit/run_rmit_sitl.py` launches Gazebo, the ROS-Gazebo bridge and the flight
stack, then records independently timestamped telemetry and camera frames.
Odometry pose is in `odom`; the `Odometry.twist` velocity columns are in the
`base_link` child frame, as specified by the bridge message, and are labelled
accordingly in the telemetry schema.

The retained record includes nine completed runs, each about 14.5 simulated
seconds, plus two incomplete attempts. Five runs form a fixed-condition sensor
seed sweep. Their profile checks passed, but the five-seed intervals are
descriptive only. The logs contain an unexplained initial velocity transient.
These results demonstrate a configured simulation run; they do not validate
the vehicle or sensor models against physical measurements. See
[`outputs/rmit_bundoora_twin/PROVENANCE.md`](../outputs/rmit_bundoora_twin/PROVENANCE.md)
and the campaign report for scope and data paths.

## Build and reproduce

The recovered package targets ROS 2 Jazzy and Gazebo Harmonic. Install those
systems and the package dependencies (`Eigen3` 3.4, `actuator_msgs`,
`ros_gz_interfaces`, and the Python packages listed in `requirements.txt`)
using the relevant platform instructions. From the repository root:

```sh
source /opt/ros/jazzy/setup.bash
colcon build --base-paths robotics/aeronet_ros2_ws/src \
  --build-base /tmp/aeronet-ros-build/build \
  --install-base /tmp/aeronet-ros-build/install
source /tmp/aeronet-ros-build/install/setup.bash
AERONET_CONTROLLER=/tmp/aeronet-ros-build/install/aeronet_flight_control/lib/aeronet_flight_control/se3_flight_controller_node \
  AERONET_CAMPUS_WORLD=outputs/rmit_bundoora_twin/generated_v5/rmit_bundoora.sdf \
  python3 robotics/rmit/run_rmit_sitl.py
```

The runner requires the installed controller and four sibling sensor/estimator
executables. It refuses to replace an existing run directory. A custom world
must keep its sibling `models/campus` resources together with the SDF. The
runner adds that model directory to `GZ_SIM_RESOURCE_PATH` and retains any
existing search paths. For analysis, use a new output directory:

```sh
python3 robotics/rmit/analyse_rmit_sitl.py \
  --run outputs/rmit_bundoora_twin/runs/RUN_ID \
  --scene outputs/rmit_bundoora_twin/generated_v5 \
  --output outputs/rmit_bundoora_twin/analysis/analysis_RUN_ID
```

The five-replicate sensor-seed runner requires the same built controller and
an unused campaign directory. It takes several minutes on the recorded
configuration:

```sh
AERONET_CONTROLLER=/tmp/aeronet-ros-build/install/aeronet_flight_control/lib/aeronet_flight_control/se3_flight_controller_node \
  python3 robotics/rmit/run_sensor_noise_campaign.py \
  --output outputs/rmit_bundoora_twin/campaigns/sensor_seed_reproduction_001
MPLCONFIGDIR=/tmp/aeronet-matplotlib python3 robotics/rmit/analyse_sensor_noise_campaign.py \
  --campaign outputs/rmit_bundoora_twin/campaigns/sensor_seed_reproduction_001
```

The integrity helpers are imported by the runners. To verify a run, call
`verify_checksum_sidecar(Path("outputs/rmit_bundoora_twin/runs/RUN_ID"))` from
Python. Current build artifacts record a successful ROS build and Gazebo
execution, but this checkout environment does not include ROS or Gazebo; the
portable mesh-resource rewrite therefore still needs a clean simulator run.

## Other prototypes

`gazebo/` contains a multi-UAV builder, bridge configurations, telemetry
alignment utilities and closed-loop test runner recovered from Antigrav.
These are source prototypes, not validated multi-aircraft integration.
`rmit/` holds the campus build, capture, analysis and campaign scripts.
The motor-step experiment and wind/timestep scripts have retained outputs and
reports under `outputs/gazebo_motor_response/` and
`outputs/quadrotor_physics_campaign/`. The Python-only aerospace models they call are documented under
[`aerospace`](../aerospace/README.md).
