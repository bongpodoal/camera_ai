#!/usr/bin/env python3
"""차선 시뮬레이터 (리듬게임형) — 스테이트머신 출력 L1·R1 을 타일로 내려보내고, 그 사이를 시뮬레이터 차가 달린다.

데이터: t7_post_all.csv (프레임 2502~7007, 5 fps). 스테이트머신 출력 tl(L1)·tr(R1)·srcL/srcR 와 후처리 경로 path(C0~C3) 를 쓴다.
영상:   ~/Desktop/표준데이터_rgb_5fps.mp4 (영상 프레임 번호 = 데이터 frame, 2502 에서 확인함)

세계 좌표 (가정): 녹화 차는 설정 속도로 곧게 갔다고 놓는다. 프레임 k 는 녹화 차가 s_k = (k-2502)·v_set·0.2 [m] 에 있을 때 찍은 것.
  타일: 프레임 k 가 본 차선 중 X = X0(3.5 m) ~ X0+Δs 구간을 s_k+X0 위치에 그린다 (Δs = 한 프레임 동안 가는 거리) → 프레임이 이어 붙어 내려옴.
조향 로직 (GitHub lane_ros2_can 기준):
  lane_post 의 경로 C0~C3 (0x320) → Pure Pursuit  δ = atan(2·L·y / (x² + y²)),  주시거리 LOOKAHEAD(3.5 m), 축거 L 0.44 m, 조향 ±27° (AURIX VehicleManager.h)
  시뮬레이터 차가 녹화 차 위치에서 벗어나 있으면 경로를 차 기준 좌표로 옮겨서 주시점을 찾는다. 경로가 없는 프레임(Request 0)은 직전 조향 유지.
  제어 20 Hz (0x320 주기), 차 운동은 자전거 모델.
오차: 1초마다 새 목표값을 고르고 그 사이를 직선으로 오감 — 속도 v_set ± 0.2 km/h (기본 1.8~2.2), 조향 ±1°. 같은 시드면 같은 오차.

실행:  python3 lane_sim.py                       (키는 화면 오른쪽 아래, H 로 도움말)
       python3 lane_sim.py --headless --start 3000 --end 3500   (화면 없이 계산 → out/ 에 CSV, 이탈 요약)
"""
import argparse, math, os, subprocess, sys, time, csv
import numpy as np, pandas as pd, cv2

HERE = os.path.dirname(os.path.abspath(__file__))
DESK = os.path.expanduser('~/Desktop')
DEF_DATA = DESK + '/ayolom_postprocess/8_T7후처리완료_MinRun1_20261126/결과/t7_post_all.csv'
DEF_VIDEO = DESK + '/표준데이터_rgb_5fps.mp4'
FDT = 0.2; SUB = 4; DT = FDT / SUB; KMH = 1 / 3.6; DMAX = 27.0; PATH_XMAX = 7.0

SRC = {1: '측정', 2: '예측', 0: '그 외'}
STAT = {0: 'X', 1: 'H', 2: 'L', 3: 'V_H', 4: 'V_L'}
PST = {0: '없음', 1: '유효', 2: '유지', 3: '직진 보정', 4: 'H 확정'}


def poly(c, x): return c[0] + c[1] * x + c[2] * x * x + c[3] * x ** 3


class Data:
    def __init__(s, path, f0, f1):
        d = pd.read_csv(path)
        d = d[(d.frame >= f0) & (d.frame <= f1)].sort_values('frame').reset_index(drop=True)
        if len(d) == 0 or (np.diff(d.frame) != 1).any(): sys.exit(f'프레임이 비었거나 끊김: {path} {f0}~{f1}')
        s.f0 = int(d.frame.iloc[0]); s.n = len(d)
        g = lambda p: d[[p + str(i) for i in range(4)]].to_numpy(float)
        s.tl, s.tr, s.path = g('tl'), g('tr'), g('path')
        s.srcL, s.srcR = d.srcL.to_numpy(int), d.srcR.to_numpy(int)
        s.stL, s.stR, s.pst = d.statusL.to_numpy(int), d.statusR.to_numpy(int), d.pathState.to_numpy(int)
        s.W = d.W.to_numpy(float)


class Sim:
    def __init__(s, D, a):
        s.D = D; s.vset = a.vset; s.ld = a.lookahead; s.wb = a.wheelbase; s.seed = a.seed; s.x0 = a.x0
        s.spd_amp = a.speed_err; s.str_amp = a.steer_err; s.clen = a.car_len; s.cwid = a.car_wid
        s.run(0)

    @property
    def ds(s): return s.vset * KMH * FDT                                  # 한 프레임 동안 가는 거리 (타일 길이)

    def noise_at(s, arr, t):
        i = int(t); a = t - i; return arr[i] * (1 - a) + arr[i + 1] * a

    def lane_at(s, sw, side):                                             # 세계 s 위치의 차선 Y (그 자리 타일의 프레임 값)
        j = int(math.floor((sw - s.x0) / s.ds))
        if j < 0 or j >= s.D.n: return float('nan'), -1
        return poly((s.D.tl if side == 'L' else s.D.tr)[j], sw - j * s.ds), j

    def run(s, start):
        D = s.D; s.start = start; vs = s.vset * KMH; L = s.wb
        rng = np.random.default_rng(s.seed); n = int(D.n * FDT) + 3
        s.ns, s.ne = rng.uniform(-1, 1, n), rng.uniform(-1, 1, n)          # 절대 시간 기준 → 어디서 시작해도 같은 시각엔 같은 오차
        N = (D.n - start) * SUB
        A = {k: np.full(N, np.nan) for k in ('s', 'y', 'psi', 'v', 'err', 'dcmd', 'dapp', 'tx', 'ty', 'offL', 'offR')}
        A['valid'] = np.zeros(N, bool); A['dep'] = np.zeros(N, bool)
        x, y, psi, dprev = start * FDT * vs, 0.0, 0.0, 0.0
        Xg = np.linspace(0, 14, 701)
        for j in range(N):
            t = start * FDT + j * DT; k = start + j // SUB; sk = k * FDT * vs
            v = (s.vset + s.spd_amp * s.noise_at(s.ns, t)) * KMH; e = s.str_amp * s.noise_at(s.ne, t)
            c = D.path[k]
            if np.isfinite(c).all():
                X = (x - sk) + Xg; Y = poly(c, X); dx, dy = X - (x - sk), Y - y
                cs, sn = math.cos(psi), math.sin(psi); lx = cs * dx + sn * dy; ly = -sn * dx + cs * dy
                i = int(np.argmin(np.abs(lx - s.ld)))
                dcmd = math.degrees(math.atan(2 * L * ly[i] / (lx[i] ** 2 + ly[i] ** 2)))
                dcmd = max(-DMAX, min(DMAX, dcmd)); A['tx'][j], A['ty'][j] = sk + X[i], Y[i]; A['valid'][j] = True
            else:
                dcmd = dprev
            dprev = dcmd; dapp = dcmd + e
            ext = s.cwid / 2 * abs(math.cos(psi)) + s.clen / 2 * abs(math.sin(psi))
            yl, _ = s.lane_at(x, 'L'); yr, _ = s.lane_at(x, 'R')
            A['offL'][j], A['offR'][j] = yl - (y + ext), (y - ext) - yr
            A['dep'][j] = (np.isfinite(yl) and yl - (y + ext) < 0) or (np.isfinite(yr) and (y - ext) - yr < 0)
            for kk, vv in (('s', x), ('y', y), ('psi', psi), ('v', v / KMH), ('err', e), ('dcmd', dcmd), ('dapp', dapp)): A[kk][j] = vv
            x += v * math.cos(psi) * DT; y += v * math.sin(psi) * DT; psi += v / L * math.tan(math.radians(dapp)) * DT
        s.A = A; s.N = N
        d = A['dep']; s.dep_events = int(np.sum(d[1:] & ~d[:-1]) + (d[0] if N else 0))

    def idx(s, t_abs):                                                   # 절대 시간 → 이번 실행의 배열 번호 (없으면 None)
        j = int(round((t_abs - s.start * FDT) / DT))
        return j if 0 <= j < s.N else None

    def export(s, path, f_from=None, f_to=None):
        A = s.A; D = s.D
        with open(path, 'w', newline='') as fh:
            w = csv.writer(fh)
            w.writerow(['t_s', 'frame', 'sub', 's_m', 'y_m', 'psi_deg', 'v_kmh', 'steer_err_deg', 'delta_cmd_deg', 'delta_applied_deg',
                        'cmd_valid', 'margin_L_m', 'margin_R_m', 'departure', 'srcL', 'srcR', 'statusL', 'statusR', 'pathState'])
            for j in range(s.N):
                k = s.start + j // SUB; f = D.f0 + k
                if (f_from and f < f_from) or (f_to and f > f_to): continue
                w.writerow([f'{(s.start * FDT + j * DT):.2f}', f, j % SUB] + [f'{A[q][j]:.4f}' for q in ('s', 'y')] +
                           [f'{math.degrees(A["psi"][j]):.3f}'] + [f'{A[q][j]:.3f}' for q in ('v', 'err', 'dcmd', 'dapp')] +
                           [int(A['valid'][j]), f'{A["offL"][j]:.3f}', f'{A["offR"][j]:.3f}', int(A['dep'][j]),
                            D.srcL[k], D.srcR[k], STAT[D.stL[k]], STAT[D.stR[k]], D.pst[k]])


def summary(sim, f_from, f_to):
    A, D = sim.A, sim.D
    fr = D.f0 + sim.start + np.arange(sim.N) // SUB; m = (fr >= f_from) & (fr <= f_to)
    d = A['dep'] & m; ev = np.flatnonzero(d & ~np.r_[False, d[:-1]])
    lines = [f'구간 {f_from}~{f_to} · 시드 {sim.seed} · 설정 {sim.vset} km/h · 주시 {sim.ld} m',
             f'  |y| 최대 {np.nanmax(np.abs(A["y"][m])):.2f} m · 조향 명령 최대 {np.nanmax(np.abs(A["dcmd"][m])):.1f}° · 명령 없음 {100 * np.mean(~A["valid"][m]):.1f}%',
             f'  차선 이탈 {len(ev)}회 (이탈 시간 {np.sum(d) * DT:.1f} s)']
    for e in ev[:30]: lines.append(f'    프레임 {fr[e]}  y {A["y"][e]:+.2f} m  여유 L {A["offL"][e]:+.2f} R {A["offR"][e]:+.2f}')
    return '\n'.join(lines)


# ───────────────────────────── 화면 ─────────────────────────────
def gui(sim, video_path, a):
    import pygame
    pygame.init(); pygame.key.set_repeat(250, 40)
    RW, RH, PW, TH = 560, 820, 700, 64
    W, H = RW + PW, RH + TH
    scr = pygame.display.set_mode((W, H)); pygame.display.set_caption('차선 시뮬레이터 — 스테이트머신 L1·R1')
    try: fp = subprocess.run(['fc-match', '-f', '%{file}', 'Noto Sans CJK KR:style=Regular'], capture_output=True, text=True).stdout.strip()
    except Exception: fp = None
    F = lambda sz: pygame.font.Font(fp if fp and os.path.exists(fp) else None, sz)
    f12, f14, f16, f20 = F(12), F(14), F(16), F(20)
    D = sim.D; cap = cv2.VideoCapture(video_path); vlast = [-9, None]
    BG, ROAD = (22, 24, 30), (44, 48, 58)
    COL = {'L': (70, 140, 255), 'R': (255, 150, 40)}
    S = [80.0]                                                            # px/m
    t_abs = [(max(a.goto, D.f0) - D.f0) * FDT]; playing = [False]; rate = [1.0]; typing = [None]; show_help = [False]; drag = [False]; msg = [('', 0)]
    TL = pygame.Rect(10, RH + 30, W - 20, 24)

    def mix(c, k, bg=ROAD): return tuple(int(bg[i] + (c[i] - bg[i]) * k) for i in range(3))

    def strip_surface():
        surf = pygame.Surface((TL.w, TL.h))
        for px in range(TL.w):
            k = min(D.n - 1, int(px / TL.w * D.n)); m = int(D.srcL[k] == 1) + int(D.srcR[k] == 1)
            surf.fill(((190, 70, 60), (200, 170, 50), (60, 170, 90))[m], (px, 0, 1, TL.h))
        return surf
    strip = strip_surface()

    def dep_marks():
        xs = set(); d = sim.A['dep']
        for j in np.flatnonzero(d & ~np.r_[False, d[:-1]]): xs.add(TL.x + int((sim.start + j // SUB) / D.n * TL.w))
        return sorted(xs)
    marks = [dep_marks()]

    def rerun(start, note):
        t0 = time.time(); sim.run(start); marks[0] = dep_marks(); msg[0] = (f'{note} ({time.time() - t0:.1f} s 계산, 이탈 {sim.dep_events}회)', time.time())

    def video_frame(k):
        f = D.f0 + k
        if f != vlast[0]:
            if f != vlast[0] + 1: cap.set(cv2.CAP_PROP_POS_FRAMES, f)
            ok, im = cap.read(); vlast[0] = f
            vlast[1] = pygame.image.frombuffer(cv2.cvtColor(im, cv2.COLOR_BGR2RGB).tobytes(), (im.shape[1], im.shape[0]), 'RGB') if ok else None
        return vlast[1]

    def txt(s_, pos, f=f14, c=(225, 225, 225)): scr.blit(f.render(s_, True, c), pos)

    def draw_road(t):
        sc = S[0]; vs = sim.vset * KMH; s_rec = t * vs; ds = sim.ds; k = min(int(t / FDT + 1e-9), D.n - 1)
        base = RH - 2.2 * sc
        P = lambda sw, yw: (RW / 2 - yw * sc, base - (sw - s_rec) * sc)
        pygame.draw.rect(scr, BG, (0, 0, RW, RH))
        s_lo, s_hi = s_rec - 2.6, s_rec + base / sc + 0.2
        for m in range(int(math.floor(s_lo - s_rec)), int(s_hi - s_rec) + 1):      # 1 m 눈금 (녹화 차 기준 앞 거리)
            yy = base - m * sc; pygame.draw.line(scr, (34, 37, 45), (0, yy), (RW, yy)); txt(f'{m:+d} m', (4, yy - 14), f12, (90, 95, 110))
        j0, j1 = max(0, int((s_lo - sim.x0) / ds)), min(D.n - 1, int((s_hi - sim.x0) / ds) + 1)
        hw = 0.07; gap = 1.2 / sc
        for j in range(j0, j1 + 1):
            sa = j * ds + sim.x0; sb = sa + ds - gap; fut = j > k
            yl = (poly(D.tl[j], sa - j * ds), poly(D.tl[j], sb - j * ds)); yr = (poly(D.tr[j], sa - j * ds), poly(D.tr[j], sb - j * ds))
            if np.isfinite(yl).all() and np.isfinite(yr).all():
                pygame.draw.polygon(scr, ROAD if not fut else (34, 37, 45), [P(sa, yl[0]), P(sb, yl[1]), P(sb, yr[1]), P(sa, yr[0])])
            for side, yy, src in (('L', yl, D.srcL[j]), ('R', yr, D.srcR[j])):
                if not np.isfinite(yy).all(): continue
                q = [P(sa, yy[0] + hw), P(sb, yy[1] + hw), P(sb, yy[1] - hw), P(sa, yy[0] - hw)]
                c = COL[side] if src == 1 else mix(COL[side], 0.5) if src == 2 else (150, 150, 150)
                if fut: c = mix(c, 0.45, BG)
                if src == 0: pygame.draw.polygon(scr, c, q, 1)
                else: pygame.draw.polygon(scr, c, q)
        cy = P(s_rec + sim.x0, 0)[1]                                                # 카메라가 지금 보는 줄 (이 위 = 아직 안 본 미래 타일)
        for xx in range(0, RW, 14): pygame.draw.line(scr, (120, 200, 255), (xx, cy), (xx + 7, cy))
        txt(f'카메라 {sim.x0:g} m (위 = 미래 프레임)', (RW - 200, cy - 18), f12, (120, 200, 255))
        c = D.path[k]; sk = k * ds                                                  # 지금 프레임 경로 (0x320, 녹화 차 기준)
        if np.isfinite(c).all():
            Xs = np.linspace(0, PATH_XMAX, 50)
            pts = [P(sk + X, poly(c, X)) for X in Xs]
            pygame.draw.lines(scr, (40, 110, 60), False, pts[:26], 2); pygame.draw.lines(scr, (80, 230, 120), False, pts[25:], 3)
        gh = [P(s_rec + dx, dy) for dx, dy in ((sim.clen / 2, sim.cwid / 2), (sim.clen / 2, -sim.cwid / 2), (-sim.clen / 2, -sim.cwid / 2), (-sim.clen / 2, sim.cwid / 2))]
        pygame.draw.polygon(scr, (120, 120, 130), gh, 1)                           # 녹화 차 (데이터가 찍힌 자리)
        j = sim.idx(t)
        if j is None: txt('이 시각에는 시뮬레이터 차가 없음 → R (이 프레임부터 시작)', (20, 20), f16, (255, 200, 80)); return
        A = sim.A; x, y, psi = A['s'][j], A['y'][j], A['psi'][j]
        if np.isfinite(A['tx'][j]):
            pygame.draw.line(scr, (255, 255, 120), P(x, y), P(A['tx'][j], A['ty'][j]), 1); pygame.draw.circle(scr, (255, 255, 120), P(A['tx'][j], A['ty'][j]), 6, 2)
        f_, n_ = (math.cos(psi), math.sin(psi)), (-math.sin(psi), math.cos(psi)); L2, W2 = sim.clen / 2, sim.cwid / 2
        cn = [P(x + f_[0] * a_ * L2 + n_[0] * b_ * W2, y + f_[1] * a_ * L2 + n_[1] * b_ * W2) for a_, b_ in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
        pygame.draw.polygon(scr, (235, 70, 70) if A['dep'][j] else (235, 235, 235), cn)
        pygame.draw.line(scr, (40, 40, 40), cn[0], cn[1], 3)

    def plot(rect, key, lim, label, unit, t):
        pygame.draw.rect(scr, (30, 33, 40), rect); x0, y0, w, h = rect
        pygame.draw.line(scr, (70, 70, 80), (x0, y0 + h / 2), (x0 + w, y0 + h / 2)); pygame.draw.line(scr, (200, 200, 200), (x0 + w / 2, y0), (x0 + w / 2, y0 + h))
        span = 20.0; j0 = sim.idx(max(sim.start * FDT, t - span / 2)); jt = int(round((t - sim.start * FDT) / DT))
        txt(f'{label} (±{lim:g} {unit}, ±{span / 2:g} s)', (x0 + 4, y0 + 2), f12, (160, 160, 170))
        if j0 is None: return
        j1 = min(sim.N - 1, jt + int(span / 2 / DT)); seq = sim.A[key]
        pts = [(x0 + w / 2 + (sim.start * FDT + jj * DT - t) / span * w, y0 + h / 2 - max(-1, min(1, seq[jj] / lim)) * h / 2)
               for jj in range(j0, j1 + 1, 1) if np.isfinite(seq[jj])]
        if len(pts) > 1: pygame.draw.lines(scr, (120, 220, 255), False, pts, 1)

    def draw_panel(t):
        X0 = RW + 10; pygame.draw.rect(scr, BG, (RW, 0, PW, RH))
        k = min(int(t / FDT + 1e-9), D.n - 1); im = video_frame(k)
        if im: scr.blit(im, (X0, 8))
        y = 400
        txt(f'프레임 {D.f0 + k}  ({D.f0}~{D.f0 + D.n - 1})   t {t:6.1f} s   {"재생" if playing[0] else "멈춤"} x{rate[0]:g}', (X0, y), f20); y += 30
        for side, src, st, tl in (('L1', D.srcL[k], D.stL[k], D.tl[k]), ('R1', D.srcR[k], D.stR[k], D.tr[k])):
            c0 = f'C0 {tl[0]:+.2f} C1 {tl[1]:+.3f} C2 {tl[2]:+.4f}' if np.isfinite(tl).all() else '없음'
            txt(f'{side}  스테이트머신 {SRC.get(src, src)}  ·  후처리 {STAT[st]}  ·  {c0}', (X0, y), f14, COL[side[0]]); y += 21
        txt(f'경로 {PST.get(D.pst[k], D.pst[k])}  ·  W {D.W[k]:.2f} m', (X0, y)); y += 25
        j = sim.idx(t)
        if j is not None:
            A = sim.A
            txt(f'차  속도 {A["v"][j]:.2f} km/h (설정 {sim.vset:g} ± {sim.spd_amp:g})  ·  녹화 차보다 {A["s"][j] - t * sim.vset * KMH:+.2f} m', (X0, y)); y += 21
            txt(f'    조향 명령 {A["dcmd"][j]:+.2f}°  + 오차 {A["err"][j]:+.2f}°  = {A["dapp"][j]:+.2f}°' + ('' if A['valid'][j] else '   (경로 없음 → 직전 유지)'), (X0, y)); y += 21
            txt(f'    횡 위치 {A["y"][j]:+.2f} m  ·  헤딩 {math.degrees(A["psi"][j]):+.1f}°  ·  여유 L {A["offL"][j]:+.2f} m  R {A["offR"][j]:+.2f} m',
                (X0, y), f14, (255, 110, 110) if A['dep'][j] else (225, 225, 225)); y += 21
        txt(f'실행: 시작 {D.f0 + sim.start} · 시드 {sim.seed} · 주시 {sim.ld:g} m · 축거 {sim.wb:g} m · 이탈 {sim.dep_events}회', (X0, y), f14, (160, 200, 160)); y += 26
        plot((X0, y, PW - 20, 90), 'y', 1.0, '횡 위치 y', 'm', t); y += 96
        plot((X0, y, PW - 20, 90), 'dapp', 10.0, '적용 조향', '°', t); y += 100
        if typing[0] is not None: txt(f'이동할 프레임: {typing[0]}_  (Enter)', (X0, y), f16, (255, 220, 120))
        elif msg[0][0] and time.time() - msg[0][1] < 4: txt(msg[0][0], (X0, y), f14, (255, 220, 120))
        txt('H 도움말 · Space 재생 · ←→ 1프레임 · Shift ±10 · PgUp/Dn ±100 · 타임라인 클릭', (X0, RH - 20), f12, (130, 130, 140))

    def draw_timeline(t):
        pygame.draw.rect(scr, BG, (0, RH, W, TH)); scr.blit(strip, TL.topleft)
        txt('타임라인  초록 = 양쪽 측정 · 노랑 = 한쪽 · 빨강 = 측정 없음 (스테이트머신 src)  ·  빨간 눈금 = 차선 이탈  ·  하늘색 = 실행 시작', (10, RH + 8), f12, (150, 150, 160))
        for xx in marks[0]: pygame.draw.line(scr, (255, 60, 60), (xx, TL.y - 6), (xx, TL.y))
        sx = TL.x + int(sim.start / D.n * TL.w); pygame.draw.line(scr, (80, 200, 255), (sx, TL.y - 6), (sx, TL.bottom + 4), 2)
        cx = TL.x + int(t / FDT / D.n * TL.w); pygame.draw.rect(scr, (255, 255, 255), (cx - 1, TL.y - 3, 3, TL.h + 6))

    HELP = ['Space 재생/멈춤 · ←/→ 1프레임 · Shift+←/→ 10 · PgUp/PgDn 100 · Home/End',
            '+/- 재생 배속 · 타임라인 클릭·끌기 = 이동 · G 숫자 Enter = 프레임 이동',
            'R 지금 프레임부터 차를 녹화 차 자리에 놓고 다시 시작 · 0 처음(2502)부터 다시',
            'N 새 시드(오차) · [ ] 설정 속도 ∓0.1 km/h · ; \' 주시거리 ∓0.5 m · Z/X 확대/축소',
            'E 이번 실행 CSV 저장 (out/) · H 도움말 닫기 · Q/Esc 끝',
            '',
            '타일: 진한색 = 스테이트머신 측정 · 연한색 = 예측 · 회색 테두리 = 그 외(가상) · 흐린 것 = 카메라 줄 위(미래)',
            '초록 선 = 지금 프레임 경로 C0~C3 (진한 부분 3.5~7 m 유효) · 노란 원 = Pure Pursuit 주시점',
            '흰 직사각형 = 시뮬레이터 차 (이탈하면 빨강) · 회색 테두리 = 녹화 차 자리']

    clock = pygame.time.Clock(); tmax = (D.n - 1) * FDT + FDT - DT
    while True:
        dtw = clock.tick(60) / 1000.0
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT: return
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and TL.inflate(0, 16).collidepoint(ev.pos): drag[0] = True
            if ev.type == pygame.MOUSEBUTTONUP and ev.button == 1: drag[0] = False
            if ev.type == pygame.KEYDOWN:
                kk, mod = ev.key, ev.mod
                if typing[0] is not None:
                    if kk == pygame.K_RETURN:
                        try: t_abs[0] = (min(max(int(typing[0]), D.f0), D.f0 + D.n - 1) - D.f0) * FDT
                        except ValueError: pass
                        typing[0] = None
                    elif kk == pygame.K_ESCAPE: typing[0] = None
                    elif kk == pygame.K_BACKSPACE: typing[0] = typing[0][:-1]
                    elif ev.unicode.isdigit(): typing[0] += ev.unicode
                    continue
                st = 10 if mod & pygame.KMOD_SHIFT else 1
                if kk in (pygame.K_q, pygame.K_ESCAPE): return
                elif kk == pygame.K_SPACE: playing[0] = not playing[0]
                elif kk == pygame.K_RIGHT: t_abs[0] = (int(t_abs[0] / FDT + 1e-9) + st) * FDT
                elif kk == pygame.K_LEFT: t_abs[0] = (math.ceil(t_abs[0] / FDT - 1e-9) - st) * FDT
                elif kk == pygame.K_PAGEUP: t_abs[0] += 100 * FDT
                elif kk == pygame.K_PAGEDOWN: t_abs[0] -= 100 * FDT
                elif kk == pygame.K_HOME: t_abs[0] = 0
                elif kk == pygame.K_END: t_abs[0] = tmax
                elif kk in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS): rate[0] = min(32, rate[0] * 2)
                elif kk in (pygame.K_MINUS, pygame.K_KP_MINUS): rate[0] = max(0.125, rate[0] / 2)
                elif kk == pygame.K_g: typing[0] = ''; playing[0] = False
                elif kk == pygame.K_h: show_help[0] = not show_help[0]
                elif kk == pygame.K_r: rerun(min(int(t_abs[0] / FDT + 1e-9), D.n - 1), f'프레임 {D.f0 + int(t_abs[0] / FDT + 1e-9)} 부터 다시 시작')
                elif kk == pygame.K_0: rerun(0, '처음부터 다시')
                elif kk == pygame.K_n: sim.seed += 1; rerun(sim.start, f'시드 {sim.seed}')
                elif kk == pygame.K_LEFTBRACKET: sim.vset = round(max(0.3, sim.vset - 0.1), 2); rerun(sim.start, f'설정 속도 {sim.vset} km/h')
                elif kk == pygame.K_RIGHTBRACKET: sim.vset = round(sim.vset + 0.1, 2); rerun(sim.start, f'설정 속도 {sim.vset} km/h')
                elif kk == pygame.K_SEMICOLON: sim.ld = max(0.5, sim.ld - 0.5); rerun(sim.start, f'주시거리 {sim.ld} m')
                elif kk == pygame.K_QUOTE: sim.ld += 0.5; rerun(sim.start, f'주시거리 {sim.ld} m')
                elif kk == pygame.K_z: S[0] = min(300, S[0] * 1.25)
                elif kk == pygame.K_x: S[0] = max(15, S[0] / 1.25)
                elif kk == pygame.K_e:
                    os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
                    p = os.path.join(HERE, 'out', f'sim_{D.f0 + sim.start}_seed{sim.seed}_{time.strftime("%Y%m%d_%H%M%S")}.csv'); sim.export(p)
                    msg[0] = (f'저장: {p}', time.time())
        if drag[0]:
            mx = pygame.mouse.get_pos()[0]; t_abs[0] = int((mx - TL.x) / TL.w * D.n) * FDT
        if playing[0]: t_abs[0] += dtw * rate[0]
        t_abs[0] = min(max(t_abs[0], 0.0), tmax)
        if t_abs[0] >= tmax: playing[0] = False
        t = round(t_abs[0] / DT) * DT
        draw_road(t); draw_panel(t); draw_timeline(t)
        if show_help[0]:
            box = pygame.Rect(30, 120, W - 60, 30 + 24 * len(HELP)); pygame.draw.rect(scr, (15, 15, 20), box); pygame.draw.rect(scr, (120, 120, 140), box, 1)
            for i, l in enumerate(HELP): txt(l, (box.x + 16, box.y + 14 + 24 * i), f16)
        pygame.display.flip()
        if a.screenshot:
            pygame.image.save(scr, a.screenshot); return


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--data', default=DEF_DATA); ap.add_argument('--video', default=DEF_VIDEO)
    ap.add_argument('--start', type=int, default=2500, help='데이터 첫 프레임 (데이터는 2502 부터라 2502)'); ap.add_argument('--end', type=int, default=7000)
    ap.add_argument('--goto', type=int, default=0, help='처음 보여 줄 프레임')
    ap.add_argument('--vset', type=float, default=2.0, help='설정 속도 km/h (타일이 내려오는 속도)')
    ap.add_argument('--speed-err', type=float, default=0.2, help='속도 오차 ± km/h (기본 → 1.8~2.2)'); ap.add_argument('--steer-err', type=float, default=1.0, help='조향 오차 ± deg')
    ap.add_argument('--lookahead', type=float, default=3.5); ap.add_argument('--wheelbase', type=float, default=0.44)
    ap.add_argument('--x0', type=float, default=3.5, help='타일로 쓰는 카메라 앞 거리 m')
    ap.add_argument('--car-len', type=float, default=0.7); ap.add_argument('--car-wid', type=float, default=0.5)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--headless', action='store_true', help='화면 없이 계산 → CSV·요약'); ap.add_argument('--screenshot', default='', help='한 장 그려 저장하고 끝 (확인용)')
    a = ap.parse_args()
    D = Data(a.data, a.start, a.end); sim = Sim(D, a)
    if a.headless:
        print(summary(sim, D.f0, D.f0 + D.n - 1))
        os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
        p = os.path.join(HERE, 'out', f'sim_{D.f0}-{D.f0 + D.n - 1}_seed{a.seed}.csv'); sim.export(p); print('CSV:', p); return
    gui(sim, a.video, a)


if __name__ == '__main__':
    main()
