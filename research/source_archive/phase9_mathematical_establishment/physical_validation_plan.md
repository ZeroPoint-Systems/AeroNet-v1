# Phase IX Physical Validation Plan (`physical_validation_plan.md`)

## 1. Prioritised Physical Testbed: Instrumented Small Multirotor (or Rotary Inverted Pendulum)
- **Physical Model:** Lateral translational-rotational subsystem $[x, v_x, -g\phi, -g\omega_y]$ ($r=4$) of a small quadrotor (mass $m \approx 0.77\text{ kg}$, inertia $J_{yy} \approx 0.0021\text{ kg}\cdot\text{m}^2$) or a benchtop rotary inverted pendulum ($r=4$ from motor torque to arm angle/cart position).
- **Unknown Parameters:** Aerodynamic/viscous couplings $\theta = [\varepsilon_{0,3}, \varepsilon_{1,3}]^T$ (kinematic residual vs angular-rate drag coupling).
- **Known Structural Relationships:** Exact rigid-body kinematics $\dot{x} = v_x$, $\dot{\phi} = \omega_y$, and gravitational constant $g = 9.81\text{ m/s}^2$.
- **Sensors & Noise Model:** 400 Hz motion capture ($\sigma_x \approx 1\text{ mm}$) + onboard IMU gyro ($\sigma_\omega \approx 0.01\text{ rad/s}$).
- **Experimental Excitation:** Two equal-duration ($T = 20\text{ s}$), bounded-envelope trajectories under a safe baseline controller ($\omega_{\mathrm{base}} = 2\text{ rad/s}$, $|\phi| \le 15^\circ$): (a) smooth circle ($\omega_0 = 0.5\text{ rad/s}$) and (b) multi-sine angular-rate excitation ($\omega \in [0.5, 8]\text{ rad/s}$).
- **Identification & Pre-Registered Prediction:** Before collecting data, the theorem predicts that black-box OLS ($\dot{x}$ learned) requires $\Theta(\omega_c^4)$ excitation scaling vs $\Theta(\omega_c^2)$ for kinematics-preserving OLS ($\dot{x} = v_x$ enforced), manifesting as a measurable divergence in offline-evaluated closed-loop stability margins at $\omega_c \ge 8\text{ rad/s}$ without ever deploying destabilising gains on hardware.
- **Safety & Replication:** All flights remain within bounded indoor netting under supervised baseline control; stability margins are evaluated offline on independently held-out flight segments.
