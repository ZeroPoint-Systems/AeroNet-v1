#!/usr/bin/env python3
"""Rerun selected archived Phase VIII/IX computations into a chosen folder."""

from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import json
import platform
import sys
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    "phase8": ROOT / "research/source_archive/phase8_fundamental_limits/computational_verification.py",
    "phase9": ROOT / "research/source_archive/phase9_mathematical_establishment/computational_verification.py",
}


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load verifier: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_phase(name: str) -> dict:
    module = load_module(f"aeronet_{name}_archived_verifier", SOURCES[name])
    if name == "phase8":
        return {
            "sharpness_optimisation": module.check_sharpness_vieta(),
            "synthetic_sample_scaling": module.verify_sample_complexity_scaling(),
            "two_point_synthetic_simulation": module.verify_full_closed_loop_two_point_simulation(),
        }
    return {
        "finite_vieta_matrix_cases": module.verify_general_kj_vieta(),
        "dynamic_compensator_optimisation": module.test_dynamic_compensator_escape(),
        "synthetic_matching_upper_bound": module.verify_matching_upper_bound(),
        "coordinate_invariance": module.verify_coordinate_invariance_girsanov(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", choices=("phase8", "phase9", "both"), default="both")
    parser.add_argument("--output", type=Path, required=True, help="Output directory; must not already exist")
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    phases = ("phase8", "phase9") if args.phase == "both" else (args.phase,)
    log = io.StringIO()
    with contextlib.redirect_stdout(log):
        results = {phase: run_phase(phase) for phase in phases}
    try:
        import numpy
        import scipy
        versions = {"numpy": numpy.__version__, "scipy": scipy.__version__}
    except ImportError as exc:
        raise SystemExit(f"Missing verifier dependency: {exc}") from exc
    record = {
        "status": "executed exploratory computations; not proof or physical validation",
        "python": platform.python_version(),
        "dependencies": versions,
        "phases": results,
    }
    (out / "results.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    (out / "run.log").write_text(log.getvalue(), encoding="utf-8")
    print(log.getvalue(), end="")
    print(f"Wrote results to {out / 'results.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
