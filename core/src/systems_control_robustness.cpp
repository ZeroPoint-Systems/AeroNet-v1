#include "aeronet/systems/linear_system.hpp"
#include "aeronet/control/controllers.hpp"
#include "aeronet/robustness/stability_radius.hpp"
#include "aeronet/information/fisher_info.hpp"
#include <algorithm>
#include <cmath>
#include <limits>
#include <stdexcept>

namespace aeronet::systems {

LinearSystem::LinearSystem(math::Matrix a, math::Matrix b)
    : A(std::move(a)), B(std::move(b)),
      C(math::Matrix::identity(A.rows)), D(math::Matrix(A.rows, B.cols, 0.0)) {
    if (A.rows != A.cols || A.rows != B.rows) throw std::invalid_argument("Invalid (A, B) dimensions.");
}

LinearSystem::LinearSystem(math::Matrix a, math::Matrix b, math::Matrix c, math::Matrix d)
    : A(std::move(a)), B(std::move(b)), C(std::move(c)), D(std::move(d)) {
    if (A.rows != A.cols || A.rows != B.rows || C.cols != A.cols)
        throw std::invalid_argument("Invalid state-space dimensions.");
}

LinearSystem LinearSystem::transform(const math::Matrix &T) const {
    auto T_inv = math::mat_inv(T);
    return LinearSystem(math::mat_mul(math::mat_mul(T, A), T_inv),
                        math::mat_mul(T, B),
                        math::mat_mul(C, T_inv),
                        D);
}

std::pair<math::Matrix, math::Matrix> LinearSystem::discretise_zoh(double dt) const {
    const std::size_t n = A.rows;
    const std::size_t m = B.cols;
    math::Matrix M(n + m, n + m, 0.0);
    for (std::size_t i = 0; i < n; ++i) {
        for (std::size_t j = 0; j < n; ++j) M(i, j) = A(i, j) * dt;
        for (std::size_t j = 0; j < m; ++j) M(i, n + j) = B(i, j) * dt;
    }
    math::Matrix E = math::mat_exp_pade(M);
    math::Matrix Ad(n, n, 0.0), Bd(n, m, 0.0);
    for (std::size_t i = 0; i < n; ++i) {
        for (std::size_t j = 0; j < n; ++j) Ad(i, j) = E(i, j);
        for (std::size_t j = 0; j < m; ++j) Bd(i, j) = E(i, n + j);
    }
    return {Ad, Bd};
}

math::Matrix LinearSystem::controllability_matrix() const {
    const std::size_t n = A.rows;
    const std::size_t m = B.cols;
    math::Matrix Cmat(n, n * m, 0.0);
    math::Matrix cur = B;
    for (std::size_t k = 0; k < n; ++k) {
        for (std::size_t i = 0; i < n; ++i)
            for (std::size_t j = 0; j < m; ++j)
                Cmat(i, k * m + j) = cur(i, j);
        if (k + 1 < n) cur = math::mat_mul(A, cur);
    }
    return Cmat;
}

math::Matrix LinearSystem::observability_matrix() const {
    const std::size_t n = A.rows;
    const std::size_t p = C.rows;
    math::Matrix Omat(n * p, n, 0.0);
    math::Matrix cur = C;
    for (std::size_t k = 0; k < n; ++k) {
        for (std::size_t i = 0; i < p; ++i)
            for (std::size_t j = 0; j < n; ++j)
                Omat(k * p + i, j) = cur(i, j);
        if (k + 1 < n) cur = math::mat_mul(cur, A);
    }
    return Omat;
}

LinearSystem integrator_chain(std::size_t r) {
    math::Matrix A(r, r, 0.0);
    for (std::size_t i = 0; i + 1 < r; ++i) A(i, i + 1) = 1.0;
    math::Matrix B(r, 1, 0.0);
    B(r - 1, 0) = 1.0;
    return LinearSystem(std::move(A), std::move(B));
}

LinearSystem aeroelastic_two_mode(double omega_f, double zeta, double gamma, double beta) {
    math::Matrix A(4, 4, 0.0);
    A(0, 1) = 1.0;
    A(1, 1) = -0.1; A(1, 2) = gamma;
    A(2, 3) = 1.0;
    A(3, 2) = -(omega_f * omega_f); A(3, 3) = -2.0 * zeta * omega_f;
    math::Matrix B(4, 1, 0.0);
    B(1, 0) = 1.0; B(3, 0) = beta;
    return LinearSystem(std::move(A), std::move(B));
}

}  // namespace aeronet::systems

namespace aeronet::control {

math::Matrix solve_lyapunov(const math::Matrix &A, const math::Matrix &Q) {
    const std::size_t n = A.rows;
    math::Matrix I = math::Matrix::identity(n);
    math::Matrix AT = A.transpose();
    /* (I kron A^T + A^T kron I) vec(X) = -vec(Q) */
    math::Matrix K_op = math::mat_add(math::kronecker(I, AT), math::kronecker(AT, I));
    math::Matrix K_inv = math::mat_inv(K_op);
    math::Matrix q_vec(n * n, 1, 0.0);
    for (std::size_t j = 0; j < n; ++j)
        for (std::size_t i = 0; i < n; ++i)
            q_vec(j * n + i, 0) = -Q(i, j);
    math::Matrix x_vec = math::mat_mul(K_inv, q_vec);
    math::Matrix X(n, n, 0.0);
    for (std::size_t j = 0; j < n; ++j)
        for (std::size_t i = 0; i < n; ++i)
            X(i, j) = x_vec(j * n + i, 0);
    return X;
}

math::Matrix solve_care_kleinman(const math::Matrix &A, const math::Matrix &B,
                                 const math::Matrix &Q, const math::Matrix &R,
                                 const math::Matrix &K_init, int max_iter, double tol) {
    math::Matrix R_inv = math::mat_inv(R);
    math::Matrix K = K_init;
    math::Matrix P(A.rows, A.cols, 0.0);
    for (int it = 0; it < max_iter; ++it) {
        math::Matrix A_cl = math::mat_add(A, math::mat_mul(B, K), 1.0, -1.0);
        math::Matrix Q_eff = math::mat_add(Q, math::mat_mul(K.transpose(), math::mat_mul(R, K)), 1.0, 1.0);
        math::Matrix P_new = solve_lyapunov(A_cl, Q_eff);
        double diff = math::mat_add(P_new, P, 1.0, -1.0).frobenius_norm();
        P = P_new;
        K = math::mat_mul(R_inv, math::mat_mul(B.transpose(), P));
        if (diff < tol) return P;
    }
    throw std::runtime_error("Kleinman CARE solver did not converge.");
}

math::Matrix lqr_gain(const math::Matrix &A, const math::Matrix &B,
                      const math::Matrix &Q, const math::Matrix &R,
                      const math::Matrix &K_init) {
    math::Matrix P = solve_care_kleinman(A, B, Q, R, K_init);
    return math::mat_mul(math::mat_inv(R), math::mat_mul(B.transpose(), P));
}

}  // namespace aeronet::control

namespace aeronet::robustness {

double resolvent_col_norm(const math::Matrix &A, double omega, std::size_t col_idx) {
    const std::size_t n = A.rows;
    std::vector<std::complex<double>> M(n * n, {0.0, 0.0});
    std::vector<std::complex<double>> rhs(n, {0.0, 0.0});
    rhs[col_idx] = {1.0, 0.0};
    for (std::size_t i = 0; i < n; ++i)
        for (std::size_t j = 0; j < n; ++j)
            M[i * n + j] = (i == j) ? std::complex<double>(-A(i, j), omega) : std::complex<double>(-A(i, j), 0.0);

    for (std::size_t col = 0; col < n; ++col) {
        std::size_t piv = col;
        double best = std::abs(M[col * n + col]);
        for (std::size_t r = col + 1; r < n; ++r) {
            if (std::abs(M[r * n + col]) > best) { best = std::abs(M[r * n + col]); piv = r; }
        }
        if (best < 1e-15) return std::numeric_limits<double>::infinity();
        if (piv != col) {
            for (std::size_t j = col; j < n; ++j) std::swap(M[col * n + j], M[piv * n + j]);
            std::swap(rhs[col], rhs[piv]);
        }
        const auto diag = M[col * n + col];
        for (std::size_t r = col + 1; r < n; ++r) {
            const auto f = M[r * n + col] / diag;
            for (std::size_t j = col + 1; j < n; ++j) M[r * n + j] -= f * M[col * n + j];
            rhs[r] -= f * rhs[col];
        }
    }
    std::vector<std::complex<double>> sol(n, {0.0, 0.0});
    for (std::size_t ii = n; ii > 0; --ii) {
        const std::size_t i = ii - 1;
        auto s = rhs[i];
        for (std::size_t j = i + 1; j < n; ++j) s -= M[i * n + j] * sol[j];
        sol[i] = s / M[i * n + i];
    }
    double norm2 = 0.0;
    for (const auto &z : sol) norm2 += std::norm(z);
    return std::sqrt(norm2);
}

double row_stability_radius(const math::Matrix &A, std::size_t row_idx, const std::vector<double> &w_grid) {
    double mx = 0.0;
    for (double w : w_grid) mx = std::max(mx, resolvent_col_norm(A, w, row_idx));
    return (mx > 0.0) ? (1.0 / mx) : std::numeric_limits<double>::infinity();
}

}  // namespace aeronet::robustness

namespace aeronet::information {

double girsanov_kl_rate(const math::Matrix &Sigma_w, const math::Matrix &Delta_A,
                        const math::Matrix &Sigma_x) {
    auto prod = math::mat_mul(math::mat_inv(Sigma_w),
                              math::mat_mul(Delta_A, math::mat_mul(Sigma_x, Delta_A.transpose())));
    return 0.5 * prod.trace();
}

}  // namespace aeronet::information
