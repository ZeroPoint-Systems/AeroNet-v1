#!/usr/bin/env python3
"""Exact Routh–Hurwitz threshold sensitivity in the repeated-pole family."""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

from aeronet_verify.hurwitz import critical_perturbation, vieta_bound


def main() -> None:
    out = Path("outputs/theorem_verification/an_t1_threshold_sensitivity")
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    ws = (0.5, 1.0, 2.0)
    for r in range(2, 7):
        for k in range(r - 1):
            for j in range(k + 1, r):
                m = j - 1 - k
                vals = []
                for wc in ws:
                    result = critical_perturbation(r, k, j, wc, sign=-1)
                    bound = vieta_bound(r, k, j, wc)
                    vals.append(result.delta_star)
                    rows.append({"r": r, "k": k, "j": j, "m": m, "bandwidth": wc,
                                 "exact_critical_magnitude": result.delta_star,
                                 "exact_root": result.delta_star_exact,
                                 "vieta_sufficient_threshold": bound,
                                 "critical_over_vieta": result.delta_star / bound,
                                 "first_vanishing_hurwitz_minor": result.binding_minor})
                slope = float(np.polyfit(np.log(ws), np.log(vals), 1)[0])
                for row in rows[-3:]:
                    row["fitted_log_slope_over_bandwidth"] = slope
                    row["predicted_slope_for_scaled_repeated_pole_family"] = -m
    with (out / "thresholds.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader(); w.writerows(rows)
    config = {"orders": [2, 3, 4, 5, 6], "bandwidths": ws,
              "perturbation": "-epsilon e_k e_j^T, k<j",
              "nominal_family": "companion matrix with all poles at -omega_c",
              "method": "exact SymPy real-root isolation of Routh-Hurwitz principal minors",
              "scope": "repeated-pole numerical family; does not replace controller-uniform proof"}
    (out / "config.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8", newline="\n")
    ratios = [r["critical_over_vieta"] for r in rows]
    slopes = [r["fitted_log_slope_over_bandwidth"] for r in rows if r["bandwidth"] == 2.0]
    (out / "summary.json").write_text(json.dumps({"rows": len(rows), "pair_count": len(rows) // 3,
        "ratio_min": min(ratios), "ratio_max": max(ratios),
        "max_abs_slope_residual": max(abs(r["fitted_log_slope_over_bandwidth"] - r["predicted_slope_for_scaled_repeated_pole_family"])
                                       for r in rows if r["bandwidth"] == 2.0)}, indent=2) + "\n",
        encoding="utf-8", newline="\n")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))
    for r in range(2, 7):
        subset = [x for x in rows if x["r"] == r and x["bandwidth"] == 1.0]
        axes[0].scatter([x["m"] for x in subset], [x["critical_over_vieta"] for x in subset],
                        s=24, alpha=.7, label=f"r={r}")
    axes[0].set(xlabel="q = j − 1 − k", ylabel="Exact threshold / Vieta sufficient threshold",
                title="Conservatism at ωc = 1", ylim=(0, 1.05))
    axes[0].grid(True, alpha=.25); axes[0].legend(fontsize=7)
    for k, j in ((0, 1), (0, 2), (1, 3), (2, 4)):
        subset = sorted([x for x in rows if x["r"] == 5 and x["k"] == k and x["j"] == j],
                        key=lambda x: x["bandwidth"])
        axes[1].loglog([x["bandwidth"] for x in subset],
                       [x["exact_critical_magnitude"] for x in subset], "o-",
                       label=f"k={k}, j={j}, q={j-1-k}")
    axes[1].set(xlabel="Bandwidth ωc", ylabel="Exact critical perturbation",
                title="Bandwidth scaling, r = 5")
    axes[1].grid(True, which="both", alpha=.25); axes[1].legend(fontsize=7)
    fig.tight_layout(); fig.savefig(out / "threshold_sensitivity.png", dpi=180); fig.savefig(out / "threshold_sensitivity.pdf")
    plt.close(fig)
    manifest = {}
    for p in sorted(out.iterdir()):
        if p.is_file() and p.name != "SHA256SUMS.json":
            manifest[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
    (out / "SHA256SUMS.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    print((out / "summary.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
