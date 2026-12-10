"""Regression tests added by the 2026-12-07 audit (defects D-11, M-07, M-08, AN-T2 scaling).

These use plain numpy eigenvalues as the independent reference rather than the
library's own spectral_abscissa / place_poles_gain, so they do not compare an
implementation against itself.
"""

import os
import sys
from math import comb

import numpy as np
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "python")))

from aeronet.information import (  # noqa: E402
    cooperative_fim_correlated,
    minimax_horizon_lower_bound,
    vieta_routh_threshold,
)


def _repeated_pole_companion(r: int, w: float) -> np.ndarray:
    coeffs = np.poly(-w * np.ones(r))  # monic, highest power first
    A = np.diag(np.ones(r - 1), 1)
    A[-1, :] = -coeffs[1:][::-1]
    return A


def _max_real(A: np.ndarray) -> float:
    return float(np.max(np.linalg.eigvals(A).real))


@pytest.mark.parametrize("r,w", [(3, 2.0), (4, 2.0), (4, 5.0), (5, 3.0)])
def test_vieta_threshold_is_sufficient_for_all_upper_entries(r, w):
    """At eps = Vieta bound (negative sign) the abscissa must be >= 0 (sufficiency)."""
    A = _repeated_pole_companion(r, w)
    for k in range(r - 1):
        for j in range(k + 1, r):
            eps = vieta_routh_threshold(r, k, j, w)
            E = np.zeros((r, r))
            E[k, j] = -eps
            assert _max_real(A + E) >= -1e-9, (r, k, j)


def test_vieta_threshold_is_not_exact_for_k_equals_r_minus_2():
    """D-11: j = k + 1 is NOT always tight. For r=4, k=2 the true threshold is 0.8x the bound."""
    r, w, k, j = 4, 2.0, 2, 3
    A = _repeated_pole_companion(r, w)
    bound = vieta_routh_threshold(r, k, j, w)
    E = np.zeros((r, r))
    E[k, j] = -0.9 * bound
    assert _max_real(A + E) > 0.0  # already unstable below the bound


def test_vieta_tight_for_k0_j1():
    r, w = 4, 2.0
    A = _repeated_pole_companion(r, w)
    bound = vieta_routh_threshold(r, 0, 1, w)
    below = np.zeros((r, r)); below[0, 1] = -0.99 * bound
    assert _max_real(A + below) < 0.0
    at = np.zeros((r, r)); at[0, 1] = -bound
    assert abs(_max_real(A + at)) < 1e-6


def test_an_t2_scales_with_omega_in_numerator():
    """AN-T2 horizon grows like omega_c**(2(r-2-k)) / C(r, r-2-k)**2 (guards the sign of the exponent)."""
    r, k, s, v, d = 4, 0, 0.3, 1.0, 0.05
    t1 = minimax_horizon_lower_bound(r, k, 2.0, s, v, d)
    t2 = minimax_horizon_lower_bound(r, k, 4.0, s, v, d)
    assert t2 / t1 == pytest.approx(2.0 ** (2 * (r - 2 - k)), rel=1e-12)
    expected = 2 * s**2 * np.log(1 / (4 * d)) / (v**2) * 2.0 ** (2 * (r - 2 - k)) / comb(r, r - 2 - k) ** 2
    assert t1 == pytest.approx(expected, rel=1e-12)


def test_an_t2_rejects_degenerate_noise():
    with pytest.raises(ValueError):
        minimax_horizon_lower_bound(4, 0, 2.0, 0.0, 1.0, 0.05)


def test_ma_t2_negative_correlation_and_range():
    F = np.eye(2)
    M = 4
    assert cooperative_fim_correlated(M, -0.2, F)[0, 0] == pytest.approx(M / (1 - 0.2 * (M - 1)))
    assert cooperative_fim_correlated(M, -0.2, F)[0, 0] > M  # anti-correlated noise helps
    with pytest.raises(ValueError):
        cooperative_fim_correlated(M, -1.0 / (M - 1), F)  # singular correlation matrix
    with pytest.raises(ValueError):
        cooperative_fim_correlated(M, 1.0, F)
