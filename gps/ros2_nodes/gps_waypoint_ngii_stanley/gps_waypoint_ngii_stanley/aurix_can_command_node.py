#!/usr/bin/env python3

import socket
import time
from typing import Optional

import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool, Float64, String

from .aurix_can_protocol import (
    CAN_FRAME_SIZE,
    build_pc_command_payload,
    build_socketcan_frame,
    clamp,
    steering_deg_to_pulse_us,
)


class AurixCanCommandNode(Node):

    def __init__(self) -> None:
        super().__init__('aurix_can_command_node')

        # AURIX Can_SpeedTx.h / Can_SpeedTx.c PC_COMMAND settings.
        self.declare_parameter('interface', 'can0')
        self.declare_parameter('can_id', 0x300)
        self.declare_parameter('send_period_ms', 50.0)
        self.declare_parameter('reconnect_period_ms', 200.0)
        self.declare_parameter('status_period_ms', 1000.0)

        self.declare_parameter('steering_topic', '/steering_angle_deg')
        self.declare_parameter('active_topic', '/stanley_control_active')
        self.declare_parameter('require_active_topic', True)

        self.declare_parameter('target_speed_kph', 0.0)
        self.declare_parameter('max_abs_speed_kph', 4.0)
        self.declare_parameter('max_steering_deg', 27.0)
        self.declare_parameter('invert_steering', False)
        self.declare_parameter('control_enable', True)

        self.declare_parameter('steering_timeout_sec', 0.30)
        self.declare_parameter('active_timeout_sec', 0.50)

        gp = self.get_parameter

        self.interface = str(gp('interface').value)
        self.can_id = int(gp('can_id').value)
        self.send_period_sec = max(float(gp('send_period_ms').value), 1.0) / 1000.0
        self.reconnect_period_sec = max(float(gp('reconnect_period_ms').value), 1.0) / 1000.0
        self.status_period_sec = max(float(gp('status_period_ms').value), 100.0) / 1000.0

        self.steering_topic = str(gp('steering_topic').value)
        self.active_topic = str(gp('active_topic').value)
        self.require_active_topic = bool(gp('require_active_topic').value)

        self.target_speed_kph = float(gp('target_speed_kph').value)
        self.max_abs_speed_kph = abs(float(gp('max_abs_speed_kph').value))
        self.max_steering_deg = abs(float(gp('max_steering_deg').value))
        self.invert_steering = bool(gp('invert_steering').value)
        self.control_enable = bool(gp('control_enable').value)

        self.steering_timeout_sec = max(float(gp('steering_timeout_sec').value), 0.05)
        self.active_timeout_sec = max(float(gp('active_timeout_sec').value), 0.05)

        self.socket: Optional[socket.socket] = None
        self.connected = False
        self.sent_count = 0
        self.enabled_sent_count = 0
        self.error_count = 0
        self.reconnect_count = 0
        self.command_sequence = 0
        self.last_error = ''

        self.steering_deg = 0.0
        self.control_active = False
        self.last_steering_time: Optional[float] = None
        self.last_active_time: Optional[float] = None

        now = time.monotonic()
        self.next_send_time = now
        self.next_reconnect_time = now
        self.next_status_time = now

        self.steering_sub = self.create_subscription(
            Float64,
            self.steering_topic,
            self.on_steering,
            10,
        )

        self.active_sub = self.create_subscription(
            Bool,
            self.active_topic,
            self.on_active,
            10,
        )

        self.status_pub = self.create_publisher(
            String,
            '/aurix/can_command_status',
            10,
        )

        self.timer = self.create_timer(0.01, self.on_timer)

        self.get_logger().info(
            'AURIX CAN command node ready | '
            f'interface={self.interface} | id=0x{self.can_id:03X} | '
            f'period={self.send_period_sec * 1000.0:.0f} ms | '
            f'steering_limit=+/-{self.max_steering_deg:.1f} deg | '
            f'target_speed={self.target_speed_kph:.2f} km/h | '
            f'invert={int(self.invert_steering)}'
        )

    def on_steering(self, msg: Float64) -> None:
        steering = float(msg.data)

        if not math_is_finite(steering):
            self.get_logger().warning('Non-finite steering command ignored')
            return

        if self.invert_steering:
            steering = -steering

        self.steering_deg = clamp(
            steering,
            -self.max_steering_deg,
            self.max_steering_deg,
        )
        self.last_steering_time = time.monotonic()

    def on_active(self, msg: Bool) -> None:
        self.control_active = bool(msg.data)
        self.last_active_time = time.monotonic()

    def command_is_enabled(self, now: float) -> bool:
        if not self.control_enable:
            return False

        if self.last_steering_time is None:
            return False

        if now - self.last_steering_time > self.steering_timeout_sec:
            return False

        if not self.require_active_topic:
            return True

        if self.last_active_time is None:
            return False

        if now - self.last_active_time > self.active_timeout_sec:
            return False

        return self.control_active

    def on_timer(self) -> None:
        now = time.monotonic()

        if not self.connected:
            if now >= self.next_reconnect_time:
                self.connect(now)
        elif now >= self.next_send_time:
            self.send_command(now)

        if now >= self.next_status_time:
            self.publish_status(now)
            self.next_status_time = now + self.status_period_sec

    def connect(self, now: float) -> None:
        self.close_socket()

        try:
            can_socket = socket.socket(
                socket.PF_CAN,
                socket.SOCK_RAW,
                socket.CAN_RAW,
            )
            can_socket.bind((self.interface,))
            self.socket = can_socket
            self.connected = True
            self.reconnect_count += 1
            self.next_send_time = now
            self.last_error = ''
            self.get_logger().info(
                f'Connected to SocketCAN interface {self.interface}'
            )
        except (AttributeError, OSError) as exc:
            self.connected = False
            self.error_count += 1
            self.last_error = str(exc)
            self.next_reconnect_time = now + self.reconnect_period_sec
            self.get_logger().warning(
                f'CAN connection failed on {self.interface}: {self.last_error}'
            )

    def send_command(self, now: float) -> None:
        if self.socket is None:
            self.connected = False
            self.next_reconnect_time = now + self.reconnect_period_sec
            return

        enabled = self.command_is_enabled(now)

        if enabled:
            steering_deg = self.steering_deg
            speed_kph = clamp(
                self.target_speed_kph,
                0.0,
                min(self.max_abs_speed_kph, 4.0),
            )
        else:
            # The final AURIX accepts a disabled frame only when speed and angle
            # are zero and the redundant pulse is exactly the center pulse.
            steering_deg = 0.0
            speed_kph = 0.0

        payload = build_pc_command_payload(
            steering_deg=steering_deg,
            speed_kph=speed_kph,
            enable=enabled,
            sequence=self.command_sequence,
        )
        frame = build_socketcan_frame(self.can_id, payload)

        try:
            sent_bytes = self.socket.send(frame)
            if sent_bytes != CAN_FRAME_SIZE:
                raise OSError(
                    f'partial CAN frame sent: {sent_bytes}/{CAN_FRAME_SIZE}'
                )

            self.sent_count += 1
            if enabled:
                self.enabled_sent_count += 1
            self.command_sequence = (self.command_sequence + 1) & 0xFF
            self.next_send_time = now + self.send_period_sec
        except OSError as exc:
            self.connected = False
            self.error_count += 1
            self.last_error = str(exc)
            self.next_reconnect_time = now + self.reconnect_period_sec
            self.close_socket()
            self.get_logger().warning(
                f'CAN send failed: {self.last_error}'
            )

    def publish_status(self, now: float) -> None:
        steering_age = (
            -1.0
            if self.last_steering_time is None
            else now - self.last_steering_time
        )
        active_age = (
            -1.0
            if self.last_active_time is None
            else now - self.last_active_time
        )
        enabled = self.command_is_enabled(now)

        status = String()
        status.data = (
            f'interface={self.interface}, '
            f'connected={int(self.connected)}, '
            f'can_id=0x{self.can_id:03X}, '
            f'enable={int(enabled)}, '
            f'steering_deg={self.steering_deg:.2f}, '
            f'steering_pulse_us={steering_deg_to_pulse_us(self.steering_deg)}, '
            f'target_speed_kph={self.target_speed_kph:.2f}, '
            f'sequence={self.command_sequence}, '
            f'steering_age_sec={steering_age:.3f}, '
            f'active={int(self.control_active)}, '
            f'active_age_sec={active_age:.3f}, '
            f'sent={self.sent_count}, '
            f'enabled_sent={self.enabled_sent_count}, '
            f'errors={self.error_count}, '
            f'last_error={self.last_error}'
        )
        self.status_pub.publish(status)

    def send_shutdown_disable(self) -> None:
        if self.socket is None:
            return

        # Send three unique STOP commands. The AURIX deliberately rejects
        # duplicate sequence values for watchdog refresh.
        for _ in range(3):
            payload = build_pc_command_payload(
                steering_deg=0.0,
                speed_kph=0.0,
                enable=False,
                sequence=self.command_sequence,
            )
            frame = build_socketcan_frame(self.can_id, payload)
            try:
                self.socket.send(frame)
                self.command_sequence = (self.command_sequence + 1) & 0xFF
                time.sleep(0.01)
            except OSError:
                break

    def close_socket(self) -> None:
        if self.socket is not None:
            try:
                self.socket.close()
            except OSError:
                pass
            self.socket = None

    def destroy_node(self) -> bool:
        self.send_shutdown_disable()
        self.close_socket()
        return super().destroy_node()


def math_is_finite(value: float) -> bool:
    # Kept local to avoid pulling NumPy into the CAN bridge.
    return value == value and value not in (float('inf'), float('-inf'))


def main(args=None) -> None:
    rclpy.init(args=args)
    node = AurixCanCommandNode()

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
