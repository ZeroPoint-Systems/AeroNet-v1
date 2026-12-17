# MEKF input diagnostic repeat

[DATE: 2026-12-17]

## Run

Run `20261217T105921796621Z` repeated the four-aircraft ring-waypoint mission at seed 4205 with the C++ MEKF, latest-sample sensor QoS, remote-fusion and relative-sensor processes, and network emulator active. CBF was disabled. The run reached 14.5 s simulated time and all ROS/Gazebo processes exited with code zero; the mission failed its vehicle criteria.

The trace audit found maximum body tilt of approximately 180 degrees for vehicles 0, 1 and 3, and 112 degrees for vehicle 2. Attitude-estimate RMSE ranged from 15.4 to 20.9 degrees. Motor allocation saturation occurred in 80 to 2,353 logged controller cycles per vehicle. Attitude divergence started by 1.97–2.49 s. These are failed simulated results, retained with the full flight video and data.

## Input timing diagnostics

The C++ MEKF logs one aggregate diagnostic line per vehicle at shutdown. In this run:

- No non-monotonic IMU or MoCap timestamps were counted.
- Each vehicle skipped zero to three IMU propagation intervals above 50 ms; maximum observed IMU interval was 44–68 ms.
- Maximum callback input ages ranged from 40 to 76 ms for IMU, 40 to 56 ms for MoCap and 40 to 58 ms for barometer.
- Most callback ages were at or below 20 ms. The logged distributions include negative-age samples when the ROS simulation clock was behind the sensor header timestamp at callback time.

These measurements weaken the accumulated stale-queue explanation for this run, but they do not rule out missed control cycles, shared process load or a different estimator defect. The diagnostics are observational and the condition was run once.

## Interpretation and next comparison

The preceding CBF-disabled network-enabled run (`20261217T104539647797Z`) completed with much smaller attitude errors. This repeat failed in the same nominal configuration. The `seed` parameter does not establish deterministic world, sensor or process scheduling replay. The contrast therefore demonstrates repeat variability and invalidates a single-run pass as evidence of robust stability.

A matched CBF-disabled, network-disabled repeat is `20261217T110255244797Z`. It also failed: vehicles 1 and 3 reached approximately 180 degrees body tilt and vehicles 0 and 2 remained near level. The simulator reached 14.554 s, but Gazebo required SIGKILL after the configured 60 s shutdown wait; the other processes exited normally. Its MEKF logs again reported no non-monotonic sensor stamps, zero skipped IMU intervals for three vehicles and a maximum of one gap for the fourth, with maximum input age no greater than 64 ms. Therefore network-emulator activation is not necessary for this failure under the tested full fusion-process condition. This still does not identify whether the association is caused by fusion-process scheduling, estimator/control timing or a separate source of variation.

The earlier no-network, no-fusion C++ run `20261217T103601096635Z` passed its mission criteria. Thus the present results retain an association with the active relative-sensor/CI process group in limited repeats; they do not establish that estimator outputs caused the failure. The 14.5 s scenario and process scheduling are not yet demonstrated deterministic. A repeated process-isolation run with the diagnostic build is needed before causal attribution.

## Reproduction

```sh
source /opt/ros/jazzy/setup.bash
source /tmp/aeronet_d10_build/install/setup.bash
AERONET_CONTROLLER_TELEMETRY_DIR='/tmp/aeronet estimator diagnostics cycles' \
  python3 robotics/gazebo/run_multi_uav_sitl.py \
  --duration 14.5 --wall-timeout 180 --shutdown-timeout 60 \
  --seed 4205 --mission ring_waypoints --controller-state-source estimated \
  --no-cbf --output-root 'outputs/flight stability/runs'
```

The network-enabled result is `outputs/flight stability/runs/20261217T105921796621Z/`; its analysis and controller-cycle checksums are listed in `analysis checksums.sha256`. The network-disabled result is `outputs/flight stability/runs/20261217T110255244797Z/`, with corresponding analysis and controller-cycle telemetry. Original run data, including the failed result and shutdown status, are retained.

**Record:** ASJ
