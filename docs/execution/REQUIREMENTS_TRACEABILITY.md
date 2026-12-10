# Requirements traceability ledger

Completion criteria below are measurable. Status is `Not assessed` until code,
build, experiment, or source evidence has been inspected. `Partial` means only
the named slice has evidence; it does not imply section completion.

| Mandate | Requirement group | Completion criterion / evidence required | Status |
|---|---|---|---|
| Opening, 1 | Audit and preservation | Both trees inventoried; builds/dependencies run; theorem source located; defects recorded; backups verified | Partial: backups verified, initial inspection only |
| 2 | Quadrotor | Four actuator states, rigid-body equations, parameters, controller, estimator and independent validation recorded | Partial: recovered 6-DoF quadrotor, four-rotor actuator model and simulator-authored parameter manifest; 238 Python tests pass and motor-filter equation parity is recorded. Parameters remain unmeasured; no aircraft validation |
| 2 | Hexacopter | Six-rotor geometry/allocation and distinct parameters validated independently | Not assessed |
| 2 | Fixed wing | Air-relative lift/drag, control surfaces, propulsion and stall-domain tests demonstrated | Not assessed |
| 3 | Campus digital twin | Licensed spatial data, CRS/local-frame transforms tested, East/West assets positioned with provenance | Partial: retained OSM extract, EPSG:7855 conversion, campus footprints and flat-terrain scene were used in recorded Gazebo runs. Building heights and positional accuracy are not survey-validated; the portable resource-path rewrite awaits a Gazebo rerun |
| 4 | Sensor instrumentation | Configurable sensor models document units, frames, rates, noise, bias, saturation and limitations | Partial: IMU, barometer, synthetic GNSS, atmosphere and wind models are present. Sensor statistics and environment parameters are not calibrated against field data |
| 5 | Telemetry and acquisition | Layered schema, asynchronous clocks, storage, checkpointing, manifests and integrity report demonstrated | Partial: per-stream telemetry, run manifests, camera frame times and checksums are retained for nine completed runs; two failed attempts are preserved without manifests. No resumable campaign/checkpoint protocol is implemented |
| 6 | Live dashboard | Live multi-aircraft state and selectable sensor plots driven by actual telemetry | Not assessed |
| 7 | Camera system | Multiple recorded views align to simulation timestamps and can replay with telemetry | Partial: nine completed Gazebo runs retain camera video and frame-time CSVs; multi-view replay against telemetry is not implemented |
| 8 | Multi-fidelity simulation | Mathematical, Gazebo/ROS and visual layers share validated configurations/state definitions | Partial: one ROS 2 Jazzy/Gazebo Harmonic SITL stack completed repeated short simulated missions. Python/Gazebo parameters are not reconciled, and physical fidelity is unvalidated |
| 9 | Experiments | Registered hypotheses, controls, seeds, baselines, metrics, statistics and retained failures | Partial: five fixed-condition sensor-seed SITL replicates, a four-rotor controlled step, repeated SITL, 52 wind/timestep model runs and failed build/post-processing records are retained. Five seeds are descriptive only; the finest timestep is not physical truth |
| 10, 20 | Theorem verification | Exact statement/proof recovered; independent assumptions audit, numerical checks and counterexample search | Partial: Phase VIII/IX source archived and selected scripts rerun; equality, proof-condition and scope gaps remain open |
| 11 | Software architecture | Subsystem boundaries and clean reproducible builds documented for Python/C++/ROS/Gazebo components | Partial: explicit setuptools discovery builds the selected Python packages; C++/ROS/Gazebo builds remain separate workflows |
| 12 | Testing | Unit, integration, numerical, physics, data and reproducibility suites executed with logs | Partial: root, aeronet2 and aerospace selection: 238 passed, 1 skipped, 1 expected failure; ROS/Gazebo run manifests show zero process exits for nine runs. Physics calibration and physical validation remain outstanding |
| 13 | Figures | Figures generated from indexed raw experiment data with scripts and uncertainty | Partial: SITL analysis and five-seed figures are generated from retained telemetry by repository scripts; no uncertainty claim beyond descriptive five-run intervals |
| 14 | Portfolio/CAD/PCB | Native editable design files and dated provenance for each artifact; no invented fabrication claims | Partial: recovered OpenSCAD frame and KiCad schematic source with BOM/specification; schematic and part list conflict, no render/ERC/DRC or fabrication evidence |
| 15 | Resources | Headless campaigns, monitoring, checkpoint/recovery and storage controls benchmarked | Not assessed |
| 16 | Phases | Each phase exit evidence in `ROADMAP.md` linked to artifacts and logs | In progress |
| 17–18 | Deliverables/acceptance | Each aircraft, twin, dashboard, media, campaign, theorem, tests and reproduction workflow demonstrated | Not assessed |
| 19 | Execution integrity | Incremental implementations, tests, evidence and scoped commits without losing source work | In progress |
| 20 | Research scale | Actual simulated time, wall time, run counts, telemetry volume, failures and theorem-boundary evidence reported | Not assessed |
| 21–22 | Rendering and visual quality | All nine visual acceptance views rendered and inspected; measured/physical state bridge validated | Not assessed |
| 23 | Mission planning | Registered meaningful mission scenarios, capability-aware tasks and scientific evaluations executed | Not assessed |
| 24 | Research excellence | Literature positioning, independent scrutiny, baselines, replication and evidence-calibrated conclusions | Not assessed |

## Supplemental user requirements

| Requirement | Completion criterion | Status |
|---|---|---|
| Gazebo Harmonic + ROS 2 Jazzy | Versioned clean build, bridge/SITL integration run, message provenance | Partial: retained Jazzy build logs and nine completed Harmonic SITL manifests; current execution image lacks ROS/Gazebo for a clean rebuild |
| Atmosphere and 6-DoF | Time-varying thermodynamic/wind model and rigid-body verification | Partial: ISA/moist density; periodic weather variation; existing seeded wind coupled to quadrotor relative-air drag |
| Covariance-intersection estimator | Documented peer-fusion implementation, configuration selection, reproducible tests and stated consistency assumptions | Partial: CI random-walk estimator is wired into the runner and passes seeded, scalar and integration checks; delayed/frame-mismatched estimates and field validation remain outstanding |
| Hardware recovery | Source-linked CAD, schematic and BOM reviewed for completeness and design consistency | Partial: four Antigrav artifacts recovered and checksummed; specification conflicts and missing electrical/mechanical validation are recorded in `hardware/RECOVERED_DESIGN_AUDIT.md` |
| Long duration/recovery | Measured multi-hour aggregate simulated time; interrupted campaign resumes without duplicate/lost runs | Not assessed |
| Scientific datasets and figures | Structured raw data, checksums/manifests, synchronised media and figures reproducible from scripts | Not assessed |
