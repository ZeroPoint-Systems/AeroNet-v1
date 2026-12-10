# Phase IX Complete Theorem Collection (`complete_theorem_collection.md`)

1. **Theorem 1 (Deterministic Controller-Agnostic Bandwidth-Fragility Theorem):**
   For any $r \ge 2$, $0 \le k < j \le r-1$, and any static gain $K \in \mathbb{R}^{1 \times r}$ with $\alpha(A_0 - B_0 K) \le -\omega_c$, the perturbed system $A_0 - \varepsilon e_k e_j^T - B_0 K$ is unstable (or loses strict stability for $j = k+1$) whenever $\varepsilon \ge \binom{r}{j-1-k}\omega_c^{-(j-1-k)}$. For $j \le k$, the critical threshold grows as $\Omega(\omega_c^{k-j+1})$.

2. **Theorem 2 (Information–Bandwidth–Safety Minimax Lower Bound):**
   For any adapted policy $\pi \in \Pi_T(v_{r-1})$ under $dx_t = (Ax_t + B_0 u_t)\,dt + \sigma_w\,dW_t$, any ($\omega_c, \delta$)-PAC static state-feedback algorithm over $\mathcal{P}_{r,k}(\varepsilon_{r,k}(\omega_c))$ requires:
   $$T \cdot v_{r-1}^2 \ge \frac{2\sigma_w^2 \log(1/(4\delta))}{\binom{r}{r-2-k}^2} \, \omega_c^{\,2(r-2-k)}.$$

3. **Theorem 3 (Matching Distinct-Pole Upper Bound):**
   Regularised continuous-time OLS identification of $A(\theta) = A_0 - \theta e_k e_{r-1}^T$ under ergodic/periodic excitation $\int_0^T x_{r-1}^2\,dt \ge \frac{1}{2}T v_{r-1}^2$, paired with distinct-pole placement $\{-\omega_c(1.5+0.5i)\}_{i=0}^{r-1}$, achieves ($\omega_c, \delta$)-PAC stabilisation in horizon $T v_{r-1}^2 = \widetilde{\mathcal{O}}(\sigma_w^2 \omega_c^{2(r-2-k)}\log(1/\delta))$.

4. **Theorem 4 (Coordinate-Invariant General Lower Bound & Structural Monotonicity):**
   For any controllable pair $(A_0, B_0) \in \mathbb{R}^{n\times n} \times \mathbb{R}^{n \times m}$, noise covariance $\Sigma_w \succ 0$, and nested model classes $\mathcal{S}_1 \subseteq \mathcal{S}_2$:
   $$T_{\min}(\mathcal{S}) \ge \frac{2\log(1/(4\delta))}{\inf_{\Delta_{AB} \in \mathcal{D}_{\omega_c}(\mathcal{S})} \operatorname{tr}(\Sigma_w^{-1}\Delta_{AB}\Sigma_{xu}\Delta_{AB}^T)}, \qquad T_{\min}(\mathcal{S}_1) \le T_{\min}(\mathcal{S}_2).$$
   For $r=4$ mechanical systems, enforcing exact kinematics ($\dot{p}=v$) reduces $T_{\min}$ from $\Theta(\omega_c^4)$ to $\Theta(\omega_c^2)$.
