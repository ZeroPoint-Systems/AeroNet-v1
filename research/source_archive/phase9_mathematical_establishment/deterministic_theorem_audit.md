# Phase IX Deterministic Theorem Audit (`deterministic_theorem_audit.md`)

## 1. General Proof for Arbitrary $r \ge 2$
Let $A_0 \in \mathbb{R}^{r \times r}$ have $[A_0]_{i, i+1} = 1$ ($0 \le i \le r-2$) and zeros elsewhere, $B_0 = e_{r-1}$, and $K = [k_0, k_1, \dots, k_{r-1}] \in \mathbb{R}^{1 \times r}$ with feedback $u = -Kx$. Let $A_{\mathrm{cl},0} = A_0 - B_0 K$ have characteristic polynomial $p(s) = \det(sI - A_{\mathrm{cl},0}) = s^r + \sum_{m=0}^{r-1} k_m s^m = \prod_{i=1}^r (s - \lambda_i)$.

**Sign Convention Check:** With $u = +Kx$, $K$ simply changes sign; the requirement $\alpha(A_0 + B_0 K) \le -\omega_c$ forces the entries of $-K$ to be positive, yielding the identical polynomial $p(s)$. Thus the theorem is independent of the sign convention for $K$.

**Resolvent Computation (Arbitrary $r \ge 2$):** Solve $(sI - A_{\mathrm{cl},0}) w = e_k$ for $0 \le k \le r-1$:
- For $0 \le i < k$: $s w_i - w_{i+1} = 0$, giving $w_i = s^i w_0$ for $0 \le i \le k$.
- For $i = k$: $s w_k - w_{k+1} = 1$, giving $w_{k+1} = s^{k+1} w_0 - 1$.
- By induction for $k+1 \le i \le r-1$: $s w_{i-1} - w_i = 0$ yields $w_i = s^i w_0 - s^{i-1-k}$.
- The final row ($i = r-1$) gives $s w_{r-1} + \sum_{m=0}^{r-1} k_m w_m = 0$. Substituting $w_m$ yields:
  $$p(s) w_0 - \left( s^{r-1-k} + \sum_{m=k+1}^{r-1} k_m s^{m-1-k} \right) = 0.$$
  Since $p(s) = s^r + \sum_{m=0}^{r-1} k_m s^m$, the bracketed polynomial equals $s^{-(k+1)}\big(p(s) - \sum_{m=0}^k k_m s^m\big)$. Substituting $w_0$ into $w_{r-1} = s^{r-1}w_0 - s^{r-2-k}$ cancels $s^{r-1}p(s)$ and gives, for all $r \ge 2$ and $0 \le k \le r-1$:
  $$w_{r-1}(s) = -\frac{s^{r-2-k}\sum_{m=0}^k k_m s^m}{p(s)}.$$

**Perturbed Characteristic Polynomial:** For $A_2 = A_0 - \varepsilon e_k e_{r-1}^T$ ($0 \le k \le r-2$), the matrix determinant lemma gives:
$$p_\varepsilon(s) := \det(sI - (A_2 - B_0 K)) = p(s)\big(1 + \varepsilon e_{r-1}^T (sI - A_{\mathrm{cl},0})^{-1} e_k\big) = p(s) - \varepsilon \sum_{m=0}^k k_m s^{r-2-k+m}.$$
The coefficient of $s^{r-2-k}$ in $p_\varepsilon(s)$ is $c_{r-2-k}(\varepsilon) = k_{r-2-k} - \varepsilon k_0$.

**Vieta Bound:** If $\alpha(A_{\mathrm{cl},0}) \le -\omega_c$, then $\operatorname{Re}(-\lambda_i) \ge \omega_c > 0$ for all $i$. Every $k_m > 0$ and $|\lambda_i| \ge \omega_c$. Writing $k_m / k_0 = e_m((-\lambda_1)^{-1}, \dots, (-\lambda_r)^{-1})$ (the $m$-th elementary symmetric polynomial), the triangle inequality gives:
$$\frac{k_m}{k_0} \le \binom{r}{m} \omega_c^{-m}.$$
Setting $m = r - 2 - k$ shows that $\varepsilon \ge \binom{r}{r-2-k}\omega_c^{-(r-2-k)}$ implies $c_{r-2-k}(\varepsilon) \le 0$.

## 2. Behaviour at Equality and Necessary vs. Sufficient Conditions
- **At equality ($\varepsilon = \binom{r}{r-2-k}\omega_c^{-(r-2-k)}$):** Equality $k_{r-2-k}/k_0 = \binom{r}{r-2-k}\omega_c^{-(r-2-k)}$ holds if and only if $\lambda_1 = \dots = \lambda_r = -\omega_c$ (all $r$ poles repeated at $-\omega_c$).
  - If $k = r - 2$: $c_0(\varepsilon) = 0$, so $s = 0$ is a root ($\alpha(A_2 - B_0 K) = 0$, loss of strict stability, not $\alpha > 0$).
  - If $k \le r - 3$: $c_0(\varepsilon) = k_0 > 0$ while $c_{r-2-k}(\varepsilon) = 0$ and neighbouring coefficients $c_{r-1-k}(\varepsilon), c_{r-3-k}(\varepsilon)$ remain strictly positive. By Routh-Hurwitz (a Hurwitz or imaginary-axis-root polynomial with $c_0 > 0$ cannot have an isolated zero interior coefficient between positive coefficients without violating Hurwitz positivity or forcing all odd/even coefficients to zero), $p_\varepsilon(s)$ has at least one root with $\operatorname{Re}(s) > 0$.
- **Necessary vs. Sufficient:** The Vieta-Routh threshold is **sufficient** for destabilisation of all $K$ with $\alpha \le -\omega_c$, and **exact** for $k = r - 2$ (`ratio = 1.000`). For $k \le r - 3$, higher-order Routh-Hurwitz minors ($H_2, H_3 > 0$) tighten the constant (`ratio = 0.667` for $r=4, k=0$; `0.245` for $r=4, k=1$ in `computational_verification.py`). Thus the scaling $\omega_c^{-(r-2-k)}$ is tight, while the combinatorial constant $\binom{r}{r-2-k}$ is conservative for $k \le r-3$.
