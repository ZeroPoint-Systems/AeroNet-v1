"""Statistical utilities for campaign analysis (exact intervals, power, multiplicity)."""

from __future__ import annotations

from typing import Callable, Sequence, Tuple

import numpy as np
from scipy import stats


def clopper_pearson(k: int, n: int, alpha: float = 0.05) -> Tuple[float, float]:
    """Exact two-sided (1-alpha) interval for a binomial proportion."""
    if not (0 <= k <= n) or n <= 0:
        raise ValueError("require 0 <= k <= n and n > 0")
    lo = 0.0 if k == 0 else float(stats.beta.ppf(alpha / 2.0, k, n - k + 1))
    hi = 1.0 if k == n else float(stats.beta.ppf(1.0 - alpha / 2.0, k + 1, n - k))
    return lo, hi


def equal_prior_error_ci(k0: int, n0: int, k1: int, n1: int, alpha: float = 0.05):
    """Bonferroni exact interval for the mean of two independent error rates.

    The two hypotheses may have different error probabilities. Separate
    Clopper–Pearson intervals at alpha/2 give simultaneous coverage of at least
    1-alpha; averaging their endpoints bounds the equal-prior error.
    """
    ci0 = clopper_pearson(k0, n0, alpha / 2.0)
    ci1 = clopper_pearson(k1, n1, alpha / 2.0)
    combined = ((ci0[0] + ci1[0]) / 2.0, (ci0[1] + ci1[1]) / 2.0)
    return combined, ci0, ci1


def wilson(k: int, n: int, alpha: float = 0.05) -> Tuple[float, float]:
    """Wilson score interval (shorter than Clopper-Pearson, approximate coverage)."""
    if not (0 <= k <= n) or n <= 0:
        raise ValueError("require 0 <= k <= n and n > 0")
    z = float(stats.norm.ppf(1.0 - alpha / 2.0))
    p = k / n
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return float(centre - half), float(centre + half)


def required_n_two_proportions(p1: float, p2: float, alpha: float = 0.05, power: float = 0.8) -> int:
    """Per-arm n for a two-sided two-proportion z-test to detect p1 vs p2 (normal approximation)."""
    if p1 == p2:
        raise ValueError("p1 and p2 must differ")
    za = stats.norm.ppf(1.0 - alpha / 2.0)
    zb = stats.norm.ppf(power)
    pbar = 0.5 * (p1 + p2)
    num = (za * np.sqrt(2 * pbar * (1 - pbar)) + zb * np.sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2
    return int(np.ceil(num / (p1 - p2) ** 2))


def required_n_for_ci_halfwidth(p: float, halfwidth: float, alpha: float = 0.05) -> int:
    """Smallest n whose Wilson half-width at proportion p is <= halfwidth (worst case over the interval)."""
    n = 1
    while True:
        k = int(round(p * n))
        lo, hi = wilson(k, n, alpha)
        if 0.5 * (hi - lo) <= halfwidth:
            return n
        n = int(n * 1.05) + 1


def bootstrap_ci(x: Sequence[float], stat: Callable[[np.ndarray], float], rng: np.random.Generator,
                 n_boot: int = 4000, alpha: float = 0.05) -> Tuple[float, float]:
    """Percentile bootstrap CI. n_boot sets the resolution floor 1/n_boot on tail probabilities."""
    arr = np.asarray(x, dtype=float)
    if arr.size == 0:
        raise ValueError("empty sample")
    idx = rng.integers(0, arr.size, size=(n_boot, arr.size))
    vals = np.array([stat(arr[i]) for i in idx])
    return float(np.quantile(vals, alpha / 2)), float(np.quantile(vals, 1 - alpha / 2))


def holm(pvalues: Sequence[float]) -> np.ndarray:
    """Holm-Bonferroni adjusted p-values (step-down, monotone)."""
    p = np.asarray(pvalues, dtype=float)
    order = np.argsort(p)
    m = p.size
    adj = np.empty(m)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, (m - rank) * p[i])
        adj[i] = min(1.0, running)
    return adj


def two_proportion_exact_p(k1: int, n1: int, k2: int, n2: int) -> float:
    """Two-sided Fisher exact p-value for two binomial samples."""
    return float(stats.fisher_exact([[k1, n1 - k1], [k2, n2 - k2]])[1])
