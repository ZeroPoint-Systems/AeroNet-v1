"""Fusion of a GNSS weighted least-squares solution into the local MEKF."""

from __future__ import annotations

import numpy as np

from aerospace.estimation.mekf_se3 import MultiplicativeEKF15
from aerospace.rigid_body.geodesy import ecef_covariance_to_enu, ecef_position_to_enu


def fuse_gnss_position_solution(
    estimator: MultiplicativeEKF15,
    solution: dict,
    origin_ecef_m: np.ndarray,
    latitude_rad: float,
    longitude_rad: float,
) -> dict:
    """Fuse a pseudorange WLS result into an ENU estimator without truth access."""
    if "position_ecef_m" not in solution or "covariance" not in solution:
        raise ValueError("GNSS solution must include position and covariance")
    position_ecef = np.asarray(solution["position_ecef_m"], dtype=float)
    covariance = np.asarray(solution["covariance"], dtype=float)
    if position_ecef.shape != (3,) or not np.all(np.isfinite(position_ecef)):
        raise ValueError("GNSS ECEF position must be a finite three-vector")
    if covariance.shape != (4, 4) or not np.all(np.isfinite(covariance)):
        raise ValueError("GNSS WLS covariance must be a finite 4 by 4 matrix")
    position_enu = ecef_position_to_enu(
        position_ecef, origin_ecef_m, latitude_rad, longitude_rad
    )
    covariance_enu = ecef_covariance_to_enu(
        covariance[:3, :3], latitude_rad, longitude_rad
    )
    if np.min(np.linalg.eigvalsh(covariance_enu)) <= 0.0:
        raise ValueError("GNSS position covariance must be positive definite")
    estimator.update_position(position_enu, measurement_covariance=covariance_enu)
    return {
        "position_enu_m": position_enu,
        "covariance_enu_m2": covariance_enu,
        "source": "gnss_pseudorange_wls",
        "frame": "ENU",
    }
