"""Single MRM authority that OR-aggregates front and rear 2D LiDARs."""

from __future__ import annotations

from dataclasses import dataclass
import math
import time

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan

from fma_adas_msgs.msg import LongitudinalConstraint

from .safety import (
    MRM_DIRECTION_BOTH,
    MRM_DIRECTION_FRONT,
    MRM_DIRECTION_NONE,
    MRM_DIRECTION_REAR,
    MRM_REASON_INVALID,
    MRM_REASON_STALE,
    MrmDecisionEngine,
    ScanClassification,
    classify_scan,
)


@dataclass
class _SensorState:
    enabled: bool
    required: bool
    direction: int
    center_angle_rad: float
    last_rx_time: float | None = None
    classification: ScanClassification | None = None


class MrmLidarAggregator(Node):
    """Own the sole `/fma/adas/mrm` publisher and hence one 0x310 sequence."""

    def __init__(self) -> None:
        super().__init__("mrm_lidar_aggregator")
        declare = self.declare_parameter
        declare("armed", False)
        declare("output_topic", "/fma/adas/mrm")
        declare("front_scan_topic", "/scan")
        declare("rear_scan_topic", "/scan_rear")
        declare("enable_front_lidar", True)
        declare("enable_rear_lidar", True)
        declare("require_front_lidar", True)
        declare("require_rear_lidar", True)
        declare("front_center_angle_deg", 0.0)
        declare("rear_center_angle_deg", 0.0)
        declare("half_cone_deg", 70.0)
        declare("trigger_distance_m", 1.25)
        declare("corridor_half_width_m", 0.40)
        declare("min_valid_beam_fraction", 0.50)
        declare("min_obstacle_beams", 2)
        declare("scan_timeout_sec", 0.20)
        declare("startup_grace_sec", 1.0)
        declare("publish_period_sec", 0.02)
        declare("trigger_confirm_count", 2)
        declare("clear_confirm_count", 3)
        declare("completed_heartbeat_count", 3)

        get = self.get_parameter
        self.half_cone_rad = math.radians(float(get("half_cone_deg").value))
        self.trigger_distance_m = float(get("trigger_distance_m").value)
        self.corridor_half_width_m = float(
            get("corridor_half_width_m").value
        )
        self.min_valid_fraction = float(
            get("min_valid_beam_fraction").value
        )
        self.min_obstacle_beams = max(
            1, int(get("min_obstacle_beams").value)
        )
        self.scan_timeout_sec = max(
            0.05, float(get("scan_timeout_sec").value)
        )
        self.startup_grace_sec = max(
            0.0, float(get("startup_grace_sec").value)
        )
        period = float(get("publish_period_sec").value)
        if not 0.0 < period <= 0.02:
            raise ValueError(
                "publish_period_sec must be <=0.02 for the AURIX 60 ms MRM watchdog"
            )

        self.front = _SensorState(
            bool(get("enable_front_lidar").value),
            bool(get("require_front_lidar").value),
            MRM_DIRECTION_FRONT,
            math.radians(float(get("front_center_angle_deg").value)),
        )
        self.rear = _SensorState(
            bool(get("enable_rear_lidar").value),
            bool(get("require_rear_lidar").value),
            MRM_DIRECTION_REAR,
            math.radians(float(get("rear_center_angle_deg").value)),
        )
        if not self.front.enabled and not self.rear.enabled:
            raise ValueError("at least one LiDAR must be enabled")
        if self.front.required and not self.front.enabled:
            raise ValueError("required front LiDAR cannot be disabled")
        if self.rear.required and not self.rear.enabled:
            raise ValueError("required rear LiDAR cannot be disabled")

        self.engine = MrmDecisionEngine(
            int(get("trigger_confirm_count").value),
            int(get("clear_confirm_count").value),
            int(get("completed_heartbeat_count").value),
        )
        self.start_time = time.monotonic()
        output_topic = str(get("output_topic").value)
        self.publisher = self.create_publisher(
            LongitudinalConstraint, output_topic, 10
        )
        if self.front.enabled:
            self.front_subscription = self.create_subscription(
                LaserScan,
                str(get("front_scan_topic").value),
                lambda message: self._on_scan(self.front, message),
                qos_profile_sensor_data,
            )
        if self.rear.enabled:
            self.rear_subscription = self.create_subscription(
                LaserScan,
                str(get("rear_scan_topic").value),
                lambda message: self._on_scan(self.rear, message),
                qos_profile_sensor_data,
            )
        self.timer = self.create_timer(period, self._on_timer)
        self.get_logger().warning(
            "front+rear LiDAR MRM aggregator starts DISARMED; "
            "it is the only logical /fma/adas/mrm publisher"
        )

    def _on_scan(self, sensor: _SensorState, message: LaserScan) -> None:
        sensor.last_rx_time = time.monotonic()
        sensor.classification = classify_scan(
            message.ranges,
            float(message.angle_min),
            float(message.angle_increment),
            float(message.range_min),
            float(message.range_max),
            sensor.center_angle_rad,
            self.half_cone_rad,
            self.trigger_distance_m,
            self.corridor_half_width_m,
            self.min_valid_fraction,
            self.min_obstacle_beams,
        )

    @staticmethod
    def _merge_direction(current: int, addition: int) -> int:
        merged = int(current) | int(addition)
        return min(MRM_DIRECTION_BOTH, merged)

    def _on_timer(self) -> None:
        now = time.monotonic()
        armed = bool(self.get_parameter("armed").value)
        blocked_direction = MRM_DIRECTION_NONE
        stale_direction = MRM_DIRECTION_NONE
        invalid_direction = MRM_DIRECTION_NONE
        grace_expired = now - self.start_time > self.startup_grace_sec

        for sensor in (self.front, self.rear):
            if not sensor.enabled:
                continue
            stale = (
                sensor.last_rx_time is None
                or now - sensor.last_rx_time > self.scan_timeout_sec
            )
            if stale:
                if sensor.required and grace_expired:
                    stale_direction = self._merge_direction(
                        stale_direction, sensor.direction
                    )
                continue
            if sensor.classification is None or not sensor.classification.valid:
                if sensor.required:
                    invalid_direction = self._merge_direction(
                        invalid_direction, sensor.direction
                    )
                continue
            if sensor.classification.blocked:
                blocked_direction = self._merge_direction(
                    blocked_direction, sensor.direction
                )

        fault_direction = invalid_direction or stale_direction
        fault_reason = (
            MRM_REASON_INVALID
            if invalid_direction != MRM_DIRECTION_NONE
            else MRM_REASON_STALE
        )
        decision = self.engine.decide(
            armed,
            blocked_direction,
            fault_direction,
            fault_reason,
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
    node = MrmLidarAggregator()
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
