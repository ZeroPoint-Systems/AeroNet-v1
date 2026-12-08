# Experiment register

No new flight or physics experiment is claimed by this register. Existing
datasets and result files remain in their original locations pending provenance
review. Register campaigns here before execution; attach configuration, seed,
software revision, hypothesis, controls, outputs, simulated duration, wall time,
success/failure counts and analysis.

| ID | Question / hypothesis | Configuration and seed | Baseline / metrics | Outputs and duration | Status |
|---|---|---|---|---|---|
| EXP-000 | Telemetry software contract only: verify validation and serialisation behaviour | Unit fixtures; no physical simulation | Invalid input rejection; layer/frame/unit preservation; stream ordering | `tests/test_telemetry_schema.py`; 6 tests, no simulated time | Complete, software-only |
