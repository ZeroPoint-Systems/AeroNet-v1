# Gate-G3 independent falsification audit

**Date:** 2026-12-11
**Status:** Selected eigenvalue-sensitivity and bandwidth scripts rerun; Gate-G3 is a collection of exploratory tests, not one theorem.
**Record:** ASJ

## Claim under examination

The audited claim is that eigenvalue perturbation near a repeated defective
pole can scale as `epsilon^(1/r)`, whereas a simple eigenvalue has first-order
`O(epsilon)` sensitivity. This is local matrix sensitivity. It is not, by
itself, a claim about learned aircraft models, closed-loop flight stability,
or an AeroNet estimator.

For a Jordan block `J=-2I+N` with the closing perturbation
`E=e_(r-1)e_0^T`, the characteristic equation is
`(lambda+2)^r=epsilon`, so the rightmost real shift is exactly
`epsilon^(1/r)`. For the same defective block with `E=e_0e_0^T`, the
rightmost eigenvalue moves by exactly `epsilon`. For a diagonal matrix with
distinct poles and a dense perturbation whose diagonal entries are non-zero,
simple-eigenvalue perturbation theory gives a linear leading response.

## Executed checks

The original `gate_g3_toy.py` and `gate_g3_lqr_scaling.py` were run with
Python 3.14.2, NumPy 2.4.1 and SciPy from the installed Windows Python
environment. Captured output is in
`outputs/theorem_verification/gate_g3/`.

The original toy script reported the expected `1/r` slopes for its repeated
poles in orders 2–4. Its order-4 distinct-pole case had negative abscissa
shifts for the first four perturbation magnitudes, then positive shifts. The
script fits `log(max(shift, 1e-16))`; clipping negative shifts to a positive
floor invalidates the reported low/high slopes (`-0.000` and `7.949`) as a
log-sensitivity estimate. The underlying distinct-eigenvalue first-order
claim is still supported by analytic perturbation theory, but that particular
numerical fit is not evidence for it.

The independent versioned experiment uses explicit matrix families and
positive spectral-abscissa shifts over orders 2–6 and eight perturbation
magnitudes. At order 4 the fitted slopes were 0.2500 for the defective
closing direction, 1.0000 for a diagonal direction on the same defective
matrix, and 1.0000 for distinct simple poles. Across orders, the closing
direction slopes were 0.5, 0.3333, 0.25, 0.2 and 0.1667. This shows the
fractional exponent depends on the perturbation direction as well as
defectiveness; “repeated poles imply `epsilon^(1/r)` for every perturbation”
would be false.

The LQR scaling script yielded row-radius slopes close to `k-(r-2)` for the
one reported LQR family: for `r=3`, `[-0.966, 0.019, 1.017]`; for `r=4`,
`[-1.978, -0.976, 0.014, 1.017]`. Its frequency search is a finite grid and
the run covers only a specific LQR weighting. It does not establish a
controller-agnostic theorem. The toy script's real projection of a complex
singular-vector perturbation is not generally the true real stability-radius
direction.

Reproducible independent experiment:
`research/theorem_verification/gate_g3_sensitivity_audit.py`; data, configuration,
slopes, plot and checksums are under
`outputs/theorem_verification/gate_g3/independent_sensitivity/`.

## Limits and next checks

This audit does not rerun every Gate-G3 FIM, planar quadrotor, black-box versus
physics-informed model, or learning-ablation script. Their prior recorded
negative results remain material and are not superseded by this matrix test.
No novelty claim follows from the calculation; simple-eigenvalue perturbation
and Jordan-block root splitting are established linear algebra. No physical
aircraft experiment is represented here.
