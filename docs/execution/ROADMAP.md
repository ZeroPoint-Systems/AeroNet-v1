# AeroNet implementation roadmap

This roadmap follows every phase in the master mandate. Work status is evidence
based; an existing source file alone does not count as implemented.

| Phase | Scope | Exit evidence | Status |
|---|---|---|---|
| 1 | Audit both trees, environment, mathematics, builds, tests, datasets | Inventory, dependency/build log, exact theorem source, defects | In progress; initial engineering and theorem reviews recorded |
| 2 | Common configuration, coordinates, experiment and numerical interface | Executed interface tests and reproducible sample run | Not started |
| 3 | Quad, hex, fixed-wing distinct dynamics | Per-platform equations, numerical tests, validation report | In progress: quadrotor only; hexacopter and fixed wing absent |
| 4 | Sensor models, layered telemetry, clocks and storage | Model tests, schema tests, stream-integrity report | In progress: schema and atmosphere foundations |
| 5 | Licensed RMIT Bundoora geospatial twin | Source/licence manifest, CRS tests, positioned assets | Not started |
| 6 | ROS 2 Jazzy / Gazebo Harmonic multi-agent integration | Clean build, SITL run, recorded topics and versions | In progress: clean build, SDF validation and brief headless start; no closed-loop run |
| 7 | Live dashboards, camera sync and playback | Captured run with clock-aligned media and telemetry | Not started |
| 8 | Campaign orchestration, checkpoint/recovery and statistics | Resumed campaign, manifest, raw records and analysis | In progress: capture runner safeguards; no campaign executed |
| 9 | Theorem proof audit, assumptions and counterexample search | Exact theorem citation, independent derivation/scripts/results | In progress: two exact boundary checks and source audit |
| 10 | Publication and portfolio artifacts | Reproducible figures, technical report, evidence provenance | Not started |

Order may change when dependencies or a falsifying result require it; changes
must be logged in `PROGRESS.md`.
