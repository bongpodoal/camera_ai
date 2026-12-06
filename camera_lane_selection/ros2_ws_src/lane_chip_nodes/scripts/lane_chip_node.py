#!/usr/bin/env python3
"""노드0 lane_chip_node: 저장된 RGB 영상(번호 순 PNG, 672x384)을 카메라(OAK) 칩에 촬영하듯 hz(기본 5 Hz) 간격으로 넣고,
칩이 추론한 차선 확률맵을 /lane/prob (lane_msgs/LaneProb: 384x672 float32 행 우선 0~1, seq = 프레임 번호) 로 발행한다.
- 칩 추론은 ~/Desktop/ayolom_result/python/chip_replay.py 를 수정 없이 사용 (open · _prep(letterbox) · _back · 큐).
- 칩 한 장 왕복이 약 300 ms 라, 결과를 기다리지 않고 다음 사진을 넣는다(동시 max_inflight 장, 기본 4; 3장이면 약 7 fps 처리 가능). 시작 전 워밍업 2회.
  칩 안에 이미 max_inflight 장이 있으면 그 프레임은 버린다(카메라가 처리 못 한 프레임을 버리는 것과 같음) → 로그에 dropped 로 남김.
- 결과는 칩 출력 큐 순서(FIFO)로 짝을 맞추고, 칩이 돌려준 순번(getSequenceNum)으로 다시 확인한다.
- 발행 확률맵 = chip_replay 와 같은 계산 (sigmoid(ch1-ch0) → uint16 반올림 → /65535). 기존 MATLAB 칩 경로(p16/65535)와 같은 값.
- 끝: 마지막 프레임 결과까지 발행하고 tail_s 초 뒤 로그(CSV)를 쓰고 종료.
- publish_image(기본 true): 칩에 넣은 RGB 를 /lane/cam_image (sensor_msgs/Image bgr8, frame_id 'cam:<프레임 번호>') 로도 발행 (실시간 화면 lane_live_viewer 용, 2026-11-27).
- loop(기본 false): 끝까지 넣으면 처음 RGB 부터 다시 (시간 제한 없이, Ctrl+C 까지). 프레임 번호는 계속 증가 (= RGB 번호 + 바퀴 × 개수) → 뒤 노드의
  '프레임 차이 × 0.2 s' 가 깨지지 않음. RGB 번호 = start + (프레임 − start) mod 개수. chip.csv 에 rgb 열.
파라미터: rgb_dir, start, end, hz, ip, max_inflight, chip_module_dir, log_csv, tail_s, publish_image, loop
사용: ros2 run lane_chip_nodes lane_chip_node.py --ros-args -p start:=2502 -p end:=7007 -p log_csv:=/경로/chip.csv"""
import array, collections, csv, glob, os, re, sys, time
import numpy as np
import cv2
import rclpy
from rclpy.node import Node
from lane_msgs.msg import LaneProb
from sensor_msgs.msg import Image
from rcl_interfaces.msg import ParameterDescriptor
DYN = ParameterDescriptor(dynamic_typing=True)          # 5 와 5.0 둘 다 받게


class LaneChipNode(Node):
    def __init__(s):
        super().__init__('lane_chip_node')
        home = os.path.expanduser('~')
        s.rgb_dir = s.declare_parameter('rgb_dir', home + '/Desktop/ayolom_matlab/RGB').value
        s.f0 = int(s.declare_parameter('start', 2502).value); s.f1 = int(s.declare_parameter('end', 7007).value)
        s.hz = float(s.declare_parameter('hz', 5.0, DYN).value); s.ip = s.declare_parameter('ip', '169.254.1.222').value
        s.max_inflight = int(s.declare_parameter('max_inflight', 4).value)
        mod_dir = s.declare_parameter('chip_module_dir', home + '/Desktop/ayolom_result/python').value
        s.log_csv = s.declare_parameter('log_csv', '').value; s.tail_s = float(s.declare_parameter('tail_s', 3.0, DYN).value)
        s.nn_threads = int(s.declare_parameter('nn_threads', 0).value)   # 2026-12-02 칩 추론 스레드 (0 = 기본값, 기존과 같음)
        s.nce_per_thread = int(s.declare_parameter('nce_per_thread', 0).value)   # 2026-12-02 스레드당 NCE (0 = 기본값, 기존과 같음)
        s.blob = s.declare_parameter('blob', '').value   # 2026-12-02 칩 블롭 경로 ('' = chip_replay 기본 6 SHAVE, 기존과 같음)
        s.infer = str(s.declare_parameter('infer', 'chip').value).lower()   # 2026-12-02 chip (기본, 기존과 같음) | pc (저장 RGB 를 이 PC CPU 에서 추론, 시험용)
        s.pc_engine = str(s.declare_parameter('pc_engine', 'openvino').value).lower()
        s.pc_onnx = os.path.expanduser(s.declare_parameter('pc_onnx', home + '/models/a_yolom_n_cam01_ft1_672x384_lane_deliver/a_yolom_n_cam01_ft1_672x384_lane_only_672x384.onnx').value)
        s.pub_image = bool(s.declare_parameter('publish_image', True).value); s.loop = bool(s.declare_parameter('loop', False).value)
        s.lap = 0; s.csv_done = False
        sys.path.insert(0, mod_dir)
        import chip_replay as cr                                      # 수정 없이 사용
        import depthai as dai
        s.cr, s.dai = cr, dai
        files = glob.glob(os.path.join(s.rgb_dir, '*.png'))
        items = sorted((int(re.findall(r'\d+', os.path.basename(f))[-1]), f) for f in files if not os.path.basename(f).startswith('._'))
        s.items = [(n, f) for n, f in items if s.f0 <= n <= s.f1]
        if not s.items: raise RuntimeError(f'RGB 사진 없음: {s.rgb_dir} ({s.f0}~{s.f1})')
        if s.infer == 'pc': s._init_pc(cr); return
        t = time.time(); info = cr.open(**({'blob': s.blob} if s.blob else {}), ip=s.ip, nn_threads=(s.nn_threads or None), nce_per_thread=(s.nce_per_thread or None))
        s.get_logger().info(f'칩 연결 {info["device_id"]} ({s.ip}), 블롭 {info["blob"]} SHAVE {info["shaves"]}, 입력 {info["input"]}, 추론 스레드 {s.nn_threads or "기본"}, 스레드당 NCE {s.nce_per_thread or "기본"}, 여는 데 {time.time() - t:.1f} s')
        s.q_in, s.q_out = cr._S['in_q'], cr._S['out_q']
        try: s.get_logger().info(f'적용 확인: 칩 NeuralNetwork getNumInferenceThreads = {cr._S["pipeline"].getAllNodes()[0].getNumInferenceThreads() if hasattr(cr._S["pipeline"], "getAllNodes") else "?"} (NCE 는 읽는 함수 없음)')
        except Exception as e: s.get_logger().info(f'적용 확인 실패: {e}')
        t = time.time(); [cr.infer(s.items[0][1]) for _ in range(2)]          # 워밍업: 첫 추론이 느려(약 0.7~0.8 s) 시작 직후 프레임이 버려지지 않게
        s.get_logger().info(f'칩 워밍업 2회 {time.time() - t:.1f} s')
        s.pub = s.create_publisher(LaneProb, '/lane/prob', 10); s.pub_img = s.create_publisher(Image, '/lane/cam_image', 10)
        s.pending = collections.deque(); s.idx = 0; s.rows = []; s.n_drop = 0; s.n_pub = 0; s.done_t = None; s.seq_bad = 0
        s.t0 = time.monotonic()
        s.create_timer(1.0 / s.hz, s.capture)                         # "촬영": hz 마다 다음 사진을 칩에 넣음
        s.create_timer(0.005, s.poll)                                 # 칩 결과 받기
        s._start_log()

    def _init_pc(s, cr):                                              # 2026-12-02 PC 추론: 칩 안 열고 한 장씩 순서대로 (결과 기다리지 않고 다음 틱 진행)
        from concurrent.futures import ThreadPoolExecutor
        import pc_infer
        s.pc_run, desc = pc_infer.make_runner(s.pc_onnx, s.pc_engine); s.pool = ThreadPoolExecutor(max_workers=1)
        t = time.time(); img0 = cv2.imread(s.items[0][1]); [s.pc_run(cr._prep(img0, 'letterbox', -1)[0]) for _ in range(3)]
        s.get_logger().info(f'PC 추론 {desc} · {os.path.basename(s.pc_onnx)} 워밍업 3회 {time.time() - t:.2f} s')
        s.pub = s.create_publisher(LaneProb, '/lane/prob', 10); s.pub_img = s.create_publisher(Image, '/lane/cam_image', 10)
        s.pending = collections.deque(); s.idx = 0; s.rows = []; s.n_drop = 0; s.n_pub = 0; s.done_t = None; s.seq_bad = 0
        s.t0 = time.monotonic(); s.create_timer(1.0 / s.hz, s.capture); s.create_timer(0.002, s.poll); s._start_log()

    def _start_log(s):
        s.get_logger().info(f'lane_chip_node 시작: RGB {len(s.items)}장 ({s.items[0][0]}~{s.items[-1][0]}) → 칩 {s.hz:g} Hz (동시 최대 {s.max_inflight}장) → 발행 /lane/prob')

    def capture(s):
        if s.idx >= len(s.items):
            if not s.loop: return
            s.idx = 0; s.lap += 1; s.get_logger().info(f'{s.lap + 1}바퀴째 시작 (RGB {s.items[0][0]}부터 다시)')
        rgb, path = s.items[s.idx]; s.idx += 1
        frame = rgb + s.lap * (s.items[-1][0] - s.items[0][0] + 1)      # 반복해도 프레임 번호는 계속 증가
        t_cap = time.monotonic(); stamp = s.get_clock().now().to_msg()
        if len(s.pending) >= s.max_inflight:                          # 칩이 밀려 있으면 이 프레임은 버림 (기본 동시 4장)
            s.n_drop += 1; s.rows.append([frame, t_cap - s.t0, '', '', len(s.pending), 1, rgb]); return
        img = cv2.imread(path, cv2.IMREAD_COLOR)
        canvas, info = s.cr._prep(img, 'letterbox', -1)
        if s.infer == 'pc': s.pending.append((frame, info, t_cap, stamp, img, rgb, s.pool.submit(s.pc_run, canvas))); return
        f = s.dai.ImgFrame(); f.setCvFrame(canvas, s.dai.ImgFrame.Type.BGR888p); f.setSequenceNum(frame)
        s.q_in.send(f); s.pending.append((frame, info, t_cap, stamp, img, rgb, None))

    def poll(s):
        while s.pending:
            if s.infer == 'pc':
                if not s.pending[0][6].done(): break
                frame, info, t_cap, stamp, img, rgb, fut = s.pending.popleft(); lane = fut.result()
            else:
                msg = s.q_out.tryGet()
                if msg is None:
                    break
                frame, info, t_cap, stamp, img, rgb, _ = s.pending.popleft()
                if int(msg.getSequenceNum()) != frame: s.seq_bad += 1
                lane = np.asarray(msg.getTensor('lane', dequantize=True), np.float32)[0]
            d = s.cr._back(lane[1] - lane[0], info)
            p16 = np.round(1.0 / (1.0 + np.exp(-np.clip(d, -50, 50))) * 65535).astype(np.uint16)
            prob = (p16.astype(np.float32) / 65535.0)
            m = LaneProb(); m.header.stamp = stamp; m.header.frame_id = 'camera'; m.seq = frame
            m.height, m.width = prob.shape; m.prob = array.array('f', np.ascontiguousarray(prob).tobytes())
            s.pub.publish(m); s.n_pub += 1
            if s.pub_image:                                           # 칩에 넣은 RGB (화면용, 확률맵과 같은 프레임 번호)
                im = Image(); im.header.stamp = stamp; im.header.frame_id = f'cam:{frame}'; im.height, im.width = img.shape[:2]
                im.encoding = 'bgr8'; im.step = img.shape[1] * 3; im.data = array.array('B', np.ascontiguousarray(img).tobytes()); s.pub_img.publish(im)   # 2026-12-02 bytes 대신 array('B'): 메시지 만들기 42 ms → 0.4 ms
            t_out = time.monotonic(); s.rows.append([frame, t_cap - s.t0, t_out - s.t0, (t_out - t_cap) * 1000, len(s.pending), 0, rgb])
            if s.n_pub % 250 == 0:
                s.get_logger().info(f'{s.n_pub} 발행 (RGB {rgb}, {s.lap + 1}바퀴째, 버림 {s.n_drop}, 지연 {(t_out - t_cap) * 1000:.0f} ms)')
        if not s.loop and s.idx >= len(s.items) and not s.pending:
            if s.done_t is None: s.done_t = time.monotonic()
            elif time.monotonic() - s.done_t > s.tail_s: s.finish()

    def finish(s):
        s.write_csv()
        try: s.cr.close()
        except Exception: pass
        raise SystemExit

    def write_csv(s):
        if s.csv_done: return
        s.csv_done = True
        lat = np.array([r[3] for r in s.rows if r[5] == 0], float)
        s.get_logger().info(f'끝: 넣은 {len(s.rows)}장 ({s.lap + 1}바퀴째) · 발행 {s.n_pub} · 버림 {s.n_drop} · 칩 순번 불일치 {s.seq_bad}'
                            + (f' · 지연 중앙값 {np.median(lat):.0f} ms (최대 {lat.max():.0f})' if lat.size else ''))
        if s.log_csv:
            os.makedirs(os.path.dirname(os.path.abspath(s.log_csv)), exist_ok=True)
            with open(s.log_csv, 'w', newline='') as fh:
                w = csv.writer(fh); w.writerow(['frame', 't_capture_s', 't_publish_s', 'latency_ms', 'inflight', 'dropped', 'rgb']); w.writerows(s.rows)


def main():
    import signal
    rclpy.init()
    signal.signal(signal.SIGTERM, lambda *a: (_ for _ in ()).throw(SystemExit()))   # SIGTERM 으로 꺼져도 chip.csv 저장
    n = LaneChipNode()
    try: rclpy.spin(n)
    except (SystemExit, KeyboardInterrupt): pass
    except Exception: pass                                            # Ctrl+C 로 rclpy 가 먼저 꺼진 경우 (ExternalShutdownException)
    finally:
        try: n.write_csv()                                            # 반복(loop) 중 멈춰도 chip.csv 저장
        except Exception: pass
        try: n.cr.close()
        except Exception: pass
        n.destroy_node()
        if rclpy.ok(): rclpy.shutdown()


if __name__ == '__main__':
    main()
