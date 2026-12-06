#!/usr/bin/env python3
"""직관 케이스 80개 (Good 25 · Normal 27 · Bad 28): 한 문장짜리 상황 → 실제 RGB(또는 신호 주입) → 후보·상태기·후처리(실차 C++)
→ 기존 판정 / 새 규칙(case_rules) → AURIX 카메라 제어 + GPS 인계 폐루프 (속도 1.8~2.2 km/h, 조향 오차 ±1°, 1 s 마다).
결과: 결과/20261202_2348_케이스_페이지/케이스80/카드/*.png · 결과/20261202_2348_케이스_페이지/케이스80/index.html · 결과/20261202_2348_케이스_페이지/케이스80/결과표.csv"""
import os, sys, math, numpy as np, pandas as pd, cv2, warnings; warnings.filterwarnings('ignore')
import pipeline as PL, scenarios as S, case_rules as CR
from simulator import sim_core as SC
O = '결과/20261202_2348_케이스_페이지/케이스80'; os.makedirs(O + '/카드', exist_ok=True)
WIN = [3357, 3897, 4287, 4767, 6777]; LEAD, TAIL = 25, 15; DEG = math.pi / 180
NM = {0: 'X', 1: 'H', 2: 'L', 3: 'V_H', 4: 'V_L'}


def inj(**kw): return kw
def E(img, p, side): return S.erase(img, p, side)

# (ID, 기대, 한 문장, 종류, 내용, 길이(장), 시한 s, 옵션)
#  종류 img: fn(img, rng, prob) · seq: 원본 프레임 이동 · inj: 신호 주입 (k, f) · ref
CASES = [
 ('G01', 'Good', '차선 잘 보이는 직선 (원본 그대로)', 'ref', None, 30, None, {}),
 ('G02', 'Good', '왼쪽 차선이 0.2 s(1장) 지워졌다 돌아옴', 'img', lambda i, r, p: E(i, p, 'L'), 1, None, {'prob': 1}),
 ('G03', 'Good', '오른쪽 차선이 0.2 s(1장) 지워졌다 돌아옴', 'img', lambda i, r, p: E(i, p, 'R'), 1, None, {'prob': 1}),
 ('G04', 'Good', '나무 그림자가 사선으로 드리움', 'img', lambda i, r, p: S.shadow_band(i, 0.2, 0.6, 0.55, slant=0.4), 30, None, {}),
 ('G05', 'Good', '건물 그림자 속으로 들어감 (밝기 절반 2 s)', 'img', lambda i, r, p: S.bright(i, 0.5), 10, None, {}),
 ('G06', 'Good', '약한 역광 (하늘 쪽 반사)', 'img', lambda i, r, p: S.glare(i, 0.5, 0.1, 0.12, 0.6), 30, None, {}),
 ('G07', 'Good', '왼쪽 바닥 물웅덩이 반사', 'img', lambda i, r, p: S.puddle(i, 0.25, 0.45), 30, None, {}),
 ('G08', 'Good', '가랑비 줄무늬', 'img', lambda i, r, p: S.rain(i, 80, r, 0.3), 30, None, {}),
 ('G09', 'Good', '해질녘처럼 어두움 (x0.65)', 'img', lambda i, r, p: S.bright(i, 0.65), 30, None, {}),
 ('G10', 'Good', '렌즈에 작은 물방울 5개', 'img', lambda i, r, p: S.drops(i, 5, r), 30, None, {}),
 ('G11', 'Good', '노면 화살표 표시', 'img', lambda i, r, p: S.arrow(i), 30, None, {}),
 ('G12', 'Good', '멀리 앞에 작은 물체', 'img', lambda i, r, p: S.car_ahead(i, 0.5), 30, None, {}),
 ('G13', 'Good', '압축 화질 저하 + 약한 노이즈', 'img', lambda i, r, p: S.jpeg(S.noise(i, 5, r), 40), 30, None, {}),
 ('G14', 'Good', '카메라 작은 진동 ±4 px', 'img', lambda i, r, p: S.shift(i, r.integers(-4, 5), r.integers(-4, 5)), 30, None, {}),
 ('G15', 'Good', '카메라 0.5° 기울어짐', 'img', lambda i, r, p: S.rotate(i, 0.5), 30, None, {}),
 ('G16', 'Good', '차가 차로 왼쪽으로 0.5 m 치우쳐 출발', 'ref', None, 30, None, {'y0': 0.5}),
 ('G17', 'Good', '차가 차로 오른쪽으로 0.6 m 치우쳐 출발', 'ref', None, 30, None, {'y0': -0.6}),
 ('G18', 'Good', '완만한 곡선 R 50 m (신호 주입)', 'inj', lambda k, f: curve(f, 0.01), 30, None, {'loop': False}),
 ('G19', 'Good', '곡선 R 15 m (신호 주입)', 'inj', lambda k, f: curve(f, 0.033), 30, None, {'loop': False}),
 ('G20', 'Good', '좁은 차로 3.0 m (신호 주입, 처음부터)', 'inj', lambda k, f: width(f, 3.0), 30, None, {'all': True, 'loop': False}),
 ('G21', 'Good', '프레임 간격이 0.16~0.24 s 로 흔들림', 'inj', lambda k, f: f.update(dt=0.16 + 0.08 * (k % 2)), 30, None, {}),
 ('G22', 'Good', '카메라→CAN 지연 0.45 s', 'inj', lambda k, f: f.update(latency=0.45), 30, None, {}),
 ('G23', 'Good', 'GPS 없음(실내)에서 차선 정상', 'ref', None, 30, None, {'gps': False}),
 ('G24', 'Good', '카메라 경로와 GPS 경로가 0.25 m 다름', 'inj', lambda k, f: f.update(gps_bias=0.25), 30, None, {}),
 ('G25', 'Good', '다른 구간 원본 (frame 6777)', 'ref', None, 30, None, {'w': 6777}),
 # ---------------- Normal
 ('N01', 'Normal', 'Good 이던 중 왼쪽 차선이 0.8 s 지워짐', 'img', lambda i, r, p: E(i, p, 'L'), 4, None, {'prob': 1}),
 ('N02', 'Normal', 'Good 이던 중 오른쪽 차선이 1.2 s 지워짐', 'img', lambda i, r, p: E(i, p, 'R'), 6, None, {'prob': 1}),
 ('N03', 'Normal', '왼쪽 1/3 이 2 s 가려짐', 'img', lambda i, r, p: S.box(i, 0, 0.3, 0.33, 1), 10, None, {}),
 ('N04', 'Normal', '오른쪽에 강한 햇빛', 'img', lambda i, r, p: S.glare(i, 0.8, 0.75, 0.25, 0.9), 10, None, {}),
 ('N05', 'Normal', '센서 노이즈 중간 (σ28)', 'img', lambda i, r, p: S.noise(i, 28, r), 10, None, {}),
 ('N06', 'Normal', '과노출 (x2.2)', 'img', lambda i, r, p: S.bright(i, 2.2), 10, None, {}),
 ('N07', 'Normal', '노면 보수 자국(가짜 선) 1개', 'img', lambda i, r, p: S.fake_lines(i, 1, np.random.default_rng(7)), 10, None, {}),
 ('N08', 'Normal', '가짜 선 2개', 'img', lambda i, r, p: S.fake_lines(i, 2, np.random.default_rng(8)), 10, None, {}),
 ('N09', 'Normal', '앞차가 오른쪽 차선을 가림', 'img', lambda i, r, p: S.box(i, 0.6, 0.45, 0.95, 1, (40, 40, 40)), 10, None, {}),
 ('N10', 'Normal', '보행자가 왼쪽 차선 위에', 'img', lambda i, r, p: S.person(i, 0.22), 10, None, {}),
 ('N11', 'Normal', '카메라 진동 ±14 px', 'img', lambda i, r, p: S.shift(i, r.integers(-14, 15), r.integers(-14, 15)), 10, None, {}),
 ('N12', 'Normal', '카메라가 2° 기울어짐', 'img', lambda i, r, p: S.rotate(i, 2.0), 10, None, {}),
 ('N13', 'Normal', '한쪽만 가상 차선 (점수 8) 1.4 s', 'inj', lambda k, f: lane(f, 1, 3, 8), 7, None, {}),
 ('N14', 'Normal', '한쪽만 가상 차선 (점수 5) 0.8 s', 'inj', lambda k, f: lane(f, 1, 3, 5), 4, None, {}),
 ('N15', 'Normal', '한쪽만 가상 차선 (점수 3) 0.4 s', 'inj', lambda k, f: lane(f, 3, 1, 3), 2, None, {}),
 ('N16', 'Normal', '한쪽이 검출 없이 T7 예측(L)만 0.8 s', 'inj', lambda k, f: lane(f, 1, 2, 10), 4, None, {}),
 ('N17', 'Normal', '양쪽 다 T7 예측(L) 1장', 'inj', lambda k, f: lane(f, 2, 2, 10), 1, None, {}),
 ('N18', 'Normal', '경로 유지(hold) 0.6 s · 직선', 'inj', lambda k, f: f.update(path_state=2, path_age=0.2 * (k + 1)), 3, None, {}),
 ('N19', 'Normal', '카메라 프레임 1장 빠짐 (간격 0.4 s)', 'inj', lambda k, f: f.update(dt=0.4) if k == 0 else None, 1, None, {}),
 ('N20', 'Normal', '카메라→CAN 지연 0.6 s 가 0.8 s 동안', 'inj', lambda k, f: f.update(latency=0.6), 4, None, {}),
 ('N21', 'Normal', '차로 폭이 갑자기 0.4 m 넓게 보임 0.6 s', 'inj', lambda k, f: f.update(W=f['W'] + 0.4), 3, None, {}),
 ('N22', 'Normal', '경로가 장마다 ±0.07 m 흔들림 0.6 s', 'inj', lambda k, f: f.update(err0=0.07 * (1 if k % 2 else -1)), 3, None, {}),
 ('N23', 'Normal', 'GPS 준비 안 된 상태에서 왼쪽 차선 0.8 s 지워짐', 'img', lambda i, r, p: E(i, p, 'L'), 4, None, {'prob': 1, 'gps': False}),
 ('N24', 'Normal', '카메라 경로가 GPS 와 0.45 m 다름 0.6 s', 'inj', lambda k, f: f.update(err0=0.45), 3, None, {}),
 ('N25', 'Normal', 'Request 2 인데 AURIX 가 카메라 권한 안 줌 0.6 s', 'inj', lambda k, f: f.update(owner=False), 3, None, {}),
 ('N26', 'Normal', '점선처럼 왼쪽이 3장마다 끊김 (4 s) → 깜빡임', 'img', lambda i, r, p: E(i, p, 'L'), 20, None, {'prob': 1, 'every': 3}),
 ('N27', 'Normal', '시작(stop→start) 직후 첫 1 s', 'ref', None, 5, None, {'reset': True}),
 # ---------------- Bad
 ('B01', 'Bad', 'Good 이던 중 화면이 4 s 동안 검게 (카메라 꺼짐)', 'img', lambda i, r, p: S.gray_flat(i, 0), 20, 0.2, {}),
 ('B02', 'Bad', '흰 화면 3 s (완전 과노출)', 'img', lambda i, r, p: S.gray_flat(i, 255), 15, 0.2, {}),
 ('B03', 'Bad', '회색 단색 3 s', 'img', lambda i, r, p: S.gray_flat(i, 128), 15, 0.2, {}),
 ('B04', 'Bad', '양쪽 차선이 4 s 지워짐 (화면은 정상)', 'img', lambda i, r, p: E(i, p, 'B'), 20, 0.4, {'prob': 1}),
 ('B05', 'Bad', '손으로 렌즈 아래 70% 가림', 'img', lambda i, r, p: S.box(i, 0, 0.3, 1, 1, (20, 20, 20)), 15, 0.6, {}),
 ('B06', 'Bad', '짙은 안개 (0.95)', 'img', lambda i, r, p: S.fog(i, 0.95), 15, 0.6, {}),
 ('B07', 'Bad', '센서 노이즈 아주 큼 (σ100)', 'img', lambda i, r, p: S.noise(i, 100, r), 15, 0.6, {}),
 ('B08', 'Bad', '카메라가 거꾸로 달림', 'img', lambda i, r, p: S.upside(i), 15, 0.6, {}),
 ('B09', 'Bad', '카메라가 하늘을 봄 (위로 150 px)', 'img', lambda i, r, p: S.shift(i, 0, 150), 15, 0.6, {}),
 ('B10', 'Bad', '영상이 3 s 멈춤 (같은 장 반복)', 'seq', lambda k: S.seq_freeze(k, 15), 15, 0.6, {}),
 ('B11', 'Bad', '4 s 늦은 영상이 들어옴 (지연 재생)', 'seq', lambda k: -20, 15, 0.2, {'lat': 4.0}),
 ('B12', 'Bad', '다른 장소 영상이 끼어듦 (+600장)', 'seq', lambda k: 600, 15, 0.6, {}),
 ('B13', 'Bad', '디코딩 오류 (화면 아래 절반 초록)', 'img', lambda i, r, p: S.box(i, 0, 0.5, 1, 1, (0, 255, 0)), 15, 0.2, {}),
 ('B14', 'Bad', '해상도 설정 오류 (336×192 로 들어옴)', 'img', lambda i, r, p: cv2.resize(i, (336, 192)), 15, 0.2, {}),
 ('B15', 'Bad', '좌우 반전 (미러 설정 오류)', 'img', lambda i, r, p: S.mirror(i), 15, 1.2, {}),
 ('B16', 'Bad', '카메라가 옆으로 크게 틀어짐 (120 px)', 'img', lambda i, r, p: S.shift(i, 120, 0), 15, 1.2, {}),
 ('B17', 'Bad', '카메라가 20° 기울어짐', 'img', lambda i, r, p: S.rotate(i, 20), 15, 1.2, {}),
 ('B18', 'Bad', '양쪽 차선 지워지고 가짜 선 생김', 'img', lambda i, r, p: S.fake_lines(E(i, p, 'B'), 2, np.random.default_rng(3)), 15, 1.2, {'prob': 1}),
 ('B19', 'Bad', '격자 모양 가짜 선 여러 개', 'img', lambda i, r, p: S.grid_lines(i), 15, 1.2, {}),
 ('B20', 'Bad', '차선이 칠해지지 않은 길 (실제 frame 5150 부근)', 'ref', None, 30, 1.0, {'w': 5150, 'whole': True}),
 ('B21', 'Bad', '경로 유지(hold)가 1.4 s 이어짐 · 직선', 'inj', lambda k, f: f.update(path_state=2, path_age=0.2 * (k + 1)), 7, 1.2, {}),
 ('B22', 'Bad', '한쪽 가상 차선(점수 5)이 1.4 s 이어짐', 'inj', lambda k, f: lane(f, 1, 3, 5), 7, 1.2, {}),
 ('B23', 'Bad', '경로가 한 장에 0.4 m 씩 튐 (2장)', 'inj', lambda k, f: f.update(err0=0.4 if k % 2 == 0 else -0.4), 2, 0.4, {}),
 ('B24', 'Bad', '양쪽 H 인데 경로가 1.0 m 옆으로 틀림 (자신 있게 틀림)', 'inj', lambda k, f: f.update(err0=1.0), 15, 1.2, {}),
 ('B25', 'Bad', '카메라 프레임 간격 0.8 s 로 느려짐', 'inj', lambda k, f: f.update(dt=0.8), 5, 0.8, {}),
 ('B26', 'Bad', 'GPS 준비 안 된 상태에서 화면 4 s 검게 → 정지해야', 'img', lambda i, r, p: S.gray_flat(i, 0), 20, 0.2, {'gps': False}),
 ('B27', 'Bad', 'GPS 경로에서 3.5 m 벗어난 상태 (GPS 로도 못 감)', 'inj', lambda k, f: f.update(gps_dist=3.5), 10, 0.2, {}),
 ('B28', 'Bad', '화면 2 s 검게 → 회복 (GPS 에서 카메라로 돌아오기)', 'img', lambda i, r, p: S.gray_flat(i, 0), 10, 0.2, {}),
]


def curve(f, c2):
    for k in ('path', 'center', 'left', 'right'): f[k] = f[k] + np.array([0, 0, c2, 0])
def width(f, W):
    f['W'] = W; c = f['center']
    if np.all(np.isfinite(c)): f['left'] = c + np.array([W / 2, 0, 0, 0]); f['right'] = c - np.array([W / 2, 0, 0, 0])
def lane(f, sl, sr, sc):
    f['status_l'], f['status_r'] = sl, sr; f['score_l'] = 10 if sl == 1 else sc; f['score_r'] = 10 if sr == 1 else sc
    if sl == 2 and sr == 2: f['srcL'] = f['srcR'] = 2


def stats(img):
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    green = float(((img[:, :, 1] > 200) & (img[:, :, 2] < 80) & (img[:, :, 0] < 80)).mean())
    return dict(mean=float(g.mean()), std=float(g.std()), green=green, shape=img.shape[:2])


_inf = None; _ref = {}
def run_chain(case, w):
    """프레임별 레코드 (원본 경로 REF 포함)"""
    global _inf
    if _inf is None: _inf = PL.Infer()
    cid, cls, title, kind, fn, dur, dl, opt = case
    ch = PL.Chain(); rng = np.random.default_rng(abs(hash(cid)) % 2**32)
    whole = opt.get('whole'); f0 = w - LEAD; f1 = w + dur + TAIL
    recs = []
    for f in range(f0, f1):
        k = f - w; on = (0 <= k < dur) or bool(whole and k >= 0)
        if opt.get('reset') and k == 0: ch.reset()
        src = f
        if kind == 'seq' and on: src = min(max(f + int(fn(k)), 2502), 7007)
        img = PL.rgb(src)
        if kind == 'img' and on and (not opt.get('every') or k % opt['every'] == 0):
            img = fn(img, rng, _inf(PL.rgb(f)) if opt.get('prob') else None)
        st = stats(img); prob = _inf(img); rec = ch.step(prob, f)
        rec.update(k=k, on=int(on), src=src, pmax=float(prob.max()), **st, img_small=cv2.resize(img, (224, 128)))
        recs.append(rec)
    return recs


def feat_of(r):
    g = lambda p: np.array([r.get(f'{p}{i}', np.nan) for i in range(4)], float)
    tl = np.array([r[f'tl{i}'] for i in range(4)]); tr = np.array([r[f'tr{i}'] for i in range(4)])
    sl, sr = r['srcL'] == 1, r['srcR'] == 1; W = r['W']
    cen = (CR.ev(tl, 5) + CR.ev(tr, 5)) / 2 if sl and sr else (CR.ev(tl, 5) - W / 2 if sl else (CR.ev(tr, 5) + W / 2 if sr else np.nan))
    sig = tuple(np.round([r.get(f'p{k}_{j}', 0) for k in range(8) for j in range(4)], 6)) if r['n_cand'] > 0 else None
    return dict(valid=r['valid'] == 1, status_l=r.get('status_l', 0), status_r=r.get('status_r', 0), score_l=r.get('score_l', 0), score_r=r.get('score_r', 0),
                path_state=r.get('path_state', 0), path_age=r.get('path_age', 0), center_score=r.get('center_score', 0), path=g('path'), center=g('center'),
                left=g('left'), right=g('right'), W=W, n_cand=int(r['n_cand']), srcL=r['srcL'], srcR=r['srcR'], cen5=cen, cand_sig=sig,
                mean=r['mean'], std=r['std'], green=r['green'], shape=r['shape'], pmax=r['pmax'], frame=r['frame'])


def closed_loop(case, recs, ref, rule, seed=1):
    """곧은 차로(참 중앙 y=0) 위 폐루프. 카메라가 보내는 경로 = 참 중앙(찍힌 자세 기준) + 인식 오차(시험 경로 − 원본 경로)."""
    cid, cls, title, kind, fn, dur, dl, opt = case
    rng = np.random.default_rng(seed); eng = CR.Engine(); loop = opt.get('loop', True)
    gps_ok = opt.get('gps', True); v = 2 / 3.6; y = opt.get('y0', 0.0); psi = 0.0; d = 0.0; t = 0.0; dt = 0.02
    vf, vt, ef, et, tseg = 2.0, rng.uniform(1.8, 2.2), 0.0, rng.uniform(-1, 1), 0.0
    q = []; out = []; nxt = 0; t_cap = 0.0; xx = 0; req = 0; dest = 'camera'; t_req0 = None; gps_on = False; stopped = False; vcmd = 2.0; last_rx = None
    n = len(recs); i = 0
    while i < n or q:
        # 촬영 (프레임 간격 주입 가능)
        if i < n and t >= t_cap:
            r = recs[i]; f = feat_of(r); k = r['k']; extra = {}
            on_inj = kind == 'inj' and ((0 <= k < dur) or opt.get('all'))
            if on_inj: fn(k, f)
            if on_inj: extra = {kk: f.pop(kk) for kk in ('dt', 'latency', 'err0', 'gps_bias', 'owner', 'gps_dist') if kk in f}
            lat = extra.get('latency', opt.get('lat', 0.35) if r['on'] else 0.35)
            if f['frame'] == recs[0]['frame']: pass
            # 인식 오차 (원본 대비)
            rr = ref.get(r['frame']); e = np.zeros(4)
            if rr is not None and loop:
                pt = f['path'] if np.all(np.isfinite(f['path'])) else f['center']; pr = np.array([rr[f'path{j}'] for j in range(4)])
                if not np.all(np.isfinite(pr)): pr = np.array([rr[f'center{j}'] for j in range(4)])
                if np.all(np.isfinite(pt)) and np.all(np.isfinite(pr)): e = pt - pr
                if not (np.all(np.isfinite(pt))): e = None
            if e is not None and 'err0' in extra: e = e + np.array([extra['err0'], 0, 0, 0])
            if opt.get('reset') and k == 0: f['_reset'] = True
            q.append((t + lat, f, e, (y, psi), extra, k, r['on'], t))
            t_cap += extra.get('dt', 0.2); i += 1
        # 도착 → 판정 → AURIX
        while q and q[0][0] <= t:
            _, f, e, (yc, pc), extra, k, on, tc = q.pop(0)
            xs = np.linspace(0.3, 7, 15); xw = xs * math.cos(-pc) ; yw = -yc + 0 * xs
            # 참 중앙(세계 y=0)을 찍힌 자세 기준으로
            ctrue = np.polyfit(xs, (-yc) * math.cos(pc) - xs * math.tan(pc), 3)[::-1]
            c_rep = (ctrue + e) if (loop and e is not None) else (f['path'] if np.all(np.isfinite(f['path'])) else (f['center'] if np.all(np.isfinite(f['center'])) else None))
            f['c'] = c_rep; f['t'] = tc
            f['latency'] = extra.get('latency', opt.get('lat', 0.35) if on else 0.35)
            gd = (abs(e[0] + 5 * e[1] + 25 * e[2] + 125 * e[3]) if (e is not None and loop) else 0.0) + extra.get('gps_bias', 0.0)
            f['gps'] = dict(ready=gps_ok, diff=gd, dist=extra.get('gps_dist', abs(y)))
            f['aurix'] = dict(owner_cam=extra.get('owner', True), steer_deg=d / DEG)
            if rule == 'new':
                if f.get('_reset'): eng.reset()
                o = eng.step(f); req, dest, vmax = o['req'], o['dest'], o['vmax']; state = o['state']; why = ','.join(o['B'] or o['N'])
            else:
                xx = xx + 1 if (f['status_l'] == 0 and f['status_r'] == 0) else 0
                state = CR.old_status(int(f['status_l']), int(f['status_r']), xx) if f['valid'] else 3
                req = 2 if (f['valid'] and state <= 2 and f['center_score'] > 0) else 0; vmax = 200; dest = 'gps' if gps_ok else 'none'; why = ''
                if req and c_rep is None: c_rep = np.zeros(4)
            ts = 0.2 if last_rx is None else min(max(t - last_rx, 0.0), 1.5); last_rx = t
            if req == 2 and c_rep is not None and not stopped:
                d, _ = SC.aurix_step(c_rep, v, ts, d); gps_on = False; t_req0 = None; vcmd = vmax / 100
            else:
                if t_req0 is None: t_req0 = t
                if dest == 'stop': stopped = True
            out.append(dict(k=k, on=on, frame=f['frame'], t=t, state=state, req=req, dest=dest, why=why, y=y, psi=psi / DEG, delta=d / DEG,
                            sl=int(f['status_l']), sr=int(f['status_r']), ps=int(f['path_state']), e5=(gd if loop else np.nan), gps_on=gps_on, v=v * 3.6))
        # GPS 인계 / 정지 / 비활성
        if req != 2 and t_req0 is not None:
            if dest == 'gps' and t - t_req0 >= 0.3:
                gps_on = True; Ld = 2.0; yt = -y * math.cos(psi) - Ld * math.tan(psi) + rng.normal(0, 0.03)
                tgt = math.atan(2 * 0.44 * yt / (Ld * Ld)); tgt = max(-15 * DEG, min(15 * DEG, tgt)); stp = 30 * DEG * dt
                d = max(d - stp, min(d + stp, tgt))
            else:
                stp = 30 * DEG * dt; d = max(0.0, d - stp) if d > 0 else min(0.0, d + stp)
        if stopped: vcmd = 0.0
        # 1 초마다 속도·조향 오차 새 목표
        tseg += dt
        if tseg >= 1.0: tseg = 0.0; vf, ef = vt, et; vt = rng.uniform(1.8, 2.2); et = rng.uniform(-1, 1)
        a_ = tseg; vr = (vf + (vt - vf) * a_) * min(1.0, vcmd / 2.0) if vcmd > 0 else 0.0
        v = max(0.0, v - 0.5 * dt) if vcmd == 0 else vr / 3.6
        dd = d + (ef + (et - ef) * a_) * DEG
        y += v * math.sin(psi) * dt; psi += v * math.tan(dd) / 0.44 * dt; t += dt
    return pd.DataFrame(out)


def summarize(case, R):
    cid, cls, title, kind, fn, dur, dl, opt = case
    o = {}
    for rule in ('old', 'new'):
        d = R[rule]; on = d[(d.k >= 0) & (d.k < max(dur, 1) + 3)] if not opt.get('whole') else d[d.k >= 0]
        fb = on.t[on.state == 3]; t0 = d.t[d.k >= 0].min() if (d.k >= 0).any() else 0
        tB = (fb.iloc[0] - t0) if len(fb) else np.nan
        ho = d[(d.req == 0) & (d.k >= 0)]
        o[rule] = dict(판정=['', 'Good', 'Normal', 'Bad'][int(on.state.mode().iloc[0])] if len(on) else '-', Bad까지_s=tB,
                       Good비율=(on.state == 1).mean() * 100, 최대횡오차_m=d.y.abs().max(), 최대헤딩_deg=d.psi.abs().max(),
                       인계때_y=abs(ho.y.iloc[0]) if len(ho) else np.nan, 인계때_헤딩=abs(ho.psi.iloc[0]) if len(ho) else np.nan,
                       위험장=int(((d.req == 2) & (d.e5 > 0.3)).sum()), 이탈=bool((d.y.abs() + 0.275 > 1.95).any()),
                       끝=d.dest.iloc[-1] if rule == 'new' else '-', 이유=','.join(on.why.replace('', np.nan).dropna().value_counts().index[0].split(',')[:3]) if (rule == 'new' and (on.why != '').any()) else '')
    new = o['new']
    ok = (new['판정'] == cls) if cls != 'Bad' else (np.isfinite(new['Bad까지_s']) and new['Bad까지_s'] <= dl + 0.35 + 1e-6)
    if cls == 'Good': ok = new['Good비율'] >= 80
    return o, bool(ok)


if __name__ == '__main__':
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    from matplotlib import font_manager as fm
    FP = '/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc'; fm.fontManager.addfont(FP); plt.rcParams['font.family'] = fm.FontProperties(fname=FP).get_name(); plt.rcParams['axes.unicode_minus'] = False
    only = sys.argv[1].split(',') if len(sys.argv) > 1 else None
    rows = []; SCOL = {1: '#2e9e44', 2: '#f2a600', 3: '#e03b3b'}; LCOL = {0: '#e03b3b', 1: '#2e9e44', 2: '#f28c28', 3: '#9a9a9a', 4: '#6b6b6b'}
    for idx, case in enumerate(CASES):
        cid, cls, title, kind, fn, dur, dl, opt = case
        if only and cid not in only: continue
        w = opt.get('w', WIN[idx % len(WIN)])
        if w not in _ref:
            rr = run_chain((f'REF{w}', 'REF', '', 'ref', None, 40, None, {}), w); _ref[w] = {r['frame']: r for r in rr}
        recs = run_chain(case, w)
        R = {rule: closed_loop(case, recs, _ref[w], rule) for rule in ('old', 'new')}
        o, ok = summarize(case, R)
        rows.append(dict(ID=cid, 기대=cls, 상황=title, 구간=w, 길이_s=dur * 0.2, 통과=ok,
                         **{f'기존_{k}': v for k, v in o['old'].items() if k not in ('끝', '이유')}, **{f'새_{k}': v for k, v in o['new'].items()}))
        # ---- 카드
        fig = plt.figure(figsize=(11, 4.6)); gs = fig.add_gridspec(5, 3, height_ratios=[2.6, .35, .35, .35, 1.9], width_ratios=[1, 1, 1.25], hspace=.35, wspace=.12)
        before = next(r for r in recs if r['k'] == -3); during = next((r for r in recs if r['k'] == min(max(dur // 2, 0), dur - 1 if dur else 0)), recs[LEAD])
        for j, (r, lab) in enumerate(((before, '변형 전'), (during, '변형 중'))):
            ax = fig.add_subplot(gs[0, j]); ax.imshow(cv2.cvtColor(r['img_small'], cv2.COLOR_BGR2RGB)); ax.set_axis_off()
            ax.set_title(f'{lab} (frame {r["frame"]}) · {NM.get(int(r.get("status_l", 0) if r["valid"] else 0))}/{NM.get(int(r.get("status_r", 0) if r["valid"] else 0))}', fontsize=9)
        ax = fig.add_subplot(gs[0, 2]); ax.set_axis_off()
        od, nd = o['old'], o['new']
        fmt = lambda x, u='': '-' if not np.isfinite(x) else f'{x:.1f}{u}'
        txt = (f'{cid}  기대 {cls}   {"[통과]" if ok else "[불통과]"}\n{title}\n\n'
               f'기존: {od["판정"]} (Good {od["Good비율"]:.0f}%) · Bad까지 {fmt(od["Bad까지_s"], " s")}\n'
               f'      최대 횡오차 {od["최대횡오차_m"]:.2f} m · 위험 {od["위험장"]}장\n'
               f'새:   {nd["판정"]} (Good {nd["Good비율"]:.0f}%) · Bad까지 {fmt(nd["Bad까지_s"], " s")}\n'
               f'      최대 횡오차 {nd["최대횡오차_m"]:.2f} m · 위험 {nd["위험장"]}장\n'
               f'      인계 때 {fmt(nd["인계때_y"], " m")} · {fmt(nd["인계때_헤딩"], "°")} → {nd["끝"]}\n'
               f'      주된 이유: {nd["이유"] or "-"}')
        ax.text(0, 1, txt, va='top', fontsize=9.2, family=plt.rcParams['font.family'])
        ks = R['new'].k.values
        for j, (lab, arr, cmap) in enumerate((('L/R 차선', None, None), ('기존', R['old'].state.values, SCOL), ('새', R['new'].state.values, SCOL))):
            ax = fig.add_subplot(gs[1 + j, :]); ax.set_xlim(ks.min() - .5, ks.max() + .5); ax.set_ylim(0, 1); ax.set_yticks([]); ax.set_xticks([])
            if j == 0:
                for kk, a_, b_ in zip(ks, R['new'].sl, R['new'].sr):
                    ax.add_patch(plt.Rectangle((kk - .45, .52), .9, .45, color=LCOL[a_])); ax.add_patch(plt.Rectangle((kk - .45, .03), .9, .45, color=LCOL[b_]))
            else:
                for kk, s_ in zip(ks, arr): ax.add_patch(plt.Rectangle((kk - .5, 0), 1, 1, color=cmap[int(s_)]))
            ax.axvspan(-.5, max(dur, 1) - .5, color='k', alpha=.08); ax.set_ylabel(lab, rotation=0, ha='right', va='center', fontsize=8)
            for s_ in ax.spines.values(): s_.set_visible(False)
        ax = fig.add_subplot(gs[4, :])
        for rule, col in (('old', '#888'), ('new', '#257de0')):
            d = R[rule]; ax.plot(d.k.values, d.y.values, color=col, lw=2, label='기존' if rule == 'old' else '새 규칙')
            g = d[d.gps_on]
            if len(g): ax.plot(g.k.values, g.y.values, '.', color='#7b3fbf' if rule == 'new' else '#bbb', ms=4)
        ax.axvspan(-.5, max(dur, 1) - .5, color='k', alpha=.08); ax.axhline(0, color='#ccc', lw=.8)
        ax.set_xlim(ks.min() - .5, ks.max() + .5); ax.set_ylabel('차 횡위치 m', fontsize=8); ax.set_xlabel('프레임 (0 = 변형 시작, 회색 = 변형 구간, 보라 점 = GPS 주행)', fontsize=8)
        ax.legend(frameon=False, fontsize=8, loc='upper left'); ax.grid(color='#eee')
        for s_ in ('top', 'right'): ax.spines[s_].set_visible(False)
        fig.savefig(f'{O}/카드/{cid}.png', dpi=95, bbox_inches='tight'); plt.close(fig)
        print(cid, '통과' if ok else '불통과', f"기존 {o['old']['판정']} {fmt(o['old']['Bad까지_s'])}s / 새 {o['new']['판정']} {fmt(o['new']['Bad까지_s'])}s {o['new']['이유']}", flush=True)
    T = pd.DataFrame(rows).round(2)
    if only and os.path.exists(f'{O}/결과표.csv'):
        old = pd.read_csv(f'{O}/결과표.csv'); T = pd.concat([old[~old.ID.isin(T.ID)], T]); T = T.set_index('ID').loc[[c[0] for c in CASES if c[0] in set(T.ID)]].reset_index()
    T.to_csv(f'{O}/결과표.csv', index=False, encoding='utf-8-sig')
