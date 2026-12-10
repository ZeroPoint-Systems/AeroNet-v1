# Phase VIII Part III — Theorem Selection Report (`theorem_selection.md`)

## Comparison Matrix

| Criterion | Candidate A (Info–$\nu$-Gap) | Candidate B (ID vs. Safety) | Candidate C (Kreiss–Le Cam) | Candidate D (Informativity Duality) | Candidate E (Structural Gain) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Mathematical Novelty** | **Highest** (0 prior papers) | Low (close to Ziemann 2024) | Medium | Low (reformulates van Waarde 2020) | High (as corollary of A) |
| **Generality** | **Universal** (all LTI MIMO, coord-free) | Narrow | Narrow (fails for normal poles near $i\mathbb{R}$) | Narrow (QMI noise) | Mechanical $r$-chains |
| **Depth & Elegance** | **Unifies Info Geo & Feedback Geo** | Moderate | Moderate | Algebraic | High |
| **Proof Feasibility** | **High** (Le Cam + Vinnicombe) | Counterexample kills static form | Counterexample kills general form | Medium | High (via A) |
| **Physical Relevance** | **Direct** (aerospace & robotics) | High | Moderate | Moderate | **Direct** (NeuroBEM/PINNs) |

## Decision: Select **Candidate A — The Information–$\nu$-Gap Minimax Theorem** (with Candidate E as a Structural Corollary)

### Justification
1. **Unprecedented Bridge:** Prior-art search confirms **no existing work** connects Fisher-Rao / KL information geometry to Vinnicombe's $\nu$-gap metric $\delta_\nu(P_1, P_2)$.
2. **Complete Coordinate & Reparameterization Invariance:** Unlike Phase VII's row-wise stability radii (which broke under derivative-mixing $T \in \mathrm{GL}_n(\mathbb{R})$), **both** KL divergence / Fisher-Rao metric $F(\theta)$ and Vinnicombe's $\nu$-gap metric $\delta_\nu(P_1, P_2)$ (and its Riemannian tensor $G_\nu(\theta)$) are **100% invariant under all invertible state-space coordinate transformations**.
3. **Unifies Existing Lower Bounds:** Tsiamis & Matni (COLT 2022) and Zeng et al. (CDC 2023) appear as special cases where two plants have exponentially small KL divergence yet non-zero $\nu$-gap relative to $b_{\mathrm{opt}}(P)$.
4. **Subsumes Candidate E:** Evaluating $\lambda_{\max}(F^{-1} G_\nu)$ on a physics-constrained submanifold $\mathcal{M}_{\mathrm{KP}} \subset \mathcal{M}_{\mathrm{BB}}$ rigorously quantifies the sample-complexity advantage of physics-informed models.

### Explicit Scope Restriction (Addressing Counterexample 9 of Candidate A)
To ensure mathematical rigor, the theorem is stated explicitly for **LTI feedback controllers $C$** (since nonlinear/time-varying adaptive controllers are not constrained by LTI $\nu$-gap co-stabilizability).
