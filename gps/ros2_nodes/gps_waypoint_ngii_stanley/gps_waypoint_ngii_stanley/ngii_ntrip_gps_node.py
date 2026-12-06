#!/usr/bin/env python3
import base64
import math
import socket
import threading
import time
from collections import deque

import rclpy
import serial
from geometry_msgs.msg import PoseStamped
from nav_msgs.msg import Path
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from sensor_msgs.msg import NavSatFix, NavSatStatus
from visualization_msgs.msg import Marker


class NmeaParser:
    def __init__(self):
        self.buffer = bytearray()

    @staticmethod
    def checksum_ok(sentence):
        if not sentence.startswith('$') or '*' not in sentence:
            return False

        body, checksum_text = sentence[1:].split('*', 1)

        checksum = 0
        for char in body:
            checksum ^= ord(char)

        try:
            received = int(checksum_text[:2], 16)
        except ValueError:
            return False

        return checksum == received

    @staticmethod
    def coordinate_to_decimal(value, hemisphere, latitude):
        if not value:
            raise ValueError('empty coordinate')

        degree_digits = 2 if latitude else 3
        degrees = int(value[:degree_digits])
        minutes = float(value[degree_digits:])

        decimal = degrees + minutes / 60.0

        if hemisphere in ('S', 'W'):
            decimal *= -1.0

        return decimal

    def parse_gga(self, sentence):
        if not self.checksum_ok(sentence):
            return None

        fields = sentence.split('*', 1)[0].split(',')

        if fields[0] not in (
            '$GNGGA',
            '$GPGGA',
            '$GLGGA',
            '$GAGGA',
        ):
            return None

        if len(fields) < 10:
            return None

        try:
            utc_time = fields[1]

            latitude = self.coordinate_to_decimal(
                fields[2],
                fields[3],
                True,
            )

            longitude = self.coordinate_to_decimal(
                fields[4],
                fields[5],
                False,
            )

            gga_quality = int(fields[6] or 0)
            num_sv = int(fields[7] or 0)
            hdop = float(fields[8] or 99.9)
            altitude = float(fields[9] or 0.0)

        except (ValueError, IndexError):
            return None

        hour = 0
        minute = 0
        second = 0

        if len(utc_time) >= 6:
            try:
                hour = int(utc_time[0:2])
                minute = int(utc_time[2:4])
                second = int(float(utc_time[4:]))

            except ValueError:
                pass

        if gga_quality == 4:
            h_acc = max(0.02, hdop * 0.03)

        elif gga_quality == 5:
            h_acc = max(0.10, hdop * 0.20)

        elif gga_quality == 2:
            h_acc = max(0.30, hdop * 0.70)

        elif gga_quality > 0:
            h_acc = max(1.00, hdop * 1.50)

        else:
            h_acc = 999.0

        return {
            'hour': hour,
            'minute': minute,
            'second': second,
            'fix_type': 3 if gga_quality > 0 else 0,
            'flags': 0,
            'num_sv': num_sv,
            'lon': longitude,
            'lat': latitude,
            'h_msl': altitude,
            'h_acc': h_acc,
            'v_acc': max(h_acc * 2.0, 0.04),
            'gga_quality': gga_quality,
            'hdop': hdop,
        }

    def feed(self, data):
        self.buffer.extend(data)
        output = []

        if len(self.buffer) > 65536:
            self.buffer = self.buffer[-8192:]

        while b'\n' in self.buffer:
            raw_line, _, remaining = self.buffer.partition(b'\n')
            self.buffer = bytearray(remaining)

            line = raw_line.decode(
                'ascii',
                errors='ignore',
            ).strip()

            if not line.startswith(
                ('$GNGGA', '$GPGGA', '$GLGGA', '$GAGGA')
            ):
                continue

            parsed = self.parse_gga(line)

            if parsed is not None:
                output.append(parsed)

        return output


def quality(nav):
    gga_quality = nav.get('gga_quality', 0)

    if gga_quality == 4:
        return 4, 'RTK Fixed'

    if gga_quality == 5:
        return 5, 'RTK Float'

    if gga_quality == 2:
        return 2, 'DGPS'

    if gga_quality > 0:
        return 1, 'GNSS Fix'

    return 0, 'No Fix'


def nmea_coord(value, latitude=True):
    absolute = abs(value)
    degrees = int(absolute)
    minutes = (absolute - degrees) * 60.0

    if latitude:
        coordinate = f'{degrees:02d}{minutes:09.6f}'
        hemisphere = 'N' if value >= 0 else 'S'

    else:
        coordinate = f'{degrees:03d}{minutes:09.6f}'
        hemisphere = 'E' if value >= 0 else 'W'

    return coordinate, hemisphere


def make_gga(nav):
    latitude, north_south = nmea_coord(
        nav['lat'],
        True,
    )

    longitude, east_west = nmea_coord(
        nav['lon'],
        False,
    )

    fix_quality, _ = quality(nav)

    fix_quality = max(
        fix_quality,
        1 if nav['fix_type'] >= 2 else 0,
    )

    body = (
        f'GPGGA,'
        f'{nav["hour"]:02d}'
        f'{nav["minute"]:02d}'
        f'{nav["second"]:02d}.00,'
        f'{latitude},{north_south},'
        f'{longitude},{east_west},'
        f'{fix_quality},'
        f'{nav["num_sv"]:02d},'
        f'{nav.get("hdop", 1.0):.2f},'
        f'{nav["h_msl"]:.3f},M,'
        f'0.0,M,,'
    )

    checksum = 0

    for char in body:
        checksum ^= ord(char)

    return f'${body}*{checksum:02X}\r\n'


class NgiiNtripGpsNode(Node):
    def __init__(self):
        super().__init__('ngii_ntrip_gps_node')

        defaults = {
            'port': '/dev/ttyACM0',
            'baud': 115200,

            'ntrip_host': 'RTS2.ngii.go.kr',
            'ntrip_port': 2101,
            'user': '',
            'password': '',
            'mount': 'VRS-RTCM31',

            'map_frame': 'map',

            # CSV 첫 번째 waypoint
            'origin_latitude': 37.30373317,
            'origin_longitude': 127.90702917,
            'origin_altitude': 0.0,

            'gga_interval': 5.0,
            'marker_size': 0.65,
            'max_path_points': 20000,
        }

        for key, value in defaults.items():
            self.declare_parameter(key, value)

        self.port = str(
            self.get_parameter('port').value
        )

        self.baud = int(
            self.get_parameter('baud').value
        )

        self.ntrip_host = str(
            self.get_parameter('ntrip_host').value
        )

        self.ntrip_port = int(
            self.get_parameter('ntrip_port').value
        )

        self.user = str(
            self.get_parameter('user').value
        )

        self.password = str(
            self.get_parameter('password').value
        )

        self.mount = str(
            self.get_parameter('mount').value
        )

        self.map_frame = str(
            self.get_parameter('map_frame').value
        )

        self.origin_latitude = float(
            self.get_parameter(
                'origin_latitude'
            ).value
        )

        self.origin_longitude = float(
            self.get_parameter(
                'origin_longitude'
            ).value
        )

        self.origin_altitude = float(
            self.get_parameter(
                'origin_altitude'
            ).value
        )

        self.gga_interval = float(
            self.get_parameter(
                'gga_interval'
            ).value
        )

        self.marker_size = float(
            self.get_parameter(
                'marker_size'
            ).value
        )

        self.max_path_points = int(
            self.get_parameter(
                'max_path_points'
            ).value
        )

        if not self.user or not self.password:
            raise RuntimeError(
                'NTRIP user/password is empty.'
            )

        self.ser = serial.Serial(
            self.port,
            self.baud,
            timeout=0.05,
            write_timeout=1.0,
        )

        self.lock = threading.Lock()
        self.latest = None
        self.stop = False

        self.parser = NmeaParser()

        self.path = deque(
            maxlen=self.max_path_points
        )

        origin_qos = QoSProfile(depth=1)

        origin_qos.reliability = (
            ReliabilityPolicy.RELIABLE
        )

        origin_qos.durability = (
            DurabilityPolicy.TRANSIENT_LOCAL
        )

        self.origin_fix_pub = self.create_publisher(
            NavSatFix,
            '/map_origin_fix',
            origin_qos,
        )

        self.fix_pub = self.create_publisher(
            NavSatFix,
            '/fix',
            10,
        )

        self.point_pub = self.create_publisher(
            Marker,
            '/gps_point',
            10,
        )

        self.path_pub = self.create_publisher(
            Path,
            '/gps_path',
            10,
        )

        self.origin_timer = self.create_timer(
            1.0,
            self.publish_origin_fix,
        )

        threading.Thread(
            target=self.serial_loop,
            daemon=True,
        ).start()

        threading.Thread(
            target=self.ntrip_loop,
            daemon=True,
        ).start()

        self.get_logger().info(
            f'Opened {self.port} at {self.baud}; '
            f'NTRIP='
            f'{self.ntrip_host}:'
            f'{self.ntrip_port}/'
            f'{self.mount}; '
            f'origin=('
            f'{self.origin_latitude:.8f}, '
            f'{self.origin_longitude:.8f}); '
            f'parser=NMEA GGA'
        )

    def publish_origin_fix(self):
        msg = NavSatFix()

        msg.header.stamp = (
            self.get_clock().now().to_msg()
        )

        # gps_link가 아니라 map 사용
        msg.header.frame_id = self.map_frame

        msg.status.status = (
            NavSatStatus.STATUS_FIX
        )

        msg.status.service = (
            NavSatStatus.SERVICE_GPS
        )

        msg.latitude = self.origin_latitude
        msg.longitude = self.origin_longitude
        msg.altitude = self.origin_altitude

        msg.position_covariance_type = (
            NavSatFix.COVARIANCE_TYPE_UNKNOWN
        )

        self.origin_fix_pub.publish(msg)

    def latlon_to_local(
        self,
        latitude,
        longitude,
    ):
        earth_radius = 6378137.0

        x = (
            math.radians(
                longitude
                - self.origin_longitude
            )
            * earth_radius
            * math.cos(
                math.radians(
                    self.origin_latitude
                )
            )
        )

        y = (
            math.radians(
                latitude
                - self.origin_latitude
            )
            * earth_radius
        )

        return x, y

    def serial_loop(self):
        last_quality = None

        while not self.stop:
            try:
                data = self.ser.read(
                    self.ser.in_waiting or 1
                )

                if not data:
                    continue

                for nav in self.parser.feed(data):
                    with self.lock:
                        self.latest = nav

                    self.publish_nav(nav)

                    fix_quality, label = quality(nav)

                    if fix_quality != last_quality:
                        self.get_logger().info(
                            f'FIX={fix_quality}'
                            f'({label}) '
                            f'SV={nav["num_sv"]} '
                            f'HDOP='
                            f'{nav.get("hdop", 0.0):.2f} '
                            f'lat={nav["lat"]:.8f} '
                            f'lon={nav["lon"]:.8f}'
                        )

                        last_quality = fix_quality

            except Exception as exc:
                if not self.stop:
                    self.get_logger().error(
                        f'Serial error: {exc}'
                    )

                time.sleep(1.0)

    def publish_nav(self, nav):
        now = self.get_clock().now().to_msg()

        fix_quality, _ = quality(nav)

        fix = NavSatFix()

        fix.header.stamp = now

        # 핵심: gps_link가 아니라 map 사용
        fix.header.frame_id = self.map_frame

        fix.latitude = nav['lat']
        fix.longitude = nav['lon']
        fix.altitude = nav['h_msl']

        fix.status.service = (
            NavSatStatus.SERVICE_GPS
        )

        if fix_quality in (4, 5):
            fix.status.status = (
                NavSatStatus.STATUS_GBAS_FIX
            )

        elif fix_quality == 2:
            fix.status.status = (
                NavSatStatus.STATUS_SBAS_FIX
            )

        elif fix_quality == 1:
            fix.status.status = (
                NavSatStatus.STATUS_FIX
            )

        else:
            fix.status.status = (
                NavSatStatus.STATUS_NO_FIX
            )

        fix.position_covariance_type = (
            NavSatFix
            .COVARIANCE_TYPE_DIAGONAL_KNOWN
        )

        fix.position_covariance[0] = (
            nav['h_acc'] ** 2
        )

        fix.position_covariance[4] = (
            nav['h_acc'] ** 2
        )

        fix.position_covariance[8] = (
            nav['v_acc'] ** 2
        )

        self.fix_pub.publish(fix)

        x, y = self.latlon_to_local(
            nav['lat'],
            nav['lon'],
        )

        pose = PoseStamped()

        pose.header.stamp = now
        pose.header.frame_id = self.map_frame

        pose.pose.position.x = float(x)
        pose.pose.position.y = float(y)
        pose.pose.position.z = 0.2

        pose.pose.orientation.w = 1.0

        self.path.append(pose)

        path_msg = Path()

        path_msg.header.stamp = now
        path_msg.header.frame_id = self.map_frame
        path_msg.poses = list(self.path)

        self.path_pub.publish(path_msg)

        marker = Marker()

        marker.header.stamp = now
        marker.header.frame_id = self.map_frame

        marker.ns = 'gps'
        marker.id = 0

        marker.type = Marker.SPHERE
        marker.action = Marker.ADD

        marker.pose.position.x = float(x)
        marker.pose.position.y = float(y)
        marker.pose.position.z = 0.4

        marker.pose.orientation.w = 1.0

        marker.scale.x = self.marker_size
        marker.scale.y = self.marker_size
        marker.scale.z = self.marker_size

        marker.color.r = 1.0
        marker.color.g = 0.0
        marker.color.b = 0.0
        marker.color.a = 1.0

        self.point_pub.publish(marker)

    def ntrip_loop(self):
        while not self.stop:
            sock = None

            try:
                sock = socket.create_connection(
                    (
                        self.ntrip_host,
                        self.ntrip_port,
                    ),
                    timeout=10,
                )

                sock.settimeout(1.0)

                auth = base64.b64encode(
                    (
                        f'{self.user}:'
                        f'{self.password}'
                    ).encode()
                ).decode()

                mount = self.mount.lstrip('/')

                request = (
                    f'GET /{mount} HTTP/1.0\r\n'
                    f'Host: '
                    f'{self.ntrip_host}:'
                    f'{self.ntrip_port}\r\n'
                    f'User-Agent: '
                    f'NTRIP ROS2/1.0\r\n'
                    f'Authorization: '
                    f'Basic {auth}\r\n'
                    f'\r\n'
                )

                sock.sendall(request.encode())

                response_header = b''

                while (
                    b'\r\n\r\n'
                    not in response_header
                ):
                    chunk = sock.recv(1)

                    if not chunk:
                        raise ConnectionError(
                            'caster closed during header'
                        )

                    response_header += chunk

                response = (
                    response_header
                    .decode(errors='replace')
                    .splitlines()[0]
                )

                self.get_logger().info(
                    f'NTRIP response: {response}'
                )

                if '200' not in response:
                    raise RuntimeError(response)

                last_gga = 0.0
                total = 0

                while not self.stop:
                    if (
                        time.monotonic()
                        - last_gga
                        >= self.gga_interval
                    ):
                        with self.lock:
                            nav = self.latest

                        if nav is not None:
                            sock.sendall(
                                make_gga(nav).encode()
                            )

                            last_gga = (
                                time.monotonic()
                            )

                            self.get_logger().info(
                                'NTRIP GGA sent',
                                throttle_duration_sec=5.0,
                            )

                    try:
                        data = sock.recv(4096)

                    except socket.timeout:
                        continue

                    if not data:
                        raise ConnectionError(
                            'caster closed connection'
                        )

                    self.ser.write(data)

                    total += len(data)

                    previous_total = (
                        total - len(data)
                    )

                    if (
                        total // 10000
                        != previous_total // 10000
                    ):
                        self.get_logger().info(
                            f'NTRIP RTCM received: '
                            f'{total} bytes'
                        )

            except Exception as exc:
                if not self.stop:
                    self.get_logger().error(
                        f'NTRIP error: {exc}; '
                        f'reconnecting in 3 s'
                    )

                time.sleep(3.0)

            finally:
                if sock is not None:
                    try:
                        sock.close()

                    except Exception:
                        pass

    def destroy_node(self):
        self.stop = True

        try:
            self.ser.close()

        except Exception:
            pass

        return super().destroy_node()


def main(args=None):
    rclpy.init(args=args)

    node = None

    try:
        node = NgiiNtripGpsNode()
        rclpy.spin(node)

    except KeyboardInterrupt:
        pass

    finally:
        if node is not None:
            node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
