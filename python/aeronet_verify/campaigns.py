"""Concrete campaign cell functions (module level so they are picklable for multiprocessing)."""

from __future__ import annotations

from functools import lru_cache

import numpy as np

from .hurwitz import companion_repeated_pole, critical_perturbation, vieta_bound
from .lrt import LRTCell, run_lrt_cell


@lru_cache(maxsize=256)
def _companion_tuple(r: int, w: float):
    A = np.array(companion_repeated_pole(r, w).tolist(), dtype=float)
    return tuple(A.ravel().tolist())


def an_t2_two_point_cell(cell: dict, config: dict) -> dict:
    """AN-T2 two-point test for entry (k, r-1) at delta = -frac * reference threshold.

    cell keys: r, k, w, frac, reference ('vieta' | 'exact'), sigma, T, dt, n_trials, block
    config keys: seed, alpha
    """
    r, k, w = int(cell["r"]), int(cell["k"]), float(cell["w"])
    j = r - 1
    ref = cell.get("reference", "vieta")
    if ref == "vieta":
        base = vieta_bound(r, k, j, w)
    elif ref == "exact":
        crit = critical_perturbation(r, k, j, w, sign=-1)
        if crit.delta_star is None:
            raise ValueError("no destabilising perturbation of this sign")
        base = crit.delta_star
    else:
        raise ValueError(f"unknown reference {ref!r}")
    lrt_cell = LRTCell(A0=_companion_tuple(r, w), n=r, k=k, j=j, delta=-float(cell["frac"]) * base,
                       sigma=float(cell["sigma"]), T=float(cell["T"]), dt=float(cell["dt"]),
                       n_trials=int(cell["n_trials"]))
    out = run_lrt_cell(lrt_cell, campaign_seed=int(config["seed"]), trial_block=int(cell.get("block", 0)),
                       alpha=float(config.get("alpha", 0.05)))
    out["reference"] = ref
    out["reference_value"] = base
    return out
