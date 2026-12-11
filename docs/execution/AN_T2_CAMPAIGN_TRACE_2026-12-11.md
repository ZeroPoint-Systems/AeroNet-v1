# AN-T2 campaign trace and register update

**Date:** 2026-12-11
**Record:** ASJ

This addendum records the campaign in `AN_T2_PROBABILITY_CAMPAIGN_2026-12-11.md`
without changing the pre-existing shared execution registers.

## Traceability

| Requirement | Implementation | Experiment | Evidence | Status |
|---|---|---|---|---|
| AN-T2 numerical probability check | Conditional likelihood ratio in the reduced common-policy SDE | 24 cases; 5,000 trajectories per hypothesis per case; 256 steps | `research/theorem_verification/an_t2_probability_campaign.py`; `outputs/theorem_an_t2_probability/` | Simulated and reproducible for this reduced model; theorem proof remains open |
| Confidence and probability accounting | Two-sided Wilson intervals with Bonferroni allocation; equal-prior error and evaluated BH lower bound | 24 case-level checks | `summary.csv` and campaign report | Numerical compatibility observed; no universal probability guarantee |
| Failure provenance | Failed initial Python runtime retained | NumPy DLL import failure before any trial | `outputs/theorem_an_t2_probability/failed_attempts.txt` | Preserved |

## Theorem register delta

- **AN-T2:** The Girsanov/Le Cam lower-bound argument remains conditional on
  well-posedness and change-of-measure assumptions documented in the theorem
  source map and localisation note.
- **Numerical evidence added:** reduced-model Monte Carlo compatibility check
  with a single OU policy and conditional Gaussian likelihood ratio.
- **Counterexamples / unresolved assumptions:** the simulation does not test
  arbitrary adapted policies, non-explosive SDE existence across the theorem's
  entire class, aircraft dynamics, or a communication-constrained controller.
- **Independent replication:** not yet completed.

## Defect and validation status

Open item: execute time-step convergence and a second independent likelihood
implementation, then extend the policy and state-energy families. Do not mark
AN-T2 theorem verification complete from these results.

Validation actions recorded: Python 3.14 byte-compilation passed; campaign
rerun passed; output checksum verification passed with six data-file entries
and zero mismatches; exact AN-T1 boundary script still passed after the
campaign. The initial Anaconda runtime attempt failed and is retained as a
failure record. A full secondary-tree Python suite ran 101 tests: 95 passed,
6 failed. Five failures share a NumPy 2.3 compatibility defect in
`python/aeronet_verify/sde.py` (`getattr(np, "trapezoid", np.trapz)` evaluates
the removed fallback eagerly), and one fails because the test expects nested
`result` data while `python/aeronet_verify/campaign.py` currently writes the
result fields flat. The separate `tests/test_verify_core.py` also directly
calls removed `np.trapz`. The secondary Downloads tree has no Git metadata, so
these defects are recorded but cannot be committed or pushed from that tree;
the primary repository does not contain those exact modules. They remain open
for a versioned integration/fix milestone rather than being silently
relabelled as passed.
