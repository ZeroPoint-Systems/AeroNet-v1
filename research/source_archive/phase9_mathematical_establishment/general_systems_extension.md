# Phase IX General Systems Extension (`general_systems_extension.md`)

This document specifies when the Phase VIII mechanism extends beyond canonical integrator chains and where it fails.

## 1. General Linear Controllable Pairs $(A, B)$
By Brunovsky's canonical form, any controllable single-input pair $(A, B) \in \mathbb{R}^{n \times n} \times \mathbb{R}^{n \times 1}$ is feedback-equivalent (via $z = T x$ and $u = v - F x$) to an integrator chain of length $n$. However:
- **Crucial Caveat:** Because the feedback transformation $u = v - F x$ shifts the bottom row and $T$ mixes coordinates unless $(A, B)$ is already in upper-triangular/strict-feedback form, a physical perturbation $\Delta A_{\mathrm{phys}}$ transforms to $T \Delta A_{\mathrm{phys}} T^{-1}$, which is generally dense.
- **Valid Generalisation:** The coordinate-invariant lower bound $T_{\min}(\mathcal{S}) = \frac{2\log(1/(4\delta))}{\inf_{\Delta A \in \mathcal{D}_{\omega_c}} \operatorname{tr}(\Sigma_w^{-1} \Delta A \Sigma_x \Delta A^T)}$ holds for **every** controllable MIMO pair $(A, B)$ without canonical form assumptions.

## 2. Mechanical and Aerospace Systems
1. **Multirotor Translational-Rotational Chain ($r=4$):** Lateral dynamics $[x, v_x, -g\phi, -g\omega_y]$ form a scaled $r=4$ chain. Gravitational acceleration $g = 9.81\text{ m/s}^2$ scales the Row-1 threshold by $g$, explaining why NeuroBEM-style aerodynamic residual models ($k=1$) remain stable up to $\omega_{\mathrm{pos}} = 22\text{ rad/s}$ (`se3_quadrotor_sim.py`), whereas black-box models ($k=0$) suffer $\omega_c^4$ sample-complexity scaling.
2. **Aeroelastic Flexible-Wing System (2-Mode):** Rigid plunge/pitch coupled to a lightly damped bending mode ($\omega_f = 8\text{ rad/s}, \zeta = 0.02$). As demonstrated in `phase7_audit_and_extensions.py`, increasing rigid-body bandwidth $\omega_c$ from $2$ to $8\text{ rad/s}$ collapses the rigid-lift stability radius from $2.582$ to $0.736$, mirroring the mismatched sensitivity mechanism.
3. **Rotary Inverted Pendulum / Underactuated Manipulators ($r=4$):** Cart-pole / inverted pendulum has an unstable open-loop mode at $+a$ and $r=4$ from motor torque to cart position; upper-triangular friction/coupling uncertainty obeys the identical $\omega_c^{-(r-2-k)}$ scaling.
4. **Non-Minimum-Phase Systems (RHP Zeros):** When a system has an RHP zero at $z_0 > 0$, achievable closed-loop bandwidth $\omega_c$ is already fundamentally bounded by $z_0$ (Freudenberg and Looze, 1985), so the $\omega_c \to \infty$ asymptotic regime is unattainable for output tracking.
5. **Nonlinear Control-Affine Systems:** Local linearisation along a trajectory yields time-varying $(A(t), B(t))$ where the linear theorem applies locally; global nonlinear feedback linearisation is outside the LTI Vieta-Routh proof.
