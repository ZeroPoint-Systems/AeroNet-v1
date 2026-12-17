#include <Eigen/Dense>
#include <Eigen/Geometry>
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <map>
#include <memory>
#include <stdexcept>
#include <string>

#include "actuator_msgs/msg/actuators.hpp"
#include "geometry_msgs/msg/wrench_stamped.hpp"
#include "nav_msgs/msg/odometry.hpp"
#include "rclcpp/rclcpp.hpp"
#include "sensor_msgs/msg/imu.hpp"
#include "aeronet/control/multirotor_allocator.hpp"

namespace aeronet_ros2 {

inline Eigen::Vector3d vee_so3(const Eigen::Matrix3d& M) {
    return Eigen::Vector3d(
        0.5 * (M(2, 1) - M(1, 2)),
        0.5 * (M(0, 2) - M(2, 0)),
        0.5 * (M(1, 0) - M(0, 1)));
}

struct NeighbourState {
    Eigen::Vector3d p{Eigen::Vector3d::Zero()};
    Eigen::Vector3d v{Eigen::Vector3d::Zero()};
    double t_sent{0.0};
};

class Se3FlightControllerNode : public rclcpp::Node {
public:
    Se3FlightControllerNode() : Node("aeronet_se3_flight_controller") {
        const std::string namespace_name = get_namespace();
        const std::size_t namespace_separator = namespace_name.find_last_of('/');
        const std::string default_vehicle_id = namespace_separator == std::string::npos
            ? namespace_name : namespace_name.substr(namespace_separator + 1);
        vehicle_id_ = declare_parameter<std::string>("vehicle_id", default_vehicle_id);
        if (const char* directory = std::getenv("AERONET_CONTROLLER_TELEMETRY_DIR")) {
            const std::string path = std::string(directory) + "/" + vehicle_id_ + ".csv";
            controller_telemetry_.open(path, std::ios::out | std::ios::trunc);
            if (!controller_telemetry_) {
                throw std::runtime_error("cannot open controller telemetry: " + path);
            }
            controller_telemetry_
                << "simulation_time_s,wall_time_s,wall_cycle_s,vehicle,odom_age_s,imu_age_s,"
                << "position_x_m,position_y_m,position_z_m,velocity_x_mps,velocity_y_mps,velocity_z_mps,"
                << "reference_x_m,reference_y_m,reference_z_m,reference_velocity_x_mps,"
                << "reference_velocity_y_mps,reference_velocity_z_mps,acceleration_x_mps2,"
                << "acceleration_y_mps2,acceleration_z_mps2,attitude_error_x_rad,"
                << "attitude_error_y_rad,attitude_error_z_rad,angular_rate_x_radps,"
                << "angular_rate_y_radps,angular_rate_z_radps,force_x_n,force_y_n,force_z_n,"
                << "thrust_n,torque_x_nm,torque_y_nm,torque_z_nm,allocation_converged,"
                << "allocation_saturated,residual_norm,motor_0_radps,motor_1_radps,"
                << "motor_2_radps,motor_3_radps\n";
        }
        mass_ = declare_parameter<double>("mass", 0.792);
        wc_pos_ = declare_parameter<double>("wc_pos", 2.8);
        wc_att_ = declare_parameter<double>("wc_att", 14.0);
        rate_hz_ = declare_parameter<double>("rate_hz", 250.0);
        arm_xy_ = declare_parameter<double>("arm_xy", 0.15556);
        k_thrust_ = declare_parameter<double>("k_thrust", 8.54858e-06);
        c_torque_ = declare_parameter<double>("c_torque", 0.016);
        max_motor_rad_s_ = declare_parameter<double>("max_motor_rad_s", 1100.0);

        double ixx = declare_parameter<double>("ixx", 0.0030361626154343435);
        double iyy = declare_parameter<double>("iyy", 0.0026361626154343433);
        double izz = declare_parameter<double>("izz", 0.005347956544);
        inertia_ = Eigen::Vector3d(ixx, iyy, izz).asDiagonal();

        aeronet::vehicles::MultirotorParameters vehicle_parameters;
        vehicle_parameters.mass_kg = mass_;
        vehicle_parameters.gravity_m_s2 = 9.81;
        vehicle_parameters.inertia_kg_m2 = inertia_;
        const std::array<Eigen::Vector3d, 4> rotor_positions{
            Eigen::Vector3d(arm_xy_, -arm_xy_, 0.0),
            Eigen::Vector3d(-arm_xy_, arm_xy_, 0.0),
            Eigen::Vector3d(arm_xy_, arm_xy_, 0.0),
            Eigen::Vector3d(-arm_xy_, -arm_xy_, 0.0)};
        for (std::size_t i = 0; i < rotor_positions.size(); ++i) {
            vehicle_parameters.rotors.push_back({
                rotor_positions[i], i < 2 ? -1 : 1, k_thrust_,
                c_torque_ * k_thrust_, max_motor_rad_s_, 0.02, 0.02});
        }
        allocator_ = std::make_unique<aeronet::control::MultirotorAllocator>(
            vehicle_parameters);

        multi_agent_mode_ = declare_parameter<bool>("multi_agent_mode", false);
        enable_cbf_ = declare_parameter<bool>("enable_cbf", true);
        hover_z_ = declare_parameter<double>("hover_z", 1.20);
        goal_x_ = declare_parameter<double>("goal_x", 1.0);
        goal_y_ = declare_parameter<double>("goal_y", 0.5);
        r_safe_eff_ = declare_parameter<double>("r_safe_eff", 1.40);
        cbf_gain_ = declare_parameter<double>("cbf_gain", 2.5);
        state_timeout_s_ = declare_parameter<double>("state_timeout_s", 0.20);

        std::string odom_topic = declare_parameter<std::string>("odom_topic", "/aeronet/estimated_odom");
        std::string imu_topic = declare_parameter<std::string>("imu_topic", "/aeronet/imu");
        std::string motor_topic = declare_parameter<std::string>("motor_topic", "/aeronet/command/motor_speed");
        std::string wrench_topic = declare_parameter<std::string>("wrench_topic", "/aeronet/wrench_cmd");
        std::string rx_topic = declare_parameter<std::string>("local_rx_topic", "local_rx");

        kx_ = Eigen::Vector3d::Constant(mass_ * wc_pos_ * wc_pos_);
        kv_ = Eigen::Vector3d::Constant(2.0 * mass_ * 0.90 * wc_pos_);
        kR_ = inertia_.diagonal() * (wc_att_ * wc_att_);
        kOm_ = 2.0 * inertia_.diagonal() * 0.85 * wc_att_;

        odom_sub_ = create_subscription<nav_msgs::msg::Odometry>(
            odom_topic, 20,
            [this](const nav_msgs::msg::Odometry::SharedPtr msg) { on_odom(msg); });

        imu_sub_ = create_subscription<sensor_msgs::msg::Imu>(
            imu_topic, rclcpp::SensorDataQoS(),
            [this](const sensor_msgs::msg::Imu::SharedPtr msg) { on_imu(msg); });

        rx_sub_ = create_subscription<nav_msgs::msg::Odometry>(
            rx_topic, 40,
            [this](const nav_msgs::msg::Odometry::SharedPtr msg) { on_local_rx(msg); });

        motor_pub_ = create_publisher<actuator_msgs::msg::Actuators>(motor_topic, 20);
        wrench_pub_ = create_publisher<geometry_msgs::msg::WrenchStamped>(wrench_topic, 20);

        auto period = std::chrono::duration<double>(1.0 / std::max(10.0, rate_hz_));
        timer_ = create_timer(
            std::chrono::duration_cast<std::chrono::nanoseconds>(period),
            [this]() { control_loop(); });

        RCLCPP_INFO(
            get_logger(),
            "AeroNet SE(3) node ready (ns=%s, mass=%.3f, multi_agent=%s)",
            get_namespace(), mass_, multi_agent_mode_ ? "true" : "false");
    }

private:
    void on_odom(const nav_msgs::msg::Odometry::SharedPtr msg) {
        const rclcpp::Time state_stamp(msg->header.stamp, get_clock()->get_clock_type());
        if (has_odom_ && state_stamp <= last_odom_stamp_) {
            return;
        }
        p_ << msg->pose.pose.position.x, msg->pose.pose.position.y, msg->pose.pose.position.z;
        v_ << msg->twist.twist.linear.x, msg->twist.twist.linear.y, msg->twist.twist.linear.z;
        Eigen::Quaterniond q(
            msg->pose.pose.orientation.w,
            msg->pose.pose.orientation.x,
            msg->pose.pose.orientation.y,
            msg->pose.pose.orientation.z);
        R_ = q.normalized().toRotationMatrix();
        last_odom_stamp_ = state_stamp;
        if (!has_odom_) {
            p_start_ = p_;
            t_start_ = now();
            has_odom_ = true;
        }
    }

    void on_imu(const sensor_msgs::msg::Imu::SharedPtr msg) {
        const rclcpp::Time imu_stamp(msg->header.stamp, get_clock()->get_clock_type());
        if (has_imu_ && imu_stamp <= last_imu_stamp_) {
            return;
        }
        omega_ << msg->angular_velocity.x,
                  msg->angular_velocity.y,
                  msg->angular_velocity.z;
        last_imu_stamp_ = imu_stamp;
        has_imu_ = true;
    }

    void on_local_rx(const nav_msgs::msg::Odometry::SharedPtr msg) {
        const std::string target_id = msg->child_frame_id;
        if (target_id.empty() || target_id == vehicle_id_) {
            return;
        }
        NeighbourState st;
        st.p << msg->pose.pose.position.x, msg->pose.pose.position.y, msg->pose.pose.position.z;
        st.v << msg->twist.twist.linear.x, msg->twist.twist.linear.y, msg->twist.twist.linear.z;
        st.t_sent = msg->header.stamp.sec + 1e-9 * msg->header.stamp.nanosec;
        neighbours_[target_id] = st;
    }

    void trajectory_setpoint(double t_rel, Eigen::Vector3d& p_ref, Eigen::Vector3d& v_ref, Eigen::Vector3d& a_ref) const {
        if (!multi_agent_mode_) {
            if (t_rel < 3.0) {
                double s = std::clamp(t_rel / 3.0, 0.0, 1.0);
                double smooth = 3.0 * s * s - 2.0 * s * s * s;
                double ds = (6.0 * s - 6.0 * s * s) / 3.0;
                p_ref << 0.0, 0.0, 0.06 + 1.14 * smooth;
                v_ref << 0.0, 0.0, 1.14 * ds;
                a_ref.setZero();
            } else if (t_rel < 6.0) {
                p_ref << 0.0, 0.0, 1.20;
                v_ref.setZero();
                a_ref.setZero();
            } else if (t_rel < 10.0) {
                double s = std::clamp((t_rel - 6.0) / 4.0, 0.0, 1.0);
                double smooth = 3.0 * s * s - 2.0 * s * s * s;
                double ds = (6.0 * s - 6.0 * s * s) / 4.0;
                p_ref << goal_x_ * smooth, goal_y_ * smooth, 1.20;
                v_ref << goal_x_ * ds, goal_y_ * ds, 0.0;
                a_ref.setZero();
            } else {
                double s = std::clamp((t_rel - 10.0) / 4.0, 0.0, 1.0);
                double smooth = 3.0 * s * s - 2.0 * s * s * s;
                double ds = (6.0 * s - 6.0 * s * s) / 4.0;
                p_ref << goal_x_, goal_y_, 1.20 - 1.14 * smooth;
                v_ref << 0.0, 0.0, -1.14 * ds;
                a_ref.setZero();
            }
            return;
        }

        // Multi-agent corridor crossing: [0, 2.5s] takeoff to hover_z_, [2.5, 9.5s] cross to goal, [9.5, ...] hold
        if (t_rel < 2.5) {
            double s = std::clamp(t_rel / 2.5, 0.0, 1.0);
            double smooth = 3.0 * s * s - 2.0 * s * s * s;
            double ds = (6.0 * s - 6.0 * s * s) / 2.5;
            p_ref << p_start_.x(), p_start_.y(), p_start_.z() + (hover_z_ - p_start_.z()) * smooth;
            v_ref << 0.0, 0.0, (hover_z_ - p_start_.z()) * ds;
            a_ref.setZero();
        } else {
            double s = std::clamp((t_rel - 2.5) / 7.0, 0.0, 1.0);
            double smooth = 3.0 * s * s - 2.0 * s * s * s;
            double ds = (t_rel < 9.5) ? (6.0 * s - 6.0 * s * s) / 7.0 : 0.0;
            p_ref << p_start_.x() + (goal_x_ - p_start_.x()) * smooth,
                     p_start_.y() + (goal_y_ - p_start_.y()) * smooth,
                     hover_z_;
            v_ref << (goal_x_ - p_start_.x()) * ds, (goal_y_ - p_start_.y()) * ds, 0.0;
            a_ref.setZero();
        }
    }

    void control_loop() {
        if (!has_odom_ || !has_imu_) {
            return;
        }
        const auto current_time = now();
        if ((current_time - last_odom_stamp_).seconds() > state_timeout_s_
            || (current_time - last_imu_stamp_).seconds() > state_timeout_s_) {
            actuator_msgs::msg::Actuators stop_msg;
            stop_msg.header.stamp = current_time;
            stop_msg.velocity.assign(4, 0.0);
            motor_pub_->publish(stop_msg);
            return;
        }
        double t_rel = std::max(0.0, (now() - t_start_).seconds());
        Eigen::Vector3d p_ref, v_ref, a_ref;
        trajectory_setpoint(t_rel, p_ref, v_ref, a_ref);

        const Eigen::Vector3d e3(0.0, 0.0, 1.0);
        Eigen::Vector3d a_nom = (-kx_.cwiseProduct(p_ - p_ref) - kv_.cwiseProduct(v_ - v_ref)) / mass_ + a_ref;

        // Decentralised relative-velocity CBF + right-hand tangential curl using ONLY local_rx
        if (multi_agent_mode_ && enable_cbf_) {
            for (const auto& kv_n : neighbours_) {
                const auto& nb = kv_n.second;
                const double message_age = current_time.seconds() - nb.t_sent;
                if (!std::isfinite(message_age) || message_age < -0.02 ||
                    message_age > state_timeout_s_) {
                    continue;
                }
                Eigen::Vector3d dp = p_ - nb.p;
                Eigen::Vector3d dv = v_ - nb.v;
                double dist_xy = std::hypot(dp.x(), dp.y());
                dp.z() *= 0.25;
                dv.z() *= 0.25;
                double dist = dp.norm();
                if (dist > 1e-4 && dist < 2.2 * r_safe_eff_) {
                    double h = dist * dist - r_safe_eff_ * r_safe_eff_;
                    double h_dot = 2.0 * dp.dot(dv);
                    if (h_dot + cbf_gain_ * h < 0.0) {
                        double deficit = -(h_dot + cbf_gain_ * h) / (2.0 * dist + 1e-4);
                        double mag = std::clamp(deficit * 1.4, 0.0, 3.2);
                        Eigen::Vector3d n_rad = dp / dist;
                        // Tangential right-of-way curl in xy plane breaks head-on symmetry
                        Eigen::Vector3d n_tan = (dist_xy > 1e-4)
                            ? Eigen::Vector3d(-dp.y() / dist_xy, dp.x() / dist_xy, 0.0)
                            : Eigen::Vector3d(1.0, 0.0, 0.0);
                        Eigen::Vector3d a_rep = mag * (0.75 * n_rad + 0.65 * n_tan);
                        a_rep.z() = std::clamp(a_rep.z(), -0.6, 1.0);
                        a_nom += a_rep;
                    }
                }
            }
        }

        Eigen::Vector3d F_des = mass_ * (a_nom + 9.81 * e3);
        Eigen::Vector3d b3_des = (F_des.norm() > 1e-6) ? F_des.normalized() : e3;
        Eigen::Vector3d b1_c(1.0, 0.0, 0.0);
        Eigen::Vector3d b2_des = b3_des.cross(b1_c);
        if (b2_des.norm() < 1e-6) {
            b2_des = b3_des.cross(Eigen::Vector3d(0.0, 1.0, 0.0));
        }
        b2_des.normalize();
        Eigen::Vector3d b1_des = b2_des.cross(b3_des);

        Eigen::Matrix3d R_des;
        R_des.col(0) = b1_des;
        R_des.col(1) = b2_des;
        R_des.col(2) = b3_des;

        Eigen::Vector3d eR = 0.5 * vee_so3(R_des.transpose() * R_ - R_.transpose() * R_des);
        Eigen::Vector3d eOm = omega_;
        double thrust = std::max(0.0, F_des.dot(R_ * e3));
        Eigen::Vector3d torque =
            -kR_.cwiseProduct(eR) - kOm_.cwiseProduct(eOm) + omega_.cross(inertia_ * omega_);

        const auto allocation = allocator_->allocate({thrust, torque});
        if (controller_telemetry_) {
            const auto wall_now = std::chrono::steady_clock::now();
            const double wall_time = std::chrono::duration<double>(wall_now - wall_start_).count();
            const double wall_cycle = have_wall_cycle_
                ? std::chrono::duration<double>(wall_now - last_wall_cycle_).count() : 0.0;
            last_wall_cycle_ = wall_now;
            have_wall_cycle_ = true;
            controller_telemetry_ << std::setprecision(12) << current_time.seconds() << ','
                << wall_time << ',' << wall_cycle << ',' << vehicle_id_ << ','
                << (current_time - last_odom_stamp_).seconds() << ','
                << (current_time - last_imu_stamp_).seconds() << ','
                << p_.x() << ',' << p_.y() << ',' << p_.z() << ','
                << v_.x() << ',' << v_.y() << ',' << v_.z() << ','
                << p_ref.x() << ',' << p_ref.y() << ',' << p_ref.z() << ','
                << v_ref.x() << ',' << v_ref.y() << ',' << v_ref.z() << ','
                << a_nom.x() << ',' << a_nom.y() << ',' << a_nom.z() << ','
                << eR.x() << ',' << eR.y() << ',' << eR.z() << ','
                << eOm.x() << ',' << eOm.y() << ',' << eOm.z() << ','
                << F_des.x() << ',' << F_des.y() << ',' << F_des.z() << ','
                << thrust << ',' << torque.x() << ',' << torque.y() << ',' << torque.z() << ','
                << (allocation.converged ? 1 : 0) << ',' << (allocation.saturated ? 1 : 0) << ','
                << allocation.residual.norm();
            for (std::size_t i = 0; i < 4; ++i) {
                controller_telemetry_ << ',' << (i < allocation.motor_speeds_rad_s.size()
                    ? allocation.motor_speeds_rad_s[i] : 0.0);
            }
            controller_telemetry_ << '\n';
            if ((controller_telemetry_rows_++ % 100) == 0) controller_telemetry_.flush();
        }
        actuator_msgs::msg::Actuators act_msg;
        act_msg.header.stamp = now();
        if (!allocation.converged) {
            act_msg.velocity.assign(4, 0.0);
            motor_pub_->publish(act_msg);
            RCLCPP_WARN_THROTTLE(
                get_logger(), *get_clock(), 2000,
                "Native rotor allocation did not converge; zero motor command sent");
            return;
        }
        act_msg.velocity = allocation.motor_speeds_rad_s;
        if (allocation.saturated) {
            RCLCPP_WARN_THROTTLE(
                get_logger(), *get_clock(), 2000,
                "Native rotor allocation reached a speed bound; wrench residual %.4g N/Nm",
                allocation.residual.norm());
        }
        motor_pub_->publish(act_msg);

        geometry_msgs::msg::WrenchStamped out;
        out.header.stamp = now();
        out.header.frame_id = "base_link";
        out.wrench.force.x = 0.0;
        out.wrench.force.y = 0.0;
        out.wrench.force.z = thrust;
        out.wrench.torque.x = torque.x();
        out.wrench.torque.y = torque.y();
        out.wrench.torque.z = torque.z();
        wrench_pub_->publish(out);
    }

    std::string vehicle_id_;
    double mass_{0.792}, wc_pos_{2.8}, wc_att_{14.0}, rate_hz_{250.0};
    double arm_xy_{0.15556}, k_thrust_{8.54858e-06}, c_torque_{0.016}, max_motor_rad_s_{1100.0};
    bool multi_agent_mode_{false};
    bool enable_cbf_{true};
    double hover_z_{1.20}, goal_x_{1.0}, goal_y_{0.5}, r_safe_eff_{1.40}, cbf_gain_{2.5};
    double state_timeout_s_{0.20};

    Eigen::Matrix3d inertia_{Eigen::Matrix3d::Identity()};
    Eigen::Vector3d kx_, kv_, kR_, kOm_;
    Eigen::Vector3d p_{Eigen::Vector3d::Zero()}, p_start_{Eigen::Vector3d::Zero()};
    Eigen::Vector3d v_{Eigen::Vector3d::Zero()}, omega_{Eigen::Vector3d::Zero()};
    Eigen::Matrix3d R_{Eigen::Matrix3d::Identity()};
    std::map<std::string, NeighbourState> neighbours_;
    std::unique_ptr<aeronet::control::MultirotorAllocator> allocator_;
    std::ofstream controller_telemetry_;
    std::chrono::steady_clock::time_point wall_start_{std::chrono::steady_clock::now()};
    std::chrono::steady_clock::time_point last_wall_cycle_{};
    std::uint64_t controller_telemetry_rows_{0};
    bool have_wall_cycle_{false};
    rclcpp::Time t_start_;
    rclcpp::Time last_odom_stamp_;
    rclcpp::Time last_imu_stamp_;
    bool has_odom_{false};
    bool has_imu_{false};

    rclcpp::Subscription<nav_msgs::msg::Odometry>::SharedPtr odom_sub_;
    rclcpp::Subscription<sensor_msgs::msg::Imu>::SharedPtr imu_sub_;
    rclcpp::Subscription<nav_msgs::msg::Odometry>::SharedPtr rx_sub_;
    rclcpp::Publisher<actuator_msgs::msg::Actuators>::SharedPtr motor_pub_;
    rclcpp::Publisher<geometry_msgs::msg::WrenchStamped>::SharedPtr wrench_pub_;
    rclcpp::TimerBase::SharedPtr timer_;
};

}  // namespace aeronet_ros2

int main(int argc, char** argv) {
    rclcpp::init(argc, argv);
    rclcpp::spin(std::make_shared<aeronet_ros2::Se3FlightControllerNode>());
    rclcpp::shutdown();
    return 0;
}
