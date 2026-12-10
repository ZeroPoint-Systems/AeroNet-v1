#ifndef AERONET_CONTROL_CONTROLLERS_HPP
#define AERONET_CONTROL_CONTROLLERS_HPP

#include "aeronet/math/matrix.hpp"

namespace aeronet::control {

/* Solves continuous-time Lyapunov equation A^T X + X A + Q = 0 via fixed-point bilinear/ADI or Kronecker solve. */
math::Matrix solve_lyapunov(const math::Matrix &A, const math::Matrix &Q);

/* Solves continuous-time ARE A^T P + P A - P B R^{-1} B^T P + Q = 0 via Kleinman-Newton iteration. */
math::Matrix solve_care_kleinman(const math::Matrix &A, const math::Matrix &B,
                                 const math::Matrix &Q, const math::Matrix &R,
                                 const math::Matrix &K_init, int max_iter = 40, double tol = 1e-10);

math::Matrix lqr_gain(const math::Matrix &A, const math::Matrix &B,
                      const math::Matrix &Q, const math::Matrix &R,
                      const math::Matrix &K_init);

}  // namespace aeronet::control

#endif
