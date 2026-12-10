# Forward-Euler theorem verification rerun

**Run date:** 2026-12-10 UTC  
**Evidence level:** exact symbolic identities with finite numerical eigenvalue checks  
**Source revision:** `7c6ab624dca2006190fe6f5cda46c5b36a22d71c` plus the documented dependency metadata and README edits in this recovery review copy

## Reproduction

```sh
PYTHONPATH=/tmp/aeronet-motor-validation-deps \
  python3 scripts/verify_discrete_time_theorem.py \
  --output outputs/theorem_verification/discrete_time_euler_20261210T074029Z/data/verification.json
```

The run used Python 3.14, NumPy 2.5.5 and SymPy 1.14.0. It checked 108 exact characteristic-polynomial identities, 108 threshold coefficient cancellations and 108 numerical above-threshold spectral-radius cases for orders 2–9 across three step-size/margin settings. The Euler counterexample has continuous poles at -10 and a sampled spectral radius of 2 at a 0.3 s step.

Eigenvalue checks use floating-point arithmetic. These finite calculations do not prove the claim for all gains or systems, and do not establish a mapping to a nonlinear aircraft. The exact symbolic checks concern the implemented integrator-chain identities only.

## Files

- `data/verification.json` — per-case values and aggregate checks.
- `logs/verification_stdout.json` — command output summary.
- `source/verify_discrete_time_theorem.py` — source used for this run.
- `SHA256SUMS` — integrity hashes for the retained evidence.
