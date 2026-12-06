#!/usr/bin/env python3
"""ver01 기준 실행 (2026-12-03): 표준 데이터 RGB 2502~7007 원본 → PC 추론(OpenVINO) → 후보 → T7 → 후보정 → 후처리.
실차 최신 설정과 같게: 카메라 높이 1.1 m · 피치 2.4° (~/car_setup/live_params.sh) · 후보정 켬 (POSTCORR=1, c1 0.07·5프레임·C0 0.3 m·3프레임).
결과 base_ver01/recs.pkl (후보정 전·후 모두) · 칩 안 씀"""
import os, sys, time, pandas as pd, pipeline as PL
sys.path.insert(0, 'simulator'); import sim_data as SD
CAM_H, CAM_P = 1.1, 2.4
os.makedirs('base_ver01', exist_ok=True); PL.set_camera(CAM_H, CAM_P)
inf = PL.Infer(); ch = PL.Chain(); recs = []; t = time.time()
for f in range(2502, 7008):
    recs.append(ch.step(inf(PL.rgb(f)), f))
    if f % 500 == 0: print(f, '%.0f s' % (time.time() - t), flush=True)
raw = pd.DataFrame(recs); raw.to_pickle('base_ver01/recs_후보정전.pkl')
c, s, p = PL.to_tables(recs); s2, p2 = SD.apply_postcorr(s, p)
rec = s2.drop(columns=[x for x in s2.columns if x.endswith('_raw')]).merge(p2.drop(columns=['valid']), on='frame').merge(c, on='frame', how='left')
for x in ('road_mode', 'road_c1', 'hold_l', 'hold_r'): rec[x] = s2[x].values
for x in [x for x in s2.columns if x.endswith('_raw')]: rec[x] = s2[x].values
rec.to_pickle('base_ver01/recs.pkl'); print('끝', len(rec), '%.0f s' % (time.time() - t), f'카메라 {CAM_H} m · 피치 {CAM_P}° · 후보정 켬')
