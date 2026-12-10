# Phase VIII Part VIII — Prior-Art Review (`prior_art_review.md`)

## 1. Finite-Sample Stabilization & Regret Lower Bounds
1. **Tsiamis, Ziemann, Morari, Matni, & Pappas (2022)**, *"Learning to Control Linear Systems can be Hard"*, COLT 2022, PMLR 178:3820–3857 (`arXiv:2205.14035`).
   - *Setting:* Discrete-time LTI $(A, B, H)$ with controllability index $\kappa$ and input energy $\mathbb{E}\|u_t\|_2^2 \le \sigma_u^2$.
   - *Theorem:* Stabilization ($\rho(A+B\hat{K}_N) < 1$) requires $N \sigma_u^2 \ge \frac{1}{2}\mu^{-2(\kappa-1)} \left(\frac{1-\mu}{\mu}\right)^2 \log\frac{1}{3\delta}$, proved via Jury's criterion on a specific coupled pair $(S_1, S_2)$ where noise enters only state 1.
   - *Difference from Our Work:* Tsiamis et al. require $\rho(A) = 1$ with weak coupling $\mu < 1$ and prove hardness of *mere stabilization* ($\rho < 1$) via open-loop SNR decay. Our **Information–Bandwidth–Safety Minimax Theorem** applies to **already-controllable, unit-coupled integrator chains** ($A_0, B_0$) and proves that certifying **closed-loop bandwidth $\omega_c$** incurs a $\omega_c^{2(r-2-k)}$ sample-complexity lower bound over *all* static state-feedback gains $K \in \mathbb{R}^{1 \times r}$, governed by the state-excitation energy $\int_0^T \mathbb{E}[x_{r-1}^2]\,dt$.

2. **Zeng, Liu, Du, Ozay, & Sznaier (2023)**, *"On the Hardness of Learning to Stabilize Linear Systems"*, 62nd IEEE CDC (`arXiv:2311.11151`).
   - *Setting:* Unstable mode $r > 1$ at $(1,1)$ with $B_1, B_2$ differing in entry $1$ by $m = 2(\frac{2v}{r-1})^n$.
   - *Difference:* Establishes exponential-in-$n$ stabilization hardness for unstable systems with unknown $B$, whereas our theorem characterizes the polynomial/exponential **bandwidth-certification** barrier $\omega_c^{2(r-2-k)}$ for mismatched state-dynamics perturbations with known $B_0$.

3. **Wagenmaker & Jamieson (2020)**, *"Active Learning for Identification of Linear Dynamical Systems"*, COLT 2020 (`arXiv:2002.00495`); **Wagenmaker, Simchowitz, & Jamieson (2021)**, *"Task-Optimal Exploration in Linear Dynamical Systems"*, ICML 2021 (`arXiv:2102.05214`).
   - *Setting:* Optimal input design for $\|\hat{A}-A_*\|_2 \le \epsilon$ or LQR regret under stable/pre-stabilized dynamics.
   - *Difference:* Assumes stable exploration and treats LQR/norm error rather than controller-agnostic bandwidth-certification impossibility via Vieta–Routh bounds.

4. **Ziemann & Sandberg (2024)**, *"Regret Lower Bounds for Learning Linear Quadratic Gaussian Systems"*, IEEE TAC (`arXiv:2201.01680`).
   - *Setting:* Uses Van Trees' inequality and Fisher information to prove $\Omega(\sqrt{T})$ LQG regret lower bounds.
   - *Difference:* Addresses asymptotic regret rather than finite-horizon closed-loop stability certification at bandwidth $\omega_c$.

5. **Dean et al. (2020)**, **Mania et al. (2019)**, **Simchowitz & Foster (2020)**, **Tsiamis et al. (2023)**, **Boffi & Slotine (2021, 2022)**:
   - *Setting:* Finite-sample LQR/SLS bounds using isotropic $\|\Delta A\|_2 \le \varepsilon$ or matched adaptive uncertainty.
   - *Difference:* None derive row-anisotropic $\omega_c^{2(r-2-k)}$ minimax sample-complexity lower bounds.

## 2. Information Geometry vs. Vinnicombe $\nu$-Gap
- **Guerrero, Sandberg, & Rojas (2026)** (`arXiv:2603.17545`) and **Renganathan (2025)** (`arXiv:2507.10010`) study data-driven estimation and probabilistic robustness in the $\nu$-gap/gap metric, respectively, with **no** Fisher-Rao / KL / Le Cam lower bounds.
- Our earlier Phase VIII probe (`check_co_stabilizability.py`) also proved why a naive $\delta_\nu$-only impossibility bound fails for small $\delta_\nu$ (e.g., $\pm 0.01/(s+1)$ vs $\pm 0.01/(s-1)$ both have $\delta_\nu = 0.02$), motivating our exact **Vieta–Routh + Girsanov/Le Cam** formulation.
