#pragma once

#include <Eigen/Dense>
#include <tuple>
#include <vector>

namespace aeronet::eigen_core {

struct CareResult {
    Eigen::MatrixXd P;
    Eigen::MatrixXd K;
    double residual_norm = 0.0;
    bool converged = false;
};

struct DareResult {
    Eigen::MatrixXd P;
    Eigen::MatrixXd K;
    double residual_norm = 0.0;
    bool converged = false;
};

struct NuGapResult {
    double nu_gap = 1.0;
    bool winding_ok = false;
    double b_opt_1 = 0.0;
    double b_opt_2 = 0.0;
};

double spectral_abscissa(const Eigen::MatrixXd& A);

/**
 * Solve continuous-time Lyapunov equation A^T P + P A + Q = 0
 * via Real Schur decomposition and Bartels-Stewart back-substitution (O(n^3)).
 */
Eigen::MatrixXd lyapunov_bartels_stewart(const Eigen::MatrixXd& A, const Eigen::MatrixXd& Q);

/**
 * Solve Continuous-time Algebraic Riccati Equation:
 *   A^T P + P A - P B R^{-1} B^T P + Q = 0
 * using Laub's Hamiltonian Schur method followed by Kleinman-Newton polish.
 */
CareResult care_schur(
    const Eigen::MatrixXd& A,
    const Eigen::MatrixXd& B,
    const Eigen::MatrixXd& Q,
    const Eigen::MatrixXd& R);

/**
 * Solve Discrete-time Algebraic Riccati Equation:
 *   A^T P A - P - A^T P B (R + B^T P B)^{-1} B^T P A + Q = 0
 * using Structure-Preserving Doubling Algorithm (SDA).
 */
DareResult dare_sda(
    const Eigen::MatrixXd& A,
    const Eigen::MatrixXd& B,
    const Eigen::MatrixXd& Q,
    const Eigen::MatrixXd& R,
    int max_iter = 60,
    double tol = 1e-12);

/**
 * Compute exact H-infinity norm ||C (sI - A)^{-1} B + D||_inf
 * via Boyd-Balakrishnan-Kabamba Hamiltonian bisection.
 */
double hinf_norm_bisection(
    const Eigen::MatrixXd& A,
    const Eigen::MatrixXd& B,
    const Eigen::MatrixXd& C,
    const Eigen::MatrixXd& D,
    double tol = 1e-7);

/**
 * Compute structured complex stability radius r_C(A; B_s, C_s) = 1 / ||C_s (sI - A)^{-1} B_s||_inf.
 */
double structured_stability_radius(
    const Eigen::MatrixXd& A,
    const Eigen::MatrixXd& B_struct,
    const Eigen::MatrixXd& C_struct,
    double tol = 1e-7);

/**
 * Compute Vinnicombe nu-gap metric delta_nu(P1, P2) for MIMO transfer matrices
 * P_i(s) = C_i (sI - A_i)^{-1} B_i, including winding-number verification.
 */
NuGapResult vinnicombe_nu_gap(
    const Eigen::MatrixXd& A1,
    const Eigen::MatrixXd& B1,
    const Eigen::MatrixXd& C1,
    const Eigen::MatrixXd& A2,
    const Eigen::MatrixXd& B2,
    const Eigen::MatrixXd& C2,
    int n_freq = 400);

/**
 * Compute exact Girsanov KL divergence rate:
 *   0.5 * tr(Sigma_w^{-1} * Delta_A * Sigma_x * Delta_A^T).
 */
double girsanov_kl_rate(
    const Eigen::MatrixXd& Sigma_w,
    const Eigen::MatrixXd& Delta_A,
    const Eigen::MatrixXd& Sigma_x);

}  // namespace aeronet::eigen_core
