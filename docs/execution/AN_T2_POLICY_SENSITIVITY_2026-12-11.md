# AN-T2 policy and resolution sensitivity campaign

**Date:** 2026-12-11
**Status:** Reduced-model simulation; not theorem proof or aerospace validation.
**Record:** ASJ

The first AN-T2 probability campaign used one OU policy. This follow-up varied
the OU centre (5 or 10), reversion rate (0.5 or 2), diffusion scale (0.5 or
1), and quadrature resolution (128 or 512 steps). It used `r=4`, `k=1`,
`omega_c=2`, `delta=0.05`, horizon factors 0.5/1/2, and 3,000 paths under
each hypothesis in each case: 48 cases and 288,000 total paths. The estimator,
likelihood-ratio decision and sufficient-horizon construction are the same as
in the base campaign.

Command:

```text
/mnt/c/Python314/python.exe -B research/theorem_verification/an_t2_policy_sensitivity.py
```

Mean equal-prior errors across all policies and resolutions were 0.2652,
0.1848, and 0.1039 at horizon factors 0.5, 1, and 2. All 48 adjusted 95%
interval lower endpoints were at or above their evaluated BH lower bounds.
This supports compatibility in the reduced family; it cannot establish the
bound for arbitrary adapted policies. The sweeps change policy parameters but
remain within the same scalar OU policy family and fixed theorem indices.

The figure is generated from the 48 rows in the summary and includes the two
time resolutions, noise values, and four OU settings. Raw likelihood ratios,
energy integrals, seeds, per-case summaries, configuration and SHA-256 hashes
are in `outputs/theorem_an_t2_sensitivity/`.

## Interpretation

The decrease in empirical error with the observation horizon is consistent
with increased path information. Changing the OU mean, reversion rate, noise
and time resolution did not produce a bound violation. This campaign does not
test a flight controller, networked agents, non-OU excitation or the broad
policy class in AN-T2. A direct NumPy 1.26 run was unavailable. Time-step
effects on the expected OU energy quadrature are separately quantified in
`AN_T2_ENERGY_CONVERGENCE_2026-12-11.md`.
