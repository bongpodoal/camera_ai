#!/usr/bin/env python3
"""C0 후보정과 원래 후처리 충돌 지표 비교 (2026-12-03). python3 state_machine/c0_conflict_check.py <결과 폴더>"""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, '.'); sys.path.insert(0, 'simulator'); import pipeline as PL, sim_data as SD
PL.set_camera(1.1, 2.4)
OUT = sys.argv[1]
raw = pd.read_pickle('base_ver01/recs_후보정전.pkl'); c, s, p = PL.to_tables(raw.to_dict('records'))
mode = pd.read_pickle('base_ver01/recs.pkl').set_index('frame').road_mode
s0 = s.sort_values('frame').reset_index(drop=True)
V = {'후보정 없음': s0.merge(p.drop(columns=['valid']), on='frame')}
for nh in (3, 10):
    a, b = SD.apply_postcorr(s, p, n_hold=nh); V[f'옛 C0 유지 {nh}프레임'] = a.merge(b.drop(columns=['valid']), on='frame')
for n in (3, 5): V[f'새 C0 튐 거절 {n}프레임'] = pd.read_pickle(f'base_ver01/recs_C0튐거절_N{n}.pkl')
cam = s0.set_index('frame')[['tl0', 'tr0', 'srcL', 'srcR']]
rows = []
for name, d in V.items():
    d = d.sort_values('frame').reset_index(drop=True); fr = d.frame; st = fr.map(mode).fillna(0).values == 0
    r = dict(방식=name)
    for side, o, cc, sc, stc in (('좌', 'left0', 'tl0', 'srcL', 'status_l'), ('우', 'right0', 'tr0', 'srcR', 'status_r')):
        camv = fr.map(cam[cc]).values; srcv = fr.map(cam[sc]).values
        # 후처리가 H(카메라 본 차선)로 표시했는데 실제 카메라 값과 0.3 m 이상 다름 (옛 값을 H 로 넘긴 경우)
        r[f'H인데_카메라와_0.3m이상_{side}'] = int(((d[stc] == 1) & (srcv == 1) & (np.abs(d[cc].values - camv) >= 0.3)).sum()) if cc in d else 0
        # 직선 구간 후처리 차선 C0 가 한 프레임에 0.3 m 이상 튐 (안정화 효과)
        r[f'직선_후처리C0_0.3m튐_{side}'] = int((st[1:] & (np.abs(np.diff(d[o].values)) >= 0.3)).sum())
    r['경로시작점제한_걸림'] = int((d.c0lim == 1).sum())
    r['카메라실측과_후처리차선_0.2m이상'] = int(((np.abs(d.left0.values - fr.map(cam.tl0).values) >= 0.2) & (fr.map(cam.srcL).values == 1)).sum()
                                     + ((np.abs(d.right0.values - fr.map(cam.tr0).values) >= 0.2) & (fr.map(cam.srcR).values == 1)).sum())
    rows.append(r)
T = pd.DataFrame(rows); os.makedirs(OUT, exist_ok=True); T.to_csv(os.path.join(OUT, '충돌지표_비교.csv'), index=False, encoding='utf-8-sig')
pd.set_option('display.width', 250); print(T.T.to_string(header=False))
