#!/usr/bin/env python3
"""RGB 시나리오 162개 + 원본 기준(REF) 5개를 실차 설정으로 다시 돌림 (ver02, 2026-12-03). ver01 파일(scen/ 등)은 읽기만 함.
실차 설정 = 표준데이터 ver02 입력(base_ver01/recs_C0튐거절_N3.pkl)과 같은 순서:
  PC 추론(OpenVINO) → 후보 → T7 (카메라 1.1 m · 피치 2.4°) → 후보정(직선/곡선 판정만 씀) → C0 튐 거절 3프레임 → 후처리
  (run_baseline_ver01.py + run_c0reject_ver01.py 와 같은 계산을 시나리오마다 처음부터)
그 뒤 ver01 분석 순서(analyze_scen → eval_extra → signals)와 같게 참값 비교 열을 만듦: e5 = |경로(5 m) − 같은 구간 원본 REF 경로(5 m)|.
결과: scen_ver02/ (recs_후보정전.pkl · recs.pkl · meta.csv · signals.pkl)
실행: ~/Desktop/차선신뢰도_시뮬레이션_20261202 에서  PYTHONHASHSEED=0 <.venv python> state_machine_ver02/run_scenarios_ver02.py
      --check 만 주면 표준데이터로 C0 튐 거절 계산이 base_ver01/recs_C0튐거절_N3.pkl 과 같은지 확인하고 끝냄"""
import os, sys, json, time, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); os.chdir(ROOT)
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'simulator'))
import pipeline as PL, sim_data as SD
CAM_H, CAM_P, N_REJ = 1.1, 2.4, 3
TH, BIG, SAME = 0.3, 1.0, 0.2
OUT = 'scen_ver02'
PL.set_camera(CAM_H, CAM_P)


def c0reject(raw, N=N_REJ):
    """한 연속 구간(raw 레코드 표) → 후보정 직선/곡선 판정 + C0 튐 거절 + 후처리 (run_c0reject_ver01.py 와 같은 계산)"""
    c, s, p = PL.to_tables(raw.to_dict('records'))
    s2, _ = SD.apply_postcorr(s, p); mode = pd.Series(s2.road_mode.values, index=s2.frame.values)
    s = s.sort_values('frame').reset_index(drop=True)
    TL, TR = ['tl0', 'tl1', 'tl2', 'tl3'], ['tr0', 'tr1', 'tr2', 'tr3']
    ref = [np.nan, np.nan]; cand = [np.nan, np.nan]; cnt = [0, 0]
    PL._post.c_post_reset(); q = np.zeros(31); rows = []; flags = []
    for _, r in s.iterrows():
        if r.valid != 1:
            rows.append(dict(frame=r.frame, valid=0, **{k: np.nan for k in PL.POST_COLS})); flags.append((0, 0)); continue
        src = [float(r.srcL), float(r.srcR)]; c0 = [r.tl0, r.tr0]; fl = [0, 0]
        straight = mode.get(r.frame, 0) == 0
        d = [c0[k] - ref[k] if src[k] == 1 and np.isfinite(ref[k]) else np.nan for k in (0, 1)]
        both = all(np.isfinite(d)) and np.sign(d[0]) == np.sign(d[1]) and abs(d[0] - d[1]) < SAME
        for k in (0, 1):
            if src[k] != 1: cnt[k] = 0; continue
            if not straight or not np.isfinite(d[k]) or abs(d[k]) < TH or both or abs(d[k]) >= BIG:
                ref[k] = c0[k]; cnt[k] = 0; continue
            if cnt[k] > 0 and abs(c0[k] - cand[k]) < TH: cnt[k] += 1
            else: cnt[k] = 1
            cand[k] = c0[k]
            if cnt[k] >= N: ref[k] = c0[k]; cnt[k] = 0; fl[k] = 2
            else: src[k] = 0; fl[k] = 1
        a = np.ascontiguousarray(r[TL].values, float); b = np.ascontiguousarray(r[TR].values, float)
        PL._post.c_post(float(r.frame), src[0], src[1], PL.ptr(a), PL.ptr(b), float(r.W), PL.ptr(q))
        rows.append(dict(frame=r.frame, valid=1, **dict(zip(PL.POST_COLS, q)))); flags.append(tuple(fl))
    p2 = pd.DataFrame(rows)
    rec = s.merge(p2.drop(columns=['valid']), on='frame').merge(c, on='frame', how='left')
    rec['road_mode'] = rec.frame.map(mode).values
    rec['rej_l'] = [f[0] for f in flags]; rec['rej_r'] = [f[1] for f in flags]
    return rec


if '--check' in sys.argv:
    raw = pd.read_pickle('base_ver01/recs_후보정전.pkl'); a = c0reject(raw); b = pd.read_pickle('base_ver01/recs_C0튐거절_N3.pkl')
    cols = ['path0', 'path1', 'path2', 'path3', 'path_state', 'status_l', 'status_r', 'left0', 'right0', 'rej_l', 'rej_r']
    diff = np.nanmax(np.abs(a[cols].values.astype(float) - b[cols].values.astype(float)))
    print('표준데이터 C0 튐 거절 재현: 최대 차이', diff, '· NaN 위치 같음', bool((a[cols].isna().values == b[cols].isna().values).all())); raise SystemExit

import scenarios as SC
os.makedirs(OUT, exist_ok=True)
WIN = [3357, 3897, 4287, 4767, 6777]
S = SC.build(); inf = PL.Infer(); ch = PL.Chain(); out = []; meta = []; t0 = time.time()


def run(sid, w, sc):
    ch.reset(); rng = np.random.default_rng(abs(hash(sid)) % 2**32)
    for f in range(w - SC.LEAD, w + SC.PERT + SC.TAIL):
        k = f - w; on = sc is not None and 0 <= k < sc['dur']
        src = f + (int(sc['seq'](k)) if on and sc['seq'] else 0)
        src = min(max(src, 2502), 7007); img = PL.rgb(src)
        if on and sc['fn']:
            pc = inf(PL.rgb(f)) if sc['need_prob'] else None
            img = sc['fn'](img, rng, pc)
        r = ch.step(inf(img), f); r.update(sid=sid, k=k, on=int(on), src=src); out.append(r)


for w in WIN: run(f'REF_{w}', w, None); meta.append(dict(sid=f'REF_{w}', cls='REF', name='원본 기준', kind='기준', w=w, dur=0, unexpected=False))
for i, sc in enumerate(S):
    w = WIN[i % len(WIN)]; run(sc['id'], w, sc)
    meta.append(dict(sid=sc['id'], cls=sc['cls'], name=sc['name'], kind=sc['kind'], w=w, dur=sc['dur'], unexpected=sc['unexpected']))
    if i % 20 == 0: print(i, sc['id'], '%.0f s' % (time.time() - t0), flush=True)
RAW = pd.DataFrame(out); meta = pd.DataFrame(meta)
RAW.to_pickle(f'{OUT}/recs_후보정전.pkl'); meta.to_csv(f'{OUT}/meta.csv', index=False, encoding='utf-8-sig')

# ---- 시나리오마다 후보정 판정 + C0 튐 거절 + 후처리
parts = []
for sid, g in RAW.groupby('sid', sort=False):
    rec = c0reject(g.sort_values('frame')); ex = g.set_index('frame')[['k', 'on', 'src']]
    rec = rec.join(ex, on='frame'); rec['sid'] = sid; parts.append(rec)
R = pd.concat(parts, ignore_index=True); R.to_pickle(f'{OUT}/recs.pkl')
print('체인 끝 %.0f s' % (time.time() - t0), flush=True)

# ---- 분석 열 (analyze_scen.py · eval_extra.py · signals.py 와 같은 계산, 파일은 scen_ver02 에만 씀)
import conf_model as M, extra_checks as X, signals as SG
from features import build
T = json.load(open('tables.json'))['TABLES']; parts = []
for sid, g in R.groupby('sid', sort=False):
    g = g.sort_values('frame'); c, s, p = PL.to_tables(g.to_dict('records')); v = p.valid == 1
    f = build(c[c.frame.isin(p.frame[v])], s, p[v]); Cm = pd.Series(M.apply(f, T), index=f.frame.values)
    g = g.copy(); g['C'] = g.frame.map(Cm).fillna(0.0)
    for col in ('confL', 'confR', 'dW', 'n_extra', 'jump', 'tHH'): g[col] = g.frame.map(pd.Series(f[col].values, index=f.frame.values))
    parts.append(g)
R = pd.concat(parts)
NM = {0: 'X', 1: 'H', 2: 'L', 3: 'V_H', 4: 'V_L'}
R['path5'] = R.path0 + R.path1 * 5 + R.path2 * 25 + R.path3 * 125
R['status'] = R.status.fillna(3).astype(int)
R['pair'] = [NM.get(int(a), '?') + '/' + NM.get(int(b), '?') if np.isfinite(a) and np.isfinite(b) else '-' for a, b in zip(R.status_l, R.status_r)]
ref = R[R.sid.str.startswith('REF_')].copy(); ref['w'] = ref.sid.str[4:].astype(int)
R = R.merge(meta[['sid', 'cls', 'name', 'kind', 'w', 'dur', 'unexpected']], on='sid')
R = R.merge(ref[['w', 'frame', 'path5', 'status_l', 'status_r']].rename(columns={'path5': 'ref5', 'status_l': 'ref_sl', 'status_r': 'ref_sr'}), on=['w', 'frame'], how='left')
R['e5'] = np.abs(R.path5 - R.ref5); R.loc[~np.isfinite(R.path5), 'e5'] = np.inf
R['ref_ok'] = (R.ref_sl == 1) & (R.ref_sr == 1)
parts = []
for sid, g in R.groupby('sid', sort=False):
    g = X.add(g); g['C2'] = g.C * X.factor(g); parts.append(g)
R = pd.concat(parts); R = SG.add(R, 'sid')
R = R[~R.sid.str.startswith('REF_')]                       # ver01 signals.pkl 과 같이 원본 기준은 빼고 시나리오 162개만
R.to_pickle(f'{OUT}/signals.pkl')
print('끝 %.0f s' % (time.time() - t0), '프레임', len(R), '시나리오', R.sid.nunique(), f'카메라 {CAM_H} m · 피치 {CAM_P}° · 후보정 판정 + C0 튐 거절 {N_REJ}프레임')
