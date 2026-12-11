#!/usr/bin/env python3
"""Monte Carlo check of the AN-T2 two-point testing bound in a reduced SDE.

This is a numerical illustration for one fixed admissible policy, not a proof.
It uses the exact OU transition for the informative state and the conditional
Gaussian likelihood ratio; raw replicate likelihoods are retained.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform
from pathlib import Path

import numpy as np
from scipy.stats import norm


def wilson(successes: int, n: int, alpha: float) -> tuple[float, float]:
    z = float(norm.ppf(1 - alpha / 2))
    p = successes / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, centre - half), min(1.0, centre + half)


def run_case(r: int, k: int, wc: float, delta: float, factor: float,
             n: int, steps: int, seed: int, sigma: float = 1.0,
             lam: float = 1.0, centre: float = 10.0) -> dict:
    m = r - 2 - k
    threshold = math.comb(r, m) * wc ** (-m)
    eps = 1.2 * threshold
    energy_bound = centre**2 + sigma**2 / (2 * lam)
    t_min = 2 * sigma**2 * math.log(1 / (4 * delta)) / (eps**2 * energy_bound)
    horizon = factor * t_min
    dt = horizon / steps
    rng = np.random.default_rng(seed)
    x = np.full(n, centre, dtype=np.float64)
    integral = np.zeros(n, dtype=np.float64)
    variance_step = sigma**2 * (-math.expm1(-2 * lam * dt)) / (2 * lam)
    decay = math.exp(-lam * dt)
    for _ in range(steps):
        old = x
        x = centre + (old - centre) * decay + math.sqrt(variance_step) * rng.standard_normal(n)
        integral += 0.5 * (old * old + x * x) * dt
    information = eps**2 * integral / (2 * sigma**2)
    # Conditional log likelihood ratio is Normal(+-information, 2*information).
    noise = rng.standard_normal((2, n))
    llr_h0 = -information + np.sqrt(2 * information) * noise[0]
    llr_h1 = information + np.sqrt(2 * information) * noise[1]
    # Equal-prior likelihood-ratio decision. Separate errors are retained.
    e0 = int(np.count_nonzero(llr_h0 >= 0))
    e1 = int(np.count_nonzero(llr_h1 < 0))
    # Bonferroni-adjusted Wilson intervals for the two error probabilities.
    ci0 = wilson(e0, n, 0.05 / 2)
    ci1 = wilson(e1, n, 0.05 / 2)
    return {
        "r": r, "k": k, "m": m, "bandwidth": wc, "delta": delta,
        "budget_factor": factor, "replicates": n, "steps": steps,
        "seed": seed, "sigma": sigma, "policy_lambda": lam,
        "policy_centre": centre, "energy_bound": energy_bound,
        "epsilon": eps, "threshold_epsilon": threshold,
        "minimum_horizon_sufficient_bound": t_min, "horizon_s": horizon,
        "mean_information": float(np.mean(information)),
        "type_i_errors": e0, "type_i_rate": e0 / n,
        "type_i_ci95_bonferroni_low": ci0[0], "type_i_ci95_bonferroni_high": ci0[1],
        "type_ii_errors": e1, "type_ii_rate": e1 / n,
        "type_ii_ci95_bonferroni_low": ci1[0], "type_ii_ci95_bonferroni_high": ci1[1],
        "equal_prior_error": (e0 + e1) / (2 * n),
        "equal_prior_ci95_bonferroni_low": (ci0[0] + ci1[0]) / 2,
        "equal_prior_ci95_bonferroni_high": (ci0[1] + ci1[1]) / 2,
        "bh_lower_bound_at_horizon": 0.25 * math.exp(-eps**2 * energy_bound * horizon / (2 * sigma**2)),
        "max_replicate_time_average_energy_over_expected_bound": float(np.max(integral / horizon) / energy_bound),
    }, np.column_stack((llr_h0, llr_h1, information))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=Path("outputs/theorem_an_t2_probability"))
    ap.add_argument("--replicates", type=int, default=5000)
    ap.add_argument("--steps", type=int, default=256)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    cases = [(3, 0, 1.0), (4, 0, 2.0), (4, 1, 2.0), (5, 2, 4.0)]
    deltas, factors = (0.05, 0.10), (0.5, 1.0, 2.0)
    rows, arrays = [], []
    for ci, (r, k, wc) in enumerate(cases):
        for di, delta in enumerate(deltas):
            for fi, factor in enumerate(factors):
                seed = 20261211 + ci * 1000 + di * 100 + fi
                row, raw = run_case(r, k, wc, delta, factor, args.replicates,
                                    args.steps, seed)
                row["case_id"] = f"case_{ci:02d}_d{di}_f{fi}"
                rows.append(row)
                arrays.append(raw)
    fields = list(rows[0])
    with (args.out / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n"); writer.writeheader(); writer.writerows(rows)
    np.savez_compressed(args.out / "raw_likelihoods.npz", values=np.stack(arrays))
    config = {"model": "dx=(A0+h*epsilon*e_k*e_last^T)x dt + sigma I dW",
              "informative_policy": "dx_last=-lambda*(x_last-centre)dt+sigma dW; identical under both hypotheses",
              "decision": "equal-prior likelihood ratio threshold zero",
              "cases": cases, "deltas": deltas, "budget_factors": factors,
              "replicates_per_hypothesis_case": args.replicates, "steps": args.steps,
              "seed_rule": "20261211 + case_index*1000 + delta_index*100 + factor_index",
              "classification": "simulated; reduced SDE; one policy; not theorem proof"}
    (args.out / "config.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8", newline="\n")
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(8, 5))
        for ci, (r, k, wc) in enumerate(cases):
            rr = [x for x in rows if x["r"] == r and x["k"] == k and x["bandwidth"] == wc and x["delta"] == 0.05]
            ax.plot([x["budget_factor"] for x in rr], [x["equal_prior_error"] for x in rr], "o-", label=f"r={r}, k={k}, ωc={wc:g}")
        ax.set(xlabel="Horizon / sufficient lower-bound horizon", ylabel="Empirical equal-prior error",
               title="AN-T2 reduced-model testing campaign", ylim=(0, 0.55))
        ax.grid(True, alpha=.25); ax.legend(fontsize=8); fig.tight_layout()
        fig.savefig(args.out / "error_vs_horizon.png", dpi=180)
        fig.savefig(args.out / "error_vs_horizon.pdf")
        plt.close(fig)
    except Exception as exc:
        (args.out / "figure_failure.txt").write_text(repr(exc) + "\n", encoding="utf-8", newline="\n")
    manifest = {"python": platform.python_version(), "numpy": np.__version__}
    for path in sorted(args.out.iterdir()):
        if path.is_file() and path.name != "SHA256SUMS.json":
            manifest[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    (args.out / "SHA256SUMS.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"output": str(args.out), "cases": len(rows), "replicates_per_hypothesis_case": args.replicates,
                      "empirical_error_range": [min(x["equal_prior_error"] for x in rows), max(x["equal_prior_error"] for x in rows)]}, indent=2))


if __name__ == "__main__":
    main()
