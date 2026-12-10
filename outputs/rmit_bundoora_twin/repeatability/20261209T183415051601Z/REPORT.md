# RMIT Bundoora SITL reproducibility check

The same fixed sensor-seed mission was run first with the preserved ROS package build and repeated after a fresh `colcon` build from the archived source snapshot. Both Gazebo / ROS flights completed 14.502 s simulated time, recorded a camera stream and passed the flight-profile limits. The table compares analysis metrics.

| Metric | First run | Fresh-build reproduction | Absolute difference | Limit |
|---|---:|---:|---:|---:|
| Simulated duration (s) | 14.502000 | 14.502000 | 0.000000 | 0.010 |
| Mean hover altitude (m) | 1.199206 | 1.199082 | 0.000124 | 0.050 |
| Mean waypoint East (m) | 1.015133 | 1.015098 | 0.000035 | 0.050 |
| Mean waypoint North (m) | 0.506776 | 0.506867 | 0.000091 | 0.050 |
| Mean landing altitude (m) | 0.053614 | 0.052401 | 0.001214 | 0.050 |
| 3D tracking RMSE (m) | 0.025573 | 0.025430 | 0.000143 | 0.010 |
| Aligned state estimate RMSE (m) | 0.002977 | 0.002904 | 0.000073 | 0.010 |

The controller executable SHA-256 values match: `True`. All process exit codes were zero: `True`. Every registered repeatability tolerance passed: `True`.

This is one repeated, fixed-seed configuration. It checks that a fresh build can reproduce the short mission; it is not a multi-seed campaign, a statistical robustness result or physical validation. Both flights retain their raw telemetry, rotor-joint streams, video, camera timestamps, logs, manifests and checksum sidecars in `outputs/rmit_bundoora_twin/runs/`.
