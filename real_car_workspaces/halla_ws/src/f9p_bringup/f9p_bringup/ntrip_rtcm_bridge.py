#!/usr/bin/env python3
"""Relay NTRIP RTCM corrections to a u-blox ZED-F9P serial input.

Credentials are intentionally read only from ``NTRIP_USERNAME`` and
``NTRIP_PASSWORD``.  They are never declared as ROS parameters or written to
logs, so ``ros2 param dump`` cannot expose them.
"""

import base64
import math
import os
import socket
import threading
import time

import rclpy
import serial
from nmea_msgs.msg import Sentence
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from sensor_msgs.msg import NavSatFix, NavSatStatus
from std_msgs.msg import Bool, String, UInt64


def nmea_checksum(body):
    checksum = 0
    for character in body:
        checksum ^= ord(character)
    return f"{checksum:02X}"


def degrees_to_nmea_latitude(latitude_deg):
    hemisphere = "N" if latitude_deg >= 0.0 else "S"
    absolute = abs(float(latitude_deg))
    degrees = int(absolute)
    minutes = (absolute - degrees) * 60.0
    return f"{degrees:02d}{minutes:08.5f}", hemisphere


def degrees_to_nmea_longitude(longitude_deg):
    hemisphere = "E" if longitude_deg >= 0.0 else "W"
    absolute = abs(float(longitude_deg))
    degrees = int(absolute)
    minutes = (absolute - degrees) * 60.0
    return f"{degrees:03d}{minutes:08.5f}", hemisphere


def make_gga(latitude_deg, longitude_deg, altitude_m, now_utc=None):
    """Build a caster-position GGA sentence for startup fallback."""
    values = (latitude_deg, longitude_deg, altitude_m)
    if not all(math.isfinite(float(value)) for value in values):
        raise ValueError("fallback GGA position must be finite")
    if not -90.0 <= float(latitude_deg) <= 90.0:
        raise ValueError("latitude must be in [-90, 90]")
    if not -180.0 <= float(longitude_deg) <= 180.0:
        raise ValueError("longitude must be in [-180, 180]")

    now_utc = time.gmtime() if now_utc is None else now_utc
    utc = f"{now_utc.tm_hour:02d}{now_utc.tm_min:02d}{now_utc.tm_sec:02d}.00"
    latitude, north_south = degrees_to_nmea_latitude(latitude_deg)
    longitude, east_west = degrees_to_nmea_longitude(longitude_deg)
    body = (
        f"GPGGA,{utc},{latitude},{north_south},{longitude},{east_west},"
        f"1,12,1.0,{float(altitude_m):.1f},M,20.5,M,,"
    )
    return f"${body}*{nmea_checksum(body)}\r\n".encode("ascii")


def navsat_fix_to_gga(message, fallback_altitude_m=0.0, now_utc=None):
    """Convert a valid live NavSatFix into the GGA required by VRS."""
    try:
        status = int(message.status.status)
        latitude = float(message.latitude)
        longitude = float(message.longitude)
        altitude = float(message.altitude)
        fallback_altitude = float(fallback_altitude_m)
    except (AttributeError, TypeError, ValueError):
        return None
    if status < NavSatStatus.STATUS_FIX:
        return None
    if not math.isfinite(latitude) or not math.isfinite(longitude):
        return None
    if not math.isfinite(altitude):
        altitude = fallback_altitude
    try:
        return make_gga(latitude, longitude, altitude, now_utc)
    except ValueError:
        return None


def normalize_gga(sentence):
    """Return a checksum-valid GGA sentence with CRLF, or ``None``."""
    if isinstance(sentence, bytes):
        try:
            text = sentence.decode("ascii").strip()
        except UnicodeDecodeError:
            return None
    else:
        text = str(sentence).strip()
    if not text.startswith("$"):
        return None

    body, separator, checksum_text = text[1:].partition("*")
    if separator != "*" or len(checksum_text) != 2:
        return None
    talker_and_type = body.split(",", 1)[0]
    if len(talker_and_type) != 5 or not talker_and_type.endswith("GGA"):
        return None
    try:
        expected_checksum = int(checksum_text, 16)
    except ValueError:
        return None
    actual_checksum = 0
    for character in body:
        actual_checksum ^= ord(character)
    if actual_checksum != expected_checksum:
        return None
    try:
        return (text + "\r\n").encode("ascii")
    except UnicodeEncodeError:
        return None


def serial_devices_are_same(first_device, second_device):
    """Compare serial device paths, resolving live symlinks when possible."""
    first = os.path.realpath(os.path.abspath(str(first_device)))
    second = os.path.realpath(os.path.abspath(str(second_device)))
    if first == second:
        return True
    try:
        return os.path.samefile(first, second)
    except (FileNotFoundError, OSError):
        return False


def build_ntrip_request(host, port, mountpoint, username, password):
    """Build an NTRIP v1 HTTP request without logging credentials."""
    host = str(host).strip()
    mountpoint = str(mountpoint).strip().lstrip("/")
    if not host or not mountpoint or not username or not password:
        raise ValueError(
            "host, mountpoint, username, and password are required"
        )
    invalid_host = "\r" in host or "\n" in host
    invalid_mountpoint = "\r" in mountpoint or "\n" in mountpoint
    if invalid_host or invalid_mountpoint:
        raise ValueError("host and mountpoint must not contain line breaks")
    token = base64.b64encode(
        f"{username}:{password}".encode("utf-8")
    ).decode("ascii")
    request = (
        f"GET /{mountpoint} HTTP/1.0\r\n"
        f"Host: {host}:{int(port)}\r\n"
        "User-Agent: NTRIP f9p_bringup/1.0\r\n"
        f"Authorization: Basic {token}\r\n"
        "Ntrip-Version: Ntrip/1.0\r\n"
        "Connection: close\r\n"
        "\r\n"
    )
    return request.encode("ascii")


def read_ntrip_response(sock, maximum_header_bytes=16384):
    """Read a valid HTTP or canonical one-line ICY NTRIP response.

    NTRIP v1 casters are allowed to answer with only ``ICY 200 OK\\r\\n``
    before streaming binary RTCM. Waiting unconditionally for an HTTP-style
    blank line would hang on those casters.
    """
    response = bytearray()

    while True:
        line_end = response.find(b"\n")
        if line_end >= 0:
            first_line_bytes = bytes(response[:line_end]).rstrip(b"\r")
            first_line = first_line_bytes.decode("latin1", errors="replace")
            fields = first_line.split()

            if fields and fields[0] == "SOURCETABLE":
                raise ConnectionError(
                    f"NTRIP caster returned a source table: {first_line}"
                )

            if fields and fields[0] == "ICY":
                if len(fields) < 2 or fields[1] != "200":
                    raise ConnectionError(
                        f"NTRIP caster rejected connection: {first_line}"
                    )
                payload = bytes(response[line_end + 1:])
                if payload.startswith(b"\r\n"):
                    payload = payload[2:]
                elif payload.startswith(b"\n"):
                    payload = payload[1:]
                return first_line, payload

            if fields and fields[0].startswith("HTTP/"):
                if len(fields) < 2 or fields[1] != "200":
                    raise ConnectionError(
                        f"NTRIP caster rejected connection: {first_line}"
                    )
                delimiter = b"\r\n\r\n"
                delimiter_index = response.find(delimiter)
                if delimiter_index < 0:
                    delimiter = b"\n\n"
                    delimiter_index = response.find(delimiter)
                if delimiter_index >= 0:
                    header = bytes(response[:delimiter_index])
                    payload_start = delimiter_index + len(delimiter)
                    payload = bytes(response[payload_start:])
                    if b"content-type: gnss/sourcetable" in header.lower():
                        raise ConnectionError(
                            "NTRIP caster returned a source table "
                            "instead of RTCM"
                        )
                    if payload.lstrip().startswith(b"SOURCETABLE"):
                        raise ConnectionError(
                            "NTRIP caster returned a source table "
                            "instead of RTCM"
                        )
                    return first_line, payload
            elif fields:
                raise ConnectionError(
                    f"Unsupported NTRIP response: {first_line}"
                )

        chunk = sock.recv(1024)
        if not chunk:
            raise ConnectionError(
                "caster closed while sending response header"
            )
        response.extend(chunk)
        if len(response) > maximum_header_bytes:
            raise ConnectionError("NTRIP response header is too large")


class NtripRtcmBridge(Node):
    """Fetch RTCM from an NTRIP caster and write it to the F9P UART input."""

    def __init__(self):
        super().__init__("ntrip_rtcm_bridge")

        self.declare_parameter("caster_host", "")
        self.declare_parameter("caster_port", 2101)
        self.declare_parameter("mountpoint", "")
        self.declare_parameter("nmea_topic", "/nmea")
        self.declare_parameter("fix_topic", "/gps1/fix")
        self.declare_parameter(
            "ubx_device",
            "/dev/serial/by-id/"
            "usb-u-blox_AG_-_www.u-blox.com_u-blox_GNSS_receiver-if00",
        )
        self.declare_parameter(
            "rtcm_device",
            "/dev/serial/by-id/"
            "usb-u-blox_AG_F9P__ZED_UART1_DBW8P3R9-if00-port0",
        )
        self.declare_parameter("rtcm_baudrate", 115200)
        self.declare_parameter("gga_interval_sec", 10.0)
        self.declare_parameter("gga_max_age_sec", 30.0)
        self.declare_parameter("reconnect_delay_sec", 3.0)
        self.declare_parameter("socket_timeout_sec", 2.0)
        self.declare_parameter("fallback_latitude", 37.303916)
        self.declare_parameter("fallback_longitude", 127.907184)
        self.declare_parameter("fallback_altitude_m", 161.3)

        self._caster_host = str(
            self.get_parameter("caster_host").value
        ).strip()
        self._caster_port = int(self.get_parameter("caster_port").value)
        self._mountpoint = str(self.get_parameter("mountpoint").value).strip()
        self._ubx_device = str(self.get_parameter("ubx_device").value)
        self._rtcm_device = str(self.get_parameter("rtcm_device").value)
        self._rtcm_baudrate = int(self.get_parameter("rtcm_baudrate").value)
        self._gga_interval_sec = float(
            self.get_parameter("gga_interval_sec").value
        )
        self._gga_max_age_sec = float(
            self.get_parameter("gga_max_age_sec").value
        )
        self._reconnect_delay_sec = float(
            self.get_parameter("reconnect_delay_sec").value
        )
        self._socket_timeout_sec = float(
            self.get_parameter("socket_timeout_sec").value
        )

        if not self._caster_host or not self._mountpoint:
            raise ValueError("caster_host and mountpoint must be configured")
        if not 1 <= self._caster_port <= 65535:
            raise ValueError("caster_port must be in 1..65535")
        if self._rtcm_baudrate <= 0:
            raise ValueError("rtcm_baudrate must be positive")
        if serial_devices_are_same(self._ubx_device, self._rtcm_device):
            raise ValueError(
                "ubx_device and rtcm_device must be different physical ports"
            )
        if self._gga_interval_sec <= 0.0:
            raise ValueError("gga_interval_sec must be positive")
        if self._gga_max_age_sec <= 0.0:
            raise ValueError("gga_max_age_sec must be positive")
        if self._reconnect_delay_sec <= 0.0:
            raise ValueError("reconnect_delay_sec must be positive")
        if self._socket_timeout_sec <= 0.0:
            raise ValueError("socket_timeout_sec must be positive")

        self._username = os.environ.get("NTRIP_USERNAME", "")
        self._password = os.environ.get("NTRIP_PASSWORD", "")
        if not self._username or not self._password:
            raise RuntimeError(
                "NTRIP_USERNAME and NTRIP_PASSWORD environment variables "
                "are required"
            )

        self._fallback_position = (
            float(self.get_parameter("fallback_latitude").value),
            float(self.get_parameter("fallback_longitude").value),
            float(self.get_parameter("fallback_altitude_m").value),
        )
        # Validate fallback coordinates now. A fresh timestamp is generated
        # whenever the fallback is actually sent.
        make_gga(*self._fallback_position)
        self._gga_lock = threading.Lock()
        self._latest_gga = None
        self._latest_gga_time = None
        self._latest_gga_source = None
        self._stop_event = threading.Event()
        self._resource_lock = threading.Lock()
        self._active_socket = None
        self._active_serial = None
        self._rtcm_bytes = 0
        self._last_error_text = None

        status_qos = QoSProfile(depth=1)
        status_qos.durability = DurabilityPolicy.TRANSIENT_LOCAL
        self._connected_pub = self.create_publisher(
            Bool, "/ntrip/connected", status_qos
        )
        self._bytes_pub = self.create_publisher(
            UInt64, "/ntrip/rtcm_bytes", 10
        )
        self._status_pub = self.create_publisher(
            String, "/ntrip/status", status_qos
        )
        self._nmea_subscription = self.create_subscription(
            Sentence,
            str(self.get_parameter("nmea_topic").value),
            self._nmea_callback,
            10,
        )
        self._fix_subscription = self.create_subscription(
            NavSatFix,
            str(self.get_parameter("fix_topic").value),
            self._fix_callback,
            10,
        )
        self._publish_connected(False)
        self._worker = threading.Thread(
            target=self._run,
            name="ntrip-rtcm-worker",
            daemon=True,
        )
        self._worker.start()
        self.get_logger().info(
            "NTRIP RTCM bridge configured: "
            f"caster={self._caster_host}:{self._caster_port} "
            f"mountpoint={self._mountpoint} "
            f"RTCM={self._rtcm_device}@{self._rtcm_baudrate}; "
            "credentials loaded from environment"
        )

    def _nmea_callback(self, message):
        gga = normalize_gga(message.sentence)
        if gga is None:
            return
        self._store_live_gga(gga, "receiver NMEA")

    def _fix_callback(self, message):
        gga = navsat_fix_to_gga(
            message,
            fallback_altitude_m=self._fallback_position[2],
        )
        if gga is None:
            return
        self._store_live_gga(gga, "NavSatFix")

    def _store_live_gga(self, gga, source):
        source_changed = False
        with self._gga_lock:
            source_changed = self._latest_gga_source != source
            self._latest_gga = gga
            self._latest_gga_time = time.monotonic()
            self._latest_gga_source = source
        if source_changed:
            self.get_logger().info(f"Live caster GGA source: {source}")

    def _current_gga(self):
        with self._gga_lock:
            if (
                self._latest_gga is not None
                and self._latest_gga_time is not None
                and time.monotonic() - self._latest_gga_time
                <= self._gga_max_age_sec
            ):
                return self._latest_gga
        return make_gga(*self._fallback_position)

    def _publish_connected(self, connected, status=None):
        if not rclpy.ok():
            return
        connected_message = Bool()
        connected_message.data = bool(connected)
        try:
            self._connected_pub.publish(connected_message)
        except RuntimeError:
            return
        if status is not None:
            status_message = String()
            status_message.data = str(status)
            try:
                self._status_pub.publish(status_message)
            except RuntimeError:
                return

    def _publish_byte_count(self):
        if not rclpy.ok():
            return
        message = UInt64()
        message.data = int(self._rtcm_bytes)
        try:
            self._bytes_pub.publish(message)
        except RuntimeError:
            return

    def _record_error(self, error):
        text = f"{type(error).__name__}: {error}"
        self._publish_connected(False, text)
        if text != self._last_error_text:
            self.get_logger().warning(
                f"NTRIP/RTCM connection lost: {text}; reconnecting"
            )
            self._last_error_text = text

    def _run(self):
        while not self._stop_event.is_set():
            try:
                with serial.Serial(
                    self._rtcm_device,
                    self._rtcm_baudrate,
                    timeout=0.1,
                    write_timeout=1.0,
                    exclusive=True,
                ) as rtcm_serial:
                    with self._resource_lock:
                        self._active_serial = rtcm_serial
                    self.get_logger().info(
                        "UART1 opened exclusively for RTCM output: "
                        f"{self._rtcm_device}"
                    )
                    self._stream_corrections(rtcm_serial)
            # The reconnect loop must survive expected network/serial failures.
            except Exception as error:
                if not self._stop_event.is_set():
                    self._record_error(error)
            finally:
                with self._resource_lock:
                    self._active_serial = None
                    self._active_socket = None
                self._publish_connected(False)

            self._stop_event.wait(self._reconnect_delay_sec)

    def _stream_corrections(self, rtcm_serial):
        request = build_ntrip_request(
            self._caster_host,
            self._caster_port,
            self._mountpoint,
            self._username,
            self._password,
        )
        sock = socket.create_connection(
            (self._caster_host, self._caster_port),
            timeout=self._socket_timeout_sec,
        )
        with self._resource_lock:
            self._active_socket = sock
        try:
            sock.settimeout(self._socket_timeout_sec)
            sock.sendall(request)
            response_line, initial_payload = read_ntrip_response(sock)
            self._last_error_text = None
            self._publish_connected(True, response_line)
            self.get_logger().info(
                f"NTRIP connected: {response_line}"
            )

            last_gga_time = 0.0
            if initial_payload:
                written = rtcm_serial.write(initial_payload)
                if written != len(initial_payload):
                    raise serial.SerialTimeoutException(
                        "short RTCM write to receiver"
                    )
                self._rtcm_bytes += written
                self._publish_byte_count()

            while not self._stop_event.is_set():
                now = time.monotonic()
                if now - last_gga_time >= self._gga_interval_sec:
                    sock.sendall(self._current_gga())
                    last_gga_time = now

                try:
                    data = sock.recv(4096)
                except socket.timeout:
                    continue
                if not data:
                    raise ConnectionError("caster closed RTCM stream")
                written = rtcm_serial.write(data)
                if written != len(data):
                    raise serial.SerialTimeoutException(
                        "short RTCM write to receiver"
                    )
                self._rtcm_bytes += written
                self._publish_byte_count()
        finally:
            try:
                sock.close()
            except OSError:
                pass
            with self._resource_lock:
                if self._active_socket is sock:
                    self._active_socket = None

    def destroy_node(self):
        self._stop_event.set()
        with self._resource_lock:
            active_socket = self._active_socket
            active_serial = self._active_serial
        if active_socket is not None:
            try:
                active_socket.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                active_socket.close()
            except OSError:
                pass
        if active_serial is not None:
            try:
                active_serial.close()
            except serial.SerialException:
                pass
        if hasattr(self, "_worker"):
            self._worker.join(timeout=self._socket_timeout_sec + 1.0)
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = NtripRtcmBridge()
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
