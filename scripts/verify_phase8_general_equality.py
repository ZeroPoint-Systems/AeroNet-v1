#!/usr/bin/env python3
"""Exact checks of the Phase VIII repeated-pole equality boundary."""

from fractions import Fraction
from math import comb


def coefficients(r: int, omega: Fraction, epsilon: Fraction) -> list[Fraction]:
    values = [Fraction(comb(r, j)) * omega ** (r - j) for j in range(r + 1)]
    for j in range(r - 1):
        values[j] -= epsilon * Fraction(comb(r, j)) * omega ** (r - j)
    return values


def main() -> int:
    omega = Fraction(3, 2)
    for r in range(2, 21):
        at_boundary = coefficients(r, omega, Fraction(1))
        expected = [Fraction(0)] * (r - 1) + [r * omega, Fraction(1)]
        assert at_boundary == expected

        above_threshold = coefficients(r, omega, Fraction(101, 100))
        assert above_threshold[0] == -omega**r / 100
        assert above_threshold[-1] == 1
    print(
        "Exact Fraction checks passed for r=2..20 at omega_c=3/2. "
        "At equality p_epsilon=s^(r-1)(s+r*omega_c), with alpha=0. "
        "At epsilon=101/100 the constant is negative and the leading term is positive, "
        "so a positive real root exists."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
