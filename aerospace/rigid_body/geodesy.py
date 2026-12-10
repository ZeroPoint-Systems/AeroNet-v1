"""WGS-84 Earth-centred and local east-north-up transforms."""

from __future__ import annotations

import math

import numpy as np


WGS84_A_M = 6_378_137.0
WGS84_F = 1.0 / 298.257223563
WGS84_E2 = WGS84_F * (2.0 - WGS84_F)


def geodetic_to_ecef(latitude_rad: float, longitude_rad: float, height_m: float) -> np.ndarray:
    """Convert WGS-84 geodetic latitude, longitude and ellipsoid height to ECEF."""
    if not all(np.isfinite(value) for value in (latitude_rad, longitude_rad, height_m)):
        raise ValueError("Geodetic coordinates must be finite")
    if abs(latitude_rad) > math.pi / 2.0 or abs(longitude_rad) > math.pi:
        raise ValueError("Geodetic angles must be in range")
    sin_lat = math.sin(latitude_rad)
    cos_lat = math.cos(latitude_rad)
    radius = WGS84_A_M / math.sqrt(1.0 - WGS84_E2 * sin_lat**2)
    return np.array([
        (radius + height_m) * cos_lat * math.cos(longitude_rad),
        (radius + height_m) * cos_lat * math.sin(longitude_rad),
        (radius * (1.0 - WGS84_E2) + height_m) * sin_lat,
    ])


def ecef_to_enu_rotation(latitude_rad: float, longitude_rad: float) -> np.ndarray:
    """Return the rotation mapping ECEF vector components to local ENU."""
    if not np.isfinite(latitude_rad) or not np.isfinite(longitude_rad):
        raise ValueError("Geodetic angles must be finite")
    if abs(latitude_rad) > math.pi / 2.0 or abs(longitude_rad) > math.pi:
        raise ValueError("Geodetic angles must be in range")
    sin_lat, cos_lat = math.sin(latitude_rad), math.cos(latitude_rad)
    sin_lon, cos_lon = math.sin(longitude_rad), math.cos(longitude_rad)
    return np.array([
        [-sin_lon, cos_lon, 0.0],
        [-sin_lat * cos_lon, -sin_lat * sin_lon, cos_lat],
        [cos_lat * cos_lon, cos_lat * sin_lon, sin_lat],
    ])


def ecef_position_to_enu(
    position_ecef_m: np.ndarray,
    origin_ecef_m: np.ndarray,
    latitude_rad: float,
    longitude_rad: float,
) -> np.ndarray:
    """Express an ECEF position relative to an ECEF origin in local ENU."""
    position = np.asarray(position_ecef_m, dtype=float)
    origin = np.asarray(origin_ecef_m, dtype=float)
    if position.shape != (3,) or origin.shape != (3,):
        raise ValueError("ECEF positions must be three-vectors")
    if not np.all(np.isfinite(position)) or not np.all(np.isfinite(origin)):
        raise ValueError("ECEF positions must be finite")
    return ecef_to_enu_rotation(latitude_rad, longitude_rad) @ (position - origin)


def ecef_covariance_to_enu(
    covariance_ecef_m2: np.ndarray,
    latitude_rad: float,
    longitude_rad: float,
) -> np.ndarray:
    """Rotate a 3 by 3 position covariance from ECEF components into ENU."""
    covariance = np.asarray(covariance_ecef_m2, dtype=float)
    if covariance.shape != (3, 3) or not np.all(np.isfinite(covariance)):
        raise ValueError("Position covariance must be a finite 3 by 3 matrix")
    if not np.allclose(covariance, covariance.T, atol=1e-10):
        raise ValueError("Position covariance must be symmetric")
    if np.min(np.linalg.eigvalsh(covariance)) < -1e-10:
        raise ValueError("Position covariance must be positive semidefinite")
    rotation = ecef_to_enu_rotation(latitude_rad, longitude_rad)
    return rotation @ covariance @ rotation.T
