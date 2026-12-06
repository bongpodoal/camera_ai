#!/usr/bin/env python3
"""표준 데이터 RGB 원본 전체(프레임 2502~7007, PC 추론, 후보정 끔)에 v1 점수 + 상태기를 적용하고,
상태(Good/Normal/Bad)를 배경색 띠로 깔아 차선 계수를 그림 (MATLAB C3 그림과 같은 형태).
결과: 결과/20261203_2008_상태기적용_주행시뮬/표준데이터_전체/
  상태_점수.png          : 신뢰도 점수 + 좌우 차선 종류(H/L/V/X)
  상태_C0.png ~ C3.png   : 왼쪽 차선(T7 입력 vs 후처리) · 오른쪽 차선 · 후처리 중앙선
  프레임별.csv           : 프레임 · 점수 · 점수를 정한 조건 · 상태 · 전환 · 좌우 차선 종류 · 계수"""
import os, sys, json, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, ROOT); sys.path.insert(0, HERE)
os.chdir(ROOT)
import pipeline as PL, conf_model as M, extra_checks as X, signals as SG
from features import build
import score_frames as SF, lane_state_machine as SM
from frame_units import to_frames
FP = '/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc'; fm.fontManager.addfont(FP); plt.rcParams['font.family'] = fm.FontProperties(fname=FP).get_name(); plt.rcParams['axes.unicode_minus'] = False
SRC = os.environ.get('SRC', 'base_ver01/recs.pkl')              # ver01 = 실차 최신 설정 (카메라 1.1 m · 후보정 켬) · base/recs.pkl = 예전 (1.2 m · 후보정 끔)
SETUP = os.environ.get('SETUP', '카메라 1.1 m · 후보정 켬')
# 결과는 날짜·시간 폴더로: 결과/상태기_ver01/YYYYMMDD_HHMM_<NAME>/ {data · 결과_python · 결과_matlab}
#   NAME 환경변수로 폴더 이름 (기본 = 표준데이터전체 + SETUP).  OUT 을 주면 그 폴더(결과_python 자리)에 그대로 씀
from run_dir import new_run
if os.environ.get('OUT'):
    OUT = os.path.join(ROOT, os.environ['OUT']); RUN = None; os.makedirs(OUT, exist_ok=True)
else:
    RUN = new_run('결과/상태기_ver01', os.environ.get('NAME', '표준데이터전체_' + SETUP.replace(' · ', '_').replace(' ', ''))); OUT = os.path.join(RUN, '결과_python')
print('결과 폴더', RUN or OUT)
BG = {1: '#cfeccf', 2: '#fde3b0', 3: '#f6c9c9', 0: '#dcdcdc'}; NAME = {1: 'Good', 2: 'Normal', 3: 'Bad'}
INK = '#222222'; MUTED = '#6b6b6b'
NM = {0: 'X', 1: 'H', 2: 'L', 3: 'V_H', 4: 'V_L'}

# ---- 1. 원본 전체 → 분석 열 (analyze_scen · eval_extra 와 같은 순서)
R = pd.read_pickle(SRC).sort_values('frame').reset_index(drop=True); R['sid'] = 'BASE'
c, s, p = PL.to_tables(R.to_dict('records')); v = p.valid == 1
f = build(c[c.frame.isin(p.frame[v])], s, p[v]); T_ = json.load(open('tables.json'))['TABLES']
R['C'] = R.frame.map(pd.Series(M.apply(f, T_), index=f.frame.values)).fillna(0.0)
for col in ('confL', 'confR', 'dW', 'n_extra', 'jump', 'tHH'): R[col] = R.frame.map(pd.Series(f[col].values, index=f.frame.values))
R['status'] = R.status.fillna(3).astype(int)
R = X.add(R); R = SG.add(R, 'sid')
d, conf, why = SF.score(R)
d['신뢰도'] = conf; d['점수_정한조건'] = [to_frames(w) for w in why]

# ---- 2. 상태기
m = SM.LaneStateMachine(); st = []; tr = []
for sc, va in zip(d.신뢰도.values, d.valid.values == 1):
    o = m.step(float(sc), bool(va), True); st.append(o['state']); tr.append(o['transition'])
d['상태'] = [NAME[x] for x in st]; d['전환'] = tr; ST = np.array(st)
d['좌우'] = [f"{NM.get(int(a), '?')}/{NM.get(int(b), '?')}" if va == 1 else '-' for a, b, va in zip(d.status_l.fillna(0), d.status_r.fillna(0), d.valid)]
keep = ['frame', 'valid', '신뢰도', '점수_정한조건', '상태', '전환', '좌우', 'status_l', 'status_r', 'path_state'] + [f'{p}{i}' for p in ('tl', 'tr', 'left', 'right', 'center', 'path') for i in range(4)]
d[keep].to_csv(os.path.join(OUT, '프레임별.csv'), index=False, encoding='utf-8-sig')
if RUN:                                                       # MATLAB 입력 (영문 열 이름): RUN/data/표준데이터_전체_프레임별_ver01.csv
    STC = {'Good': 1, 'Normal': 2, 'Bad': 3}
    m = pd.DataFrame(dict(frame=d.frame, valid=d.valid, score=d.신뢰도, state_py=d.상태.map(STC), transition=d.전환.fillna('').str[:2],
                          status_l=d.status_l.fillna(0).astype(int), status_r=d.status_r.fillna(0).astype(int),
                          path_state=d.path_state.fillna(0).astype(int), condition=d.점수_정한조건))
    for p in ('tl', 'tr', 'left', 'right', 'center', 'path'):
        for i in range(4): m[f'{p}{i}'] = d[f'{p}{i}'].values
    m.to_csv(os.path.join(RUN, 'data/표준데이터_전체_프레임별_ver01.csv'), index=False, encoding='utf-8')
    open(os.path.join(RUN, '설정.txt'), 'w').write(f'만든 시각 {os.path.basename(RUN)[:13]}\n입력 {SRC}\n설정 {SETUP}\n코드 state_machine/draw_full_run.py\n')
FR = d.frame.values; N = len(d)
cnt = {k: int((ST == k).sum()) for k in (1, 2, 3)}
print('프레임', N, FR.min(), FR.max(), {NAME[k]: f'{v} ({v / N * 100:.1f}%)' for k, v in cnt.items()})
print(pd.Series([t[:2] for t in tr if t]).value_counts().to_dict())


def band(ax):
    """상태 배경 띠 (같은 상태가 이어진 구간마다 한 칸)"""
    j = 0
    while j < N:
        k = j
        while k + 1 < N and ST[k + 1] == ST[j]: k += 1
        ax.axvspan(FR[j] - 0.5, FR[k] + 0.5, color=BG[ST[j]], lw=0, zorder=0); j = k + 1


def fmt(ax, ylab):
    ax.set_xlim(FR[0] - 0.5, FR[-1] + 0.5); ax.set_ylabel(ylab, fontsize=11); ax.tick_params(labelsize=9)
    ax.set_xticks(np.arange(2500, 7001, 250)); ax.grid(axis='y', color='#ffffff', lw=0.6, alpha=0.7)
    for sp in ('top', 'right'): ax.spines[sp].set_visible(False)


STATE_LEG = [Patch(color=BG[k], label=f'{NAME[k]} {cnt[k]:,}장 ({cnt[k] / N * 100:.1f}%)') for k in (1, 2, 3)]
TITLE_BG = f'배경 = 상태 (초록 Good · 주황 Normal · 빨강 Bad) · 프레임 {FR[0]} ~ {FR[-1]} ({N:,}장) · {SETUP}'


def coef_fig(i):
    lim = {0: None, 1: None, 2: None, 3: None}[i]
    fig, axs = plt.subplots(3, 1, figsize=(17, 10.5), sharex=True)
    for ax, (tcol, pcol, lab, colp) in zip(axs[:2], (('tl', 'left', '왼쪽 차선', '#1f6fbf'), ('tr', 'right', '오른쪽 차선', '#e0571a'))):
        band(ax)
        ax.plot(FR, d[f'{tcol}{i}'].values, color='#9b30d9', lw=0.8, label='T7 (후처리 입력)', zorder=2)
        ax.plot(FR, d[f'{pcol}{i}'].values, color=colp, lw=1.0, label='후처리', zorder=3)
        fmt(ax, f'{lab} C{i}'); ax.legend(loc='upper left', bbox_to_anchor=(1.005, 1), frameon=True, fontsize=9)
    ax = axs[2]; band(ax)
    ax.plot(FR, d[f'center{i}'].values, color=INK, lw=1.0, label='후처리 중앙선', zorder=3)
    ax.plot(FR, d[f'path{i}'].values, color='#2b8a8a', lw=0.8, ls='--', label='후처리 경로 (AURIX 로 보냄)', zorder=2)
    fmt(ax, f'중앙선 C{i}'); ax.legend(loc='upper left', bbox_to_anchor=(1.005, 1), frameon=True, fontsize=9)
    for a in axs:                                                     # 극단값에 축이 끌려가지 않게 99.5 % 범위
        ys = np.concatenate([l.get_ydata()[np.isfinite(l.get_ydata())] for l in a.get_lines()])
        if len(ys): lo, hi = np.percentile(ys, [0.25, 99.75]); pad = (hi - lo) * 0.15 + 1e-9; a.set_ylim(lo - pad, hi + pad)
    axs[-1].set_xlabel('프레임', fontsize=11)
    fig.suptitle(f'C{i}  ({TITLE_BG})', fontsize=13, x=0.45)
    fig.legend(handles=STATE_LEG, loc='lower right', bbox_to_anchor=(0.995, 0.005), ncol=1, frameon=True, fontsize=9, title='상태', title_fontsize=9)
    fig.tight_layout(rect=(0, 0, 0.88, 0.97)); fig.savefig(os.path.join(OUT, f'상태_C{i}.png'), dpi=120); plt.close(fig)


for i in range(4): coef_fig(i)

# ---- 점수 그림: 점수 + 좌우 차선 종류
fig, axs = plt.subplots(3, 1, figsize=(17, 9.5), sharex=True, gridspec_kw=dict(height_ratios=[2.2, 1, 1]))
ax = axs[0]; band(ax)
ax.plot(FR, d.신뢰도.values, color=INK, lw=0.9, zorder=3, label='신뢰도 점수')
for y, lab in ((95, '95 (T4·T5 올라가기)'), (85, '85 (T2 Good→Normal)'), (80, '80 (T3 Bad→Normal)'), (60, '60 (T1 → Bad, 2프레임 연속)')):
    ax.axhline(y, color=MUTED, lw=0.7, ls='--', zorder=2); ax.text(FR[-1] + 15, y, lab, fontsize=8, color=MUTED, va='center')
fmt(ax, '신뢰도 점수'); ax.set_ylim(-3, 103)
LEV = {'H': 3, 'L': 2, 'V_H': 1.5, 'V_L': 1, 'X': 0, '?': 0}; YT = ([0, 1, 1.5, 2, 3], ['X 없음', 'V_L 가상(예측)', 'V_H 가상(실측)', 'L 예측', 'H 카메라'])
for ax, col, lab in ((axs[1], 'status_l', '왼쪽 차선 종류'), (axs[2], 'status_r', '오른쪽 차선 종류')):
    band(ax); y = [LEV[NM.get(int(a), '?')] if va == 1 else np.nan for a, va in zip(d[col].fillna(0), d.valid)]
    ax.step(FR, y, where='mid', color=INK, lw=0.8, zorder=3); fmt(ax, lab); ax.set_yticks(YT[0]); ax.set_yticklabels(YT[1], fontsize=8); ax.set_ylim(-0.4, 3.4)
axs[-1].set_xlabel('프레임', fontsize=11)
fig.suptitle(f'신뢰도 점수와 상태  ({TITLE_BG})', fontsize=13, x=0.45)
fig.legend(handles=STATE_LEG, loc='upper left', bbox_to_anchor=(0.885, 0.93), frameon=True, fontsize=9, title='상태', title_fontsize=9)
fig.tight_layout(rect=(0, 0, 0.88, 0.97)); fig.savefig(os.path.join(OUT, '상태_점수.png'), dpi=120); plt.close(fig)
print(d.groupby('상태').점수_정한조건.agg(lambda s: s.value_counts().head(3).to_dict()).to_string())
