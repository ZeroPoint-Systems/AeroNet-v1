#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <map>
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
public:
    RelativeStateSensorNode() : Node("aeronet_relative_state_sensor") {
        vehicleCount_ = declare_parameter<int>("vehicle_count", 4);
        vehicleId_ = declare_parameter<std::string>("vehicle_id", "uav_0");
        positionSigma_ = declare_parameter<double>("position_sigma_m", 0.03);
        velocitySigma_ = declare_parameter<double>("velocity_sigma_mps", 0.10);
        maximumRange_ = declare_parameter<double>("max_range_m", 30.0);
        maximumSkew_ = declare_parameter<double>("max_state_skew_s", 0.025);
        rateHz_ = declare_parameter<double>("rate_hz", 20.0);
        const auto seed = declare_parameter<int64_t>("seed", 3100);
        const std::string outputTopic = declare_parameter<std::string>(
            "output_topic", "relative_state_rx");

        const auto prefix = std::string("uav_");
        if (vehicleCount_ < 2 || vehicleId_.rfind(prefix, 0) != 0 ||
            !positiveFinite(positionSigma_) || !positiveFinite(velocitySigma_) ||
            !positiveFinite(maximumRange_) || !positiveFinite(maximumSkew_) ||
            !positiveFinite(rateHz_)) {
            throw std::invalid_argument("relative sensor parameters are invalid");
        }
        try {
            ownIndex_ = std::stoi(vehicleId_.substr(prefix.size()));
        } catch (...) {
            throw std::invalid_argument("vehicle_id must have the form uav_<index>");
        }
        if (ownIndex_ < 0 || ownIndex_ >= vehicleCount_) {
            throw std::invalid_argument("vehicle_id is outside the configured fleet");
        }

        generator_.seed(static_cast<std::mt19937_64::result_type>(seed));
        positionNoise_ = std::normal_distribution<double>(0.0, positionSigma_);
        velocityNoise_ = std::normal_distribution<double>(0.0, velocitySigma_);
        publisher_ = create_publisher<aeronet_state_msgs::msg::RelativeStateObservation>(
            outputTopic, rclcpp::QoS(100));

        subscriptions_.reserve(static_cast<std::size_t>(vehicleCount_));
        for (int index = 0; index < vehicleCount_; ++index) {
            subscriptions_.push_back(create_subscription<nav_msgs::msg::Odometry>(
                "/uav_" + std::to_string(index) + "/odom",
                rclcpp::SensorDataQoS(),
                [this, index](nav_msgs::msg::Odometry::ConstSharedPtr message) {
                    latest_[index] = std::move(message);
                }));
        }
        timer_ = rclcpp::create_timer(
            this, get_clock(),
            std::chrono::duration_cast<std::chrono::nanoseconds>(
                std::chrono::duration<double>(1.0 / rateHz_)),
            [this]() { publishObservations(); });
    }

private:
    static bool positiveFinite(double value) {
        return std::isfinite(value) && value > 0.0;
    }

    static double stampSeconds(const builtin_interfaces::msg::Time& stamp) {
        return static_cast<double>(stamp.sec) +
            1e-9 * static_cast<double>(stamp.nanosec);
    }

    static std::array<double, 3> position(const nav_msgs::msg::Odometry& message) {
        const auto& p = message.pose.pose.position;
        return {p.x, p.y, p.z};
    }

    static std::array<double, 3> velocity(const nav_msgs::msg::Odometry& message) {
        const auto& v = message.twist.twist.linear;
        return {v.x, v.y, v.z};
    }

    void publishObservations() {
        const auto ownIt = latest_.find(ownIndex_);
        if (ownIt == latest_.end()) return;
        const auto& own = *ownIt->second;
        const double ownStamp = stampSeconds(own.header.stamp);
        const auto ownPosition = position(own);
        const auto ownVelocity = velocity(own);

        for (const auto& [targetIndex, targetPointer] : latest_) {
            if (targetIndex == ownIndex_) continue;
            const auto& target = *targetPointer;
            const double targetStamp = stampSeconds(target.header.stamp);
            if (std::abs(ownStamp - targetStamp) > maximumSkew_) continue;
            const auto targetPosition = position(target);
            const auto targetVelocity = velocity(target);
            std::array<double, 3> measuredPosition{};
            std::array<double, 3> measuredVelocity{};
            double distanceSquared = 0.0;
            bool finite = true;
            for (std::size_t axis = 0; axis < 3; ++axis) {
                const double relativePosition = targetPosition[axis] - ownPosition[axis];
                const double relativeVelocity = targetVelocity[axis] - ownVelocity[axis];
                measuredPosition[axis] = relativePosition + positionNoise_(generator_);
                measuredVelocity[axis] = relativeVelocity + velocityNoise_(generator_);
                distanceSquared += relativePosition * relativePosition;
                finite = finite && std::isfinite(measuredPosition[axis]) &&
                    std::isfinite(measuredVelocity[axis]);
            }
            if (!finite || distanceSquared > maximumRange_ * maximumRange_) continue;

            aeronet_state_msgs::msg::RelativeStateObservation message;
            message.header = target.header;
            message.header.frame_id = "world";
            message.sequence_number = sequence_++;
            message.observer_vehicle_id = vehicleId_;
            message.target_vehicle_id = "uav_" + std::to_string(targetIndex);
            message.sensor_id = vehicleId_ + "_relative_tracker";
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
            publisher_->publish(message);
        }
    }

    int vehicleCount_{};
    int ownIndex_{};
    std::string vehicleId_;
    double positionSigma_{};
    double velocitySigma_{};
    double maximumRange_{};
    double maximumSkew_{};
    double rateHz_{};
    uint64_t sequence_{};
    std::mt19937_64 generator_;
    std::normal_distribution<double> positionNoise_;
    std::normal_distribution<double> velocityNoise_;
    std::map<int, nav_msgs::msg::Odometry::ConstSharedPtr> latest_;
    std::vector<rclcpp::Subscription<nav_msgs::msg::Odometry>::SharedPtr> subscriptions_;
    rclcpp::Publisher<aeronet_state_msgs::msg::RelativeStateObservation>::SharedPtr publisher_;
    rclcpp::TimerBase::SharedPtr timer_;
};

}  // namespace aeronet_ros2

int main(int argc, char** argv) {
    rclcpp::init(argc, argv);
    rclcpp::spin(std::make_shared<aeronet_ros2::RelativeStateSensorNode>());
    rclcpp::shutdown();
    return 0;
}
