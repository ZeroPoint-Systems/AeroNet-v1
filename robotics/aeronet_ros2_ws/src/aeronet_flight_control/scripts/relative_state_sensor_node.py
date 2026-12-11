#!/usr/bin/env python3

import math

import numpy as np
import rclpy
from aeronet_state_msgs.msg import RelativeStateObservation
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data


class RelativeStateSensorNode(Node):
    """Simulated noisy relative tracker driven by Gazebo truth streams."""

    def __init__(self):
        super().__init__("aeronet_relative_state_sensor")
        self.vehicle_count = int(self.declare_parameter("vehicle_count", 4).value)
        self.vehicle_id = str(self.declare_parameter("vehicle_id", "uav_0").value)
        self.position_sigma = float(self.declare_parameter("position_sigma_m", 0.03).value)
        self.velocity_sigma = float(self.declare_parameter("velocity_sigma_mps", 0.10).value)
        self.max_range = float(self.declare_parameter("max_range_m", 30.0).value)
        self.max_skew = float(self.declare_parameter("max_state_skew_s", 0.025).value)
        self.rate_hz = float(self.declare_parameter("rate_hz", 20.0).value)
        self.seed = int(self.declare_parameter("seed", 3100).value)
        self.output_topic = str(self.declare_parameter(
            "output_topic", "relative_state_rx"
        ).value)
        if (self.vehicle_count < 2 or self.position_sigma <= 0.0 or
                self.velocity_sigma <= 0.0 or self.max_range <= 0.0 or
                self.max_skew <= 0.0 or self.rate_hz <= 0.0):
            raise ValueError("relative sensor parameters must be positive")
        self.vehicle_index = int(self.vehicle_id.removeprefix("uav_"))
        self.rng = np.random.default_rng(self.seed)
        self.latest = {}
        self.sequence = 0
        self.publisher = self.create_publisher(RelativeStateObservation, self.output_topic, 100)
        self._sensor_subscriptions = []
        for index in range(self.vehicle_count):
            self._sensor_subscriptions.append(self.create_subscription(
                Odometry, f"/uav_{index}/odom", self._callback_for(index),
                qos_profile_sensor_data
            ))
        self.timer = self.create_timer(1.0 / self.rate_hz, self.publish_observations)

    def _callback_for(self, vehicle_index):
        return lambda msg: self.latest.__setitem__(vehicle_index, msg)

    @staticmethod
    def _stamp_seconds(stamp):
        return float(stamp.sec) + 1e-9 * float(stamp.nanosec)

    @staticmethod
    def _position(odom):
        p = odom.pose.pose.position
        return np.array([p.x, p.y, p.z], dtype=float)

    @staticmethod
    def _velocity(odom):
        v = odom.twist.twist.linear
        return np.array([v.x, v.y, v.z], dtype=float)

    def publish_observations(self):
        own = self.latest.get(self.vehicle_index)
        if own is None:
            return
        own_stamp = self._stamp_seconds(own.header.stamp)
        own_position = self._position(own)
        own_velocity = self._velocity(own)
        for target_index, target in tuple(self.latest.items()):
            if target_index == self.vehicle_index:
                continue
            target_stamp = self._stamp_seconds(target.header.stamp)
            if abs(own_stamp - target_stamp) > self.max_skew:
                continue
            relative_position = self._position(target) - own_position
            distance = float(np.linalg.norm(relative_position))
            if not math.isfinite(distance) or distance > self.max_range:
                continue
            relative_velocity = self._velocity(target) - own_velocity
            measured_position = relative_position + self.rng.normal(
                0.0, self.position_sigma, size=3
            )
            measured_velocity = relative_velocity + self.rng.normal(
                0.0, self.velocity_sigma, size=3
            )
            message = RelativeStateObservation()
            message.header = target.header
            message.header.frame_id = "world"
            message.sequence_number = self.sequence
            self.sequence += 1
            message.observer_vehicle_id = self.vehicle_id
            message.target_vehicle_id = f"uav_{target_index}"
            message.sensor_id = f"{self.vehicle_id}_relative_tracker"
            message.valid = bool(np.all(np.isfinite(measured_position)) and
                                 np.all(np.isfinite(measured_velocity)))
            message.valid_for_s = 0.20
            message.data_age_s = 0.0
            (message.relative_position_enu_m.x,
             message.relative_position_enu_m.y,
             message.relative_position_enu_m.z) = map(float, measured_position)
            (message.relative_velocity_enu_mps.x,
             message.relative_velocity_enu_mps.y,
             message.relative_velocity_enu_mps.z) = map(float, measured_velocity)
            covariance = np.diag([self.position_sigma ** 2] * 3 +
                                 [self.velocity_sigma ** 2] * 3)
            message.covariance_position_velocity = covariance.reshape(-1).tolist()
            message.measurement_model = "ENU relative state; independent additive Gaussian noise"
            self.publisher.publish(message)


def main():
    rclpy.init()
    node = RelativeStateSensorNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
