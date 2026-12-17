#include <Eigen/Cholesky>
#include <Eigen/Core>
#include <Eigen/Geometry>
#include <Eigen/SVD>

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <deque>
#include <memory>
#include <numbers>
#include <sstream>
#include <stdexcept>
#include <string>

#include "aeronet_state_msgs/msg/state_estimate.hpp"
#include "geometry_msgs/msg/pose_with_covariance_stamped.hpp"
#include "nav_msgs/msg/odometry.hpp"
#include "rclcpp/rclcpp.hpp"
#include "rclcpp/qos.hpp"
#include "sensor_msgs/msg/fluid_pressure.hpp"
#include "sensor_msgs/msg/imu.hpp"

namespace aeronet_ros2 {

class MekfStateEstimatorNode final : public rclcpp::Node {
    using Vector3 = Eigen::Vector3d;
    using Matrix3 = Eigen::Matrix3d;
    using Covariance = Eigen::Matrix<double, 16, 16>;

    struct PoseRecord {
        double time{};
        Vector3 position{Vector3::Zero()};
    };

    struct AgeStats {
        std::array<std::uint64_t, 7> bins{};
        std::uint64_t count{};
        std::uint64_t future{};
        double maximum{};
    };

public:
    MekfStateEstimatorNode() : Node("aeronet_mekf_state_estimator") {
        sigmaPosition_ = declare_parameter<double>("sigma_position_m", 0.005);
        sigmaAttitude_ = declare_parameter<double>("sigma_attitude_rad", 0.005);
        sigmaGyro_ = declare_parameter<double>("sigma_gyro_radps", 0.005);
        sigmaAccel_ = declare_parameter<double>("sigma_accel_mps2", 0.05);
        barometerBiasWalk_ = declare_parameter<double>(
            "barometer_bias_random_walk_pa_per_sqrt_s", 0.05);
        mocapResetThreshold_ = declare_parameter<double>("mocap_reset_threshold_m", 0.25);
        mocapResetConsecutive_ = declare_parameter<int>("mocap_reset_consecutive", 3);
        seaLevelPressure_ = declare_parameter<double>("barometer_sea_level_pressure_pa", 101325.0);
        seaLevelTemperature_ = declare_parameter<double>("barometer_sea_level_temperature_k", 288.15);
        pressureScale_ = declare_parameter<double>("barometer_pressure_scale", 1.0);
        pressureVariation_ = declare_parameter<double>("barometer_pressure_variation_fraction", 0.0);
        pressurePeriod_ = declare_parameter<double>("barometer_pressure_period_s", 86400.0);
        const auto imuTopic = declare_parameter<std::string>("imu_topic", "/aeronet/imu");
        const auto poseTopic = declare_parameter<std::string>("pose_topic", "/aeronet/mocap/pose");
        const auto barometerTopic = declare_parameter<std::string>(
            "barometer_topic", "/aeronet/barometer");
        const auto outputTopic = declare_parameter<std::string>(
            "output_topic", "/aeronet/estimated_odom");
        const auto vehicleDefault = std::string(get_namespace()).substr(1);
        vehicleId_ = declare_parameter<std::string>("vehicle_id", vehicleDefault);
        estimatorId_ = declare_parameter<std::string>("estimator_id", "mekf15_local");
        stateEstimateTopic_ = declare_parameter<std::string>("state_estimate_topic", "state_estimate");

        if (!positive(sigmaPosition_) || !positive(sigmaAttitude_) ||
            !positive(sigmaGyro_) || !positive(sigmaAccel_) ||
            !std::isfinite(barometerBiasWalk_) || barometerBiasWalk_ < 0.0 ||
            !positive(mocapResetThreshold_) || mocapResetConsecutive_ < 1 ||
            !positive(seaLevelPressure_) || !positive(seaLevelTemperature_) ||
            !positive(pressureScale_) || !std::isfinite(pressureVariation_) ||
            std::abs(pressureVariation_) >= 1.0 || !positive(pressurePeriod_)) {
            throw std::invalid_argument("MEKF parameters are outside their valid ranges");
        }

        initialiseCovariance();
        odometryPublisher_ = create_publisher<nav_msgs::msg::Odometry>(outputTopic, 20);
        statePublisher_ = create_publisher<aeronet_state_msgs::msg::StateEstimate>(
            stateEstimateTopic_, 20);
        const auto sensorQos = rclcpp::SensorDataQoS().keep_last(1);
        imuSubscription_ = create_subscription<sensor_msgs::msg::Imu>(
            imuTopic, sensorQos,
            [this](sensor_msgs::msg::Imu::ConstSharedPtr message) { onImu(*message); });
        poseSubscription_ = create_subscription<geometry_msgs::msg::PoseWithCovarianceStamped>(
            poseTopic, sensorQos,
            [this](geometry_msgs::msg::PoseWithCovarianceStamped::ConstSharedPtr message) {
                onPose(*message);
            });
        barometerSubscription_ = create_subscription<sensor_msgs::msg::FluidPressure>(
            barometerTopic, sensorQos,
            [this](sensor_msgs::msg::FluidPressure::ConstSharedPtr message) {
                onBarometer(*message);
            });
    }

    ~MekfStateEstimatorNode() override {
        RCLCPP_INFO(get_logger(),
            "MEKF input diagnostics vehicle=%s IMU received=%llu integrated=%llu "
            "gaps_skipped=%llu nonmonotonic=%llu max_dt=%.6f age={%s}; "
            "MoCap updates=%llu nonmonotonic=%llu age={%s}; "
            "barometer updates=%llu nonmonotonic=%llu age={%s}",
            vehicleId_.c_str(),
            static_cast<unsigned long long>(imuReceived_),
            static_cast<unsigned long long>(imuIntegrated_),
            static_cast<unsigned long long>(imuGapsSkipped_),
            static_cast<unsigned long long>(imuNonmonotonic_), maximumImuDt_,
            ageSummary(imuAge_).c_str(),
            static_cast<unsigned long long>(poseUpdates_),
            static_cast<unsigned long long>(poseNonmonotonic_), ageSummary(poseAge_).c_str(),
            static_cast<unsigned long long>(barometerUpdates_),
            static_cast<unsigned long long>(barometerNonmonotonic_),
            ageSummary(barometerAge_).c_str());
    }

private:
    static bool positive(double value) { return std::isfinite(value) && value > 0.0; }

    static double stampSeconds(const builtin_interfaces::msg::Time& stamp) {
        return static_cast<double>(stamp.sec) + 1e-9 * static_cast<double>(stamp.nanosec);
    }

    void recordAge(AgeStats& stats, double stamp) {
        const double age = now().seconds() - stamp;
        if (!std::isfinite(age)) return;
        ++stats.count;
        stats.maximum = std::max(stats.maximum, age);
        if (age < 0.0) {
            ++stats.future;
            return;
        }
        constexpr std::array<double, 6> limits{0.004, 0.008, 0.012, 0.020, 0.050, 0.100};
        std::size_t bin = 0;
        while (bin < limits.size() && age > limits[bin]) ++bin;
        ++stats.bins[bin];
    }

    static std::string ageSummary(const AgeStats& stats) {
        std::ostringstream value;
        value << "n=" << stats.count << ",max_s=" << stats.maximum
              << ",future=" << stats.future << ",bins_4_8_12_20_50_100ms_gt=";
        for (std::size_t i = 0; i < stats.bins.size(); ++i) {
            if (i) value << ':';
            value << stats.bins[i];
        }
        return value.str();
    }

    static Matrix3 hat(const Vector3& value) {
        Matrix3 result;
        result << 0.0, -value.z(), value.y(),
                  value.z(), 0.0, -value.x(),
                  -value.y(), value.x(), 0.0;
        return result;
    }

    static Matrix3 expSo3(const Vector3& value) {
        const double angle = value.norm();
        if (angle < 1e-8) {
            const Matrix3 skew = hat(value);
            return Matrix3::Identity() + skew + 0.5 * skew * skew;
        }
        return Eigen::AngleAxisd(angle, value / angle).toRotationMatrix();
    }

    static Vector3 logSo3(const Matrix3& rotation) {
        const double cosine = std::clamp(0.5 * (rotation.trace() - 1.0), -1.0, 1.0);
        const double angle = std::acos(cosine);
        const Vector3 antisymmetric(
            rotation(2, 1) - rotation(1, 2),
            rotation(0, 2) - rotation(2, 0),
            rotation(1, 0) - rotation(0, 1));
        if (angle < 1e-8) return 0.5 * antisymmetric;
        const double sine = std::sin(angle);
        if (std::abs(sine) < 1e-8) {
            Eigen::AngleAxisd axisAngle(rotation);
            return axisAngle.angle() * axisAngle.axis();
        }
        return (angle / (2.0 * sine)) * antisymmetric;
    }

    static Matrix3 normaliseRotation(const Matrix3& input) {
        Eigen::JacobiSVD<Matrix3> decomposition(
            input, Eigen::ComputeFullU | Eigen::ComputeFullV);
        Matrix3 u = decomposition.matrixU();
        const Matrix3 v = decomposition.matrixV();
        Matrix3 result = u * v.transpose();
        if (result.determinant() < 0.0) {
            u.col(2) *= -1.0;
            result = u * v.transpose();
        }
        return result;
    }

    void initialiseCovariance() {
        covariance_.setZero();
        const std::array<double, 15> diagonal{
            0.05, 0.05, 0.05, 0.05, 0.05, 0.05,
            0.02, 0.02, 0.02, 1e-3, 1e-3, 1e-3,
            1e-2, 1e-2, 1e-2};
        for (std::size_t index = 0; index < diagonal.size(); ++index)
            covariance_(static_cast<Eigen::Index>(index),
                        static_cast<Eigen::Index>(index)) = diagonal[index];
        covariance_(15, 15) = 100.0;
    }

    void propagateImu(double dt) {
        const Vector3 omega = latestOmega_ - gyroBias_;
        const Vector3 accelerationBody = latestAcceleration_ - accelBias_;
        const Matrix3 deltaRotation = expSo3(omega * dt);
        const Matrix3 midpointRotation = rotation_ * expSo3(0.5 * omega * dt);
        const Vector3 accelerationWorld = midpointRotation * accelerationBody -
            Vector3(0.0, 0.0, 9.81);
        position_ += velocity_ * dt + 0.5 * accelerationWorld * dt * dt;
        velocity_ += accelerationWorld * dt;
        rotation_ = rotation_ * deltaRotation;

        Eigen::Matrix<double, 16, 16> continuous =
            Eigen::Matrix<double, 16, 16>::Zero();
        continuous.block<3, 3>(0, 3).setIdentity();
        continuous.block<3, 3>(3, 6) = -rotation_ * hat(accelerationBody);
        continuous.block<3, 3>(3, 12) = -rotation_;
        continuous.block<3, 3>(6, 6) = -hat(omega);
        continuous.block<3, 3>(6, 9) = -Matrix3::Identity();
        const Covariance scaled = continuous * dt;
        const Covariance transition = Covariance::Identity() + scaled + 0.5 * scaled * scaled;

        Covariance spectral = Covariance::Zero();
        const std::array<double, 15> noise{
            1e-9, 1e-9, 1e-9,
            sigmaAccel_ * sigmaAccel_, sigmaAccel_ * sigmaAccel_, sigmaAccel_ * sigmaAccel_,
            sigmaGyro_ * sigmaGyro_, sigmaGyro_ * sigmaGyro_, sigmaGyro_ * sigmaGyro_,
            1e-8, 1e-8, 1e-8, 2.5e-7, 2.5e-7, 2.5e-7};
        for (std::size_t index = 0; index < noise.size(); ++index)
            spectral(static_cast<Eigen::Index>(index),
                     static_cast<Eigen::Index>(index)) = noise[index];
        spectral(15, 15) = barometerBiasWalk_ * barometerBiasWalk_;
        const Covariance process = 0.5 *
            (transition * spectral * transition.transpose() + spectral) * dt;
        covariance_ = transition * covariance_ * transition.transpose() + process;
        covariance_ = 0.5 * (covariance_ + covariance_.transpose());
    }

    template<int Measurements>
    void josephUpdate(const Eigen::Matrix<double, Measurements, 16>& observation,
                      const Eigen::Matrix<double, Measurements, 1>& residual,
                      const Eigen::Matrix<double, Measurements, Measurements>& noise) {
        const Eigen::Matrix<double, Measurements, Measurements> innovation =
            observation * covariance_ * observation.transpose() + noise;
        const Eigen::Matrix<double, 16, Measurements> gain =
            covariance_ * observation.transpose() * innovation.ldlt().solve(
                Eigen::Matrix<double, Measurements, Measurements>::Identity());
        const Eigen::Matrix<double, 16, 1> correction = gain * residual;
        const Covariance residualMap = Covariance::Identity() - gain * observation;
        covariance_ = residualMap * covariance_ * residualMap.transpose() +
            gain * noise * gain.transpose();
        covariance_ = 0.5 * (covariance_ + covariance_.transpose());
        position_ += correction.segment<3>(0);
        velocity_ += correction.segment<3>(3);
        rotation_ = normaliseRotation(rotation_ * expSo3(correction.segment<3>(6)));
        gyroBias_ += correction.segment<3>(9);
        accelBias_ += correction.segment<3>(12);
        barometerBias_ += correction(15);
    }

    void updatePose(const Vector3& measuredPosition, const Matrix3& measuredRotation) {
        Eigen::Matrix<double, 6, 16> observation =
            Eigen::Matrix<double, 6, 16>::Zero();
        observation.block<3, 3>(0, 0).setIdentity();
        observation.block<3, 3>(3, 6).setIdentity();
        Eigen::Matrix<double, 6, 1> residual;
        residual.segment<3>(0) = measuredPosition - position_;
        residual.segment<3>(3) = logSo3(rotation_.transpose() * measuredRotation);
        Eigen::Matrix<double, 6, 6> noise = Eigen::Matrix<double, 6, 6>::Zero();
        noise.diagonal().head<3>().setConstant(sigmaPosition_ * sigmaPosition_);
        noise.diagonal().tail<3>().setConstant(sigmaAttitude_ * sigmaAttitude_);
        josephUpdate<6>(observation, residual, noise);
    }

    void resetNavigation(const Vector3& measuredPosition, const Matrix3& measuredRotation,
                         const Vector3& measuredVelocity) {
        position_ = measuredPosition;
        velocity_ = measuredVelocity;
        rotation_ = measuredRotation;
        covariance_.block<9, 16>(0, 0).setZero();
        covariance_.block<16, 9>(0, 0).setZero();
        covariance_.block<3, 3>(0, 0) =
            sigmaPosition_ * sigmaPosition_ * Matrix3::Identity();
        covariance_.block<3, 3>(3, 3) = 0.25 * Matrix3::Identity();
        covariance_.block<3, 3>(6, 6) =
            sigmaAttitude_ * sigmaAttitude_ * Matrix3::Identity();
    }

    double pressureAt(double altitude, double time) const {
        if (!std::isfinite(altitude) || altitude < 0.0 || altitude > 11000.0 ||
            !std::isfinite(time) || time < 0.0)
            throw std::invalid_argument("altitude or time is outside the atmosphere model");
        constexpr double lapse = 0.0065;
        constexpr double gravity = 9.80665;
        constexpr double gas = 287.05287;
        const double temperature = seaLevelTemperature_ - lapse * altitude;
        const double base = seaLevelPressure_ * std::pow(
            temperature / seaLevelTemperature_, gravity / (gas * lapse));
        const double phase = 2.0 * std::numbers::pi * time / pressurePeriod_;
        return base * pressureScale_ * (1.0 + pressureVariation_ * std::sin(phase));
    }

    double pressureGradient(double pressure, double altitude) const {
        const double temperature = seaLevelTemperature_ - 0.0065 * altitude;
        return -pressure * 9.80665 / (287.05287 * temperature);
    }

    void onImu(const sensor_msgs::msg::Imu& message) {
        ++imuReceived_;
        const double stamp = stampSeconds(message.header.stamp);
        recordAge(imuAge_, stamp);
        latestOmega_ << message.angular_velocity.x, message.angular_velocity.y,
                        message.angular_velocity.z;
        latestAcceleration_ << message.linear_acceleration.x,
                               message.linear_acceleration.y,
                               message.linear_acceleration.z;
        if (!initialised_) {
            lastImuTime_ = stamp;
            return;
        }
        if (!std::isfinite(lastImuTime_)) {
            lastImuTime_ = stamp;
            return;
        }
        if (stamp <= lastImuTime_) {
            ++imuNonmonotonic_;
            return;
        }
        const double dt = stamp - lastImuTime_;
        lastImuTime_ = stamp;
        maximumImuDt_ = std::max(maximumImuDt_, dt);
        if (dt > 0.05) {
            ++imuGapsSkipped_;
            return;
        }
        propagateImu(dt);
        ++imuIntegrated_;
        publishEstimate(message.header);
    }

    void onPose(const geometry_msgs::msg::PoseWithCovarianceStamped& message) {
        const double stamp = stampSeconds(message.header.stamp);
        recordAge(poseAge_, stamp);
        if (std::isfinite(lastPoseTime_) && stamp <= lastPoseTime_) ++poseNonmonotonic_;
        const auto& pose = message.pose.pose;
        const Vector3 measuredPosition(pose.position.x, pose.position.y, pose.position.z);
        Eigen::Quaterniond quaternion(pose.orientation.w, pose.orientation.x,
                                      pose.orientation.y, pose.orientation.z);
        if (!measuredPosition.allFinite() || !quaternion.coeffs().allFinite() ||
            quaternion.norm() < 1e-9) {
            RCLCPP_WARN(get_logger(), "Ignoring invalid MoCap measurement");
            return;
        }
        const Matrix3 measuredRotation = quaternion.normalized().toRotationMatrix();
        poseHistory_.push_back({stamp, measuredPosition});
        if (poseHistory_.size() > 5) poseHistory_.pop_front();
        if (!initialised_) {
            position_ = measuredPosition;
            velocity_.setZero();
            rotation_ = measuredRotation;
            initialised_ = true;
        } else {
            const double innovation = (measuredPosition - position_).norm();
            lastPoseInnovation_ = innovation;
            largeInnovationCount_ = innovation > mocapResetThreshold_
                ? largeInnovationCount_ + 1 : 0;
            if (largeInnovationCount_ >= mocapResetConsecutive_) {
                Vector3 resetVelocity = velocity_;
                if (poseHistory_.size() >= 2) {
                    const auto& first = poseHistory_.front();
                    const double interval = stamp - first.time;
                    if (interval >= 0.02 && interval <= 0.2) {
                        const Vector3 candidate = (measuredPosition - first.position) / interval;
                        if (candidate.allFinite() && candidate.norm() <= 30.0)
                            resetVelocity = candidate;
                    }
                }
                resetNavigation(measuredPosition, measuredRotation, resetVelocity);
                RCLCPP_WARN(get_logger(),
                    "Resetting navigation state after %d MoCap innovations above %.3f m "
                    "(latest %.3f m)", largeInnovationCount_, mocapResetThreshold_, innovation);
                largeInnovationCount_ = 0;
            } else {
                updatePose(measuredPosition, measuredRotation);
            }
            ++poseUpdates_;
        }
        lastPoseTime_ = stamp;
        publishEstimate(message.header);
    }

    void onBarometer(const sensor_msgs::msg::FluidPressure& message) {
        const double time = stampSeconds(message.header.stamp);
        recordAge(barometerAge_, time);
        if (std::isfinite(lastBarometerTime_) && time <= lastBarometerTime_)
            ++barometerNonmonotonic_;
        lastBarometerTime_ = time;
        if (!initialised_) return;
        const double measured = message.fluid_pressure;
        const double variance = message.variance;
        if (!positive(measured) || !positive(variance)) return;
        double expected{};
        try {
            expected = pressureAt(position_.z(), time);
        } catch (const std::invalid_argument& error) {
            RCLCPP_WARN_THROTTLE(get_logger(), *get_clock(), 5000,
                "Ignoring invalid barometer measurement: %s", error.what());
            return;
        }
        Eigen::Matrix<double, 1, 16> observation =
            Eigen::Matrix<double, 1, 16>::Zero();
        observation(0, 2) = pressureGradient(expected, position_.z());
        observation(0, 15) = 1.0;
        Eigen::Matrix<double, 1, 1> residual;
        residual(0) = measured - expected - barometerBias_;
        Eigen::Matrix<double, 1, 1> noise;
        noise(0, 0) = variance;
        josephUpdate<1>(observation, residual, noise);
        ++barometerUpdates_;
        publishEstimate(message.header);
    }

    void publishEstimate(const std_msgs::msg::Header& header) {
        if (!initialised_) return;
        nav_msgs::msg::Odometry odometry;
        odometry.header = header;
        odometry.header.frame_id = "world";
        odometry.child_frame_id = "base_link";
        odometry.pose.pose.position.x = position_.x();
        odometry.pose.pose.position.y = position_.y();
        odometry.pose.pose.position.z = position_.z();
        const Eigen::Quaterniond quaternion(rotation_);
        odometry.pose.pose.orientation.x = quaternion.x();
        odometry.pose.pose.orientation.y = quaternion.y();
        odometry.pose.pose.orientation.z = quaternion.z();
        odometry.pose.pose.orientation.w = quaternion.w();
        odometry.twist.twist.linear.x = velocity_.x();
        odometry.twist.twist.linear.y = velocity_.y();
        odometry.twist.twist.linear.z = velocity_.z();
        odometry.twist.twist.angular.x = latestOmega_.x() - gyroBias_.x();
        odometry.twist.twist.angular.y = latestOmega_.y() - gyroBias_.y();
        odometry.twist.twist.angular.z = latestOmega_.z() - gyroBias_.z();
        const std::array<int, 6> poseIndices{0, 1, 2, 6, 7, 8};
        for (std::size_t row = 0; row < 6; ++row) {
            for (std::size_t column = 0; column < 6; ++column) {
                odometry.pose.covariance[row * 6 + column] = covariance_(
                    poseIndices[row], poseIndices[column]);
            }
        }
        for (int row = 0; row < 3; ++row) {
            for (int column = 0; column < 3; ++column) {
                odometry.twist.covariance[static_cast<std::size_t>(row * 6 + column)] =
                    covariance_(row + 3, column + 3);
            }
        }
        odometryPublisher_->publish(odometry);

        aeronet_state_msgs::msg::StateEstimate state;
        state.header = odometry.header;
        state.sequence_number = stateSequence_++;
        state.source_vehicle_id = vehicleId_;
        state.target_vehicle_id = vehicleId_;
        state.estimator_id = estimatorId_;
        state.estimate_kind = aeronet_state_msgs::msg::StateEstimate::OWN_STATE;
        state.valid = covariance_.topLeftCorner<6, 6>().allFinite();
        state.valid_for_s = 0.25;
        state.data_age_s = 0.0;
        state.position_enu_m.x = position_.x();
        state.position_enu_m.y = position_.y();
        state.position_enu_m.z = position_.z();
        state.velocity_enu_mps.x = velocity_.x();
        state.velocity_enu_mps.y = velocity_.y();
        state.velocity_enu_mps.z = velocity_.z();
        for (int row = 0; row < 6; ++row) {
            for (int column = 0; column < 6; ++column) {
                state.covariance_position_velocity[static_cast<std::size_t>(row * 6 + column)] =
                    covariance_(row, column);
            }
        }
        state.provenance = {"imu", "mocap", "barometer"};
        state.source_estimator_ids = {estimatorId_};
        statePublisher_->publish(state);
    }

    double sigmaPosition_{}, sigmaAttitude_{}, sigmaGyro_{}, sigmaAccel_{};
    double barometerBiasWalk_{}, mocapResetThreshold_{};
    double seaLevelPressure_{}, seaLevelTemperature_{}, pressureScale_{};
    double pressureVariation_{}, pressurePeriod_{};
    int mocapResetConsecutive_{};
    std::string vehicleId_, estimatorId_, stateEstimateTopic_;
    Vector3 position_{Vector3::Zero()}, velocity_{Vector3::Zero()};
    Vector3 gyroBias_{Vector3::Zero()}, accelBias_{Vector3::Zero()};
    Vector3 latestOmega_{Vector3::Zero()}, latestAcceleration_{Vector3::Zero()};
    Matrix3 rotation_{Matrix3::Identity()};
    Covariance covariance_{Covariance::Zero()};
    double barometerBias_{};
    double lastImuTime_{NAN}, lastPoseTime_{NAN}, lastPoseInnovation_{};
    double lastBarometerTime_{NAN};
    double maximumImuDt_{};
    int largeInnovationCount_{};
    std::uint64_t stateSequence_{};
    std::uint64_t imuReceived_{}, imuIntegrated_{}, imuNonmonotonic_{}, imuGapsSkipped_{};
    std::uint64_t poseUpdates_{};
    std::uint64_t poseNonmonotonic_{}, barometerUpdates_{}, barometerNonmonotonic_{};
    AgeStats imuAge_{}, poseAge_{}, barometerAge_{};
    bool initialised_{};
    std::deque<PoseRecord> poseHistory_;
    rclcpp::Publisher<nav_msgs::msg::Odometry>::SharedPtr odometryPublisher_;
    rclcpp::Publisher<aeronet_state_msgs::msg::StateEstimate>::SharedPtr statePublisher_;
    rclcpp::Subscription<sensor_msgs::msg::Imu>::SharedPtr imuSubscription_;
    rclcpp::Subscription<geometry_msgs::msg::PoseWithCovarianceStamped>::SharedPtr poseSubscription_;
    rclcpp::Subscription<sensor_msgs::msg::FluidPressure>::SharedPtr barometerSubscription_;
};

}  // namespace aeronet_ros2

int main(int argc, char** argv) {
    rclcpp::init(argc, argv);
    rclcpp::spin(std::make_shared<aeronet_ros2::MekfStateEstimatorNode>());
    rclcpp::shutdown();
    return 0;
}
