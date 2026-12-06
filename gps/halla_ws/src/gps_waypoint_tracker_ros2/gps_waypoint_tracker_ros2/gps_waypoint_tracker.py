#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ROS2 + matplotlib · GPS waypoint 추종 & 조향각 퍼블리시 (Pure Pursuit 버전)

입력: (param) fix_topic  (sensor_msgs/msg/NavSatFix, default=/gps1/fix)
출력:
  /filtered_steering_angle1 (std_msgs/msg/Float32)  → LPF + "부호 반전 유지"
  /current_waypoint_index1 (std_msgs/msg/Int32)     → 현재 목표(도달 판정용) 웨이포인트 인덱스

조향 계산 방식
--------------
예전엔 "현재 목표 웨이포인트까지의 방위각차를 그대로 클리핑"하는 방식이라
웨이포인트가 바뀌는 순간 목표벡터가 툭 꺾이고, 그걸 LPF로 누르다보니
반응속도(tau 낮춤)와 부드러움(tau 높임)이 서로를 깎아먹는 구조였음.

이번엔 클래식 Pure Pursuit으로 바꿈:
  1) 현재 위치에서 lookahead 거리(Ld) 앞에 있는 경로상의 점(carrot point)을
     목표로 잡음. Ld는 속도에 비례해서 늘어남 (저속=민첩, 고속=부드럽게).
  2) steering = atan2(2*L*sin(alpha), Ld)  (L=wheelbase, alpha=heading과
     carrot point 사이의 각도) — 차량 기하를 반영한 곡률 기반 조향이라
     헤딩이 좀 튀어도 결과 조향각은 훨씬 덜 튐.
  3) 그 위에 기존 1차 LPF를 얇게 얹어서 마지막 잔노이즈만 정리.

정지/출발 자세는 증가 인덱스 방향의 경로 접선을 사용하고, 이동 자세는
u-blox NavPVT heading-of-motion을 사용함. 위치 두 점 간 1 m 기준선 방식은
사용하지 않으며, 이동 중 motion heading이 불확실하면 출력을 중립화함.

파라미터:
  csv_path          (str)   : 웨이포인트 CSV 경로
  fix_topic         (str)   : NavSatFix 토픽      (기본: /gps1/fix)
  enable_plot       (bool)  : matplotlib 표시     (기본: true)
  dt                (float) : 필터 샘플 주기 [s]  (기본: 0.05 = 50ms)
  tau               (float) : 1차 LPF 시간상수[s] (기본: 0.12, 예전 0.25보다 낮춤)
  wheelbase_m       (float) : 차량 축거 [m]        (기본: 0.44)
  lookahead_min_m   (float) : 최소 lookahead 거리 [m] (기본: 1.5)
  lookahead_gain_s  (float) : 속도비례 lookahead 게인 [s] (Ld += gain*speed)
  lookahead_max_m   (float) : 최대 lookahead 거리 [m] (기본: 4.0)
  speed_filter_alpha(float) : GPS delta로 추정한 속도의 스무딩 계수 (기본: 0.3)
  navpvt_topic      (str)   : u-blox NavPVT RTK 품질 토픽
  rtk_ready_hold_sec(float) : Float/Fixed 연속 유지 후 활성화 [s] (기본: 2.0)
  heading_invalid_hold_sec(float): 순간 motion-heading 드롭아웃 유지 [s] (기본: 0.6)
  force_route_tangent_heading(bool): 리프트 시험 전용 경로 접선 고정 (기본: false)
  cruise_speed_mps  (float) : TRAJ_FD 순항 속도 [m/s] (기본: 0.5556 = 2 km/h)
"""

import math
import os
import threading
import time

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import rclpy
from ament_index_python.packages import get_package_share_directory
from rclpy.executors import ExternalShutdownException, SingleThreadedExecutor
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from sensor_msgs.msg import NavSatFix, NavSatStatus
from std_msgs.msg import Bool, Float32, Float64MultiArray, Int32, String
from ublox_msgs.msg import NavPVT

from fma_adas_msgs.msg import TrajectoryCommand

from .course_segment_config import (
    course_segment_ranges_from_json,
    metadata_for_reduced_index,
    reduce_waypoint_coordinates,
)

from .route_progress import project_progress, reacquire_progress

# ====== 상수 ======
EARTH_RADIUS   = 6378137.0     # [m]
GPS_SIGN       = 1.0           # 0x321 C0~C3 부호: +1 = 피팅 그대로(오른쪽 +), -1 = 뒤집음(왼쪽 +, 11-30~12-01 저녁까지)
MIN_DISTANCE   = 2.2           # [m] 웨이포인트 간 최소 간격 (2026-12-01 실제 미터로 바뀌며 2.8→2.2: 예전 메르카토르 2.8 m 와 같은 거리, 363점 유지)
TARGET_RADIUS  = 2.8           # [m] 목표 웨이포인트 도달 반경 (진행상황 판정용)
ANGLE_LIMIT_DEG = 27.0         # [deg] 조향 제한

# ====== 전역 상태 ======
filtered_steering_angle = 0.0
current_x, current_y = [], []
current_waypoint_index = 0
progress_index = 0
projection_lost_since = None  # 2026-12-01 경로 투영을 잃은 시각 (재포착용)
REACQUIRE_AFTER_S = 2.0
progress_index_pub = None
PROGRESS_CORRIDOR_M = 3.0
initial_snap_done = False   # 첫 fix에서 가장 가까운 웨이포인트로 한 번만 스냅

# 필터 파라미터(파라미터 서버에서 로드)
DT   = 0.05   # [s]   기본 50ms
TAU  = 0.12   # [s]   Pure Pursuit 자체가 스무딩 역할을 해줘서 예전(0.25)보다 낮춤
ALPHA = None  # dt/(tau+dt)로 계산

# Pure Pursuit 파라미터(파라미터 서버에서 로드)
WHEELBASE_M = 0.44
LOOKAHEAD_MIN_M = 1.5
LOOKAHEAD_GAIN_S = 0.6
LOOKAHEAD_MAX_M = 4.0
SPEED_FILTER_ALPHA = 0.3

# RTK Float/Fixed drive gate.  NavPVT is authoritative for carrier phase
# state because the installed ublox_gps driver maps only Fixed (not Float) to
# NavSatFix STATUS_GBAS_FIX.  NavSatFix covariance is still required so a
# carrier solution with degraded horizontal accuracy cannot drive.
RTK_DRIVE_MAX_HORIZONTAL_VARIANCE_M2 = 0.09
RTK_NAVPVT_MAX_H_ACC_MM = 300.0
RTK_NAVPVT_TIMEOUT_SEC = 0.5
RTK_READY_HOLD_SEC = 2.0

# A single-antenna receiver cannot measure vehicle attitude while stationary.
# The operator aligns the vehicle with the increasing route direction before
# launch, so use that route tangent only at standstill/very low speed.  Once
# moving, switch to the F9P Doppler heading-of-motion.  This deliberately does
# not use the downloaded 1 m rolling position baseline.
MOTION_HEADING_EXIT_SPEED_MPS = 0.3
MOTION_HEADING_ENTER_SPEED_MPS = 0.5
MOTION_HEADING_MAX_ACCURACY_DEG = 15.0
HEADING_INVALID_HOLD_SEC = 0.6
FORCE_ROUTE_TANGENT_HEADING = False

# 속도 추정용 상태 (GPS 위치 델타 기반, ROS 시간 사용)
last_fix_time_sec = None
estimated_speed_mps = 0.3  # 초기값: 아주 낮은 속도로 가정(보수적)

# RTK gate state (monotonic wall time; independent of ROS /use_sim_time).
rtk_ready = False
rtk_ready_candidate_since = None
latest_navpvt_quality_ok = False
last_navpvt_monotonic = None
latest_navpvt_ground_speed_mps = 0.0
latest_navpvt_heading_deg = None
latest_navpvt_heading_accuracy_deg = None
latest_navpvt_motion_heading_required = False
last_valid_heading_vector = None
heading_invalid_since = None

# ROS 노드와 퍼블리셔 (Node 생성 이후 실제 인스턴스 생성)
ros_node = None
steering_pub = None
waypoint_index_pub = None
final_distance_pub = None
final_reached_pub = None
rtk_ready_pub = None
heading_valid_pub = None
heading_source_pub = None
last_heading_source = None
final_waypoint_reached = False
FINAL_STOP_RADIUS_M = 0.8
trajectory_pub = None
pp_debug_pub = None  # 2026-11-30 분석 기록용 /gps_tracker/pp_debug

# Parallel metadata for every retained point in ``reduced_waypoints``.  The
# tracker intentionally keeps the existing 2xN numpy array for all geometry,
# while this tuple preserves the original CSV data-row index and course
# schedule after distance-based waypoint reduction.
reduced_waypoint_metadata = ()
active_course_segment_ranges = ()
last_active_course_metadata = None

# TRAJ_FD(3차 다항식, TC275로 직접 전송) 관련 파라미터 (파라미터 서버에서 로드)
LOOKAHEAD_M = 12.0
MIN_FIT_POINTS = 3
CRUISE_SPEED_MPS = 2.0 / 3.6

# The waypoint index is intentionally advanced before the vehicle reaches the
# target circle.  Search behind that index so the polynomial is anchored to the
# segment actually beside the vehicle, not extrapolated back from two distant
# forward points.  Resampling adds numerical support without pretending that
# interpolated samples are independent measurements: point_count below remains
# the number of original waypoint vertices supporting the fit.
TRAJECTORY_FIT_BACKTRACK_POINTS = 4
TRAJECTORY_FIT_BACKWARD_ARC_M = 3.0
TRAJECTORY_FIT_FORWARD_MARGIN_M = 3.0
TRAJECTORY_FIT_SAMPLE_SPACING_M = 0.75
# AURIX previews from 0.3 m.  Keeping 0.5 m here lets the final-segment fit
# remain valid until the tracker's 0.8 m final-stop latch takes ownership.
TRAJECTORY_FIT_MIN_FORWARD_SPAN_M = 0.5
TRAJECTORY_FIT_MAX_DEGREE = 2
TRAJECTORY_FIT_MAX_ANCHOR_EXTRAPOLATION_M = 2.0
TRAJECTORY_FIT_MAX_RMS_M = 0.50


# ====== 유틸 ======
def loginfo(message, *args):
    """ROS1 스타일의 서식 문자열을 ROS2 logger로 기록."""
    if args:
        message = message % args
    ros_node.get_logger().info(message)


# 2026-12-01: Web Mercator 는 위도 φ 에서 거리가 1/cos(φ) 배로 커짐 (37.3° 에서 1.257배).
# 그대로 쓰면 반경·허용 폭·주시 거리·C0~C3 가 전부 실제 미터와 달라서, 경로 기준 위도의
# 축척 cos(φ0) 을 곱해 실제 미터로 맞춘다. φ0 는 웨이포인트 첫 점 위도 (load 때 설정).
MERCATOR_SCALE = None


def set_mercator_reference_latitude(lat_deg):
    global MERCATOR_SCALE
    MERCATOR_SCALE = math.cos(math.radians(float(lat_deg)))


def lat_lon_to_meters(lat, lon):
    """(deg, deg) -> (m, m) Web Mercator × cos(기준 위도) = 소구역 실제 미터"""
    k = MERCATOR_SCALE if MERCATOR_SCALE is not None else math.cos(math.radians(lat))
    x = EARTH_RADIUS * lon * math.pi / 180.0 * k
    y = EARTH_RADIUS * math.log(math.tan((90.0 + lat) * math.pi / 360.0)) * k
    return x, y


def distance_in_meters(x1, y1, x2, y2):
    return math.hypot(x2 - x1, y2 - y1)


def navsat_fix_has_bounded_horizontal_covariance(
    message,
    maximum_horizontal_variance=RTK_DRIVE_MAX_HORIZONTAL_VARIANCE_M2,
):
    """Return whether NavSatFix contains a usable horizontal covariance.

    Carrier-phase Float/Fixed classification deliberately comes from NavPVT.
    The installed ublox_gps driver reports STATUS_GBAS_FIX only for Fixed, so
    requiring that status here would incorrectly inhibit valid Float fixes.
    """
    try:
        status = int(message.status.status)
        variance_x = float(message.position_covariance[0])
        variance_y = float(message.position_covariance[4])
        covariance_type = int(message.position_covariance_type)
        limit = max(0.0, float(maximum_horizontal_variance))
    except (AttributeError, IndexError, TypeError, ValueError):
        return False

    return (
        status != NavSatStatus.STATUS_NO_FIX
        and covariance_type != NavSatFix.COVARIANCE_TYPE_UNKNOWN
        and math.isfinite(variance_x)
        and math.isfinite(variance_y)
        and 0.0 <= variance_x <= limit
        and 0.0 <= variance_y <= limit
    )


def navsat_fix_is_rtk_float_or_fixed(
    message,
    maximum_horizontal_variance=RTK_DRIVE_MAX_HORIZONTAL_VARIANCE_M2,
):
    """Compatibility helper for sources mapping both RTK modes to GBAS.

    The active gate additionally requires a fresh NavPVT message so it works
    with ublox_gps, whose NavSatFix conversion maps only RTK Fixed to GBAS.
    """
    try:
        status = int(message.status.status)
    except (AttributeError, TypeError, ValueError):
        return False
    return (
        status == NavSatStatus.STATUS_GBAS_FIX
        and navsat_fix_has_bounded_horizontal_covariance(
            message,
            maximum_horizontal_variance,
        )
    )


def navpvt_is_rtk_float_or_fixed(
    message,
    maximum_horizontal_accuracy_mm=RTK_NAVPVT_MAX_H_ACC_MM,
):
    """Validate u-blox differential carrier-phase Float or Fixed quality."""
    try:
        flags = int(message.flags)
        horizontal_accuracy_mm = float(message.h_acc)
        accuracy_limit_mm = max(0.0, float(maximum_horizontal_accuracy_mm))
    except (AttributeError, TypeError, ValueError):
        return False

    carrier_phase = flags & int(NavPVT.FLAGS_CARRIER_PHASE_MASK)
    carrier_phase_ok = carrier_phase in (
        int(NavPVT.CARRIER_PHASE_FLOAT),
        int(NavPVT.CARRIER_PHASE_FIXED),
    )
    return (
        bool(flags & int(NavPVT.FLAGS_GNSS_FIX_OK))
        and bool(flags & int(NavPVT.FLAGS_DIFF_SOLN))
        and carrier_phase_ok
        and math.isfinite(horizontal_accuracy_mm)
        and 0.0 <= horizontal_accuracy_mm <= accuracy_limit_mm
    )


def route_tangent_vector(waypoints, start_index):
    """Return the increasing-index route tangent in world (east, north)."""
    if waypoints is None or waypoints.ndim != 2 or waypoints.shape[1] < 2:
        return None

    last_index = waypoints.shape[1] - 1
    index = max(0, min(int(start_index), last_index))
    if index < last_index:
        first_index, second_index = index, index + 1
    else:
        first_index, second_index = index - 1, index

    vector = np.asarray(
        [
            waypoints[0][second_index] - waypoints[0][first_index],
            waypoints[1][second_index] - waypoints[1][first_index],
        ],
        dtype=np.float64,
    )
    norm = float(np.linalg.norm(vector))
    if not math.isfinite(norm) or norm <= 1e-6:
        return None
    return vector / norm


def navpvt_motion_heading_vector(
    ground_speed_mps,
    heading_deg,
    heading_accuracy_deg,
    minimum_speed_mps=MOTION_HEADING_EXIT_SPEED_MPS,
    maximum_accuracy_deg=MOTION_HEADING_MAX_ACCURACY_DEG,
):
    """Convert F9P clockwise-from-north motion heading to (east, north)."""
    try:
        speed = float(ground_speed_mps)
        heading = float(heading_deg)
        accuracy = float(heading_accuracy_deg)
    except (TypeError, ValueError):
        return None

    if (
        not math.isfinite(speed)
        or not math.isfinite(heading)
        or not math.isfinite(accuracy)
        or speed < max(0.0, float(minimum_speed_mps))
        or accuracy < 0.0
        or accuracy > max(0.0, float(maximum_accuracy_deg))
    ):
        return None

    bearing_rad = math.radians(heading % 360.0)
    return np.asarray(
        [math.sin(bearing_rad), math.cos(bearing_rad)],
        dtype=np.float64,
    )


def update_motion_heading_required(
    currently_required,
    ground_speed_mps,
    enter_speed_mps=MOTION_HEADING_ENTER_SPEED_MPS,
    exit_speed_mps=MOTION_HEADING_EXIT_SPEED_MPS,
):
    """Apply speed hysteresis to the moving-heading safety requirement."""
    try:
        speed = float(ground_speed_mps)
    except (TypeError, ValueError):
        return True
    if not math.isfinite(speed) or speed < 0.0:
        return True

    enter_speed = max(0.0, float(enter_speed_mps))
    exit_speed = max(0.0, min(float(exit_speed_mps), enter_speed))
    if currently_required:
        return speed >= exit_speed
    return speed >= enter_speed


def select_vehicle_heading_vector(
    waypoints,
    start_index,
    ground_speed_mps,
    heading_deg,
    heading_accuracy_deg,
    motion_heading_required,
    minimum_speed_mps=MOTION_HEADING_EXIT_SPEED_MPS,
    maximum_accuracy_deg=MOTION_HEADING_MAX_ACCURACY_DEG,
    force_route_tangent=False,
):
    """Select a safe attitude source without a rolling GPS baseline.

    Below the motion-heading threshold, the increasing-index route tangent is
    used under the explicit pre-drive alignment assumption.  At normal motion
    speed an accurate F9P heading-of-motion is mandatory; invalid heading then
    fails closed instead of silently treating the route as vehicle attitude.
    """
    if force_route_tangent:
        tangent = route_tangent_vector(waypoints, start_index)
        if tangent is None:
            return None, 'forced-route-tangent-invalid'
        return tangent, 'forced-route-tangent'

    motion_vector = navpvt_motion_heading_vector(
        ground_speed_mps,
        heading_deg,
        heading_accuracy_deg,
        minimum_speed_mps,
        maximum_accuracy_deg,
    )
    if motion_heading_required:
        if motion_vector is None:
            return None, 'moving-heading-invalid'
        return motion_vector, 'navpvt-motion'

    if motion_vector is not None:
        return motion_vector, 'navpvt-motion'

    tangent = route_tangent_vector(waypoints, start_index)
    if tangent is None:
        return None, 'route-tangent-invalid'
    return tangent, 'route-tangent'


def apply_heading_dropout_hold(
    candidate_vector,
    candidate_source,
    last_valid_vector,
    invalid_since,
    now_sec,
    hold_sec=HEADING_INVALID_HOLD_SEC,
):
    """Hold the last valid heading across a bounded NavPVT dropout.

    RTK loss is handled separately and still fails closed immediately.  This
    grace period only prevents one noisy motion-heading sample from emitting a
    disabled trajectory and forcing the AURIX into CAN re-arm.
    """
    now_sec = float(now_sec)
    hold_sec = max(0.0, float(hold_sec))
    if candidate_vector is not None:
        accepted = np.asarray(candidate_vector, dtype=np.float64).copy()
        return accepted, str(candidate_source), accepted.copy(), None

    if invalid_since is None:
        invalid_since = now_sec
    if (
        last_valid_vector is not None
        and now_sec >= float(invalid_since)
        and now_sec - float(invalid_since) <= hold_sec
    ):
        held = np.asarray(last_valid_vector, dtype=np.float64).copy()
        return held, f'{candidate_source}-held', held.copy(), invalid_since
    return None, str(candidate_source), last_valid_vector, invalid_since


def update_continuous_quality_gate(
    raw_quality_ok,
    now_sec,
    candidate_since,
    hold_sec=RTK_READY_HOLD_SEC,
):
    """Apply an immediate-off, continuous-hold-before-on quality gate."""
    now_sec = float(now_sec)
    if not raw_quality_ok or not math.isfinite(now_sec):
        return False, None

    if candidate_since is None or not math.isfinite(float(candidate_since)):
        candidate_since = now_sec
    ready = now_sec - float(candidate_since) >= max(0.0, float(hold_sec))
    return ready, float(candidate_since)


def build_neutral_trajectory_message(stamp=None):
    """Build a transport-neutral, disabled waypoint heartbeat."""
    message = TrajectoryCommand()
    if stamp is not None:
        message.header.stamp = stamp
    message.c0_m = message.c1 = message.c2_inv_m = message.c3_inv_m2 = 0.0
    message.min_speed_kph = 0.0
    message.max_speed_kph = 0.0
    message.valid_length_m = 0.0
    message.enable = False
    message.function_id = TrajectoryCommand.FUNCTION_WAYPOINT
    message.request_status = TrajectoryCommand.REQUEST_INACTIVE
    message.course_segment = 0
    message.confidence_pct = 0
    message.context = 0
    return message


def _pick_column(df_cols, candidates):
    """df 컬럼 목록(df_cols)에서 candidates 중 첫 번째로 일치하는 이름을 반환 (소문자 매칭). 없으면 None."""
    for c in candidates:
        if c in df_cols:
            return c
    return None


def build_reduced_waypoints(
    csv_path,
    course_segment_ranges=(),
    return_metadata=False,
):
    """
    CSV 컬럼 자동 인식:
      - 위/경도(도): (latitude|lat), (longitude|lon)
      - 동/북   (m): (east|easting|x), (north|northing|y)
    어떤 모드를 썼는지 INFO 로깅.
    """
    # 경로 정규화 + 확장
    csv_path = os.path.expanduser(csv_path)

    # 구분자/BOM 자동 처리
    df = pd.read_csv(csv_path, encoding='utf-8-sig', engine='python', sep=None)
    # 컬럼 전처리: 소문자 + 좌우공백 제거
    df.columns = [str(c).strip().lower() for c in df.columns]

    cols = set(df.columns)
    # 후보군 정의
    lat_cands  = ['latitude', 'lat']
    lon_cands  = ['longitude', 'lon']
    east_cands = ['east', 'easting', 'x']
    north_cands= ['north', 'northing', 'y']

    lat_col  = _pick_column(cols, lat_cands)
    lon_col  = _pick_column(cols, lon_cands)
    east_col = _pick_column(cols, east_cands)
    north_col= _pick_column(cols, north_cands)

    if lat_col and lon_col:
        # 위/경도(도) → m 변환
        lat = pd.to_numeric(df[lat_col], errors='coerce').to_numpy()
        lon = pd.to_numeric(df[lon_col], errors='coerce').to_numpy()
        finite_lat = lat[np.isfinite(lat)]
        if finite_lat.size:
            set_mercator_reference_latitude(finite_lat[0])
            loginfo("Mercator scale cos(%.6f deg) = %.6f (distances in true meters)",
                    finite_lat[0], MERCATOR_SCALE)
        pts = [lat_lon_to_meters(a, b) for a, b in zip(lat, lon)]
        wx, wy = zip(*pts)
        loginfo("Waypoints from lat/lon columns: (%s, %s)", lat_col, lon_col)
    elif east_col and north_col:
        # 이미 m 좌표
        wx = pd.to_numeric(df[east_col],  errors='coerce').to_numpy()
        wy = pd.to_numeric(df[north_col], errors='coerce').to_numpy()
        loginfo("Waypoints from east/north columns: (%s, %s)", east_col, north_col)
    else:
        # 사용 가능한 컬럼 보여주고 실패
        available = ", ".join(sorted(cols))
        raise ValueError(
            "CSV에서 사용할 좌표 컬럼을 찾지 못했습니다.\n"
            f"- 허용되는 조합 1) lat/lon  2) east/north (또는 x/y)\n"
            f"- 현재 컬럼: {available}"
        )

    # 간격 축소(>= MIN_DISTANCE).  Keep the original zero-based CSV data-row
    # index beside every retained point so the course table remains correct
    # even though the geometry array is reduced.
    reduced_x, reduced_y, reduced_metadata = reduce_waypoint_coordinates(
        wx,
        wy,
        course_segment_ranges,
        MIN_DISTANCE,
    )

    points = np.array([reduced_x, reduced_y])  # shape: (2, N)
    if return_metadata:
        return points, tuple(reduced_metadata)
    return points


def signed_angle_deg(v1, v2):
    """두 벡터 사이 부호 있는 각도(도). 반시계 양수, 시계 음수."""
    n1 = np.linalg.norm(v1)
    n2 = np.linalg.norm(v2)
    if n1 == 0 or n2 == 0:
        return 0.0
    dot = float(np.dot(v1, v2)) / (n1 * n2)
    dot = max(min(dot, 1.0), -1.0)
    ang = math.degrees(math.acos(dot))
    cross = v1[0]*v2[1] - v1[1]*v2[0]
    return ang if cross >= 0 else -ang


def vehicle_frame_xy(dx, dy, heading_rad):
    """World-frame delta(dx,dy) -> vehicle-local (forward, right[SAE +]).

    heading_rad: world-frame bearing of the vehicle (atan2 convention,
    CCW from +x). Derived and checked against a simple case: heading due
    +y (90 deg), a point directly on +x (east) must land on local_y>0
    (right of a north-facing vehicle is east) - confirmed by this formula.
    """
    forward = dx * math.cos(heading_rad) + dy * math.sin(heading_rad)
    right = dx * math.sin(heading_rad) - dy * math.cos(heading_rad)
    return forward, right


def compute_trajectory_poly(cx, cy, heading_rad, waypoints, start_index,
                            lookahead_m, min_fit_points):
    """Build a stable vehicle-frame path polynomial around the vehicle.

    The target index can lead the vehicle by one or two waypoint intervals.
    Fitting only points after that index makes c0/c1 a long backward
    extrapolation and frequently leaves just two points.  Instead this routine
    finds the closest *local path segment*, derives the real path lateral
    offset at x=0, and fits resampled path data both behind and ahead.

    The x=0 anchor is ``(0, path_lateral_at_vehicle_x)``.  It must not be forced
    to (0, 0), because that would erase genuine cross-track error whenever the
    vehicle is beside the path.  A fit is returned only when at least
    ``min_fit_points`` original waypoint vertices support it.
    """
    try:
        n = int(waypoints.shape[1])
    except (AttributeError, IndexError, TypeError, ValueError):
        return None
    if n < 2 or not math.isfinite(lookahead_m) or lookahead_m <= 0.0:
        return None

    target_index = max(0, min(int(start_index), n - 1))
    first_index = max(0, target_index - TRAJECTORY_FIT_BACKTRACK_POINTS)

    # Limit the forward search by route arc length.  Scanning the complete
    # route would allow the closing segment of a loop to steal the projection
    # while the vehicle is near waypoint zero.
    last_index = max(first_index + 1, target_index)
    last_index = min(last_index, n - 1)
    forward_arc_m = 0.0
    while last_index < n - 1:
        dx = float(waypoints[0][last_index + 1] - waypoints[0][last_index])
        dy = float(waypoints[1][last_index + 1] - waypoints[1][last_index])
        forward_arc_m += math.hypot(dx, dy)
        last_index += 1
        if forward_arc_m >= lookahead_m + TRAJECTORY_FIT_FORWARD_MARGIN_M:
            break

    if last_index <= first_index:
        return None

    local_points = []
    for index in range(first_index, last_index + 1):
        wx = float(waypoints[0][index])
        wy = float(waypoints[1][index])
        if not (math.isfinite(wx) and math.isfinite(wy)):
            return None
        local_points.append(vehicle_frame_xy(wx - cx, wy - cy, heading_rad))
    local_points = np.asarray(local_points, dtype=np.float64)

    segment_lengths = np.hypot(
        np.diff(local_points[:, 0]), np.diff(local_points[:, 1])
    )
    if not np.all(np.isfinite(segment_lengths)):
        return None
    cumulative_s = np.concatenate(([0.0], np.cumsum(segment_lengths)))

    # Project the vehicle origin onto the closest segment in the local index
    # window.  Degenerate duplicate waypoints are ignored.
    best = None
    for local_index, segment_length in enumerate(segment_lengths):
        if segment_length <= 1e-6:
            continue
        p0 = local_points[local_index]
        vector = local_points[local_index + 1] - p0
        t = float(np.clip(-np.dot(p0, vector) / np.dot(vector, vector), 0.0, 1.0))
        projection = p0 + t * vector
        distance_sq = float(np.dot(projection, projection))
        if best is None or distance_sq < best[0]:
            best = (distance_sq, local_index, t, projection)
    if best is None:
        return None

    _, anchor_segment_index, anchor_t, projection = best
    anchor_p0 = local_points[anchor_segment_index]
    anchor_p1 = local_points[anchor_segment_index + 1]
    anchor_dx = float(anchor_p1[0] - anchor_p0[0])
    anchor_dy = float(anchor_p1[1] - anchor_p0[1])
    anchor_segment_length = float(segment_lengths[anchor_segment_index])

    # y(x) is not well-defined when the local route runs almost sideways.
    if anchor_dx < max(1e-6, 0.20 * anchor_segment_length):
        return None
    anchor_extrapolation_m = max(
        min(float(anchor_p0[0]), float(anchor_p1[0])),
        -max(float(anchor_p0[0]), float(anchor_p1[0])),
        0.0,
    )
    if anchor_extrapolation_m > TRAJECTORY_FIT_MAX_ANCHOR_EXTRAPOLATION_M:
        return None

    anchor_lateral_m = float(
        anchor_p0[1] - anchor_p0[0] * anchor_dy / anchor_dx
    )
    anchor_s = float(
        cumulative_s[anchor_segment_index] + anchor_t * anchor_segment_length
    )
    sample_start_s = max(0.0, anchor_s - TRAJECTORY_FIT_BACKWARD_ARC_M)
    sample_end_s = min(float(cumulative_s[-1]), anchor_s + lookahead_m)
    if sample_end_s <= sample_start_s:
        return None

    sample_s = np.arange(
        sample_start_s,
        sample_end_s + 0.5 * TRAJECTORY_FIT_SAMPLE_SPACING_M,
        TRAJECTORY_FIT_SAMPLE_SPACING_M,
        dtype=np.float64,
    )
    sample_s = np.clip(sample_s, sample_start_s, sample_end_s)
    sample_s = np.unique(np.concatenate((sample_s, [anchor_s, sample_end_s])))
    sample_x = np.interp(sample_s, cumulative_s, local_points[:, 0])
    sample_y = np.interp(sample_s, cumulative_s, local_points[:, 1])

    # Retain a small amount of route behind the vehicle to prevent x=0 from
    # becoming an extrapolation.  The x=0 anchor carries extra weight and is
    # the lateral offset of the path, not a fabricated zero-error point.
    valid = (
        (sample_x >= -TRAJECTORY_FIT_BACKWARD_ARC_M)
        & (sample_x <= lookahead_m)
        & np.isfinite(sample_x)
        & np.isfinite(sample_y)
    )
    sample_x = sample_x[valid]
    sample_y = sample_y[valid]
    if sample_x.size < 2:
        return None

    support_mask = np.zeros(local_points.shape[0], dtype=bool)
    overlapping_segments = np.nonzero(
        (cumulative_s[:-1] <= sample_end_s + 1e-6)
        & (cumulative_s[1:] >= sample_start_s - 1e-6)
        & (segment_lengths > 1e-6)
    )[0]
    # A partial piece of a segment is still supported by both of its original
    # endpoint measurements.  Count vertices this way instead of counting only
    # the vertices that happen to fall inside the resampling interval.
    support_mask[overlapping_segments] = True
    support_mask[overlapping_segments + 1] = True
    support_point_count = int(np.count_nonzero(support_mask))
    if support_point_count < max(2, int(min_fit_points)):
        return None

    forward_values = sample_x[sample_x >= 0.0]
    if forward_values.size == 0:
        return None
    fit_valid_len_m = float(np.max(forward_values))
    if fit_valid_len_m < TRAJECTORY_FIT_MIN_FORWARD_SPAN_M:
        return None

    fit_x = np.concatenate(([0.0], sample_x))
    fit_y = np.concatenate(([anchor_lateral_m], sample_y))
    weights = 1.0 / (1.0 + np.maximum(fit_x, 0.0) / max(lookahead_m, 1e-6))
    weights[0] = 3.0
    degree = min(
        TRAJECTORY_FIT_MAX_DEGREE,
        support_point_count - 1,
        fit_x.size - 1,
    )
    if degree < 1:
        return None

    coefficients = np.zeros(4, dtype=np.float64)
    coefficients[0] = anchor_lateral_m
    x_scale = float(np.max(np.abs(fit_x)))
    if not math.isfinite(x_scale) or x_scale <= 1e-6:
        return None
    scaled_x = fit_x / x_scale
    design = np.column_stack(
        [scaled_x ** power for power in range(1, degree + 1)]
    )
    try:
        scaled_coefficients, _, rank, _ = np.linalg.lstsq(
            design * weights[:, None],
            (fit_y - anchor_lateral_m) * weights,
            rcond=None,
        )
    except (ValueError, np.linalg.LinAlgError, FloatingPointError):
        return None
    if int(rank) < degree:
        return None
    for power in range(1, degree + 1):
        coefficients[power] = (
            scaled_coefficients[power - 1] / (x_scale ** power)
        )
    if not np.all(np.isfinite(coefficients)):
        return None
    fitted_y = sum(
        coefficients[power] * fit_x ** power
        for power in range(degree + 1)
    )
    residual = fitted_y - fit_y
    fit_rms_m = float(math.sqrt(float(np.mean(residual * residual))))
    if not math.isfinite(fit_rms_m) or fit_rms_m > TRAJECTORY_FIT_MAX_RMS_M:
        return None

    return {
        "c0": float(coefficients[0]),
        "c1": float(coefficients[1]),
        "c2": float(coefficients[2]),
        "c3": float(coefficients[3]),
        "fit_valid_len_m": fit_valid_len_m,
        "fit_min_x_m": float(np.min(fit_x)),
        "point_count": support_point_count,
        "sample_count": int(fit_x.size),
        "fit_degree": int(degree),
        "fit_rms_m": fit_rms_m,
        "anchor_lateral_m": anchor_lateral_m,
    }


def select_lookahead_index(x, y, start_index, lookahead_m):
    """
    start_index부터 앞쪽으로 웨이포인트를 훑어서, 현재 위치에서
    lookahead_m 이상 떨어진 첫 번째 웨이포인트의 인덱스를 반환.
    경로 끝까지 그 거리가 안 나오면 마지막 웨이포인트를 반환
    (마지막 구간 정지는 이 ROS producer가 중립 trajectory로 처리함).
    """
    last_index = reduced_waypoints.shape[1] - 1
    idx = start_index
    while idx < last_index:
        d = distance_in_meters(
            x, y, reduced_waypoints[0][idx], reduced_waypoints[1][idx]
        )
        if d >= lookahead_m:
            return idx
        idx += 1
    return last_index


def find_nearest_waypoint_index(x, y, waypoints=None):
    """전체 웨이포인트 중 (x, y)에서 가장 가까운 인덱스를 반환.
    GPS를 경로 중간에서 켰을 때 첫 웨이포인트(0번)부터 다시 잡지 않고
    가까운 지점부터 이어서 가도록 초기 인덱스를 맞추는 데 씀."""
    route = reduced_waypoints if waypoints is None else waypoints
    if route is None or route.ndim != 2 or route.shape[0] != 2:
        raise ValueError("waypoints must be a non-empty 2xN array")
    if route.shape[1] < 1:
        raise ValueError("waypoints must not be empty")
    dists = np.hypot(
        route[0] - x,
        route[1] - y,
    )
    return int(np.argmin(dists))


def compute_lookahead_distance(speed_mps):
    """속도 비례 lookahead: 저속=짧게(민첩), 고속=길게(부드럽게)."""
    ld = LOOKAHEAD_MIN_M + LOOKAHEAD_GAIN_S * max(0.0, speed_mps)
    return max(LOOKAHEAD_MIN_M, min(LOOKAHEAD_MAX_M, ld))


def pure_pursuit_steering_deg(alpha_deg, lookahead_actual_m, wheelbase_m):
    """
    steering = atan2(2*L*sin(alpha), Ld)
    alpha: 차량 heading과 carrot point 사이의 부호 있는 각도
    Ld   : carrot point까지의 실제 거리 (요청한 lookahead가 아니라 실측값)
    """
    if lookahead_actual_m < 1e-3:
        return 0.0
    alpha_rad = math.radians(alpha_deg)
    steer_rad = math.atan2(
        2.0 * wheelbase_m * math.sin(alpha_rad), lookahead_actual_m
    )
    return math.degrees(steer_rad)


def update_speed_estimate(now_sec, x, y):
    """GPS 위치 델타 + ROS 시간으로 속도를 추정하고 지수평활로 스무딩."""
    global last_fix_time_sec, estimated_speed_mps

    if last_fix_time_sec is not None and len(current_x) >= 2:
        dt_fix = now_sec - last_fix_time_sec
        if dt_fix > 1e-3:
            raw_speed = distance_in_meters(
                current_x[-2], current_y[-2], x, y
            ) / dt_fix
            estimated_speed_mps = (
                (1.0 - SPEED_FILTER_ALPHA) * estimated_speed_mps
                + SPEED_FILTER_ALPHA * raw_speed
            )
    last_fix_time_sec = now_sec
    return estimated_speed_mps


# === 시간상수 기반 LPF (첫 번째 코드 방식) + 부호 반전 유지 ===
def lpf_and_invert(current_angle_deg):
    """
    1차 저역필터:
      y[k] = (1-ALPHA)*y[k-1] + ALPHA*x[k],  where ALPHA = DT/(TAU+DT)
    이후 '부호 반전 유지'를 적용해 반환.
    """
    global filtered_steering_angle, ALPHA
    filtered_steering_angle = (1.0 - ALPHA) * filtered_steering_angle + ALPHA * current_angle_deg
    return -filtered_steering_angle  # 부호 반전 유지


# ====== 콜백 ======
reduced_waypoints = None  # main에서 로드


def _publish_rtk_ready_state():
    if rtk_ready_pub is None:
        return
    message = Bool()
    message.data = bool(rtk_ready)
    rtk_ready_pub.publish(message)


def _publish_heading_state(valid, source):
    """Publish and log attitude-source transitions for pre-drive checks."""
    global last_heading_source
    source = str(source)
    if heading_valid_pub is not None:
        valid_message = Bool()
        valid_message.data = bool(valid)
        heading_valid_pub.publish(valid_message)
    if heading_source_pub is not None:
        source_message = String()
        source_message.data = source
        heading_source_pub.publish(source_message)
    if source != last_heading_source and ros_node is not None:
        ros_node.get_logger().info(
            f"Vehicle heading source: {source} (valid={bool(valid)})"
        )
        last_heading_source = source


def _publish_neutral_trajectory():
    if trajectory_pub is None or ros_node is None:
        return
    trajectory_pub.publish(
        build_neutral_trajectory_message(
            ros_node.get_clock().now().to_msg(),
        )
    )


def _reset_gps_motion_history():
    """Reset only state derived from consecutive GPS positions."""
    global filtered_steering_angle, last_fix_time_sec, estimated_speed_mps
    current_x.clear()
    current_y.clear()
    filtered_steering_angle = 0.0
    last_fix_time_sec = None
    estimated_speed_mps = 0.3


def _reset_heading_dropout_state():
    global last_valid_heading_vector, heading_invalid_since
    last_valid_heading_vector = None
    heading_invalid_since = None


def _deactivate_rtk_gate(reason=None):
    """Fail closed immediately without changing route progress or completion."""
    global rtk_ready, rtk_ready_candidate_since
    was_ready = rtk_ready
    rtk_ready = False
    rtk_ready_candidate_since = None
    _reset_gps_motion_history()
    _reset_heading_dropout_state()
    _publish_rtk_ready_state()
    _publish_heading_state(False, 'rtk-not-ready')
    _publish_neutral_trajectory()
    if was_ready and reason and ros_node is not None:
        ros_node.get_logger().warning(
            f"RTK Float/Fixed gate disabled: {reason}"
        )


def _navpvt_quality_is_fresh(now_sec):
    return (
        latest_navpvt_quality_ok
        and last_navpvt_monotonic is not None
        and now_sec - last_navpvt_monotonic <= RTK_NAVPVT_TIMEOUT_SEC
    )


def navpvt_callback(msg: NavPVT):
    """Track carrier-phase quality; any bad update disables drive at once."""
    global latest_navpvt_quality_ok, last_navpvt_monotonic
    global latest_navpvt_ground_speed_mps, latest_navpvt_heading_deg
    global latest_navpvt_heading_accuracy_deg
    global latest_navpvt_motion_heading_required
    now_sec = time.monotonic()
    last_navpvt_monotonic = now_sec
    latest_navpvt_ground_speed_mps = float(msg.g_speed) * 1e-3
    latest_navpvt_heading_deg = float(msg.heading) * 1e-5
    latest_navpvt_heading_accuracy_deg = float(msg.head_acc) * 1e-5
    latest_navpvt_motion_heading_required = update_motion_heading_required(
        latest_navpvt_motion_heading_required,
        latest_navpvt_ground_speed_mps,
    )
    latest_navpvt_quality_ok = navpvt_is_rtk_float_or_fixed(
        msg,
        RTK_NAVPVT_MAX_H_ACC_MM,
    )
    if not latest_navpvt_quality_ok:
        _deactivate_rtk_gate("NavPVT quality is not differential RTK Float/Fixed")


def gps_callback(msg: NavSatFix):
    global current_waypoint_index, reduced_waypoints, progress_index
    global projection_lost_since
    global reduced_waypoint_metadata, last_active_course_metadata
    global final_waypoint_reached, initial_snap_done
    global rtk_ready, rtk_ready_candidate_since
    global last_valid_heading_vector, heading_invalid_since

    now_monotonic = time.monotonic()
    coordinates_valid = (
        math.isfinite(msg.latitude)
        and math.isfinite(msg.longitude)
        and -90.0 <= msg.latitude <= 90.0
        and -180.0 <= msg.longitude <= 180.0
    )
    covariance_valid = navsat_fix_has_bounded_horizontal_covariance(
        msg,
        RTK_DRIVE_MAX_HORIZONTAL_VARIANCE_M2,
    )
    navpvt_fresh = _navpvt_quality_is_fresh(now_monotonic)
    raw_rtk_quality_ok = coordinates_valid and covariance_valid and navpvt_fresh

    previous_rtk_ready = rtk_ready
    rtk_ready, rtk_ready_candidate_since = update_continuous_quality_gate(
        raw_rtk_quality_ok,
        now_monotonic,
        rtk_ready_candidate_since,
        RTK_READY_HOLD_SEC,
    )
    _publish_rtk_ready_state()

    if not rtk_ready:
        if not raw_rtk_quality_ok:
            _reset_gps_motion_history()
            _reset_heading_dropout_state()
        _publish_neutral_trajectory()
        return

    if not previous_rtk_ready:
        # Never connect a pre-gate position to the newly recovered fix.  Route
        # progress and initial_snap_done are intentionally left untouched.
        _reset_gps_motion_history()
        loginfo("RTK Float/Fixed gate ready after %.2fs hold", RTK_READY_HOLD_SEC)

    # 현재 위치(m) 누적
    x, y = lat_lon_to_meters(msg.latitude, msg.longitude)
    current_x.append(x)
    current_y.append(y)

    # 첫 fix에서 한 번만: 순번 0이 아니라 지금 위치에서 가장 가까운
    # 웨이포인트부터 이어서 가도록 인덱스를 스냅한다 (경로 중간에서
    # GPS/추종 노드를 켠 경우 대응).
    if not initial_snap_done:
        nearest_idx = find_nearest_waypoint_index(x, y)
        current_waypoint_index = nearest_idx
        progress_index = max(0, nearest_idx - 1)
        initial_snap_done = True
        waypoint_index_msg = Int32()
        waypoint_index_msg.data = current_waypoint_index
        waypoint_index_pub.publish(waypoint_index_msg)
        loginfo(
            "Initial fix: snapped to nearest waypoint index=%d (of %d)",
            current_waypoint_index,
            reduced_waypoints.shape[1],
        )

    last_index = reduced_waypoints.shape[1] - 1
    # Progress is a position-only calculation, before any heading gate.
    projection = project_progress(x, y, reduced_waypoints, progress_index,
                                  corridor_m=PROGRESS_CORRIDOR_M)
    # 2026-12-01: 경로 밖(3 m 초과)으로 나간 채 이동하면 진행 위치가 멈춰 앞 12 m 검색창 밖으로
    # 벗어나고, 경로로 돌아와도 영영 못 찾음 → 2 s 이상 못 찾으면 경로 전체에서 다시 찾음
    # (루프 교차처럼 비슷하게 가까운 다른 구간이 있으면 다시 찾지 않음).
    if projection is None:
        now_lost = time.monotonic()
        if projection_lost_since is None:
            projection_lost_since = now_lost
        elif now_lost - projection_lost_since >= REACQUIRE_AFTER_S:
            vertex = reacquire_progress(x, y, reduced_waypoints,
                                        corridor_m=PROGRESS_CORRIDOR_M)
            if vertex is not None:
                projection = project_progress(x, y, reduced_waypoints, vertex,
                                              corridor_m=PROGRESS_CORRIDOR_M)
                if projection is not None:
                    loginfo("Route projection re-acquired: progress %d -> %d",
                            progress_index, projection[0])
    if projection is not None:
        projection_lost_since = None
    if projection is None:
        _publish_heading_state(False, 'route-projection-unavailable')
        steering_msg = Float32()
        steering_msg.data = 0.0
        steering_pub.publish(steering_msg)
        _publish_neutral_trajectory()
        return
    progress_index, current_waypoint_index, cross_track_m = projection
    waypoint_index_msg = Int32()
    waypoint_index_msg.data = current_waypoint_index
    waypoint_index_pub.publish(waypoint_index_msg)
    if progress_index_pub is not None:
        progress_msg = Int32()
        progress_msg.data = progress_index
        progress_index_pub.publish(progress_msg)

    final_x = reduced_waypoints[0][last_index]
    final_y = reduced_waypoints[1][last_index]
    final_distance = distance_in_meters(x, y, final_x, final_y)

    distance_msg = Float32()
    distance_msg.data = float(final_distance)
    final_distance_pub.publish(distance_msg)

    if current_waypoint_index == last_index and final_distance <= FINAL_STOP_RADIUS_M:
        if not final_waypoint_reached:
            loginfo(
                "Final waypoint reached: index=%d, distance=%.2fm -> STOP latched",
                last_index,
                final_distance,
            )
        final_waypoint_reached = True

    reached_msg = Bool()
    reached_msg.data = bool(final_waypoint_reached)
    final_reached_pub.publish(reached_msg)

    if final_waypoint_reached:
        steering_msg = Float32()
        steering_msg.data = 0.0
        steering_pub.publish(steering_msg)
        if trajectory_pub is not None:
            trajectory_pub.publish(
                build_neutral_trajectory_message(
                    ros_node.get_clock().now().to_msg(),
                )
            )
        return

    # 조향각 계산 & 퍼블리시 (직전 위치가 있어야 진행)
    if len(current_x) >= 2:
        curr = np.array([current_x[-1], current_y[-1]])
        head_vec, heading_source = select_vehicle_heading_vector(
            reduced_waypoints,
            current_waypoint_index,
            latest_navpvt_ground_speed_mps,
            latest_navpvt_heading_deg,
            latest_navpvt_heading_accuracy_deg,
            latest_navpvt_motion_heading_required,
            force_route_tangent=FORCE_ROUTE_TANGENT_HEADING,
        )
        (
            head_vec,
            heading_source,
            last_valid_heading_vector,
            heading_invalid_since,
        ) = apply_heading_dropout_hold(
            head_vec,
            heading_source,
            last_valid_heading_vector,
            heading_invalid_since,
            now_monotonic,
            HEADING_INVALID_HOLD_SEC,
        )
        heading_valid = head_vec is not None
        _publish_heading_state(heading_valid, heading_source)
        if not heading_valid:
            steering_msg = Float32()
            steering_msg.data = 0.0
            steering_pub.publish(steering_msg)
            _publish_neutral_trajectory()
            return

        now_sec = ros_node.get_clock().now().nanoseconds * 1e-9
        speed_mps = update_speed_estimate(now_sec, x, y)
        lookahead_m = compute_lookahead_distance(speed_mps)

        # carrot point: current_waypoint_index부터 앞으로 훑어서
        # lookahead_m 이상 떨어진 첫 웨이포인트 (진행판정용 tx,ty와는 별개)
        carrot_index = select_lookahead_index(x, y, current_waypoint_index, lookahead_m)
        cx = reduced_waypoints[0][carrot_index]
        cy = reduced_waypoints[1][carrot_index]
        tgt_vec = np.array([cx, cy]) - curr
        lookahead_actual_m = distance_in_meters(x, y, cx, cy)

        alpha_deg = signed_angle_deg(head_vec, tgt_vec)
        raw_steer_deg = pure_pursuit_steering_deg(
            alpha_deg, lookahead_actual_m, WHEELBASE_M
        )
        raw_steer_deg = max(min(raw_steer_deg, ANGLE_LIMIT_DEG), -ANGLE_LIMIT_DEG)

        # 잔노이즈만 정리하는 얇은 LPF + 부호 반전
        smooth_inv = lpf_and_invert(raw_steer_deg)

        ros_node.get_logger().debug(
            (
            "PP alpha=%.2f° Ld=%.2fm(req %.2fm) v_est=%.2fm/s Raw=%.2f° "
            "Filtered(Inverted)=%.2f° (carrot_idx=%d, heading=%s)"
            ) % (
                alpha_deg, lookahead_actual_m, lookahead_m, speed_mps,
                raw_steer_deg, smooth_inv, carrot_index, heading_source,
            )
        )
        steering_msg = Float32()
        steering_msg.data = float(smooth_inv)
        steering_pub.publish(steering_msg)

        # 2026-11-30 분석 기록 (/gps_tracker/pp_debug, 각도·횡위치 모두 왼쪽 + 로 통일):
        # [0 ROS 시각 s, 1 차체 헤딩 ENU deg(동 0·반시계 +), 2 heading point error alpha deg(주시점 방향 - 헤딩, 왼쪽 +),
        #  3 주시거리 실제 m, 4 주시거리 요청 m, 5 추정 속도 m/s, 6 주시점 차량좌표 X 전방 m, 7 주시점 Y 왼쪽 + m,
        #  8 PP 조향 raw deg(왼쪽 +, LPF 전), 9 발행 조향 deg(/filtered_steering_angle1, 오른쪽 +), 10 목표 WP, 11 주시점 WP]
        if pp_debug_pub is not None:
            _hr = math.atan2(head_vec[1], head_vec[0])
            _fx, _rx = vehicle_frame_xy(cx - x, cy - y, _hr)
            dbg = Float64MultiArray()
            dbg.data = [float(v) for v in (
                now_sec, math.degrees(_hr), alpha_deg, lookahead_actual_m, lookahead_m,
                speed_mps, _fx, -_rx, raw_steer_deg, smooth_inv,
                current_waypoint_index, carrot_index)]
            pp_debug_pub.publish(dbg)

        # TRAJ_FD: 같은 head_vec을 헤딩으로 써서 앞으로 남은 웨이포인트를
        # 차량 로컬 좌표(SAE: +x 전방, +y 우측)로 옮기고 3차 다항식으로
        # 피팅. TC275는 이 계수만 받아서 자기 속도로 Stanley/Curvature FF
        # 계산 (TRAJ_FD_PROTOCOL.md 참고) - 위 Pure Pursuit 스칼라 조향각과는
        # 별개 경로 (TC275 Adas_Manager의 Way_Point authority, 0x321).
        if trajectory_pub is not None:
            course_metadata = metadata_for_reduced_index(
                reduced_waypoint_metadata,
                progress_index,
            )
            course_identity = (
                course_metadata.segment,
                course_metadata.section_id,
                course_metadata.intersection_id,
                course_metadata.schedule_valid,
            )
            previous_identity = None
            if last_active_course_metadata is not None:
                previous_identity = (
                    last_active_course_metadata.segment,
                    last_active_course_metadata.section_id,
                    last_active_course_metadata.intersection_id,
                    last_active_course_metadata.schedule_valid,
                )
            if course_identity != previous_identity:
                log_method = (
                    ros_node.get_logger().info
                    if course_metadata.schedule_valid
                    else ros_node.get_logger().warning
                )
                log_method(
                    'Course metadata: reduced_wp=%d original_wp=%d '
                    'segment=%d section_id=%s intersection_id=%d valid=%s'
                    % (
                        current_waypoint_index,
                        course_metadata.original_wp_index,
                        course_metadata.segment,
                        course_metadata.section_id or '-',
                        course_metadata.intersection_id,
                        course_metadata.schedule_valid,
                    )
                )
                last_active_course_metadata = course_metadata

            heading_rad = math.atan2(head_vec[1], head_vec[0])
            fit = compute_trajectory_poly(
                curr[0], curr[1], heading_rad, reduced_waypoints,
                current_waypoint_index, LOOKAHEAD_M, MIN_FIT_POINTS,
            )
            if fit is not None and any(abs(fit[key]) > limit for key, limit in
                                       (('c0', 3.0), ('c1', 2.0), ('c2', 5.0), ('c3', 5.0))):
                fit = None
            if fit is None:
                ros_node.get_logger().debug('GPS trajectory unavailable: heading/geometry/FD limits; progress retained')
            traj_msg = TrajectoryCommand()
            traj_msg.header.stamp = ros_node.get_clock().now().to_msg()
            traj_msg.header.frame_id = "front_axle"
            if fit is not None:
                # 2026-11-30/12-01 카메라PC: 0x321 부호를 카메라 0x320 과 같게 (왼쪽 +).
                # 피팅은 SAE(오른쪽 +) 그대로 하고 보낼 때만 C0~C3 부호를 뒤집음.
                # (실차에서 GPS 추종이 반대로 꺾였다는 사용자 확인, WP363 패키지에도 다시 적용)
                # 2026-12-01 밤 사용자 요청 "gps 부호 반전해봐": 다시 뒤집어 피팅 부호(SAE 오른쪽 +) 그대로 보냄.
                # 되돌리려면 GPS_SIGN 을 -1.0 으로.
                traj_msg.c0_m = GPS_SIGN * fit["c0"]
                traj_msg.c1 = GPS_SIGN * fit["c1"]
                traj_msg.c2_inv_m = GPS_SIGN * fit["c2"]
                traj_msg.c3_inv_m2 = GPS_SIGN * fit["c3"]
                # The active TC275 TRAJ_FD contract accepts at most 12.0 m.
                # Truncating only the declared preview length is safe because
                # the same fitted polynomial remains valid over its prefix.
                traj_msg.valid_length_m = min(
                    fit["fit_valid_len_m"], 12.0
                )
                # compute_trajectory_poly() returns only validated fits backed
                # by MIN_FIT_POINTS original vertices.  Never send a two-point
                # Ready fit with enable=True: the current AURIX receiver treats
                # every enabled packet as ActiveGood.
                traj_msg.enable = fit["point_count"] >= MIN_FIT_POINTS
                traj_msg.request_status = (
                    TrajectoryCommand.REQUEST_ACTIVE_GOOD
                    if traj_msg.enable
                    else TrajectoryCommand.REQUEST_READY
                )
            else:
                traj_msg.c0_m = 0.0
                traj_msg.c1 = 0.0
                traj_msg.c2_inv_m = 0.0
                traj_msg.c3_inv_m2 = 0.0
                traj_msg.valid_length_m = 0.0
                traj_msg.enable = False
                traj_msg.request_status = TrajectoryCommand.REQUEST_INACTIVE
            traj_msg.min_speed_kph = 0.0
            traj_msg.max_speed_kph = (
                CRUISE_SPEED_MPS * 3.6 if traj_msg.enable else 0.0
            )
            traj_msg.confidence_pct = 100 if traj_msg.enable else 0
            traj_msg.context = 0
            traj_msg.function_id = TrajectoryCommand.FUNCTION_WAYPOINT
            # The last passed route vertex owns the course segment.
            # Its metadata still refers to the original CSV data-row index,
            # not the distance-reduced index.  Invalid/ambiguous schedules are
            # normalized to segment 0 before reaching this assignment.
            traj_msg.course_segment = course_metadata.segment
            trajectory_pub.publish(traj_msg)


# ====== 시각화 ======
def update_plot(_):
    ax = plt.gca()
    ax.clear()

    # 웨이포인트 + 반경
    ax.scatter(reduced_waypoints[0], reduced_waypoints[1], s=10, marker='o', label='Waypoints')
    for i, (wx, wy) in enumerate(zip(reduced_waypoints[0], reduced_waypoints[1]), 1):
        ax.add_patch(plt.Circle((wx, wy), TARGET_RADIUS, fill=False, linestyle='--'))
        ax.text(wx, wy, str(i), fontsize=8, ha='center', va='center')

    # 현재 위치 & 벡터
    if current_x and current_y:
        cx, cy = current_x[-1], current_y[-1]
        ax.scatter(cx, cy, s=50, marker='x', label='Current')

        tx = reduced_waypoints[0][current_waypoint_index]
        ty = reduced_waypoints[1][current_waypoint_index]
        ax.arrow(cx, cy, tx - cx, ty - cy, head_width=0.5, head_length=0.5)

        # 이동 경로(최근 200점만)
        k = max(0, len(current_x) - 200)
        for i in range(k + 1, len(current_x)):
            ax.arrow(current_x[i-1], current_y[i-1],
                     current_x[i]-current_x[i-1], current_y[i]-current_y[i-1],
                     head_width=0.2, head_length=0.2, length_includes_head=True)

    ax.set_aspect('equal', 'box')
    ax.set_xlabel('X [m]')
    ax.set_ylabel('Y [m]')
    ax.grid(True)
    ax.legend(loc='best')
    ax.set_title('Filtered steering (inverted) · dt=50 ms, tau=0.25 s; limit ±30°')


# ====== ROS2 노드 ======
class GpsWaypointTracker(Node):
    def _rtk_watchdog_callback(self):
        now_sec = time.monotonic()
        if not _navpvt_quality_is_fresh(now_sec):
            _deactivate_rtk_gate("NavPVT input is missing or stale")

    def __init__(self):
        super().__init__('gps_waypoint_tracker')

        global ros_node, steering_pub, waypoint_index_pub, progress_index_pub
        global PROGRESS_CORRIDOR_M
        global final_distance_pub, final_reached_pub, rtk_ready_pub
        global heading_valid_pub, heading_source_pub, trajectory_pub, pp_debug_pub
        global reduced_waypoints, reduced_waypoint_metadata
        global active_course_segment_ranges, last_active_course_metadata
        global DT, TAU, ALPHA, FINAL_STOP_RADIUS_M
        global WHEELBASE_M, LOOKAHEAD_MIN_M, LOOKAHEAD_GAIN_S
        global LOOKAHEAD_MAX_M, SPEED_FILTER_ALPHA
        global LOOKAHEAD_M, MIN_FIT_POINTS, CRUISE_SPEED_MPS
        global RTK_DRIVE_MAX_HORIZONTAL_VARIANCE_M2
        global RTK_NAVPVT_MAX_H_ACC_MM, RTK_NAVPVT_TIMEOUT_SEC
        global RTK_READY_HOLD_SEC
        global HEADING_INVALID_HOLD_SEC
        global FORCE_ROUTE_TANGENT_HEADING
        global rtk_ready, rtk_ready_candidate_since
        global latest_navpvt_quality_ok, last_navpvt_monotonic
        global latest_navpvt_ground_speed_mps, latest_navpvt_heading_deg
        global latest_navpvt_heading_accuracy_deg
        global latest_navpvt_motion_heading_required, last_heading_source
        global last_valid_heading_vector, heading_invalid_since

        ros_node = self

        # 파라미터
        default_csv_path = os.path.join(
            get_package_share_directory('gps_waypoint_tracker_ros2'),
            'config',
            'waypoints',
            'fused_waypoints_3m.csv',
        )
        self.declare_parameter(
            'csv_path',
            default_csv_path,
        )
        self.declare_parameter('fix_topic', '/gps1/fix')
        self.declare_parameter('enable_plot', True)
        self.declare_parameter('dt', 0.05)
        self.declare_parameter('tau', 0.12)
        self.declare_parameter('final_stop_radius_m', 0.8)
        self.declare_parameter('progress_corridor_m', 3.0)
        PROGRESS_CORRIDOR_M = float(self.get_parameter('progress_corridor_m').value)
        if not 0.0 < PROGRESS_CORRIDOR_M <= 3.0:
            raise ValueError('progress_corridor_m must be in (0, 3]')

        # RTK Float/Fixed drive gate parameters
        self.declare_parameter('navpvt_topic', '/navpvt')
        self.declare_parameter('rtk_max_horizontal_variance_m2', 0.09)
        self.declare_parameter('rtk_navpvt_max_h_acc_mm', 300.0)
        self.declare_parameter('rtk_navpvt_timeout_sec', 0.5)
        self.declare_parameter('rtk_ready_hold_sec', 2.0)
        self.declare_parameter('heading_invalid_hold_sec', 0.6)
        self.declare_parameter('force_route_tangent_heading', False)

        # Pure Pursuit 파라미터
        self.declare_parameter('wheelbase_m', 0.44)
        self.declare_parameter('lookahead_min_m', 1.5)
        self.declare_parameter('lookahead_gain_s', 0.6)
        self.declare_parameter('lookahead_max_m', 4.0)
        self.declare_parameter('speed_filter_alpha', 0.3)

        # Transport-neutral trajectory producer parameters.  A separate
        # safety adapter and fma_aurix_bridge own wire transport.
        self.declare_parameter('trajectory_topic', '/fma/source/waypoint')
        self.declare_parameter('trajectory_enabled', True)
        self.declare_parameter('lookahead_m', 12.0)
        self.declare_parameter('min_fit_points', 3)
        self.declare_parameter('cruise_speed_mps', 0.5555555556)
        self.declare_parameter('course_segment_ranges_json', '')

        csv_path = self.get_parameter('csv_path').value
        fix_topic = self.get_parameter('fix_topic').value
        navpvt_topic = self.get_parameter('navpvt_topic').value
        self.enable_plot = self.get_parameter('enable_plot').value
        DT = float(self.get_parameter('dt').value)
        TAU = float(self.get_parameter('tau').value)
        ALPHA = DT / (TAU + DT)
        FINAL_STOP_RADIUS_M = max(
            0.1,
            float(self.get_parameter('final_stop_radius_m').value),
        )

        WHEELBASE_M = float(self.get_parameter('wheelbase_m').value)
        LOOKAHEAD_MIN_M = float(self.get_parameter('lookahead_min_m').value)
        LOOKAHEAD_GAIN_S = float(self.get_parameter('lookahead_gain_s').value)
        LOOKAHEAD_MAX_M = float(self.get_parameter('lookahead_max_m').value)
        SPEED_FILTER_ALPHA = float(
            self.get_parameter('speed_filter_alpha').value
        )

        RTK_DRIVE_MAX_HORIZONTAL_VARIANCE_M2 = max(
            0.0,
            float(
                self.get_parameter(
                    'rtk_max_horizontal_variance_m2'
                ).value
            ),
        )
        RTK_NAVPVT_MAX_H_ACC_MM = max(
            0.0,
            float(self.get_parameter('rtk_navpvt_max_h_acc_mm').value),
        )
        RTK_NAVPVT_TIMEOUT_SEC = max(
            0.05,
            float(self.get_parameter('rtk_navpvt_timeout_sec').value),
        )
        RTK_READY_HOLD_SEC = max(
            0.0,
            float(self.get_parameter('rtk_ready_hold_sec').value),
        )
        HEADING_INVALID_HOLD_SEC = max(
            0.0,
            float(self.get_parameter('heading_invalid_hold_sec').value),
        )
        FORCE_ROUTE_TANGENT_HEADING = bool(
            self.get_parameter('force_route_tangent_heading').value
        )

        LOOKAHEAD_M = float(self.get_parameter('lookahead_m').value)
        MIN_FIT_POINTS = int(self.get_parameter('min_fit_points').value)
        CRUISE_SPEED_MPS = float(self.get_parameter('cruise_speed_mps').value)
        trajectory_topic = self.get_parameter('trajectory_topic').value
        trajectory_enabled = bool(self.get_parameter('trajectory_enabled').value)
        course_ranges_json = self.get_parameter(
            'course_segment_ranges_json'
        ).value

        loginfo(
            "LPF params: dt=%.3fs, tau=%.3fs, alpha=%.3f",
            DT,
            TAU,
            ALPHA,
        )
        loginfo(
            "Pure Pursuit params: wheelbase=%.2fm lookahead=[%.2f, %.2f]m "
            "gain=%.2fs speed_filter_alpha=%.2f",
            WHEELBASE_M, LOOKAHEAD_MIN_M, LOOKAHEAD_MAX_M,
            LOOKAHEAD_GAIN_S, SPEED_FILTER_ALPHA,
        )

        # 퍼블리셔
        steering_pub = self.create_publisher(
            Float32,
            '/filtered_steering_angle1',
            10,
        )
        # 2026-11-30 분석 기록용 (run_live analysis_logger 가 구독)
        pp_debug_pub = self.create_publisher(Float64MultiArray, '/gps_tracker/pp_debug', 10)
        waypoint_index_qos = QoSProfile(depth=10)
        waypoint_index_qos.durability = DurabilityPolicy.TRANSIENT_LOCAL
        waypoint_index_pub = self.create_publisher(
            Int32,
            '/current_waypoint_index1',
            waypoint_index_qos,
        )
        progress_index_pub = self.create_publisher(
            Int32, '/current_progress_waypoint_index1', waypoint_index_qos)
        final_distance_pub = self.create_publisher(
            Float32,
            '/final_waypoint_distance_m',
            10,
        )
        final_reached_pub = self.create_publisher(
            Bool,
            '/final_waypoint_reached',
            waypoint_index_qos,
        )
        rtk_ready_pub = self.create_publisher(
            Bool,
            '/rtk_fixed1',
            waypoint_index_qos,
        )
        heading_valid_pub = self.create_publisher(
            Bool,
            '/vehicle_heading_valid1',
            waypoint_index_qos,
        )
        heading_source_pub = self.create_publisher(
            String,
            '/vehicle_heading_source1',
            waypoint_index_qos,
        )
        trajectory_pub = None
        if trajectory_enabled:
            trajectory_pub = self.create_publisher(
                TrajectoryCommand,
                trajectory_topic,
                10,
            )
            loginfo(
                "TRAJ_FD publishing on %s (lookahead=%.1fm, min_fit_points=%d, cruise=%.2fm/s)",
                trajectory_topic, LOOKAHEAD_M, MIN_FIT_POINTS, CRUISE_SPEED_MPS,
            )

        # 서브스크라이브
        self.gps_subscription = self.create_subscription(
            NavSatFix,
            fix_topic,
            gps_callback,
            10,
        )
        self.navpvt_subscription = self.create_subscription(
            NavPVT,
            navpvt_topic,
            navpvt_callback,
            10,
        )
        loginfo("Subscribed NavSatFix: %s", fix_topic)
        loginfo("Subscribed NavPVT: %s", navpvt_topic)

        # 웨이포인트 구성.  The Python global table is the primary operator
        # interface; a non-empty JSON ROS parameter overrides it for a single
        # launch without modifying source.
        active_course_segment_ranges, schedule_warnings = (
            course_segment_ranges_from_json(course_ranges_json)
        )
        for warning in schedule_warnings:
            self.get_logger().warning(f'Course segment schedule: {warning}')
        reduced_waypoints, reduced_waypoint_metadata = build_reduced_waypoints(
            csv_path,
            active_course_segment_ranges,
            return_metadata=True,
        )
        loginfo(
            "Waypoints loaded: %d (reduced spacing >= %.1fm, schedule ranges=%d)",
            reduced_waypoints.shape[1],
            MIN_DISTANCE,
            len(active_course_segment_ranges),
        )
        last_active_course_metadata = None
        initial_index_msg = Int32()
        initial_index_msg.data = 0
        waypoint_index_pub.publish(initial_index_msg)
        initial_reached_msg = Bool()
        initial_reached_msg.data = False
        final_reached_pub.publish(initial_reached_msg)
        rtk_ready = False
        rtk_ready_candidate_since = None
        latest_navpvt_quality_ok = False
        last_navpvt_monotonic = None
        latest_navpvt_ground_speed_mps = 0.0
        latest_navpvt_heading_deg = None
        latest_navpvt_heading_accuracy_deg = None
        latest_navpvt_motion_heading_required = False
        last_valid_heading_vector = None
        heading_invalid_since = None
        last_heading_source = None
        _reset_gps_motion_history()
        _publish_rtk_ready_state()
        _publish_heading_state(False, 'rtk-not-ready')
        _publish_neutral_trajectory()
        self.rtk_watchdog_timer = self.create_timer(
            min(0.05, RTK_NAVPVT_TIMEOUT_SEC),
            self._rtk_watchdog_callback,
        )
        loginfo("Final stop radius: %.2fm", FINAL_STOP_RADIUS_M)
        loginfo(
            "RTK gate: NavPVT Float/Fixed hAcc<=%.0fmm, "
            "covariance<=%.3fm^2, timeout=%.2fs, hold=%.2fs",
            RTK_NAVPVT_MAX_H_ACC_MM,
            RTK_DRIVE_MAX_HORIZONTAL_VARIANCE_M2,
            RTK_NAVPVT_TIMEOUT_SEC,
            RTK_READY_HOLD_SEC,
        )
        loginfo(
            "Heading: route tangent while stationary; NavPVT motion heading "
            "required with %.1f/%.1fm/s hysteresis and headAcc<=%.1fdeg "
            "with %.2fs bounded dropout hold (no rolling-distance baseline)",
            MOTION_HEADING_ENTER_SPEED_MPS,
            MOTION_HEADING_EXIT_SPEED_MPS,
            MOTION_HEADING_MAX_ACCURACY_DEG,
            HEADING_INVALID_HOLD_SEC,
        )
        if FORCE_ROUTE_TANGENT_HEADING:
            self.get_logger().warning(
                'LIFT TEST MODE: forced route-tangent heading is active; '
                'do not use this setting for ground driving'
            )


# ====== 메인 ======
def main(args=None):
    rclpy.init(args=args)

    node = None
    executor = None
    spin_thread = None

    try:
        node = GpsWaypointTracker()

        if node.enable_plot:
            # matplotlib GUI는 메인 스레드에서 실행하고 ROS2 콜백은
            # 별도 executor 스레드에서 계속 처리한다.
            executor = SingleThreadedExecutor()
            executor.add_node(node)
            spin_thread = threading.Thread(
                target=executor.spin,
                daemon=True,
            )
            spin_thread.start()

            fig = plt.figure()
            ani = animation.FuncAnimation(
                fig,
                update_plot,
                interval=300,
            )
            plt.show()
        else:
            loginfo(
                "Headless mode: plotting disabled "
                "(enable_plot=false)."
            )
            rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        if executor is not None:
            executor.shutdown(timeout_sec=2.0)
        if spin_thread is not None and spin_thread.is_alive():
            spin_thread.join(timeout=2.0)
        if node is not None:
            try:
                node.destroy_node()
            except KeyboardInterrupt:
                pass
        if rclpy.ok():
            try:
                rclpy.shutdown()
            except KeyboardInterrupt:
                pass


if __name__ == '__main__':
    main()
