#include "aeronet_kernels.h"
#include <math.h>
#include <stdlib.h>
#include <string.h>

int an_mat_mul(const double *A, const double *B, double *C, size_t m, size_t k, size_t n) {
    if (!A || !B || !C || m == 0 || k == 0 || n == 0) {
        return -1;
    }
    for (size_t i = 0; i < m; ++i) {
        for (size_t j = 0; j < n; ++j) {
            double acc = 0.0;
            for (size_t p = 0; p < k; ++p) {
                acc += A[i * k + p] * B[p * n + j];
            }
            C[i * n + j] = acc;
        }
    }
    return 0;
}

/* Gaussian elimination with partial pivoting; modifies A and b in place. */
int an_solve_linear(size_t n, double *A, double *b, double *x) {
    if (!A || !b || !x || n == 0) {
        return -1;
    }
    for (size_t col = 0; col < n; ++col) {
        size_t pivot = col;
        double max_val = fabs(A[col * n + col]);
        for (size_t row = col + 1; row < n; ++row) {
            double v = fabs(A[row * n + col]);
            if (v > max_val) {
                max_val = v;
                pivot = row;
            }
        }
        if (max_val < 1e-14) {
            return -2;
        }
        if (pivot != col) {
            for (size_t j = col; j < n; ++j) {
                double tmp = A[col * n + j];
                A[col * n + j] = A[pivot * n + j];
                A[pivot * n + j] = tmp;
            }
            double tmp_b = b[col];
            b[col] = b[pivot];
            b[pivot] = tmp_b;
        }
        double diag = A[col * n + col];
        for (size_t row = col + 1; row < n; ++row) {
            double factor = A[row * n + col] / diag;
            A[row * n + col] = 0.0;
            for (size_t j = col + 1; j < n; ++j) {
                A[row * n + j] -= factor * A[col * n + j];
            }
            b[row] -= factor * b[col];
        }
    }
    for (size_t ii = n; ii > 0; --ii) {
        size_t i = ii - 1;
        double sum = b[i];
        for (size_t j = i + 1; j < n; ++j) {
            sum -= A[i * n + j] * x[j];
        }
        x[i] = sum / A[i * n + i];
    }
    return 0;
}

int an_fim_accumulate(const double *X, size_t n_samples, size_t n_features, double *F_out) {
    if (!X || !F_out || n_samples == 0 || n_features == 0) {
        return -1;
    }
    memset(F_out, 0, n_features * n_features * sizeof(double));
    for (size_t s = 0; s < n_samples; ++s) {
        const double *row = X + s * n_features;
        for (size_t i = 0; i < n_features; ++i) {
            for (size_t j = 0; j < n_features; ++j) {
                F_out[i * n_features + j] += row[i] * row[j];
            }
        }
    }
    return 0;
}

int an_ridge_solve(const double *X, const double *y, size_t n_samples, size_t n_features,
                   double lambda_reg, double *w_out) {
    if (!X || !y || !w_out || n_samples == 0 || n_features == 0 || lambda_reg < 0.0) {
        return -1;
    }
    double *gram = (double *)malloc(n_features * n_features * sizeof(double));
    double *rhs = (double *)calloc(n_features, sizeof(double));
    if (!gram || !rhs) {
        free(gram);
        free(rhs);
        return -3;
    }
    an_fim_accumulate(X, n_samples, n_features, gram);
    for (size_t i = 0; i < n_features; ++i) {
        gram[i * n_features + i] += lambda_reg;
    }
    for (size_t s = 0; s < n_samples; ++s) {
        const double *row = X + s * n_features;
        for (size_t i = 0; i < n_features; ++i) {
            rhs[i] += row[i] * y[s];
        }
    }
    int status = an_solve_linear(n_features, gram, rhs, w_out);
    free(gram);
    free(rhs);
    return status;
}

int an_rk4_linear_step(const double *A, const double *b_u, size_t n, double dt,
                       const double *x_in, double *x_out) {
    if (!A || !b_u || !x_in || !x_out || n == 0 || dt <= 0.0) {
        return -1;
    }
    double *k1 = (double *)malloc(4 * n * sizeof(double));
    double *tmp = (double *)malloc(n * sizeof(double));
    if (!k1 || !tmp) {
        free(k1);
        free(tmp);
        return -3;
    }
    double *k2 = k1 + n;
    double *k3 = k1 + 2 * n;
    double *k4 = k1 + 3 * n;

    for (size_t i = 0; i < n; ++i) {
        if (!isfinite(x_in[i]) || !isfinite(b_u[i])) {
            free(k1);
            free(tmp);
            return -4;
        }
        double acc = b_u[i];
        for (size_t j = 0; j < n; ++j) acc += A[i * n + j] * x_in[j];
        k1[i] = acc;
        tmp[i] = x_in[i] + 0.5 * dt * k1[i];
    }
    for (size_t i = 0; i < n; ++i) {
        if (!isfinite(x_in[i]) || !isfinite(b_u[i])) {
            free(k1);
            free(tmp);
            return -4;
        }
        double acc = b_u[i];
        for (size_t j = 0; j < n; ++j) acc += A[i * n + j] * tmp[j];
        k2[i] = acc;
    }
    for (size_t i = 0; i < n; ++i) tmp[i] = x_in[i] + 0.5 * dt * k2[i];
    for (size_t i = 0; i < n; ++i) {
        if (!isfinite(x_in[i]) || !isfinite(b_u[i])) {
            free(k1);
            free(tmp);
            return -4;
        }
        double acc = b_u[i];
        for (size_t j = 0; j < n; ++j) acc += A[i * n + j] * tmp[j];
        k3[i] = acc;
    }
    for (size_t i = 0; i < n; ++i) tmp[i] = x_in[i] + dt * k3[i];
    for (size_t i = 0; i < n; ++i) {
        if (!isfinite(x_in[i]) || !isfinite(b_u[i])) {
            free(k1);
            free(tmp);
            return -4;
        }
        double acc = b_u[i];
        for (size_t j = 0; j < n; ++j) acc += A[i * n + j] * tmp[j];
        k4[i] = acc;
        x_out[i] = x_in[i] + (dt / 6.0) * (k1[i] + 2.0 * k2[i] + 2.0 * k3[i] + k4[i]);
    }
    free(k1);
    free(tmp);
    return 0;
}
