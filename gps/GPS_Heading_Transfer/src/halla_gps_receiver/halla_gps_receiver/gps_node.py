"""Serial NMEA(GGA) to /gps1/fix and /gps1/quality."""
import math
import time
import serial
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import NavSatFix, NavSatStatus
from halla_waypoint_msgs.msg import GnssQuality
from .nmea import parse_gga

class GpsReceiver(Node):
    def __init__(self):
        super().__init__('halla_gps_receiver')
        self.declare_parameter('port', '/dev/ttyACM0')
        self.declare_parameter('baudrate', 115200)
        self.declare_parameter('frame_id', 'gps1')
        self.declare_parameter('reconnect_sec', 2.0)
        self.port = self.get_parameter('port').value
        self.baudrate = int(self.get_parameter('baudrate').value)
        self.frame_id = self.get_parameter('frame_id').value
        self.reconnect_sec = float(self.get_parameter('reconnect_sec').value)
        self.fix_pub = self.create_publisher(NavSatFix, '/gps1/fix', qos_profile_sensor_data)
        self.quality_pub = self.create_publisher(GnssQuality, '/gps1/quality', qos_profile_sensor_data)
        self.serial_port = None
        self.buffer = bytearray()
        self.next_connect = 0.0
        self.count = 0
        self.last_fix_time = 0.0
        self.create_timer(0.02, self._poll)
        self.create_timer(5.0, self._diagnostic)
        self.get_logger().info(f'Listening for NMEA GGA on {self.port} @ {self.baudrate}')

    def _connect(self):
        now = time.monotonic()
        if now < self.next_connect:
            return
        self.next_connect = now + max(0.2, self.reconnect_sec)
        try:
            self.serial_port = serial.Serial(self.port, self.baudrate, timeout=0)
            self.buffer.clear()
            self.get_logger().info(f'Serial connected: {self.port}')
        except (serial.SerialException, OSError) as exc:
            self.get_logger().warning(f'Cannot open GPS serial: {exc}')

    def _poll(self):
        if self.serial_port is None:
            self._connect()
            return
        try:
            chunk = self.serial_port.read(min(4096, max(1, self.serial_port.in_waiting)))
        except (serial.SerialException, OSError) as exc:
            self.get_logger().warning(f'GPS disconnected: {exc}')
            self.serial_port.close()
            self.serial_port = None
            self.next_connect = time.monotonic() + max(0.2, self.reconnect_sec)
            return
        if not chunk:
            return
        self.buffer.extend(chunk)
        if len(self.buffer) > 16384:
            self.buffer.clear()
            self.get_logger().warning('Dropping oversized serial buffer')
            return
        while b'\n' in self.buffer:
            raw, _, rest = self.buffer.partition(b'\n')
            self.buffer = bytearray(rest)
            fix = parse_gga(raw.decode('ascii', errors='ignore'))
            if fix is not None:
                self._publish(fix)

    def _publish(self, gga):
        stamp = self.get_clock().now().to_msg()
        fix = NavSatFix()
        fix.header.stamp = stamp
        fix.header.frame_id = self.frame_id
        fix.status.service = NavSatStatus.SERVICE_GPS
        fix.status.status = (NavSatStatus.STATUS_NO_FIX if gga.fix_quality == 0 else
                             NavSatStatus.STATUS_GBAS_FIX if gga.fix_quality in (4,5) else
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
        self.count += 1
        self.last_fix_time = time.monotonic()

    def _diagnostic(self):
        if self.serial_port is not None and time.monotonic() - self.last_fix_time > 5:
            self.get_logger().warning('Serial open but no valid-checksum GGA seen in 5 seconds')
        elif self.count:
            self.get_logger().info(f'GGA messages received: {self.count}')

    def destroy_node(self):
        if self.serial_port is not None:
            self.serial_port.close()
        return super().destroy_node()

def main(args=None):
    rclpy.init(args=args)
    node = GpsReceiver()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
