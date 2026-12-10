#include "aeronet/vehicles/fixed_wing.hpp"

#include <Eigen/Cholesky>

#include <algorithm>
#include <array>
#include <cmath>
#include <stdexcept>
#include <utility>

namespace aeronet::vehicles {
namespace {

constexpr double kMinRateAirspeed = 0.1;
constexpr double kHalfPi = 1.5707963267948966;

struct StateDerivative {
    Eigen::Vector3d position = Eigen::Vector3d::Zero();
    Eigen::Vector3d velocity = Eigen::Vector3d::Zero();
    Eigen::Quaterniond attitude = Eigen::Quaterniond(0.0, 0.0, 0.0, 0.0);
    Eigen::Vector3d angular_velocity = Eigen::Vector3d::Zero();
    double elevator = 0.0;
    double aileron = 0.0;
    double rudder = 0.0;
    double throttle = 0.0;
};

FixedWingState add_scaled(const FixedWingState& state,
                          const StateDerivative& derivative, double scale) {
    FixedWingState out = state;
    out.position_ned_m += scale * derivative.position;
    out.velocity_body_m_s += scale * derivative.velocity;
    out.body_to_ned.coeffs() += scale * derivative.attitude.coeffs();
    if (out.body_to_ned.norm() > 1e-12) out.body_to_ned.normalize();
    out.angular_velocity_body_rad_s += scale * derivative.angular_velocity;
    out.elevator_rad += scale * derivative.elevator;
    out.aileron_rad += scale * derivative.aileron;
    out.rudder_rad += scale * derivative.rudder;
    out.throttle += scale * derivative.throttle;
    return out;
}

FixedWingAerodynamicState evaluate_aerodynamics(
    const FixedWingParameters& parameters, const FixedWingState& state,
    const Eigen::Vector3d& wind_ned_m_s) {
    const auto& aero = parameters.aero;
    const Eigen::Quaterniond q = state.body_to_ned.normalized();
    const Eigen::Vector3d wind_body = q.conjugate() * wind_ned_m_s;
    const Eigen::Vector3d relative_air = state.velocity_body_m_s - wind_body;
    const double u = relative_air.x();
    const double v = relative_air.y();
    const double w = relative_air.z();
    const double airspeed = relative_air.norm();
    const double safe_speed = std::max(airspeed, kMinRateAirspeed);
    const double alpha = airspeed > 1e-8 ? std::atan2(w, u) : 0.0;
    const double beta = airspeed > 1e-8
        ? std::asin(std::clamp(v / airspeed, -1.0, 1.0)) : 0.0;
    const double qbar = 0.5 * parameters.air_density_kg_m3 * airspeed * airspeed;
    const auto& omega = state.angular_velocity_body_rad_s;
    const double p_hat = omega.x() * parameters.span_m / (2.0 * safe_speed);
    const double q_hat = omega.y() * parameters.mean_chord_m / (2.0 * safe_speed);
    const double r_hat = omega.z() * parameters.span_m / (2.0 * safe_speed);

    const double linear_cl = aero.cl_zero + aero.cl_alpha_per_rad * alpha;
    double cl = 0.0;
    const double abs_alpha = std::abs(alpha);
    if (abs_alpha <= aero.stall_alpha_rad) {
        cl = std::clamp(linear_cl, -aero.cl_max, aero.cl_max);
    } else {
        const double remaining = std::clamp(
            (kHalfPi - abs_alpha) / (kHalfPi - aero.stall_alpha_rad), 0.0, 1.0);
        cl = std::copysign(aero.cl_max * remaining, alpha);
    }
    const double post_stall = std::max(0.0, abs_alpha - aero.stall_alpha_rad);
    const double cd = aero.cd_zero + aero.cd_induced * cl * cl +
        aero.cd_post_stall_per_rad2 * post_stall * post_stall;

    const double cy = aero.cy_beta_per_rad * beta + aero.cy_p * p_hat +
        aero.cy_r * r_hat + aero.cy_aileron_per_rad * state.aileron_rad +
        aero.cy_rudder_per_rad * state.rudder_rad;
    const double roll = aero.cl_beta_per_rad * beta + aero.cl_p * p_hat +
        aero.cl_r * r_hat + aero.cl_aileron_per_rad * state.aileron_rad +
        aero.cl_rudder_per_rad * state.rudder_rad;
    const double pitch = aero.cm_zero + aero.cm_alpha_per_rad * alpha +
        aero.cm_q * q_hat + aero.cm_elevator_per_rad * state.elevator_rad;
    const double yaw = aero.cn_beta_per_rad * beta + aero.cn_p * p_hat +
        aero.cn_r * r_hat + aero.cn_aileron_per_rad * state.aileron_rad +
        aero.cn_rudder_per_rad * state.rudder_rad;

    const double lift = qbar * parameters.wing_area_m2 * cl;
    const double drag = qbar * parameters.wing_area_m2 * cd;
    FixedWingAerodynamicState result;
    result.airspeed_m_s = airspeed;
    result.angle_of_attack_rad = alpha;
    result.sideslip_rad = beta;
    result.dynamic_pressure_pa = qbar;
    result.lift_coefficient = cl;
    result.drag_coefficient = cd;
    result.force_body_n << -drag * std::cos(alpha) + lift * std::sin(alpha),
        qbar * parameters.wing_area_m2 * cy,
        -drag * std::sin(alpha) - lift * std::cos(alpha);
    result.moment_body_nm << qbar * parameters.wing_area_m2 * parameters.span_m * roll,
        qbar * parameters.wing_area_m2 * parameters.mean_chord_m * pitch,
        qbar * parameters.wing_area_m2 * parameters.span_m * yaw;
    return result;
}

StateDerivative derivative(const FixedWingParameters& parameters,
                           const FixedWingState& state,
                           const FixedWingCommand& command,
                           const Eigen::Vector3d& wind_ned_m_s) {
    const auto aero = evaluate_aerodynamics(parameters, state, wind_ned_m_s);
    const Eigen::Vector3d thrust_body(parameters.maximum_thrust_n * state.throttle, 0.0, 0.0);
    const Eigen::Vector3d gravity_ned(0.0, 0.0, parameters.gravity_m_s2);
    const Eigen::Vector3d gravity_body = state.body_to_ned.normalized().conjugate() * gravity_ned;
    const Eigen::Vector3d force = aero.force_body_n + thrust_body;
    const Eigen::Vector3d& omega = state.angular_velocity_body_rad_s;

    StateDerivative result;
    result.position = state.body_to_ned.normalized() * state.velocity_body_m_s;
    result.velocity = force / parameters.mass_kg + gravity_body - omega.cross(state.velocity_body_m_s);
    result.attitude = state.body_to_ned * Eigen::Quaterniond(0.0, omega.x(), omega.y(), omega.z());
    result.attitude.coeffs() *= 0.5;
    result.angular_velocity = parameters.inertia_kg_m2.ldlt().solve(
        aero.moment_body_nm - omega.cross(parameters.inertia_kg_m2 * omega));
    result.elevator = (command.elevator * parameters.maximum_elevator_rad - state.elevator_rad) /
        parameters.surface_time_constant_s;
    result.aileron = (command.aileron * parameters.maximum_aileron_rad - state.aileron_rad) /
        parameters.surface_time_constant_s;
    result.rudder = (command.rudder * parameters.maximum_rudder_rad - state.rudder_rad) /
        parameters.surface_time_constant_s;
    result.throttle = (command.throttle - state.throttle) / parameters.throttle_time_constant_s;
    return result;
}

}  // namespace

FixedWingModel::FixedWingModel(FixedWingParameters parameters)
    : parameters_(std::move(parameters)) {
    const std::array<double, 10> positive = {
        parameters_.mass_kg, parameters_.gravity_m_s2, parameters_.air_density_kg_m3,
        parameters_.wing_area_m2, parameters_.span_m, parameters_.mean_chord_m,
        parameters_.maximum_elevator_rad, parameters_.maximum_aileron_rad,
        parameters_.maximum_rudder_rad, parameters_.surface_time_constant_s};
    for (double value : positive) {
        if (!std::isfinite(value) || value <= 0.0) {
            throw std::invalid_argument("fixed-wing physical scales must be finite and positive");
        }
    }
    if (!std::isfinite(parameters_.maximum_thrust_n) || parameters_.maximum_thrust_n < 0.0 ||
        !std::isfinite(parameters_.throttle_time_constant_s) || parameters_.throttle_time_constant_s <= 0.0 ||
        !parameters_.inertia_kg_m2.allFinite() ||
        (parameters_.inertia_kg_m2 - parameters_.inertia_kg_m2.transpose()).norm() > 1e-10) {
        throw std::invalid_argument("fixed-wing inertia and propulsion parameters are invalid");
    }
    Eigen::LLT<Eigen::Matrix3d> inertia_factor(parameters_.inertia_kg_m2);
    if (inertia_factor.info() != Eigen::Success) {
        throw std::invalid_argument("fixed-wing inertia must be positive definite");
    }
    const auto& aero = parameters_.aero;
    const std::array<double, 26> coefficients = {
        aero.cl_zero, aero.cl_alpha_per_rad, aero.cl_max, aero.stall_alpha_rad,
        aero.cd_zero, aero.cd_induced, aero.cd_post_stall_per_rad2,
        aero.cy_beta_per_rad, aero.cy_p, aero.cy_r, aero.cy_aileron_per_rad,
        aero.cy_rudder_per_rad, aero.cl_beta_per_rad, aero.cl_p, aero.cl_r,
        aero.cl_aileron_per_rad, aero.cl_rudder_per_rad, aero.cm_zero,
        aero.cm_alpha_per_rad, aero.cm_q, aero.cm_elevator_per_rad,
        aero.cn_beta_per_rad, aero.cn_p, aero.cn_r, aero.cn_aileron_per_rad,
        aero.cn_rudder_per_rad};
    for (double value : coefficients) {
        if (!std::isfinite(value)) {
            throw std::invalid_argument("fixed-wing aerodynamic coefficients must be finite");
        }
    }
    if (aero.cl_max <= 0.0 || aero.stall_alpha_rad <= 0.0 || aero.stall_alpha_rad >= kHalfPi ||
        aero.cd_zero < 0.0 || aero.cd_induced < 0.0 || aero.cd_post_stall_per_rad2 < 0.0) {
        throw std::invalid_argument("fixed-wing lift and drag limits are invalid");
    }
}

FixedWingState FixedWingModel::initial_state(double airspeed_m_s, double altitude_m) const {
    if (!std::isfinite(airspeed_m_s) || airspeed_m_s < 0.0 ||
        !std::isfinite(altitude_m) || altitude_m < 0.0) {
        throw std::invalid_argument("initial airspeed and altitude must be finite and non-negative");
    }
    FixedWingState state;
    state.position_ned_m.z() = -altitude_m;
    state.velocity_body_m_s.x() = airspeed_m_s;
    return state;
}

FixedWingAerodynamicState FixedWingModel::aerodynamics(
    const FixedWingState& state, const Eigen::Vector3d& wind_ned_m_s) const {
    if (!state.position_ned_m.allFinite() || !state.velocity_body_m_s.allFinite() ||
        !state.angular_velocity_body_rad_s.allFinite() || !wind_ned_m_s.allFinite() ||
        !state.body_to_ned.coeffs().allFinite() || state.body_to_ned.norm() < 1e-9 ||
        !std::isfinite(state.elevator_rad) || !std::isfinite(state.aileron_rad) ||
        !std::isfinite(state.rudder_rad) || !std::isfinite(state.throttle)) {
        throw std::invalid_argument("fixed-wing state and wind must be finite with a valid attitude");
    }
    return evaluate_aerodynamics(parameters_, state, wind_ned_m_s);
}

FixedWingState FixedWingModel::step(
    const FixedWingState& state, const FixedWingCommand& command,
    double dt_s, const Eigen::Vector3d& wind_ned_m_s) const {
    if (!std::isfinite(dt_s) || dt_s <= 0.0 ||
        !std::isfinite(command.elevator) || std::abs(command.elevator) > 1.0 ||
        !std::isfinite(command.aileron) || std::abs(command.aileron) > 1.0 ||
        !std::isfinite(command.rudder) || std::abs(command.rudder) > 1.0 ||
        !std::isfinite(command.throttle) || command.throttle < 0.0 || command.throttle > 1.0) {
        throw std::invalid_argument("fixed-wing command or time step is outside its valid range");
    }
    (void)aerodynamics(state, wind_ned_m_s);

    const StateDerivative k1 = derivative(parameters_, state, command, wind_ned_m_s);
    const StateDerivative k2 = derivative(parameters_, add_scaled(state, k1, 0.5 * dt_s), command, wind_ned_m_s);
    const StateDerivative k3 = derivative(parameters_, add_scaled(state, k2, 0.5 * dt_s), command, wind_ned_m_s);
    const StateDerivative k4 = derivative(parameters_, add_scaled(state, k3, dt_s), command, wind_ned_m_s);
    FixedWingState next = state;
    next.position_ned_m += (dt_s / 6.0) *
        (k1.position + 2.0 * k2.position + 2.0 * k3.position + k4.position);
    next.velocity_body_m_s += (dt_s / 6.0) *
        (k1.velocity + 2.0 * k2.velocity + 2.0 * k3.velocity + k4.velocity);
    next.body_to_ned.coeffs() += (dt_s / 6.0) *
        (k1.attitude.coeffs() + 2.0 * k2.attitude.coeffs() +
         2.0 * k3.attitude.coeffs() + k4.attitude.coeffs());
    next.body_to_ned.normalize();
    next.angular_velocity_body_rad_s += (dt_s / 6.0) *
        (k1.angular_velocity + 2.0 * k2.angular_velocity +
         2.0 * k3.angular_velocity + k4.angular_velocity);
    next.elevator_rad += (dt_s / 6.0) *
        (k1.elevator + 2.0 * k2.elevator + 2.0 * k3.elevator + k4.elevator);
    next.aileron_rad += (dt_s / 6.0) *
        (k1.aileron + 2.0 * k2.aileron + 2.0 * k3.aileron + k4.aileron);
    next.rudder_rad += (dt_s / 6.0) *
        (k1.rudder + 2.0 * k2.rudder + 2.0 * k3.rudder + k4.rudder);
    next.throttle += (dt_s / 6.0) *
        (k1.throttle + 2.0 * k2.throttle + 2.0 * k3.throttle + k4.throttle);
    next.throttle = std::clamp(next.throttle, 0.0, 1.0);
    return next;
}

}  // namespace aeronet::vehicles
