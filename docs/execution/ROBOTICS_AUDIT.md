# Aircraft, robotics and Gazebo audit note

**Date:** 9 December 2026  
**Method:** Read-only inspection of the Antigrav Python, aerospace, Gazebo and
ROS 2 sources; clean ROS package build; Gazebo Harmonic SDF checks and a brief
headless world start. A separate reviewer inspected the same engineering scope.

## Verified implementation

- `aerospace/multirotor/quadrotor_6dof.py` integrates a four-rotor rigid body
  with ENU position, rotation matrix, angular velocity, gravity, actuator
  allocation, motor lag and linear/quadratic aerodynamic drag. The current
  implementation now accepts ENU wind velocity and computes drag from
  air-relative velocity. Existing analytical hover, free-fall and tracking
  tests pass; the added wind test is software/numerical evidence only.
- `aerospace/actuators/motor_dynamics.py` has an X-frame four-motor allocation
  matrix, per-rotor thrust clipping and first-order response. The motor update
  uses forward Euler while vehicle state uses RK4; no step-size convergence
  study has been run.
- The ROS 2 Jazzy package built in an isolated `/tmp` workspace, and its
  executable was found by `ros2 pkg executables`. Both arena SDF files parse in
  Gazebo Sim 8.15.0. A brief headless start loaded the motor systems after
  deprecated tags were replaced with `actuator_number` and explicit
  `motorType=velocity`.

## Model separation and parameter parity

- The inspected sources contain no six-rotor dynamics/allocation and no
  fixed-wing flight model. The Gazebo detailed-model builder hard-codes four
  rotor definitions, including for the heavier relay configuration. Its
  description therefore overstates the number of distinct aircraft platforms.
- Python quadrotor defaults use a mass of 0.772 kg and arm length 0.175 m.
  The Gazebo base link is 0.772 kg plus four 0.005 kg rotor links, giving
  0.792 kg total before any other omitted component mass. Gazebo arm geometry
  is 0.22 m corner-to-corner, with rotor x/y offsets of 0.15556 m. The ROS
  controller uses 0.792 kg and 0.15556 m arm offsets. Python thrust constants
  and force limits also differ from the Gazebo/ROS motor constants. No single
  parameter manifest currently reconciles these models.
- Gazebo rotor links add mass and inertia away from the centre of gravity, but
  the ROS controller's diagonal inertia values do not include a demonstrated
  parallel-axis calculation. A parameter-matched Python/Gazebo comparison is
  therefore not yet meaningful.

## Control and data-capture limitations

- ROS trajectory set-points calculate position and velocity from cubic smooth
  steps but set reference acceleration to zero during those segments. The
  feed-forward acceleration is consequently absent.
- The multi-agent avoidance term is described in source comments as a CBF, but
  inspection shows a clipped heuristic acceleration rather than a constrained
  optimisation or demonstrated forward-invariance guarantee. Neighbour
  timestamps are stored but are not used to reject stale messages.
- The SITL capture script combines most-recent IMU, motor and wrench values
  with odometry rows without retaining the individual source timestamps. It
  also uses fixed output locations and invokes FFmpeg with overwrite enabled;
  it was not run during this audit.
- The inspected Gazebo model publishes IMU and odometry. A connected GNSS,
  barometer, magnetometer, airspeed suite and detailed battery model were not
  found in that world. The simplified Python battery voltage-sag model is not
  coupled to Gazebo's motor systems.
- A brief world start still emits an Ogre2 reserved visibility-mask warning.
  No rendered camera acceptance views were inspected.

## Required next engineering work

1. Establish one versioned aircraft parameter set; include all masses and
   inertias, actuator limits and coordinate frames, then verify its conversion
   into Python, SDF and ROS.
2. Validate hover, free fall, torque-free motion, actuator response, drag in
   still air and uniform wind, and timestep convergence against independent
   analytical cases.
3. Implement hexacopter allocation and dynamics separately from the quadrotor;
   implement fixed-wing aerodynamics and control surfaces as a different
   state-space model.
4. Derive trajectory acceleration and test it. Treat the avoidance term as a
   heuristic until its safety properties are established.
5. Preserve per-stream timestamps, give each run a unique output directory,
   and test the complete ROS/Gazebo data path before making integration claims.

## Evidence classification

Build: **verified**. SDF syntax and short headless startup: **verified**.
Quadrotor analytical tests: **software-tested**. Wind coupling: **numerically
tested**. Hexacopter and fixed-wing platforms: **not implemented in the
inspected sources**. Parameter parity, closed-loop Gazebo flight, sensor
realism, camera recording alignment and physical validation: **not
established**.

## RMIT SITL recovery follow-up — 10 December 2026

The canonical tree contains ten RMIT and motor-response scripts; Antigrav
contains the ROS 2 package and additional Gazebo models. The RMIT package
files match the copies embedded in the canonical motor-response source
snapshot. The ROS source was recovered into `robotics/aeronet_ros2_ws`, and
the canonical RMIT scripts and recorded output were recovered under
`robotics/rmit` and `outputs/rmit_bundoora_twin`.

Nine run manifests record approximately 14.5 simulated seconds each, with
zero exit codes for Gazebo, bridge, controller, estimator and sensor
processes. Five sensor-seed runs satisfy the campaign's profile criteria.
The retained analysis was independently rerun from the telemetry. The seed
campaign reports 0.02625 m mean 3D tracking RMSE and 0.00293 m time-aligned
estimator RMSE across five runs. These values describe the configured
simulation; they do not validate the model against a real vehicle. Two failed
attempts without manifests remain in the output tree.

Review of the Odometry message semantics found that the original CSV mislabeled
`twist` values as world-frame. The publisher config sets `child_frame_id` to
`base_link`; recovered CSV headers and manifests now identify body-frame
velocity. Numeric samples are unchanged. A 19.94 m/s vertical sample at t=0
is inconsistent with the adjacent position differences and remains under
investigation. It is retained in every run.

The scene builder now uses `pyproj` for EPSG:4326 to EPSG:7855 conversion and
writes model-relative campus mesh resources. A fresh build from the retained
OSM XML wrote 37 building footprints and 934 road/path visual segments. XML
parsing and all 74 mesh-resource paths passed checks in the new world. The
existing `generated_v4` world is malformed XML; its failed Gazebo log and
files are retained. The current execution image has neither ROS nor Gazebo,
so the recovered ROS workspace and portable resource rewrite have not been
rebuilt or launched here. The recorded earlier successful build and run logs
are historical evidence, not a current-environment rerun.

No high-fidelity, calibrated, or physical-validation claim follows from these
records. See `robotics/README.md`, `outputs/rmit_bundoora_twin/PROVENANCE.md`,
KD-003, KD-025 and KD-027.

## Motor-response and timestep recovery follow-up — 10 December 2026

The motor-response and Python wind/timestep output trees were recovered with
raw telemetry, source snapshots, results, figures and failed attempts. The
controlled four-rotor profile has 541 joint samples per rotor. Re-analysis
against the Python motor model gives zero-offset RMSEs of 7.92–13.42 rad/s;
a same-trace 2–3 ms offset reduces those values but cannot establish an
independent transport delay. The closed-loop capture has 6,802 raw joint rows;
6,800 samples per rotor fall in the comparison window, with 4.69–4.74 rad/s
model/joint RMSE. These are simulated results only.

The later wind campaign retained 52 runs, 156 s aggregate simulation time and
58,552 trajectory rows. The 1.25 ms trajectory is the numerical reference.
Its convergence is specific to the Python model and controller. A clean
post-processing replay exposed a missing output-directory creation; that
runner defect is fixed and the saved-data path now completes without another
simulation. KD-028 records the motor timing limitation and KD-029 records the
resolved post-processing defect.
