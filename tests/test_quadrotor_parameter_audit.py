import importlib.util
from pathlib import Path

import numpy as np

from aerospace.airframes.quadrotor_parameters import load_quadrotor_parameters
from aerospace.actuators.motor_dynamics import QuadrotorActuators
from aerospace.multirotor.quadrotor_6dof import QuadrotorVehicle


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/audit_quadrotor_parameter_parity.py"
SPEC = importlib.util.spec_from_file_location("quadrotor_parameter_audit", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
AUDIT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AUDIT)


def test_parameter_extraction_preserves_source_values_and_reports_disagreement(capsys):
    assert AUDIT.main() == 0
    output = capsys.readouterr().out
    assert '"status": "MATCHED_WITH_LIMITATIONS"' in output
    assert '"assembled_mass_kg": 0.792' in output
    assert '"effective_launch_mass_kg": 0.792' in output
    assert '"mass_kg": 0.792' in output
    assert "logged step-response comparison" in output
    assert '"mismatches": []' in output


def test_composite_mass_properties_are_recomputed_from_manifest_components():
    parameters = load_quadrotor_parameters()
    derived = parameters["derived"]
    vehicle = QuadrotorVehicle()
    actuators = QuadrotorActuators()

    assert derived["mass_kg"] == 0.792
    assert np.allclose(derived["centre_xyz_m"], [0.0, 0.0, 0.0006313131313131313])
    assert np.allclose(vehicle.J, vehicle.J.T)
    assert np.all(np.linalg.eigvalsh(vehicle.J) > 0.0)
    assert np.isclose(vehicle.mass, derived["mass_kg"])
    assert np.isclose(actuators.arm_length, derived["arm_diagonal_m"])
    assert np.isclose(actuators.f_rotor_max, derived["maximum_rotor_thrust_n"])
