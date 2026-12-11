#!/usr/bin/env python3
"""ROS process-level check that same-target relative information changes CI output."""

import math
import os
import subprocess
import time
import unittest

import rclpy
from aeronet_state_msgs.msg import RelativeStateObservation, StateEstimate
from rclpy.node import Node


def set_vector(vector, xyz):
    vector.x, vector.y, vector.z = map(float, xyz)


def estimate(stamp, source, target, mean_x, variance, sequence):
    msg = StateEstimate()
    msg.header.stamp = stamp.to_msg()
    msg.header.frame_id = "world"
    msg.sequence_number = sequence
    msg.source_vehicle_id = source
    msg.target_vehicle_id = target
    msg.estimator_id = f"test_{source}"
    msg.estimate_kind = StateEstimate.OWN_STATE if source == target else StateEstimate.REMOTE_STATE
    msg.valid = True
    msg.valid_for_s = 1.0
    set_vector(msg.position_enu_m, (mean_x, 0.0, 0.0))
    set_vector(msg.velocity_enu_mps, (0.0, 0.0, 0.0))
    covariance = [0.0] * 36
    for index in range(6):
        covariance[index * 6 + index] = variance
    msg.covariance_position_velocity = covariance
    msg.provenance = ["process_level_test"]
    msg.source_estimator_ids = [msg.estimator_id]
    return msg


class RemoteStateCiIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ["ROS_DOMAIN_ID"] = "73"
        rclpy.init()
        cls.node = Node("aeronet_ci_process_test")
        cls.own_pub = cls.node.create_publisher(StateEstimate, "/uav_0/state_estimate", 10)
        cls.remote_pub = cls.node.create_publisher(StateEstimate, "/uav_0/remote_state_rx", 10)
        cls.relative_pub = cls.node.create_publisher(
            RelativeStateObservation, "/uav_0/relative_state_rx", 10
        )
        cls.received = []
        cls.sub = cls.node.create_subscription(
            StateEstimate, "/uav_0/fused_remote_estimate", cls.received.append, 20
        )
        env = dict(os.environ)
        env["ROS_DOMAIN_ID"] = "73"
        cls.process = subprocess.Popen([
            "ros2", "run", "aeronet_flight_control", "remote_state_ci_node",
            "--ros-args", "-r", "__ns:=/uav_0", "-p", "vehicle_id:=uav_0",
        ], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        cls.env = env
        deadline = time.monotonic() + 15.0
        while time.monotonic() < deadline:
            if cls.process.poll() is not None:
                output = cls.process.stdout.read()
                raise RuntimeError(f"CI node exited during startup: {output}")
            if cls.own_pub.get_subscription_count() >= 1:
                break
            rclpy.spin_once(cls.node, timeout_sec=0.1)
        else:
            raise RuntimeError("CI node did not create its subscriptions")

    @classmethod
    def tearDownClass(cls):
        if cls.process.poll() is None:
            cls.process.terminate()
            try:
                cls.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                cls.process.kill()
                cls.process.wait(timeout=5)
        cls.node.destroy_node()
        rclpy.shutdown()

    def publish_pair(self, target, frame="world", relative_frame=None,
                     own_frame="world", seq=1):
        now = self.node.get_clock().now()
        own = estimate(now, "uav_0", "uav_0", 0.0, 1.0, seq)
        own.header.frame_id = own_frame
        remote = estimate(now, target, target, 0.0, 4.0, seq)
        remote.estimate_kind = StateEstimate.REMOTE_STATE
        remote.header.frame_id = frame
        observation = RelativeStateObservation()
        observation.header = own.header
        observation.header.frame_id = relative_frame or frame
        observation.sequence_number = seq
        observation.observer_vehicle_id = "uav_0"
        observation.target_vehicle_id = target
        observation.sensor_id = "independent_relative_test_sensor"
        observation.valid = True
        observation.valid_for_s = 1.0
        set_vector(observation.relative_position_enu_m, (10.0, 0.0, 0.0))
        set_vector(observation.relative_velocity_enu_mps, (0.0, 0.0, 0.0))
        covariance = [0.0] * 36
        for index in range(6):
            covariance[index * 6 + index] = 0.04
        observation.covariance_position_velocity = covariance
        observation.measurement_model = "independent additive Gaussian noise"
        self.node.get_logger().info(f"publishing test pair for {target}")
        for _ in range(4):
            self.own_pub.publish(own)
            self.remote_pub.publish(remote)
            self.relative_pub.publish(observation)
            rclpy.spin_once(self.node, timeout_sec=0.1)

    def test_relative_information_changes_same_target_estimate(self):
        self.publish_pair("uav_1", seq=11)
        result = next((item for item in reversed(self.received)
                       if item.target_vehicle_id == "uav_1"), None)
        self.assertIsNotNone(result, "fused estimate was not published")
        self.assertEqual(result.estimate_kind, StateEstimate.FUSED_STATE)
        self.assertEqual(result.source_vehicle_id, "uav_0")
        self.assertGreaterEqual(result.data_age_s, 0.0)
        self.assertLess(result.data_age_s, result.valid_for_s)
        self.assertGreater(result.position_enu_m.x, 1.0)
        self.assertTrue(all(math.isfinite(value) for value in result.covariance_position_velocity))
        self.assertTrue(any("covariance_intersection" in item for item in result.provenance))

    def test_incompatible_frames_are_not_fused(self):
        start = len(self.received)
        self.publish_pair("uav_2", frame="world", relative_frame="unrelated_frame", seq=22)
        self.assertFalse(any(item.target_vehicle_id == "uav_2"
                             for item in self.received[start:]))

    def test_noncanonical_frame_is_not_fused(self):
        start = len(self.received)
        self.publish_pair("uav_3", frame="map", relative_frame="map",
                          own_frame="map", seq=33)
        self.assertFalse(any(item.target_vehicle_id == "uav_3"
                             for item in self.received[start:]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
