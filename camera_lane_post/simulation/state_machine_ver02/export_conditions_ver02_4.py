#!/usr/bin/env python3
"""상태기 ver02_4 (확정, 2026-12-04) 의 Good · Normal · Bad 조건 정리 → <실행 폴더>/상태별_조건_ver02_4.csv
행 구분
  신뢰도 규칙 : 매 프레임 신뢰도를 어떻게 정하는지 (H/H · 한쪽 H 하한 · 1점씩 하락 · 5점씩 상승 · 100점이면 바로 100)
  요약 · 들어옴 · 머묾 · 나감 : 상태별 전환 규칙 + 원본 RGB 4,506장에서 일어난 횟수
  점수 조건 : 조건 점수를 정하는 조건 (가장 낮은 점수 조건 = 그 프레임 조건 점수), 점수 수준 + 원본에서 그 조건이 점수를 정한 프레임 수와 그때 실제 상태
실행: ~/Desktop/차선신뢰도_시뮬레이션_20261202 에서 <.venv python> state_machine_ver02/export_conditions_ver02_4.py"""
import os, sys, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); os.chdir(ROOT); sys.path.insert(0, HERE)
import lane_state_machine_ver02_4 as M4
P = M4.P4
RUN = os.path.join(ROOT, os.environ.get('RUN', '결과/상태기_ver02/20261203_2339_표준데이터전체_ver02_4'))
O = pd.read_csv(os.path.join(RUN, 'data/표준데이터_전체_프레임별_ver02_4.csv'))
C = pd.read_csv('결과/상태기_ver02/20261203_2200_전환기준_후보비교_RGB실차설정/상태별_조건_ver02.csv')
st = O.state_py.values; tr = O.transition.fillna('').values; prev = np.r_[1, st[:-1]]; N = len(O)
hh = ((O.status_l == 1) & (O.status_r == 1)).values; oneh = (((O.status_l == 1) ^ (O.status_r == 1)) & (O.path_state != 0)).values
n = lambda m: int(np.sum(m))
cnt = lambda t, frm=None: n((tr == t) & (True if frm is None else prev == frm))
pct = lambda s: f'{(st == s).mean() * 100:.1f}% ({n(st == s)}장)'
rows = []
def R(상태, 구분, 전환, 조건, 횟수='', 비고=''):
    rows.append(dict(상태=상태, 구분=구분, 전환=전환, 분류='', 조건=조건, 조건점수='', 조건점수_수준='', 원본_횟수_또는_프레임=횟수,
                     그때_Good='', 그때_Normal='', 그때_Bad='', 비고=비고))
# ---- 신뢰도 규칙
R('전체', '신뢰도 규칙', '', '조건 점수 = 그 프레임에 걸린 점수 조건 중 가장 낮은 점수 (0~100, 아래 "점수 조건" 행)', N)
R('전체', '신뢰도 규칙', '', '양쪽 H (왼쪽·오른쪽 모두 카메라가 직접 본 차선) → 신뢰도 100 · 상태 Good (어느 상태에서든 바로, 전환 HH)', n(hh), '조건 점수와 상관없음')
R('전체', '신뢰도 규칙', '', f'한쪽만 H 이고 경로 있음 (경로 상태 ≠ 0) → 신뢰도 하한 {P["ONE_H_FLOOR"]} (60 밑으로 안 내려감 → 이 프레임에서는 Normal → Bad 가 안 일어남)', n(oneh),
  '이미 Bad 이면 신뢰도 60 부터 올라가고 U1(75 이상 5프레임) 을 채워야 Normal')
R('전체', '신뢰도 규칙', '', f'그 밖: 신뢰도가 조건 점수를 따라감 · 내려갈 때 1프레임에 {P["DN_RATE"]}점씩 · 올라갈 때 1프레임에 {P["UP_RATE"]}점씩 · 조건 점수 100 이면 바로 100',
  N - n(hh) - n(oneh), '한 번에 하한까지 떨어지지 않음 (원본 한 프레임 최대 하락 %.0f점)' % max(0, -np.diff(O.score.values).min()))
R('전체', '신뢰도 규칙', '', f'후처리 결과가 안 옴 → 신뢰도 그대로, {P["MISS_N"]}프레임 연속이면 T0 (바로 Bad)', n(O.valid == 0))
R('전체', '신뢰도 규칙', '', '상태는 한 칸씩 (Good ↔ Normal ↔ Bad). 예외: HH (Normal·Bad → Good 바로) · T0 (Good·Normal → Bad 바로). 1프레임 = 0.2 s, 시작 상태 Good')
# ---- 상태별
D1 = f'D1 Good → Normal'; D2 = 'D2 Normal → Bad'; U1 = 'U1 Bad → Normal'; U2 = 'U2 Normal → Good'
d1 = f'신뢰도 {P["G_DN"]} 미만이 {P["G_DN_N"]}프레임 연속 (0.4 s)'
d2 = f'신뢰도 {P["B_DN"]} 미만이 {P["B_DN_N"]}프레임 연속 (0.6 s), 그리고 Normal 에 {P["MIN_NORMAL"]}프레임 넘게 머문 뒤'
u1 = f'신뢰도 {P["B_UP"]} 이상이 {P["B_UP_N"]}프레임 연속 (1.0 s), 중간에 75 밑이면 0부터 다시'
u2 = f'신뢰도 {P["G_UP"]} 이상이 {P["G_UP_N"]}프레임 연속 (1.0 s), 중간에 95 밑이면 0부터 다시'
t0 = f'후처리 결과가 {P["MISS_N"]}프레임 연속 안 옴'
R('Good', '요약', '', f'원본 RGB 4,506장 중 {pct(1)} · 카메라 경로 · 정상 속도 · 0x320 Request = 2')
R('Good', '들어옴', U2, u2, cnt('U2'))
R('Good', '들어옴', 'HH Normal·Bad → Good', '양쪽 H', f'{cnt("HH")} (Normal 에서 {cnt("HH", 2)} · Bad 에서 {cnt("HH", 3)})')
R('Good', '머묾', '', f'신뢰도 85 이상, 또는 85 미만이 아직 2프레임 안 됨, 또는 양쪽 H', n(st == 1))
R('Good', '나감', D1, d1, cnt('D1'))
R('Good', '나감', 'T0 Good → Bad', t0, cnt('T0', 1), '안전장치. Good 에서 바로 Bad 는 이것뿐')
R('Normal', '요약', '', f'원본 RGB 4,506장 중 {pct(2)} · 카메라 경로 · 속도 그대로 · Request = 2')
R('Normal', '들어옴', D1, d1, cnt('D1'))
R('Normal', '들어옴', U1, u1, cnt('U1'))
R('Normal', '머묾', '', '신뢰도 60 이상, 또는 60 미만이 아직 3프레임 안 됨 (또는 Normal 3프레임 안 됨), 95 이상 5프레임 아직 안 됨, 한쪽 H 면 신뢰도 60 에 묶여 Bad 로 안 감', n(st == 2))
R('Normal', '나감', U2, u2, cnt('U2'))
R('Normal', '나감', 'HH Normal → Good', '양쪽 H', cnt('HH', 2))
R('Normal', '나감', D2, d2, cnt('D2'), '한쪽 H(경로 있음) 프레임에서는 일어나지 않음')
R('Normal', '나감', 'T0 Normal → Bad', t0, cnt('T0', 2))
R('Bad', '요약', '', f'원본 RGB 4,506장 중 {pct(3)} · 카메라 경로 안 씀 (GPS 경로) · 0x320 Request = 0')
R('Bad', '들어옴', D2, d2, cnt('D2'))
R('Bad', '들어옴', 'T0 Good·Normal → Bad', t0, cnt('T0'))
R('Bad', '머묾', '', '신뢰도 75 이상 5프레임 연속을 아직 못 채움 (한쪽 H 하한 60 이어도 75 를 못 넘으면 머묾) · 양쪽 H 아님', n(st == 3),
  f'그중 한쪽 H(경로 있음) {n((st == 3) & oneh)}장')
R('Bad', '나감', U1, u1, cnt('U1'))
R('Bad', '나감', 'HH Bad → Good', '양쪽 H (Normal 을 거치지 않음)', cnt('HH', 3))
# ---- 점수 조건
sc = C[C.구분.str.startswith('점수')].copy()
lv = lambda v: 'Good' if v >= 85 else ('Normal' if v >= 60 else 'Bad')
g = O.groupby('condition')
fr = g.size(); sg = {k: O[O.state_py == k].groupby('condition').size() for k in (1, 2, 3)}
for r in sc.itertuples():
    rows.append(dict(상태=lv(r.ver02점수), 구분='점수 조건 (가장 낮은 점수일 때 그 프레임 조건 점수)', 전환='', 분류=r.분류, 조건=r.조건, 조건점수=r.ver02점수, 조건점수_수준=lv(r.ver02점수),
                     원본_횟수_또는_프레임=int(fr.get(r.조건, 0)), 그때_Good=int(sg[1].get(r.조건, 0)), 그때_Normal=int(sg[2].get(r.조건, 0)), 그때_Bad=int(sg[3].get(r.조건, 0)),
                     비고=(r.바뀜 if isinstance(r.바뀜, str) else '')))
out = pd.DataFrame(rows)
order = {'전체': 0, 'Good': 1, 'Normal': 2, 'Bad': 3}; gorder = {'신뢰도 규칙': 0, '요약': 1, '들어옴': 2, '머묾': 3, '나감': 4}
out['_a'] = out.상태.map(order); out['_b'] = out.구분.map(gorder).fillna(5); out['_c'] = -pd.to_numeric(out.조건점수, errors='coerce').fillna(0)
out = out.sort_values(['_a', '_b', '_c'], kind='stable').drop(columns=['_a', '_b', '_c'])
p = os.path.join(RUN, '상태별_조건_ver02_4.csv'); out.to_csv(p, index=False, encoding='utf-8-sig')
print(p, len(out), '행 · 점수 조건', len(sc), '· 원본에서 쓰인 점수 조건', int((out.원본_횟수_또는_프레임.astype(str) != '0').sum()))
print(out[out.구분 != '점수 조건 (가장 낮은 점수일 때 그 프레임 조건 점수)'][['상태', '구분', '전환', '원본_횟수_또는_프레임']].to_string(index=False))
