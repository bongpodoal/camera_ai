#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PC-side drive integration node.

Inputs:
  - camera command over localhost UDP
  - lidar/nav command from /cmd_vel

Output:
  - one final TC275 CAN command on CAN ID 0x200
"""

import json
import glob
import re
import socket
import struct
import threading
import time
from dataclasses import dataclass
from typing import Optional

import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from std_msgs.msg import Bool, Int32, String

try:
    import can
except ImportError:
    can = None

try:
    import serial
except ImportError:
    serial = None


KEY_VALUE_RE = re.compile(r"([A-Za-z_]+)\s*[:=]\s*(-?\d+(?:\.\d+)?)")
NUMBER_RE = re.compile(r"-?\d+(?:\.\d+)?")


AXIS_SCALE = 10000
FLAG_ENABLE = 0x01
FLAG_ESTOP = 0x02
FLAG_MECANUM = 0x10
FLAG_BOOSTER = 0x20


def clamp_int(value: int, low: int, high: int) -> int:
    return max(low, min(high, int(value)))


def clamp_float(value: float, low: float, high: float) -> float:
    return max(low, min(high, float(value)))


def parse_can_id_list(value: object) -> set[int]:
    ids: set[int] = set()
    for token in str(value).replace(";", ",").split(","):
        token = token.strip()
        if not token:
            continue
        try:
            ids.add(int(token, 0))
        except ValueError:
            continue
    return ids


@dataclass
class DriveCommand:
    source: str
    stamp: float
    vx: int = 0
    vy: int = 0
    wz: int = 0
    speed_level: int = 0
    enable: bool = False
    booster: bool = False
    estop: bool = False
    detail: str = ""
    lane_mode: str = ""
    lane_quality: float = 0.0
    lane_left_pixels: int = 0
    lane_right_pixels: int = 0
    lane_both_visible: bool = False

    @classmethod
    def stop(cls, source: str, detail: str = "") -> "DriveCommand":
        return cls(source=source, stamp=time.monotonic(), detail=detail)

    def fresh(self, now: float, timeout_s: float) -> bool:
        return (now - self.stamp) <= timeout_s


@dataclass
class ObstacleReading:
    stamp: float
    left_mm: Optional[float] = None
    right_mm: Optional[float] = None
    raw: str = ""

    def fresh(self, now: float, timeout_s: float) -> bool:
        return (now - self.stamp) <= timeout_s


def nonnegative_or_none(value: object) -> Optional[float]:
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if number <= 0:
        return None
    return number


def parse_obstacle_lidar_line(line: bytes | str, missing_distance_mm: float) -> Optional[ObstacleReading]:
    if isinstance(line, bytes):
        text = line.decode("utf-8", errors="replace").strip()
    else:
        text = str(line).strip()
    if not text or text.startswith("#"):
        return None

    values: dict[str, float] = {}
    for key, value in KEY_VALUE_RE.findall(text):
        values[key.lower()] = float(value)

    if values:
        left = values.get("l", values.get("left", values.get("left_mm", values.get("d"))))
        right = values.get("r", values.get("right", values.get("right_mm")))
    else:
        numbers = [float(value) for value in NUMBER_RE.findall(text)]
        if len(numbers) >= 2:
            left, right = numbers[0], numbers[1]
        elif len(numbers) == 1:
            left, right = numbers[0], None
        else:
            return None

    left_mm = nonnegative_or_none(left)
    right_mm = nonnegative_or_none(right)
    far_mm = max(0.0, float(missing_distance_mm))
    return ObstacleReading(
        stamp=time.monotonic(),
        left_mm=far_mm if left_mm is None else left_mm,
        right_mm=far_mm if right_mm is None else right_mm,
        raw=text,
    )


class CanCommandSender:
    def __init__(self, interface: str, channel: str, bitrate: int, can_id: int, reconnect_delay_s: float) -> None:
        self.interface = str(interface)
        self.channel = str(channel)
        self.bitrate = int(bitrate)
        self.can_id = int(can_id)
        self.reconnect_delay_s = max(0.05, float(reconnect_delay_s))
        self.bus = None
        self.last_reconnect_t = 0.0

    def open(self) -> bool:
        if can is None:
            return False
        self.close()
        try:
            try:
                self.bus = can.interface.Bus(interface=self.interface, channel=self.channel, bitrate=self.bitrate)
            except TypeError:
                self.bus = can.interface.Bus(bustype=self.interface, channel=self.channel, bitrate=self.bitrate)
            return True
        except Exception:
            self.bus = None
            return False

    def ensure_open(self) -> bool:
        if self.bus is not None:
            return True
        now = time.monotonic()
        if now - self.last_reconnect_t < self.reconnect_delay_s:
            return False
        self.last_reconnect_t = now
        return self.open()

    def close(self) -> None:
        if self.bus is not None:
            try:
                self.bus.shutdown()
            except Exception:
                pass
            self.bus = None

    def send(self, cmd: DriveCommand) -> bool:
        if not self.ensure_open():
            return False
        payload = self.pack(cmd)
        try:
            msg = can.Message(arbitration_id=self.can_id, is_extended_id=False, data=payload)
            self.bus.send(msg, timeout=0.02)
            return True
        except Exception:
            self.close()
            return False

    @staticmethod
    def pack(cmd: DriveCommand) -> bytes:
        vx = clamp_int(cmd.vx, -AXIS_SCALE, AXIS_SCALE)
        vy = clamp_int(cmd.vy, -AXIS_SCALE, AXIS_SCALE)
        wz = clamp_int(cmd.wz, -AXIS_SCALE, AXIS_SCALE)
        speed_level = clamp_int(cmd.speed_level if cmd.enable and not cmd.estop else 0, 0, 5)

        flags = FLAG_MECANUM
        if cmd.enable and speed_level > 0:
            flags |= FLAG_ENABLE
        if cmd.estop:
            flags |= FLAG_ESTOP
        if cmd.booster:
            flags |= FLAG_BOOSTER

        return struct.pack("<hhhBB", vx, vy, wz, flags & 0xFF, speed_level & 0xFF)


class CanResponseMonitor:
    def __init__(
        self,
        interface: str,
        channel: str,
        bitrate: int,
        response_ids: set[int],
        timeout_s: float,
        reconnect_delay_s: float,
    ) -> None:
        self.interface = str(interface)
        self.channel = str(channel)
        self.bitrate = int(bitrate)
        self.response_ids = set(response_ids)
        self.timeout_s = max(0.1, float(timeout_s))
        self.reconnect_delay_s = max(0.1, float(reconnect_delay_s))
        self._lock = threading.Lock()
        self._running = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._first_stamp = 0.0
        self._last_stamp = 0.0
        self._last_id = -1
        self._count = 0
        self._state = "disabled"

    def start(self) -> None:
        if not self.response_ids:
            self._state = "no_response_ids"
            return
        self._running.set()
        self._thread = threading.Thread(target=self._loop, name="tc275-response-monitor", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._running.clear()
        if self._thread is not None:
            self._thread.join(timeout=1.0)

    def has_seen(self) -> bool:
        with self._lock:
            return self._first_stamp > 0.0

    def snapshot(self, now: float) -> dict[str, object]:
        with self._lock:
            first_stamp = self._first_stamp
            last_stamp = self._last_stamp
            last_id = self._last_id
            count = self._count
            state = self._state
        age_s = None if last_stamp <= 0.0 else now - last_stamp
        return {
            "tc275_response_state": state,
            "tc275_response_seen": bool(first_stamp > 0.0),
            "tc275_response_fresh": bool(age_s is not None and age_s <= self.timeout_s),
            "tc275_response_age_s": age_s,
            "tc275_response_last_id": None if last_id < 0 else f"0x{last_id:X}",
            "tc275_response_count": count,
        }

    def _set_state(self, state: str) -> None:
        with self._lock:
            self._state = state

    def _record(self, msg_id: int) -> None:
        now = time.monotonic()
        with self._lock:
            if self._first_stamp <= 0.0:
                self._first_stamp = now
            self._last_stamp = now
            self._last_id = int(msg_id)
            self._count += 1
            self._state = "alive"

    def _open_bus(self):
        try:
            try:
                return can.interface.Bus(interface=self.interface, channel=self.channel, bitrate=self.bitrate)
            except TypeError:
                return can.interface.Bus(bustype=self.interface, channel=self.channel, bitrate=self.bitrate)
        except Exception:
            return None

    def _loop(self) -> None:
        if can is None:
            self._set_state("python_can_missing")
            return

        while self._running.is_set():
            bus = self._open_bus()
            if bus is None:
                self._set_state("can_reconnect")
                time.sleep(self.reconnect_delay_s)
                continue

            self._set_state("listening")
            try:
                while self._running.is_set():
                    msg = bus.recv(timeout=0.2)
                    if msg is None:
                        continue
                    if getattr(msg, "is_error_frame", False):
                        continue
                    msg_id = int(msg.arbitration_id)
                    if msg_id in self.response_ids:
                        self._record(msg_id)
            except Exception:
                self._set_state("can_error")
            finally:
                try:
                    bus.shutdown()
                except Exception:
                    pass
                time.sleep(self.reconnect_delay_s)


class DriveIntegrationNode(Node):
    def __init__(self) -> None:
        super().__init__("drive_integration_node")

        self.declare_parameter("mode", "camera")
        self.declare_parameter("camera_udp_host", "127.0.0.1")
        self.declare_parameter("camera_udp_port", 38470)
        self.declare_parameter("interface", "socketcan")
        self.declare_parameter("channel", "can0")
        self.declare_parameter("bitrate", 500000)
        self.declare_parameter("can_id", 0x200)
        self.declare_parameter("tc275_response_gate_enable", True)
        self.declare_parameter("tc275_response_ids", "0x100,0x102,0x210,0x211,0x400,0x02E")
        self.declare_parameter("tc275_response_timeout_s", 1.0)
        self.declare_parameter("loop_hz", 20.0)
        self.declare_parameter("camera_timeout_s", 0.5)
        self.declare_parameter("lidar_timeout_s", 0.5)
        self.declare_parameter("traffic_timeout_s", 0.8)
        self.declare_parameter("max_linear_mps", 0.3)
        self.declare_parameter("max_angular_rps", 1.0)
        self.declare_parameter("lidar_vx_axis_max", 700)
        self.declare_parameter("lidar_wz_axis_max", 900)
        self.declare_parameter("lidar_wz_sign", -1.0)
        self.declare_parameter("lidar_speed_level", 1)
        self.declare_parameter("straight_vx_axis", 500)
        self.declare_parameter("straight_speed_level", 1)
        self.declare_parameter("reconnect_delay_s", 0.25)
        self.declare_parameter("obstacle_lidar_enable", True)
        self.declare_parameter("obstacle_lidar_port", "")
        self.declare_parameter("obstacle_lidar_baudrate", 115200)
        self.declare_parameter("obstacle_lidar_timeout_s", 0.6)
        self.declare_parameter("obstacle_lidar_reconnect_s", 1.0)
        self.declare_parameter("obstacle_detect_mm", 300.0)
        self.declare_parameter("obstacle_clear_mm", 450.0)
        self.declare_parameter("obstacle_max_valid_mm", 8000.0)
        self.declare_parameter("obstacle_missing_distance_mm", 9000.0)
        self.declare_parameter("obstacle_trigger_count", 1)
        self.declare_parameter("obstacle_rearm_clear_count", 10)
        self.declare_parameter("obstacle_require_clear_before_first_trigger", False)
        self.declare_parameter("obstacle_strafe_vy_axis", 500)
        self.declare_parameter("obstacle_strafe_duration_s", 3.0)
        self.declare_parameter("obstacle_right_vy_sign", 1)
        self.declare_parameter("obstacle_speed_level", 1)
        self.declare_parameter("obstacle_both_stop_s", 1.0)
        self.declare_parameter("initial_lost_escape_enable", True)
        self.declare_parameter("initial_lost_stop_s", 10.0)
        self.declare_parameter("initial_lost_forward_s", 12.0)
        self.declare_parameter("initial_lost_forward_vx_axis", 500)
        self.declare_parameter("initial_lost_speed_level", 1)
        self.declare_parameter("pre_initial_lost_camera_vx_axis", 240)

        self.mode = str(self.get_parameter("mode").value).lower()
        self.camera_udp_host = str(self.get_parameter("camera_udp_host").value)
        self.camera_udp_port = int(self.get_parameter("camera_udp_port").value)
        self.tc275_response_gate_enable = bool(self.get_parameter("tc275_response_gate_enable").value)
        self.tc275_response_ids = parse_can_id_list(self.get_parameter("tc275_response_ids").value)
        self.tc275_response_timeout_s = max(0.1, float(self.get_parameter("tc275_response_timeout_s").value))
        self.camera_timeout_s = float(self.get_parameter("camera_timeout_s").value)
        self.lidar_timeout_s = float(self.get_parameter("lidar_timeout_s").value)
        self.traffic_timeout_s = float(self.get_parameter("traffic_timeout_s").value)
        self.max_linear_mps = max(1e-6, float(self.get_parameter("max_linear_mps").value))
        self.max_angular_rps = max(1e-6, float(self.get_parameter("max_angular_rps").value))
        self.lidar_vx_axis_max = int(self.get_parameter("lidar_vx_axis_max").value)
        self.lidar_wz_axis_max = int(self.get_parameter("lidar_wz_axis_max").value)
        self.lidar_wz_sign = float(self.get_parameter("lidar_wz_sign").value)
        self.lidar_speed_level = int(self.get_parameter("lidar_speed_level").value)
        self.straight_vx_axis = int(self.get_parameter("straight_vx_axis").value)
        self.straight_speed_level = int(self.get_parameter("straight_speed_level").value)
        self.obstacle_lidar_enable = bool(self.get_parameter("obstacle_lidar_enable").value)
        self.obstacle_lidar_port = str(self.get_parameter("obstacle_lidar_port").value).strip()
        self.obstacle_lidar_baudrate = int(self.get_parameter("obstacle_lidar_baudrate").value)
        self.obstacle_lidar_timeout_s = max(0.1, float(self.get_parameter("obstacle_lidar_timeout_s").value))
        self.obstacle_lidar_reconnect_s = max(0.2, float(self.get_parameter("obstacle_lidar_reconnect_s").value))
        self.obstacle_detect_mm = max(1.0, float(self.get_parameter("obstacle_detect_mm").value))
        self.obstacle_clear_mm = max(self.obstacle_detect_mm, float(self.get_parameter("obstacle_clear_mm").value))
        self.obstacle_max_valid_mm = max(self.obstacle_clear_mm, float(self.get_parameter("obstacle_max_valid_mm").value))
        self.obstacle_missing_distance_mm = max(
            self.obstacle_max_valid_mm + 1.0,
            float(self.get_parameter("obstacle_missing_distance_mm").value),
        )
        self.obstacle_trigger_count = max(1, int(self.get_parameter("obstacle_trigger_count").value))
        self.obstacle_rearm_clear_count = max(1, int(self.get_parameter("obstacle_rearm_clear_count").value))
        self.obstacle_require_clear_before_first_trigger = bool(
            self.get_parameter("obstacle_require_clear_before_first_trigger").value
        )
        self.obstacle_strafe_vy_axis = abs(int(self.get_parameter("obstacle_strafe_vy_axis").value))
        self.obstacle_strafe_duration_s = max(0.1, float(self.get_parameter("obstacle_strafe_duration_s").value))
        self.obstacle_right_vy_sign = 1 if int(self.get_parameter("obstacle_right_vy_sign").value) >= 0 else -1
        self.obstacle_speed_level = clamp_int(int(self.get_parameter("obstacle_speed_level").value), 0, 5)
        self.obstacle_both_stop_s = max(0.0, float(self.get_parameter("obstacle_both_stop_s").value))
        self.initial_lost_escape_enable = bool(self.get_parameter("initial_lost_escape_enable").value)
        self.initial_lost_stop_s = max(0.0, float(self.get_parameter("initial_lost_stop_s").value))
        self.initial_lost_forward_s = max(0.0, float(self.get_parameter("initial_lost_forward_s").value))
        self.initial_lost_forward_vx_axis = clamp_int(
            int(self.get_parameter("initial_lost_forward_vx_axis").value),
            -AXIS_SCALE,
            AXIS_SCALE,
        )
        self.initial_lost_speed_level = clamp_int(int(self.get_parameter("initial_lost_speed_level").value), 0, 5)
        self.pre_initial_lost_camera_vx_axis = abs(
            clamp_int(int(self.get_parameter("pre_initial_lost_camera_vx_axis").value), -AXIS_SCALE, AXIS_SCALE)
        )

        self._lock = threading.Lock()
        self._camera_cmd: Optional[DriveCommand] = None
        self._lidar_cmd: Optional[DriveCommand] = None
        self._traffic_signal = "NONE"
        self._traffic_stop = False
        self._traffic_stamp = 0.0
        self._obstacle_reading: Optional[ObstacleReading] = None
        self._obstacle_state = "disabled" if not self.obstacle_lidar_enable else "waiting"
        self._obstacle_port_active = ""
        self._obstacle_override_until = 0.0
        self._obstacle_override_cmd: Optional[DriveCommand] = None
        self._obstacle_both_stop_until = 0.0
        self._obstacle_both_stop_active = False
        self._obstacle_left_near_count = 0
        self._obstacle_right_near_count = 0
        self._obstacle_left_clear_count = 0
        self._obstacle_right_clear_count = 0
        self._obstacle_disarmed_sides = (
            {"left", "right"} if self.obstacle_require_clear_before_first_trigger else set()
        )
        self._estop = False
        self._running = threading.Event()
        self._running.set()
        self._last_status_t = 0.0
        self._last_selected_source = ""
        self._last_obstacle_log_t = 0.0
        self._last_can_ok = False
        self._tc275_start_seen = not self.tc275_response_gate_enable
        if not self.initial_lost_escape_enable:
            self._initial_lost_phase = "disabled"
        elif self._tc275_start_seen:
            self._initial_lost_phase = "armed"
        else:
            self._initial_lost_phase = "waiting_tc275"
        self._initial_lost_phase_until = 0.0
        self._initial_lost_transition_ready = False

        self.sender = CanCommandSender(
            str(self.get_parameter("interface").value),
            str(self.get_parameter("channel").value),
            int(self.get_parameter("bitrate").value),
            int(self.get_parameter("can_id").value),
            float(self.get_parameter("reconnect_delay_s").value),
        )
        self.response_monitor: Optional[CanResponseMonitor] = None
        if self.tc275_response_gate_enable:
            self.response_monitor = CanResponseMonitor(
                str(self.get_parameter("interface").value),
                str(self.get_parameter("channel").value),
                int(self.get_parameter("bitrate").value),
                self.tc275_response_ids,
                self.tc275_response_timeout_s,
                float(self.get_parameter("reconnect_delay_s").value),
            )
            self.response_monitor.start()

        self.pub_status = self.create_publisher(String, "/drive_integration/status", 5)
        self.create_subscription(Twist, "/cmd_vel", self._cmd_vel_cb, 5)
        self.create_subscription(Bool, "/estop", self._estop_cb, 5)
        self.create_subscription(Bool, "/use_lidar", self._use_lidar_cb, 5)
        self.create_subscription(String, "/drive_mode", self._drive_mode_cb, 5)
        self.create_subscription(Int32, "/lidar_vx_axis_max", self._lidar_vx_axis_max_cb, 5)

        self._udp_thread = threading.Thread(target=self._udp_loop, daemon=True)
        self._udp_thread.start()
        self._obstacle_thread: Optional[threading.Thread] = None
        if self.obstacle_lidar_enable:
            self._obstacle_thread = threading.Thread(target=self._obstacle_lidar_loop, daemon=True)
            self._obstacle_thread.start()

        loop_hz = max(1.0, float(self.get_parameter("loop_hz").value))
        self.timer = self.create_timer(1.0 / loop_hz, self._timer_cb)

        self.get_logger().info(
            f"drive integration started: mode={self.mode}, camera_udp={self.camera_udp_host}:{self.camera_udp_port}, "
            f"can={self.sender.interface}:{self.sender.channel}, id=0x{self.sender.can_id:X}"
        )
        if self.obstacle_lidar_enable:
            port_text = self.obstacle_lidar_port or "auto"
            self.get_logger().info(
                "camera obstacle lidar armed: "
                f"port={port_text}, detect<={self.obstacle_detect_mm:.0f}mm, "
                f"trigger_count={self.obstacle_trigger_count}, strafe_vy={self.obstacle_strafe_vy_axis}, "
                f"duration={self.obstacle_strafe_duration_s:.1f}s"
            )
        if self.initial_lost_escape_enable:
            self.get_logger().info(
                "initial lost escape configured: "
                f"pre_lost_straight_vx={self.pre_initial_lost_camera_vx_axis}, "
                f"stop={self.initial_lost_stop_s:.1f}s, "
                f"forward_vx={self.initial_lost_forward_vx_axis}, "
                f"forward={self.initial_lost_forward_s:.1f}s"
            )
        if self.tc275_response_gate_enable:
            ids_text = ",".join(f"0x{msg_id:X}" for msg_id in sorted(self.tc275_response_ids))
            self.get_logger().info(f"TC275 response gate enabled: waiting for CAN ids [{ids_text}]")

    def _udp_loop(self) -> None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((self.camera_udp_host, self.camera_udp_port))
        sock.settimeout(0.2)

        while self._running.is_set():
            try:
                data, _addr = sock.recvfrom(2048)
            except socket.timeout:
                continue
            except Exception as exc:
                self.get_logger().warn(f"camera UDP receive error: {exc}")
                continue

            try:
                packet = json.loads(data.decode("utf-8"))
                cmd = DriveCommand(
                    source="camera",
                    stamp=time.monotonic(),
                    vx=clamp_int(packet.get("vx", 0), -AXIS_SCALE, AXIS_SCALE),
                    vy=clamp_int(packet.get("vy", 0), -AXIS_SCALE, AXIS_SCALE),
                    wz=clamp_int(packet.get("wz", 0), -AXIS_SCALE, AXIS_SCALE),
                    speed_level=clamp_int(packet.get("speed_level", 0), 0, 5),
                    enable=bool(packet.get("enable", False)),
                    booster=bool(packet.get("booster", False)),
                    estop=bool(packet.get("estop", False)),
                    detail=str(packet.get("control_mode", packet.get("active_source", ""))),
                    lane_mode=str(packet.get("lane_mode", "")),
                    lane_quality=float(packet.get("lane_quality", 0.0) or 0.0),
                    lane_left_pixels=max(0, int(packet.get("lane_left_pixels", packet.get("left_pixels", 0)) or 0)),
                    lane_right_pixels=max(0, int(packet.get("lane_right_pixels", packet.get("right_pixels", 0)) or 0)),
                    lane_both_visible=bool(packet.get("lane_both_visible", False)),
                )
                signal = str(
                    packet.get("signal", packet.get("signal_state", packet.get("traffic_signal", "NONE")))
                    or "NONE"
                ).upper()
                traffic_stop = (
                    signal == "RED"
                    or bool(packet.get("traffic_stop", False))
                    or str(packet.get("control_mode", "")).upper() == "TRAFFIC_STOP"
                    or str(packet.get("active_source", "")).upper().startswith("TRAFFIC_STOP")
                )
                with self._lock:
                    self._camera_cmd = cmd
                    self._traffic_signal = signal
                    self._traffic_stop = traffic_stop
                    self._traffic_stamp = cmd.stamp
            except Exception as exc:
                self.get_logger().warn(f"bad camera UDP packet: {exc}")

        sock.close()

    def _candidate_obstacle_ports(self) -> list[str]:
        if self.obstacle_lidar_port:
            return [self.obstacle_lidar_port]

        ports: list[str] = []
        patterns = [
            "/dev/serial/by-id/*Arduino*",
            "/dev/serial/by-id/*Mega*",
            "/dev/serial/by-id/*USB*",
            "/dev/ttyACM*",
            "/dev/ttyUSB*",
        ]
        for pattern in patterns:
            for path in sorted(glob.glob(pattern)):
                if path not in ports:
                    ports.append(path)
        return ports

    def _obstacle_lidar_loop(self) -> None:
        if serial is None:
            with self._lock:
                self._obstacle_state = "pyserial_missing"
            self.get_logger().warn("obstacle lidar disabled: pyserial is not installed")
            return

        while self._running.is_set():
            ser = None
            active_port = ""
            for port in self._candidate_obstacle_ports():
                if not self._running.is_set():
                    return
                try:
                    ser = serial.Serial(port, self.obstacle_lidar_baudrate, timeout=0.05)
                    active_port = port
                    with self._lock:
                        self._obstacle_state = "connected"
                        self._obstacle_port_active = active_port
                    self.get_logger().info(f"obstacle lidar serial connected: {active_port}")
                    break
                except Exception:
                    ser = None

            if ser is None:
                now = time.monotonic()
                with self._lock:
                    self._obstacle_state = "no_serial_port"
                    self._obstacle_port_active = ""
                if now - self._last_obstacle_log_t >= 5.0:
                    self.get_logger().warn("obstacle lidar serial not found; retrying")
                    self._last_obstacle_log_t = now
                time.sleep(self.obstacle_lidar_reconnect_s)
                continue

            try:
                while self._running.is_set():
                    raw_line = ser.readline()
                    if not raw_line:
                        continue
                    reading = parse_obstacle_lidar_line(raw_line, self.obstacle_missing_distance_mm)
                    if reading is None:
                        continue
                    with self._lock:
                        self._obstacle_reading = reading
                        self._update_obstacle_counts_locked(reading)
                        self._obstacle_state = "sample"
                        self._obstacle_port_active = active_port
            except Exception as exc:
                with self._lock:
                    self._obstacle_state = "serial_error"
                    self._obstacle_port_active = ""
                self.get_logger().warn(f"obstacle lidar serial error: {exc}")
            finally:
                try:
                    ser.close()
                except Exception:
                    pass
                time.sleep(self.obstacle_lidar_reconnect_s)

    def _cmd_vel_cb(self, msg: Twist) -> None:
        vx_ratio = clamp_float(msg.linear.x / self.max_linear_mps, -1.0, 1.0)
        wz_ratio = clamp_float(msg.angular.z / self.max_angular_rps, -1.0, 1.0)

        wz_abs = abs(wz_ratio)
        if wz_abs > 0.3:
            vx_scale = max(0.0, 1.0 - (wz_abs - 0.3) / 0.7)
            vx_ratio *= vx_scale

        vx = int(vx_ratio * self.lidar_vx_axis_max)
        vy = 0
        wz = int(self.lidar_wz_sign * wz_ratio * self.lidar_wz_axis_max)
        enable = not (vx == 0 and vy == 0 and wz == 0)

        cmd = DriveCommand(
            source="lidar",
            stamp=time.monotonic(),
            vx=vx,
            vy=vy,
            wz=wz,
            speed_level=self.lidar_speed_level if enable else 0,
            enable=enable,
            detail="cmd_vel",
        )
        with self._lock:
            self._lidar_cmd = cmd

    def _lidar_vx_axis_max_cb(self, msg: Int32) -> None:
        value = clamp_int(int(msg.data), 0, AXIS_SCALE)
        if value != self.lidar_vx_axis_max:
            self.lidar_vx_axis_max = value
            self.get_logger().info(f"lidar vx axis max changed: {self.lidar_vx_axis_max}")

    def _estop_cb(self, msg: Bool) -> None:
        with self._lock:
            self._estop = bool(msg.data)

    def _use_lidar_cb(self, msg: Bool) -> None:
        self._set_mode("lidar" if bool(msg.data) else "camera")

    def _drive_mode_cb(self, msg: String) -> None:
        self._set_mode(str(msg.data).strip().lower())

    def _set_mode(self, mode: str) -> None:
        if mode not in ("camera", "lidar", "auto", "stop", "straight"):
            self.get_logger().warn(f"ignored invalid drive mode: {mode}")
            return
        if mode != self.mode:
            self.mode = mode
            self.get_logger().info(f"drive mode changed: {self.mode}")

    def _obstacle_blocked(self, distance_mm: Optional[float]) -> bool:
        if distance_mm is None:
            return False
        if distance_mm <= 0.0:
            return False
        if distance_mm > self.obstacle_max_valid_mm:
            return False
        return distance_mm <= self.obstacle_detect_mm

    def _obstacle_clear(self, distance_mm: Optional[float]) -> bool:
        if distance_mm is None:
            return True
        if distance_mm <= 0.0:
            return True
        if distance_mm > self.obstacle_max_valid_mm:
            return True
        return distance_mm >= self.obstacle_clear_mm

    def _update_obstacle_counts_locked(self, reading: ObstacleReading) -> None:
        left_blocked = self._obstacle_blocked(reading.left_mm)
        right_blocked = self._obstacle_blocked(reading.right_mm)
        left_clear = self._obstacle_clear(reading.left_mm)
        right_clear = self._obstacle_clear(reading.right_mm)

        self._obstacle_left_near_count = self._obstacle_left_near_count + 1 if left_blocked else 0
        self._obstacle_right_near_count = self._obstacle_right_near_count + 1 if right_blocked else 0
        self._obstacle_left_clear_count = self._obstacle_left_clear_count + 1 if left_clear else 0
        self._obstacle_right_clear_count = self._obstacle_right_clear_count + 1 if right_clear else 0

        if self._obstacle_left_clear_count >= self.obstacle_rearm_clear_count:
            self._obstacle_disarmed_sides.discard("left")
        if self._obstacle_right_clear_count >= self.obstacle_rearm_clear_count:
            self._obstacle_disarmed_sides.discard("right")

    def _obstacle_override_for_camera(
        self,
        now: float,
        camera_cmd: Optional[DriveCommand],
        camera_fresh: bool,
    ) -> Optional[DriveCommand]:
        if not self.obstacle_lidar_enable:
            return None

        if self._obstacle_override_until > now and self._obstacle_override_cmd is not None:
            active = self._obstacle_override_cmd
            return DriveCommand(
                source=active.source,
                stamp=now,
                vx=active.vx,
                vy=active.vy,
                wz=active.wz,
                speed_level=active.speed_level,
                enable=active.enable,
                booster=active.booster,
                estop=active.estop,
                detail=f"{active.detail}, remain={self._obstacle_override_until - now:.1f}s",
            )

        if self._obstacle_override_cmd is not None:
            self._obstacle_override_cmd = None
            self._obstacle_override_until = 0.0

        if self._obstacle_both_stop_active:
            if now < self._obstacle_both_stop_until:
                return DriveCommand.stop(
                    "obstacle_both_stop",
                    f"both_obstacles_stop_then_lane remain={self._obstacle_both_stop_until - now:.1f}s",
                )
            self._obstacle_both_stop_active = False
            self._obstacle_both_stop_until = 0.0
            with self._lock:
                self._obstacle_disarmed_sides.update(("left", "right"))
            self.get_logger().info("both obstacle stop done; disarming obstacle override and returning to lane drive")
            return None

        if not camera_fresh or camera_cmd is None or not camera_cmd.enable:
            return None

        with self._lock:
            reading = self._obstacle_reading
            left_near_count = self._obstacle_left_near_count
            right_near_count = self._obstacle_right_near_count
            disarmed_sides = set(self._obstacle_disarmed_sides)

        if reading is None or not reading.fresh(now, self.obstacle_lidar_timeout_s):
            return None

        left_trigger = left_near_count >= self.obstacle_trigger_count and "left" not in disarmed_sides
        right_trigger = right_near_count >= self.obstacle_trigger_count and "right" not in disarmed_sides

        if left_trigger and right_trigger:
            detail = (
                f"both_obstacles L={reading.left_mm:.0f}mm({left_near_count}) "
                f"R={reading.right_mm:.0f}mm({right_near_count}) -> stop_then_lane"
            )
            if self.obstacle_both_stop_s <= 0.0:
                with self._lock:
                    self._obstacle_disarmed_sides.update(("left", "right"))
                self.get_logger().info(detail)
                return None
            self._obstacle_both_stop_active = True
            self._obstacle_both_stop_until = now + self.obstacle_both_stop_s
            self.get_logger().info(f"{detail}, duration={self.obstacle_both_stop_s:.1f}s")
            return DriveCommand.stop(
                "obstacle_both_stop",
                f"{detail}, remain={self.obstacle_both_stop_s:.1f}s",
            )
        if not left_trigger and not right_trigger:
            return None

        if left_trigger:
            vy = self.obstacle_right_vy_sign * self.obstacle_strafe_vy_axis
            side = "left"
            detail = f"left_obstacle L={reading.left_mm:.0f}mm count={left_near_count} -> shift_right"
        else:
            vy = -self.obstacle_right_vy_sign * self.obstacle_strafe_vy_axis
            side = "right"
            detail = f"right_obstacle R={reading.right_mm:.0f}mm count={right_near_count} -> shift_left"

        cmd = DriveCommand(
            source="obstacle_strafe",
            stamp=now,
            vx=0,
            vy=vy,
            wz=0,
            speed_level=self.obstacle_speed_level,
            enable=self.obstacle_speed_level > 0 and vy != 0,
            detail=f"{detail}, duration={self.obstacle_strafe_duration_s:.1f}s",
        )
        self._obstacle_override_cmd = cmd
        self._obstacle_override_until = now + self.obstacle_strafe_duration_s
        with self._lock:
            self._obstacle_disarmed_sides.add(side)
        return cmd

    def _tc275_ready_for_start(self) -> bool:
        if not self.tc275_response_gate_enable:
            return True
        if self._tc275_start_seen:
            return True
        if self.response_monitor is not None and self.response_monitor.has_seen():
            self._tc275_start_seen = True
            if self._initial_lost_phase == "waiting_tc275":
                self._initial_lost_phase = "armed"
                self._initial_lost_transition_ready = False
            self.get_logger().info("TC275 response detected; initial lost sequence is now armed")
            return True
        return False

    def _camera_lost_detected(self, camera_cmd: Optional[DriveCommand], camera_fresh: bool) -> bool:
        if not camera_fresh or camera_cmd is None:
            return False
        detail = str(camera_cmd.detail or "").upper()
        return "LOST" in detail

    def _initial_lost_escape_for_camera(
        self,
        now: float,
        camera_cmd: Optional[DriveCommand],
        camera_fresh: bool,
    ) -> Optional[DriveCommand]:
        if not self.initial_lost_escape_enable or self._initial_lost_phase in ("disabled", "done"):
            return None

        if self._initial_lost_phase == "stopping":
            if now < self._initial_lost_phase_until:
                return DriveCommand.stop(
                    "initial_lost_stop",
                    f"first_lost_stop remain={self._initial_lost_phase_until - now:.1f}s",
                )
            self._initial_lost_phase = "forward"
            self._initial_lost_phase_until = now + self.initial_lost_forward_s
            self.get_logger().info(
                f"initial lost escape forward: vx={self.initial_lost_forward_vx_axis}, "
                f"duration={self.initial_lost_forward_s:.1f}s"
            )

        if self._initial_lost_phase == "forward":
            if now < self._initial_lost_phase_until:
                enable = self.initial_lost_forward_vx_axis != 0 and self.initial_lost_speed_level > 0
                return DriveCommand(
                    source="initial_lost_forward",
                    stamp=now,
                    vx=self.initial_lost_forward_vx_axis,
                    vy=0,
                    wz=0,
                    speed_level=self.initial_lost_speed_level if enable else 0,
                    enable=enable,
                    detail=f"first_lost_forward remain={self._initial_lost_phase_until - now:.1f}s",
                    lane_mode="" if camera_cmd is None else camera_cmd.lane_mode,
                    lane_quality=0.0 if camera_cmd is None else camera_cmd.lane_quality,
                    lane_left_pixels=0 if camera_cmd is None else camera_cmd.lane_left_pixels,
                    lane_right_pixels=0 if camera_cmd is None else camera_cmd.lane_right_pixels,
                    lane_both_visible=False if camera_cmd is None else camera_cmd.lane_both_visible,
                )
            self._initial_lost_phase = "done"
            self._initial_lost_phase_until = 0.0
            self.get_logger().info("initial lost escape done; returning to camera selection")
            return None

        if self._initial_lost_phase == "armed" and camera_fresh and camera_cmd is not None:
            if not self._camera_lost_detected(camera_cmd, camera_fresh):
                if not self._initial_lost_transition_ready:
                    self.get_logger().info(
                        f"initial lost trigger is now transition-ready from camera ({camera_cmd.detail})"
                    )
                self._initial_lost_transition_ready = True

        if (
            self._initial_lost_phase == "armed"
            and self._initial_lost_transition_ready
            and self._camera_lost_detected(camera_cmd, camera_fresh)
        ):
            self._initial_lost_phase = "stopping"
            self._initial_lost_phase_until = now + self.initial_lost_stop_s
            self.get_logger().info(f"initial lost detected from camera ({camera_cmd.detail}); stopping first")
            return DriveCommand.stop(
                "initial_lost_stop",
                f"first_lost_stop remain={self.initial_lost_stop_s:.1f}s",
            )

        return None

    def _pre_initial_lost_camera_limit(
        self,
        now: float,
        camera_cmd: Optional[DriveCommand],
        camera_fresh: bool,
    ) -> DriveCommand:
        if camera_cmd is None or not camera_fresh:
            return DriveCommand.stop("camera_timeout", "camera_timeout")
        if (
            not self.initial_lost_escape_enable
            or self._initial_lost_phase != "armed"
            or self.pre_initial_lost_camera_vx_axis <= 0
            or camera_cmd.estop
        ):
            return camera_cmd

        return DriveCommand(
            source="pre_lost_straight",
            stamp=now,
            vx=self.pre_initial_lost_camera_vx_axis,
            vy=0,
            wz=0,
            speed_level=camera_cmd.speed_level,
            enable=True,
            booster=False,
            estop=camera_cmd.estop,
            detail=f"{camera_cmd.detail}; pre_first_lost_straight vx={self.pre_initial_lost_camera_vx_axis}",
            lane_mode=camera_cmd.lane_mode,
            lane_quality=camera_cmd.lane_quality,
            lane_left_pixels=camera_cmd.lane_left_pixels,
            lane_right_pixels=camera_cmd.lane_right_pixels,
            lane_both_visible=camera_cmd.lane_both_visible,
        )

    def _camera_command_with_overrides(
        self,
        now: float,
        camera_cmd: Optional[DriveCommand],
        camera_fresh: bool,
    ) -> DriveCommand:
        if not self._tc275_ready_for_start():
            return DriveCommand.stop("waiting_tc275_response", "waiting_tc275_response")

        initial_lost_cmd = self._initial_lost_escape_for_camera(now, camera_cmd, camera_fresh)
        if initial_lost_cmd is not None:
            return initial_lost_cmd

        obstacle_cmd = self._obstacle_override_for_camera(now, camera_cmd, camera_fresh)
        if obstacle_cmd is not None:
            return obstacle_cmd

        return self._pre_initial_lost_camera_limit(now, camera_cmd, camera_fresh)

    def _select_command(self) -> DriveCommand:
        now = time.monotonic()
        with self._lock:
            estop = self._estop
            camera_cmd = self._camera_cmd
            lidar_cmd = self._lidar_cmd
            traffic_signal = self._traffic_signal
            traffic_stop = self._traffic_stop
            traffic_stamp = self._traffic_stamp

        if estop:
            return DriveCommand.stop("estop", "estop")

        camera_fresh = camera_cmd is not None and camera_cmd.fresh(now, self.camera_timeout_s)
        lidar_fresh = lidar_cmd is not None and lidar_cmd.fresh(now, self.lidar_timeout_s)
        traffic_fresh = traffic_stamp > 0.0 and (now - traffic_stamp) <= self.traffic_timeout_s

        if traffic_fresh and traffic_stop:
            return DriveCommand.stop("traffic_red", f"traffic_{traffic_signal}")

        if self.mode == "stop":
            return DriveCommand.stop("mode_stop", "mode_stop")
        if self.mode == "straight":
            return DriveCommand(
                source="entry_straight",
                stamp=now,
                vx=self.straight_vx_axis,
                vy=0,
                wz=0,
                speed_level=self.straight_speed_level,
                enable=self.straight_vx_axis != 0 and self.straight_speed_level > 0,
                detail="traffic_entry_straight",
            )
        if self.mode == "camera":
            return self._camera_command_with_overrides(now, camera_cmd, camera_fresh)
        if self.mode == "lidar":
            return lidar_cmd if lidar_fresh else DriveCommand.stop("lidar_timeout", "lidar_timeout")

        if lidar_fresh and lidar_cmd is not None and lidar_cmd.enable:
            return lidar_cmd
        if camera_fresh and camera_cmd is not None:
            return self._camera_command_with_overrides(now, camera_cmd, camera_fresh)
        if lidar_fresh and lidar_cmd is not None:
            return lidar_cmd
        return DriveCommand.stop("no_fresh_command", "no_fresh_command")

    def _timer_cb(self) -> None:
        cmd = self._select_command()
        if cmd.source != self._last_selected_source:
            self._last_selected_source = cmd.source
            self.get_logger().info(f"selected source: {cmd.source} ({cmd.detail})")

        if can is None:
            self._last_can_ok = False
            self._publish_status(cmd, "python_can_missing")
            return

        self._last_can_ok = self.sender.send(cmd)
        self._publish_status(cmd, "can_ok" if self._last_can_ok else "can_reconnect")

    def _publish_status(self, cmd: DriveCommand, can_state: str) -> None:
        now = time.monotonic()
        if now - self._last_status_t < 0.5:
            return
        self._last_status_t = now
        with self._lock:
            traffic_signal = self._traffic_signal
            traffic_stop = self._traffic_stop
            traffic_stamp = self._traffic_stamp
            obstacle_reading = self._obstacle_reading
            obstacle_state = self._obstacle_state
            obstacle_port = self._obstacle_port_active
            obstacle_left_near_count = self._obstacle_left_near_count
            obstacle_right_near_count = self._obstacle_right_near_count
            obstacle_left_clear_count = self._obstacle_left_clear_count
            obstacle_right_clear_count = self._obstacle_right_clear_count
            obstacle_disarmed_sides = sorted(self._obstacle_disarmed_sides)
        traffic_age_s = None if traffic_stamp <= 0.0 else now - traffic_stamp
        traffic_fresh = traffic_age_s is not None and traffic_age_s <= self.traffic_timeout_s
        obstacle_age_s = None if obstacle_reading is None else now - obstacle_reading.stamp
        obstacle_fresh = (
            obstacle_age_s is not None
            and obstacle_age_s <= self.obstacle_lidar_timeout_s
        )
        obstacle_left_mm = None if obstacle_reading is None else obstacle_reading.left_mm
        obstacle_right_mm = None if obstacle_reading is None else obstacle_reading.right_mm
        tc275_status = (
            {
                "tc275_response_state": "disabled",
                "tc275_response_seen": bool(self._tc275_start_seen),
                "tc275_response_fresh": False,
                "tc275_response_age_s": None,
                "tc275_response_last_id": None,
                "tc275_response_count": 0,
            }
            if self.response_monitor is None
            else self.response_monitor.snapshot(now)
        )
        status = {
            "mode": self.mode,
            "selected": cmd.source,
            "detail": cmd.detail,
            "lane_mode": cmd.lane_mode,
            "lane_quality": cmd.lane_quality,
            "lane_left_pixels": cmd.lane_left_pixels,
            "lane_right_pixels": cmd.lane_right_pixels,
            "lane_both_visible": cmd.lane_both_visible,
            "vx": cmd.vx,
            "vy": cmd.vy,
            "wz": cmd.wz,
            "speed_level": cmd.speed_level,
            "lidar_vx_axis_max": self.lidar_vx_axis_max,
            "enable": cmd.enable,
            "can": can_state,
            "tc275_start_gate_enabled": bool(self.tc275_response_gate_enable),
            "tc275_start_seen": bool(self._tc275_start_seen),
            "traffic_signal": traffic_signal,
            "traffic_stop": bool(traffic_stop and traffic_fresh),
            "traffic_fresh": bool(traffic_fresh),
            "traffic_age_s": traffic_age_s,
            "obstacle_lidar_enabled": bool(self.obstacle_lidar_enable),
            "obstacle_state": obstacle_state,
            "obstacle_port": obstacle_port,
            "obstacle_fresh": bool(obstacle_fresh),
            "obstacle_age_s": obstacle_age_s,
            "obstacle_left_mm": obstacle_left_mm,
            "obstacle_right_mm": obstacle_right_mm,
            "obstacle_left_near_count": obstacle_left_near_count,
            "obstacle_right_near_count": obstacle_right_near_count,
            "obstacle_left_clear_count": obstacle_left_clear_count,
            "obstacle_right_clear_count": obstacle_right_clear_count,
            "obstacle_disarmed_sides": obstacle_disarmed_sides,
            "obstacle_trigger_count": self.obstacle_trigger_count,
            "obstacle_override_active": bool(self._obstacle_override_until > now),
            "obstacle_override_remaining_s": max(0.0, self._obstacle_override_until - now),
            "obstacle_both_stop_active": bool(self._obstacle_both_stop_active and self._obstacle_both_stop_until > now),
            "obstacle_both_stop_remaining_s": max(0.0, self._obstacle_both_stop_until - now),
            "initial_lost_phase": self._initial_lost_phase,
            "initial_lost_remaining_s": max(0.0, self._initial_lost_phase_until - now),
            "pre_initial_lost_camera_vx_axis": self.pre_initial_lost_camera_vx_axis,
        }
        status.update(tc275_status)
        self.pub_status.publish(String(data=json.dumps(status, separators=(",", ":"))))

    def destroy_node(self) -> None:
        self._running.clear()
        if self.response_monitor is not None:
            self.response_monitor.stop()
        stop_cmd = DriveCommand.stop("shutdown", "shutdown")
        for _ in range(6):
            self.sender.send(stop_cmd)
            time.sleep(0.03)
        self.sender.close()
        super().destroy_node()


def main(args=None) -> None:
    rclpy.init(args=args)
    node = DriveIntegrationNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
