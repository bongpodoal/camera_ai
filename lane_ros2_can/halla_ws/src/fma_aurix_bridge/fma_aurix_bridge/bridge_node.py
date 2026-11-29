"""ROS 2 node that owns all AURIX ADAS CAN encoding and transport state."""

from __future__ import annotations

import json
import time
from typing import Callable

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from std_msgs.msg import Float32, String, UInt16
from std_srvs.srv import SetBool

from fma_adas_msgs.msg import (
    AurixAvoidanceDiagnostic,
    AurixVehicleFeedback,
    LongitudinalConstraint,
    TrajectoryCommand,
)

from .protocol import (
    CAN_ID_AVOIDANCE,
    CAN_ID_AVOIDANCE_DIAGNOSTIC,
    CAN_ID_CAMERA,
    CAN_ID_MRM,
    CAN_ID_PARKING,
    CAN_ID_SENSOR_FEEDBACK,
    CAN_ID_TRAFFIC,
    CAN_ID_WAYPOINT,
    LongitudinalRequest,
    TrajectoryRequest,
    decode_avoidance_diagnostic,
    decode_sensor_feedback,
)
from .scheduler import ChannelConfig, CommandScheduler
from .transport import DryRunTransport, SocketCanTransport, TransportError


TRAJECTORY_TOPICS = {
    CAN_ID_CAMERA: "/fma/adas/camera",
    CAN_ID_WAYPOINT: "/fma/adas/waypoint",
    CAN_ID_PARKING: "/fma/adas/parking",
    CAN_ID_AVOIDANCE: "/fma/adas/avoidance",
}
LONGITUDINAL_TOPICS = {
    CAN_ID_MRM: "/fma/adas/mrm",
    CAN_ID_TRAFFIC: "/fma/adas/traffic",
}
CHANNEL_NAMES = {
    CAN_ID_MRM: "mrm",
    CAN_ID_TRAFFIC: "traffic",
    CAN_ID_CAMERA: "camera",
    CAN_ID_WAYPOINT: "waypoint",
    CAN_ID_PARKING: "parking",
    CAN_ID_AVOIDANCE: "avoidance",
}


class AurixBridgeNode(Node):
    """Six-channel fail-closed bridge; starts disarmed and dry-run by default."""

    def __init__(self) -> None:
        super().__init__("aurix_bridge")
        self.declare_parameter("can_interface", "can0")
        self.declare_parameter("dry_run", True)
        self.declare_parameter("start_armed", False)
        self.declare_parameter("poll_period_sec", 0.005)
        self.declare_parameter("neutral_prime_cycles", 2)
        # 2026-11-29 카메라PC: 송신할 채널 이름 목록 (기본 = 6개 전부, 예전과 같음).
        # 예: "waypoint" → 0x321 만 송신·구독, 나머지 ID 는 버스에 안 냄.
        self.declare_parameter("tx_channels", ",".join(CHANNEL_NAMES.values()))
        for can_id, name in CHANNEL_NAMES.items():
            default_period, default_stale = {
                CAN_ID_MRM: (0.020, 0.040),
                CAN_ID_TRAFFIC: (0.050, 0.100),
                CAN_ID_CAMERA: (0.050, 0.250),
                CAN_ID_WAYPOINT: (0.050, 0.250),
                CAN_ID_PARKING: (0.050, 0.100),
                CAN_ID_AVOIDANCE: (0.050, 0.100),
            }[can_id]
            self.declare_parameter(f"{name}_period_sec", default_period)
            self.declare_parameter(f"{name}_stale_sec", default_stale)

        self._dry_run = bool(self.get_parameter("dry_run").value)
        interface = str(self.get_parameter("can_interface").value)
        if self._dry_run:
            self._transport = DryRunTransport()
        else:
            self._transport = SocketCanTransport(
                interface,
                receive_ids=(CAN_ID_SENSOR_FEEDBACK, CAN_ID_AVOIDANCE_DIAGNOSTIC),
            )

        wanted = {
            item.strip()
            for item in str(self.get_parameter("tx_channels").value).split(",")
            if item.strip()
        }
        unknown = wanted - set(CHANNEL_NAMES.values())
        if not wanted or unknown:
            raise ValueError(f"tx_channels invalid: {sorted(unknown)} (allowed {list(CHANNEL_NAMES.values())})")
        self._tx_ids = {can_id for can_id, name in CHANNEL_NAMES.items() if name in wanted}

        channels = []
        for can_id, name in CHANNEL_NAMES.items():
            if can_id not in self._tx_ids:
                continue
            channels.append(
                ChannelConfig(
                    can_id,
                    float(self.get_parameter(f"{name}_period_sec").value),
                    float(self.get_parameter(f"{name}_stale_sec").value),
                )
            )
        self._scheduler = CommandScheduler(
            self._transport,
            channels=channels,
            neutral_prime_cycles=int(self.get_parameter("neutral_prime_cycles").value),
            allow_subset=len(self._tx_ids) != len(CHANNEL_NAMES),
        )
        self._scheduler.set_armed(bool(self.get_parameter("start_armed").value))
        self._last_transport_error_log = 0.0

        for can_id, topic in TRAJECTORY_TOPICS.items():
            if can_id not in self._tx_ids:
                continue
            self.create_subscription(
                TrajectoryCommand,
                topic,
                self._trajectory_callback(can_id),
                10,
            )
        for can_id, topic in LONGITUDINAL_TOPICS.items():
            if can_id not in self._tx_ids:
                continue
            self.create_subscription(
                LongitudinalConstraint,
                topic,
                self._longitudinal_callback(can_id),
                10,
            )

        self._vehicle_pub = self.create_publisher(
            AurixVehicleFeedback, "/aurix/feedback/vehicle", 10
        )
        self._speed_pub = self.create_publisher(
            Float32, "/aurix/feedback/speed_kph", 10
        )
        self._steering_pub = self.create_publisher(
            Float32, "/aurix/feedback/steering_angle_deg", 10
        )
        self._adc_pub = self.create_publisher(
            UInt16, "/aurix/feedback/steering_adc_raw", 10
        )
        self._feedback_status_pub = self.create_publisher(
            String, "/aurix/feedback/status", 10
        )
        self._avoidance_diag_pub = self.create_publisher(
            AurixAvoidanceDiagnostic, "/aurix/diagnostics/avoidance", 10
        )
        self._bridge_status_pub = self.create_publisher(
            String, "/fma/aurix_bridge/status", 10
        )
        self._arm_service = self.create_service(
            SetBool, "/fma/aurix_bridge/arm", self._set_armed
        )

        poll_period = float(self.get_parameter("poll_period_sec").value)
        if not 0.001 <= poll_period <= 0.050:
            raise ValueError("poll_period_sec must be in 0.001..0.050")
        self.create_timer(poll_period, self._poll)
        self.create_timer(1.0, self._publish_bridge_status)

        mode = "DRY-RUN" if self._dry_run else f"SocketCAN {interface}"
        arm_state = "ARMING" if self._scheduler.armed else "DISARMED"
        self.get_logger().info(
            f"AURIX GPS-subset bridge ready: {mode}, {arm_state}; legacy collision ID blocked; "
            f"TX IDs {', '.join(f'0x{i:03X}' for i in sorted(self._tx_ids))}"
        )

    def _trajectory_callback(self, can_id: int) -> Callable:
        def callback(message: TrajectoryCommand) -> None:
            request = TrajectoryRequest(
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
            try:
                self._scheduler.update(can_id, request)
            except (TypeError, ValueError) as exc:
                self.get_logger().error(
                    f"rejected {CHANNEL_NAMES[can_id]} command: {exc}"
                )

        return callback

    def _longitudinal_callback(self, can_id: int) -> Callable:
        def callback(message: LongitudinalConstraint) -> None:
            request = LongitudinalRequest(
                function_id=int(message.function_id),
                enable=bool(message.enable),
                request_status=int(message.request_status),
                min_speed_kph=float(message.min_speed_kph),
                max_speed_kph=float(message.max_speed_kph),
                context=int(message.context),
            )
            try:
                self._scheduler.update(can_id, request)
            except (TypeError, ValueError) as exc:
                self.get_logger().error(
                    f"rejected {CHANNEL_NAMES[can_id]} command: {exc}"
                )

        return callback

    def _set_armed(self, request: SetBool.Request, response: SetBool.Response):
        self._scheduler.set_armed(bool(request.data))
        if not request.data:
            try:
                self._scheduler.send_disabled_once()
            except TransportError as exc:
                response.success = False
                response.message = f"disarmed, but disabled burst failed: {exc}"
                return response
            response.success = True
            response.message = "DISARMED; six disabled frames sent"
            return response
        response.success = True
        response.message = (
            "ARMING; active data remains inhibited until each channel sends "
            f"{self._scheduler.neutral_prime_cycles} disabled prime frames"
        )
        return response

    def _poll(self) -> None:
        try:
            self._scheduler.step()
            for _ in range(64):
                frame = self._transport.receive(timeout=0.0)
                if frame is None:
                    break
                if frame.is_fd or len(frame.data) != 8:
                    continue
                if frame.can_id == CAN_ID_SENSOR_FEEDBACK:
                    self._publish_sensor_feedback(decode_sensor_feedback(frame.data))
                elif frame.can_id == CAN_ID_AVOIDANCE_DIAGNOSTIC:
                    self._publish_avoidance_diagnostic(
                        decode_avoidance_diagnostic(frame.data)
                    )
        except (TransportError, ValueError) as exc:
            self._scheduler.set_armed(False)
            now = time.monotonic()
            if now - self._last_transport_error_log >= 1.0:
                self.get_logger().error(f"bridge fail-closed DISARM: {exc}")
                self._last_transport_error_log = now

    def _publish_sensor_feedback(self, decoded: dict) -> None:
        message = AurixVehicleFeedback()
        message.header.stamp = self.get_clock().now().to_msg()
        message.header.frame_id = "aurix"
        message.speed_kph = float(decoded["speed_kph"])
        message.steering_angle_deg = float(decoded["steering_angle_deg"])
        message.steering_adc_raw = int(decoded["steering_adc_raw"])
        message.sequence = int(decoded["sequence"])
        message.flags = int(decoded["flags"])
        message.speed_valid = bool(decoded["speed_valid"])
        message.steering_valid = bool(decoded["steering_valid"])
        message.pc_control_active = bool(decoded["pc_control_active"])
        message.estop_active = bool(decoded["estop_active"])
        self._vehicle_pub.publish(message)

        if message.speed_valid:
            scalar = Float32()
            scalar.data = message.speed_kph
            self._speed_pub.publish(scalar)
        if message.steering_valid:
            scalar = Float32()
            scalar.data = message.steering_angle_deg
            self._steering_pub.publish(scalar)
        adc = UInt16()
        adc.data = message.steering_adc_raw
        self._adc_pub.publish(adc)
        status = String()
        status.data = json.dumps(decoded, sort_keys=True)
        self._feedback_status_pub.publish(status)

    def _publish_avoidance_diagnostic(self, decoded: dict) -> None:
        message = AurixAvoidanceDiagnostic()
        message.header.stamp = self.get_clock().now().to_msg()
        message.header.frame_id = "aurix"
        for field in (
            "course_segment",
            "authority_state",
            "longitudinal_mode",
            "raw_reject_reason",
            "payload_reject_reason",
            "flags",
            "receiver_initialized",
            "has_packet",
            "payload_valid",
            "raw_fresh",
            "avoidance_selected",
            "mrm_active",
            "accepted_count_lsb",
            "rejected_count_lsb",
        ):
            setattr(message, field, decoded[field])
        self._avoidance_diag_pub.publish(message)

    def _publish_bridge_status(self) -> None:
        now = time.monotonic()
        state = {
            f"0x{can_id:03X}": values
            for can_id, values in self._scheduler.channel_state(now).items()
        }
        message = String()
        message.data = json.dumps(
            {
                "armed": self._scheduler.armed,
                "dry_run": self._dry_run,
                "neutral_prime_remaining": self._scheduler.prime_remaining,
                "channels": state,
            },
            sort_keys=True,
        )
        self._bridge_status_pub.publish(message)

    def destroy_node(self):
        self._scheduler.set_armed(False)
        try:
            self._scheduler.send_disabled_once()
        except (TransportError, OSError):
            pass
        self._transport.close()
        return super().destroy_node()


def main(args=None) -> None:
    rclpy.init(args=args)
    node = None
    try:
        node = AurixBridgeNode()
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
