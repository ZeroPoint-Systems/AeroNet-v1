#ifndef AERONET_SYSTEMS_LINEAR_SYSTEM_HPP
#define AERONET_SYSTEMS_LINEAR_SYSTEM_HPP

#include "aeronet/math/matrix.hpp"
#include <utility>

namespace aeronet::systems {

struct LinearSystem {
    math::Matrix A;
    math::Matrix B;
    math::Matrix C;
    math::Matrix D;

    LinearSystem(math::Matrix a, math::Matrix b);
    LinearSystem(math::Matrix a, math::Matrix b, math::Matrix c, math::Matrix d);

    std::size_t n_states() const { return A.rows; }
    std::size_t n_inputs() const { return B.cols; }
    std::size_t n_outputs() const { return C.rows; }

    LinearSystem transform(const math::Matrix &T) const;
    std::pair<math::Matrix, math::Matrix> discretise_zoh(double dt) const;
    math::Matrix controllability_matrix() const;
    math::Matrix observability_matrix() const;
};

LinearSystem integrator_chain(std::size_t r);
LinearSystem aeroelastic_two_mode(double omega_f = 8.0, double zeta = 0.02,
                                  double gamma = 2.0, double beta = 0.3);

}  // namespace aeronet::systems

#endif
