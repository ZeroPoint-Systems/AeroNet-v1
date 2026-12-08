# Theorem source map and initial consistency audit

## Source locations

The historical Git repository's `theory/information_boundary.md` is an
explicit candidate/requirements note. It says the information boundary's
functional form is not yet established. The Antigrav source tree contains a
more developed mathematical programme:

- `research/phase8_fundamental_limits/main_theorem.md`
- `research/phase8_fundamental_limits/complete_proof.md`
- `research/phase8_fundamental_limits/final_research_verdict.md`
- `research/phase9_mathematical_establishment/complete_theorem_collection.md`
- `research/phase9_mathematical_establishment/deterministic_theorem_audit.md`
- `research/phase9_mathematical_establishment/information_lower_bound_audit.md`
- `research/phase9_mathematical_establishment/independent_red_team_review.md`
- `research/phase9_mathematical_establishment/computational_verification.py`

The reports contain claims of proofs, computational verification, sharpness,
and novelty. Those are source claims, not independently established by this
execution.

## Concrete boundary discrepancy to resolve

Antigrav `research/phase8_fundamental_limits/main_theorem.md`, Part 1, says strict instability
`alpha(A2 - B0 K) > 0` holds whenever epsilon is greater than or equal to its
threshold. For the allowed case `k = r - 2`, the threshold is exactly 1.
Antigrav `research/phase9_mathematical_establishment/final_research_verdict.md` separately states that at equality for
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

## Current evidence classification

- Source statements and proof files: **located**.
- Independent proof audit: **not completed**.
- Symbolic/numerical scripts rerun from a clean environment: **not completed**.
- Physical UAV applicability: **not established**.
- Experimental support from the new telemetry milestone: **none**.
- Next verification: compare the exact boundary calculation against Phase IX's
  derivation and audit neighbouring cases before revising any theorem text.
