#!/usr/bin/env python3
"""Independent eigenvalue-sensitivity experiment for repeated and simple poles."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def spectral_abscissa(a: np.ndarray) -> float:
    return float(np.max(np.linalg.eigvals(a).real))


def main() -> None:
    out = Path("outputs/theorem_verification/gate_g3/independent_sensitivity")
    out.mkdir(parents=True, exist_ok=True)
    epsilons = np.geomspace(1e-8, 1e-3, 8)
    orders = (2, 3, 4, 5, 6)
    rows = []
    curves = {}
    for r in orders:
        identity = np.eye(r)
        shift = np.diag(np.ones(r - 1), 1)
        repeated = -2.0 * identity + shift
        closure = np.zeros((r, r)); closure[-1, 0] = 1.0
        diagonal = np.zeros((r, r)); diagonal[0, 0] = 1.0
        simple = np.diag(-np.arange(2.0, 2.0 + r))
        dense = np.ones((r, r)) / r
        cases = (("defective_closure", repeated, closure, 1.0 / r),
                 ("defective_diagonal", repeated, diagonal, 1.0),
                 ("simple_poles_dense", simple, dense, 1.0))
        for name, base, direction, expected in cases:
            alpha0 = spectral_abscissa(base)
            shifts = []
            for eps in epsilons:
                alpha = spectral_abscissa(base + eps * direction)
                response = alpha - alpha0
                shifts.append(response)
                rows.append({"order": r, "case": name, "epsilon": eps,
                             "baseline_abscissa": alpha0, "perturbed_abscissa": alpha,
                             "abscissa_shift": response, "expected_asymptotic_exponent": expected,
                             "eigenvalues": json.dumps([[float(z.real), float(z.imag)]
                                                        for z in np.linalg.eigvals(base + eps * direction)])})
            slope = float(np.polyfit(np.log(epsilons), np.log(np.abs(shifts)), 1)[0])
            curves[(r, name)] = (shifts, expected, slope)
    with (out / "eigenvalue_sensitivity.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader(); w.writerows(rows)
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2), sharey=False)
    names = ("defective_closure", "defective_diagonal", "simple_poles_dense")
    titles = ("Defective Jordan chain, closing perturbation",
              "Defective chain, diagonal perturbation", "Distinct simple poles, dense perturbation")
    for ax, name, title in zip(axes, names, titles):
        for r in orders:
            ys, expected, slope = curves[(r, name)]
            ax.loglog(epsilons, np.abs(ys), "o-", label=f"r={r}; fit {slope:.3f}; target {expected:.3f}")
        ax.set_title(title, fontsize=9); ax.set_xlabel("Perturbation magnitude ε")
        ax.set_ylabel("Absolute spectral-abscissa shift")
        ax.grid(True, which="both", alpha=.25); ax.legend(fontsize=6)
    fig.suptitle("Gate-G3: sensitivity depends on defectiveness and perturbation direction")
    fig.tight_layout(); fig.savefig(out / "sensitivity.png", dpi=180); fig.savefig(out / "sensitivity.pdf")
    plt.close(fig)
    config = {"orders": orders, "epsilon": [float(x) for x in epsilons],
              "matrix_families": {"defective_closure": "-2 I + superdiagonal shift; E=e_(r-1)e_0^T; exact shift ε^(1/r)",
                                  "defective_diagonal": "same Jordan matrix; E=e_0e_0^T; exact spectral-abscissa shift ε",
                                  "simple_poles_dense": "diag(-2,...,-r-1); E=ones/r; simple-eigenvalue perturbation is O(ε)"},
              "evidence_class": "deterministic numerical eigensolve with analytic reference; not aerospace validation"}
    (out / "config.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8", newline="\n")
    slopes = {f"r{r}_{name}": curves[(r, name)][2] for r in orders for name in names}
    (out / "slopes.json").write_text(json.dumps(slopes, indent=2) + "\n", encoding="utf-8", newline="\n")
    manifest = {}
    for p in sorted(out.iterdir()):
        if p.is_file() and p.name != "SHA256SUMS.json":
            manifest[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
    (out / "SHA256SUMS.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"rows": len(rows), "orders": len(orders), "slope_fit_example_r4":
                      {name: curves[(4, name)][2] for name in names}}, indent=2))


if __name__ == "__main__":
    main()
