[DATE: YYYY-MM-DD]

Erratum for `main_theorem.md`, Part 1

The claim `alpha(A_2 - B_0 K) > 0` for every `epsilon >= epsilon_(r,k)` is too
strong only at the boundary index `k=r-2`. For `epsilon > epsilon_(r,k)`,
the coefficient argument gives `alpha > 0` for every allowed index. At
equality, `alpha > 0` also follows for `k <= r-3`; the exceptional index
`k=r-2` gives `alpha=0`.

Let `m = r - 2 - k`. The characteristic-polynomial calculation in the proof
gives the coefficient

`c_m(epsilon) = k_m - epsilon k_0`.

For a baseline with all closed-loop poles in `Re(s) <= -omega_c`, Vieta's
formula gives

`k_m / k_0 = e_m(1/(-lambda_1), ..., 1/(-lambda_r))`

and therefore

`0 < k_m / k_0 <= binomial(r,m) omega_c^(-m) = epsilon_(r,k)`.

When `epsilon > epsilon_(r,k)`, `c_m < 0`. A real monic polynomial whose roots
all lie in the closed left half-plane has non-negative coefficients, so this
negative coefficient forces a root in the open right half-plane. At equality,
`c_m <= 0`; a negative value gives the same result.

For `m >= 1`, equality with `c_m=0` also forces a root in the open right
half-plane. The perturbed constant coefficient is then `k_0 > 0`, and the
coefficient of `s^(r-1)` is `k_(r-1) > 0`, since the perturbation reaches only
degree `r-2`. A polynomial with roots in the closed left half-plane, no zero
root, and at least one root in the open left half-plane has strictly positive
coefficients. Its strict-left factors have positive coefficients at every
degree; the product of imaginary-axis pairs has positive coefficients at
every even degree. For each total degree, an even exponent can be selected
within the strict-left factor's degree interval, so their product has positive
coefficients at every degree. If there are no strict-left roots, all roots
are on the imaginary axis; the polynomial is even for even `r`, or has a
zero root for odd `r`. Either case contradicts the positive `s^(r-1)` and
constant coefficients. Hence `c_m=0` is incompatible with all roots in the
closed left half-plane, and `alpha > 0`.

At `k = r - 2`, `m = 0` and the threshold is one. At equality the full
characteristic polynomial reduces to

`p_1(s) = s^r + k_(r-1) s^(r-1) = s^(r-1)(s + k_(r-1))`.

The spectral abscissa is exactly zero for every baseline gain satisfying the
bandwidth condition. This is the sole equality-index exception to the strict
instability conclusion established above. The exact-rational repeated-pole checks are in
`scripts/verify_phase8_general_equality.py`.

The final event-separation claim of Part 1, which uses a perturbed condition
`alpha <= 0`, is false at equality for this index. The PAC success events in
Part 2 instead require `alpha <= -omega_c` for each system. Since `omega_c > 0`
and the corrected boundary result gives perturbed `alpha >= 0`, those PAC
events remain disjoint. The `alpha <= 0` consequence in Part 1 is false only
for this exceptional index. The neighbouring-coefficient argument in the
Phase IX note is still invalid, although the coefficient-positivity argument
above supplies a replacement for its strict-instability conclusion when
`m >= 1`. The separate Novikov and SDE regularity obligations remain open.

ASJ
