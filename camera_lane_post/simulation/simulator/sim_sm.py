#!/usr/bin/env python3
"""후처리 + 상태기(state_machine/lane_state_machine.py) 적용 폐루프 시뮬레이션 (화면 없음, 칩 안 씀 — 저장된 기록만).
무대: RGB 시나리오 162개 (각 70프레임). 카메라 입력 = 시나리오 영상으로 돌린 후처리 경로(scen/confidence*.pkl),
      참값 차로 = 원본 PC 기준 기록에서 좌우 모두 실측(H/H)인 프레임으로 만든 차로 (sim_core.World 와 같음).
차: sim_core 그대로 (자전거 모델 · AURIX 곡률 조향 · 카메라 지연 0.35 s · 속도 1.8~2.2 km/h · 조향 오차 ±1°, seed 마다 다름).
Request 기준 4가지:
  camera  = 판정 없이 경로만 있으면 카메라 (상태기가 없을 때)
  old     = 기존 status (Good·Normal 이고 center_score > 0) — 실차 lane_can_tx_node 규칙
  sm_v1   = 상태기 (T1 60점 미만 2프레임 · T2 85 · T3 80×5 · T4 95×3 · T5 95×5) + v1 점수
  sm_v2   = 같은 상태기 + v2 점수
Request 0 (Bad) 이면 GPS 가 항상 준비된 것으로 가정 → GPS 경로(참값 차로 중앙, 오차 0) 를 같은 조향 로직으로 따라감.
결과: 결과/20261203_2008_상태기적용_주행시뮬/"""
import os, sys, math, argparse, time, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, 'state_machine'))
import sim_data, sim_core as SC, lane_state_machine as SM
OUT = os.path.join(ROOT, '결과/20261203_2008_상태기적용_주행시뮬'); os.makedirs(OUT, exist_ok=True)
RULES = ['camera', 'old', 'sm_v1', 'sm_v2']
RULE_NAME = {'camera': '카메라만 (판정 없음)', 'old': '기존 status', 'sm_v1': '상태기 + v1 점수', 'sm_v2': '상태기 + v2 점수'}


def sm_requests(scores, valid):
    m = SM.LaneStateMachine(); out = []; st = []
    for sc, v in zip(scores, valid):
        o = m.step(float(sc), bool(v), True); out.append(o['request'] == 2); st.append(o['state'])
    return np.array(out, bool), np.array(st)


class SimCar(SC.Car):
    """Request 를 프레임별 배열로 받고, Request 0 이면 GPS(참값 차로 중앙)를 따라감."""

    def __init__(s, w, req, seed):
        s.reqarr = req; super().__init__(w, seed=seed, latency=0.35, rule='old', err_on=True); s.mode = 'camera'

    def gps_path(s):
        xs = np.linspace(0, 7, 15); sp, yp, pp = s.s, s.y, s.psi
        ys = np.array([sum(s.w.ref(sp + x * math.cos(pp))[:2]) / 2 for x in xs])        # 차 앞쪽 참값 중앙
        dx = xs * math.cos(pp); dy = ys - yp
        xc = dx * math.cos(pp) + dy * math.sin(pp); yc = -dx * math.sin(pp) + dy * math.cos(pp)
        return np.polyfit(xc, yc, 3)[::-1]

    def step(s, dt=0.02):
        w = s.w
        s.t_seg += dt
        if s.t_seg >= 1.0: s._new_targets()
        a = min(s.t_seg, 1.0); s.v_kmh = s.v_from + (s.v_to - s.v_from) * a; s.e_deg = s.e_from + (s.e_to - s.e_from) * a
        v = s.v_kmh / 3.6
        while s.next_k <= w.fr[-1] and w.s_of(s.next_k) <= s.s:
            i = w.idx.get(s.next_k)
            if i is not None: s.queue.append((s.t + s.latency, i, (s.s, s.y, s.psi)))
            s.next_k += 1
        while s.queue and s.queue[0][0] <= s.t:
            _, i, pose = s.queue.pop(0)
            ts = 0.2 if s.last_rx_t is None else min(max(s.t - s.last_rx_t, 0.0), 1.5); s.last_rx_t = s.t
            req = bool(s.reqarr[i]); c = s.car_path(i, pose) if req else None
            if c is None:                                   # Bad (또는 경로 없음) → GPS
                c = s.gps_path(); s.mode = 'gps'
            else:
                s.mode = 'camera'
            s.delta_cmd, s.info = SC.aurix_step(c, v, ts, s.delta_cmd); s.last = c
            s.req = 2 if s.mode == 'camera' else 0; s.rx_frame = int(w.fr[i])
        s.delta = s.delta_cmd + s.e_deg * SC.DEG
        s.s += v * math.cos(s.psi) * dt; s.y += v * math.sin(s.psi) * dt; s.psi += v * math.tan(s.delta) / SC.P['L'] * dt; s.t += dt


def run_one(w, req, f0, f1, seed):
    car = SimCar(w, req, seed); car.reset(f0); car.mode = 'gps' if not req[w.idx[f0]] else 'camera'
    rows = []; dt = 0.02; n = 0
    while car.frame_now() < f1:
        car.step(dt); n += 1
        if n % 10 == 0:
            ls = car.lane_state(); rows.append((car.frame_now(), car.mode, ls['off'], ls['margin'], ls['ref_gap']))
    return pd.DataFrame(rows, columns=['frame', 'mode', 'off', 'margin', 'ref_gap'])


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--seeds', type=int, default=3); ap.add_argument('--only', default=''); a = ap.parse_args()
    t0 = time.time()
    base, label = sim_data.load('pc'); W0 = SC.World(base, 2.0)
    d1 = pd.read_pickle(os.path.join(ROOT, 'scen/confidence.pkl')); d2 = pd.read_pickle(os.path.join(ROOT, 'scen/confidence_v2.pkl'))
    meta = pd.read_csv(os.path.join(ROOT, 'scen/meta.csv')).set_index('sid')
    sids = list(dict.fromkeys(d1.sid)) if not a.only else a.only.split(',')
    print(f'기준 데이터: {label} · 시나리오 {len(sids)}개 · seed {a.seeds}개', flush=True)
    rows = []; fr_rows = []
    for n_s, sid in enumerate(sids):
        g1 = d1[d1.sid == sid].sort_values('frame'); g2 = d2[d2.sid == sid].sort_values('frame')
        w = SC.World.__new__(SC.World); w.__dict__.update(W0.__dict__)              # 참값 차로는 원본 그대로
        w.path = W0.path.copy(); w.center = W0.center.copy()
        ix = np.array([W0.idx[f] for f in g1.frame])
        w.path[ix] = g1[['path0', 'path1', 'path2', 'path3']].values; w.center[ix] = g1[['center0', 'center1', 'center2', 'center3']].values
        valid = g1.valid.values == 1
        okpath = valid & np.isfinite(g1[['path0', 'path1', 'path2', 'path3']].values).all(1)
        R = {'camera': okpath,
             'old': valid & g1.status.isin([1, 2]).values & (g1.center_score.values > 0),
             'sm_v1': sm_requests(g1.신뢰도.values, valid)[0],
             'sm_v2': sm_requests(g2.신뢰도.values, valid)[0]}
        f0, f1 = int(g1.frame.min()), int(g1.frame.max())
        for rule in RULES:
            req = np.zeros(len(W0.fr), bool); req[ix] = R[rule]
            for seed in range(1, a.seeds + 1):
                r = run_one(w, req, f0, f1, seed); ok = r.ref_gap < 1.0; cam = (r['mode'] == 'camera') & ok
                hand = int((r['mode'].values[1:] != r['mode'].values[:-1]).sum())
                rows.append(dict(sid=sid, cls=meta.loc[sid, 'cls'], name=meta.loc[sid, 'name'], rule=rule, seed=seed,
                                 카메라비율=cam.sum() / max(ok.sum(), 1) * 100, 인계횟수=hand,
                                 카메라중_최대벗어남=r.off[cam].abs().max() if cam.any() else 0.0,
                                 카메라중_평균벗어남=r.off[cam].abs().mean() if cam.any() else 0.0,
                                 벗어남04_프레임=int((cam & (r.off.abs() > 0.4)).sum()), 벗어남06_프레임=int((cam & (r.off.abs() > 0.6)).sum()),
                                 차로이탈_프레임=int((ok & (r.margin < 0)).sum()), 전체_최대벗어남=r.off[ok].abs().max()))
                if seed == 1: fr_rows.append(r.assign(sid=sid, rule=rule))
        if n_s % 20 == 0: print(f'  {n_s + 1}/{len(sids)} {sid}  {time.time() - t0:.0f} s', flush=True)
    E = pd.DataFrame(rows); E.to_csv(os.path.join(OUT, '시나리오별_결과.csv'), index=False, encoding='utf-8-sig')
    pd.concat(fr_rows).to_pickle(os.path.join(OUT, '_시간기록_seed1.pkl'))
    print(f'끝 {time.time() - t0:.0f} s', flush=True)
