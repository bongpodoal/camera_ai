#!/usr/bin/env python3
"""CAN 송신 검증 도구 (가상 CAN vcan0 또는 실제 can0):
저장된 T7 출력(t7_post_all.csv)을 /lane/state 로 실제처럼 --hz(기본 5 Hz) 간격으로 보내고,
  ① 인터페이스에 실제로 나간 CAN 프레임(0x320)을 SocketCAN 으로 직접 받아 기록  -> can.csv
  ② lane_can_tx_node 의 송신 기록 /lane/can_tx ([누적 번호, 프레임, Request, 새 값 여부]) -> can_tx.csv
  ③ lane_post_node 출력 /lane/post (재생 도구 post.csv 와 같은 열) -> post.csv, 보낸 입력 -> inputs.csv
마지막 프레임 뒤 --tail 초 더 기록한다 (그동안 /lane/post 가 끊겨 노드가 비활성 프레임으로 바뀌는지 확인).
사용: can_tx_test.py --csv <t7_post_all.csv> --out <폴더> --start 2502 --end 7007 --hz 5 --iface vcan0
판정은 MATLAB verify_can_tx.m (기대 바이트를 m파일 규칙으로 다시 계산해 비교)."""
import argparse, csv, os, socket, struct, threading, time
import rclpy
from rclpy.node import Node
from std_msgs.msg import Int32MultiArray
from lane_msgs.msg import LaneState
from lane_post_msgs.msg import LanePost

NAN = float('nan')
STATUS_CODE = {'Good': 1, 'Normal': 2, 'Bad': 3, '': 0}
CANFD_FMT = '<IBBBB64s'                       # struct canfd_frame: can_id, len, flags, res0, res1, data[64]
CANFD_SIZE = struct.calcsize(CANFD_FMT)       # 72
SO_TSNS = getattr(socket, 'SO_TIMESTAMPNS', 35)   # Linux SO_TIMESTAMPNS (파이썬 3.10 에는 상수가 없음)

def fnum(x):
    try: return float(x)
    except ValueError: return NAN

class CanCapture(threading.Thread):           # 인터페이스에 실제로 나간 프레임을 받음
    def __init__(s, iface, can_id):
        super().__init__(daemon=True); s.rows = []; s.stop = False; s.can_id = can_id
        s.sock = socket.socket(socket.AF_CAN, socket.SOCK_RAW, socket.CAN_RAW)
        s.sock.setsockopt(socket.SOL_CAN_RAW, socket.CAN_RAW_FD_FRAMES, 1); s.sock.bind((iface,)); s.sock.settimeout(0.2)
        s.sock.setsockopt(socket.SOL_SOCKET, SO_TSNS, 1)   # 커널이 받은 시각 (파이썬이 늦게 읽어도 정확)
    def run(s):
        while not s.stop:
            try: raw, anc, _, _ = s.sock.recvmsg(CANFD_SIZE, socket.CMSG_SPACE(16))
            except socket.timeout: continue
            t = time.time()
            for lvl, typ, dat in anc:
                if lvl == socket.SOL_SOCKET and typ == SO_TSNS: sec_, nsec_ = struct.unpack('qq', dat[:16]); t = sec_ + nsec_ * 1e-9
            if len(raw) != CANFD_SIZE: continue                     # 고전 CAN 프레임(16바이트)은 건너뜀
            cid, ln, flags, _, _, data = struct.unpack(CANFD_FMT, raw)
            if (cid & 0x7FF) == s.can_id: s.rows.append([t, cid & 0x1FFFFFFF, ln, flags] + list(data[:32]))

class R(Node):
    def __init__(s):
        super().__init__('can_tx_test')
        s.pub = s.create_publisher(LaneState, '/lane/state', 10)
        s.posts, s.dbg = [], []
        s.create_subscription(LanePost, '/lane/post', s.on_post, 100)
        s.create_subscription(Int32MultiArray, '/lane/can_tx', s.on_dbg, 200)
    def on_post(s, m):
        s.posts.append([m.header.stamp.sec, m.header.stamp.nanosec, int(m.valid), m.frame, *m.left, *m.right,
            m.status_l, m.status_r, m.score_l, m.score_r, m.dt, *m.center, m.center_state, m.center_score, int(m.center_valid),
            *m.path, *m.path_raw, m.path_state, m.path_age, m.path_xmax, int(m.path_valid), m.path_cat, int(m.slewed), int(m.c0lim),
            STATUS_CODE.get(m.status, -1), m.proc_ms])
    def on_dbg(s, m): s.dbg.append([time.time()] + list(m.data))      # CAN 커널 시각과 같은 시계(실시간)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--csv', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--start', type=int, default=0); ap.add_argument('--end', type=int, default=10**9)
    ap.add_argument('--hz', type=float, default=5.0); ap.add_argument('--iface', default='vcan0'); ap.add_argument('--can-id', type=lambda x: int(x, 0), default=0x320)
    ap.add_argument('--tail', type=float, default=1.5)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    with open(a.csv, newline='') as fh:
        rows = [r for r in csv.DictReader(fh) if a.start <= int(float(r['frame'])) <= a.end]
    cap = CanCapture(a.iface, a.can_id); cap.start()
    rclpy.init(); n = R()
    end = time.time() + 10.0                                       # 노드들과 연결될 때까지 대기
    while time.time() < end and (n.pub.get_subscription_count() == 0 or n.count_publishers('/lane/post') == 0 or n.count_publishers('/lane/can_tx') == 0):
        rclpy.spin_once(n, timeout_sec=0.1)
    end = time.time() + 1.0
    while time.time() < end: rclpy.spin_once(n, timeout_sec=0.05)  # 시작 전 비활성 프레임도 조금 기록
    inputs = []; ns = 1000 * 10**9; t0 = time.monotonic()
    for i, r in enumerate(rows):
        slot = t0 + i / a.hz
        while time.monotonic() < slot: rclpy.spin_once(n, timeout_sec=max(0.0, min(0.005, slot - time.monotonic())))
        if i > 0: ns += 200_000_000
        m = LaneState(); m.header.stamp.sec = ns // 10**9; m.header.stamp.nanosec = ns % 10**9; m.header.frame_id = 'base_link'
        m.valid = True; m.frame = int(float(r['frame'])); m.src_l = int(float(r['srcL'])); m.src_r = int(float(r['srcR']))
        m.tl = [fnum(r[f'tl{k}']) for k in range(4)]; m.tr = [fnum(r[f'tr{k}']) for k in range(4)]; m.w = fnum(r['W']); m.proc_ms = 0.0
        inputs.append([i, m.frame, 1, m.src_l, m.src_r, *m.tl, *m.tr, m.w, m.header.stamp.sec, m.header.stamp.nanosec, NAN, NAN, NAN])
        n.pub.publish(m)
        if (i + 1) % 500 == 0: print(f'  {i + 1}/{len(rows)}  ({time.monotonic() - t0:.0f} s)', flush=True)
    end = time.monotonic() + a.tail
    while time.monotonic() < end: rclpy.spin_once(n, timeout_sec=0.02)
    cap.stop = True; cap.join(1.0)
    W = lambda name, hdr, data: csv.writer(open(os.path.join(a.out, name), 'w', newline='')).writerows([hdr] + data)
    W('can.csv', ['t_s', 'can_id', 'len', 'flags'] + [f'b{k}' for k in range(32)], cap.rows)
    W('can_tx.csv', ['t_s', 'count', 'frame', 'req', 'fresh'], n.dbg)
    W('post.csv', ['sec', 'nsec', 'valid', 'frame'] + [f'left{k}' for k in range(4)] + [f'right{k}' for k in range(4)] +
      ['status_l', 'status_r', 'score_l', 'score_r', 'dt'] + [f'center{k}' for k in range(4)] + ['center_state', 'center_score', 'center_valid'] +
      [f'path{k}' for k in range(4)] + [f'path_raw{k}' for k in range(4)] + ['path_state', 'path_age', 'path_xmax', 'path_valid', 'path_cat', 'slewed', 'c0lim', 'status', 'proc_ms'], n.posts)
    W('inputs.csv', ['idx', 'frame', 'valid_in', 'srcL', 'srcR'] + [f'tl{k}' for k in range(4)] + [f'tr{k}' for k in range(4)] + ['W', 'sec', 'nsec', 'exp_speed', 'exp_yaw', 'exp_dt'], inputs)
    print(f'보냄 /lane/state {len(rows)}개 | 받음 /lane/post {len(n.posts)}개 · /lane/can_tx {len(n.dbg)}개 · CAN 0x{a.can_id:03X} {len(cap.rows)}개 ({a.iface}) | {time.monotonic() - t0:.0f} s')
    rclpy.shutdown()

if __name__ == '__main__':
    main()
