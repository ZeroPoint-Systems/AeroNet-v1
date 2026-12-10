# AeroNet2

This package simulates linear Gaussian state estimation with multiple agents, lossy and delayed communication, event policies and information or covariance fusion. It is a research prototype; its results do not establish performance on a physical aircraft.

Install and test from the repository root:

```sh
python -m pip install -e './aeronet2[dev]'
PYTHONPATH=aeronet2/src python -m pytest -q aeronet2/tests
```

The package sources are in `src/aeronet2/`; seeded experiment runners and their saved results are in `experiments/` and `results/`. The UDP loopback program tests software messaging only. No hardware validation is recorded. Research hypotheses, planned confirmatory work and limits are in `docs/` and `results/RESULTS.md`.
