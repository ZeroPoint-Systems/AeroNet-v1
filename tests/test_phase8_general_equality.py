import importlib.util
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/verify_phase8_general_equality.py"
SPEC = importlib.util.spec_from_file_location("phase8_general_equality", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
VERIFIER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VERIFIER)


def test_general_repeated_pole_boundary_uses_exact_rational_coefficients(capsys):
    assert VERIFIER.main() == 0
    output = capsys.readouterr().out
    assert "r=2..20" in output
    assert "alpha=0" in output
    assert "positive real root exists" in output
