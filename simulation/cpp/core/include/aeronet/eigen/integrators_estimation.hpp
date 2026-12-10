#pragma once

#include <Eigen/Dense>
#include <functional>
#include <vector>

namespace aeronet::eigen_core {

struct OdeResult {
    std::vector<double> t;
    std::vector<Eigen::VectorXd> x;
    int steps_accepted = 0;
    int steps_rejected = 0;
};

/**
 * Adaptive Dormand-Prince RK45 (DOPRI5) ODE integrator with FSAL and PI step control.
 */
OdeResult integrate_dopri5(
    const std::function<Eigen::VectorXd(double, const Eigen::VectorXd&)>& f,
    double t0,
    double tf,
    const Eigen::VectorXd& x0,
    double rtol = 1e-7,
    double atol = 1e-9,
    double h_init = 0.01,
    int max_steps = 100000);

/**
 * Fixed-step Euler-Maruyama SDE integrator for dx = f(t,x) dt + G(t,x) dW_t.
 */
OdeResult integrate_sde_euler_maruyama(
    const std::function<Eigen::VectorXd(double, const Eigen::VectorXd&)>& drift,
    const std::function<Eigen::MatrixXd(double, const Eigen::VectorXd&)>& diffusion,
    double t0,
    double tf,
    const Eigen::VectorXd& x0,
    double dt,
    unsigned int seed = 42);

// Lie-group SO(3) / SE(3) primitives
Eigen::Matrix3d hat_so3(const Eigen::Vector3d& w);
Eigen::Vector3d vee_so3(const Eigen::Matrix3d& W);
Eigen::Matrix3d exp_so3(const Eigen::Vector3d& phi);
Eigen::Vector3d log_so3(const Eigen::Matrix3d& R);

struct RigidBodyState {
    Eigen::Vector3d p = Eigen::Vector3d::Zero();
    Eigen::Vector3d v = Eigen::Vector3d::Zero();
    Eigen::Matrix3d R = Eigen::Matrix3d::Identity();
    Eigen::Vector3d omega = Eigen::Vector3d::Zero();
};

/**
 * Lie-group RK4 step on SE(3) preserving R in SO(3) to machine precision.
 */
RigidBodyState rk4_se3_step(
    const RigidBodyState& s,
    double total_thrust,
    const Eigen::Vector3d& body_torque,
    double mass,
    const Eigen::Matrix3d& inertia,
    double gravity,
    double dt);

/**
 * Extended Kalman Filter (EKF) with Joseph-form covariance update.
 */
class ExtendedKalmanFilter {
public:
    ExtendedKalmanFilter(const Eigen::VectorXd& x0, const Eigen::MatrixXd& P0);

    void predict(
        const std::function<Eigen::VectorXd(const Eigen::VectorXd&, double)>& f_disc,
        const std::function<Eigen::MatrixXd(const Eigen::VectorXd&, double)>& F_jac,
        const Eigen::MatrixXd& Q,
        double dt);

    void update(
        const Eigen::VectorXd& z,
        const std::function<Eigen::VectorXd(const Eigen::VectorXd&)>& h_meas,
        const std::function<Eigen::MatrixXd(const Eigen::VectorXd&)>& H_jac,
        const Eigen::MatrixXd& R);

    const Eigen::VectorXd& state() const { return x_; }
    const Eigen::MatrixXd& covariance() const { return P_; }

private:
    Eigen::VectorXd x_;
    Eigen::MatrixXd P_;
};

/**
 * Unscented Kalman Filter (UKF) with Merwe scaled sigma points.
 */
class UnscentedKalmanFilter {
public:
    UnscentedKalmanFilter(
        const Eigen::VectorXd& x0,
        const Eigen::MatrixXd& P0,
        double alpha = 1e-2,
        double beta = 2.0,
        double kappa = 0.0);

    void predict(
        const std::function<Eigen::VectorXd(const Eigen::VectorXd&, double)>& f_disc,
        const Eigen::MatrixXd& Q,
        double dt);

    void update(
        const Eigen::VectorXd& z,
        const std::function<Eigen::VectorXd(const Eigen::VectorXd&)>& h_meas,
        const Eigen::MatrixXd& R);

    const Eigen::VectorXd& state() const { return x_; }
    const Eigen::MatrixXd& covariance() const { return P_; }

private:
    std::vector<Eigen::VectorXd> sigma_points(const Eigen::VectorXd& x, const Eigen::MatrixXd& P) const;

    Eigen::VectorXd x_;
    Eigen::MatrixXd P_;
    double alpha_;
    double beta_;
    double kappa_;
    double lambda_;
    Eigen::VectorXd Wm_;
    Eigen::VectorXd Wc_;
};

}  // namespace aeronet::eigen_core
