#!/usr/bin/env python3
"""차선 추종 시뮬레이터 (원인 분석용). 표준데이터_rgb_5fps.mp4 2500~7000 프레임.
왼쪽: 그 순간 카메라 영상 + 상태 · 가운데: 위에서 본 도로 — T7 상태기를 거친 L1·R1 이 차 속도에 맞춰 리듬게임 타일처럼 내려옴, 직사각형 차가 AURIX 조향 로직으로 움직임
아래: 2500~7000 타임라인 (기존 status / 새 신뢰도 / 차 이탈 기록), 클릭하면 그 위치로 이동.
조작: Space 재생·멈춤 · ←/→ 1프레임(0.2 s) · ↑/↓ 또는 [ ] 10 s · PgUp/PgDn 60 s · 1~5 배속(1,2,4,8,16) · r 차를 차로 중앙에 다시 놓기
      m Request 기준 바꾸기(기존 status ↔ 새 신뢰도 C≥50) · e 조향·속도 오차 켜기/끄기 · l 지연 0 ↔ 0.35 s · g 이동 프레임 번호 입력(터미널) · s 화면 저장 · q/Esc 끝
사용: python3 lane_sim.py [--src chip|pc|scen:B25] [--start 3357] [--vrec 2.0] [--seed 1]"""
import os, sys, math, time, argparse, numpy as np, cv2
from PIL import Image as PImage, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_data, sim_core as SC

VIDEO = os.path.expanduser('~/Desktop/표준데이터_rgb_5fps.mp4')
FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
WW, WH = 1560, 930                       # 창
VW, VH = 672, 384                        # 영상
RX, RY, RWD, RHT = 690, 10, 560, 800     # 도로 그림 영역
PX = 70.0                                # px / m
X_TILE = 5.0                             # 타일로 쓸 L1·R1 의 앞 거리 (m)
CAR_Y = RY + 640                         # 차 앞축 위치 (px)
TL_Y, TL_H = 830, 60                     # 타임라인
ST_COL = {1: (80, 200, 90), 2: (40, 180, 240), 3: (60, 60, 230)}   # BGR Good·Normal·Bad
SRC_COL = {1: (255, 255, 255), 2: (60, 160, 255), 3: (170, 170, 170), 4: (120, 120, 120)}
SRC_NAME = {0: '없음', 1: '실측', 2: '예측', 3: '가상', 4: '유지'}
ST_NAME = {0: 'X', 1: 'H', 2: 'L', 3: 'V_H', 4: 'V_L'}
STATUS_NAME = {1: 'Good', 2: 'Normal', 3: 'Bad'}


class Text:
    def __init__(s):
        s.f = {k: ImageFont.truetype(FONT, k, index=1) for k in (14, 16, 18, 20, 22, 28)}
        s.items = []

    def __call__(s, xy, t, size=16, col=(255, 255, 255)): s.items.append((xy, t, size, col))

    def flush(s, img):
        if not s.items: return img
        pil = PImage.fromarray(img[:, :, ::-1]); d = ImageDraw.Draw(pil)
        for (x, y), t, k, c in s.items: d.text((x, y), t, font=s.f[k], fill=(c[2], c[1], c[0]))
        s.items = []; return np.asarray(pil)[:, :, ::-1].copy()


def level(C):
    for t, n in ((95, 'A 최상'), (85, 'B 양호'), (70, 'C 보통'), (50, 'D 주의'), (11, 'E 위험')):
        if C >= t: return n
    return 'F 상실'


HOLD_NAME = {0: '그대로', 1: '유지', 2: '갱신'}   # 2026-12-03 후보정 C0 안정화 상태


class Sim:
    def __init__(s, a):
        s.df, s.label = sim_data.load(a.src, a.postcorr == 1, c1_thresh=a.pc_c1, n_mode=a.pc_nmode, c0_thresh=a.pc_c0, n_hold=a.pc_nhold); s.w = SC.World(s.df, a.vrec); s.car = SC.Car(s.w, seed=a.seed)
        s.cap = cv2.VideoCapture(VIDEO); s.vid_f = None; s.vid = np.zeros((VH, VW, 3), np.uint8)
        s.T = Text(); s.play = False; s.mult = 1; s.events = []; s.out_now = False
        s.tl_bg = s._timeline_bg(); s.seek(a.start)
        s.scen = None
        if a.src.startswith('scen:'):
            sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            import scenarios, pandas as pd
            sid = a.src[5:]; s.scen = next(x for x in scenarios.build() if x['id'] == sid)
            m = pd.read_csv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scen/meta.csv')); s.scen_w = int(m[m.sid == sid].w.iloc[0])
            s.scen_rng = np.random.default_rng(0); s._inf = None
            if a.start == 3357: s.seek(s.scen_w - 25)

    # ---------------- 이동
    def seek(s, f):
        f = int(min(max(f, 2502), 6999)); s.car.reset(f); s.out_now = False

    # ---------------- 영상
    def frame_img(s, f):
        if f == s.vid_f: return s.vid
        if s.vid_f is None or f != s.vid_f + 1: s.cap.set(cv2.CAP_PROP_POS_FRAMES, f)
        ok, im = s.cap.read(); s.vid_f = f
        if ok:
            if s.scen is not None and s.scen_w <= f < s.scen_w + s.scen['dur']:
                im = s._perturb(im, f)
            s.vid = im
        return s.vid

    def _perturb(s, im, f):
        k = f - s.scen_w; sc = s.scen
        if sc['seq']:
            src = min(max(f + int(sc['seq'](k)), 2502), 7007); c2 = cv2.VideoCapture(VIDEO); c2.set(cv2.CAP_PROP_POS_FRAMES, src); ok, im2 = c2.read(); c2.release(); im = im2 if ok else im
        if sc['fn']:
            p = None
            if sc['need_prob']:
                if s._inf is None:
                    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import pipeline; s._inf = pipeline.Infer()
                p = s._inf(im)
            im = sc['fn'](im, s.scen_rng, p)
        return im

    # ---------------- 타임라인
    def _timeline_bg(s):
        img = np.full((TL_H, WW - 20, 3), 30, np.uint8); n = WW - 20; df = s.df
        fr = df.frame.values
        for x in range(n):
            f = 2500 + (4500 * x) // n; i = np.searchsorted(fr, f)
            if i >= len(fr): continue
            st = int(df.status.values[i]) if df.valid.values[i] == 1 else 3
            img[2:20, x] = ST_COL.get(st, (60, 60, 60))
            C = df.C.values[i]; img[22:40, x] = ST_COL[1] if C >= 85 else (ST_COL[2] if C >= 50 else ST_COL[3])
        return img

    def to_x(s, f): return 10 + int((f - 2500) / 4500 * (WW - 20))

    # ---------------- 그리기
    def W2P(s, sp, y):
        """세계 (s, y) → 도로 그림 px. 차 위치가 고정 (CAR_Y), 위로 갈수록 앞."""
        car = s.car; return int(RWD / 2 - (y - car.y_view) * PX), int(CAR_Y - RY - (sp - car.s) * PX)

    def draw(s):
        car = s.car; w = s.w; df = s.df; T = s.T
        img = np.full((WH, WW, 3), 22, np.uint8)
        f = car.frame_now(); i = w.idx.get(f)
        # 영상
        v = s.frame_img(min(max(f, 2500), 7000)).copy(); cv2.rectangle(v, (0, 0), (VW, 30), (0, 0, 0), -1); img[10:10 + VH, 10:10 + VW] = v
        cv2.rectangle(img, (10, 10), (10 + VW, 10 + VH), (90, 90, 90), 1)
        T((18, 14), f'프레임 {f}  ·  {s.label}', 16, (255, 255, 255))
        if s.scen is not None and s.scen_w <= f < s.scen_w + s.scen['dur']: T((18, 40), f"변형 중: {s.scen['id']} {s.scen['name']}", 18, (80, 200, 255))
        # 도로 그림 (별도 캔버스에 그린 뒤 붙임)
        road = np.full((RHT, RWD, 3), 45, np.uint8)
        l, r, gap = w.ref(car.s); car.y_view = (l + r) / 2 if not hasattr(car, 'y_view') else car.y_view * 0.9 + 0.1 * (l + r) / 2
        for m in range(-3, 12):                                                  # 1 m 눈금 (같이 내려옴)
            yy = CAR_Y - RY - int((m - (car.s % 1.0)) * PX); cv2.line(road, (0, yy), (RWD, yy), (52, 52, 52), 1)
        sp = np.arange(car.s - 2.6, car.s + 9.4, 0.1)                            # 참값 차로 (좌우 실측 평균) — 짙은 회색 넓은 띠
        for side in (0, 1):
            cv2.polylines(road, [np.array([s.W2P(x, w.ref(x)[side]) for x in sp], np.int32)], False, (78, 78, 78), 14, cv2.LINE_AA)
        # 타일: 프레임마다 L1·R1 의 X_TILE m 지점을 길이 (한 프레임 동안 간 거리) 만큼 한 칸 → 차가 가면 아래로 내려옴
        f0 = int(w.f_at(car.s - 3.0 - X_TILE)); f1 = int(w.f_at(car.s + 9.5 - X_TILE)) + 1
        hw = 5
        for k in range(max(f0, 2502), min(f1, 7007) + 1):
            j = w.idx.get(k)
            if j is None or df.valid.values[j] != 1: continue
            st0 = int(df.status.values[j])
            for c, src in ((w.tl[j], int(df.srcL.values[j])), (w.tr[j], int(df.srcR.values[j]))):
                if src == 0 or not np.all(np.isfinite(c)): continue
                ya = SC.ev(c, X_TILE); x1, y1 = s.W2P(w.sk[j] + X_TILE, ya); _, y2 = s.W2P(w.sk[j] + X_TILE + w.ds, ya)
                col = SRC_COL.get(src, (120, 120, 120))
                cv2.rectangle(road, (x1 - hw, y2 + 1), (x1 + hw, y1), col, -1)
            yb = s.W2P(w.sk[j] + X_TILE, 0)[1]; cv2.line(road, (0, yb), (6, yb), ST_COL.get(st0, (80, 80, 80)), 2)   # 왼쪽 끝 = 그 프레임 status
        # 지금 받은 프레임의 L1·R1 전체 (3~7 m, 얇은 선)
        j = w.idx.get(car.rx_frame or -1)
        if j is not None and df.valid.values[j] == 1:
            for c, src in ((w.tl[j], int(df.srcL.values[j])), (w.tr[j], int(df.srcR.values[j]))):
                if src and np.all(np.isfinite(c)):
                    xs = np.linspace(3.0, 7.0, 9); cv2.polylines(road, [np.array([s.W2P(w.sk[j] + x, SC.ev(c, x)) for x in xs], np.int32)], False, (0, 255, 160), 1, cv2.LINE_AA)
        # 지금 받은 경로 (차 기준, 노랑) + 주시점
        if car.last is not None:
            xs = np.linspace(0, 7, 30); cps, sps = math.cos(car.psi), math.sin(car.psi)
            P2 = lambda x: s.W2P(car.s + x * cps - SC.ev(car.last, x) * sps, car.y + x * sps + SC.ev(car.last, x) * cps)
            cv2.polylines(road, [np.array([P2(x) for x in xs], np.int32)], False, (0, 220, 255), 2, cv2.LINE_AA)
            cv2.circle(road, P2(car.info.get('xp', 0)), 6, (0, 220, 255), 2, cv2.LINE_AA)
        if len(car.trail) > 1:
            cv2.polylines(road, [np.array([s.W2P(a, b) for a, b in car.trail], np.int32)], False, (200, 120, 255), 2, cv2.LINE_AA)
        ls = s.car.lane_state(); col = (60, 60, 240) if ls['out'] else ((0, 200, 255) if ls['margin'] < 0.3 else (240, 200, 60))
        cps, sps = math.cos(car.psi), math.sin(car.psi); hw2 = SC.CAR_W / 2
        pts = [s.W2P(car.s + a * cps - b * sps, car.y + a * sps + b * cps) for a, b in ((-0.15, hw2), (0.6, hw2), (0.6, -hw2), (-0.15, -hw2))]
        cv2.fillPoly(road, [np.array(pts, np.int32)], col); cv2.polylines(road, [np.array(pts, np.int32)], True, (255, 255, 255), 1, cv2.LINE_AA)
        fx = (car.s + 0.6 * cps, car.y + 0.6 * sps); fa = car.psi + car.delta
        cv2.line(road, s.W2P(*fx), s.W2P(fx[0] + 0.5 * math.cos(fa), fx[1] + 0.5 * math.sin(fa)), (255, 255, 255), 2, cv2.LINE_AA)
        img[RY:RY + RHT, RX:RX + RWD] = road
        T((RX + 8, RY + 6), f'위에서 본 도로 (위 = 앞, 눈금 1 m) · 타일 = 프레임마다 L1·R1 의 {X_TILE:g} m 지점', 14, (210, 210, 210))
        # 정보판
        y0 = 405; x0 = 18
        row = df.iloc[i] if i is not None else None
        st = int(row.status) if row is not None and row.valid == 1 else 3
        C = float(row.C) if row is not None else 0.0
        cv2.rectangle(img, (10, y0 - 5), (10 + VW, 820), (32, 32, 32), -1)
        T((x0, y0), f"기존 status  {STATUS_NAME.get(st, '-')}", 28, ST_COL.get(st))
        T((x0 + 330, y0), f'새 신뢰도  {C:5.1f} %  ({level(C)})', 28, (255, 255, 255) if C >= 50 else (90, 90, 255))
        if row is not None and row.valid == 1:
            T((x0, y0 + 44), f"L1 {SRC_NAME.get(int(row.srcL), '?')} → 왼쪽 {ST_NAME.get(int(row.status_l), '?')} 점수 {row.score_l:.0f}   ·   R1 {SRC_NAME.get(int(row.srcR), '?')} → 오른쪽 {ST_NAME.get(int(row.status_r), '?')} 점수 {row.score_r:.0f}", 18)
            T((x0, y0 + 70), f"경로 상태 {['없음', '유효', '유지', '직진 보정', 'H 확정'][int(row.path_state)] if np.isfinite(row.path_state) else '-'}  ·  유지 {row.path_age:.1f} s  ·  T7 폭 {row.W:.2f} m" + (f"  ·  후보정 {'곡선' if row.road_mode == 1 else '직선'} · L {HOLD_NAME.get(int(row.hold_l), '-')} · R {HOLD_NAME.get(int(row.hold_r), '-')}" if 'road_mode' in row.index and np.isfinite(row.road_mode) else ''), 18)
        else:
            T((x0, y0 + 44), '후처리 데이터 없음 (2500·2501 또는 T7 출력 없음)', 18, (150, 150, 150))
        rule = '기존 status(Good·Normal 이고 점수>0)' if car.rule == 'old' else '새 신뢰도 C ≥ 50'
        T((x0, y0 + 104), f"0x320 Request {'2 활성' if car.req else '0 비활성'}  (기준: {rule})", 20, (80, 220, 120) if car.req else (90, 90, 255))
        T((x0, y0 + 134), f"받은 프레임 {car.rx_frame if car.rx_frame else '-'}  ·  카메라→AURIX 지연 {car.latency:.2f} s", 16, (200, 200, 200))
        inf = car.info
        T((x0, y0 + 164), f"AURIX  주시 {inf.get('xp', 0):.2f} m · ey {inf.get('ey', 0):+.3f} m · ePsi {math.degrees(inf.get('epsi', 0)):+.1f}° · κ {inf.get('kap', 0):+.3f}", 18)
        T((x0, y0 + 192), f"조향 명령 {math.degrees(car.delta_cmd):+6.2f}°  +  조향 오차 {car.e_deg:+.2f}°  =  실제 {math.degrees(car.delta):+6.2f}°", 18)
        T((x0, y0 + 220), f"속도 {car.v_kmh:.2f} km/h (1.8~2.2 무작위, 1 s 마다)  ·  오차 {'켜짐' if car.err_on else '꺼짐'}  ·  기록차 가정 {s.w.v_rec * 3.6:.1f} km/h", 16, (200, 200, 200))
        T((x0, y0 + 250), f"참값 차로 중앙에서 {ls['off']:+.2f} m  ·  차로 안 여유 {ls['margin']:+.2f} m  ·  헤딩 {math.degrees(car.psi):+.1f}°", 22,
          (90, 90, 255) if ls['out'] else ((60, 210, 255) if ls['margin'] < 0.3 else (255, 255, 255)))
        if ls['ref_gap'] > 1.0: T((x0, y0 + 282), f"(이 위치 참값 차로는 실측 없이 {ls['ref_gap']:.1f} m 보간)", 16, (150, 150, 150))
        T((x0, y0 + 310), f"{'재생 중' if s.play else '일시정지'}  x{s.mult}  ·  시뮬 시간 {car.t:.1f} s  ·  이탈 기록 {len(s.events)}회", 18, (255, 255, 255))
        T((x0, y0 + 340), 'Space 재생 · ←→ 0.2 s · ↑↓ 10 s · PgUp/Dn 60 s · 1~5 배속 · r 차 중앙 · m Request 기준 · e 오차 · l 지연 · g 번호 이동 · s 저장 · q 끝', 14, (170, 170, 170))
        # 오른쪽 범례
        lx = RX + RWD + 14
        T((lx, 14), '차 색', 16, (220, 220, 220)); T((lx, 38), '파랑 정상', 14, (240, 200, 60)); T((lx, 58), '노랑 여유<0.3 m', 14, (0, 200, 255)); T((lx, 78), '빨강 이탈', 14, (60, 60, 240))
        T((lx, 110), '타임라인 줄', 16, (220, 220, 220)); T((lx, 134), '1줄 기존 status', 14); T((lx, 154), '2줄 새 신뢰도(≥85·≥50·<50)', 14); T((lx, 174), '3줄 차 이탈', 14)
        T((lx, 300), '타일 색 (L1·R1 출처)', 16, (220, 220, 220)); T((lx, 324), '흰색 실측', 14, SRC_COL[1]); T((lx, 344), '주황 예측(T7)', 14, SRC_COL[2]); T((lx, 364), '회색 가상·유지', 14, SRC_COL[3])
        T((lx, 396), '선', 16, (220, 220, 220)); T((lx, 420), '연두 받은 프레임 L1·R1', 14, (0, 255, 160)); T((lx, 440), '노랑 경로·주시점', 14, (0, 220, 255)); T((lx, 460), '보라 지나온 자취', 14, (200, 120, 255)); T((lx, 480), '짙은 회색 참값 차로', 14, (140, 140, 140))
        T((lx, 512), '타일 왼쪽 끝 눈금', 16, (220, 220, 220)); T((lx, 536), '= 그 프레임 status', 14)
        T((lx, 206), 'status 색', 16, (220, 220, 220)); T((lx, 230), 'Good', 14, ST_COL[1]); T((lx, 250), 'Normal', 14, ST_COL[2]); T((lx, 270), 'Bad', 14, ST_COL[3])
        # 타임라인
        tl = s.tl_bg.copy()
        for f_ev in s.events: x = s.to_x(f_ev) - 10; cv2.line(tl, (x, 44), (x, 58), (60, 60, 240), 2)
        img[TL_Y:TL_Y + TL_H, 10:WW - 10] = tl; cx = s.to_x(f)
        cv2.line(img, (cx, TL_Y - 4), (cx, TL_Y + TL_H + 4), (255, 255, 255), 2)
        for fm in range(2500, 7001, 500):
            x = s.to_x(fm); cv2.line(img, (x, TL_Y + TL_H), (x, TL_Y + TL_H + 5), (150, 150, 150), 1); T((x - 14, TL_Y + TL_H + 6), str(fm), 14, (150, 150, 150))
        return T.flush(img)

    # ---------------- 실행
    def advance(s, sec):
        n = max(1, int(round(sec / 0.02)))
        for _ in range(n):
            s.car.step(0.02); ls = s.car.lane_state()
            if ls['out'] and not s.out_now: s.events.append(s.car.frame_now())
            s.out_now = ls['out']
            if s.car.frame_now() >= 7000: s.play = False; break

    def mouse(s, ev, x, y, flags, _):
        if ev == cv2.EVENT_LBUTTONDOWN and TL_Y <= y <= TL_Y + TL_H + 20:
            s.seek(2500 + (x - 10) / (WW - 20) * 4500)

    def run(s):
        cv2.namedWindow('lane_sim', cv2.WINDOW_NORMAL); cv2.resizeWindow('lane_sim', WW, WH); cv2.setMouseCallback('lane_sim', s.mouse)
        last = time.time()
        while True:
            now = time.time(); el = now - last; last = now
            if s.play: s.advance(min(el, 0.1) * s.mult)
            cv2.imshow('lane_sim', s.draw())
            k = cv2.waitKeyEx(15)
            if k in (ord('q'), 27): break
            elif k == ord(' '): s.play = not s.play
            elif k in (65363, 2555904): s.advance(0.2)
            elif k in (65361, 2424832): s.seek(s.car.frame_now() - 1)
            elif k in (65362, 2490368, ord(']')): s.seek(s.car.frame_now() + 50)
            elif k in (65364, 2621440, ord('[')): s.seek(s.car.frame_now() - 50)
            elif k in (65365, 2162688): s.seek(s.car.frame_now() + 300)
            elif k in (65366, 2228224): s.seek(s.car.frame_now() - 300)
            elif ord('1') <= (k & 0xFF) <= ord('5') and k < 256: s.mult = [1, 2, 4, 8, 16][k - ord('1')]
            elif k == ord('r'): s.seek(s.car.frame_now())
            elif k == ord('m'): s.car.rule = 'new' if s.car.rule == 'old' else 'old'
            elif k == ord('e'): s.car.err_on = not s.car.err_on; s.car._new_targets()
            elif k == ord('l'): s.car.latency = 0.0 if s.car.latency > 0 else 0.35
            elif k == ord('g'):
                try: s.seek(int(input('이동할 프레임 번호 (2502~6999): ')))
                except Exception: pass
            elif k == ord('s'):
                p = os.path.expanduser(f'~/Desktop/lane_pose_simulation/결과/sim_{s.car.frame_now()}.png'); cv2.imwrite(p, s.draw()); print('저장', p)
        cv2.destroyAllWindows()


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--src', default='chip'); ap.add_argument('--start', type=int, default=3357)
    ap.add_argument('--postcorr', type=int, default=0, help='1 = 상태기 출력 후보정 (실차 POSTCORR=1 과 같음)')
    ap.add_argument('--pc_c1', type=float, default=None); ap.add_argument('--pc_nmode', type=int, default=None)
    ap.add_argument('--pc_c0', type=float, default=None); ap.add_argument('--pc_nhold', type=int, default=None)
    ap.add_argument('--vrec', type=float, default=2.0); ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--snap', type=str, default='', help='화면 없이 그림 저장: 프레임,초 (예 3400,20) → 결과/20261202_2208_RGB시나리오_평가/sim_snap.png')
    a = ap.parse_args(); s = Sim(a)
    if a.snap:
        f, sec = [float(x) for x in a.snap.split(',')]; s.seek(int(f)); s.advance(sec)
        out = os.path.expanduser('~/Desktop/lane_pose_simulation/결과/20261202_2208_RGB시나리오_평가/sim_snap.png'); cv2.imwrite(out, s.draw()); print('저장', out)
    else:
        s.run()
