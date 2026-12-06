#!/usr/bin/env python3
"""상태기 ver01 묶음 만들기: MATLAB 입력 데이터(영문 열 이름 CSV) + Python 코드 사본 + Python 결과 사본 → 결과/상태기_ver01/
python3 state_machine/export_ver01.py   (먼저 draw_full_run.py · draw_timeline.py · lane_condition_state.py · simulator/sim_sm.py 가 돌아 있어야 함)"""
import os, sys, shutil, glob, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import lane_state_machine as SM
from frame_units import to_frames
V = os.path.join(ROOT, '결과/상태기_ver01'); SIM = os.path.join(ROOT, '결과/20261203_2008_상태기적용_주행시뮬')
for sub in ('matlab', 'python_ver01'): os.makedirs(os.path.join(V, sub), exist_ok=True)
ST = {'Good': 1, 'Normal': 2, 'Bad': 3}

# 1. 표준 데이터 전체는 draw_full_run.py 가 날짜·시간 폴더에 직접 씀
from run_dir import new_run
RUN = new_run('결과/상태기_ver01', os.environ.get('NAME', 'RGB시나리오162개'))

# 2. RGB 시나리오 162개 프레임별 (v1·v2 점수, 상태기 결과)
d1 = pd.read_pickle(os.path.join(ROOT, 'scen/confidence.pkl')); d2 = pd.read_pickle(os.path.join(ROOT, 'scen/confidence_v2.pkl'))
meta = pd.read_csv(os.path.join(ROOT, 'scen/meta.csv')).set_index('sid'); rows = []
for sid, g in d1.groupby('sid', sort=False):
    g = g.sort_values('frame'); g2 = d2[d2.sid == sid].sort_values('frame'); m = SM.LaneStateMachine(); st = []; tr = []
    for s, v in zip(g.신뢰도.values, g.valid.values == 1):
        o = m.step(float(s), bool(v), True); st.append(o['state']); tr.append(o['transition'][:2])
    rows.append(pd.DataFrame(dict(sid=sid, cls=meta.loc[sid, 'cls'], name=meta.loc[sid, 'name'], window=int(meta.loc[sid, 'w']), dur=int(meta.loc[sid, 'dur']),
                                  frame=g.frame.values, k=g.k.values, perturbed=g.on.values, valid=g.valid.values, score_v1=g.신뢰도.values, score_v2=g2.신뢰도.values,
                                  state_py=st, transition=tr, pair=g.pair.values, wrong=g.bad.astype(int).values, ref_ok=g.ref_ok.astype(int).values,
                                  condition=[to_frames(x) for x in g.신뢰도_정한조건_쉬운말.values])))
pd.concat(rows).to_csv(os.path.join(RUN, 'data/RGB시나리오_프레임별_ver01.csv'), index=False, encoding='utf-8')

# 3. 주행 시뮬 결과
shutil.copy(os.path.join(SIM, '시나리오별_결과.csv'), os.path.join(RUN, 'data/주행시뮬_시나리오별_결과_ver01.csv'))
shutil.copy(os.path.join(SIM, '요약.csv'), os.path.join(RUN, 'data/주행시뮬_요약_ver01.csv'))

# 4. Python 코드 사본 (실행은 원래 폴더에서: 다른 모듈을 import 함)
for p in ['lane_state_machine.py', 'lane_state_machine.hpp', 'test_cpp.cpp', 'verify.py', 'draw_state_machine.py', 'draw_timeline.py', 'draw_all_frames.py',
          'lane_condition_state.py', 'draw_full_run.py', 'score_frames.py', 'frame_units.py', 'export_ver01.py', 'run_dir.py']:
    shutil.copy(os.path.join(HERE, p), os.path.join(V, 'python_ver01', p))
shutil.copy(os.path.join(ROOT, 'simulator/sim_sm.py'), os.path.join(V, 'python_ver01/sim_sm.py'))
shutil.copy(os.path.join(ROOT, 'scenarios.py'), os.path.join(V, 'python_ver01/scenarios.py'))
shutil.copy(os.path.join(ROOT, 'run_baseline_ver01.py'), os.path.join(V, 'python_ver01/run_baseline_ver01.py'))
shutil.copy(os.path.join(ROOT, 'lib_ver01/build.sh'), os.path.join(V, 'python_ver01/lib_build.sh')); shutil.copy(os.path.join(ROOT, 'lib_ver01/소스_md5.txt'), os.path.join(V, 'python_ver01/lib_소스_md5.txt'))

# 5. Python 결과 사본
dst = os.path.join(RUN, '결과_python')
for x in ['먼저_읽기.txt', '요약.csv', '분류별_3357뺌.csv', '시나리오별_결과.csv', '예시_기존vs상태기.png']:
    shutil.copy(os.path.join(SIM, x), os.path.join(dst, '주행시뮬_' + x))
for sub in ('상태_타임라인', '차선조건별_상태'):
    if os.path.exists(os.path.join(dst, sub)): shutil.rmtree(os.path.join(dst, sub))
    shutil.copytree(os.path.join(SIM, sub), os.path.join(dst, sub), ignore=shutil.ignore_patterns('*.pkl'))
print('끝', RUN)
for r, ds, fs in sorted(os.walk(V)):
    print(os.path.relpath(r, V), len(fs))
