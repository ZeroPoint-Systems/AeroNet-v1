#pragma once

#include "aeronet/vehicles/multirotor.hpp"

#include <Eigen/Core>

#include <cstddef>
#include <vector>

namespace aeronet::control {

struct AllocationOptions {
    Eigen::Vector4d wrench_weights{1.0, 10.0, 10.0, 100.0};
    std::size_t maximum_iterations{2000};
    double convergence_tolerance{1e-10};
};

struct AllocationResult {
    std::vector<double> motor_speeds_rad_s;
    vehicles::BodyWrench achieved_wrench;
    Eigen::Vector4d residual;
    std::size_t iterations{};
    bool converged{};
    bool saturated{};
};

class MultirotorAllocator {
public:
    explicit MultirotorAllocator(
        const vehicles::MultirotorParameters& parameters,
        AllocationOptions options = {});

    AllocationResult allocate(const vehicles::BodyWrench& desired) const;

private:
    Eigen::Matrix<double, 4, Eigen::Dynamic> effectiveness_;
    Eigen::VectorXd upper_squared_speeds_;
    Eigen::Vector4d weights_;
    std::size_t maximum_iterations_;
    double convergence_tolerance_;
    double lipschitz_constant_;
};

}  // namespace aeronet::control
