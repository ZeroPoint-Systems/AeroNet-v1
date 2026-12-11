#!/usr/bin/env python3
"""AN-T2 reduced-model sensitivity over OU policies, noise and time resolution."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from an_t2_probability_campaign import run_case


def main() -> None:
    out = Path("outputs/theorem_an_t2_sensitivity")
    out.mkdir(parents=True, exist_ok=True)
    policies = [(5.0, 0.5), (5.0, 2.0), (10.0, 0.5), (10.0, 2.0)]
    sigmas, resolutions, factors = (0.5, 1.0), (128, 512), (0.5, 1.0, 2.0)
    n = 3000
    rows, raw = [], []
    case_index = 0
    for centre, lam in policies:
        for sigma in sigmas:
            for steps in resolutions:
                for factor in factors:
                    seed = 20261230 + case_index
                    row, samples = run_case(4, 1, 2.0, 0.05, factor, n, steps,
                                            seed, sigma=sigma, lam=lam, centre=centre)
                    row.update({"policy_centre": centre, "policy_lambda": lam,
                                "case_id": f"s{sigma:g}_n{steps}_f{factor:g}"})
                    rows.append(row)
                    raw.append(samples)
                    case_index += 1
    with (out / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader(); w.writerows(rows)
    np.savez_compressed(out / "raw_likelihoods.npz", values=np.stack(raw))
    config = {"claim_scope": "reduced-model simulation only; not a proof or aerospace validation",
              "model": "same canonical two-point pair and OU informative coordinate as base campaign",
              "r": 4, "k": 1, "bandwidth": 2.0, "delta": 0.05,
              "policies_centre_lambda": policies, "sigma_values": sigmas,
              "resolutions_steps": resolutions, "horizon_factors": factors,
              "replicates_per_hypothesis_case": n,
              "seed_rule": "20261230 + case_index"}
    (out / "config.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8", newline="\n")
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, axes = plt.subplots(2, 2, figsize=(11, 7), sharey=True)
        for ax, (centre, lam) in zip(axes.flat, policies):
            subset = [r for r in rows if r["policy_centre"] == centre and r["policy_lambda"] == lam]
            for sigma in sigmas:
                for steps in resolutions:
                    line = [r for r in subset if r["sigma"] == sigma and r["steps"] == steps]
                    line.sort(key=lambda r: r["budget_factor"])
                    ax.plot([r["budget_factor"] for r in line], [r["equal_prior_error"] for r in line],
                            marker="o", label=f"σ={sigma:g}, N={steps}")
            ax.set_title(f"OU centre={centre:g}, λ={lam:g}")
            ax.set_xlabel("Horizon / sufficient bound horizon")
            ax.grid(True, alpha=.25)
        axes[0, 0].set_ylabel("Equal-prior error")
        axes[1, 0].set_ylabel("Equal-prior error")
        axes[0, 0].legend(fontsize=7)
        fig.suptitle("AN-T2 reduced-model policy and resolution sensitivity")
        fig.tight_layout()
        fig.savefig(out / "policy_sensitivity.png", dpi=180)
        fig.savefig(out / "policy_sensitivity.pdf")
        plt.close(fig)
    except Exception as exc:
        (out / "figure_failure.txt").write_text(repr(exc) + "\n", encoding="utf-8", newline="\n")
    manifest = {}
    for p in sorted(out.iterdir()):
        if p.is_file() and p.name != "SHA256SUMS.json":
            manifest[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
    (out / "SHA256SUMS.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    by_factor = {
        factor: float(np.mean([r["equal_prior_error"] for r in rows
                               if r["budget_factor"] == factor]))
        for factor in factors
    }
    print(json.dumps({"cases": len(rows), "replicates_per_hypothesis_case": n,
                      "mean_error_by_horizon_factor": by_factor,
                      "all_adjusted_interval_lowers_above_bh": all(
                          r["equal_prior_ci95_bonferroni_low"] >= r["bh_lower_bound_at_horizon"] for r in rows)}, indent=2))


if __name__ == "__main__":
    main()
