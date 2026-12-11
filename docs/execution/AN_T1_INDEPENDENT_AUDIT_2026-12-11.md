# Independent AN-T1 audit

**Date:** 2026-12-11
**Status:** Algebraic audit with exact repeated-pole parameter checks; theorem-wide specialist review remains open.
**Record:** ASJ

## Formal scope

Let `A0` be the order-`r` upper-shift integrator chain, `B0=e_(r-1)`, and
`K` a real static state-feedback gain. Suppose
`Acl=A0-B0 K` has characteristic polynomial
`p(s)=s^r+sum_(m=0)^(r-1) k_m s^m` and every closed-loop pole has real part
at most `-omega_c`. For the single-entry perturbation
`A2=A0-epsilon e_k e_j^T`, the audited upper-triangular claim is for
`0<=k<j<=r-1` and `epsilon>=0`.

## Derivation

The companion resolvent and matrix determinant lemma give, for `j>k`,

`det(sI-(Acl-epsilon e_k e_j^T))`
`= p(s) - epsilon sum_(m=0)^k k_m s^(j-1-k+m)`.

Thus the coefficient of degree `q=j-1-k` is
`k_q-epsilon k_0`. The Hurwitz pole condition implies all `k_m>0`, and

`k_q/k_0 = e_q(1/(-lambda_1),...,1/(-lambda_r))`
`<= binom(r,q) omega_c^(-q)`

by the triangle inequality and `|lambda_i|>=omega_c`. At or above this
threshold the selected coefficient is non-positive. For `q>=1`, the remaining
coefficient argument must also rule out the all-imaginary-axis case; the
positive unchanged `s^(r-1)` coefficient and positive constant term exclude
that parity pattern. The corrected source audit gives the fuller coefficient
argument. For `q=0` at equality, the constant term vanishes, producing a zero
root. Therefore the universal conclusion is “not strictly Hurwitz” at the
threshold, not strict positive spectral abscissa in every boundary case.

The Vieta–Routh value is sufficient, not generally the exact destabilising
threshold. Equality in the Vieta coefficient bound requires all nominal poles
at `-omega_c`; exact critical thresholds depend on the full Routh–Hurwitz
minors. For `j=k+1`, the threshold is one and equality is marginal. The
information lower-bound event separation can still hold there because
bandwidth certification requires `alpha<=-omega_c<0` for both models.

## Independent numerical verification

The versioned checker uses exact SymPy real-root isolation on leading
Routh–Hurwitz minors for the repeated-pole companion family, orders 2–6,
all 35 upper-triangular `(k,j)` pairs, and bandwidths 0.5, 1, and 2. It
recorded 105 exact-root cases. The exact threshold/Vieta ratio ranged from
0.03027 to 1.0. Fitted log-threshold slopes versus bandwidth matched the
predicted `-(j-1-k)` to a maximum absolute residual of `1.78e-15` in this
scaled repeated-pole family.

This parameter study verifies the computation and conservatism of the
sufficient threshold for these companion matrices. It does not establish the
all-gains theorem by numerical sampling. The proof is the resolvent, Vieta and
Routh coefficient argument above. It does not cover arbitrary multi-entry
perturbations: coefficient cancellations are possible, as the source's
multi-entry note acknowledges. Nor does it establish correspondence between a
derivative-chain state model and a six-degree-of-freedom aircraft without a
coordinate and unit mapping.

Generator: `research/theorem_verification/an_t1_threshold_sensitivity.py`.
Raw exact roots and configurations are under
`outputs/theorem_verification/an_t1_threshold_sensitivity/`.
