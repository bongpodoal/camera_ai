#!/usr/bin/env python3
"""Click a FUSED waypoint in RViz and externally gate GPS->CAN commands.

This *does not* replace/modify the Pure Pursuit or C0..C3 producer.

The clicked location on /clicked_point (or /goal_pose) is snapped to a
known FUSED waypoint.  The existing /fma/source/waypoint is passed through
unchanged while the selected destination is forward and the live position and
RTK are fresh.  Otherwise CAN 0x321 is sent INACTIVE and a zero-speed MRM
0x310 is requested.  This MRM requires course segment 5 under the existing
AURIX firmware; therefore the inactive 0x321 is emitted with segment 5.
The MRM producer is exclusive within this launch; do NOT run a second
/fma/adas/mrm publisher without a proper MRM aggregator.
"""
from __future__ import annotations

import math
import os
import time

import rclpy
from ament_index_python.packages import get_package_share_directory
from geometry_msgs.msg import PointStamped, PoseStamped, Point
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, HistoryPolicy
from sensor_msgs.msg import NavSatFix, NavSatStatus
from std_msgs.msg import Bool, Int32, String
from visualization_msgs.msg import Marker, MarkerArray
from fma_adas_msgs.msg import TrajectoryCommand, LongitudinalConstraint

from .destination_policy import GoalState, read_route_csv, metric_route, local_fix


class RvizDestinationGate(Node):
    def __init__(self):
        super().__init__('rviz_destination_gate')
        default_csv = os.path.join(
            get_package_share_directory('gps_waypoint_tracker_ros2'),
            'config', 'waypoints', 'fused_waypoints_3m.csv')
        self.declare_parameter('csv_path', default_csv)
        self.declare_parameter('frame_id', 'map')
        self.declare_parameter('click_topic', '/clicked_point')
        self.declare_parameter('pose_goal_topic', '/goal_pose')
        self.declare_parameter('position_topic', '/gps1/fix')
        self.declare_parameter('waypoint_source_topic', '/fma/source/waypoint')
        self.declare_parameter('waypoint_output_topic', '/fma/goal_gated/waypoint')
        self.declare_parameter('mrm_output_topic', '/fma/adas/mrm')
        self.declare_parameter('goal_click_tolerance_m', 6.0)
        self.declare_parameter('goal_stop_radius_m', 0.8)
        self.declare_parameter('gps_timeout_sec', 0.7)
        self.declare_parameter('source_timeout_sec', 0.25)
        self.declare_parameter('output_period_sec', 0.01)

        param = lambda name: self.get_parameter(name).value
        self.frame = str(param('frame_id'))
        rows = read_route_csv(os.path.expanduser(str(param('csv_path'))))
        self.origin = rows[0]
        self.state = GoalState(
            metric_route(rows), float(param('goal_click_tolerance_m')),
            float(param('goal_stop_radius_m')))
        self.gps_timeout = float(param('gps_timeout_sec'))
        self.source_timeout = float(param('source_timeout_sec'))
        period = float(param('output_period_sec'))
        if not 0.005 <= period <= 0.02:
            raise ValueError('output_period_sec must be 0.005..0.02 for MRM freshness')

        self.fix_stamp = None
        self.index_stamp = None
        self.source_stamp = None
        self.source_cmd = None
        self.rtk_ready = False
        self.status_text = 'NO GOAL: use RViz Publish Point on FUSED route'
        self.status_change = None
        self.mrm_active_previous = None
        self.had_active_goal = False
        self.reached_logged = False
        self.last_log = 0.0

        self.traj_pub = self.create_publisher(
            TrajectoryCommand, str(param('waypoint_output_topic')), 10)
        self.mrm_pub = self.create_publisher(
            LongitudinalConstraint, str(param('mrm_output_topic')), 10)
        latched_qos = QoSProfile(
            depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL,
            reliability=ReliabilityPolicy.RELIABLE,
            history=HistoryPolicy.KEEP_LAST)
        self.markers_pub = self.create_publisher(
            MarkerArray, '/jigu/destination/markers', latched_qos)
        self.goal_number_pub = self.create_publisher(
            Int32, '/jigu/destination/waypoint_number', latched_qos)
        self.status_pub = self.create_publisher(String, '/jigu/destination/status', latched_qos)
        self.reached_pub = self.create_publisher(Bool, '/jigu/destination/reached', latched_qos)

        self.create_subscription(
            PointStamped, str(param('click_topic')), self.on_click, 10)
        self.create_subscription(
            PoseStamped, str(param('pose_goal_topic')), self.on_goal_pose, 10)
        sensor_qos = QoSProfile(depth=20, reliability=ReliabilityPolicy.BEST_EFFORT)
        self.create_subscription(
            NavSatFix, str(param('position_topic')), self.on_fix, sensor_qos)
        self.create_subscription(
            Int32, '/current_waypoint_index1', self.on_index, latched_qos)
        self.create_subscription(
            Bool, '/rtk_fixed1', self.on_rtk_state, latched_qos)
        self.create_subscription(
            TrajectoryCommand, str(param('waypoint_source_topic')),
            self.on_source, 10)
        self.create_timer(period, self.heartbeat)
        self.create_timer(0.5, self.publish_ui)
        self.publish_ui()
        self.get_logger().warning(
            'RViz click goal ACTIVE: requires a selected waypoint before GPS drive; '
            '0x321 is gated and 0x310 MRM hold is commanded when not ready. '
            'Do not concurrently run a different /fma/adas/mrm publisher.')

    def on_click(self, message):
        self.choose(message.header.frame_id, message.point.x, message.point.y)

    def on_goal_pose(self, message):
        self.choose(message.header.frame_id,
                    message.pose.position.x, message.pose.position.y)

    def choose(self, frame, x, y):
        if frame.lstrip('/') != self.frame.lstrip('/'):
            text = f'Goal rejected: RViz click frame {frame!r} must be {self.frame!r}'
            self.get_logger().error(text)
            self.status_text = text
            self.publish_ui()
            return
        ok, reason = self.state.select(float(x), float(y))
        self.status_text = reason
        if ok:
            self.reached_logged = False
            self.get_logger().info(reason)
        else:
            self.get_logger().warning(reason)
        self.publish_ui()

    def on_fix(self, message):
        if int(message.status.status) == NavSatStatus.STATUS_NO_FIX:
            self.fix_stamp = None
            return
        if not (math.isfinite(message.latitude) and math.isfinite(message.longitude)):
            self.fix_stamp = None
            return
        x, y = local_fix(message.latitude, message.longitude, self.origin)
        self.state.update_position(x, y)
        self.fix_stamp = time.monotonic()

    def on_index(self, message):
        self.state.update_progress(message.data)
        self.index_stamp = time.monotonic()

    def on_rtk_state(self, message):
        self.rtk_ready = bool(message.data)

    def on_source(self, message):
        self.source_cmd = message
        self.source_stamp = time.monotonic()

    def operating(self, now):
        if not self.state.can_drive or not self.rtk_ready:
            return False
        if self.fix_stamp is None or now-self.fix_stamp > self.gps_timeout:
            return False
        # Current waypoint index is event-driven, not a periodic heartbeat.
        # Its freshness is guaranteed by the separate source heartbeat above.
        if self.index_stamp is None:
            return False
        if self.source_stamp is None or now-self.source_stamp > self.source_timeout:
            return False
        if self.source_cmd is None or not self.source_cmd.enable:
            return False
        return True

    def inactive_waypoint(self):
        message = TrajectoryCommand()
        message.header.stamp = self.get_clock().now().to_msg()
        message.header.frame_id = 'front_axle'
        message.function_id = TrajectoryCommand.FUNCTION_WAYPOINT
        message.enable = False
        message.request_status = TrajectoryCommand.REQUEST_INACTIVE
        # AURIX 1113_fix MRM needs GPS 0x321 segment 5 before 0x310
        # zero-speed overlay can be selected.  Fields remain canonical zero.
        message.course_segment = 5
        return message

    def mrm_command(self, active):
        msg = LongitudinalConstraint()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.function_id = LongitudinalConstraint.FUNCTION_MRM
        msg.enable = bool(active)
        msg.request_status = (
            LongitudinalConstraint.REQUEST_ACTIVE_GOOD
            if active else LongitudinalConstraint.REQUEST_INACTIVE)
        msg.min_speed_kph = 0.0
        msg.max_speed_kph = 0.0
        # B27 0x37 = BOTH(3) | ACTIVE_PHASE(1)<<2 | CONFIG_REASON(3)<<4
        msg.context = 0x37 if active else 0
        return msg

    def heartbeat(self):
        now = time.monotonic()
        ready = self.operating(now)
        # Emit the actual original trajectory unchanged during valid operation.
        # If no goal/reached/stale RTK/source, emit INACTIVE and MRM stop.
        self.traj_pub.publish(self.source_cmd if ready else self.inactive_waypoint())
        self.mrm_pub.publish(self.mrm_command(not ready))
        if ready != self.had_active_goal:
            self.had_active_goal = ready
            self.get_logger().info('GOAL DRIVE ENABLED' if ready else 'GOAL HOLD: MRM 0km/h requested')
        if self.state.reached and not self.reached_logged:
            self.reached_logged = True
            self.status_text = f'GOAL REACHED: WP {self.state.destination_wp_number} -> HOLD STOP'
            self.get_logger().warning(self.status_text)
            self.publish_ui()

    def route_start_index(self):
        if self.state.current_index is not None:
            return self.state.current_index
        if self.state.position is not None:
            px, py = self.state.position
            wps = self.state.waypoints
            return min(range(len(wps)), key=lambda i: math.hypot(px-wps[i][0], py-wps[i][1]))
        return 0

    def publish_ui(self):
        selected = Int32()
        selected.data = self.state.destination_wp_number
        self.goal_number_pub.publish(selected)
        reached = Bool()
        reached.data = self.state.reached
        self.reached_pub.publish(reached)
        text = String()
        text.data = self.status_text
        self.status_pub.publish(text)
        if self.state.goal_index is None:
            return
        idx = self.state.goal_index
        x, y = self.state.waypoints[idx]
        now = self.get_clock().now().to_msg()
        markers = MarkerArray()

        goal = Marker()
        goal.header.frame_id = self.frame
        goal.header.stamp = now
        goal.ns = 'rviz_clicked_goal'
        goal.id = 0
        goal.type = Marker.SPHERE
        goal.action = Marker.ADD
        goal.pose.position.x = x
        goal.pose.position.y = y
        goal.pose.position.z = 1.0
        goal.pose.orientation.w = 1.0
        goal.scale.x = 2.2
        goal.scale.y = 2.2
        goal.scale.z = 2.2
        goal.color.r = 0.15 if not self.state.reached else 1.0
        goal.color.g = 1.0 if not self.state.reached else 0.25
        goal.color.b = 0.12
        goal.color.a = 1.0
        markers.markers.append(goal)

        label = Marker()
        label.header.frame_id = self.frame
        label.header.stamp = now
        label.ns = 'rviz_clicked_goal_label'
        label.id = 0
        label.type = Marker.TEXT_VIEW_FACING
        label.action = Marker.ADD
        label.pose.position.x = x
        label.pose.position.y = y
        label.pose.position.z = 3.4
        label.pose.orientation.w = 1.0
        label.scale.z = 1.6
        dist = self.state.distance_m()
        label.text = f'DEST WP {idx+1}'
        if dist is not None:
            label.text += f' | {dist:.1f}m'
        if self.state.reached:
            label.text += ' | STOP'
        label.color.r = 1.0
        label.color.g = 1.0
        label.color.b = 1.0
        label.color.a = 1.0
        markers.markers.append(label)

        remaining = Marker()
        remaining.header.frame_id = self.frame
        remaining.header.stamp = now
        remaining.ns = 'route_to_selected_goal'
        remaining.id = 0
        remaining.action = Marker.ADD
        remaining.type = Marker.LINE_STRIP
        remaining.pose.orientation.w = 1.0
        remaining.scale.x = 1.50
        remaining.color.r = 1.0
        remaining.color.g = 0.90
        remaining.color.b = 0.05
        remaining.color.a = 0.9
        # 경로 시작점: 추종 노드의 현재 WP > GPS 위치에서 가장 가까운 WP > WP1
        start = self.route_start_index()
        route_len = None
        if start <= idx:
            pts = self.state.waypoints[start:idx+1]
            remaining.points = [Point(x=float(px), y=float(py), z=0.35) for px, py in pts]
            route_len = sum(math.hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(pts, pts[1:]))
            if len(remaining.points) < 2:
                remaining.action = Marker.DELETE
        else:
            remaining.action = Marker.DELETE
        markers.markers.append(remaining)
        if route_len is not None:
            label.text += f' | route WP {start+1}->{idx+1} {route_len:.0f}m'
        self.markers_pub.publish(markers)


def main(args=None):
    rclpy.init(args=args)
    node = RvizDestinationGate()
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
