# AeroNet

AeroNet studies information limits in decentralised state estimation for cooperating UAVs. The repository contains the original research simulator and experiment pipeline, a separate `aeronet2` estimator prototype, mathematical verification scripts, and research records. These components have different scopes; the repository does not yet provide one validated, end-to-end aircraft research platform.

## Current evidence

The `aeronet2` Python package contains linear Gaussian process and observation models, decentralised estimation policies, communication models, covariance fusion, and a communication-decision prototype. Its reports and retained experiment outputs are under [`aeronet2/docs`](aeronet2/docs) and [`aeronet2/results`](aeronet2/results). The outputs are software-simulation evidence for their recorded configurations, not flight measurements.

The original simulation runner now supports a random-walk Kalman estimator with covariance-intersection peer fusion. The fused weight is selected by a deterministic finite grid; the method assumes consistent input covariances, a shared state frame and synchronous state estimates. See [`simulation/estimation/README.md`](simulation/estimation/README.md) and [`theory/estimator_model.md`](theory/estimator_model.md). These limits do not establish asynchronous or aircraft-state performance.

The recovered `aerospace` Python prototype contains rigid-body operations, four-rotor dynamics, synthetic sensors, and an error-state MEKF. Its selected unit suite passes; a motor-response script compares two software implementations of the same first-order filter equation. No Gazebo process ran for that comparison. The model parameters are simulator-authored and unmeasured. See [`aerospace/README.md`](aerospace/README.md).

Four Antigrav hardware records have been recovered: an OpenSCAD frame, a preliminary PCB schematic and architecture note, and a proposed BOM. The PCB records conflict and the schematic is incomplete. They are unfabricated and were not parsed by OpenSCAD or KiCad; see [`hardware/RECOVERED_DESIGN_AUDIT.md`](hardware/RECOVERED_DESIGN_AUDIT.md).

The recovered [`robotics`](robotics) tree contains a ROS 2 Jazzy flight-control package, Gazebo models and a recorded RMIT campus SITL campaign. Five fixed-condition sensor-seed replicates completed about 14.5 simulated seconds each, passed their recorded profile criteria and produced telemetry, camera recordings and analysis figures. Two incomplete attempts are retained separately. These are results for the recorded simulation configuration; the initial velocity transient remains unexplained, the campus scene uses assumed building heights, and there is no physical validation. The package and evidence are described in [`robotics/README.md`](robotics/README.md) and [`outputs/rmit_bundoora_twin/PROVENANCE.md`](outputs/rmit_bundoora_twin/PROVENANCE.md). The currently available execution image lacks ROS/Gazebo, so the portable mesh-resource adjustment has not yet been simulator-tested.

The theorem verification work records a Phase VIII equality counterexample, an audit of a Phase IX proof step, and finite checks for a forward-Euler integrator-chain result. Historical Phase VIII/IX source files have been recovered with checksums in [`research/source_archive`](research/source_archive/README.md). A selected rerun of their numerical scripts is retained under [`outputs/theorem_verification/archive_rerun_20261210`](outputs/theorem_verification/archive_rerun_20261210/README.md). These checks do not establish the broader information-bound claims or a correspondence to nonlinear quadrotor dynamics. See [`docs/execution/THEOREM_SOURCE_MAP.md`](docs/execution/THEOREM_SOURCE_MAP.md) for the current audit.

The complete Python selection after the covariance-intersection integration produced 238 passed, 1 skipped and 1 expected failure. The runner no longer writes a second repository-level manifest when tests use a custom output directory; KD-018 records the earlier side effect and its fix. The discrete-time verifier checks 108 parameter cases by exact symbolic identities and finite numerical eigenvalue calculations. These results are software checks, not physical validation. Execution records, known defects and outstanding work are indexed in [`docs/execution`](docs/execution).

The recovered motor-response record contains Gazebo controlled-step and closed-loop telemetry compared with the Python actuator model. Sample-alignment residuals remain; fitted 2–3 ms offsets are same-run diagnostics, not independent latency estimates. A separate 52-run Python campaign covers 13 uniform-wind conditions and four integration steps (156 s aggregate simulation). Its convergence is relative to the finest numerical step, not physical truth. Reports and data are under [`outputs/gazebo_motor_response`](outputs/gazebo_motor_response) and [`outputs/quadrotor_physics_campaign`](outputs/quadrotor_physics_campaign).

## Repository guide

- [`research`](research) — research questions, hypotheses, theorem reviews and literature material.
- [`aeronet2`](aeronet2) — a separately packaged decentralised-estimation prototype and its experiments.
- [`aerospace`](aerospace) — four-rotor dynamics, sensors, estimation and numerical model checks.
- [`hardware`](hardware) — recovered preliminary CAD, PCB, BOM and hardware provenance.
- [`robotics`](robotics) — ROS 2 flight stack, Gazebo models, SITL tools and retained campus simulation evidence.
- [`outputs`](outputs) — source-linked simulation telemetry, campaign results, figures, failure records and integrity manifests.
- [`simulation`](simulation) — simulation models and environment components.
- [`experiments`](experiments) and [`analysis`](analysis) — experiment configurations, runners and analysis tools.
- [`algorithms`](algorithms) — controller and estimator implementations.
- [`theory`](theory) — mathematical source material.
- [`docs/execution`](docs/execution) — progress, validation, defect, experiment and requirement records.
- [`tests`](tests) — Python test suite.

ROS 2, Gazebo, hardware and other development material may have separate dependencies and validation status. Consult the subsystem documentation and execution registers before interpreting a build or result as integrated system evidence.

## Install and run the Python checks

Use Python 3.10 or newer. From the repository root:

```sh
python -m pip install -e '.[dev]'
python -m pip install -e './aeronet2[dev]'
PYTHONPATH=aeronet2/src:. python -m pytest -q tests aeronet2/tests aerospace/tests
```

The root wheel explicitly includes the repository Python packages selected in `pyproject.toml`; `aeronet2` has separate dependency metadata. The `aeronet2` package uses NumPy and SciPy; its optional development dependencies include pytest and Matplotlib.

Run the exact Phase VIII and Phase IX example checks with:

```sh
python scripts/verify_phase8_boundary_r2.py
python scripts/verify_phase9_equality_r4_k1.py
```

The discrete-time verifier requires NumPy and SymPy and writes its evidence to an explicit output directory:

```sh
python scripts/verify_discrete_time_theorem.py --output /tmp/aeronet-discrete-time-check
```

Each script's scope and evidence level are described alongside its output. Preserve failed runs and report simulated duration separately from wall time.

## Limitations

The available results do not establish physical aircraft performance, calibrated sensor or propulsion models, site-wide environmental fidelity, or general theorem validity. ROS/Gazebo source and run records must be checked against the current validation register; the presence of a model, package or output file alone is not evidence that an integrated experiment passed. No physical flight validation is recorded in this repository milestone.
