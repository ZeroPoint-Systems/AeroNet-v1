#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <memory>
#include <optional>
#include <queue>
#include <random>
#include <string>
#include <utility>
#include <vector>

#include "aeronet_state_msgs/msg/state_estimate.hpp"
#include "rclcpp/rclcpp.hpp"
#include "rclcpp/serialization.hpp"
#include "rclcpp/serialized_message.hpp"

class NetworkEmulatorNode final : public rclcpp::Node {
    using StateEstimate = aeronet_state_msgs::msg::StateEstimate;

    struct PendingMessage {
        double due_time_s;
        std::size_t source;
        std::size_t target;
        std::size_t payload_bytes;
        StateEstimate message;
    };

    struct DueLater {
        bool operator()(const PendingMessage& left, const PendingMessage& right) const {
            return left.due_time_s > right.due_time_s;
        }
    };

public:
    NetworkEmulatorNode() : Node("aeronet_network_emulator") {
        agent_count_ = declare_parameter<int>("agent_count", 4);
        topology_ = declare_parameter<std::string>("topology", "ring");
        loss_probability_ = declare_parameter<double>("packet_loss_probability", 0.0);
        latency_s_ = 0.001 * declare_parameter<double>("latency_ms", 0.0);
        bandwidth_bytes_per_s_ = declare_parameter<double>("bandwidth_bytes_per_s", 0.0);
        partition_start_s_ = declare_parameter<double>("partition_start_s", -1.0);
        partition_duration_s_ = declare_parameter<double>("partition_duration_s", 0.0);
        publish_rate_hz_ = declare_parameter<double>("publish_rate_hz", 20.0);
        seed_ = declare_parameter<int>("seed", 7);
        telemetry_path_ = declare_parameter<std::string>("telemetry_path", "");
        queue_limit_ = declare_parameter<int>("queue_limit", 10000);

        if (agent_count_ < 2 || agent_count_ > 64 ||
            !(topology_ == "ring" || topology_ == "line" || topology_ == "star" ||
              topology_ == "fully_connected") ||
            !std::isfinite(loss_probability_) || loss_probability_ < 0.0 ||
            loss_probability_ > 1.0 || !std::isfinite(latency_s_) || latency_s_ < 0.0 ||
            !std::isfinite(bandwidth_bytes_per_s_) || bandwidth_bytes_per_s_ < 0.0 ||
            !std::isfinite(publish_rate_hz_) || publish_rate_hz_ <= 0.0 || queue_limit_ <= 0) {
            throw std::invalid_argument("invalid network emulator parameters");
        }

        rng_.seed(static_cast<std::mt19937::result_type>(seed_));
        token_bytes_.assign(agent_count_ * agent_count_, bandwidth_bytes_per_s_);
        token_update_time_.assign(agent_count_ * agent_count_, 0.0);
        latest_.resize(agent_count_);
        subscriptions_.reserve(agent_count_);
        publishers_.reserve(agent_count_);
        for (int i = 0; i < agent_count_; ++i) {
            const auto source = static_cast<std::size_t>(i);
            subscriptions_.push_back(create_subscription<StateEstimate>(
                "/uav_" + std::to_string(i) + "/state_estimate", 20,
                [this, source](StateEstimate::ConstSharedPtr message) {
                    if (message->valid && message->estimate_kind == StateEstimate::OWN_STATE &&
                        message->source_vehicle_id == "uav_" + std::to_string(source) &&
                        message->target_vehicle_id == message->source_vehicle_id) {
                        latest_[source] = *message;
                    }
                }));
            publishers_.push_back(create_publisher<StateEstimate>(
                "/uav_" + std::to_string(i) + "/remote_state_rx", 40));
        }

        if (!telemetry_path_.empty()) {
            telemetry_.open(telemetry_path_, std::ios::out | std::ios::trunc);
            if (!telemetry_) throw std::runtime_error("cannot open network telemetry output");
            telemetry_ << "time_sim_s,source,target,event,payload_bytes,latency_s,queue_depth\n";
        }

        timer_ = create_wall_timer(std::chrono::milliseconds(1), [this]() { on_tick(); });
        RCLCPP_INFO(get_logger(),
            "network emulator ready: agents=%d topology=%s loss=%.3f latency=%.3f ms bandwidth=%.1f B/s",
            agent_count_, topology_.c_str(), loss_probability_, latency_s_ * 1000.0,
            bandwidth_bytes_per_s_);
    }

private:
    std::size_t link_index(std::size_t source, std::size_t target) const {
        return source * static_cast<std::size_t>(agent_count_) + target;
    }

    bool linked(std::size_t source, std::size_t target) const {
        if (source == target) return false;
        if (topology_ == "fully_connected") return true;
        if (topology_ == "star") return source == 0 || target == 0;
        if (topology_ == "line") return source + 1 == target || target + 1 == source;
        const std::size_t n = static_cast<std::size_t>(agent_count_);
        const std::size_t distance = (source + n - target) % n;
        return distance == 1 || distance == n - 1;
    }

    std::size_t serialized_size(const StateEstimate& message) const {
        rclcpp::Serialization<StateEstimate> serializer;
        rclcpp::SerializedMessage serialized;
        serializer.serialize_message(&message, &serialized);
        return serialized.get_rcl_serialized_message().buffer_length;
    }

    void record(double time_s, std::size_t source, std::size_t target,
                const std::string& event, std::size_t bytes, double latency) {
        if (!telemetry_) return;
        telemetry_ << time_s << ',' << source << ',' << target << ',' << event << ','
                   << bytes << ',' << latency << ',' << pending_.size() << '\n';
    }

    bool bandwidth_allows(std::size_t source, std::size_t target,
                          std::size_t payload_bytes, double time_s) {
        if (bandwidth_bytes_per_s_ == 0.0) return true;
        const std::size_t index = link_index(source, target);
        const double elapsed = std::max(0.0, time_s - token_update_time_[index]);
        token_bytes_[index] = std::min(bandwidth_bytes_per_s_,
            token_bytes_[index] + elapsed * bandwidth_bytes_per_s_);
        token_update_time_[index] = time_s;
        if (static_cast<double>(payload_bytes) > token_bytes_[index]) return false;
        token_bytes_[index] -= static_cast<double>(payload_bytes);
        return true;
    }

    void schedule_messages(double time_s) {
        if (time_s < next_send_time_s_) return;
        const double interval = 1.0 / publish_rate_hz_;
        while (next_send_time_s_ <= time_s) next_send_time_s_ += interval;
        const bool partitioned = partition_start_s_ >= 0.0 &&
            time_s >= partition_start_s_ && time_s < partition_start_s_ + partition_duration_s_;

        for (std::size_t source = 0; source < latest_.size(); ++source) {
            if (!latest_[source]) continue;
            const std::size_t bytes = serialized_size(*latest_[source]);
            for (std::size_t target = 0; target < latest_.size(); ++target) {
                if (!linked(source, target)) continue;
                if (latest_[source]->target_vehicle_id != "uav_" + std::to_string(source)) {
                    record(time_s, source, target, "invalid_target_drop", bytes, latency_s_);
                    continue;
                }
                if (partitioned) {
                    record(time_s, source, target, "partition_drop", bytes, latency_s_);
                    continue;
                }
                if (uniform_(rng_) < loss_probability_) {
                    record(time_s, source, target, "random_loss", bytes, latency_s_);
                    continue;
                }
                if (!bandwidth_allows(source, target, bytes, time_s)) {
                    record(time_s, source, target, "bandwidth_drop", bytes, latency_s_);
                    continue;
                }
                if (pending_.size() >= static_cast<std::size_t>(queue_limit_)) {
                    record(time_s, source, target, "queue_drop", bytes, latency_s_);
                    continue;
                }
                StateEstimate outgoing = *latest_[source];
                outgoing.estimate_kind = StateEstimate::REMOTE_STATE;
                pending_.push(PendingMessage{time_s + latency_s_, source, target,
                                             bytes, std::move(outgoing)});
                record(time_s, source, target, "queued", bytes, latency_s_);
            }
        }
    }

    void deliver_messages(double time_s) {
        while (!pending_.empty() && pending_.top().due_time_s <= time_s) {
            auto packet = pending_.top();
            pending_.pop();
            const double source_time = static_cast<double>(packet.message.header.stamp.sec) +
                1e-9 * static_cast<double>(packet.message.header.stamp.nanosec);
            packet.message.data_age_s = std::max(0.0, time_s - source_time);
            publishers_[packet.target]->publish(packet.message);
            record(time_s, packet.source, packet.target, "delivered",
                   packet.payload_bytes, packet.due_time_s -
                       (packet.due_time_s - latency_s_));
        }
    }

    void on_tick() {
        const double time_s = now().seconds();
        if (!std::isfinite(time_s) || time_s < last_sim_time_s_) return;
        last_sim_time_s_ = time_s;
        schedule_messages(time_s);
        deliver_messages(time_s);
        if (telemetry_) telemetry_.flush();
    }

    int agent_count_{4};
    int seed_{7};
    int queue_limit_{10000};
    double loss_probability_{0.0};
    double latency_s_{0.0};
    double bandwidth_bytes_per_s_{0.0};
    double partition_start_s_{-1.0};
    double partition_duration_s_{0.0};
    double publish_rate_hz_{20.0};
    double next_send_time_s_{0.0};
    double last_sim_time_s_{-1.0};
    std::string topology_;
    std::string telemetry_path_;
    std::mt19937 rng_;
    std::uniform_real_distribution<double> uniform_{0.0, 1.0};
    std::vector<std::optional<StateEstimate>> latest_;
    std::vector<double> token_bytes_;
    std::vector<double> token_update_time_;
    std::vector<rclcpp::Subscription<StateEstimate>::SharedPtr> subscriptions_;
    std::vector<rclcpp::Publisher<StateEstimate>::SharedPtr> publishers_;
    std::priority_queue<PendingMessage, std::vector<PendingMessage>, DueLater> pending_;
    std::ofstream telemetry_;
    rclcpp::TimerBase::SharedPtr timer_;
};

int main(int argc, char** argv) {
    rclcpp::init(argc, argv);
    try {
        rclcpp::spin(std::make_shared<NetworkEmulatorNode>());
    } catch (const std::exception& error) {
        RCLCPP_FATAL(rclcpp::get_logger("aeronet_network_emulator"), "%s", error.what());
        rclcpp::shutdown();
        return 1;
    }
    rclcpp::shutdown();
    return 0;
}
