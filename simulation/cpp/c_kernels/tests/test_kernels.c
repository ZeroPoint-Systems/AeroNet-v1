#include "aeronet_kernels.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>

int main(void) {
    /* Test 1: Matrix multiplication */
    double A[4] = {1.0, 2.0, 3.0, 4.0};
    double B[4] = {5.0, 6.0, 7.0, 8.0};
    double C[4] = {0};
    assert(an_mat_mul(A, B, C, 2, 2, 2) == 0);
    assert(fabs(C[0] - 19.0) < 1e-12 && fabs(C[3] - 50.0) < 1e-12);

    /* Test 2: Ridge regression exact recovery */
    double X[8] = {1.0, 0.0, 0.0, 1.0, 1.0, 1.0, 2.0, 1.0};
    double y[4] = {2.0, -3.0, -1.0, 1.0}; /* true weights: [2.0, -3.0] */
    double w[2] = {0};
    assert(an_ridge_solve(X, y, 4, 2, 1e-10, w) == 0);
    assert(fabs(w[0] - 2.0) < 1e-8 && fabs(w[1] + 3.0) < 1e-8);

    /* Test 3: RK4 harmonic oscillator x_dot = v, v_dot = -x over 2*pi */
    double A_osc[4] = {0.0, 1.0, -1.0, 0.0};
    double bu[2] = {0.0, 0.0};
    double x[2] = {1.0, 0.0}, x_next[2] = {0};
    double dt = (2.0 * 3.14159265358979323846) / 1000.0;
    for (int i = 0; i < 1000; ++i) {
        assert(an_rk4_linear_step(A_osc, bu, 2, dt, x, x_next) == 0);
        x[0] = x_next[0];
        x[1] = x_next[1];
    }
    assert(fabs(x[0] - 1.0) < 1e-7 && fabs(x[1]) < 1e-7);

    printf("c_kernels unit tests PASSED (3/3).\n");
    return 0;
}
