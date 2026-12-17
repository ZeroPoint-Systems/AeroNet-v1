# C++ MEKF and coupled flight assessment

[DATE: 2026-12-17]

## Implementation

The flight estimator executable now uses a fixed-size Eigen C++ implementation of the existing 16-state error-state MEKF. The ROS package build passed with the new executable. The original Python estimator remains available as a reference. This work has not yet established numerical equivalence between the two implementations.

The C++ estimator now requests latest-sample delivery (`SensorDataQoS`, queue depth one) for IMU, motion-capture and barometer inputs. This prevents an accumulated queue from being consumed as if its measurements were current, but may increase propagation gaps. Those gaps and callback timestamp ages still require direct estimator diagnostics.

## Recorded runs

| Run | Condition | Recorded outcome |
|---|---|---|
| `20261217T103601096635Z` | C++ MEKF, estimated-state control, no fusion/network | Completed, all four goals reached, processes exited zero; trace errors remained small and no actuator saturation was recorded. |
| `20261217T104112044281Z` | C++ MEKF, queue depth one, fusion process groups present, network and CBF disabled | Completed, all goals reached; attitude RMSE was 1.23–3.65 degrees. One vehicle reached 22.7 degrees body tilt transiently. This is not a stability pass. |
| `20261217T104241164805Z` | C++ MEKF, queue depth one, network, fusion and CBF enabled | Completed, all goals reached, but UAV 1 reached 95.9 degrees body tilt and 96.3 degrees truth-estimate attitude error; UAV 3 reached 35.8 degrees tilt. Failed the flight-stability objective. |
| `20261217T104539647797Z` | Same seed and duration, network and fusion enabled, CBF disabled | Completed, all goals reached. Maximum body tilt ranged from 4.8 to 14.5 degrees; attitude RMSE was 1.12–3.42 degrees. One run only; not evidence that CBF is causal or that the condition is robustly stable. |

These comparisons are exploratory. Same nominal seed does not establish identical simulator initialisation or deterministic replay. Do not interpret the CBF-off comparison as proof of a defect in the CBF.

## Telemetry audit correction

The raw truth odometry in both recent runs reports impossible initial velocities: 417 m/s at 0.072 s and 179 m/s at 0.074 s while the positions remain fixed. The reported velocity is zero by 0.078 s. Later recorded speeds are below 2.4 m/s. This is a startup odometry artefact, not a sustained aircraft flight speed. The raw samples are retained. The C++ trace auditor now calculates maximum speed from 0.10 s onward and labels that cutoff explicitly. Its build passed and it was rerun on both compared datasets. The odometry publisher initialisation remains under investigation.

## Reproduction and validation

- ROS build: `source /opt/ros/jazzy/setup.bash && colcon --log-base /tmp/aeronet_d10_build/log build --base-paths robotics/aeronet_ros2_ws/src --build-base /tmp/aeronet_d10_build/build --install-base /tmp/aeronet_d10_build/install --symlink-install` — passed after adding the C++ MEKF and again after setting latest-sample QoS.
- C++ trace auditor: `cmake --build '/tmp/aeronet flight trace build' --target traceAudit -j2` — passed after changing the startup-speed exclusion.
- Audit command, for each run: `/tmp/aeronet flight trace build/traceAudit '<run>/data/fleet_telemetry.csv' '<run>/data/controller_wrench.csv' '<run>/analysis'` — passed and wrote per-vehicle traces and summaries.

## Next work

1. Add bounded C++ estimator diagnostics for input age, monotonic timestamp violations, IMU integration gaps and skipped propagation intervals.
2. Compare Python and C++ MEKF outputs on recorded identical input sequences, including covariance and update decisions.
3. Run paired, repeated network/CBF ablations with controlled world startup and compare the same vehicle-level acceptance measures.
4. Resolve the large attitude excursions before defining the flight simulation as stable or starting the final fleet-size campaign.

**Record:** ASJ
