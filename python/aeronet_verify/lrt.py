"""Direct empirical test of the AN-T2 two-point (Le Cam / Bretagnolle-Huber) argument.

The AN-T2 lower bound rests on this chain: for hypotheses H0: A and H1: A + d e_k e_j^T,
any test T satisfies  P0(T=1) + P1(T=0) >= (1/2) exp(-KL(P0||P1)). With equal priors the
Bayes error of the *optimal* (likelihood-ratio) test is therefore at least
(1/4) exp(-KL). Here the optimal test is actually run on exactly-simulated sampled paths
and its empirical error is compared with the bound. Nothing is sampled from a formula
(contrast defect M-01, where errors were drawn from a closed form).

Model scope: zero initial state, linear SDE, full-rank diffusion Q = S S^T (required;
see defect M-05). Observation: the full state sampled at spacing dt over [0, T].
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Dict

import numpy as np

from .sde import (GaussianTransition, continuous_kl, propagate_covariance, sampled_kl, van_loan)
from .seeding import stream
from .stats import equal_prior_error_ci


@dataclass(frozen=True)
class LRTCell:
    A0: tuple          # nominal drift, row-major flattened
    n: int
    k: int
    j: int
    delta: float       # signed perturbation added to A0[k, j] under H1
    sigma: float       # isotropic diffusion: Q = sigma^2 I
    T: float
    dt: float
    n_trials: int      # trials per hypothesis

    def matrices(self):
        A0 = np.array(self.A0, dtype=float).reshape(self.n, self.n)
        A1 = A0.copy()
        A1[self.k, self.j] += self.delta
        Q = (self.sigma ** 2) * np.eye(self.n)
        return A0, A1, Q


def kl_pair(cell: LRTCell) -> Dict[str, float]:
    """Sampled-data and continuous-time KL in both directions (all deterministic)."""
    A0, A1, Q = cell.matrices()
    N = int(round(cell.T / cell.dt))
    Ad0, Qd0 = van_loan(A0, Q, cell.dt)
    Ad1, Qd1 = van_loan(A1, Q, cell.dt)
    P0 = np.zeros((cell.n, cell.n))
    path0 = propagate_covariance(Ad0, Qd0, P0, N)
    path1 = propagate_covariance(Ad1, Qd1, P0, N)
    return {
        "N": N,
        "kl01_sampled": sampled_kl(Ad0, Qd0, Ad1, Qd1, path0),
        "kl10_sampled": sampled_kl(Ad1, Qd1, Ad0, Qd0, path1),
        "kl01_continuous": continuous_kl(A0, A1, Q, path0, cell.dt),
        "kl10_continuous": continuous_kl(A1, A0, Q, path1, cell.dt),
    }


def lower_bounds(kl: Dict[str, float]) -> Dict[str, float]:
    """Valid lower bounds on the equal-prior Bayes error of any test, from the sampled-data KL."""
    k = min(kl["kl01_sampled"], kl["kl10_sampled"])
    bh = 0.25 * np.exp(-k)
    pinsker = 0.5 * max(0.0, 1.0 - np.sqrt(k / 2.0))
    return {"bretagnolle_huber": float(bh), "le_cam_pinsker": float(pinsker),
            "best": float(max(bh, pinsker))}


def _llr_under(cell: LRTCell, truth: int, campaign_seed: int, trial_block: int):
    A0, A1, Q = cell.matrices()
    t0 = GaussianTransition(*van_loan(A0, Q, cell.dt))
    t1 = GaussianTransition(*van_loan(A1, Q, cell.dt))
    gen = t0 if truth == 0 else t1
    rng = stream(campaign_seed, "lrt", cell.n, cell.k, cell.j, round(cell.delta, 12), cell.sigma,
                 cell.T, cell.dt, truth, trial_block)
    N = int(round(cell.T / cell.dt))
    X = np.zeros((cell.n_trials, cell.n))
    llr = np.zeros(cell.n_trials)
    for _ in range(N):
        Xn = gen.step(X, rng)
        llr += t1.loglik(X, Xn) - t0.loglik(X, Xn)
        X = Xn
    return llr


def run_lrt_cell(cell: LRTCell, campaign_seed: int = 0, trial_block: int = 0, alpha: float = 0.05) -> dict:
    """Run the optimal test under both hypotheses. Trial-level LLRs are returned, never discarded."""
    llr_h0 = _llr_under(cell, 0, campaign_seed, trial_block)
    llr_h1 = _llr_under(cell, 1, campaign_seed, trial_block)
    err0 = int(np.sum(llr_h0 > 0))    # false alarms
    err1 = int(np.sum(llr_h1 <= 0))   # misses
    n = cell.n_trials
    pe = (err0 + err1) / (2 * n)
    bayes_ci, ci_h0, ci_h1 = equal_prior_error_ci(err0, n, err1, n, alpha)
    kl = kl_pair(cell)
    lb = lower_bounds(kl)
    return {
        "cell": asdict(cell),
        "kl": kl,
        "lower_bounds": lb,
        "err_false_alarm": err0, "err_miss": err1, "n_per_hypothesis": n,
        "bayes_error_hat": pe, "bayes_error_ci": list(bayes_ci),
        "type_i_error_ci": list(ci_h0), "type_ii_error_ci": list(ci_h1),
        "interval_method": "separate exact Clopper-Pearson intervals with Bonferroni alpha/2 allocation",
        "bound_violated_significantly": bool(bayes_ci[1] < lb["best"]),
        "llr_h0": llr_h0.tolist(), "llr_h1": llr_h1.tolist(),
    }
