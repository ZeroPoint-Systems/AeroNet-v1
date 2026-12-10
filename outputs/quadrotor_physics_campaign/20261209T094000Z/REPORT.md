# Quadrotor 6-DoF wind and timestep campaign

**Date:** 2026-12-09<br>
**Evidence level:** numerically simulated using the preserved Python 6-DoF
model; no Gazebo, physical aircraft or measured wind was used in this campaign.

## Mission and scope

Ran 12 deterministic closed-loop waypoint cases: a one-second cubic smoothstep
from ENU `[0, 0, 1.2] m` to `[1.0, 0.5, 1.2] m`, followed by a two-second
hold. The model includes rigid-body translation and rotation, four motor
states, actuator allocation, the geometric position controller and
air-relative aerodynamic drag. Conditions were calm, a uniform 1.5 m/s East
wind, and a uniform 1.5 m/s South wind. Each condition used 10, 5, 2.5 and
1.25 ms integration steps, for 36 s aggregate simulated duration and 13,512
trajectory samples.

All 12 runs completed without actuator allocation saturation. Maximum
three-dimensional position RMSE was 0.0484 m and maximum final waypoint error
was 0.0247 m. Peak position error during the commanded move was 0.0931 m. These
are outcomes of this model and controller configuration, not aircraft
performance claims.

The 1.25 ms trajectory is the numerical reference. Across the three wind
conditions, the largest position RMSE against that reference fell from 3.55 mm
at 10 ms, to 1.52 mm at 5 ms, and 0.508 mm at 2.5 ms. The largest attitude
RMSE fell from 0.00568 rad to 0.00244 rad and 0.000814 rad. The 1.25 ms row is
zero by construction. This establishes timestep convergence for these
simulated cases; it is not independent validation of the equations or their
physical parameters.

## Reproduction

The source model and airframe parameter manifest are retained in
`../gazebo_motor_response/20261209T092500Z/source_snapshot/`. From the project
root, run:

```bash
MPLCONFIGDIR=/tmp/aeronet_campaign_mpl python3 \
  robotics/gazebo/run_quadrotor_wind_timestep_campaign.py \
  --source-root outputs/gazebo_motor_response/20261209T092500Z/source_snapshot \
  --output /tmp/aeronet_quadrotor_campaign_reproduction
```

The campaign script, machine-readable metrics, all time histories, figure,
manifest and checksums are in this directory. The wind is spatially uniform;
this campaign does not model campus buildings, turbulence, GNSS blockage,
communications, sensor noise, battery drain or estimator/controller transport.

ASJ
