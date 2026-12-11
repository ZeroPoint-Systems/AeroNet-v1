# Independent AN-T4 audit

**Date:** 2026-12-11
**Status:** Conditional algebraic result and numerical identity checks; the polynomial structural advantage is not established generally.
**Record:** ASJ

## Correctly dimensioned statement

For state dimension `n`, input dimension `m`, and a joint state-input vector
`z=[x;u]`, let `Sigma_z` be its covariance, `Sigma_w` the positive-definite
diffusion covariance, and `Delta_AB=[Delta_A Delta_B]` an `n x (n+m)` drift
perturbation. The instantaneous Gaussian drift information is

`I(Delta_AB)=tr(Sigma_w^(-1) Delta_AB Sigma_z Delta_AB^T)`.

Under the same non-anticipating observation policy, a common well-posed
diffusion model and suitable change-of-measure assumptions, the path KL over
time `T` is bounded by `T I / 2` when the covariance bound is uniform over the
observation horizon. A two-point non-co-stabilisation argument then gives a
lower bound proportional to `log(1/(4 delta))/inf_D I`.

For nested model classes `S1 subseteq S2`, if the nominal system, controller
class, observation operator, excitation policy, noise covariance and joint
covariance are held fixed, then `D(S1) subseteq D(S2)`. Hence
`inf_D(S2) I <= inf_D(S1) I`; reciprocation gives the non-strict ordering of
the stated lower-bound proxies. If the infimum is zero, the proxy is
infinite; empty-set and zero-information cases need explicit conventions.

## Coordinate invariance

Under an invertible state change `x'=T x` with input coordinates unchanged,
let `P=diag(T,I_m)`. Transform
`Delta_AB'=T Delta_AB P^(-1)`, `Sigma_z'=P Sigma_z P^T`, and
`Sigma_w'=T Sigma_w T^T`. Then

`Delta_AB' Sigma_z' Delta_AB'^T = T Delta_AB Sigma_z Delta_AB^T T^T`,

and cyclic invariance of trace gives
`tr(Sigma_w'^(-1) Delta_AB' Sigma_z' Delta_AB'^T)=I(Delta_AB)`.

This depends on transforming all matrices and covariances consistently. A
formula that holds `Sigma_w` or `Sigma_z` numerically fixed while changing
state coordinates is not coordinate invariant. The source notation
`Sigma_xu` must mean the covariance of the augmented vector `[x;u]` for the
displayed product to be dimensionally defined.

## Numerical checks

The independent checker evaluated 240 random cases over state dimensions
2, 4 and 8, two input dimensions, and invertible transforms with target
condition numbers 1, 10, 100 and 1,000. The maximum relative trace-invariance
error was `3.11e-9`; no finite-set nested-ordering violation occurred. These
are numerical checks of the algebra and implementation, not a proof of the
theorem or a physical model.

Configuration, raw rows, summary, plot and checksums are in
`outputs/theorem_verification/an_t4/`; generator:
`research/theorem_verification/an_t4_invariance_check.py`.

## Structural `Theta` claim and counterexample to the inference

The monotonicity result alone only gives a non-strict ordering. It does not
give a strict ratio or a power of bandwidth. A strictly smaller stability
radius at each bandwidth can differ by a constant factor; the resulting
information lower-bound proxies can then differ only by a constant factor.
Polynomial scaling needs quantified bandwidth dependence of the admissible
perturbation sets and the information metric, and a matching upper bound for
the enlarged structural class. The repository records such an upper-bound
argument only for a one-parameter family under excitation assumptions. The
general multi-parameter kinematics-preserving `Theta(omega_c^2)` advantage is
therefore not established by AN-T4 as stated.

As an explicit counterexample to deriving a polynomial ratio from strict
ordering alone, let the two infimum information rates be
`I1(omega_c)=omega_c^(-2)` and
`I2(omega_c)=0.5 omega_c^(-2)`. The second is strictly smaller at every
bandwidth, while the reciprocal lower-bound proxies have ratio exactly 2 for
all bandwidths. This scalar example is a counterexample to the logical
inference from strict inequality alone; it is not claimed as a constructed
aircraft model.

The ordering also need not persist if expanding a model class changes the
admissible observation policy or excitation covariance: then `Sigma_z` is
class-dependent and `D(S1) subseteq D(S2)` alone does not order the two
infima. Any aerospace use must specify the dimensional state scaling,
noise covariance, input/state covariance, controller set and policy class.

This audit makes no novelty claim and supplies no aircraft validation.
