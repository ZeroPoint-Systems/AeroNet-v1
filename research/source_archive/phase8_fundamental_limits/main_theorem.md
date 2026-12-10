# Phase VIII Main Theorem (`main_theorem.md`)

**[DATE: YYYY-MM-DD] Status note:** Part 1's equality-inclusive
strict-instability conclusion and its consequent event statement are corrected
by [`equality_boundary_erratum.md`](equality_boundary_erratum.md). The original
statement remains below as part of the audit trail. **ASJ**

## Theorem (The Information–Bandwidth–Safety Minimax Theorem)

Let $r \ge 2$, $k \in \{0, \dots, r-2\}$, $\omega_c > 0$, $\sigma_w > 0$, and $\delta \in (0, 1/4)$. Define the Vieta–Routh critical perturbation threshold:
$$\varepsilon_{r,k}(\omega_c) := \binom{r}{r - 2 - k} \omega_c^{-(r - 2 - k)}.$$

### Part 1 (Deterministic Controller-Agnostic Impossibility)
For **every** static state-feedback gain $K \in \mathbb{R}^{1 \times r}$ satisfying $\alpha(A_0 - B_0 K) \le -\omega_c$, the perturbed system $A_2 = A_0 - \varepsilon e_k e_{r-1}^T$ is **unstable** ($\alpha(A_2 - B_0 K) > 0$) whenever $\varepsilon \ge \varepsilon_{r,k}(\omega_c)$. Consequently, the events $\{\alpha(A_0 - B_0 K) \le -\omega_c\}$ and $\{\alpha(A_2 - B_0 K) \le 0\}$ are disjoint over $K \in \mathbb{R}^{1 \times r}$.

### Part 2 (Information-Theoretic Minimax Sample-Complexity Lower Bound)
For **any** adapted data-collection policy $\pi \in \Pi_T(v_{r-1})$ and **any** ($\omega_c, \delta$)-PAC static state-feedback synthesis algorithm $\hat{K}_T$ over $\mathcal{P}_{r,k}(\varepsilon_{r,k}(\omega_c))$, the required observation horizon $T$ (and excitation energy $T v_{r-1}^2$) must satisfy:
$$T \cdot v_{r-1}^2 \;\ge\; \frac{2 \sigma_w^2 \log\!\left(\frac{1}{4\delta}\right)}{\binom{r}{r - 2 - k}^2} \, \omega_c^{\,2(r - 2 - k)}.$$
In discrete time ($T = N \Delta t$), the required sample count satisfies $N \cdot v_{r-1}^2 \ge \frac{2 \sigma_w^2 \log(1/(4\delta))}{\Delta t \binom{r}{r-2-k}^2} \omega_c^{2(r-2-k)}$.

### Corollary (Structural Knowledge Separation)
For $r = 4$ (quadrotor / relative-degree-4 mechanical systems):
- **Black-box state-space models** ($k = 0$ kinematics unknown) incur a minimax lower bound scaling as $\Omega\!\left(\frac{\sigma_w^2}{v_3^2} \omega_c^4 \log\frac{1}{4\delta}\right)$.
- **Kinematics-preserving models** ($k = 1$, $\dot{p} = v$ known) reduce the exponent from $4$ to $2$: $\Omega\!\left(\frac{\sigma_w^2}{v_3^2} \omega_c^2 \log\frac{1}{4\delta}\right)$, yielding an exact $\Theta(\omega_c^2)$ structural information gain.
- **Smooth-trajectory excitation** ($x_0(t) \sim A_0 \sin(\omega_0 t)$, $v_3 \sim A_0 \omega_0^{r-1}$) yields $T = \Omega\!\left(\frac{\sigma_w^2}{A_0^2} \frac{\omega_c^{2(r-2-k)}}{\omega_0^{2(r-1)}} \log\frac{1}{4\delta}\right)$.
