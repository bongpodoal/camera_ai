#!/usr/bin/env python3
"""v2 점수표(결과/20261203_0201_신뢰도점수_v2_프레임감점/조건별_점수표.csv)로 본 상태기 → 같은 폴더 상태도_v2.png
가운데: 상태기 (문턱은 v1 과 같음) · 왼쪽: 내려가게 만드는 조건 (T2·T1) · 오른쪽: 올라가는 조건 (T4·T3·T5)
아래 왼쪽: 프레임마다 깎이는 Good 조건이 몇 프레임째까지 95점 이상인지 (T4·T5 에 쓰일 수 있는지)
아래 오른쪽: 실제 시나리오 하나에서 v2 점수와 판정"""
import os, re, sys, textwrap
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); os.chdir(ROOT); sys.path.insert(0, HERE)
import numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Patch
import lane_state_machine as SM
FP = '/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc'; fm.fontManager.addfont(FP)
plt.rcParams['font.family'] = fm.FontProperties(fname=FP).get_name(); plt.rcParams['axes.unicode_minus'] = False
GC, NC, BC, INK, MUT = '#2e9e44', '#e09a00', '#e03b3b', '#222', '#666'
FILL = {GC: '#e8f5ec', NC: '#fff4d6', BC: '#fde6e6'}
OUT = '결과/20261203_0201_신뢰도점수_v2_프레임감점'
T = pd.read_csv(f'{OUT}/조건별_점수표.csv'); T = T[T['이 점수면'] != '점수 계산에서 뺌 (중복)']
d = pd.read_pickle('scen/confidence_v2.pkl'); sid = d.sid.values


def short(s, w=40):
    s = re.sub(r' \((최대 [\d.]+ s|[\d.]+ s 넘게 이어짐)\)', '', str(s))
    for a, b in (('카메라가 직접 본 차선(H)', 'H'), ('앞 프레임으로 예측만 한 차선(L)', 'L'), ('반대쪽 차선을 폭만큼 옮겨 만든 가상 차선(V_H)', 'V_H'),
                 ('예측 차선을 옮겨 만든 가상 차선(V_L)', 'V_L'), ('차선 없음(X)', 'X'), ('왼쪽 또는 오른쪽 차선', '한쪽 차선'), ('인 상태가', ''),
                 ('이고 그 점수가', ' 점수'), ('왼쪽·오른쪽 모두', '양쪽'), ('경로가 한 프레임에 0.2 m 넘게 튀어서 후처리 속도 제한이 걸린', '경로 속도 제한 걸림'),
                 ('경로 시작점(C0)이 너무 빨리·멀리 움직여서 후처리 시작점 제한이 걸린', '경로 시작점 제한 걸림'), ('후처리가 새 경로를 못 만들어 이전 경로를 그대로 씀', '이전 경로 유지'),
                 ('후처리가 경로를 못 만듦', '경로 없음'), ('프레임째부터 계속', '프레임째~'), ('  ', ' ')):
        s = s.replace(a, b)
    return '\n'.join(textwrap.wrap(s.strip(), w))


def top(code, n=4):
    x = d[d.전환 == code].정한조건.value_counts().head(n)
    return [(short(c, 34), k) for c, k in x.items()]


cnt = d.전환.value_counts().to_dict()
prev = pd.Series(np.r_[0, d.판정.values[:-1]]); same = np.r_[False, sid[1:] == sid[:-1]]
t1g = int(((d.전환.values == 'T1') & (prev.values == 1) & same).sum()); t1n = cnt.get('T1', 0) - t1g
band_n = T.판정.value_counts().to_dict()
cat_n = {s: T[T.판정 == s].분류.value_counts() for s in ('Good', 'Normal', 'Bad')}

fig = plt.figure(figsize=(24, 22))
ax = fig.add_axes([0.0, 0.40, 1.0, 0.585]); ax.set_xlim(0, 24); ax.set_ylim(0, 12.5); ax.axis('off')


def box(x, y, w, h, c, title, lines, fs=18, fsl=11.5):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle='round,pad=0.02,rounding_size=0.25', fc=FILL[c], ec=c, lw=2.6))
    ax.text(x, y + h / 2 - 0.25, title, ha='center', va='top', fontsize=fs, color=c, weight='bold')
    ax.text(x, y + h / 2 - 0.85, '\n'.join(lines), ha='center', va='top', fontsize=fsl, color=INK, linespacing=1.5)


def arrow(p, q, c, dashed=False, rad=0.0, lw=2.6):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle='-|>', mutation_scale=24, color=c, lw=lw, linestyle=(0, (5, 3)) if dashed else '-',
                                 connectionstyle=f'arc3,rad={rad}', shrinkA=2, shrinkB=2))


def panel(x, y, w, c, title, rule, items, note=''):
    lines = [f'{k:3d}번  {t}' for t, k in items]
    body = rule + '\n\n실제로 이 전환을 일으킨 조건 (점수를 정한 조건, 횟수):\n' + '\n'.join(lines) + (f'\n\n{note}' if note else '')
    ax.text(x, y, title, ha='left', va='top', fontsize=13.5, color=c, weight='bold')
    ax.text(x, y - 0.42, body, ha='left', va='top', fontsize=9.6, color=INK, linespacing=1.38,
            bbox=dict(boxstyle='round,pad=0.5', fc='white', ec=c, lw=1.3))


def cats(s, k=3):
    v = cat_n[s]; return ' · '.join(f'{c} {n}' for c, n in v.head(k).items()) + (' …' if len(v) > k else '')


# 상태
box(12, 10.6, 6.2, 2.0, GC, 'Good', [f'점수 85~100 · 카메라 경로 · Request 2', f'이 구간 조건 {band_n.get("Good", 0)}개 (그중 17개는 프레임마다 깎여 85까지)', cats('Good')])
box(12, 6.55, 6.2, 2.0, NC, 'Normal', [f'점수 60~84 · 카메라 경로 · 속도 그대로 · Request 2', f'이 구간 조건 {band_n.get("Normal", 0)}개 (프레임마다 깎여도 60 밑으로 안 감)', cats('Normal')])
box(12, 2.5, 6.2, 2.0, BC, 'Bad', [f'점수 0~59 · GPS 경로로 주행 · Request 0', f'이 구간 조건 {band_n.get("Bad", 0)}개 (깎지 않음 · Bad 는 이 조건이 걸릴 때만)', cats('Bad')])
arrow((12, 12.4), (12, 11.62), INK); ax.text(12.15, 12.15, '시작', fontsize=11)

# 내려감 (왼쪽)
arrow((10.2, 9.58), (10.2, 7.57), NC); ax.text(10.0, 8.6, f'T2\n{cnt.get("T2", 0)}번', ha='right', va='center', fontsize=13, color=NC, weight='bold')
arrow((10.2, 5.53), (10.2, 3.52), BC); ax.text(10.0, 4.55, f'T1\n{t1n}번', ha='right', va='center', fontsize=11.5, color=BC, weight='bold')
arrow((8.88, 10.6), (8.88, 2.5), BC, rad=0.25); ax.text(7.55, 6.55, f'T1\nGood→Bad\n{t1g}번', ha='right', va='center', fontsize=11.5, color=BC, weight='bold')
panel(0.2, 11.9, 6.5, NC, 'T2  Good → Normal  (바로)', '점수 85점 미만 (60점 이상)\n= Normal 조건이 하나라도 걸림\n(Good 조건은 깎여도 85점에서 멈춰서 T2 를 안 일으킴)', top('T2'))
panel(0.2, 5.75, 6.3, BC, 'T1  Good·Normal → Bad  (바로)', '점수 60점 미만 = Bad 조건이 하나라도 걸림\n(Normal 조건은 깎여도 60점에서 멈춰서 T1 을 안 일으킴)', top('T1'),
      'T0: 후처리 출력 2프레임 끊김 → 바로 Bad')

# 올라감 (오른쪽)
arrow((13.8, 7.57), (13.8, 9.58), GC, dashed=True); ax.text(14.0, 8.6, f'T4\n{cnt.get("T4", 0)}번', ha='left', va='center', fontsize=13, color=GC, weight='bold')
arrow((13.8, 3.52), (13.8, 5.53), NC, dashed=True); ax.text(14.0, 4.55, f'T3\n{cnt.get("T3", 0)}번', ha='left', va='center', fontsize=13, color=NC, weight='bold')
arrow((15.12, 2.5), (15.12, 10.6), GC, dashed=True, rad=0.3); ax.text(16.45, 6.55, f'T5\n{cnt.get("T5", 0)}번', ha='left', va='center', fontsize=13, color=GC, weight='bold')
panel(17.6, 11.9, 6.5, GC, 'T4  Normal → Good', '95점 이상이 3프레임 연속 (0.6 s)\n= Normal 조건이 모두 풀리고, 남은 Good 조건도\n   아직 95점 이상 (깎이는 Good 조건은 앞 몇 프레임만)', top('T4', 3))
panel(17.6, 7.85, 6.5, GC, 'T5  Bad → Good (바로)', '95점 이상이 5프레임 연속 (1.0 s)\n= Bad·Normal 조건이 모두 풀림', top('T5', 3))
panel(17.6, 4.25, 6.5, NC, 'T3  Bad → Normal (카메라 복귀)', '80점 이상이 5프레임 연속 (1.0 s), 95점 5연속은 아님\n= Bad 조건은 풀렸지만 깎이는 Good 조건이 95 밑이거나\n   Normal 조건이 남아 있음', top('T3', 3),
      f'→ T3 {cnt.get("T3", 0)}번 중 {int((d[d.전환 == "T3"].신뢰도 >= 85).sum())}번은 점수 85~94\n   (Good 조건 점수지만 95 밑이라 Good 으로 바로는 못 감)')

ax.text(0.2, 12.45, 'v2 점수표(조건별_점수표.csv)로 본 상태기 — 조건이 어느 전환을 일으키나 (RGB 시나리오 162개 · 11,340프레임)', fontsize=15, weight='bold', va='top')
ax.plot([6.9, 7.5], [0.35, 0.35], color=INK, lw=2.4); ax.text(7.6, 0.35, '내려감: 바로 (1프레임)', fontsize=10.5, va='center')
ax.plot([10.6, 11.2], [0.35, 0.35], color=INK, lw=2.4, ls=(0, (5, 3))); ax.text(11.3, 0.35, '올라감: 높은 점수를 연속으로 확인', fontsize=10.5, va='center')
ax.text(15.6, 0.35, 'GPS 는 항상 준비된 것으로 가정 · Normal 은 감속 안 함', fontsize=10.5, va='center', color=MUT)

# ---------- 아래 왼쪽: 깎이는 Good 조건 — 몇 프레임째까지 95점 이상인가
bx = fig.add_axes([0.20, 0.04, 0.30, 0.32])
G = T[(T.판정 == 'Good') & T['프레임마다 점수'].astype(str).str.contains('깎임')].copy()
rows = []
for _, r in G.iterrows():
    m = re.match(r'(\d+)프레임째 (\d+)점 → (\d+)프레임째 (\d+)점', r['프레임마다 점수']); a, s0, b, s1 = map(int, m.groups())
    sc = [s0 - (s0 - s1) * (n - a) / (b - a) for n in range(a, b + 1)]
    rows.append((short(r['조건 (쉬운 말)'], 46), a, b, sum(1 for v in sc if v >= 95), len(sc)))
rows.sort(key=lambda t: (t[4], t[3]))
for i, (nm, a, b, k95, n) in enumerate(rows):
    bx.barh(i, k95, left=a - 0.5, color=GC, height=0.62); bx.barh(i, n - k95, left=a - 0.5 + k95, color='#a8d5b3', height=0.62)
    bx.text(b + 0.7, i, f'{k95}/{n}', va='center', fontsize=8.5, color=INK)
bx.set_yticks(range(len(rows))); bx.set_yticklabels([r[0].replace('\n', ' ') for r in rows], fontsize=8.2)
bx.set_xlabel('몇 프레임째 (1프레임 = 0.2 s)'); bx.set_xlim(0, 17); bx.set_xticks(range(1, 16))
bx.spines[['top', 'right']].set_visible(False)
bx.set_title('프레임마다 깎이는 Good 조건 17개 — 진한 칸 = 95점 이상 (T4·T5 로 올라갈 수 있음)\n연한 칸 = 85~94점 (Good 은 유지하지만 Normal·Bad 에서 Good 으로는 못 올라감)', fontsize=10.5, loc='left')

# ---------- 아래 오른쪽: 실제 예시
cx = fig.add_axes([0.56, 0.12, 0.42, 0.22]); sx = fig.add_axes([0.56, 0.07, 0.42, 0.025], sharex=cx)
g = d[d.sid == 'N10'].reset_index(drop=True); f = np.arange(1, len(g) + 1)
for y, c in ((85, NC), (60, BC), (95, GC), (80, NC)): cx.axhline(y, color=c, lw=1, ls='-' if y in (85, 60) else (0, (5, 3)))
cx.plot(f, g.신뢰도.values, color=INK, lw=2.2)
for k in range(len(g)):
    if g.전환[k]: cx.text(f[k], 103 + 4 * (k % 2), g.전환[k], ha='center', fontsize=9.5, color={'T1': BC, 'T2': NC, 'T3': NC, 'T4': GC, 'T5': GC}[g.전환[k]], weight='bold')
cx.set_ylim(40, 112); cx.set_ylabel('v2 신뢰도'); cx.spines[['top', 'right']].set_visible(False); plt.setp(cx.get_xticklabels(), visible=False)
cx.set_title(f'실제 예시: {g["name"].iloc[0]} — 위 글자 = 일어난 전환 · 선: 85·60 (실선, 내려감) · 95·80 (점선, 올라감)', fontsize=10.5, loc='left')
sx.bar(f, 1, color=[{1: GC, 2: NC, 3: BC}[int(v)] for v in g.판정.values], width=1.0); sx.set_yticks([]); sx.set_xlabel('프레임 (1프레임 = 0.2 s)')
for sp in sx.spines.values(): sp.set_visible(False)
sx.set_ylabel('판정', rotation=0, ha='right', va='center')
cx.legend(handles=[Patch(color=GC, label='Good'), Patch(color=NC, label='Normal'), Patch(color=BC, label='Bad')], loc='lower left', ncol=3, fontsize=9, frameon=False)
fig.savefig(f'{OUT}/상태도_v2.png', dpi=100); print('저장', f'{OUT}/상태도_v2.png')
