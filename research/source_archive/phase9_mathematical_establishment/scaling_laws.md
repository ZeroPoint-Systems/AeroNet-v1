# Phase IX Scaling Laws (`scaling_laws.md`)

## 1. Summary of Verified Scaling Exponents

| Quantity | Scaling Law | Regime / Condition | Source |
| :--- | :--- | :--- | :--- |
| Deterministic destabilisation $\varepsilon_{r,k}(\omega_c)$ | $\binom{r}{r-2-k}\omega_c^{-(r-2-k)}$ | Static $K \in \mathbb{R}^{1\times r}$, $0 \le k \le r-2$ | `deterministic_theorem_audit.md` |
| General matrix entry $(k, j)$, $j > k$ | $\binom{r}{j-1-k}\omega_c^{-(j-1-k)}$ | $r \in \{2,\dots,7\}$ verified (56 cases) | `general_perturbation_theorems.md` |
| Diagonal / lower entry $(k, j)$, $j \le k$ | $\Omega(\omega_c^{k-j+1})$ | Hardens with $\omega_c$ | `general_perturbation_theorems.md` |
| Minimax sample complexity $T_{\min}$ (lower & upper) | $\Theta\!\left(\frac{\sigma_w^2}{v_{r-1}^2}\omega_c^{2(r-2-k)}\log\frac{1}{\delta}\right)$ | Distinct-pole upper bound; any $K$ lower bound | `matching_upper_bound.md`, `computational_verification.py` |
| Smooth-trajectory sample complexity ($\omega_0 \ll \omega_c$) | $\Theta\!\left(\frac{\sigma_w^2}{A_0^2}\frac{\omega_c^{2(r-2-k)}}{\omega_0^{2(r-1)}}\log\frac{1}{\delta}\right)$ | Sinusoidal tracking $y_{\mathrm{ref}} = A_0 \sin(\omega_0 t)$ | `main_theorem.md` |

## 2. Boundary Cases & Phase Transitions
- **Phase Transition at $j = k + 1$ (and $k = r - 2$ for $j = r - 1$):** Exponent equals $0$, yielding bandwidth-invariant threshold $\varepsilon = 1$.
- **Slope Changes:** Under dense derivative-mixing coordinate transformations $T \in \mathrm{GL}_r(\mathbb{R})$, all rows inherit the worst-case $j - 1 - k = r - 2$ exponent (`phase7_audit_and_extensions.py`).
- **Empirical Verification (`computational_verification.py`):**
  - $(r=3, k=0)$: empirical slope `2.128` (theory `2`).
  - $(r=4, k=0)$: empirical slope `3.823` (theory `4`; `3.94` before grid ceiling at $\omega_c = 16$).
  - $(r=4, k=1)$: empirical slope `2.010` (theory `2`).
