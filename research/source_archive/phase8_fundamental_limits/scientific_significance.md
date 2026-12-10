# Phase VIII Scientific Significance (`scientific_significance.md`)

1. **What Changes in Theory:**
   - Establishes a controller-agnostic, estimator-agnostic minimax lower bound for **high-bandwidth stabilization** of relative-degree-$r$ systems: $T v_{r-1}^2 = \Omega(\sigma_w^2 \omega_c^{2(r-2-k)} \log(1/4\delta))$.
   - Proves via elementary symmetric polynomials (Vieta's formulas) and Stodola's criterion that **no** static state-feedback gain $K \in \mathbb{R}^{1\times r}$ can simultaneously achieve spectral abscissa $\le -\omega_c$ on $A_0$ and stabilize $A_0 - \varepsilon_{r,k}(\omega_c) e_k e_{r-1}^T$.
   - Demonstrates that **physical structure** (knowing $\dot{p}=v$, eliminating $k=0$) yields a provable $\Theta(\omega_c^2)$ reduction in minimax sample complexity for $r=4$ mechanical systems (from $\omega_c^4$ to $\omega_c^2$).

2. **What Changes in Practice (Aerospace, Robotics, Data-Driven Control):**
   - Explains why open-loop prediction metrics on smooth trajectories ($\omega_0 \ll \omega_c$) systematically fail to certify high-bandwidth controllers: smooth trajectories starve $x_{r-1}$ ($v_{r-1} \sim A_0 \omega_0^{r-1}$), inflating required horizon $T$ by $(\omega_c/\omega_0)^{2(r-2)} \omega_0^{-2}$.
   - Provides a sharp quantitative criterion for **when** physics-informed residual learning (NeuroBEM, Neural-Fly) is information-theoretically superior to black-box full-state learning (Koopman, Neural-ODEs).
