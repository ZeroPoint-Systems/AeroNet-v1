# AeroNet execution progress

## 2026-12-09 — preservation and telemetry schema milestone

- Read the complete 2,450-line `/home/adil/aeronet/MANDATE.md` (the file has
  no trailing newline; the earlier 2,449-line count was incorrect).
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
- Parameter parity work began with a read-only extractor in the Antigrav tree,
  `scripts/audit_quadrotor_parameter_parity.py`. It reports source values and
  six discrepancies without altering the aircraft definition. The extraction
  confirms that Python mass is 0.772 kg, Gazebo's assembled mass is 0.792 kg,
  and the ROS launch override is 0.772 kg despite a 0.792 kg node default. It
  also confirms differing arm definitions, motor constants and response times,
  and missing rotor parallel-axis inertia in the ROS controller parameters.
  These are now KD-017 and TV-013. No SITL comparison should be treated as
  cross-model validation until they are resolved.
- The parameter audit regression test passed, and the complete Antigrav suite
  then passed: `PYTHONPATH=. pytest -q` → 66 passed in 8.64 s. The audit is
  source extraction only; it supplies no propulsion calibration evidence.

[DATE: YYYY-MM-DD]

The Gazebo component values are now held in
`robotics/aeronet_ros2_ws/src/aeronet_flight_control/config/quadrotor_x500.json`.
Python dynamics load its total mass, composite inertia, rotor spacing and thrust
limit from that file. The ROS launch loads the installed copy. The assembly
calculation uses each component's mass, centre and centred inertia, then applies
the parallel-axis theorem. Recalculation agrees with the recorded derived
values. These are simulator-authored values, not measurements.

The parity report found matching mass, arm locations and diagonal inertia in
Python and ROS and matching rotor positions in the arena SDF. The URDF still has
different mass properties, and no Gazebo step response or physical calibration
has been recorded. The full Antigrav suite passed with 68 tests. A clean ROS 2
Jazzy build installed the controller and manifest under
`/tmp/aeronet_ros_install2`; the launch file loaded with `--show-args` after
directing ROS logs to `/tmp`. No flight or SITL result was generated.

The Python actuator now carries angular speed as state and derives rotor force
from its square. Its discrete step matches the closed-form first-order motor
response in the analytical test. This is a Python solver check, not a Gazebo
comparison.

The rotor mixer also had a source-order defect: its roll, pitch and yaw rows did
not follow the Gazebo rotor locations and spin directions. The allocation matrix
is now calculated from the manifest geometry. A wrench check for each rotor
passes. The full Antigrav suite passes 69 tests.

The parity utility now independently calculates the Gazebo assembly centre and
inertia from the SDF links, then checks rotor masses, centred inertias, turning
directions, motor constants and time constants against the manifest. It reports
no source mismatches. This independent source comparison does not compare the
Gazebo solver's dynamic response with Python.

Each new run now receives a `SHA256SUMS` file covering its data, video, image,
logs and manifest. Sidecars were added without altering existing run files in
the four existing SITL folders, including the two incomplete attempts. All four
verified. The integrity test detects a changed file. The full Antigrav suite
passes 71 tests.

The component calculation places the assembly centre of mass 0.0006313 m above
`base_link`. The ROS controller uses the `base_link` odometry pose with the
composite-centre inertia and does not transform the reference point. This is
recorded as KD-019; the present SITL result does not test that small offset's
effect.

The Phase VIII characteristic-polynomial formula gives a general equality
counterexample at `k=r-2`: for any Hurwitz baseline polynomial,
`p_epsilon(s)=s^(r-1)(s+k_(r-1))` at epsilon one, so the spectral abscissa is
zero. The source's strict `alpha>0` conclusion and its stronger Part I event
separation fail only at this index and equality. Part II's PAC events at
`alpha<=-omega_c` remain disjoint because zero is above that threshold. Exact
rational checks of the repeated-pole family at orders 2 through 20 pass. At
other equality indices, the coefficient-positivity lemma in
`THEOREM_SOURCE_MAP.md` rules out roots confined to the closed left half-plane
when the threshold coefficient vanishes. Strictly above threshold, a negative
coefficient gives an open-right-half-plane root.
The continuous-time path KL bound is now derived under common-initial-law,
unique-stopped-law and non-explosion assumptions. The source's unrestricted
policy statement still needs those conditions made explicit.
An additive erratum at `research/phase8_fundamental_limits/equality_boundary_erratum.md`
states the corrected `alpha>=0` boundary result and separates the false Part I
consequence from the still-valid Part II bandwidth-event separation for this
case. The original theorem wording remains visible with a status notice.

EXP-SITL-001 then ran the ROS 2 Jazzy controller in the Gazebo Harmonic arena.
The run produced 2,280 odometry rows over 14.502 s simulated time and 277 camera
frames. Mean hover altitude was 1.202 m; mean manoeuvre position was
(1.014, 0.508) m; mean landing altitude was 0.048 m. Each registered limit was
met. Odometry and frame timestamps increased strictly. Controller, world,
bridge configuration and airframe manifest hashes are in the run manifest. The
run-folder to manifest timestamp interval was 35.875 s; this is an approximate
wall duration. No random seed or repository revision was captured. The result
is one nominal simulated integration run, not a physical or general stability
claim.

Run folder: `outputs/gazebo_single_uav/20261208T144511851545Z`.

The first repeat, `outputs/gazebo_single_uav/20261208T145104513644Z`, stopped at
12.396 s simulated time because the 32 s wall cap expired. It had no landing
samples; its landing metric was NaN and the runner rejected the incomplete run.
Process logs showed no component error. The runner now defaults to a 60 s cap,
records wall duration and states whether it reached the target simulation time.

The repeat completed at `outputs/gazebo_single_uav/20261208T145301865658Z`:
14.502 s simulated, 30.190 s wall, 2,305 telemetry rows and 281 camera frames.
Hover, manoeuvre and landing means differed from the first run by less than
0.0002 m. This demonstrates repeatability for one nominal condition without a
random seed; it does not establish statistical robustness.

ASJ

## 2026-12-11 — Synchronous multi-UAV video instrumentation

[DATE: 2026-12-11]

Added `robotics/gazebo/overlay_multi_uav_video.py`. It preserves the original
camera recording and emits a separate MP4, first-frame PNG and five mission
keyframes. Ground-truth and estimator states are interpolated against their
own simulation timestamps at each camera-frame time; the overlay shows the
measured state, estimate, 3D error and estimate age. Applied it to the
preserved diagnostic, radial mission, CBF failure and no-CBF ablation runs.
All four videos contain the same frame count as their camera timestamp CSVs;
run checksums were regenerated and verified.

The paired CBF figure and its CSV distinguish the 10% loss / 50 ms latency
failure from the matched no-CBF completion. Each run manifest now records
SHA-256 hashes for the C++ allocator, ROS nodes, launch file, MEKF, Gazebo
world and bridge configuration. The older diagnostic run uses its dated
pre-fix estimator backup hash.

Visual review confirms that the present footage is a single 960 × 540 camera
over a plain arena floor. The aircraft and measured overlays are visible, but
this does not meet the requested campus-scale, detailed multi-camera visual
standard. A geographically grounded multi-UAV campus scene and additional
camera views remain outstanding; these diagnostic renders are not presented
as the finished visual environment.

ASJ

## 2026-12-11 — Four-UAV radial mission and estimator recovery

[DATE: 2026-12-11]

Added shutdown counters for received, integrated, non-monotonic and gap-skipped
IMU samples. The diagnostic run `20261210T193505702988Z` exposed a startup-order
defect: when MoCap initialised the filter before the first IMU callback,
`last_imu_time` remained unset and every later IMU message was rejected. The
preserved run confirms this for UAV 0 and UAV 3 (3,159/3,131 received and
rejected as non-monotonic); UAV 1 and UAV 2 integrated 2,759 and 2,843 samples.
The first later IMU message now seeds the timestamp, after which monotonic
samples propagate normally. A dated source backup and checksums are retained
under `docs/execution/backups/2026-12-11-imu-first-sample-fix/`.

Verification commands:

- `PYTHONPYCACHEPREFIX=/tmp/aeronet_pycache python3 -m py_compile robotics/aeronet_ros2_ws/src/aeronet_flight_control/scripts/mekf_state_estimator_node.py`
- `pytest -q -p no:cacheprovider aerospace/tests/test_mekf_recovery.py aerospace/tests/test_mekf_altitude.py` — 9 passed.
- `source /opt/ros/jazzy/setup.bash && colcon --log-base /tmp/aeronet_multi_uav_build/log build --base-paths robotics/aeronet_ros2_ws/src --build-base /tmp/aeronet_multi_uav_build/build --install-base /tmp/aeronet_multi_uav_build/install --packages-up-to aeronet_flight_control --symlink-install` — package built.

The four-agent `radial_outbound` Gazebo run `20261210T193710214409Z` completed
14.502 simulated seconds in 62.129 s wall time. All agents reached their
mission endpoints; all three process exit codes were zero. Each estimator
integrated 2,781–2,842 IMU updates, with zero non-monotonic timestamps. The
analysis reports 3D position RMSE of 0.0091–0.0100 m and a minimum horizontal
pairwise separation of 3.5355 m. The run includes 3,888 telemetry rows, 281
camera frames, a 14.5 s MP4, network-event and separation CSVs, and PNG/PDF
diagnostics; checksums pass when checked from the run directory. Data are
simulated in the four-UAV arena with an ideal ring network and one seed. They
do not prove a theorem, validate physical fidelity or establish a stochastic
performance claim. The earlier diagnostic run remains preserved as failure
evidence. The figure generator now uses mission-specific start/goal markers,
fits its bounds to the complete tracks and reports both horizontal and 3D
position errors.

ASJ
## 2026-12-11 — Loss/latency ring mission and CBF ablation

[DATE: 2026-12-11]

Ran two four-UAV `ring_waypoints` cases with the same ring topology, 10% random
packet loss, 50 ms fixed latency and network seed 19. The CBF-enabled run
`outputs/multi_uav/runs/20261210T194155964321Z` completed its 14.51 s
simulation, but UAV 3 descended to a final-window mean altitude of 0.046 m;
the other three agents reached their goals. The event log records 1,965
queued messages, 1,958 deliveries and 205 random drops (2.99 MB queued
payload). Minimum horizontal separation was 2.241 m, above the 1.4 m reference
radius. UAV 3 had allocator residual warnings before descent and the estimator
rejected barometer updates after its estimated altitude fell below zero.

The matched no-CBF run `20261210T194431788365Z` completed with all four agents
inside the mission criteria and a 2.365 m minimum separation. A paired PNG/PDF
figure and per-agent CSV are under
`outputs/multi_uav/comparisons/ring-cbf-loss-latency-seed19/`. This is one
descriptive run per condition. It suggests an actuator/avoidance interaction
for follow-up; it does not establish that CBF or packet loss caused the
failure. The arena, dynamics and sensor observations remain simulated, and
this comparison is neither a theorem proof nor a physical validation.

ASJ

## Expanded uniform-wind waypoint campaign

[DATE: 2026-12-09]

Extended the Python 6-DoF waypoint and timestep campaign to calm conditions and
East, West, North and South uniform winds at 1.5, 3.0 and 4.5 m/s. The same
three-second cubic waypoint-and-hold mission ran at 10, 5, 2.5 and 1.25 ms:
52 cases, 156 s aggregate simulated and 58,552 trajectory samples. No actuator
allocation saturation was recorded. Across wind cases, worst position RMSE
against the 1.25 ms reference was 3.574 mm at 10 ms, 1.519 mm at 5 ms and
0.508 mm at 2.5 ms. The 1.25 ms trajectory is only a numerical reference.

The initial simulation data completed, then plotting failed on a Matplotlib
shared-axis setting. The failure is retained and the figure was recovered from
saved data without rerunning the simulations. Reproduction details, data and
limitations are in `outputs/quadrotor_physics_campaign/20261209T101500Z/`.
This campaign does not validate local weather, physical aircraft response or
theorems. The next substantial step is a Gazebo full-state parity campaign
with recorded forces, inertial state and actuator streams, followed by
disturbance and fault envelopes.

ASJ

## Sensor-estimator-controller SITL integration

The Gazebo Harmonic and ROS 2 Jazzy profile at
`outputs/gazebo_single_uav/20261208T160911576663Z` completed 14.508 s of
simulated time in 26.230 s wall time. It retained 2,371 truth rows, 2,304
simulated pose measurements, 3,316 measured IMU samples and 5,561 MEKF
estimates. The controller used estimated position, velocity and attitude and
measured gyro rate. Six processes exited with status zero. The profile met its
registered hover, manoeuvre and landing limits; checksums are recorded with
the run. The fixed camera produced 289 frames in a simple arena.

This is one synthetic, short-duration simulation. Pose measurements derive
from Gazebo truth; no GNSS receiver was connected to this ROS estimator. The
telemetry streams are asynchronous, the camera has one view, and the result
does not establish statistical repeatability, campus fidelity or physical
validity. Failed timing, rate-feedback and QoS runs remain in the run history.

The Antigrav Python suite passed 87 tests. SITL Python files compile, and the
primary execution-register diff passes whitespace checks. Remaining work
includes sensor timing alignment, GNSS ROS integration, atmospheric and
aircraft-model validation, multi-seed fault campaigns and the theorem audits
listed in the roadmap. A focused follow-up passed nine tests covering the
Phase VIII exact-rational boundary family, GNSS fusion and IMU noise. The
Phase VIII checker again verified the equality factorisation for `r=2..20`
at `omega_c=3/2`; the primary-tree Phase IX checker again found the stated
`r=4,k=1` coefficient argument false by exact signs at 0.3 and 0.4. These
checks establish counterexamples for the stated cases, not a complete proof
of the remaining theorem claims.

[DATE: YYYY-MM-DD]

ASJ

The GNSS weighted least-squares solver previously returned its last iterate
without indicating that the configured iteration limit had been reached. It
now requires convergence of the complete position and receiver-clock update
and raises an error otherwise. A deliberately under-iterated synthetic case
checks this failure path. The full Antigrav suite passes 82 tests.

[DATE: YYYY-MM-DD]

ASJ

## GNSS position fusion

Added WGS-84 geodetic-to-ECEF and ECEF-to-ENU transforms, including covariance
rotation, plus an adapter that fuses the pseudorange WLS position and covariance
into the 15-state MEKF. The estimator update now accepts a full positive-definite
position covariance while retaining the scalar-noise interface. Tests cover
local-frame geometry, covariance invariants, rejection of invalid WLS results,
and the complete synthetic observation-to-estimate path. This does not yet
cover satellite ephemerides, asynchronous measurement latency, outages and
recovery, or ROS/Gazebo transport.

[DATE: YYYY-MM-DD]

ASJ

The Phase IX information-bound note incorrectly inferred Novikov's condition
from finite expected integrated energy. That implication is not valid in
general, and policy measurability alone does not establish well-posed or
equivalent path laws. The source audit now states explicit sufficient
conditions and limits the claim: the lower bound is conditional until the
policy class is narrowed or a weaker change-of-measure result is proved.
Deterministic fragility results are independent of this correction. Focused
exact-rational theorem checks and GNSS sensor tests passed in the current
source tree; they do not establish the unresolved statistical theorem.

[DATE: YYYY-MM-DD]

ASJ

## Next concrete work

1. **Completed, scoped:** audited AN-T1 Phase VIII's boundary statement and
   adjacent Part I proof steps. At threshold, `alpha>=0` for all allowed
   indices; equality at `k=r-2` gives `alpha=0`, disproving the strict claim
   and the `alpha<=0` event-separation consequence there. Part II bandwidth
   success events remain disjoint. The discrete-time result and conditional
   continuous-time path KL bound are now derived; unrestricted policy scope
   and physical-system correspondence remain unresolved. Details:
   `THEOREM_SOURCE_MAP.md`, dated 2026-12-09.
2. **Completed, scoped:** Python motor response matches the documented
   Gazebo Sim 8 filter equation numerically, and live Gazebo Sim 8.15.0 / ROS 2
   Jazzy runs now capture separate command and rotor-joint streams. Four
   distinct controlled step profiles and one 14.514 s closed-loop SITL run are
   recorded in `outputs/gazebo_motor_response/20261209T092500Z/`. The SDF's
   `rotorVelocitySlowdownSim=10` is required to compare joint magnitudes with
   commands. Remaining timing residuals and the absence of physical calibration
   are recorded below; they are not concealed by the source-equation parity.
3. Reconcile the URDF and historic campaign variants while preserving old data.
4. Implement a true six-rotor allocation and an independent fixed-wing model;
   the detailed Gazebo builder currently produces only quadrotors.
5. Add ROS graph/topic readiness checks and executable/dependency hashes to
   SITL capture, then compare logged simulator outputs against independent
    analytical cases.
6. Compare Python and Gazebo full-state trajectories under common actuator
   inputs after resolving the parameter and centre-of-mass frame differences.
   Extend the registered waypoint campaign with measured sensor timing,
   communication loss and atmosphere cases once those interfaces are aligned.

## Motor response and rotor telemetry increment

The simulator-authored Python motor state and SDF both use 0.02 s rise/fall
constants, a 1100 rad/s speed limit and the same thrust coefficient. Inspection
of the upstream gz-sim8 `FirstOrderFilter::UpdateFilter` shows an exact
zero-order-hold exponential update, matching the Python update law. The
reproducible four-rotor source-equation campaign used commands 0, 500, 900, 300
and 0 rad/s over 0.55 s at three fixed time steps. Maximum absolute Python to
source-equation errors were 5.68e-13 rad/s (1 ms), 3.41e-13 rad/s (2.5 ms) and
1.14e-13 rad/s (5 ms); this is numerical verification of the equations, not a
Gazebo flight or measured actuator result. Data, figure, manifest and verified
checksums are in `AeroNet Antigrav/outputs/motor_characterisation/20261209T082409173862Z/`.

Inspection found that the existing SITL telemetry's motor columns came from
the ROS command topic. The configured `motorSpeedPubTopic` element is not
implemented by the inspected Gazebo Sim 8 motor system, so the old runs contain
no actual rotor-speed measurement. The arena now publishes four rotor joints
through Gazebo `JointStatePublisher`; the bridge and SITL logger retain signed
joint velocity, direction-normalised speed magnitude, and command/joint
timestamps in `motor_joint_states.csv`. SDF XML parsing and runner Python
compilation passed at that stage. Live runtime evidence was added on
2026-12-09 in a different Ubuntu 24.04 ROS Jazzy environment, as detailed
below.

Focused validation first had three failures because the new test expected
less than 1 rad/s residual after only five time constants. The analytic
residual is about 2.02 rad/s; the assertion was corrected to a 3 rad/s bound.
`PYTHONPATH=/tmp/aeronet-motor-validation-deps:. python3 -m pytest -q aerospace/tests/test_motor_response_parity.py aerospace/tests/test_aerospace_models.py`
then passed 13 tests. The initial failure was a test-bound error, not a model
disagreement. Dependencies were installed only under `/tmp`; no system Python
packages were changed.

Gazebo motor filter source: [gz-sim8 `MulticopterMotorModel.cc`](https://raw.githubusercontent.com/gazebosim/gz-sim/gz-sim8/src/systems/multicopter_motor_model/MulticopterMotorModel.cc).

[DATE: 2026-12-09]

ASJ

## Live Gazebo motor response

[DATE: 2026-12-09]

The ROS 2 Jazzy `aeronet_flight_control` package built from a preserved source
snapshot in an isolated `/tmp` workspace (`colcon` completed one package).
Gazebo Sim 8.15.0 and the `ros_gz_bridge` were available. A first launch inside
the sandbox failed because local UDP sockets were denied; its logs are
preserved. The isolated retry ran successfully.

A controlled 1.0 s simulation sent separate, timestamped up/down command
profiles to all four rotors. It retained 541 joint-state samples and 211
command samples; Gazebo and bridge exited zero. The rotor links use
`rotorVelocitySlowdownSim=10`, so raw joint rates were one tenth of the
command-scale speed. The saved analysis applies that world-derived scale and
replays the source `QuadrotorActuators` implementation. Per-rotor Python-model
RMSE was 7.92, 8.22, 8.62 and 13.42 rad/s using recorded times. A 2–3 ms
fixed-offset fit reduced these to 6.08, 4.94, 5.58 and 8.64 rad/s; the offset
was fitted on the same trace and is diagnostic only. The worst transition
sample differed by 116.63 rad/s, so command delivery and joint sampling still
need tighter time alignment.

The accompanying sensor-estimator-controller run reached 14.514 s simulated
time in 22.314 s wall time and logged 6,802 joint samples. Hover altitude was
1.240 m, manoeuvre mean (1.018, 0.509) m and landing mean 0.050 m. The existing
registered limits were met. This run used simulated pose and IMU instruments
in the simple arena. It establishes runtime integration only, not physical
motor calibration, campus fidelity, statistical repeatability or theorem
validity. Data, source snapshot, scripts, figure, manifests, logs and verified
checksums are in
`outputs/gazebo_motor_response/20261209T092500Z/REPORT.md`.

ASJ

[DATE: YYYY-MM-DD]

The GNSS module accepts caller-supplied ECEF satellite states. It calculates
pseudorange and range-rate observations with receiver clock bias/drift,
satellite clock corrections, optional path delay and explicit outages.
Weighted least squares estimates position, clock bias, velocity and clock
drift; an ECEF-to-ENU adapter now fuses its position and covariance into the
MEKF. The synthetic GNSS-to-MEKF path is tested, while orbit data, campus
obstruction, latency handling and ROS transport remain absent. The GNSS
position solver now rejects an iterate that has not converged. The full
Antigrav suite passes 82 tests.

ASJ

## Integrated quadrotor wind and timestep campaign

[DATE: 2026-12-09]

The preserved Python 6-DoF model, geometric controller, four motor states and
air-relative drag completed a deterministic cubic waypoint and hold under
calm, 1.5 m/s East and 1.5 m/s South uniform ENU wind. Each condition ran at
10, 5, 2.5 and 1.25 ms for 3 s: 12 cases, 36 s aggregate and 13,512 samples.
No actuator allocation saturation occurred. Against the finest-step
trajectory, the worst position RMSE was 3.55 mm at 10 ms, 1.52 mm at 5 ms and
0.508 mm at 2.5 ms. Worst attitude RMSE was 0.00568, 0.00244 and 0.000814 rad.
The finest step is a numerical reference, not independent physical truth.

This adds model-level closed-loop waypoint and wind response evidence. The
wind is spatially uniform, parameters remain simulator-authored and
unmeasured, and the campaign does not model the RMIT campus, sensors,
communications or battery energy. Trajectories, convergence metrics, figure,
script, model hashes and checksums are in
`outputs/quadrotor_physics_campaign/20261209T094000Z/`.

ASJ

## 2026-12-10 — discrete-time theorem correction

[DATE: 2026-12-10]

Derived a sampled-data replacement for the Phase VIII forward-Euler claim.
The source used continuous spectral abscissa as its discrete-time success
criterion, which is insufficient: the exact `r=2` example with continuous
poles `(-10,-10)` and step `3/10` has Euler poles `(-2,-2)`.

For discrete margin `rho(I+h(A0-B0K)) <= q`, `0<q<1`, and
`m=r-2-k`, the Vieta/determinant argument gives the sufficient perturbation
threshold `binomial(r,m)*(h/(1-q))^m`. At the boundary row, equality gives a
unit pole; for all other rows the threshold forces a pole outside the unit
disc. A direct finite-step Gaussian KL calculation gives the matching
two-point sample lower bound without a Novikov assumption. This does not
resolve the separate continuous-time arbitrary-policy regularity gap.

The independent verifier passed 108 exact characteristic-identity checks,
108 exact coefficient cancellations and 108 numerical eigenvalue checks
across orders 2–9, all allowed rows and three rational step/margin pairs.
The derivation, limits, raw results, source snapshot and reproduction command
are in `research/theorem_verification/discrete_time_euler_correction.md` and
`outputs/theorem_discrete_time/20261210T130000Z/`.

ASJ

## 2026-12-10 — continuous-time information bound

[DATE: 2026-12-10]

Replaced the failed inference “finite expected energy implies Novikov” with a
localisation proof. Stop the two controlled diffusions on exit from a bounded
state region. The drift difference is bounded on each stopped problem, so
Girsanov gives its exact entropy cost. Non-explosion makes the stopped path
laws converge in total variation; lower semicontinuity passes the bound to
the full path laws. This yields
`D(P0 || P1) <= epsilon^2 T v_(r-1)^2/(2 sigma_w^2)` without global Novikov.

The result assumes a common model-independent initial law, unique weak laws
for all stopped systems, and non-explosion under both hypotheses. These
conditions narrow the source's unrestricted adapted-policy claim; policies
without well-defined unique path laws are outside the repaired statement.
Proof and exact assumptions are in
`research/theorem_verification/continuous_time_information_localisation.md`.

ASJ

## 2026-12-10 — Phase IX OLS upper-bound campaign

[DATE: 2026-12-10]

Audited the proposed matching upper bound and simulated the actual order-three
Euler-Maruyama diffusion rather than its Gaussian error shortcut. The main
campaign ran 2,000 paths at each of 1, 2, 5, 10 and 20 s with a 2 ms step; a
500-path repeat used a 1 ms step. The half-mean excitation event occurred in
1,997/2,000 one-second paths and all longer paths. Monte Carlo score variance
tracked the exact Euler excitation-moment prediction; finer-step predicted
excitation rates differed by at most 0.15%.

This supports one forced order-three configuration only. The source computation
does not simulate the state process; its expected-energy constraint does not
by itself establish the required lower-tail event. The matching PAC upper
bound remains open pending policy-uniform excitation concentration and a
two-sided robust pole-placement radius. The source's OLS bias sign is also
incorrect, although the absolute bound is unchanged. Run data and analysis
are in `outputs/theorem_upper_bound/`; the proof audit is in
`research/theorem_verification/phase9_matching_upper_bound_audit.md`.

ASJ

## 2026-12-10 — RMIT Bundoora open-data Gazebo integration

[DATE: 2026-12-10]

Downloaded and retained an OpenStreetMap Bundoora extract, projected its East
and West campus polygons into GDA2020 / MGA zone 55, and generated a Gazebo
scene anchored at the mapped West Campus Sports Oval. The scene contains 37
mapped building footprints, 934 road/path visual segments, a quadrotor with
the existing Gazebo motor, IMU, joint-state and odometry systems, and a campus
camera. Thirteen footprint heights are derived from OSM level counts; 24 use
a documented 9 m assumption, and no explicit height tags were present. The export includes
WGS 84 GeoJSON, meshes, local simulation geometry and data provenance.

The ROS 2 Jazzy sensor–MEKF–controller loop completed a 14.502 s Gazebo Sim
8.15.0 flight: take-off, a 1.0 m East / 0.5 m North waypoint, and landing.
There were 2,398 truth rows, 8,237 estimates, 7,077 rotor-joint states and 290
camera frames. All seven processes exited zero. Tracking RMSE was 0.0256 m;
time-aligned state-estimate RMSE was 0.0030 m; mean hover was 1.199 m, waypoint
mean (1.015, 0.507) m and landing mean 0.054 m. The map/trajectory figure and
profile plot were generated from the retained OSM features and flight data.

The archived ROS package was rebuilt with colcon into a fresh install and the
flight was repeated with the same sensor seeds. The controller executable
hash matched. The reproduction completed 14.502 s in 63.858 s wall time, with
2,387 truth rows, 8,202 estimates, 7,040 rotor-joint states and 290 frames.
Differences from the initial run were 0.000124 m in mean hover altitude,
0.000035/0.000091 m in waypoint East/North, 0.001214 m in landing altitude,
0.000143 m in tracking RMSE and 0.000073 m in time-aligned estimate RMSE.
All seven registered comparison tolerances passed. The two runs share the same
random seeds and constitute build/run reproducibility evidence for one
condition, not independent stochastic replicates.

Three failures remain preserved: collision mesh export without normals
aborted DART; an off-origin aircraft violated the local mission reference;
and one camera XML revision failed parsing. The first 20 ms of final telemetry
also show an initial 19.94 m/s speed that decays below 0.21 m/s by 24 ms; the
cause is unresolved and recorded as KD-029.

This is a first open-data, flat-terrain 2.5D integration, not a complete or
survey-validated campus twin. OSM completeness and positional accuracy are
unverified; no elevation model, orthophoto, facade detail, vegetation, GNSS or
campus-scale mission is included. The single short mission demonstrates
simulated ROS/Gazebo integration only, not physical aircraft performance. Raw
data, video, world, figure, reproduction instructions, hashes and failures are
under `outputs/rmit_bundoora_twin/`; EXP-RMIT-001, TV-030 and KD-028/029 record
the scope and unresolved limitations.

ASJ

## 2026-12-11 — Native fixed-wing dynamics foundation

Implemented a native C++ six-degree-of-freedom fixed-wing model in
`simulation/cpp/core/`. It uses body-forward/right/down axes, NED position,
body-to-NED quaternion attitude, rigid-body force and moment equations, a
coefficient-based lift/drag model with a bounded post-stall branch,
rate/control-surface aerodynamic terms, first-order surface and throttle
response, wind-relative airspeed, and RK4 integration. Parameters and units
are explicit in the public header.

The model was exercised by deterministic unit cases for level trim, quaternion
normalisation, post-stall response, headwind airspeed/drag, actuator response,
propulsive acceleration, pitch response and invalid inputs. A clean out-of-source
CMake build completed and CTest passed 6/6 targets. The same clean test run
exposed a pre-existing allocator-test sign expectation inconsistent with the
model's `r × T` convention; the original test was backed up, the expectation
corrected, and the full suite then passed. Commands: `cmake -S
simulation/cpp/core -B /tmp/aeronet_core_fixedwing_build
-DAERONET_CORE_BUILD_TESTS=ON -DAERONET_CORE_BUILD_TOOLS=ON`; `cmake --build
/tmp/aeronet_core_fixedwing_build -j2`; `ctest --test-dir
/tmp/aeronet_core_fixedwing_build --output-on-failure`.

The parameter set used in tests is synthetic. No calibrated aircraft parameters,
airframe-specific trim schedule, closed-loop mission, Gazebo integration,
independent reference comparison or physical measurements are included. This is
a tested low-order model foundation, not a high-fidelity or validated aircraft
model. Dedicated mission execution and scientific telemetry/figures remain
outstanding.

ASJ

## 2026-12-11 — Asset and evidence catalogue

Added `scripts/build_asset_evidence_register.py` and generated
`docs/execution/ASSET_EVIDENCE_REGISTER.csv`. The register indexes 1,266 files
under `outputs/` and `experiments/`, including content hashes, working-tree
state, available source revision/branch, run ID, nearest manifest, recorded
configuration references and sidecar status. Python bytecode caches are
excluded. Validation found 464 matching sidecar checksums and no mismatches; 802 indexed files have no matching
sidecar entry. This is an integrity index, not validation of the experiments.

The scan found no satellite/orthophoto or elevation raster. The active Bundoora
manifest describes OSM-derived extrusions with 24 assumed heights and a flat
terrain plane. Current Victorian Vicmap Basemap imagery requires a subscription;
Sentinel-2 is open but its 10 m bands only suit broad campus context. No imagery
was copied or represented as integrated. New build, ROS, Gazebo or screen
capture checks could not run in the active environment because the executables
and supporting Python libraries are absent from `PATH`/Python 3.14. Stored
simulation videos and frames were indexed without regeneration.

Before editing these already modified execution registers, exact dated copies
were made in `docs/execution/backups/2026-12-11-asset-evidence-register/` and
their SHA-256 values compared with the source files.

ASJ
