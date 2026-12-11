#!/usr/bin/env python3

import numpy as np
import rclpy
from collections import deque
from aeronet_state_msgs.msg import StateEstimate
from geometry_msgs.msg import PoseWithCovarianceStamped
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import FluidPressure, Imu

from aerospace.estimation.mekf_se3 import MultiplicativeEKF15
from aerospace.rigid_body.so3_se3 import quat_to_rotmat, rotmat_to_quat
from aerospace.sensors.barometer import TropospherePressure


class MekfStateEstimatorNode(Node):
    def __init__(self):
        super().__init__("aeronet_mekf_state_estimator")
        self.sigma_position = float(self.declare_parameter("sigma_position_m", 0.005).value)
        self.sigma_attitude = float(self.declare_parameter("sigma_attitude_rad", 0.005).value)
        self.sigma_gyro = float(self.declare_parameter("sigma_gyro_radps", 0.005).value)
        self.sigma_accel = float(self.declare_parameter("sigma_accel_mps2", 0.05).value)
        self.imu_topic = self.declare_parameter("imu_topic", "/aeronet/imu").value
        pose_topic = self.declare_parameter("pose_topic", "/aeronet/mocap/pose").value
        barometer_topic = self.declare_parameter(
            "barometer_topic", "/aeronet/barometer"
        ).value
        self.barometer_bias_walk = float(self.declare_parameter(
            "barometer_bias_random_walk_pa_per_sqrt_s", 0.05
        ).value)
        self.atmosphere = TropospherePressure(
            sea_level_pressure_pa=float(self.declare_parameter(
                "barometer_sea_level_pressure_pa", 101325.0
            ).value),
            sea_level_temperature_k=float(self.declare_parameter(
                "barometer_sea_level_temperature_k", 288.15
            ).value),
            pressure_scale=float(self.declare_parameter(
                "barometer_pressure_scale", 1.0
            ).value),
            pressure_variation_fraction=float(self.declare_parameter(
                "barometer_pressure_variation_fraction", 0.0
            ).value),
            pressure_period_s=float(self.declare_parameter(
                "barometer_pressure_period_s", 86400.0
            ).value),
        )
        output_topic = self.declare_parameter(
            "output_topic", "/aeronet/estimated_odom"
        ).value
        self.vehicle_id = str(self.declare_parameter(
            "vehicle_id", self.get_namespace().strip("/")
        ).value)
        self.state_estimate_topic = str(self.declare_parameter(
            "state_estimate_topic", "state_estimate"
        ).value)
        self.estimator_id = str(self.declare_parameter(
            "estimator_id", "mekf15_local"
        ).value)
        self.state_sequence = 0
        self.estimator = None
        self.last_imu_time = None
        self.last_pose_time = None
        self.pose_update_count = 0
        self.imu_received_count = 0
        self.imu_update_count = 0
        self.imu_nonmonotonic_count = 0
        self.imu_gap_skip_count = 0
        self.imu_max_dt_s = 0.0
        self.last_pose_innovation_m = 0.0
        self.last_innovation_log_time = -1.0
        self.pose_history = deque(maxlen=5)
        self.mocap_reset_threshold = float(self.declare_parameter(
            "mocap_reset_threshold_m", 0.25
        ).value)
        self.mocap_reset_consecutive = int(self.declare_parameter(
            "mocap_reset_consecutive", 3
        ).value)
        self.large_innovation_count = 0
        if (not np.isfinite(self.mocap_reset_threshold) or self.mocap_reset_threshold <= 0.0
                or self.mocap_reset_consecutive < 1):
            raise ValueError("MoCap reset threshold and count must be positive")
        self.latest_omega = np.zeros(3)
        self.latest_accel = np.zeros(3)
        self.publisher = self.create_publisher(Odometry, output_topic, 20)
        self.state_estimate_publisher = self.create_publisher(
            StateEstimate, self.state_estimate_topic, 20
        )
        self.imu_subscription = self.create_subscription(
            Imu, self.imu_topic, self.on_imu, qos_profile_sensor_data
        )
        self.pose_subscription = self.create_subscription(
            PoseWithCovarianceStamped, pose_topic, self.on_pose, qos_profile_sensor_data
        )
        self.barometer_subscription = self.create_subscription(
            FluidPressure, barometer_topic, self.on_barometer, qos_profile_sensor_data
        )

    @staticmethod
    def stamp_seconds(stamp):
        return float(stamp.sec) + 1e-9 * float(stamp.nanosec)

    def on_imu(self, msg):
        self.imu_received_count += 1
        omega = msg.angular_velocity
        accel = msg.linear_acceleration
        self.latest_omega = np.array([omega.x, omega.y, omega.z], dtype=float)
        self.latest_accel = np.array([accel.x, accel.y, accel.z], dtype=float)
        stamp = self.stamp_seconds(msg.header.stamp)
        if self.estimator is None:
            self.last_imu_time = stamp
            return
        if self.last_imu_time is None:
            self.last_imu_time = stamp
            return
        if stamp <= self.last_imu_time:
            self.imu_nonmonotonic_count += 1
            return
        dt = stamp - self.last_imu_time
        self.last_imu_time = stamp
        self.imu_max_dt_s = max(self.imu_max_dt_s, dt)
        if dt > 0.05:
            self.imu_gap_skip_count += 1
            return
        self.estimator.propagate_imu(
            self.latest_omega, self.latest_accel, dt,
            sigma_g=self.sigma_gyro, sigma_a=self.sigma_accel,
        )
        self.imu_update_count += 1
        self.publish_estimate(msg.header)

    def on_pose(self, msg):
        position = msg.pose.pose.position
        p = np.array([position.x, position.y, position.z], dtype=float)
        orientation = msg.pose.pose.orientation
        q = np.array([orientation.x, orientation.y, orientation.z, orientation.w], dtype=float)
        if not np.all(np.isfinite(p)) or not np.all(np.isfinite(q)) or np.linalg.norm(q) < 1e-9:
            self.get_logger().warning("Ignoring invalid MoCap measurement")
            return
        rotation = quat_to_rotmat(q / np.linalg.norm(q))
        stamp = self.stamp_seconds(msg.header.stamp)
        self.pose_history.append((stamp, p.copy()))
        if self.estimator is None:
            self.estimator = MultiplicativeEKF15(
                p0=p, v0=np.zeros(3), R0=rotation,
                barometer_bias_random_walk_pa_per_sqrt_s=self.barometer_bias_walk,
            )
        else:
            innovation_m = float(np.linalg.norm(p - self.estimator.p))
            previous_p = self.estimator.p.copy()
            self.last_pose_innovation_m = innovation_m
            self.large_innovation_count = (
                self.large_innovation_count + 1
                if innovation_m > self.mocap_reset_threshold else 0
            )
            if self.large_innovation_count >= self.mocap_reset_consecutive:
                velocity = self.estimator.v.copy()
                if len(self.pose_history) >= 2:
                    first_stamp, first_position = self.pose_history[0]
                    interval = stamp - first_stamp
                    if 0.02 <= interval <= 0.2:
                        measured_velocity = (p - first_position) / interval
                        if np.all(np.isfinite(measured_velocity)) and np.linalg.norm(measured_velocity) <= 30.0:
                            velocity = measured_velocity
                self.estimator.reset_navigation_state(
                    p, rotation, velocity, self.sigma_position, self.sigma_attitude,
                    sigma_v=0.25,
                )
                self.get_logger().warning(
                    f"Resetting divergent navigation state after {self.large_innovation_count} "
                    f"MoCap innovations above {self.mocap_reset_threshold:.3f} m "
                    f"(latest {innovation_m:.3f} m)"
                )
                self.large_innovation_count = 0
                self.last_innovation_log_time = stamp
            else:
                self.estimator.update_mocap_pose(
                    p, rotation, sigma_p=self.sigma_position,
                    sigma_rot=self.sigma_attitude,
                )
            if innovation_m > 0.25 and stamp - self.last_innovation_log_time >= 1.0:
                correction_m = float(np.linalg.norm(self.estimator.p - previous_p))
                age_s = max(0.0, self.get_clock().now().nanoseconds * 1e-9 - stamp)
                self.get_logger().warning(
                    f"Large MoCap innovation {innovation_m:.3f} m; position correction "
                    f"{correction_m:.3f} m, measurement age {age_s:.3f} s, "
                    f"position variance {np.diag(self.estimator.P)[:3].tolist()}"
                )
                self.last_innovation_log_time = stamp
            self.pose_update_count += 1
        self.last_pose_time = stamp
        self.publish_estimate(msg.header)

    def on_barometer(self, msg):
        if self.estimator is None:
            return
        pressure = float(msg.fluid_pressure)
        pressure_variance = float(msg.variance)
        time_s = self.stamp_seconds(msg.header.stamp)
        try:
            expected_pressure = self.atmosphere.pressure(self.estimator.p[2], time_s)
            pressure_gradient = self.atmosphere.pressure_gradient(
                self.estimator.p[2], time_s
            )
            self.estimator.update_barometric_pressure(
                pressure, expected_pressure, pressure_gradient, pressure_variance
            )
        except ValueError as error:
            self.get_logger().warning(f"Ignoring invalid barometer measurement: {error}")
            return
        self.publish_estimate(msg.header)

    def publish_estimate(self, header):
        if self.estimator is None:
            return
        msg = Odometry()
        msg.header = header
        msg.header.frame_id = "world"
        msg.child_frame_id = "base_link"
        msg.pose.pose.position.x = float(self.estimator.p[0])
        msg.pose.pose.position.y = float(self.estimator.p[1])
        msg.pose.pose.position.z = float(self.estimator.p[2])
        q = rotmat_to_quat(self.estimator.R)
        (msg.pose.pose.orientation.x, msg.pose.pose.orientation.y,
         msg.pose.pose.orientation.z, msg.pose.pose.orientation.w) = q
        msg.twist.twist.linear.x = float(self.estimator.v[0])
        msg.twist.twist.linear.y = float(self.estimator.v[1])
        msg.twist.twist.linear.z = float(self.estimator.v[2])
        msg.twist.twist.angular.x = float(self.latest_omega[0] - self.estimator.b_g[0])
        msg.twist.twist.angular.y = float(self.latest_omega[1] - self.estimator.b_g[1])
        msg.twist.twist.angular.z = float(self.latest_omega[2] - self.estimator.b_g[2])
        covariance = np.zeros((6, 6))
        state_indices = [0, 1, 2, 6, 7, 8]
        for i, source_i in enumerate(state_indices):
            for j, source_j in enumerate(state_indices):
                covariance[i, j] = self.estimator.P[source_i, source_j]
        msg.pose.covariance = covariance.reshape(-1).tolist()
        velocity_covariance = self.estimator.P[3:6, 3:6]
        msg.twist.covariance[:9] = velocity_covariance.reshape(-1).tolist()
        self.publisher.publish(msg)
        state = StateEstimate()
        state.header = msg.header
        state.sequence_number = self.state_sequence
        self.state_sequence += 1
        state.source_vehicle_id = self.vehicle_id
        state.target_vehicle_id = self.vehicle_id
        state.estimator_id = self.estimator_id
        state.estimate_kind = StateEstimate.OWN_STATE
        state.valid = bool(np.all(np.isfinite(self.estimator.P[:6, :6])))
        state.valid_for_s = 0.25
        state.data_age_s = 0.0
        state.position_enu_m.x = float(self.estimator.p[0])
        state.position_enu_m.y = float(self.estimator.p[1])
        state.position_enu_m.z = float(self.estimator.p[2])
        state.velocity_enu_mps.x = float(self.estimator.v[0])
        state.velocity_enu_mps.y = float(self.estimator.v[1])
        state.velocity_enu_mps.z = float(self.estimator.v[2])
        state.covariance_position_velocity = self.estimator.P[:6, :6].reshape(-1).tolist()
        state.provenance = ["imu", "mocap", "barometer"]
        state.source_estimator_ids = [self.estimator_id]
        self.state_estimate_publisher.publish(state)

    def log_stream_summary(self):
        self.get_logger().info(
            f"Estimator samples: IMU received={self.imu_received_count}, "
            f"integrated={self.imu_update_count}, non-monotonic="
            f"{self.imu_nonmonotonic_count}, gaps skipped={self.imu_gap_skip_count}, "
            f"maximum IMU dt={self.imu_max_dt_s:.6f} s, MoCap={self.pose_update_count}, "
            f"last MoCap time={self.last_pose_time}, last position innovation="
            f"{self.last_pose_innovation_m:.6f} m"
        )


def main():
    rclpy.init()
    node = MekfStateEstimatorNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    except RuntimeError:
        if rclpy.ok():
            raise
    finally:
        node.log_stream_summary()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
