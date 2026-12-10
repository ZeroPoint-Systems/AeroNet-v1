#include "aeronet/control/multirotor_allocator.hpp"

#include <Eigen/Eigenvalues>

#include <algorithm>
#include <cmath>
#include <stdexcept>

namespace aeronet::control {

MultirotorAllocator::MultirotorAllocator(
    const vehicles::MultirotorParameters& parameters,
    AllocationOptions options)
    : effectiveness_(4, static_cast<Eigen::Index>(parameters.rotors.size())),
      upper_squared_speeds_(static_cast<Eigen::Index>(parameters.rotors.size())),
      weights_(options.wrench_weights),
      maximum_iterations_(options.maximum_iterations),
      convergence_tolerance_(options.convergence_tolerance),
      lipschitz_constant_(0.0) {
    if (parameters.rotors.size() < 4) {
        throw std::invalid_argument("allocation requires at least four rotors");
    }
    if (!weights_.allFinite() || (weights_.array() <= 0.0).any() ||
        maximum_iterations_ == 0 || !std::isfinite(convergence_tolerance_) ||
        convergence_tolerance_ <= 0.0) {
        throw std::invalid_argument("allocation options must be finite and positive");
    }

    for (Eigen::Index i = 0; i < effectiveness_.cols(); ++i) {
        const auto& rotor = parameters.rotors[static_cast<std::size_t>(i)];
        const double thrust = rotor.thrust_coefficient_n_per_rad_s2;
        effectiveness_(0, i) = thrust;
        effectiveness_(1, i) = rotor.position_body_m.y() * thrust;
        effectiveness_(2, i) = -rotor.position_body_m.x() * thrust;
        effectiveness_(3, i) = rotor.spin_direction *
            rotor.moment_coefficient_nm_per_rad_s2;
        upper_squared_speeds_[i] = rotor.maximum_speed_rad_s * rotor.maximum_speed_rad_s;
    }

    const Eigen::MatrixXd weighted = weights_.asDiagonal() * effectiveness_;
    const Eigen::MatrixXd hessian = weighted.transpose() * weighted;
    Eigen::SelfAdjointEigenSolver<Eigen::MatrixXd> eigensolver(hessian,
        Eigen::EigenvaluesOnly);
    if (eigensolver.info() != Eigen::Success ||
        !eigensolver.eigenvalues().allFinite() || eigensolver.eigenvalues().maxCoeff() <= 0.0) {
        throw std::invalid_argument("rotor geometry has no controllable thrust direction");
    }
    lipschitz_constant_ = eigensolver.eigenvalues().maxCoeff();
}

AllocationResult MultirotorAllocator::allocate(const vehicles::BodyWrench& desired) const {
    if (!std::isfinite(desired.thrust_n) || !desired.torque_nm.allFinite()) {
        throw std::invalid_argument("desired wrench must be finite");
    }
    Eigen::Vector4d target;
    target << desired.thrust_n, desired.torque_nm.x(),
        desired.torque_nm.y(), desired.torque_nm.z();
    const Eigen::Vector4d weighted_target = weights_.asDiagonal() * target;
    const Eigen::MatrixXd weighted = weights_.asDiagonal() * effectiveness_;

    Eigen::VectorXd squared_speeds = Eigen::VectorXd::Zero(effectiveness_.cols());
    const double step = 1.0 / lipschitz_constant_;
    AllocationResult result{};
    for (std::size_t iteration = 0; iteration < maximum_iterations_; ++iteration) {
        const Eigen::VectorXd gradient = weighted.transpose() *
            (weighted * squared_speeds - weighted_target);
        const Eigen::VectorXd next = (squared_speeds - step * gradient)
            .cwiseMax(0.0).cwiseMin(upper_squared_speeds_);
        result.iterations = iteration + 1;
        if ((next - squared_speeds).norm() <= convergence_tolerance_ *
            (1.0 + squared_speeds.norm())) {
            squared_speeds = next;
            result.converged = true;
            break;
        }
        squared_speeds = next;
    }

    result.motor_speeds_rad_s.resize(static_cast<std::size_t>(squared_speeds.size()));
    for (Eigen::Index i = 0; i < squared_speeds.size(); ++i) {
        result.motor_speeds_rad_s[static_cast<std::size_t>(i)] = std::sqrt(squared_speeds[i]);
    }
    const Eigen::Vector4d achieved = effectiveness_ * squared_speeds;
    result.residual = target - achieved;
    result.achieved_wrench = vehicles::BodyWrench{
        achieved[0], Eigen::Vector3d(achieved[1], achieved[2], achieved[3])};
    result.saturated = ((squared_speeds.array() <= 1e-10).any() ||
        (upper_squared_speeds_ - squared_speeds).array().abs().minCoeff() <= 1e-8);
    return result;
}

}  // namespace aeronet::control
