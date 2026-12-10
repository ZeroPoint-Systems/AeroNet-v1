#!/usr/bin/env python3
"""Extract quadrotor parameters from the three flight-model implementations.

This is an audit aid, not a parameter source of truth. It deliberately reports
disagreements rather than choosing values or rewriting research inputs.
"""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


sys.path.insert(0, str(ROOT))
from aerospace.airframes.quadrotor_parameters import load_quadrotor_parameters
from aerospace.actuators.motor_dynamics import QuadrotorActuators
from aerospace.multirotor.quadrotor_6dof import QuadrotorVehicle


def main() -> int:
    manifest = load_quadrotor_parameters()
    py = manifest["derived"]
    sdf_root = ET.parse(ROOT / "robotics/gazebo/worlds/aeronet_flight_arena.sdf").getroot()
    base = sdf_root.find(".//model[@name='aeronet_quadrotor']/link[@name='base_link']/inertial")
    assert base is not None
    sdf_mass = float(base.findtext("mass"))
    inertia = base.find("inertia")
    assert inertia is not None
    sdf_inertia = [float(inertia.findtext(k)) for k in ("ixx", "iyy", "izz")]
    model = sdf_root.find(".//model[@name='aeronet_quadrotor']")
    assert model is not None
    rotor_links = [n for n in model.findall("link") if n.get("name", "").startswith("rotor_")]
    rotor_links.sort(key=lambda node: int(node.get("name", "rotor_0").split("_")[-1]))
    rotor_mass = sum(float(n.findtext("inertial/mass", "0")) for n in rotor_links)
    sdf_rotor_positions = [
        [float(v) for v in node.findtext("pose").split()[:3]] for node in rotor_links
    ]
    sdf_rotor_masses = [float(node.findtext("inertial/mass")) for node in rotor_links]
    sdf_rotor_inertias = [
        [float(node.findtext(f"inertial/inertia/{axis}")) for axis in ("ixx", "iyy", "izz")]
        for node in rotor_links
    ]
    motor_plugins = [
        node for node in model.findall("plugin")
        if node.get("filename") == "gz-sim-multicopter-motor-model-system"
    ]
    motor_plugins.sort(key=lambda node: int(node.findtext("actuator_number", "0")))
    cpp = (ROOT / "robotics/aeronet_ros2_ws/src/aeronet_flight_control/src/se3_flight_controller_node.cpp").read_text()
    launch = (ROOT / "robotics/aeronet_ros2_ws/src/aeronet_flight_control/launch/aeronet_sitl_launch.py").read_text()
    def cpp_default(name: str) -> float:
        match = re.search(rf'declare_parameter<double>\("{name}",\s*([0-9.eE+-]+)\)', cpp)
        if not match:
            raise ValueError(f"Could not locate ROS default for {name}")
        return float(match.group(1))
    launch_uses_manifest = '"mass": derived["mass_kg"]' in launch
    ros_mass = cpp_default("mass")
    launch_mass = py["mass_kg"] if launch_uses_manifest else ros_mass
    vehicle = QuadrotorVehicle()
    actuators = QuadrotorActuators()
    manifest_rotor_positions = [rotor["position_xyz_m"] for rotor in manifest["rotors"]]
    sdf_components = [
        (sdf_mass, np.zeros(3), np.diag(sdf_inertia)),
        *[(mass, np.asarray(position), np.diag(inertia_values))
          for mass, position, inertia_values in zip(sdf_rotor_masses, sdf_rotor_positions, sdf_rotor_inertias)],
    ]
    sdf_assembly_mass = sum(component[0] for component in sdf_components)
    sdf_assembly_com = sum((m * p for m, p, _ in sdf_components), np.zeros(3)) / sdf_assembly_mass
    sdf_assembly_inertia = np.zeros((3, 3))
    identity = np.eye(3)
    for mass, position, component_inertia in sdf_components:
        offset = position - sdf_assembly_com
        sdf_assembly_inertia += component_inertia + mass * (
            (offset @ offset) * identity - np.outer(offset, offset)
        )
    records = {
        "python_model": {"mass_kg": vehicle.mass, "inertia_at_com_kg_m2": vehicle.J.tolist(),
                         "arm_diagonal_m": actuators.arm_length, "maximum_rotor_thrust_n": actuators.f_rotor_max,
                         "motor_time_constant_s": actuators.tau_motor,
                         "rotor_wrench_allocation": actuators.M_alloc.tolist()},
        "shared_manifest": {"mass_kg": py["mass_kg"], "inertia_at_com_kg_m2": py["inertia_at_com_kg_m2"],
                            "arm_diagonal_m": py["arm_diagonal_m"], "maximum_rotor_thrust_n": py["maximum_rotor_thrust_n"],
                            "motor_time_constant_s": manifest["propulsion"]["time_constant_up_s"]},
        "gazebo": {"base_mass_kg": sdf_mass, "rotor_mass_total_kg": rotor_mass,
                   "assembled_mass_kg": sdf_mass + rotor_mass, "base_inertia_diagonal_kg_m2": sdf_inertia,
                   "composite_centre_xyz_m": sdf_assembly_com.tolist(),
                   "composite_inertia_kg_m2": sdf_assembly_inertia.tolist(),
                   "rotor_inertias_kg_m2": sdf_rotor_inertias,
                   "motor_constant_n_per_rad_s_squared": None},
        "ros_controller": {"declared_mass_kg": ros_mass, "launch_override_mass_kg": launch_mass,
                           "effective_launch_mass_kg": launch_mass,
                           "inertia_diagonal_kg_m2": [cpp_default("ixx"), cpp_default("iyy"), cpp_default("izz")],
                           "arm_xy_m": cpp_default("arm_xy"), "thrust_coefficient": cpp_default("k_thrust"),
                           "moment_constant": cpp_default("c_torque"), "motor_time_constant_s": None},
    }
    if motor_plugins:
        records["gazebo"]["motor_constant_n_per_rad_s_squared"] = float(motor_plugins[0].findtext("motorConstant"))
        records["gazebo"]["moment_constant"] = float(motor_plugins[0].findtext("momentConstant"))
        records["gazebo"]["motor_time_constant_s"] = float(motor_plugins[0].findtext("timeConstantUp"))
    mismatches = []
    expected_base = manifest["base_component"]
    expected_inertia = np.diag(expected_base["inertia_at_centre_kg_m2"])
    if not np.isclose(sdf_mass, expected_base["mass_kg"]):
        mismatches.append("Gazebo base mass differs from the manifest.")
    if not np.isclose(rotor_mass, sum(r["mass_kg"] for r in manifest["rotors"])):
        mismatches.append("Gazebo rotor mass differs from the manifest.")
    if not np.allclose(sdf_inertia, expected_inertia):
        mismatches.append("Gazebo base-link inertia differs from the manifest.")
    if not np.isclose(vehicle.mass, py["mass_kg"]) or not np.allclose(vehicle.J, py["inertia_at_com_kg_m2"]):
        mismatches.append("Python 6-DoF mass properties differ from the manifest.")
    if not np.isclose(launch_mass, py["mass_kg"]):
        mismatches.append("ROS launch mass differs from the manifest.")
    if not np.allclose(sdf_rotor_positions, manifest_rotor_positions, atol=1e-7):
        mismatches.append("Gazebo rotor locations differ from the manifest.")
    if not np.allclose(sdf_rotor_masses, [r["mass_kg"] for r in manifest["rotors"]]):
        mismatches.append("Gazebo rotor masses differ from the manifest.")
    expected_rotor_inertias = [r["inertia_at_centre_kg_m2"] for r in manifest["rotors"]]
    if not np.allclose(sdf_rotor_inertias, expected_rotor_inertias):
        mismatches.append("Gazebo rotor inertias differ from the manifest.")
    if not np.allclose(sdf_assembly_com, py["centre_xyz_m"], atol=1e-10):
        mismatches.append("Independently calculated Gazebo centre of mass differs from the manifest.")
    if not np.allclose(sdf_assembly_inertia, py["inertia_at_com_kg_m2"], atol=1e-10):
        mismatches.append("Independently calculated Gazebo composite inertia differs from the manifest.")
    if len(motor_plugins) != len(manifest["rotors"]):
        mismatches.append("Gazebo motor plugin count differs from the manifest rotor count.")
    for index, plugin in enumerate(motor_plugins):
        expected = manifest["rotors"][index]
        propulsion = manifest["propulsion"]
        if plugin.findtext("turningDirection") != expected["turning_direction"]:
            mismatches.append(f"Gazebo rotor {index} spin direction differs from the manifest.")
        for tag, value in (("motorConstant", propulsion["motor_constant_n_per_rad_s2"]),
                           ("momentConstant", propulsion["moment_constant_nm_per_n"]),
                           ("timeConstantUp", propulsion["time_constant_up_s"]),
                           ("timeConstantDown", propulsion["time_constant_down_s"]),
                           ("maxRotVelocity", propulsion["maximum_motor_speed_rad_s"])):
            if not np.isclose(float(plugin.findtext(tag)), value):
                mismatches.append(f"Gazebo rotor {index} {tag} differs from the manifest.")
    ros_inertia = records["ros_controller"]["inertia_diagonal_kg_m2"]
    if not np.allclose(ros_inertia, np.diag(py["inertia_at_com_kg_m2"])):
        mismatches.append("ROS controller inertia differs from the manifest.")
    if not np.isclose(actuators.f_rotor_max, py["maximum_rotor_thrust_n"]):
        mismatches.append("Python rotor thrust limit differs from the manifest.")
    expected_allocation = np.zeros((4, 4))
    expected_allocation[0, :] = 1.0
    for rotor in manifest["rotors"]:
        x, y, _ = rotor["position_xyz_m"]
        yaw_sign = 1.0 if rotor["turning_direction"] == "cw" else -1.0
        expected_allocation[1:, rotor["index"]] = (
            y, -x, yaw_sign * manifest["propulsion"]["moment_constant_nm_per_n"]
        )
    if not np.allclose(actuators.M_alloc, expected_allocation):
        mismatches.append("Python rotor mixer differs from the component positions and turning directions.")
    limitations = [
        "The URDF sensor-link mass and inertia differ from the Gazebo quadrotor assembly; URDF is not yet a mass-property-equivalent model.",
        "Python and Gazebo use a first-order motor-speed response with matching source constants, but no logged step-response comparison has checked their solver behaviour.",
        "The shared parameter set is transcribed from simulator-authored values and has not been calibrated against a fabricated aircraft.",
    ]
    report = {"status": "MATCHED_WITH_LIMITATIONS" if not mismatches else "MISMATCHES_FOUND",
              "scope": "aeronet_quadrotor flight-model source parameters",
              "records": records, "mismatches": mismatches, "limitations": limitations,
              "interpretation": "Extracted source values only; no physical calibration, numerical equivalence, or flight validation is implied."}
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
