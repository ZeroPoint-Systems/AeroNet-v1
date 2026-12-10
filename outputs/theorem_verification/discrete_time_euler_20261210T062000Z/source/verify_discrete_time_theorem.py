#!/usr/bin/env python3
"""Verify the sampled-data perturbation identity and boundary cases exactly."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import sympy as sp


def companion_gain(order: int, pole_rate: sp.Rational) -> list[sp.Rational]:
    return [sp.binomial(order, degree) * pole_rate ** (order - degree)
            for degree in range(order)]


def sampled_matrix(order: int, gain: list[sp.Rational], step: sp.Rational,
                   row: int, perturbation: sp.Rational) -> sp.Matrix:
    continuous = sp.zeros(order)
    for index in range(order - 1):
        continuous[index, index + 1] = 1
    for index, value in enumerate(gain):
        continuous[order - 1, index] = -value
    continuous[row, order - 1] -= perturbation
    return sp.eye(order) + step * continuous


def polynomial_identity(order: int, gain: list[sp.Rational], step: sp.Rational,
                        row: int, perturbation: sp.Rational) -> bool:
    variable = sp.Symbol("z")
    degree_offset = order - 2 - row
    baseline = sum(gain[j] * sp.Symbol("s") ** j for j in range(order))
    baseline += sp.Symbol("s") ** order
    continuous_variable = sp.Symbol("s")
    perturbed = baseline - perturbation * sum(
        gain[j] * continuous_variable ** (degree_offset + j)
        for j in range(row + 1)
    )
    mapped = sp.Poly(
        step ** order * perturbed.subs(continuous_variable, (variable - 1) / step),
        variable,
    )
    actual = sp.Poly(sampled_matrix(order, gain, step, row, perturbation)
                     .charpoly(variable).as_expr(), variable)
    return sp.Poly(mapped.as_expr() - actual.as_expr(), variable).is_zero


def run(output: Path) -> dict[str, object]:
    settings = [
        (sp.Rational(1, 4), sp.Rational(2, 3)),
        (sp.Rational(1, 2), sp.Rational(3, 5)),
        (sp.Rational(1, 10), sp.Rational(4, 5)),
    ]
    variable = sp.Symbol("s")
    cases: list[dict[str, object]] = []
    identity_checks = 0
    threshold_boundary_checks = 0
    above_threshold_checks = 0
    minimum_boundary_radius = float("inf")
    maximum_above_radius = 0.0

    h_symbol, epsilon_symbol, state_symbol, noise_symbol = sp.symbols(
        "h epsilon x sigma", positive=True
    )
    mean_difference = sp.Matrix([h_symbol * epsilon_symbol * state_symbol, 0])
    covariance = noise_symbol ** 2 * h_symbol * sp.eye(2)
    one_step_kl = sp.simplify(
        (mean_difference.T * covariance.inv() * mean_difference)[0] / 2
    )
    expected_one_step_kl = (
        h_symbol * epsilon_symbol ** 2 * state_symbol ** 2 / (2 * noise_symbol ** 2)
    )
    if sp.simplify(one_step_kl - expected_one_step_kl) != 0:
        raise AssertionError("one-step Gaussian KL expression did not simplify")

    rate_symbol = sp.symbols("omega", positive=True)
    limiting_factor = sp.limit(
        ((1 - sp.exp(-rate_symbol * h_symbol)) / h_symbol) ** 2,
        h_symbol, 0, dir="+",
    )
    if sp.simplify(limiting_factor - rate_symbol ** 2) != 0:
        raise AssertionError("discrete margin did not recover its continuous limit")

    for step, margin in settings:
        pole_rate = (1 - margin) / step
        for order in range(2, 10):
            gain = companion_gain(order, pole_rate)
            baseline_poly = sum(gain[j] * variable ** j for j in range(order))
            baseline_poly += variable ** order
            for row in range(order - 1):
                exponent = order - 2 - row
                combinatorial = sp.binomial(order, exponent)
                threshold = combinatorial * (step / (1 - margin)) ** exponent

                if not polynomial_identity(order, gain, step, row, threshold):
                    raise AssertionError(
                        f"characteristic identity failed at h={step}, q={margin}, "
                        f"r={order}, k={row}"
                    )
                identity_checks += 1

                exact_coefficients = sp.Poly(
                    baseline_poly - threshold * sum(
                        gain[j] * variable ** (exponent + j)
                        for j in range(row + 1)
                    ), variable,
                )
                if exact_coefficients.nth(exponent) != 0:
                    raise AssertionError("threshold coefficient did not cancel exactly")

                boundary_matrix = sampled_matrix(order, gain, step, row, threshold)
                boundary_eigenvalues = np.linalg.eigvals(
                    np.array(boundary_matrix, dtype=np.float64)
                )
                boundary_radius = float(np.max(np.abs(boundary_eigenvalues)))
                if exponent == 0:
                    mapped_boundary_root = bool(
                        sp.Poly(exact_coefficients, variable).nth(0) == 0
                    )
                    if not mapped_boundary_root:
                        raise AssertionError("m=0 threshold must have the unit root z=1")
                    boundary_class = "unit_root"
                else:
                    if boundary_radius <= 1.0 + 2e-7:
                        raise AssertionError(
                            f"numerical boundary check did not show an exterior root: "
                            f"r={order}, k={row}, rho={boundary_radius}"
                        )
                    boundary_class = "outside_unit_disc_numerically"
                threshold_boundary_checks += 1
                minimum_boundary_radius = min(minimum_boundary_radius, boundary_radius)

                above = threshold * sp.Rational(1001, 1000)
                above_matrix = sampled_matrix(order, gain, step, row, above)
                above_eigenvalues = np.linalg.eigvals(np.array(above_matrix, dtype=np.float64))
                above_radius = float(np.max(np.abs(above_eigenvalues)))
                if above_radius <= 1.0 + 2e-7:
                    raise AssertionError(
                        f"above-threshold numerical check failed: "
                        f"r={order}, k={row}, rho={above_radius}"
                    )
                above_threshold_checks += 1
                maximum_above_radius = max(maximum_above_radius, above_radius)
                cases.append({
                    "step_size": str(step),
                    "spectral_radius_limit": str(margin),
                    "order": order,
                    "perturbed_row": row,
                    "m": exponent,
                    "critical_perturbation": str(threshold),
                    "boundary_spectral_radius_numeric": boundary_radius,
                    "boundary_result": boundary_class,
                    "spectral_radius_at_1_001_threshold": above_radius,
                    "characteristic_identity_exact": True,
                    "critical_coefficient_zero_exact": True,
                })

    counterexample_step = sp.Rational(3, 10)
    counterexample_rate = sp.Integer(10)
    counterexample_gain = [counterexample_rate ** 2, 2 * counterexample_rate]
    counterexample_matrix = sp.Matrix([[0, 1], [0, 0]]) - sp.Matrix(
        [[0], [1]]
    ) * sp.Matrix([counterexample_gain])
    counterexample_sampled = sp.eye(2) + counterexample_step * counterexample_matrix
    counterexample_polynomial = sp.Poly(
        counterexample_sampled.charpoly(sp.Symbol("z")).as_expr(), sp.Symbol("z")
    )
    if sp.expand(counterexample_polynomial.as_expr() - (sp.Symbol("z") + 2) ** 2) != 0:
        raise AssertionError("Euler instability counterexample changed")

    result: dict[str, object] = {
        "evidence_level": "exact_symbolic_identity_with_finite_numerical_eigenvalue_checks",
        "settings": [
            {"step_size": str(step), "spectral_radius_limit": str(margin)}
            for step, margin in settings
        ],
        "orders": [2, 9],
        "case_count": len(cases),
        "exact_characteristic_identity_checks": identity_checks,
        "exact_threshold_coefficient_checks": threshold_boundary_checks,
        "numerical_above_threshold_checks": above_threshold_checks,
        "one_step_gaussian_kl_identity_exact": True,
        "continuous_limit_factor_exact": str(limiting_factor),
        "euler_counterexample": {
            "continuous_closed_loop_poles": [-10, -10],
            "step_size": "3/10",
            "sampled_characteristic_polynomial": "(z + 2)^2",
            "sampled_spectral_radius": 2.0,
        },
        "minimum_boundary_spectral_radius_over_cases": minimum_boundary_radius,
        "maximum_spectral_radius_at_1_001_threshold": maximum_above_radius,
        "cases": cases,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run(args.output)
    print(json.dumps({key: value for key, value in result.items() if key != "cases"}, indent=2))


if __name__ == "__main__":
    main()
