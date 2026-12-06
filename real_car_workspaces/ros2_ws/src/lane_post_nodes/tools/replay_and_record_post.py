#!/usr/bin/env python3
"""검증용 도구 (MIL 검증 4-1): 저장된 T7 출력(t7_post_all.csv 의 frame srcL srcR tl0~3 tr0~3 W)을 /lane/state 로 재생하고
/lane/post 를 CSV 로 기록한다. T7 노드·칩 없이 lane_post_node 만 시험한다.
한 프레임을 보내고 그 프레임의 /lane/post 를 받은 뒤 다음 프레임을 보낸다(lock-step: 누락·순서 뒤바뀜 없음).
기본:  replay_and_record_post.py --csv <t7_post_all.csv> --out <폴더> --start 2502 --end 7007
속도·헤딩 시험:  --speed 2.0 --yaw0 0 --yaw-step 0.01 --ego-until 150 --timeout 1.0  (--timeout 은 노드 ego_timeout_s 와 같게)
dt 시험:        --dt-stamp --jitter 0.03  (header.stamp 간격을 0.2 s ± 0.03 s 로 흔들어 보냄. 노드는 dt_from_stamp:=true 로 띄움)
valid=false 시험: --invalid-at 50,51,120  (그 순번의 프레임을 valid=false 로 보냄 → 노드는 후처리를 부르지 않음)
출력: post.csv (노드 출력, status 는 코드 1 Good · 2 Normal · 3 Bad · 0 빈 문자열), inputs.csv (보낸 입력 + 노드가 써야 하는 속도·헤딩·dt 기대값 → MATLAB 기준 make_ref_post 가 사용)"""
import argparse, csv, os, time, math
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float64
from lane_msgs.msg import LaneState
from lane_post_msgs.msg import LanePost

NAN = float('nan')
STATUS_CODE = {'Good': 1, 'Normal': 2, 'Bad': 3, '': 0}   # post.csv 에는 status 글자를 코드로 기록 (그 밖의 글자 = -1)

class R(Node):
    def __init__(s):
        super().__init__('replay_and_record_post')
        s.pub = s.create_publisher(LaneState, '/lane/state', 10)
        s.pub_v = s.create_publisher(Float64, '/ego/speed', 10)
        s.pub_y = s.create_publisher(Float64, '/ego/yaw', 10)
        s.got = {}
        s.create_subscription(LanePost, '/lane/post', s.on_post, 100)
    def on_post(s, m):
        s.got[(m.header.stamp.sec, m.header.stamp.nanosec)] = [
            m.header.stamp.sec, m.header.stamp.nanosec, int(m.valid), m.frame, *m.left, *m.right,
            m.status_l, m.status_r, m.score_l, m.score_r, m.dt, *m.center, m.center_state, m.center_score, int(m.center_valid),
            *m.path, *m.path_raw, m.path_state, m.path_age, m.path_xmax, int(m.path_valid), m.path_cat, int(m.slewed), int(m.c0lim),
            STATUS_CODE.get(m.status, -1), m.proc_ms]

def fnum(x):
    try: return float(x)
    except ValueError: return NAN

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--csv', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--start', type=int, default=0); ap.add_argument('--end', type=int, default=10**9)
    ap.add_argument('--speed', type=float, default=None); ap.add_argument('--yaw0', type=float, default=None); ap.add_argument('--yaw-step', type=float, default=0.0)
    ap.add_argument('--ego-until', type=int, default=10**9); ap.add_argument('--timeout', type=float, default=1.0)
    ap.add_argument('--dt-stamp', action='store_true'); ap.add_argument('--jitter', type=float, default=0.0)
    ap.add_argument('--invalid-at', default='')
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    bad = {int(x) for x in a.invalid_at.split(',') if x.strip()}
    with open(a.csv, newline='') as fh:
        rows = [r for r in csv.DictReader(fh) if a.start <= int(float(r['frame'])) <= a.end]
    rclpy.init(); n = R(); t0 = time.time()
    end = time.time() + 10.0                                       # 노드와 연결될 때까지 대기
    while time.time() < end and (n.pub.get_subscription_count() == 0 or n.count_publishers('/lane/post') == 0):
        rclpy.spin_once(n, timeout_sec=0.1)
    time.sleep(0.5)
    out_rows, inputs, miss = [], [], 0
    ns = 1000 * 10**9; prev_ns = None; val_v = val_y = NAN
    for i, r in enumerate(rows):
        if i > 0:                                                  # 시간표: 0.2 s 간격 (+ 정해진 흔들림)
            ns += int(round((0.2 + a.jitter * (((i * 7) % 5) - 2) / 2.0) * 1e9))
        sec_, nsec_ = ns // 10**9, ns % 10**9
        if i == a.ego_until and (a.speed is not None or a.yaw0 is not None):
            time.sleep(a.timeout + 0.3)                            # 발행 중단 → 노드의 타임아웃이 확실히 지나도록
        ev = ey = NAN
        if i < a.ego_until:
            if a.speed is not None:
                val_v = a.speed; m = Float64(); m.data = val_v; n.pub_v.publish(m); ev = val_v
            if a.yaw0 is not None:
                val_y = a.yaw0 + a.yaw_step * i; m = Float64(); m.data = val_y; n.pub_y.publish(m); ey = val_y
            if a.speed is not None or a.yaw0 is not None:
                time.sleep(0.005)                                  # ego 값이 먼저 도착하도록
        m = LaneState(); m.header.stamp.sec = sec_; m.header.stamp.nanosec = nsec_; m.header.frame_id = 'base_link'
        valid = i not in bad
        m.valid = valid; m.frame = int(float(r['frame'])) if valid else -1
        m.src_l = int(float(r['srcL'])); m.src_r = int(float(r['srcR']))
        m.tl = [fnum(r[f'tl{k}']) for k in range(4)]; m.tr = [fnum(r[f'tr{k}']) for k in range(4)]; m.w = fnum(r['W']); m.proc_ms = 0.0
        edt = NAN
        if valid:
            if a.dt_stamp and prev_ns is not None: edt = (ns - prev_ns) / 1e9   # 노드: (stamp - prev_stamp).seconds()
            prev_ns = ns
        inputs.append([i, int(float(r['frame'])), int(valid), m.src_l, m.src_r, *m.tl, *m.tr, m.w, sec_, nsec_, ev, ey, edt])
        n.pub.publish(m)
        key = (sec_, nsec_); wend = time.time() + 2.0
        while key not in n.got and time.time() < wend: rclpy.spin_once(n, timeout_sec=0.01)
        if key in n.got: out_rows.append(n.got.pop(key))
        else: miss += 1; out_rows.append([sec_, nsec_] + [NAN] * 39)
        if (i + 1) % 1000 == 0: print(f'  {i + 1}/{len(rows)}  ({time.time() - t0:.1f} s)', flush=True)
    hdr = (['sec', 'nsec', 'valid', 'frame'] + [f'left{k}' for k in range(4)] + [f'right{k}' for k in range(4)] +
           ['status_l', 'status_r', 'score_l', 'score_r', 'dt'] + [f'center{k}' for k in range(4)] + ['center_state', 'center_score', 'center_valid'] +
           [f'path{k}' for k in range(4)] + [f'path_raw{k}' for k in range(4)] + ['path_state', 'path_age', 'path_xmax', 'path_valid', 'path_cat', 'slewed', 'c0lim', 'status', 'proc_ms'])
    with open(os.path.join(a.out, 'post.csv'), 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(hdr); w.writerows(out_rows)
    with open(os.path.join(a.out, 'inputs.csv'), 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['idx', 'frame', 'valid_in', 'srcL', 'srcR'] + [f'tl{k}' for k in range(4)] + [f'tr{k}' for k in range(4)] +
                                      ['W', 'sec', 'nsec', 'exp_speed', 'exp_yaw', 'exp_dt']); w.writerows(inputs)
    print(f'보냄 {len(rows)}개, 받음 post {len(rows) - miss}개 (못 받음 {miss}), {time.time() - t0:.1f} s')
    rclpy.shutdown()

if __name__ == '__main__':
    main()
