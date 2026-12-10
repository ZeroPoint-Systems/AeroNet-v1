#include "aeronet/control/multirotor_allocator.hpp"

#include <cassert>
#include <cmath>
#include <stdexcept>

static aeronet::vehicles::MultirotorParameters quad_parameters() {
    aeronet::vehicles::MultirotorParameters parameters;
    parameters.mass_kg = 1.0;
    parameters.gravity_m_s2 = 9.81;
    parameters.inertia_kg_m2 = Eigen::Vector3d(0.02, 0.02, 0.04).asDiagonal();
    constexpr double arm = 0.2;
    parameters.rotors = {
        {{ arm, 0.0, 0.0},  1, 1e-4, 1e-6, 500.0, .04, .06},
        {{0.0,  arm, 0.0}, -1, 1e-4, 1e-6, 500.0, .04, .06},
        {{-arm, 0.0, 0.0},  1, 1e-4, 1e-6, 500.0, .04, .06},
        {{0.0, -arm, 0.0}, -1, 1e-4, 1e-6, 500.0, .04, .06}};
    return parameters;
}

int main() {
    const auto parameters = quad_parameters();
    aeronet::control::MultirotorAllocator allocator(parameters);
    const auto hover = allocator.allocate({9.81, Eigen::Vector3d::Zero()});
    assert(hover.converged);
    assert(hover.motor_speeds_rad_s.size() == 4);
    assert(std::abs(hover.achieved_wrench.thrust_n - 9.81) < 1e-6);
    assert(hover.achieved_wrench.torque_nm.norm() < 1e-7);
    assert(!hover.saturated);

    const auto roll = allocator.allocate({9.81, Eigen::Vector3d(0.08, 0.0, 0.0)});
    assert(roll.converged);
    assert(roll.residual.norm() < 1e-6);
    assert(roll.motor_speeds_rad_s[1] > roll.motor_speeds_rad_s[3]);

    const auto impossible = allocator.allocate({1e6, Eigen::Vector3d::Zero()});
    assert(impossible.saturated);
    assert(impossible.achieved_wrench.thrust_n < 1e6);
    for (const double speed : impossible.motor_speeds_rad_s) {
        assert(speed <= 500.0);
    }

    bool rejected_nan = false;
    try {
        allocator.allocate({NAN, Eigen::Vector3d::Zero()});
    } catch (const std::invalid_argument&) {
        rejected_nan = true;
    }
    assert(rejected_nan);
    return 0;
}
