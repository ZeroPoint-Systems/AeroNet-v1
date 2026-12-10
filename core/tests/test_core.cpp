#include "aeronet_engine.hpp"
#include <cassert>
#include <chrono>
#include <cmath>
#include <iostream>

using namespace aeronet;

int main() {
    /* 1. Integrator chain r=4 stability radius & spectral abscissa test */
    Matrix A0 = integrator_chain_A(4);
    Matrix B0 = integrator_chain_B(4);
    /* Poles at -2, -2.5, -3, -3.5 -> poly s^4 + 11 s^3 + 44.75 s^2 + 79.75 s + 52.5 */
    Matrix K(1, 4, 0.0);
    K(0, 0) = 52.5; K(0, 1) = 79.75; K(0, 2) = 44.75; K(0, 3) = 11.0;
    Matrix A_cl = mat_add(A0, mat_mul(B0, K), 1.0, -1.0);

    double absc = spectral_abscissa(A_cl);
    assert(std::abs(absc + 2.0) < 1e-4);

    /* 2. Similarity transformation property test: eigenvalues preserved */
    Matrix T(4, 4, 0.0);
    T(0, 0) = 1.0; T(0, 1) = 0.2; T(1, 1) = 1.5; T(2, 2) = 0.8; T(2, 3) = -0.3; T(3, 3) = 2.0;
    Matrix A_sim = similarity_transform(A_cl, T);
    double absc_sim = spectral_abscissa(A_sim);
    assert(std::abs(absc_sim - absc) < 1e-4);

    /* 3. Row stability radius check */
    std::vector<double> w_grid = {0.0};
    for (int i = 0; i < 400; ++i) {
        w_grid.push_back(0.01 * std::pow(1.025, i));
    }
    double r0 = row_stability_radius(A_cl, 0, w_grid);
    double r1 = row_stability_radius(A_cl, 1, w_grid);
    double r3 = row_stability_radius(A_cl, 3, w_grid);
    assert(r0 > 0.0 && r1 > 0.0 && r3 > r1);

    /* 4. Multi-agent 4-drone 2D double-integrator formation test */
    Matrix A_2d(4, 4, 0.0);
    A_2d(0, 1) = 1.0; A_2d(2, 3) = 1.0;
    Matrix B_2d(4, 2, 0.0);
    B_2d(1, 0) = 1.0; B_2d(3, 1) = 1.0;
    Matrix K_2d(2, 4, 0.0);
    K_2d(0, 0) = 4.0; K_2d(0, 1) = 3.0;
    K_2d(1, 2) = 4.0; K_2d(1, 3) = 3.0;

    std::vector<SwarmAgentConfig> swarm(4);
    double offs[4][2] = {{0.0, 0.0}, {2.0, 0.0}, {0.0, 2.0}, {2.0, 2.0}};
    for (int i = 0; i < 4; ++i) {
        swarm[i].A = A_2d;
        swarm[i].B = B_2d;
        swarm[i].K_local = K_2d;
        swarm[i].x0 = {offs[i][0] + 0.5 * (i - 1.5), 0.0, offs[i][1] - 0.3 * i, 0.0};
        swarm[i].formation_offset = {offs[i][0], 0.0, offs[i][1], 0.0};
    }
    Matrix L(4, 4, -1.0);
    for (int i = 0; i < 4; ++i) L(i, i) = 3.0;

    auto t0 = std::chrono::steady_clock::now();
    SwarmMetrics sm = simulate_multi_agent_swarm(swarm, L, 0.3, 0.01, 600, 0.5, 2.0, 0.05, 42);
    auto t1 = std::chrono::steady_clock::now();
    double ms = std::chrono::duration<double, std::milli>(t1 - t0).count();

    assert(sm.final_formation_rmse < 0.05);
    assert(sm.safety_violations == 0);

    std::cout << "core C++20 tests PASSED | absc=" << absc
              << " | r0=" << r0 << ", r1=" << r1 << ", r3=" << r3
              << " | swarm_rmse=" << sm.final_formation_rmse
              << " | min_sep=" << sm.min_inter_agent_separation
              << " | swarm_600steps_ms=" << ms << "\n";
    return 0;
}
