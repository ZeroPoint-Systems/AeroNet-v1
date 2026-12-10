#pragma once

#include <Eigen/Dense>
#include <Eigen/Geometry>

namespace aeronet::vehicles {

struct FixedWingAerodynamicCoefficients {
    double cl_zero = 0.0;
    double cl_alpha_per_rad = 0.0;
    double cl_max = 1.2;
    double stall_alpha_rad = 0.2617993877991494;
    double cd_zero = 0.03;
    double cd_induced = 0.05;
    double cd_post_stall_per_rad2 = 1.0;
    double cy_beta_per_rad = 0.0;
    double cy_p = 0.0;
    double cy_r = 0.0;
    double cy_aileron_per_rad = 0.0;
    double cy_rudder_per_rad = 0.0;
    double cl_beta_per_rad = 0.0;
    double cl_p = 0.0;
    double cl_r = 0.0;
    double cl_aileron_per_rad = 0.0;
    double cl_rudder_per_rad = 0.0;
    double cm_zero = 0.0;
    double cm_alpha_per_rad = 0.0;
    double cm_q = 0.0;
    double cm_elevator_per_rad = 0.0;
    double cn_beta_per_rad = 0.0;
    double cn_p = 0.0;
    double cn_r = 0.0;
    double cn_aileron_per_rad = 0.0;
    double cn_rudder_per_rad = 0.0;
};

struct FixedWingParameters {
    double mass_kg = 1.0;
    double gravity_m_s2 = 9.80665;
    double air_density_kg_m3 = 1.225;
    Eigen::Matrix3d inertia_kg_m2 = Eigen::Matrix3d::Identity();
    double wing_area_m2 = 1.0;
    double span_m = 1.0;
    double mean_chord_m = 1.0;
    double maximum_thrust_n = 0.0;
    double maximum_elevator_rad = 0.4363323129985824;
    double maximum_aileron_rad = 0.4363323129985824;
    double maximum_rudder_rad = 0.4363323129985824;
    double surface_time_constant_s = 0.05;
    double throttle_time_constant_s = 0.25;
    FixedWingAerodynamicCoefficients aero;
};

struct FixedWingState {
    Eigen::Vector3d position_ned_m = Eigen::Vector3d::Zero();
    Eigen::Vector3d velocity_body_m_s = Eigen::Vector3d::Zero();
    Eigen::Quaterniond body_to_ned = Eigen::Quaterniond::Identity();
    Eigen::Vector3d angular_velocity_body_rad_s = Eigen::Vector3d::Zero();
    double elevator_rad = 0.0;
    double aileron_rad = 0.0;
    double rudder_rad = 0.0;
    double throttle = 0.0;
};

struct FixedWingCommand {
    double elevator = 0.0;
    double aileron = 0.0;
    double rudder = 0.0;
    double throttle = 0.0;
};

struct FixedWingAerodynamicState {
    double airspeed_m_s = 0.0;
    double angle_of_attack_rad = 0.0;
    double sideslip_rad = 0.0;
    double dynamic_pressure_pa = 0.0;
    double lift_coefficient = 0.0;
    double drag_coefficient = 0.0;
    Eigen::Vector3d force_body_n = Eigen::Vector3d::Zero();
    Eigen::Vector3d moment_body_nm = Eigen::Vector3d::Zero();
};

class FixedWingModel {
public:
    explicit FixedWingModel(FixedWingParameters parameters);

    FixedWingState initial_state(double airspeed_m_s, double altitude_m) const;
    FixedWingAerodynamicState aerodynamics(
        const FixedWingState& state,
        const Eigen::Vector3d& wind_ned_m_s = Eigen::Vector3d::Zero()) const;
    FixedWingState step(
        const FixedWingState& state,
        const FixedWingCommand& command,
        double dt_s,
        const Eigen::Vector3d& wind_ned_m_s = Eigen::Vector3d::Zero()) const;

private:
    FixedWingParameters parameters_;
};

}  // namespace aeronet::vehicles
