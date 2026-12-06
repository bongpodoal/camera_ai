#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Publish a large RViz marker for the current vehicle pose."""

import math

import rclpy
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy
from std_msgs.msg import ColorRGBA
from tf2_ros import Buffer, TransformException, TransformListener
from visualization_msgs.msg import Marker, MarkerArray


class CurrentPoseMarker(Node):
    def __init__(self) -> None:
        super().__init__("current_pose_marker")

        self.declare_parameter("map_frame", "map")
        self.declare_parameter("base_frame", "base_link")
        self.declare_parameter("publish_hz", 5.0)
        self.map_frame = str(self.get_parameter("map_frame").value)
        self.base_frame = str(self.get_parameter("base_frame").value)

        qos = QoSProfile(
            depth=10,
            history=HistoryPolicy.KEEP_LAST,
            reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.TRANSIENT_LOCAL,
        )
        self.pub = self.create_publisher(MarkerArray, "/current_pose_marker", qos)
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)

        publish_hz = max(0.5, float(self.get_parameter("publish_hz").value))
        self.timer = self.create_timer(1.0 / publish_hz, self._timer_cb)
        self.get_logger().info(
            f"current pose marker publishing: {self.map_frame}->{self.base_frame}"
        )

    @staticmethod
    def _yaw_from_quat(q) -> float:
        siny_cosp = 2.0 * (q.w * q.z + q.x * q.y)
        cosy_cosp = 1.0 - 2.0 * (q.y * q.y + q.z * q.z)
        return math.atan2(siny_cosp, cosy_cosp)

    @staticmethod
    def _color(r: float, g: float, b: float, a: float = 1.0) -> ColorRGBA:
        c = ColorRGBA()
        c.r = float(r)
        c.g = float(g)
        c.b = float(b)
        c.a = float(a)
        return c

    def _timer_cb(self) -> None:
        try:
            tr = self.tf_buffer.lookup_transform(
                self.map_frame,
                self.base_frame,
                rclpy.time.Time(),
            )
        except TransformException:
            return

        x = float(tr.transform.translation.x)
        y = float(tr.transform.translation.y)
        yaw_deg = math.degrees(self._yaw_from_quat(tr.transform.rotation))
        stamp = self.get_clock().now().to_msg()

        arrow = Marker()
        arrow.header.frame_id = self.map_frame
        arrow.header.stamp = stamp
        arrow.ns = "current_pose"
        arrow.id = 1
        arrow.type = Marker.ARROW
        arrow.action = Marker.ADD
        arrow.pose.position.x = x
        arrow.pose.position.y = y
        arrow.pose.position.z = 0.25
        arrow.pose.orientation = tr.transform.rotation
        arrow.scale.x = 1.2
        arrow.scale.y = 0.28
        arrow.scale.z = 0.28
        arrow.color = self._color(0.0, 1.0, 0.25, 1.0)

        ring = Marker()
        ring.header.frame_id = self.map_frame
        ring.header.stamp = stamp
        ring.ns = "current_pose"
        ring.id = 2
        ring.type = Marker.CYLINDER
        ring.action = Marker.ADD
        ring.pose.position.x = x
        ring.pose.position.y = y
        ring.pose.position.z = 0.03
        ring.pose.orientation.w = 1.0
        ring.scale.x = 0.9
        ring.scale.y = 0.9
        ring.scale.z = 0.05
        ring.color = self._color(0.0, 0.65, 1.0, 0.45)

        label = Marker()
        label.header.frame_id = self.map_frame
        label.header.stamp = stamp
        label.ns = "current_pose"
        label.id = 3
        label.type = Marker.TEXT_VIEW_FACING
        label.action = Marker.ADD
        label.pose.position.x = x
        label.pose.position.y = y
        label.pose.position.z = 1.1
        label.pose.orientation.w = 1.0
        label.scale.z = 0.45
        label.color = self._color(0.0, 1.0, 0.25, 1.0)
        label.text = f"CURRENT POS\nx={x:.2f} y={y:.2f}\nyaw={yaw_deg:.0f} deg"

        self.pub.publish(MarkerArray(markers=[arrow, ring, label]))


def main(args=None) -> None:
    rclpy.init(args=args)
    node = CurrentPoseMarker()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
