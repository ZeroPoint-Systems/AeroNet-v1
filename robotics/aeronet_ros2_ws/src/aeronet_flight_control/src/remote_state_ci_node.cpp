#include <Eigen/Cholesky>
#include <Eigen/Eigenvalues>
#include <Eigen/Core>

#include <algorithm>
#include <array>
#include <cmath>
#include <map>
#include <memory>
#include <optional>
#include <set>
#include <stdexcept>
#include <string>
#include <tuple>
#include <utility>

#include "aeronet/estimation/covariance_intersection.hpp"
#include "aeronet_state_msgs/msg/relative_state_observation.hpp"
#include "aeronet_state_msgs/msg/state_estimate.hpp"
#include "nav_msgs/msg/odometry.hpp"
#include "rclcpp/rclcpp.hpp"

namespace aeronet_ros2 {
using StateEstimate = aeronet_state_msgs::msg::StateEstimate;
using RelativeObservation = aeronet_state_msgs::msg::RelativeStateObservation;
using GaussianState = aeronet::estimation::GaussianState6d;

class RemoteStateCiNode final : public rclcpp::Node {
public:
    RemoteStateCiNode() : Node("aeronet_remote_state_ci") {
        vehicle_id_ = declare_parameter<std::string>("vehicle_id", get_namespace());
        own_topic_ = declare_parameter<std::string>("own_state_topic", "state_estimate");
        remote_topic_ = declare_parameter<std::string>("remote_state_topic", "remote_state_rx");
        relative_topic_ = declare_parameter<std::string>("relative_observation_topic", "relative_state_rx");
        fused_topic_ = declare_parameter<std::string>("fused_state_topic", "fused_remote_estimate");
        control_topic_ = declare_parameter<std::string>("control_remote_topic", "local_rx");
        frame_id_ = declare_parameter<std::string>("expected_frame_id", "world");
        max_pair_skew_s_ = declare_parameter<double>("max_pair_skew_s", 0.05);
        max_source_age_s_ = declare_parameter<double>("max_source_age_s", 0.5);
        acceleration_spectral_density_ = declare_parameter<double>("acceleration_spectral_density", 0.25);
        covariance_floor_ = declare_parameter<double>("covariance_floor", 1e-9);

        if (vehicle_id_.empty() || frame_id_.empty() || max_pair_skew_s_ <= 0.0 || max_source_age_s_ <= 0.0 ||
            acceleration_spectral_density_ < 0.0 || covariance_floor_ <= 0.0) {
            throw std::invalid_argument("invalid remote-state fusion configuration");
        }
        own_sub_ = create_subscription<StateEstimate>(own_topic_, 20,
            [this](StateEstimate::ConstSharedPtr msg) { on_own_state(*msg); });
        remote_sub_ = create_subscription<StateEstimate>(remote_topic_, 100,
            [this](StateEstimate::ConstSharedPtr msg) { on_remote_state(*msg); });
        relative_sub_ = create_subscription<RelativeObservation>(relative_topic_, 100,
            [this](RelativeObservation::ConstSharedPtr msg) { on_relative_observation(*msg); });
        fused_pub_ = create_publisher<StateEstimate>(fused_topic_, 40);
        control_pub_ = create_publisher<nav_msgs::msg::Odometry>(control_topic_, 40);
        RCLCPP_INFO(get_logger(), "same-target CI receiver ready for vehicle %s", vehicle_id_.c_str());
    }

private:
    static double stamp_seconds(const builtin_interfaces::msg::Time& stamp) {
        return static_cast<double>(stamp.sec) + 1e-9 * static_cast<double>(stamp.nanosec);
    }

    static Eigen::Vector3d vector3(const geometry_msgs::msg::Vector3& v) {
        return {v.x, v.y, v.z};
    }

    static void set_vector3(geometry_msgs::msg::Vector3& out, const Eigen::Vector3d& v) {
        out.x = v.x(); out.y = v.y(); out.z = v.z();
    }

    Eigen::Matrix<double, 6, 6> covariance_from(const std::array<double, 36>& data) const {
        Eigen::Matrix<double, 6, 6> covariance;
        for (Eigen::Index r = 0; r < 6; ++r)
            for (Eigen::Index c = 0; c < 6; ++c)
                covariance(r, c) = data[static_cast<std::size_t>(r * 6 + c)];
        return covariance;
    }

    void write_covariance(std::array<double, 36>& out,
                          const Eigen::Matrix<double, 6, 6>& covariance) const {
        for (Eigen::Index r = 0; r < 6; ++r)
            for (Eigen::Index c = 0; c < 6; ++c)
                out[static_cast<std::size_t>(r * 6 + c)] = covariance(r, c);
    }

    bool validate_message(const StateEstimate& msg, const std::string& expected_target) const {
        if (!msg.valid || msg.target_vehicle_id != expected_target ||
            msg.target_vehicle_id.empty() || msg.source_vehicle_id.empty() ||
            msg.header.frame_id != frame_id_ || !std::isfinite(msg.valid_for_s) || msg.valid_for_s <= 0.0 ||
            !std::isfinite(msg.data_age_s) || msg.data_age_s < 0.0) {
            return false;
        }
        const double age = (now() - rclcpp::Time(msg.header.stamp)).seconds();
        return std::isfinite(age) && age >= -0.02 &&
            std::max(msg.data_age_s, age) <= std::min(max_source_age_s_, msg.valid_for_s);
    }

    Eigen::Matrix<double, 6, 6> regularise_covariance(
        const Eigen::Matrix<double, 6, 6>& input) const {
        if (!input.allFinite() || (input - input.transpose()).norm() > 1e-7)
            throw std::invalid_argument("covariance is non-finite or asymmetric");
        const Eigen::Matrix<double, 6, 6> symmetric = 0.5 * (input + input.transpose());
        Eigen::SelfAdjointEigenSolver<Eigen::Matrix<double, 6, 6>> eig(symmetric);
        if (eig.info() != Eigen::Success || eig.eigenvalues().minCoeff() < -1e-7)
            throw std::invalid_argument("covariance is not positive semidefinite");
        const auto values = eig.eigenvalues().cwiseMax(covariance_floor_);
        return eig.eigenvectors() * values.asDiagonal() * eig.eigenvectors().transpose();
    }

    Eigen::Matrix<double, 6, 6> propagate_covariance(
        const Eigen::Matrix<double, 6, 6>& covariance, double dt) const {
        Eigen::Matrix<double, 6, 6> transition = Eigen::Matrix<double, 6, 6>::Identity();
        transition.block<3, 3>(0, 3) = dt * Eigen::Matrix3d::Identity();
        const double elapsed = std::abs(dt);
        const double q = acceleration_spectral_density_;
        Eigen::Matrix<double, 6, 6> process = Eigen::Matrix<double, 6, 6>::Zero();
        process.block<3, 3>(0, 0) = (q * elapsed * elapsed * elapsed / 3.0) * Eigen::Matrix3d::Identity();
        process.block<3, 3>(0, 3) = (q * dt * elapsed / 2.0) * Eigen::Matrix3d::Identity();
        process.block<3, 3>(3, 0) = process.block<3, 3>(0, 3).transpose();
        process.block<3, 3>(3, 3) = (q * elapsed) * Eigen::Matrix3d::Identity();
        return regularise_covariance(transition * covariance * transition.transpose() + process);
    }

    GaussianState state_from(const StateEstimate& msg) const {
        GaussianState result;
        result.mean << vector3(msg.position_enu_m), vector3(msg.velocity_enu_mps);
        result.covariance = regularise_covariance(covariance_from(msg.covariance_position_velocity));
        return result;
    }

    void on_own_state(const StateEstimate& msg) {
        if (!msg.valid || msg.estimate_kind != StateEstimate::OWN_STATE ||
            msg.target_vehicle_id != vehicle_id_ || msg.source_vehicle_id != vehicle_id_ ||
            msg.header.frame_id != frame_id_ || !std::isfinite(msg.data_age_s) ||
            msg.data_age_s < 0.0 || !std::isfinite(msg.valid_for_s) || msg.valid_for_s <= 0.0) return;
        own_state_ = msg;
        for (const auto& [target, remote] : remote_states_) attempt_fusion(target, remote);
    }

    void on_remote_state(const StateEstimate& msg) {
        if (msg.target_vehicle_id == vehicle_id_ || msg.source_vehicle_id != msg.target_vehicle_id ||
            !validate_message(msg, msg.target_vehicle_id)) return;
        const auto rel = relative_states_.find(msg.target_vehicle_id);
        if (rel == relative_states_.end()) {
            publish_direct_remote(msg);
        }
        remote_states_[msg.target_vehicle_id] = msg;
        attempt_fusion(msg.target_vehicle_id, msg);
    }

    void on_relative_observation(const RelativeObservation& msg) {
        if (!msg.valid || msg.observer_vehicle_id != vehicle_id_ ||
            msg.target_vehicle_id.empty() || msg.target_vehicle_id == vehicle_id_ ||
            msg.header.frame_id != frame_id_) return;
        const double age = (now() - rclcpp::Time(msg.header.stamp)).seconds();
        if (!std::isfinite(age) || age < -0.02 || !std::isfinite(msg.data_age_s) ||
            msg.data_age_s < 0.0 ||
            std::max(msg.data_age_s, age) > std::min(max_source_age_s_, msg.valid_for_s)) return;
        relative_states_[msg.target_vehicle_id] = msg;
        const auto direct = remote_states_.find(msg.target_vehicle_id);
        if (direct != remote_states_.end()) attempt_fusion(msg.target_vehicle_id, direct->second);
    }

    void publish_direct_remote(const StateEstimate& msg) {
        nav_msgs::msg::Odometry odom;
        odom.header = msg.header;
        odom.child_frame_id = msg.target_vehicle_id;
        odom.pose.pose.position.x = msg.position_enu_m.x;
        odom.pose.pose.position.y = msg.position_enu_m.y;
        odom.pose.pose.position.z = msg.position_enu_m.z;
        odom.pose.pose.orientation.w = 1.0;
        set_vector3(odom.twist.twist.linear, vector3(msg.velocity_enu_mps));
        for (std::size_t r = 0; r < 3; ++r) {
            for (std::size_t c = 0; c < 3; ++c) {
                odom.pose.covariance[r * 6 + c] = msg.covariance_position_velocity[r * 6 + c];
                odom.twist.covariance[r * 6 + c] =
                    msg.covariance_position_velocity[(r + 3) * 6 + (c + 3)];
            }
        }
        control_pub_->publish(odom);
    }

    void attempt_fusion(const std::string& target, const StateEstimate& direct) {
        if (!own_state_) return;
        const auto rel_it = relative_states_.find(target);
        if (rel_it == relative_states_.end()) return;
        const auto& observation = rel_it->second;
        if (!validate_message(direct, target) || observation.target_vehicle_id != target ||
            direct.header.frame_id != own_state_->header.frame_id ||
            direct.header.frame_id != observation.header.frame_id ||
            own_state_->target_vehicle_id != vehicle_id_) return;

        const double own_time = stamp_seconds(own_state_->header.stamp);
        const double rel_time = stamp_seconds(observation.header.stamp);
        const double direct_time = stamp_seconds(direct.header.stamp);
        const double own_age = (now() - rclcpp::Time(own_state_->header.stamp)).seconds();
        if (!std::isfinite(own_age) || own_age < -0.02 ||
            std::max(own_state_->data_age_s, own_age) >
                std::min(max_source_age_s_, own_state_->valid_for_s)) return;
        if (std::abs(own_time - rel_time) > max_pair_skew_s_) return;
        const auto key = std::make_tuple(target, direct.sequence_number,
                                         observation.sequence_number,
                                         own_state_->sequence_number);
        if (fused_keys_.count(key)) return;

        try {
            GaussianState ego = state_from(*own_state_);
            const double ego_dt = rel_time - own_time;
            ego.mean.head<3>() += ego.mean.tail<3>() * ego_dt;
            ego.covariance = propagate_covariance(ego.covariance, ego_dt);

            GaussianState relative;
            relative.mean << vector3(observation.relative_position_enu_m),
                             vector3(observation.relative_velocity_enu_mps);
            relative.covariance = regularise_covariance(
                covariance_from(observation.covariance_position_velocity));
            GaussianState locally_observed_target;
            locally_observed_target.mean = ego.mean + relative.mean;
            locally_observed_target.covariance = regularise_covariance(
                ego.covariance + relative.covariance);
            const double target_dt = direct_time - rel_time;
            locally_observed_target.mean.head<3>() +=
                locally_observed_target.mean.tail<3>() * target_dt;
            locally_observed_target.covariance = propagate_covariance(
                locally_observed_target.covariance, target_dt);

            const auto fused = aeronet::estimation::covariance_intersection(
                state_from(direct), locally_observed_target, 200);
            StateEstimate result = direct;
            result.sequence_number = fusion_sequence_++;
            result.header.stamp = direct.header.stamp;
            result.source_vehicle_id = vehicle_id_;
            result.estimate_kind = StateEstimate::FUSED_STATE;
            result.estimator_id = "aeronet_ci_same_target_v1";
            result.valid = true;
            result.valid_for_s = std::min(direct.valid_for_s, observation.valid_for_s);
            result.data_age_s = std::max(0.0,
                (now() - rclcpp::Time(result.header.stamp)).seconds());
            result.position_enu_m.x = fused.estimate.mean(0);
            result.position_enu_m.y = fused.estimate.mean(1);
            result.position_enu_m.z = fused.estimate.mean(2);
            result.velocity_enu_mps.x = fused.estimate.mean(3);
            result.velocity_enu_mps.y = fused.estimate.mean(4);
            result.velocity_enu_mps.z = fused.estimate.mean(5);
            write_covariance(result.covariance_position_velocity, fused.estimate.covariance);
            result.provenance.push_back("relative_observation:" + observation.sensor_id);
            result.provenance.push_back("covariance_intersection:weight_remote=" +
                                        std::to_string(fused.weight_first));
            result.source_estimator_ids.push_back(observation.sensor_id);
            fused_pub_->publish(result);
            fused_keys_.insert(key);
            if (fused_keys_.size() > 50000) fused_keys_.clear();

            nav_msgs::msg::Odometry odom;
            odom.header = result.header;
            odom.child_frame_id = target;
            odom.pose.pose.position.x = result.position_enu_m.x;
            odom.pose.pose.position.y = result.position_enu_m.y;
            odom.pose.pose.position.z = result.position_enu_m.z;
            odom.pose.pose.orientation.w = 1.0;
            odom.twist.twist.linear.x = result.velocity_enu_mps.x;
            odom.twist.twist.linear.y = result.velocity_enu_mps.y;
            odom.twist.twist.linear.z = result.velocity_enu_mps.z;
            for (std::size_t r = 0; r < 3; ++r) {
                for (std::size_t c = 0; c < 3; ++c) {
                    odom.pose.covariance[r * 6 + c] =
                        result.covariance_position_velocity[r * 6 + c];
                    odom.twist.covariance[r * 6 + c] =
                        result.covariance_position_velocity[(r + 3) * 6 + (c + 3)];
                }
            }
            control_pub_->publish(odom);
            RCLCPP_DEBUG(get_logger(), "CI fused target %s at remote weight %.3f",
                         target.c_str(), fused.weight_first);
        } catch (const std::exception& error) {
            RCLCPP_WARN_THROTTLE(get_logger(), *get_clock(), 5000,
                "CI rejected target %s: %s", target.c_str(), error.what());
        }
    }

    std::string vehicle_id_, frame_id_, own_topic_, remote_topic_, relative_topic_, fused_topic_, control_topic_;
    double max_pair_skew_s_{0.05}, max_source_age_s_{0.5};
    double acceleration_spectral_density_{0.25}, covariance_floor_{1e-9};
    std::uint64_t fusion_sequence_{0};
    std::optional<StateEstimate> own_state_;
    std::map<std::string, StateEstimate> remote_states_;
    std::map<std::string, RelativeObservation> relative_states_;
    std::set<std::tuple<std::string, std::uint64_t, std::uint64_t, std::uint64_t>> fused_keys_;
    rclcpp::Subscription<StateEstimate>::SharedPtr own_sub_, remote_sub_;
    rclcpp::Subscription<RelativeObservation>::SharedPtr relative_sub_;
    rclcpp::Publisher<StateEstimate>::SharedPtr fused_pub_;
    rclcpp::Publisher<nav_msgs::msg::Odometry>::SharedPtr control_pub_;
};
}  // namespace aeronet_ros2

int main(int argc, char** argv) {
    rclcpp::init(argc, argv);
    try { rclcpp::spin(std::make_shared<aeronet_ros2::RemoteStateCiNode>()); }
    catch (const std::exception& error) {
        RCLCPP_FATAL(rclcpp::get_logger("aeronet_remote_state_ci"), "%s", error.what());
        rclcpp::shutdown(); return 1;
    }
    rclcpp::shutdown();
    return 0;
}
