# Flight trace tools

These C++20 command-line tools audit recorded flight data. They do not repair or stabilise the aircraft model.

Build from the repository root:

```sh
cmake -S 'research/flight stability' -B '/tmp/aeronet flight trace build'
cmake --build '/tmp/aeronet flight trace build' -j2
```

The trace audit accepts the fleet telemetry CSV, controller wrench CSV and an existing output directory. It writes first-divergence, per-sample timeline and wrench-validation records. A failed wrench check returns a non-zero status and retains its report.

The controller-cycle audit accepts a directory containing `uav_0.csv` through `uav_3.csv` and an output CSV path. It summarises callback intervals, simulation-time intervals, state age, allocator saturation and residuals. The controller must be launched with `AERONET_CONTROLLER_TELEMETRY_DIR` set to an existing, unique directory to record these CSV files. Rows are emitted only for cycles with valid, fresh enough odometry and IMU data; timeout cycles are not counted.

Example:

```sh
'/tmp/aeronet flight trace build/traceAudit' \
  'outputs/flight stability/runs/RUN/data/fleet_telemetry.csv' \
  'outputs/flight stability/runs/RUN/data/controller_wrench.csv' \
  'outputs/flight stability/runs/RUN/analysis'

'/tmp/aeronet flight trace build/controllerCycleAudit' \
  'outputs/flight stability/runs/RUN/data/controller cycles' \
  'outputs/flight stability/runs/RUN/analysis/controller cycle summary.csv'
```

Replace `RUN` with the recorded run identifier. Confirm source hashes and the run manifest before interpreting an audit.

**Record:** ASJ
