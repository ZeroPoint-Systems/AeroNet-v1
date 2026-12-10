# Phase VIII Part IV — Formal Definitions (`formal_definitions.md`)

1. **Canonical Relative-Degree-$r$ System:** For $r \ge 2$, let $A_0 \in \mathbb{R}^{r \times r}$ be the upper shift matrix ($[A_0]_{i, i+1} = 1$ for $0 \le i \le r-2$, zero elsewhere) and $B_0 = e_{r-1} \in \mathbb{R}^{r \times 1}$ (0-indexed).
2. **Mismatched Perturbation Class ($\mathcal{P}_{r,k}(\varepsilon)$):** For $k \in \{0, \dots, r-2\}$ and $\varepsilon \ge 0$, define the two-point family of continuous-time linear stochastic systems:
   $$dx_t = (A x_t + B_0 u_t)\,dt + \sigma_w \, dW_t, \qquad A \in \mathcal{P}_{r,k}(\varepsilon) := \left\{ A_0, \; A_0 - \varepsilon \, e_k e_{r-1}^T \right\},$$
   where $W_t$ is standard $r$-dimensional Brownian motion and $\sigma_w > 0$.
3. **Admissible Data-Collection Policies ($\Pi_T(v_{r-1})$):** Any adapted (possibly closed-loop, nonlinear, or active) control policy $u_t = \pi_t(x_{0:t})$ over horizon $[0, T]$ satisfying the state-excitation energy bound:
   $$\frac{1}{T} \int_0^T \mathbb{E}_{A_0, \pi}\!\left[ x_{r-1}(t)^2 \right] dt \le v_{r-1}^2.$$
4. **Static State-Feedback Bandwidth Certification:** A controller $u = -K x$ ($K \in \mathbb{R}^{1 \times r}$) achieves **$\omega_c$-bandwidth stability** on $A$ if the closed-loop spectral abscissa satisfies
   $$\alpha(A - B_0 K) := \max_{\lambda \in \sigma(A - B_0 K)} \operatorname{Re}(\lambda) \le -\omega_c, \qquad \omega_c > 0.$$
5. **($\omega_c, \delta$)-PAC Stabilization Algorithm:** A measurable mapping $\hat{K}_T : \mathcal{C}([0, T]; \mathbb{R}^r) \to \mathbb{R}^{1 \times r}$ that, given trajectory $\{x_t\}_{t \in [0,T]}$, outputs $\hat{K}_T$ satisfying
   $$\inf_{A \in \mathcal{P}_{r,k}(\varepsilon)} \mathbb{P}_{A, \pi}\!\Big( \alpha(A - B_0 \hat{K}_T) \le -\omega_c \Big) \ge 1 - \delta.$$
6. **Discrete-Time Analog:** For step size $\Delta t > 0$ and $N = T/\Delta t$ steps, $x_{t+1} = (I + \Delta t A)x_t + \Delta t B_0 u_t + \sqrt{\Delta t}\sigma_w \xi_t$, $\xi_t \sim \mathcal{N}(0, I_r)$, with $\frac{1}{N}\sum_{t=0}^{N-1} \mathbb{E}[x_{r-1, t}^2] \le v_{r-1}^2$.
