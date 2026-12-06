#!/usr/bin/env python3
"""표준 데이터 RGB 원본 전체(프레임 2502~7007, 변형 시나리오 없음)에 ver02 점수표 + 상태기 ver02_5(ver02_3 + 한쪽이라도 H 또는 L 이고 경로 있으면 신뢰도 하한 60 · Bad 아님)를 넣은 결과 → MATLAB 시간축 보기 입력
입력: 기존 후처리 결과 = 실차 설정 기록 (SRC, 기본 base_ver01/recs_C0튐거절_N3.pkl: 카메라 1.1 m · 후보정 판정 + C0 튐 거절 3프레임)
결과: 결과/상태기_ver02/<날짜_시간>_표준데이터전체_ver02_5/
  data/표준데이터_전체_프레임별_ver02_5.csv   (ver01 의 표준데이터_전체_프레임별_ver01.csv 와 같은 열 + cond_level · cond_id)
  설정.txt
MATLAB: 결과/상태기_ver02/matlab/lane_frame_viewer_ver02_5('<이 폴더 이름>')"""
import os, sys, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, 'state_machine'))
import score_ver02 as S2, lane_state_machine_ver02 as M1, lane_state_machine_ver02_5 as M2
from run_dir import new_run
SRC = os.environ.get('SRC', 'base_ver01/recs_C0튐거절_N3.pkl')
RUN = new_run('결과/상태기_ver02', os.environ.get('NAME', '표준데이터전체_ver02_5'))

R = S2.real_table(os.path.join(ROOT, SRC))
d, conf, why = S2.score(R)
hh = ((d.status_l == 1) & (d.status_r == 1)).values
oneh = (d.status_l.isin([1, 2]) | d.status_r.isin([1, 2])).values & (d.path_state.fillna(0) != 0).values
st, tr, cs = M2.run(conf, d.valid.values == 1, d.sid.values, hh, oneh, **M2.P5)
import lane_state_machine_ver02_3 as M3; st3, _, _ = M3.run(conf, d.valid.values == 1, d.sid.values, hh, **M3.P3)
st1, _ = M1.run(conf, d.valid.values == 1, d.sid.values, **M1.P02)
_, _, tab = S2.table_ver02(); tab = tab[tab.ver02점수.notna()].reset_index(drop=True)
lv = lambda v: 'Good' if v >= 85 else ('Normal' if v >= 60 else 'Bad')
cid = {c: i + 1 for i, c in enumerate(tab.조건)}
m = pd.DataFrame(dict(frame=d.frame, valid=d.valid, score=np.round(cs, 2), score_raw=conf, state_py=st, transition=tr, state_ver02=st1, state_ver02_3=st3,
                      status_l=d.status_l.fillna(0).astype(int), status_r=d.status_r.fillna(0).astype(int),
                      path_state=d.path_state.fillna(0).astype(int), condition=why,
                      cond_level=[lv(c) for c in conf], cond_id=[cid.get(w, 0) for w in why]))
for p in ('tl', 'tr', 'left', 'right', 'center', 'path'):
    for i in range(4): m[f'{p}{i}'] = d[f'{p}{i}'].values
m.to_csv(os.path.join(RUN, 'data/표준데이터_전체_프레임별_ver02_5.csv'), index=False, encoding='utf-8')
open(os.path.join(RUN, '설정.txt'), 'w').write(
    f'만든 시각 {os.path.basename(RUN)[:13]}\n입력 {SRC} (기존 후처리, 실차 설정: 카메라 1.1 m · 피치 2.4° · 후보정 판정 + C0 튐 거절 3프레임)\n'
    f'영상 = 표준 데이터 RGB 원본 2502~7007 (변형 시나리오 없음)\n점수 state_machine_ver02/score_ver02.py · 상태기 lane_state_machine_ver02_5.P5 = {M2.P5}\nscore = 천천히 따라가는 신뢰도(상태기 입력) · score_raw = 조건 점수 그대로 · state_ver02 = 고치기 전 ver02 상태\n'
    f'코드 state_machine_ver02/export_full_run_ver02_5.py\n')
N = len(m); print('결과 폴더', RUN)
print('프레임', N, {M2.NAME[k]: f'{(st == k).sum()} ({(st == k).mean() * 100:.1f}%)' for k in (1, 2, 3)},
      pd.Series([t for t in tr if t]).value_counts().to_dict())
b = np.r_[0, np.flatnonzero(st[1:] != st[:-1]) + 1, len(st)]; b1 = np.r_[0, np.flatnonzero(st1[1:] != st1[:-1]) + 1, len(st1)]
print('전환 수', len(b) - 2, '(ver02', len(b1) - 2, ') · 5프레임 미만 머묾', int((np.diff(b)[1:-1] < 5).sum()), '(ver02', int((np.diff(b1)[1:-1] < 5).sum()), ')',
      '· Good→Bad 바로', int(((st[:-1] == 1) & (st[1:] == 3)).sum()), '· 한 프레임 점수 변화 최대', np.abs(np.diff(cs)).max(), '(ver02', np.abs(np.diff(conf)).max(), ')')
lost = ((m.path_state == 0) | ((m.status_l == 0) & (m.status_r == 0))).values
print('차선·경로 없음인데 카메라(Good/Normal)', int(((st < 3) & lost).sum()), '(ver02', int(((st1 < 3) & lost).sum()), ') · H/H 인데 Good 아님', int(((st != 1) & hh).sum()))
anyHL = (d.status_l.isin([1, 2]) | d.status_r.isin([1, 2])).values
print('H 또는 L 이 한쪽이라도 있는 프레임', int(anyHL.sum()), '· 그중 Bad', int(((st == 3) & anyHL).sum()), '(그중 경로 없음', int(((st == 3) & anyHL & ~oneh).sum()), ')')
print('한쪽 H·L(경로 있음) 프레임', int(oneh.sum()), '· 그중 Bad: ver02_4', int(((st == 3) & oneh).sum()), '/ ver02_3', int(((st3 == 3) & oneh).sum()), '· 한쪽 H 인데 Normal→Bad', sum(1 for k in range(len(st)) if tr[k] == 'D2' and oneh[k]))
