# Archived theorem rerun

This run evaluates selected routines from the recovered Phase VIII and IX scripts; it does not certify their theorem claims. It checks 56 finite parameter configurations, selected controller optimisations, synthetic Gaussian error calculations and a coordinate-transform case. The assumed Gaussian errors are not trajectory-based identification, and optimisation is numerical rather than exhaustive. No physical experiment was run.

To repeat with NumPy and SciPy installed:

```sh
python scripts/reverify_archived_theorems.py --phase both --output /tmp/aeronet-theorem-rerun
```

Several Phase VIII margins are below the stated coefficient bounds. This is consistent with an upper-bound interpretation but does not establish sharpness. Phase IX proof gaps remain. Use a new output directory for each run.

ASJ
