#!/usr/bin/env python3
"""lane_ego_node (2026-12-03): GPS 헤딩 + AURIX 속도 → /ego/yaw (Float64, 도, 왼쪽 +, 끊김 없이 이어짐) · /ego/speed (Float64, m/s)
받는 곳: lane_state_node (스테이트머신이 직전 L1·R1 예측을 차가 돈 각도·간 거리만큼 옮김 → 차선 고르기가 헤딩을 따라감)

헤딩 출처 (heading_source):
  auto (기본) : /navpvt (한라 F9P, u-blox 이동 방향) 이 오면 그것, 0.6 s 넘게 없으면 /heading/gps_only_pose
  navpvt / pose : 하나만
  - /navpvt 이동 방향은 0.3 m/s 이상·정확도 15° 이하일 때만 씀 (한라 트래커와 같은 기준)
  - ublox_msgs 가 없으면 (~/halla_ws 안 source) /navpvt 는 빠지고 pose 만
속도 출처 (speed_source): aurix (기본, /aurix/feedback/speed_kph km/h → m/s) · navpvt (g_speed) · none (안 냄 → 스테이트머신 기본 1.0 m/s)
발행: 헤딩·속도가 들어오는 대로 rate_hz(20)로. 헤딩 끊기면 마지막 누적값 유지(= 회전 0). 처음 유효 헤딩 전엔 /ego/yaw 안 냄.
      속도는 speed_timeout_s(1.0) 넘게 안 오면 안 냄 (→ lane_state_node 가 1 s 뒤 기본값).
"""
import math, os, sys, time
import rclpy, rclpy.executors
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from std_msgs.msg import Float32, Float64
from geometry_msgs.msg import PoseStamped
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ego_core import YawChain, navpvt_left_deg, quat_left_deg   # noqa: E402

try:
    from ublox_msgs.msg import NavPVT
except ImportError:
    NavPVT = None


class LaneEgoNode(Node):
    def __init__(s):
        super().__init__('lane_ego_node')
        P = s.declare_parameter
        s.hsrc = P('heading_source', 'auto').value; s.vsrc = P('speed_source', 'aurix').value
        s.min_v = P('min_speed_mps', 0.3).value; s.max_acc = P('max_head_acc_deg', 15.0).value
        s.gap_s = P('gap_s', 0.6).value; s.v_to = P('speed_timeout_s', 1.0).value; s.y_to = P('yaw_hold_s', 0.0).value
        csv = P('csv', '').value; rate = P('rate_hz', 20.0).value
        s.chain = YawChain(gap_s=s.gap_s, max_rate_dps=P('max_rate_dps', 90.0).value)
        s.t_nav = None; s.speed = None; s.t_speed = None; s.n_nav = 0; s.n_pose = 0; s.n_spd = 0; s.raw = float('nan'); s.rsrc = ''
        s.pub_y = s.create_publisher(Float64, '/ego/yaw', 10); s.pub_v = s.create_publisher(Float64, '/ego/speed', 10)
        nav_ok = NavPVT is not None
        if s.hsrc in ('auto', 'navpvt') or s.vsrc == 'navpvt':
            if nav_ok: s.create_subscription(NavPVT, P('navpvt_topic', '/navpvt').value, s.on_nav, qos_profile_sensor_data)
            else: s.get_logger().warning('ublox_msgs 없음 → /navpvt 안 받음 (~/halla_ws/install/setup.bash source 필요)')
        if s.hsrc in ('auto', 'pose'):
            s.create_subscription(PoseStamped, P('pose_topic', '/heading/gps_only_pose').value, s.on_pose, qos_profile_sensor_data)
        if s.vsrc == 'aurix':
            s.create_subscription(Float32, P('speed_topic', '/aurix/feedback/speed_kph').value, s.on_kph, 10)
        s.csv = open(csv, 'w') if csv else None
        if s.csv: s.csv.write('t,src,raw_left_deg,ego_yaw_deg,ego_speed_mps,n_anchor,n_reject\n')
        s.create_timer(1.0 / rate, s.tick); s.create_timer(5.0, s.report)
        s.get_logger().info(f'lane_ego_node 시작: 헤딩 {s.hsrc} (navpvt {"있음" if nav_ok else "없음"}) · 속도 {s.vsrc} → /ego/yaw (도, 왼쪽 +) · /ego/speed (m/s)')

    def now(s): return time.monotonic()

    def on_nav(s, m):
        t = s.now(); s.n_nav += 1
        if s.vsrc == 'navpvt': s.speed = m.g_speed * 1e-3; s.t_speed = t
        if s.hsrc not in ('auto', 'navpvt'): return
        h = navpvt_left_deg(m.heading, m.head_acc, m.g_speed, s.min_v, s.max_acc)
        if h is None: return
        s.t_nav = t; s.feed(t, h, 'navpvt')

    def on_pose(s, m):
        t = s.now(); s.n_pose += 1
        if s.hsrc == 'auto' and s.t_nav is not None and t - s.t_nav <= s.gap_s: return    # navpvt 가 살아 있으면 그쪽
        q = m.pose.orientation; s.feed(t, quat_left_deg(q.x, q.y, q.z, q.w), 'pose')

    def on_kph(s, m):
        if math.isfinite(m.data): s.speed = abs(m.data) / 3.6; s.t_speed = s.now(); s.n_spd += 1

    def feed(s, t, h, src):
        if h is None: return
        s.raw = h; s.rsrc = src; s.chain.feed(t, h, src)

    def tick(s):
        t = s.now(); y = s.chain.out; v = s.speed if (s.t_speed is not None and t - s.t_speed <= s.v_to) else None
        if y is not None: s.pub_y.publish(Float64(data=float(y)))
        if v is not None: s.pub_v.publish(Float64(data=float(v)))
        if s.csv: s.csv.write(f'{time.time():.3f},{s.rsrc},{s.raw:.3f},{"" if y is None else f"{y:.3f}"},{"" if v is None else f"{v:.3f}"},{s.chain.n_anchor},{s.chain.n_reject}\n')

    def report(s):
        c = s.chain
        s.get_logger().info(f'navpvt {s.n_nav} · pose {s.n_pose} · 속도 {s.n_spd} 받음 · 출처 {c.src or "-"} · /ego/yaw {"-" if c.out is None else f"{c.out:+.1f}°"} · 기준 다시 잡음 {c.n_anchor} · 이상값 {c.n_reject}')

    def destroy_node(s):
        if s.csv: s.csv.close()
        super().destroy_node()


def main():
    rclpy.init(); n = LaneEgoNode()
    try: rclpy.spin(n)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException): pass   # Ctrl+C · pkill(SIGTERM) 조용히 끝
    finally:
        n.destroy_node()
        try: rclpy.shutdown()
        except Exception: pass


if __name__ == '__main__':
    main()
