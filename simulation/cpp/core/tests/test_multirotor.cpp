#include "aeronet/vehicles/multirotor.hpp"

#include <cassert>
#include <cmath>
#include <stdexcept>
#include <vector>

using aeronet::vehicles::MultirotorModel;
using aeronet::vehicles::MultirotorParameters;
using aeronet::vehicles::RotorParameters;

static MultirotorParameters parameters_for(std::size_t rotor_count) {
    MultirotorParameters parameters;
    parameters.mass_kg = 4.0 / 9.81;
    parameters.gravity_m_s2 = 9.81;
    parameters.inertia_kg_m2 = Eigen::Vector3d(0.02, 0.02, 0.04).asDiagonal();
    for (std::size_t i = 0; i < rotor_count; ++i) {
        const double angle = 2.0 * std::acos(-1.0) * i / rotor_count;
        parameters.rotors.push_back(RotorParameters{
            Eigen::Vector3d(0.2 * std::cos(angle), 0.2 * std::sin(angle), 0.0),
            i % 2 == 0 ? 1 : -1,
            1e-4,
            1e-6,
            500.0,
            0.1,
            0.15});
    }
    return parameters;
}

int main() {
    for (const std::size_t rotor_count : {4U, 6U}) {
        MultirotorModel model(parameters_for(rotor_count));
        std::vector<double> speeds(rotor_count, 100.0);
        const auto wrench = model.wrench_from_motor_speeds(speeds);
        assert(std::abs(wrench.thrust_n - rotor_count) < 1e-12);
        assert(wrench.torque_nm.norm() < 1e-12);
    }

    MultirotorModel quad(parameters_for(4));
    const auto single_rotor_wrench = quad.wrench_from_motor_speeds({100.0, 0.0, 0.0, 0.0});
    assert(std::abs(single_rotor_wrench.thrust_n - 1.0) < 1e-12);
    assert(std::abs(single_rotor_wrench.torque_nm.y() + 0.2) < 1e-12);
    assert(std::abs(single_rotor_wrench.torque_nm.z() - 0.01) < 1e-12);

    auto state = quad.initial_state();
    state.motor_speeds_rad_s.assign(4, 100.0);
    const auto hover = quad.step(state, state.motor_speeds_rad_s, 0.01);
    assert(hover.rigid_body.v.norm() < 1e-10);
    assert(hover.rigid_body.p.norm() < 1e-12);
    assert((hover.rigid_body.R.transpose() * hover.rigid_body.R -
            Eigen::Matrix3d::Identity()).norm() < 1e-12);

    state.motor_speeds_rad_s.assign(4, 0.0);
    std::vector<double> commands(4, 100.0);
    const auto response = quad.step(state, commands, 0.1);
    const double expected_speed = 100.0 * (1.0 - std::exp(-1.0));
    assert(std::abs(response.motor_speeds_rad_s[0] - expected_speed) < 1e-12);
    state.motor_speeds_rad_s.assign(4, 100.0);
    const auto spin_down = quad.step(state, std::vector<double>(4, 0.0), 0.15);
    assert(std::abs(spin_down.motor_speeds_rad_s[0] - 100.0 / std::exp(1.0)) < 1e-12);

    bool rejected_bad_step = false;
    try {
        quad.step(state, commands, 0.0);
    } catch (const std::invalid_argument&) {
        rejected_bad_step = true;
    }
    assert(rejected_bad_step);
    return 0;
}
