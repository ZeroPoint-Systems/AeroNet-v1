#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <memory>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

#include "aeronet_state_msgs/msg/relative_state_observation.hpp"
#include "nav_msgs/msg/odometry.hpp"
#include "rclcpp/rclcpp.hpp"
#include "rclcpp/qos.hpp"

namespace aeronet_ros2 {

class RelativeStateSensorNode final : public rclcpp::Node {
    using Odometry = nav_msgs::msg::Odometry;
    using Observation = aeronet_state_msgs::msg::RelativeStateObservation;

public:
    RelativeStateSensorNode() : Node("aeronet_relative_state_sensor_fleet") {
        vehicleCount_ = declare_parameter<int>("vehicle_count", 4);
        observerCount_ = declare_parameter<int>("observer_count", vehicleCount_);
        positionSigma_ = declare_parameter<double>("position_sigma_m", 0.03);
        velocitySigma_ = declare_parameter<double>("velocity_sigma_mps", 0.10);
        maximumRange_ = declare_parameter<double>("max_range_m", 30.0);
        maximumSkew_ = declare_parameter<double>("max_state_skew_s", 0.025);
        rateHz_ = declare_parameter<double>("rate_hz", 20.0);
        seed_ = declare_parameter<int64_t>("seed", 3100);
        outputPrefix_ = declare_parameter<std::string>("output_topic_prefix", "/uav_");

        if (vehicleCount_ < 2 || observerCount_ < 0 || observerCount_ > vehicleCount_ ||
            !positiveFinite(positionSigma_) || !positiveFinite(velocitySigma_) ||
            !positiveFinite(maximumRange_) || !positiveFinite(maximumSkew_) ||
            !positiveFinite(rateHz_) || outputPrefix_.empty()) {
            throw std::invalid_argument("relative sensor parameters are invalid");
        }

        latest_.resize(static_cast<std::size_t>(vehicleCount_));
        generators_.reserve(static_cast<std::size_t>(observerCount_));
        positionNoise_.reserve(static_cast<std::size_t>(observerCount_));
        velocityNoise_.reserve(static_cast<std::size_t>(observerCount_));
        sequences_.assign(static_cast<std::size_t>(observerCount_), 0);
        publishers_.reserve(static_cast<std::size_t>(observerCount_));
        for (int observer = 0; observer < observerCount_; ++observer) {
            generators_.emplace_back(static_cast<std::mt19937_64::result_type>(seed_ + observer));
            positionNoise_.emplace_back(0.0, positionSigma_);
            velocityNoise_.emplace_back(0.0, velocitySigma_);
            publishers_.push_back(create_publisher<Observation>(
                outputPrefix_ + std::to_string(observer) + "/relative_state_rx",
                rclcpp::QoS(100)));
        }

        subscriptions_.reserve(static_cast<std::size_t>(vehicleCount_));
        for (int vehicle = 0; vehicle < vehicleCount_; ++vehicle) {
            subscriptions_.push_back(create_subscription<Odometry>(
                "/uav_" + std::to_string(vehicle) + "/odom",
                rclcpp::SensorDataQoS(),
                [this, vehicle](Odometry::ConstSharedPtr message) {
                    latest_[static_cast<std::size_t>(vehicle)] = std::move(message);
                    ++odometryReceived_;
                }));
        }

        timer_ = rclcpp::create_timer(
            this, get_clock(),
            std::chrono::duration_cast<std::chrono::nanoseconds>(
                std::chrono::duration<double>(1.0 / rateHz_)),
            [this]() { publishObservations(); });
    }

    ~RelativeStateSensorNode() override {
        RCLCPP_INFO(get_logger(),
            "Relative sensor diagnostics vehicles=%d observers=%d odometry_received=%llu "
            "observations_published=%llu", vehicleCount_, observerCount_,
            static_cast<unsigned long long>(odometryReceived_),
            static_cast<unsigned long long>(observationsPublished_));
    }

private:
    static bool positiveFinite(double value) {
        return std::isfinite(value) && value > 0.0;
    }

    static double stampSeconds(const builtin_interfaces::msg::Time& stamp) {
        return static_cast<double>(stamp.sec) +
            1e-9 * static_cast<double>(stamp.nanosec);
    }

    static std::array<double, 3> position(const Odometry& message) {
        const auto& value = message.pose.pose.position;
        return {value.x, value.y, value.z};
    }

    static std::array<double, 3> velocity(const Odometry& message) {
        const auto& value = message.twist.twist.linear;
        return {value.x, value.y, value.z};
    }

    void publishObservations() {
        for (int observer = 0; observer < observerCount_; ++observer) {
            const auto& ownPointer = latest_[static_cast<std::size_t>(observer)];
            if (!ownPointer) continue;
            const auto& own = *ownPointer;
            const double ownStamp = stampSeconds(own.header.stamp);
            const auto ownPosition = position(own);
            const auto ownVelocity = velocity(own);
            auto& generator = generators_[static_cast<std::size_t>(observer)];
            auto& positionNoise = positionNoise_[static_cast<std::size_t>(observer)];
            auto& velocityNoise = velocityNoise_[static_cast<std::size_t>(observer)];

            for (int target = 0; target < vehicleCount_; ++target) {
                if (target == observer) continue;
                const auto& targetPointer = latest_[static_cast<std::size_t>(target)];
                if (!targetPointer) continue;
                const auto& targetState = *targetPointer;
                if (std::abs(ownStamp - stampSeconds(targetState.header.stamp)) > maximumSkew_)
                    continue;

                const auto targetPosition = position(targetState);
                const auto targetVelocity = velocity(targetState);
                std::array<double, 3> measuredPosition{};
                std::array<double, 3> measuredVelocity{};
                double distanceSquared = 0.0;
                bool finite = true;
                for (std::size_t axis = 0; axis < 3; ++axis) {
                    const double relativePosition = targetPosition[axis] - ownPosition[axis];
                    const double relativeVelocity = targetVelocity[axis] - ownVelocity[axis];
                    measuredPosition[axis] = relativePosition + positionNoise(generator);
                    measuredVelocity[axis] = relativeVelocity + velocityNoise(generator);
                    distanceSquared += relativePosition * relativePosition;
                    finite = finite && std::isfinite(measuredPosition[axis]) &&
                        std::isfinite(measuredVelocity[axis]);
                }
                if (!finite || distanceSquared > maximumRange_ * maximumRange_) continue;

                Observation message;
                message.header = targetState.header;
                message.header.frame_id = "world";
                message.sequence_number = sequences_[static_cast<std::size_t>(observer)]++;
                message.observer_vehicle_id = "uav_" + std::to_string(observer);
                message.target_vehicle_id = "uav_" + std::to_string(target);
                message.sensor_id = message.observer_vehicle_id + "_relative_tracker";
                message.valid = true;
                message.valid_for_s = 0.20;
                message.data_age_s = 0.0;
                message.relative_position_enu_m.x = measuredPosition[0];
                message.relative_position_enu_m.y = measuredPosition[1];
                message.relative_position_enu_m.z = measuredPosition[2];
                message.relative_velocity_enu_mps.x = measuredVelocity[0];
                message.relative_velocity_enu_mps.y = measuredVelocity[1];
                message.relative_velocity_enu_mps.z = measuredVelocity[2];
                message.covariance_position_velocity.fill(0.0);
                for (std::size_t axis = 0; axis < 3; ++axis) {
                    message.covariance_position_velocity[axis * 6 + axis] =
                        positionSigma_ * positionSigma_;
                    message.covariance_position_velocity[(axis + 3) * 6 + axis + 3] =
                        velocitySigma_ * velocitySigma_;
                }
                message.measurement_model =
                    "ENU relative state; independent additive Gaussian noise";
                publishers_[static_cast<std::size_t>(observer)]->publish(message);
                ++observationsPublished_;
            }
        }
    }

    int vehicleCount_{};
    int observerCount_{};
    double positionSigma_{};
    double velocitySigma_{};
    double maximumRange_{};
    double maximumSkew_{};
    double rateHz_{};
    int64_t seed_{};
    std::string outputPrefix_;
    std::uint64_t odometryReceived_{};
    std::uint64_t observationsPublished_{};
    std::vector<Odometry::ConstSharedPtr> latest_;
    std::vector<std::mt19937_64> generators_;
    std::vector<std::normal_distribution<double>> positionNoise_;
    std::vector<std::normal_distribution<double>> velocityNoise_;
    std::vector<std::uint64_t> sequences_;
    std::vector<rclcpp::Subscription<Odometry>::SharedPtr> subscriptions_;
    std::vector<rclcpp::Publisher<Observation>::SharedPtr> publishers_;
    rclcpp::TimerBase::SharedPtr timer_;
};

}  // namespace aeronet_ros2

int main(int argc, char** argv) {
    rclcpp::init(argc, argv);
    rclcpp::spin(std::make_shared<aeronet_ros2::RelativeStateSensorNode>());
    rclcpp::shutdown();
    return 0;
}
