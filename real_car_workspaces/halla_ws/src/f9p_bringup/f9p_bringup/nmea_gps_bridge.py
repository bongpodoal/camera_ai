#!/usr/bin/env python3
"""
nmea_gps_bridge.py

ublox_gps_node(공식 드라이버, ros-humble-ublox-gps 2.3.0)가 이 보드의
UART1(FTDI 브릿지, /dev/ttyUSB1)에서 두 가지 이유로 못 뜬다:
  1) config_on_startup=true일 때 "UART1 baud 재설정" 코드가 baud 값과
     무관하게 std::runtime_error("Could not configure serial baud rate")로
     죽음 (드라이버 자체 버그로 보임).
  2) config_on_startup=false로 우회해도, 이 포트는 UBX 입력을 처리하지
     않는 출력 전용 포트라(ublox_rover.yaml의 uart1.in=0이 실제로 맞음)
     MonVER 폴링에 응답이 없어 초기화가 실패함.

근데 이 포트는 NMEA는 115200 baud에서 정상적으로 흘러나온다(직접 확인
완료). gps_waypoint_tracker_ros2는 NavSatFix의 lat/lon만 쓰지 UBX의
정밀 기능은 필요 없으므로, UBX 대신 NMEA GGA 문장만 파싱해서 NavSatFix로
퍼블리시하는 이 최소 브리지로 공식 드라이버를 대체한다.
"""

import threading

import pynmea2
import rclpy
import serial
from rclpy.node import Node
from sensor_msgs.msg import NavSatFix, NavSatStatus

# NMEA GGA의 GPS Quality Indicator -> NavSatStatus 매핑.
# 0=무효, 1=GPS fix, 2=DGPS fix, 4=RTK fixed, 5=RTK float (u-blox 확장)
_GGA_QUALITY_TO_STATUS = {
    0: NavSatStatus.STATUS_NO_FIX,
    1: NavSatStatus.STATUS_FIX,
    2: NavSatStatus.STATUS_SBAS_FIX,
    4: NavSatStatus.STATUS_GBAS_FIX,
    5: NavSatStatus.STATUS_GBAS_FIX,
}


class NmeaGpsBridge(Node):
    def __init__(self):
        super().__init__('nmea_gps_bridge')

        self.declare_parameter('device', '/dev/ttyUSB1')
        self.declare_parameter('baudrate', 115200)
        self.declare_parameter('fix_topic', '/gps1/fix')
        self.declare_parameter('frame_id', 'gps')
        self.declare_parameter('reconnect_period_sec', 2.0)

        self._device = str(self.get_parameter('device').value)
        self._baudrate = int(self.get_parameter('baudrate').value)
        self._frame_id = str(self.get_parameter('frame_id').value)
        self._reconnect_period_sec = float(
            self.get_parameter('reconnect_period_sec').value
        )
        fix_topic = str(self.get_parameter('fix_topic').value)

        self._fix_pub = self.create_publisher(NavSatFix, fix_topic, 10)
        self._serial = None
        self._running = True
        self._reader_thread = threading.Thread(
            target=self._reader_loop, daemon=True
        )
        self._reader_thread.start()

        self.get_logger().info(
            f'nmea_gps_bridge: {self._device} @ {self._baudrate} -> {fix_topic}'
        )

    def _open_serial(self):
        try:
            self._serial = serial.Serial(
                self._device, self._baudrate, timeout=1.0
            )
            self.get_logger().info(f'Opened {self._device}')
            return True
        except serial.SerialException as exc:
            self.get_logger().warning(f'Open failed: {exc}')
            self._serial = None
            return False

    def _publish_gga(self, msg: pynmea2.types.talker.GGA):
        # pynmea2 leaves latitude/longitude as 0.0 when the sentence has no
        # fix; the quality field is the authoritative "no fix" signal.
        quality = int(msg.gps_qual) if msg.gps_qual is not None else 0

        fix = NavSatFix()
        fix.header.stamp = self.get_clock().now().to_msg()
        fix.header.frame_id = self._frame_id
        fix.status.status = _GGA_QUALITY_TO_STATUS.get(
            quality, NavSatStatus.STATUS_NO_FIX
        )
        fix.status.service = NavSatStatus.SERVICE_GPS
        fix.latitude = msg.latitude or 0.0
        fix.longitude = msg.longitude or 0.0
        fix.altitude = float(msg.altitude) if msg.altitude is not None else 0.0
        # GGA에는 공분산이 없음 - HDOP 기반 대략치조차 없이 그냥 unknown 처리.
        fix.position_covariance_type = NavSatFix.COVARIANCE_TYPE_UNKNOWN
        self._fix_pub.publish(fix)

    def _reader_loop(self):
        while self._running and rclpy.ok():
            if self._serial is None:
                if not self._open_serial():
                    threading.Event().wait(self._reconnect_period_sec)
                    continue
            try:
                raw = self._serial.readline()
            except serial.SerialException as exc:
                self.get_logger().warning(f'Read failed, reconnecting: {exc}')
                try:
                    self._serial.close()
                except Exception:
                    pass
                self._serial = None
                continue

            if not raw:
                continue
            line = raw.decode('ascii', errors='replace').strip()
            if not line.startswith('$') or 'GGA' not in line:
                continue
            try:
                parsed = pynmea2.parse(line)
            except pynmea2.ParseError:
                continue
            if isinstance(parsed, pynmea2.types.talker.GGA):
                self._publish_gga(parsed)

    def destroy_node(self):
        self._running = False
        if self._reader_thread.is_alive():
            self._reader_thread.join(timeout=2.0)
        if self._serial is not None:
            try:
                self._serial.close()
            except Exception:
                pass
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = NmeaGpsBridge()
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
