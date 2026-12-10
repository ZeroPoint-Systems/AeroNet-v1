#include "aeronet/math/matrix.hpp"
#include "aeronet/systems/linear_system.hpp"
#include "aeronet/control/controllers.hpp"
#include "aeronet/robustness/stability_radius.hpp"
#include "aeronet/information/fisher_info.hpp"
#include <cassert>
#include <chrono>
#include <cmath>
#include <iostream>

using namespace aeronet;

int main() {
    /* 1. Matrix exponential & ZOH discretisation test */
    auto sys = systems::integrator_chain(4);
    auto [Ad, Bd] = sys.discretise_zoh(0.1);
    /* Exact ZOH of integrator chain: Ad(0,1)=dt, Ad(0,2)=dt^2/2, Ad(0,3)=dt^3/6, Bd(3)=dt */
    assert(std::abs(Ad(0, 1) - 0.1) < 1e-12);
    assert(std::abs(Ad(0, 2) - 0.005) < 1e-12);
    assert(std::abs(Ad(0, 3) - (0.001 / 6.0)) < 1e-12);
    assert(std::abs(Bd(3, 0) - 0.1) < 1e-12);

    /* 2. Kleinman-Newton LQR solver vs Butterworth poles */
    math::Matrix Q(4, 4, 0.0); Q(0, 0) = 16.0; /* wc = sqrt(2) -> Q00 = wc^8 = 16 */
    math::Matrix R(1, 1, 1.0);
    math::Matrix K_init(1, 4, 0.0);
    K_init(0, 0) = 52.5; K_init(0, 1) = 79.75; K_init(0, 2) = 44.75; K_init(0, 3) = 11.0;
    math::Matrix K_lqr = control::lqr_gain(sys.A, sys.B, Q, R, K_init);
    double absc_lqr = math::spectral_abscissa(math::mat_add(sys.A, math::mat_mul(sys.B, K_lqr), 1.0, -1.0));
    /* Butterworth radius sqrt(2), slowest real part = -sqrt(2)*cos(3*pi/8) = -0.541196 */
    assert(std::abs(absc_lqr + 0.541196) < 1e-4);

    /* 3. Aeroelastic 2-mode system & similarity invariance */
    auto ae = systems::aeroelastic_two_mode(8.0, 0.02, 2.0, 0.3);
    math::Matrix T(4, 4, 0.0);
    T(0, 0) = 2.0; T(0, 1) = 0.5; T(1, 1) = 1.2; T(2, 2) = 0.7; T(2, 3) = -0.2; T(3, 3) = 1.5;
    auto ae_t = ae.transform(T);
    assert(std::abs(math::spectral_abscissa(ae.A) - math::spectral_abscissa(ae_t.A)) < 1e-6);

    /* 4. Girsanov KL invariance benchmark */
    math::Matrix Sw = math::Matrix::identity(4);
    math::Matrix Sx = math::Matrix::identity(4);
    math::Matrix dA(4, 4, 0.0); dA(0, 3) = 0.1;
    double kl0 = information::girsanov_kl_rate(Sw, dA, Sx);
    double kl1 = information::girsanov_kl_rate(
        math::mat_mul(T, math::mat_mul(Sw, T.transpose())),
        math::similarity_transform(dA, T),
        math::mat_mul(T, math::mat_mul(Sx, T.transpose()))
    );
    assert(std::abs(kl0 - kl1) < 1e-12);

    auto t0 = std::chrono::steady_clock::now();
    for (int i = 0; i < 100; ++i) {
        volatile double a = math::spectral_abscissa(ae.A);
        (void)a;
    }
    auto t1 = std::chrono::steady_clock::now();
    double ms_100 = std::chrono::duration<double, std::milli>(t1 - t0).count();

    std::cout << "C++20 comprehensive core PASSED | absc_lqr=" << absc_lqr
              << " | kl_diff=" << std::abs(kl0 - kl1)
              << " | 100_qr_eigs_ms=" << ms_100 << "\n";
    return 0;
}
