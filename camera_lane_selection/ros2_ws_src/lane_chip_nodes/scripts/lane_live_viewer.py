#!/usr/bin/env python3
"""lane_live_viewer: 실시간 화면 = 카메라 영상 + 후처리 결과 + CAN 송신·수신 (한 창, OpenCV).
구독: /lane/cam_image (lane_cam_node, frame_id 'cam:<프레임>'), /lane/post (lane_post_msgs/LanePost), /lane/can_tx (송신 노드 기록 [누적, 프레임, Request, 새 값])
CAN 수신: can0 를 따로 열어(SocketCAN) 0x320·0x321 을 받는다. 이 PC 송신 노드가 보낸 0x320 은 '버스에 실제로 나가고 ACK 받은 뒤'
          (Kvaser 전송 완료 에코) 이 소켓에 들어오므로, 화면의 0x320 수신 = 버스에 실제로 실린 값. 바이트를 풀어 CRC(03 20)·Sequence·간격 확인,
          C0~C3 로 C차선을 그리고 Pure Pursuit 조향 ref(차와 같은 식)를 계산한다. 다른 ID(AURIX 등)는 초당 개수만 (인터페이스 통계).
화면: 왼쪽 = 카메라 영상 위 좌·우 차선(H 실선 · L·V_H·V_L 점선 · X 없음, 왼쪽 파랑·오른쪽 주황) + C차선(CAN 수신 C0~C3, Request 2 초록 / 0 회색 점선) + 주시점
      오른쪽 = 위에서 본 그림 + status(복귀 대기 k/3) · 좌우 상태 · CAN 송신 · CAN 수신(바이트) · 아래 = 조향 ref·status 최근 30 s
끝: 창에서 q / ESC, 또는 /lane/post 가 idle_exit_s 동안 안 오면 (받은 적이 있을 때). 기록: record_avi (화면 영상), rx_csv (받은 0x320 전부)
파라미터: can_interface, wheelbase, lookahead, record_avi, rx_csv, idle_exit_s, show
"""
import collections, csv, math, os, signal, struct, threading, time
import numpy as np
import cv2
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import Int32MultiArray, Float64MultiArray, Int32, Bool, String
from rclpy.qos import QoSProfile, DurabilityPolicy
from sensor_msgs.msg import NavSatFix
from geometry_msgs.msg import PoseStamped
from rclpy.qos import qos_profile_sensor_data
from lane_post_msgs.msg import LanePost
from rcl_interfaces.msg import ParameterDescriptor
from PIL import Image as PImage, ImageDraw, ImageFont
DYN = ParameterDescriptor(dynamic_typing=True)

CAM = dict(fx=516.9537, fy=516.8018, cx=331.5627, cy=191.5408, H=1.1, pitch=math.radians(0.6))     # 672x384 (뒤 노드와 같은 값) · 높이 1.1 m · 피치 0.6° (2026-12-08, 이전 1.2 m · 2.4°)
SC = 1.4                                                                                             # 카메라 영상 확대
CL, CR, CG, CGRAY, CY = (255, 140, 38), (13, 128, 255), (64, 217, 26), (170, 170, 170), (0, 217, 255)   # BGR
SN = {0: 'X', 1: 'H', 2: 'L', 3: 'V_H', 4: 'V_L'}; SD = {0: '없음', 1: '실측', 2: '유지', 3: '가상', 4: '가상'}
STC = {'Good': (51, 166, 51), 'Normal': (26, 184, 250), 'Bad': (38, 38, 217)}


def crc8(d, init=0xFF):
    c = init
    for b in d:
        c ^= b
        for _ in range(8): c = ((c << 1) ^ 0x1D) & 0xFF if c & 0x80 else (c << 1) & 0xFF
    return c ^ 0xFF


def aurix_guard(cid, d, last_seq):
    """AURIX(1113_fix) CAN 가드와 같은 규칙 (pkg_scripts/check_aurix_guard.py 와 같음). OK-ACTIVE / OK-INACTIVE / 거부 이유"""
    fid_exp = 1 if cid == 0x320 else 6
    if len(d) != 32: return 'Dlc'
    if crc8(bytes(((cid >> 8) & 0xFF, cid & 0xFF)) + d[:31]) != d[31]: return 'Crc'
    if last_seq is not None and d[1] == last_seq: return 'DuplicateSequence'
    h = d[0]; en = bool(h & 0x40); st = d[2]
    c = struct.unpack('<4f', d[4:20]); vmin, vmax = struct.unpack('<hh', d[20:24]); vlen = struct.unpack('<H', d[24:26])[0]; conf = d[26]
    if (h & 7) != fid_exp or (h & 0x20) or (en and (not h & 0x10 or not h & 0x08)): return 'Header'
    if (en and st not in (2, 3)) or ((not en) and st not in (0, 1, 4, 5)): return 'Status'
    if not all(np.isfinite(c)): return 'NonFinite'
    if any(abs(x) > m for x, m in zip(c, (3.0, 2.0, 5.0, 5.0))): return 'CoefficientRange'
    if vmin < -100 or vmax > 1300 or vmin > vmax or ((not en) and (vmin or vmax)): return 'SpeedEnvelope'
    if (en and not 50 <= vlen <= 1200) or ((not en) and vlen > 1200): return 'ValidLength'
    if conf > 100 or (en and conf == 0): return 'Confidence'
    return 'OK-ACTIVE' if en else 'OK-INACTIVE'


def proj(X, Y):
    p = CAM['pitch']; den = X * math.cos(p) + CAM['H'] * math.sin(p)
    return CAM['cx'] + CAM['fx'] * (-Y / den), CAM['cy'] + CAM['fy'] * ((-X * math.sin(p) + CAM['H'] * math.cos(p)) / den)


def ev(c, x): return c[0] + c[1] * x + c[2] * x * x + c[3] * x ** 3


def polyline(img, pts, col, w, dashed=False, dash=14, gap=10):
    pts = [(int(round(u)), int(round(v))) for u, v in pts if np.isfinite(u) and np.isfinite(v)]
    if len(pts) < 2: return
    if not dashed:
        cv2.polylines(img, [np.array(pts, np.int32)], False, col, w, cv2.LINE_AA); return
    acc, on = 0.0, True
    for a, b in zip(pts[:-1], pts[1:]):
        seg = math.hypot(b[0] - a[0], b[1] - a[1]); s0 = 0.0
        while s0 < seg:
            L = (dash if on else gap) - acc; s1 = min(seg, s0 + L)
            if on:
                p0 = (a[0] + (b[0] - a[0]) * s0 / seg, a[1] + (b[1] - a[1]) * s0 / seg); p1 = (a[0] + (b[0] - a[0]) * s1 / seg, a[1] + (b[1] - a[1]) * s1 / seg)
                cv2.line(img, (int(p0[0]), int(p0[1])), (int(p1[0]), int(p1[1])), col, w, cv2.LINE_AA)
            acc += s1 - s0; s0 = s1
            if acc >= (dash if on else gap) - 1e-9: acc, on = 0.0, not on


class Viewer(Node):
    def __init__(s):
        super().__init__('lane_live_viewer')
        s.iface = s.declare_parameter('can_interface', 'can0').value
        s.L = float(s.declare_parameter('wheelbase', 0.44, DYN).value); s.xla = float(s.declare_parameter('lookahead', 5.0, DYN).value)
        s.no_rgb = bool(s.declare_parameter('no_rgb', False).value)   # 2026-12-01 칩 직결 RGB 없음: 회색 바탕에 차선만
        s.rec_path = s.declare_parameter('record_avi', '').value; s.rx_csv = s.declare_parameter('rx_csv', '').value
        s.idle_exit = float(s.declare_parameter('idle_exit_s', 6.0, DYN).value); s.show = bool(s.declare_parameter('show', True).value)
        CAM['H'] = float(s.declare_parameter('cam_height_m', CAM['H'], DYN).value)               # 2026-11-29 live_params.sh
        CAM['pitch'] = math.radians(float(s.declare_parameter('cam_pitch_deg', math.degrees(CAM['pitch']), DYN).value))
        s.pause_file = s.declare_parameter('pause_file', '').value                            # 2026-11-29: 이 파일이 있으면(run_live.sh stop) 화면 녹화·rx_320 기록 멈춤 (화면 표시는 계속)
        s.src = s.declare_parameter('source_label', '').value                                  # 예: '저장 RGB → 칩 5 fps' (빈 값 = 카메라)
        s.f0 = int(s.declare_parameter('frame_start', 0).value); s.f1 = int(s.declare_parameter('frame_end', 0).value)   # 진행률 표시용 (0 = 모름)
        fp = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
        s.f = {k: ImageFont.truetype(fp, k, index=1) for k in (15, 17, 20, 24)} if os.path.exists(fp) else None   # index 1 = KR
        s.imgs = collections.OrderedDict(); s.post = None; s.post_t = None; s.n_post = 0
        s.hold = 0; s.nbx = 0; s.lat_cam = float('nan')
        s.tx = None; s.n_tx = 0
        s.guard = collections.Counter(); s.lock = threading.Lock(); s.rx = None; s.n320 = 0; s.n321 = 0; s.crc_bad = 0; s.seq_brk = 0; s.req2 = 0; s.iv = collections.deque(maxlen=200)
        s.rows = []; s.hist = collections.deque(maxlen=4000); s.t0 = time.time(); s.aur = 0.0; s.stat_prev = None   # hist: 최근 30 s 그림용 (오래 켜도 안 쌓이게)
        s.create_subscription(Image, '/lane/cam_image', s.on_img, 10)
        s.create_subscription(LanePost, '/lane/post', s.on_post, 10)
        s.create_subscription(Int32MultiArray, '/lane/can_tx', s.on_tx, 50)
        s.hc_on = bool(s.declare_parameter('heading_comp', False).value)                      # 2026-11-29 GPS 상태 표시: run_live.sh 가 이번 구간 보정 켬/끔을 넘김
        s.gfix = None; s.gfix_t = None; s.ghead_t = None; s.hc = None; s.hc_t = None
        s.create_subscription(NavSatFix, '/gps1/fix', s.on_gfix, qos_profile_sensor_data)
        s.create_subscription(PoseStamped, '/heading/gps_only_pose', lambda m: setattr(s, 'ghead_t', time.time()), qos_profile_sensor_data)
        s.create_subscription(Float64MultiArray, '/lane/heading_comp', s.on_hc, 50)
        # 2026-11-29 한라 GPS (GPS_MODE=halla): 0x321 은 버스에서 풀고, 추종 상태는 토픽으로 (latched 라 TRANSIENT_LOCAL)
        s.g321 = None; s.g321_t = None; s.hl = {}
        s.vm = None; s.vm_t = None   # 2026-11-29 AURIX 0x131 VM 상태 (상태·소유자·제어권 기능)
        lq = QoSProfile(depth=1); lq.durability = DurabilityPolicy.TRANSIENT_LOCAL
        for tp, ty, k in (('/current_waypoint_index1', Int32, 'wp'), ('/rtk_fixed1', Bool, 'rtk'), ('/vehicle_heading_valid1', Bool, 'hv'),
                          ('/jigu/destination/waypoint_number', Int32, 'goal'), ('/jigu/destination/status', String, 'st')):
            s.create_subscription(ty, tp, (lambda k: lambda m: s.hl.__setitem__(k, (m.data, time.time())))(k), lq)
        s.run = True; threading.Thread(target=s.can_loop, daemon=True).start()
        s.vw = None
        if s.rec_path and s.rec_path != 'none':
            os.makedirs(os.path.dirname(os.path.abspath(s.rec_path)), exist_ok=True)
            s.vw = cv2.VideoWriter(s.rec_path, cv2.VideoWriter_fourcc(*'MJPG'), 10.0, (1280, 720))
        if s.show: cv2.namedWindow('lane live', cv2.WINDOW_NORMAL); cv2.resizeWindow('lane live', 1280, 720)
        s.create_timer(0.1, s.render); s.create_timer(1.0, s.bus_rate)
        s.get_logger().info(f'lane_live_viewer 시작: {s.iface} 0x320·0x321·0x131 수신, 축거 {s.L:g} m · 주시 {s.xla:g} m' + (f', 화면 기록 {s.rec_path}' if s.rec_path else ''))

    # ---- 입력
    def on_img(s, m):
        try: fr = int(m.header.frame_id.split(':')[1])
        except Exception: return
        s.imgs[fr] = (np.frombuffer(m.data, np.uint8).reshape(m.height, m.width, 3).copy(), m.header.stamp)
        while len(s.imgs) > 40: s.imgs.popitem(last=False)

    def on_post(s, m):
        if not m.valid: return
        sl, sr = m.status_l, m.status_r; s.nbx = s.nbx + 1 if (sl == 0 and sr == 0) else 0
        raw = 3 if (sl == 2 and sr == 2) else 1 if (sl in (1, 2) and sr in (1, 2)) else 2 if (sl in (3, 4) or sr in (3, 4)) else 3 if s.nbx >= 3 else 2
        s.hold = s.hold + 1 if (m.status == 'Bad' and raw != 3) else 0                     # Bad 복귀 대기 (lane_post_entry 와 같은 규칙으로 다시 셈)
        s.post = m; s.post_t = time.time(); s.n_post += 1
        st = m.header.stamp; s.lat_cam = time.time() - (st.sec + st.nanosec * 1e-9) if st.sec > 0 else float('nan')   # 카메라 촬영(칩에 넣은) 시각 → 후처리 받은 시각
        with s.lock: s.hist.append((time.time() - s.t0, m.status, None))

    def on_gfix(s, m): s.gfix = m.status.status; s.gfix_t = time.time()
    def on_hc(s, m): s.hc = list(m.data); s.hc_t = time.time()   # [프레임, 지연 s, 요레이트 °/s, 속도 m/s, Δψ °, d m, 적용 1/0, 헤딩 샘플 수]

    def gps_items(s, x0, y, items):                                                          # 2026-11-29 GPS 상태 2줄
        t = time.time(); FN = {-1: 'fix 없음', 0: 'fix', 1: 'DGPS fix', 2: 'RTK fix'}
        if s.gfix_t is None or t - s.gfix_t > 2.0: fx, fok = ('수신 없음' if s.gfix_t is None else f'끊김 {t - s.gfix_t:.0f} s'), False
        else: fx, fok = FN.get(s.gfix, f'상태 {s.gfix}'), s.gfix >= 0
        hok = s.ghead_t is not None and t - s.ghead_t <= 1.0
        hc = s.hc if (s.hc_t is not None and t - s.hc_t <= 1.0) else None
        ap = hc is not None and hc[6] > 0.5
        if not s.hc_on: cs, bg = '보정 끔', (120, 120, 120)
        elif ap: cs, bg = '보정 적용 중', (51, 166, 51)
        else: cs, bg = '보정 대기 (원래 계수)', (0, 140, 230)
        if s.hc_on and not fok: bg = (38, 38, 217)
        items.append(((x0, y + 2), f'GPS  {fx} · 헤딩 {"유효" if hok else "없음"} · {cs}', 17, (255, 255, 255), bg)); y += 28
        if hc is not None and ap: items.append(((x0, y), f'지연 {hc[1] * 1000:.0f} ms · Δψ {hc[4]:+.2f}° · d {hc[5]:.2f} m · {hc[3]:.2f} m/s', 15, (40, 40, 40), None))
        elif hc is not None: items.append(((x0, y), f'지연 {hc[1] * 1000:.0f} ms · 헤딩 샘플 {int(hc[7])} (직선 주행 필요)', 15, (40, 40, 40), None))
        else: return y   # 2026-11-29 보정 기록 없으면 줄 생략 (공간)
        return y + 22

    def gps321_items(s, x0, y, items):                                                       # 2026-11-29 한라 GPS 0x321 2줄
        t = time.time(); ZN = {0: 'Normal', 8: 'GPS Only', 9: '저속', 5: 'MRM'}
        g = s.g321 if (s.g321_t is not None and t - s.g321_t <= 1.0) else None
        if g is None: txt, bg = f'0x321 ' + ('없음' if s.g321_t is None else f'끊김 {t - s.g321_t:.0f} s') + f' · 버스 {s.aur:.0f}/s', (120, 120, 120)
        else:
            act = g['guard'] == 'OK-ACTIVE'
            bg = (51, 166, 51) if act else ((120, 120, 120) if g['guard'] == 'OK-INACTIVE' else (38, 38, 217))
            txt = f'0x321 {"활성" if act else ("비활성" if g["guard"] == "OK-INACTIVE" else "거부 " + g["guard"])} · {ZN.get(g["zone"], g["zone"])}' + (f' · {g["vmax"]:.1f} km/h' if act else '')
        items.append(((x0, y + 2), txt, 17, (255, 255, 255), bg)); y += 28
        hv = lambda k: s.hl[k][0] if k in s.hl else None
        if s.hl:
            rtk, hd, wp, goal = hv('rtk'), hv('hv'), hv('wp'), hv('goal')
            st = str(hv('st') or ''); fin = st.startswith('GOAL REACHED')
            line = f'RTK {"고정" if rtk else "없음"} · 헤딩 {"유효" if hd else "없음"} · WP {wp + 1 if wp is not None and wp >= 0 else "-"} → ' + ('도착' if fin else (f'목적지 {goal}' if goal and goal > 0 else '목적지 없음'))
            items.append(((x0, y), line, 15, (40, 40, 40), None)); y += 20
        else: items.append(((x0, y), '한라 GPS 추종 상태 없음', 15, (40, 40, 40), None)); y += 20
        return y + 2

    def vm_items(s, items):                                                                   # 2026-11-29 AURIX 제어권 (영상 왼쪽 위)
        VS = {0: '초기화', 1: '대기', 2: '센터링', 3: '수동(PS2)', 4: '자동(CAN)', 6: '고장(토크 끔)', 7: '비상정지', 8: '속도 시험', 9: '검증'}
        VO = {0: '없음', 1: 'PS2', 2: 'CAN', 3: '서비스 시험'}
        QA = {0: '없음', 1: '카메라(차선)', 3: '회피', 4: 'T주차', 6: 'GPS', 7: '평행주차'}
        t = time.time()
        with s.lock: vm, vt = s.vm, s.vm_t
        if vm is None or t - vt > 1.0:
            items.append(((16, 16), 'AURIX 0x131 ' + ('없음' if vt is None else f'끊김 {t - vt:.0f} s'), 20, (255, 255, 255), (120, 120, 120))); return
        st, ow, qa, en = vm
        bg = (38, 38, 217) if st in (6, 7) else ((51, 166, 51) if qa == 1 else ((200, 120, 0) if qa == 6 else (120, 120, 120)))
        if st != 4 and st not in (6, 7): bg = tuple(int(c * 0.6 + 120 * 0.4) for c in bg)   # 자동(CAN) 아니면 흐리게 (제어권 기능이 있어도 실제 구동은 PS2·대기)
        items.append(((16, 16), f'AURIX 제어권: {QA.get(qa, qa)} · {VS.get(st, st)} · 소유 {VO.get(ow, ow)}' + (' · 구동' if en else ''), 20, (255, 255, 255), bg))

    def on_tx(s, m):
        s.tx = list(m.data); s.n_tx += 1

    def can_loop(s):
        import can
        try:
            bus = can.Bus(interface='socketcan', channel=s.iface, fd=True,
                          can_filters=[{'can_id': 0x320, 'can_mask': 0x7FF}, {'can_id': 0x321, 'can_mask': 0x7FF}, {'can_id': 0x131, 'can_mask': 0x7FF}])
        except Exception as e:
            s.get_logger().error(f'{s.iface} 열기 실패: {e}'); return
        last_t = None; last_seq = None; last_seq321 = None
        while s.run:
            msg = bus.recv(0.5)
            if msg is None: continue
            d = bytes(msg.data)
            if msg.arbitration_id == 0x131:                                                   # 2026-11-29 AURIX VM 상태 (1113_fix Can_Tx.c: B0 상태 · B1 소유자 · B6 비트5~7 qA 제어권 기능)
                if len(d) >= 7:
                    with s.lock: s.vm = (d[0], d[1], (d[6] >> 5) & 7, d[6] & 1); s.vm_t = time.time()
                continue
            if msg.arbitration_id == 0x321:                                                   # 2026-11-29: 0x321 도 AURIX 가드로 풀어 표시
                g = aurix_guard(0x321, d, last_seq321) if len(d) >= 32 else 'Dlc'
                vmax = struct.unpack('<h', d[22:24])[0] / 100 if len(d) >= 32 else float('nan')
                with s.lock:
                    s.n321 += 1; s.g321 = dict(guard=g, req=d[2] if len(d) > 2 else -1, zone=d[3] if len(d) > 3 else -1, vmax=vmax); s.g321_t = time.time()
                last_seq321 = d[1] if len(d) > 1 else None
                continue
            if len(d) < 32: continue
            g = aurix_guard(0x320, d, last_seq)
            ok = crc8(bytes((0x03, 0x20)) + d[:31]) == d[31]
            hdr, seq, req, conf = d[0], d[1], d[2], d[26]; c = struct.unpack('<4f', d[4:20])
            delta = float('nan')
            if req == 2 and hdr == 0xD9 and ok:
                y = ev(c, s.xla); delta = math.degrees(math.atan(2 * s.L * y / (s.xla ** 2 + y ** 2)))
            with s.lock:
                s.n320 += 1; s.crc_bad += (not ok); s.req2 += (req == 2)
                if last_seq is not None and (seq - last_seq) % 256 != 1: s.seq_brk += 1
                if last_t is not None: s.iv.append((msg.timestamp - last_t) * 1000)
                last_t, last_seq = msg.timestamp, seq
                s.guard[g] += 1
                s.rx = dict(t=msg.timestamp, d=d, ok=ok, hdr=hdr, seq=seq, req=req, conf=conf, c=c, delta=delta, guard=g)
                if not s.paused(): s.rows.append([f'{msg.timestamp:.6f}', seq, hdr, req, conf, *[f'{v:.9g}' for v in c], int(ok), f'{delta:.6f}', d.hex()])
                s.hist.append((time.time() - s.t0, None, delta))
        bus.shutdown()

    def bus_rate(s):
        try:
            v = int(open(f'/sys/class/net/{s.iface}/statistics/rx_packets').read())
            if s.stat_prev is not None: s.aur = v - s.stat_prev
            s.stat_prev = v
        except Exception: pass
        if s.idle_exit > 0 and s.post_t is not None and time.time() - s.post_t > s.idle_exit:   # 0 = 입력이 멈춰도 창 유지
            s.get_logger().info(f'/lane/post 가 {s.idle_exit:g} s 동안 없음 → 끝'); raise SystemExit

    # ---- 그리기
    def text(s, im, items):
        if s.f is None:
            for (x, y), t, sz, col, bg in items: cv2.putText(im, t.encode('ascii', 'replace').decode(), (x, y + sz), cv2.FONT_HERSHEY_SIMPLEX, sz / 30, col, 1, cv2.LINE_AA)
            return im
        p = PImage.fromarray(im[:, :, ::-1]); dr = ImageDraw.Draw(p)
        for (x, y), t, sz, col, bg in items:
            if bg is not None:
                b = dr.textbbox((x, y), t, font=s.f[sz]); dr.rectangle((b[0] - 5, b[1] - 4, b[2] + 5, b[3] + 4), fill=bg[::-1])
            dr.text((x, y), t, font=s.f[sz], fill=col[::-1])
        return np.ascontiguousarray(np.asarray(p)[:, :, ::-1])

    def render(s):
        W0, H0 = 1280, 720; cv = np.full((H0, W0, 3), 245, np.uint8); items = []
        m = s.post; fr = m.frame if m is not None else None
        img = s.imgs.get(fr, (None, None))[0] if fr is not None else None
        if img is None and s.imgs: img = next(reversed(s.imgs.values()))[0]
        if img is None and s.no_rgb:
            img = np.full((384, 672, 3), 70, np.uint8)
            cv2.putText(img, 'NO RGB (chip direct) - lanes only', (150, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (200, 200, 200), 2, cv2.LINE_AA)
        with s.lock: rx = dict(s.rx) if s.rx else None; iv = list(s.iv); hist = list(s.hist)
        # 카메라 영상 + 차선
        if img is not None:
            big = cv2.resize(img, (int(672 * SC), int(384 * SC)))
            Xs = np.arange(2.5, 7.01, 0.1)
            if m is not None:
                for cc, st, col in ((m.left, m.status_l, CL), (m.right, m.status_r, CR)):
                    if st >= 1 and all(np.isfinite(cc)):
                        polyline(big, [tuple(v * SC for v in proj(x, ev(cc, x))) for x in Xs], col, 5, dashed=(st != 1), dash=22, gap=14)
            if rx is not None and all(np.isfinite(rx['c'])):
                polyline(big, [tuple(v * SC for v in proj(x, ev(rx['c'], x))) for x in Xs], CG if rx['req'] == 2 else CGRAY, 6, dashed=(rx['req'] != 2), dash=8, gap=8)
                u, v = proj(s.xla, ev(rx['c'], s.xla)); cv2.circle(big, (int(u * SC), int(v * SC)), 13, CY, 3, cv2.LINE_AA)
            cv[8:8 + big.shape[0], 8:8 + big.shape[1]] = big
        else:
            items.append(((300, 250), '카메라 영상 기다리는 중 ...', 24, (80, 80, 80), None))
        # 위에서 본 그림
        bx, by, bw, bh = 960, 8, 312, 232; cv2.rectangle(cv, (bx, by), (bx + bw, by + bh), (255, 255, 255), -1); cv2.rectangle(cv, (bx, by), (bx + bw, by + bh), (150, 150, 150), 1)
        Bp = lambda X, Y: (bx + bw / 2 - Y * bw / 6.0, by + bh - 6 - X * (bh - 26) / 7.5)
        for g in range(1, 8): u, v = Bp(g, 0); cv2.line(cv, (bx, int(v)), (bx + bw, int(v)), (225, 225, 225), 1)
        u0, v0 = Bp(0, 0.5); u1, v1 = Bp(0.8, -0.5); cv2.rectangle(cv, (int(u0), int(v1)), (int(u1), int(v0)), (110, 110, 110), 1)
        Xb = np.arange(0, 7.01, 0.1)
        if m is not None:
            for cc, st, col in ((m.left, m.status_l, CL), (m.right, m.status_r, CR)):
                if st >= 1 and all(np.isfinite(cc)): polyline(cv, [Bp(x, ev(cc, x)) for x in Xb], col, 3, dashed=(st != 1), dash=12, gap=8)
        if rx is not None and all(np.isfinite(rx['c'])):
            polyline(cv, [Bp(x, ev(rx['c'], x)) for x in Xb], CG if rx['req'] == 2 else CGRAY, 3, dashed=(rx['req'] != 2), dash=6, gap=6)
            ya = ev(rx['c'], s.xla); u, v = Bp(s.xla, ya); cv2.circle(cv, (int(u), int(v)), 7, (0, 160, 220), 2, cv2.LINE_AA)
            if np.isfinite(rx['delta']) and abs(ya) > 1e-6:
                r = (s.xla ** 2 + ya ** 2) / (2 * ya); ph = np.linspace(0, 2 * math.atan2(ya, s.xla), 40)
                polyline(cv, [Bp(r * math.sin(a), r * (1 - math.cos(a))) for a in ph], (40, 40, 220), 2, dashed=True, dash=6, gap=5)
        items.append(((bx + 6, by + 3), '위에서 본 그림 (전방 7.5 m · 폭 ±3 m)', 15, (90, 90, 90), None))
        # 오른쪽 글자: 후처리
        x0, y = 962, 252
        if m is not None:
            stt = m.status + (f'  (복귀 대기 {s.hold}/3)' if s.hold > 0 else '')
            items.append(((x0, y), f'status  {stt}', 24, (255, 255, 255), STC.get(m.status, (120, 120, 120)))); y += 40
            for nm, st, sc, col in (('왼쪽', m.status_l, m.score_l, CL), ('오른쪽', m.status_r, m.score_r, CR)):
                ln = '실선' if st == 1 else ('점선' if st >= 2 else '')
                items.append(((x0, y), f'{nm}  {SN.get(st, "?")} {SD.get(st, "")}' + (f' · {ln} · 점수 {sc:g}' if st else ''), 17, (255, 255, 255), col if st else (130, 130, 130))); y += 32
            src = '진행 경로' if all(np.isfinite(m.path)) else ('중앙선' if all(np.isfinite(m.center)) else '없음')
            items.append(((x0, y), f'프레임 {m.frame} · 촬영→후처리 {s.lat_cam * 1000:.0f} ms', 15, (40, 40, 40), None)); y += 21
            items.append(((x0, y), f'C차선 출처: {src}', 15, (40, 40, 40), None)); y += 24
        else:
            items.append(((x0, y), '/lane/post 기다리는 중 ...', 20, (80, 80, 80), None)); y += 30
        # CAN 송신
        y += 2; items.append(((x0, y), 'CAN 송신 (can0 · 0x320 · 20 Hz)', 17, (20, 20, 20), None)); y += 25
        if s.tx: items.append(((x0, y), f'누적 {s.tx[0]} · 프레임 {s.tx[1]} · Req {s.tx[2]} · {"새 값" if s.tx[3] else "반복"}', 15, (40, 40, 40), None))
        else: items.append(((x0, y), '송신 기록 없음', 15, (40, 40, 40), None))
        y += 26
        # CAN 수신
        items.append(((x0, y), f'CAN 수신 ({s.iface} 버스 · ACK 받은 것)', 17, (20, 20, 20), None)); y += 25
        if rx is not None:
            ivm = np.median(iv) if iv else float('nan')
            items.append(((x0, y), f'0x320 {s.n320}개 · 간격 {ivm:.1f} ms', 15, (40, 40, 40), None)); y += 21
            items.append(((x0, y), f'CRC 틀림 {s.crc_bad} · Seq 끊김 {s.seq_brk} · Req 2 {s.req2}개', 15, (40, 40, 40), None)); y += 23
            dtxt = f'δ {rx["delta"]:+.2f}°' if np.isfinite(rx['delta']) else '명령 없음'
            items.append(((x0, y), f'Req {rx["req"]} · Conf {rx["conf"]}% · {dtxt}', 17, (255, 255, 255), CG if rx['req'] == 2 else (120, 120, 120))); y += 30
            items.append(((x0, y), 'C0 %+.3f   C1 %+.4f' % rx['c'][:2], 15, (40, 40, 40), None)); y += 20
            items.append(((x0, y), 'C2 %+.5f   C3 %+.6f' % rx['c'][2:], 15, (40, 40, 40), None)); y += 23
        else:
            items.append(((x0, y), '0x320 아직 없음', 15, (40, 40, 40), None)); y += 22
        y = s.gps321_items(x0, y, items)
        if rx is not None:
            g = rx['guard']; gc = (51, 166, 51) if g == 'OK-ACTIVE' else ((120, 120, 120) if g == 'OK-INACTIVE' else (38, 38, 217))
            nrej = sum(v for k, v in s.guard.items() if not k.startswith('OK'))
            items.append(((x0, y + 2), f'AURIX 가드: {g} · 거부 {nrej}', 17, (255, 255, 255), gc)); y += 28   # 2026-11-29 누적 줄은 공간 때문에 뺌 (끝날 때 로그에 남음)
        y = s.gps_items(x0, y, items)
        # 아래: 받은 바이트 + 최근 30 s 조향·status
        if rx is not None:
            hx = rx['d'].hex(' ').upper()
            items.append(((10, 551), f'받은 0x320 (Seq {rx["seq"]} · CRC {"OK" if rx["ok"] else "틀림"})  Byte 0~15:  {hx[:47]}', 15, (30, 30, 30), None))
            items.append(((10, 570), f'{"":>38}Byte 16~31:  {hx[48:]}', 15, (30, 30, 30), None))
        tx0, ty0, tw, th = 8, 596, 941, 116; cv2.rectangle(cv, (tx0, ty0), (tx0 + tw, ty0 + th), (255, 255, 255), -1); cv2.rectangle(cv, (tx0, ty0), (tx0 + tw, ty0 + th), (150, 150, 150), 1)
        now = time.time() - s.t0; T = 30.0; tu = lambda t: tx0 + tw * (1 - (now - t) / T)
        dl = [(t, d) for t, st, d in hist if st is None and now - t <= T]
        ys = lambda d: ty0 + 48 - d / 10.0 * 40
        cv2.line(cv, (tx0, int(ys(0))), (tx0 + tw, int(ys(0))), (200, 200, 200), 1)
        prev = None
        for t, d in dl:
            if np.isfinite(d):
                p = (int(tu(t)), int(ys(max(-10, min(10, d)))))
                if prev is not None: cv2.line(cv, prev, p, (30, 30, 210), 2, cv2.LINE_AA)
                prev = p
            else: prev = None
        sl = [(t, st) for t, st, d in hist if st is not None and now - t <= T]
        for (t, st), nxt in zip(sl, sl[1:] + [(now, None)]):
            cv2.rectangle(cv, (int(tu(t)), ty0 + 94), (int(tu(nxt[0])) + 1, ty0 + 114), STC.get(st, (200, 200, 200)), -1)
        items.append(((tx0 + 6, ty0 + 2), '조향 ref δ (±10°, 왼쪽 +) — 끊긴 곳 = Request 0', 15, (90, 90, 90), None))
        items.append(((tx0 + 6, ty0 + 72), 'status (초록 Good · 노랑 Normal · 빨강 Bad) — 최근 30 s', 15, (90, 90, 90), None))
        if m is not None and s.src:                                                          # 지금 처리 중인 RGB · 진행률 (영상 왼쪽 아래)
            rgb, prog = m.frame, ''
            if s.f1 > s.f0:                                                                   # 반복 재생: 프레임 번호 → RGB 번호 · 바퀴
                span = s.f1 - s.f0 + 1; k = (m.frame - s.f0) % span; rgb = s.f0 + k; lap = (m.frame - s.f0) // span + 1
                prog = f' · {k + 1}/{span} ({100.0 * (k + 1) / span:.0f}%)' + (f' · {lap}바퀴째' if lap > 1 else '')
            items.append(((16, 512), f'{s.src}  ·  RGB {rgb:06d}.png{prog}', 17, (255, 255, 255), (60, 60, 60)))
        s.vm_items(items)
        if s.post_t is None or time.time() - s.post_t > 2.0:
            items.append(((20, 56), '입력 멈춤 — /lane/post 없음 (창은 계속 켜 둠, 닫기: q / ESC)' if s.post_t else '/lane/post 기다리는 중 (닫기: q / ESC)', 20, (255, 255, 255), (38, 38, 217)))
        cv = s.text(cv, items)
        if s.vw is not None and not s.paused(): s.vw.write(cv)
        if s.show:
            cv2.imshow('lane live', cv); k = cv2.waitKey(1) & 0xFF
            if k in (ord('q'), 27): s.get_logger().info('창에서 끝'); raise SystemExit

    def paused(s): return bool(s.pause_file) and os.path.exists(s.pause_file)

    def close(s):
        s.run = False
        if s.vw is not None: s.vw.release(); s.vw = None
        if s.rx_csv:
            with s.lock, open(s.rx_csv, 'w', newline='') as fh:
                w = csv.writer(fh); w.writerow(['t', 'seq', 'hdr', 'req', 'conf', 'c0', 'c1', 'c2', 'c3', 'crc_ok', 'delta_deg', 'bytes']); w.writerows(s.rows)
        s.get_logger().info(f'끝: /lane/post {s.n_post} · 송신 기록 {s.n_tx} · 받은 0x320 {s.n320} (Request 2 {s.req2}, CRC 틀림 {s.crc_bad}, Seq 끊김 {s.seq_brk}) · 0x321 {s.n321} · AURIX 가드 {dict(s.guard)}')
        if s.show: cv2.destroyAllWindows()


def main():
    rclpy.init(); n = Viewer()
    signal.signal(signal.SIGTERM, lambda *a: (_ for _ in ()).throw(SystemExit()))
    try: rclpy.spin(n)
    except (SystemExit, KeyboardInterrupt): pass
    finally:
        n.close(); n.destroy_node()
        if rclpy.ok(): rclpy.shutdown()


if __name__ == '__main__':
    main()
