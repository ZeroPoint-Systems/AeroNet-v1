# Phase VIII Proof Verification (`proof_verification.md`)

1. **Symbolic Polynomial Verification (`verify_vieta_sympy.py`):** Independently verified $\det(sI - (A_0 + \varepsilon e_k e_{r-1}^T - B_0 K)) = p(s) + \varepsilon \sum_{j=0}^k k_j s^{r-2-k+j}$ symbolically in SymPy for all $r \in \{2, 3, 4, 5\}$ and all $k \in \{0, \dots, r-1\}$.
2. **Vieta Index Verification:** Verified $e_m$ indexing: for $m=0$, $k_0/k_0 = 1 = \binom{r}{0}$; for $m=1$, $k_1/k_0 = \sum (-\lambda_i)^{-1} \le \binom{r}{1}\omega_c^{-1}$; for $m=r-2-k$, $k_{r-2-k}/k_0 \le \binom{r}{r-2-k}\omega_c^{-(r-2-k)}$.
3. **Limiting Cases:**
   - $k = r - 2$: $\varepsilon_{r, r-2}(\omega_c) = \binom{r}{0}\omega_c^0 = 1$ (bandwidth-independent), matching numerical optimization (`ratio = 1.000` for $r=3, k=1$ and $r=4, k=2$).
   - $r = 2, k = 0$: $\varepsilon_{2,0} = 1$, $p_\varepsilon(s) = s^2 + k_1 s + k_0(1 - \varepsilon)$, which has a root at $0$ when $\varepsilon = 1$ (exact!).
4. **Empirical Scaling Verification (`computational_verification.py`):**
   - For $r=4, k=0$: empirical $T_{\min}$ log-log slope $= 4.003$ (theory $2(4-2-0) = 4$).
   - For $r=4, k=1$: empirical $T_{\min}$ log-log slope $= 2.002$ (theory $2(4-2-1) = 2$).
5. **Dimensional Consistency:** $[x_j] = L \cdot T^{-j}$, so $[e_k e_{r-1}^T]$ entry $\varepsilon$ has units $T^{-(k+1) + (r-1)} = T^{r-2-k} = [\omega_c^{-(r-2-k)}]$; $[T \cdot v_{r-1}^2 / \sigma_w^2] = [T \cdot (L T^{-(r-1)})^2 / (L^2 T^{-(2r-1)})] = T^{2(r-2-k)} \cdot T^{-(2r-2k-4)} = \text{dimensionless}$ when noise enters row $k$ with $[\sigma_w^2] = L^2 T^{-(2k+1)}$ (specifically $\varepsilon^2 \int x_{r-1}^2 dt / \sigma_w^2$ is dimensionless!).
