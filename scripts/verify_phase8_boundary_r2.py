"""Exact 2x2 boundary check for Phase VIII AN-T1 (stdlib only).

This is an independent algebraic check of the stated canonical model for
r=2, k=0, omega_c=1, and K=[1, 2]. It does not verify the minimax theorem.
"""

from fractions import Fraction as F


def closed_loop(epsilon: F) -> tuple[tuple[F, F], tuple[F, F]]:
    # A0 = [[0, 1], [0, 0]], B0 = [0, 1]^T, A2 = A0 - eps*e0*e1^T.
    # K = [1, 2]. Return A2 - B0*K using exact rational arithmetic.
    return ((F(0), F(1) - epsilon), (F(-1), F(-2)))


def trace_det(matrix: tuple[tuple[F, F], tuple[F, F]]) -> tuple[F, F]:
    (a, b), (c, d) = matrix
    return a + d, a * d - b * c


def main() -> None:
    # The unperturbed characteristic polynomial is s^2 + 2s + 1=(s+1)^2.
    assert trace_det(closed_loop(F(0))) == (F(-2), F(1))

    # Mandate threshold: C(2, 0)*1^0 = 1. At equality, p(s)=s(s+2).
    boundary = trace_det(closed_loop(F(1)))
    assert boundary == (F(-2), F(0))
    print("epsilon=1: characteristic polynomial s^2 + 2s; eigenvalues {0, -2}")

    # Just beyond the boundary, determinant < 0, so the real eigenvalues have
    # opposite signs and one is strictly positive.
    beyond = trace_det(closed_loop(F(101, 100)))
    assert beyond == (F(-2), F(-1, 100))
    print("epsilon=1.01: characteristic polynomial s^2 + 2s - 0.01; one eigenvalue > 0")


if __name__ == "__main__":
    main()
