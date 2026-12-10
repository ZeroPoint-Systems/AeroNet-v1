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
- A clean Release build of the Antigrav native C/C++ core completed out of
  tree; all three CTest targets passed. The build remains under
  `/tmp/aeronet_core_build`.
- Independent mathematical and robotics reviews were checked against source.
  The theorem record now includes the Phase IX `r=4,k=1` coefficient-argument
  defect, the unresolved Novikov assumption, the discrete-time stability gap,
  and the unproved scalar-chain-to-quadrotor correspondence. The robotics
  record includes parameter mismatches, missing aircraft types, controller
  limitations and SITL capture risks.
- The single-UAV SITL logger source now retains individual sensor timestamps,
  writes camera-frame times and a run manifest, uses a unique UTC run
  directory, and prevents FFmpeg overwrite. It passes `py_compile`; it has not
  been run under SITL.
- The multi-UAV runner now writes generated SDF and bridge configuration into
  a unique run directory rather than replacing source files. Both SITL runners
  preserve child-process logs, check for early process exit and refuse output
  overwrite. Camera frame times are saved separately. The multi-UAV minimum
  separation calculation now uses a common time interval and linear
  interpolation rather than row indices; two asynchronous-track tests pass.
- Final Antigrav Python/aerospace suite after these changes:
  `PYTHONPATH=. pytest -q` → 65 passed in 7.89 s. Both SITL scripts compile.
  The primary environment and `aeronet2` suites remain at 54 passed, 1 skipped.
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
   confirmed equality counterexamples and proof-condition gaps.
2. Reconcile Python/SDF/ROS vehicle parameters before interpreting
   cross-simulator results.
3. Implement a true six-rotor allocation and an independent fixed-wing model;
   the detailed Gazebo builder currently produces only quadrotors.
4. Add ROS graph/topic readiness checks and executable/dependency hashes to
   SITL capture, then compare logged simulator outputs against independent
   analytical cases.

## 2026-12-10 — recovery milestone verification and package metadata

The earlier preservation archive paths in `/tmp` were absent in this runtime.
Before editing this clean review copy, new full-tree archives were created and
read successfully with `tar -tf`:

- Canonical tree SHA-256: `c6361eec6d5a38ad345374d6f70cab5f09f46b2e8b09c8d86840ffde8f427590`.
- Antigrav tree SHA-256: `38af275ab89b5f250266f41390e6390a5893abcb83c0d8d3ade2598c082bdca4`.

The committed recovery snapshot was exported from `recovery/cdia-cycle1` into
an isolated directory. `PYTHONPATH=/tmp/aeronet-motor-validation-deps:aeronet2/src:.
python3 -m pytest -q tests/test_environment_atmosphere.py aeronet2/tests` passed
with 54 passed and 1 skipped. The temporary environment used NumPy 2.5.5,
SciPy 1.18.1, pytest 9.2.0 and SymPy 1.14.0. The initial run exposed that
`aeronet2` calls `scipy.special.ndtr` without declaring SciPy; `scipy>=1.11`
is now included in its runtime dependencies.

`python3 scripts/verify_phase8_boundary_r2.py` and
`python3 scripts/verify_phase9_equality_r4_k1.py` completed. The discrete-time
verifier reported 108 exact symbolic identity checks and 108 numerical
threshold checks for its configured integrator-chain cases. It also produced a
forward-Euler counterexample with continuous poles at -10 and sampled spectral
radius 2 at a 0.3 s step. This is finite case verification, not a proof for
arbitrary systems or a quadrotor validation. The rerun data, stdout, source snapshot, report and checksums are retained in `outputs/theorem_verification/discrete_time_euler_20261210T074029Z/`.

The root README was replaced with a status summary tied to these records and
reproduction commands. No physical validation is claimed.

The full committed test selection was run from the isolated review copy:
`PYTHONPATH=/tmp/aeronet-motor-validation-deps:aeronet2/src:. python3 -m pytest
-q tests aeronet2/tests` → 182 passed, 1 skipped, 1 expected failure in
45.42 s. The test run changed the Git hash and timestamp fields in
the tracked `experiments/manifests/pilot_001.json`; this generated change was
restored in the isolated copy and recorded as KD-018. It was not included in
the milestone.

`python3 -m pip wheel --no-deps --wheel-dir /tmp/aeronet-wheels ./aeronet2`
built `aeronet2-0.1.0-py3-none-any.whl` (SHA-256
`4f33bf5e56223f3fe134a1805cddb3c34495046b8ae7820c664a1c26c0ea5c88`).

ASJ
