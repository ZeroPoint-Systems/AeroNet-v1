"""Load and derive the simulator-authored AeroNet quadrotor parameter set."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np


MANIFEST = (Path(__file__).resolve().parents[2]
            / "robotics/aeronet_ros2_ws/src/aeronet_flight_control/config/quadrotor_x500.json")


def load_quadrotor_parameters() -> dict:
    """Return source values and composite rigid-body mass properties.

    The calculation treats the listed component centres and principal inertias
    as simulator-authored point locations and centred inertia tensors. The
    resulting mass properties are not an aircraft measurement.
    """
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1 or data.get("evidence_class") != "simulator_authored_unmeasured":
        raise ValueError("Unsupported or unclassified quadrotor manifest")

    components = [data["base_component"], *data["rotors"]]
    masses = np.asarray([c["mass_kg"] for c in components], dtype=float)
    positions = np.asarray([c["centre_xyz_m"] if "centre_xyz_m" in c else c["position_xyz_m"]
                            for c in components], dtype=float)
    inertias = np.asarray([c["inertia_at_centre_kg_m2"] if np.asarray(c["inertia_at_centre_kg_m2"]).ndim == 2
                           else np.diag(c["inertia_at_centre_kg_m2"])
                           for c in components], dtype=float)
    if np.any(masses <= 0) or not np.all(np.isfinite(positions)) or not np.all(np.isfinite(inertias)):
        raise ValueError("Manifest component mass properties must be finite and positive")
    total_mass = float(masses.sum())
    centre = np.sum(masses[:, None] * positions, axis=0) / total_mass
    composite = np.zeros((3, 3), dtype=float)
    identity = np.eye(3)
    for mass, position, inertia in zip(masses, positions, inertias):
        offset = position - centre
        composite += inertia + mass * ((offset @ offset) * identity - np.outer(offset, offset))

    propulsion = data["propulsion"]
    rotor_xy = np.asarray([r["position_xyz_m"][:2] for r in data["rotors"]], dtype=float)
    radial_distances = np.linalg.norm(rotor_xy, axis=1)
    if not np.allclose(radial_distances, radial_distances[0], rtol=0.0, atol=1e-9):
        raise ValueError("X-configuration rotors must have equal radial distance")
    calculated = {
        "mass_kg": total_mass,
        "centre_xyz_m": centre.tolist(),
        "inertia_at_com_kg_m2": composite.tolist(),
        "arm_xy_m": float(np.mean(np.abs(rotor_xy[:, 0]))),
        "arm_diagonal_m": float(np.sqrt(2.0) * np.mean(np.abs(rotor_xy[:, 0]))),
        "maximum_rotor_thrust_n": float(propulsion["motor_constant_n_per_rad_s2"]
                                         * propulsion["maximum_motor_speed_rad_s"] ** 2),
    }
    declared = data["derived_simulator_assembly"]
    for key, value in calculated.items():
        if not np.allclose(value, declared[key], rtol=1e-10, atol=1e-12):
            raise ValueError(f"Derived manifest field {key} fails recomputation")
    return {**data, "derived": calculated}
