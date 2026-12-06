"""Single serial owner: GNSS NMEA GGA -> existing Halla topics; RTCM caster -> same UART."""
import os
import threading
import time

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import NavSatFix, NavSatStatus
from std_msgs.msg import String
from halla_waypoint_msgs.msg import GnssQuality
from halla_gps_receiver.nmea import parse_gga
import serial

from .ntrip_client import NtripWorker


class IntegratedGpsNtrip(Node):
    def __init__(self):
        super().__init__('halla_gps_ntrip')
        for key, default in (
            ('port', '/dev/ttyACM0'), ('baudrate', 115200), ('frame_id', 'gps1'),
            ('ntrip_enabled', True), ('caster_host', ''), ('caster_port', 2101),
            ('mountpoint', 'FKP-RTCM31'), ('use_tls', False),
            ('gga_interval_sec', 5.0), ('reconnect_sec', 2.0)):
            self.declare_parameter(key, default)
        self.device = str(self.get_parameter('port').value)
        self.baud = int(self.get_parameter('baudrate').value)
        self.frame_id = str(self.get_parameter('frame_id').value)
        self.serial_lock = threading.Lock()
        self.data_lock = threading.Lock()
        self.ser = None
        self.buffer = bytearray()
        self.last_gga = None
        self.last_gga_at = 0.0
        self.last_fix_at = 0.0
        self.last_connect_try = 0.0
        self.last_quality = None
        self.fix_count = 0
        self.fix_pub = self.create_publisher(NavSatFix, '/gps1/fix', qos_profile_sensor_data)
        self.quality_pub = self.create_publisher(GnssQuality, '/gps1/quality', qos_profile_sensor_data)
        self.ntrip_status_pub = self.create_publisher(String, '/gps1/ntrip_status', 10)
        self.worker = None
        if bool(self.get_parameter('ntrip_enabled').value):
            host = str(self.get_parameter('caster_host').value).strip()
            username = os.environ.get('HALLA_NTRIP_USER', '')
            password = os.environ.get('HALLA_NTRIP_PASSWORD', '')
            if not host:
                self.get_logger().error('caster_host missing; NTRIP disabled. Set caster_host.')
            else:
                self.worker = NtripWorker(
                    host, int(self.get_parameter('caster_port').value),
                    str(self.get_parameter('mountpoint').value), username, password,
                    bool(self.get_parameter('use_tls').value), self._get_recent_gga,
                    self._write_rtcm, self._log_ntrip, self._publish_ntrip_status,
                    float(self.get_parameter('gga_interval_sec').value))
                self.worker.start()
        else:
            self._publish_ntrip_status('disabled')
        self.create_timer(0.02, self._poll)
        self.create_timer(5.0, self._diagnostic)
        self.get_logger().info(f'GNSS serial {self.device} at {self.baud} bps; existing topics preserved')

    def _log_ntrip(self, message, warning=False):
        (self.get_logger().warning if warning else self.get_logger().info)(message)

    def _publish_ntrip_status(self, status):
        msg = String()
        msg.data = status
        self.ntrip_status_pub.publish(msg)

    def _get_recent_gga(self):
        with self.data_lock:
            if self.last_gga and time.monotonic() - self.last_gga_at < 15.0:
                return self.last_gga
            return None

    def _write_rtcm(self, data):
        """RTCM bytes are forwarded verbatim; zero when GNSS port unavailable."""
        with self.serial_lock:
            if self.ser is None or not self.ser.is_open:
                return 0
            try:
                return self.ser.write(data)
            except (OSError, serial.SerialException) as exc:
                self.get_logger().warning(f'RTCM serial write failure: {exc}')
                return 0

    def _poll(self):
        if self.ser is None:
            if time.monotonic() - self.last_connect_try < float(self.get_parameter('reconnect_sec').value):
                return
            self.last_connect_try = time.monotonic()
            try:
                with self.serial_lock:
                    self.ser = serial.Serial(self.device, self.baud, timeout=0, write_timeout=0.3)
                self.get_logger().info('GNSS serial connected')
            except (OSError, serial.SerialException) as exc:
                self.get_logger().warning(f'GNSS serial unavailable: {exc}')
            return
        try:
            with self.serial_lock:
                raw = self.ser.read(min(4096, max(1, self.ser.in_waiting)))
        except (OSError, serial.SerialException) as exc:
            self.get_logger().warning(f'GNSS serial error: {exc}')
            with self.serial_lock:
                try:
                    self.ser.close()
                except Exception:
                    pass
                self.ser = None
            return
        if not raw:
            return
        self.buffer.extend(raw)
        if len(self.buffer) > 16384:
            self.buffer.clear()
            return
        while b'\n' in self.buffer:
            row, _, remainder = self.buffer.partition(b'\n')
            self.buffer = bytearray(remainder)
            line = row.decode('ascii', 'ignore').strip()
            gga = parse_gga(line)
            if gga is None:
                continue
            # Only nonzero-fix and checksum-validated GGA is forwarded upstream.
            if gga.fix_quality > 0:
                with self.data_lock:
                    self.last_gga = line
                    self.last_gga_at = time.monotonic()
            self._publish_fix(gga)

    def _publish_fix(self, gga):
        stamp = self.get_clock().now().to_msg()
        fix = NavSatFix()
        fix.header.stamp = stamp
        fix.header.frame_id = self.frame_id
        fix.status.service = NavSatStatus.SERVICE_GPS
        fix.status.status = (NavSatStatus.STATUS_NO_FIX if gga.fix_quality == 0 else
                             NavSatStatus.STATUS_GBAS_FIX if gga.fix_quality in (4, 5) else
                             NavSatStatus.STATUS_SBAS_FIX if gga.fix_quality == 2 else
                             NavSatStatus.STATUS_FIX)
        fix.latitude = gga.latitude if gga.latitude is not None else float('nan')
        fix.longitude = gga.longitude if gga.longitude is not None else float('nan')
        fix.altitude = gga.altitude_wgs84 if gga.altitude_wgs84 is not None else float('nan')
        fix.position_covariance_type = NavSatFix.COVARIANCE_TYPE_UNKNOWN
        self.fix_pub.publish(fix)
        quality = GnssQuality()
        quality.header = fix.header
        quality.fix_quality = gga.fix_quality
        quality.hdop = gga.hdop
        quality.satellite_count = gga.satellites
        self.quality_pub.publish(quality)
        self.fix_count += 1
        self.last_fix_at = time.monotonic()
        self.last_quality = gga.fix_quality

    def _diagnostic(self):
        bytes_rx = self.worker.bytes_received if self.worker else 0
        bytes_tx = self.worker.bytes_written if self.worker else 0
        self.get_logger().info(f'GGA={self.fix_count}, quality={self.last_quality}, '
                               f'caster_bytes={bytes_rx}, rtcm_serial_bytes={bytes_tx}')
        if self.ser is not None and time.monotonic() - self.last_fix_at > 5.0:
            self.get_logger().warning('No valid-checksum GGA in last 5s')

    def destroy_node(self):
        if self.worker:
            self.worker.stop()
        with self.serial_lock:
            if self.ser:
                self.ser.close()
                self.ser = None
        return super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = IntegratedGpsNtrip()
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
