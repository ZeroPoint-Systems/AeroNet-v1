"""Tests for aeronet_verify. Run with pytest, or directly: python tests/test_verify_core.py

Each check compares against an INDEPENDENT reference (closed forms, quadrature, eigenvalue
bisection, Monte Carlo identities) rather than against the module's own output.
"""

import itertools
import json
import os
import sys
import tempfile
from fractions import Fraction

import numpy as np
import sympy as sp
from scipy import integrate

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "python")))

from aeronet_verify import campaign, seeding, stats  # noqa: E402
from aeronet_verify.campaigns import an_t2_two_point_cell  # noqa: E402
from aeronet_verify.hurwitz import (companion_repeated_pole, critical_perturbation,  # noqa: E402
                                    hurwitz_minors, perturbed, _D)
from aeronet_verify.lrt import LRTCell, kl_pair, lower_bounds, run_lrt_cell  # noqa: E402
from aeronet_verify.sde import van_loan, propagate_covariance  # noqa: E402


# ---------------------------------------------------------------- hurwitz
def _strictly_hurwitz_at(r, k, j, w, sign, d):
    M = perturbed(companion_repeated_pole(r, w), k, j, sign).subs(_D, sp.Rational(d))
    return all(m > 0 for m in hurwitz_minors(M))


def test_exact_values():
    assert critical_perturbation(3, 0, 1, 1, -1).delta_star_exact == "1"
    assert critical_perturbation(4, 2, 3, 1, -1).delta_star_exact == "4/5"
    assert critical_perturbation(5, 3, 4, 1, -1).delta_star_exact == "16/25"
    assert abs(critical_perturbation(3, 0, 2, 1, -1).delta_star - 8 / 3) < 1e-12


def test_threshold_brackets_exactly():
    """Just below d*: strictly Hurwitz. Just above: not (decided exactly, no floats)."""
    for r, k, j in [(3, 0, 2), (4, 0, 2), (4, 2, 3), (5, 1, 3), (5, 3, 4)]:
        c = critical_perturbation(r, k, j, 1, -1)
        lo = sp.Rational(c.delta_star).limit_denominator(10**9) * sp.Rational(999999, 1000000)
        hi = sp.Rational(c.delta_star).limit_denominator(10**9) * sp.Rational(1000001, 1000000)
        assert _strictly_hurwitz_at(r, k, j, 1, -1, lo)
        assert not _strictly_hurwitz_at(r, k, j, 1, -1, hi)


def test_threshold_matches_eigenvalue_bisection_small_r():
    """Independent method: bisection on max Re eig (valid for r <= 4 where defectiveness error is small)."""
    for r, k, j in [(3, 0, 2), (4, 0, 2), (4, 1, 3), (4, 2, 3)]:
        A = np.array(companion_repeated_pole(r, 1).tolist(), dtype=float)

        def unstable(d):
            M = A.copy()
            M[k, j] -= d
            return np.max(np.linalg.eigvals(M).real) >= 0.0
        lo, hi = 0.0, 20.0
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            lo, hi = (lo, mid) if unstable(mid) else (mid, hi)
        assert abs(0.5 * (lo + hi) - critical_perturbation(r, k, j, 1, -1).delta_star) < 5e-4


def test_vieta_is_sufficient_and_scaling_in_w():
    for r in (3, 4, 5):
        for k in range(r - 1):
            for j in range(k + 1, r):
                c = critical_perturbation(r, k, j, 1, -1)
                assert c.delta_star is not None and c.ratio_to_vieta <= 1.0 + 1e-12, (r, k, j)
    # time-scaling invariance: ratio independent of w
    for w in (2, sp.Rational(1, 3), 5):
        assert abs(critical_perturbation(4, 0, 2, w, -1).ratio_to_vieta - (8 * 2 ** 0.5 - 8) / 4) < 1e-10


def test_positive_sign_can_have_no_threshold():
    assert critical_perturbation(3, 1, 2, 1, +1).delta_star is None  # r=3,(1,2): +d never destabilises


# ---------------------------------------------------------------- sde
def test_van_loan_scalar_ou_closed_form():
    a, q, dt = -1.7, 0.6, 0.37
    Ad, Qd = van_loan(np.array([[a]]), np.array([[q]]), dt)
    assert abs(Ad[0, 0] - np.exp(a * dt)) < 1e-13
    assert abs(Qd[0, 0] - q * (np.exp(2 * a * dt) - 1) / (2 * a)) < 1e-13


def test_van_loan_matrix_against_quadrature():
    A = np.array([[0.0, 1.0], [-2.0, -1.0]])
    Q = np.array([[0.3, 0.1], [0.1, 0.5]])
    dt = 0.4
    _, Qd = van_loan(A, Q, dt)
    from scipy.linalg import expm
    for a, b in itertools.product(range(2), range(2)):
        f = lambda s: (expm(A * s) @ Q @ expm(A * s).T)[a, b]
        ref, _ = integrate.quad(f, 0.0, dt, epsabs=1e-13, epsrel=1e-13)
        assert abs(Qd[a, b] - ref) < 1e-10


def test_covariance_matches_lyapunov_steady_state():
    from scipy.linalg import solve_continuous_lyapunov
    A = np.array([[0.0, 1.0], [-4.0, -2.0]])
    Q = 0.2 * np.eye(2)
    Ad, Qd = van_loan(A, Q, 0.05)
    P = propagate_covariance(Ad, Qd, np.zeros((2, 2)), 4000)[-1]
    assert np.max(np.abs(P - solve_continuous_lyapunov(A, -Q))) < 1e-10


# ---------------------------------------------------------------- KL and LRT
def _cell(T=4.0, dt=0.05, n_trials=400, frac=0.5, r=3, k=0, sigma=0.5):
    from aeronet_verify.campaigns import _companion_tuple
    from aeronet_verify.hurwitz import vieta_bound
    return LRTCell(A0=_companion_tuple(r, 1.0), n=r, k=k, j=r - 1, delta=-frac * vieta_bound(r, k, r - 1, 1.0),
                   sigma=sigma, T=T, dt=dt, n_trials=n_trials)


def test_continuous_kl_matches_an_t2_occupation_formula():
    """KL01 = delta^2/(2 sigma^2) * int E x_j^2 dt, using an independently computed occupation integral."""
    c = _cell(T=3.0, dt=0.01)
    A0, A1, Q = c.matrices()
    Ad, Qd = van_loan(A0, Q, c.dt)
    N = int(round(c.T / c.dt))
    Pj = np.array([P[c.j, c.j] for P in propagate_covariance(Ad, Qd, np.zeros((c.n, c.n)), N)])
    occ = integrate.trapezoid(Pj, dx=c.dt)
    expected = c.delta ** 2 / (2 * c.sigma ** 2) * occ
    assert abs(kl_pair(c)["kl01_continuous"] - expected) / expected < 1e-10


def test_sampled_kl_converges_to_continuous_and_is_below_it():
    """Sampled-data KL <= continuous KL (data processing) and the relative gap is O(dt):
    halving dt halves the gap (observed ratios 1.9-2.1 on this cell)."""
    gaps = []
    dts = (0.2, 0.1, 0.05, 0.025, 0.0125)
    for dt in dts:
        k = kl_pair(_cell(T=2.0, dt=dt))
        gaps.append((k["kl01_continuous"] - k["kl01_sampled"]) / k["kl01_continuous"])
    assert all(g > 0 for g in gaps)
    for g_coarse, g_fine in zip(gaps[:-1], gaps[1:]):
        assert 1.8 < g_coarse / g_fine < 2.2
    assert gaps[-1] < 0.006


def test_mean_llr_equals_minus_kl_monte_carlo():
    """E0[log dP1/dP0] = -KL(P0||P1). Validates simulator and likelihood jointly (independent of the bound)."""
    c = _cell(T=3.0, dt=0.1, n_trials=6000, frac=1.0)
    out = run_lrt_cell(c, campaign_seed=1)
    llr0 = np.array(out["llr_h0"])
    se = llr0.std(ddof=1) / np.sqrt(llr0.size)
    assert abs(llr0.mean() + out["kl"]["kl01_sampled"]) < 4.5 * se
    llr1 = np.array(out["llr_h1"])
    se1 = llr1.std(ddof=1) / np.sqrt(llr1.size)
    assert abs(llr1.mean() - out["kl"]["kl10_sampled"]) < 4.5 * se1


def test_two_point_bound_not_violated_across_horizons():
    for T in (1.0, 3.0, 8.0):
        out = run_lrt_cell(_cell(T=T, dt=0.1, n_trials=3000, frac=1.0), campaign_seed=2)
        assert not out["bound_violated_significantly"], (T, out["bayes_error_ci"], out["lower_bounds"])
        lb = lower_bounds(out["kl"])
        assert lb["bretagnolle_huber"] <= 0.25 + 1e-12


def test_equal_prior_interval_handles_different_hypothesis_error_rates():
    from aeronet_verify.stats import equal_prior_error_ci
    from scipy.stats import beta

    combined, ci0, ci1 = equal_prior_error_ci(2, 100, 20, 100, alpha=0.05)
    expected0 = (beta.ppf(0.0125, 2, 99), beta.ppf(0.9875, 3, 98))
    expected1 = (beta.ppf(0.0125, 20, 81), beta.ppf(0.9875, 21, 80))
    assert np.allclose(ci0, expected0)
    assert np.allclose(ci1, expected1)
    assert np.allclose(combined, ((expected0[0] + expected1[0]) / 2,
                                  (expected0[1] + expected1[1]) / 2))


def test_determinism_and_independence_of_streams():
    a = seeding.stream(5, "x", 1).standard_normal(5)
    b = seeding.stream(5, "x", 1).standard_normal(5)
    c = seeding.stream(5, "x", 2).standard_normal(5)
    d = seeding.stream(6, "x", 1).standard_normal(5)
    assert np.array_equal(a, b) and not np.allclose(a, c) and not np.allclose(a, d)
    out1 = run_lrt_cell(_cell(n_trials=50), campaign_seed=3)
    out2 = run_lrt_cell(_cell(n_trials=50), campaign_seed=3)
    assert out1["llr_h0"] == out2["llr_h0"]


# ---------------------------------------------------------------- stats
def test_clopper_pearson_known_values_and_coverage():
    lo, hi = stats.clopper_pearson(0, 10, 0.05)
    assert lo == 0.0 and abs(hi - (1 - 0.025 ** (1 / 10))) < 1e-12
    rng = np.random.default_rng(0)
    p, n, hits, reps = 0.3, 40, 0, 3000
    for _ in range(reps):
        k = rng.binomial(n, p)
        lo, hi = stats.clopper_pearson(k, n)
        hits += lo <= p <= hi
    assert hits / reps >= 0.95  # CP is conservative


def test_holm_and_power():
    adj = stats.holm([0.01, 0.04, 0.03])
    assert np.allclose(adj, [0.03, 0.06, 0.06])
    # Classic: 0.5 vs 0.6 at 80% power, alpha 0.05 needs ~ 388 per arm
    assert 380 <= stats.required_n_two_proportions(0.5, 0.6) <= 395


# ---------------------------------------------------------------- campaign
def test_campaign_resume_and_provenance():
    cfg = {"seed": 11, "alpha": 0.05}
    cells = [{"r": 3, "k": 0, "w": 1.0, "frac": 1.0, "sigma": 0.5, "T": 2.0, "dt": 0.1, "n_trials": 30, "block": 0},
             {"r": 3, "k": 0, "w": 1.0, "frac": 1.0, "sigma": 0.5, "T": 4.0, "dt": 0.1, "n_trials": 30, "block": 0}]
    with tempfile.TemporaryDirectory() as d:
        new1 = campaign.run_campaign(an_t2_two_point_cell, cells, cfg, d)
        new2 = campaign.run_campaign(an_t2_two_point_cell, cells, cfg, d)
        assert len(new1) == 2 and len(new2) == 0
        lines = open(os.path.join(d, "records.jsonl")).read().strip().splitlines()
        assert len(lines) == 2 and all(json.loads(l)["config_hash"] == campaign.config_hash(cfg) for l in lines)
        # trial-level data preserved
        assert len(json.loads(lines[0])["result"]["llr_h0"]) == 30
        bad = campaign.run_campaign(an_t2_two_point_cell, [dict(cells[0], reference="nope", T=1.0)], cfg, d)
        assert "error" in bad[0]  # failures recorded, not dropped
    assert campaign.config_hash({"a": 1}) != campaign.config_hash({"a": 2})


if __name__ == "__main__":
    n = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            n += 1
            print("PASS", name)
    print(n, "tests passed")
