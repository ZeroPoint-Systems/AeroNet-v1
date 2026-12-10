"""Exact (symbolic) destabilisation thresholds for perturbed repeated-pole chains.

Why this module exists
----------------------
Floating-point eigenvalues of a defective matrix (a repeated pole of multiplicity r)
are accurate only to about eps_machine**(1/r), i.e. ~1e-3 for r = 5. Threshold
searches that test ``max(Re eig) >= 0`` therefore carry hidden error exactly where
the AN-T1 analysis is most delicate. This module avoids eigenvalues entirely.

Method
------
Let A_cl = companion matrix with characteristic polynomial (s + w)^r and let
M(d) = A_cl + sign * d * e_k e_j^T for a real d > 0. M(0) is strictly Hurwitz.
By the Routh-Hurwitz theorem M(d) is strictly Hurwitz iff every leading principal
minor D_m(d) of its Hurwitz matrix is > 0. Each D_m is a polynomial in d, and the
set of strictly stable d is open and contains 0. Hence

    d* = smallest positive real root of  prod_m D_m(d)

is the exact infimum of destabilising perturbation magnitudes for that sign. No
grid scan, no bisection tolerance, no censoring. Roots are isolated with sympy's
exact real-root machinery and only converted to floating point at the end.

Scope: the canonical chain with a *static* feedback placing all r poles at -w.
It does not cover dynamic compensators (AN-C1).
"""

from __future__ import annotations

from dataclasses import dataclass
from math import comb
from typing import List, Optional

import sympy as sp

_D = sp.Symbol("d", real=True)
_S = sp.Symbol("s")


def companion_repeated_pole(r: int, w) -> sp.Matrix:
    """Closed-loop companion matrix whose characteristic polynomial is (s + w)^r."""
    if r < 2:
        raise ValueError("r must be >= 2")
    w = sp.nsimplify(w)
    A = sp.zeros(r, r)
    for i in range(r - 1):
        A[i, i + 1] = 1
    for c in range(r):
        A[r - 1, c] = -comb(r, r - c) * w ** (r - c)
    return A


def perturbed(A: sp.Matrix, k: int, j: int, sign: int) -> sp.Matrix:
    """A + sign * d * e_k e_j^T with symbolic d."""
    if sign not in (-1, 1):
        raise ValueError("sign must be +1 or -1")
    M = A.copy()
    M[k, j] = M[k, j] + sign * _D
    return M


def hurwitz_matrix(coeffs: List[sp.Expr]) -> sp.Matrix:
    """Hurwitz matrix of a0 s^n + ... + an; H[i,j] = a_{2j-i} (1-indexed), zero outside 0..n."""
    n = len(coeffs) - 1
    H = sp.zeros(n, n)
    for i in range(1, n + 1):
        for jj in range(1, n + 1):
            idx = 2 * jj - i
            if 0 <= idx <= n:
                H[i - 1, jj - 1] = coeffs[idx]
    return H


def hurwitz_minors(M: sp.Matrix) -> List[sp.Expr]:
    """Leading principal minors D_1..D_n of the Hurwitz matrix of charpoly(M)."""
    cp = sp.Poly(M.charpoly(_S).as_expr(), _S)
    coeffs = [sp.expand(c) for c in cp.all_coeffs()]
    if sp.expand(coeffs[0] - 1) != 0:
        raise ArithmeticError("characteristic polynomial is not monic")
    H = hurwitz_matrix(coeffs)
    return [sp.expand(H[:m, :m].det()) for m in range(1, len(coeffs))]


@dataclass(frozen=True)
class CriticalPerturbation:
    r: int
    k: int
    j: int
    w: str
    sign: int
    delta_star: Optional[float]       # None => no destabilising perturbation of this sign exists
    delta_star_exact: Optional[str]   # sympy exact form of the root
    vieta_bound: float                # C(r, j-1-k) w^-(j-1-k); nan if j <= k
    ratio_to_vieta: Optional[float]   # delta_star / vieta_bound; <= 1 means the bound is sufficient
    binding_minor: Optional[int]      # index m of the Hurwitz minor that vanishes first


def vieta_bound(r: int, k: int, j: int, w) -> float:
    m = j - 1 - k
    return comb(r, m) * float(w) ** (-m)


def critical_perturbation(r: int, k: int, j: int, w=1, sign: int = -1, dps: int = 30) -> CriticalPerturbation:
    """Exact smallest d>0 for which A_cl + sign*d*e_k e_j^T stops being strictly Hurwitz."""
    if not (0 <= k < r and 0 <= j < r):
        raise ValueError("indices out of range")
    A = companion_repeated_pole(r, w)
    minors = hurwitz_minors(perturbed(A, k, j, sign))
    best, best_val, best_m = None, None, None
    for m, expr in enumerate(minors, start=1):
        poly = sp.Poly(expr, _D)
        if poly.degree() <= 0:
            if expr <= 0:
                raise ArithmeticError("nominal system is not strictly Hurwitz")
            continue
        for root in poly.real_roots():
            val = root.evalf(dps)
            if val > 0 and (best_val is None or val < best_val):
                best, best_val, best_m = root, val, m
    vb = vieta_bound(r, k, j, w) if j > k else float("nan")
    if best is None:
        return CriticalPerturbation(r, k, j, str(w), sign, None, None, vb, None, None)
    v = float(best_val)
    return CriticalPerturbation(r, k, j, str(w), sign, v, str(best), vb,
                                (v / vb) if j > k else None, best_m)
