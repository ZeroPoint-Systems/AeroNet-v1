"""Analytical reference and physical validation tests for the aerospace dynamics engine."""

import os
import sys
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from aerospace.rigid_body.so3_se3 import exp_so3, rotmat_to_euler
from aerospace.actuators.motor_dynamics import QuadrotorActuators
from aerospace.aerodynamics.drag_models import AeroDragModel
from aerospace.control.lee_geometric_se3 import LeeSE3Gains, lee_se3_control, rk4_se3_propagate
from aerospace.environment.dryden_turbulence import BatteryVoltageSagModel, DrydenTurbulence3D
from aerospace.estimation.mekf_se3 import MultiplicativeEKF15
from aerospace.multirotor.quadrotor_6dof import QuadrotorVehicle


def test_so3_exponential_and_euler():
    R = exp_so3(np.array([0.0, 0.0, np.pi / 2.0]))
    assert np.allclose(R @ R.T, np.eye(3), atol=1e-12)
    assert abs(np.linalg.det(R) - 1.0) < 1e-12
    eul = rotmat_to_euler(R)
    assert abs(eul[2] - np.pi / 2.0) < 1e-10


def test_actuator_mixer_invertibility():
    act = QuadrotorActuators()
    f_rot = act.allocate(10.0, np.array([0.1, -0.05, 0.02]))
    f_tot, tau = act.wrench_from_rotors(f_rot)
    assert abs(f_tot - 10.0) < 1e-10
    assert np.allclose(tau, np.array([0.1, -0.05, 0.02]), atol=1e-10)


def test_rotor_allocation_matches_manifest_positions_and_spin_directions():
    from aerospace.airframes.quadrotor_parameters import load_quadrotor_parameters

    parameters = load_quadrotor_parameters()
    actuators = QuadrotorActuators()
    moment_constant = parameters["propulsion"]["moment_constant_nm_per_n"]
    expected = np.zeros((4, 4))
    expected[0, :] = 1.0
    for rotor in parameters["rotors"]:
        position = np.asarray(rotor["position_xyz_m"], dtype=float)
        spin = 1.0 if rotor["turning_direction"] == "cw" else -1.0
        thrust_torque = np.cross(position, np.array([0.0, 0.0, 1.0]))
        thrust_torque[2] += spin * moment_constant
        expected[1:, rotor["index"]] = thrust_torque
    assert np.allclose(actuators.M_alloc, expected, atol=1e-12)


def test_motor_speed_step_matches_first_order_analytical_response():
    act = QuadrotorActuators(tau_motor=0.03, tau_motor_down=0.03, f_rotor_min=0.0)
    target_speed = 600.0
    command_thrust = np.full(4, act.k_thrust * target_speed**2)
    speed = np.zeros(4)
    dt = 0.002
    for _ in range(100):
        speed = act.step_motor_speeds(speed, command_thrust, dt)
    expected = target_speed * (1.0 - np.exp(-0.2 / 0.03))
    assert np.allclose(speed, expected, atol=1e-10)


def test_analytical_hover_equilibrium():
    veh = QuadrotorVehicle()
    st = veh.initial_hover_state(np.array([0.0, 0.0, 1.5]))
    for _ in range(200):
        f_cmd, tau_cmd = veh.geometric_control(st, np.array([0.0, 0.0, 1.5]), np.zeros(3), np.zeros(3))
        st = veh.step(st, f_cmd, tau_cmd, np.zeros(3), 0.005)
    assert np.linalg.norm(st["p"] - np.array([0.0, 0.0, 1.5])) < 1e-6
    assert np.allclose(st["R"], np.eye(3), atol=1e-6)


def test_analytical_free_fall_with_min_thrust():
    veh = QuadrotorVehicle(
        actuators=QuadrotorActuators(f_rotor_min=0.0, tau_motor=1e-6),
        aero=AeroDragModel(lin_drag=np.zeros(3), quad_drag=np.zeros(3), om_force_coupling=0.0),
    )
    st = veh.initial_hover_state(np.array([0.0, 0.0, 10.0]))
    st["f_rotors"] = np.zeros(4)
    st["motor_speeds"] = np.zeros(4)
    dt = 0.002
    T = 0.5
    for _ in range(int(T / dt)):
        st = veh.step(st, 0.0, np.zeros(3), np.zeros(3), dt)
    z_analytic = 10.0 - 0.5 * veh.g * (T ** 2)
    assert abs(st["p"][2] - z_analytic) < 1e-5


def test_drag_decelerates_free_fall():
    veh = QuadrotorVehicle(actuators=QuadrotorActuators(f_rotor_min=0.0, tau_motor=1e-6))
    st = veh.initial_hover_state(np.array([0.0, 0.0, 10.0]))
    st["f_rotors"] = np.zeros(4)
    st["motor_speeds"] = np.zeros(4)
    dt = 0.002
    T = 0.5
    for _ in range(int(T / dt)):
        st = veh.step(st, 0.0, np.zeros(3), np.zeros(3), dt)
    z_analytic = 10.0 - 0.5 * veh.g * (T ** 2)
    assert st["p"][2] > z_analytic


def test_lee_se3_geometric_tracking_and_dryden_turbulence():
    mass = 0.772
    J = np.diag([0.0025, 0.0021, 0.0043])
    gains = LeeSE3Gains.from_bandwidth(mass, J, wc_pos=3.5, wc_att=14.0)
    dryden = DrydenTurbulence3D(sigma_u=0.25, sigma_v=0.25, sigma_w=0.15, seed=7)
    batt = BatteryVoltageSagModel()

    p = np.array([1.0, 0.0, 1.0])
    v = np.zeros(3)
    R = np.eye(3)
    om = np.zeros(3)
    dt = 0.005
    errors = []

    for k in range(600):
        t = k * dt
        p_ref = np.array([np.cos(0.8 * t), np.sin(0.8 * t), 1.0 + 0.15 * t])
        v_ref = np.array([-0.8 * np.sin(0.8 * t), 0.8 * np.cos(0.8 * t), 0.15])
        a_ref = np.array([-0.64 * np.cos(0.8 * t), -0.64 * np.sin(0.8 * t), 0.0])

        thrust_cmd, torque, _ = lee_se3_control(
            p, v, R, om, p_ref, v_ref, a_ref, 0.0, mass, J, gains
        )
        _, scale = batt.step(max(0.0, thrust_cmd), dt)
        wind = dryden.step(dt)
        drag = -0.18 * (v - wind)
        p, v, R, om = rk4_se3_propagate(
            p, v, R, om, thrust_cmd * scale, torque, mass, J, dt, drag_force_inertial=drag
        )
        if k > 200:
            errors.append(np.linalg.norm(p - p_ref))

    assert np.mean(errors) < 0.08
    assert np.linalg.norm(R.T @ R - np.eye(3)) < 1e-12


def test_mekf_15_state_bias_and_pose_convergence():
    rng = np.random.default_rng(11)
    b_g_true = np.array([0.015, -0.012, 0.008])
    b_a_true = np.array([0.08, -0.05, 0.10])
    mass = 0.8
    J = np.diag([0.003, 0.003, 0.005])
    gains = LeeSE3Gains.from_bandwidth(mass, J, wc_pos=2.5, wc_att=12.0)

    p, v, R, om = np.zeros(3), np.zeros(3), np.eye(3), np.zeros(3)
    mekf = MultiplicativeEKF15(p0=np.array([0.1, -0.1, 0.05]), v0=np.zeros(3), R0=np.eye(3))
    dt = 0.005
    e3 = np.array([0.0, 0.0, 1.0])

    for k in range(600):
        t = k * dt
        p_ref = np.array([0.6 * np.sin(t), 0.6 * np.cos(t) - 0.6, 1.0])
        v_ref = np.array([0.6 * np.cos(t), -0.6 * np.sin(t), 0.0])
        a_ref = np.array([-0.6 * np.sin(t), -0.6 * np.cos(t), 0.0])
        thrust, torque, _ = lee_se3_control(p, v, R, om, p_ref, v_ref, a_ref, 0.0, mass, J, gains)
        p, v, R, om = rk4_se3_propagate(p, v, R, om, thrust, torque, mass, J, dt)

        # Specific force measured by body accelerometer: (thrust/mass)*e3
        a_specific_true = (thrust / mass) * e3
        om_meas = om + b_g_true + rng.normal(0.0, 0.002, size=3)
        a_meas = a_specific_true + b_a_true + rng.normal(0.0, 0.01, size=3)
        mekf.propagate_imu(om_meas, a_meas, dt)

        if k % 10 == 0:
            p_mocap = p + rng.normal(0.0, 0.003, size=3)
            mekf.update_mocap_pose(p_mocap, R, sigma_p=0.004, sigma_rot=0.004)

    assert np.linalg.norm(mekf.p - p) < 0.02
    assert np.linalg.norm(mekf.b_g - b_g_true) < 0.01
    assert np.linalg.norm(mekf.b_a - b_a_true) < 0.05
