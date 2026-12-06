#!/usr/bin/env python3
"""상태기 ver02 상태도 (ver01 state_machine/draw_state_machine.py 와 같은 모양, ver02 값) → 결과/상태기_ver02/상태도_ver02.png
ver01 에서 바뀐 것: T3 80 → 75점 · Good → Bad 직접 화살표는 T0 만 (T1 은 첫 프레임에 T2 로 Normal 을 거침) · 표 1 에 실제 횟수 (RGB 시나리오 실차 설정)
표 2 = 결과/상태기_ver02/상태별_경우와_조건표_ver02.png (ver02 점수표: 한쪽 실측 시간 제한 없음 · L/L 1~2프레임 Normal · 경로 유지 1~5프레임 75점 · 차로 폭 실측 기준)
--- 아래는 ver01 설명 ---
상태도 다시 그리기 → 결과/상태기_ver01/20261203_1457_상태기_규칙/상태도.png
위: 상태도 (위 Good · 가운데 Normal · 아래 Bad, 내려감 = 왼쪽 실선, 올라감 = 오른쪽 점선, 머무는 조건 = 오른쪽 끝)
아래: 표 1 전환 조건 (T1~T5·T0)
따로: 결과/상태기_ver01/20261203_1457_상태기_규칙/상태별_경우와_조건표.png = 표 2 Good·Normal·Bad 에 해당하는 경우와 조건 (v1 점수표)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import pandas as pd, lane_state_machine_ver02 as M2
P = M2.P02
class SM:   # ver01 코드의 이름 그대로 ver02 값
    GOOD_DOWN, BAD_DOWN, BAD_DOWN_N, BAD_UP, BAD_UP_N, GOOD_UP, GOOD_UP_N, DIRECT_UP, DIRECT_UP_N, MISS_N = (P['G_DN'], P['B_DN'], P['B_DN_N'], P['B_UP'], P['B_UP_N'], P['G_UP'], P['G_UP_N'], P['D_UP'], P['D_UP_N'], P['MISS_N'])
FP = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'; fm.fontManager.addfont(FP)
plt.rcParams['font.family'] = fm.FontProperties(fname=FP).get_name(); plt.rcParams['axes.unicode_minus'] = False
GC, NC, BC, INK, MUT = '#2e9e44', '#e09a00', '#e03b3b', '#222', '#666'
FILL = {GC: '#e8f5ec', NC: '#fff4d6', BC: '#fde6e6'}

RUNF = os.path.join(ROOT, '결과/상태기_ver02/20261203_2200_전환기준_후보비교_RGB실차설정/data/RGB시나리오_프레임별_ver02.csv')
_F = pd.read_csv(RUNF); _prev = _F.groupby('sid').state.shift(1)
CNT = {t: int((_F.transition == t).sum()) for t in ('T0', 'T1', 'T2', 'T3', 'T4', 'T5')}
CNT_T1G = int(((_F.transition == 'T1') & (_prev == 1)).sum()); CNT_T1N = int(((_F.transition == 'T1') & (_prev == 2)).sum())
FIG_W, FIG_H = 18, 16.5
fig = plt.figure(figsize=(FIG_W, FIG_H))
ax = fig.add_axes([0.02, 0.34, 0.96, 0.65]); ax.set_xlim(0, 17); ax.set_ylim(0, 11); ax.axis('off')


def box(x, y, w, h, c, title, lines, fs=17):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle='round,pad=0.02,rounding_size=0.25', fc=FILL.get(c, '#f6f6f6'), ec=c, lw=2.4))
    ax.text(x, y + h / 2 - 0.32, title, ha='center', va='top', fontsize=fs, color=c, weight='bold')
    ax.text(x, y + h / 2 - 0.95, '\n'.join(lines), ha='center', va='top', fontsize=11.5, color=INK, linespacing=1.5)


def arrow(p, q, c, dashed=False, rad=0.0, lw=2.4):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle='-|>', mutation_scale=22, color=c, lw=lw, linestyle=(0, (5, 3)) if dashed else '-',
                                 connectionstyle=f'arc3,rad={rad}', shrinkA=2, shrinkB=2))


def label(x, y, code, head, body, c, ha='left'):
    ax.text(x, y, f'{code}  {head}', ha=ha, va='bottom', fontsize=12.5, color=c, weight='bold')
    ax.text(x, y - 0.08, body, ha=ha, va='top', fontsize=10.5, color=INK, linespacing=1.45)


# 상태 상자
box(8, 9.0, 4.6, 1.75, GC, 'Good', ['카메라 경로로 주행 · 정상 속도 · 0x320 Request = 2', '머무는 경우: 85점 이상'])
box(8, 5.6, 4.6, 1.75, NC, 'Normal', ['카메라 경로로 주행 · 속도 그대로 · 0x320 Request = 2', '머무는 경우: T1 · T4 가 아직 (60점 미만 1프레임도 여기 머묾)', '(95점 이상 연속 횟수를 세는 중)'])
ax.add_patch(FancyBboxPatch((8 - 3.4, 0.35), 6.8, 2.65, boxstyle='round,pad=0.02,rounding_size=0.25', fc=FILL[BC], ec=BC, lw=2.4))
ax.text(8, 2.78, 'Bad', ha='center', va='top', fontsize=17, color=BC, weight='bold')
ax.text(8, 2.32, '카메라 경로 안 씀 · 0x320 Request = 0\n머무는 경우: T3 · T5 가 아직 (75점 이상 · 95점 이상 연속 횟수를 따로 셈)', ha='center', va='top', fontsize=10.5, color=INK, linespacing=1.45)
ax.add_patch(FancyBboxPatch((8 - 2.2, 0.62), 4.4, 0.95, boxstyle='round,pad=0.02,rounding_size=0.15', fc='white', ec=BC, lw=1.4))
ax.text(8, 1.25, 'GPS 경로로 주행', ha='center', va='center', fontsize=12.5, color=BC, weight='bold')
ax.text(8, 0.86, 'GPS 는 항상 준비된 것으로 가정', ha='center', va='center', fontsize=9.5, color=MUT)

# 시작
arrow((8, 10.85), (8, 9.87), INK); ax.text(8.15, 10.55, '시작', fontsize=11, color=INK, va='center')

# 내려감 (왼쪽, 실선, 즉시)
arrow((6.4, 8.13), (6.4, 6.47), NC)
label(6.2, 7.65, 'T2', '85점 미만', '1프레임만 나와도 바로\n(연속 필요 없음)\n60점 미만 1프레임도 여기로', NC, ha='right')
arrow((6.4, 4.73), (6.4, 3.0), BC)
label(6.2, 4.35, 'T1', '60점 미만 2프레임 연속', '(0.4 s) · 1프레임만이면 Bad 아님\n결과는 왔는데 차선 신뢰도가 나쁨\nGood 에서 떨어질 때도 이 길', BC, ha='right')
ax.text(6.2, 3.45, 'T0  후처리 결과가\n      2프레임 연속(전혀) 안 옴', ha='right', va='top', fontsize=10.5, color=BC, linespacing=1.4)
arrow((5.7, 9.0), (4.6, 2.0), BC, rad=0.42)
label(1.3, 6.9, 'T0', '후처리 결과가 2프레임', '연속(전혀) 안 옴 → 바로 Bad\n\nT1 은 이 길로 가지 않음:\n60점 미만 첫 프레임에 T2 로\nNormal 이 먼저 되고, 둘째 프레임에\nNormal → Bad (가운데 T1)', BC, ha='left')

# 올라감 (오른쪽, 점선, 연속 확인)
arrow((9.6, 3.0), (9.6, 4.73), NC, dashed=True)
label(9.75, 4.35, 'T3', '75점 이상이', '5프레임 연속 (1.0 s)\n→ 카메라로 돌아옴\n75점 밑이면 0부터 다시\n(ver01 80점 → ver02 75점)', NC)
arrow((9.6, 6.47), (9.6, 8.13), GC, dashed=True)
label(9.75, 7.75, 'T4', '95점 이상이', '3프레임 연속 (0.6 s)\n95점 밑이면 0부터 다시', GC)

# T5: Bad → Good 바로 (오른쪽 바깥 곡선)
arrow((11.42, 1.9), (10.32, 9.0), GC, dashed=True, rad=0.42)
label(14.0, 6.0, 'T5', '95점 이상이 5프레임 연속', '(1.0 s) → Normal 을 거치지 않고\n바로 Good\n95점 밑이면 0부터 다시\nT3 와 같은 프레임이면 T5 가 먼저', GC)

# 범례
ax.text(0.2, 10.75, '상태기 ver02 · 매 프레임(0.2 s) 입력: 신뢰도 점수 0~100 · 후처리 결과가 왔는지   (GPS 는 항상 준비된 것으로 가정)', fontsize=11.5, color=INK, va='top')
ax.plot([0.25, 0.85], [10.3, 10.3], color=INK, lw=2.2); ax.text(0.95, 10.3, '내려감: 바로 (1프레임) · Bad 만 60점 미만 2프레임 연속', fontsize=10.5, va='center')
ax.plot([0.25, 0.85], [9.9, 9.9], color=INK, lw=2.2, ls=(0, (5, 3))); ax.text(0.95, 9.9, '올라감: 더 높은 점수를 연속으로 확인해야', fontsize=10.5, va='center')

# ---------------- 아래: 표 1 (전환 조건) · 표 2 는 따로 (상태별_경우와_조건표.png)
import textwrap, pandas as pd


def wlen(t):  # 글자 폭 (한글 1, 영문·숫자 0.55)
    return sum(1 if ord(ch) > 0x2000 else 0.55 for ch in t)


def wrap(t, width):
    out = []
    for line in str(t).split('\n'):
        cur = ''
        for w in line.split(' '):
            cand = (cur + ' ' + w).strip()
            if wlen(cand) > width and cur: out.append(cur); cur = w
            else: cur = cand
        out.append(cur)
    return out


def table(F, rect, title, cols, widths, rows, fs=10.2, head_fill=None, first_col_bold=True, note=''):
    """rect = figure 좌표 [x, y, w, h] · widths = 열 너비 비율 · rows = [[셀, …], …] (셀이 dict 면 {'t':글, 'fc':배경})"""
    FW, FH = F.get_size_inches(); W_in = rect[2] * FW; tx = F.add_axes(rect); tx.axis('off')
    cw = [w / sum(widths) * W_in for w in widths]; x0 = np.r_[0, np.cumsum(cw)]
    char_in = fs / 72 * 1.02; lh = fs / 72 * 1.45
    allrows = [[dict(t=c, fc=(head_fill or {}).get(i, '#eeeeee'), bold=True) for i, c in enumerate(cols)]] + \
              [[c if isinstance(c, dict) else dict(t=c) for c in r] for r in rows]
    wrapped = [[wrap(c['t'], max(4, (cw[i] - 0.16) / char_in)) for i, c in enumerate(r)] for r in allrows]
    hs = [max(len(x) for x in r) * lh + 0.16 for r in wrapped]
    H_in = sum(hs); tx.set_xlim(0, W_in); tx.set_ylim(H_in, 0)
    tx.set_position([rect[0], rect[1] + rect[3] - H_in / FH, rect[2], H_in / FH])   # 위쪽에 붙이고 높이 = 내용
    y = 0
    for ri, (r, wr) in enumerate(zip(allrows, wrapped)):
        for ci, (c, lines) in enumerate(zip(r, wr)):
            tx.add_patch(plt.Rectangle((x0[ci], y), cw[ci], hs[ri], fc=c.get('fc', 'white'), ec='#9a9a9a', lw=0.8))
            bold = c.get('bold') or (first_col_bold and ci == 0)
            tx.text(x0[ci] + 0.08, y + 0.09, '\n'.join(lines), ha='left', va='top', fontsize=fs, color=c.get('col', INK),
                    weight='bold' if bold else 'normal', linespacing=1.45)
        y += hs[ri]
    tx.set_title(title, loc='left', fontsize=13, weight='bold', pad=8)
    if note: tx.text(0, H_in + 0.12, note, ha='left', va='top', fontsize=9.5, color=MUT, linespacing=1.45)
    return H_in


c = lambda k: f'{cnt[k]}번' if k in cnt else '-'
GF, NF, BF = FILL[GC], FILL[NC], FILL[BC]

T1rows = [
 [dict(t='T1', col=BC), 'Normal → Bad\n(Good 에서도 첫 프레임에\nNormal 을 거쳐 옴)',
  f'신뢰도 {SM.BAD_DOWN}점 미만이 {SM.BAD_DOWN_N}프레임 연속\n(후처리 결과는 나왔는데 차선의 신뢰도가 나쁨)',
  '0.4 s (2번째 프레임에 Bad)',
  '60점 미만 1프레임만이면 Bad 아님 (0점이어도). Good 이면 T2 로 Normal, Normal 이면 Normal 그대로', f'{CNT["T1"]}번\n(Good 에서 1프레임 만에 {CNT_T1G}번)'],
 [dict(t='T2', col=NC), 'Good → Normal', f'신뢰도 {SM.GOOD_DOWN}점 미만이 1프레임이라도 나옴\n(연속으로 나올 필요 없음. 2프레임 이상 이어져도 똑같이 Normal)', '0.2 s (1프레임째에 Normal)',
  '85점 미만 1프레임이면 그 프레임에 바로 Normal. 60점 미만 1프레임도 여기로 (2프레임째도 60점 미만이면 T1 으로 Bad)', f'{CNT["T2"]}번'],
 [dict(t='T3', col=NC), 'Bad → Normal\n(카메라 복귀)', f'신뢰도 {SM.BAD_UP}점 이상이 {SM.BAD_UP_N}프레임 연속', '1.0 s',
  '중간에 75점 밑이면 0부터 다시 셈. 같은 프레임에 T5 도 맞으면 T5 가 먼저. ver01 80점 → 75점 (ver02 에서 한쪽 실측·폭 조금 벗어남이 75~80점 Normal 이라, 80점이면 Bad 에서 못 돌아옴)', f'{CNT["T3"]}번'],
 [dict(t='T4', col=GC), 'Normal → Good', f'신뢰도 {SM.GOOD_UP}점 이상이 {SM.GOOD_UP_N}프레임 연속', '0.6 s',
  '중간에 95점 밑이면 (60점 미만 1프레임 포함) 0부터 다시 셈', f'{CNT["T4"]}번'],
 [dict(t='T5', col=GC), 'Bad → Good\n(Normal 건너뜀)', f'신뢰도 {SM.DIRECT_UP}점 이상이 {SM.DIRECT_UP_N}프레임 연속', '1.0 s',
  '95점 이상이 나올 때마다 1, 2, 3, 4, 5 로 세다가, 중간에 한 번이라도 95점 밑이 나오면 그때까지 센 횟수를 버리고 0 으로 돌아감 → 다음 95점부터 다시 1 로 셈.', f'{CNT["T5"]}번'],
 [dict(t='T0', col=BC), 'Good → Bad\nNormal → Bad', f'후처리 결과가 {SM.MISS_N}프레임 연속(전혀) 안 옴', '0.4 s',
  '1프레임만 빠지면 상태 그대로. 안전장치. Good 에서 바로 Bad 로 가는 길은 이것뿐', f'{CNT["T0"]}번\n(데이터에 끊김 없음)'],
]

S = lambda *x: '\n'.join(x)
T2rows = [
 ['신뢰도 점수', dict(t='85~100점', fc=GF), dict(t='60~84점', fc=NF), dict(t='0~59점', fc=BF)],
 ['차 동작', dict(t='카메라 경로 · 정상 속도\n0x320 Request = 2', fc=GF), dict(t='카메라 경로 · 속도 그대로\nRequest = 2 · "지켜보는 상태"', fc=NF),
  dict(t='GPS 경로로 주행 (GPS 는 항상 준비로 가정)\nRequest = 0', fc=BF)],
 ['상태기에서', dict(t='들어옴: T4 · T5\n머묾: 85점 이상', fc=GF), dict(t='들어옴: T2 · T3\n머묾: T1 · T4 아직 (60점 미만 1프레임도 머묾)', fc=NF),
  dict(t='들어옴: T1 (Normal 에서) · T0\n머묾: T3 (75점 5프레임) · T5 아직', fc=BF)],
 ['좌우 차선 종류 · 이어진 프레임',
  S('양쪽 H 계속', 'H + L 1~2프레임째', 'H + V_H(점수 10) 1프레임째'),
  S('H + L 3~5프레임째', '[ver02] H + V_H(점수 10) 2프레임째~ 계속 (80점, 시간 제한 없음)', '[ver02] H + V_H(점수 6~9) 바로~ 계속 (75점, 시간 제한 없음)', 'H + V_H(점수 6 미만) 1프레임째',
    'H + V_L · H + X 1~2프레임째 (*: 한쪽)', '[ver02] 양쪽 L 1~2프레임째 (75점)', 'L + V_L · L + X · 양쪽 V_L 1프레임째', '[ver02] 이전 경로 유지(경로 상태 2) 1~5프레임째 (75점)'),
  S('H + L 6프레임째~', 'H + V_H(점수 6 미만) 2프레임째~', '(ver01 의 H + V_H 점수 10 11프레임째~ · 6~9 6프레임째~ 는 ver02 에서 Normal)',
    'H + V_L · H + X 3프레임째~', '양쪽 L 3프레임째~', 'L + V_L · L + X · 양쪽 V_L 2프레임째~', 'V_L + X · 양쪽 X 바로',
    '이전 경로 유지 6프레임째~', '경로 없음(상태 0) · 직진으로 대체(상태 3) 바로')],
 ['차선 확신도 (한쪽)', S('0.25 이상', '0.15~0.25 1프레임째'), S('0.15~0.25 2~10프레임째 *', '0.10~0.15 1~10프레임째 *'),
  S('0.15~0.25 · 0.10~0.15 11프레임째~', '0.10 미만 2프레임째~')],
 ['차선 보이는 길이 (한쪽)', S('3.0 m 이상', '2.0~3.0 m 1프레임째'), S('2.0~3.0 m 2~10프레임째 *', '1.0~2.0 m 1~10프레임째 *'),
  S('2.0~3.0 m · 1.0~2.0 m 11프레임째~', '1.0 m 미만 바로')],
 ['차선 보이기 시작하는 거리 (한쪽)', S('4.0 m 미만', '4.0~4.5 m 1프레임째'), S('4.0~5.0 m · 5.0 m 이상 1~10프레임째 *'), S('4.0~5.0 m · 5.0 m 이상 11프레임째~')],
 ['차선 흔들림 (한쪽)', S('0.06 m 미만', '0.06~0.10 m 1프레임째'), S('0.06~0.15 m 2~3프레임째 *', '0.15~0.30 m 1프레임째'),
  S('0.06~0.15 m 4프레임째~', '0.15~0.30 m 2프레임째~', '0.30 m 이상 바로')],
 ['[ver02] 차로 폭 (실측 H/H 중앙 3.65 m 기준)', S('3.3~4.3 m', '3.0~3.3 m · 4.3~4.8 m 1프레임째'), S('3.0~3.3 m · 4.3~4.8 m 2프레임째~ 계속 (75점, 시간 제한 없음)', '3.0 m 미만 · 4.8 m 이상 1~2프레임째'),
  S('3.0 m 미만 · 4.8 m 이상 3프레임째~')],
 ['차로 폭 변화', S('0.2 m 미만', '0.2~0.3 m 1프레임째'), S('0.2~0.4 m 1~5프레임째 *'), S('0.2~0.4 m 6프레임째~', '0.4 m 이상 2프레임째~')],
 ['좌우 평행 (방향 차이 · 휘어짐 차이)', S('방향 차이 0.08 미만', '(0.08~0.12 는 1프레임째)', '휘어짐 차이 0.01 미만'),
  S('방향 차이 0.08~0.15 1~15프레임째 *', '휘어짐 차이 0.01~0.03 1~5프레임째'),
  S('방향 차이 0.08~0.15 16프레임째~', '방향 차이 0.15 이상 2프레임째~', '휘어짐 차이 0.03 이상 2프레임째~')],
 ['경로 모양', S('흔들림 0.06 m 미만 (0.06~0.10 는 1프레임째)', '옆 거리 0.5 m 미만', '방향 0.15 미만', '휘어짐 0.10 미만 (0.10~0.15 는 1프레임째)'),
  S('흔들림 0.06~0.15 m 1~3프레임째 *', '옆 거리 0.5~1.0 m 1~2프레임째', '방향 0.15~0.30 1~10프레임째 *', '휘어짐 0.10~0.25 1프레임째'),
  S('흔들림 0.06~0.15 m 4프레임째~ · 0.15 m 이상 2프레임째~', '옆 거리 0.5~1.0 m 3프레임째~ · 1.0 m 이상 2프레임째~',
    '방향 0.15~0.30 11프레임째~ · 0.30 이상 2프레임째~', '휘어짐 0.10~0.25 2프레임째~ · 0.25 이상 바로')],
 ['선 개수', S('남는 선 0개'), S('남는 선 1개 1~10프레임째 *', '남는 선 2개 1프레임째'),
  S('남는 선 1개 11프레임째~', '남는 선 2개 · 3개 이상 2프레임째~', '찾은 선 0개 2프레임째~')],
 ['후처리 제한 표시', S('경로 속도 제한 안 걸림', '경로 시작점 제한 안 걸림 (걸려도 1프레임째는 Good)'),
  S('경로 속도 제한 1프레임째', '경로 시작점 제한 1~3프레임째 *'), S('경로 속도 제한 2프레임째~', '경로 시작점 제한 4프레임째~')],
]

h1 = table(fig, [0.04, 0.0, 0.92, 0.315], '표 1. 전환 조건 (T1 ~ T5 · T0) — ver02',
           ['전환', '어디서 → 어디로', '조건', '걸리는 시간', '연속이 끊기면 · 예외', '실제 횟수 *'],
           [0.55, 1.55, 2.6, 1.4, 4.4, 1.15], T1rows, fs=10.5,
           note='* RGB 시나리오 162개 11,340장, 실차 설정 (카메라 1.1 m · 후보정 판정 + C0 튐 거절 3프레임) · ver02 점수표 · 결과/상태기_ver02/20261203_2200_전환기준_후보비교_RGB실차설정')
note = ('읽는 법: 매 프레임 걸린 조건 중 가장 낮은 점수가 그 프레임의 신뢰도 점수 → 상태기(상태도.png 의 표 1)가 Good · Normal · Bad 를 정함.  '
        '"n~m프레임째" = 그 상태가 이어진 몇 번째 프레임인지 (1프레임 = 0.2 s), "n프레임째~" = n프레임째부터 계속, "바로" = 1프레임째부터.\n'
        '차선 이름: H = 카메라가 직접 본 차선 · L = 앞 프레임으로 예측만 한 차선 · V_H = 반대쪽 차선을 폭만큼 옮긴 가상 차선 (점수 = 그 차선 점수 0~10) · '
        'V_L = 예측 차선을 옮긴 가상 차선 · X = 없음.  "(한쪽)" = 왼쪽이든 오른쪽이든 하나라도.\n'
        '* = 점수표에서 85~89점인 Normal 조건: 이미 Good 이면 Good 을 깨지 않지만, Normal · Bad 에서 Good 으로 올라가지는 못함 (95점 필요).  '
        '[ver02] = ver01 에서 바뀐 것.  근거: 결과/상태기_ver02/20261203_2200_전환기준_후보비교_RGB실차설정/상태별_조건_ver02.csv')
fig2 = plt.figure(figsize=(FIG_W, 20))
table(fig2, [0.04, 0.0, 0.92, 0.97], '표 2. Good · Normal · Bad 에 해당하는 경우와 조건 — ver02',
      ['분류', 'Good', 'Normal', 'Bad'], [1.25, 2.6, 3.2, 3.6], T2rows, fs=10.2,
      head_fill={1: GF, 2: NF, 3: BF}, note=note)
fig2.savefig(os.path.join(ROOT, '결과/상태기_ver02/상태별_경우와_조건표_ver02.png'), dpi=110, bbox_inches='tight', pad_inches=0.3)
fig.savefig(os.path.join(ROOT, '결과/상태기_ver02/상태도_ver02.png'), dpi=110, bbox_inches='tight', pad_inches=0.3)
print('저장')
