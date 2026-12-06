#!/usr/bin/env python3
"""상태기 ver02_4 (확정, 2026-12-04) 상태도 → <실행 폴더>/상태도_ver02_4.png  (ver02 상태도와 같은 모양)
위 Good · 가운데 Normal · 아래 Bad, 내려감 = 왼쪽 실선, 올라감 = 오른쪽 점선, 예외(T0 · HH) = 바깥 곡선, 오른쪽 위 = 신뢰도 계산 규칙
아래 표 1 = 전환 조건 + 원본 RGB 4,506장에서 일어난 횟수"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import numpy as np, pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import lane_state_machine_ver02_4 as M4
P = M4.P4
RUN = os.path.join(ROOT, os.environ.get('RUN', '결과/상태기_ver02/20261203_2339_표준데이터전체_ver02_4'))
FP = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'; fm.fontManager.addfont(FP)
plt.rcParams['font.family'] = fm.FontProperties(fname=FP).get_name(); plt.rcParams['axes.unicode_minus'] = False
GC, NC, BC, INK, MUT = '#2e9e44', '#e09a00', '#e03b3b', '#222', '#666'
FILL = {GC: '#e8f5ec', NC: '#fff4d6', BC: '#fde6e6'}
O = pd.read_csv(os.path.join(RUN, 'data/표준데이터_전체_프레임별_ver02_4.csv'))
st = O.state_py.values; tr = O.transition.fillna('').values; prev = np.r_[1, st[:-1]]
K = lambda t, f=None: int(((tr == t) & (True if f is None else prev == f)).sum())
PCT = {k: (st == k).mean() * 100 for k in (1, 2, 3)}
FIG_W, FIG_H = 18, 16.5
fig = plt.figure(figsize=(FIG_W, FIG_H))
ax = fig.add_axes([0.02, 0.36, 0.96, 0.63]); ax.set_xlim(0, 17); ax.set_ylim(0, 11); ax.axis('off')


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



def label(x, y, code, head, body, c, ha='left'):
    ax.text(x, y, f'{code}  {head}', ha=ha, va='bottom', fontsize=12.5, color=c, weight='bold')
    ax.text(x, y - 0.08, body, ha=ha, va='top', fontsize=10.5, color=INK, linespacing=1.45)


# 상태 상자
box(8, 9.0, 4.6, 1.75, GC, 'Good', ['카메라 경로로 주행 · 정상 속도 · 0x320 Request = 2', f'머무는 경우: 신뢰도 85 이상 · 양쪽 H  (원본 {PCT[1]:.1f}%)'])
box(8, 5.6, 4.6, 1.75, NC, 'Normal', ['카메라 경로로 주행 · 속도 그대로 · 0x320 Request = 2', '머무는 경우: D2 · U2 가 아직', f'한쪽 H 면 신뢰도 60 에 묶여 Bad 로 안 감  (원본 {PCT[2]:.1f}%)'])
ax.add_patch(FancyBboxPatch((8 - 3.4, 0.35), 6.8, 2.65, boxstyle='round,pad=0.02,rounding_size=0.25', fc=FILL[BC], ec=BC, lw=2.4))
ax.text(8, 2.78, 'Bad', ha='center', va='top', fontsize=17, color=BC, weight='bold')
ax.text(8, 2.32, f'카메라 경로 안 씀 · 0x320 Request = 0  (원본 {PCT[3]:.1f}%)\n머무는 경우: 신뢰도 75 이상 5프레임 연속을 아직 못 채움 · 양쪽 H 아님', ha='center', va='top', fontsize=10.5, color=INK, linespacing=1.45)
ax.add_patch(FancyBboxPatch((8 - 2.2, 0.62), 4.4, 0.95, boxstyle='round,pad=0.02,rounding_size=0.15', fc='white', ec=BC, lw=1.4))
ax.text(8, 1.25, 'GPS 경로로 주행', ha='center', va='center', fontsize=12.5, color=BC, weight='bold')
ax.text(8, 0.86, 'GPS 는 항상 준비된 것으로 가정', ha='center', va='center', fontsize=9.5, color=MUT)
arrow((8, 10.85), (8, 9.87), INK); ax.text(8.15, 10.55, '시작 (신뢰도 100)', fontsize=11, color=INK, va='center')

# 내려감 (왼쪽 실선)
arrow((6.4, 8.13), (6.4, 6.47), NC)
label(6.2, 7.65, 'D1', '85 미만 2프레임', f'연속 (0.4 s)\n85 이상이면 0부터\n원본 {K("D1")}번', NC, ha='right')
arrow((6.4, 4.73), (6.4, 3.0), BC)
label(6.2, 4.35, 'D2', '60 미만 3프레임', f'연속 (0.6 s)\nNormal 3프레임 뒤\n한쪽 H 면 안 일어남\n원본 {K("D2")}번', BC, ha='right')
# T0 (왼쪽 바깥 곡선)
arrow((5.7, 8.7), (4.6, 1.7), BC, rad=0.62)
label(0.15, 6.9, 'T0', '결과 2프레임', f'연속 안 옴\n→ 바로 Bad\n(안전장치)\n원본 {K("T0")}번\n\n신뢰도로는\nGood → Bad\n바로 없음\n(D1 → D2)', BC, ha='left')

# 올라감 (오른쪽 점선)
arrow((9.6, 3.0), (9.6, 4.73), NC, dashed=True)
label(9.75, 4.35, 'U1', '75 이상이', f'5프레임 연속 (1.0 s)\n75 밑이면 0부터 다시\n원본 {K("U1")}번', NC)
arrow((9.6, 6.47), (9.6, 8.13), GC, dashed=True)
label(9.75, 7.75, 'U2', '95 이상이', f'5프레임 연속 (1.0 s)\n95 밑이면 0부터 다시\n원본 {K("U2")}번', GC)
# HH (오른쪽 바깥 곡선 2개)
ax.plot([10.32, 12.22], [5.6, 5.6], color=GC, lw=2.4); ax.text(11.3, 5.68, 'Normal 에서도', fontsize=9.5, color=GC, ha='center', va='bottom')
arrow((11.42, 1.9), (10.32, 9.0), GC, rad=0.42)
label(13.0, 6.4, 'HH', '양쪽 H (왼쪽·오른쪽 모두', f'카메라가 직접 본 차선)\n→ 신뢰도 100 · 바로 Good\nNormal 에서 {K("HH", 2)}번 · Bad 에서 {K("HH", 3)}번\n(Bad → Good 은 HH 일 때만 바로)', GC)

# 범례 + 신뢰도 규칙
ax.text(0.2, 10.75, '상태기 ver02_4 (확정) · 1프레임 = 0.2 s', fontsize=12.5, weight='bold', color=INK, va='top')
ax.plot([0.25, 0.85], [10.3, 10.3], color=INK, lw=2.2); ax.text(0.95, 10.3, '내려감: 한 칸씩, 연속 확인', fontsize=10.5, va='center')
ax.plot([0.25, 0.85], [9.9, 9.9], color=INK, lw=2.2, ls=(0, (5, 3))); ax.text(0.95, 9.9, '올라감: 더 높은 신뢰도를 5프레임 연속 확인', fontsize=10.5, va='center')
ax.add_patch(FancyBboxPatch((12.0, 7.95), 4.9, 2.5, boxstyle='round,pad=0.02,rounding_size=0.15', fc='#f4f4f4', ec='#888', lw=1.2))
ax.text(12.15, 10.32, '신뢰도 (상태기가 보는 값) 정하는 법', fontsize=11.5, weight='bold', va='top')
ax.text(12.15, 9.9, '입력: 조건 점수 · 좌우 차선 종류 · 경로 상태 · 결과 옴\n1. 양쪽 H → 100 (Good)\n2. 한쪽만 H · 경로 있음 → 하한 60\n3. 그 밖: 조건 점수를 따라감\n    내려갈 때 1프레임 1점씩 · 올라갈 때 5점씩\n    조건 점수 100 이면 바로 100\n조건 점수 = 걸린 조건 중 가장 낮은 점수',
        fontsize=10.2, va='top', linespacing=1.4)

rows = [
 [dict(t='D1', col=NC), 'Good → Normal', '신뢰도 85 미만이 2프레임 연속', '0.4 s', '중간에 85 이상이면 0부터 다시. 신뢰도는 1프레임 1점씩 내려가므로 100 에서 85 밑까지 16프레임(3.2 s) 넘게 걸림', f'{K("D1")}번'],
 [dict(t='D2', col=BC), 'Normal → Bad', '신뢰도 60 미만이 3프레임 연속\n그리고 Normal 에 3프레임 넘게 머묾', '0.6 s', '한쪽만 H 이고 경로 있으면 신뢰도 하한 60 → 일어나지 않음', f'{K("D2")}번'],
 [dict(t='U1', col=NC), 'Bad → Normal\n(카메라 복귀)', '신뢰도 75 이상이 5프레임 연속', '1.0 s', '중간에 75 밑이면 0부터 다시. 신뢰도는 1프레임 5점씩 올라감 (조건 점수 100 이면 바로 100)', f'{K("U1")}번'],
 [dict(t='U2', col=GC), 'Normal → Good', '신뢰도 95 이상이 5프레임 연속', '1.0 s', '중간에 95 밑이면 0부터 다시', f'{K("U2")}번'],
 [dict(t='HH', col=GC), 'Normal → Good\nBad → Good', '왼쪽·오른쪽 모두 H (카메라가 직접 본 차선)', '바로 (0.2 s)', '신뢰도 100. 조건 점수와 상관없음. Bad 에서 Good 으로 바로 가는 길은 이것뿐',
  f'{K("HH")}번\n(Normal {K("HH", 2)} · Bad {K("HH", 3)})'],
 [dict(t='T0', col=BC), 'Good → Bad\nNormal → Bad', '후처리 결과가 2프레임 연속(전혀) 안 옴', '0.4 s', '1프레임만 빠지면 상태 그대로. 안전장치. Good 에서 바로 Bad 로 가는 길은 이것뿐', f'{K("T0")}번\n(데이터에 끊김 없음)'],
]
table(fig, [0.04, 0.0, 0.92, 0.335], '표 1. 전환 조건 — 상태기 ver02_4 (확정)',
      ['전환', '어디서 → 어디로', '조건', '걸리는 시간', '연속이 끊기면 · 예외', '실제 횟수 *'],
      [0.55, 1.45, 2.6, 1.1, 4.6, 1.3], rows, fs=10.5,
      note='* 표준 데이터 RGB 원본 2502~7007 (4,506장, 변형 시나리오 없음) · 기존 후처리 실차 설정 (카메라 1.1 m · 후보정 판정 + C0 튐 거절 3프레임) · ver02 점수표\n'
           '  조건 전체: 상태별_조건_ver02_4.csv · 코드: state_machine_ver02/lane_state_machine_ver02_4.py · MATLAB lane_frame_viewer_ver02_4 · lane_video_ver02_4')
out = os.path.join(RUN, '상태도_ver02_4.png'); fig.savefig(out, dpi=110, bbox_inches='tight', facecolor='white'); print(out)
