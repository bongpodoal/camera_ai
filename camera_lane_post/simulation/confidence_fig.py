#!/usr/bin/env python3
"""결과/20261203_1457_신뢰도점수_v1/신뢰도_점수와_전환.png"""
import numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
FP = '/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc'; fm.fontManager.addfont(FP); plt.rcParams['font.family'] = fm.FontProperties(fname=FP).get_name(); plt.rcParams['axes.unicode_minus'] = False
d = pd.read_pickle('scen/confidence.pkl'); OUT = '결과/20261203_1457_신뢰도점수_v1'
GC, NC, BC = '#2e9e44', '#f2a600', '#e03b3b'
fig, ax = plt.subplots(1, 2, figsize=(17, 5.8), gridspec_kw={'width_ratios': [1, 1.6]})
# 왼쪽: 점수 구간별 실제 틀림
bins = [0, 10, 20, 30, 40, 50, 60, 70, 80, 85, 90, 95, 101]; x = d[d.ref_ok]
g = x.groupby(pd.cut(x.신뢰도, bins, right=False)).bad.agg(['size', 'mean'])
lab = [f'{int(i.left)}~{min(int(i.right) - 1, 100)}' for i in g.index]
col = [BC if i.left < 60 else (NC if i.left < 85 else GC) for i in g.index]
a = ax[0]; a.bar(range(len(g)), g['mean'] * 100, color=col, width=0.8)
for k, (n, m) in enumerate(zip(g['size'], g['mean'])):
    if n: a.text(k, m * 100 + 1.5, f'{m * 100:.0f}%\n{n}장', ha='center', fontsize=8, color='#333')
a.set_xticks(range(len(g))); a.set_xticklabels(lab, rotation=45, fontsize=9); a.set_ylim(0, 112)
a.set_xlabel('프레임 신뢰도 점수 (%)'); a.set_ylabel('경로가 0.3 m 넘게 틀린 프레임 비율 (%)')
a.set_title('점수가 낮을수록 실제로 더 틀림 (RGB 시나리오 162개)'); a.spines[['top', 'right']].set_visible(False); a.grid(axis='y', color='#eee')
# 오른쪽: 예시 시나리오
best = None
for s, gg in d.groupby('sid'):
    v = gg.판정.values
    if (v == 3).any() and (v == 2).any() and v[-1] == 1 and (gg.bad & gg.ref_ok).any():
        sc = (np.diff(v) != 0).sum()
        if best is None or abs(sc - 5) < abs(best[1] - 5): best = (s, sc)
gg = d[d.sid == best[0]].reset_index(drop=True); f = np.arange(len(gg)); a = ax[1]
a.axhspan(85, 101, color=GC, alpha=.07); a.axhspan(60, 85, color=NC, alpha=.08); a.axhspan(0, 60, color=BC, alpha=.07)
for y, t, c in ((85, '85 미만 → Normal', NC), (60, '60 미만 → Bad', BC), (95, '95 이상 3프레임 → Good', GC), (80, 'Bad 중 80 이상 5프레임 → Normal', '#8a6d00')):
    a.axhline(y, color=c, lw=1, ls='-' if y in (85, 60) else '--'); a.text(len(gg) + .5, y, t, va='center', fontsize=8.5, color=c)
a.plot(f, gg.신뢰도.values, color='#333', lw=2, label='프레임 신뢰도')
eb = (gg.bad & gg.ref_ok).values; a.scatter(f[eb], np.full(eb.sum(), 3), marker='x', color=BC, s=22, label='실제 경로 틀림 (0.3 m 넘음)')
cm = {1: GC, 2: NC, 3: BC}
for k in f: a.add_patch(plt.Rectangle((k - .5, -14), 1, 8, color=cm[int(gg.판정[k])], lw=0))
a.text(-1, -10, '판정', ha='right', va='center', fontsize=9)
for k in range(1, len(gg)):
    if gg.pair[k] != gg.pair[k - 1] or k == 1:
        a.text(k, 103, gg.pair[k], fontsize=7, rotation=60, color='#555')
a.set_ylim(-16, 118); a.set_xlim(-1, len(gg) + 1); a.set_xlabel('프레임 (1프레임 = 0.2 s)'); a.set_ylabel('신뢰도 (%)')
a.set_title(f'예시: {gg["name"].iloc[0]} — 위 글자 = 좌우 상태(왼쪽/오른쪽)', fontsize=10)
a.legend(loc='center left', bbox_to_anchor=(0.62, 0.42), fontsize=8.5, frameon=True); a.spines[['top', 'right']].set_visible(False)
plt.tight_layout(); plt.savefig(f'{OUT}/신뢰도_점수와_전환.png', dpi=120); print(best)
