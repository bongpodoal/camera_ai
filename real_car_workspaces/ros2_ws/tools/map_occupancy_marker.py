#!/usr/bin/env python3
import argparse

import rclpy
from geometry_msgs.msg import Point
from nav_msgs.msg import OccupancyGrid
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, HistoryPolicy, QoSProfile, ReliabilityPolicy
from visualization_msgs.msg import Marker


class MapOccupancyMarker(Node):
    def __init__(self, map_topic: str, marker_topic: str, occupied_threshold: int, stride: int) -> None:
        super().__init__("map_occupancy_marker")
        self.marker_topic = marker_topic
        self.occupied_threshold = int(occupied_threshold)
        self.stride = max(1, int(stride))
        self.last_marker = None

        qos = QoSProfile(
            depth=1,
            history=HistoryPolicy.KEEP_LAST,
            reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.TRANSIENT_LOCAL,
        )
        self.pub = self.create_publisher(Marker, marker_topic, qos)
        self.create_subscription(OccupancyGrid, map_topic, self.map_cb, qos)
        self.create_timer(1.0, self.republish)
        self.get_logger().info(f"publishing occupied map marker: {map_topic} -> {marker_topic}")

    def map_cb(self, msg: OccupancyGrid) -> None:
        marker = Marker()
        marker.header = msg.header
        marker.ns = "occupied_map"
        marker.id = 1
        marker.type = Marker.CUBE_LIST
        marker.action = Marker.ADD
        marker.pose.orientation.w = 1.0
        marker.scale.x = msg.info.resolution * self.stride
        marker.scale.y = msg.info.resolution * self.stride
        marker.scale.z = 0.02
        marker.color.r = 0.08
        marker.color.g = 0.08
        marker.color.b = 0.08
        marker.color.a = 0.85

        width = msg.info.width
        height = msg.info.height
        res = msg.info.resolution
        origin_x = msg.info.origin.position.x
        origin_y = msg.info.origin.position.y

        for y in range(0, height, self.stride):
            row = y * width
            for x in range(0, width, self.stride):
                value = msg.data[row + x]
                if value < self.occupied_threshold:
                    continue
                marker.points.append(
                    Point(
                        x=origin_x + (x + 0.5) * res,
                        y=origin_y + (y + 0.5) * res,
                        z=0.0,
                    )
                )

        self.last_marker = marker
        self.pub.publish(marker)
        self.get_logger().info(f"map marker updated: occupied_cells={len(marker.points)}")

    def republish(self) -> None:
        if self.last_marker is None:
            return
        self.last_marker.header.stamp = self.get_clock().now().to_msg()
        self.pub.publish(self.last_marker)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--map-topic", default="/map")
    parser.add_argument("--marker-topic", default="/map_occupied_marker")
    parser.add_argument("--occupied-threshold", type=int, default=55)
    parser.add_argument("--stride", type=int, default=1)
    args = parser.parse_args()

    rclpy.init()
    node = MapOccupancyMarker(
        args.map_topic,
        args.marker_topic,
        args.occupied_threshold,
        args.stride,
    )
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
