# Discrete-time correction for the bandwidth lower bound

**Date:** [DATE: 2026-12-10]
**Record:** ASJ
**Evidence level:** independently derived; exact symbolic identity checked for a finite family; numerical eigenvalue checks retained

## Scope

The Phase VIII source defines forward-Euler dynamics but evaluates controller
success with the continuous-time spectral abscissa
`alpha(A - B0 K) <= -omega_c`. This is not a discrete-time stability
criterion. Forward Euler maps a continuous eigenvalue `lambda` to
`1 + h lambda`; the modulus of this value, not the sign of `Re(lambda)` alone,
determines sampled stability.

An exact counterexample uses `r=2`, continuous closed-loop polynomial
`(s+10)^2`, and `h=3/10`. The continuous spectral abscissa is `-10`, meeting
the source's continuous criterion at `omega_c=1`, but each Euler pole is
`1 + h(-10) = -2`. The sampled system is unstable with spectral radius 2.

The result below gives a discrete-time formulation. It preserves the source
model and perturbation class but replaces the success criterion with an
explicit spectral-radius margin.

## Discrete-time deterministic statement

Let `h>0`, `0<q<1`, `m=r-2-k`, and

`F0 = I + h(A0 - B0 K)`,

`F_epsilon = F0 - h epsilon e_k e_(r-1)^T`.

Assume `rho(F0) <= q`. Then every eigenvalue `lambda_i` of
`A0-B0 K` lies in the disk centred at `-1/h` with radius `q/h`, so
`|lambda_i| >= (1-q)/h`. Its characteristic polynomial is monic Hurwitz,
with positive coefficients `k_j`, and Vieta's formula gives

`k_m/k_0 = e_m(1/(-lambda_1),...,1/(-lambda_r))`

and therefore

`k_m/k_0 <= binomial(r,m) * (h/(1-q))^m`.

The matrix determinant lemma and the companion structure give the exact
identity, with `s=(z-1)/h`,

`det(zI-F_epsilon) = h^r [p(s) - epsilon sum_(j=0)^k k_j s^(m+j)]`.

Thus at

`epsilon_disc = binomial(r,m) * (h/(1-q))^m`,

the coefficient of `s^m` is non-positive. For `m>=1`, the constant and
`s^(r-1)` coefficients remain positive. A real polynomial whose roots all
lie in the closed left half-plane and which has a strictly left-half-plane
root has strictly positive coefficients; if all roots were imaginary, the
polynomial would be even and its positive `s^(r-1)` coefficient would be
impossible. The positive constant also excludes a zero root. Hence a
non-positive `s^m` coefficient forces a root with positive real part. Its
Euler image satisfies `|1+h s|>1`.

For `m=0`, the threshold is one. At equality the polynomial is
`s^(r-1)(s+k_(r-1))`, giving a unit Euler pole `z=1`; above equality its
constant is negative and it has a positive real root. Therefore for every
allowed row, perturbations at or above `epsilon_disc` prevent the perturbed
system from meeting any strict Schur stability margin. At the boundary row,
the conclusion is marginal at equality and strictly unstable above it.

This is a sufficient universal threshold derived from the Vieta bound; it is
not asserted to be the smallest destabilising perturbation for every gain.

## Discrete-time information bound without Girsanov

For the source's sampled stochastic model, the one-step covariance is
`sigma_w^2 h I`. Under the two hypotheses, conditional on the same observed
history and the same adapted policy, the Gaussian transition means differ by
`h epsilon e_k x_(r-1)`. The exact conditional Gaussian relative entropy is

`h epsilon^2 x_(r-1)^2 / (2 sigma_w^2)`.

The chain rule for relative entropy therefore gives, for common initial law
and a shared measurable policy,

`KL(P_0^N || P_epsilon^N) =
 h epsilon^2/(2 sigma_w^2) * sum_(t=0)^(N-1) E_0[x_(r-1,t)^2]`

`<= N h epsilon^2 v_(r-1)^2/(2 sigma_w^2)`.

This finite sequence of non-degenerate Gaussian transitions has mutually
absolutely continuous path laws. It does not require a continuous-time
Novikov condition. With the discrete success event
`rho(F_i(K_hat)) <= q`, the deterministic result makes the two success
events disjoint at `epsilon_disc`. Bretagnolle-Huber then yields

`N h v_(r-1)^2 >=
 2 sigma_w^2 log(1/(4 delta)) / epsilon_disc^2`.

Equivalently,

`N v_(r-1)^2 >=
 2 sigma_w^2 log(1/(4 delta)) / [h binomial(r,m)^2]
  * [(1-q)/h]^(2m)`.

If `q=exp(-omega_c h)`, then `(1-q)/h -> omega_c` as `h -> 0`. The bound
converges to the source's continuous-time scaling after multiplying the
sample-count form by `h`. At finite step size it uses the discrete margin
directly and is weaker than substituting a continuous margin without proof.

## Exact and numerical checks

`scripts/verify_discrete_time_theorem.py` builds exact rational companion
matrices with all baseline sampled poles at `q`. It checks the characteristic
identity and the critical coefficient cancellation in exact symbolic
arithmetic, then checks the spectral radius at the threshold and at 1.001
times the threshold. The retained run covers orders 2 through 9, every
allowed perturbation row, and three rational `(h,q)` pairs. These finite checks
support the algebra and catch indexing or discretisation errors; the general
claim rests on the derivation above, not on numerical root finding.

## Limits

This closes the discrete-time stability-definition gap for the stated
integrator-chain model and gives a direct discrete-time information argument.
It does not resolve the continuous-time arbitrary-policy Girsanov regularity
gap, the complete Phase VIII/IX proof collection, the physical quadrotor
correspondence, or the source's smooth-excitation corollary. The discrete
controller criterion and information inequality require explicit adoption in
any revised theorem statement; the original source files remain unchanged.
