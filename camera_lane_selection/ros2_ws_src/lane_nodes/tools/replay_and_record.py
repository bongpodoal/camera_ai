#!/usr/bin/env python3
"""검증용 도구: 저장된 확률맵(.npy, float16 384x672, 파일명 seqNNNNNN.npy)을 /lane/prob 으로 재생하고
/lane/state, /lane/candidates 를 CSV 로 기록한다. (칩이 없어도 노드1→노드2 전체를 돌려 보는 용도)
기본: ros2 run lane_nodes replay_and_record.py --data /data/lane_conf --out /ws/out --start 0 --end 300 --hz 10
속도·헤딩 시험:  --speed 2.0  --yaw0 0 --yaw-step 0.5  (프레임마다 /ego/speed, /ego/yaw 발행, yaw = yaw0 + step*i)
                 --ego-until 100  (처음 100프레임만 발행하고 이후 중단 → 노드의 타임아웃 시험)
                 --timeout 0.55 --dt-stamp  (노드 파라미터와 같게 줘야 inputs.csv 의 기대값이 맞음)
잘못된 입력 시험: --bad-at 50  (50번째 프레임 직전에 크기가 틀린 확률맵 1개를 보냄)
inputs.csv: 프레임별 보낸 시각과 '노드가 써야 하는' 속도·헤딩·dt 기대값 (MATLAB 기준 계산에 사용)"""
import argparse, glob, os, re, time, csv, math
import numpy as np
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float64
from lane_msgs.msg import LaneProb, LaneState, LaneCandidates

class R(Node):
    def __init__(s):
        super().__init__('replay_and_record')
        s.pub = s.create_publisher(LaneProb, '/lane/prob', 10)
        s.pub_v = s.create_publisher(Float64, '/ego/speed', 10)
        s.pub_y = s.create_publisher(Float64, '/ego/yaw', 10)
        s.rows_state, s.rows_cand = [], []
        s.create_subscription(LaneState, '/lane/state', s.on_state, 100)
        s.create_subscription(LaneCandidates, '/lane/candidates', s.on_cand, 100)
    def on_state(s, m):
        s.rows_state.append([m.header.stamp.sec, m.header.stamp.nanosec, int(m.valid), m.frame, m.src_l, m.src_r, *m.tl, *m.tr, m.w, m.proc_ms])
    def on_cand(s, m):
        s.rows_cand.append([m.frame, m.n_cand, *m.cand_p, *m.cand_xr, *m.cand_conf, m.proc_ms])

def sec(stamp): return stamp.sec + stamp.nanosec * 1e-9

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--start', type=int, default=0); ap.add_argument('--end', type=int, default=10**9)
    ap.add_argument('--hz', type=float, default=10.0)
    ap.add_argument('--speed', type=float, default=None); ap.add_argument('--yaw0', type=float, default=None); ap.add_argument('--yaw-step', type=float, default=0.0)
    ap.add_argument('--ego-until', type=int, default=10**9)
    ap.add_argument('--timeout', type=float, default=1.0); ap.add_argument('--dt-stamp', action='store_true')
    ap.add_argument('--bad-at', type=int, default=-1)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    files = sorted(glob.glob(os.path.join(a.data, 'seq*.npy')))
    items = [(int(re.findall(r'\d+', os.path.basename(f))[-1]), f) for f in files]
    items = [(s, f) for s, f in items if a.start <= s <= a.end]
    rclpy.init(); n = R(); t0 = time.time()
    time.sleep(1.5)                                    # 연결 대기
    inputs = []; last_v = last_y = None; val_v = val_y = float('nan'); prev_t = None
    nan = float('nan')
    for i, (seq, f) in enumerate(items):
        if i == a.bad_at:
            b = LaneProb(); b.seq = 999999; b.height = 100; b.width = 100; b.prob = [0.0] * 10000
            b.header.stamp = n.get_clock().now().to_msg(); n.pub.publish(b)
            rclpy.spin_once(n, timeout_sec=0.05)
        if i < a.ego_until:
            if a.speed is not None:
                val_v = a.speed; m = Float64(); m.data = val_v; n.pub_v.publish(m); last_v = sec(n.get_clock().now().to_msg())
            if a.yaw0 is not None:
                val_y = a.yaw0 + a.yaw_step * i; m = Float64(); m.data = val_y; n.pub_y.publish(m); last_y = sec(n.get_clock().now().to_msg())
            rclpy.spin_once(n, timeout_sec=0.03)       # ego 값이 먼저 도착하도록
        p = np.load(f).astype(np.float32)
        m = LaneProb(); m.seq = seq; m.height, m.width = p.shape; m.prob = p.ravel().tolist()
        m.header.stamp = n.get_clock().now().to_msg(); t = sec(m.header.stamp)
        n.pub.publish(m)
        ev = val_v if (last_v is not None and t - last_v <= a.timeout) else nan
        ey = val_y if (last_y is not None and t - last_y <= a.timeout) else nan
        edt = (t - prev_t) if (a.dt_stamp and prev_t is not None) else nan
        inputs.append([seq, m.header.stamp.sec, m.header.stamp.nanosec, ev, ey, edt]); prev_t = t
        end = time.time() + 1.0 / a.hz
        while time.time() < end: rclpy.spin_once(n, timeout_sec=0.002)
    end = time.time() + 3.0                             # 남은 출력 수신
    while time.time() < end: rclpy.spin_once(n, timeout_sec=0.05)
    with open(os.path.join(a.out, 'state.csv'), 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['sec', 'nsec', 'valid', 'frame', 'srcL', 'srcR'] + [f'tl{i}' for i in range(4)] + [f'tr{i}' for i in range(4)] + ['W', 'proc_ms']); w.writerows(n.rows_state)
    with open(os.path.join(a.out, 'cand.csv'), 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['frame', 'nCand'] + [f'p{i}' for i in range(32)] + [f'xr{i}' for i in range(16)] + [f'conf{i}' for i in range(8)] + ['proc_ms']); w.writerows(n.rows_cand)
    with open(os.path.join(a.out, 'inputs.csv'), 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['seq', 'sec', 'nsec', 'exp_speed', 'exp_yaw', 'exp_dt']); w.writerows(inputs)
    print(f'보냄 {len(items)}개, 받음 state {len(n.rows_state)} cand {len(n.rows_cand)}, {time.time()-t0:.1f}s')
    rclpy.shutdown()

if __name__ == '__main__':
    main()
