#!/usr/bin/env python3
"""시뮬레이션: 특징 + 참값 오차. 오차 e5 = |경로(5 m) - 참 중앙선(5 m)|. 각 에피소드 처음 40프레임(8 s)은 뺌."""
import sys, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
from features import build
D = sys.argv[1]
cand = pd.read_csv(D + '/cand.csv'); st = pd.read_csv(D + '/state.csv'); po = pd.read_csv(D + '/post.csv'); tr = pd.read_csv(D + '/truth.csv')
po = po[po.valid == 1]
f = build(cand, st, po).merge(tr, on='frame')
f = f[f.t >= 40].copy()
f['e5'] = np.abs(f.path5 - f.c5)
for x, k in ((3.5, 'c35'), (7.0, 'c7')):
    f['e%g' % x] = np.abs(f.path0 + f.path1 * x + f.path2 * x * x + f.path3 * x ** 3 - f[k])
f['emax'] = f[['e5', 'e3.5', 'e7']].max(1)
f.loc[f.path_state == 0, ['e5', 'emax']] = np.inf                  # 경로 없음 = 쓸 수 없음
f.to_pickle(D + '/feat.pkl'); print('저장', D + '/feat.pkl', len(f))
