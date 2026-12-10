# Phase IX Information-Theoretic Lower Bound Audit (`information_lower_bound_audit.md`)

## 1. Girsanov Derivation & Regularity Conditions
Consider the continuous-time stochastic differential equation on $[0, T]$:
$$dx_t = (A x_t + B_0 u_t)\,dt + \sigma_w \, dW_t, \qquad x_0 \sim \mu_0,$$
where $W_t$ is an $r$-dimensional standard Brownian motion on a filtered probability space $(\Omega, \mathcal{F}, \{\mathcal{F}_t\}_{t\ge 0}, \mathbb{P})$, $\sigma_w > 0$, and $u_t = \pi_t(x_{0:t})$ is progressively measurable with respect to $\mathcal{F}_t$.

Let $\mathbb{P}_1^T$ and $\mathbb{P}_2^T$ be the path laws on $\mathcal{C}([0, T]; \mathbb{R}^r)$ under $A_1 = A_0$ and $A_2 = A_0 - \varepsilon e_k e_{r-1}^T$ using the **same** feedback policy $\pi$. The drift difference is $\Delta f(x_t, u_t) = (A_1 - A_2)x_t = \varepsilon x_{r-1}(t) e_k$, and the diffusion $\sigma_w I_r$ is constant and non-degenerate. Finite expected integrated energy alone does **not** imply Novikov's condition. The displayed change-of-measure formula and KL identity below therefore require a separate likelihood-ratio justification. A sufficient condition is $\mathbb{E}_{A_1,\pi}\exp(\frac{\varepsilon^2}{2\sigma_w^2}\int_0^T x_{r-1}(t)^2dt)<\infty$, together with well-posed path laws under both models and the shared non-anticipative policy. Under these conditions, $\mathbb{P}_2^T \ll \mathbb{P}_1^T$ and:
$$\frac{d\mathbb{P}_2^T}{d\mathbb{P}_1^T} = \exp\!\left( -\frac{1}{\sigma_w}\int_0^T \langle (A_1 - A_2)x_t, dW_t \rangle - \frac{1}{2\sigma_w^2}\int_0^T \|(A_1 - A_2)x_t\|_2^2\,dt \right).$$
Taking expectation under $\mathbb{P}_1^T$ yields, when the preceding change-of-measure conditions hold:
$$D_{\mathrm{KL}}(\mathbb{P}_1^T \| \mathbb{P}_2^T) = \frac{\varepsilon^2}{2\sigma_w^2} \int_0^T \mathbb{E}_{A_1,\pi}[x_{r-1}(t)^2]\,dt \le \frac{T v_{r-1}^2 \varepsilon^2}{2\sigma_w^2}.$$
**Adaptive Policy Remark:** A shared non-anticipative policy mapping is necessary but does not by itself prove existence, uniqueness or absolute continuity of the induced path laws. These are additional hypotheses. The energy constraint bounds the resulting KL expression once the change-of-measure identity has been established; it does not establish that identity alone.

**Scope consequence:** The theorem stated for every adapted policy in $\Pi_T(v_{r-1})$ is not established by the current argument if that class imposes only an expected-energy bound. It is valid under the stated sufficient exponential-integrability and well-posedness conditions, or under a stronger almost-sure bound on integrated drift energy. Whether the unrestricted policy-class claim holds under weaker assumptions remains open.

## 2. Le Cam / Bretagnolle-Huber Derivation
For any measurable estimator $\hat{K}_T$, let $\mathcal{E}_i = \{\alpha(A_i - B_0 \hat{K}_T) \le -\omega_c\}$ for $i \in \{1, 2\}$. By the deterministic impossibility theorem, $\mathcal{E}_1 \cap \mathcal{E}_2 = \emptyset$, so $\mathcal{E}_1 \subseteq \mathcal{E}_2^c$. By the Bretagnolle-Huber inequality:
$$\mathbb{P}_1^T(\mathcal{E}_1^c) + \mathbb{P}_2^T(\mathcal{E}_2^c) \ge \mathbb{P}_1^T(\mathcal{E}_1^c) + \mathbb{P}_2^T(\mathcal{E}_1) \ge \frac{1}{2}\exp\!\big(-D_{\mathrm{KL}}(\mathbb{P}_1^T \| \mathbb{P}_2^T)\big).$$
Since $\max(\mathbb{P}_1^T(\mathcal{E}_1^c), \mathbb{P}_2^T(\mathcal{E}_2^c)) \ge \frac{1}{2}(\mathbb{P}_1^T(\mathcal{E}_1^c) + \mathbb{P}_2^T(\mathcal{E}_2^c))$, requiring worst-case failure probability $\le \delta$ forces $\frac{1}{4}\exp(-D_{\mathrm{KL}}) \le \delta$, which yields:
$$T v_{r-1}^2 \ge \frac{2\sigma_w^2 \log(1/(4\delta))}{\varepsilon^2}.$$
The numerical constant $2$ and logarithmic factor $\log(1/(4\delta))$ are exact for $\delta \in (0, 1/4)$.

## 3. Clarification of the Logical Inference
The lower bound does **not** merely show failure to estimate $\varepsilon$ accurately: because $\mathcal{E}_1$ and $\mathcal{E}_2$ are disjoint subsets of $\mathbb{R}^{1 \times r}$, *no* controller synthesis rule $\hat{K}_T$ (even one that bypasses explicit system identification) can output a single gain $K$ satisfying $\alpha \le -\omega_c$ for both $A_1$ and $A_2$. Thus, statistical indistinguishability directly implies **controller-certification failure**.

[DATE: YYYY-MM-DD]

ASJ
