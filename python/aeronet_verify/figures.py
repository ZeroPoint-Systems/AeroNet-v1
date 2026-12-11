"""Figures regenerated from recorded campaign data only (never from hand-entered numbers).

Every figure carries a provenance footer: config hash, record count and source file, so a
figure in a manuscript can be traced to the exact campaign that produced it.
"""

from __future__ import annotations

import json
from typing import Dict, List

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


def load_records(path: str) -> List[dict]:
    recs = []
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                recs.append(json.loads(line))
    return recs


def split_errors(recs: List[dict]):
    ok = [r for r in recs if "result" in r]
    bad = [r for r in recs if "error" in r]
    return ok, bad


def plot_two_point(records_path: str, out_path: str, title: str = "") -> Dict:
    """Empirical optimal-test error vs horizon T with exact CIs and the proven lower bound."""
    ok, bad = split_errors(load_records(records_path))
    groups: Dict[tuple, List[dict]] = {}
    for r in ok:
        c = r["result"]["cell"]
        groups.setdefault((c["n"], c["k"]), []).append(r["result"])
    fig, ax = plt.subplots(figsize=(7.0, 4.4))
    for (n, k), rs in sorted(groups.items()):
        rs.sort(key=lambda x: x["cell"]["T"])
        T = [x["cell"]["T"] for x in rs]
        pe = [max(x["bayes_error_hat"], 0.5 / (2 * x["n_per_hypothesis"])) for x in rs]  # floor zeros for log axis
        lo = [max(x["bayes_error_ci"][0], 1e-6) for x in rs]
        hi = [x["bayes_error_ci"][1] for x in rs]
        line, = ax.plot(T, pe, "o-", label=f"empirical error, r={n}, k={k}")
        ax.fill_between(T, lo, hi, alpha=0.2, color=line.get_color())
        ax.plot(T, [max(x["lower_bounds"]["best"], 1e-12) for x in rs], "--", color=line.get_color(),
                label=f"proven lower bound, r={n}, k={k}")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_ylim(1e-5, 1.0)
    ax.set_xlabel("observation horizon T (s)")
    ax.set_ylabel("equal-prior Bayes error of the optimal test")
    ax.set_title(title or "Two-point test error vs proven lower bound")
    ax.legend(fontsize=7)
    ax.grid(True, which="both", alpha=0.3)
    hashes = sorted({r["config_hash"] for r in ok})
    fig.text(0.01, 0.005, f"source: {records_path} | config_hash: {','.join(hashes)} | "
             f"{len(ok)} cells ({len(bad)} failed, shown in report not plot) | zero-error points floored at 0.5/(2n)",
             fontsize=5.5, ha="left", va="bottom")
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(out_path, dpi=200)
    plt.close(fig)
    return {"cells": len(ok), "failed": len(bad), "config_hashes": hashes}


def plot_tightness_table(rows: List[dict], out_path: str) -> None:
    """Heatmap of exact delta*/Vieta ratio over (k, j) for each r; rows come from hurwitz.critical_perturbation."""
    rs = sorted({x["r"] for x in rows})
    fig, axes = plt.subplots(1, len(rs), figsize=(3.2 * len(rs), 3.2), squeeze=False)
    for ax, r in zip(axes[0], rs):
        grid = [[float("nan")] * r for _ in range(r)]
        for x in rows:
            if x["r"] == r and x["ratio"] is not None:
                grid[x["k"]][x["j"]] = x["ratio"]
        im = ax.imshow(grid, vmin=0, vmax=1, cmap="viridis")
        for i in range(r):
            for j in range(r):
                v = grid[i][j]
                if v == v:
                    ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=7,
                            color="white" if v < 0.6 else "black")
        ax.set_title(f"r = {r}")
        ax.set_xlabel("column j")
        ax.set_ylabel("row k")
    fig.suptitle("Exact destabilising delta* / Vieta bound (1 = bound tight; <1 = bound conservative)", fontsize=8)
    fig.text(0.01, 0.005, "computed exactly by aeronet_verify.hurwitz (Routh-Hurwitz minors, sympy real roots); w = 1; sign = -",
             fontsize=5.5)
    fig.tight_layout(rect=(0, 0.03, 1, 0.93))
    fig.savefig(out_path, dpi=200)
    plt.close(fig)
