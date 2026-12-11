#!/usr/bin/env python3
"""Measure how quickly the AN-T2 BH lower bound becomes numerically weak."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from an_t2_probability_campaign import run_case


def main() -> None:
    out = Path("outputs/theorem_an_t2_bound_tightness")
    out.mkdir(parents=True, exist_ok=True)
    factors, n = (1.0, 2.0, 5.0, 10.0, 20.0), 20000
    rows, raw = [], []
    for i, factor in enumerate(factors):
        row, samples = run_case(4, 1, 2.0, 0.05, factor, n, 512, 20261240 + i)
        row["case_id"] = f"horizon_factor_{factor:g}"
        rows.append(row); raw.append(samples)
    with (out / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader(); w.writerows(rows)
    np.savez_compressed(out / "raw_likelihoods.npz", values=np.stack(raw))
    config = {"r": 4, "k": 1, "bandwidth": 2.0, "delta": 0.05,
              "policy": "OU, centre=10, lambda=1, sigma=1", "steps": 512,
              "horizon_factors": factors, "replicates_per_hypothesis_case": n,
              "classification": "reduced-model simulation; bound tightness illustration only"}
    (out / "config.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8", newline="\n")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7, 4.7))
    x = [r["budget_factor"] for r in rows]
    err = [r["equal_prior_error"] for r in rows]
    low = [r["equal_prior_ci95_bonferroni_low"] for r in rows]
    high = [r["equal_prior_ci95_bonferroni_high"] for r in rows]
    bh = [r["bh_lower_bound_at_horizon"] for r in rows]
    ax.loglog(x, err, "o-", label="Empirical equal-prior error")
    ax.fill_between(x, low, high, alpha=.2, label="Bonferroni 95% interval")
    ax.loglog(x, bh, "s--", label="Bretagnolle–Huber lower bound")
    ax.set(xlabel="Horizon / sufficient bound horizon", ylabel="Error probability",
           title="AN-T2 bound tightness in one reduced policy")
    ax.grid(True, which="both", alpha=.25); ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(out / "bound_tightness.png", dpi=180); fig.savefig(out / "bound_tightness.pdf")
    plt.close(fig)
    summary = {"cases": len(rows), "mean_error_to_bh_ratio": float(np.mean([
        r["equal_prior_error"] / r["bh_lower_bound_at_horizon"] for r in rows])),
        "minimum_bh_bound": min(bh), "maximum_bh_bound": max(bh),
        "scope": "observed conservatism in one simulated policy; does not challenge theorem validity"}
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n")
    manifest = {}
    for p in sorted(out.iterdir()):
        if p.is_file() and p.name != "SHA256SUMS.json":
            manifest[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
    (out / "SHA256SUMS.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
