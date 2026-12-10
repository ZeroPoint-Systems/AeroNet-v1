"""
Phase VIII Exploratory Mathematical Probe:
Test Candidate A (Fisher-Rao / KL vs Vinnicombe nu-gap & co-stabilizability)
and Candidate C (Finite-information lower bound on Kreiss constant / transient growth)
and Candidate E (Structural knowledge reduction in minimax sample complexity).
"""

import numpy as np
from scipy import linalg

def siso_nu_gap_stable(num1, den1, num2, den2, w_grid=None):
    """
    Compute Vinnicombe nu-gap delta_nu(P1, P2) for stable or simple SISO plants
    via pointwise chordal distance kappa(P1(iw), P2(iw)) and winding number check.
    """
    if w_grid is None:
        w_grid = np.concatenate([[0.0], np.geomspace(1e-3, 1e3, 2000)])
    s = 1j * w_grid
    P1 = np.polyval(num1, s) / np.polyval(den1, s)
    P2 = np.polyval(num2, s) / np.polyval(den2, s)
    # Chordal distance kappa(P1, P2) = |P1 - P2| / sqrt((1+|P1|^2)(1+|P2|^2))
    kappa = np.abs(P1 - P2) / np.sqrt((1.0 + np.abs(P1)**2) * (1.0 + np.abs(P2)**2))
    # Check if 1 + P1^* P2 crosses zero or winds around 0
    cross = 1.0 + np.conj(P1) * P2
    min_cross = np.min(np.abs(cross))
    # Winding number via unwrapped phase for w in (-inf, +inf) (symmetric around 0)
    s_full = 1j * np.concatenate([-w_grid[::-1][:-1], w_grid])
    P1f = np.polyval(num1, s_full) / np.polyval(den1, s_full)
    P2f = np.polyval(num2, s_full) / np.polyval(den2, s_full)
    cross_f = 1.0 + np.conj(P1f) * P2f
    phase = np.unwrap(np.angle(cross_f))
    wno = int(np.round((phase[-1] - phase[0]) / (2.0 * np.pi)))
    delta_nu = float(np.max(kappa)) if wno == 0 else 1.0
    return delta_nu, wno, float(min_cross)

def test_nu_gap_vs_kl():
    print("=== PROBE 1: KL DIVERGENCE vs VINNICOMBE NU-GAP ON INTEGRATOR CHAIN ===")
    # Consider P1(s) = 1 / (s^4 + ...) vs P2(s) with tiny Row-0 or Row-1 perturbation eps*e_k e_3^T
    # Actually: open-loop plant with slight unstable or lightly damped pole vs perturbed mismatched term:
    # P1: x0_dot = x1, x1_dot = x2, x2_dot = x3, x3_dot = u -> P1(s) = 1 / s^4
    # Wait: if we perturb Row 1 by +eps * x3 (x1_dot = x2 + eps*x3), then:
    # s X0 = X1, s X1 = X2 + eps X3, s X2 = X3, s X3 = U => X0 = (1/s^4 + eps/s^2) U = (1 + eps s^2) / s^4 U !!
    # WHOA! Look at that transfer function: P2(s) = (1 + eps * s^2) / s^4 !!
    # For eps > 0: zeros at s = +/- i / sqrt(eps) (imaginary axis!)
    # For eps < 0: zeros at s = +/- 1 / sqrt(|eps|) (ONE RHP ZERO at +1/sqrt(|eps|) -> NON-MINIMUM PHASE!)
    for eps in [-1e-1, -1e-2, -1e-3, -1e-4]:
        # Compare P1(s) = 1/(s+0.1)^4 vs P2(s) = (1 + eps*s^2)/(s+0.1)^4 (stabilized slightly for wno check)
        den = np.poly([-0.1, -0.1, -0.1, -0.1])
        dnu, wno, mc = siso_nu_gap_stable([1.0], den, [eps, 0.0, 1.0], den)
        # Also compute open-loop L2 response difference at low frequency w0 = 0.5 rad/s:
        s0 = 1j * 0.5
        p1_0 = 1.0 / np.polyval(den, s0)
        p2_0 = (1.0 + eps * s0**2) / np.polyval(den, s0)
        rel_ol_diff = abs(p2_0 - p1_0) / abs(p1_0)
        print(f"  eps={eps:8.1e} | rel_OL_diff(w=0.5)={rel_ol_diff:.2e} | nu_gap={dnu:.4f} (wno={wno}, min|1+P1*P2|={mc:.3f})")

if __name__ == "__main__":
    test_nu_gap_vs_kl()
