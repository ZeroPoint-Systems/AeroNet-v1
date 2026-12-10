#!/usr/bin/env python3

import rclpy
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import FluidPressure

from aerospace.sensors.barometer import BarometerSensor, TropospherePressure


class BarometerSensorNode(Node):
    def __init__(self):
        super().__init__("aeronet_barometer_sensor")
        self.noise_std = float(self.declare_parameter("pressure_noise_std_pa", 1.5).value)
        self.bias_walk = float(
            self.declare_parameter("bias_random_walk_pa_per_sqrt_s", 0.05).value
        )
        seed = int(self.declare_parameter("seed", 23).value)
        self.truth_topic = self.declare_parameter("truth_topic", "/aeronet/odom").value
        self.measurement_topic = self.declare_parameter(
            "measurement_topic", "/aeronet/barometer"
        ).value
        profile = TropospherePressure(
            sea_level_pressure_pa=float(
                self.declare_parameter("sea_level_pressure_pa", 101325.0).value
            ),
            sea_level_temperature_k=float(
                self.declare_parameter("sea_level_temperature_k", 288.15).value
            ),
            pressure_scale=float(self.declare_parameter("pressure_scale", 1.0).value),
            pressure_variation_fraction=float(
                self.declare_parameter("pressure_variation_fraction", 0.0).value
            ),
            pressure_period_s=float(
                self.declare_parameter("pressure_period_s", 86400.0).value
            ),
        )
        self.profile = profile
        self.sensor = BarometerSensor(self.noise_std, self.bias_walk, seed)
        self.publisher = self.create_publisher(
            FluidPressure, self.measurement_topic, qos_profile_sensor_data
        )
        self.subscription = self.create_subscription(
            Odometry, self.truth_topic, self.on_truth, qos_profile_sensor_data
        )

    @staticmethod
    def stamp_seconds(stamp):
        return float(stamp.sec) + 1e-9 * float(stamp.nanosec)

    def on_truth(self, msg):
        altitude = float(msg.pose.pose.position.z)
        time_s = self.stamp_seconds(msg.header.stamp)
        try:
            ambient = self.profile.pressure(altitude, time_s)
            reading = self.sensor.measure(time_s, ambient)
        except (ValueError, RuntimeError) as error:
            self.get_logger().warning(f"Ignoring barometer sample: {error}")
            return
        out = FluidPressure()
        out.header = msg.header
        out.header.frame_id = "barometer_link"
        out.fluid_pressure = reading.pressure_pa
        out.variance = reading.variance_pa2
        self.publisher.publish(out)


def main():
    rclpy.init()
    node = BarometerSensorNode()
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
