#!/usr/bin/env python3
"""실전 시험 기록 노드: 노드 사이 값을 프레임별로 CSV 로 남긴다 (영상·판정용). /lane/prob 은 크기 때문에 기록하지 않음 (칩 노드 로그에 시각만).
  cand.csv  : frame, n_cand, proc_ms, sec, nsec, p<후보>_<계수 0~3> (8x4), xr<후보>_min/max, conf<후보>, t_recv  (빈 후보는 0/NaN 그대로)
  state.csv : sec, nsec, valid, frame, srcL, srcR, tl0~3, tr0~3, W, proc_ms, t_recv
  post.csv  : 재생 도구 post.csv 와 같은 열 (status 코드 1 Good · 2 Normal · 3 Bad · 0 빈) + t_recv
  can_tx.csv: t_s(받은 시각, 실시간 시계), count, frame, req, fresh   (lane_can_tx_node 송신 기록)
/lane/post 를 처음 받은 뒤 idle_s 초 동안 새 값이 없으면 저장하고 끝낸다 (또는 Ctrl+C).
사용: ros2 run lane_chip_nodes realtest_record.py --ros-args -p out_dir:=/경로 -p idle_s:=5.0"""
import csv, os, time
import rclpy
from rclpy.node import Node
from rclpy.executors import ExternalShutdownException
from std_msgs.msg import Int32MultiArray
from lane_msgs.msg import LaneCandidates, LaneState
from lane_post_msgs.msg import LanePost
from rcl_interfaces.msg import ParameterDescriptor

STATUS_CODE = {'Good': 1, 'Normal': 2, 'Bad': 3, '': 0}


class Rec(Node):
    def __init__(s):
        super().__init__('realtest_record')
        s.out = s.declare_parameter('out_dir', '/tmp/realtest').value; s.idle_s = float(s.declare_parameter('idle_s', 5.0, ParameterDescriptor(dynamic_typing=True)).value)
        os.makedirs(s.out, exist_ok=True)
        s.cand, s.state, s.post, s.dbg = [], [], [], []; s.t_last = None; s.saved = False
        s.create_subscription(LaneCandidates, '/lane/candidates', lambda m: s.cand.append([m.frame, m.n_cand, m.proc_ms, m.header.stamp.sec, m.header.stamp.nanosec, *m.cand_p, *m.cand_xr, *m.cand_conf, time.time()]), 100)   # 2026-11-29: 후보 전체 (디버깅 모드)
        s.create_subscription(LaneState, '/lane/state', lambda m: s.state.append([m.header.stamp.sec, m.header.stamp.nanosec, int(m.valid), m.frame, m.src_l, m.src_r, *m.tl, *m.tr, m.w, m.proc_ms, time.time()]), 100)
        s.create_subscription(LanePost, '/lane/post', s.on_post, 100)
        s.create_subscription(Int32MultiArray, '/lane/can_tx', lambda m: s.dbg.append([time.time()] + list(m.data)), 200)
        s.create_timer(0.5, s.check)
        s.get_logger().info(f'realtest_record 시작: 기록 {s.out} (/lane/post 가 {s.idle_s:g} s 끊기면 저장·종료)')

    def on_post(s, m):
        s.t_last = time.monotonic()
        s.post.append([m.header.stamp.sec, m.header.stamp.nanosec, int(m.valid), m.frame, *m.left, *m.right,
            m.status_l, m.status_r, m.score_l, m.score_r, m.dt, *m.center, m.center_state, m.center_score, int(m.center_valid),
            *m.path, *m.path_raw, m.path_state, m.path_age, m.path_xmax, int(m.path_valid), m.path_cat, int(m.slewed), int(m.c0lim),
            STATUS_CODE.get(m.status, -1), m.proc_ms, time.time()])

    def check(s):
        if s.t_last is not None and time.monotonic() - s.t_last > s.idle_s: s.save(); raise SystemExit

    def save(s):
        if s.saved: return
        s.saved = True
        W = lambda name, hdr, rows: csv.writer(open(os.path.join(s.out, name), 'w', newline='')).writerows([hdr] + rows)
        W('cand.csv', ['frame', 'n_cand', 'proc_ms', 'sec', 'nsec'] + [f'p{k}_{j}' for k in range(8) for j in range(4)] + [f'xr{k}_{e}' for k in range(8) for e in ('min', 'max')] + [f'conf{k}' for k in range(8)] + ['t_recv'], s.cand)
        W('state.csv', ['sec', 'nsec', 'valid', 'frame', 'srcL', 'srcR'] + [f'tl{k}' for k in range(4)] + [f'tr{k}' for k in range(4)] + ['W', 'proc_ms', 't_recv'], s.state)
        W('post.csv', ['sec', 'nsec', 'valid', 'frame'] + [f'left{k}' for k in range(4)] + [f'right{k}' for k in range(4)] +
          ['status_l', 'status_r', 'score_l', 'score_r', 'dt'] + [f'center{k}' for k in range(4)] + ['center_state', 'center_score', 'center_valid'] +
          [f'path{k}' for k in range(4)] + [f'path_raw{k}' for k in range(4)] + ['path_state', 'path_age', 'path_xmax', 'path_valid', 'path_cat', 'slewed', 'c0lim', 'status', 'proc_ms', 't_recv'], s.post)
        W('can_tx.csv', ['t_s', 'count', 'frame', 'req', 'fresh'], s.dbg)
        s.get_logger().info(f'저장: cand {len(s.cand)} · state {len(s.state)} · post {len(s.post)} · can_tx {len(s.dbg)} → {s.out}')


def main():
    import signal
    rclpy.init(); n = Rec()
    signal.signal(signal.SIGTERM, lambda *a: (_ for _ in ()).throw(SystemExit()))
    try: rclpy.spin(n)
    except (SystemExit, KeyboardInterrupt, ExternalShutdownException): pass   # 2026-11-29: Ctrl+C 때 ExternalShutdownException 으로 저장 없이 끝나던 것 고침
    finally:
        n.save()
        n.destroy_node()
        if rclpy.ok(): rclpy.shutdown()


if __name__ == '__main__':
    main()
