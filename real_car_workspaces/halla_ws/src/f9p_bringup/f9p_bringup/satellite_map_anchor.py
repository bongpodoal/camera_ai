#!/usr/bin/env python3
"""Visualization-only geographic anchor for rviz_satellite.

Published NavSatFix is a FIXED, synthetic geographic reference tied to
ROS 'map' origin (first FUSED waypoint). It is NOT the live rover GPS fix.
The live rover fix remains /gps1/fix, consumed by waypoint_rviz_visualizer.

With an ENU-aligned 'map' RViz frame and fixed anchor at local (0,0), the
satellite tiles stay registered to the route while the vehicle moves.
"""
import csv
import math
import os

import rclpy
from ament_index_python.packages import get_package_share_directory
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from sensor_msgs.msg import NavSatFix, NavSatStatus


class SatelliteMapAnchor(Node):
    def __init__(self):
        super().__init__('satellite_map_anchor')
        default_path = os.path.join(
            get_package_share_directory('gps_waypoint_tracker_ros2'),
            'config', 'waypoints', 'fused_waypoints_3m.csv'
        )
        self.declare_parameter('csv_path', default_path)
        self.declare_parameter('anchor_topic', '/jigu/satellite/anchor_fix')
        path = os.path.expanduser(str(self.get_parameter('csv_path').value))
        self.latitude, self.longitude = self.read_first_waypoint(path)
        qos = QoSProfile(depth=1,
                         reliability=ReliabilityPolicy.RELIABLE,
                         durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.publisher = self.create_publisher(
            NavSatFix, str(self.get_parameter('anchor_topic').value), qos)
        self.timer = self.create_timer(1.0, self.publish_anchor)
        self.publish_anchor()
        self.get_logger().info(
            f'RViz satellite MAP ORIGIN: {self.latitude:.9f}, '
            f'{self.longitude:.9f} (from FUSED CSV; not live GPS)'
        )

    @staticmethod
    def read_first_waypoint(csv_path):
        with open(csv_path, newline='', encoding='utf-8-sig') as handle:
            reader = csv.DictReader(handle)
            if not reader.fieldnames:
                raise ValueError('Empty waypoint CSV')
            keys = {k.strip().lower(): k for k in reader.fieldnames}
            lat_key = keys.get('latitude') or keys.get('lat')
            lon_key = keys.get('longitude') or keys.get('lon')
            if not lat_key or not lon_key:
                raise ValueError('CSV requires latitude and longitude columns')
            for row in reader:
                try:
                    lat, lon = float(row[lat_key]), float(row[lon_key])
                except (TypeError, ValueError, KeyError):
                    continue
                if math.isfinite(lat) and math.isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180:
                    return lat, lon
        raise ValueError('No valid lat/lon in waypoint CSV')

    def publish_anchor(self):
        msg = NavSatFix()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = 'map'
        msg.status.status = NavSatStatus.STATUS_FIX
        msg.status.service = NavSatStatus.SERVICE_GPS
        msg.latitude = self.latitude
        msg.longitude = self.longitude
        msg.altitude = 0.0
        msg.position_covariance_type = NavSatFix.COVARIANCE_TYPE_UNKNOWN
        self.publisher.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    node = SatelliteMapAnchor()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()

if __name__ == '__main__':
    main()
