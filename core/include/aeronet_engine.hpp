#ifndef AERONET_ENGINE_HPP
#define AERONET_ENGINE_HPP

#include <complex>
#include <cstddef>
#include <vector>

namespace aeronet {

struct Matrix {
    std::size_t rows{0};
    std::size_t cols{0};
    std::vector<double> data;

    Matrix() = default;
    Matrix(std::size_t r, std::size_t c, double val = 0.0)
        : rows(r), cols(c), data(r * c, val) {}

    double &operator()(std::size_t i, std::size_t j) { return data[i * cols + j]; }
    double operator()(std::size_t i, std::size_t j) const { return data[i * cols + j]; }

    static Matrix identity(std::size_t n);
    Matrix transpose() const;
    double trace() const;
    double frobenius_norm() const;
};

Matrix mat_mul(const Matrix &A, const Matrix &B);
Matrix mat_add(const Matrix &A, const Matrix &B, double alpha = 1.0, double beta = 1.0);
Matrix mat_inv(const Matrix &A);
Matrix kronecker(const Matrix &A, const Matrix &B);
Matrix similarity_transform(const Matrix &A, const Matrix &T);

/* Computes ||(i*omega*I - A)^{-1} e_k||_2 via complex linear solve. */
double resolvent_col_norm(const Matrix &A, double omega, std::size_t col_idx);

/* Estimates row-wise complex stability radius r_C^{(k)}(A) over frequency grid. */
double row_stability_radius(const Matrix &A, std::size_t row_idx,
                            const std::vector<double> &w_grid);

/* Computes eigenvalues of a real matrix via upper-Hessenberg QR iteration. */
std::vector<std::complex<double>> compute_eigenvalues(const Matrix &A, int max_iter = 400);
double spectral_abscissa(const Matrix &A);

/* Canonical relative-degree-r integrator chain (A_0, B_0). */
Matrix integrator_chain_A(std::size_t r);
Matrix integrator_chain_B(std::size_t r);

/* Multi-agent swarm simulation (2D double-integrator or general state agents). */
struct SwarmAgentConfig {
    Matrix A;
    Matrix B;
    Matrix K_local;
    std::vector<double> x0;
    std::vector<double> formation_offset;
};

struct SwarmMetrics {
    double final_formation_rmse{0.0};
    double min_inter_agent_separation{0.0};
    int safety_violations{0};
    std::vector<std::vector<double>> trajectory_flat; /* step -> M*n */
};

SwarmMetrics simulate_multi_agent_swarm(
    const std::vector<SwarmAgentConfig> &agents,
    const Matrix &laplacian,
    double coupling_gain,
    double dt,
    std::size_t steps,
    double min_safe_dist,
    double cbf_repulsion_gain,
    double packet_loss_prob,
    unsigned int seed);

}  // namespace aeronet

#endif
