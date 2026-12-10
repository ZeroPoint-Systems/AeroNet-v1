# Phase IX Dependency Map (`dependency_map.md`)

## 1. Logical Structure of the Establishment Argument

1. **Lemma 1 (Exact Resolvent Identity):** For $A_{\mathrm{cl},0} = A_0 - B_0 K$ and $k \in \{0,\dots,r-1\}$, $(sI - A_{\mathrm{cl},0})^{-1} e_k$ has $j$-th component $-\frac{s^{j-1-k}\sum_{m=0}^k k_m s^m}{p(s)}$ for $j > k$.
   - *Depends on:* Canonical shift structure of $(A_0, B_0)$.
2. **Lemma 2 (Characteristic Polynomial Perturbation):** $\det(sI - (A_0 - \varepsilon e_k e_{j}^T - B_0 K)) = p(s) - \varepsilon \sum_{m=0}^k k_m s^{j-1-k+m}$ for $j > k$.
   - *Depends on:* Lemma 1 and the matrix determinant lemma.
3. **Lemma 3 (Vieta-Routh Coefficient Bound):** If $\alpha(A_{\mathrm{cl},0}) \le -\omega_c$, then $k_m / k_0 \le \binom{r}{m}\omega_c^{-m}$ for all $0 \le m \le r-1$.
   - *Depends on:* Vieta's formulas and the triangle inequality.
4. **Theorem 1 (Deterministic Controller-Agnostic Impossibility):** Combining Lemma 2, Lemma 3, and Stodola's necessary Hurwitz condition yields instability (or loss of strict stability at $k=r-2$ equality) for $\varepsilon \ge \binom{r}{j-1-k}\omega_c^{-(j-1-k)}$.
   - *Depends on:* Lemmas 1, 2, 3 and static state-feedback restriction $K \in \mathbb{R}^{1 \times r}$.
5. **Lemma 4 (Adaptive Girsanov Relative Entropy):** Under $dx_t = (A x_t + B_0 u_t)\,dt + \sigma_w dW_t$ and any adapted policy $\pi \in \Pi_T(v_{r-1})$, $D_{\mathrm{KL}}(\mathbb{P}_1^T \| \mathbb{P}_2^T) \le \frac{T v_{r-1}^2 \varepsilon^2}{2\sigma_w^2}$.
   - *Depends on:* Isotropic diffusion $\sigma_w I_r$, identical initial distribution, and square-integrability of $(A_1 - A_2)x_t$.
6. **Theorem 2 (Information-Bandwidth-Safety Minimax Lower Bound):** Applying Le Cam's two-point inequality (Bretagnolle-Huber) to the disjoint events from Theorem 1 using Lemma 4.
   - *Depends on:* Theorem 1 and Lemma 4.
7. **Theorem 3 (Matching Upper Bound):** Continuous-time OLS with self-normalised martingale concentration + distinct-pole synthesis achieves $\widetilde{\mathcal{O}}(\sigma_w^2 \omega_c^{2(r-2-k)} / v_{r-1}^2)$.
   - *Depends on:* Persistent excitation of $x_{r-1}$ and distinct nominal pole spacing.
8. **Theorem 4 (Structural Knowledge Ordering):** Restricting perturbations to $\mathcal{S}_1 \subseteq \mathcal{S}_2$ reduces minimax sample complexity via the supremum over non-co-stabilisable pairs in $\mathcal{S}_1$.
   - *Depends on:* General coordinate-invariant Girsanov-Le Cam formulation.
