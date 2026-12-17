# Validation evidence

[DATE: 2026-12-17]

| ID | Check | Result | Evidence and scope |
|---|---|---|---|
| VAL-FLT-01 | Four-aircraft ring-waypoint failure and controlled ablations, seed 4205 | Mission failure reproduced; diagnosis open | Full run evidence under `outputs/flight stability/runs/`; interpretation in `Flight failure diagnosis 2026-12-17.md`. The fusion-node-path association is not proof that CI outputs caused failure. |
| VAL-FLT-02 | ROS 2 Jazzy workspace build and C++ trace-auditor build | PASS | `colcon --log-base /tmp/aeronet_d10_build/log build --base-paths robotics/aeronet_ros2_ws/src --build-base /tmp/aeronet_d10_build/build --install-base /tmp/aeronet_d10_build/install --symlink-install`; `cmake --build '/tmp/aeronet flight trace build' --target traceAudit -j2`. |
| VAL-FLT-03 | Recorded controller wrench validation | PASS for 4,802 rows | All components finite, body lateral force zero and thrust non-negative. This validates telemetry only, not flight stability. |
| VAL-THM-01 | Exact AN-T1 boundary and AN-T2 counterexample scripts | PASS as finite algebraic checks | Commands and limitations in the flight diagnosis note. The AN-T2 case confirms a counterexample to the stated coefficient assertion. |
| VAL-THM-02 | Sampled-data identity and threshold campaign | PASS: 108 exact identities, 108 cancellations and 108 numerical above-threshold cases | `/tmp/aeronet theorem discrete verification 20261217.json`; finite settings and orders only. |

**Record:** ASJ

## Fusion process screen

The post hoc seed-4205 screen used the same estimated-state mission with CBF and network disabled. Mission completion passed with no added sensor/CI processes and failed for relative-sensor-only and CI-only configurations, including a single process from either group. Full-group estimated-state control failed, while full-group truth-state control passed. Every condition reached the target simulated duration; all ROS/Gazebo subprocesses exited zero. Remote-state and fused-state record counts were zero in the isolated process conditions.

This is one run per condition and condition order was not randomised. It is evidence of a seed-specific association, not a causal estimate or general stability result. The paired confirmation design and full conditions are recorded in `Fusion process screening 2026-12-17.md`.

**Record:** ASJ
