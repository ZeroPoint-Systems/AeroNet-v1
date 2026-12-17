# Flight failure diagnosis

[DATE: 2026-12-17]

## Purpose

Reproduce the four-aircraft ring-waypoint failure at seed 4205, separate controller, collision-barrier, estimator and communications conditions, and retain the flight-control telemetry for the next diagnosis step.

## Scenario and evidence

The original failed run is `outputs/multi_aircraft_state_fusion/runs/20261214T070726211299Z/`. Its manifest records a 14.574 s simulated mission, seed 4205, four aircraft, and failure to retain altitude. Its original evidence remains untouched.

Controlled reruns are under `outputs/flight stability/runs/`. They use the existing Gazebo Harmonic / ROS 2 Jazzy runner and ring-waypoint mission, seed 4205 and 14.5 s requested duration. They are diagnostic single-seed runs, not a confirmatory campaign.

The truth-state controller with collision barrier, remote fusion and network disabled reached all four goals in 14.528 s. The estimated-state controller under the same disabled conditions also reached all four goals. With the collision barrier disabled, restoring the network emulator alone passed. Restoring the fusion node group without the network failed for both estimated-state and truth-state control. This isolates an association with the fusion node group or its execution overhead; it does not establish that covariance-intersection output caused the failure.

The latest C++ relative-sensor rerun also failed. Its manifest records 14.518 s simulated in 53.69 s wall time. The telemetry contains 3,438 relative observations, but zero received remote states and zero fused states. Therefore, no CI result reached the controller in this run. The first observed attitude errors above 5 degrees occurred between 3.91 and 6.30 s by vehicle; body tilt exceeded 15 degrees between 6.26 and 6.54 s; motor bounds were reached between 6.58 and 6.71 s; altitude then fell below 0.8 m between 6.73 and 7.14 s. These timestamps establish ordering in the recorded streams, not the initiating software defect.

The four Python MEKF processes recorded approximately 2,400–2,700 IMU messages each, with up to two integration gaps over 50 ms. That is measurable scheduling pressure, but it has not been shown to cause the attitude divergence. The earlier statement that Python MEKF CPU load was the likely cause remains a hypothesis. The C++ relative-sensor change alone did not restore the mission.

## Instrumentation correction

The C++ trace auditor originally interpreted the carriage return at the end of a CSV header as part of the last column name. It consequently reported the final wrench torque as missing and aborted without a report. The parser now removes a trailing carriage return, and invalid wrench records are preserved in a failed validation report instead of terminating before writing diagnostics.

Re-running the auditor on the latest run validates 4,802 wrench samples: all values finite, body-frame lateral forces zero, thrust non-negative. This validates the recorded wrench stream only; it does not establish aircraft stability. The controller wrench telemetry was also corrected to report force in newtons rather than position error in metres; a dated, checksummed backup is under `docs/execution/backups/2026-12-17 before flight telemetry correction/`.

## Commands and results

- ROS build: `source /opt/ros/jazzy/setup.bash && colcon --log-base /tmp/aeronet_d10_build/log build --base-paths robotics/aeronet_ros2_ws/src --build-base /tmp/aeronet_d10_build/build --install-base /tmp/aeronet_d10_build/install --symlink-install` — passed.
- C++ trace auditor: `cmake --build '/tmp/aeronet flight trace build' --target traceAudit -j2` — passed.
- Trace audit: `/tmp/aeronet flight trace build/traceAudit 'outputs/flight stability/runs/20261217T092832127897Z/data/fleet_telemetry.csv' 'outputs/flight stability/runs/20261217T092832127897Z/data/controller_wrench.csv' 'outputs/flight stability/runs/20261217T092832127897Z/analysis` — flight failed; wrench-data validation passed for 4,802 samples.
- Exact AN-T1 boundary check: `python3 scripts/verify_phase8_boundary_r2.py` — passed the rational boundary and beyond-boundary checks; this does not verify the full theorem.
- Exact AN-T2 counterexample check: `python3 scripts/verify_phase9_equality_r4_k1.py` — reproduced the positive-root counterexample; the stated coefficient assertion is false for this case.
- Sampled-data theorem check: `python3 scripts/verify_discrete_time_theorem.py --output '/tmp/aeronet theorem discrete verification 20261217.json'` — passed 108 exact identity checks, 108 threshold coefficient checks and 108 numerical above-threshold checks. The output records an Euler instability counterexample with spectral radius 2.0.

## Current conclusion and next required test

The aircraft failure is reproduced, and the tested single-factor conditions narrow the cause to the fusion-node execution path when active. The exact initiating defect is unresolved. Remote message delivery, process scheduling, callback timing and sensor/controller sample alignment require instrumented comparison. No gain change or acceptance-threshold relaxation is justified by this evidence. Keep the run failed and do not begin the large confirmatory flight campaign yet.

**Record:** ASJ

## Truth-state control cross-check

A C++ trace audit of `20261217T092417025151Z` confirms that estimated-state feedback was not required for the failure. This run used truth-state control, CBF disabled, fusion nodes enabled and the network disabled. The manifest records zero remote-state and zero fused-state records. Truth-estimate attitude error first exceeded 5 degrees from 4.22 to 4.43 s across vehicles; truth body tilt exceeded 15 degrees at 4.22, 4.68 and 4.77 s for three vehicles, and at 11.29 s for the fourth. The per-vehicle summary is retained at `outputs/flight stability/runs/20261217T092417025151Z/analysis/first divergence.csv`.

This narrows the correlation further to the extra relative-sensor/remote-fusion process group or a runtime interaction. It still does not identify whether scheduling, callback load, sensor timing or another shared effect initiates the divergence. The run’s controller wrench stream predates the force-semantics correction and must not be interpreted as physically valid force telemetry.

## Process-isolation screen and controller-cycle evidence

A post hoc single-seed screen then disabled the relative sensor and CI receiver groups independently. The estimated-state mission passed with both groups absent and failed with relative-sensor-only or CI-only configurations, including configurations with a single process from either group. The full-group estimated-state case failed; the full-group truth-state case passed. All cases delivered the requested simulated duration and all subprocesses exited zero. Each run recorded zero remote and fused state messages. The complete condition table, limitations and confirmatory protocol are in `docs/execution/Fusion process screening 2026-12-17.md`.

The C++ controller cycle telemetry and audit do not show a simple controller timeout explanation: the 95th-percentile logged ages were 32–52 ms for odometry and 18–24 ms for IMU, below the configured 200 ms timeout. The passing estimated-state run had no allocation saturation and residuals below 1.9e-9; the failed full-group estimated run had 294–601 saturated rows per vehicle and maximum residuals of 20.7–24.2. Since the logger omits cycles rejected by the state-age gate, these figures cannot rule out missed cycles. The first logged truth-estimate attitude error above 5 degrees preceded the largest allocator residual and descent.

This screen strengthens the association with additional ROS process/activity under estimated-state control but does not demonstrate its mechanism. Gazebo repeatability and run order were not controlled sufficiently to make a causal claim. The next work is a paired, randomised repeat with direct process CPU, state timestamp skew and rejected control-cycle logging, followed by a mathematically faithful C++ MEKF implementation with stepwise output comparison.

Controller cycle audit source and reproducible use are documented in `research/flight stability/README.md`. Each new run contains its controller-cycle records, trace audit outputs, source-provenance addendum and verified checksum list.
