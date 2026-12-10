#include "aeronet/control/multirotor_allocator.hpp"

#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#include <string>

static aeronet::vehicles::MultirotorParameters model_parameters(std::size_t count) {
    aeronet::vehicles::MultirotorParameters p;
    p.mass_kg = count == 4 ? 1.0 : 2.0;
    p.gravity_m_s2 = 9.81;
    p.inertia_kg_m2 = count == 4
        ? Eigen::Vector3d(.02, .02, .04).asDiagonal()
        : Eigen::Vector3d(.05, .05, .08).asDiagonal();
    const double arm = count == 4 ? .20 : .32;
    for (std::size_t i = 0; i < count; ++i) {
        const double angle = 2.0 * std::acos(-1.0) * i / count;
        p.rotors.push_back({
            Eigen::Vector3d(arm * std::cos(angle), arm * std::sin(angle), 0.0),
            i % 2 == 0 ? 1 : -1, 1e-4, 1e-6, 500.0, .04, .06});
    }
    return p;
}

int main(int argc, char** argv) {
    if (argc != 2) {
        std::cerr << "usage: multirotor_allocation_sweep OUTPUT.csv\n";
        return 2;
    }
    try {
        std::ofstream out(argv[1]);
        if (!out) throw std::runtime_error("cannot open output CSV");
        out << "vehicle,rotors,case,desired_thrust_N,desired_roll_Nm,desired_pitch_Nm,"
               "desired_yaw_Nm,achieved_thrust_N,achieved_roll_Nm,achieved_pitch_Nm,"
               "achieved_yaw_Nm,residual_norm,iterations,converged,saturated,"
               "motor_speeds_rad_s\n";
        out << std::setprecision(12);
        for (const std::size_t count : {4U, 6U}) {
            const auto parameters = model_parameters(count);
            const aeronet::control::MultirotorAllocator allocator(parameters);
            std::size_t case_id = 0;
            for (const double thrust : {5.0, 10.0, 15.0}) {
                for (const double roll : {-0.02, 0.0, 0.02}) {
                    for (const double yaw : {-0.005, 0.0, 0.005}) {
                        const aeronet::vehicles::BodyWrench desired{
                            thrust, Eigen::Vector3d(roll, 0.0, yaw)};
                        const auto r = allocator.allocate(desired);
                        out << (count == 4 ? "quad" : "hex") << ',' << count << ','
                            << case_id++ << ',' << thrust << ',' << roll << ",0," << yaw << ','
                            << r.achieved_wrench.thrust_n << ','
                            << r.achieved_wrench.torque_nm.x() << ','
                            << r.achieved_wrench.torque_nm.y() << ','
                            << r.achieved_wrench.torque_nm.z() << ','
                            << r.residual.norm() << ',' << r.iterations << ','
                            << (r.converged ? 1 : 0) << ',' << (r.saturated ? 1 : 0) << ",\"";
                        for (std::size_t i = 0; i < r.motor_speeds_rad_s.size(); ++i) {
                            if (i) out << ';';
                            out << r.motor_speeds_rad_s[i];
                        }
                        out << "\"\n";
                    }
                }
            }
        }
        if (!out) throw std::runtime_error("failed while writing output CSV");
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
    return 0;
}
