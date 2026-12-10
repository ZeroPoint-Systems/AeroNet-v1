#include "aeronet_engine.hpp"
#include <algorithm>
#include <cmath>
#include <limits>
#include <random>
#include <stdexcept>

namespace aeronet {

Matrix Matrix::identity(std::size_t n) {
    Matrix I(n, n, 0.0);
    for (std::size_t i = 0; i < n; ++i) I(i, i) = 1.0;
    return I;
}

Matrix Matrix::transpose() const {
    Matrix T(cols, rows, 0.0);
    for (std::size_t i = 0; i < rows; ++i)
        for (std::size_t j = 0; j < cols; ++j)
            T(j, i) = (*this)(i, j);
    return T;
}

double Matrix::trace() const {
    const std::size_t n = std::min(rows, cols);
    double s = 0.0;
    for (std::size_t i = 0; i < n; ++i) s += (*this)(i, i);
    return s;
}

double Matrix::frobenius_norm() const {
    double s = 0.0;
    for (double v : data) s += v * v;
    return std::sqrt(s);
}

Matrix mat_mul(const Matrix &A, const Matrix &B) {
    if (A.cols != B.rows) throw std::invalid_argument("mat_mul dimension mismatch");
    Matrix C(A.rows, B.cols, 0.0);
    for (std::size_t i = 0; i < A.rows; ++i) {
        for (std::size_t k = 0; k < A.cols; ++k) {
            const double aik = A(i, k);
            for (std::size_t j = 0; j < B.cols; ++j) {
                C(i, j) += aik * B(k, j);
            }
        }
    }
    return C;
}

Matrix mat_add(const Matrix &A, const Matrix &B, double alpha, double beta) {
    if (A.rows != B.rows || A.cols != B.cols) throw std::invalid_argument("mat_add dimension mismatch");
    Matrix C(A.rows, A.cols, 0.0);
    for (std::size_t i = 0; i < A.data.size(); ++i) C.data[i] = alpha * A.data[i] + beta * B.data[i];
    return C;
}

Matrix mat_inv(const Matrix &A) {
    if (A.rows != A.cols) throw std::invalid_argument("mat_inv requires square matrix");
    const std::size_t n = A.rows;
    Matrix M(n, 2 * n, 0.0);
    for (std::size_t i = 0; i < n; ++i) {
        for (std::size_t j = 0; j < n; ++j) M(i, j) = A(i, j);
        M(i, n + i) = 1.0;
    }
    for (std::size_t col = 0; col < n; ++col) {
        std::size_t piv = col;
        double best = std::abs(M(col, col));
        for (std::size_t r = col + 1; r < n; ++r) {
            if (std::abs(M(r, col)) > best) {
                best = std::abs(M(r, col));
                piv = r;
            }
        }
        if (best < 1e-14) throw std::runtime_error("Singular matrix in mat_inv");
        if (piv != col) {
            for (std::size_t j = 0; j < 2 * n; ++j) std::swap(M(col, j), M(piv, j));
        }
        const double diag = M(col, col);
        for (std::size_t j = 0; j < 2 * n; ++j) M(col, j) /= diag;
        for (std::size_t r = 0; r < n; ++r) {
            if (r == col) continue;
            const double f = M(r, col);
            for (std::size_t j = 0; j < 2 * n; ++j) M(r, j) -= f * M(col, j);
        }
    }
    Matrix inv(n, n, 0.0);
    for (std::size_t i = 0; i < n; ++i)
        for (std::size_t j = 0; j < n; ++j)
            inv(i, j) = M(i, n + j);
    return inv;
}

Matrix kronecker(const Matrix &A, const Matrix &B) {
    Matrix K(A.rows * B.rows, A.cols * B.cols, 0.0);
    for (std::size_t i = 0; i < A.rows; ++i)
        for (std::size_t j = 0; j < A.cols; ++j)
            for (std::size_t p = 0; p < B.rows; ++p)
                for (std::size_t q = 0; q < B.cols; ++q)
                    K(i * B.rows + p, j * B.cols + q) = A(i, j) * B(p, q);
    return K;
}

Matrix similarity_transform(const Matrix &A, const Matrix &T) {
    return mat_mul(mat_mul(T, A), mat_inv(T));
}

double resolvent_col_norm(const Matrix &A, double omega, std::size_t col_idx) {
    const std::size_t n = A.rows;
    std::vector<std::complex<double>> M(n * n, {0.0, 0.0});
    std::vector<std::complex<double>> rhs(n, {0.0, 0.0});
    rhs[col_idx] = {1.0, 0.0};
    for (std::size_t i = 0; i < n; ++i) {
        for (std::size_t j = 0; j < n; ++j) {
            M[i * n + j] = (i == j) ? std::complex<double>(-A(i, j), omega)
                                    : std::complex<double>(-A(i, j), 0.0);
        }
    }
    for (std::size_t col = 0; col < n; ++col) {
        std::size_t piv = col;
        double best = std::abs(M[col * n + col]);
        for (std::size_t r = col + 1; r < n; ++r) {
            if (std::abs(M[r * n + col]) > best) {
                best = std::abs(M[r * n + col]);
                piv = r;
            }
        }
        if (best < 1e-15) return std::numeric_limits<double>::infinity();
        if (piv != col) {
            for (std::size_t j = col; j < n; ++j) std::swap(M[col * n + j], M[piv * n + j]);
            std::swap(rhs[col], rhs[piv]);
        }
        const auto diag = M[col * n + col];
        for (std::size_t r = col + 1; r < n; ++r) {
            const auto factor = M[r * n + col] / diag;
            for (std::size_t j = col + 1; j < n; ++j) M[r * n + j] -= factor * M[col * n + j];
            rhs[r] -= factor * rhs[col];
        }
    }
    std::vector<std::complex<double>> sol(n, {0.0, 0.0});
    for (std::size_t ii = n; ii > 0; --ii) {
        const std::size_t i = ii - 1;
        auto sum = rhs[i];
        for (std::size_t j = i + 1; j < n; ++j) sum -= M[i * n + j] * sol[j];
        sol[i] = sum / M[i * n + i];
    }
    double norm2 = 0.0;
    for (const auto &z : sol) norm2 += std::norm(z);
    return std::sqrt(norm2);
}

double row_stability_radius(const Matrix &A, std::size_t row_idx, const std::vector<double> &w_grid) {
    double max_n = 0.0;
    for (double w : w_grid) max_n = std::max(max_n, resolvent_col_norm(A, w, row_idx));
    return (max_n > 0.0) ? (1.0 / max_n) : std::numeric_limits<double>::infinity();
}

/* Householder reduction to upper Hessenberg + shifted QR iteration for eigenvalues. */
std::vector<std::complex<double>> compute_eigenvalues(const Matrix &A, int max_iter) {
    const std::size_t n = A.rows;
    if (n == 0 || n != A.cols) return {};
    if (n == 1) return {std::complex<double>(A(0, 0), 0.0)};

    Matrix H = A;
    /* Reduce to upper Hessenberg via Householder reflections. */
    for (std::size_t k = 0; k + 2 < n; ++k) {
        double norm_x = 0.0;
        for (std::size_t i = k + 1; i < n; ++i) norm_x += H(i, k) * H(i, k);
        norm_x = std::sqrt(norm_x);
        if (norm_x < 1e-15) continue;
        std::vector<double> v(n - k - 1, 0.0);
        for (std::size_t i = k + 1; i < n; ++i) v[i - k - 1] = H(i, k);
        v[0] += (v[0] >= 0.0 ? norm_x : -norm_x);
        double vnorm2 = 0.0;
        for (double x : v) vnorm2 += x * x;
        if (vnorm2 < 1e-30) continue;
        const double beta = 2.0 / vnorm2;
        for (std::size_t j = k; j < n; ++j) {
            double dot = 0.0;
            for (std::size_t i = 0; i < v.size(); ++i) dot += v[i] * H(k + 1 + i, j);
            for (std::size_t i = 0; i < v.size(); ++i) H(k + 1 + i, j) -= beta * v[i] * dot;
        }
        for (std::size_t i = 0; i < n; ++i) {
            double dot = 0.0;
            for (std::size_t j = 0; j < v.size(); ++j) dot += H(i, k + 1 + j) * v[j];
            for (std::size_t j = 0; j < v.size(); ++j) H(i, k + 1 + j) -= beta * dot * v[j];
        }
    }

    /* Complex Givens QR on Hessenberg matrix (handles complex conjugate pairs cleanly). */
    std::vector<std::complex<double>> Hc(n * n, {0.0, 0.0});
    for (std::size_t i = 0; i < n; ++i)
        for (std::size_t j = 0; j < n; ++j)
            Hc[i * n + j] = {H(i, j), 0.0};

    std::vector<std::complex<double>> evals;
    std::size_t m = n;
    int iter = 0;
    while (m > 0 && iter < max_iter * static_cast<int>(n)) {
        if (m == 1) {
            evals.push_back(Hc[0]);
            m = 0;
            break;
        }
        if (std::abs(Hc[(m - 1) * n + (m - 2)]) < 1e-11 * (std::abs(Hc[(m - 2) * n + (m - 2)]) + std::abs(Hc[(m - 1) * n + (m - 1)]) + 1e-12)) {
            evals.push_back(Hc[(m - 1) * n + (m - 1)]);
            --m;
            continue;
        }
        /* Wilkinson shift on bottom 2x2 */
        auto a = Hc[(m - 2) * n + (m - 2)];
        auto b = Hc[(m - 2) * n + (m - 1)];
        auto c = Hc[(m - 1) * n + (m - 2)];
        auto d = Hc[(m - 1) * n + (m - 1)];
        auto tr = a + d;
        auto det = a * d - b * c;
        auto disc = std::sqrt(tr * tr - 4.0 * det);
        auto r1 = 0.5 * (tr + disc);
        auto r2 = 0.5 * (tr - disc);
        auto mu = (std::abs(r1 - d) < std::abs(r2 - d)) ? r1 : r2;
        if (iter % 25 == 24) mu += std::complex<double>(0.13, 0.37);

        for (std::size_t i = 0; i < m; ++i) Hc[i * n + i] -= mu;
        std::vector<std::complex<double>> cs(m - 1), sn(m - 1);
        for (std::size_t k = 0; k + 1 < m; ++k) {
            auto x = Hc[k * n + k];
            auto y = Hc[(k + 1) * n + k];
            double denom = std::sqrt(std::norm(x) + std::norm(y));
            if (denom < 1e-30) {
                cs[k] = 1.0; sn[k] = 0.0;
                continue;
            }
            cs[k] = std::conj(x) / denom;
            sn[k] = std::conj(y) / denom;
            for (std::size_t j = k; j < m; ++j) {
                auto t1 = cs[k] * Hc[k * n + j] + sn[k] * Hc[(k + 1) * n + j];
                auto t2 = -std::conj(sn[k]) * Hc[k * n + j] + std::conj(cs[k]) * Hc[(k + 1) * n + j];
                Hc[k * n + j] = t1;
                Hc[(k + 1) * n + j] = t2;
            }
        }
        for (std::size_t k = 0; k + 1 < m; ++k) {
            for (std::size_t i = 0; i < m; ++i) {
                auto t1 = std::conj(cs[k]) * Hc[i * n + k] + std::conj(sn[k]) * Hc[i * n + k + 1];
                auto t2 = -sn[k] * Hc[i * n + k] + cs[k] * Hc[i * n + k + 1];
                Hc[i * n + k] = t1;
                Hc[i * n + k + 1] = t2;
            }
        }
        for (std::size_t i = 0; i < m; ++i) Hc[i * n + i] += mu;
        ++iter;
    }
    if (m > 0) {
        throw std::runtime_error("compute_eigenvalues did not converge within max_iter.");
    }
    return evals;
}

double spectral_abscissa(const Matrix &A) {
    auto ev = compute_eigenvalues(A);
    double mx = -std::numeric_limits<double>::infinity();
    for (const auto &z : ev) mx = std::max(mx, z.real());
    return mx;
}

Matrix integrator_chain_A(std::size_t r) {
    Matrix A(r, r, 0.0);
    for (std::size_t i = 0; i + 1 < r; ++i) A(i, i + 1) = 1.0;
    return A;
}

Matrix integrator_chain_B(std::size_t r) {
    Matrix B(r, 1, 0.0);
    B(r - 1, 0) = 1.0;
    return B;
}

SwarmMetrics simulate_multi_agent_swarm(
    const std::vector<SwarmAgentConfig> &agents,
    const Matrix &laplacian,
    double coupling_gain,
    double dt,
    std::size_t steps,
    double min_safe_dist,
    double cbf_repulsion_gain,
    double packet_loss_prob,
    unsigned int seed) {
    const std::size_t M = agents.size();
    const std::size_t n = agents[0].A.rows;
    const std::size_t m_in = agents[0].B.cols;
    std::mt19937 rng(seed);
    std::uniform_real_distribution<double> uni(0.0, 1.0);

    std::vector<std::vector<double>> X(M);
    for (std::size_t i = 0; i < M; ++i) X[i] = agents[i].x0;

    SwarmMetrics metrics;
    metrics.min_inter_agent_separation = std::numeric_limits<double>::infinity();
    metrics.trajectory_flat.reserve(steps);

    for (std::size_t step = 0; step < steps; ++step) {
        std::vector<double> flat(M * n);
        for (std::size_t i = 0; i < M; ++i)
            for (std::size_t d = 0; d < n; ++d)
                flat[i * n + d] = X[i][d];
        metrics.trajectory_flat.push_back(std::move(flat));

        for (std::size_t i = 0; i < M; ++i) {
            for (std::size_t j = i + 1; j < M; ++j) {
                double dx = X[i][0] - X[j][0];
                double dy = (n >= 3) ? (X[i][2] - X[j][2]) : 0.0;
                double dist = std::sqrt(dx * dx + dy * dy);
                metrics.min_inter_agent_separation = std::min(metrics.min_inter_agent_separation, dist);
                if (dist < min_safe_dist) metrics.safety_violations++;
            }
        }

        /* Compute control u_i for each agent with stochastic packet loss on links. */
        std::vector<std::vector<double>> U(M, std::vector<double>(m_in, 0.0));
        for (std::size_t i = 0; i < M; ++i) {
            for (std::size_t c = 0; c < m_in; ++c) {
                double u_val = 0.0;
                for (std::size_t d = 0; d < n; ++d) {
                    double err_i = X[i][d] - agents[i].formation_offset[d];
                    u_val -= agents[i].K_local(c, d) * err_i;
                }
                for (std::size_t j = 0; j < M; ++j) {
                    if (i == j || laplacian(i, j) >= 0.0) continue;
                    if (uni(rng) < packet_loss_prob) continue;
                    double w_ij = -laplacian(i, j);
                    for (std::size_t d = 0; d < n; ++d) {
                        double rel = (X[i][d] - agents[i].formation_offset[d]) -
                                     (X[j][d] - agents[j].formation_offset[d]);
                        u_val -= coupling_gain * w_ij * agents[i].K_local(c, d) * rel;
                    }
                }
                U[i][c] = u_val;
            }
            /* Optional decentralised separation repulsion on position channels. */
            if (cbf_repulsion_gain > 0.0 && m_in >= 1) {
                for (std::size_t j = 0; j < M; ++j) {
                    if (i == j) continue;
                    double dx = X[i][0] - X[j][0];
                    double dy = (n >= 3) ? (X[i][2] - X[j][2]) : 0.0;
                    double dist = std::sqrt(dx * dx + dy * dy);
                    if (dist < 1.5 * min_safe_dist && dist > 1e-6) {
                        double rep = cbf_repulsion_gain * (1.5 * min_safe_dist - dist) / dist;
                        U[i][0] += rep * dx;
                        if (m_in >= 2) U[i][1] += rep * dy;
                    }
                }
            }
        }

        /* RK4 integration for each agent under fixed zero-order-hold U[i]. */
        for (std::size_t i = 0; i < M; ++i) {
            std::vector<double> Bu(n, 0.0);
            for (std::size_t r_idx = 0; r_idx < n; ++r_idx)
                for (std::size_t c = 0; c < m_in; ++c)
                    Bu[r_idx] += agents[i].B(r_idx, c) * U[i][c];

            auto deriv = [&](const std::vector<double> &xv) {
                std::vector<double> dx(n, 0.0);
                for (std::size_t r_idx = 0; r_idx < n; ++r_idx) {
                    double acc = Bu[r_idx];
                    for (std::size_t c = 0; c < n; ++c) acc += agents[i].A(r_idx, c) * xv[c];
                    dx[r_idx] = acc;
                }
                return dx;
            };
            auto k1 = deriv(X[i]);
            std::vector<double> tmp(n);
            for (std::size_t d = 0; d < n; ++d) tmp[d] = X[i][d] + 0.5 * dt * k1[d];
            auto k2 = deriv(tmp);
            for (std::size_t d = 0; d < n; ++d) tmp[d] = X[i][d] + 0.5 * dt * k2[d];
            auto k3 = deriv(tmp);
            for (std::size_t d = 0; d < n; ++d) tmp[d] = X[i][d] + dt * k3[d];
            auto k4 = deriv(tmp);
            for (std::size_t d = 0; d < n; ++d)
                X[i][d] += (dt / 6.0) * (k1[d] + 2.0 * k2[d] + 2.0 * k3[d] + k4[d]);
        }
    }

    double sq_err = 0.0;
    for (std::size_t i = 0; i < M; ++i) {
        for (std::size_t d = 0; d < n; ++d) {
            double e = X[i][d] - agents[i].formation_offset[d];
            sq_err += e * e;
        }
    }
    metrics.final_formation_rmse = std::sqrt(sq_err / static_cast<double>(M * n));
    return metrics;
}

}  // namespace aeronet
