# Four-aircraft flight acceptance protocol

[DATE: 2026-12-17]

## Purpose

This protocol gates further four-aircraft campaign runs after the relative-state sensor was consolidated into one C++ fleet process. It tests the nominal ring-waypoint scenario in Gazebo Harmonic with the estimated-state controller, CBF enabled, network emulator enabled and all four CI receivers active.

The protocol concerns simulated operation only. Passing it does not establish physical flight performance or general stability.

## Preconditions

- Build the ROS 2 Jazzy workspace from source.
- Use the recorded four-aircraft arena and ring-waypoint mission.
- Use distinct, recorded scenario seeds for network and sensor noise.
- Preserve every failed or incomplete run.
- Record the source revision, source hashes, world hash, launch parameters, process exit codes and complete telemetry.
- The flight data recorder and C++ controller-cycle telemetry must run for the full mission.

## Per-run acceptance criteria

A run passes only when all of the following hold:

1. All four mission goals are reached and the mission duration is at least 14.5 s.
2. All launched processes exit normally.
3. Maximum ground-truth body tilt is at most 15 degrees.
4. Ground-truth versus estimated position RMSE is at most 0.10 m per vehicle.
5. Ground-truth versus estimated attitude RMSE is at most 5 degrees per vehicle.
6. After 4.0 s simulated time, every vehicle remains between 1.0 and 1.4 m altitude. The initial four seconds are the take-off and settling interval; results from that interval remain included in the telemetry and attitude limits.
7. No control-allocation saturation occurs after 4.0 s.
8. The 95th percentile controller simulation-time cycle is at most 20 ms per vehicle.
9. The 95th percentile odometry and IMU measurement ages are each at most 50 ms per vehicle.
10. All required telemetry fields and run checksums validate.

Missing or invalid measurements fail the relevant criterion. Process success or goal attainment alone is not a stability pass.

## Campaign interpretation

The first full coupled run after consolidation, `20261217T112044312102Z`, is retained as an engineering integration result. Its recorded values appear to meet these numerical bounds, but the protocol is being fixed after that run. It is therefore not counted as a prospective acceptance trial.

Run ten independently seeded screening trials before describing the consolidated configuration as repeatably accepted. Report the pass fraction and each failed criterion. Do not discard failed runs. If fewer than ten trials complete, report the achieved count and limitation. The seed must affect sensor noise and network randomness and be recorded in the run manifest.

After ten screening trials, select a confirmatory comparison against the current four-process sensor implementation only if it can be run without changing other inputs. Use paired sensor/noise seeds, identical mission parameters and randomised run order. Report differences in pass rate, attitude RMSE, position RMSE, controller-cycle timing and sensor-age quantiles. Do not infer causality from unpaired single-run contrasts.

## Reproduction command

After seed propagation is built into the runner:

```sh
source /opt/ros/jazzy/setup.bash
source /tmp/aeronet_d10_build/install/setup.bash
python3 robotics/gazebo/run_multi_uav_sitl.py \
  --duration 14.5 --wall-timeout 240 --shutdown-timeout 90 \
  --seed 4205 --mission ring_waypoints \
  --controller-state-source estimated \
  --output-root 'outputs/flight stability/runs'
```

**Record:** ASJ
