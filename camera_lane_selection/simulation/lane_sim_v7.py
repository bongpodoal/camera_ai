#!/usr/bin/env python3
# 최신화: 2026-12-09 00:21 — 시뮬레이터 v7 (state_node 도로 주행 · 실차 설정 · 맥북 실행)
"""차선 시뮬레이터 v7 (2026-12-08) — v6 구조 변경 (사용자 요청)
  ① 기본 화면 = 위에서 내려오는 도로: 도로 = 녹화 영상으로 state_node(lane_std_core) 를 돌린 L1·R1 을 프레임마다 이어 붙인 것.
     화면은 시뮬레이터 차를 따라 올라가고(도로가 위에서 내려옴), 앞으로 올 도로도 전부 보임(아직 안 찍힌 프레임은 흐리게). V = 실차 시점(v6) 과 바꾸기
  ② 조향 = 실차처럼 후처리 path/center → 0x320 Request 2 일 때만 (2026-12-08 사용자 결정). --steer state 또는 P 키 = state_node L1·R1 가운데를 주시거리 Pure Pursuit 로
  ④ 안전 요원 개입 (폐루프): 차선 이탈 또는 녹화 경로에서 2 m·도로 대비 헤딩 30° 를 넘으면 개입 1회로 세고 그 시각 녹화 차 자리로 되돌림 (--no-takeover 로 끔)
     이유: 녹화 후보를 차 자리로 옮기는 방식이라 녹화 경로에서 멀어지면 카메라가 볼 장면을 만들 수 없음
  ③ 실차와 같게 (2026-12-08 사용자 "실제 주행 환경과 최대한 비슷하게", 기준 = real_car_workspaces run_live.sh · live_params.sh · 노드 소스):
     폐루프 기본 (시뮬레이터 차 카메라가 본 후보, 화각 ±33°·2.5 m 밖 버림) · 조향 = post → 0x320 (lane_can_tx_node) · state_node ego 입력 없음 (EGO_GPS=0)
     후보정 켬 (POSTCORR=1: 직선/곡선 판정 + 직선 C0 안정화 0.3 m·3프레임, lane_post_node 입구) · 0x320 즉시 송신 (SEND_ON_NEW=1, 최소 간격 10 ms) + 50 ms 주기
     헤딩 지연 보정 = lane_can_tx_node 방식 (HEADING_COMP=1: GPS 헤딩 1 s 늦음, 1.5 s 기울기 요레이트 × 지연, ±10°, 송신마다) · state invalid → Request 0 바로
     10 ms 단위 진행 (도착·송신 시각을 50 ms 로 반올림하지 않음) · 속도 2 km/h(MAX_SPEED 200) · 지연 350 ms(12-02 실측) · 배율 1.0 · 가드 |C0|≤3 |C1|≤2 |C2|≤5 |C3|≤5
     확인 못 한 것(가정): AURIX 주시거리 3.5 m·Pure Pursuit 식 · Request 0 때 직전 조향 유지 · 조향 구동 지연 없음 · 속도 ±0.2 km/h·조향 ±1° 오차
(아래는 v6 설명)
차선 시뮬레이터 v6 (2026-12-03) — v5 + ① 직선 C0 안정화 기본 끔 (사용자: 0.3 보정은 후보정 노드로 옮김 → 검증은 state_node 출력까지만)
  ② 스테이트머신 = core_v6/libstd_v6.so (ROS2 gen/std 복사본에 '차선 번호 바뀜 검사'만 추가, 원본 수정 없음). J 키 = 검사 켬/끔
     → 2026-12-03 사용자: 이 검사는 취소, 기본 끔 (끔 = 원래 코드와 출력 완전 일치). heading 입력 방식으로 다시 설계 중
  ⑤ 헤딩 입력 가정 (2026-12-03 사용자): 기본 --ego gpsyaw = 스테이트머신에 /ego/yaw(GPS 헤딩, 1.0 s 늦음)만 넣음, 속도는 없음(기본 1.0 m/s)
     U 키 = gpsyaw → none(실차 지금) → actual → gps(헤딩+속도) 순환. 폐루프에서만 의미 (개루프 = 녹화 차 직진 가정이라 헤딩 0 이 맞음)
  ③ S자 시험: 차 조향에 좌우 흔들림(±weave_deg, 주기 weave_period s)을 더함. Y 키 = 켬/끔 (폐루프에서 의미 있음)
  ④ 폐루프 후보는 카메라 화각(좌우 ±33°, 앞 2.5 m 이상) 밖 부분을 잘라냄 → 크게 틀어지면 반대편 차선이 시야에서 사라짐 (실차와 같게)
(아래는 v5 설명)
차선 시뮬레이터 v5 — v4 + ① 카메라 영상 위에 스테이트머신 L1·R1 투영 ② 개루프 모드(기본).
  개루프: 스테이트머신 입력 = 녹화 차가 본 후보 그대로 (차 움직임이 L1·R1 에 영향 없음) → 스테이트머신 출력 자체 점검용. O 키 = 폐루프(v4)와 바꾸기.
  투영: lane_cand 와 같은 카메라 모델(fx 516.95 · fy 516.80 · cx 331.56 · cy 191.54, 높이·피치 = --cam-height/--cam-pitch) 의 역변환 (lane_live_viewer proj 와 같은 식).
        폐루프에서는 차 기준 L1·R1 을 그 장면을 찍은 녹화 차 기준으로 되돌려 투영.
(아래는 v4 설명)
차선 시뮬레이터 v4 — v3 + 인식 파이프라인을 시뮬레이터 안에서 실차와 같은 C++ 코드로 매 프레임 실행 (폐루프).
  칩 확률맵(ayolom_result/전체_2502-7007_672x384/lane_mask/*_prob.png) → lane_cand(후보, 카메라 높이·피치) → 시뮬레이터 차 자세로 옮김
  → lane_std_core(스테이트머신) → lane_post_entry(후처리) → 0x320.  C++ 는 ROS2 작업공간 gen/ 을 core/build.sh 로 빌드한 것 (원본 수정 없음).
  /ego/speed·/ego/yaw: --ego none (실차 run_live 와 같음: 발행 노드 없음 → 스테이트머신 기본 1.0 m/s·헤딩 변화 0) | actual (시뮬레이터 차 실제 속도·헤딩).
  참고용 도로·이탈 판정 = 같은 파이프라인을 녹화 차 그대로(개루프, ego none) 돌린 L1·R1.  녹화 당시 GPS·IMU 기록은 없어 녹화 차는 곧게 갔다고 가정.
(아래는 v3 설명)
차선 시뮬레이터 v3 — v2(실차 환경) + 실차 시점 화면: 차는 화면에 고정, 새 프레임 결과(/lane/post)가 올 때마다 차선 전체가 바뀐다.
  화면의 L1·R1·중앙선 = 지금 차가 가진 최신 결과(찍힌 순간 차 기준 계수를 지금 차 기준으로 그대로 해석 — AURIX 와 같은 시점).
  회색 = 참고용 도로(녹화 데이터를 이어 붙인 세계 차선을 지금 차 기준으로 옮긴 것). V 키 = 위에서 내려오는 도로 시점(v2)과 바꾸기.


데이터: t7_post_all.csv (2502~7007, 5 fps) — 스테이트머신 L1(tl)·R1(tr)·src, 후처리 상태·점수·경로(path)·중앙선(center), 프레임별 처리 시간(ms_*)
영상:   ~/Desktop/표준데이터_rgb_5fps.mp4 (영상 프레임 번호 = 데이터 frame)

실차와 맞춘 것 (출처):
  ① 카메라 5 fps. 프레임 k 는 시뮬레이터 차가 그 순간 있던 자리에서 찍힌다 → 녹화 데이터(녹화 차 기준)를 그 순간 차 자세로 옮겨 다시 맞춤(3차).
  ② 지연: 프레임 k 의 결과는 찍힌 뒤 350 ms (2026-12-02 실측) 뒤에 /lane/post 로 나온다. --latency-ms 0 이면 데이터의 프레임별 처리 시간(ms_*, 중앙값 349 ms).
  ③ lane_can_tx_node (20 Hz): status 가 Good·Normal 이고 center_score>0 → Request 2, 아니면 Request 0 (계수 0).
     계수 = path → 없으면 center → 둘 다 없으면 0. coef_scale 곱한 뒤 AURIX 가드 한계 |C0|≤3 |C1|≤2 |C2|≤5 |C3|≤5 로 자름.
     /lane/post 가 0.5 s(stale_timeout_s) 넘게 안 오면 Request 0.
     status: Good = 좌우 후처리 상태 모두 H·L / Bad = 좌우 모두 X 가 3프레임 이상 연속 / 그 밖 Normal (post_status_code.m 규칙), center_score = min(scoreL, scoreR)
  ④ AURIX 는 받은 C0~C3 를 '지금' 차 좌표로 쓴다 (지연 동안 차가 움직인 만큼 어긋남). --heading-comp 면 그 어긋남을 이상적으로 보정(실차는 GPS 헤딩, 약 1 s 늦음).
  ⑤ 조향: Pure Pursuit δ = atan(2·L·y / (Ld² + y²)), y = C(Ld) — lane_live_viewer 의 '차와 같은 식'. 축거 0.44 m, ±27°.
     ※ AURIX 펌웨어(VehicleManager.h)가 이 PC 에 없어 주시거리 Ld 는 live_params LOOKAHEAD(3.5 m) 를 기본으로 함 (--lookahead 로 바꿈).
     ※ Request 0 일 때 AURIX 동작도 확인 못 함 → --inactive hold(직전 조향 유지, 기본) | straight(0°)
  ⑥ 속도: MAX_SPEED 200 (2 km/h) ± 0.2 km/h, 조향 오차 ±1° — 1초마다 새 목표, 그 사이 직선으로 오감 (같은 시드 = 같은 오차). 차 운동은 자전거 모델 10 ms.
세계 좌표 가정: 녹화 차는 설정 속도로 곧게 갔다고 놓는다 (녹화 당시 속도·헤딩 기록 없음).

실행:  python3 lane_sim_v2.py          (H 도움말)
       python3 lane_sim_v2.py --headless --start 3000 --end 3500
"""
import argparse, math, os, subprocess, sys, time, csv, warnings
warnings.filterwarnings('ignore', message='Polyfit may be poorly conditioned')
import numpy as np, pandas as pd, cv2
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'core'))
from lane_core import Core, Cand, prob_png
import ctypes, lane_core as _lc


class Core6(Core):
    """Core 와 같되 스테이트머신만 core_v6/libstd_v6.so (차선 번호 바뀜 검사 추가본)."""
    def __init__(s):
        super().__init__()
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'core_v6', 'libstd_v6.so')
        if not os.path.exists(p): subprocess.run(['bash', os.path.join(os.path.dirname(p), 'build_v6.sh')], check=True)
        s.std = ctypes.CDLL(p, mode=ctypes.RTLD_LOCAL); d = ctypes.c_double
        s.std.std_step.argtypes = [d, d, _lc._D, _lc._D, _lc._D, d, d, d, _lc._D]
        s.std.std_set_idcheck.argtypes = [ctypes.c_int]; s.std.std_get_idfix.restype = ctypes.c_int
        s.reset()

    def set_idcheck(s, on): s.std.std_set_idcheck(int(bool(on)))
    def idfix(s): return int(s.std.std_get_idfix())

HERE = os.path.dirname(os.path.abspath(__file__))
DESK = os.path.expanduser('~/Desktop')
DEF_DATA = DESK + '/ayolom_postprocess/8_T7후처리완료_MinRun1_20261126/결과/t7_post_all.csv'
def _first(*ps):                                                             # 있는 첫 경로 (없으면 첫 번째)
    for q in ps:
        if os.path.exists(q % 2502 if '%' in q else q): return q
    return ps[0]
LAB = os.environ.get('LANE_DATA', DESK + '/LAB')                             # 맥북: 데이터가 ~/Desktop/LAB 아래 (LANE_DATA 로 바꿀 수 있음)
DEF_VIDEO = _first(DESK + '/표준데이터_rgb_5fps.mp4', LAB + '/표준데이터_rgb_5fps.mp4')
FDT = 0.2; TXDT = 0.05; PH = 5; PDT = TXDT / PH; KMH = 1 / 3.6; DMAX = 27.0; DPSI_MAX = 0.03; TKO_Y, TKO_PSI = 2.0, 30.0; VLEN = 7.0
GUARD = np.array([3.0, 2.0, 5.0, 5.0])
SRC = {1: '측정', 2: '예측', 0: '그 외'}
STAT = {0: 'X', 1: 'H', 2: 'L', 3: 'V_H', 4: 'V_L'}
PST = {0: '없음', 1: '유효', 2: '유지', 3: '직진 보정', 4: 'H 확정'}
STATUS = ('Good', 'Normal', 'Bad')
CSRC = ('경로', '중앙선', '0', 'state_node 중앙선')


def poly(c, x): return c[0] + c[1] * x + c[2] * x * x + c[3] * x ** 3


def refit(c, pose_from, pose_to, xs=np.linspace(0, VLEN, 36)):
    """pose_from(s, y, psi) 기준 다항식 c 를 pose_to 기준으로 옮겨 3차로 다시 맞춤."""
    s0, y0, p0 = pose_from; s1, y1, p1 = pose_to
    ys = poly(c, xs); wx = s0 + np.cos(p0) * xs - np.sin(p0) * ys; wy = y0 + np.sin(p0) * xs + np.cos(p0) * ys
    dx, dy = wx - s1, wy - y1; lx = np.cos(p1) * dx + np.sin(p1) * dy; ly = -np.sin(p1) * dx + np.cos(p1) * dy
    return np.polyfit(lx, ly, 3)[::-1]


class Data:
    def __init__(s, path, f0, f1):
        d = path if isinstance(path, pd.DataFrame) else pd.read_csv(path)
        d = d[(d.frame >= f0) & (d.frame <= f1)].sort_values('frame').reset_index(drop=True)
        if len(d) == 0 or (np.diff(d.frame) != 1).any(): sys.exit(f'프레임이 비었거나 끊김: {path} {f0}~{f1}')
        s.f0 = int(d.frame.iloc[0]); s.n = n = len(d)
        g = lambda p: d[[p + str(i) for i in range(4)]].to_numpy(float)
        s.tl, s.tr, s.path, s.center = g('tl'), g('tr'), g('path'), g('center')
        s.srcL, s.srcR = d.srcL.to_numpy(int), d.srcR.to_numpy(int)
        s.stL, s.stR, s.pst = d.statusL.to_numpy(int), d.statusR.to_numpy(int), d.pathState.to_numpy(int)
        s.W = d.W.to_numpy(float); s.cscore = np.minimum(d.scoreL.to_numpy(float), d.scoreR.to_numpy(float))
        s.status = np.zeros(n, int); run = 0                                   # 0 Good · 1 Normal · 2 Bad
        for k in range(n):
            run = run + 1 if (s.stL[k] == 0 and s.stR[k] == 0) else 0
            s.status[k] = 0 if (s.stL[k] in (1, 2) and s.stR[k] in (1, 2)) else 2 if run >= 3 else 1
        s.active = (s.status != 2) & np.isfinite(s.cscore) & (s.cscore > 0)
        s.lat = d[['ms_model', 'ms_cand', 'ms_std', 'ms_post']].sum(1).to_numpy(float) / 1000.0 if 'ms_model' in d else np.full(n, 0.35)


PROB = _first(DESK + '/ayolom_result/전체_2502-7007_672x384/lane_mask/%06d_prob.png', LAB + '/전체프레임_2502-7007/lane_mask/%06d_prob.png')
SEG = DESK + '/ayolom_result/구간분류/frame_labels.csv'                     # 11-11 구간 분류 (오프라인, 비교용)
MODE_THR, MODE_N = 0.07, 5                                                   # 직선/곡선 판정 (2026-12-02 사용자): |C1| ≥ 0.07 5프레임 연속 → 곡선, < 0.07 5프레임 → 직선
MODE_NAME = ('직선', '곡선')


def road_mode(seq):
    """직선/곡선 판정 — lane_road_mode_step.m 과 같은 규칙. seq = 프레임 순서의 (srcL, srcR, c1L, c1R) → [(mode, c1, nCurve, nStraight)]."""
    mode = nc = ns = 0; out = []
    for sl, sr, cl_, cr_ in seq:
        uL, uR = sl == 1 and np.isfinite(cl_), sr == 1 and np.isfinite(cr_); c1 = float('nan')
        if uL and uR: c1 = (cl_ + cr_) / 2 if cl_ * cr_ > 0 else float('nan')
        elif uL: c1 = cl_
        elif uR: c1 = cr_
        if not np.isfinite(c1): nc = ns = 0
        elif abs(c1) >= MODE_THR: nc += 1; ns = 0
        else: ns += 1; nc = 0
        if mode == 0 and nc >= MODE_N: mode = 1
        elif mode == 1 and ns >= MODE_N: mode = 0
        out.append((mode, c1, nc, ns))
    return out


class ModeStep:
    """road_mode 와 같은 규칙을 한 프레임씩 (파이프라인 안에서 실시간으로 쓰기 위해)."""
    def __init__(s): s.mode = s.nc = s.ns = 0
    def step(s, sl, sr, cl_, cr_):
        uL, uR = sl == 1 and np.isfinite(cl_), sr == 1 and np.isfinite(cr_); c1 = float('nan')
        if uL and uR: c1 = (cl_ + cr_) / 2 if cl_ * cr_ > 0 else float('nan')
        elif uL: c1 = cl_
        elif uR: c1 = cr_
        if not np.isfinite(c1): s.nc = s.ns = 0
        elif abs(c1) >= MODE_THR: s.nc += 1; s.ns = 0
        else: s.ns += 1; s.nc = 0
        if s.mode == 0 and s.nc >= MODE_N: s.mode = 1
        elif s.mode == 1 and s.ns >= MODE_N: s.mode = 0
        return (s.mode, c1, s.nc, s.ns)


HOLD_DC0, HOLD_N = 0.3, 3                                                    # 직선 C0 안정화 (2026-12-02 사용자 시험): 직선에서는 같은 차선 유지, |ΔC0| ≥ 0.3 이 3프레임 이어질 때만 갱신 (0.2 → 0.3 → 0.4 → 0.3). --c0-thr 로 바꿈


class C0Hold:
    """직선 구간 C0 안정화 (한쪽 차선). lane_c0_hold_step.m 과 같은 규칙. (2026-12-02 사용자: 큰 변화가 없으면 같은 차선 유지)
    직선 모드에서는 지금 쓰는 차선(held)을 계속 내보냄. 새 차선의 C0 가 held 와 기준(HOLD_DC0) 이상 다른 프레임이 HOLD_N(3)번 연속이면 그때만 새 차선으로 갱신.
    기준보다 작은 변화는 무시(held 유지). 큰 변화가 1~2프레임만 나오고 끝나면 무시. 곡선 모드는 그대로 통과(held 도 따라감).
    입력 차선이 없으면(NaN) 그대로 NaN, 연속 횟수 0, held 는 유지. 반환: (내보낼 차선, held 를 썼나, 이번에 갱신했나)"""
    def __init__(s): s.held = None; s.n = 0
    def step(s, cur, mode):
        if not np.isfinite(cur).all(): s.n = 0; return cur, False, False
        if mode == 1 or s.held is None: s.held = cur.copy(); s.n = 0; return cur, False, False
        if abs(cur[0] - s.held[0]) >= HOLD_DC0:
            s.n += 1
            if s.n >= HOLD_N: s.held = cur.copy(); s.n = 0; return cur, False, True
        else: s.n = 0
        return s.held.copy(), True, False


def seg_labels():
    try:
        d = pd.read_csv(SEG); return dict(zip(d.frame.astype(int), d['type']))
    except Exception: return {}


def candidates(f0, f1, cam_h, pitch):
    """칩 확률맵 → lane_cand 후보 (프레임마다, 녹화 차 기준). 카메라 설정별로 core/ 에 캐시."""
    import hashlib; tag = hashlib.md5(open(os.path.join(HERE, 'core', 'libcand.so'), 'rb').read()).hexdigest()[:8]   # 생성 코드가 바뀌면 캐시도 새로
    cp = os.path.join(HERE, 'core', f'cand_{f0}-{f1}_h{cam_h:g}_p{pitch:g}_{tag}.npz')
    if os.path.exists(cp):
        z = np.load(cp, allow_pickle=True); return list(z['c'])
    cd = Cand(cam_h, pitch); out = []; t0 = time.time()
    for f in range(f0, f1 + 1):
        out.append(cd.step(prob_png(PROB % f), f))
        if (f - f0) % 500 == 0: print(f'  후보 생성 {f} ({time.time() - t0:.0f} s)', flush=True)
    np.savez(cp, c=np.array(out, dtype=object)); return out


def reference(core, cands, f0):
    """녹화 차 그대로(개루프, ego 없음) 파이프라인 → 참고용 도로·타임라인용 표 (t7_post_all 과 같은 열 이름)."""
    core.reset(); rows = []
    for i, c in enumerate(cands):
        st = core.std_step(f0 + i, c)
        if st is None: continue
        po = core.post_step(st)
        r = dict(frame=st['frame'], srcL=st['srcL'], srcR=st['srcR'], W=st['W'], statusL=int(po['statusL']), statusR=int(po['statusR']),
                 scoreL=po['scoreL'], scoreR=po['scoreR'], pathState=int(po['pathState']))
        for q in range(4):
            r[f'tl{q}'], r[f'tr{q}'], r[f'path{q}'], r[f'center{q}'] = st['tl'][q], st['tr'][q], po[f'path{q}'], po[f'center{q}']
        rows.append(r)
    return pd.DataFrame(rows)


HFOV = math.atan(336 / 516.9537)                                             # 카메라 좌우 화각 절반 (672 px, fx) ≈ 33°
XMIN_VIS = 2.5                                                               # 이보다 가까운 바닥은 안 보임 (후보 X 범위 최소 ≈ 2.9~3.7 m)


def move_cand(c, pose_from, pose_to):
    """후보 하나(p, xr, conf)를 녹화 차 자세 → 시뮬레이터 차 자세로 옮김 (X 범위 안에서 다시 맞춤).
    v6: 시뮬레이터 차 카메라 화각 밖 점은 버림. 남은 점이 6개 미만이거나 길이 1 m 미만이면 None (안 보임)."""
    p, (x0, x1), cf = c
    xs = np.linspace(x0, x1, 24); ys = poly(p, xs); s0, y0, p0 = pose_from; s1, y1, p1 = pose_to
    wx = s0 + np.cos(p0) * xs - np.sin(p0) * ys; wy = y0 + np.sin(p0) * xs + np.cos(p0) * ys
    dx, dy = wx - s1, wy - y1; lx = np.cos(p1) * dx + np.sin(p1) * dy; ly = -np.sin(p1) * dx + np.cos(p1) * dy
    m = (lx >= XMIN_VIS) & (np.abs(np.arctan2(ly, lx)) <= HFOV)
    if m.sum() < 6 or lx[m].max() - lx[m].min() < 1.0: return None
    lx, ly = lx[m], ly[m]
    return np.polyfit(lx, ly, 3)[::-1], (float(lx.min()), float(lx.max())), cf


class Sim:
    def __init__(s, D, a):
        s.D = D; s.vset = a.vset; s.ld = a.lookahead; s.wb = a.wheelbase; s.seed = a.seed; s.x0 = a.x0
        s.spd_amp = a.speed_err; s.str_amp = a.steer_err; s.clen = a.car_len; s.cwid = a.car_wid
        s.scale = a.coef_scale; s.hc = a.hc; s.son = not a.no_send_on_new; s.takeover = not a.no_takeover; s.inactive = a.inactive; s.stale = a.stale
        s.open = a.open_loop; s.camh, s.camp = a.cam_height, math.radians(a.cam_pitch)
        s.c0hold = a.c0_hold; s.idcheck = a.idcheck; s.weave = a.weave_deg; s.weave_on = a.weave_deg > 0; s.weave_T = a.weave_period
        s.steer = a.steer; s.lat_fixed = a.latency_ms; s.ego = a.ego; s.ego_delay = a.ego_delay; s.cands = a._cands; s.core = a._core; s.run(0)

    @property
    def ds(s): return s.vset * KMH * FDT

    def build_world(s):
        """v7: 녹화 차 자세(REC)를 state_node 차선 기울기로 복원 → 도로를 실제 모양(곡선 포함)대로 이어 붙임.
        녹화 차는 프레임마다 ds 만큼 나아가고, 헤딩은 '앞 프레임이 본 x0+ds 지점 차선 방향 = 이번 프레임이 본 x0 지점 차선 방향' 이 되게 바뀐다고 놓음.
        (v6 까지는 녹화 차가 곧게 갔다고 가정 → 곡선에서 이어 붙인 도로가 곧게 펴져 state_node 차선과 어긋났음)"""
        D = s.D; n = D.n; ds = s.ds; x0 = s.x0
        def slope(k, X):
            v = [c[1] + 2 * c[2] * X + 3 * c[3] * X * X for c in (D.tl[k], D.tr[k]) if np.isfinite(c).all()]
            return float(np.mean(v)) if v else float('nan')
        Rc = np.zeros((n, 3))
        for k in range(1, n):
            a_, b_ = slope(k - 1, x0 + ds), slope(k, x0)
            dp = math.atan(a_) - math.atan(b_) if np.isfinite(a_) and np.isfinite(b_) else 0.0
            dp = max(-DPSI_MAX, min(DPSI_MAX, dp))                                 # 차선이 튀는 프레임에서 헤딩이 크게 꺾이지 않게
            ps = Rc[k - 1, 2]; Rc[k] = (Rc[k - 1, 0] + ds * math.cos(ps), Rc[k - 1, 1] + ds * math.sin(ps), ps + dp)
        s.REC = Rc; cs, sn = np.cos(Rc[:, 2]), np.sin(Rc[:, 2])
        s.Q = np.c_[Rc[:, 0] + x0 * cs, Rc[:, 1] + x0 * sn]                         # 카메라 지점 (녹화 차 앞 x0) = 도로 단면 위치
        def wp(arr, X):
            yv = np.array([poly(c, X) for c in arr]); return np.c_[Rc[:, 0] + X * cs - yv * sn, Rc[:, 1] + X * sn + yv * cs]
        s.WL = np.stack([wp(D.tl, x0), wp(D.tl, x0 + ds)], 1); s.WR = np.stack([wp(D.tr, x0), wp(D.tr, x0 + ds)], 1)   # (n, 2 끝, xy)

    def rec(s, k): return tuple(s.REC[min(max(int(k), 0), s.D.n - 1)])

    def rec_at(s, t):
        u = t / FDT; k = min(int(u), s.D.n - 2); f = u - k; a_, b_ = s.REC[k], s.REC[k + 1]
        return tuple(a_ + (b_ - a_) * f)

    def road_at(s, x, y, psi, k):
        """차 자리의 도로 단면 → (여유 L, 여유 R, 녹화 차 경로에서 횡 위치, 도로 대비 헤딩, 단면 번호)"""
        n = s.D.n; c = int(k - s.x0 / s.ds); w = np.arange(max(0, c - 80), min(n, c + 80))
        if len(w) == 0: return (float('nan'),) * 4 + (-1,)
        d2 = (s.Q[w, 0] - x) ** 2 + (s.Q[w, 1] - y) ** 2; j = int(w[np.argmin(d2)])
        if j in (0, n - 1): return (float('nan'),) * 4 + (j,)
        ps = s.REC[j, 2]; nx, ny = -math.sin(ps), math.cos(ps); q = s.Q[j]
        ey = (x - q[0]) * nx + (y - q[1]) * ny; ep = psi - ps
        yl = (s.WL[j, 0, 0] - q[0]) * nx + (s.WL[j, 0, 1] - q[1]) * ny; yr = (s.WR[j, 0, 0] - q[0]) * nx + (s.WR[j, 0, 1] - q[1]) * ny
        ext = s.cwid / 2 * abs(math.cos(ep)) + s.clen / 2 * abs(math.sin(ep))
        return yl - (ey + ext), (ey - ext) - yr, ey, ep, j

    def message(s, k, cap):
        """프레임 k 의 /lane/post → lane_can_tx_node 가 보낼 계수 (시뮬레이터 차가 찍은 순간 자세 cap 기준)."""
        D = s.D; rec = s.rec(k)
        if not D.active[k]: return False, np.zeros(4), 2, False
        if np.isfinite(D.path[k]).all(): c, src = D.path[k], 0
        elif np.isfinite(D.center[k]).all(): c, src = D.center[k], 1
        else: return True, np.zeros(4), 2, False
        c = refit(c, rec, cap) * s.scale
        cl = np.clip(c, -GUARD, GUARD); return True, cl, src, bool(np.any(cl != c))

    def gps_comp(s, c, age, m, ph, vh):
        """lane_can_tx_node 의 헤딩 지연 보정 (heading_comp) 과 같은 계산.
        GPS 헤딩 = 차 헤딩을 ego_delay(1 s) 늦게 본 값, 요레이트 = 최근 1.5 s 헤딩의 최소제곱 기울기(10 Hz 샘플), 속도 = 최근 1 s 평균 속도.
        Δψ = 요레이트 × 지연 (±10°), d = 속도 × 지연 → movePoly (원호 근사 이동, X 0~7 m, 57점 3차 최소제곱). 지연 0~1 s 일 때만."""
        if not (0.0 <= age <= 1.0): return c
        dl = int(round(s.ego_delay / PDT)); m1 = m - dl; ns_ = int(round(1.5 / 0.1))
        idx = [m1 - int(round(q * 0.1 / PDT)) for q in range(ns_ + 1)]
        if idx[-1] < 0: return c
        tt = -np.arange(ns_ + 1) * 0.1; hh = np.array([ph[i] for i in idx])
        rate = np.polyfit(tt, hh, 1)[0]
        k1 = max(0, m - int(round(1.0 / PDT))); v = float(np.mean(vh[k1:m + 1])) if m >= k1 else 0.0
        dpsi = max(-math.radians(10), min(math.radians(10), rate * age)); d = v * age
        tx, ty, cs, sn = d * math.cos(dpsi / 2), d * math.sin(dpsi / 2), math.cos(dpsi), math.sin(dpsi)
        xs = np.linspace(0, VLEN, 57); ys = poly(c, xs); xn = cs * (xs - tx) + sn * (ys - ty); yn = -sn * (xs - tx) + cs * (ys - ty)
        ok = xn >= 0
        if ok.sum() < 8: return c
        return np.polyfit(xn[ok], yn[ok], 3)[::-1]

    def run(s, start):
        """v7 (실차와 같게): 10 ms 단위로 진행.
        카메라 5 fps(0.2 s) → 지연(350 ms) 뒤 /lane/post 도착 → lane_can_tx_node: 도착 즉시 1번 송신(send_on_new, 최소 간격 10 ms) + 50 ms 주기 송신
        → 송신마다 헤딩 지연 보정(GPS) → 배율·가드 → AURIX 가 받은 계수로 Pure Pursuit. /lane/post 가 0.5 s 넘게 없거나 invalid 면 Request 0."""
        D = s.D; s.start = start; L = s.wb; vs = s.vset * KMH; s.build_world()
        rng = np.random.default_rng(s.seed); nsec = int(D.n * FDT) + 3
        ns, ne = rng.uniform(-1, 1, nsec), rng.uniform(-1, 1, nsec)
        at = lambda arr, t: arr[int(t)] * (1 - (t - int(t))) + arr[int(t) + 1] * (t - int(t))
        lat = np.full(D.n, s.lat_fixed / 1000.0) if s.lat_fixed is not None and s.lat_fixed > 0 else D.lat
        t_arr = np.arange(D.n) * FDT + lat
        for k in range(1, D.n): t_arr[k] = max(t_arr[k], t_arr[k - 1])           # 파이프라인은 순서대로 나옴
        t0 = start * FDT; N = int(round((D.n - start) * FDT / TXDT)); M = N * PH; CAPN = int(round(FDT / PDT))
        A = {q: np.full(N, np.nan) for q in ('s', 'y', 'psi', 'v', 'err', 'dcmd', 'dapp', 'age', 'tx', 'ty', 'offL', 'offR')}
        A['c'] = np.zeros((N, 4)); A['req'] = np.zeros(N, int); A['ku'] = np.full(N, -1); A['csrc'] = np.full(N, 2); A['clip'] = np.zeros(N, bool)
        A['dep'] = np.zeros(N, bool); A['ey'] = np.full(N, np.nan); A['epsi'] = np.full(N, np.nan); A['jr'] = np.full(N, -1); A['nsend'] = np.zeros(N, int); A['tko'] = np.zeros(N, bool)
        s.core.set_idcheck(s.idcheck); s.core.reset(); s.cl = {}; s.mode = {}; ms = ModeStep(); holdL, holdR = C0Hold(), C0Hold()
        cap = s.cap = {}; s.seen = {}; (x, y, psi) = s.rec(start); ph = np.zeros(M + 1); vh = np.zeros(M + 1)
        st_ = dict(last=None, nk=start, dcmd=0.0, req=0, c=np.zeros(4), src=2, clip=False, t_send=-1e9, ku=-1, age=np.nan, nsend=0)

        def process(nk, m, t):                                                    # 프레임 nk: cand → state → (후보정) → post. 반환 = /lane/post 메시지
            rec = s.rec(nk); cc = s.cands[nk] if s.open else [m_ for m_ in (move_cand(c_, rec, cap[nk]) for c_ in s.cands[nk]) if m_ is not None]   # 개루프 = 녹화 차가 본 후보 · 폐루프 = 시뮬레이터 차 카메라가 본 후보
            vnow = vh[m]; psi_e = ph[max(0, m - int(round(s.ego_delay / PDT)))]
            eg = (vnow, math.degrees(psi), float('nan')) if s.ego == 'actual' else (vnow, math.degrees(psi_e), float('nan')) if s.ego == 'gps' else \
                 (float('nan'), math.degrees(psi_e), float('nan')) if s.ego == 'gpsyaw' else (float('nan'),) * 3   # none = 실차 지금 (EGO_GPS=0)
            if s.open: eg = (eg[0], float('nan'), eg[2])                              # 개루프: 후보 = 녹화 차 → 헤딩 안 넣음
            st = s.core.std_step(D.f0 + nk, cc, float('nan'), eg[0], eg[1]); idf = s.core.idfix()
            if st is None: return dict(k=nk, t=t, act=False, c=np.zeros(4), src=2)     # state invalid → post invalid → Request 0
            kk = st['frame'] - D.f0; tl_raw, tr_raw = st['tl'].copy(), st['tr'].copy()
            s.mode[kk] = ms.step(st['srcL'], st['srcR'], tl_raw[1], tr_raw[1])           # 후보정(lane_post_node 입구): 직선/곡선 판정
            hL = hR = uL = uR = False
            if s.c0hold: st['tl'], hL, uL = holdL.step(tl_raw, s.mode[kk][0]); st['tr'], hR, uR = holdR.step(tr_raw, s.mode[kk][0])   # 직선 C0 안정화 (POSTCORR=1)
            po = s.core.post_step(st, float('nan'), eg[0], eg[2])
            stat = 0 if po['status'] == 1 else 2 if po['status'] == 3 else 1; cs_ = po['centerScore']
            s.cl[kk] = dict(srcL=st['srcL'], srcR=st['srcR'], tl=st['tl'], tr=st['tr'], tl_raw=tl_raw, tr_raw=tr_raw, holdL=hL, holdR=hR, updL=uL, updR=uR, idfix=idf, W=st['W'], stL=int(po['statusL']), stR=int(po['statusR']),
                            status=stat, cscore=cs_, pst=int(po['pathState']))
            rk = s.rec(kk); mv = (lambda c_: refit(c_, rk, cap[kk])) if s.open else (lambda c_: c_)   # 개루프: 녹화 차 기준 → 찍힌 순간 시뮬레이터 차 기준
            s.seen[kk] = tuple(mv(v_) if np.isfinite(v_).all() else None for v_ in (st['tl'], st['tr']))
            pth = np.array([po[f'path{q}'] for q in range(4)]); cen = np.array([po[f'center{q}'] for q in range(4)])
            act = stat != 2 and np.isfinite(cs_) and cs_ > 0; src = 2; c = np.zeros(4)
            if s.steer == 'state':
                act = bool(np.isfinite(st['tl']).all() and np.isfinite(st['tr']).all())
                if act: c, src = (st['tl'] + st['tr']) / 2, 3
            elif act and np.isfinite(pth).all(): c, src = pth, 0                       # lane_can_tx_node: path → 없으면 center
            elif act and np.isfinite(cen).all(): c, src = cen, 1
            else: act = False
            return dict(k=kk, t=t, act=act, c=mv(c) if act else c, src=src)

        def send(m, t):                                                           # lane_can_tx_node 1번 송신 → AURIX
            last = st_['last']; st_['t_send'] = t; st_['nsend'] += 1
            fresh = last is not None and t - last['t'] <= s.stale + 1e-9
            if last is not None: st_['ku'] = last['k']; st_['age'] = t - last['k'] * FDT
            if fresh and last['act']:
                c = last['c']
                if s.hc == 'gps': c = s.gps_comp(c, t - last['k'] * FDT, m, ph, vh)
                elif s.hc == 'ideal': c = refit(c, cap[last['k']], (x, y, psi))
                c = c * s.scale; cl_ = np.clip(c, -GUARD, GUARD)
                yy = poly(cl_, s.ld); st_['dcmd'] = max(-DMAX, min(DMAX, math.degrees(math.atan(2 * L * yy / (s.ld ** 2 + yy ** 2)))))
                st_.update(req=2, c=cl_, src=last['src'], clip=bool(np.any(cl_ != c)))
            else:
                st_.update(req=0, c=np.zeros(4), src=2, clip=False)
                if s.inactive != 'hold': st_['dcmd'] = 0.0

        for m in range(M):
            t = t0 + m * PDT; i, sub = divmod(m, PH)
            v = (s.vset + s.spd_amp * at(ns, t)) * KMH; ph[m] = psi; vh[m] = v
            if m % CAPN == 0 and start + m // CAPN < D.n: cap[start + m // CAPN] = (x, y, psi)   # 카메라가 찍는 순간 자세
            new = False
            while st_['nk'] < D.n and t_arr[st_['nk']] <= t + 1e-9 and st_['nk'] in cap:
                st_['last'] = process(st_['nk'], m, t); st_['nk'] += 1; new = True
            if sub == 0 or (new and s.son and t - st_['t_send'] >= 0.010 - 1e-9): send(m, t)   # 50 ms 주기 + 새 결과 즉시
            e = s.str_amp * at(ne, t) + (s.weave * math.sin(2 * math.pi * t / s.weave_T) if s.weave_on else 0.0); dapp = st_['dcmd'] + e
            if sub == 0:
                if st_['req'] == 2:
                    yy = poly(st_['c'], s.ld); A['tx'][i] = x + math.cos(psi) * s.ld - math.sin(psi) * yy; A['ty'][i] = y + math.sin(psi) * s.ld + math.cos(psi) * yy
                A['req'][i] = st_['req']; A['c'][i] = st_['c']; A['csrc'][i] = st_['src']; A['clip'][i] = st_['clip']; A['ku'][i] = st_['ku']; A['age'][i] = st_['age']
                oL, oR, A['ey'][i], A['epsi'][i], A['jr'][i] = s.road_at(x, y, psi, t / FDT)
                A['offL'][i], A['offR'][i] = oL, oR
                A['dep'][i] = (np.isfinite(oL) and oL < 0) or (np.isfinite(oR) and oR < 0)
                for q, vv in (('s', x), ('y', y), ('psi', psi), ('v', v / KMH), ('err', e), ('dcmd', st_['dcmd']), ('dapp', dapp)): A[q][i] = vv
                lost = A['dep'][i] or (np.isfinite(A['ey'][i]) and abs(A['ey'][i]) > TKO_Y) or (np.isfinite(A['epsi'][i]) and abs(A['epsi'][i]) > math.radians(TKO_PSI))
                if s.takeover and not s.open and lost:                                    # 안전 요원 개입: 차를 그 시각 녹화 차 자리로 되돌림 (실차 시험에서 사람이 잡는 것)
                    A['tko'][i] = True; x, y, psi = s.rec_at(t); st_['dcmd'] = 0.0; dapp = e
            x += v * math.cos(psi) * PDT; y += v * math.sin(psi) * PDT; psi += v / L * math.tan(math.radians(dapp)) * PDT
            if sub == PH - 1: A['nsend'][i] = st_['nsend']
        s.A = A; s.N = N; s.t0 = t0
        d = A['dep']; s.dep_events = int(np.sum(d[1:] & ~d[:-1]) + (d[0] if N else 0))

    def idx(s, t):
        j = int(round((t - s.t0) / TXDT)); return j if 0 <= j < s.N else None

    def export_frames(s, path):
        """프레임별 스테이트머신 출력 L1·R1 (개루프면 녹화 차 기준 = 스테이트머신 출력 그대로, 폐루프면 찍힌 순간 시뮬레이터 차 기준)."""
        D = s.D
        with open(path, 'w', newline='') as fh:
            w = csv.writer(fh)
            w.writerow(['frame', 't_s', 'loop', 'srcL', 'srcR', 'statusL', 'statusR', 'status'] + [f'L1_c{q}' for q in range(4)] + [f'R1_c{q}' for q in range(4)] +
                       ['W', 'center_score', 'pathState', 'road_mode', 'mode_c1', 'mode_nCurve', 'mode_nStraight', 'c0hold_on', 'holdL', 'holdR', 'c0_thr', 'updL', 'updR'] +
                       [f'L1raw_c{q}' for q in range(4)] + [f'R1raw_c{q}' for q in range(4)] + ['idcheck_on', 'idfix', 'weave_deg'])
            for k in sorted(s.cl):
                c = s.cl[k]
                w.writerow([D.f0 + k, f'{k * FDT:.1f}', 'open' if s.open else 'closed', c['srcL'], c['srcR'], STAT[c['stL']], STAT[c['stR']], STATUS[c['status']]] +
                           [f'{v:.9g}' for v in c['tl']] + [f'{v:.9g}' for v in c['tr']] + [f'{c["W"]:.6g}', f'{c["cscore"]:g}', c['pst']] +
                           (lambda m: [m[0], f'{m[1]:.6g}', m[2], m[3]])(s.mode[k]) + [int(s.c0hold), int(c['holdL']), int(c['holdR']), HOLD_DC0, int(c['updL']), int(c['updR'])] +
                           [f'{v:.9g}' for v in c['tl_raw']] + [f'{v:.9g}' for v in c['tr_raw']] + [int(s.idcheck), c['idfix'], s.weave if s.weave_on else 0])

    def export(s, path):
        A, D = s.A, s.D
        with open(path, 'w', newline='') as fh:
            w = csv.writer(fh)
            w.writerow(['t_s', 'camera_frame', 'used_frame', 'age_ms', 'request', 'coef_src', 'guard_clip', 'c0', 'c1', 'c2', 'c3',
                        's_m', 'y_m', 'psi_deg', 'v_kmh', 'steer_err_deg', 'delta_cmd_deg', 'delta_applied_deg', 'margin_L_m', 'margin_R_m', 'departure', 'car_status', 'car_srcL', 'car_srcR', 'car_statusL', 'car_statusR', 'car_L1_c0', 'car_R1_c0',
                        'ref_srcL', 'ref_srcR', 'ref_statusL', 'ref_statusR', 'ref_status', 'ref_pathState'])
            for i in range(s.N):
                t = s.t0 + i * TXDT; k = min(int(t / FDT + 1e-9), D.n - 1); ku = A['ku'][i]
                w.writerow([f'{t:.2f}', D.f0 + k, D.f0 + ku if ku >= 0 else '', f'{A["age"][i] * 1000:.0f}' if ku >= 0 else '', A['req'][i], CSRC[A['csrc'][i]],
                            int(A['clip'][i])] + [f'{v:.5f}' for v in A['c'][i]] + [f'{A["s"][i]:.4f}', f'{A["ey"][i]:.4f}', f'{math.degrees(A["epsi"][i]):.3f}'] +
                           [f'{A[q][i]:.3f}' for q in ('v', 'err', 'dcmd', 'dapp', 'offL', 'offR')] + [int(A['dep'][i])] + (lambda c: [STATUS[c['status']], c['srcL'], c['srcR'], STAT[c['stL']], STAT[c['stR']], f"{c['tl'][0]:.3f}", f"{c['tr'][0]:.3f}"] if c else [''] * 7)(s.cl.get(ku) if ku >= 0 else None) + [D.srcL[k], D.srcR[k],
                            STAT[D.stL[k]], STAT[D.stR[k]], STATUS[D.status[k]], D.pst[k]])


def summary(sim):
    A, D = sim.A, sim.D
    d = A['dep']; ev = np.flatnonzero(d & ~np.r_[False, d[:-1]]); age = A['age'][A['req'] == 2] * 1000
    fr = lambda i: D.f0 + min(int((sim.t0 + i * TXDT) / FDT + 1e-9), D.n - 1)
    out = [f'조향 기준: {"state_node 중앙선" if sim.steer == "state" else "후처리 → 0x320"}', f'구간 {D.f0 + sim.start}~{D.f0 + D.n - 1} · {"개루프" if sim.open else "폐루프"} · 직선 C0 안정화 {"켬" if sim.c0hold else "끔"} · ego {sim.ego} · 지연 {"%g ms" % sim.lat_fixed if sim.lat_fixed and sim.lat_fixed > 0 else "데이터 프레임별"} · 시드 {sim.seed} · {sim.vset} km/h · 주시 {sim.ld} m · 배율 {sim.scale} · 헤딩 보정 {"GPS" if sim.hc == "gps" else "이상적" if sim.hc == "ideal" else "끔"} · 즉시 송신 {"켬" if sim.son else "끔"} · Request 0 때 {sim.inactive}',
           f'  {"조향 활성(L1·R1 있음)" if sim.steer == "state" else "0x320 Request 2"} {100 * np.mean(A["req"] == 2):.1f}% · 가드에 잘림 {int(A["clip"].sum())}회 · 중앙선으로 보냄 {100 * np.mean((A["req"] == 2) & (A["csrc"] == 1)):.1f}%',
           f'  AURIX 가 쓰는 계수의 나이(찍힌 뒤 경과) 중앙값 {np.median(age):.0f} ms (최대 {age.max():.0f})' if len(age) else '  활성 없음',
           f'  녹화 차 경로에서 |y| 최대 {np.nanmax(np.abs(A["ey"])):.2f} m · 조향 명령 최대 {np.nanmax(np.abs(A["dcmd"])):.1f}°',
           f'  차선 이탈 {len(ev)}회 (이탈 시간 {d.sum() * TXDT:.1f} s) · 차 자리에 차선 데이터 없음(판정 불가) {np.isnan(A["offL"]).sum() * TXDT:.1f} s, 그 안 |y| 최대 {np.nanmax(np.abs(np.where(np.isnan(A["offL"]), A["ey"], 0))):.2f} m']
    tk = np.flatnonzero(A['tko']); km = (A['s'][-1] - A['s'][0]) if sim.N else 0
    out.insert(1, f'  안전 요원 개입 {len(tk)}회' + (f' (프레임 {[fr(e) for e in tk[:15]]}' + (' …' if len(tk) > 15 else '') + ')' if len(tk) else '') +
               f' · 개입 없이 달린 비율 {100 * (1 - np.mean(np.isin(np.arange(sim.N) // int(1 / TXDT), tk // int(1 / TXDT)))):.1f}% (1 s 단위)' if not sim.open and sim.takeover else '  안전 요원 개입: ' + ('개루프라 해당 없음' if sim.open else '끔'))
    out.append('  이탈 시작 목록 (그때 차 파이프라인 상태):')
    for e in ev[:30]:
        cl = sim.cl.get(A['ku'][e]) if A['ku'][e] >= 0 else None
        out.append(f'    프레임 {fr(e)}  y {A["ey"][e]:+.2f} m  헤딩 {math.degrees(A["epsi"][e]):+.0f}°  여유 L {A["offL"][e]:+.2f} R {A["offR"][e]:+.2f}  Request {A["req"][e]}' +
                   ('' if cl is None else f'  · status {STATUS[cl["status"]]} L1 {SRC.get(cl["srcL"])}/{STAT[cl["stL"]]} R1 {SRC.get(cl["srcR"])}/{STAT[cl["stR"]]}'))
    ks_ = sorted(sim.cl); txt_ = []
    for sd in 'LR':                                                               # 튐 지표: 프레임 사이 C0 가 0.1 m 넘게 바뀐 횟수 · 변화량 합 (안정화 전 → 후)
        raw = np.array([sim.cl[k]['t' + sd.lower() + '_raw'][0] for k in ks_]); outc = np.array([sim.cl[k]['t' + sd.lower()][0] for k in ks_])
        dr, do = np.abs(np.diff(raw)), np.abs(np.diff(outc))
        txt_.append(f'{sd}1 유지 {sum(sim.cl[k]["hold" + sd] for k in ks_)}프레임·갱신 {sum(sim.cl[k]["upd" + sd] for k in ks_)}번 · C0 0.1 m 넘게 바뀐 횟수 {np.nansum(dr > 0.1)} → {np.nansum(do > 0.1)} · 변화량 합 {np.nansum(dr):.0f} → {np.nansum(do):.0f} m')
    nfix = sum(1 for k in ks_ if sim.cl[k]['idfix']); fixes = [D.f0 + k for k in ks_ if sim.cl[k]['idfix']]
    out.insert(5, f'  차선 번호 바뀜 검사 ({"켬" if sim.idcheck else "끔"}): 고친 프레임 {nfix}' + (f' (처음 {fixes[:12]})' if fixes else '') + f' · S자 흔들림 {"±%g° 주기 %g s" % (sim.weave, sim.weave_T) if sim.weave_on else "끔"} · 도로 대비 헤딩 최대 {np.nanmax(np.abs(np.degrees(A["epsi"]))):.1f}°')
    out.insert(5, f'  직선 C0 안정화 ({"켬" if sim.c0hold else "끔"}, 기준 {HOLD_DC0:g} m {HOLD_N}프레임): ' + ' / '.join(txt_))
    lab = seg_labels(); ks = [k for k in sorted(sim.mode) if lab.get(D.f0 + k) in ('직선', '곡선')]
    if ks:
        mm = np.array([sim.mode[k][0] for k in ks]); gt = np.array([lab[D.f0 + k] == '곡선' for k in ks])
        out.insert(5, f'  직선/곡선 판정 (|C1| ≥ {MODE_THR} {MODE_N}프레임 → 곡선, 복귀 {MODE_N}프레임): 곡선 {100 * np.mean([sim.mode[k][0] for k in sim.mode]):.1f}% · '
                      f'11-11 구간 분류와 일치 {100 * np.mean(mm == gt):.1f}% (직선 구간 {100 * np.mean(mm[~gt] == 0):.1f}% · 곡선 구간 {100 * np.mean(mm[gt] == 1):.1f}%, 안보임 구간 제외)')
    return '\n'.join(out)


def gui(sim, video_path, a):
    import pygame
    pygame.init(); pygame.key.set_repeat(250, 40)
    RW, RH, PW, TH = 560, 820, 700, 128
    W, H = RW + PW, RH + TH
    scr = pygame.display.set_mode((W, H)); pygame.display.set_caption('차선 시뮬레이터 v7 — state_node 도로 위를 차가 주행')
    try: fp = subprocess.run(['fc-match', '-f', '%{file}', 'Noto Sans CJK KR:style=Regular'], capture_output=True, text=True).stdout.strip()
    except Exception: fp = None
    if not (fp and os.path.exists(fp) and ('CJK' in fp or 'Nanum' in fp or 'Gothic' in fp)): fp = next((q for q in ['/System/Library/Fonts/AppleSDGothicNeo.ttc', '/Library/Fonts/NanumGothic.ttf', '/System/Library/Fonts/Supplemental/AppleGothic.ttf'] if os.path.exists(q)), None)   # 맥북 한글 글꼴
    F = lambda sz: pygame.font.Font(fp if fp and os.path.exists(fp) else None, sz)
    f12, f14, f16, f20 = F(12), F(14), F(16), F(20)
    D = sim.D; cap = cv2.VideoCapture(video_path); vlast = [-9, None]
    BG, ROAD = (22, 24, 30), (44, 48, 58)
    COL = {'L': (70, 140, 255), 'R': (255, 150, 40)}
    view = ['road']; S = [80.0]; t_abs = [(max(a.goto, D.f0) - D.f0) * FDT]; playing = [False]; rate = [1.0]; typing = [None]; show_help = [False]; drag = [False]; msg = [('', 0)]
    TL = pygame.Rect(10, RH + 30, W - 20, 46)

    def mix(c, k, bg=ROAD): return tuple(int(bg[i] + (c[i] - bg[i]) * k) for i in range(3))

    strip = pygame.Surface((TL.w, TL.h))
    MCOL = ((70, 140, 255), (255, 150, 40)); lab = seg_labels()
    for px in range(TL.w):                                                        # 맨 아래 띠: 11-11 구간 분류 (비교용)
        g = lab.get(D.f0 + min(D.n - 1, int(px / TL.w * D.n)))
        strip.fill(MCOL[0] if g == '직선' else MCOL[1] if g == '곡선' else (90, 90, 95), (px, 37, 1, 9))

    SCOL = ((60, 170, 90), (220, 190, 50), (200, 60, 55))                         # 실제 출력 status: Good 초록 · Normal 노랑 · Bad 빨강

    def mode_strip():                                                             # 이번 실행 결과로 띠 ①②③ 다시 그림
        for px in range(TL.w):
            k_ = min(D.n - 1, int(px / TL.w * D.n)); c_ = sim.cl.get(k_)
            strip.fill(SCOL[c_['status']] if c_ else (40, 40, 45), (px, 0, 1, 12))                                        # ① status
            act_ = c_ is not None and c_['status'] != 2 and np.isfinite(c_['cscore']) and c_['cscore'] > 0
            strip.fill((60, 170, 90) if act_ else (110, 40, 40), (px, 14, 1, 7))                                          # ② Request
            m_ = sim.mode.get(k_)
            strip.fill(MCOL[m_[0]] if m_ else (40, 40, 45), (px, 24, 1, 11))
    mode_strip()

    def dep_marks():
        d = sim.A['dep']; return sorted({TL.x + int((sim.t0 + j * TXDT) / FDT / D.n * TL.w) for j in np.flatnonzero(d & ~np.r_[False, d[:-1]])})
    marks = [dep_marks()]; seg_labels_c = lab
    fixmarks = [[]]

    def fix_marks(): fixmarks[0] = sorted({TL.x + int(k_ / D.n * TL.w) for k_, c_ in sim.cl.items() if c_['idfix']} | {TL.x + int((sim.t0 + j * TXDT) / FDT / D.n * TL.w) for j in np.flatnonzero(sim.A['tko'])})
    fix_marks()

    def rerun(start, note):
        t0 = time.time(); sim.run(start); marks[0] = dep_marks(); fix_marks(); mode_strip(); msg[0] = (f'{note} ({time.time() - t0:.1f} s 계산, 이탈 {sim.dep_events}회, 개입 {int(sim.A["tko"].sum())}회)', time.time())

    def video_frame(k):
        f = D.f0 + k
        if f != vlast[0]:
            if f != vlast[0] + 1: cap.set(cv2.CAP_PROP_POS_FRAMES, f)
            ok, im = cap.read(); vlast[0] = f
            vlast[1] = pygame.image.frombuffer(cv2.cvtColor(im, cv2.COLOR_BGR2RGB).tobytes(), (im.shape[1], im.shape[0]), 'RGB') if ok else None
        return vlast[1]

    def txt(s_, pos, f=f14, c=(225, 225, 225)): scr.blit(f.render(s_, True, c), pos)

    def draw_road(t):
        """v7 기본 화면: 위에서 내려오는 도로. 화면 위 = 차 자리 도로 방향, 화면 가운데 = 녹화 차 경로, 도로 = state_node L1·R1 을 이어 붙인 것."""
        sc = S[0]; k = min(int(t / FDT + 1e-9), D.n - 1); jt = sim.idx(t); A = sim.A; rp = sim.rec_at(t); n_ = D.n; ds = sim.ds
        jr = int(A['jr'][jt]) if jt is not None and A['jr'][jt] >= 0 else max(0, min(n_ - 1, int(k - sim.x0 / ds)))
        th = sim.REC[jr, 2]; ct, st_ = math.cos(th), math.sin(th)
        if jt is not None and np.isfinite(A['ey'][jt]): ox, oy = A['s'][jt] + A['ey'][jt] * st_, A['y'][jt] - A['ey'][jt] * ct
        else: ox, oy = rp[0], rp[1]
        base = RH - 2.2 * sc

        def P(wx, wy):
            dx, dy = wx - ox, wy - oy; return (RW / 2 - (-st_ * dx + ct * dy) * sc, base - (ct * dx + st_ * dy) * sc)
        pygame.draw.rect(scr, BG, (0, 0, RW, RH))
        for m in range(-2, int(base / sc) + 1):
            yy = base - m * sc; pygame.draw.line(scr, (34, 37, 45), (0, yy), (RW, yy)); txt(f'{m:+d} m', (4, yy - 14), f12, (90, 95, 110))
        j0, j1 = max(0, jr - int(3.0 / ds)), min(n_ - 1, jr + int((base / sc + 1.0) / ds))
        WL, WR = sim.WL, sim.WR; fin = lambda v: bool(np.isfinite(v).all())
        for j in range(j0, j1 + 1):                                                   # 도로 바닥 (프레임마다 한 띠)
            if fin(WL[j, 0]) and fin(WR[j, 0]):
                nl, nr = (WL[j + 1, 0], WR[j + 1, 0]) if j + 1 < n_ and fin(WL[j + 1, 0]) and fin(WR[j + 1, 0]) else (WL[j, 1], WR[j, 1])   # 다음 프레임과 바로 이어 틈 없게
                pygame.draw.polygon(scr, ROAD if j <= k else (36, 39, 47), [P(*WL[j, 0]), P(*nl), P(*nr), P(*WR[j, 0])])
        for j in range(j0, j1):                                                       # 도로 중앙선 (흰 점선)
            if int(j * ds / 0.4) % 2 or not (fin(WL[j, 0]) and fin(WR[j, 0]) and fin(WL[j + 1, 0]) and fin(WR[j + 1, 0])): continue
            pygame.draw.line(scr, (200, 200, 200) if j <= k else (90, 90, 95), P(*(WL[j, 0] + WR[j, 0]) / 2), P(*(WL[j + 1, 0] + WR[j + 1, 0]) / 2), 2)
        for side, Wp, src in (('L', WL, D.srcL), ('R', WR, D.srcR)):                  # 차선 = 프레임끼리 이은 선 (튀는 곳은 꺾임)
            for j in range(j0, j1):
                if not (fin(Wp[j, 0]) and fin(Wp[j + 1, 0])): continue
                c = COL[side] if src[j] == 1 else mix(COL[side], 0.5) if src[j] == 2 else (140, 140, 140)
                if j > k: c = mix(c, 0.45, BG)
                pygame.draw.line(scr, c, P(*Wp[j, 0]), P(*Wp[j + 1, 0]), 5 if src[j] == 1 else 3 if src[j] == 2 else 2)
        q = sim.Q[k]; ps = sim.REC[k, 2]; nx, ny = -math.sin(ps), math.cos(ps)          # 카메라가 지금 찍는 단면 (이 위 = 아직 안 찍힌 도로)
        for u in np.arange(-3.0, 3.0, 0.3): pygame.draw.line(scr, (120, 200, 255), P(q[0] + u * nx, q[1] + u * ny), P(q[0] + (u + 0.15) * nx, q[1] + (u + 0.15) * ny))
        cq = P(q[0] - 3.0 * nx, q[1] - 3.0 * ny); txt(f'카메라 {sim.x0:g} m (위 = 아직 안 찍힌 도로)', (min(cq[0], RW - 220), cq[1] - 18), f12, (120, 200, 255))
        cg, sg = math.cos(rp[2]), math.sin(rp[2])                                    # 녹화 차 자리 (회색 테두리)
        gh = [P(rp[0] + cg * a_ * sim.clen / 2 - sg * b_ * sim.cwid / 2, rp[1] + sg * a_ * sim.clen / 2 + cg * b_ * sim.cwid / 2) for a_, b_ in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
        pygame.draw.polygon(scr, (120, 120, 130), gh, 1)
        j = jt
        if j is None: txt('이 시각에는 시뮬레이터 차가 없음 → R (이 프레임부터 시작)', (20, 20), f16, (255, 200, 80)); return
        x, y, psi = A['s'][j], A['y'][j], A['psi'][j]; cs, sn = math.cos(psi), math.sin(psi)
        if A['req'][j] == 2:                                                          # 차가 지금 따라가는 선 (지금 차 좌표로 해석)
            c = A['c'][j]; wp_ = [P(x + cs * X - sn * poly(c, X), y + sn * X + cs * poly(c, X)) for X in np.linspace(0, VLEN, 50)]
            pygame.draw.lines(scr, (80, 230, 120), False, wp_, 3)
            pygame.draw.line(scr, (255, 255, 120), P(x, y), P(A['tx'][j], A['ty'][j]), 1); pygame.draw.circle(scr, (255, 255, 120), P(A['tx'][j], A['ty'][j]), 6, 2)
        else: txt('조향 대상 없음 → ' + ('직전 조향 유지' if sim.inactive == 'hold' else '0°'), (RW / 2 - 70, 40), f16, (255, 120, 120))
        L2, W2 = sim.clen / 2, sim.cwid / 2
        cn = [P(x + cs * a_ * L2 - sn * b_ * W2, y + sn * a_ * L2 + cs * b_ * W2) for a_, b_ in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
        pygame.draw.polygon(scr, (235, 70, 70) if A['dep'][j] else (235, 235, 235), cn); pygame.draw.line(scr, (40, 40, 40), cn[0], cn[1], 3)
        recent = np.flatnonzero(A['tko'][max(0, j - 40):j + 1])
        if len(recent): txt('안전 요원 개입 → 녹화 차 자리로 되돌림', (RW / 2 - 120, 60), f16, (230, 120, 255))
        txt('위에서 내려오는 도로 = state_node L1·R1 을 이어 붙인 것 (흐린 부분 = 아직 안 찍힘) · 초록 = 차가 따라가는 선 · V 실차 시점', (10, 8), f12, (160, 160, 170))

    _road = draw_road

    def draw_road(t):                                                             # 왼쪽 영역 밖으로 그리지 않게
        scr.set_clip(pygame.Rect(0, 0, RW, RH))
        try: _road(t)
        finally: scr.set_clip(None)

    def draw_car_view(t):
        sc = S[0]; pygame.draw.rect(scr, BG, (0, 0, RW, RH)); base = RH - 1.4 * sc; cx0 = RW / 2
        P = lambda X, Y: (cx0 - Y * sc, base - X * sc)
        for m in range(-1, int(base / sc) + 1):
            yy = base - m * sc; pygame.draw.line(scr, (34, 37, 45), (0, yy), (RW, yy)); txt(f'{m:+d} m', (4, yy - 14), f12, (90, 95, 110))
        j = sim.idx(t)
        if j is None: txt('이 시각에는 시뮬레이터 차가 없음 → R (이 프레임부터 시작)', (20, 20), f16, (255, 200, 80)); return
        A = sim.A; x, y, psi = A['s'][j], A['y'][j], A['psi'][j]; cs, sn = math.cos(psi), math.sin(psi); ds = sim.ds
        def to_car(sw, yw):
            dx, dy = sw - x, yw - y; return cs * dx + sn * dy, -sn * dx + cs * dy
        jr = int(A['jr'][j]); j0, j1 = max(0, jr - int(3 / ds)), min(D.n - 1, jr + int((base / sc + 1) / ds))
        for arr in (sim.WL, sim.WR):                                                  # 참고용 도로 (회색)
            pts = [P(*to_car(*arr[jj, 0])) for jj in range(j0, j1 + 1) if np.isfinite(arr[jj, 0]).all()]
            if len(pts) > 1: pygame.draw.lines(scr, (75, 78, 88), False, pts, 7)
        ku = A['ku'][j]; seen = sim.seen.get(ku) if ku >= 0 else None
        Xs = np.linspace(0, VLEN, 57); near = Xs < 3.0
        if seen:
            cL, cR = seen
            if cL is not None and cR is not None:                                     # 차로 바닥 + 중앙선
                poly_pts = [P(X, poly(cL, X)) for X in Xs] + [P(X, poly(cR, X)) for X in Xs[::-1]]
                pygame.draw.polygon(scr, ROAD, poly_pts)
                cC = (cL + cR) / 2
                for i in range(0, len(Xs) - 1, 2): pygame.draw.line(scr, (200, 200, 200), P(Xs[i], poly(cC, Xs[i])), P(Xs[i + 1], poly(cC, Xs[i + 1])), 2)
            for side, cc, src in (('L', cL, D.srcL[ku]), ('R', cR, D.srcR[ku])):
                if cc is None: continue
                col = COL[side] if src == 1 else mix(COL[side], 0.5) if src == 2 else (140, 140, 140); wdt = 5 if src == 1 else 3 if src == 2 else 2
                pts = [P(X, poly(cc, X)) for X in Xs]
                pygame.draw.lines(scr, mix(col, 0.5, BG), False, pts[:int(near.sum()) + 1], max(1, wdt - 2))   # 0~3 m: 카메라 밖(연장)
                pygame.draw.lines(scr, col, False, pts[int(near.sum()):], wdt)
        if A['req'][j] == 2:
            c = A['c'][j]; pygame.draw.lines(scr, (80, 230, 120), False, [P(X, poly(c, X)) for X in Xs], 3)
            yy = poly(c, sim.ld); pygame.draw.line(scr, (255, 255, 120), P(0, 0), P(sim.ld, yy), 1); pygame.draw.circle(scr, (255, 255, 120), P(sim.ld, yy), 6, 2)
        else: txt('Request 0 (비활성)', (cx0 - 60, 40), f16, (255, 120, 120))
        L2, W2 = sim.clen / 2, sim.cwid / 2
        pygame.draw.rect(scr, (235, 70, 70) if A['dep'][j] else (235, 235, 235), (cx0 - W2 * sc, base - L2 * sc, 2 * W2 * sc, 2 * L2 * sc))
        pygame.draw.line(scr, (40, 40, 40), (cx0 - W2 * sc, base - L2 * sc), (cx0 + W2 * sc, base - L2 * sc), 3)
        if ku >= 0: txt(f'차가 가진 결과: 프레임 {D.f0 + ku} (찍힌 지 {A["age"][j] * 1000:.0f} ms) — 다음 결과가 오면 통째로 바뀜', (10, 8), f14, (200, 200, 210))
        txt('색 선 = 지금 차가 가진 L1·R1 (연한 앞부분 0~3 m = 카메라 밖 연장) · 회색 굵은 선 = 참고용 도로', (10, 28), f12, (140, 140, 150))

    def plot(rect, key, lim, label, unit, t):
        pygame.draw.rect(scr, (30, 33, 40), rect); x0, y0, w, h = rect
        pygame.draw.line(scr, (70, 70, 80), (x0, y0 + h / 2), (x0 + w, y0 + h / 2)); pygame.draw.line(scr, (200, 200, 200), (x0 + w / 2, y0), (x0 + w / 2, y0 + h))
        span = 20.0; txt(f'{label} (±{lim:g} {unit}, ±{span / 2:g} s)', (x0 + 4, y0 + 2), f12, (160, 160, 170))
        j0 = sim.idx(max(sim.t0, t - span / 2))
        if j0 is None: return
        j1 = min(sim.N - 1, int(round((t + span / 2 - sim.t0) / TXDT))); seq = sim.A[key]; req = sim.A['req']
        for jj in range(j0, j1):
            if req[jj] != 2: pygame.draw.line(scr, (80, 35, 35), (x0 + w / 2 + (sim.t0 + jj * TXDT - t) / span * w, y0 + h - 4), (x0 + w / 2 + (sim.t0 + jj * TXDT - t) / span * w, y0 + h), 2)
        pts = [(x0 + w / 2 + (sim.t0 + jj * TXDT - t) / span * w, y0 + h / 2 - max(-1, min(1, seq[jj] / lim)) * h / 2) for jj in range(j0, j1 + 1) if np.isfinite(seq[jj])]
        if len(pts) > 1: pygame.draw.lines(scr, (120, 220, 255), False, pts, 1)

    def proj(X, Y):                                                               # 차량 좌표 → 영상 (lane_cand 카메라 모델의 역)
        p = sim.camp; den = X * math.cos(p) + sim.camh * math.sin(p)
        return 331.5627 + 516.9537 * (-Y / den), 191.5408 + 516.8018 * ((-X * math.sin(p) + sim.camh * math.cos(p)) / den)

    def overlay(kv, ox, oy):                                                      # 영상 위 스테이트머신 L1·R1
        cl = sim.cl.get(kv)
        if cl is None: txt('이 장면의 스테이트머신 결과 없음', (ox + 6, oy + 360), f14, (255, 200, 80)); return
        rec = sim.rec(kv); Xs = np.linspace(3.0, VLEN, 40); lab = []
        for side, c, src in (('L', cl['tl'], cl['srcL']), ('R', cl['tr'], cl['srcR'])):
            if not np.isfinite(c).all(): lab.append(f'{"L1" if side == "L" else "R1"} 없음'); continue
            if not sim.open and kv in sim.cap: c = refit(c, sim.cap[kv], rec)       # 폐루프: 차 기준 → 그 장면을 찍은 녹화 차 기준
            if cl['hold' + side]:                                                     # 안정화로 유지 중: 원래 출력을 흰 가는 선으로
                cr_ = cl['tl_raw' if side == 'L' else 'tr_raw']
                if np.isfinite(cr_).all():
                    if not sim.open and kv in sim.cap: cr_ = refit(cr_, sim.cap[kv], rec)
                    pygame.draw.lines(scr, (255, 255, 255), False, [(ox + u, oy + v) for u, v in (proj(X, poly(cr_, X)) for X in Xs)], 1)
            pts = [(ox + u, oy + v) for u, v in (proj(X, poly(c, X)) for X in Xs)]
            col = COL[side] if src == 1 else mix(COL[side], 0.6, (255, 255, 255)) if src == 2 else (190, 190, 190)
            if src == 1: pygame.draw.lines(scr, col, False, pts, 4)
            else:
                for i in range(0, len(pts) - 1, 2): pygame.draw.line(scr, col, pts[i], pts[i + 1], 3)
            lab.append(f'{"L1" if side == "L" else "R1"} {SRC.get(src, src)}' + (' (번호 바뀜 검사: 고침)' if cl['idfix'] == (1 if side == 'R' else 2) else '') + (' (C0 안정화: 이전 차선 유지)' if cl['hold' + side] else ' (C0 안정화: 갱신)' if cl['upd' + side] else ''))
        txt('  ·  '.join(lab) + ('  (실선 측정 · 점선 예측/그 외)'), (ox + 6, oy + 358), f14, (255, 255, 255))

    def draw_panel(t):
        X0 = RW + 10; pygame.draw.rect(scr, BG, (RW, 0, PW, RH))
        k = min(int(t / FDT + 1e-9), D.n - 1); jv = sim.idx(t)
        kv = sim.A['ku'][jv] if (view[0] == 'car' and jv is not None and sim.A['ku'][jv] >= 0) else k
        im = video_frame(kv)
        if im: scr.blit(im, (X0, 8)); scr.set_clip(pygame.Rect(X0, 8, im.get_width(), im.get_height())); overlay(kv, X0, 8); scr.set_clip(None); txt(f'영상 프레임 {D.f0 + kv}' + (' (차가 가진 결과의 장면)' if view[0] == 'car' else ''), (X0 + 6, 12), f14, (255, 255, 120))
        y = 398
        txt(f'카메라 프레임 {D.f0 + k}  ({D.f0}~{D.f0 + D.n - 1})   t {t:6.1f} s   {"재생" if playing[0] else "멈춤"} x{rate[0]:g}', (X0, y), f20); y += 29
        cl = sim.cl.get(sim.A['ku'][jv]) if jv is not None and sim.A['ku'][jv] >= 0 else None
        if cl is None: txt('차 파이프라인 결과 아직 없음', (X0, y), f14, (200, 200, 120)); y += 64
        else:
            m_ = sim.mode.get(sim.A['ku'][jv]); g_ = seg_labels_c.get(D.f0 + sim.A['ku'][jv], '-')
            txt(f'차 파이프라인 결과 (프레임 {D.f0 + sim.A["ku"][jv]}, ego {sim.ego})', (X0, y), f12, (160, 160, 170))
            if m_: txt(f'도로 {MODE_NAME[m_[0]]} · C1 {m_[1]:+.3f} · 연속 곡선 {m_[2]} 직선 {m_[3]} (기준 {MODE_N}) · 11-11 {g_}', (X0 + 255, y), f12, MCOL[m_[0]])
            y += 17
            for side, src, st, tl in (('L1', cl['srcL'], cl['stL'], cl['tl']), ('R1', cl['srcR'], cl['stR'], cl['tr'])):
                c0 = f'C0 {tl[0]:+.2f} C1 {tl[1]:+.3f} C2 {tl[2]:+.4f}' if np.isfinite(tl).all() else '없음'
                txt(f'{side}  스테이트머신 {SRC.get(src, src)} · 후처리 {STAT[st]} · {c0}', (X0, y), f14, COL[side[0]]); y += 20
            txt(f'후처리  status {STATUS[cl["status"]]} · center_score {cl["cscore"]:g} · 경로 {PST.get(cl["pst"], cl["pst"])} · W {cl["W"]:.2f} m', (X0, y)); y += 24
        j = sim.idx(t)
        if j is not None:
            A = sim.A; ku = A['ku'][j]
            if A['req'][j] == 2:
                c = A['c'][j]
                txt(f'{"조향 (state_node)" if sim.steer == "state" else "0x320  Request 2"} · 프레임 {D.f0 + ku} 결과 (찍힌 지 {A["age"][j] * 1000:.0f} ms) · {CSRC[A["csrc"][j]]}' + (' · 가드에 잘림' if A['clip'][j] else ''), (X0, y), f14, (120, 230, 140)); y += 20
                txt(f'       C0 {c[0]:+.3f}  C1 {c[1]:+.4f}  C2 {c[2]:+.5f}  C3 {c[3]:+.6f}', (X0, y), f14, (120, 230, 140)); y += 22
            else:
                txt(f'{"조향 대상 없음 (L1·R1 없음)" if sim.steer == "state" else "0x320  Request 0 (비활성)"} · ' + ('새 결과 없음' if ku < 0 or A['age'][j] > sim.stale + 0.4 else f'프레임 {D.f0 + ku} status {STATUS[D.status[ku]]}') +
                    f' → AURIX {"직전 조향 유지" if sim.inactive == "hold" else "조향 0°"} (가정)', (X0, y), f14, (255, 120, 120)); y += 42
            txt(f'차  속도 {A["v"][j]:.2f} km/h (설정 {sim.vset:g} ± {sim.spd_amp:g}) · 도로 단면 {D.f0 + A["jr"][j] if A["jr"][j] >= 0 else "-"}', (X0, y)); y += 20
            txt(f'    조향 명령 {A["dcmd"][j]:+.2f}° + 오차 {A["err"][j]:+.2f}° = {A["dapp"][j]:+.2f}°', (X0, y)); y += 20
            txt(f'    녹화 차 경로에서 횡 {A["ey"][j]:+.2f} m · 도로 대비 헤딩 {math.degrees(A["epsi"][j]):+.1f}° · ' + (f'여유 L {A["offL"][j]:+.2f} m  R {A["offR"][j]:+.2f} m' if np.isfinite(A['offL'][j]) else '차 자리에 차선 데이터 없음'),
                (X0, y), f14, (255, 110, 110) if A['dep'][j] else (225, 225, 225)); y += 22
        txt(f'실행: {"개루프" if sim.open else "폐루프"} · 번호검사 {"켬" if sim.idcheck else "끔"} · S자 {"±%g°" % sim.weave if sim.weave_on else "끔"} · C0안정화 {"켬" if sim.c0hold else "끔"} · 시작 {D.f0 + sim.start} · ego {sim.ego} · 지연 {sim.lat_fixed:g} ms · 시드 {sim.seed} · 주시 {sim.ld:g} m · 배율 {sim.scale:g} · 헤딩 보정 {"GPS" if sim.hc == "gps" else "이상적" if sim.hc == "ideal" else "끔"} · 이탈 {sim.dep_events}회',
            (X0, y), f14, (160, 200, 160)); y += 24
        plot((X0, y, PW - 20, 78), 'ey', 1.0, '녹화 차 경로에서 횡 위치 y', 'm', t); y += 82
        plot((X0, y, PW - 20, 78), 'dapp', 10.0, '적용 조향 (아래 빨강 = Request 0)', '°', t); y += 84
        if typing[0] is not None: txt((f'이동할 시간(s): {typing[0][1:]}_  (Enter)' if typing[0].startswith('s') else f'이동할 프레임: {typing[0]}_  (Enter)'), (X0, y), f16, (255, 220, 120))
        elif msg[0][0] and time.time() - msg[0][1] < 4: txt(msg[0][0], (X0, y), f14, (255, 220, 120))

    def draw_timeline(t):
        pygame.draw.rect(scr, BG, (0, RH, W, TH)); scr.blit(strip, TL.topleft)
        txt(f'띠 ① 출력 status (초록 Good·노랑 Normal·빨강 Bad) ② Request (초록 2·진빨강 0) ③ 직선/곡선 판정 (파랑 직선·주황 곡선, |C1|≥{MODE_THR} {MODE_N}프레임) ④ 11-11 구간 분류 (회색 안보임) · 빨간 눈금 이탈 · 보라 눈금 안전 요원 개입', (10, RH + 8), f12, (150, 150, 160))
        for xx in marks[0]: pygame.draw.line(scr, (255, 60, 60), (xx, TL.y - 7), (xx, TL.y))
        for xx in fixmarks[0]: pygame.draw.line(scr, (230, 80, 255), (xx, TL.y - 14), (xx, TL.y - 8), 3)   # 보라 눈금 = v7 안전 요원 개입 (번호 바뀜 검사로 고친 프레임 포함)
        sx = TL.x + int(sim.start / D.n * TL.w); pygame.draw.line(scr, (80, 200, 255), (sx, TL.y - 7), (sx, TL.bottom + 4), 2)
        fx = lambda f: TL.x + (f - D.f0) / D.n * TL.w
        sec = lambda f: (f - 2502) * FDT                                              # MATLAB 그래프와 같은 시간축 (프레임 2502 = 0 s)
        s_lo, s_hi = sec(D.f0), sec(D.f0 + D.n - 1)
        for sv in range(int(math.ceil(s_lo / 20)) * 20, int(s_hi) + 1, 20):           # 20 s 마다 작은 눈금 · 100 s 마다 숫자
            big = sv % 100 == 0; xx = fx(2502 + sv / FDT)
            pygame.draw.line(scr, (200, 200, 210) if big else (95, 95, 105), (xx, TL.bottom + 1), (xx, TL.bottom + (8 if big else 4)))
            if big and TL.x + 40 < xx < TL.right - 40: txt(f'{sv} s', (xx - 14, TL.bottom + 8), f12, (190, 190, 200))
        txt(f'{s_lo:g} s', (TL.x, TL.bottom + 8), f12, (130, 130, 140)); txt(f'{s_hi:g} s', (TL.right - 44, TL.bottom + 8), f12, (130, 130, 140))
        kc = min(int(t / FDT + 1e-9), D.n - 1); cx = fx(D.f0 + kc)
        pygame.draw.rect(scr, (255, 255, 255), (cx - 1, TL.y - 3, 3, TL.h + 6))
        lb = f16.render(f'{sec(D.f0 + kc):.1f} s  (프레임 {D.f0 + kc})', True, (20, 20, 20)); bx = min(max(cx - lb.get_width() / 2 - 4, 0), W - lb.get_width() - 8)
        pygame.draw.rect(scr, (255, 255, 255), (bx, TL.bottom + 24, lb.get_width() + 8, 20), border_radius=4); scr.blit(lb, (bx + 4, TL.bottom + 25))
        mx, my = pygame.mouse.get_pos()                                               # 마우스를 올린 곳의 프레임
        if TL.inflate(0, 16).collidepoint(mx, my):
            fm = D.f0 + min(D.n - 1, max(0, int((mx - TL.x) / TL.w * D.n)))
            pygame.draw.line(scr, (255, 220, 120), (mx, TL.y), (mx, TL.bottom))
            hb = f14.render(f'{sec(fm):.1f} s  (프레임 {fm})', True, (20, 20, 20))
            hx = min(max(mx - hb.get_width() / 2 - 4, 0), W - hb.get_width() - 8)
            pygame.draw.rect(scr, (255, 220, 120), (hx, TL.y - 26, hb.get_width() + 8, 20), border_radius=4); scr.blit(hb, (hx + 4, TL.y - 25))

    HELP = ['Space 재생/멈춤 · ←/→ 1프레임 · Shift+←/→ 10 · PgUp/PgDn 100 · Home/End · ↑/↓ (또는 +/-) 배속 ×2 / ÷2 (x0.125 ~ x32)',
            '타임라인 클릭·끌기 = 이동 (눈금 = 시간 s, 프레임 2502 = 0 s, MATLAB 그래프와 같음) · T 초 Enter = 시간으로 이동 · G 숫자 Enter = 프레임으로 이동',
            'R 지금 프레임부터 차를 녹화 차 자리에 놓고 다시 · 0 처음부터 다시 · N 새 시드(오차)',
            '[ ] 설정 속도 ∓0.1 km/h · ; \' 주시거리 ∓0.5 m · , . 계수 배율 ∓0.1 · C 헤딩 보정 · I Request 0 때 동작',
            f'J 차선 번호 바뀜 검사 켬/끔 (보라 눈금 = 고친 프레임) · Y S자 흔들림 켬/끔 (±{sim.weave or 12:g}°, 주기 {sim.weave_T:g} s, 폐루프에서 확인) · 기본 C0 안정화 끔(후보정 노드로 옮김)',
            f'K 직선 C0 안정화 켬/끔 (시험: 직선에서는 같은 차선 유지, |ΔC0|≥{HOLD_DC0} m 가 {HOLD_N}프레임 이어질 때만 갱신 · 영상 위 흰 가는 선 = 안정화 전 원래 출력)',
            'O 폐루프(기본, 실차) ↔ 개루프 (개루프: L1·R1 이 차 움직임과 무관 → 스테이트머신 출력 자체 점검) · 영상 위 선 = 스테이트머신 L1·R1',
            'U state_node ego 입력: none(기본, 실차 EGO_GPS=0) → gpsyaw(GPS 헤딩 1 s 늦음) → actual → gps · C 0x320 헤딩 지연 보정: gps(기본, 실차) → off → ideal',
            'P 조향 기준 바꾸기 (state_node 중앙선 ↔ 후처리 → 0x320) · V 시점 바꾸기 (위에서 내려오는 도로 ↔ 실차 시점) · Z/X 확대/축소 · E 이번 실행 CSV 저장 (out/) · H 닫기 · Q/Esc 끝',
            '',
            '차선: 굵은 선 = 스테이트머신 측정 · 가는 연한 선 = 예측 · 회색 = 그 외(가상) · 흐린 것 = 아직 안 찍힌 프레임',
            '흰 점선 = 도로 중앙선 (L1·R1 가운데) · 초록 선 = 차가 지금 따라가는 선 (기본 state_node 중앙선, P 로 0x320) · 노란 원 = 주시점',
            '흰 직사각형 = 시뮬레이터 차 (이탈하면 빨강) · 회색 테두리 = 녹화 차 자리']

    clock = pygame.time.Clock(); tmax = (D.n - 1) * FDT + FDT - TXDT
    while True:
        dtw = clock.tick(60) / 1000.0
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT: return
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and TL.inflate(0, 16).collidepoint(ev.pos): drag[0] = True
            if ev.type == pygame.MOUSEBUTTONUP and ev.button == 1: drag[0] = False
            if ev.type != pygame.KEYDOWN: continue
            kk, mod = ev.key, ev.mod
            if typing[0] is not None:
                if kk == pygame.K_RETURN:
                    try:
                        fgo = int(round(2502 + float(typing[0][1:]) / FDT)) if typing[0].startswith('s') else int(typing[0])
                        t_abs[0] = (min(max(fgo, D.f0), D.f0 + D.n - 1) - D.f0) * FDT
                    except ValueError: pass
                    typing[0] = None
                elif kk == pygame.K_ESCAPE: typing[0] = None
                elif kk == pygame.K_BACKSPACE: typing[0] = typing[0][:-1] if typing[0] != 's' else 's'
                elif ev.unicode.isdigit() or (ev.unicode == '.' and typing[0].startswith('s')): typing[0] += ev.unicode
                continue
            st = 10 if mod & pygame.KMOD_SHIFT else 1; cur = min(int(t_abs[0] / FDT + 1e-9), D.n - 1)
            if kk in (pygame.K_q, pygame.K_ESCAPE): return
            elif kk == pygame.K_SPACE: playing[0] = not playing[0]
            elif kk == pygame.K_RIGHT: t_abs[0] = (int(t_abs[0] / FDT + 1e-9) + st) * FDT
            elif kk == pygame.K_LEFT: t_abs[0] = (math.ceil(t_abs[0] / FDT - 1e-9) - st) * FDT
            elif kk == pygame.K_PAGEUP: t_abs[0] += 100 * FDT
            elif kk == pygame.K_PAGEDOWN: t_abs[0] -= 100 * FDT
            elif kk == pygame.K_HOME: t_abs[0] = 0
            elif kk == pygame.K_END: t_abs[0] = tmax
            elif kk in (pygame.K_UP, pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS): rate[0] = min(32, rate[0] * 2); msg[0] = (f'재생 배속 x{rate[0]:g}', time.time())
            elif kk in (pygame.K_DOWN, pygame.K_MINUS, pygame.K_KP_MINUS): rate[0] = max(0.125, rate[0] / 2); msg[0] = (f'재생 배속 x{rate[0]:g}', time.time())
            elif kk == pygame.K_g: typing[0] = ''; playing[0] = False
            elif kk == pygame.K_t: typing[0] = 's'; playing[0] = False
            elif kk == pygame.K_h: show_help[0] = not show_help[0]
            elif kk == pygame.K_r: rerun(cur, f'프레임 {D.f0 + cur} 부터 다시 시작')
            elif kk == pygame.K_0: rerun(0, '처음부터 다시')
            elif kk == pygame.K_n: sim.seed += 1; rerun(sim.start, f'시드 {sim.seed}')
            elif kk == pygame.K_LEFTBRACKET: sim.vset = round(max(0.3, sim.vset - 0.1), 2); rerun(sim.start, f'설정 속도 {sim.vset} km/h')
            elif kk == pygame.K_RIGHTBRACKET: sim.vset = round(sim.vset + 0.1, 2); rerun(sim.start, f'설정 속도 {sim.vset} km/h')
            elif kk == pygame.K_SEMICOLON: sim.ld = max(0.5, sim.ld - 0.5); rerun(sim.start, f'주시거리 {sim.ld} m')
            elif kk == pygame.K_QUOTE: sim.ld += 0.5; rerun(sim.start, f'주시거리 {sim.ld} m')
            elif kk == pygame.K_COMMA: sim.scale = round(max(0.1, sim.scale - 0.1), 2); rerun(sim.start, f'계수 배율 {sim.scale}')
            elif kk == pygame.K_PERIOD: sim.scale = round(sim.scale + 0.1, 2); rerun(sim.start, f'계수 배율 {sim.scale}')
            elif kk == pygame.K_k: sim.c0hold = not sim.c0hold; rerun(sim.start, f'직선 C0 안정화 {"켬" if sim.c0hold else "끔"} (|ΔC0|≥{HOLD_DC0} {HOLD_N}프레임 이어져야 갱신)')
            elif kk == pygame.K_j: sim.idcheck = not sim.idcheck; rerun(sim.start, f'차선 번호 바뀜 검사 {"켬" if sim.idcheck else "끔"}')
            elif kk == pygame.K_y:
                sim.weave_on = not sim.weave_on; sim.weave = sim.weave or 12.0; rerun(sim.start, f'S자 흔들림 {"±%g° 주기 %g s" % (sim.weave, sim.weave_T) if sim.weave_on else "끔"}')
            elif kk == pygame.K_o: sim.open = not sim.open; rerun(sim.start, '개루프 (스테이트머신 입력 = 녹화 차 후보)' if sim.open else '폐루프 (스테이트머신 입력 = 시뮬레이터 차가 본 후보)')
            elif kk == pygame.K_u: sim.ego = {'none': 'gpsyaw', 'gpsyaw': 'actual', 'actual': 'gps', 'gps': 'none'}.get(sim.ego, 'none'); rerun(sim.start, f'ego {sim.ego}')
            elif kk == pygame.K_c: sim.hc = {'gps': 'off', 'off': 'ideal', 'ideal': 'gps'}[sim.hc]; rerun(sim.start, f'헤딩 지연 보정 {sim.hc} (gps = 실차 lane_can_tx_node 방식 · ideal = 정확한 자세 · off)')
            elif kk == pygame.K_i: sim.inactive = 'straight' if sim.inactive == 'hold' else 'hold'; rerun(sim.start, f'Request 0 때 {sim.inactive}')
            elif kk == pygame.K_p: sim.steer = 'post' if sim.steer == 'state' else 'state'; rerun(sim.start, '조향 기준: ' + ('state_node 중앙선' if sim.steer == 'state' else '후처리 → 0x320'))
            elif kk == pygame.K_v: view[0] = 'road' if view[0] == 'car' else 'car'; msg[0] = ('시점: ' + ('실차 시점 (차 고정, 프레임마다 갱신)' if view[0] == 'car' else '도로 시점 (위에서 내려옴)'), time.time())
            elif kk == pygame.K_z: S[0] = min(300, S[0] * 1.25)
            elif kk == pygame.K_x: S[0] = max(15, S[0] / 1.25)
            elif kk == pygame.K_e:
                os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
                p = os.path.join(HERE, 'out', f'v7_{D.f0 + sim.start}_seed{sim.seed}_{time.strftime("%Y%m%d_%H%M%S")}.csv'); sim.export(p); sim.export_frames(p[:-4] + '_frames.csv'); msg[0] = (f'저장: {p} (+ _frames.csv)', time.time())
        if drag[0]: t_abs[0] = int((pygame.mouse.get_pos()[0] - TL.x) / TL.w * D.n) * FDT
        if playing[0]: t_abs[0] += dtw * rate[0]
        t_abs[0] = min(max(t_abs[0], 0.0), tmax)
        if t_abs[0] >= tmax: playing[0] = False
        t = round(t_abs[0] / TXDT) * TXDT
        (draw_car_view if view[0] == 'car' else draw_road)(t); draw_panel(t); draw_timeline(t)
        if show_help[0]:
            box = pygame.Rect(30, 120, W - 60, 30 + 24 * len(HELP)); pygame.draw.rect(scr, (15, 15, 20), box); pygame.draw.rect(scr, (120, 120, 140), box, 1)
            for i, l in enumerate(HELP): txt(l, (box.x + 16, box.y + 14 + 24 * i), f16)
        pygame.display.flip()
        if a.screenshot: pygame.image.save(scr, a.screenshot); return


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--data', default=DEF_DATA); ap.add_argument('--video', default=DEF_VIDEO)
    ap.add_argument('--start', type=int, default=2500); ap.add_argument('--end', type=int, default=7000)
    ap.add_argument('--goto', type=int, default=0, help='처음 보여 줄 프레임')
    ap.add_argument('--vset', type=float, default=2.0, help='설정 속도 km/h (MAX_SPEED 200 = 2 km/h)')
    ap.add_argument('--speed-err', type=float, default=0.2); ap.add_argument('--steer-err', type=float, default=1.0)
    ap.add_argument('--lookahead', type=float, default=3.5, help='AURIX 주시거리 m (펌웨어 값 미확인 → live_params LOOKAHEAD)')
    ap.add_argument('--wheelbase', type=float, default=0.44)
    ap.add_argument('--coef-scale', type=float, default=1.0, help='COEF_SCALE')
    ap.add_argument('--inactive', choices=('hold', 'straight'), default='hold', help='Request 0 일 때 AURIX 동작 가정')
    ap.add_argument('--steer', choices=('state', 'post'), default='post', help='조향 기준: state = state_node L1·R1 가운데 (v7 기본) · post = 후처리 path/center → 0x320 (v6)')
    ap.add_argument('--stale', type=float, default=0.5, help='stale_timeout_s')
    ap.add_argument('--latency-ms', type=float, default=350.0, help='카메라 → /lane/post 지연 ms (2026-12-02 실측 350 ms). 0 이하 = 데이터의 프레임별 처리 시간')
    ap.add_argument('--x0', type=float, default=3.5); ap.add_argument('--car-len', type=float, default=0.7); ap.add_argument('--car-wid', type=float, default=0.5)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--c0-thr', type=float, default=None, help='직선 C0 안정화 기준 m (기본 HOLD_DC0)')
    ap.add_argument('--no-c0-hold', dest='c0_hold', action='store_false', help='후보정(직선 C0 안정화) 끄고 시작 — v7 기본 켬 = 실차 POSTCORR=1')
    ap.add_argument('--idcheck', action='store_true', help='차선 번호 바뀜 검사 켜고 시작 (2026-12-03 사용자: 취소 → 기본 끔, 비교용으로만 남김)')
    ap.add_argument('--no-idcheck', action='store_true', help='(예전 옵션, 지금은 기본이 끔)')
    ap.add_argument('--weave-deg', type=float, default=0.0, help='S자 시험: 조향에 더할 좌우 흔들림 진폭 도 (0 = 끔)')
    ap.add_argument('--weave-period', type=float, default=4.0, help='S자 시험 흔들림 주기 s')
    ap.add_argument('--open-loop', action='store_true', help='개루프로 시작 (v7 기본 폐루프 = 실차처럼 시뮬레이터 차 카메라가 본 후보)')
    ap.add_argument('--closed-loop', action='store_true', help='(예전 옵션, v7 은 기본 폐루프)')
    ap.add_argument('--hc', choices=('gps', 'ideal', 'off'), default='gps', help='0x320 헤딩 지연 보정: gps = 실차 lane_can_tx_node 방식(HEADING_COMP=1, GPS 헤딩 1 s 늦음) · ideal = 정확한 자세 · off')
    ap.add_argument('--no-takeover', action='store_true', help='폐루프 개입 끔 (기본: 차선 이탈·녹화 경로에서 2 m·헤딩 30° 넘으면 개입 1회로 세고 녹화 차 자리로 되돌림)')
    ap.add_argument('--no-send-on-new', action='store_true', help='0x320 즉시 송신 끔 (실차 SEND_ON_NEW=0, 50 ms 주기만)')
    ap.add_argument('--ego-delay', type=float, default=1.0, help='--ego gps 일 때 헤딩 지연 s (GPS_Heading_Transfer 는 약 1 s 늦음)')
    ap.add_argument('--ego', choices=('none', 'actual', 'gps', 'gpsyaw'), default='none', help='state_node 의 /ego/speed·yaw: none 없음 (v7 기본 = 실차 EGO_GPS=0) · gpsyaw GPS 헤딩만(--ego-delay 늦음, EGO_GPS=1) · actual 실제 헤딩+속도 · gps 늦은 헤딩+속도')
    ap.add_argument('--cam-height', type=float, default=0.98, help='lane_cand 카메라 높이 m (2026-12-02: 이 녹화 영상은 0.98 m 가 맞음 — 1.1 이면 측정 비율·차로 폭 나빠짐. 실차 live_params 는 1.1)'); ap.add_argument('--cam-pitch', type=float, default=2.4)
    ap.add_argument('--headless', action='store_true'); ap.add_argument('--screenshot', default='')
    a = ap.parse_args()
    global HOLD_DC0
    if a.c0_thr is not None: HOLD_DC0 = a.c0_thr
    f0, f1 = max(a.start, 2502), min(a.end, 7007)
    a._cands = candidates(f0, f1, a.cam_height, a.cam_pitch); a._core = Core6(); a._core.set_idcheck(0)          # 참고용 도로(녹화 차 그대로)는 원래 규칙으로
    D = Data(reference(a._core, a._cands, f0), f0, f1); sim = Sim(D, a)
    if a.headless:
        print(summary(sim)); os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
        p = os.path.join(HERE, 'out', f'v7_{a.steer}_{D.f0}-{D.f0 + D.n - 1}_seed{a.seed}_{"open" if a.open_loop else "closed"}_id{"on" if a.idcheck else "off"}_ego{a.ego}_weave{a.weave_deg:g}' + (f'_c0thr{HOLD_DC0:g}' if a.c0_hold else '_noc0') + f'_hc{a.hc}' + f'_h{a.cam_height:g}.csv'); sim.export(p); sim.export_frames(p[:-4] + '_frames.csv'); print('CSV:', p, '+', p[:-4] + '_frames.csv'); return
    gui(sim, a.video, a)


if __name__ == '__main__':
    main()
