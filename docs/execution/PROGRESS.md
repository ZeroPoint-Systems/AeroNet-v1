# AeroNet execution progress

## 2026-12-09 — preservation and telemetry schema milestone

- Read the complete 2,449-line `/home/adil/aeronet/MANDATE.md`.
- Created full pre-work tar archives for both source trees under `/tmp` and
  verified them by SHA-256 and archive table-of-contents reads:
  - Primary: `AeroNet-primary-prework.tar`, SHA-256
    `86af157c34f376ea5542c27abe0a0b0d5f53fd858e19e536c8b4b30939f41427`.
  - Antigrav: `AeroNet-Antigrav-prework.tar`, SHA-256
    `58e7f58847d9b7e0aa8bc0fad35401ec4b23b59d5838af7300932c4a6a2f2b11`.
- Recorded that the primary Git tree already has many modified source/results
  files and Antigrav's `.git` directory is empty. No history or user data was
  reset or overwritten.
- Implemented a typed telemetry record in the Antigrav Python package and
  copied it additively into `aeronet2`. Records preserve simulation/wall time,
  frame, units, provenance, measured values, estimates, truth and uncertainty.
  Added JSONL/CSV writers and asynchronous per-stream ordering diagnostics.
- Antigrav telemetry verification: `PYTHONPATH=python pytest -q
  tests/test_telemetry_schema.py` → 6 passed after per-channel unit validation.
- Copied the shared schema and tests into the historical repository's
  `aeronet2` package without changing existing modules. Validation now requires
  a unit for each channel, including mixed-unit records. The complete `aeronet2`
  suite passed: 51 passed, 1 skipped in 8.85 s.
- Built the existing ROS 2 Jazzy controller with a clean isolated `colcon`
  build to `/tmp/aeronet_ros_install`; `se3_flight_controller_node` was
  discoverable after install. Gazebo Sim 8.15.0 parsed both arena SDF files.
  These checks establish build and file syntax only, not closed-loop dynamics
  or sensor realism.
- Added an ISA lower-troposphere pressure/temperature profile, moist-air
  density, periodic weather perturbations, and ENU wind measurements. Coupled
  ENU wind velocity to body-frame relative-air drag in the existing quadrotor
  6-DoF model. Tests check analytical references and seeded repeatability; they
  do not establish fidelity against aircraft or weather observations.
- Gazebo startup exposed deprecated motor plugin fields. Updated both arena
  files and the model generator to use `actuator_number` and explicit
  `motorType=velocity`; the follow-up startup had no motor-tag warnings. The
  Ogre2 reserved visibility-mask warning remains open.
- Full Antigrav Python/aerospace suite: 63 passed in 9.87 s. Primary
  atmosphere + `aeronet2` suite: 54 passed, 1 skipped in 10.86 s.
- The first full Antigrav test run exposed a NumPy quadrature compatibility
  issue and cascading campaign-record test failures. A version-compatible
  quadrature fallback fixed the root cause; the full suite then passed.
  Historical campaign outputs were not changed.
- Found competing theorem artifacts in Antigrav and a primary-repository
  placeholder. An independent exact-rational check confirmed the Phase VIII
  strict-instability statement fails at equality for `r=2,k=0`; the boundary
  case has eigenvalues `{0,-2}`, while a perturbation just above threshold has
  one positive root. Script: `scripts/verify_phase8_boundary_r2.py`. No broader
  theorem claim is certified by this single-case verification.
- The headless Gazebo world ran under a 12 s wall-clock timeout, but its
  simulated duration was not recorded. No registered research campaign or
  telemetry dataset was generated. Software tests verify software behaviour,
  not flight physics.
- Added traceability, test, experiment, defect, roadmap and execution records.
- This scoped primary-tree milestone was committed as `49b2bf3` under the
  project identity `AeroNet Research`; pre-existing working-tree changes were
  not included.

## Next concrete work

1. Audit AN-T1's boundary statement and adjacent proof steps, preserving the
   confirmed equality counterexample.
2. Implement a true six-rotor allocation and an independent fixed-wing model;
   the detailed Gazebo builder currently produces only quadrotors.
3. Run controlled headless Gazebo/ROS SITL and compare logged state and
   actuator outputs against independent analytical cases.
