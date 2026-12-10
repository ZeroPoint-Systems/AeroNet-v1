# Phase VIII Complete Proof (`complete_proof.md`)

## Proof of Part 1 (Deterministic Controller-Agnostic Impossibility)
Let $K = [k_0, k_1, \dots, k_{r-1}] \in \mathbb{R}^{1 \times r}$ be any static gain matrix such that $A_{\mathrm{cl},0} := A_0 - B_0 K$ has eigenvalues $\{\lambda_1, \dots, \lambda_r\} \subset \mathbb{C}$ satisfying $\operatorname{Re}(\lambda_i) \le -\omega_c$ for all $i = 1, \dots, r$. Its characteristic polynomial is:
$$p(s) := \det(sI - A_{\mathrm{cl},0}) = s^r + k_{r-1}s^{r-1} + \dots + k_1 s + k_0 = \prod_{i=1}^r (s - \lambda_i).$$
Since $\operatorname{Re}(\lambda_i) \le -\omega_c < 0$, every coefficient $k_j > 0$ ($j = 0, \dots, r-1$) and $|\lambda_i| \ge \omega_c$. By Vieta's formulas:
$$k_0 = \prod_{i=1}^r (-\lambda_i), \qquad \frac{k_m}{k_0} = e_{r-m}\!\left(\frac{1}{-\lambda_1}, \dots, \frac{1}{-\lambda_r}\right) = \sum_{1 \le i_1 < \dots < i_{r-m} \le r} \prod_{\ell=1}^{r-m} \frac{1}{-\lambda_{i_\ell}}$$
Wait: check index! For $m = r-1$, $k_{r-1} = \sum (-\lambda_i)$, while $k_1 = \sum_{i} \prod_{j\ne i} (-\lambda_j) = k_0 \sum (-\lambda_i)^{-1}$. In general, $k_m / k_0$ is the $m$-th elementary symmetric polynomial $e_m$ of $\{(-\lambda_i)^{-1}\}_{i=1}^r$! (Checked: $m=0 \implies e_0 = 1$; $m=1 \implies e_1 = \sum (-\lambda_i)^{-1} = k_1/k_0$; $m=r-1 \implies e_{r-1} = k_{r-1}/k_0$.)
By the triangle inequality and $|\lambda_i| \ge \omega_c$:
$$\frac{k_m}{k_0} = \left| e_m\!\left(\frac{1}{-\lambda_1}, \dots, \frac{1}{-\lambda_r}\right) \right| \le \binom{r}{m} \omega_c^{-m}.$$

Now consider the perturbed matrix $A_2 - B_0 K = A_{\mathrm{cl},0} - \varepsilon e_k e_{r-1}^T$ for $k \in \{0, \dots, r-2\}$. Using the matrix determinant lemma $\det(M + u v^T) = \det(M)(1 + v^T M^{-1} u)$ with $M = sI - A_{\mathrm{cl},0}$, $u = \varepsilon e_k$, $v = e_{r-1}$:
$$\det\big(sI - (A_2 - B_0 K)\big) = p(s)\Big(1 + \varepsilon \, e_{r-1}^T (sI - A_{\mathrm{cl},0})^{-1} e_k\Big).$$
Solving $(sI - A_{\mathrm{cl},0}) w = e_k$ component-wise gives $w_j = s^j w_0$ for $0 \le j \le k$, and $w_j = s^j w_0 - s^{j-1-k}$ for $k+1 \le j \le r-1$. From the last row, $p(s) w_0 = s^{r-1-k} + \sum_{j=k+1}^{r-1} k_j s^{j-1-k}$, so substituting into $w_{r-1}$ yields:
$$w_{r-1} = -\frac{s^{r-2-k} \sum_{j=0}^k k_j s^j}{p(s)} = -\frac{\sum_{j=0}^k k_j s^{r - 2 - k + j}}{p(s)}.$$
Hence the perturbed characteristic polynomial is:
$$p_\varepsilon(s) = p(s) - \varepsilon \sum_{j=0}^k k_j s^{r - 2 - k + j}.$$
Since $k \le r-2$, the lowest-degree perturbation term ($j=0$) has degree $r - 2 - k \ge 0$, so the coefficient of $s^{r - 2 - k}$ in $p_\varepsilon(s)$ is:
$$c_{r-2-k}(\varepsilon) = k_{r - 2 - k} - \varepsilon \, k_0.$$
By Stodola's necessary condition for Hurwitz stability (all coefficients of a monic Hurwitz polynomial must be strictly positive), if $\varepsilon \ge \varepsilon_{r,k}(\omega_c) = \binom{r}{r-2-k}\omega_c^{-(r-2-k)} \ge \frac{k_{r-2-k}}{k_0}$, then $c_{r-2-k}(\varepsilon) \le 0$, so $p_\varepsilon(s)$ has at least one root with $\operatorname{Re}(s) \ge 0$ (unstable). $\blacksquare$

## Proof of Part 2 (Information-Theoretic Minimax Lower Bound)
Let $\mathbb{P}_1^T$ and $\mathbb{P}_2^T$ denote the path measures on $\mathcal{C}([0,T]; \mathbb{R}^r)$ induced by $A_1 = A_0$ and $A_2 = A_0 - \varepsilon_{r,k}(\omega_c) e_k e_{r-1}^T$ under any adapted control policy $\pi \in \Pi_T(v_{r-1})$. Since $A_1 - A_2 = \varepsilon_{r,k}(\omega_c) e_k e_{r-1}^T$, by Girsanov's theorem for continuous-time diffusions with isotropic noise $\sigma_w I_r$:
$$D_{\mathrm{KL}}(\mathbb{P}_1^T \| \mathbb{P}_2^T) = \frac{1}{2\sigma_w^2} \mathbb{E}_{A_1, \pi}\!\left[ \int_0^T \big\| (A_1 - A_2) x_t \big\|_2^2 \, dt \right] = \frac{\varepsilon_{r,k}(\omega_c)^2}{2\sigma_w^2} \int_0^T \mathbb{E}_{A_1, \pi}[x_{r-1}(t)^2] \, dt \le \frac{T \, v_{r-1}^2 \, \varepsilon_{r,k}(\omega_c)^2}{2\sigma_w^2}.$$
By Part 1, the stabilization events $\mathcal{E}_1 = \{\alpha(A_1 - B_0 \hat{K}_T) \le -\omega_c\}$ and $\mathcal{E}_2 = \{\alpha(A_2 - B_0 \hat{K}_T) \le -\omega_c\}$ are disjoint ($\mathcal{E}_1 \cap \mathcal{E}_2 = \emptyset$). Applying Le Cam's two-point inequality (via the Bretagnolle–Huber inequality):
$$\max_{i \in \{1,2\}} \mathbb{P}_{A_i, \pi}(\mathcal{E}_i^c) \ge \frac{1}{2}\Big(\mathbb{P}_1^T(\mathcal{E}_1^c) + \mathbb{P}_2^T(\mathcal{E}_1)\Big) \ge \frac{1}{4}\exp\!\Big(-D_{\mathrm{KL}}(\mathbb{P}_1^T \| \mathbb{P}_2^T)\Big).$$
Requiring worst-case failure probability $\le \delta$ forces $\frac{1}{4}\exp(-D_{\mathrm{KL}}(\mathbb{P}_1^T \| \mathbb{P}_2^T)) \le \delta$, hence:
$$T \cdot v_{r-1}^2 \ge \frac{2\sigma_w^2 \log(1/(4\delta))}{\varepsilon_{r,k}(\omega_c)^2} = \frac{2\sigma_w^2 \log(1/(4\delta))}{\binom{r}{r - 2 - k}^2} \, \omega_c^{\,2(r - 2 - k)}. \qquad \blacksquare$$
