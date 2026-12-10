"""Deterministic, collision-resistant random streams for reproducible campaigns.

Every (campaign_seed, key) pair maps to an independent PCG64 stream. Keys are
arbitrary tuples (cell id, trial index, role), so adding or reordering cells never
changes the noise any other cell sees (the failure mode behind the v1 seed-overlap
bug recorded in the older aeronet2 project).
"""

from __future__ import annotations

import hashlib

import numpy as np


def _key_to_int(key: tuple) -> int:
    digest = hashlib.sha256(repr(tuple(key)).encode("utf-8")).digest()
    return int.from_bytes(digest[:16], "big")


def stream(campaign_seed: int, *key) -> np.random.Generator:
    """Independent generator for (campaign_seed, key)."""
    if not isinstance(campaign_seed, (int, np.integer)) or campaign_seed < 0:
        raise ValueError("campaign_seed must be a non-negative integer")
    ss = np.random.SeedSequence([int(campaign_seed), _key_to_int(key)])
    return np.random.Generator(np.random.PCG64(ss))
