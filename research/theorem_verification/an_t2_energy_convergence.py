#!/usr/bin/env python3
"""Check trapezoidal path-energy integration against the analytic OU moment."""
from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from scipy.stats import norm


def analytic_energy(T: float, centre: float, sigma: float, lam: float) -> float:
    return centre**2 * T + sigma**2 / (2 * lam) * (T - (1 - math.exp(-2 * lam * T)) / (2 * lam))


def main() -> None:
    out = Path("outputs/theorem_an_t2_probability/convergence")
    out.mkdir(parents=True, exist_ok=True)
    T, centre, sigma, lam, n = 2.0, 10.0, 1.0, 1.0, 10000
    exact = analytic_energy(T, centre, sigma, lam)
    rows = []
    for si, steps in enumerate((32, 64, 128, 256, 512)):
        dt = T / steps
        rng = np.random.default_rng(20261220 + si)
        x = np.full(n, centre)
        integ = np.zeros(n)
        decay = math.exp(-lam * dt)
        sd = math.sqrt(sigma**2 * (-math.expm1(-2 * lam * dt)) / (2 * lam))
        for _ in range(steps):
            old = x
            x = centre + (old - centre) * decay + sd * rng.standard_normal(n)
            integ += 0.5 * (old**2 + x**2) * dt
        mean = float(integ.mean())
        se = float(integ.std(ddof=1) / math.sqrt(n))
        z = float(norm.ppf(0.975))
        grid_t = np.linspace(0.0, T, steps + 1)
        grid_moment = centre**2 + sigma**2 / (2 * lam) * (1 - np.exp(-2 * lam * grid_t))
        trap_expectation = float(dt * (0.5 * grid_moment[0] + grid_moment[1:-1].sum() + 0.5 * grid_moment[-1]))
        rows.append({"steps": steps, "dt_s": dt, "replicates": n,
                     "seed": 20261220 + si, "analytic_expected_integral": exact,
                     "sample_mean_integral": mean, "standard_error": se,
                     "relative_bias": (mean - exact) / exact,
                     "exact_expected_trapezoid_integral": trap_expectation,
                     "deterministic_quadrature_relative_bias": (trap_expectation - exact) / exact,
                     "ci95_low": mean - z * se, "ci95_high": mean + z * se,
                     "analytic_inside_ci": mean - z * se <= exact <= mean + z * se})
    with (out / "energy_convergence.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader(); w.writerows(rows)
    payload = {"T_s": T, "centre": centre, "sigma": sigma, "lambda": lam,
               "replicates_per_resolution": n, "design": "same exact-transition OU model as AN-T2 campaign; trapezoid integral",
               "status": "simulated numerical convergence check; not theorem proof"}
    (out / "config.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(7, 4.5))
        ax.errorbar([r["dt_s"] for r in rows], [r["relative_bias"] for r in rows],
                    yerr=[1.96 * r["standard_error"] / exact for r in rows], fmt="o", capsize=3,
                    label="Monte Carlo mean ± 95% CI")
        ax.plot([r["dt_s"] for r in rows], [r["deterministic_quadrature_relative_bias"] for r in rows],
                "s-", label="Exact expected trapezoid bias")
        ax.axhline(0, color="black", lw=1)
        ax.set(xscale="log", xlabel="Time step (s)", ylabel="Relative energy-integral error",
               title="OU path-energy quadrature convergence")
        ax.grid(True, which="both", alpha=.25); ax.legend(); fig.tight_layout()
        fig.savefig(out / "energy_convergence.png", dpi=180); fig.savefig(out / "energy_convergence.pdf")
        plt.close(fig)
    except Exception as exc:
        (out / "figure_failure.txt").write_text(repr(exc) + "\n", encoding="utf-8", newline="\n")
    manifest = {}
    for p in sorted(out.iterdir()):
        if p.is_file() and p.name != "SHA256SUMS.json":
            manifest[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
    (out / "SHA256SUMS.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"analytic_integral": exact, "resolutions": len(rows),
                      "deterministic_biases": [r["deterministic_quadrature_relative_bias"] for r in rows],
                      "max_abs_relative_bias": max(abs(r["relative_bias"]) for r in rows),
                      "analytic_inside_all_95pct_intervals": all(r["analytic_inside_ci"] for r in rows)}, indent=2))


if __name__ == "__main__":
    main()
