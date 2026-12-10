#ifndef AERONET_ROBUSTNESS_STABILITY_RADIUS_HPP
#define AERONET_ROBUSTNESS_STABILITY_RADIUS_HPP

#include "aeronet/math/matrix.hpp"
#include <vector>

namespace aeronet::robustness {

double resolvent_col_norm(const math::Matrix &A, double omega, std::size_t col_idx);
double row_stability_radius(const math::Matrix &A, std::size_t row_idx,
                            const std::vector<double> &w_grid);

}  // namespace aeronet::robustness

#endif
