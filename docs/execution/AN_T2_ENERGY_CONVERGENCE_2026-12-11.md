# AN-T2 path-energy integration convergence

**Date:** 2026-12-11
**Status:** Simulated numerical verification of the reduced OU energy integral.
**Record:** ASJ

The probability campaign estimates `integral(x_last^2 dt)` by trapezoidal
quadrature along exact OU transitions. This follow-up compares that operation
with the analytic expected integral for `T=2 s`, `centre=10`, `sigma=1`, and
`lambda=1`. It uses 10,000 independent paths at each of 32, 64, 128, 256, and
512 steps. Exact OU transition sampling is retained; only the path integral is
quadrature-based.

Command:

```text
/mnt/c/Python314/python.exe -B research/theorem_verification/an_t2_energy_convergence.py
```

The analytic expectation is 200.7545789097. The exact expected trapezoid has
relative biases `-1.5914e-6`, `-3.9792e-7`, `-9.9485e-8`, `-2.4872e-8`, and
`-6.2179e-9` as the step count doubles. The fourfold reduction is consistent
with second-order trapezoidal quadrature. All five Monte Carlo 95% intervals
contained the analytic expectation; the largest observed sample-mean relative
offset was 0.001255. The simulation noise does not resolve this small
quadrature bias, so the deterministic expected-quadrature comparison is the
convergence result; the Monte Carlo intervals are a sampling check.

Raw aggregate observations, configuration, a PNG/PDF plot, and a checksum
manifest are in `outputs/theorem_an_t2_probability/convergence/`. This verifies
only the OU energy integration used in the reduced probability experiment. It
does not verify a full AeroNet theorem or aerospace dynamics.
