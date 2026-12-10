# Theorem source map and initial consistency audit

## Source locations

The historical Git repository's `theory/information_boundary.md` is an
explicit candidate/requirements note. It says the information boundary's
functional form is not yet established. The historical Antigrav tree contains
a more developed mathematical programme, preserved without edits in
[`research/source_archive`](../../research/source_archive/README.md):

- `research/source_archive/phase8_fundamental_limits/main_theorem.md`
- `research/source_archive/phase8_fundamental_limits/complete_proof.md`
- `research/source_archive/phase8_fundamental_limits/final_research_verdict.md`
- `research/source_archive/phase9_mathematical_establishment/complete_theorem_collection.md`
- `research/source_archive/phase9_mathematical_establishment/deterministic_theorem_audit.md`
- `research/source_archive/phase9_mathematical_establishment/information_lower_bound_audit.md`
- `research/source_archive/phase9_mathematical_establishment/independent_red_team_review.md`
- `research/source_archive/phase9_mathematical_establishment/computational_verification.py`

The reports contain claims of proofs, computational verification, sharpness,
and novelty. Those are source claims, not independently established by this
execution. Source provenance and copy checks are recorded in the archive
README and checksum list.

## Concrete boundary discrepancy

The archived Phase VIII `main_theorem.md`, Part 1, says strict instability
`alpha(A2 - B0 K) > 0` holds whenever epsilon is greater than or equal to its
threshold. For the allowed case `k = r - 2`, the threshold is exactly 1.
The archived Phase IX `final_research_verdict.md` separately states that at equality for
`k = r - 2`, `alpha = 0`, i.e. marginal stability. These statements disagree
at the equality boundary. The strict `>` claim therefore cannot be accepted
as written for all parameter cases until the determinant/Routh argument and
the theorem's stability convention are checked from the proof.

This is a counterexample to the equality-inclusive claim as written, not to a
corrected strict-inequality version. The exact system matrices, sign convention,
definition of spectral abscissa, and whether the boundary is included must be
reconciled before any simulator experiment is described as theorem evidence.

The stated canonical matrices were then evaluated independently with exact
rational arithmetic in `scripts/verify_phase8_boundary_r2.py`. For `r=2`,
`k=0`, `omega_c=1`, and `K=[1,2]`, the unperturbed polynomial is
`(s+1)^2`. At the stated threshold `epsilon=1`, the perturbed polynomial is
`s^2+2s`, with eigenvalues `{0,-2}`. At `epsilon=1.01`, the determinant is
negative and there is a positive real eigenvalue. This confirms the equality
discrepancy for the explicitly stated case, while leaving the theorem's other
claims unaudited.

## Independent proof-review findings

The following points were checked against the named Antigrav source files by
an independent mathematical reviewer and then verified against those files.
They are audit findings; they do not amount to an independent proof of the
full information lower bound.

1. **Phase IX equality argument, `deterministic_theorem_audit.md`, §2.** The
   stated claim that neighbouring coefficients remain positive is false for
   every relevant parameter choice. For `r=4`, `k=1`, unit bandwidth and
   repeated poles at `-1`, the threshold is 4 and the perturbation identity
   gives `p(s) = s^4 + 4s^3 - 10s^2 + 1`. The coefficient of `s^2` is `-10`,
   not positive. Exact evaluations give `p(0.3)=2161/10000 > 0` and
   `p(0.4)=-199/625 < 0`, establishing a positive real root in this case.
   Reproduction: `python3 scripts/verify_phase9_equality_r4_k1.py`. The
   neighbouring-coefficient rationale needs replacement; this example does
   not refute the strict-instability conclusion for this case.
2. **Novikov condition, `information_lower_bound_audit.md`, §1.** The source
   says finite expected integrated state energy alone supplies Novikov's
   exponential-integrability condition. A finite first moment does not in
   general imply a finite exponential moment. The KL result may be recoverable
   with additional growth, localisation or martingale conditions, but those
   conditions and the policy-induced SDE existence assumptions require a
   separate proof.
3. **Discrete-time statement, `formal_definitions.md`, item 6 and
   `main_theorem.md`.** The displayed discrete dynamics use forward Euler,
   whose closed-loop state matrix is `I + dt(A-BK)`. Continuous-time spectral
   abscissa `alpha(A-BK) <= -omega_c` alone does not ensure this matrix has
   spectral radius below one at an arbitrary time step. The discrete-time
   claim needs its own stability criterion and step-size restrictions.
4. **Quadrotor correspondence, `main_theorem.md`, structural-knowledge
   corollary.** The mathematical result is for a scalar, single-input
   integrator chain. No state/input transformation or theorem-assumption
   correspondence was found that establishes its application to a nonlinear,
   underactuated, multi-input 6-DoF quadrotor. Treat the corollary as a
   motivation until that mapping is derived and checked.
5. **Editorial and scope points.** `complete_proof.md` first gives an incorrect
   elementary-symmetric-polynomial index and then corrects it inline. The
   correction needs to be stated cleanly in a reviewed proof. The
   `complete_theorem_collection.md` order claim for `j <= k` is labelled by an
   asymptotic `Omega` threshold without a complete derivation in the inspected
   text. These claims remain unverified.

## Numerical evidence beyond the r=2 boundary

The exact-rational script `scripts/verify_phase8_boundary_r2.py` checks the
Phase VIII equality case. The separate script
`scripts/verify_phase9_equality_r4_k1.py` checks a Phase IX coefficient
assertion and locates a positive root by a sign change. Both are exact
algebraic/numerical checks of selected cases; neither is a general proof.

## Current evidence classification

- Source statements and proof files: **located**.
- Independent proof audit: **partial; multiple proof gaps are recorded above**.
- Selected exact-rational scripts rerun: **completed for two boundary cases**;
  the wider verification suite remains to be audited.
- Physical UAV applicability: **not established**.
- Experimental support from the new telemetry milestone: **none**.
- Next verification: compare the exact boundary calculation against Phase IX's
derivation and audit neighbouring cases before revising any theorem text.

The archived verifier scripts have not all been rerun. Their embedded output
is historical evidence only; only commands and results recorded above and in
the execution registers count as rerun verification.
