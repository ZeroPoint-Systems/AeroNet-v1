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

## 2026-12-10 — recovered Antigrav analysis and native core

Recovered the Antigrav Python analysis/verification package, experiment
drivers, C17 kernels and C++20 core into top-level source locations. Removed
the duplicate Python source snapshot from the visualisation evidence; updated
its provenance and regenerated its checksum list. Added the recovered tests and
two verification/audit scripts. The Python package builds a wheel
(`aeronet_core-1.0.0-py3-none-any.whl`, SHA-256
`0e30d96515a557e6df8e662102b84368879aedecc7e6eaf4e0f4833678318243`).

Validation: combined repository suite → 289 passed, 3 skipped, 1 expected
failure; recovered package tests → 51 passed, 2 skipped. The skips are native
bridge checks requiring built binaries. Standalone C17 and C++20 test programs
were compiled and passed. Full CMake build was unavailable because CMake and
Eigen are absent. No aircraft or physical validation is implied.

ASJ

## 2026-12-10 — repository structure and Antigrav evidence

Removed empty paper, competition, algorithm and subsystem templates; reduced the root guide and corrected stale package instructions. Recovered Antigrav Gazebo campaign data and recordings, plus its figures, GIFs, summaries and generator source snapshot. Sanitised workstation paths and verified output checksums. Python suite: 238 passed, 1 skipped, 1 expected failure. Gazebo, ROS 2 and physical tests were not run.

ASJ

## 2026-12-10 — RMIT robotics recovery and data review

Recovered the canonical RMIT capture, world-builder, analysis and campaign
scripts, plus the ROS 2 control package and Gazebo resources from Antigrav. The
ROS package sources match the copies embedded in the canonical run snapshot.
Nine manifests describe completed 14.5 s simulated runs; two failed attempts
without manifests remain preserved. Five sensor-seed runs are independently
re-analysed from raw CSV and reproduce the recorded descriptive summaries.

Corrected the truth-velocity column frame: Gazebo Odometry provides twist in
`child_frame_id` (`base_link`), not the world frame. The nine CSV headers and
manifests now state body-frame velocity; numerical samples are unchanged. The
repeated 19.94 m/s startup value is inconsistent with adjacent position
differences and remains unresolved. No samples were removed.

Replaced the `cs2cs` subprocess dependency with `pyproj` and declared the
standalone robotics Python requirements. Rebuilt the campus geometry from the
retained OSM extract: 37 buildings, 934 road/path visual segments and 24
assumed building heights. Python XML validation found 74 mesh references and
all resolved in the new portable `model://campus` asset layout. Four prior
scene revisions parse; `generated_v4` remains preserved as malformed evidence.
The runner sets `GZ_SIM_RESOURCE_PATH` for a custom world's local model assets.

Validation performed:

- `python3 -m py_compile robotics/rmit/*.py robotics/gazebo/*.py robotics/aeronet_ros2_ws/src/aeronet_flight_control/scripts/*.py robotics/aeronet_ros2_ws/src/aeronet_flight_control/launch/*.py` — passed.
- `PYTHONPATH=/tmp/aeronet-motor-validation-deps python3 robotics/rmit/build_campus_world.py --output outputs/rmit_bundoora_twin/rebuild_check_20261210` — passed; 37 buildings written, none skipped.
- `MPLCONFIGDIR=/tmp/aeronet-matplotlib PYTHONPATH=/tmp/aeronet-motor-validation-deps python3 robotics/rmit/analyse_rmit_sitl.py --run outputs/rmit_bundoora_twin/runs/20261209T182017619943Z --scene outputs/rmit_bundoora_twin/generated_v5 --output outputs/rmit_bundoora_twin/analysis/recovery_verification_20261210_v3` — passed; 2,398 truth rows, 8,237 estimate samples, 7,077 joint samples, 290 frames, 0.02557 m tracking RMSE and 0.00298 m estimate RMSE.
- `MPLCONFIGDIR=/tmp/aeronet-matplotlib PYTHONPATH=/tmp/aeronet-motor-validation-deps python3 robotics/rmit/analyse_sensor_noise_campaign.py --campaign outputs/rmit_bundoora_twin/campaigns/sensor_noise_seed_sweep_20261210 --output outputs/rmit_bundoora_twin/campaigns/sensor_noise_seed_sweep_20261210/analysis_reverified_20261210_v2` — passed; all five profile checks pass and the summary reproduces the retained means/intervals using the corrected body-frame CSV labels.
- `MPLCONFIGDIR=/tmp/aeronet-matplotlib PYTHONPATH=/tmp/aeronet-motor-validation-deps:aeronet2/src:. python3 -m pytest -q -p no:cacheprovider tests aeronet2/tests aerospace/tests` — 238 passed, 1 skipped, 1 expected failure in 37.66 s.
- The first reproduction attempt of `analyse_rmit_sitl.py` failed because `cs2cs` was absent. Both geospatial scripts now use `pyproj`; the fresh world build and this rerun passed.
- The current image has no ROS, Gazebo or KiCad executables. The recorded earlier ROS/Gazebo logs were retained, but the recovered ROS package and new portable SDF resource references were not rebuilt or simulator-tested here. `generated_v4` fails XML parsing and was not repaired or removed.

Published manifests and logs have repository-relative paths; credential-like
environment values were redacted. Raw numeric telemetry, image/video data and
mesh geometry were kept. Checksum sidecars were regenerated after metadata
normalisation. See `robotics/README.md` and `outputs/rmit_bundoora_twin/PROVENANCE.md`.

ASJ

## 2026-12-10 — recovered aerospace Python subsystem

Recovered the historical `aerospace` source and its eight test modules from
AeroNet Antigrav into the published repository. The subsystem includes rigid
body SO(3)/SE(3) utilities, a four-rotor X-frame actuator model, a quadrotor
six-degree-of-freedom integrator, geometric control, pressure and IMU sensor
models, synthetic GNSS pseudorange/range-rate generation and least-squares
solvers, and a 16-component MEKF error covariance with an augmented pressure
bias. The parameter file is stored with the Python package at
`aerospace/config/quadrotor_x500.json`; it labels its values as
simulator-authored and unmeasured. Its derived assembly mass is 0.792 kg.

Reviewed the model equations and tests before copying. The quadrotor integrates
translational and rotational rigid-body equations, updates each motor speed
with a first-order response, squares motor speed for thrust, and calculates its
allocation matrix from the rotor manifest. Independent per-rotor clipping can
change the requested wrench. The GNSS tests use synthetic satellite states;
the weather and battery models have no calibration dataset. The two rigid-body
modules retain overlapping SO(3) operations pending compatibility review.
Module documentation and the test-file description were narrowed to describe
software models and checks; no physical validation is claimed.

The historical motor-filter comparison at
`outputs/motor_characterisation/20261209T082409173862Z/` was recovered with its
original manifest and passed all recorded SHA-256 checks. It compares the
Python actuator update with a transcription of the Gazebo Sim 8 first-order
filter equation; the manifest explicitly records that no Gazebo process ran.
The campaign was rerun from the recovered source. It calculated 0.55 s per
command profile at 1, 2.5 and 5 ms steps, with 1.313 s wall time. Maximum
absolute differences were 5.68e-13, 3.41e-13 and 1.14e-13 rad/s, respectively.
The fresh CSV, plot, manifest and checksums are in
`outputs/motor_characterisation/20261210T075006080897Z/`; all hashes verified
and the generated figure was inspected. This is equation-level software parity,
not a Gazebo or aircraft response test.

The root project previously failed wheel metadata generation because setuptools
found multiple flat-layout packages. `pyproject.toml` now selects the supported
Python package families explicitly and includes the quadrotor configuration as
package data. `python3 -m pip wheel --no-deps --no-build-isolation --wheel-dir
/tmp/aeronet-wheels /tmp/aeronet-package-build-src` built
`aeronet-0.1.0-py3-none-any.whl`, SHA-256
`1943c9eaa6495033e73c7935545070a1027424b3660d8bc29c8207f196f92b88`. The
clean build copy contained the committed tree plus the reviewed package and
configuration, without prior build metadata. Inspection found zero test modules
in the wheel and one packaged airframe manifest. Installing into
`/tmp/aeronet-wheel-check-clean` and importing from outside the checkout
succeeded; the parameter loader and vehicle each reported mass 0.792 kg. This
validates package contents and import, not model fidelity.

The full source-tree selection was run after the manifest was packaged:
`PYTHONPATH=/tmp/aeronet-motor-validation-deps:aeronet2/src:. python3 -m
pytest -q -p no:cacheprovider tests aeronet2/tests aerospace/tests` → 230
passed, 1 skipped and 1 expected failure in 36.51 s. As recorded in KD-018,
the suite changed the tracked pilot manifest's checkout hash and timestamp; the
isolated review copy was restored after the run. The test suite checks
software behaviour and selected analytical cases only.

ASJ

## 2026-12-10 — Phase VIII/IX theorem-source recovery

Recovered the complete Phase VIII and Phase IX research directories from
AeroNet Antigrav into `research/source_archive/`, excluding only a generated
Python `__pycache__` file. The source documents, scripts and recorded JSON
outputs are unedited copies. Every archived file was checked against the
SHA-256 manifest. Antigrav has no usable Git history; the original path and
file hashes are the available provenance. The pre-work source archives were
also re-hashed and match their recorded digests.

Updated the theorem source map to use repository-relative paths and distinguish
historical claims from results independently checked here. The Phase VIII
equality counterexample, Phase IX coefficient counterexample, Novikov gap,
discrete-time gap and missing quadrotor correspondence remain open as recorded.
No general theorem is certified by this source recovery. Archived verifier
output was not treated as a fresh run.

Added `scripts/reverify_archived_theorems.py` to rerun selected source routines
without modifying archived code or its historical output files. The fresh
Phase VIII/IX run is retained under
`outputs/theorem_verification/archive_rerun_20261210/`, with dependency
versions, captured output and checksums. Phase IX checked 56 finite
`(r,k,j)` matrix cases; selected controller-optimisation, synthetic error-grid
and coordinate-invariance routines completed. The historical script advertises
coupled mechanical and aeroelastic tests that are not present in its executed
functions. Synthetic error-grid calculations assume a Gaussian estimator
error model and are not trajectory identification experiments. Optimisation
search results are not exhaustive. These results do not close the existing
proof gaps or provide physical evidence.

Four supplementary Phase VIII scripts also exited successfully: the SymPy
characteristic-polynomial expansion, two frequency-response probes and the
selected SISO co-stabilisation calculation. Their console output is included
with the main rerun record. These scripts are exploratory and their numerical
methods have not been independently validated as general nu-gap or robust
stability solvers.

ASJ

## 2026-12-10 — covariance-intersection estimator integration

The repository already contained covariance-intersection Gaussian fusion
primitives, but `CovarianceIntersectionEstimator` was a stub and the
experiment configuration accepted only the local reference filter. Replaced
the stub with a random-walk Kalman estimator for local observations and CI
peer updates. The estimator validates initial covariance inputs, uses a
Joseph-form local covariance update, exposes defensive copies and records the
weight from the last peer fusion. The CI weight minimises trace on a
deterministic 1,001-point grid by default.

Connected the estimator to configuration validation and the experiment
runner. Peer fusion is rejected for the local-only reference filter. The
runner now avoids writing a second manifest into the repository when a test
or caller supplies a custom output root; the per-run manifest remains beside
its output. The earlier pilot-manifest side effect was reproduced during
testing, the baseline manifest was restored, and KD-018 is resolved. A
regression test checks that custom-root runs leave the tracked manifest
unchanged.

The estimator model, architecture and software contracts now describe the
implemented method and its limits. CI assumes input estimates are consistent
and refer to the same state and frame. Delayed-state alignment, frame
transforms and inconsistency detection are not implemented (KD-023). No UAV
flight or asynchronous telemetry result is claimed.

The seeded finite-sample CI check draws 30,000 pairs of correlated Gaussian
errors and applies the actual CI matrix gains. Its first version failed
because the independent test used the information weight as a direct mean
gain; the calculation was corrected and then passed. The first full-suite
attempt was interrupted at 30% while the new runner test used an unnecessarily
long inherited configuration. The test configuration was reduced to three
agents and 0.3 s, then the suite passed:
`PYTHONPATH=/tmp/aeronet-motor-validation-deps:aeronet2/src:. python3 -m
pytest -q -p no:cacheprovider tests aeronet2/tests aerospace/tests` → 238
passed, 1 skipped and 1 expected failure in 28.65 s. The selected estimator,
runner and determinism tests also passed 20/20. Ruff was unavailable in the
validation environment (`No module named ruff`); modified Python files passed
`py_compile`.

Built `aeronet-0.1.0-py3-none-any.whl` (SHA-256
`5530c36579e505da4320d09b20bf7fef06720470b5d4f716fbb57626ff9161d1`),
installed it under `/tmp/aeronet-ci-wheel-install`, and imported and exercised
the estimator from `/tmp`. This verifies packaging and import behaviour, not
flight performance or general CI consistency.

ASJ

## 2026-12-10 — preliminary hardware source recovery

Reviewed the four hardware files present only in Antigrav: the OpenSCAD
quadrotor frame, KiCad schematic, PCB architecture note and BOM. Copied them
into the existing `hardware/mechanical`, `hardware/pcb` and `hardware/bom`
directories. All four match their source bytes and pass the repository
SHA-256 manifest.

The source claims the PCB specification is complete, but the schematic has
an empty symbol library, partial wiring and no full pin/net connectivity. The
specification, schematic and BOM disagree about the buck/LDO parts, reference
designators, radio and CAN devices. No `.kicad_pcb` layout was present.
OpenSCAD and KiCad CLI were unavailable, so the geometry and electrical rules
were not validated. The audit, system architecture and hardware README now
identify the design as preliminary and unfabricated; no hardware performance
or fabrication claim is made. The inconsistencies are recorded as KD-024.

ASJ

## 2026-12-10 — motor-response and wind-campaign recovery

Recovered `outputs/gazebo_motor_response` and `outputs/quadrotor_physics_campaign`
with raw telemetry, source snapshots, analyses, figures, manifests, build logs
and failed attempts. The 11 motor-tree and 2 wind-tree checksum sidecars
verified before recovery. Generated bytecode was excluded; workstation paths
and credential-like environment values were redacted; CSV line endings were
normalised without changing numerical values. Sidecars were regenerated and
the source/recovery scope is recorded in each output tree's `PROVENANCE.md`.

The motor source snapshot contains 44 non-bytecode files: 33 match current
repository files, eight are historical aerospace/controller/test variants,
and three are duplicate world/config/integrity aliases retained inside the
self-contained snapshot. Current `aerospace/` sources were not overwritten
with older snapshot code. The current analysis was rerun against the final
controlled-step and closed-loop records: 541 step samples per rotor with
7.92–13.42 rad/s zero-offset model residuals; 6,800 aligned closed-loop samples
per rotor with 4.69–4.74 rad/s residuals. Same-trace 2–3 ms offset fitting is
not an independent latency measurement.

The 12-case wind run records 36 s and 13,512 samples. The expanded campaign
records 52 runs, 156 s and 58,552 samples. Its data were complete before a
plotting failure and the saved-trajectory figure was recovered without another
simulation. A clean data-only replay then exposed a missing `figures/` directory
creation. The post-processing branch now creates it; rerunning against a copy
of the saved data completed and wrote a figure, manifest and checksums. No
wind simulation was rerun in this validation environment.

Validation performed:

- `MPLCONFIGDIR=/tmp/aeronet-matplotlib PYTHONPATH=/tmp/aeronet-motor-validation-deps:. python3 robotics/gazebo/analyse_motor_response.py --step-run outputs/gazebo_motor_response/20261209T092500Z/controlled_step --sitl-run outputs/gazebo_motor_response/20261209T092500Z/closed_loop_sitl --source-root . --output outputs/gazebo_motor_response/20261209T092500Z/analysis_reverified_20261210` — passed; raw-data alignment and four-rotor model comparison regenerated.
- `MPLCONFIGDIR=/tmp/aeronet-matplotlib PYTHONPATH=/tmp/aeronet-motor-validation-deps:. python3 robotics/gazebo/run_quadrotor_wind_timestep_campaign.py --source-root . --output /tmp/aeronet-wind-postprocess --postprocess-existing` — passed after the fix; 52 runs, 156 s, 58,552 trajectory rows and a regenerated figure. The first run failed because `figures/` did not exist; the failure is recorded as KD-029.
- The 238-test Python selection passed earlier in this session. This targeted check executes the corrected post-processing path; ROS/Gazebo are unavailable for new SITL execution.

ASJ
