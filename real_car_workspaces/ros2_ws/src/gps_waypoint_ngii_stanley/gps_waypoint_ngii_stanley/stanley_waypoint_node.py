#!/usr/bin/env python3

import csv
import math
import os
from collections import deque
from datetime import datetime
from typing import Deque, List, Optional, Tuple

import rclpy
from geometry_msgs.msg import Point
from rclpy.node import Node
from rclpy.qos import HistoryPolicy, QoSProfile, ReliabilityPolicy
from sensor_msgs.msg import NavSatFix, NavSatStatus
from std_msgs.msg import Bool, Float64, Int32
from visualization_msgs.msg import Marker, MarkerArray


EARTH_RADIUS_M = 6378137.0


def normalize_rad(angle: float) -> float:
    return (angle + math.pi) % (2.0 * math.pi) - math.pi


def heading_rad(
    x1: float,
    y1: float,
    x2: float,
    y2: float
) -> float:
    return math.atan2(y2 - y1, x2 - x1)


class StanleyWaypointNode(Node):

    def __init__(self) -> None:
        super().__init__('stanley_waypoint_node')

        # =====================================================
        # ROS parameters
        # =====================================================
        self.declare_parameter('csv_file', '')
        self.declare_parameter('gps_topic', '/fix')
        self.declare_parameter('latitude_column', 'latitude')
        self.declare_parameter('longitude_column', 'longitude')
        self.declare_parameter('frame_id', 'map')

        self.declare_parameter('reach_distance_m', 2.0) #Waypoint 도달 판정

        self.declare_parameter('heading_history_sec', 0.1) #현재 위치와 비교할 과거 GPS 위치의 시간 간격
        self.declare_parameter('min_heading_move_m', 0.05) #헤딩을 새로 계산하기 위해 차량이 최소한 이동해야 하는 거리

        self.declare_parameter('heading_gain', 0.30) # 헤딩 오차가 조향에 반영되는 비율
        self.declare_parameter('stanley_gain', 0.01) # Stanley 제어기의 횡방향 오차 보정 게인 k
        self.declare_parameter('softening_speed_mps', 2.00) #저속에서 Stanley 보정각이 지나치게 커지는 것을 방지하는 완화 속도
        self.declare_parameter('max_steering_deg', 20.0) # 최종 조향각의 최대 제한값
        self.declare_parameter('max_steering_rate_deg_per_sec', 10.0) # 1초 동안 허용하는 최대 조향 변화량

        # GPS 좌표와 조향각에 공통으로 사용하는 1차 LPF
        self.declare_parameter('lpf_cutoff_hz', 2.0) #GPS 좌표와 조향각에 적용하는 1차 저역통과필터의 차단주파수
        self.declare_parameter('lpf_sample_hz', 10.0) #필터가 처리하는 데이터 주파수

        self.declare_parameter('arrow_length_m', 2.0)
        self.declare_parameter('publish_period_sec', 0.10)
        self.declare_parameter('gps_control_timeout_sec', 0.50)
        self.declare_parameter('log_directory', '~/waypoint_logs')

        gp = self.get_parameter

        self.csv_file = os.path.expanduser(
            str(gp('csv_file').value)
        )

        self.gps_topic = str(
            gp('gps_topic').value
        )

        self.lat_col = str(
            gp('latitude_column').value
        )

        self.lon_col = str(
            gp('longitude_column').value
        )

        self.frame_id = str(
            gp('frame_id').value
        )

        self.reach_distance = float(
            gp('reach_distance_m').value
        )

        self.heading_history_sec = float(
            gp('heading_history_sec').value
        )

        self.min_heading_move = float(
            gp('min_heading_move_m').value
        )

        self.heading_gain = float(
            gp('heading_gain').value
        )

        self.stanley_gain = float(
            gp('stanley_gain').value
        )

        self.softening_speed = float(
            gp('softening_speed_mps').value
        )

        self.max_steering_rad = math.radians(
            float(gp('max_steering_deg').value)
        )

        self.max_steering_rate_rad_per_sec = math.radians(
            float(gp('max_steering_rate_deg_per_sec').value)
        )

        if self.max_steering_rate_rad_per_sec <= 0.0:
            raise ValueError(
                'max_steering_rate_deg_per_sec must be greater than 0'
            )

        self.lpf_cutoff_hz = float(
            gp('lpf_cutoff_hz').value
        )

        self.lpf_sample_hz = float(
            gp('lpf_sample_hz').value
        )

        if self.lpf_cutoff_hz <= 0.0:
            raise ValueError('lpf_cutoff_hz must be greater than 0')

        if self.lpf_sample_hz <= 0.0:
            raise ValueError('lpf_sample_hz must be greater than 0')

        self.alpha = (
            2.0 * math.pi * self.lpf_cutoff_hz
        ) / (
            2.0 * math.pi * self.lpf_cutoff_hz
            + self.lpf_sample_hz
        )

        self.arrow_length = float(
            gp('arrow_length_m').value
        )

        self.publish_period_sec = float(
            gp('publish_period_sec').value
        )

        self.gps_control_timeout_sec = max(
            float(gp('gps_control_timeout_sec').value),
            0.10
        )

        self.log_directory = os.path.expanduser(
            str(gp('log_directory').value)
        )

        # =====================================================
        # CSV waypoint load
        # =====================================================
        if not self.csv_file:
            raise RuntimeError(
                'csv_file is empty. Supply an absolute CSV path.'
            )

        self.raw_waypoints = self.load_waypoints(
            self.csv_file
        )

        if len(self.raw_waypoints) < 2:
            raise RuntimeError(
                'At least two valid waypoints are required.'
            )

        self.origin_lat = self.raw_waypoints[0][0]
        self.origin_lon = self.raw_waypoints[0][1]

        self.waypoints = [
            self.latlon_to_local(lat, lon)
            for lat, lon in self.raw_waypoints
        ]

        self.reached = [
            False for _ in self.waypoints
        ]

        self.target_index = 0

        # =====================================================
        # Vehicle and controller states
        # =====================================================
        self.current_xy: Optional[
            Tuple[float, float]
        ] = None

        self.current_latlon: Optional[
            Tuple[float, float]
        ] = None

        # GPS 이동 방향으로 계산한 현재 차량 헤딩
        self.vehicle_heading: Optional[float] = None

        # Stanley 제어에서 사용하는 경로 세그먼트 방향
        self.path_heading: Optional[float] = None

        # 현재 차량 위치에서 목표 waypoint를 직접 바라보는 방향
        self.target_waypoint_heading: Optional[float] = None

        self.heading_error: Optional[float] = None
        self.cross_track_error: Optional[float] = None

        self.steering: float = 0.0
        self.filtered_steering: float = 0.0
        self.speed_mps: float = 0.0

        # GPS X/Y LPF 초기 상태. 첫 GPS 수신값으로 초기화한다.
        self.filtered_gps_x: Optional[float] = None
        self.filtered_gps_y: Optional[float] = None

        self.distance_to_target: Optional[float] = None

        self.last_valid_gps_time_sec: Optional[float] = None

        self.history: Deque[
            Tuple[float, float, float]
        ] = deque(maxlen=200)

        # =====================================================
        # QoS
        # =====================================================
        gps_qos = QoSProfile(
            reliability=ReliabilityPolicy.BEST_EFFORT,
            history=HistoryPolicy.KEEP_LAST,
            depth=20
        )

        # =====================================================
        # Subscriber
        # =====================================================
        self.gps_sub = self.create_subscription(
            NavSatFix,
            self.gps_topic,
            self.on_gps,
            gps_qos
        )

        # =====================================================
        # Publishers
        # =====================================================
        self.marker_pub = self.create_publisher(
            MarkerArray,
            '/waypoint_markers',
            10
        )

        self.steering_pub = self.create_publisher(
            Float64,
            '/steering_angle_deg',
            10
        )

        self.heading_pub = self.create_publisher(
            Float64,
            '/vehicle_heading_deg',
            10
        )

        self.path_heading_pub = self.create_publisher(
            Float64,
            '/path_heading_deg',
            10
        )

        self.target_heading_pub = self.create_publisher(
            Float64,
            '/target_heading_deg',
            10
        )

        self.cte_pub = self.create_publisher(
            Float64,
            '/cross_track_error_m',
            10
        )

        self.speed_pub = self.create_publisher(
            Float64,
            '/gps_speed_mps',
            10
        )

        self.target_pub = self.create_publisher(
            Int32,
            '/target_waypoint_index',
            10
        )

        self.control_active_pub = self.create_publisher(
            Bool,
            '/stanley_control_active',
            10
        )

        # =====================================================
        # Log
        # =====================================================
        (
            self.log_file,
            self.log_writer,
            log_path
        ) = self.open_log()

        # =====================================================
        # Timer
        # =====================================================
        self.timer = self.create_timer(
            self.publish_period_sec,
            self.publish
        )

        # =====================================================
        # Waypoint spacing information
        # =====================================================
        distances = []

        for index in range(1, len(self.waypoints)):
            previous_x, previous_y = self.waypoints[index - 1]
            current_x, current_y = self.waypoints[index]

            distance = math.hypot(
                current_x - previous_x,
                current_y - previous_y
            )

            distances.append(distance)

        avg_spacing = sum(distances) / len(distances)

        self.get_logger().info(
            f'Loaded {len(self.waypoints)} waypoints | '
            f'spacing avg={avg_spacing:.2f} m | '
            f'min={min(distances):.2f} m | '
            f'max={max(distances):.2f} m | '
            f'GPS={self.gps_topic} | '
            f'reach distance={self.reach_distance:.2f} m | '
            f'log={log_path}'
        )

        if abs(avg_spacing - 3.0) > 0.75:
            self.get_logger().warning(
                'Waypoint CSV average spacing is not close to 3 m.'
            )

    def destroy_node(self):
        if getattr(self, 'log_file', None):
            self.log_file.close()

        return super().destroy_node()

    # =========================================================
    # CSV load
    # =========================================================
    def load_waypoints(
        self,
        path: str
    ) -> List[Tuple[float, float]]:

        if not os.path.isfile(path):
            raise FileNotFoundError(path)

        result: List[
            Tuple[float, float]
        ] = []

        with open(
            path,
            newline='',
            encoding='utf-8-sig'
        ) as file:

            reader = csv.DictReader(file)

            if not reader.fieldnames:
                raise RuntimeError(
                    'CSV header is missing.'
                )

            for column in (
                self.lat_col,
                self.lon_col
            ):
                if column not in reader.fieldnames:
                    raise RuntimeError(
                        f'CSV column {column!r} not found. '
                        f'Available={reader.fieldnames}'
                    )

            for line, row in enumerate(
                reader,
                start=2
            ):
                try:
                    lat = float(
                        row[self.lat_col]
                    )

                    lon = float(
                        row[self.lon_col]
                    )

                    if (
                        math.isfinite(lat)
                        and math.isfinite(lon)
                    ):
                        result.append(
                            (lat, lon)
                        )

                except (
                    ValueError,
                    TypeError
                ):
                    self.get_logger().warning(
                        f'Invalid CSV row skipped: {line}'
                    )

        return result

    # =========================================================
    # Latitude / longitude to local XY
    # =========================================================
    def latlon_to_local(
        self,
        lat: float,
        lon: float
    ) -> Tuple[float, float]:

        lat0 = math.radians(
            self.origin_lat
        )

        x = (
            math.radians(
                lon - self.origin_lon
            )
            * EARTH_RADIUS_M
            * math.cos(lat0)
        )

        y = (
            math.radians(
                lat - self.origin_lat
            )
            * EARTH_RADIUS_M
        )

        return x, y

    # =========================================================
    # Log file
    # =========================================================
    def open_log(self):

        os.makedirs(
            self.log_directory,
            exist_ok=True
        )

        path = os.path.join(
            self.log_directory,
            f'stanley_run_'
            f'{datetime.now():%Y%m%d_%H%M%S}.csv'
        )

        file = open(
            path,
            'w',
            newline='',
            encoding='utf-8'
        )

        writer = csv.writer(file)

        writer.writerow([
            'ros_time_sec',
            'latitude',
            'longitude',
            'x_m',
            'y_m',
            'speed_mps',
            'vehicle_heading_deg',
            'path_heading_deg',
            'target_waypoint_heading_deg',
            'heading_error_deg',
            'cross_track_error_m',
            'stanley_correction_deg',
            'steering_angle_deg',
            'target_waypoint_index',
            'distance_to_target_m',
            'reached_count'
        ])

        file.flush()

        return file, writer, path

    # =========================================================
    # Common first-order low-pass filters
    # =========================================================
    def apply_gps_low_pass_filter(
        self,
        x: float,
        y: float
    ) -> Tuple[float, float]:

        if (
            self.filtered_gps_x is None
            or self.filtered_gps_y is None
        ):
            self.filtered_gps_x = x
            self.filtered_gps_y = y
            return x, y

        self.filtered_gps_x = (
            (1.0 - self.alpha)
            * self.filtered_gps_x
            + self.alpha * x
        )

        self.filtered_gps_y = (
            (1.0 - self.alpha)
            * self.filtered_gps_y
            + self.alpha * y
        )

        return (
            self.filtered_gps_x,
            self.filtered_gps_y
        )

    def apply_steering_low_pass_filter(
        self,
        current: float
    ) -> float:

        self.filtered_steering = (
            (1.0 - self.alpha)
            * self.filtered_steering
            + self.alpha * current
        )

        return self.filtered_steering

    # =========================================================
    # GPS callback
    # =========================================================
    def on_gps(
        self,
        msg: NavSatFix
    ) -> None:

        if (
            msg.status.status
            == NavSatStatus.STATUS_NO_FIX
        ):
            self.get_logger().warning(
                'GPS NO FIX: sample ignored',
                throttle_duration_sec=2.0
            )
            return

        if not (
            math.isfinite(msg.latitude)
            and math.isfinite(msg.longitude)
        ):
            return

        now = (
            self.get_clock().now().nanoseconds
            / 1e9
        )

        self.last_valid_gps_time_sec = now

        x, y = self.latlon_to_local(
            msg.latitude,
            msg.longitude
        )

        # 원시 GPS 좌표를 공통 alpha의 LPF로 평활화한다.
        x, y = self.apply_gps_low_pass_filter(
            x,
            y
        )

        self.current_xy = (
            x,
            y
        )

        self.current_latlon = (
            msg.latitude,
            msg.longitude
        )

        self.history.append(
            (
                now,
                x,
                y
            )
        )

        self.update_motion(
            now,
            x,
            y
        )

        self.update_waypoint_state()

        self.update_target_waypoint_heading()

        self.update_stanley()

        self.write_log(now)

    # =========================================================
    # GPS movement heading and speed
    # =========================================================
    def update_motion(
        self,
        now: float,
        x: float,
        y: float
    ) -> None:

        past = None

        for sample in reversed(
            self.history
        ):
            if (
                now - sample[0]
                >= self.heading_history_sec
            ):
                past = sample
                break

        if past is None:
            return

        past_time = past[0]
        past_x = past[1]
        past_y = past[2]

        dt = now - past_time

        distance = math.hypot(
            x - past_x,
            y - past_y
        )

        if dt > 0.0:
            self.speed_mps = (
                distance / dt
            )

        if (
            distance
            >= self.min_heading_move
        ):
            self.vehicle_heading = heading_rad(
                past_x,
                past_y,
                x,
                y
            )

    # =========================================================
    # Waypoint reach determination
    # =========================================================
    def update_waypoint_state(self) -> None:

        if self.current_xy is None:
            return

        current_x, current_y = (
            self.current_xy
        )

        while (
            self.target_index
            < len(self.waypoints)
        ):
            target_x, target_y = (
                self.waypoints[
                    self.target_index
                ]
            )

            distance = math.hypot(
                target_x - current_x,
                target_y - current_y
            )

            self.distance_to_target = (
                distance
            )

            if (
                distance
                > self.reach_distance
            ):
                break

            self.reached[
                self.target_index
            ] = True

            self.get_logger().info(
                f'Waypoint '
                f'{self.target_index} '
                f'reached: '
                f'{distance:.2f} m'
            )

            self.target_index += 1

        if (
            self.target_index
            >= len(self.waypoints)
        ):
            self.distance_to_target = 0.0
            self.steering = 0.0
            self.filtered_steering = 0.0
            self.target_waypoint_heading = None

            self.get_logger().info(
                'All waypoints reached',
                once=True
            )

    # =========================================================
    # Current position to target waypoint direction
    # =========================================================
    def update_target_waypoint_heading(
        self
    ) -> None:

        if self.current_xy is None:
            self.target_waypoint_heading = None
            return

        if (
            self.target_index
            >= len(self.waypoints)
        ):
            self.target_waypoint_heading = None
            return

        current_x, current_y = (
            self.current_xy
        )

        target_x, target_y = (
            self.waypoints[
                self.target_index
            ]
        )

        self.target_waypoint_heading = heading_rad(
            current_x,
            current_y,
            target_x,
            target_y
        )

    # =========================================================
    # Stanley active path segment
    # =========================================================
    def active_segment(
        self
    ) -> Tuple[
        Tuple[float, float],
        Tuple[float, float]
    ]:

        if self.target_index <= 0:
            return (
                self.waypoints[0],
                self.waypoints[1]
            )

        if (
            self.target_index
            >= len(self.waypoints)
        ):
            return (
                self.waypoints[-2],
                self.waypoints[-1]
            )

        return (
            self.waypoints[
                self.target_index - 1
            ],
            self.waypoints[
                self.target_index
            ]
        )

    # =========================================================
    # Stanley steering calculation
    # =========================================================
    def update_stanley(self) -> None:

        if (
            self.current_xy is None
            or self.vehicle_heading is None
        ):
            self.steering = 0.0
            self.filtered_steering = 0.0
            return

        if (
            self.target_index
            >= len(self.waypoints)
        ):
            self.steering = 0.0
            self.filtered_steering = 0.0
            return

        (
            (segment_start_x, segment_start_y),
            (segment_end_x, segment_end_y)
        ) = self.active_segment()

        segment_x = (
            segment_end_x
            - segment_start_x
        )

        segment_y = (
            segment_end_y
            - segment_start_y
        )

        segment_length = math.hypot(
            segment_x,
            segment_y
        )

        if segment_length < 1e-6:
            self.steering = 0.0
            self.filtered_steering = 0.0
            return

        self.path_heading = math.atan2(
            segment_y,
            segment_x
        )

        self.heading_error = normalize_rad(
            self.path_heading
            - self.vehicle_heading
        )

        current_x, current_y = (
            self.current_xy
        )

        self.cross_track_error = (
            segment_x
            * (
                current_y
                - segment_start_y
            )
            - segment_y
            * (
                current_x
                - segment_start_x
            )
        ) / segment_length

        correction = math.atan2(
            -self.stanley_gain
            * self.cross_track_error,
            self.speed_mps
            + self.softening_speed
        )

        # 횡오차에는 빠르게 반응하되, 횡오차 항 하나만으로
        # 큰 조향각이 발생하지 않도록 +/-4도로 제한한다.
        max_correction_rad = math.radians(4.0)

        correction = max(
            -max_correction_rad,
            min(
                max_correction_rad,
                correction
            )
        )

        raw_steering = normalize_rad(
            self.heading_gain
            * self.heading_error
            + correction
        )

        # 최종 한계는 기존과 동일하게 +/-20도를 유지한다.
        raw_steering = max(
            -self.max_steering_rad,
            min(
                self.max_steering_rad,
                raw_steering
            )
        )

        filtered_target = (
            self.apply_steering_low_pass_filter(
                raw_steering
            )
        )

        # 한 번에 +20도에서 -20도로 반전되는 현상을 막는다.
        # publish_period_sec=0.10, rate=15 deg/s이면
        # 한 번 계산할 때 최대 1.5도씩만 변한다.
        max_steering_step = (
            self.max_steering_rate_rad_per_sec
            * self.publish_period_sec
        )

        steering_difference = (
            filtered_target
            - self.steering
        )

        steering_difference = max(
            -max_steering_step,
            min(
                max_steering_step,
                steering_difference
            )
        )

        self.steering += steering_difference

        self.steering = max(
            -self.max_steering_rad,
            min(
                self.max_steering_rad,
                self.steering
            )
        )

        # LPF 내부 상태도 실제 출력값과 일치시킨다.
        self.filtered_steering = self.steering

    # =========================================================
    # Logging
    # =========================================================
    def write_log(
        self,
        now: float
    ) -> None:

        if (
            self.current_xy is None
            or self.current_latlon is None
        ):
            return

        latitude, longitude = (
            self.current_latlon
        )

        x, y = self.current_xy

        correction = None

        if (
            self.cross_track_error
            is not None
        ):
            correction = math.atan2(
                -self.stanley_gain
                * self.cross_track_error,
                self.speed_mps
                + self.softening_speed
            )

        def degrees_or_empty(
            angle: Optional[float]
        ) -> str:
            if angle is None:
                return ''

            return (
                f'{math.degrees(angle):.3f}'
            )

        self.log_writer.writerow([
            f'{now:.3f}',
            f'{latitude:.10f}',
            f'{longitude:.10f}',
            f'{x:.3f}',
            f'{y:.3f}',
            f'{self.speed_mps:.3f}',
            degrees_or_empty(
                self.vehicle_heading
            ),
            degrees_or_empty(
                self.path_heading
            ),
            degrees_or_empty(
                self.target_waypoint_heading
            ),
            degrees_or_empty(
                self.heading_error
            ),
            (
                ''
                if self.cross_track_error is None
                else
                f'{self.cross_track_error:.3f}'
            ),
            degrees_or_empty(
                correction
            ),
            f'{math.degrees(self.steering):.3f}',
            self.target_index,
            (
                ''
                if self.distance_to_target is None
                else
                f'{self.distance_to_target:.3f}'
            ),
            sum(self.reached)
        ])

        self.log_file.flush()

    # =========================================================
    # Point helper
    # =========================================================
    @staticmethod
    def point(
        x: float,
        y: float,
        z: float = 0.0
    ) -> Point:

        point = Point()

        point.x = float(x)
        point.y = float(y)
        point.z = float(z)

        return point

    # =========================================================
    # RViz publish
    # =========================================================
    def publish(self) -> None:

        now = (
            self.get_clock()
            .now()
            .to_msg()
        )

        marker_array = MarkerArray()

        # =====================================================
        # 1. Whole route
        # =====================================================
        route = Marker()

        route.header.frame_id = (
            self.frame_id
        )

        route.header.stamp = now

        route.ns = 'route'
        route.id = 0

        route.type = (
            Marker.LINE_STRIP
        )

        route.action = (
            Marker.ADD
        )

        route.pose.orientation.w = 1.0

        route.scale.x = 0.12

        route.color.r = 0.5
        route.color.g = 0.5
        route.color.b = 0.5
        route.color.a = 0.9

        route.points = [
            self.point(
                x,
                y,
                0.05
            )
            for x, y
            in self.waypoints
        ]

        marker_array.markers.append(
            route
        )

        # =====================================================
        # 2. Reach areas
        #
        # CYLINDER scale.x and scale.y are diameters.
        # reach_distance 0.30 m -> diameter 0.60 m
        # =====================================================
        for index, (
            waypoint_x,
            waypoint_y
        ) in enumerate(
            self.waypoints
        ):
            reach_area = Marker()

            reach_area.header.frame_id = (
                self.frame_id
            )

            reach_area.header.stamp = now

            reach_area.ns = (
                'waypoint_reach_area'
            )

            reach_area.id = index

            reach_area.type = (
                Marker.CYLINDER
            )

            reach_area.action = (
                Marker.ADD
            )

            reach_area.pose.position.x = (
                float(waypoint_x)
            )

            reach_area.pose.position.y = (
                float(waypoint_y)
            )

            reach_area.pose.position.z = 0.03

            reach_area.pose.orientation.x = 0.0
            reach_area.pose.orientation.y = 0.0
            reach_area.pose.orientation.z = 0.0
            reach_area.pose.orientation.w = 1.0

            reach_area.scale.x = (
                self.reach_distance * 2.0
            )

            reach_area.scale.y = (
                self.reach_distance * 2.0
            )

            reach_area.scale.z = 0.02

            # Transparent yellow
            reach_area.color.r = 1.0
            reach_area.color.g = 1.0
            reach_area.color.b = 0.0
            reach_area.color.a = 0.25

            marker_array.markers.append(
                reach_area
            )

        # =====================================================
        # 3. Waypoint spheres
        #
        # Blue   : waiting
        # Magenta: current target
        # Green  : reached
        # =====================================================
        for index, (
            waypoint_x,
            waypoint_y
        ) in enumerate(
            self.waypoints
        ):
            waypoint_marker = Marker()

            waypoint_marker.header.frame_id = (
                self.frame_id
            )

            waypoint_marker.header.stamp = now

            waypoint_marker.ns = 'waypoints'
            waypoint_marker.id = index

            waypoint_marker.type = (
                Marker.SPHERE
            )

            waypoint_marker.action = (
                Marker.ADD
            )

            waypoint_marker.pose.position.x = (
                float(waypoint_x)
            )

            waypoint_marker.pose.position.y = (
                float(waypoint_y)
            )

            waypoint_marker.pose.position.z = 0.20

            waypoint_marker.pose.orientation.x = 0.0
            waypoint_marker.pose.orientation.y = 0.0
            waypoint_marker.pose.orientation.z = 0.0
            waypoint_marker.pose.orientation.w = 1.0

            waypoint_marker.scale.x = 0.45
            waypoint_marker.scale.y = 0.45
            waypoint_marker.scale.z = 0.45

            if self.reached[index]:

                # Reached waypoint: green
                waypoint_marker.color.r = 0.0
                waypoint_marker.color.g = 1.0
                waypoint_marker.color.b = 0.0

            elif index == self.target_index:

                # Current target waypoint: magenta
                waypoint_marker.color.r = 1.0
                waypoint_marker.color.g = 0.0
                waypoint_marker.color.b = 1.0

                waypoint_marker.scale.x = 0.65
                waypoint_marker.scale.y = 0.65
                waypoint_marker.scale.z = 0.65

            else:

                # Waiting waypoint: blue
                waypoint_marker.color.r = 0.0
                waypoint_marker.color.g = 0.2
                waypoint_marker.color.b = 1.0

            waypoint_marker.color.a = 1.0

            marker_array.markers.append(
                waypoint_marker
            )

        # =====================================================
        # 4. Vehicle and arrows
        # =====================================================
        if self.current_xy is not None:

            current_x, current_y = (
                self.current_xy
            )

            # Vehicle position
            vehicle_marker = Marker()

            vehicle_marker.header.frame_id = (
                self.frame_id
            )

            vehicle_marker.header.stamp = now

            vehicle_marker.ns = 'vehicle'
            vehicle_marker.id = 0

            vehicle_marker.type = (
                Marker.SPHERE
            )

            vehicle_marker.action = (
                Marker.ADD
            )

            vehicle_marker.pose.position.x = (
                float(current_x)
            )

            vehicle_marker.pose.position.y = (
                float(current_y)
            )

            vehicle_marker.pose.position.z = 0.30

            vehicle_marker.pose.orientation.x = 0.0
            vehicle_marker.pose.orientation.y = 0.0
            vehicle_marker.pose.orientation.z = 0.0
            vehicle_marker.pose.orientation.w = 1.0

            vehicle_marker.scale.x = 0.65
            vehicle_marker.scale.y = 0.65
            vehicle_marker.scale.z = 0.65

            vehicle_marker.color.r = 1.0
            vehicle_marker.color.g = 0.0
            vehicle_marker.color.b = 0.0
            vehicle_marker.color.a = 1.0

            marker_array.markers.append(
                vehicle_marker
            )

            # Red arrow: current vehicle heading
            if (
                self.vehicle_heading
                is not None
            ):
                marker_array.markers.append(
                    self.arrow(
                        now,
                        'vehicle_heading',
                        0,
                        current_x,
                        current_y,
                        self.vehicle_heading,
                        1.0,
                        0.0,
                        0.0
                    )
                )

            # Green arrow: direction to current target waypoint
            if (
                self.target_waypoint_heading
                is not None
            ):
                marker_array.markers.append(
                    self.arrow(
                        now,
                        'target_waypoint_heading',
                        0,
                        current_x,
                        current_y,
                        self.target_waypoint_heading,
                        0.0,
                        1.0,
                        0.0
                    )
                )

        # =====================================================
        # 5. Publish MarkerArray
        # =====================================================
        self.marker_pub.publish(
            marker_array
        )

        # =====================================================
        # 6. Publish numeric topics
        # =====================================================
        self.steering_pub.publish(
            Float64(
                data=math.degrees(
                    self.steering
                )
            )
        )

        self.speed_pub.publish(
            Float64(
                data=self.speed_mps
            )
        )

        self.target_pub.publish(
            Int32(
                data=self.target_index
            )
        )

        now_sec = self.get_clock().now().nanoseconds / 1e9
        gps_is_fresh = (
            self.last_valid_gps_time_sec is not None
            and (
                now_sec - self.last_valid_gps_time_sec
                <= self.gps_control_timeout_sec
            )
        )

        control_active = (
            self.current_xy is not None
            and gps_is_fresh
            and self.target_index < len(self.waypoints)
        )

        self.control_active_pub.publish(
            Bool(data=control_active)
        )

        if (
            self.vehicle_heading
            is not None
        ):
            self.heading_pub.publish(
                Float64(
                    data=math.degrees(
                        self.vehicle_heading
                    )
                )
            )

        # Path heading remains available as a topic for Stanley verification.
        # It is not displayed as a yellow arrow in RViz.
        if (
            self.path_heading
            is not None
        ):
            self.path_heading_pub.publish(
                Float64(
                    data=math.degrees(
                        self.path_heading
                    )
                )
            )

        if (
            self.target_waypoint_heading
            is not None
        ):
            self.target_heading_pub.publish(
                Float64(
                    data=math.degrees(
                        self.target_waypoint_heading
                    )
                )
            )

        if (
            self.cross_track_error
            is not None
        ):
            self.cte_pub.publish(
                Float64(
                    data=self.cross_track_error
                )
            )

    # =========================================================
    # Arrow marker helper
    # =========================================================
    def arrow(
        self,
        stamp,
        namespace: str,
        marker_id: int,
        x: float,
        y: float,
        angle: float,
        red: float,
        green: float,
        blue: float
    ) -> Marker:

        marker = Marker()

        marker.header.frame_id = (
            self.frame_id
        )

        marker.header.stamp = stamp

        marker.ns = namespace
        marker.id = marker_id

        marker.type = Marker.ARROW
        marker.action = Marker.ADD

        marker.points = [
            self.point(
                x,
                y,
                0.45
            ),
            self.point(
                x
                + self.arrow_length
                * math.cos(angle),
                y
                + self.arrow_length
                * math.sin(angle),
                0.45
            )
        ]

        marker.scale.x = 0.15
        marker.scale.y = 0.30
        marker.scale.z = 0.30

        marker.color.r = red
        marker.color.g = green
        marker.color.b = blue
        marker.color.a = 1.0

        return marker


def main(args=None):

    rclpy.init(args=args)

    node = None

    try:
        node = StanleyWaypointNode()
        rclpy.spin(node)

    except KeyboardInterrupt:
        pass

    except Exception as exc:

        if node is not None:
            node.get_logger().fatal(
                str(exc)
            )
        else:
            print(
                f'FATAL: {exc}'
            )

        raise

    finally:

        if node is not None:
            node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
