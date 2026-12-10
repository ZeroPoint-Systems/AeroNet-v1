"""Exact coefficient and positive-root check for the Phase IX r=4, k=1 case."""

from fractions import Fraction as F


def polynomial(s: F) -> F:
    """Evaluate s^4 + 4 s^3 - 10 s^2 + 1 exactly."""
    return s**4 + 4 * s**3 - 10 * s**2 + 1


def main() -> None:
    # K=[1,4,6,4] gives the baseline (s+1)^4 and the stated threshold is 4.
    # The Phase IX resolvent identity subtracts 4*(s + 4s^2).
    p_03 = polynomial(F(3, 10))
    p_04 = polynomial(F(2, 5))
    assert p_03 == F(2161, 10000) > 0
    assert p_04 == F(-199, 625) < 0
    print("p(s)=s^4 + 4s^3 - 10s^2 + 1")
    print("coefficient(s^2) = -10; p(0.3) = 2161/10000 > 0")
    print("p(0.4) = -199/625 < 0; continuity gives a positive real root")
    print("The Phase IX neighbouring-coefficient assertion is false for this case.")


if __name__ == "__main__":
    main()
