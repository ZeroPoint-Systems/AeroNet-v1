#!/usr/bin/env python3

import copy

import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Imu

from aerospace.sensors.imu_noise import IMUNoiseModel


class ImuSensorNode(Node):
    def __init__(self):
        super().__init__("aeronet_imu_sensor")
        self.sigma_gyro = float(self.declare_parameter("sigma_gyro_radps", 0.005).value)
        self.sigma_accel = float(self.declare_parameter("sigma_accel_mps2", 0.05).value)
        self.gyro_bias_walk = float(self.declare_parameter("gyro_bias_walk", 1e-4).value)
        self.accel_bias_walk = float(self.declare_parameter("accel_bias_walk", 5e-4).value)
        input_topic = self.declare_parameter("input_topic", "/aeronet/imu/ideal").value
        output_topic = self.declare_parameter("output_topic", "/aeronet/imu").value
        seed = int(self.declare_parameter("seed", 19).value)
        self.noise = IMUNoiseModel(
            self.sigma_gyro, self.sigma_accel, self.gyro_bias_walk,
            self.accel_bias_walk, seed,
        )
        self.publisher = self.create_publisher(Imu, output_topic, qos_profile_sensor_data)
        self.subscription = self.create_subscription(
            Imu, input_topic, self.on_imu, qos_profile_sensor_data
        )

    def on_imu(self, msg):
        stamp = float(msg.header.stamp.sec) + 1e-9 * float(msg.header.stamp.nanosec)
        omega = np.array([
            msg.angular_velocity.x, msg.angular_velocity.y, msg.angular_velocity.z
        ])
        acceleration = np.array([
            msg.linear_acceleration.x,
            msg.linear_acceleration.y,
            msg.linear_acceleration.z,
        ])
        try:
            omega, acceleration = self.noise.measure(stamp, omega, acceleration)
        except ValueError as error:
            self.get_logger().warning(str(error))
            return
        measured = copy.deepcopy(msg)
        measured.angular_velocity.x, measured.angular_velocity.y, measured.angular_velocity.z = omega
        (measured.linear_acceleration.x, measured.linear_acceleration.y,
         measured.linear_acceleration.z) = acceleration
        measured.orientation_covariance = [-1.0] + [0.0] * 8
        measured.angular_velocity_covariance = [0.0] * 9
        measured.linear_acceleration_covariance = [0.0] * 9
        for index in (0, 4, 8):
            measured.angular_velocity_covariance[index] = self.sigma_gyro**2
            measured.linear_acceleration_covariance[index] = self.sigma_accel**2
        self.publisher.publish(measured)


def main():
    rclpy.init()
    node = ImuSensorNode()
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
