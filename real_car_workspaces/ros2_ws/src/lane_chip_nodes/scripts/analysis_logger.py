#!/usr/bin/env python3
"""analysis_logger (2026-11-30): 실차 시험 분석용 기록. 디버깅 모드·제어 모드 둘 다에서 돈다 (영상·카메라 jpg 는 안 받음 → 가벼움).
CSV 는 1초마다 디스크에 씀 (도중에 꺼져도 남음). 모든 횡위치·각도는 왼쪽 + (카메라 0x320 기준과 같음).

out_dir/
  topics.csv : 토픽 받을 때마다 한 줄 → 노드별 수행 주기·끊김 (t_recv 벽시계 s, topic, stamp_s, frame)
  lane.csv   : /lane/post 한 장마다 한 줄 (같은 프레임의 /lane/candidates·/lane/state 를 붙임)
               L1·R1 = 선택 전 후보 중 차량에 가장 가까운 왼쪽(C0>0 중 최소)·오른쪽(C0<0 중 최대) 후보의 C0·C1·신뢰도
               selL·selR = 선택 후 (/lane/state tl·tr) C0·C1,  left/right/center/path = 후처리 최종 C0~C3
               cmd_* = 0x320 에 실리는 경로(path, 없으면 center)로 계산: 주시점 횡위치 y(Ld), heading point error = atan(y/Ld), Pure Pursuit 조향
  can.csv    : 버스의 0x320(카메라)·0x321(GPS) 전부 — C0~C3·Request·신뢰도·속도·유효길이 + 같은 식의 y(Ld)·heading point error·PP 조향
  aurix.csv  : AURIX 0x130(속도·조향 피드백)·0x127(조향 센서)·0x131(VM 상태·제어권) → 실제 조향각
  gps.csv    : /gps1/fix + /gps_tracker/pp_debug (차체 헤딩·주시점·alpha·GPS PP 조향) + /heading/gps_only_pose 헤딩
파라미터: out_dir, can_interface, lookahead (m, 화면과 같은 값), wheelbase (m)"""
import csv, math, os, struct, threading, time
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from std_msgs.msg import Int32MultiArray, Float32, Float64MultiArray
from sensor_msgs.msg import NavSatFix
from geometry_msgs.msg import PoseStamped
from lane_msgs.msg import LaneCandidates, LaneState
from lane_post_msgs.msg import LanePost
from rcl_interfaces.msg import ParameterDescriptor
DYN = ParameterDescriptor(dynamic_typing=True)
NAN = float('nan')
ST = {'Good': 1, 'Normal': 2, 'Bad': 3, '': 0}


def ev(c, x): return c[0] + c[1] * x + c[2] * x * x + c[3] * x ** 3
def fin(c): return all(math.isfinite(v) for v in c)
def stamp(h): return h.stamp.sec + h.stamp.nanosec * 1e-9


class W:   # CSV 파일 하나 (헤더 + 줄 버퍼, flush 는 타이머)
    def __init__(s, path, hdr):
        s.fh = open(path, 'w', newline=''); s.w = csv.writer(s.fh); s.w.writerow(hdr); s.lock = threading.Lock(); s.n = 0
    def row(s, r):
        with s.lock: s.w.writerow([(f'{v:.6f}' if abs(v) >= 1e6 else f'{v:.9g}') if isinstance(v, float) else v for v in r]); s.n += 1
    def flush(s):
        with s.lock: s.fh.flush()
    def close(s):
        with s.lock: s.fh.flush(); s.fh.close()


class AnalysisLogger(Node):
    def __init__(s):
        super().__init__('analysis_logger')
        s.out = s.declare_parameter('out_dir', '/tmp/analysis').value; os.makedirs(s.out, exist_ok=True)
        s.iface = s.declare_parameter('can_interface', 'can0').value
        s.Ld = float(s.declare_parameter('lookahead', 2.0, DYN).value); s.L = float(s.declare_parameter('wheelbase', 0.44, DYN).value)
        P = lambda n: os.path.join(s.out, n)
        s.f_top = W(P('topics.csv'), ['t_recv', 'topic', 'stamp_s', 'frame'])
        s.f_lane = W(P('lane.csv'), ['frame', 'stamp_s', 't_post_recv', 'cam_to_post_ms', 'n_cand', 'cand_proc_ms',
            'L1_c0', 'L1_c1', 'L1_conf', 'R1_c0', 'R1_c1', 'R1_conf',
            'sel_valid', 'sel_srcL', 'sel_srcR', 'selL_c0', 'selL_c1', 'selR_c0', 'selR_c1', 'lane_width', 'state_proc_ms',
            'valid', 'status', 'status_l', 'status_r', 'score_l', 'score_r',
            *[f'left_c{k}' for k in range(4)], *[f'right_c{k}' for k in range(4)], *[f'center_c{k}' for k in range(4)],
            'center_state', 'center_score', 'center_valid', *[f'path_c{k}' for k in range(4)], 'path_state', 'path_valid', 'post_proc_ms',
            'cmd_src', 'cmd_c0', 'cmd_c1', 'cmd_y_la', 'cmd_hpe_deg', 'cmd_pp_deg', 'confidence_pct',
            'road_mode', 'road_c1', 'hold_l', 'hold_r', 'pcL_c0', 'pcL_c1', 'pcR_c0', 'pcR_c1'])   # 2026-12-03 후보정 (후처리 노드 입구): sel* = 상태기 출력(보정 전), pc* = 후처리에 넣은 값(보정 후)
        s.f_can = W(P('can.csv'), ['t_bus', 'id', 'seq', 'hdr', 'req', 'segment', 'c0', 'c1', 'c2', 'c3', 'vmin_kph', 'vmax_kph', 'vlen_m', 'conf', 'crc_ok', 'y_la', 'hpe_deg', 'pp_deg'])
        s.f_aur = W(P('aurix.csv'), ['t_bus', 'id', 'speed_kph', 'steer_deg', 'adc_raw', 'flags_or_state', 'owner', 'qA', 'extra'])
        s.f_gps = W(P('gps.csv'), ['t_recv', 'src', 'lat', 'lon', 'alt', 'fix_status', 'cov_xx',
            'heading_enu_deg', 'hpe_alpha_deg', 'Ld_m', 'Ld_req_m', 'speed_mps', 'la_x', 'la_y', 'pp_raw_deg', 'steer_pub_deg', 'wp', 'carrot_wp'])
        s.files = [s.f_top, s.f_lane, s.f_can, s.f_aur, s.f_gps]
        s.cand, s.state, s.pc = {}, {}, {}
        T = lambda topic, fr=None: (lambda m: s.f_top.row([time.time(), topic, stamp(m.header) if hasattr(m, 'header') else NAN, fr(m) if fr else '']))
        s.create_subscription(LaneCandidates, '/lane/candidates', s.on_cand, 50)
        s.create_subscription(LaneState, '/lane/state', s.on_state, 50)
        s.create_subscription(LanePost, '/lane/post', s.on_post, 50)
        s.create_subscription(Int32MultiArray, '/lane/can_tx', lambda m: s.f_top.row([time.time(), '/lane/can_tx', NAN, m.data[1] if len(m.data) > 1 else '']), 100)   # frame = 실은 프레임 번호 ([누적, 프레임, Request, 새 값])
        s.create_subscription(NavSatFix, '/gps1/fix', s.on_fix, qos_profile_sensor_data)
        s.create_subscription(Float64MultiArray, '/gps_tracker/pp_debug', s.on_pp, 50)
        s.create_subscription(Float32, '/filtered_steering_angle1', lambda m: s.f_top.row([time.time(), '/filtered_steering_angle1', NAN, '']), 50)
        s.create_subscription(PoseStamped, '/heading/gps_only_pose', s.on_head, qos_profile_sensor_data)
        try:
            from ublox_msgs.msg import NavPVT
            s.create_subscription(NavPVT, '/navpvt', lambda m: s.f_top.row([time.time(), '/navpvt', NAN, '']), 20)
        except Exception: pass
        s.run = True; s.th = threading.Thread(target=s.can_loop, daemon=True); s.th.start()
        s.create_timer(1.0, lambda: [f.flush() for f in s.files])
        s.get_logger().info(f'analysis_logger 시작: {s.out} (주시 {s.Ld:g} m · 축거 {s.L:g} m · {s.iface} 0x320·0x321·0x130·0x127·0x131)')

    def la(s, c):   # 경로 c 에서 주시점 횡위치·heading point error·Pure Pursuit 조향 (왼쪽 +, 화면과 같은 식)
        if not fin(c): return NAN, NAN, NAN
        y = ev(c, s.Ld)
        return y, math.degrees(math.atan2(y, s.Ld)), math.degrees(math.atan(2 * s.L * y / (s.Ld ** 2 + y ** 2)))

    def on_cand(s, m):
        s.f_top.row([time.time(), '/lane/candidates', stamp(m.header), m.frame])
        L = R = None
        for k in range(min(m.n_cand, 8)):
            c0, c1 = m.cand_p[4 * k], m.cand_p[4 * k + 1]
            if not math.isfinite(c0): continue
            if c0 > 0 and (L is None or c0 < L[0]): L = (c0, c1, m.cand_conf[k])
            if c0 < 0 and (R is None or c0 > R[0]): R = (c0, c1, m.cand_conf[k])
        s.cand[m.frame] = (m.n_cand, m.proc_ms, *(L or (NAN,) * 3), *(R or (NAN,) * 3))
        if len(s.cand) > 200: s.cand.pop(next(iter(s.cand)))

    def on_state(s, m):
        s.f_top.row([time.time(), '/lane/state', stamp(m.header), m.frame])
        s.state[m.frame] = (int(m.valid), m.src_l, m.src_r, m.tl[0], m.tl[1], m.tr[0], m.tr[1], m.w, m.proc_ms)
        if len(s.state) > 200: s.state.pop(next(iter(s.state)))

    def on_post(s, m):
        t = time.time(); st = stamp(m.header)
        s.f_top.row([t, '/lane/post', st, m.frame])
        c = s.cand.get(m.frame, (NAN,) * 8); q = s.state.get(m.frame, (NAN,) * 9)
        path, center = list(m.path), list(m.center)
        cmd, src = (path, 'path') if fin(path) else ((center, 'center') if fin(center) else ([NAN] * 4, 'none'))
        y, hpe, pp = s.la(cmd) if m.valid else (NAN, NAN, NAN)
        conf = int(round(m.center_score * 10)) if m.valid and math.isfinite(m.center_score) else 0
        s.f_lane.row([m.frame, st, t, (t - st) * 1000, *c, *q, int(m.valid), ST.get(m.status, -1), m.status_l, m.status_r, m.score_l, m.score_r,
                      *m.left, *m.right, *center, m.center_state, m.center_score, int(m.center_valid), *path, m.path_state, int(m.path_valid), m.proc_ms,
                      src, cmd[0], cmd[1], y, hpe, pp, conf,
                      *((m.road_mode, m.road_c1, m.hold_l, m.hold_r, m.tl_in[0], m.tl_in[1], m.tr_in[0], m.tr_in[1]) if m.valid else ('',) * 8)])   # 2026-12-03 후보정

    def on_fix(s, m):
        t = time.time(); s.f_top.row([t, '/gps1/fix', stamp(m.header), ''])
        s.f_gps.row([t, 'fix', m.latitude, m.longitude, m.altitude, m.status.status, m.position_covariance[0]] + [''] * 11)

    def on_pp(s, m):
        t = time.time(); d = list(m.data) + [NAN] * 12
        s.f_top.row([t, '/gps_tracker/pp_debug', d[0], ''])
        s.f_gps.row([t, 'pp', '', '', '', '', '', d[1], d[2], d[3], d[4], d[5], d[6], d[7], d[8], d[9], int(d[10]) if math.isfinite(d[10]) else '', int(d[11]) if math.isfinite(d[11]) else ''])

    def on_head(s, m):
        t = time.time(); s.f_top.row([t, '/heading/gps_only_pose', stamp(m.header), ''])
        q = m.pose.orientation; yaw = math.degrees(math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z)))
        s.f_gps.row([t, 'head_pose', '', '', '', '', '', yaw] + [''] * 10)

    def can_loop(s):
        import can
        ids = (0x320, 0x321, 0x130, 0x127, 0x131)
        try: bus = can.Bus(interface='socketcan', channel=s.iface, fd=True, can_filters=[{'can_id': i, 'can_mask': 0x7FF} for i in ids])
        except Exception as e: s.get_logger().error(f'{s.iface} 열기 실패 (CAN 기록 없음): {e}'); return
        while s.run:
            msg = bus.recv(0.5)
            if msg is None: continue
            d, i, t = bytes(msg.data), msg.arbitration_id, msg.timestamp
            try:
                if i in (0x320, 0x321) and len(d) >= 32:
                    v = struct.unpack('<BBBBffffhhHBB3x', d[:31]); c = v[4:8]
                    crc = 0xFF
                    for b in bytes((i >> 8, i & 0xFF)) + d[:31]:
                        crc ^= b
                        for _ in range(8): crc = ((crc << 1) ^ 0x1D) & 0xFF if crc & 0x80 else (crc << 1) & 0xFF
                    y, hpe, pp = s.la(c) if v[2] == 2 else (NAN, NAN, NAN)
                    s.f_can.row([t, f'{i:03X}', v[1], v[0], v[2], v[3], *c, v[8] / 100, v[9] / 100, v[10] / 100, v[11], int((crc ^ 0xFF) == d[31]), y, hpe, pp])
                elif i == 0x130 and len(d) >= 8:
                    sp, st, adc, seq, fl = struct.unpack('<hhHBB', d[:8])
                    s.f_aur.row([t, '130', sp / 100, st / 10, adc, fl, '', '', seq])
                elif i == 0x127 and len(d) >= 8:
                    a, adc, mv, er = struct.unpack('<hHHh', d[:8])
                    s.f_aur.row([t, '127', '', a / 10, adc, '', '', '', f'mV={mv} err={er / 10}'])
                elif i == 0x131 and len(d) >= 7:
                    s.f_aur.row([t, '131', '', '', '', d[0], d[1], (d[6] >> 5) & 7, f'fault=0x{int.from_bytes(d[2:6], "little"):08X}'])
            except Exception: pass
        bus.shutdown()

    def close(s):
        s.run = False; s.th.join(1.5)
        for f in s.files: f.close()
        s.get_logger().info(f'analysis_logger 끝: lane {s.f_lane.n} · can {s.f_can.n} · aurix {s.f_aur.n} · gps {s.f_gps.n} · topics {s.f_top.n} → {s.out}')


def main():
    import signal
    rclpy.init(); n = AnalysisLogger()
    for sg in (signal.SIGTERM, signal.SIGINT): signal.signal(sg, lambda *a: (_ for _ in ()).throw(SystemExit()))   # 백그라운드 실행은 INT 가 무시돼 있어 직접 받음
    try: rclpy.spin(n)
    except BaseException: pass
    finally:
        n.close(); n.destroy_node()
        if rclpy.ok(): rclpy.shutdown()


if __name__ == '__main__':
    main()
