# Phase IX Reconstruction of Phase VIII (`phase9_reconstruction.md`)

## 1. Scope and Provenance
This document reconstructs the Phase VIII mathematical argument from `phase8_fundamental_limits/` without modifying any Phase VIII files. Every claim is classified according to its evidential status.

## 2. Claim-by-Claim Classification

| Claim | Phase VIII Source | Phase IX Classification | Notes |
| :--- | :--- | :--- | :--- |
| Perturbation polynomial $\det(sI - A_0 - \varepsilon e_k e_{r-1}^T + B_0 K) = p(s) + \varepsilon \sum_{j=0}^k k_j s^{r-2-k+j}$ | `complete_proof.md`, `verify_vieta_sympy.py` | **Proven analytically** | Verified for arbitrary $r \ge 2$ via the matrix determinant lemma and resolvent recursion (`deterministic_theorem_audit.md`). |
| Static gain impossibility for $\varepsilon \ge \binom{r}{r-2-k}\omega_c^{-(r-2-k)}$ | `main_theorem.md` | **Proven analytically** | Holds for all $K \in \mathbb{R}^{1 \times r}$ with $\alpha(A_0 - B_0 K) \le -\omega_c$. At equality for $k=r-2$, yields marginal stability ($\alpha = 0$); for $k \le r-3$, yields strict instability ($\alpha > 0$). |
| Girsanov KL bound $D_{\mathrm{KL}}(\mathbb{P}_1^T \| \mathbb{P}_2^T) \le \frac{T v_{r-1}^2 \varepsilon^2}{2\sigma_w^2}$ | `complete_proof.md` | **Proven under explicit additional assumptions** | Requires a valid change-of-measure condition (for example Novikov), well-posed path laws, and isotropic Brownian diffusion $\sigma_w I_r$. Expected energy alone is insufficient (`information_lower_bound_audit.md`). |
| Le Cam / Bretagnolle-Huber minimax lower bound | `main_theorem.md` | **Proven analytically** | Factor $\frac{1}{4}\exp(-D_{\mathrm{KL}})$ is exact for two-point testing (`information_lower_bound_audit.md`). |
| Matching OLS upper bound $T_{\min} \propto \omega_c^{2(r-2-k)} / v_{r-1}^2$ | `sharpness_and_counterexamples.md` | **Proven analytically** (up to $\log(T/\delta)$ and $O(1)$ constants) | Established in `matching_upper_bound.md` via self-normalised martingale bounds and distinct-pole synthesis. |
| Structural knowledge $\Theta(\omega_c^2)$ reduction ($k=0$ to $k=1$) | `main_theorem.md` | **Proven analytically** for canonical chains | Generalised to sparsity/submanifold classes in `structural_knowledge_theorem.md`. |
| Dynamic compensator constant $\binom{r+m}{r-2-k}$ | `red_team_review.md` | **Conjectured / Supported computationally** | Tested for $m=1,2$ in `computational_verification.py` (no escape observed). |
| Naive $\delta_\nu$-only co-stabilisability impossibility | `check_co_stabilizability.py` | **Refuted** | Refuted by $\pm 0.01/(s+1)$ vs $\pm 0.01/(s-1)$, both having $\delta_\nu = 0.02$. |
| Hinrichsen-Pritchard row-wise stability radius scaling | Phase VII `phase7_derivations.md` | **Already established in prior literature** | Direct corollary of Hinrichsen and Pritchard (1986a) under $D(\omega_c)$ similarity scaling. |
