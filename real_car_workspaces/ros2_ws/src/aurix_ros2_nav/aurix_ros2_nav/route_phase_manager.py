#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Route phase manager.

Drive plan:
  1. Start with camera driving.
  2. Near the configured start gate, switch to lidar/Nav2 waypoint driving from WP1.
  3. At WP27, switch back to camera driving.
  4. At WP45, switch back to lidar/Nav2 waypoint driving.

Traffic light stops are handled in drive_integration_node so they override
both camera and lidar commands at the final CAN decision point.
"""

import json
import math
import os
import time
from typing import Dict, List, Optional, Tuple

import rclpy
from rclpy.node import Node
from std_msgs.msg import Int32, String
from tf2_ros import Buffer, TransformException, TransformListener


Point2D = Tuple[float, float]


class RoutePhaseManager(Node):
    STAGE_CAMERA_TO_START = "camera_to_wp1"
    STAGE_LIDAR_TO_CAMERA_GATE = "lidar_wp1_to_wp26"
    STAGE_CAMERA_TO_LIDAR_GATE = "camera_wp27_to_wp44"
    STAGE_LIDAR_TO_FINISH = "lidar_wp45_on"

    def __init__(self) -> None:
        super().__init__("route_phase_manager")

        self.declare_parameter("course", "sandan_test")
        self.declare_parameter("waypoints_dir", "/home/kwakjunyoung/.aurix_waypoints")
        self.declare_parameter("start_waypoint_number", 1)
        self.declare_parameter("camera_waypoint_number", 24)
        self.declare_parameter("lidar_waypoint_number", 45)
        self.declare_parameter("normal_lidar_vx_axis", 700)
        self.declare_parameter("boost_waypoint_number", 47)
        self.declare_parameter("boost_lidar_vx_axis", 800)
        self.declare_parameter("use_start_gate_pose", False)
        self.declare_parameter("start_gate_x", 0.0)
        self.declare_parameter("start_gate_y", 0.0)
        self.declare_parameter("start_gate_radius_m", 0.7)
        self.declare_parameter("gate_radius_m", 0.6)
        self.declare_parameter("map_frame", "map")
        self.declare_parameter("base_frame", "base_link")
        self.declare_parameter("check_hz", 5.0)
        self.declare_parameter("require_camera_active_for_start", True)
        self.declare_parameter("camera_active_timeout_s", 1.0)
        self.declare_parameter("start_gate_arm_delay_s", 5.0)
        self.declare_parameter("start_gate_dwell_s", 1.0)
        self.declare_parameter("start_immediately", False)
        self.declare_parameter("start_immediate_delay_s", 2.0)
        self.declare_parameter("command_repeats", 5)
        self.declare_parameter("start_command_repeats", 300)
        self.declare_parameter("stop_command_repeats", 5)
        self.declare_parameter("mode_hold_interval_s", 1.0)

        # Legacy parameters kept so older service files do not break the node.
        self.declare_parameter("trigger_index", 0)
        self.declare_parameter("trigger_radius_m", 0.6)
        self.declare_parameter("require_camera_active", True)
        self.declare_parameter("start_repeats", 5)
        self.declare_parameter("start_data", "go")

        self.course = str(self.get_parameter("course").value)
        self.waypoints_dir = str(self.get_parameter("waypoints_dir").value)
        self.start_wp_number = max(1, int(self.get_parameter("start_waypoint_number").value))
        self.camera_wp_number = max(1, int(self.get_parameter("camera_waypoint_number").value))
        self.lidar_wp_number = max(1, int(self.get_parameter("lidar_waypoint_number").value))
        self.normal_lidar_vx_axis = max(0, int(self.get_parameter("normal_lidar_vx_axis").value))
        self.boost_wp_number = max(0, int(self.get_parameter("boost_waypoint_number").value))
        self.boost_lidar_vx_axis = max(0, int(self.get_parameter("boost_lidar_vx_axis").value))
        self.use_start_gate_pose = bool(self.get_parameter("use_start_gate_pose").value)
        self.start_gate_pose = (
            float(self.get_parameter("start_gate_x").value),
            float(self.get_parameter("start_gate_y").value),
        )
        self.start_gate_radius_m = float(self.get_parameter("start_gate_radius_m").value)
        self.gate_radius_m = float(self.get_parameter("gate_radius_m").value)
        self.map_frame = str(self.get_parameter("map_frame").value)
        self.base_frame = str(self.get_parameter("base_frame").value)
        self.require_camera_active_for_start = bool(
            self.get_parameter("require_camera_active_for_start").value
        )
        self.camera_active_timeout_s = float(self.get_parameter("camera_active_timeout_s").value)
        self.start_gate_arm_delay_s = max(
            0.0, float(self.get_parameter("start_gate_arm_delay_s").value)
        )
        self.start_gate_dwell_s = max(
            0.0, float(self.get_parameter("start_gate_dwell_s").value)
        )
        self.start_immediately = bool(self.get_parameter("start_immediately").value)
        self.start_immediate_delay_s = max(
            0.0, float(self.get_parameter("start_immediate_delay_s").value)
        )
        self.command_repeats = max(1, int(self.get_parameter("command_repeats").value))
        self.start_command_repeats = max(
            1, int(self.get_parameter("start_command_repeats").value)
        )
        self.stop_command_repeats = max(1, int(self.get_parameter("stop_command_repeats").value))
        self.mode_hold_interval_s = max(0.2, float(self.get_parameter("mode_hold_interval_s").value))

        self.waypoints: List[Point2D] = []
        self.stage = self.STAGE_CAMERA_TO_START
        self.desired_mode = "camera"
        self.last_camera_active_t = 0.0
        self.last_status_t = 0.0
        self.last_wait_log_t = 0.0
        self.last_mode_pub_t = 0.0
        self.last_speed_pub_t = 0.0
        self.startup_t = time.monotonic()
        self.start_gate_enter_t: Optional[float] = None
        self.start_immediate_done = False
        self.boost_lidar_speed_active = False

        self.mode_repeat_left = self.command_repeats
        self.speed_repeat_left = self.command_repeats
        self.desired_lidar_vx_axis = self.normal_lidar_vx_axis
        self.start_repeat_left = 0
        self.start_data = ""
        self.stop_repeat_left = 0
        self.stop_data = ""

        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)

        self.start_pub = self.create_publisher(String, "/waypoint_start", 10)
        self.stop_pub = self.create_publisher(String, "/waypoint_stop", 10)
        self.mode_pub = self.create_publisher(String, "/drive_mode", 10)
        self.lidar_speed_pub = self.create_publisher(Int32, "/lidar_vx_axis_max", 10)
        self.status_pub = self.create_publisher(String, "/route_phase/status", 5)
        self.create_subscription(String, "/drive_integration/status", self._drive_status_cb, 10)

        self._load_waypoints()

        check_hz = max(0.5, float(self.get_parameter("check_hz").value))
        self.timer = self.create_timer(1.0 / check_hz, self._timer_cb)

        self.get_logger().info(
            "route phase armed: "
            f"course={self.course}, start=WP{self.start_wp_number}, "
            f"camera=WP{self.camera_wp_number}, lidar=WP{self.lidar_wp_number}, "
            f"lidar_vx={self.normal_lidar_vx_axis}, boost=WP{self.boost_wp_number}->{self.boost_lidar_vx_axis}, "
            f"start_gate={self._start_gate_label()}, "
            f"start_radius={self.start_gate_radius_m:.2f}m, radius={self.gate_radius_m:.2f}m, "
            f"start_arm_delay={self.start_gate_arm_delay_s:.1f}s, "
            f"start_dwell={self.start_gate_dwell_s:.1f}s, "
            f"start_immediately={self.start_immediately}"
        )

    def _waypoint_path(self) -> str:
        path = os.path.join(self.waypoints_dir, self.course)
        if not path.endswith(".json"):
            path += ".json"
        return path

    def _load_waypoints(self) -> bool:
        path = self._waypoint_path()
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.waypoints = [(float(p["x"]), float(p["y"])) for p in data]
        except (OSError, ValueError, KeyError, TypeError) as exc:
            self.get_logger().error(f"failed to load waypoints: {path}: {exc}")
            self.waypoints = []
            return False

        missing = [
            number
            for number in (
                self.start_wp_number,
                self.camera_wp_number,
                self.lidar_wp_number,
                self.boost_wp_number,
            )
            if number > 0
            if self._index_for(number) is None
        ]
        if missing:
            self.get_logger().error(
                f"course has {len(self.waypoints)} waypoints, but gates are missing: {missing}"
            )
            return False

        self.get_logger().info(f"loaded {len(self.waypoints)} waypoints from {path}")
        return True

    def _index_for(self, waypoint_number: int) -> Optional[int]:
        index = int(waypoint_number) - 1
        if index < 0 or index >= len(self.waypoints):
            return None
        return index

    def _point_for(self, waypoint_number: int) -> Optional[Point2D]:
        index = self._index_for(waypoint_number)
        if index is None:
            return None
        return self.waypoints[index]

    def _start_gate_point(self) -> Optional[Point2D]:
        if self.use_start_gate_pose:
            return self.start_gate_pose
        return self._point_for(self.start_wp_number)

    def _start_gate_label(self) -> str:
        if self.use_start_gate_pose:
            return f"pose({self.start_gate_pose[0]:.2f},{self.start_gate_pose[1]:.2f})"
        return f"WP{self.start_wp_number}"

    def _drive_status_cb(self, msg: String) -> None:
        try:
            status = json.loads(msg.data)
        except ValueError:
            return
        if status.get("selected") == "camera" and bool(status.get("enable", False)):
            self.last_camera_active_t = time.monotonic()

    def _camera_active_ok(self) -> bool:
        if not self.require_camera_active_for_start:
            return True
        return (time.monotonic() - self.last_camera_active_t) <= self.camera_active_timeout_s

    def _robot_xy(self) -> Optional[Point2D]:
        try:
            tr = self.tf_buffer.lookup_transform(
                self.map_frame,
                self.base_frame,
                rclpy.time.Time(),
            )
        except TransformException as exc:
            now = time.monotonic()
            if now - self.last_wait_log_t > 2.0:
                self.last_wait_log_t = now
                self.get_logger().info(f"waiting for TF {self.map_frame}->{self.base_frame}: {exc}")
            return None
        return float(tr.transform.translation.x), float(tr.transform.translation.y)

    @staticmethod
    def _distance(a: Point2D, b: Point2D) -> float:
        return math.hypot(a[0] - b[0], a[1] - b[1])

    def _distance_to_wp(self, robot: Optional[Point2D], waypoint_number: int) -> Optional[float]:
        point = self._point_for(waypoint_number)
        if robot is None or point is None:
            return None
        return self._distance(robot, point)

    def _distance_to_start_gate(self, robot: Optional[Point2D]) -> Optional[float]:
        point = self._start_gate_point()
        if robot is None or point is None:
            return None
        return self._distance(robot, point)

    def _set_mode(self, mode: str, force: bool = False) -> None:
        if mode != self.desired_mode:
            self.desired_mode = mode
            self.mode_repeat_left = self.command_repeats
            force = True
        if force:
            self.mode_pub.publish(String(data=self.desired_mode))
            self.last_mode_pub_t = time.monotonic()

    def _set_lidar_speed(self, vx_axis: int, force: bool = False) -> None:
        vx_axis = max(0, int(vx_axis))
        if vx_axis <= 0:
            return
        if vx_axis != self.desired_lidar_vx_axis:
            self.desired_lidar_vx_axis = vx_axis
            self.speed_repeat_left = self.command_repeats
            force = True
        if force:
            self.lidar_speed_pub.publish(Int32(data=self.desired_lidar_vx_axis))
            self.last_speed_pub_t = time.monotonic()

    def _queue_start(self, waypoint_number: int) -> None:
        self.start_data = str(int(waypoint_number))
        self.start_repeat_left = self.start_command_repeats

    def _queue_stop(self, reason: str) -> None:
        self.stop_data = str(reason)
        self.stop_repeat_left = self.stop_command_repeats

    def _flush_outputs(self) -> None:
        now = time.monotonic()
        if self.mode_repeat_left > 0 or now - self.last_mode_pub_t >= self.mode_hold_interval_s:
            self.mode_pub.publish(String(data=self.desired_mode))
            self.last_mode_pub_t = now
            if self.mode_repeat_left > 0:
                self.mode_repeat_left -= 1

        if (
            self.desired_lidar_vx_axis > 0
            and (self.speed_repeat_left > 0 or now - self.last_speed_pub_t >= self.mode_hold_interval_s)
        ):
            self.lidar_speed_pub.publish(Int32(data=self.desired_lidar_vx_axis))
            self.last_speed_pub_t = now
            if self.speed_repeat_left > 0:
                self.speed_repeat_left -= 1

        if self.start_repeat_left > 0:
            self.start_pub.publish(String(data=self.start_data))
            self.start_repeat_left -= 1

        if self.stop_repeat_left > 0:
            self.stop_pub.publish(String(data=self.stop_data))
            self.stop_repeat_left -= 1

    def _publish_status(
        self,
        robot: Optional[Point2D],
        camera_active: bool,
        distances: Dict[str, Optional[float]],
    ) -> None:
        now = time.monotonic()
        if now - self.last_status_t < 1.0:
            return
        self.last_status_t = now
        payload = {
            "stage": self.stage,
            "mode": self.desired_mode,
            "course": self.course,
            "robot": None if robot is None else {"x": robot[0], "y": robot[1]},
            "start_gate": {
                "type": "pose" if self.use_start_gate_pose else "waypoint",
                "x": self._start_gate_point()[0] if self._start_gate_point() else None,
                "y": self._start_gate_point()[1] if self._start_gate_point() else None,
                "target_wp": self.start_wp_number,
            },
            "start_gate_radius_m": self.start_gate_radius_m,
            "start_gate_arm_delay_s": self.start_gate_arm_delay_s,
            "start_gate_dwell_s": self.start_gate_dwell_s,
            "start_immediately": self.start_immediately,
            "gate_radius_m": self.gate_radius_m,
            "start_wp": self.start_wp_number,
            "camera_wp": self.camera_wp_number,
            "lidar_wp": self.lidar_wp_number,
            "boost_wp": self.boost_wp_number,
            "normal_lidar_vx_axis": self.normal_lidar_vx_axis,
            "boost_lidar_vx_axis": self.boost_lidar_vx_axis,
            "desired_lidar_vx_axis": self.desired_lidar_vx_axis,
            "boost_lidar_speed_active": self.boost_lidar_speed_active,
            "distances_m": distances,
            "camera_active": camera_active,
        }
        self.status_pub.publish(String(data=json.dumps(payload, separators=(",", ":"))))

    def _transition_to_lidar_start(self, distance: float) -> None:
        self.stage = self.STAGE_LIDAR_TO_CAMERA_GATE
        self.boost_lidar_speed_active = False
        self._set_lidar_speed(self.normal_lidar_vx_axis, force=True)
        self._set_mode("lidar", force=True)
        self._queue_start(self.start_wp_number)
        self.get_logger().info(
            f"start gate {self._start_gate_label()} reached ({distance:.2f}m); "
            f"starting waypoint drive from WP{self.start_wp_number}"
        )

    def _transition_to_camera_segment(self, distance: float) -> None:
        self.stage = self.STAGE_CAMERA_TO_LIDAR_GATE
        self.boost_lidar_speed_active = False
        self._set_lidar_speed(self.normal_lidar_vx_axis, force=True)
        self._queue_stop(f"camera_segment_from_wp{self.camera_wp_number}")
        self._set_mode("camera", force=True)
        self.get_logger().info(
            f"WP{self.camera_wp_number} gate reached ({distance:.2f}m); switching to camera drive"
        )

    def _transition_to_lidar_finish(self, distance: float) -> None:
        self.stage = self.STAGE_LIDAR_TO_FINISH
        self.boost_lidar_speed_active = False
        self._set_lidar_speed(self.normal_lidar_vx_axis, force=True)
        self._set_mode("lidar", force=True)
        self._queue_start(self.lidar_wp_number)
        self.get_logger().info(
            f"WP{self.lidar_wp_number} gate reached ({distance:.2f}m); "
            f"restarting waypoint drive from WP{self.lidar_wp_number}"
        )

    def _timer_cb(self) -> None:
        self._flush_outputs()

        if not self.waypoints and not self._load_waypoints():
            self._publish_status(None, self._camera_active_ok(), {})
            return

        if (
            self.start_immediately
            and not self.start_immediate_done
            and self.stage == self.STAGE_CAMERA_TO_START
            and time.monotonic() - self.startup_t >= self.start_immediate_delay_s
        ):
            self.start_immediate_done = True
            self._transition_to_lidar_start(0.0)
            return

        robot = self._robot_xy()
        camera_active = self._camera_active_ok()
        distances = {
            "start_gate": self._distance_to_start_gate(robot),
            f"wp{self.start_wp_number}": self._distance_to_wp(robot, self.start_wp_number),
            f"wp{self.camera_wp_number}": self._distance_to_wp(robot, self.camera_wp_number),
            f"wp{self.lidar_wp_number}": self._distance_to_wp(robot, self.lidar_wp_number),
            f"wp{self.boost_wp_number}": self._distance_to_wp(robot, self.boost_wp_number)
            if self.boost_wp_number > 0
            else None,
        }
        self._publish_status(robot, camera_active, distances)

        if robot is None:
            return

        if self.stage == self.STAGE_CAMERA_TO_START:
            self._set_mode("camera")
            distance = distances["start_gate"]
            now = time.monotonic()
            armed = (now - self.startup_t) >= self.start_gate_arm_delay_s
            inside_gate = distance is not None and distance <= self.start_gate_radius_m
            if armed and inside_gate and camera_active:
                if self.start_gate_enter_t is None:
                    self.start_gate_enter_t = now
                if now - self.start_gate_enter_t >= self.start_gate_dwell_s:
                    self._transition_to_lidar_start(distance)
            else:
                self.start_gate_enter_t = None
            return

        if self.stage == self.STAGE_LIDAR_TO_CAMERA_GATE:
            self._set_mode("lidar")
            self._set_lidar_speed(self.normal_lidar_vx_axis)
            distance = distances[f"wp{self.camera_wp_number}"]
            if distance is not None and distance <= self.gate_radius_m:
                self._transition_to_camera_segment(distance)
            return

        if self.stage == self.STAGE_CAMERA_TO_LIDAR_GATE:
            self._set_mode("camera")
            self._set_lidar_speed(self.normal_lidar_vx_axis)
            distance = distances[f"wp{self.lidar_wp_number}"]
            if distance is not None and distance <= self.gate_radius_m:
                self._transition_to_lidar_finish(distance)
            return

        if self.stage == self.STAGE_LIDAR_TO_FINISH:
            self._set_mode("lidar")
            boost_distance = distances.get(f"wp{self.boost_wp_number}")
            if (
                self.boost_wp_number > 0
                and boost_distance is not None
                and boost_distance <= self.gate_radius_m
            ):
                if not self.boost_lidar_speed_active:
                    self.get_logger().info(
                        f"WP{self.boost_wp_number} gate reached ({boost_distance:.2f}m); "
                        f"raising lidar speed to {self.boost_lidar_vx_axis}"
                    )
                self.boost_lidar_speed_active = True
            self._set_lidar_speed(
                self.boost_lidar_vx_axis
                if self.boost_lidar_speed_active
                else self.normal_lidar_vx_axis
            )


def main(args=None) -> None:
    rclpy.init(args=args)
    node = RoutePhaseManager()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
