# Flight acceptance screening

[DATE: 2026-12-17]

## Protocol

The prospective acceptance criteria are defined in `experiments/protocols/Flight acceptance protocol 2026-12-17.md` and `experiments/configs/flight acceptance thresholds.yaml`. The test configuration is a four-aircraft ring-waypoint Gazebo mission with estimated-state control, consolidated fleet relative sensor, four CI receivers, network emulator and CBF enabled. Sensor and network seeds are recorded. Every failure is retained.

## Trial 1 — seed 4205, full coupled configuration

Run: `outputs/flight stability/runs/20261217T112835880422Z/`.

- Simulated duration: 14.512 s; all four goals reached; all processes exited zero.
- Ground-truth body tilt: 119.1 degrees for vehicle 1 and 130.9 degrees for vehicle 3.
- Attitude RMSE: 15.53 degrees for vehicle 1 and 20.21 degrees for vehicle 3.
- Motor allocation saturation: 95 and 219 recorded cycles for vehicles 1 and 3.
- The 95th percentile controller simulation cycle was 16 ms, within the 20 ms limit.
- The C++ MEKF logged 3–4 skipped IMU intervals per vehicle. MoCap callback age exceeded 50 ms for more than 5% of samples on all vehicles, failing its age criterion.

**Result: failed flight acceptance.** Goal attainment and normal process exit do not override the attitude, saturation and sensor-age failures.

## Paired diagnostic — seed 4205, CBF disabled

Run: `outputs/flight stability/runs/20261217T113237594177Z/`.

All other scenario and sensor/network seeds match Trial 1. Vehicles 1 and 3 again reached approximately 180 degrees body tilt, with attitude RMSE of 19.86 and 18.13 degrees and motor saturation. Vehicles 0 and 2 also had substantial attitude errors. Two aircraft missed their goals. This shows that disabling CBF does not resolve the seed 4205 failure; the CBF is not a sufficient explanation.

## Same-seed no-fusion isolation

Run `outputs/flight stability/runs/20261217T114828821950Z/` used the same seed 4205 and sensor streams, with CBF, network, relative sensor and CI disabled. It passed all four goals with every process exiting normally. Attitude RMSE was 0.58–0.90 degrees, position RMSE was 0.038–0.039 m, maximum body tilt was 3.1–4.3 degrees and no motor saturation or skipped IMU interval was recorded.

The controller p95 wall cycle was 34–36 ms, compared with 139–143 ms in the same-seed network-enabled CBF-off failure. The p95 simulation-time cycle was 10–16 ms versus 16 ms in the failure. Odometry and IMU p95 ages were 20–28 ms in isolation versus 26–28 ms in the failed network-enabled run. This supports a strong runtime-load/timing association with the active distributed-estimation and network path, but does not prove one specific mechanism. The local MEKF and controller can pass under the same sensor realisation without the distributed-process group.

## Reproduction commands

The no-fusion isolation adds `--no-network --no-remote-fusion --no-cbf` to the full coupled reproduction command above. It uses sensor seed 4205 as recorded in the manifest.

## Reproduction commands

Full coupled trial:

```sh
source /opt/ros/jazzy/setup.bash
source /tmp/aeronet_d10_build/install/setup.bash
python3 robotics/gazebo/run_multi_uav_sitl.py \
  --duration 14.5 --wall-timeout 240 --shutdown-timeout 90 \
  --seed 4205 --mission ring_waypoints \
  --controller-state-source estimated \
  --output-root 'outputs/flight stability/runs'
```

CBF-off paired diagnostic adds `--no-cbf`. The full manifests record sensor seed 4205. Both run folders retain full telemetry, controller cycles, analysis, logs, video and checksum sidecars.

**Record:** ASJ
