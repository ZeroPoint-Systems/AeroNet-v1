#ifndef AERONET_KERNELS_H
#define AERONET_KERNELS_H

#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

int an_mat_mul(const double *A, const double *B, double *C, size_t m, size_t k, size_t n);
int an_solve_linear(size_t n, double *A, double *b, double *x);
int an_fim_accumulate(const double *X, size_t n_samples, size_t n_features, double *F_out);
int an_ridge_solve(const double *X, const double *y, size_t n_samples, size_t n_features,
                   double lambda_reg, double *w_out);
int an_rk4_linear_step(const double *A, const double *b_u, size_t n, double dt,
                       const double *x_in, double *x_out);

#ifdef __cplusplus
}
#endif

#endif
