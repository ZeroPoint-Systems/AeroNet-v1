# Uniform-wind waypoint and timestep campaign

**Run:** `20261209T101500Z`<br>
**Evidence level:** numerically simulated Python model<br>
**Date:** [DATE: 2026-12-09]<br>
**Record:** ASJ

## Purpose

Extend the initial integration-step comparison across wind direction and speed.
This campaign evaluates one 3 s cubic waypoint-and-hold mission in calm air and
prescribed uniform ENU winds. It is not a Gazebo campaign or a test of measured
aircraft behaviour.

## Method

The Python 6-DoF quadrotor, geometric feedback controller, four motor states,
actuator allocation and air-relative drag were run at 10, 5, 2.5 and 1.25 ms.
The waypoint moves from (0, 0, 1.2) m to (1, 0.5, 1.2) m using a one-second
cubic smoothstep, followed by a two-second hold. Conditions were calm and
East, West, North and South winds at 1.5, 3.0 and 4.5 m/s: 13 wind conditions
and 52 runs total. The 1.25 ms run for each wind condition is the numerical
reference for that condition.

## Results

All 52 runs completed and produced 58,552 trajectory samples, representing
156 s of aggregate simulated time. No actuator allocation saturation was
recorded. Across the 13 wind conditions, worst position RMSE against each
condition's 1.25 ms reference was 3.574 mm at 10 ms, 1.519 mm at 5 ms and
0.508 mm at 2.5 ms. Worst corresponding attitude RMSE was 0.005713, 0.002434
and 0.000812 rad. The largest mission tracking RMSE across all cases was
0.1086 m; this is waypoint tracking error, distinct from timestep convergence
error.

The simulation data completed before figure post-processing failed on a
Matplotlib shared-axis setting. The failure is preserved in `FAILURE.md`. The
plot was regenerated from the saved trajectories and metrics using the
script's `--postprocess-existing` path; no simulation was rerun. Wall duration
was not recorded for this recovered post-processing step.

## Reproduction

From the repository root:

```bash
MPLCONFIGDIR=/tmp/mpl_aeronet_motor python3 robotics/gazebo/run_quadrotor_wind_timestep_campaign.py \
  --source-root outputs/gazebo_motor_response/20261209T092500Z/source_snapshot \
  --output outputs/quadrotor_physics_campaign/20261209T101500Z \
  --postprocess-existing
```

The original simulation command and environment are retained in `manifest.json`.
Inputs, simulation source hashes, trajectories, metrics, figure and checksums
are included in this directory.

## Limits

This establishes numerical convergence and model/controller behaviour only.
The fine timestep is not independent physical truth. Wind is steady, uniform
and prescribed; the model has no campus geometry, turbulence, measured weather,
sensor noise, communications, battery depletion or injected faults. Parameters
are not physically calibrated. This campaign does not validate any theorem or
physical aircraft performance.
