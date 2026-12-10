# Phase VIII Part I — Independent Reconnaissance (`research_landscape.md`)

## 1. Software & Reproducibility Environment
- Python `3.14.2`, `numpy 2.4.1`, `scipy 1.17.0`, `sympy 1.14.0`, `torch 2.10.0+cpu`.
- Working directory: `C:\Users\Adil\Downloads\AeroNet Antigrav\research\`
- Phase VIII isolated output directory: `C:\Users\Adil\Downloads\AeroNet Antigrav\research\phase8_fundamental_limits\`

## 2. Classification of Existing Phase VI & Phase VII Findings

### 2.1 Mathematically Established
1. **Row-Wise Bandwidth Inversion for Ray-Scaled Integrator Chains:** For $\dot{x} = A_0 x + B_0 u$ with $u = -K(\omega_c)x$ placing poles at $\{-\omega_c \lambda_j\}_{j=1}^r$ ($\operatorname{Re}\lambda_j > 0$), $r_{\mathbb{C}}^{(k)}(A_{\mathrm{cl}}(\omega_c)) = \Theta(\omega_c^{k-(r-2)})$ for $k \in \{0,\dots,r-1\}$, with $\lim_{\omega_c\to\infty} r_{\mathbb{C}}^{(r-2)} \in (0,1]$ and worst-case direction converging to $e_{r-1}$.
2. **Coordinate & Reparameterization Invariance of $\mathcal{V}_{\mathrm{modal}}$:** $\lambda_{\max}(F_{\mathrm{OL}}^{-1} G_{\mathrm{modal}})$ is invariant under all $T \in \mathrm{GL}_n(\mathbb{R})$ and $P \in \mathrm{GL}_p(\mathbb{R})$ (assuming simple closed-loop eigenvalues).
3. **Resolvent-Norm Stability Inequality:** $\delta\theta^T F_{\mathrm{OL}} \delta\theta < \mathcal{V}_{H_\infty}^{-1}$ is sufficient for closed-loop stability, and exact ($\mathcal{V}_{H_\infty}^{-1/2} = r_{\mathbb{C}}^{(k)}$) for single-row perturbations.

### 2.2 Supported Only by Numerical Evidence
1. **Closed-loop collinearity failure rates (`13/20` unstable seeds)** under smooth training + pole placement at $\omega_c = 12\text{ rad/s}$, and LQR bandwidth saturation (`-3.511` vs `-10.258`).
2. **Identical `0.50%` OL-RMSE separation** (`-7.788` vs `+1056.414`).
3. **NeuroBEM empirical FIM conditioning** (`9.53e4` on `slow_wobbly` vs `5.77e2` on `lemniscate`) and `0.407 m/s²/(rad/s)` discrepancy in $\partial a_{bx}/\partial \omega_y$.
4. **6-DOF $SE(3)$ stability boundary** up to $\omega_{\mathrm{pos}} = 22\text{ rad/s}$ under $\omega_{\mathrm{att}} = 4\omega_{\mathrm{pos}}$ and $g = 9.81\text{ m/s}^2$.

### 2.3 Dependent on Restrictive Assumptions
1. Theorem 1's row-wise scaling depends on **ray-scaled** pole families and **filtration-preserving** coordinates (dense derivative-mixing $T \in \mathrm{GL}_r(\mathbb{R})$ collapses all rows to $\omega_c^{-(r-2)}$).
2. $\mathcal{V}_{\mathrm{modal}}$ assumes **simple** eigenvalues and **local linearization** around a fixed operating point.
3. $\mathcal{V}_{H_\infty}$ uses the Euclidean/Frobenius norm on $(i\omega I - A_{\mathrm{cl}})^{-1}\Delta_i$, which is **not** $\mathrm{GL}_n(\mathbb{R})$-invariant unless tied to a physical metric.

### 2.4 Known Consequences of Existing Theory
- Theorem 1's $\Theta(\omega_c^{k-(r-2)})$ scaling is a direct corollary of Hinrichsen & Pritchard (1986a)'s complex stability radius $r_{\mathbb{C}}(A; D, E) = \|E(sI-A)^{-1}D\|_{H_\infty}^{-1}$ under the standard high-gain diagonal scaling $D(\omega_c) = \mathrm{diag}(1, \omega_c, \dots, \omega_c^{r-1})$.

### 2.5 Unexplored Mathematical Structures (Phase VIII Targets)
1. **Information-Theoretic Minimax Lower Bounds via Feedback Graph Geometry:** Connecting **KL divergence / Fisher-Rao geometry** of finite noisy observations directly to **Vinnicombe's $\nu$-gap metric $\delta_\nu(P_1, P_2)$** (or **graph-topology stability margin $b_{P,C}$**), yielding a controller-agnostic, coordinate-invariant **Information–Stability Impossibility Theorem** via Le Cam's two-point method.
2. **Sharp Information–Bandwidth–Safety Trade-offs:** Minimum excitation / KL divergence required to distinguish plants demanding incompatible high-bandwidth controllers.
3. **Non-Normal / Kreiss-Constant Lower Bounds under Finite Information:** Whether finite observations impose unavoidable lower bounds on worst-case transient amplification $\sup_{t\ge 0} \|e^{t A_{\mathrm{cl}}}\|$.
4. **Duality between Data Informativity (van Waarde et al. 2020) and Anisotropic Stability Radii.**
5. **Structural Knowledge vs. Information Complexity:** Quantifying the exact minimax reduction in sample complexity / Fisher information when physical kinematics are known vs. black-box identification.
