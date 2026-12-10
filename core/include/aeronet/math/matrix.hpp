#ifndef AERONET_MATH_MATRIX_HPP
#define AERONET_MATH_MATRIX_HPP

#include <cmath>
#include <complex>
#include <cstddef>
#include <stdexcept>
#include <vector>

namespace aeronet::math {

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
    double max_abs() const;
};

Matrix mat_mul(const Matrix &A, const Matrix &B);
Matrix mat_add(const Matrix &A, const Matrix &B, double alpha = 1.0, double beta = 1.0);
Matrix mat_inv(const Matrix &A);
Matrix mat_exp_pade(const Matrix &A);
Matrix kronecker(const Matrix &A, const Matrix &B);
Matrix similarity_transform(const Matrix &A, const Matrix &T);
std::vector<std::complex<double>> compute_eigenvalues(const Matrix &A, int max_iter = 500);
double spectral_abscissa(const Matrix &A);

}  // namespace aeronet::math

#endif
