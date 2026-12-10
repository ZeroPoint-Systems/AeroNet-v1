"""
Probe 2: Exact MIMO/SISO Vinnicombe nu-gap (via normalized coprime factorizations)
vs Fisher-Rao / KL divergence on unstable & underactuated plants.
Recall Vinnicombe (2001): for P = N M^{-1} (normalized right coprime) and
P_tilde = M_tilde^{-1} N_tilde (normalized left coprime):
  delta_nu(P1, P2) = || M_tilde_2 N_1 - N_tilde_2 M_1 ||_Hinf  (when wno condition holds),
  and pointwise chordal distance at w is || M_tilde_2(iw) N_1(iw) - N_tilde_2(iw) M_1(iw) ||_2.
For SISO LTI P(s) = b(s)/a(s) with spectral factor q(s) satisfying q(-s)q(s) = a(-s)a(s) + b(-s)b(s):
  N = b/q, M = a/q (normalized coprime!).
"""

import numpy as np
from scipy import linalg

def siso_ncf(num, den):
    """Compute normalized coprime factorization (N = num/q, M = den/q) for SISO plant."""
    # Pad to same degree
    deg = max(len(num), len(den)) - 1
    b = np.pad(num, (deg + 1 - len(num), 0))
    a = np.pad(den, (deg + 1 - len(den), 0))
    # Form a(-s)a(s) + b(-s)b(s)
    # In polynomial conv: p(-s) has (-1)^k flip
    def flip_s(p):
        d = len(p) - 1
        return np.array([p[i] * ((-1)**(d - i)) for i in range(len(p))])
    poly_sum = np.convolve(flip_s(a), a) + np.convolve(flip_s(b), b)
    roots = np.roots(poly_sum)
    lhp_roots = roots[np.real(roots) < 0]
    q = np.real(np.poly(lhp_roots))
    # Scale q so leading coeff matches sqrt(|poly_sum[0]|)
    lead = np.sqrt(abs(poly_sum[0]))
    q = q * (lead / q[0])
    return b, a, q

def siso_nu_gap_general(num1, den1, num2, den2, w_grid=None):
    if w_grid is None:
        w_grid = np.concatenate([[0.0], np.geomspace(1e-4, 1e3, 3000)])
    b1, a1, q1 = siso_ncf(num1, den1)
    b2, a2, q2 = siso_ncf(num2, den2)

    s = 1j * w_grid
    N1 = np.polyval(b1, s) / np.polyval(q1, s)
    M1 = np.polyval(a1, s) / np.polyval(q1, s)
    N2 = np.polyval(b2, s) / np.polyval(q2, s)
    M2 = np.polyval(a2, s) / np.polyval(q2, s)

    # Psi(iw) = M2(-iw) N1(iw) - N2(-iw) M1(iw) -> |Psi(iw)| = kappa(P1, P2)
    # Note M2(-iw) = conj(M2(iw)) for real coeffs!
    kappa = np.abs(np.conj(M2) * N1 - np.conj(N2) * M1)

    # Winding number check on det(G2^* G1) = M2^* M1 + N2^* N1
    s_full = 1j * np.concatenate([-w_grid[::-1][:-1], w_grid])
    N1f = np.polyval(b1, s_full) / np.polyval(q1, s_full)
    M1f = np.polyval(a1, s_full) / np.polyval(q1, s_full)
    N2f = np.polyval(b2, s_full) / np.polyval(q2, s_full)
    M2f = np.polyval(a2, s_full) / np.polyval(q2, s_full)
    cross_f = np.conj(M2f) * M1f + np.conj(N2f) * N1f
    min_cross = float(np.min(np.abs(cross_f)))
    phase = np.unwrap(np.angle(cross_f))
    wno = int(np.round((phase[-1] - phase[0]) / (2.0 * np.pi)))
    dnu = float(np.max(kappa)) if (wno == 0 and min_cross > 1e-10) else 1.0
    return dnu, wno, min_cross

def test_unstable_and_integrator():
    print("=== UNSTABLE PLANT: P1 = 1/(s-a) vs P2 = (1 - eps*s)/(s-a) (or gain sign) ===")
    # 1. Unstable first-order plant with tiny RHP zero or pole shift:
    # P1(s) = 1 / (s - 1), P2(s) = 1 / (s - 1 - eps) -> nu-gap scales O(eps)
    # Wait: what if P1(s) = 1 / (s^2 - 1) vs P2(s) = (1 + eps*s^2)/(s^2 - 1) or P2(s) = (eps*s + 1)/(s^2 - 1)?
    for eps in [0.1, 0.01, 0.001, -0.001, -0.01, -0.1]:
        # Unstable double integrator-like plant: P1(s) = 1/(s^2 - 1), P2(s) = (1 + eps*s)/(s^2 - 1)
        dnu, wno, mc = siso_nu_gap_general([1.0], [1.0, 0.0, -1.0], [eps, 1.0], [1.0, 0.0, -1.0])
        print(f"  P=1/(s^2-1), num2=1+{eps:+.3f}s | nu_gap={dnu:.4f} (wno={wno}, min_cross={mc:.3f})")

    print("\n=== INTEGRATOR CHAIN P1 = 1/s^4 vs P2 = (1 + eps*s^2)/s^4 (with s -> s + 1e-3) ===")
    # Wait: if P1 has an unstable pole at +0.5: P1 = 1/((s-0.5)(s+1)^3) vs P2 = (1 - eps*s^2)/((s-0.5)(s+1)^3)
    den = np.poly([0.5, -1.0, -1.0, -1.0])
    for eps in [-0.1, -0.01, -0.001]:
        dnu, wno, mc = siso_nu_gap_general([1.0], den, [eps, 0.0, 1.0], den)
        print(f"  unstable r=4, eps={eps:+.3f} | nu_gap={dnu:.4f} (wno={wno}, min_cross={mc:.3f})")

    print("\n=== ZENG ET AL. / TSIAMIS-STYLE PAIR IN NU-GAP SPACE ===")
    # Unstable pole at +1, weak coupling mu:
    # P1(s) = mu / (s - 1) vs P2(s) = -mu / (s - 1) (antipodal at low/high freq? No, when mu is tiny, both are near 0!)
    for mu in [1.0, 0.1, 0.01]:
        dnu, wno, mc = siso_nu_gap_general([mu], [1.0, -1.0], [-mu], [1.0, -1.0])
        print(f"  P1=+mu/(s-1), P2=-mu/(s-1), mu={mu:4.2f} | nu_gap={dnu:.4f} (wno={wno}, min_cross={mc:.3f})")

if __name__ == "__main__":
    test_unstable_and_integrator()
