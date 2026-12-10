#include "aeronet/eigen/integrators_estimation.hpp"
#include "aeronet/eigen/numerical_core.hpp"

#include <cassert>
#include <chrono>
#include <cmath>
#include <iostream>

using namespace aeronet::eigen_core;

int main() {
    // 1. Bartels-Stewart Lyapunov solver on non-symmetric 4x4 Hurwitz matrix
    Eigen::MatrixXd A4 = Eigen::MatrixXd::Zero(4, 4);
    A4(0, 1) = 1.0;
    A4(1, 2) = 1.0;
    A4(2, 3) = 1.0;
    A4.row(3) << -24.0, -50.0, -35.0, -10.0;  // poles at -1, -2, -3, -4
    Eigen::MatrixXd Q4 = Eigen::MatrixXd::Identity(4, 4);
    Eigen::MatrixXd P_lyap = lyapunov_bartels_stewart(A4, Q4);
    double lyap_res = (A4.transpose() * P_lyap + P_lyap * A4 + Q4).norm();
    assert(lyap_res < 1e-11);

    // 2. Laub Schur + Kleinman CARE on 4th-order integrator chain
    Eigen::MatrixXd A_chain = Eigen::MatrixXd::Zero(4, 4);
    A_chain(0, 1) = 1.0;
    A_chain(1, 2) = 1.0;
    A_chain(2, 3) = 1.0;
    Eigen::MatrixXd B_chain = Eigen::MatrixXd::Zero(4, 1);
    B_chain(3, 0) = 1.0;
    Eigen::MatrixXd R1 = Eigen::MatrixXd::Identity(1, 1);
    auto care = care_schur(A_chain, B_chain, Q4, R1);
    assert(care.converged);
    assert(care.residual_norm < 1e-10);
    assert(spectral_abscissa(A_chain - B_chain * care.K) < -0.5);

    // 3. Discrete-time Algebraic Riccati (SDA) on ZOH-like double integrator
    Eigen::MatrixXd Ad(2, 2);
    Ad << 1.0, 0.05, 0.0, 1.0;
    Eigen::MatrixXd Bd(2, 1);
    Bd << 0.00125, 0.05;
    Eigen::MatrixXd Qd = Eigen::MatrixXd::Identity(2, 2);
    auto dare = dare_sda(Ad, Bd, Qd, R1);
    assert(dare.converged);
    assert(dare.residual_norm < 1e-10);

    // 4. H-infinity norm bisection vs exact analytical peak of lightly damped 2nd-order system
    // G(s) = w_n^2 / (s^2 + 2*zeta*w_n*s + w_n^2), zeta = 0.1, w_n = 5.0
    // Exact ||G||_inf = 1 / (2*zeta*sqrt(1 - zeta^2)) = 5.025189076
    const double zeta = 0.1, wn = 5.0;
    Eigen::MatrixXd A2(2, 2), B2(2, 1), C2(1, 2), D2(1, 1);
    A2 << 0.0, 1.0, -wn * wn, -2.0 * zeta * wn;
    B2 << 0.0, wn * wn;
    C2 << 1.0, 0.0;
    D2 << 0.0;
    double hinf = hinf_norm_bisection(A2, B2, C2, D2, 1e-8);
    double hinf_exact = 1.0 / (2.0 * zeta * std::sqrt(1.0 - zeta * zeta));
    assert(std::abs(hinf - hinf_exact) < 1e-6);

    // 5. Vinnicombe nu-gap check
    Eigen::MatrixXd A2_pert = A2;
    A2_pert(1, 0) = -(wn * 1.05) * (wn * 1.05);
    auto nugap = vinnicombe_nu_gap(A2, B2, C2, A2_pert, B2, C2, 250);
    assert(nugap.winding_ok);
    assert(nugap.nu_gap > 0.0 && nugap.nu_gap < 1.0);

    // 6. Adaptive DOPRI5 ODE integrator on harmonic oscillator (T = 10s)
    Eigen::VectorXd x0(2);
    x0 << 1.0, 0.0;
    auto harm = integrate_dopri5(
        [](double, const Eigen::VectorXd& x) {
            Eigen::VectorXd dx(2);
            dx << x(1), -4.0 * x(0);
            return dx;
        },
        0.0, 10.0, x0, 1e-9, 1e-11);
    double exact_cos = std::cos(20.0);
    assert(std::abs(harm.x.back()(0) - exact_cos) < 1e-7);

    // 7. Lie-group SE(3) RK4 rigid-body propagation under high torque & spin
    RigidBodyState rb;
    rb.omega << 1.5, -2.0, 3.0;
    Eigen::Matrix3d J = Eigen::Vector3d(0.005, 0.005, 0.009).asDiagonal();
    for (int i = 0; i < 1000; ++i) {
        rb = rk4_se3_step(rb, 9.81 * 0.8, Eigen::Vector3d(0.02, -0.01, 0.005), 0.8, J, 9.81, 0.002);
    }
    double ortho_err = (rb.R.transpose() * rb.R - Eigen::Matrix3d::Identity()).norm();
    assert(ortho_err < 1e-12);
    assert(std::abs(rb.R.determinant() - 1.0) < 1e-12);

    // 8. Joseph-form EKF and UKF on nonlinear polar range-bearing tracking
    Eigen::VectorXd x_true(4);
    x_true << 2.0, 1.0, 0.5, -0.3;
    Eigen::VectorXd x_est(4);
    x_est << 1.7, 1.3, 0.4, -0.2;
    Eigen::MatrixXd P0 = 0.5 * Eigen::MatrixXd::Identity(4, 4);
    ExtendedKalmanFilter ekf(x_est, P0);
    UnscentedKalmanFilter ukf(x_est, P0);

    auto f_cv = [](const Eigen::VectorXd& x, double dt) {
        Eigen::VectorXd y = x;
        y(0) += dt * x(2);
        y(1) += dt * x(3);
        return y;
    };
    auto F_cv = [](const Eigen::VectorXd&, double dt) {
        Eigen::MatrixXd F = Eigen::MatrixXd::Identity(4, 4);
        F(0, 2) = dt;
        F(1, 3) = dt;
        return F;
    };
    auto h_rb = [](const Eigen::VectorXd& x) {
        Eigen::VectorXd z(2);
        z(0) = std::hypot(x(0), x(1));
        z(1) = std::atan2(x(1), x(0));
        return z;
    };
    auto H_rb = [](const Eigen::VectorXd& x) {
        double r2 = std::max(1e-6, x(0) * x(0) + x(1) * x(1));
        double r = std::sqrt(r2);
        Eigen::MatrixXd H = Eigen::MatrixXd::Zero(2, 4);
        H(0, 0) = x(0) / r;
        H(0, 1) = x(1) / r;
        H(1, 0) = -x(1) / r2;
        H(1, 1) = x(0) / r2;
        return H;
    };
    Eigen::MatrixXd Q_ekf = 1e-5 * Eigen::MatrixXd::Identity(4, 4);
    Eigen::MatrixXd R_ekf = 1e-4 * Eigen::MatrixXd::Identity(2, 2);

    for (int k = 0; k < 80; ++k) {
        x_true = f_cv(x_true, 0.05);
        Eigen::VectorXd z = h_rb(x_true);
        ekf.predict(f_cv, F_cv, Q_ekf, 0.05);
        ekf.update(z, h_rb, H_rb, R_ekf);
        ukf.predict(f_cv, Q_ekf, 0.05);
        ukf.update(z, h_rb, R_ekf);
    }
    assert((ekf.state() - x_true).norm() < 0.05);
    assert((ukf.state() - x_true).norm() < 0.05);

    std::cout << "Eigen3 Aerospace Core PASSED | lyap_res=" << lyap_res
              << " | care_res=" << care.residual_norm
              << " | dare_res=" << dare.residual_norm
              << " | hinf_err=" << std::abs(hinf - hinf_exact)
              << " | se3_ortho_err=" << ortho_err
              << " | ekf_err=" << (ekf.state() - x_true).norm()
              << " | ukf_err=" << (ukf.state() - x_true).norm() << std::endl;
    return 0;
}
