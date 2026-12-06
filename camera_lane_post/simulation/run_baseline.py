#!/usr/bin/env python3
"""기준 실행: 표준 데이터 RGB 2502~7007 원본 → PC 추론 → 체인. 결과 base/recs.pkl"""
import os, time, pandas as pd, pipeline as PL
os.makedirs('base', exist_ok=True); inf = PL.Infer(); ch = PL.Chain(); recs = []; t = time.time()
for f in range(2502, 7008):
    recs.append(ch.step(inf(PL.rgb(f)), f))
    if f % 500 == 0: print(f, '%.0f s' % (time.time() - t), flush=True)
pd.DataFrame(recs).to_pickle('base/recs.pkl'); print('끝', len(recs), '%.0f s' % (time.time() - t))
