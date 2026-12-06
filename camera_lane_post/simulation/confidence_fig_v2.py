#!/usr/bin/env python3
"""결과/20261203_0201_신뢰도점수_v2_프레임감점/v1과_v2_점수비교.png : 같은 시나리오에서 v1(계단식)과 v2(프레임마다 깎음) 점수·판정"""
import numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
FP = '/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc'; fm.fontManager.addfont(FP); plt.rcParams['font.family'] = fm.FontProperties(fname=FP).get_name(); plt.rcParams['axes.unicode_minus'] = False
OUT = '결과/20261203_0201_신뢰도점수_v2_프레임감점'; GC, NC, BC = '#2e9e44', '#e09a00', '#e03b3b'; col = {1: GC, 2: NC, 3: BC}
d = pd.read_pickle('scen/confidence_v2.pkl')
# 예시 고르기: v2 점수가 60~99 사이에서 프레임마다 계속 내려가는 구간이 가장 긴 시나리오
best = None
for s_, g_ in d.groupby('sid'):
    v = g_.신뢰도.values; run = mx = 0
    for k in range(1, len(v)):
        run = run + 1 if (v[k] < v[k - 1] and 60 <= v[k] < 99) else 0; mx = max(mx, run)
    if best is None or mx > best[1]: best = (s_, mx)
g = d[d.sid == best[0]].reset_index(drop=True); f = np.arange(1, len(g) + 1)
fig, ax = plt.subplots(3, 1, figsize=(16, 8.5), gridspec_kw={'height_ratios': [5, 0.45, 0.45]}, sharex=True)
a = ax[0]
for y, c, t in ((85, NC, '85 미만 → Normal'), (60, BC, '60 미만 → Bad')): a.axhline(y, color=c, lw=1); a.text(len(g) + 0.8, y, t, color=c, fontsize=9.5, va='center')
a.plot(f, g.신뢰도_v1.values, color='#999', lw=2, ls=(0, (4, 2)), label='v1 (계단식: 구간 안에서 점수 그대로)')
a.plot(f, g.신뢰도.values, color='#222', lw=2.4, label='v2 (구간 안에서 프레임마다 깎음, 구간 바닥에서 멈춤)')
eb = (g.bad & g.ref_ok).values; a.scatter(f[eb], np.full(eb.sum(), 2), marker='x', color=BC, s=24, label='실제 경로 틀림 (0.3 m 넘음)')
prev = None
for k in range(len(g)):
    if g.pair[k] != prev: a.text(f[k], 104, g.pair[k], fontsize=8, rotation=50, color='#555'); prev = g.pair[k]
a.set_ylim(-3, 118); a.set_ylabel('신뢰도 (%)'); a.legend(loc='lower left', fontsize=9.5, frameon=True)
a.set_title(f'예시: {g["name"].iloc[0]} — 위 글자 = 좌우 차선 상태(왼쪽/오른쪽)', loc='left', fontsize=11.5)
a.spines[['top', 'right']].set_visible(False)
for i, (c, lab) in enumerate((('판정_v1', 'v1 판정'), ('판정', 'v2 판정'))):
    b = ax[i + 1]; b.bar(f, 1, color=[col[int(v)] for v in g[c].values], width=1.0); b.set_yticks([]); b.set_ylabel(lab, rotation=0, ha='right', va='center', fontsize=10)
    for sp in b.spines.values(): sp.set_visible(False)
ax[2].set_xlabel('프레임 (1프레임 = 0.2 s)')
plt.tight_layout(); plt.savefig(f'{OUT}/v1과_v2_점수비교.png', dpi=115); print(best)
