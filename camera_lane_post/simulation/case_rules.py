#!/usr/bin/env python3
"""케이스설계_150 을 지금 시스템 신호로 판정하는 규칙 엔진 (프레임마다 step).
입력 feat (프레임 하나): 후처리(status_l/r·score·path_state·path_age·left/right/center/path C0~C3)·T7(srcL/srcR·W)·후보(n_cand·계수)
  · 영상 통계(mean·std·green·shape·pmax) · 시간(t·frame·latency) · GPS(ready·diff·dist) · AURIX(owner_cam·steer_deg)
출력: state 1 Good · 2 Normal · 3 Bad, req(0/2), vmax(km/h×100), dest('camera'·'gps'·'stop'), 걸린 규칙 ID 목록.
문턱은 TH 에 모음 (모두 제안값)."""
import math, numpy as np
from collections import deque

TH = dict(
    up_N2G=3, up_B=5, start_frames=5,                              # 올릴 때 연속 장수 · 시작 첫 장수
    img_dark=15, img_bright=240, img_flat=5, img_green=0.30, pmax=0.30,
    dt_warn=0.30, dt_bad=0.60, lat_warn=0.50, lat_bad=0.80,
    vh_hi=7, vh_mid=4, lim_vh_hi=2.0, lim_vh_mid=1.0, lim_vh_lo=0.6, lim_vl=0.4, lim_hl=1.0, lim_hconf=1.0,
    kappa_curve=0.02, lim_hold_straight=1.0, lim_hold_curve=0.4, nocand_frames=5,
    W_min=2.5, W_max=5.5, dW_warn=0.3, dW_bad=0.6, dW_jump=0.8, cross=1.5,
    jump_warn=0.10, jump_bad=0.30, c0_warn=0.8, c0_bad=1.2, c1_warn=0.3, c1_bad=0.5, k_warn=0.2, k_bad=0.5,
    pose_warn=0.35, pose_bad=0.6, cand_warn=3, cand_bad=4, lim_cand3=2.0, lim_cand4=1.0,
    gdiff_warn=0.3, gdiff_bad=0.6, gdist_warn=1.0, gdist_bad=3.0, lim_geo=1.0, lim_c0=2.0, lim_k=0.6,
    sat_deg=15.0, lim_sat_N=0.5, lim_sat_B=1.0, lim_owner=1.0,
    ncum_win=10.0, ncum_bad=5.0, flap_win=10.0, flap_n=3, flap_quiet=5.0,
    vmax=200, vmax_slow=100, car_half=0.275,
)
X_, H_, L_, VH_, VL_ = 0, 1, 2, 3, 4


def ev(c, x): return c[0] + c[1] * x + c[2] * x * x + c[3] * x ** 3


class Engine:
    def __init__(s, th=None): s.th = dict(TH, **(th or {})); s.reset()

    def reset(s):
        s.n = 0; s.state = 2; s.up = 0; s.prev = None; s.dur = {}; s.cnt = {}; s.Wh = deque(maxlen=20)
        s.ema = None; s.ema_n = 0; s.hist = deque(); s.chg = deque(); s.quiet_until = -1; s.stopped = False; s.t = 0.0
        s.bad_hold_until = -1

    def _run(s, key, on, dt):           # 조건이 연속으로 이어진 시간(s)
        s.dur[key] = s.dur.get(key, 0.0) + dt if on else 0.0
        return s.dur[key]

    def _cnt(s, key, on):               # 연속 장수
        s.cnt[key] = s.cnt.get(key, 0) + 1 if on else 0
        return s.cnt[key]

    def step(s, f):
        th = s.th; dt = 0.2 if s.prev is None else max(1e-3, min(f['t'] - s.prev['t'], 2.0)); s.t = f['t']; s.n += 1
        B = []; N = []; info = {}
        # ---------- 영상·시스템 (바로 Bad)
        if f.get('shape', (384, 672)) != (384, 672): B.append('B18')
        if f.get('mean', 128) < th['img_dark']: B.append('B11')
        if f.get('mean', 128) > th['img_bright']: B.append('B12')
        if f.get('std', 50) < th['img_flat']: B.append('B13')
        if f.get('green', 0) > th['img_green']: B.append('B17')
        if s._cnt('pmax', f.get('pmax', 1) < th['pmax']) >= 2: B.append('B20')
        if s.prev is not None and f['frame'] <= s.prev['frame']: B.append('B16')
        if s.prev is not None:
            if dt > th['dt_bad']: B.append('B42')
            elif s._run('dt', dt > th['dt_warn'], dt) > 0:
                (B if s.dur['dt'] > 2.0 else N).append('B42' if s.dur['dt'] > 2.0 else ('N34' if s.dur['dt'] <= dt + 1e-6 else 'N35'))
        lat = f.get('latency', 0.35)
        if lat > th['lat_bad']: B.append('B15')
        elif s._run('lat', lat > th['lat_warn'], dt) > 0: (B if s.dur['lat'] > 1.0 else N).append('B43' if s.dur['lat'] > 1.0 else 'N36')
        if s._cnt('inv', not f['valid']) >= 2: B.append('B46')
        stale = (s.prev is not None and f['n_cand'] > 0 and f.get('cand_sig') is not None and f.get('cand_sig') == s.prev.get('cand_sig'))
        if s._cnt('stale', stale) >= 2: B.append('B14')
        if f['valid']:
            sl, sr = int(f['status_l']), int(f['status_r']); sc = min(f['score_l'], f['score_r']); ps = int(f['path_state'])
            c = f['c']; hasc = c is not None and np.all(np.isfinite(c))
            kap = abs(2 * c[2]) if hasc else 0.0
            # ---------- 차선 상태
            if s._cnt('XX', sl == X_ and sr == X_) >= 2: B.append('B01')
            ll = s._cnt('LL', sl == L_ and sr == L_)
            if ll >= 2: B.append('B02')
            elif ll == 1: N.append('N07')
            one_x = (sl == X_) != (sr == X_)
            nx = s._cnt('HX', one_x)
            if one_x and (sl == L_ or sr == L_): B.append('B10')
            elif nx >= 3: B.append('B10')
            elif nx > 0: N.append('N05')
            hl = ((sl == H_) and (sr == L_)) or ((sl == L_) and (sr == H_))
            nhl = s._cnt('HL', hl)
            if nhl >= 3:
                (B if s._run('HLt', True, dt) > th['lim_hl'] else N).append('B10' if s.dur['HLt'] > th['lim_hl'] else 'N06')
            else: s._run('HLt', False, dt)
            vh = (sl == VH_) or (sr == VH_); vl = (sl == VL_) or (sr == VL_); hcount = (sl == H_) + (sr == H_)
            if vh and hcount == 1:
                lim, nid = (th['lim_vh_hi'], 'N01') if sc >= th['vh_hi'] else ((th['lim_vh_mid'], 'N02') if sc >= th['vh_mid'] else (th['lim_vh_lo'], 'N03'))
                d = s._run('VH', True, dt)
                if d > lim: B.append('B07')
                elif not (d <= dt + 1e-6 and sc >= 9): N.append(nid)              # G13: 1장·점수 9 이상은 Good 유지
            else: s._run('VH', False, dt)
            if vl or (hcount == 0 and (vh or vl)):
                (B if s._run('VL', True, dt) > th['lim_vl'] else N).append('B06' if s.dur['VL'] > th['lim_vl'] else 'N04')
            else: s._run('VL', False, dt)
            if ps == 2:
                curve = kap >= th['kappa_curve']; lim = th['lim_hold_curve'] if curve else th['lim_hold_straight']
                if f['path_age'] > lim + 1e-6: B.append('B04' if curve else 'B03')
                else: N.append('N10' if curve else ('N08' if f['path_age'] <= 0.4 + 1e-6 else 'N09'))
            if ps == 4: (B if s._run('HC', True, dt) > th['lim_hconf'] else N).append('B33' if s.dur['HC'] > th['lim_hconf'] else 'N11')
            else: s._run('HC', False, dt)
            if ps == 3: B.append('B09')
            if ps == 0: B.append('B05')
            if s._cnt('nocand', f['n_cand'] == 0) >= th['nocand_frames']: B.append('B08')
            # ---------- 기하
            W = f['W']
            if np.isfinite(W) and (W < th['W_min'] or W > th['W_max']):
                if s._cnt('Wbad', True) >= 2: B.append('B26')
            else: s._cnt('Wbad', False)
            if np.isfinite(W) and sl == H_ and sr == H_:
                if len(s.Wh) >= 5:
                    dW = abs(W - np.median(s.Wh)); info['dW'] = dW
                    if dW > th['dW_jump']: B.append('B22')
                    elif dW > th['dW_warn']: (B if s._run('dW', True, dt) > th['lim_geo'] else N).append('B26' if s.dur['dW'] > th['lim_geo'] else 'N21')
                    else: s._run('dW', False, dt)
                s.Wh.append(W)
            lf, rt = f.get('left'), f.get('right')
            if lf is not None and rt is not None and np.all(np.isfinite(lf)) and np.all(np.isfinite(rt)):
                xs = np.linspace(0, 7, 8)
                if np.min(ev(lf, xs) - ev(rt, xs)) < th['cross']: B.append('B27')
            if hasc:
                p5 = ev(c, 5.0)
                if s.prev is not None and s.prev.get('p5') is not None:
                    jp = abs(p5 - s.prev['p5']); info['jump'] = jp
                    if s._cnt('jumpB', jp > th['jump_bad']) >= 2: B.append('B28')
                    elif jp > th['jump_warn']: (B if s._run('jump', True, dt) > th['lim_geo'] else N).append('B28' if s.dur['jump'] > th['lim_geo'] else 'N22')
                    else: s._run('jump', False, dt)
                f['p5'] = p5
                a0, a1 = abs(c[0]), abs(c[1])
                if a0 > th['c0_bad']:
                    if s._cnt('c0B', True) >= 2: B.append('B29')
                else: s._cnt('c0B', False)
                if th['c0_warn'] < a0 <= th['c0_bad']: (B if s._run('c0', True, dt) > th['lim_c0'] else N).append('B37' if s.dur['c0'] > th['lim_c0'] else 'N23')
                else: s._run('c0', False, dt)
                if a1 > th['c1_bad']:
                    if s._cnt('c1B', True) >= 2: B.append('B36')
                else: s._cnt('c1B', False)
                if th['c1_warn'] < a1 <= th['c1_bad']: (B if s._run('c1', True, dt) > th['lim_geo'] else N).append('B36' if s.dur['c1'] > th['lim_geo'] else 'N24')
                else: s._run('c1', False, dt)
                if kap > th['k_bad']: B.append('B30')
                elif kap > th['k_warn']: (B if s._run('k', True, dt) > th['lim_k'] else N).append('B30' if s.dur['k'] > th['lim_k'] else 'N25')
                else: s._run('k', False, dt)
                if abs(c[0]) > 3 or abs(c[1]) > 2 or abs(c[2]) > 5 or abs(c[3]) > 5: B.append('B32')
                if np.isfinite(W) and abs(c[0]) + th['car_half'] > W / 2 - 0.3: B.append('B37')
            # 카메라 자세: 실측 차선 중앙(5 m)의 20 s 평균에서 벗어남
            cen = f.get('cen5')
            if cen is not None and np.isfinite(cen):
                if s.ema_n >= 25:
                    pd_ = abs(cen - s.ema); info['pose'] = pd_
                    if pd_ > th['pose_bad']: (B if s._run('poseB', True, dt) >= th['lim_geo'] - 1e-6 else N).append('B23' if s.dur['poseB'] >= th['lim_geo'] - 1e-6 else 'N32')
                    else:
                        s._run('poseB', False, dt)
                        if pd_ > th['pose_warn']: (B if s._run('pose', True, dt) > th['lim_geo'] else N).append('B23' if s.dur['pose'] > th['lim_geo'] else 'N32')
                        else: s._run('pose', False, dt)
                s.ema = cen if s.ema is None else (s.ema + (cen - s.ema) / (s.ema_n + 1) if s.ema_n < 25 else s.ema + 0.01 * (cen - s.ema)); s.ema_n += 1
            nc = f['n_cand']
            if nc >= th['cand_bad']: (B if s._run('c4', True, dt) > th['lim_cand4'] else N).append('B33' if s.dur['c4'] > th['lim_cand4'] else 'N18')
            else: s._run('c4', False, dt)
            if nc == th['cand_warn']: (B if s._run('c3', True, dt) > th['lim_cand3'] else N).append('B33' if s.dur['c3'] > th['lim_cand3'] else 'N17')
            else: s._run('c3', False, dt)
        # ---------- GPS 교차 확인
        g = f.get('gps') or {}
        if g.get('ready'):
            gd = g.get('diff', 0.0)
            if gd > th['gdiff_bad']: (B if s._run('gdB', True, dt) >= th['lim_geo'] - 1e-6 else N).append('B31' if s.dur['gdB'] >= th['lim_geo'] - 1e-6 else 'N46')
            else:
                s._run('gdB', False, dt)
                if gd > th['gdiff_warn']: N.append('N46')
            if g.get('dist', 0) > th['gdist_bad']: B.append('B49')
            elif g.get('dist', 0) > th['gdist_warn']: N.append('N47')
        if g.get('lost'): B.append('B50')
        if g.get('unmarked_ahead'): N.append('N48')
        # ---------- AURIX 되먹임
        a = f.get('aurix') or {}
        if s.state <= 2 and a.get('owner_cam') is False:
            (B if s._run('own', True, dt) > th['lim_owner'] else N).append('B38' if s.dur['own'] > th['lim_owner'] else 'N49')
        else: s._run('own', False, dt)
        sat = abs(a.get('steer_deg', 0.0)) >= th['sat_deg'] - 1e-6
        d = s._run('sat', sat, dt)
        if d > th['lim_sat_B']: B.append('B35')
        elif d > th['lim_sat_N']: N.append('N50')
        if f.get('can_err'): B.append('B45')
        if f.get('restart'): B.append('B44')
        # ---------- 시간 누적·깜빡임
        if s.n <= th['start_frames']: N.append('N37')
        s.hist.append((s.t, s.state));
        while s.hist and s.t - s.hist[0][0] > th['ncum_win']: s.hist.popleft()
        if sum(1 for _, st in s.hist if st == 2) * 0.2 >= th['ncum_bad']: B.append('B34')
        want = 3 if B else (2 if N else 1)
        if want == 1 and s.t < s.quiet_until: want = 2; N.append('N41')
        if s.t < s.bad_hold_until: want = 3; B.append('B40')
        # ---------- 상태 바꾸기 (내려갈 땐 바로, 올라갈 땐 연속)
        old = s.state
        if want >= s.state: s.state = want; s.up = 0
        else:
            s.up += 1
            need = th['up_B'] if s.state == 3 else th['up_N2G']
            if s.state == 3 and g.get('ready') and want == 1 and g.get('diff', 0) > th['gdiff_warn']: s.up = 0     # G33: GPS 와 맞아야 카메라로
            if s.state == 3 and s.stopped and not f.get('user_start'): s.up = 0                                   # G34: 정지 뒤엔 사용자 start
            if s.up >= need: s.state = want if s.state != 3 else min(2, want) if want == 2 else want; s.up = 0
        if s.state != old:
            s.chg.append((s.t, old, s.state))
            while s.chg and s.t - s.chg[0][0] > th['flap_win']: s.chg.popleft()
            if sum(1 for _, a_, b_ in s.chg if {a_, b_} == {1, 2}) > th['flap_n']: s.quiet_until = s.t + th['flap_quiet']
            if sum(1 for t_, a_, b_ in s.chg if 3 in (a_, b_) and s.t - t_ <= 1.0) >= 3: s.bad_hold_until = s.t + 3.0
        if s.state == 3 and f.get('user_start'): s.stopped = False
        # ---------- 동작
        ready = bool(g.get('ready')) and g.get('dist', 0) <= th['gdist_bad'] and not g.get('lost')
        if s.state <= 2:
            req = 2; vmax = th['vmax'] if (s.state == 1 or ready) else th['vmax_slow']
            if s.state == 2 and not ready: N.append('N44')
            dest = 'camera'
        else:
            req = 0; vmax = 0; dest = 'gps' if ready and not s.stopped else 'stop'
            if dest == 'stop': s.stopped = True
        s.prev = f
        return dict(state=s.state, want=want, req=req, vmax=vmax, dest=dest, B=sorted(set(B)), N=sorted(set(N)), **info)


def old_status(sl, sr, xx_run):
    """지금 후처리 status (헤더 설명 그대로): 둘 다 H·L → Good · X/X 3장 이상 → Bad · 그 밖 Normal"""
    if sl in (H_, L_) and sr in (H_, L_): return 1
    if sl == X_ and sr == X_ and xx_run >= 3: return 3
    return 2
