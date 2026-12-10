#include "aeronet/eigen/integrators_estimation.hpp"

#include <algorithm>
#include <cmath>
#include <random>
#include <stdexcept>

namespace aeronet::eigen_core {

OdeResult integrate_dopri5(
    const std::function<Eigen::VectorXd(double, const Eigen::VectorXd&)>& f,
    double t0,
    double tf,
    const Eigen::VectorXd& x0,
    double rtol,
    double atol,
    double h_init,
    int max_steps) {
    if (tf <= t0) {
        throw std::invalid_argument("integrate_dopri5 requires tf > t0");
    }
    // Dormand-Prince Butcher tableau
    static constexpr double c2 = 1.0 / 5.0, c3 = 3.0 / 10.0, c4 = 4.0 / 5.0, c5 = 8.0 / 9.0;
    static constexpr double a21 = 1.0 / 5.0;
    static constexpr double a31 = 3.0 / 40.0, a32 = 9.0 / 40.0;
    static constexpr double a41 = 44.0 / 45.0, a42 = -56.0 / 15.0, a43 = 32.0 / 9.0;
    static constexpr double a51 = 19372.0 / 6561.0, a52 = -25360.0 / 2187.0, a53 = 64448.0 / 6561.0,
                            a54 = -212.0 / 729.0;
    static constexpr double a61 = 9017.0 / 3168.0, a62 = -355.0 / 33.0, a63 = 46732.0 / 5247.0,
                            a64 = 49.0 / 176.0, a65 = -5103.0 / 18656.0;
    static constexpr double b1 = 35.0 / 384.0, b3 = 500.0 / 1113.0, b4 = 125.0 / 192.0,
                            b5 = -2187.0 / 6784.0, b6 = 11.0 / 84.0;
    static constexpr double e1 = 71.0 / 57600.0, e3 = -71.0 / 16695.0, e4 = 71.0 / 1920.0,
                            e5 = -17253.0 / 339200.0, e6 = 22.0 / 525.0, e7 = -1.0 / 40.0;

    OdeResult out;
    double t = t0;
    Eigen::VectorXd x = x0;
    Eigen::VectorXd k1 = f(t, x);
    double h = std::min(h_init, tf - t0);

    out.t.push_back(t);
    out.x.push_back(x);

    for (int step = 0; step < max_steps && t < tf; ++step) {
        if (t + h > tf) {
            h = tf - t;
        }
        Eigen::VectorXd k2 = f(t + c2 * h, x + h * (a21 * k1));
        Eigen::VectorXd k3 = f(t + c3 * h, x + h * (a31 * k1 + a32 * k2));
        Eigen::VectorXd k4 = f(t + c4 * h, x + h * (a41 * k1 + a42 * k2 + a43 * k3));
        Eigen::VectorXd k5 = f(t + c5 * h, x + h * (a51 * k1 + a52 * k2 + a53 * k3 + a54 * k4));
        Eigen::VectorXd k6 = f(t + h, x + h * (a61 * k1 + a62 * k2 + a63 * k3 + a64 * k4 + a65 * k5));

        Eigen::VectorXd x_next = x + h * (b1 * k1 + b3 * k3 + b4 * k4 + b5 * k5 + b6 * k6);
        Eigen::VectorXd k7 = f(t + h, x_next);
        Eigen::VectorXd err_vec = h * (e1 * k1 + e3 * k3 + e4 * k4 + e5 * k5 + e6 * k6 + e7 * k7);

        double err = 0.0;
        for (Eigen::Index i = 0; i < x.size(); ++i) {
            double sc = atol + rtol * std::max(std::abs(x(i)), std::abs(x_next(i)));
            double ratio = err_vec(i) / sc;
            err += ratio * ratio;
        }
        err = std::sqrt(err / static_cast<double>(x.size()));

        if (err <= 1.0) {
            t += h;
            x = x_next;
            k1 = k7;
            out.t.push_back(t);
            out.x.push_back(x);
            out.steps_accepted++;
            double factor = (err < 1e-12) ? 4.0 : std::min(4.0, 0.9 * std::pow(err, -0.2));
            h *= std::max(0.2, factor);
        } else {
            out.steps_rejected++;
            double factor = std::max(0.1, 0.9 * std::pow(err, -0.25));
            h *= factor;
            if (h < 1e-14) {
                throw std::runtime_error("DOPRI5 step size underflow");
            }
        }
    }
    return out;
}

OdeResult integrate_sde_euler_maruyama(
    const std::function<Eigen::VectorXd(double, const Eigen::VectorXd&)>& drift,
    const std::function<Eigen::MatrixXd(double, const Eigen::VectorXd&)>& diffusion,
    double t0,
    double tf,
    const Eigen::VectorXd& x0,
    double dt,
    unsigned int seed) {
    if (dt <= 0.0 || tf <= t0) {
        throw std::invalid_argument("integrate_sde_euler_maruyama requires dt > 0 and tf > t0");
    }
    std::mt19937_64 rng(seed);
    std::normal_distribution<double> std_norm(0.0, 1.0);
    const double sqrt_dt = std::sqrt(dt);

    OdeResult out;
    double t = t0;
    Eigen::VectorXd x = x0;
    out.t.push_back(t);
    out.x.push_back(x);

    const int n_steps = static_cast<int>(std::ceil((tf - t0) / dt));
    for (int s = 0; s < n_steps; ++s) {
        Eigen::MatrixXd G = diffusion(t, x);
        Eigen::VectorXd dW(G.cols());
        for (Eigen::Index j = 0; j < G.cols(); ++j) {
            dW(j) = sqrt_dt * std_norm(rng);
        }
        x = x + drift(t, x) * dt + G * dW;
        t += dt;
        out.t.push_back(t);
        out.x.push_back(x);
        out.steps_accepted++;
    }
    return out;
}

Eigen::Matrix3d hat_so3(const Eigen::Vector3d& w) {
    Eigen::Matrix3d W = Eigen::Matrix3d::Zero();
    W(0, 1) = -w(2);
    W(0, 2) = w(1);
    W(1, 0) = w(2);
    W(1, 2) = -w(0);
    W(2, 0) = -w(1);
    W(2, 1) = w(0);
    return W;
}

Eigen::Vector3d vee_so3(const Eigen::Matrix3d& W) {
    return Eigen::Vector3d(
        0.5 * (W(2, 1) - W(1, 2)),
        0.5 * (W(0, 2) - W(2, 0)),
        0.5 * (W(1, 0) - W(0, 1)));
}

Eigen::Matrix3d exp_so3(const Eigen::Vector3d& phi) {
    const double theta = phi.norm();
    const Eigen::Matrix3d W = hat_so3(phi);
    if (theta < 1e-8) {
        return Eigen::Matrix3d::Identity() + W + 0.5 * (W * W);
    }
    const double s = std::sin(theta) / theta;
    const double c = (1.0 - std::cos(theta)) / (theta * theta);
    return Eigen::Matrix3d::Identity() + s * W + c * (W * W);
}

Eigen::Vector3d log_so3(const Eigen::Matrix3d& R) {
    const double tr = std::clamp(0.5 * (R.trace() - 1.0), -1.0, 1.0);
    const double theta = std::acos(tr);
    if (theta < 1e-8) {
        return vee_so3(0.5 * (R - R.transpose()));
    }
    return (theta / (2.0 * std::sin(theta))) * vee_so3(R - R.transpose());
}

RigidBodyState rk4_se3_step(
    const RigidBodyState& s,
    double total_thrust,
    const Eigen::Vector3d& body_torque,
    double mass,
    const Eigen::Matrix3d& inertia,
    double gravity,
    double dt) {
    const Eigen::Matrix3d Jinv = inertia.inverse();
    const Eigen::Vector3d e3(0.0, 0.0, 1.0);

    auto deriv = [&](const Eigen::Vector3d& v, const Eigen::Matrix3d& R, const Eigen::Vector3d& w) {
        Eigen::Vector3d dp = v;
        Eigen::Vector3d dv = (R * (total_thrust * e3)) / mass - gravity * e3;
        Eigen::Vector3d dw = Jinv * (body_torque - w.cross(inertia * w));
        return std::tuple<Eigen::Vector3d, Eigen::Vector3d, Eigen::Vector3d>(dp, dv, dw);
    };

    auto [dp1, dv1, dw1] = deriv(s.v, s.R, s.omega);
    Eigen::Matrix3d R2 = s.R * exp_so3(0.5 * dt * s.omega);
    Eigen::Vector3d w2 = s.omega + 0.5 * dt * dw1;
    auto [dp2, dv2, dw2] = deriv(s.v + 0.5 * dt * dv1, R2, w2);

    Eigen::Matrix3d R3 = s.R * exp_so3(0.5 * dt * w2);
    Eigen::Vector3d w3 = s.omega + 0.5 * dt * dw2;
    auto [dp3, dv3, dw3] = deriv(s.v + 0.5 * dt * dv2, R3, w3);

    Eigen::Matrix3d R4 = s.R * exp_so3(dt * w3);
    Eigen::Vector3d w4 = s.omega + dt * dw3;
    auto [dp4, dv4, dw4] = deriv(s.v + dt * dv3, R4, w4);

    RigidBodyState out;
    out.p = s.p + (dt / 6.0) * (dp1 + 2.0 * dp2 + 2.0 * dp3 + dp4);
    out.v = s.v + (dt / 6.0) * (dv1 + 2.0 * dv2 + 2.0 * dv3 + dv4);
    out.omega = s.omega + (dt / 6.0) * (dw1 + 2.0 * dw2 + 2.0 * dw3 + dw4);
    Eigen::Vector3d w_avg = (s.omega + 2.0 * w2 + 2.0 * w3 + w4) / 6.0;
    out.R = s.R * exp_so3(dt * w_avg);
    // Polar re-orthogonalisation guard via SVD only if drift exceeds 1e-12
    if ((out.R.transpose() * out.R - Eigen::Matrix3d::Identity()).norm() > 1e-12) {
        Eigen::JacobiSVD<Eigen::Matrix3d> svd(out.R, Eigen::ComputeFullU | Eigen::ComputeFullV);
        out.R = svd.matrixU() * svd.matrixV().transpose();
    }
    return out;
}

ExtendedKalmanFilter::ExtendedKalmanFilter(const Eigen::VectorXd& x0, const Eigen::MatrixXd& P0)
    : x_(x0), P_(0.5 * (P0 + P0.transpose())) {}

void ExtendedKalmanFilter::predict(
    const std::function<Eigen::VectorXd(const Eigen::VectorXd&, double)>& f_disc,
    const std::function<Eigen::MatrixXd(const Eigen::VectorXd&, double)>& F_jac,
    const Eigen::MatrixXd& Q,
    double dt) {
    Eigen::MatrixXd F = F_jac(x_, dt);
    x_ = f_disc(x_, dt);
    P_ = F * P_ * F.transpose() + Q;
    P_ = 0.5 * (P_ + P_.transpose());
}

void ExtendedKalmanFilter::update(
    const Eigen::VectorXd& z,
    const std::function<Eigen::VectorXd(const Eigen::VectorXd&)>& h_meas,
    const std::function<Eigen::MatrixXd(const Eigen::VectorXd&)>& H_jac,
    const Eigen::MatrixXd& R) {
    Eigen::MatrixXd H = H_jac(x_);
    Eigen::VectorXd y = z - h_meas(x_);
    Eigen::MatrixXd S = H * P_ * H.transpose() + R;
    Eigen::MatrixXd K = (S.ldlt().solve(H * P_)).transpose();
    const Eigen::Index n = x_.size();
    Eigen::MatrixXd I_KH = Eigen::MatrixXd::Identity(n, n) - K * H;
    x_ = x_ + K * y;
    // Joseph form guarantees symmetry and PSD preservation
    P_ = I_KH * P_ * I_KH.transpose() + K * R * K.transpose();
    P_ = 0.5 * (P_ + P_.transpose());
}

UnscentedKalmanFilter::UnscentedKalmanFilter(
    const Eigen::VectorXd& x0,
    const Eigen::MatrixXd& P0,
    double alpha,
    double beta,
    double kappa)
    : x_(x0), P_(0.5 * (P0 + P0.transpose())), alpha_(alpha), beta_(beta), kappa_(kappa) {
    const int n = static_cast<int>(x0.size());
    lambda_ = alpha_ * alpha_ * (n + kappa_) - n;
    const int n_sig = 2 * n + 1;
    Wm_.resize(n_sig);
    Wc_.resize(n_sig);
    Wm_(0) = lambda_ / (n + lambda_);
    Wc_(0) = Wm_(0) + (1.0 - alpha_ * alpha_ + beta_);
    for (int i = 1; i < n_sig; ++i) {
        Wm_(i) = 0.5 / (n + lambda_);
        Wc_(i) = Wm_(i);
    }
}

std::vector<Eigen::VectorXd> UnscentedKalmanFilter::sigma_points(
    const Eigen::VectorXd& x, const Eigen::MatrixXd& P) const {
    const Eigen::Index n = x.size();
    Eigen::MatrixXd scaled_P = (static_cast<double>(n) + lambda_) * 0.5 * (P + P.transpose());
    Eigen::LLT<Eigen::MatrixXd> llt(scaled_P);
    Eigen::MatrixXd L;
    if (llt.info() == Eigen::Success) {
        L = llt.matrixL();
    } else {
        Eigen::SelfAdjointEigenSolver<Eigen::MatrixXd> es(scaled_P);
        Eigen::VectorXd evals = es.eigenvalues().cwiseMax(1e-12);
        L = es.eigenvectors() * evals.cwiseSqrt().asDiagonal();
    }
    std::vector<Eigen::VectorXd> pts;
    pts.reserve(static_cast<std::size_t>(2 * n + 1));
    pts.push_back(x);
    for (Eigen::Index i = 0; i < n; ++i) {
        pts.push_back(x + L.col(i));
    }
    for (Eigen::Index i = 0; i < n; ++i) {
        pts.push_back(x - L.col(i));
    }
    return pts;
}

void UnscentedKalmanFilter::predict(
    const std::function<Eigen::VectorXd(const Eigen::VectorXd&, double)>& f_disc,
    const Eigen::MatrixXd& Q,
    double dt) {
    auto pts = sigma_points(x_, P_);
    std::vector<Eigen::VectorXd> prop(pts.size());
    Eigen::VectorXd x_mean = Eigen::VectorXd::Zero(x_.size());
    for (std::size_t i = 0; i < pts.size(); ++i) {
        prop[i] = f_disc(pts[i], dt);
        x_mean += Wm_(static_cast<Eigen::Index>(i)) * prop[i];
    }
    Eigen::MatrixXd P_pred = Q;
    for (std::size_t i = 0; i < pts.size(); ++i) {
        Eigen::VectorXd dx = prop[i] - x_mean;
        P_pred += Wc_(static_cast<Eigen::Index>(i)) * (dx * dx.transpose());
    }
    x_ = x_mean;
    P_ = 0.5 * (P_pred + P_pred.transpose());
}

void UnscentedKalmanFilter::update(
    const Eigen::VectorXd& z,
    const std::function<Eigen::VectorXd(const Eigen::VectorXd&)>& h_meas,
    const Eigen::MatrixXd& R) {
    auto pts = sigma_points(x_, P_);
    const Eigen::Index nz = z.size();
    std::vector<Eigen::VectorXd> z_pts(pts.size());
    Eigen::VectorXd z_mean = Eigen::VectorXd::Zero(nz);
    for (std::size_t i = 0; i < pts.size(); ++i) {
        z_pts[i] = h_meas(pts[i]);
        z_mean += Wm_(static_cast<Eigen::Index>(i)) * z_pts[i];
    }
    Eigen::MatrixXd Pzz = R;
    Eigen::MatrixXd Pxz = Eigen::MatrixXd::Zero(x_.size(), nz);
    for (std::size_t i = 0; i < pts.size(); ++i) {
        Eigen::VectorXd dz = z_pts[i] - z_mean;
        Eigen::VectorXd dx = pts[i] - x_;
        double wc = Wc_(static_cast<Eigen::Index>(i));
        Pzz += wc * (dz * dz.transpose());
        Pxz += wc * (dx * dz.transpose());
    }
    Eigen::MatrixXd K = (Pzz.ldlt().solve(Pxz.transpose())).transpose();
    x_ = x_ + K * (z - z_mean);
    P_ = P_ - K * Pzz * K.transpose();
    P_ = 0.5 * (P_ + P_.transpose());
}

}  // namespace aeronet::eigen_core
