# Phase VIII Physical Validation Plan (`physical_validation_plan.md`)

## 1. Physical System & Modeling Distinction
- **Target Platforms:** (a) Small multirotor aerial vehicle (e.g., NeuroBEM-class quadrotor, $r=4$ lateral chain $[x, v_x, -g\phi, -g\omega_y]$), and (b) 2-mode aeroelastic flexible wing (rigid plunge/pitch coupled to lightly damped bending mode).
- **Explicit Separation of Evidence:**
  - *Mathematical Prediction:* Theorem 1 (Vieta–Routh + Girsanov/Le Cam) predicts $T v_{r-1}^2 \propto \omega_c^{2(r-2-k)}$ for certifying bandwidth $\omega_c$.
  - *Simulation Evidence:* Verified in `computational_verification.py` (slopes `4.003` for $k=0$ and `2.002` for $k=1$).
  - *Real Telemetry Observations:* NeuroBEM `slow_wobbly` vs `lemniscate` shows 5-decade FIM conditioning (`9.53e4` vs `5.77e2`) and `44x` angular-rate variance reduction.
  - *Physical Hardware Validation:* Not yet performed; simulations do not constitute hardware safety guarantees.

## 2. Bounded Safe Physical Experiment Protocol (For Future Authorized Testing)
- **Sensors:** Motion-capture position/attitude (400 Hz) + onboard IMU gyro/accelerometer + motor RPM telemetry.
- **Protocol:** Collect two equal-duration, bounded-envelope flight datasets on a tethered or netted indoor rig: (1) smooth low-frequency hover/circle ($\omega_0 \approx 0.5\text{ rad/s}$) and (2) multi-sine angular-rate excitation within safe attitude limits ($|\phi| \le 15^\circ$).
- **Safe Verification Metric:** Instead of deliberately destabilizing aircraft, evaluate *offline* the identified models' predicted closed-loop stability margins and bandwidth saturation (via frequency-domain loop-shaping / $b_{P, \hat{C}}$) across increasing target $\omega_c$, comparing black-box vs. kinematics-preserving identification.
