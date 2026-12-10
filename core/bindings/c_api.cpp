#include "aeronet/math/matrix.hpp"
#include "aeronet/robustness/stability_radius.hpp"
#include "aeronet/information/fisher_info.hpp"
#include "aeronet/eigen/numerical_core.hpp"
#include <Eigen/Dense>
#include <algorithm>
#include <cmath>
#include <vector>

extern "C" {

int an_cpp_spectral_abscissa(const double *A_data, int n, double *absc_out) {
    if (!A_data || !absc_out || n <= 0) return -1;
    try {
        aeronet::math::Matrix A(static_cast<std::size_t>(n), static_cast<std::size_t>(n));
        std::copy(A_data, A_data + n * n, A.data.begin());
        *absc_out = aeronet::math::spectral_abscissa(A);
        return 0;
    } catch (...) {
        return -2;
    }
}

int an_cpp_row_stability_radius(const double *A_data, int n, int row_idx, double *radius_out) {
    if (!A_data || !radius_out || n <= 0 || row_idx < 0 || row_idx >= n) return -1;
    try {
        aeronet::math::Matrix A(static_cast<std::size_t>(n), static_cast<std::size_t>(n));
        std::copy(A_data, A_data + n * n, A.data.begin());
        std::vector<double> w_grid = {0.0};
        for (int i = 0; i < 600; ++i) w_grid.push_back(0.005 * std::pow(1.02, i));
        *radius_out = aeronet::robustness::row_stability_radius(A, static_cast<std::size_t>(row_idx), w_grid);
        return 0;
    } catch (...) {
        return -2;
    }
}

int an_cpp_girsanov_kl_rate(const double *Sw, const double *dA, const double *Sx, int n, double *kl_out) {
    if (!Sw || !dA || !Sx || !kl_out || n <= 0) return -1;
    try {
        std::size_t sz = static_cast<std::size_t>(n);
        aeronet::math::Matrix Sw_m(sz, sz), dA_m(sz, sz), Sx_m(sz, sz);
        std::copy(Sw, Sw + n * n, Sw_m.data.begin());
        std::copy(dA, dA + n * n, dA_m.data.begin());
        std::copy(Sx, Sx + n * n, Sx_m.data.begin());
        *kl_out = aeronet::information::girsanov_kl_rate(Sw_m, dA_m, Sx_m);
        return 0;
    } catch (...) {
        return -2;
    }
}

int an_eigen_lyapunov(const double *A_data, const double *Q_data, int n, double *P_out) {
    if (!A_data || !Q_data || !P_out || n <= 0) return -1;
    try {
        Eigen::Map<const Eigen::Matrix<double, Eigen::Dynamic, Eigen::Dynamic, Eigen::RowMajor>> A(A_data, n, n);
        Eigen::Map<const Eigen::Matrix<double, Eigen::Dynamic, Eigen::Dynamic, Eigen::RowMajor>> Q(Q_data, n, n);
        Eigen::MatrixXd P = aeronet::eigen_core::lyapunov_bartels_stewart(A, Q);
        Eigen::Map<Eigen::Matrix<double, Eigen::Dynamic, Eigen::Dynamic, Eigen::RowMajor>> P_map(P_out, n, n);
        P_map = P;
        return 0;
    } catch (...) {
        return -2;
    }
}

int an_eigen_care_lqr(
    const double *A_data, const double *B_data, const double *Q_data, const double *R_data,
    int n, int m, double *K_out, double *P_out) {
    if (!A_data || !B_data || !Q_data || !R_data || !K_out || n <= 0 || m <= 0) return -1;
    try {
        Eigen::Map<const Eigen::Matrix<double, Eigen::Dynamic, Eigen::Dynamic, Eigen::RowMajor>> A(A_data, n, n);
        Eigen::Map<const Eigen::Matrix<double, Eigen::Dynamic, Eigen::Dynamic, Eigen::RowMajor>> B(B_data, n, m);
        Eigen::Map<const Eigen::Matrix<double, Eigen::Dynamic, Eigen::Dynamic, Eigen::RowMajor>> Q(Q_data, n, n);
        Eigen::Map<const Eigen::Matrix<double, Eigen::Dynamic, Eigen::Dynamic, Eigen::RowMajor>> R(R_data, m, m);
        auto res = aeronet::eigen_core::care_schur(A, B, Q, R);
        Eigen::Map<Eigen::Matrix<double, Eigen::Dynamic, Eigen::Dynamic, Eigen::RowMajor>> K_map(K_out, m, n);
        K_map = res.K;
        if (P_out) {
            Eigen::Map<Eigen::Matrix<double, Eigen::Dynamic, Eigen::Dynamic, Eigen::RowMajor>> P_map(P_out, n, n);
            P_map = res.P;
        }
        return res.converged ? 0 : -3;
    } catch (...) {
        return -2;
    }
}

int an_eigen_hinf_norm(
    const double *A_data, const double *B_data, const double *C_data, const double *D_data,
    int n, int m, int p, double tol, double *norm_out) {
    if (!A_data || !B_data || !C_data || !D_data || !norm_out || n <= 0 || m <= 0 || p <= 0) return -1;
    try {
        Eigen::Map<const Eigen::Matrix<double, Eigen::Dynamic, Eigen::Dynamic, Eigen::RowMajor>> A(A_data, n, n);
        Eigen::Map<const Eigen::Matrix<double, Eigen::Dynamic, Eigen::Dynamic, Eigen::RowMajor>> B(B_data, n, m);
        Eigen::Map<const Eigen::Matrix<double, Eigen::Dynamic, Eigen::Dynamic, Eigen::RowMajor>> C(C_data, p, n);
        Eigen::Map<const Eigen::Matrix<double, Eigen::Dynamic, Eigen::Dynamic, Eigen::RowMajor>> D(D_data, p, m);
        *norm_out = aeronet::eigen_core::hinf_norm_bisection(A, B, C, D, tol);
        return 0;
    } catch (...) {
        return -2;
    }
}

}
