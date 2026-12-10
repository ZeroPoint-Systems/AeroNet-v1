#include "aeronet/vehicles/fixed_wing.hpp"

#include <cassert>
#include <cmath>
#include <stdexcept>

namespace {

aeronet::vehicles::FixedWingParameters parameters() {
    aeronet::vehicles::FixedWingParameters p;
    p.mass_kg = 2.0;
    p.gravity_m_s2 = 9.81;
    p.air_density_kg_m3 = 1.225;
    p.inertia_kg_m2 = Eigen::Vector3d(0.3, 0.4, 0.5).asDiagonal();
    p.wing_area_m2 = 0.8;
    p.span_m = 1.8;
    p.mean_chord_m = 0.4;
    p.maximum_thrust_n = 12.0;
    p.surface_time_constant_s = 0.05;
    p.throttle_time_constant_s = 0.25;
    p.aero.cl_zero = p.mass_kg * p.gravity_m_s2 /
        (0.5 * p.air_density_kg_m3 * 20.0 * 20.0 * p.wing_area_m2);
    p.aero.cl_alpha_per_rad = 5.0;
    p.aero.cl_max = 1.2;
    p.aero.stall_alpha_rad = 0.3;
    p.aero.cd_zero = 0.0;
    p.aero.cd_induced = 0.0;
    p.aero.cd_post_stall_per_rad2 = 0.0;
    p.aero.cm_elevator_per_rad = -0.8;
    p.aero.cl_aileron_per_rad = 0.2;
    p.aero.cn_rudder_per_rad = -0.15;
    return p;
}

}  // namespace

int main() {
    using aeronet::vehicles::FixedWingCommand;
    using aeronet::vehicles::FixedWingModel;

    FixedWingModel model(parameters());
    auto state = model.initial_state(20.0, 100.0);
    for (int i = 0; i < 200; ++i) {
        state = model.step(state, FixedWingCommand{}, 0.005);
    }
    assert(std::abs(state.position_ned_m.x() - 20.0) < 1e-8);
    assert(std::abs(state.position_ned_m.z() + 100.0) < 1e-8);
    assert(std::abs(state.velocity_body_m_s.x() - 20.0) < 1e-8);
    assert(std::abs(state.body_to_ned.norm() - 1.0) < 1e-12);
    assert(state.angular_velocity_body_rad_s.norm() < 1e-10);

    const auto level_aero = model.aerodynamics(model.initial_state(20.0, 0.0));
    assert(std::abs(level_aero.lift_coefficient - parameters().aero.cl_zero) < 1e-12);
    assert(std::abs(level_aero.force_body_n.z() + parameters().mass_kg * parameters().gravity_m_s2) < 1e-10);

    auto high_alpha = model.initial_state(10.0, 0.0);
    high_alpha.velocity_body_m_s.z() = 10.0 * std::tan(0.5);
    const auto stalled = model.aerodynamics(high_alpha);
    assert(stalled.angle_of_attack_rad > parameters().aero.stall_alpha_rad);
    assert(stalled.lift_coefficient < parameters().aero.cl_max);
    assert(stalled.lift_coefficient > 0.0);

    auto with_drag = parameters();
    with_drag.aero.cd_zero = 0.04;
    FixedWingModel wind_model(with_drag);
    const auto headwind = wind_model.aerodynamics(
        wind_model.initial_state(20.0, 0.0), Eigen::Vector3d(5.0, 0.0, 0.0));
    assert(std::abs(headwind.airspeed_m_s - 15.0) < 1e-12);
    assert(headwind.force_body_n.x() < 0.0);

    FixedWingCommand deflect;
    deflect.elevator = 1.0;
    deflect.aileron = -0.5;
    deflect.rudder = 0.25;
    deflect.throttle = 1.0;
    auto actuated = model.initial_state(20.0, 0.0);
    for (int i = 0; i < 100; ++i) actuated = model.step(actuated, deflect, 0.001);
    assert(std::abs(actuated.elevator_rad - parameters().maximum_elevator_rad *
                    (1.0 - std::exp(-0.1 / parameters().surface_time_constant_s))) < 2e-5);
    assert(std::abs(actuated.aileron_rad + 0.5 * parameters().maximum_aileron_rad *
                    (1.0 - std::exp(-0.1 / parameters().surface_time_constant_s))) < 2e-5);
    assert(actuated.throttle > 0.32 && actuated.throttle < 0.34);
    assert(actuated.velocity_body_m_s.x() > 20.0);
    assert(std::abs(actuated.angular_velocity_body_rad_s.y()) > 1e-4);

    bool rejected_command = false;
    try {
        FixedWingCommand invalid;
        invalid.aileron = 1.1;
        (void)model.step(state, invalid, 0.01);
    } catch (const std::invalid_argument&) {
        rejected_command = true;
    }
    assert(rejected_command);

    bool rejected_inertia = false;
    try {
        auto invalid = parameters();
        invalid.inertia_kg_m2(1, 1) = -0.1;
        FixedWingModel bad_model(invalid);
        (void)bad_model;
    } catch (const std::invalid_argument&) {
        rejected_inertia = true;
    }
    assert(rejected_inertia);
    return 0;
}
