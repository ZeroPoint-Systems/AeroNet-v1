#pragma once

#include "aeronet/eigen/integrators_estimation.hpp"

#include <vector>

namespace aeronet::vehicles {

struct RotorParameters {
    Eigen::Vector3d position_body_m;
    int spin_direction;  // Sign of the reaction moment about body z.
    double thrust_coefficient_n_per_rad_s2;
    double moment_coefficient_nm_per_rad_s2;
    double maximum_speed_rad_s;
    double motor_time_constant_up_s;
    double motor_time_constant_down_s;
};

struct MultirotorParameters {
    double mass_kg;
    double gravity_m_s2;
    Eigen::Matrix3d inertia_kg_m2;
    std::vector<RotorParameters> rotors;
};

struct MultirotorState {
    eigen_core::RigidBodyState rigid_body;
    std::vector<double> motor_speeds_rad_s;
};

struct BodyWrench {
    double thrust_n;
    Eigen::Vector3d torque_nm;
};

class MultirotorModel {
public:
    explicit MultirotorModel(MultirotorParameters parameters);

    MultirotorState initial_state() const;
    BodyWrench wrench_from_motor_speeds(
        const std::vector<double>& motor_speeds_rad_s) const;
    MultirotorState step(
        const MultirotorState& state,
        const std::vector<double>& commanded_motor_speeds_rad_s,
        double dt_s) const;

    std::size_t rotor_count() const noexcept { return parameters_.rotors.size(); }

private:
    void validate_speeds(const std::vector<double>& speeds, const char* name) const;

    MultirotorParameters parameters_;
};

}  // namespace aeronet::vehicles
