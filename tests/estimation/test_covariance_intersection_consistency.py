"""Seeded finite-sample check of CI under one correlated-error model."""

import numpy as np

from simulation.estimation.covariance_intersection_core import fuse_gaussians


def test_seeded_correlated_estimates_do_not_exceed_ci_covariance_by_large_margin():
    covariance_a = np.diag([1.0, 4.0])
    covariance_b = np.diag([4.0, 1.0])
    cross_covariance = 0.9 * np.eye(2)
    joint_covariance = np.block(
        [[covariance_a, cross_covariance], [cross_covariance, covariance_b]]
    )
    _, reported_covariance, weight = fuse_gaussians(
        np.zeros(2), covariance_a, np.zeros(2), covariance_b, grid_size=201
    )

    rng = np.random.default_rng(20261210)
    errors = rng.multivariate_normal(np.zeros(4), joint_covariance, size=30_000)
    errors_a, errors_b = errors[:, :2], errors[:, 2:]
    information_a = np.linalg.inv(covariance_a)
    information_b = np.linalg.inv(covariance_b)
    gain_a = reported_covariance @ (weight * information_a)
    gain_b = reported_covariance @ ((1.0 - weight) * information_b)
    fused_errors = errors_a @ gain_a.T + errors_b @ gain_b.T
    empirical_covariance = np.cov(fused_errors, rowvar=False, bias=True)

    # Finite-sample tolerance; this is one model check, not a proof of CI.
    assert np.linalg.eigvalsh(reported_covariance - empirical_covariance).min() > -0.06
