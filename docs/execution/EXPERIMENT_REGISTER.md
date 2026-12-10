# Experiment register

No new flight or physics experiment is claimed by this register. Existing
datasets and result files remain in their original locations pending provenance
review. Register campaigns here before execution; attach configuration, seed,
software revision, hypothesis, controls, outputs, simulated duration, wall time,
success/failure counts and analysis.

| ID | Question / hypothesis | Configuration and seed | Baseline / metrics | Outputs and duration | Status |
|---|---|---|---|---|---|
| EXP-000 | Telemetry software contract only: verify validation and serialisation behaviour | Unit fixtures; no physical simulation | Invalid input rejection; layer/frame/unit preservation; stream ordering | `tests/test_telemetry_schema.py`; 6 tests, no simulated time | Complete, software-only |
| EXP-MATH-001 | Does the Phase VIII equality-inclusive strict-instability claim hold for the stated canonical pair? | Exact rational `r=2,k=0,omega_c=1,K=[1,2]`, epsilon at and above threshold | Baseline `(s+1)^2`; perturbed characteristic polynomial and root signs | `scripts/verify_phase8_boundary_r2.py`; no simulated time or telemetry | Counterexample at equality established; limited to one case |
| EXP-MATH-002 | Does the Phase IX neighbouring-coefficient assertion hold at equality for its own `r=4,k=1` case? | Exact rational repeated poles `-1`, epsilon `4` | Characteristic coefficients and polynomial signs at `s=0.3,0.4` | `scripts/verify_phase9_equality_r4_k1.py`; no simulated time or telemetry | Assertion disproved for this case; overall theorem conclusion unresolved |

| EXP-AERO-MOTOR-001 | Does the Python actuator update match a transcription of Gazebo Sim 8's first-order motor filter? This is a software-equation check, not a registered aircraft experiment. | Four-motor command sequence 500, 900, 300, 0 rad/s; time steps 1, 2.5 and 5 ms; no random seed | Python motor-speed update versus independent exponential filter transcription; maximum absolute difference | `outputs/motor_characterisation/20261210T075006080897Z/`; 0.55 s calculated per step size; 1.313 s wall time | Numerically verified for this implementation and configuration; no Gazebo process or aircraft data |
