# Phase IX Coordinate Invariance Analysis (`coordinate_invariance_analysis.md`)

## 1. Transformation Behaviour of the Canonical Theorem
Under a state coordinate change $z = T x$ ($T \in \mathrm{GL}_r(\mathbb{R})$):
1. **Spectral Abscissa $\alpha(A - B K)$:** Completely invariant under all $T \in \mathrm{GL}_r(\mathbb{R})$.
2. **Row-Wise Perturbation Structure $e_k e_j^T$:** Transforms to $(T e_k)(e_j^T T^{-1})$, which is **not** coordinate-invariant:
   - **Diagonal $T$:** Asymptotic $\omega_c^{-(r-2-k)}$ exponent is preserved, though finite-bandwidth crossover shifts when unit ratios $d_k/d_j$ are extreme (`phase7_audit_and_extensions.py`).
   - **Lower-triangular $T$ (filtration-preserving):** Exponent $k-(r-2)$ is preserved.
   - **Dense $T \in \mathrm{GL}_r(\mathbb{R})$:** Every row with $(T^{-1})_{0,k} \neq 0$ inherits the worst-case $\omega_c^{-(r-2)}$ exponent.

## 2. Coordinate-Invariant General Formulation
Consider general $(A_0, B_0) \in \mathbb{R}^{n \times n} \times \mathbb{R}^{n \times m}$ with noise covariance $\Sigma_w \succ 0$ and state covariance $\Sigma_x = \frac{1}{T}\int_0^T \mathbb{E}[x_t x_t^T]\,dt$. Under $z = T x$:
- $A_0 \mapsto T A_0 T^{-1}$, $\Delta A \mapsto T \Delta A T^{-1}$, $\Sigma_x \mapsto T \Sigma_x T^T$, $\Sigma_w \mapsto T \Sigma_w T^T$.
- Therefore, the Girsanov KL divergence per unit time:
  $$\frac{1}{2} \operatorname{tr}\!\big(\Sigma_w^{-1} \Delta A \, \Sigma_x \, \Delta A^T\big)$$
  is **strictly invariant** under every $T \in \mathrm{GL}_n(\mathbb{R})$ (verified to relative difference `1.86e-15` in `computational_verification.py`).
- Likewise, the non-co-stabilisable perturbation set $\mathcal{D}_{\omega_c}(A_0, B_0)$ (defined purely via closed-loop eigenvalues $\alpha \le -\omega_c$) is **strictly invariant** under $T \in \mathrm{GL}_n(\mathbb{R})$.
- Consequently, the general minimax lower bound
  $$T_{\min}(\mathcal{S}) \ge \frac{2\log(1/(4\delta))}{\inf_{\Delta A \in \mathcal{D}_{\omega_c} \cap \mathcal{S}} \operatorname{tr}\!\big(\Sigma_w^{-1} \Delta A \, \Sigma_x \, \Delta A^T\big)}$$
  is **100% coordinate-invariant**, and the canonical integrator-chain theorem is its exact evaluation in physical derivative coordinates.
