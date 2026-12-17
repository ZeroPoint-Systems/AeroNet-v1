# Fusion process screening

[DATE: 2026-12-17]

## Question

Does the estimated-state ring-waypoint failure at seed 4205 depend on the additional relative-sensor or CI receiver process groups when the network and CBF are disabled?

## Design and limits

This was a post hoc, single-seed engineering screen. It used the same four-aircraft ring mission, seed, estimated-state controller, disabled CBF, disabled network, sensor parameters and 14.5 s target. The ROS/Gazebo run order was not randomised. The Gazebo initialisation is not demonstrated deterministic, and each condition was run once. The results identify a repeatable candidate mechanism; they do not prove causation or estimate a failure probability.

The primary observed outcome was the runner's all-aircraft mission criterion. Secondary evidence was first attitude divergence, allocator saturation and residual, ROS message counts, controller cycle timing, state age and full process exit status. All runs reached the requested simulation duration and all processes exited zero, including failed missions.

## Screen results

| Relative-sensor processes | CI receiver processes | Controller state | Mission | Remote or fused records |
|---:|---:|---|---|---:|
| 0 | 0 | Estimated | Pass | 0 |
| 1 | 0 | Estimated | Fail | 0 |
| 4 | 0 | Estimated | Fail | 0 |
| 0 | 1 | Estimated | Fail | 0 |
| 0 | 4 | Estimated | Fail | 0 |
| 4 | 4 | Estimated | Fail | 0 |
| 4 | 4 | Truth | Pass | 0 |

Run identifiers and source manifests are in `outputs/flight stability/runs/`. The no-fusion estimated run had no allocator saturation and maximum logged allocation residual below 1.9e-9. The full-group estimated run had hundreds of saturated control cycles and maximum residuals of 20.7–24.2 in the allocator's mixed wrench units. The one-node isolated runs also failed but did not receive remote states or produce fused states.

The controller-cycle audit found similar median wall-cycle timing and similar 95th-percentile odometry/IMU age in the passing and failing runs. The recorded ages remained below the configured 0.2 s control timeout. This does not support a simple claim that the controller timer stopped or timed out. The present logger records only control callbacks that pass the state-age gate, so it cannot count omitted timeout cycles.

## Interpretation

The current evidence does not implicate the CI estimate or remote measurement content: no screened run delivered those messages. It shows a seed-specific association between enabling at least one additional relative-sensor or CI process and failure under estimated-state control. The truth-state run with the full process group passed. The observed estimate-to-truth attitude disagreement preceded severe allocator residual and motor saturation in failed estimated-state runs.

Possible mechanisms include estimator timing/order sensitivity, Gazebo scheduling, ROS graph/executor load, or run-to-run simulator variability. The measured controller intervals do not distinguish these. The exact initiating defect remains unconfirmed. No controller gain change is justified.

## Confirmatory experiment

Before claiming a causal effect, run at least ten paired seeds in each of these conditions: no extra processes, relative sensor only, CI receiver only, both process groups, and the existing network-only control. Randomise condition order within seed blocks. Keep truth, sensor noise seeds, physics configuration, world, mission and simulation duration matched. Record the Gazebo random seed explicitly; if the simulator does not expose deterministic seeding, report that limitation and use repeated runs per condition.

Primary endpoint: binary all-aircraft mission completion under the existing thresholds. Secondary endpoints: maximum truth-estimate attitude error, position RMSE, first tilt over 15 degrees, allocator saturation fraction, residual distribution, controller state age, missed simulation-time control periods, IMU/MoCap timestamp skew, and CPU time per process. Analyse paired completion differences and paired continuous outcomes with seed-block bootstrap intervals. Retain all failures.

A causal scheduling claim requires both a reproduced condition effect and direct evidence that the proposed timing or compute pathway changes before the state divergence. Until then, label this screening evidence only.

**Record:** ASJ
