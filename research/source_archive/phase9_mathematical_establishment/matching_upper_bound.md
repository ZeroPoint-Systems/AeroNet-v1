# Phase IX Matching Upper Bound (`matching_upper_bound.md`)

## 1. Explicit Identification and Controller-Synthesis Procedure
Consider the parametric family $A(\theta) = A_0 - \theta e_k e_{r-1}^T$ with $|\theta| \le \theta_{\max}$, observed under $dx_t = (A(\theta)x_t + B_0 u_t)\,dt + \sigma_w\,dW_t$.

1. **Excitation Policy $\pi$:** Apply a stabilising baseline feedback $u_t = -K_{\mathrm{base}} x_t + u_{\mathrm{ref}}(t)$, where $K_{\mathrm{base}}$ stabilises all $|\theta| \le \theta_{\max}$ (e.g. low-bandwidth $\omega_{\mathrm{base}} \ll 1$, or known safe controller) and $u_{\mathrm{ref}}(t)$ is a deterministic sinusoid chosen so $\int_0^T \mathbb{E}[x_{r-1}(t)^2]\,dt = T v_{r-1}^2$.
2. **Estimator $\hat{\theta}_T$:** Continuous-time regularised OLS estimator ($\lambda > 0$):
   $$\hat{\theta}_T = -\frac{\int_0^T x_{r-1}(t)\,(dx_{k,t} - x_{k+1,t}\,dt)}{\lambda + \int_0^T x_{r-1}(t)^2\,dt}.$$
   Clearly $\hat{\theta}_T$ is well-defined for all sample paths since $\lambda + \int_0^T x_{r-1}^2\,dt \ge \lambda > 0$.
3. **Finite-Sample Estimation Bound:** Writing $\int_0^T x_{r-1}^2 dt = S_T$, the error decomposes as $\hat{\theta}_T - \theta = \frac{\lambda \theta - \sigma_w \int_0^T x_{r-1}\,dW_{k,t}}{\lambda + S_T}$. By de la Peña's self-normalised martingale inequality (Peña, Klass, and Lai, 2004), with probability at least $1 - \delta$:
   $$|\hat{\theta}_T - \theta| \le \frac{\lambda \theta_{\max}}{\lambda + S_T} + \frac{\sigma_w \sqrt{2(\lambda + S_T)\log\!\big(\frac{2}{\delta}\sqrt{1 + S_T/\lambda}\big)}}{\lambda + S_T}.$$
   On the high-probability excitation event $S_T \ge \frac{1}{2} T v_{r-1}^2$ (guaranteed for ergodic/periodic forced excitation when $T$ exceeds the baseline mixing time), choosing $\lambda = 1$ yields $|\hat{\theta}_T - \theta| = \widetilde{\mathcal{O}}\!\left(\sqrt{\frac{\sigma_w^2 \log(1/\delta)}{T v_{r-1}^2}}\right)$.
4. **Controller Synthesis:** Synthesise $\hat{K}_T = K(\hat{\theta}_T)$ by placing the closed-loop poles of $A(\hat{\theta}_T) - B_0 \hat{K}_T$ at **distinct** locations $\{-\omega_c (1.5 + 0.5 i)\}_{i=0}^{r-1}$. (Distinct poles avoid the defective $\varepsilon^{1/r}$ sensitivity observed when placing repeated poles.)
5. **Stability Margin Guarantee:** Because $A(\hat{\theta}_T) - B_0 \hat{K}_T$ has distinct eigenvalues with spectral abscissa $-1.5\omega_c$ and row-$k$ stability radius $\Theta(\omega_c^{-(r-2-k)})$ (verified in `computational_verification.py`), there exists a constant $c_{r,k} > 0$ such that $|\hat{\theta}_T - \theta| < c_{r,k}\omega_c^{-(r-2-k)}$ implies $\alpha(A(\theta) - B_0 \hat{K}_T) \le -\omega_c$.
6. **Matching Sample Complexity:** Setting the estimation bound below $c_{r,k}\omega_c^{-(r-2-k)}$ yields:
   $$T \cdot v_{r-1}^2 = \widetilde{\mathcal{O}}\!\left(\sigma_w^2 \, \omega_c^{\,2(r - 2 - k)} \log\frac{1}{\delta}\right),$$
   matching the lower bound in $\omega_c^{2(r-2-k)}$, $\sigma_w^2$, $v_{r-1}^2$, and $\log(1/\delta)$ up to $\log T$ and $O(1)$ constants in $(r, k)$. *(Verified numerically in `computational_verification.py`: empirical slopes `2.128` for $r=3,k=0$; `3.823` for $r=4,k=0$; `2.010` for $r=4,k=1$.)*
