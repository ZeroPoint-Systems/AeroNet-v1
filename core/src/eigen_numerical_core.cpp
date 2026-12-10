#include "aeronet/eigen/numerical_core.hpp"

#include <Eigen/Eigenvalues>
#include <algorithm>
#include <cmath>
#include <complex>
#include <limits>
#include <stdexcept>

namespace aeronet::eigen_core {

double spectral_abscissa(const Eigen::MatrixXd& A) {
    if (A.rows() != A.cols() || A.rows() == 0) {
        throw std::invalid_argument("spectral_abscissa requires a non-empty square matrix");
    }
    Eigen::EigenSolver<Eigen::MatrixXd> es(A, false);
    if (es.info() != Eigen::Success) {
        throw std::runtime_error("EigenSolver failed in spectral_abscissa");
    }
    double max_re = -std::numeric_limits<double>::infinity();
    for (Eigen::Index i = 0; i < A.rows(); ++i) {
        max_re = std::max(max_re, es.eigenvalues()[i].real());
    }
    return max_re;
}

namespace {

// Solve upper quasi-triangular continuous Sylvester equation:
//   U1^T X + X U1 = -C
// where U1 is real Schur form (1x1 or 2x2 diagonal blocks).
Eigen::MatrixXd solve_schur_lyapunov_upper(const Eigen::MatrixXd& U, const Eigen::MatrixXd& C) {
    const Eigen::Index n = U.rows();
    Eigen::MatrixXd X = Eigen::MatrixXd::Zero(n, n);

    // Identify block structure along diagonal of real Schur matrix U
    std::vector<Eigen::Index> b_start;
    std::vector<Eigen::Index> b_size;
    for (Eigen::Index i = 0; i < n;) {
        if (i + 1 < n && std::abs(U(i + 1, i)) > 1e-13) {
            b_start.push_back(i);
            b_size.push_back(2);
            i += 2;
        } else {
            b_start.push_back(i);
            b_size.push_back(1);
            i += 1;
        }
    }

    const std::size_t nb = b_start.size();
    for (std::size_t bi = 0; bi < nb; ++bi) {
        const Eigen::Index i0 = b_start[bi];
        const Eigen::Index si = b_size[bi];
        for (std::size_t bj = bi; bj < nb; ++bj) {
            const Eigen::Index j0 = b_start[bj];
            const Eigen::Index sj = b_size[bj];

            Eigen::MatrixXd rhs = -C.block(i0, j0, si, sj);
            for (std::size_t bk = 0; bk < bi; ++bk) {
                const Eigen::Index k0 = b_start[bk];
                const Eigen::Index sk = b_size[bk];
                rhs -= U.block(k0, i0, sk, si).transpose() * X.block(k0, j0, sk, sj);
            }
            for (std::size_t bk = 0; bk < bj; ++bk) {
                const Eigen::Index k0 = b_start[bk];
                const Eigen::Index sk = b_size[bk];
                rhs -= X.block(i0, k0, si, sk) * U.block(k0, j0, sk, sj);
            }

            // Small (si*sj) x (si*sj) Kronecker system: (I_sj x U_ii^T + U_jj^T x I_si) vec(X_ij) = vec(rhs)
            const Eigen::Index dim = si * sj;
            Eigen::MatrixXd M = Eigen::MatrixXd::Zero(dim, dim);
            const Eigen::MatrixXd UiiT = U.block(i0, i0, si, si).transpose();
            const Eigen::MatrixXd UjjT = U.block(j0, j0, sj, sj).transpose();
            for (Eigen::Index col = 0; col < sj; ++col) {
                M.block(col * si, col * si, si, si) += UiiT;
                for (Eigen::Index row = 0; row < sj; ++row) {
                    M.block(col * si, row * si, si, si) +=
                        UjjT(col, row) * Eigen::MatrixXd::Identity(si, si);
                }
            }
            Eigen::VectorXd rhs_vec = Eigen::Map<const Eigen::VectorXd>(rhs.data(), dim);
            Eigen::VectorXd sol_vec = M.fullPivLu().solve(rhs_vec);
            Eigen::MatrixXd Xij = Eigen::Map<const Eigen::MatrixXd>(sol_vec.data(), si, sj);
            X.block(i0, j0, si, sj) = Xij;
            if (bi != bj) {
                X.block(j0, i0, sj, si) = Xij.transpose();
            }
        }
    }
    return 0.5 * (X + X.transpose());
}

}  // namespace

Eigen::MatrixXd lyapunov_bartels_stewart(const Eigen::MatrixXd& A, const Eigen::MatrixXd& Q) {
    const Eigen::Index n = A.rows();
    if (n == 0 || A.cols() != n || Q.rows() != n || Q.cols() != n) {
        throw std::invalid_argument("lyapunov_bartels_stewart requires matching square matrices");
    }
    Eigen::RealSchur<Eigen::MatrixXd> schur(A, true);
    if (schur.info() != Eigen::Success) {
        throw std::runtime_error("RealSchur failed in lyapunov_bartels_stewart");
    }
    const Eigen::MatrixXd& U = schur.matrixT();
    const Eigen::MatrixXd& Z = schur.matrixU();
    const Eigen::MatrixXd C = Z.transpose() * (0.5 * (Q + Q.transpose())) * Z;
    const Eigen::MatrixXd Y = solve_schur_lyapunov_upper(U, C);
    Eigen::MatrixXd P = Z * Y * Z.transpose();
    return 0.5 * (P + P.transpose());
}

CareResult care_schur(
    const Eigen::MatrixXd& A,
    const Eigen::MatrixXd& B,
    const Eigen::MatrixXd& Q,
    const Eigen::MatrixXd& R) {
    const Eigen::Index n = A.rows();
    const Eigen::Index m = B.cols();
    if (n == 0 || A.cols() != n || B.rows() != n || Q.rows() != n || Q.cols() != n ||
        R.rows() != m || R.cols() != m) {
        throw std::invalid_argument("care_schur dimension mismatch");
    }

    Eigen::LDLT<Eigen::MatrixXd> r_ldlt(0.5 * (R + R.transpose()));
    if (r_ldlt.info() != Eigen::Success || r_ldlt.vectorD().minCoeff() <= 0.0) {
        throw std::invalid_argument("care_schur requires R to be symmetric positive definite");
    }

    const Eigen::MatrixXd RinvBT = r_ldlt.solve(B.transpose());
    const Eigen::MatrixXd G = B * RinvBT;
    const Eigen::MatrixXd Qs = 0.5 * (Q + Q.transpose());

    // Build 2n x 2n Hamiltonian matrix H = [A, -G; -Qs, -A^T]
    Eigen::MatrixXd H(2 * n, 2 * n);
    H.topLeftCorner(n, n) = A;
    H.topRightCorner(n, n) = -G;
    H.bottomLeftCorner(n, n) = -Qs;
    H.bottomRightCorner(n, n) = -A.transpose();

    // Complex Schur / eigenvector extraction of stable invariant subspace (Re(lambda) < 0)
    Eigen::ComplexEigenSolver<Eigen::MatrixXd> ces(H, true);
    if (ces.info() != Eigen::Success) {
        throw std::runtime_error("ComplexEigenSolver failed on Hamiltonian in care_schur");
    }

    const auto& evals = ces.eigenvalues();
    const auto& evecs = ces.eigenvectors();
    std::vector<Eigen::Index> stable_idx;
    stable_idx.reserve(static_cast<std::size_t>(n));
    for (Eigen::Index i = 0; i < 2 * n; ++i) {
        if (evals[i].real() < -1e-12) {
            stable_idx.push_back(i);
        }
    }
    if (static_cast<Eigen::Index>(stable_idx.size()) != n) {
        throw std::runtime_error("Hamiltonian does not have n strictly stable eigenvalues");
    }

    Eigen::MatrixXcd U1(n, n), U2(n, n);
    for (Eigen::Index j = 0; j < n; ++j) {
        const Eigen::Index idx = stable_idx[static_cast<std::size_t>(j)];
        U1.col(j) = evecs.col(idx).head(n);
        U2.col(j) = evecs.col(idx).tail(n);
    }

    Eigen::MatrixXcd P_c = U2 * U1.fullPivLu().inverse();
    Eigen::MatrixXd P = 0.5 * (P_c.real() + P_c.real().transpose());

    // Kleinman-Newton refinement passes for machine-precision residual
    for (int iter = 0; iter < 6; ++iter) {
        Eigen::MatrixXd K = r_ldlt.solve(B.transpose() * P);
        Eigen::MatrixXd Acl = A - B * K;
        if (spectral_abscissa(Acl) >= 0.0) {
            break;
        }
        Eigen::MatrixXd Q_eff = Qs + K.transpose() * R * K;
        Eigen::MatrixXd P_next = lyapunov_bartels_stewart(Acl, Q_eff);
        double diff = (P_next - P).norm();
        P = P_next;
        if (diff < 1e-13 * (1.0 + P.norm())) {
            break;
        }
    }

    Eigen::MatrixXd K = r_ldlt.solve(B.transpose() * P);
    Eigen::MatrixXd res = A.transpose() * P + P * A - P * G * P + Qs;
    double res_norm = res.norm();
    return CareResult{P, K, res_norm, res_norm < 1e-8 * (1.0 + P.norm() + Qs.norm())};
}

DareResult dare_sda(
    const Eigen::MatrixXd& A,
    const Eigen::MatrixXd& B,
    const Eigen::MatrixXd& Q,
    const Eigen::MatrixXd& R,
    int max_iter,
    double tol) {
    const Eigen::Index n = A.rows();
    const Eigen::Index m = B.cols();
    if (n == 0 || A.cols() != n || B.rows() != n || Q.rows() != n || Q.cols() != n ||
        R.rows() != m || R.cols() != m) {
        throw std::invalid_argument("dare_sda dimension mismatch");
    }

    Eigen::MatrixXd Ak = A;
    Eigen::MatrixXd Gk = B * R.ldlt().solve(B.transpose());
    Eigen::MatrixXd Hk = 0.5 * (Q + Q.transpose());
    const Eigen::MatrixXd I = Eigen::MatrixXd::Identity(n, n);

    bool ok = false;
    for (int iter = 0; iter < max_iter; ++iter) {
        Eigen::MatrixXd IG = I + Gk * Hk;
        Eigen::PartialPivLU<Eigen::MatrixXd> lu_ig(IG);
        Eigen::MatrixXd Ak_T_sol = (I + Hk * Gk).partialPivLu().solve(Ak.transpose());
        Eigen::MatrixXd Gk_next = Gk + Ak * lu_ig.solve(Gk * Ak.transpose());
        Eigen::MatrixXd Hk_next = Hk + Ak.transpose() * (I + Hk * Gk).partialPivLu().solve(Hk * Ak);
        Eigen::MatrixXd Ak_next = Ak * lu_ig.solve(Ak);

        Hk_next = 0.5 * (Hk_next + Hk_next.transpose());
        Gk_next = 0.5 * (Gk_next + Gk_next.transpose());
        double diff = (Hk_next - Hk).norm();
        Ak = Ak_next;
        Gk = Gk_next;
        Hk = Hk_next;
        if (diff <= tol * (1.0 + Hk.norm())) {
            ok = true;
            break;
        }
    }

    Eigen::MatrixXd P = Hk;
    Eigen::MatrixXd K = (R + B.transpose() * P * B).ldlt().solve(B.transpose() * P * A);
    Eigen::MatrixXd res = A.transpose() * P * A - P - A.transpose() * P * B * K + 0.5 * (Q + Q.transpose());
    return DareResult{P, K, res.norm(), ok};
}

double hinf_norm_bisection(
    const Eigen::MatrixXd& A,
    const Eigen::MatrixXd& B,
    const Eigen::MatrixXd& C,
    const Eigen::MatrixXd& D,
    double tol) {
    const Eigen::Index n = A.rows();
    const Eigen::Index m = B.cols();
    const Eigen::Index p = C.rows();
    if (n == 0 || A.cols() != n || B.rows() != n || C.cols() != n || D.rows() != p || D.cols() != m) {
        throw std::invalid_argument("hinf_norm_bisection dimension mismatch");
    }
    if (spectral_abscissa(A) >= 0.0) {
        return std::numeric_limits<double>::infinity();
    }

    // Lower bound: max of sigma_max(D) and sampled frequency grid
    Eigen::JacobiSVD<Eigen::MatrixXd> svd_d(D);
    double gamma_low = svd_d.singularValues().size() > 0 ? svd_d.singularValues()(0) : 0.0;
    const std::complex<double> j_unit(0.0, 1.0);
    const Eigen::MatrixXcd I_n = Eigen::MatrixXcd::Identity(n, n);
    for (int k = 0; k < 40; ++k) {
        double w = (k == 0) ? 0.0 : 0.01 * std::pow(1.25, k);
        Eigen::MatrixXcd Gjw = D.cast<std::complex<double>>() +
                               C.cast<std::complex<double>>() *
                                   (j_unit * w * I_n - A.cast<std::complex<double>>()).partialPivLu().solve(
                                       B.cast<std::complex<double>>());
        Eigen::JacobiSVD<Eigen::MatrixXcd> svd_g(Gjw);
        if (svd_g.singularValues().size() > 0) {
            gamma_low = std::max(gamma_low, svd_g.singularValues()(0));
        }
    }
    gamma_low = std::max(gamma_low, 1e-12);

    auto has_imag_eigenvalue = [&](double gamma) -> bool {
        const Eigen::MatrixXd R_g = gamma * gamma * Eigen::MatrixXd::Identity(m, m) - D.transpose() * D;
        Eigen::FullPivLU<Eigen::MatrixXd> lu_rg(R_g);
        if (!lu_rg.isInvertible()) {
            return true;
        }
        const Eigen::MatrixXd Rinv = lu_rg.inverse();
        const Eigen::MatrixXd A_h = A + B * Rinv * D.transpose() * C;
        const Eigen::MatrixXd G_h = B * Rinv * B.transpose();
        const Eigen::MatrixXd Q_h = C.transpose() * (Eigen::MatrixXd::Identity(p, p) + D * Rinv * D.transpose()) * C;

        Eigen::MatrixXd H(2 * n, 2 * n);
        H.topLeftCorner(n, n) = A_h;
        H.topRightCorner(n, n) = G_h;
        H.bottomLeftCorner(n, n) = -Q_h;
        H.bottomRightCorner(n, n) = -A_h.transpose();

        Eigen::EigenSolver<Eigen::MatrixXd> es(H, false);
        const double imag_tol = 1e-8 * std::max(1.0, H.norm());
        for (Eigen::Index i = 0; i < 2 * n; ++i) {
            if (std::abs(es.eigenvalues()[i].real()) < imag_tol) {
                return true;
            }
        }
        return false;
    };

    double gamma_high = gamma_low * 2.0 + 1e-6;
    while (has_imag_eigenvalue(gamma_high)) {
        gamma_low = gamma_high;
        gamma_high *= 2.0;
        if (gamma_high > 1e14) {
            return std::numeric_limits<double>::infinity();
        }
    }

    while ((gamma_high - gamma_low) > tol * (1.0 + gamma_high)) {
        double mid = 0.5 * (gamma_low + gamma_high);
        if (has_imag_eigenvalue(mid)) {
            gamma_low = mid;
        } else {
            gamma_high = mid;
        }
    }
    return 0.5 * (gamma_low + gamma_high);
}

double structured_stability_radius(
    const Eigen::MatrixXd& A,
    const Eigen::MatrixXd& B_struct,
    const Eigen::MatrixXd& C_struct,
    double tol) {
    const Eigen::MatrixXd D = Eigen::MatrixXd::Zero(C_struct.rows(), B_struct.cols());
    const double hinf = hinf_norm_bisection(A, B_struct, C_struct, D, tol);
    if (!std::isfinite(hinf) || hinf <= 0.0) {
        return 0.0;
    }
    return 1.0 / hinf;
}

NuGapResult vinnicombe_nu_gap(
    const Eigen::MatrixXd& A1,
    const Eigen::MatrixXd& B1,
    const Eigen::MatrixXd& C1,
    const Eigen::MatrixXd& A2,
    const Eigen::MatrixXd& B2,
    const Eigen::MatrixXd& C2,
    int n_freq) {
    const Eigen::Index n1 = A1.rows(), n2 = A2.rows();
    const Eigen::Index m = B1.cols(), p = C1.rows();
    if (B2.cols() != m || C2.rows() != p) {
        throw std::invalid_argument("vinnicombe_nu_gap requires matching input/output dimensions");
    }

    const std::complex<double> j_unit(0.0, 1.0);
    const Eigen::MatrixXcd I1 = Eigen::MatrixXcd::Identity(n1, n1);
    const Eigen::MatrixXcd I2 = Eigen::MatrixXcd::Identity(n2, n2);
    const Eigen::MatrixXcd Im = Eigen::MatrixXcd::Identity(m, m);
    const Eigen::MatrixXcd Ip = Eigen::MatrixXcd::Identity(p, p);

    double max_psi = 0.0;
    double b_opt_1 = 1.0;
    double b_opt_2 = 1.0;
    double prev_arg = 0.0;
    double total_phase = 0.0;
    bool det_zero = false;

    for (int k = -n_freq; k <= n_freq; ++k) {
        // Log-spaced symmetric frequency grid covering [-1e4, 1e4]
        double w = 0.0;
        if (k != 0) {
            double s = static_cast<double>(std::abs(k)) / static_cast<double>(n_freq);
            w = (k > 0 ? 1.0 : -1.0) * std::pow(10.0, -3.0 + 7.0 * s);
        }

        Eigen::MatrixXcd P1 = C1.cast<std::complex<double>>() *
                              (j_unit * w * I1 - A1.cast<std::complex<double>>()).partialPivLu().solve(
                                  B1.cast<std::complex<double>>());
        Eigen::MatrixXcd P2 = C2.cast<std::complex<double>>() *
                              (j_unit * w * I2 - A2.cast<std::complex<double>>()).partialPivLu().solve(
                                  B2.cast<std::complex<double>>());

        // Chordal gap matrix: (I + P2 P2*)^{-1/2} (P2 - P1) (I + P1* P1)^{-1/2}
        Eigen::SelfAdjointEigenSolver<Eigen::MatrixXcd> eig1(Im + P1.adjoint() * P1);
        Eigen::SelfAdjointEigenSolver<Eigen::MatrixXcd> eig2(Ip + P2 * P2.adjoint());
        Eigen::MatrixXcd inv_sqrt_1 = eig1.operatorInverseSqrt();
        Eigen::MatrixXcd inv_sqrt_2 = eig2.operatorInverseSqrt();

        Eigen::MatrixXcd chord = inv_sqrt_2 * (P2 - P1) * inv_sqrt_1;
        Eigen::JacobiSVD<Eigen::MatrixXcd> svd_c(chord);
        if (svd_c.singularValues().size() > 0) {
            max_psi = std::max(max_psi, svd_c.singularValues()(0));
        }

        // det(I + P2* P1) winding check
        std::complex<double> d = (Im + P2.adjoint() * P1).determinant();
        if (std::abs(d) < 1e-12) {
            det_zero = true;
        } else {
            double cur_arg = std::arg(d);
            if (k > -n_freq) {
                double d_arg = cur_arg - prev_arg;
                while (d_arg > M_PI) d_arg -= 2.0 * M_PI;
                while (d_arg < -M_PI) d_arg += 2.0 * M_PI;
                total_phase += d_arg;
            }
            prev_arg = cur_arg;
        }
    }

    // Approximate b_opt = 1 / sqrt(1 + ||P||_inf^2) is bounded via normalized coprime metric;
    // here report chordal upper bound and winding condition.
    int wno_diff = static_cast<int>(std::llround(total_phase / (2.0 * M_PI)));
    bool winding_ok = (!det_zero) && (wno_diff == 0);
    return NuGapResult{winding_ok ? std::min(1.0, max_psi) : 1.0, winding_ok, b_opt_1, b_opt_2};
}

double girsanov_kl_rate(
    const Eigen::MatrixXd& Sigma_w,
    const Eigen::MatrixXd& Delta_A,
    const Eigen::MatrixXd& Sigma_x) {
    const Eigen::Index n = Sigma_w.rows();
    if (n == 0 || Sigma_w.cols() != n || Delta_A.rows() != n || Delta_A.cols() != n ||
        Sigma_x.rows() != n || Sigma_x.cols() != n) {
        throw std::invalid_argument("girsanov_kl_rate dimension mismatch");
    }
    Eigen::LDLT<Eigen::MatrixXd> ldlt(0.5 * (Sigma_w + Sigma_w.transpose()));
    if (ldlt.info() != Eigen::Success || ldlt.vectorD().minCoeff() <= 0.0) {
        throw std::invalid_argument("girsanov_kl_rate requires SPD Sigma_w");
    }
    const Eigen::MatrixXd M = Delta_A * Sigma_x * Delta_A.transpose();
    return 0.5 * ldlt.solve(M).trace();
}

}  // namespace aeronet::eigen_core
