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

The no-network, no-fusion C++ run `20261217T103601096635Z` and the instrumented repeat `20261217T110824904675Z` both passed their mission criteria. The latter used the same diagnostics build and seed, reached 14.514 s, exited all processes normally and had no motor saturation. Maximum body tilt was 3.5–5.3 degrees and position RMSE was 0.048–0.049 m. Its controller-cycle p95 wall interval was 55–57 ms, compared with 84–86 ms in the failed no-network run with fusion processes. Logged p95 simulation cycle and input ages were similar. The wall-time difference is consistent with added process load but is not sufficient to explain or establish the failure mechanism.

The relative-sensor-only run `20261217T111024324142Z` also failed, with 51–146 degrees maximum body tilt across vehicles and three reaching motor bounds. It had no network or CI receiver processes. Its input timing remained broadly comparable: no non-monotonic stamps, zero to three skipped IMU intervals, and maximum reported callback ages below 50 ms. This shows CI receiver output is not required for the failure in this condition.

The complementary CI-only run `20261217T111322634188Z` passed with all processes exiting normally, all four goals reached, no motor saturation, and attitude RMSE of 0.91–2.14 degrees. This narrows the observed association to relative-sensor process activity or its publication path. It does not separate resource contention from ROS message traffic or run variability. Code inspection found four separate relative-sensor processes each subscribe to all four odometry topics, duplicating sixteen subscriptions and repeated message handling. The C++ sensor was consolidated into one fleet-level process with one odometry subscription per vehicle, per-observer publishers and the original per-observer random seeds. Its matched network-disabled, CBF-disabled run `20261217T111834571030Z` passed: all goals were reached, body tilt stayed below 7.1 degrees and no motor saturation occurred. The sensor published 3,484 observations. This is a one-run integration result; the full network/CBF condition and repeated stability remain to be verified.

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

The network-enabled result is `outputs/flight stability/runs/20261217T105921796621Z/`; its analysis and controller-cycle checksums are listed in `analysis checksums.sha256`. The network-disabled fusion-process result is `outputs/flight stability/runs/20261217T110255244797Z`. The network-disabled isolated estimator result is `outputs/flight stability/runs/20261217T110824904675Z`. The relative-sensor-only result is `outputs/flight stability/runs/20261217T111024324142Z`; the CI-only result is `outputs/flight stability/runs/20261217T111322634188Z`. The consolidated sensor integration result is `outputs/flight stability/runs/20261217T111834571030Z`. Each run retains its original data and its analysis/controller-cycle checksum list.

## Consolidated fleet sensor integration

The relative-state sensor implementation now runs as one fleet-level C++ node. It subscribes once to each aircraft odometry topic and preserves per-observer output topics, message semantics and seeded noise generators. The ROS workspace build and launch-file syntax check passed.

Run `20261217T111834571030Z` used the consolidated sensor with fusion nodes present, network off and CBF off. It reached all goals, exited every process normally and had no motor saturation. Maximum body tilt was below 7.1 degrees, position RMSE was 0.0445–0.0457 m and the fleet sensor published 3,484 observations.

Run `20261217T112044312102Z` used the consolidated sensor with four CI receivers, the network emulator and CBF enabled. It reached all goals and all processes exited normally. Maximum body tilt was 3.7–7.5 degrees, attitude RMSE was 0.95–2.30 degrees, position RMSE was 0.0468–0.0481 m and no controller allocation saturation was recorded. After 4.0 s, altitude remained between 1.194 and 1.226 m. Four remote-state and fused-state streams were populated; the fleet sensor published 3,472 observations. This is one successful simulated run, not a robust stability claim. A repeated campaign with independently varied sensor noise has not yet been run.

**Record:** ASJ
