# Phase VIII Sharpness & Counterexamples (`sharpness_and_counterexamples.md`)

## 1. Sharpness of the Vieta–Routh Bound (`computational_verification.py`)
Optimizing over all Hurwitz static gains $K \in \mathbb{R}^{1 \times r}$ with $\alpha(A_0 - B_0 K) \le -1$:
- $r=3, k=1$: Vieta–Routh bound $= 1.000$; optimal $K$ achieves $1.0000$ (ratio $1.000$, **exact**).
- $r=4, k=2$: Vieta–Routh bound $= 1.000$; optimal $K$ achieves $0.9997$ (ratio $1.000$, **exact**).
- $r=3, k=0$: Vieta–Routh bound $= 3.000$; optimal $K$ achieves $2.6665$ (ratio $0.889$).
- $r=4, k=0$: Vieta–Routh bound $= 6.000$; optimal $K$ achieves $3.9996$ (ratio $0.667$).
- $r=4, k=1$: Vieta–Routh bound $= 4.000$; optimal $K$ achieves $0.9801$ (ratio $0.245$; higher-order Routh–Hurwitz minors tighten the constant while preserving the exact $\omega_c^{-1}$ scaling).

## 2. Matching Upper Bound (Minimax Optimality in $\omega_c, \sigma_w, v_{r-1}$)
An ordinary least-squares estimator on $x_{r-1}$ has estimation variance $\sigma_w^2 / (T v_{r-1}^2)$, achieving $|\hat{\varepsilon} - \varepsilon| < c \, \omega_c^{-(r-2-k)}$ with probability $\ge 1 - \delta$ whenever $T v_{r-1}^2 \ge C \sigma_w^2 \omega_c^{2(r-2-k)} \log(1/\delta)$, matching the lower bound up to $O(1)$ constants in $(r, k)$.

## 3. Adversarial Counterexamples to Overgeneralized Versions
1. **Dynamic Compensators of High Order $m$:** For a dynamic compensator $C(s)$ of order $m$ placing $r+m$ poles at $-\omega_c$, the combinatorial constant $\binom{r}{r-2-k}$ grows to $\binom{r+m}{r-2-k}$ (though the $\omega_c^{-(r-2-k)}$ exponent remains for fixed $m$).
2. **Matched Perturbations ($k = r - 1$):** For $k = r - 1$, $\det(sI - A_0 - \varepsilon e_{r-1}e_{r-1}^T + B_0 K) = p(s) - \varepsilon s^{r-1}$, so $k_{r-1} - \varepsilon$ can be made arbitrarily large by increasing $\omega_c$: the lower bound disappears ($\varepsilon \le k_{r-1} \sim r\omega_c$).
3. **Co-Stabilizability via Naive $\nu$-Gap (`check_co_stabilizability.py`):** As proved by $\pm 0.01/(s+1)$ vs $\pm 0.01/(s-1)$ (both having $\delta_\nu = 0.02$), small $\delta_\nu$ alone does not characterize impossibility without accounting for $b_{\mathrm{opt}}(P)$ or RHP winding obstructions.
