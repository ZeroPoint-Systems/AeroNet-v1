# Motor-response analysis rerun

**Evidence level:** simulated<br>
**Source data:** `controlled_step/` and `closed_loop_sitl/`

The recovered analysis script was run from the repository against the
preserved command, joint-state and closed-loop telemetry. The controlled step
contains 541 aligned samples per rotor. Zero-offset Python-model/joint RMSE is
7.92, 8.22, 8.62 and 13.42 rad/s for rotors 0–3. Fitting a 2–3 ms time offset
on the same run reduces those residuals to 6.08, 4.94, 5.58 and 8.64 rad/s.
This fit is a diagnostic alignment, not an independent latency measurement.

The closed-loop recording contains 6,802 raw joint rows; the comparison has
6,800 samples per rotor after time alignment. Model/joint RMSE is 4.69–4.74
rad/s. The analysis corrects the Gazebo rotor slowdown factor of 10 before
comparison. The run does not measure physical motor response.

Reproduction command:

```sh
MPLCONFIGDIR=/tmp/aeronet-matplotlib PYTHONPATH=/tmp/aeronet-motor-validation-deps:. \
  python3 robotics/gazebo/analyse_motor_response.py \
  --step-run outputs/gazebo_motor_response/20261209T092500Z/controlled_step \
  --sitl-run outputs/gazebo_motor_response/20261209T092500Z/closed_loop_sitl \
  --source-root . \
  --output outputs/gazebo_motor_response/20261209T092500Z/analysis_reverified_20261210
```

ASJ
