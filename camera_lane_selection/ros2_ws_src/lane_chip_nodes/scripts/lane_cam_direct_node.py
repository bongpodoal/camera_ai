#!/usr/bin/env python3
"""노드0(실시간, 칩 직결) lane_cam_direct_node: OAK 카메라(CAM_A) → 칩 안에서 바로 A-YOLOM 차선 모델 (호스트 왕복 없음)
lane_cam_node 와 다른 점: 카메라 영상을 호스트로 받았다가 다시 칩 입력 큐로 보내지 않는다. 칩 안에서 Camera → NeuralNetwork 를 직접 연결하고
호스트는 결과(lane 로짓)와 passthrough(신경망에 실제로 들어간 672x384 BGR 프레임)만 받는다.
발행은 lane_cam_node 와 같다: /lane/prob (LaneProb 384x672, seq = 프레임 번호) · /lane/cam_image (bgr8, frame_id 'cam:<프레임 번호>').
- 프레임 번호 = 카메라 순번 - 첫 순번 + 1 (카메라 hz 로 찍으므로 번호 차이 × 1/hz = 실제 시간, 뒤 노드의 '프레임 차이 × 0.2 s' 와 맞음)
- 신경망 입력 큐 = 크기 1 비차단 (칩이 밀리면 오래된 프레임을 버리고 최신 것만 추론 → 지연이 쌓이지 않음). 버려진 번호는 chip.csv 에 dropped=1
- 이 카메라 본체(194430107143387E00)는 카메라+신경망에서 추론 스레드 기본값(2)이면 크래시한 적이 있어 nn_threads 기본 1
- 칩이 카메라 영상을 672x384 로 만드는 방식은 resize_mode (기본 CROP = lane_cam_node 의 requestOutput((672,384)) 기본과 같음)
- 시작은 GO=시작 환경변수가 있어야 함 (없으면 칩을 열지 않고 끝남)
- 2026-12-01 rgb:=false (run_live INFER=direct 기본): passthrough 출력 큐를 아예 만들지 않음 → 칩에서 RGB 를 안 보냄, /lane/cam_image 발행 없음.
  PC 는 lane 텐서만 받아 /lane/prob 발행 → 후처리(cand·state·post)·CAN 은 PC 에서 그대로. rgb:=true 면 예전처럼 영상도 받음 (비교용).
- 2026-12-01 pause_file: 있으면 칩은 켠 채 발행만 멈춤 (run_live.sh stop/start). 결과 큐는 계속 비움.
파라미터: hz, ip, nn_threads, resize_mode, duration_s, save_dir, log_csv, tail_s, blob, chip_module_dir, rgb, pause_file
사용: GO=시작 ros2 run lane_chip_nodes lane_cam_direct_node.py --ros-args -p save_dir:=/경로/cam -p log_csv:=/경로/chip.csv"""
import array, csv, os, sys, time
from pathlib import Path
import numpy as np
import cv2
import rclpy
from rclpy.node import Node
from lane_msgs.msg import LaneProb
from sensor_msgs.msg import Image
from rcl_interfaces.msg import ParameterDescriptor
DYN = ParameterDescriptor(dynamic_typing=True)


class LaneCamDirectNode(Node):
    def __init__(s):
        super().__init__('lane_cam_direct_node')
        home = os.path.expanduser('~')
        s.hz = float(s.declare_parameter('hz', 5.0, DYN).value)
        s.ip = s.declare_parameter('ip', '169.254.1.222').value
        s.nn_threads = int(s.declare_parameter('nn_threads', 1).value)
        s.resize_mode = s.declare_parameter('resize_mode', 'CROP').value
        s.duration = float(s.declare_parameter('duration_s', 0.0, DYN).value); s.save_dir = s.declare_parameter('save_dir', '').value
        s.log_csv = s.declare_parameter('log_csv', '').value; s.tail_s = float(s.declare_parameter('tail_s', 1.0, DYN).value)
        s.rgb = bool(s.declare_parameter('rgb', True).value)
        s.pause_file = s.declare_parameter('pause_file', '').value; s.paused = False
        mod_dir = s.declare_parameter('chip_module_dir', home + '/Desktop/ayolom_result/python').value
        sys.path.insert(0, mod_dir)
        import chip_replay as cr                                    # 블롭 → NNArchive 감싸기만 빌려 씀 (수정 없음)
        import depthai as dai
        s.dai = dai
        blob = Path(s.declare_parameter('blob', cr.DEFAULT_BLOB).value).expanduser()
        if s.save_dir: os.makedirs(s.save_dir, exist_ok=True)
        dims = next(iter(dai.OpenVINO.Blob(str(blob)).networkInputs.values())).dims; cr.W, cr.H = int(dims[0]), int(dims[1])
        arc, b = cr._wrap_blob(blob)
        t = time.time()
        s.device = dai.Device(dai.DeviceInfo(str(s.ip)))
        s.pipeline = dai.Pipeline(s.device)
        cam = s.pipeline.create(dai.node.Camera).build(dai.CameraBoardSocket.CAM_A)
        s.net = s.pipeline.create(dai.node.NeuralNetwork).build(cam, dai.NNArchive(str(arc)), fps=s.hz, resizeMode=getattr(dai.ImgResizeMode, s.resize_mode))
        if s.nn_threads > 0: s.net.setNumInferenceThreads(s.nn_threads)
        s.net.input.setBlocking(False); s.net.input.setMaxSize(1)   # 최신 프레임만
        s.q_out = s.net.out.createOutputQueue(maxSize=8, blocking=False)
        s.q_pt = s.net.passthrough.createOutputQueue(maxSize=8, blocking=False) if s.rgb else None   # 만들면 안 읽을 때 장치가 끊김 → 항상 읽음. rgb=false 면 아예 안 만듦 (칩이 RGB 를 안 보냄)
        s.pipeline.start()
        s.get_logger().info(f'칩·카메라 직결 연결 {s.device.getDeviceId()} ({s.ip}), 블롭 {blob.name} SHAVE {int(b.numShaves)}, 입력 {cr.W}x{cr.H}, '
                            f'카메라 {s.hz:g} fps, 추론 스레드 {s.nn_threads or "기본"}, {s.resize_mode}, RGB {"받음" if s.rgb else "안 받음"}, 여는 데 {time.time() - t:.1f} s')
        s.pub = s.create_publisher(LaneProb, '/lane/prob', 10); s.pub_img = s.create_publisher(Image, '/lane/cam_image', 10) if s.rgb else None
        s.tensors = {}; s.frames = {}; s.seq0 = None; s.last_seq = None
        s.rows = []; s.n_drop = 0; s.n_pub = 0; s.n_noimg = 0; s.t0 = time.monotonic(); s.stop_cap = False; s.done_t = None
        s.create_timer(0.005, s.poll)
        s.get_logger().info('lane_cam_direct_node 시작: 카메라 → 칩 신경망(직결) → /lane/prob' + (' · /lane/cam_image' if s.rgb else ' (RGB 없음)')
                            + (f', {s.duration:g} s 뒤 끝' if s.duration > 0 else ', Ctrl+C 로 끝'))

    def poll(s):
        dai = s.dai
        if not s.stop_cap and s.duration > 0 and time.monotonic() - s.t0 >= s.duration:
            s.stop_cap = True; s.get_logger().info(f'{s.duration:g} s 지나 멈춤 (발행 {s.n_pub})')
        for m in s.q_out.tryGetAll(): s.tensors[int(m.getSequenceNum())] = m
        if s.q_pt is not None:
            for f in s.q_pt.tryGetAll(): s.frames[int(f.getSequenceNum())] = f
        if s.pause_file and os.path.exists(s.pause_file):                # 멈춤: 받은 결과는 버림 (큐는 계속 비움)
            if not s.paused: s.paused = True; s.get_logger().info(f'멈춤 (칩은 켜 둠, 발행 {s.n_pub})')
            s.tensors.clear(); s.frames.clear(); s.last_seq = None; return
        if s.paused: s.paused = False; s.get_logger().info('다시 시작')
        for seq in sorted(s.tensors):
            fr = s.frames.pop(seq, None)
            if s.rgb and fr is None and len(s.tensors) <= 4: break   # passthrough 가 곧 옴 → 기다림 (같은 seq 로 짝)
            msg = s.tensors.pop(seq)
            if s.stop_cap: continue
            if s.seq0 is None: s.seq0 = seq
            if s.last_seq is not None and seq <= s.last_seq: continue
            if s.last_seq is not None:
                for g in range(s.last_seq + 1, seq):                 # 칩이 밀려 신경망 입력 큐에서 버려진 카메라 프레임
                    s.n_drop += 1; s.rows.append([g - s.seq0 + 1, '', '', '', 0, 1, g])
            s.last_seq = seq; frame = seq - s.seq0 + 1
            lat_ms = (dai.Clock.now() - msg.getTimestamp()).total_seconds() * 1000.0   # 촬영 → 호스트 수신 (호스트 동기 시계)
            stamp = (s.get_clock().now() - rclpy.duration.Duration(nanoseconds=int(lat_ms * 1e6))).to_msg()   # 촬영 시각
            lane = np.asarray(msg.getTensor('lane', dequantize=True), np.float32)[0]
            d = lane[1] - lane[0]                                     # 칩 입력이 곧 672x384 라 되돌리기(letterbox) 없음
            p16 = np.round(1.0 / (1.0 + np.exp(-np.clip(d, -50, 50))) * 65535).astype(np.uint16)
            prob = p16.astype(np.float32) / 65535.0
            m = LaneProb(); m.header.stamp = stamp; m.header.frame_id = 'camera'; m.seq = frame   # 2026-12-02 확률맵을 영상보다 먼저 발행
            m.height, m.width = prob.shape; m.prob = array.array('f', np.ascontiguousarray(prob).tobytes())
            s.pub.publish(m); s.n_pub += 1
            if fr is not None:
                img = fr.getCvFrame()
                im = Image(); im.header.stamp = stamp; im.header.frame_id = f'cam:{frame}'; im.height, im.width = img.shape[:2]
                im.encoding = 'bgr8'; im.step = img.shape[1] * 3; im.data = array.array('B', np.ascontiguousarray(img).tobytes()); s.pub_img.publish(im)   # 2026-12-02 bytes 대신 array('B'): 메시지 만들기 42 ms → 0.4 ms
                if s.save_dir: cv2.imwrite(os.path.join(s.save_dir, f'{frame:06d}.jpg'), img, [cv2.IMWRITE_JPEG_QUALITY, 92])
            elif s.rgb:
                s.n_noimg += 1
            t_out = time.monotonic(); s.rows.append([frame, t_out - s.t0 - lat_ms / 1000.0, t_out - s.t0, lat_ms, 0, 0, seq])
            if s.n_pub % 50 == 0:
                s.get_logger().info(f'{s.n_pub} 발행 (프레임 {frame}, 칩 밀려 버림 {s.n_drop}, 영상 없음 {s.n_noimg}, 지연 {lat_ms:.0f} ms)')
        if s.stop_cap:
            if s.done_t is None: s.done_t = time.monotonic()
            elif time.monotonic() - s.done_t > s.tail_s: s.finish()

    def finish(s):
        lat = np.array([r[3] for r in s.rows if r[5] == 0], float)
        s.get_logger().info(f'끝: 프레임 {s.last_seq - s.seq0 + 1 if s.seq0 is not None else 0} · 발행 {s.n_pub} · 칩 밀려 버림 {s.n_drop} · 영상 없음 {s.n_noimg}'
                            + (f' · 지연 중앙값 {np.median(lat):.0f} ms (최대 {lat.max():.0f})' if lat.size else ''))
        s.write_csv(); raise SystemExit

    def write_csv(s):
        if not s.log_csv: return
        os.makedirs(os.path.dirname(os.path.abspath(s.log_csv)), exist_ok=True)
        with open(s.log_csv, 'w', newline='') as fh:
            w = csv.writer(fh); w.writerow(['frame', 't_capture_s', 't_publish_s', 'latency_ms', 'inflight', 'dropped', 'cam_seq']); w.writerows(s.rows)

    def close(s):
        try: s.pipeline.stop()
        except Exception: pass
        try: s.device.close()
        except Exception: pass


def main():
    if os.environ.get('GO') != '시작':
        print('GO=시작 이 없어 칩을 열지 않고 끝냄 (lane_cam_direct_node)'); return
    import signal
    rclpy.init()
    signal.signal(signal.SIGTERM, lambda *a: (_ for _ in ()).throw(SystemExit()))
    n = LaneCamDirectNode()
    try: rclpy.spin(n)
    except (SystemExit, KeyboardInterrupt): pass
    finally:
        try: n.write_csv()
        except Exception: pass
        n.close(); n.destroy_node()
        if rclpy.ok(): rclpy.shutdown()


if __name__ == '__main__':
    main()
