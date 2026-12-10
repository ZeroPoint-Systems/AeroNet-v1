# AeroNet

AeroNet investigates how sensing, communication and motion affect decentralised state estimation by cooperating UAVs. The repository contains research prototypes and recorded simulations; it is not a validated end-to-end aircraft system.

## Technical work

- `aeronet2/` implements linear Gaussian estimation, communication policies, covariance fusion and seeded simulation experiments.
- `aeronet_research/` and `aeronet_research_v1/` preserve earlier Python research simulators.
- `python/` contains the recovered assurance, control and information-analysis package; its Python distribution is installed separately from the root simulator.
- `core/` and `c_kernels/` contain the C++20 numerical core and C17 kernels.
- `aerospace/` contains rigid-body and multirotor models, actuator and sensor models, geometric control and an error-state MEKF.
- `robotics/` contains the ROS 2 flight-control package, Gazebo worlds and SITL runners.
- `simulation/`, `experiments/` and `analysis/` contain the original simulation, experiment and analysis code.
- `research/` and `theory/` hold research records, mathematical arguments and verification scripts. Proofs and numerical checks are labelled by their actual evidence.
- `hardware/` contains preliminary frame, PCB and BOM records. These designs are not fabricated or bench tested.
- `outputs/` holds retained simulation runs, telemetry, logs, figures, recordings and analysis, with run manifests and checksums where available.

`outputs/CATALOG.md` lists the retained campaigns and defines the run layout.

Recorded results include Python simulation campaigns, Gazebo SITL motor-response and RMIT campus runs. These are software and simulation evidence; this repository contains no physical flight validation. Known limitations and completed checks are recorded in `docs/execution/` and in the relevant subsystem reports.

## Build and verify

Use Python 3.10 or newer for the Python packages. From the repository root:

```sh
python -m pip install -e '.[dev]'
python -m pip install -e './aeronet2[dev]'
PYTHONPATH=aeronet2/src:. python -m pytest -q tests aeronet2/tests aerospace/tests
```

For the discrete-time symbolic and numerical check, install NumPy and SymPy, then run:

```sh
python scripts/verify_discrete_time_theorem.py --output /tmp/aeronet-discrete-time-check
```

Install the recovered package with `python -m pip install -e ./python`. Run its tests from the repository root with `PYTHONPATH=python python -m pytest tests/test_aeronet_suite.py tests/test_verify_core.py`. The complete repository Python suite is `PYTHONPATH=python:aeronet2/src:. python -m pytest tests aeronet2/tests aerospace/tests`. Build the standalone native checks with C17 and C++20 compilers; the full CMake build also requires CMake 3.20 and Eigen 3.4.

ROS 2 and Gazebo have separate dependencies. See `robotics/` before building or running those components. The archived SITL outputs can be analysed with their included scripts without rerunning Gazebo.

## Where new work goes

- Source code and tests stay with their package (`aeronet2/`, `aerospace/`, `robotics/`, or `simulation/`).
- Research notes and mathematical results go in `research/` or `theory/`.
- Experiment configurations and runners go in `experiments/` or the relevant package.
- Each new run goes under `outputs/<campaign>/<run-id>/`, with its configuration and manifest beside it. Keep unmodified inputs in `data/`, derived tables in `analysis/`, figures and screenshots in `figures/`, video in `video/`, and captured process output in `logs/`.
- Keep failures and separate runs. Do not edit raw evidence in place; record processing in a script and write derived files separately.

Consult `CONTRIBUTING.md` and the subsystem documentation before changing experiment protocols or interpreting a result.
