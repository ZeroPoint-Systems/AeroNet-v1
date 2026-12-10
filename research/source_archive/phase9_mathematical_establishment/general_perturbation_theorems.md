# Phase IX General Perturbation Theorems (`general_perturbation_theorems.md`)

## 1. Complete $(k, j)$ Matrix-Entry Characterisation
Consider an arbitrary single-entry perturbation $\Delta A = -\varepsilon e_k e_j^T$ ($0 \le k, j \le r-1$) to $A_{\mathrm{cl},0} = A_0 - B_0 K$ with $\alpha(A_{\mathrm{cl},0}) \le -\omega_c$. Using the exact resolvent components $w_j(s) = e_j^T (sI - A_{\mathrm{cl},0})^{-1} e_k$:

### Theorem (General Single-Entry Bandwidth Scaling)
1. **Strictly Upper-Triangular Perturbations ($j \ge k + 1$):**
   The perturbed characteristic polynomial is:
   $$p_\varepsilon(s) = p(s) - \varepsilon \sum_{m=0}^k k_m s^{j - 1 - k + m}.$$
   The coefficient of $s^{j - 1 - k}$ is $k_{j-1-k} - \varepsilon k_0$. Consequently, every controller $K \in \mathbb{R}^{1\times r}$ with $\alpha(A_0 - B_0 K) \le -\omega_c$ is destabilised (or loses strict stability for $j = k+1$) whenever:
   $$\varepsilon \ge \binom{r}{j - 1 - k} \omega_c^{-(j - 1 - k)}.$$
   - For $j = k + 1$ (superdiagonal): $\varepsilon \ge 1$ (bandwidth-independent; breaks the integrator chain).
   - For $j \ge k + 2$: the tolerable perturbation collapses as $\omega_c^{-(j - 1 - k)}$.
   *(Verified across all 56 $(r, k, j)$ configurations for $r \in \{2,\dots,7\}$ in `computational_verification.py`.)*

2. **Diagonal and Lower-Triangular Perturbations ($j \le k$):**
   Here $p(s) w_j(s) = s^j \big(s^{r-1-k} + \sum_{m=k+1}^{r-1} k_m s^{m-1-k}\big)$. The leading perturbation degree is $r - 1 - (k - j)$, with coefficient $1$ (so $k_{r-1-(k-j)}$ is shifted by $\pm \varepsilon$). Because $k_m \ge \binom{r}{m}\omega_c^{r-m}$, increasing $\omega_c$ **hardens** stability against all diagonal and lower-triangular perturbations, with critical threshold scaling as $\Omega(\omega_c^{k - j + 1})$.

## 2. Multi-Entry Combinations $\Delta A = \sum_{i,j} \varepsilon_{ij} e_i e_j^T$
For a general linear combination $\Delta A = \sum_{i,j} \varepsilon_{ij} e_i e_j^T$, if $\Delta A$ is restricted to a subspace where all upper-triangular entries $j \ge k+2$ are bounded in magnitude, the lowest-degree Stodola condition on $s^q$ ($0 \le q \le r-2$) yields a linear inequality:
$$\sum_{j - 1 - k + m = q} \varepsilon_{kj} k_m \;\text{vs.}\; k_q.$$
Crucially, **cancellation** between entries is possible if $\Delta A$ has rank $\ge 2$ (for example, shifting coordinates or cancelling $e_k e_{r-1}^T$ with a compensating term in $e_{k+1} e_{r-1}^T$), unless perturbations are independent or restricted to a single row/entry. Thus, universal destabilisation guarantees apply to **single-entry**, **single-row**, or **non-cancelling upper-triangular** perturbation cones, whereas unconstrained multi-entry sums permit algebraic cancellation.
