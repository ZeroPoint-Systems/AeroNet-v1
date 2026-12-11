# Independent AN-T2 probability-bound audit

**Date:** 2026-12-11
**Status:** Independent derivation and scoped numerical audit; theorem-wide proof remains conditional.
**Record:** ASJ

## Statement and assumptions

Consider `H0: dX=(A0 X+B u)dt+sigma dW` and
`H1: dX=(A0 X-epsilon e_k e_(r-1)^T X+B u)dt+sigma dW`, with the same
initial law, same known input matrix, isotropic full-rank diffusion
`sigma I`, and the same non-anticipating policy mapping state histories to
inputs. Assume both controlled laws exist uniquely over `[0,T]`, are
non-explosive, and satisfy the change-of-measure conditions needed for the
stated path-space relative entropy. The data policy is constrained under H0 by
`E0 integral(X_(r-1)^2 dt) <= T v^2`.

The synthesis rule returns one static gain `K` from the observed path. If the
two model-specific successful-output sets are disjoint, that rule induces a
test between H0 and H1. Equal priors are needed for the displayed Bayes-error
interpretation. A minimax PAC guarantee with failure probability at most
`delta` implies this induced test has average error at most `delta`.

## Independent derivation

The drift difference is `b0(x,u)-b1(x,u)=epsilon e_k x_(r-1)`. With common
diffusion covariance `sigma^2 I`, the Girsanov path relative entropy in the
H0-to-H1 direction is

`KL(P0||P1) = (1/(2 sigma^2)) E0 integral ||epsilon e_k X_(r-1)||^2 dt`
`= epsilon^2/(2 sigma^2) E0 integral X_(r-1)^2 dt`
`<= epsilon^2 T v^2/(2 sigma^2)`.

For any test, the sum of its two error probabilities is at least
`(1/2) exp(-KL(P0||P1))` by Bretagnolle–Huber. Equal-prior error is half that
sum, hence at least `(1/4) exp(-KL)`. Disjoint successful-output sets make
the estimator's worst-case synthesis failure no smaller than this induced
testing error. Requiring worst-case failure `<= delta`, with `delta<1/4`,
therefore requires `KL >= log(1/(4 delta))`. Substituting the energy upper
bound gives

`T v^2 >= 2 sigma^2 log(1/(4 delta)) / epsilon^2`.

For the threshold
`epsilon=binom(r,r-2-k) omega_c^(-(r-2-k))`, this becomes

`T v^2 >= 2 sigma^2 log(1/(4 delta)) omega_c^(2(r-2-k)) /
 binom(r,r-2-k)^2`.

The dimensions are consistent for this abstract SDE when all state components
share a common unit (or have first been nondimensionalised): `epsilon` has
inverse-time units, `sigma` has state per square-root-time units, and `v^2`
has state-squared units. In a physical derivative chain, position, velocity,
and higher derivatives do not share units. The isotropic covariance
`sigma^2 I` is then not dimensionally physical without coordinate
normalisation; a dimensional aerospace application needs a correctly scaled
full-rank covariance and a transformed energy metric. The theorem alone does
not specify that mapping.

## Probability and numerical audit

The likelihood-ratio sign convention in `aeronet_verify.lrt` is
`log(dP1/dP0)`: under H0, positive values are false alarms; under H1,
non-positive values are misses. The two random streams include hypothesis in
their seed keys. The sampled-data simulator uses exact Van Loan transitions
for each linear SDE. The discrete observation KL is computed in both
directions; the minimum is used for the weaker of the two valid BH bounds.
Data processing ensures sampled-path KL cannot exceed full continuous-path
KL when the latter is defined.

The probability campaign in `outputs/theorem_an_t2_probability/` is a
different reduced simulation: the informative OU coordinate is independent
of the perturbed Brownian coordinate under its selected policy, and the
conditional LLR is normal with mean `+I` under H1, `-I` under H0, and variance
`2I`, where `I=epsilon^2 integral(X_last^2 dt)/(2 sigma^2)`. The raw path
energy is approximated by a trapezoid rule. Exact OU transition and expected
quadrature calculations show deterministic relative quadrature bias falling
from `-1.5914e-6` at 32 steps to `-6.2179e-9` at 512 steps. This establishes
convergence of that reduced energy integration, not of the full theorem.

Across the original 24 reduced-model cases, the empirical equal-prior error
was 0.2157 on average. Mean errors at horizon factors 0.5, 1, and 2 were
0.2906, 0.2192, and 0.1374. The evaluated BH lower bounds ranged from 0.01 to
0.1581; empirical errors were 1.99 to 10.72 times those bounds. The bound is
therefore compatible with these observations but conservative in this design.
When KL grows, `(1/4) exp(-KL)` tends rapidly to zero and becomes practically
uninformative. No simulated case was a counterexample to the inequality.

A longer-horizon tightness run used 20,000 paths per hypothesis at factors
1, 2, 5, 10 and 20. Errors were respectively 0.184725, 0.102700, 0.022475,
0.002050 and 0.000075. Their Bonferroni 95% intervals were
`[0.17865,0.19095]`, `[0.09799,0.10761]`, `[0.02024,0.02495]`,
`[0.00145,0.00290]`, and `[0.0000153,0.0003858]`. The corresponding BH
bounds were `0.05`, `0.01`, `8e-5`, `2.56e-8`, and `2.62e-15`. At factor 20
only three errors were observed in 40,000 trials; the interval is consequently
wide, but even its lower endpoint is many orders above the bound. This is
evidence of looseness in this policy and horizon regime, not a counterexample
to the inequality.

Generator and raw data are in
`research/theorem_verification/an_t2_bound_tightness.py` and
`outputs/theorem_an_t2_bound_tightness/`.

## Counterexample and proof limitations

The associated deterministic AN-T1 claim that the perturbation is strictly
unstable at equality is false for adjacent indices (`k=r-2`, threshold
`epsilon=1`): the perturbed polynomial has a zero root and spectral abscissa
zero. This does not itself defeat the AN-T2 event separation, because the
certified success condition is `alpha <= -omega_c < 0`; a marginal system
cannot be in that success set. For other indices, a theorem-wide audit of the
coefficient argument is recorded in `docs/execution/THEOREM_SOURCE_MAP.md`.

The broad policy definition allows any adapted policy but only bounds the
first moment of integrated state energy. That moment condition alone does not
establish Novikov's exponential condition. The entropy identity needs a
separate localisation/weak-uniqueness/non-explosion argument or stronger
conditions on the policy. The source's unrestricted statement therefore
remains conditional. No numerical simulation repairs that proof gap.

The source's Euler discrete-time statement is a separate model. A continuous
time theorem does not automatically imply the same spectral or information
claim for forward Euler at arbitrary step size. It needs its own step-size
conditions and proof.

## Probability campaign correction

The first implementation pooled false alarms and misses into one exact
binomial interval. Since their probabilities can differ, that interval did
not have its advertised exact coverage. The canonical LRT now builds separate
Clopper–Pearson intervals at `alpha/2` and averages the endpoints, giving a
Bonferroni simultaneous interval for equal-prior error. The full canonical
Python suite after this correction is recorded in
`docs/execution/SECONDARY_SUITE_RESOLUTION_2026-12-11.md`.
