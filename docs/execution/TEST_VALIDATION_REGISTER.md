# Test and validation register

| ID | Component | Method / acceptance criterion | Evidence | Status |
|---|---|---|---|---|
| TV-001 | Shared telemetry schema | Reject invalid timestamps/non-finite channels; retain per-channel units/frame and separate measurement, estimate, truth; JSONL/CSV retain fields | `aeronet2/tests/test_telemetry_schema.py`; `PYTHONPATH=aeronet2/src pytest -q aeronet2/tests` → 51 passed, 1 skipped | Passed, software tests only |
| TV-002 | Antigrav telemetry implementation | Same validation criteria for shared schema implementation | `tests/test_telemetry_schema.py`; `PYTHONPATH=python pytest -q tests/test_telemetry_schema.py` → 6 passed | Passed, software test only |
| TV-003 | ROS 2 Jazzy controller package | Clean isolated colcon build and install; executable indexed by ROS | `/tmp/aeronet_ros_log`; package `aeronet_flight_control`; clean build succeeded and executable discovered | Build verified; no SITL flight executed |
| TV-004 | Gazebo Harmonic world syntax | Gazebo Sim 8 parses the two existing arena SDF files | `gz sdf -k robotics/gazebo/worlds/aeronet_flight_arena.sdf`; same for `aeronet_multi_uav_arena.sdf` → both `Valid.` | Syntax only; no physics run |
| TV-005 | AN-T1 boundary case | Exact independent calculation at `r=2,k=0,omega_c=1,K=[1,2]`; check equality and just-above threshold | `python3 scripts/verify_phase8_boundary_r2.py` → eigenvalues `{0,-2}` at equality and one positive root at `epsilon=1.01` | Exact rational algebra verified for this case; theorem-wide proof audit remains open |
| TV-006 | Antigrav Python and aerospace suite | Compare ISA sea-level values, altitude/humidity density trends, periodic weather variation, seeded gust repeatability, and air-relative drag | `PYTHONPATH=. pytest -q` → 63 passed in 9.87 s | Formula/software checks; no measured weather or flight validation |
| TV-007 | Primary atmosphere and aeronet2 suite | Same ISA, humidity, weather-time, altitude and input validation | `PYTHONPATH=aeronet2/src pytest -q tests/test_environment_atmosphere.py aeronet2/tests` → 54 passed, 1 skipped in 10.86 s | Passed; one existing skip, no physical validation |
| TV-008 | Gazebo Harmonic startup | Headless flight-arena startup; revised motor plugins load without deprecated motor-number/type warnings | `timeout --signal=INT 12s gz sim -s -r -v 2 robotics/gazebo/worlds/aeronet_flight_arena.sdf` | Startup succeeded; Ogre2 mask warning remains; simulated time not measured |

Passing software tests do not establish physical-model validity or theorem correctness.
