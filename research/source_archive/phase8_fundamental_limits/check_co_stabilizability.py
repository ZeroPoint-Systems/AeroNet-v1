"""
Verify exact co-stabilizability margin sup_C min(b_{P1,C}, b_{P2,C}) vs
delta_nu(P1, P2), b_opt(P1), and b_opt(P2) for unstable and stable plants.
"""

import numpy as np
from scipy import linalg, optimize
from probe_nu_gap_exact import siso_ncf, siso_nu_gap_general

def b_opt_siso(num, den):
    """
    Compute Glover-McFarlane optimal stability margin b_opt(P) = sqrt(1 - ||[N, M]||_H^2)
    via state-space Hankel norm or ARE.
    For 1st-order P(s) = mu / (s - a): exact b_opt = mu / sqrt(a^2 + mu^2 + a*sqrt(a^2 + mu^2))?
    Let's compute via normalized coprime state-space ARE!
    """
    # Convert num/den to controllable canonical state-space (A, B, C, D=0)
    deg = len(den) - 1
    a = np.array(den, dtype=float) / den[0]
    b = np.pad(np.array(num, dtype=float) / den[0], (deg + 1 - len(num), 0))
    D = np.array([[b[0]]])
    b_strict = b[1:] - b[0] * a[1:]
    A = np.zeros((deg, deg))
    if deg > 1:
        A[:-1, 1:] = np.eye(deg - 1)
    A[-1, :] = -a[1:][::-1]
    B = np.zeros((deg, 1)); B[-1, 0] = 1.0
    C = b_strict[::-1].reshape(1, deg)

    # Glover-McFarlane (1989) exact formula for b_opt(P):
    # S = I + D^T D = 1 + D^2, R = I + D D^T = 1 + D^2
    # Generalized CARE for X (filter) and Z (control)
    # For D=0: A^T X + X A - X B B^T X + C^T C = 0
    #        A Z + Z A^T - Z C^T C Z + B B^T = 0
    # Then b_opt = (1 + rho(X Z))^{-1/2} !!
    X = linalg.solve_continuous_are(A, B, C.T @ C, np.eye(1))
    Z = linalg.solve_continuous_are(A.T, C.T, B @ B.T, np.eye(1))
    rho_XZ = float(np.max(np.real(linalg.eigvals(X @ Z))))
    return 1.0 / np.sqrt(1.0 + rho_XZ)

def main():
    print("=== b_opt(P) vs delta_nu(P1, P2) FOR P1 = +mu/(s-1), P2 = -mu/(s-1) ===")
    for mu in [1.0, 0.5, 0.1, 0.01]:
        b1 = b_opt_siso([mu], [1.0, -1.0])
        dnu, wno, mc = siso_nu_gap_general([mu], [1.0, -1.0], [-mu], [1.0, -1.0])
        print(f"  mu={mu:4.2f} | b_opt(P1)={b1:.5f} | delta_nu(P1,P2)={dnu:.5f} | delta_nu / b_opt = {dnu/b1:.3f}")

    print("\n=== CHECK UNSTABLE r=4 PLANT IN probe_nu_gap_exact.py ===")
    den = np.poly([0.5, -1.0, -1.0, -1.0])
    for eps in [-0.1, -0.01, -0.001]:
        b1 = b_opt_siso([1.0], den)
        b2 = b_opt_siso([eps, 0.0, 1.0], den)
        dnu, wno, mc = siso_nu_gap_general([1.0], den, [eps, 0.0, 1.0], den)
        print(f"  eps={eps:+.3f} | b_opt(P1)={b1:.4f}, b_opt(P2)={b2:.4f} | delta_nu={dnu:.4f} | wno={wno}")

if __name__ == "__main__":
    main()
