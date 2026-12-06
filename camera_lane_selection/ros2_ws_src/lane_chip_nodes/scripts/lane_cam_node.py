#!/usr/bin/env python3
"""노드0(실시간) lane_cam_node: OAK 카메라 센서(CAM_A) 영상을 hz(기본 5 Hz)마다 한 장씩 칩의 A-YOLOM 차선 모델에 넣고,
칩이 추론한 차선 확률맵을 /lane/prob (lane_msgs/LaneProb 384x672, seq = 프레임 번호) 로, 그 카메라 영상을 /lane/cam_image (sensor_msgs/Image bgr8,
header.frame_id = 'cam:<프레임 번호>') 로 발행한다.
- 칩·카메라는 ~/Desktop/ayolom_result/python/chip_replay.py 를 수정 없이 사용 (open(live=True) · _prep · _back · 큐).
  카메라는 블롭 입력 크기(672x384)로 바로 나오므로 letterbox 는 그대로 통과.
- 프레임 번호: 1 부터 hz 마다 1씩 (카메라 프레임이 없거나 칩이 밀려 버린 틱도 번호를 씀) → 뒤 노드의 '프레임 차이 × 0.2 s' 와 실제 시간이 맞음.
- 칩 왕복 약 300 ms → 결과를 기다리지 않고 다음 장을 넣음 (동시 max_inflight 장, 기본 4). 넘치면 그 틱은 버림.
- save_dir 를 주면 칩에 넣은 카메라 영상을 <save_dir>/<프레임 번호 6자리>.jpg 로 저장 (나중에 영상·검증용).
- duration_s > 0 이면 그 시간 뒤 촬영을 멈추고, 남은 결과를 발행한 뒤 tail_s 초 뒤 chip.csv 를 쓰고 끝냄 (0 = Ctrl+C 까지).
- 2026-11-29 infer:=chip (기본, 칩 안 블롭) | pc (카메라 영상만 칩에서 받고 차선 확률은 이 PC CPU 에서 OpenCV DNN + ONNX(pc_onnx) 로 추론).
  pc 모드 전처리(letterbox)·후처리(_back·sigmoid·uint16 반올림)·발행 형식은 칩과 같음. ONNX 입력은 RGB 0~1 (블롭은 안에서 BGR→RGB·/255).
  pc 모드도 카메라는 chip_replay.open(live=True) 그대로 엶 (검증된 경로; 칩 신경망은 올라가지만 쓰지 않음).
파라미터: hz, cam_fps, ip, max_inflight, duration_s, save_dir, log_csv, tail_s, chip_module_dir, pause_file (있으면 발행 멈춤), infer, pc_onnx, pc_threads
사용: ros2 run lane_chip_nodes lane_cam_node.py --ros-args -p duration_s:=60.0 -p save_dir:=/경로/cam -p log_csv:=/경로/chip.csv"""
import array, collections, csv, os, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import cv2
import rclpy
from rclpy.node import Node
from lane_msgs.msg import LaneProb
from sensor_msgs.msg import Image
from rcl_interfaces.msg import ParameterDescriptor
DYN = ParameterDescriptor(dynamic_typing=True)


class LaneCamNode(Node):
    def __init__(s):
        super().__init__('lane_cam_node')
        home = os.path.expanduser('~')
        s.hz = float(s.declare_parameter('hz', 5.0, DYN).value); s.cam_fps = float(s.declare_parameter('cam_fps', 10.0, DYN).value)
        s.ip = s.declare_parameter('ip', '169.254.1.222').value; s.max_inflight = int(s.declare_parameter('max_inflight', 4).value)
        s.duration = float(s.declare_parameter('duration_s', 0.0, DYN).value); s.save_dir = s.declare_parameter('save_dir', '').value
        s.log_csv = s.declare_parameter('log_csv', '').value; s.tail_s = float(s.declare_parameter('tail_s', 3.0, DYN).value)
        mod_dir = s.declare_parameter('chip_module_dir', home + '/Desktop/ayolom_result/python').value
        s.trigger = s.declare_parameter('trigger', 'timer').value                       # 2026-11-29: 'timer' = hz 마다 최신 장 (예전) · 'camera' = 카메라 프레임이 들어오는 즉시 칩에 넣음 (cam_fps 가 처리 주기)
        s.seq0 = None; s.n_skip = 0; s.resumed = False
        s.pause_file = s.declare_parameter('pause_file', '').value; s.paused = False   # 2026-11-29: 이 파일이 있으면 카메라·칩은 켠 채 발행만 멈춤 (run_live.sh stop/start)
        s.infer = str(s.declare_parameter('infer', 'chip').value).lower()          # 2026-11-29: chip | pc
        if s.infer not in ('chip', 'pc'): raise SystemExit(f'infer 는 chip 또는 pc (받은 값 {s.infer})')
        s.pc_onnx = os.path.expanduser(s.declare_parameter('pc_onnx', home + '/models/a_yolom_n_cam01_ft1_672x384_lane_deliver/a_yolom_n_cam01_ft1_672x384_lane_only_672x384.onnx').value)
        s.pc_engine = str(s.declare_parameter('pc_engine', 'openvino').value).lower()   # 2026-12-02 openvino (기본, 약 20 ms) | opencv (예전, 약 55 ms)
        s.pc_threads = int(s.declare_parameter('pc_threads', 0).value)                # 0 = OpenCV 기본
        s.net = None
        if s.infer == 'pc':                                                              # 칩·카메라 열기 전에 모델부터 확인 (파일 없으면 카메라 안 켬)
            if not os.path.isfile(s.pc_onnx): raise SystemExit(f'pc 추론 ONNX 없음: {s.pc_onnx}')
            sys.path.insert(0, mod_dir); import pc_infer                                # 2026-12-02 엔진 선택 (~/Desktop/ayolom_result/python/pc_infer.py)
            s.pc_run, s.pc_desc = pc_infer.make_runner(s.pc_onnx, s.pc_engine, s.pc_threads)
            s.pool = ThreadPoolExecutor(max_workers=1)                                   # 한 장씩 순서대로 (칩 입력 큐처럼 결과 기다리지 않고 다음 틱 진행)
        sys.path.insert(0, mod_dir)
        import chip_replay as cr
        import depthai as dai
        s.cr, s.dai = cr, dai
        if s.save_dir: os.makedirs(s.save_dir, exist_ok=True)
        t = time.time(); info = cr.open(ip=s.ip, live=True, fps=s.cam_fps)
        s.get_logger().info(f'칩·카메라 연결 {info["device_id"]} ({s.ip}), 블롭 {info["blob"]} SHAVE {info["shaves"]}, 입력 {info["input"]}, 카메라 {s.cam_fps:g} fps, 여는 데 {time.time() - t:.1f} s')
        s.q_in, s.q_out, s.q_cam = cr._S['in_q'], cr._S['out_q'], cr._S['cam_q']
        t = time.time()
        if s.infer == 'chip':
            for _ in range(2): cr.infer_live(timeout_s=10)             # 워밍업 (첫 추론이 느림)
            s.get_logger().info(f'칩 워밍업 2회 {time.time() - t:.1f} s')
        else:
            if list(info['input']) != [672, 384]: raise SystemExit(f'pc 추론 ONNX 는 672x384 인데 카메라 입력이 {info["input"]}')
            for _ in range(2): s.pc_run(np.full((384, 672, 3), 114, np.uint8))
            s.get_logger().info(f'PC 추론 ({s.pc_desc}) {os.path.basename(s.pc_onnx)} 워밍업 2회 {time.time() - t:.1f} s')
        s.pub = s.create_publisher(LaneProb, '/lane/prob', 10); s.pub_img = s.create_publisher(Image, '/lane/cam_image', 10)
        s.pending = collections.deque(); s.frame = 0; s.rows = []; s.n_drop = 0; s.n_nocam = 0; s.n_pub = 0; s.seq_bad = 0
        s.stop_cap = False; s.done_t = None; s.t0 = time.monotonic()
        s.create_timer(1.0 / s.hz, s.capture); s.create_timer(0.005, s.poll)
        s.get_logger().info(f'lane_cam_node 시작: 카메라 → ' + ('칩 추론 ' if s.infer == 'chip' else 'PC 추론 ') + (f'카메라 프레임마다 ({s.cam_fps:g} fps, 들어오는 즉시)' if s.trigger == 'camera' else f'{s.hz:g} Hz') + f' (동시 최대 {s.max_inflight}장) → /lane/prob · /lane/cam_image'
                            + (f', {s.duration:g} s 뒤 끝' if s.duration > 0 else ', Ctrl+C 로 끝'))

    def capture(s):                                                     # trigger=timer: hz 마다 가장 최근 카메라 장
        if s.trigger == 'camera' or s.stop_cap: return
        if s.pause_file and os.path.exists(s.pause_file):
            s.q_cam.tryGetAll()                                          # 쌓인 카메라 프레임 버림 → 다시 시작하면 최신 영상부터
            if not s.paused: s.paused = True; s.get_logger().info(f'멈춤 (카메라·칩은 켜 둠, 프레임 {s.frame}까지 발행)')
            return
        if s.paused: s.paused = False; s.get_logger().info(f'다시 시작 (프레임 {s.frame + 1}부터)')
        if s.duration > 0 and time.monotonic() - s.t0 >= s.duration:
            s.stop_cap = True; s.get_logger().info(f'{s.duration:g} s 지나 촬영 멈춤 (프레임 {s.frame}), 남은 결과 기다림'); return
        s.frame += 1; frame = s.frame
        t_cap = time.monotonic(); stamp = s.get_clock().now().to_msg()
        msgs = s.q_cam.tryGetAll()
        if not msgs:
            s.n_nocam += 1; s.rows.append([frame, t_cap - s.t0, '', '', len(s.pending), 2, '']); return     # 2 = 카메라 프레임 없음
        s.feed(msgs[-1], frame, t_cap, stamp)

    def cam_poll(s):                                                    # trigger=camera: 새 카메라 장이 오면 바로 (poll 5 ms 마다 확인)
        if s.stop_cap: return
        if s.duration > 0 and time.monotonic() - s.t0 >= s.duration:
            s.stop_cap = True; s.get_logger().info(f'{s.duration:g} s 지나 촬영 멈춤 (프레임 {s.frame}), 남은 결과 기다림'); return
        msgs = s.q_cam.tryGetAll()
        if s.pause_file and os.path.exists(s.pause_file):                # 멈춤: 받은 장은 버림
            if not s.paused: s.paused = True; s.get_logger().info(f'멈춤 (카메라·칩은 켜 둠, 프레임 {s.frame}까지 발행)')
            return
        if s.paused: s.paused = False; s.resumed = True; s.get_logger().info('다시 시작 (다음 카메라 장부터)')
        if not msgs: return
        t_cap = time.monotonic(); stamp = s.get_clock().now().to_msg()
        cam = msgs[-1]; cseq = int(cam.getSequenceNum())
        if s.seq0 is None: s.seq0 = cseq - 1                             # 프레임 번호 = 카메라 순번 차이 (카메라가 장을 빠뜨리면 번호도 건너뜀 → 뒤 노드 '번호 차 × 0.2 s' 가 실제 시간과 맞음)
        frame = cseq - s.seq0
        if frame <= s.frame: return
        if s.resumed: s.resumed = False
        else: s.n_skip += frame - s.frame - 1                              # 처리 못 하고 지나간 카메라 장 (멈춤 구간 제외)
        s.frame = frame
        s.feed(cam, frame, t_cap, stamp)

    def feed(s, cam, frame, t_cap, stamp):
        if len(s.pending) >= s.max_inflight:
            s.n_drop += 1; s.rows.append([frame, t_cap - s.t0, '', '', len(s.pending), 1, int(cam.getSequenceNum())]); return   # 1 = 칩 밀림
        img = cam.getCvFrame()
        canvas, info = s.cr._prep(img, 'letterbox', -1)
        if s.infer == 'pc':
            s.pending.append((frame, info, t_cap, stamp, img, int(cam.getSequenceNum()), s.pool.submit(s.pc_run, canvas))); return
        f = s.dai.ImgFrame(); f.setCvFrame(canvas, s.dai.ImgFrame.Type.BGR888p); f.setSequenceNum(frame)
        s.q_in.send(f); s.pending.append((frame, info, t_cap, stamp, img, int(cam.getSequenceNum()), None))

    def _pc_run_old_opencv(s, canvas):                                  # 2026-12-02 미사용 (pc_infer.make_runner 로 바뀜)                                              # BGR 캔버스 672x384 → lane (2,384,672) 로짓 (칩 getTensor('lane')[0] 과 같은 모양)
        s.net.setInput(cv2.dnn.blobFromImage(canvas, 1.0 / 255.0, swapRB=True))
        return np.asarray(s.net.forward('lane'), np.float32)[0]

    def poll(s):
        if s.trigger == 'camera': s.cam_poll()
        while s.pending:
            if s.infer == 'pc':
                if not s.pending[0][6].done(): break
                frame, info, t_cap, stamp, img, cseq, fut = s.pending.popleft()
                lane = fut.result()
            else:
                msg = s.q_out.tryGet()
                if msg is None: break
                frame, info, t_cap, stamp, img, cseq, _ = s.pending.popleft()
                if int(msg.getSequenceNum()) != frame: s.seq_bad += 1
                lane = np.asarray(msg.getTensor('lane', dequantize=True), np.float32)[0]
            d = s.cr._back(lane[1] - lane[0], info)
            p16 = np.round(1.0 / (1.0 + np.exp(-np.clip(d, -50, 50))) * 65535).astype(np.uint16)
            prob = p16.astype(np.float32) / 65535.0
            m = LaneProb(); m.header.stamp = stamp; m.header.frame_id = 'camera'; m.seq = frame   # 2026-12-02 확률맵을 영상보다 먼저 발행 (제어에 쓰는 값이 기다리지 않게)
            m.height, m.width = prob.shape; m.prob = array.array('f', np.ascontiguousarray(prob).tobytes())
            s.pub.publish(m); s.n_pub += 1
            im = Image(); im.header.stamp = stamp; im.header.frame_id = f'cam:{frame}'; im.height, im.width = img.shape[:2]
            im.encoding = 'bgr8'; im.step = img.shape[1] * 3; im.data = array.array('B', np.ascontiguousarray(img).tobytes()); s.pub_img.publish(im)   # 2026-12-02 bytes 대신 array('B'): 메시지 만들기 42 ms → 0.4 ms
            if s.save_dir: cv2.imwrite(os.path.join(s.save_dir, f'{frame:06d}.jpg'), img, [cv2.IMWRITE_JPEG_QUALITY, 92])
            t_out = time.monotonic(); s.rows.append([frame, t_cap - s.t0, t_out - s.t0, (t_out - t_cap) * 1000, len(s.pending), 0, cseq])
            if s.n_pub % 50 == 0:
                s.get_logger().info(f'{s.n_pub} 발행 (프레임 {frame}, 버림 {s.n_drop}, 카메라 없음 {s.n_nocam}, 지연 {(t_out - t_cap) * 1000:.0f} ms)')
        if s.stop_cap and not s.pending:
            if s.done_t is None: s.done_t = time.monotonic()
            elif time.monotonic() - s.done_t > s.tail_s: s.finish()

    def finish(s):
        lat = np.array([r[3] for r in s.rows if r[5] == 0], float)
        s.get_logger().info(f'끝 ({s.infer} 추론): 프레임 {s.frame} · 발행 {s.n_pub} · 칩 밀려 버림 {s.n_drop} · 카메라 없음 {s.n_nocam} · 지나간 카메라 장 {s.n_skip} · 칩 순번 불일치 {s.seq_bad}'
                            + (f' · 지연 중앙값 {np.median(lat):.0f} ms (최대 {lat.max():.0f})' if lat.size else ''))
        s.write_csv(); raise SystemExit

    def write_csv(s):
        if not s.log_csv: return
        os.makedirs(os.path.dirname(os.path.abspath(s.log_csv)), exist_ok=True)
        with open(s.log_csv, 'w', newline='') as fh:
            w = csv.writer(fh); w.writerow(['frame', 't_capture_s', 't_publish_s', 'latency_ms', 'inflight', 'dropped', 'cam_seq']); w.writerows(s.rows)


def main():
    import signal
    rclpy.init()
    signal.signal(signal.SIGTERM, lambda *a: (_ for _ in ()).throw(SystemExit()))   # SIGTERM 으로 꺼져도 chip.csv 저장
    n = LaneCamNode()
    try: rclpy.spin(n)
    except (SystemExit, KeyboardInterrupt): pass
    finally:
        try: n.write_csv()
        except Exception: pass
        try: n.cr.close()
        except Exception: pass
        n.destroy_node()
        if rclpy.ok(): rclpy.shutdown()


if __name__ == '__main__':
    main()
