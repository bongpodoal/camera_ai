#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Start lidar/navigation only after the traffic light camera sees a signal."""

import json
import math
import subprocess
import threading
import time
from typing import List, Set

import rclpy
from geometry_msgs.msg import PoseWithCovarianceStamped
from rclpy.node import Node
from std_msgs.msg import String


class TrafficLidarLauncher(Node):
    def __init__(self) -> None:
        super().__init__("traffic_lidar_launcher")

        self.declare_parameter("pre_entry_services", "")
        self.declare_parameter("launch_services", "waypoint-nav.service route-phase-manager.service")
        self.declare_parameter("traffic_signals", "RED,GREEN,YELLOW")
        self.declare_parameter("required_seen_count", 10)
        self.declare_parameter("red_clear_count", 3)
        self.declare_parameter("camera_mode_hold_interval_s", 0.5)
        self.declare_parameter("entry_straight_duration_s", 5.0)
        self.declare_parameter("entry_straight_mode", "straight")
        self.declare_parameter("auto_initial_pose", True)
        self.declare_parameter("initial_pose_x", 0.361694)
        self.declare_parameter("initial_pose_y", -0.0996246)
        self.declare_parameter("initial_pose_yaw_deg", -9.2024)
        self.declare_parameter("initial_pose_publish_count", 1)
        self.declare_parameter("initial_pose_publish_interval_s", 0.2)
        self.declare_parameter("initial_pose_wait_after_prelaunch_s", 2.0)
        self.declare_parameter("initial_pose_wait_after_publish_s", 5.0)
        self.declare_parameter("retry_delay_s", 5.0)

        self.pre_entry_services = self._split_words(str(self.get_parameter("pre_entry_services").value))
        self.launch_services = self._split_words(str(self.get_parameter("launch_services").value))
        self.traffic_signals = self._split_csv(str(self.get_parameter("traffic_signals").value))
        self.required_seen_count = max(1, int(self.get_parameter("required_seen_count").value))
        self.red_clear_count_required = max(1, int(self.get_parameter("red_clear_count").value))
        self.camera_mode_hold_interval_s = max(
            0.2, float(self.get_parameter("camera_mode_hold_interval_s").value)
        )
        self.entry_straight_duration_s = max(
            0.0, float(self.get_parameter("entry_straight_duration_s").value)
        )
        self.entry_straight_mode = str(self.get_parameter("entry_straight_mode").value).strip().lower()
        self.auto_initial_pose = bool(self.get_parameter("auto_initial_pose").value)
        self.initial_pose_x = float(self.get_parameter("initial_pose_x").value)
        self.initial_pose_y = float(self.get_parameter("initial_pose_y").value)
        self.initial_pose_yaw_deg = float(self.get_parameter("initial_pose_yaw_deg").value)
        self.initial_pose_publish_count = max(1, int(self.get_parameter("initial_pose_publish_count").value))
        self.initial_pose_publish_interval_s = max(
            0.05, float(self.get_parameter("initial_pose_publish_interval_s").value)
        )
        self.initial_pose_wait_after_prelaunch_s = max(
            0.0, float(self.get_parameter("initial_pose_wait_after_prelaunch_s").value)
        )
        self.initial_pose_wait_after_publish_s = max(
            0.0, float(self.get_parameter("initial_pose_wait_after_publish_s").value)
        )
        self.retry_delay_s = max(1.0, float(self.get_parameter("retry_delay_s").value))

        self.seen_count = 0
        self.red_clear_count = 0
        self.last_signal = "NONE"
        self.last_seen_t = 0.0
        self.last_camera_mode_t = 0.0
        self.last_pre_launch_attempt_t = 0.0
        self.last_post_launch_attempt_t = 0.0
        self.pre_launching = False
        self.pre_launched = False
        self.launching = False
        self.launched = False
        self.launch_error = ""
        self.phase = "waiting"
        self.entry_started_t = 0.0
        self.entry_elapsed_s = 0.0
        self.initial_pose_sent = False
        self.initial_pose_sent_t = 0.0
        self.pre_launched_t = 0.0
        self.traffic_stop = False
        self.confirmed_signal = "NONE"

        self.mode_pub = self.create_publisher(String, "/drive_mode", 10)
        self.initial_pose_pub = self.create_publisher(PoseWithCovarianceStamped, "/initialpose", 10)
        self.status_pub = self.create_publisher(String, "/traffic_lidar_launcher/status", 5)
        self.create_subscription(String, "/drive_integration/status", self._status_cb, 10)
        self.timer = self.create_timer(0.2, self._timer_cb)

        self.get_logger().info(
            "traffic lidar launcher armed: "
            f"signals={sorted(self.traffic_signals)}, required={self.required_seen_count}, "
            f"red_clear_count={self.red_clear_count_required}, "
            f"pre_services={self.pre_entry_services}, entry_straight={self.entry_straight_duration_s:.1f}s, "
            f"auto_initial_pose={self.auto_initial_pose}, "
            f"initial_pose=({self.initial_pose_x:.2f}, {self.initial_pose_y:.2f}, "
            f"{self.initial_pose_yaw_deg:.1f}deg), services={self.launch_services}"
        )

    @staticmethod
    def _split_words(text: str) -> List[str]:
        return [part.strip() for part in text.split() if part.strip()]

    @staticmethod
    def _split_csv(text: str) -> Set[str]:
        return {part.strip().upper() for part in text.split(",") if part.strip()}

    def _status_cb(self, msg: String) -> None:
        try:
            status = json.loads(msg.data)
        except ValueError:
            return

        signal = str(status.get("traffic_signal", "NONE") or "NONE").upper()
        traffic_fresh = bool(status.get("traffic_fresh", False))
        self.traffic_stop = bool(status.get("traffic_stop", False)) and traffic_fresh
        signal_seen = traffic_fresh and signal in self.traffic_signals

        if signal_seen:
            self.last_signal = signal
            self.last_seen_t = time.monotonic()
            self.seen_count += 1
            if self.phase == "waiting" and self.seen_count >= self.required_seen_count:
                self._confirm_signal(signal)
        else:
            self.seen_count = 0

        if self.phase == "red_wait":
            red_active = traffic_fresh and (signal == "RED" or self.traffic_stop)
            if red_active:
                self.red_clear_count = 0
            else:
                self.red_clear_count += 1
                if self.red_clear_count >= self.red_clear_count_required:
                    self.get_logger().info(
                        f"red light cleared after {self.red_clear_count} frames; starting lidar transition"
                    )
                    self._arm_entry(self.confirmed_signal)

    def _confirm_signal(self, signal: str) -> None:
        self.confirmed_signal = signal
        if signal == "RED":
            self.phase = "red_wait"
            self.red_clear_count = 0
            self.launch_error = ""
            self.get_logger().info(
                f"traffic light confirmed ({signal}) after {self.seen_count} frames; "
                "stopping and starting lidar backend while waiting for red light to clear"
            )
            self.mode_pub.publish(String(data="stop"))
            self._request_pre_launch()
            return
        self._arm_entry(signal)

    def _arm_entry(self, signal: str) -> None:
        self.phase = "entry"
        self.entry_started_t = 0.0
        self.entry_elapsed_s = 0.0
        self.initial_pose_sent = False
        self.initial_pose_sent_t = 0.0
        if not self.pre_launched:
            self.pre_launched_t = 0.0
        self.red_clear_count = 0
        self.launch_error = ""
        self.get_logger().info(
            f"traffic light confirmed ({signal}); holding {self.entry_straight_mode} for "
            f"{self.entry_straight_duration_s:.1f}s before starting waypoint services"
        )
        self._request_pre_launch()

    def _request_pre_launch(self) -> None:
        if self.pre_launched or self.pre_launching:
            return
        if not self.pre_entry_services:
            self.pre_launched = True
            self.pre_launched_t = time.monotonic()
            return
        now = time.monotonic()
        if now - self.last_pre_launch_attempt_t < self.retry_delay_s:
            return
        self.last_pre_launch_attempt_t = now
        self.pre_launching = True
        self.launch_error = ""
        thread = threading.Thread(
            target=self._launch_services,
            args=(self.pre_entry_services, "lidar backend", "pre"),
            daemon=True,
        )
        thread.start()

    def _request_post_launch(self) -> None:
        now = time.monotonic()
        if now - self.last_post_launch_attempt_t < self.retry_delay_s:
            return
        self.last_post_launch_attempt_t = now
        self.launching = True
        self.launch_error = ""
        self.phase = "launching"
        self.mode_pub.publish(String(data="stop"))
        thread = threading.Thread(
            target=self._launch_services,
            args=(self.launch_services, "waypoint services", "post"),
            daemon=True,
        )
        thread.start()

    def _launch_services(self, services: List[str], label: str, stage: str) -> None:
        try:
            cmd = ["systemctl", "--user", "start"] + services
            result = subprocess.run(
                cmd,
                check=False,
                capture_output=True,
                text=True,
                timeout=30.0,
            )
            if result.returncode == 0:
                if stage == "pre":
                    self.pre_launched = True
                    self.pre_launched_t = time.monotonic()
                else:
                    self.launched = True
                    self.phase = "launched"
                self.get_logger().info(f"{label} started")
                return
            self.launch_error = (result.stderr or result.stdout or "").strip()
            self.get_logger().error(
                f"failed to start {label}: rc={result.returncode}: {self.launch_error}"
            )
        except Exception as exc:
            self.launch_error = str(exc)
            self.get_logger().error(f"failed to start {label}: {exc}")
        finally:
            if stage == "pre":
                self.pre_launching = False
            else:
                self.launching = False

    def _timer_cb(self) -> None:
        now = time.monotonic()

        if self.phase == "waiting" and now - self.last_camera_mode_t >= self.camera_mode_hold_interval_s:
            self.mode_pub.publish(String(data="camera"))
            self.last_camera_mode_t = now
        elif self.phase == "red_wait" and now - self.last_camera_mode_t >= self.camera_mode_hold_interval_s:
            self._request_pre_launch()
            self.mode_pub.publish(String(data="stop"))
            self.last_camera_mode_t = now

        if self.phase == "entry":
            self._request_pre_launch()
            if self.entry_started_t <= 0.0:
                self.entry_started_t = now
                self.get_logger().info(f"entry {self.entry_straight_mode} started")
            self.entry_elapsed_s = now - self.entry_started_t
            self.mode_pub.publish(String(data=self.entry_straight_mode))
            if self.entry_elapsed_s >= self.entry_straight_duration_s:
                if self.auto_initial_pose and not self.initial_pose_sent:
                    if not self.pre_launched:
                        self.get_logger().info("entry hold complete; waiting for lidar backend before auto initial pose")
                        return
                    if self.pre_launched_t > 0.0 and now - self.pre_launched_t < self.initial_pose_wait_after_prelaunch_s:
                        return
                    self._publish_initial_pose()
                    return
                if (
                    self.auto_initial_pose
                    and self.initial_pose_sent_t > 0.0
                    and now - self.initial_pose_sent_t < self.initial_pose_wait_after_publish_s
                ):
                    return
                self.get_logger().info("entry hold complete; starting waypoint services")
                self._request_post_launch()

        if self.phase == "launching" and not self.launching and not self.launched:
            self._request_post_launch()

        payload = {
            "phase": self.phase,
            "launched": self.launched,
            "launching": self.launching,
            "pre_launched": self.pre_launched,
            "pre_launching": self.pre_launching,
            "last_signal": self.last_signal,
            "confirmed_signal": self.confirmed_signal,
            "seen_count": self.seen_count,
            "red_clear_count": self.red_clear_count,
            "red_clear_count_required": self.red_clear_count_required,
            "traffic_stop": self.traffic_stop,
            "entry_elapsed_s": self.entry_elapsed_s,
            "entry_straight_duration_s": self.entry_straight_duration_s,
            "auto_initial_pose": self.auto_initial_pose,
            "initial_pose_sent": self.initial_pose_sent,
            "initial_pose_age_s": None if self.initial_pose_sent_t <= 0.0 else now - self.initial_pose_sent_t,
            "initial_pose_x": self.initial_pose_x,
            "initial_pose_y": self.initial_pose_y,
            "initial_pose_yaw_deg": self.initial_pose_yaw_deg,
            "pre_services": self.pre_entry_services,
            "services": self.launch_services,
            "launch_error": self.launch_error,
        }
        self.status_pub.publish(String(data=json.dumps(payload, separators=(",", ":"))))

    def _publish_initial_pose(self) -> None:
        yaw = math.radians(self.initial_pose_yaw_deg)
        msg = PoseWithCovarianceStamped()
        msg.header.frame_id = "map"
        msg.pose.pose.position.x = self.initial_pose_x
        msg.pose.pose.position.y = self.initial_pose_y
        msg.pose.pose.position.z = 0.0
        msg.pose.pose.orientation.z = math.sin(yaw * 0.5)
        msg.pose.pose.orientation.w = math.cos(yaw * 0.5)
        msg.pose.covariance[0] = 0.25
        msg.pose.covariance[7] = 0.25
        msg.pose.covariance[35] = 0.0685

        self.get_logger().info(
            "publishing automatic initial pose: "
            f"x={self.initial_pose_x:.2f}, y={self.initial_pose_y:.2f}, "
            f"yaw={self.initial_pose_yaw_deg:.1f}deg"
        )
        for _ in range(self.initial_pose_publish_count):
            msg.header.stamp = self.get_clock().now().to_msg()
            self.initial_pose_pub.publish(msg)
            time.sleep(self.initial_pose_publish_interval_s)
        self.initial_pose_sent = True
        self.initial_pose_sent_t = time.monotonic()
        self.get_logger().info("automatic initial pose sent; waiting before waypoint services")


def main(args=None) -> None:
    rclpy.init(args=args)
    node = TrafficLidarLauncher()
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
