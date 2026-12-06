#!/usr/bin/env python3
"""모든 프레임(RGB 시나리오 162개 × 70 = 11,340장)의 상태기 상태를 한 장에.
세로 3줄 = Good / Normal / Bad, 가로 = 프레임 순서(시나리오를 차례로 이어 붙임). 프레임마다 자기 상태 줄에 색 칸.
위쪽 글자 = 그 자리에서 상태가 바뀐 이유(T1~T5, 붙어 있는 전환은 '·' 로 묶음). 세로 점선 = 시나리오 경계.
결과: 결과/20261203_2008_상태기적용_주행시뮬/상태_타임라인/모든프레임_상태.png (v1 점수)"""
import os, sys, numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Patch
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import lane_state_machine as SM
FP = '/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc'; fm.fontManager.addfont(FP); plt.rcParams['font.family'] = fm.FontProperties(fname=FP).get_name()
OUT = os.path.join(ROOT, '결과/20261203_2008_상태기적용_주행시뮬/상태_타임라인')
COL = {1: '#2e9e44', 2: '#f0b429', 3: '#d64545'}; NAME = {1: 'Good', 2: 'Normal', 3: 'Bad'}; LANE = {1: 2, 2: 1, 3: 0}
INK = '#222222'; MUTED = '#6b6b6b'

d = pd.read_pickle(os.path.join(ROOT, 'scen/confidence.pkl'))
ST = []; TRS = []; SID = []; ON = []
for sid, g in d.groupby('sid', sort=False):
    g = g.sort_values('frame'); m = SM.LaneStateMachine()
    for s, v, on in zip(g.신뢰도.values, g.valid.values == 1, g.on.values):
        o = m.step(float(s), bool(v), True); ST.append(o['state']); TRS.append(o['transition'][:2]); SID.append(sid); ON.append(on)
ST = np.array(ST); SID = np.array(SID); ON = np.array(ON); N = len(ST)
cnt = {k: int((ST == k).sum()) for k in (1, 2, 3)}

PER = 27 * 70; NP = int(np.ceil(N / PER))
fig, axs = plt.subplots(NP, 1, figsize=(26, 2.55 * NP + 1.4))
for p, ax in enumerate(axs):
    a, b = p * PER, min(N, (p + 1) * PER); x = np.arange(a, b)
    for k in (1, 2, 3):
        ax.axhspan(LANE[k] - 0.42, LANE[k] + 0.42, color=COL[k], alpha=0.07, lw=0)
        sel = ST[a:b] == k
        ax.bar(x[sel], 0.84, bottom=LANE[k] - 0.42, width=1.0, color=COL[k], lw=0)
    pass
    on = ON[a:b] == 1                                                     # 교란 구간 = 아래 회색 줄
    ax.bar(x[on], 0.12, bottom=-0.68, width=1.0, color='#9a9a9a', lw=0)
    for i in range(a, b, 70):                                             # 시나리오 경계·이름
        ax.axvline(i - 0.5, color=MUTED, lw=0.5, ls=':')
        ax.text(i + 35, -0.95, SID[i], ha='center', va='center', fontsize=7.5, color=INK)
    j = a; lab = []                                                       # 전환 이유 (붙은 것 묶기)
    while j < b:
        if TRS[j]:
            grp = [j]; q = j + 1
            while q < b and q - grp[-1] <= 4 and SID[q] == SID[j]:
                if TRS[q]: grp.append(q)
                q += 1
            lab.append((grp[0], '·'.join(TRS[g] for g in grp), ST[grp[-1]])); j = grp[-1] + 1
        else: j += 1
    for n_l, (xi, t, s) in enumerate(lab):
        ax.text(xi, 2.62 + 0.28 * (n_l % 2), t, ha='left', va='center', fontsize=6.3, color=COL[s] if s != 2 else '#9a6a00')
    ax.set_xlim(a - 1, a + PER); ax.set_ylim(-1.15, 3.1)
    ax.set_yticks([0, 1, 2]); ax.set_yticklabels(['Bad', 'Normal', 'Good'], fontsize=10)
    for t_, k in zip(ax.get_yticklabels(), (3, 2, 1)): t_.set_color(COL[k] if k != 2 else '#9a6a00')
    ax.set_xticks([]); ax.tick_params(length=0)
    for sp in ax.spines.values(): sp.set_visible(False)
    ax.text(a - 1, 3.05, f'프레임 {a + 1:,} ~ {b:,}', fontsize=9, color=MUTED, va='bottom')
fig.suptitle(f'모든 프레임 {N:,}장의 상태 (RGB 시나리오 162개 × 70프레임, 차례로 이어 붙임 · v1 점수 · 1칸 = 1프레임)\n'
             f'Good {cnt[1]:,}장 ({cnt[1] / N * 100:.1f}%)   ·   Normal {cnt[2]:,}장 ({cnt[2] / N * 100:.1f}%)   ·   Bad {cnt[3]:,}장 ({cnt[3] / N * 100:.1f}%)',
             x=0.012, ha='left', y=0.998, fontsize=15, color=INK)
fig.text(0.012, 1 - 0.95 / (2.55 * NP + 1.4),
         '위 글자 = 상태가 바뀐 이유 (T1 60점 미만 2프레임 연속 → Bad · T2 85점 미만 → Normal · T3 80점 이상 5연속 → Normal · '
         'T4 95점 이상 3연속 → Good · T5 95점 이상 5연속 → Good)   ·   맨 아래 회색 줄 = 교란이 들어간 프레임   ·   점선 = 시나리오 경계 (B = Bad, G = Good, N = Normal 시나리오)',
         fontsize=9.5, color=MUTED)
fig.legend(handles=[Patch(color=COL[k], label=NAME[k]) for k in (1, 2, 3)], loc='upper right', ncol=3, frameon=False, fontsize=11, bbox_to_anchor=(0.995, 0.998))
fig.tight_layout(rect=(0, 0, 1, 1 - 1.0 / (2.55 * NP + 1.4)), h_pad=1.2)
fig.savefig(os.path.join(OUT, '모든프레임_상태.png'), dpi=130); print(cnt, NP)
