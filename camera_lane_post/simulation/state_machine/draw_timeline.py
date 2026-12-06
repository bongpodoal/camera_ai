#!/usr/bin/env python3
"""상태기(Good/Normal/Bad) 시간축 그림 — RGB 시나리오 162개 + 원본 기준 5개, v1 점수.
1_타임라인_{Bad,Normal,Good}시나리오.png : 시나리오 한 줄 = 70프레임. 칸 색 = 상태, 칸 안 글자 = 그 프레임에서 일어난 전환(T0~T5)
2_예시_점수와_전환이유.png               : 시나리오 몇 개를 점수 선 + 기준선(95·85·80·60) + 상태 띠 + 전환 이유 글로
3_전환_위치_요약.png                     : 전환이 교란 시작 기준 언제 일어났는지 / 도로 위치(구간)별 상태 비율
전환목록.csv                              : 모든 전환 (시나리오·프레임·시간·점수·직전 점수·이유)"""
import os, sys, numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Patch, Rectangle
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import lane_state_machine as SM
FP = '/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc'; fm.fontManager.addfont(FP); plt.rcParams['font.family'] = fm.FontProperties(fname=FP).get_name()
OUT = os.path.join(ROOT, '결과/20261203_2008_상태기적용_주행시뮬/상태_타임라인'); os.makedirs(OUT, exist_ok=True)
COL = {1: '#2e9e44', 2: '#f0b429', 3: '#d64545'}; NAME = {1: 'Good', 2: 'Normal', 3: 'Bad'}
INK = '#222222'; MUTED = '#6b6b6b'; GRID = '#e6e6e6'

d = pd.read_pickle(os.path.join(ROOT, 'scen/confidence.pkl')); meta = pd.read_csv(os.path.join(ROOT, 'scen/meta.csv')).set_index('sid')
rows = []; TR = []
for sid, g in d.groupby('sid', sort=False):
    g = g.sort_values('frame'); m = SM.LaneStateMachine(); st = []; tr = []
    sc = g.신뢰도.values; va = (g.valid.values == 1)
    for i, (s, v) in enumerate(zip(sc, va)):
        o = m.step(float(s), bool(v), True); st.append(o['state']); t = o['transition'][:2] if o['transition'] else ''; tr.append(t)
        if t:
            TR.append(dict(sid=sid, 분류=meta.loc[sid, 'cls'], 이름=meta.loc[sid, 'name'], 구간=int(meta.loc[sid, 'w']), 프레임=int(g.frame.iloc[i]),
                           교란시작부터_프레임=int(g.k.iloc[i]), 교란중=int(g.on.iloc[i]), 전환=t, 이전=NAME[o['prev']], 이후=NAME[o['state']],
                           점수=float(s), 직전5프레임_점수=' '.join(f'{x:.0f}' for x in sc[max(0, i - 4):i + 1]), 이유=o['transition']))
    rows.append(dict(sid=sid, cls=meta.loc[sid, 'cls'], name=meta.loc[sid, 'name'], w=int(meta.loc[sid, 'w']), dur=int(meta.loc[sid, 'dur']),
                     k=g.k.values, score=sc, st=np.array(st), tr=tr, frame=g.frame.values))
R = pd.DataFrame(rows); T = pd.DataFrame(TR); T.to_csv(os.path.join(OUT, '전환목록.csv'), index=False, encoding='utf-8-sig')
REF = R[R.cls == 'REF']


# ---------------- 1. 시나리오별 타임라인 (분류마다 한 장)
def timeline(cls, title):
    G = pd.concat([REF, R[R.cls == cls]]); n = len(G); K0 = int(G.k.iloc[0][0])
    fig = plt.figure(figsize=(19, 1.6 + 0.24 * n)); ax = fig.add_axes([0.2, 0.9 / (1.6 + 0.24 * n) * 1.0, 0.78, 0.24 * n / (1.6 + 0.24 * n)])
    for r_i, (_, r) in enumerate(G.iterrows()):
        y = n - 1 - r_i
        for j, (k, s, t) in enumerate(zip(r.k, r.st, r.tr)):
            ax.add_patch(Rectangle((k, y + 0.06), 1, 0.88, color=COL[s], lw=0))
            if t: ax.text(k + 0.5, y + 0.5, t, ha='center', va='center', fontsize=6.2, color='white' if s != 2 else INK, fontweight='bold')
        if r.dur > 0: ax.add_patch(Rectangle((0, y + 0.02), r.dur, 0.96, fill=False, ec=INK, lw=1.1))
    ax.set_xlim(K0, K0 + 70); ax.set_ylim(0, n)
    ax.set_yticks(np.arange(n) + 0.5); ax.set_yticklabels([f'{r.sid}  {r["name"]}  (구간 {r.w})' for _, r in G.iterrows()][::-1], fontsize=8)
    ax.set_xticks(np.arange(-25, 45.01, 5)); ax.set_xlabel('프레임   0 = 교란 시작 · 검은 테두리 = 교란이 들어간 프레임 · 1칸 = 1프레임', fontsize=10)
    ax.axvline(0, color=INK, lw=0.8, ls=':'); ax.tick_params(length=0)
    for sp in ax.spines.values(): sp.set_visible(False)
    ax.set_title(title, loc='left', fontsize=14, color=INK, pad=46)
    ax.legend(handles=[Patch(color=COL[s], label=NAME[s]) for s in (1, 2, 3)], loc='lower left', bbox_to_anchor=(0, 1.0), ncol=3, frameon=False, fontsize=10)
    ax.annotate('칸 안 글자 = 그 프레임에서 상태가 바뀐 이유   T1 60점 미만 2프레임 연속 → Bad · T2 85점 미만 → Normal · '
                'T3 80점 이상 5연속 → Normal · T4 95점 이상 3연속 → Good · T5 95점 이상 5연속 → Good · T0 결과 2프레임 연속 안 옴 → Bad',
                xy=(0, 1), xycoords='axes fraction', xytext=(250, 8), textcoords='offset points', fontsize=8.5, color=MUTED, va='bottom')
    fig.savefig(os.path.join(OUT, f'1_타임라인_{cls}시나리오.png'), dpi=110, bbox_inches='tight'); plt.close(fig)


for c, tt in (('Bad', 'Bad 시나리오 (카메라로 달리면 위험한 교란) — 상태기 상태 (v1 점수)'),
              ('Normal', 'Normal 시나리오 (중간 정도 교란) — 상태기 상태 (v1 점수)'),
              ('Good', 'Good 시나리오 (약한 교란) — 상태기 상태 (v1 점수)')):
    timeline(c, tt)


# ---------------- 2. 예시: 점수 선 + 기준선 + 상태 띠 + 전환 이유
EX = ['B28', 'B02', 'B38', 'N34', 'N42']
fig, axs = plt.subplots(len(EX), 1, figsize=(16, 3.3 * len(EX)))
for ax, sid in zip(axs, EX):
    r = R[R.sid == sid].iloc[0]; t = r.k.astype(float)
    for x, s in zip(t, r.st): ax.add_patch(Rectangle((x, -14), 1, 9, color=COL[s], lw=0))
    if r.dur > 0: ax.axvspan(0, r.dur, color='#000000', alpha=0.05, lw=0)
    for y, lab in ((95, '95 (T4·T5 올라가기)'), (85, '85 (T2 Good→Normal)'), (78, '80 (T3 Bad→Normal)'), (60, '60 (T1 →Bad)')):
        ax.axhline(80 if y == 78 else y, color=MUTED, lw=0.8, ls='--'); ax.text(t[-1] + 1.3, y, lab, fontsize=8, color=MUTED, va='center')
    ax.plot(t + 0.5, r.score, color=INK, lw=1.8, marker='o', ms=3)
    up = True
    for x, s, tr, sc in zip(t, r.st, r.tr, r.score):
        if not tr: continue
        txt = T[(T.sid == sid) & (T.교란시작부터_프레임 == int(x))].이유.iloc[0]
        yy = 112 if up else 104; up = not up
        ax.annotate(txt, xy=(x + 0.5, sc), xytext=(x + 0.5, yy), fontsize=8, color=COL[s] if s != 2 else '#9a6a00', ha='center',
                    arrowprops=dict(arrowstyle='-', color=GRID, lw=0.8))
    ax.set_xlim(t[0] - 0.5, t[-1] + 1.5); ax.set_ylim(-15, 120); ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_ylabel('신뢰도 점수'); ax.spines[['top', 'right']].set_visible(False); ax.grid(axis='y', color=GRID, lw=0.5)
    ax.set_title(f'{sid} {r["name"]} (구간 {r.w})   — 회색 바탕 = 교란 프레임 · 아래 띠 = 상태', loc='left', fontsize=11.5)
axs[-1].set_xlabel('프레임   0 = 교란 시작')
fig.legend(handles=[Patch(color=COL[s], label=NAME[s]) for s in (1, 2, 3)], loc='upper right', ncol=3, frameon=False)
fig.tight_layout(rect=(0, 0, 0.93, 0.985)); fig.savefig(os.path.join(OUT, '2_예시_점수와_전환이유.png'), dpi=110); plt.close(fig)

# ---------------- 3. 요약: 전환 시각 분포 + 구간별 상태 비율
fig, (a1, a2) = plt.subplots(1, 2, figsize=(17, 6), gridspec_kw=dict(width_ratios=[1.6, 1]))
TT = ['T1', 'T2', 'T3', 'T4', 'T5']; TC = {'T1': '#d64545', 'T2': '#f0b429', 'T3': '#e88b3a', 'T4': '#2e9e44', 'T5': '#2b6cb0'}
bins = np.arange(-25, 46, 3)
for i, tt in enumerate(TT):
    x = T[T.전환 == tt].교란시작부터_프레임; h, _ = np.histogram(x, bins)
    a1.plot(bins[:-1] + 1.5, h, color=TC[tt], lw=2, marker='o', ms=4, label=f'{tt} ({len(x)}번)')
a1.axvspan(0, 30, color='#000000', alpha=0.05, lw=0); a1.text(15, a1.get_ylim()[1] * 0.97, '교란 구간 (대부분 30프레임)', fontsize=9, color=MUTED, va='top', ha='center')
a1.set_xlabel('전환이 일어난 프레임 (0 = 교란 시작) · 3프레임씩 묶음'); a1.set_ylabel('전환 횟수 (162개 시나리오 합)')
a1.set_title('언제 상태가 바뀌었나 — 전환 종류별', loc='left', fontsize=12); a1.legend(frameon=False); a1.spines[['top', 'right']].set_visible(False); a1.grid(axis='y', color=GRID, lw=0.5)
W = sorted(R.w.unique()); share = []
for w in W:
    s = np.concatenate(R[R.w == w].st.values); share.append([(s == k).mean() * 100 for k in (1, 2, 3)])
share = np.array(share); left = np.zeros(len(W))
for j, k in enumerate((1, 2, 3)):
    a2.barh(range(len(W)), share[:, j], left=left, color=COL[k], label=NAME[k], height=0.6, edgecolor='white', lw=2)
    for i, v in enumerate(share[:, j]):
        if v > 6: a2.text(left[i] + v / 2, i, f'{v:.0f}%', ha='center', va='center', fontsize=9, color='white' if k != 2 else INK)
    left += share[:, j]
a2.set_yticks(range(len(W))); a2.set_yticklabels([f'구간 {w}\n(프레임 {w - 25}~{w + 44})' for w in W], fontsize=9); a2.invert_yaxis()
a2.set_xlim(0, 100); a2.set_xlabel('상태 비율 (%) · 그 구간 시나리오 전체 프레임'); a2.set_title('도로 위치(구간)별 Good·Normal·Bad 비율', loc='left', fontsize=12)
a2.legend(loc='lower center', bbox_to_anchor=(0.5, -0.28), ncol=3, frameon=False); a2.spines[['top', 'right']].set_visible(False)
fig.tight_layout(); fig.savefig(os.path.join(OUT, '3_전환_위치_요약.png'), dpi=110, bbox_inches='tight'); plt.close(fig)

print(T.전환.value_counts().to_dict()); print(T.groupby(['분류', '전환']).size().unstack(fill_value=0))
for w, s in zip(W, share): print(w, s.round(1))
