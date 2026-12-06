#!/usr/bin/env python3
"""표준 데이터 RGB 원본 전체(프레임 2502~7007, 변형 시나리오 없음)에 ver02 조건(점수표 + 상태기)만 넣은 결과 → MATLAB 시간축 보기 입력
입력: 기존 후처리 결과 = 실차 설정 기록 (SRC, 기본 base_ver01/recs_C0튐거절_N3.pkl: 카메라 1.1 m · 후보정 판정 + C0 튐 거절 3프레임)
결과: 결과/상태기_ver02/<날짜_시간>_표준데이터전체_ver02/
  data/표준데이터_전체_프레임별_ver02.csv   (ver01 의 표준데이터_전체_프레임별_ver01.csv 와 같은 열 + cond_level · cond_id)
  설정.txt
MATLAB: 결과/상태기_ver02/matlab/lane_frame_viewer_ver02('<이 폴더 이름>')"""
import os, sys, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, 'state_machine'))
import score_ver02 as S2, lane_state_machine_ver02 as M2
from run_dir import new_run
SRC = os.environ.get('SRC', 'base_ver01/recs_C0튐거절_N3.pkl')
RUN = new_run('결과/상태기_ver02', os.environ.get('NAME', '표준데이터전체_ver02'))

R = S2.real_table(os.path.join(ROOT, SRC))
d, conf, why = S2.score(R)
st, tr = M2.run(conf, d.valid.values == 1, d.sid.values, **M2.P02)
_, _, tab = S2.table_ver02(); tab = tab[tab.ver02점수.notna()].reset_index(drop=True)
lv = lambda v: 'Good' if v >= M2.P02['G_DN'] else ('Normal' if v >= M2.P02['B_DN'] else 'Bad')
cid = {c: i + 1 for i, c in enumerate(tab.조건)}
m = pd.DataFrame(dict(frame=d.frame, valid=d.valid, score=conf, state_py=st, transition=tr,
                      status_l=d.status_l.fillna(0).astype(int), status_r=d.status_r.fillna(0).astype(int),
                      path_state=d.path_state.fillna(0).astype(int), condition=why,
                      cond_level=[lv(c) for c in conf], cond_id=[cid.get(w, 0) for w in why]))
for p in ('tl', 'tr', 'left', 'right', 'center', 'path'):
    for i in range(4): m[f'{p}{i}'] = d[f'{p}{i}'].values
m.to_csv(os.path.join(RUN, 'data/표준데이터_전체_프레임별_ver02.csv'), index=False, encoding='utf-8')
open(os.path.join(RUN, '설정.txt'), 'w').write(
    f'만든 시각 {os.path.basename(RUN)[:13]}\n입력 {SRC} (기존 후처리, 실차 설정: 카메라 1.1 m · 피치 2.4° · 후보정 판정 + C0 튐 거절 3프레임)\n'
    f'영상 = 표준 데이터 RGB 원본 2502~7007 (변형 시나리오 없음)\n점수 state_machine_ver02/score_ver02.py · 상태기 lane_state_machine_ver02.P02 = {M2.P02}\n'
    f'코드 state_machine_ver02/export_full_run_ver02.py\n')
N = len(m); print('결과 폴더', RUN)
print('프레임', N, {M2.NAME[k]: f'{(st == k).sum()} ({(st == k).mean() * 100:.1f}%)' for k in (1, 2, 3)},
      pd.Series([t for t in tr if t]).value_counts().to_dict())
