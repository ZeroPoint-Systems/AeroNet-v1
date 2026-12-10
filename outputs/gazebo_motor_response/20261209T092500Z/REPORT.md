# Gazebo motor response and rotor telemetry

**Run date:** 2026-12-09 (UTC)<br>
**Evidence level:** simulated; no physical aircraft or motor was measured.

## Result

Built the existing AeroNet ROS 2 Jazzy package against Gazebo Sim 8.15.0, ran
the closed-loop flight profile, and executed a separate 1.0 s controlled
four-rotor motor-step profile. The controlled run captured 541 Gazebo joint
samples and 211 command samples. Each rotor received a different sequence of
up and down steps. Gazebo and the ROS bridge exited with status 0.

The SDF sets `rotorVelocitySlowdownSim` to 10. The joint-state angular velocity
is therefore one tenth of the commanded motor-speed scale in this simulation.
The analysis multiplies the direction-normalised joint magnitude by the SDF
factor before comparing it with the command or Python actuator model. The raw
signed and magnitude joint measurements remain unchanged in the source CSV.

The Python `QuadrotorActuators` model uses 20 ms up and down constants. Against
the slowdown-corrected joint speeds, zero-offset RMSE for rotors 0–3 was 7.92,
8.22, 8.62 and 13.42 rad/s. A diagnostic grid fit of a fixed 2–3 ms time offset
reduced those residuals to 6.08, 4.94, 5.58 and 8.64 rad/s. This offset is fit
on the same run; it is a timing diagnostic, not an independent transport
latency measurement. The largest single-sample residual was 116.63 rad/s at a
step transition. The transition residuals show that command arrival and
physics/joint sampling are not exactly synchronous at the recorded timestamps.

The companion closed-loop SITL run recorded 6,802 joint-state samples over
14.514 s simulated time (22.314 s wall time). Its measured motor speeds, after
the SDF slowdown correction, differed from the Python-model replay by 4.69–
4.74 rad/s RMSE per rotor. Flight-profile results were 1.240 m mean hover
altitude, manoeuvre mean (1.018, 0.509) m and landing mean 0.050 m. The run also
retained 2,313 truth samples, 282 camera frames and separate command/joint
telemetry. These are simulated results from one condition, not flight
calibration or physical validation.

## Reproduction

The `source_snapshot/` directory contains the ROS package, Python aerospace
sources, world, bridge configuration and SITL runner copied read-only from the
Antigrav working tree. Rebuild in an isolated workspace:

```bash
source /opt/ros/jazzy/setup.bash
colcon --log-base /tmp/aeronet_motor_build_logs build \
  --base-paths "$PWD/source_snapshot/robotics/aeronet_ros2_ws/src" \
  --build-base /tmp/aeronet_motor_build \
  --install-base /tmp/aeronet_motor_install \
  --event-handlers console_direct+
```

Source the resulting install and run the controlled experiment. Use a free ROS
domain ID and a new output path:

```bash
source /tmp/aeronet_motor_install/setup.bash
ROS_DOMAIN_ID=86 python3 scripts/run_motor_step_experiment.py \
  --world source_snapshot/robotics/gazebo/worlds/aeronet_flight_arena.sdf \
  --bridge-config source_snapshot/robotics/gazebo/config/ros_gz_bridge.yaml \
  --output /tmp/aeronet_motor_step_reproduction
```

Analyse it with the source model:

```bash
MPLCONFIGDIR=/tmp/aeronet_motor_mpl python3 scripts/analyse_motor_response.py \
  --step-run /tmp/aeronet_motor_step_reproduction \
  --source-root source_snapshot \
  --output /tmp/aeronet_motor_step_analysis
```

The archived source snapshot was also rebuilt and the controlled step was
reproduced. The repeat retained 541 joint samples and 212 command samples with
the same four profiles. Zero-offset Python-model RMSE was 9.96–15.37 rad/s;
the same-run 4–5 ms diagnostic offset reduced it to 2.15–4.20 rad/s. The
profile and overall response reproduce, while the fitted time offset varies
between runs. This confirms that the current command and joint streams need
better clock/arrival alignment for tighter sample-by-sample validation. The
repeat is retained in `reproduction/`. The first reproduction attempt failed
because the archived world and bridge files were one directory level too high;
the layout was corrected, and the failure note is retained in
`failed_reproduction/`.

For the closed-loop comparison, run
`source_snapshot/robotics/gazebo/verify_closed_loop_sitl.py` after building,
with `AERONET_CONTROLLER`, `AERONET_MOCAP_SENSOR`,
`AERONET_STATE_ESTIMATOR`, `AERONET_IMU_SENSOR` and
`AERONET_BAROMETER_SENSOR` set to the executables under
`/tmp/aeronet_motor_install/lib/aeronet_flight_control/`. The runner writes a
unique output directory beneath the source snapshot. The retained run manifest
contains executable and source hashes.

## Retained evidence

- `controlled_step/`: raw command and signed joint-state CSV, run manifest,
  process logs and verified `SHA256SUMS`.
- `closed_loop_sitl/`: flight and motor telemetry, camera timestamps, video,
  logs, manifest and verified `SHA256SUMS`.
- `analysis_python_model_allrotors/`: final exact model replay, aligned traces
  for all four rotors, four-panel figure and machine-readable metrics. The
  analysis uses the source snapshot's `QuadrotorActuators.step_motor_speeds`
  method.
- `analysis_python_model/`: retained earlier analysis that plotted rotor 0
  while reporting metrics for all four rotors.
- `analysis/` and `analysis_final/`: retained preliminary filter-equation
  transcriptions made before the analysis directly called the Python actuator
  class. Use `analysis_python_model_allrotors/` for the full reported plot.
- `reproduction/`: successful rebuild repeat, raw streams and its independent
  analysis; nested checksums are verified.
- `source_snapshot/`: read-only build and run inputs.
- `failed_sandbox_attempt_logs/`: first run failure, retained. Gazebo could
  not create local UDP sockets inside the sandbox; the requested retry with
  local network access succeeded.
- `../20261209T085715142960Z/` and `../20261209T091532Z/`: earlier equal-profile
  step attempts retained with their own checksums. Their timing differences
  motivated the independent four-rotor profiles and source-snapshot repeat.

An initial disposable build staging attempt also failed because the copied
package was not placed at the repository-relative depth expected by its
CMake source-root calculation. The corrected isolated workspace built
successfully. Neither failure involved a source-code change.

ASJ
