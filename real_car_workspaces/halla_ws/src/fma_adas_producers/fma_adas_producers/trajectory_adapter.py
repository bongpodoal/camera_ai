"""Validated 20 Hz adapter for Camera, Waypoint, Parking, and Avoidance."""

from __future__ import annotations

import time

import rclpy
from rclpy.node import Node

from fma_adas_msgs.msg import TrajectoryCommand

from .safety import (
    TRAJECTORY_PROFILES,
    TrajectoryAdapterPolicy,
    TrajectoryData,
)


def data_from_message(message: TrajectoryCommand) -> TrajectoryData:
    return TrajectoryData(
        function_id=int(message.function_id),
        enable=bool(message.enable),
        request_status=int(message.request_status),
        course_segment=int(message.course_segment),
        c0_m=float(message.c0_m),
        c1=float(message.c1),
        c2_inv_m=float(message.c2_inv_m),
        c3_inv_m2=float(message.c3_inv_m2),
        min_speed_kph=float(message.min_speed_kph),
        max_speed_kph=float(message.max_speed_kph),
        valid_length_m=float(message.valid_length_m),
        confidence_pct=int(message.confidence_pct),
        context=int(message.context),
    )


class TrajectoryAdapter(Node):
    """Republish only a profile-correct, bounded trajectory heartbeat."""

    def __init__(self) -> None:
        super().__init__("trajectory_adapter")
        self.declare_parameter("profile", "waypoint")
        profile_name = str(self.get_parameter("profile").value).strip().lower()
        if profile_name not in TRAJECTORY_PROFILES:
            raise ValueError(
                "profile must be one of: "
                + ", ".join(sorted(TRAJECTORY_PROFILES))
            )
        self.profile = TRAJECTORY_PROFILES[profile_name]

        default_input = f"/fma/source/{profile_name}"
        default_output = f"/fma/adas/{profile_name}"
        self.declare_parameter("input_topic", default_input)
        self.declare_parameter("output_topic", default_output)
        self.declare_parameter("armed", False)
        self.declare_parameter("publish_period_sec", 0.05)
        self.declare_parameter(
            "source_timeout_sec",
            0.12 if profile_name == "avoidance" else 0.30,
        )
        self.declare_parameter("frame_id", "front_axle")

        period = float(self.get_parameter("publish_period_sec").value)
        if abs(period - 0.05) > 1e-6:
            raise ValueError("publish_period_sec must remain 0.05 (20 Hz)")
        timeout = float(self.get_parameter("source_timeout_sec").value)
        self.policy = TrajectoryAdapterPolicy(self.profile, timeout)
        self.frame_id = str(self.get_parameter("frame_id").value)
        input_topic = str(self.get_parameter("input_topic").value)
        output_topic = str(self.get_parameter("output_topic").value)

        self.publisher = self.create_publisher(
            TrajectoryCommand, output_topic, 10
        )
        self.subscription = self.create_subscription(
            TrajectoryCommand, input_topic, self._on_source, 10
        )
        self.timer = self.create_timer(period, self._on_timer)
        self._last_reject_log_time = 0.0
        self.get_logger().warning(
            f"{profile_name} adapter starts DISARMED; "
            f"{input_topic} -> {output_topic}"
        )

    def _on_source(self, message: TrajectoryCommand) -> None:
        now = time.monotonic()
        error = self.policy.observe(data_from_message(message), now)
        if error is not None and now - self._last_reject_log_time >= 1.0:
            self.get_logger().error(
                f"Rejected {self.profile.name} source command: {error}"
            )
            self._last_reject_log_time = now

    def _on_timer(self) -> None:
        armed = bool(self.get_parameter("armed").value)
        command = self.policy.output(time.monotonic(), armed)
        message = TrajectoryCommand()
        message.header.stamp = self.get_clock().now().to_msg()
        message.header.frame_id = self.frame_id
        message.function_id = int(command.function_id)
        message.enable = bool(command.enable)
        message.request_status = int(command.request_status)
        message.course_segment = int(command.course_segment)
        message.c0_m = float(command.c0_m)
        message.c1 = float(command.c1)
        message.c2_inv_m = float(command.c2_inv_m)
        message.c3_inv_m2 = float(command.c3_inv_m2)
        message.min_speed_kph = float(command.min_speed_kph)
        message.max_speed_kph = float(command.max_speed_kph)
        message.valid_length_m = float(command.valid_length_m)
        message.confidence_pct = int(command.confidence_pct)
        message.context = int(command.context)
        self.publisher.publish(message)


def main(args=None) -> None:
    rclpy.init(args=args)
    node = TrajectoryAdapter()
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
