# Typed state pathway and same-target covariance intersection

**Date:** 2026-12-11  
**Record:** ASJ  
**Evidence level:** implemented, built, process-tested and simulated; mission objective failed.

## Implemented pathway

`aeronet_state_msgs` defines `StateEstimate` and `RelativeStateObservation`.
Every state estimate identifies source and target vehicles, estimator, estimate
kind, validity, sequence number, data age, ENU frame, position in metres, velocity in
metres per second, row-major 6 by 6 covariance and provenance. The covariance
state order is `[p_E, p_N, p_U, v_E, v_N, v_U]`. Relative observations identify
observer and target and carry their own covariance and measurement-model label.

The local MEKF now publishes its own state using the typed interface. The
network emulator transmits those target-labelled states and emits them on a
remote-state topic; the received message remains explicitly a remote vehicle's
state. A simulated relative tracker forms an independent noisy relative
observation from Gazebo truth streams, with seeded additive Gaussian noise and
reported covariance. It does not publish truth as the measurement.

For each target, `remote_state_ci_node` constructs a second estimate of that
same target from the receiver's own state plus its relative observation. The
receiver state is propagated to the observation time, and the constructed
target estimate is propagated to the direct remote estimate time with a
constant-velocity model and white-acceleration process covariance. Fusion is
rejected unless target IDs agree, all inputs use the configured `world` frame,
the own-state/relative-observation skew is within 0.05 s, and measurements are
within their validity period and the configured 0.5 s maximum age. Covariance
matrices are checked for finiteness, symmetry and positive semidefiniteness;
small eigenvalues are floored at 1e-9 before the native CI routine requires a
positive-definite matrix.

The native covariance-intersection routine chooses a log-determinant-minimising
weight on a 201-point inclusive grid. Its output is published as a fused
remote-state estimate and converted to an Odometry message for the controller's
collision-avoidance input. The controller keys neighbours by `child_frame_id`
and ignores messages older than its configured state timeout. Own-state
control remains on the MEKF output.

The covariance addition used to form the relative-observation candidate
assumes independent local-estimator error and relative-sensor noise. CI then
handles unknown cross-correlation between that candidate and the direct
networked estimate. CI does not repair biased or inconsistent input estimates.
The relative tracker currently has a finite range and Gaussian position and
velocity noise; occlusion, missed detections and attitude-dependent sensor
geometry are not yet modelled.

## Verification

The exact ROS workspace build command, run from the repository root inside the
Jazzy/Harmonic container, was:

```sh
source /opt/ros/jazzy/setup.bash
colcon build --base-paths robotics/aeronet_ros2_ws/src \
  --build-base /aeronet-build/build --install-base /aeronet-build/install
```

Both `aeronet_state_msgs` and `aeronet_flight_control` built successfully.
The process-level test starts the compiled ROS node and publishes controlled
own-state, direct remote-state and relative-observation messages. It verifies
that compatible information changes the target estimate, mismatched frames
are rejected, and non-canonical frames are rejected. Result: **3 passed** in
`outputs/multi_aircraft_state_fusion/relative_sensor_fix_build_test.log`.

The first process test run exposed that agreement between two non-canonical
frames had not been ruled out; the receiver was tightened to require the
configured canonical frame. That initial failure remains in
`outputs/multi_aircraft_state_fusion/ci_integration_test.log`; the expanded
successful test is recorded separately.

## Gazebo failure record and current limit

The first 25 s four-aircraft Gazebo mission ran the real arena, ROS/Gazebo
bridges, four MEKFs, four controllers, typed network transport, telemetry
recorder and camera. It produced 6,012 fleet telemetry rows, 16,077 typed
state-estimate records, 5,750 network-event records, 474 actual camera frames,
an MP4 and an actual first-frame capture. The run used seed 4201, a ring
network, 10% packet loss, 80 ms fixed latency, 6,000 B/s per link and a 3 s
network partition beginning at simulation time 12 s. Total vehicle simulation
time was 100.128 vehicle-seconds; wall execution time was 98.6 s.

That run is a **mission failure**, not a successful CI demonstration. All four
relative tracker processes terminated because they assigned to the
read-only `rclpy.Node.subscriptions` property. Consequently, no relative
observations or fused estimates were recorded. Three aircraft ended near the
ground; one of four satisfied the configured final goal and altitude criteria.
The full negative result, logs, raw data, screenshot, video and checksums are
retained in `outputs/multi_aircraft_state_fusion/runs/20261211T121216290649Z/`.
The node property defect is fixed in source and the incremental build and
process tests pass. The second run, `20261211T122234776285Z`, used seed 4202
with the same impairment profile and ran for 25.024 simulation seconds. The
manifest records ROS 2 Jazzy, Gazebo Sim 8.15.0, Python 3.12.3 and NumPy 1.26.4.
All four relative trackers remained active. It recorded 5,786 relative
observations, 2,184 received remote-state samples, 5,107 fused-state samples,
7,205 fleet telemetry rows and 478 camera frames. Process exit codes were zero.
The source revision is `bed6b8398d21390e353d1925060e36d48e7f6966`; the manifest
also marks the source tree as modified and contains source-file checksums.

`robotics/gazebo/analyse_state_fusion.py` time-aligns each recorded estimate
with target truth to within 30 ms and produces a per-target CSV, JSON summary,
and PNG/PDF comparison in the run's `analysis/` directory. Of the valid
records, 2,127 direct remote-state estimates and 5,030 fused estimates were
matched. Six-state component RMSE was 0.3324 for direct remote estimates and
0.3058 for fused estimates. These are single-run, time-correlated simulated
diagnostics; they do not establish a statistically significant benefit or
general performance. Per-target results and methodology are in
`analysis/state_fusion_metrics.csv` and
`analysis/state_fusion_summary.json`.

The run is still a **mission failure**. All four vehicles descended to
approximately 0.05 m by 7 s and did not reach their commanded waypoints or
altitude. Logs record repeated rotor-allocation saturation, rejected
barometer measurements and large MoCap innovations. The mission acceptance
test therefore fails even though own-state, network, relative-observation and
same-target fusion topics were active. The complete run, including raw
observations, network events, process logs, screenshot, video, analysis and
checksums, is retained in
`outputs/multi_aircraft_state_fusion/runs/20261211T122234776285Z/`.

The arena uses simulated Gazebo geometry and is not a geographically grounded
campus environment. This evidence is software-in-the-loop simulation only;
no physical aircraft or sensors were tested.
