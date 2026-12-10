#!/usr/bin/env python3

import numpy as np
import rclpy
from geometry_msgs.msg import PoseWithCovarianceStamped
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data

from aerospace.rigid_body.so3_se3 import exp_so3, quat_to_rotmat, rotmat_to_quat


class MocapSensorNode(Node):
    def __init__(self):
        super().__init__("aeronet_mocap_sensor")
        self.sigma_position = float(self.declare_parameter("sigma_position_m", 0.005).value)
        self.sigma_attitude = float(self.declare_parameter("sigma_attitude_rad", 0.005).value)
        seed = int(self.declare_parameter("seed", 17).value)
        truth_topic = self.declare_parameter("truth_topic", "/aeronet/odom").value
        measurement_topic = self.declare_parameter(
            "measurement_topic", "/aeronet/mocap/pose"
        ).value
        if (not np.isfinite(self.sigma_position) or self.sigma_position <= 0.0
                or not np.isfinite(self.sigma_attitude) or self.sigma_attitude <= 0.0):
            raise ValueError("MoCap measurement standard deviations must be positive")
        self.rng = np.random.default_rng(seed)
        self.publisher = self.create_publisher(
            PoseWithCovarianceStamped, measurement_topic, qos_profile_sensor_data
        )
        self.subscription = self.create_subscription(
            Odometry, truth_topic, self.on_truth, qos_profile_sensor_data
        )

    def on_truth(self, msg):
        out = PoseWithCovarianceStamped()
        out.header = msg.header
        out.header.frame_id = "world"
        truth_position = msg.pose.pose.position
        noise_position = self.rng.normal(0.0, self.sigma_position, size=3)
        out.pose.pose.position.x = truth_position.x + noise_position[0]
        out.pose.pose.position.y = truth_position.y + noise_position[1]
        out.pose.pose.position.z = truth_position.z + noise_position[2]

        q = msg.pose.pose.orientation
        q_truth = np.array([q.x, q.y, q.z, q.w], dtype=float)
        q_truth /= np.linalg.norm(q_truth)
        rotation = quat_to_rotmat(q_truth) @ exp_so3(
            self.rng.normal(0.0, self.sigma_attitude, size=3)
        )
        q_measured = rotmat_to_quat(rotation)
        (out.pose.pose.orientation.x, out.pose.pose.orientation.y,
         out.pose.pose.orientation.z, out.pose.pose.orientation.w) = q_measured
        covariance = np.zeros(36)
        covariance[0] = covariance[7] = covariance[14] = self.sigma_position**2
        covariance[21] = covariance[28] = covariance[35] = self.sigma_attitude**2
        out.pose.covariance = covariance.tolist()
        self.publisher.publish(out)


def main():
    rclpy.init()
    node = MocapSensorNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    except RuntimeError:
        if rclpy.ok():
            raise
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
