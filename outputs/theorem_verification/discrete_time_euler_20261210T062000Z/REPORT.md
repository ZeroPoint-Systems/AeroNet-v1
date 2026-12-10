# Forward-Euler perturbation verification

**Date:** 2026-12-10
**Evidence level:** exact symbolic identities and finite numerical checks
**Record:** ASJ

## Reproduction

From the repository root, with Python 3.12.3, NumPy 1.26.4 and SymPy 1.12:

```bash
python3 scripts/verify_discrete_time_theorem.py --output outputs/theorem_verification/discrete_time_euler_20261210T062000Z/data/verification.json
```

The captured standard output is in `logs/verification_stdout.json`. The exact
script used is retained in `source/verify_discrete_time_theorem.py` and has
the same SHA-256 as the repository script.

## Result

The verifier completed 108 combinations across orders 2–9, every permitted
perturbation row and three rational step-size/spectral-radius settings. All
108 characteristic-polynomial identities and threshold coefficient
cancellations were exact. All 108 eigenvalue checks at 1.001 times the
derived threshold had spectral radius greater than one. The `m=0` boundary
cases have the exact unit root; the other boundary spectral-radius checks
were numerical. The symbolic one-step Gaussian relative-entropy identity
and the continuous-limit factor also simplified exactly.

The counterexample with continuous poles `(-10, -10)` and step `h=0.3`
produced sampled polynomial `(z + 2)^2` and spectral radius 2. The result
shows why continuous-time decay alone does not establish forward-Euler
stability.

These checks exercise the stated integrator-chain construction. They do not
replace the general proof, establish the theorem for arbitrary systems, or
validate its correspondence with a physical quadrotor. The analytic scope
and assumptions are in
`research/theorem_verification/discrete_time_euler_correction.md`.

## Files

- `data/verification.json`: raw case-level results and aggregate counts.
- `source/verify_discrete_time_theorem.py`: exact source snapshot.
- `logs/verification_stdout.json`: captured command output.
- `SHA256SUMS`: hashes for the run files.

ASJ
