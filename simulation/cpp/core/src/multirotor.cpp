#include "aeronet/vehicles/multirotor.hpp"

#include <Eigen/Cholesky>

#include <cmath>
#include <stdexcept>
#include <string>
#include <utility>

namespace aeronet::vehicles {

MultirotorModel::MultirotorModel(MultirotorParameters parameters)
    : parameters_(std::move(parameters)) {
    if (!std::isfinite(parameters_.mass_kg) || parameters_.mass_kg <= 0.0 ||
        !std::isfinite(parameters_.gravity_m_s2) || parameters_.gravity_m_s2 <= 0.0) {
        throw std::invalid_argument("mass and gravity must be finite and positive");
    }
    if (parameters_.rotors.size() < 4) {
        throw std::invalid_argument("a multirotor requires at least four rotors");
    }
    if (!parameters_.inertia_kg_m2.allFinite() ||
        (parameters_.inertia_kg_m2 - parameters_.inertia_kg_m2.transpose()).norm() > 1e-10) {
        throw std::invalid_argument("inertia must be finite and symmetric");
    }
    Eigen::LLT<Eigen::Matrix3d> inertia_factor(parameters_.inertia_kg_m2);
    if (inertia_factor.info() != Eigen::Success) {
        throw std::invalid_argument("inertia must be positive definite");
    }

    for (const auto& rotor : parameters_.rotors) {
        if (!rotor.position_body_m.allFinite() || rotor.position_body_m.norm() <= 0.0 ||
            (rotor.spin_direction != -1 && rotor.spin_direction != 1) ||
            !std::isfinite(rotor.thrust_coefficient_n_per_rad_s2) ||
            rotor.thrust_coefficient_n_per_rad_s2 <= 0.0 ||
            !std::isfinite(rotor.moment_coefficient_nm_per_rad_s2) ||
            rotor.moment_coefficient_nm_per_rad_s2 <= 0.0 ||
            !std::isfinite(rotor.maximum_speed_rad_s) || rotor.maximum_speed_rad_s <= 0.0 ||
            !std::isfinite(rotor.motor_time_constant_up_s) ||
            rotor.motor_time_constant_up_s <= 0.0 ||
            !std::isfinite(rotor.motor_time_constant_down_s) ||
            rotor.motor_time_constant_down_s <= 0.0) {
            throw std::invalid_argument("rotor parameters must be finite and positive");
        }
    }
}

MultirotorState MultirotorModel::initial_state() const {
    MultirotorState state;
    state.motor_speeds_rad_s.assign(parameters_.rotors.size(), 0.0);
    return state;
}

void MultirotorModel::validate_speeds(
    const std::vector<double>& speeds, const char* name) const {
    if (speeds.size() != parameters_.rotors.size()) {
        throw std::invalid_argument(std::string(name) + " must match the rotor count");
    }
    for (std::size_t i = 0; i < speeds.size(); ++i) {
        if (!std::isfinite(speeds[i]) || speeds[i] < 0.0 ||
            speeds[i] > parameters_.rotors[i].maximum_speed_rad_s) {
            throw std::invalid_argument(std::string(name) + " contains an invalid rotor speed");
        }
    }
}

BodyWrench MultirotorModel::wrench_from_motor_speeds(
    const std::vector<double>& motor_speeds_rad_s) const {
    validate_speeds(motor_speeds_rad_s, "motor speeds");
    BodyWrench wrench{0.0, Eigen::Vector3d::Zero()};
    const Eigen::Vector3d thrust_axis(0.0, 0.0, 1.0);
    for (std::size_t i = 0; i < parameters_.rotors.size(); ++i) {
        const auto& rotor = parameters_.rotors[i];
        const double speed_squared = motor_speeds_rad_s[i] * motor_speeds_rad_s[i];
        const double thrust = rotor.thrust_coefficient_n_per_rad_s2 * speed_squared;
        wrench.thrust_n += thrust;
        wrench.torque_nm += rotor.position_body_m.cross(thrust * thrust_axis);
        wrench.torque_nm.z() += rotor.spin_direction *
            rotor.moment_coefficient_nm_per_rad_s2 * speed_squared;
    }
    return wrench;
}

MultirotorState MultirotorModel::step(
    const MultirotorState& state,
    const std::vector<double>& commanded_motor_speeds_rad_s,
    double dt_s) const {
    validate_speeds(state.motor_speeds_rad_s, "state motor speeds");
    validate_speeds(commanded_motor_speeds_rad_s, "commanded motor speeds");
    if (!std::isfinite(dt_s) || dt_s <= 0.0) {
        throw std::invalid_argument("time step must be finite and positive");
    }
    if (!state.rigid_body.p.allFinite() || !state.rigid_body.v.allFinite() ||
        !state.rigid_body.R.allFinite() || !state.rigid_body.omega.allFinite()) {
        throw std::invalid_argument("rigid-body state must be finite");
    }
    if ((state.rigid_body.R.transpose() * state.rigid_body.R -
         Eigen::Matrix3d::Identity()).norm() > 1e-6 ||
        std::abs(state.rigid_body.R.determinant() - 1.0) > 1e-6) {
        throw std::invalid_argument("attitude matrix must belong to SO(3)");
    }

    MultirotorState next = state;
    for (std::size_t i = 0; i < parameters_.rotors.size(); ++i) {
        const auto& rotor = parameters_.rotors[i];
        const double target = commanded_motor_speeds_rad_s[i];
        const double current = state.motor_speeds_rad_s[i];
        const double time_constant = target >= current
            ? rotor.motor_time_constant_up_s
            : rotor.motor_time_constant_down_s;
        const double fraction = -std::expm1(-dt_s / time_constant);
        next.motor_speeds_rad_s[i] = current + fraction * (target - current);
    }

    const BodyWrench wrench = wrench_from_motor_speeds(next.motor_speeds_rad_s);
    next.rigid_body = eigen_core::rk4_se3_step(
        state.rigid_body, wrench.thrust_n, wrench.torque_nm,
        parameters_.mass_kg, parameters_.inertia_kg_m2,
        parameters_.gravity_m_s2, dt_s);
    return next;
}

}  // namespace aeronet::vehicles
