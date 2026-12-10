#ifndef AERONET_INFORMATION_FISHER_INFO_HPP
#define AERONET_INFORMATION_FISHER_INFO_HPP

#include "aeronet/math/matrix.hpp"

namespace aeronet::information {

double girsanov_kl_rate(const math::Matrix &Sigma_w, const math::Matrix &Delta_A,
                        const math::Matrix &Sigma_x);

}  // namespace aeronet::information

#endif
