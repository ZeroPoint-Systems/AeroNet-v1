#include "aeronet/math/matrix.hpp"
#include <algorithm>
#include <limits>

namespace aeronet::math {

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

double Matrix::max_abs() const {
    double m = 0.0;
    for (double v : data) m = std::max(m, std::abs(v));
    return m;
}

Matrix mat_mul(const Matrix &A, const Matrix &B) {
    if (A.cols != B.rows) throw std::invalid_argument("mat_mul dimension mismatch");
    Matrix C(A.rows, B.cols, 0.0);
    for (std::size_t i = 0; i < A.rows; ++i) {
        for (std::size_t k = 0; k < A.cols; ++k) {
            const double aik = A(i, k);
            for (std::size_t j = 0; j < B.cols; ++j) C(i, j) += aik * B(k, j);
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
            if (std::abs(M(r, col)) > best) { best = std::abs(M(r, col)); piv = r; }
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

/* Scaling-and-squaring [6/6] Pade approximation for matrix exponential. */
Matrix mat_exp_pade(const Matrix &A) {
    if (A.rows != A.cols) throw std::invalid_argument("mat_exp_pade requires square matrix");
    const std::size_t n = A.rows;
    double norm_inf = 0.0;
    for (std::size_t i = 0; i < n; ++i) {
        double rs = 0.0;
        for (std::size_t j = 0; j < n; ++j) rs += std::abs(A(i, j));
        norm_inf = std::max(norm_inf, rs);
    }
    int s = 0;
    if (norm_inf > 0.5) {
        s = static_cast<int>(std::ceil(std::log2(norm_inf / 0.5)));
    }
    const double scale = std::pow(2.0, -s);
    Matrix As = mat_add(A, A, scale, 0.0);
    Matrix I = Matrix::identity(n);
    Matrix A2 = mat_mul(As, As);
    Matrix A4 = mat_mul(A2, A2);
    Matrix A6 = mat_mul(A4, A2);

    /* [6/6] Pade coefficients: c_k = (12 - k)! 6! / (12! k! (6-k)!) */
    constexpr double c[7] = {
        1.0, 0.5, 15.0 / 132.0, 1.0 / 66.0, 1.0 / 792.0, 1.0 / 15840.0, 1.0 / 665280.0
    };
    Matrix U_even = mat_add(I, A2, c[0], c[2]);
    U_even = mat_add(U_even, A4, 1.0, c[4]);
    U_even = mat_add(U_even, A6, 1.0, c[6]);

    Matrix V_odd = mat_add(I, A2, c[1], c[3]);
    V_odd = mat_add(V_odd, A4, 1.0, c[5]);
    Matrix U_odd = mat_mul(As, V_odd);

    Matrix N_mat = mat_add(U_even, U_odd, 1.0, 1.0);
    Matrix D_mat = mat_add(U_even, U_odd, 1.0, -1.0);
    Matrix R = mat_mul(mat_inv(D_mat), N_mat);
    for (int k = 0; k < s; ++k) R = mat_mul(R, R);
    return R;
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

std::vector<std::complex<double>> compute_eigenvalues(const Matrix &A, int max_iter) {
    const std::size_t n = A.rows;
    if (n == 0 || n != A.cols) throw std::invalid_argument("compute_eigenvalues requires square matrix");
    if (n == 1) return {std::complex<double>(A(0, 0), 0.0)};

    Matrix H = A;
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
            if (denom < 1e-30) { cs[k] = 1.0; sn[k] = 0.0; continue; }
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
    if (m > 0) throw std::runtime_error("compute_eigenvalues did not converge within max_iter.");
    return evals;
}

double spectral_abscissa(const Matrix &A) {
    auto ev = compute_eigenvalues(A);
    double mx = -std::numeric_limits<double>::infinity();
    for (const auto &z : ev) mx = std::max(mx, z.real());
    return mx;
}

}  // namespace aeronet::math
