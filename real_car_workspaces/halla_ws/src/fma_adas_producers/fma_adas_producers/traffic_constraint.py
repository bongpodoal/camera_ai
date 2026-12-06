"""Traffic-light longitudinal constraint with fail-closed stop latching."""

from __future__ import annotations

import time

import rclpy
from rclpy.node import Node
from std_msgs.msg import UInt8

from fma_adas_msgs.msg import LongitudinalConstraint

from .safety import TrafficDecisionEngine


class TrafficConstraint(Node):
    def __init__(self) -> None:
        super().__init__("traffic_constraint")
        declare = self.declare_parameter
        declare("armed", False)
        declare("signal_topic", "/fma/perception/traffic_signal")
        declare("output_topic", "/fma/adas/traffic")
        declare("publish_period_sec", 0.05)
        declare("source_timeout_sec", 0.50)
        declare("debounce_count", 3)
        declare("completed_heartbeat_count", 3)
        declare("lane_id", 0)

        get = self.get_parameter
        period = float(get("publish_period_sec").value)
        if not 0.0 < period <= 0.05:
            raise ValueError(
                "publish_period_sec must be <=0.05 for the AURIX Traffic watchdog"
            )
        self.engine = TrafficDecisionEngine(
            int(get("debounce_count").value),
            float(get("source_timeout_sec").value),
            int(get("completed_heartbeat_count").value),
            int(get("lane_id").value),
        )
        self.publisher = self.create_publisher(
            LongitudinalConstraint, str(get("output_topic").value), 10
        )
        self.subscription = self.create_subscription(
            UInt8,
            str(get("signal_topic").value),
            self._on_signal,
            10,
        )
        self.timer = self.create_timer(period, self._on_timer)
        self.get_logger().warning(
            "Traffic constraint starts DISARMED; signals are "
            "0=Unknown, 1=Red, 2=Green, 3=Yellow"
        )

    def _on_signal(self, message: UInt8) -> None:
        self.engine.observe(int(message.data), time.monotonic())

    def _on_timer(self) -> None:
        decision = self.engine.decide(
            time.monotonic(), bool(self.get_parameter("armed").value)
        )
        message = LongitudinalConstraint()
        message.header.stamp = self.get_clock().now().to_msg()
        message.function_id = int(decision.function_id)
        message.enable = bool(decision.enable)
        message.request_status = int(decision.request_status)
        message.min_speed_kph = float(decision.min_speed_kph)
        message.max_speed_kph = float(decision.max_speed_kph)
        message.context = int(decision.context)
        self.publisher.publish(message)


def main(args=None) -> None:
    rclpy.init(args=args)
    node = TrafficConstraint()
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
