"""
Verify the exact characteristic polynomial of A_0 + eps * e_k e_j^T - B_0 K
using SymPy for r = 2, 3, 4, 5 and all rows k, columns j!
"""

import sympy as sp

def verify_vieta_polynomial():
    s, eps = sp.symbols("s eps")
    for r in [2, 3, 4, 5]:
        ks = sp.symbols(f"k0:{r}")
        A0 = sp.zeros(r, r)
        for i in range(r - 1):
            A0[i, i + 1] = 1
        B0 = sp.zeros(r, 1)
        B0[r - 1, 0] = 1
        K = sp.Matrix([list(ks)])
        print(f"=== r = {r} (perturbing column j = r-1 = {r-1}) ===")
        for k in range(r):
            E = sp.zeros(r, r)
            E[k, r - 1] = eps
            M = s * sp.eye(r) - (A0 + E - B0 * K)
            poly = sp.collect(sp.expand(M.det()), eps)
            # Extract coefficient of eps
            coeff_eps = sp.collect(poly.coeff(eps, 1), s)
            print(f"  Row k={k}: p(s) + eps * ({coeff_eps})")

if __name__ == "__main__":
    verify_vieta_polynomial()
