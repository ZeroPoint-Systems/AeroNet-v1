# Archived theorem-code rerun

This run executes selected numerical routines from the recovered Phase VIII
and Phase IX Antigrav scripts. It is recorded to expose the behaviour of the
historical code, not to certify its research claims.

From the repository root, with NumPy and SciPy installed:

```sh
python scripts/reverify_archived_theorems.py \
  --phase both \
  --output outputs/theorem_verification/archive-rerun
```

The output directory must not already exist. `results.json` records Python and
dependency versions; `run.log` contains the printed values. The recorded run
used Python 3.14.0, NumPy 2.5.5 and SciPy 1.18.1. The source scripts use fixed
random seeds for the sampled computations. Their optimisations remain
numerical searches, not exhaustive results.

Supplementary captured checks were run with:

```sh
python research/source_archive/phase8_fundamental_limits/verify_vieta_sympy.py
python research/source_archive/phase8_fundamental_limits/probe_candidates.py
python research/source_archive/phase8_fundamental_limits/probe_nu_gap_exact.py
python research/source_archive/phase8_fundamental_limits/check_co_stabilizability.py
```

Their console output is retained in the correspondingly named log files.

The rerun includes eigenvalue checks for 56 finite `(r, k, j)` configurations,
optimisation over selected static and dynamic controller parameterisations,
synthetic Gaussian error calculations and one coordinate-transform
invariance check. It does not implement the advertised coupled mechanical or
aeroelastic examples. Monte Carlo error grids assume a prescribed Gaussian
estimation-error distribution; they are not trajectory-based identification
experiments. The outputs are therefore exploratory numerical evidence only.

Several Phase VIII optimised margins are below the corresponding stated
coefficient bounds. This is consistent with an upper-bound interpretation,
but does not establish sharpness. The Phase IX equality audit and known proof
gaps remain applicable. No physical experiment was run.

`SHA256SUMS` covers the generated JSON and log files, not this README or the
checksum list.
