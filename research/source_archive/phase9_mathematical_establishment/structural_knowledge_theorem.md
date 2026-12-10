# Phase IX Structural Knowledge Theorem (`structural_knowledge_theorem.md`)

## 1. General Ordering Theorem for Model Classes
Let $\mathcal{S} \subseteq \mathbb{R}^{n \times n} \times \mathbb{R}^{n \times m}$ denote a class of admissible linear systems $(A, B)$ with diffusion covariance $\Sigma_w \succ 0$ and observation policy $\pi$ inducing state-input covariance $\Sigma_{xu}(\pi)$ under nominal $(A_0, B_0) \in \mathcal{S}$. Define the **non-co-stabilisable perturbation set** at bandwidth $\omega_c$ over controller class $\mathcal{C}$:
$$\mathcal{D}_{\omega_c}(\mathcal{S}; A_0, B_0, \mathcal{C}) := \Big\{ (\Delta A, \Delta B) : (A_0 + \Delta A, B_0 + \Delta B) \in \mathcal{S} \;\text{ and }\; \mathcal{C}_{\omega_c}(A_0, B_0) \cap \mathcal{C}_{\omega_c}(A_0 + \Delta A, B_0 + \Delta B) = \emptyset \Big\},$$
where $\mathcal{C}_{\omega_c}(A, B)$ is the set of controllers in $\mathcal{C}$ achieving $\alpha \le -\omega_c$.

### Theorem (Information Monotonicity of Structural Knowledge)
For any two nested model classes $\mathcal{S}_1 \subseteq \mathcal{S}_2$ containing $(A_0, B_0)$, the minimax Girsanov-Le Cam lower bound $T_{\min}(\mathcal{S}) := \frac{2\log(1/(4\delta))}{\inf_{(\Delta A, \Delta B) \in \mathcal{D}_{\omega_c}(\mathcal{S})} \operatorname{tr}(\Sigma_w^{-1} \Delta_{AB} \Sigma_{xu} \Delta_{AB}^T)}$ satisfies:
$$T_{\min}(\mathcal{S}_1) \le T_{\min}(\mathcal{S}_2).$$
Moreover, if $\mathcal{S}_2$ permits perturbations in a subspace $\mathcal{U}_{\mathrm{high}}$ with strictly lower stability radius than $\mathcal{S}_1$, the ratio $T_{\min}(\mathcal{S}_2)/T_{\min}(\mathcal{S}_1)$ grows polynomially in $\omega_c$.

## 2. Application to Mechanical Kinematics
For $r = 4$ rigid-body mechanical systems (position $p$, velocity $v$, attitude $\phi$, angular rate $\omega$):
- **Black-box class $\mathcal{S}_{\mathrm{BB}}$:** Allows unknown entries in row $k = 0$ ($\dot{p} = v + \varepsilon \omega$), giving $T_{\min}(\mathcal{S}_{\mathrm{BB}}) = \Omega(\omega_c^4)$.
- **Kinematics-preserving class $\mathcal{S}_{\mathrm{KP}} \subset \mathcal{S}_{\mathrm{BB}}$:** Enforces exact kinematic sparsity $[A]_{0,\cdot} = e_1^T$ (known zero entries in row $0$), restricting perturbations to $k \ge 1$ and reducing the minimax bound to $T_{\min}(\mathcal{S}_{\mathrm{KP}}) = \Omega(\omega_c^2)$.
Thus, hardcoding exact kinematics provides a provable $\Theta(\omega_c^2)$ reduction in required experimental information.
