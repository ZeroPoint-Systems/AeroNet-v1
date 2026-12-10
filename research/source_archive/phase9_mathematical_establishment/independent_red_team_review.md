# Phase IX Independent Red-Team Review (`independent_red_team_review.md`)

1. **Challenge 1 (Hidden Coordinate Dependence):**
   - *Attempt:* Does the canonical theorem conceal dependence on $(A_0, B_0)$ coordinates?
   - *Verdict:* Yes, row-wise sparsity $e_k e_{r-1}^T$ is coordinate-dependent. However, the general formulation $T_{\min}(\mathcal{S}) \ge 2\log(1/(4\delta)) / \inf_{\Delta A \in \mathcal{D}_{\omega_c} \cap \mathcal{S}} \operatorname{tr}(\Sigma_w^{-1} \Delta A \Sigma_x \Delta A^T)$ is strictly invariant under all $T \in \mathrm{GL}_n(\mathbb{R})$ (`coordinate_invariance_analysis.md`, verified to `1.86e-15`).
2. **Challenge 2 (Conservatism of Vieta-Routh Constants):**
   - *Attempt:* Is $\binom{r}{r-2-k}$ sharp?
   - *Verdict:* Exact for $k = r - 2$ (`ratio = 1.000`), conservative by an $O(1)$ factor for $k \le r-3$ (`ratio = 0.245` for $r=4, k=1$) due to higher-order Routh-Hurwitz minors. The $\omega_c^{-(r-2-k)}$ scaling exponent is sharp.
3. **Challenge 3 (Repeated-Pole Trap in Upper Bound):**
   - *Attempt:* Does certainty-equivalence synthesis with repeated poles $-1.5\omega_c$ fail to match the lower bound?
   - *Verdict:* **Confirmed** in our first `computational_verification.py` run! Using repeated poles incurs $\varepsilon^{1/r}$ Jordan-block sensitivity. Replacing with distinct poles $\{-\omega_c(1.5+0.5i)\}$ resolves this and recovers the exact matching $\omega_c^{2(r-2-k)}$ scaling.
4. **Challenge 4 (Dynamic & Nonlinear Escape):**
   - *Attempt:* Can dynamic or adaptive controllers escape?
   - *Verdict:* Numerical tests for $m=1, 2$ dynamic compensators did not escape at $\omega_c = 1$, but unbounded-order ($m \to \infty$) or online adaptive nonlinear controllers do escape the static Vieta-Routh proof. Scope is explicitly restricted to static state feedback (and fixed-order compensators).
5. **Challenge 5 (Prior-Art Overlap):**
   - *Attempt:* Is this already established by Tsiamis et al. (2022) or Hinrichsen & Pritchard (1986a)?
   - *Verdict:* Distinct from both: Hinrichsen & Pritchard treat fixed $A_{\mathrm{cl}}$ without minimax sample complexity or controller-agnostic Vieta bounds; Tsiamis et al. require $\rho(A)=1, \mu < 1$ weak coupling for mere stabilisation, whereas ours establishes bandwidth-certification hardness on unit-coupled chains.
