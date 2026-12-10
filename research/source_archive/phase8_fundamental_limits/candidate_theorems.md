# Phase VIII Part III — Five Candidate Discoveries (`candidate_theorems.md`)

## Candidate A: The Information–$\nu$-Gap Minimax Theorem (Fisher-Rao $\leftrightarrow$ Feedback Graph Geometry)
1. **Precise Mathematical Question:** What is the fundamental, coordinate-invariant information-theoretic lower bound on the number of noisy observations $N$ required by *any* data-driven controller-synthesis algorithm to guarantee a closed-loop stability margin $b_{P,C} \ge b_0$ across an unknown model class $\mathcal{P}$?
2. **Proposed Theorem:**
   - *(Global Form)* For any model class $\mathcal{P}$, observation protocol with per-step KL divergence $D_{\mathrm{KL}}(\mathbb{P}_{P_1}^1 \| \mathbb{P}_{P_2}^1)$, and target margin $b_0 \in (0, 1/\sqrt{2})$, any $(\delta)$-PAC controller-synthesis algorithm requires
     $$N \ge \sup_{\substack{P_1, P_2 \in \mathcal{P} \\ \delta_\nu(P_1, P_2) > \sin(2\arcsin b_0)}} \frac{\log(1/(4\delta))}{D_{\mathrm{KL}}(\mathbb{P}_{P_1}^1 \| \mathbb{P}_{P_2}^1)}.$$
   - *(Local Differential Form)* Along any smooth identifiable manifold $P(\theta)$ with Fisher Information Matrix $F(\theta)$ and Vinnicombe Riemannian metric $G_\nu(\theta)$ ($\delta_\nu(P(\theta), P(\theta+d\theta))^2 = d\theta^T G_\nu(\theta) d\theta + o(\|d\theta\|^2)$), achieving margin $b_0$ locally requires $N = \Omega\!\big(b_0^{-2} \lambda_{\max}(F(\theta)^{-1} G_\nu(\theta))\big)$.
3. **Assumptions:** LTI plants $P \in \mathcal{P}$ with well-defined normalized coprime factorizations; LTI feedback controllers $C$; noisy observations inducing a dominated statistical model.
4. **Mathematical Mechanism:** Combines Le Cam's two-point indistinguishability lemma (KL divergence / Fisher-Rao metric) with Vinnicombe's chordal geometry on the Riemann sphere ($\min(b_{P_1,C}, b_{P_2,C}) \le \sin(\frac{1}{2}\arcsin\delta_\nu(P_1,P_2))$).
5. **Why Surprising:** Unifies two completely separate geometries—statistical information geometry (Fisher-Rao) and robust feedback graph geometry (Vinnicombe $\nu$-gap)—into a single $\mathrm{GL}_n(\mathbb{R}) \times \mathrm{GL}_p(\mathbb{R})$-invariant ratio $\lambda_{\max}(F^{-1} G_\nu)$, showing that Tsiamis–Matni (2022) and Zeng et al. (2023) are special cases of extreme Fisher-Rao/$\nu$-gap distortion.
6. **Relationship to Literature:** Prior art search confirms **zero** existing papers bridging $\delta_\nu$ to Fisher information, KL divergence, or Le Cam lower bounds.
7. **Strongest Competing Result:** Tsiamis et al. (COLT 2022) and Zeng et al. (CDC 2023), which prove exponential-in-$\kappa$ lower bounds via ad-hoc Jury-criterion pairs without a general geometric invariant.
8. **Route to Proof:** Derive the exact chordal co-stabilizability bound on the Riemann sphere for $\delta_\nu(P_1, P_2)$; apply Le Cam's inequality + chain rule for KL divergence; take the second-order Taylor expansion of $\delta_\nu^2$ to obtain $G_\nu(\theta)$.
9. **Strongest Counterexample:** (a) When $b_0$ is large relative to $b_{\mathrm{opt}}(P)$, local infinitesimal expansions fail and the global $\sup_{P_1, P_2}$ form is required; (b) adaptive/nonlinear time-varying controllers $C$ are not restricted by LTI $\nu$-gap co-stabilizability! (Must explicitly restrict to LTI controllers $C$.)
10. **Physical & Engineering Significance:** Gives a universal, coordinate-free lower bound on flight-test data requirements for any aerospace vehicle, and explains why smooth-trajectory datasets fail to certify high-bandwidth controllers.

---

## Candidate B: Fundamental Trade-off Between Identification Rate and Hard Closed-Loop Safety
1. **Precise Question:** Does acquiring Fisher information $F_T$ in poorly excited directions force a quantitative lower bound on worst-case transient or constraint violation during the experiment?
2. **Proposed Conjecture:** $\lambda_{\min}(F_T) \cdot \text{SafetyMargin}^2 \le C \cdot T$.
3. **Assumptions:** Bounded state/input safety set; unknown $(A, B)$ with stabilizing baseline $K_0$.
4. **Mechanism:** Van Trees inequality + transient excitation energy.
5. **Why Surprising:** Would formalize a dual-control uncertainty principle.
6. **Literature:** Ziemann & Sandberg (IEEE TAC 2024) proved an analogous Fisher-information vs. LQR regret bound; Schiffer & Janson (L4DC 2026) proved $\sqrt{T}$ safe LQR upper bounds.
7. **Strongest Competing Result:** Ziemann & Sandberg (2024).
8. **Route to Proof:** Van Trees + Cauchy–Schwarz on trajectory energy.
9. **Strongest Counterexample:** If a known safe baseline $K_0$ exists, one can inject arbitrarily small-amplitude excitation $\varepsilon \to 0$ over $T \propto \varepsilon^{-2}$ steps, acquiring arbitrary Fisher information $F_T$ with $\varepsilon \to 0$ safety margin loss. Thus **no time-independent impossibility** exists.
10. **Significance:** Moderate; already largely captured by Ziemann & Sandberg (2024) for regret.

---

## Candidate C: Finite-Information Lower Bound on Closed-Loop Transient Amplification (Kreiss–Le Cam Theorem)
1. **Precise Question:** Even when stabilization ($\operatorname{Re}\lambda_i < 0$) is achievable from $N$ samples, does finite information impose an unavoidable lower bound on the worst-case Kreiss constant $\mathcal{K}(A_{\mathrm{cl}})$?
2. **Proposed Conjecture:** Near the co-stabilizability boundary, any controller stabilizing both $P_1, P_2$ must exhibit $\mathcal{K}(A_{\mathrm{cl}}) \ge c / (\dots)$.
3. **Assumptions:** LTI state feedback, two plants near winding-number or chordal boundary.
4. **Mechanism:** Small stability margin $b_{P,C}$ forces large resolvent norm $\|(i\omega I - A_{\mathrm{cl}})^{-1}\|_2$, which by the Kreiss Matrix Theorem lower-bounds $\sup_{t\ge 0}\|e^{t A_{\mathrm{cl}}}\| \ge \mathcal{K}(A_{\mathrm{cl}})$.
5. **Why Surprising:** Links statistical sample complexity directly to non-normal transient overshoot, not just asymptotic eigenvalues.
6. **Literature:** Trefethen & Embree (2005) for Kreiss theorem; no finite-sample minimax version.
7. **Strongest Competing Result:** Candidate A (since $b_{P,C}^{-1}$ directly lower-bounds the closed-loop resolvent norm, making Candidate C a *corollary* of Candidate A!).
8. **Route to Proof:** Bound $\mathcal{K}(A_{\mathrm{cl}})$ from $b_{P,C}^{-1}$ via the Kreiss definition.
9. **Strongest Counterexample:** Normal closed-loop systems can have small $b_{P,C}$ (pole near $i\mathbb{R}$) with $\mathcal{K} = 1$! (High resolvent norm at $\omega^*$ only implies large Kreiss constant if $\operatorname{Re}(z)$ can be balanced, whereas a pole at $-\varepsilon$ has $\mathcal{K} = 1$ and $b \sim \varepsilon$!)
10. **Significance:** Important corollary when restricted to bounded spectral abscissa, but fails as a general standalone theorem.

---

## Candidate D: Exact Duality Between Data Informativity and Anisotropic Stability Radii
1. **Precise Question:** When is a noisy dataset $(X, U, X_+)$ uninformative for stabilization despite having arbitrarily small prediction error?
2. **Proposed Conjecture:** Matrix S-lemma feasibility in van Waarde et al. (2020) is dual to a weighted stability-radius condition.
3. **Assumptions:** Bounded-noise or quadratic-matrix-inequality uncertainty sets.
4. **Mechanism:** Semidefinite programming (SDP) duality.
5. **Why Surprising:** Connects algebraic data informativity to frequency-domain stability radii.
6. **Literature:** van Waarde et al. (IEEE TAC 2020), De Persis & Tesi (2020).
7. **Strongest Competing Result:** van Waarde et al. (2020) already gives necessary and sufficient LMI conditions.
8. **Route to Proof:** Schur complement + KYP lemma.
9. **Strongest Counterexample:** Deterministic QMI noise bounds are already tight in van Waarde et al. (2020), so dualizing them risks being an algebraic reformulation.
10. **Significance:** Incremental relative to van Waarde et al. (2020).

---

## Candidate E: Structural Knowledge Information-Gain Theorem
1. **Precise Question:** How much does knowing physical kinematics ($\dot{p} = v$) reduce the minimax sample complexity of stabilization?
2. **Proposed Theorem:** Restricting $\mathcal{P}$ from black-box $\mathcal{M}_{\mathrm{BB}}$ to kinematics-preserving $\mathcal{M}_{\mathrm{KP}}$ reduces $\lambda_{\max}(F^{-1} G_\nu)$ by $\Theta(\omega_c^2)$ (or $\Theta(g^2 \omega_c^2)$).
3. **Assumptions:** Relative-degree-$r$ mechanical systems.
4. **Mechanism:** Eliminates row-0 perturbations ($k=0$), shifting the worst-case $\nu$-gap distortion from $k=0$ to $k=1$.
5. **Why Surprising:** Quantifies the exact information-theoretic value of physics-informed priors (PINNs/NeuroBEM) over black-box models.
6. **Literature:** No formal minimax theorem comparing black-box vs. kinematics-preserving sample complexity.
7. **Strongest Competing Result:** Candidate A (Candidate E is an *application/corollary* of Candidate A applied to $\mathcal{M}_{\mathrm{KP}} \subset \mathcal{M}_{\mathrm{BB}}$!).
8. **Route to Proof:** Evaluate Candidate A's distortion $\lambda_{\max}(F^{-1} G_\nu)$ on $\mathcal{M}_{\mathrm{KP}}$ vs. $\mathcal{M}_{\mathrm{BB}}$.
9. **Strongest Counterexample:** If the physical prior itself is slightly misspecified (e.g. flexible mode), $\mathcal{M}_{\mathrm{KP}}$ can incur bias.
10. **Significance:** High engineering impact as a corollary of Candidate A.
