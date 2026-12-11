#!/usr/bin/env python3
"""Numerical coordinate-covariance and model-class ordering checks for AN-T4."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

import numpy as np


def spd(rng: np.random.Generator, n: int) -> np.ndarray:
    x = rng.standard_normal((n, n))
    return x @ x.T + np.eye(n) * 0.5


def score(noise: np.ndarray, delta: np.ndarray, augmented_covariance: np.ndarray) -> float:
    return float(np.trace(np.linalg.solve(noise, delta @ augmented_covariance @ delta.T)))


def main() -> None:
    out = Path("outputs/theorem_verification/an_t4")
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(20261211)
    rows = []
    for n in (2, 4, 8):
        m = 2
        for condition in (1.0, 10.0, 100.0, 1000.0):
            for rep in range(20):
                noise = spd(rng, n)
                covariance = spd(rng, n + m)
                delta = rng.standard_normal((n, n + m))
                q1, _ = np.linalg.qr(rng.standard_normal((n, n)))
                q2, _ = np.linalg.qr(rng.standard_normal((n, n)))
                singular = np.geomspace(1.0, 1.0 / condition, n)
                transform = q1 @ np.diag(singular) @ q2.T
                inverse = np.linalg.inv(transform)
                augment = np.eye(n + m)
                augment[:n, :n] = transform
                delta_prime = transform @ delta @ np.linalg.inv(augment)
                noise_prime = transform @ noise @ transform.T
                covariance_prime = augment @ covariance @ augment.T
                s0 = score(noise, delta, covariance)
                s1 = score(noise_prime, delta_prime, covariance_prime)
                rel = abs(s0 - s1) / max(abs(s0), np.finfo(float).tiny)
                # Finite nested perturbation sets share the same excitation law.
                set_small = [rng.standard_normal((n, n + m)) for _ in range(3)]
                set_large = set_small + [rng.standard_normal((n, n + m)) for _ in range(5)]
                inf_small = min(score(noise, d, covariance) for d in set_small)
                inf_large = min(score(noise, d, covariance) for d in set_large)
                bound_small = 2.0 / inf_small
                bound_large = 2.0 / inf_large
                rows.append({"n": n, "m": m, "condition_target": condition,
                             "condition_actual": float(np.linalg.cond(transform)), "replicate": rep,
                             "score_original": s0, "score_transformed": s1,
                             "relative_invariance_error": rel,
                             "small_class_information_infimum": inf_small,
                             "large_class_information_infimum": inf_large,
                             "bound_small_class": bound_small,
                             "bound_large_class": bound_large,
                             "nested_ordering_holds": bound_large + 1e-12 >= bound_small})
    with (out / "coordinate_invariance.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader(); w.writerows(rows)
    summary = {"random_cases": len(rows),
               "max_relative_GL_invariance_error": max(r["relative_invariance_error"] for r in rows),
               "nested_ordering_violations": sum(not r["nested_ordering_holds"] for r in rows),
               "scope": "finite-dimensional numerical identity checks only; no proof of scaling or physical validity"}
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for n in (2, 4, 8):
        subset = [r for r in rows if r["n"] == n]
        ax.scatter([r["condition_actual"] for r in subset],
                   [max(r["relative_invariance_error"], 1e-16) for r in subset],
                   s=14, alpha=.55, label=f"state dimension {n}")
    ax.set(xscale="log", yscale="log", xlabel="Condition number of state transformation",
           ylabel="Relative trace-invariance error", title="AN-T4 coordinate-invariance numerical check")
    ax.grid(True, which="both", alpha=.25); ax.legend()
    fig.tight_layout(); fig.savefig(out / "coordinate_invariance.png", dpi=180); fig.savefig(out / "coordinate_invariance.pdf")
    plt.close(fig)
    config = {"seed": 20261211, "state_dimensions": [2, 4, 8], "input_dimension": 2,
              "transformation_condition_targets": [1, 10, 100, 1000], "replicates_per_cell": 20,
              "metric": "tr(Sigma_w^-1 Delta_AB Sigma_aug Delta_AB^T)",
              "coordinate_transform": "x'=T x; u unchanged; all covariances and operators transformed consistently"}
    (out / "config.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8", newline="\n")
    manifest = {}
    for p in sorted(out.iterdir()):
        if p.is_file() and p.name != "SHA256SUMS.json":
            manifest[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
    (out / "SHA256SUMS.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
