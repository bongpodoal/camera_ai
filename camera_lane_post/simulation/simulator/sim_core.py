#!/usr/bin/env python3
"""차선 추종 시뮬레이터 계산부 (화면 없이도 돌아감).
세계 좌표: s = 기록 차량이 간 거리(앞, m), y = 기록 차량 경로에서 왼쪽(+) 거리. 프레임 k 의 L1·R1·경로(차 기준)는 s_k = (k-2502)·v_rec·0.2 에 놓는다(직선 근사).
시뮬레이터 차: 자전거 모델(축거 0.44 m). 속도 1.8~2.2 km/h·조향 오차 -1~+1° 를 1초마다 새 무작위 목표로 정하고 그 1초 동안 그쪽으로 옮겨 감.
조향 로직 = AURIX Can_AdasRx.c CanAdasRx_ComputeSteeringCurvatureFf (카메라 채널 파라미터 그대로):
  xp = clamp(v·0.6, 0.3, min(3.0, 유효길이 7 m)) · ey = y(xp) · ePsi = atan(y'(xp)) (차 헤딩 센서 없음 = 0)
  δraw = atan(L·κ(xp)) + 0.16·ey + 0.30·ePsi (ey 0.05 m·ePsi 1° 데드밴드) → 1차 필터 τ 0.12 s → 바깥쪽 10°/s·복귀 30°/s 제한 → ±15°
  프레임(0x320)을 받을 때마다 갱신(Ts = 받은 간격). Request 0(비활성) 이면 명령은 복귀 속도로 0° 로 감.
카메라 지연: 프레임 k 는 차가 s_k 를 지날 때 찍히고 latency 뒤 도착. 경로는 찍힐 때 차 자세 기준으로 바꿔 넣음(실차와 같이 도착 때 보정 없음)."""
import math, numpy as np

DEG = math.pi / 180
P = dict(L=0.44, preview_t=0.6, xp_min=0.3, xp_max=3.0, valid_len=7.0, ky=0.16, kpsi=0.30, tau=0.12, max_deg=15.0,
         rate_out=10.0, rate_back=30.0, ey_db=0.05, epsi_db=1.0 * DEG)
CAR_W, CAR_LEN = 0.55, 0.75


def ev(c, x): return c[0] + c[1] * x + c[2] * x * x + c[3] * x ** 3


def aurix_step(c, v, ts, prev):
    """AURIX 곡률 FF+FB 한 번. c = 차 기준 경로 [C0..C3] (왼쪽 +). 반환 (δcmd rad, 정보)"""
    xp = min(max(v * P['preview_t'], P['xp_min']), max(P['xp_min'], min(P['xp_max'], P['valid_len'])))
    ey = ev(c, xp); yp = c[1] + 2 * c[2] * xp + 3 * c[3] * xp * xp; ypp = 2 * c[2] + 6 * c[3] * xp
    kap = ypp / (1 + yp * yp) ** 1.5; epsi = math.atan(yp)
    eyf = 0.0 if abs(ey) < P['ey_db'] else ey; epf = 0.0 if abs(epsi) < P['epsi_db'] else epsi
    raw = math.atan(P['L'] * kap) + P['ky'] * eyf + P['kpsi'] * epf
    a = ts / (P['tau'] + ts) if ts > 0 else 1.0
    filt = prev + a * (raw - prev)
    away = (prev >= 0 and filt > prev) or (prev <= 0 and filt < prev)
    step = (P['rate_out'] if away else P['rate_back']) * DEG * ts
    cmd = min(max(filt, prev - step), prev + step)
    cmd = min(max(cmd, -P['max_deg'] * DEG), P['max_deg'] * DEG)
    return cmd, dict(xp=xp, ey=ey, epsi=epsi, kap=kap, raw=raw)


class World:
    def __init__(s, df, v_rec_kmh=2.0):
        s.df = df; s.fr = df.frame.values.astype(int); s.idx = {f: i for i, f in enumerate(s.fr)}
        s.tl = df[['tl0', 'tl1', 'tl2', 'tl3']].values; s.tr = df[['tr0', 'tr1', 'tr2', 'tr3']].values
        s.path = df[['path0', 'path1', 'path2', 'path3']].values; s.center = df[['center0', 'center1', 'center2', 'center3']].values
        s.set_vrec(v_rec_kmh)

    def set_vrec(s, v):
        s.v_rec = v / 3.6; s.ds = s.v_rec * 0.2
        s.sk = (s.fr - 2502) * s.ds
        s._build_ref()

    def s_of(s, f): return (f - 2502) * s.ds

    def f_at(s, sp): return 2502 + sp / s.ds

    def _build_ref(s):
        """참값 차로(타일에서): 좌우 모두 실측(src 1) 인 프레임의 L1·R1 을 x 3.5~6.5 m 에서 s 격자(0.05 m)에 평균."""
        df = s.df; g = 0.05; n = int((s.sk.max() + 8) / g) + 1
        sl = np.zeros(n); sr = np.zeros(n); cnt = np.zeros(n)
        ok = (df.srcL.values == 1) & (df.srcR.values == 1) & (df.valid.values == 1)
        for i in np.where(ok)[0]:
            for x in np.linspace(3.5, 6.5, 13):
                j = int((s.sk[i] + x) / g)
                if 0 <= j < n: sl[j] += ev(s.tl[i], x); sr[j] += ev(s.tr[i], x); cnt[j] += 1
        have = cnt > 0; idx = np.arange(n)
        s.ref_g = g; s.ref_have = have
        s.ref_l = np.interp(idx, idx[have], sl[have] / cnt[have]) if have.any() else np.full(n, 1.9)
        s.ref_r = np.interp(idx, idx[have], sr[have] / cnt[have]) if have.any() else np.full(n, -1.9)
        gap = np.ones(n) * 1e9; last = -1e9                       # 가장 가까운 실측까지 거리(m) — 참값 신뢰 표시용
        for j in range(n):
            if have[j]: last = j
            gap[j] = (j - last) * g
        last = 1e9
        for j in range(n - 1, -1, -1):
            if have[j]: last = j
            gap[j] = min(gap[j], (last - j) * g)
        s.ref_gap = gap

    def ref(s, sp):
        j = min(max(int(sp / s.ref_g), 0), len(s.ref_l) - 1)
        return s.ref_l[j], s.ref_r[j], s.ref_gap[j]


class Car:
    def __init__(s, world, seed=0, latency=0.35, rule='old', err_on=True):
        s.w = world; s.rng = np.random.default_rng(seed); s.latency = latency; s.rule = rule; s.err_on = err_on
        s.reset(2502)

    def reset(s, frame):
        s.s = s.w.s_of(frame); l, r, _ = s.w.ref(s.s); s.y = (l + r) / 2; s.psi = 0.0
        s.t = 0.0; s.delta_cmd = 0.0; s.delta = 0.0; s.queue = []; s.next_k = int(math.ceil(s.w.f_at(s.s) - 1e-9))
        s.v_kmh = 2.0; s.v_from = s.v_to = 2.0; s.e_deg = 0.0; s.e_from = s.e_to = 0.0; s.t_seg = 0.0
        s.last_rx_t = None; s.last = None; s.trail = []; s.req = 0; s.rx_frame = None; s.info = {}
        s._new_targets()

    def _new_targets(s):
        s.v_from, s.e_from = s.v_kmh, s.e_deg
        s.v_to = s.rng.uniform(1.8, 2.2); s.e_to = s.rng.uniform(-1.0, 1.0) if s.err_on else 0.0; s.t_seg = 0.0

    def car_path(s, i, pose):
        """프레임 i 의 후처리 경로(기록 차량 기준)를 찍힐 때 차 자세(pose) 기준 C0~C3 로."""
        w = s.w; c = w.path[i]
        if not np.all(np.isfinite(c)):
            c = w.center[i]
            if not np.all(np.isfinite(c)): return None
        sp, yp, pp = pose; xs = np.linspace(0, 7, 15)
        dx = w.sk[i] + xs - sp; dy = ev(c, xs) - yp
        xc = dx * math.cos(pp) + dy * math.sin(pp); yc = -dx * math.sin(pp) + dy * math.cos(pp)
        return np.polyfit(xc, yc, 3)[::-1]

    def step(s, dt=0.02):
        w = s.w
        # 1초마다 속도·조향 오차 새 목표 (그 1초 동안 선형으로 옮겨 감)
        s.t_seg += dt
        if s.t_seg >= 1.0: s._new_targets()
        a = min(s.t_seg, 1.0); s.v_kmh = s.v_from + (s.v_to - s.v_from) * a; s.e_deg = s.e_from + (s.e_to - s.e_from) * a
        v = s.v_kmh / 3.6
        # 카메라 촬영: 차가 s_k 를 지나면 프레임 k 촬영 → latency 뒤 도착
        while s.next_k <= w.fr[-1] and w.s_of(s.next_k) <= s.s:
            i = w.idx.get(s.next_k)
            if i is not None: s.queue.append((s.t + s.latency, i, (s.s, s.y, s.psi)))
            s.next_k += 1
        while s.queue and s.queue[0][0] <= s.t:
            _, i, pose = s.queue.pop(0)
            req = int(w.df.req_old.values[i] if s.rule == 'old' else w.df.req_new.values[i])
            ts = 0.2 if s.last_rx_t is None else min(max(s.t - s.last_rx_t, 0.0), 1.5); s.last_rx_t = s.t
            c = s.car_path(i, pose) if req else None
            if c is not None:
                s.delta_cmd, s.info = aurix_step(c, v, ts, s.delta_cmd); s.last = c
            else:
                step = P['rate_back'] * DEG * ts
                s.delta_cmd = min(max(0.0, s.delta_cmd - step), s.delta_cmd + step); s.last = None; s.info = {}
            s.req = req if c is not None else 0; s.rx_frame = int(w.fr[i])
        s.delta = s.delta_cmd + s.e_deg * DEG
        s.s += v * math.cos(s.psi) * dt; s.y += v * math.sin(s.psi) * dt; s.psi += v * math.tan(s.delta) / P['L'] * dt; s.t += dt
        if not s.trail or s.s - s.trail[-1][0] > 0.05: s.trail.append((s.s, s.y)); s.trail = s.trail[-400:]

    def frame_now(s): return int(math.floor(s.w.f_at(s.s)))

    def lane_state(s):
        """참값 차로 기준 차 중심 오프셋·이탈 여부"""
        l, r, gap = s.w.ref(s.s); c = (l + r) / 2; half = (l - r) / 2
        off = s.y - c; margin = half - CAR_W / 2 - abs(off)
        return dict(off=off, margin=margin, out=margin < 0, ref_gap=gap, ref_l=l, ref_r=r)
