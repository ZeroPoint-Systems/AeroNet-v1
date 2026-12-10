# Phase VIII Independent Red-Team Review (`red_team_review.md`)

1. **Objection 1 (Is this just Tsiamis & Matni 2022?):**
   - *Red-Team Challenge:* Tsiamis & Matni (COLT 2022) already proved exponential lower bounds in controllability index $\kappa$.
   - *Resolution:* Tsiamis & Matni require $\mu < 1$ weak coupling and prove hardness of *mere stabilization* ($\rho < 1$) via open-loop SNR decay. Our theorem holds for **unit-coupled** ($A_{0, i, i+1}=1$) integrator chains and proves a **bandwidth-certification** barrier $\omega_c^{2(r-2-k)}$ over all static state-feedback gains $K \in \mathbb{R}^{1 \times r}$.
2. **Objection 2 (What about dynamic or nonlinear controllers?):**
   - *Red-Team Challenge:* Our Vieta–Routh proof restricts $K \in \mathbb{R}^{1 \times r}$ to static linear state feedback.
   - *Resolution:* Valid restriction—explicitly stated in `main_theorem.md` and `sharpness_and_counterexamples.md` (dynamic compensators of fixed order $m$ replace $\binom{r}{r-2-k}$ by $\binom{r+m}{r-2-k}$; nonlinear time-varying controllers are outside scope).
3. **Objection 3 (Continuous-time vs. discrete-time noise scaling):**
   - *Red-Team Challenge:* Discretizing continuous-time SDEs can hide $\Delta t$ factors in $D_{\mathrm{KL}}$.
   - *Resolution:* Proof uses exact continuous-time Girsanov's theorem ($D_{\mathrm{KL}} = \frac{\varepsilon^2}{2\sigma_w^2}\int_0^T \mathbb{E}[x_{r-1}^2]\,dt$), which is $\Delta t$-independent and dimensionally consistent.
4. **Objection 4 (Physical quadrotor $g = 9.81$ factor):**
   - *Red-Team Challenge:* In physical quadrotor coordinates $[x, v_x, \phi, \omega_y]$, $A_{0,1,2} = -g$, scaling $r_{\mathbb{R}}^{(1)}$ by $g$.
   - *Resolution:* Explicitly accounted for: $g = 9.81$ scales the constant in front of $\omega_c^{-1}$ for $k=1$ (explaining why NeuroBEM-style residual models survive up to $\omega_{\mathrm{pos}} = 22\text{ rad/s}$), while $k=0$ (black-box kinematics) still scales as $\omega_c^{-2}$.
5. **Objection 5 (Candidate A $\nu$-gap flaw):**
   - *Red-Team Challenge:* Early Phase VIII probe showed $\delta_\nu$ alone cannot forbid co-stabilization when $b_{\mathrm{opt}}$ is small.
   - *Resolution:* Naive $\delta_\nu$-only formulation was **abandoned** and documented in `prior_art_review.md` and `sharpness_and_counterexamples.md`; replaced by the airtight Vieta–Routh + Girsanov/Le Cam theorem.
