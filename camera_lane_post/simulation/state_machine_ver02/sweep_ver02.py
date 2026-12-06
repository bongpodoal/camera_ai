#!/usr/bin/env python3
"""ver02 전환 기준값 후보 비교. 점수 = score_ver02 (ver02 점수표). 두 데이터에 같은 후보를 모두 돌림.
  RGB 시나리오 162개 11,340장 (scen/signals.pkl, 참값 있음, 예전 설정 1.2 m · 후보정 끔)
      위험 = 카메라 경로(Good·Normal)로 보냈는데 실제 경로가 5 m 앞에서 0.3 m 넘게 틀리거나 없음 (ver01 과 같은 정의)
  실차 표준데이터 2502~7007 4,506장 (SRC, 참값 없음)
      대신 '경로 없음(경로 상태 0)·양쪽 X 인데 카메라' 프레임 수와 'H/H 인데 Bad' 프레임 수를 봄
결과: 결과/상태기_ver02/<날짜_시간>_전환기준_후보비교/ (data/점수표_ver02.csv · 결과_python/후보비교.csv · 프레임 점수 pkl)
실행: ~/Desktop/차선신뢰도_시뮬레이션_20261202 에서  python3 state_machine_ver02/sweep_ver02.py"""
import os, sys, itertools, time, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, 'state_machine'))
import score_ver02 as S2, lane_state_machine_ver02 as M2
from run_dir import new_run
SRC = os.environ.get('SRC', 'base_ver01/recs_C0튐거절_N3.pkl')
SCEN = os.environ.get('SCEN', 'scen/signals.pkl')                 # scen_ver02/signals.pkl = RGB 시나리오 실차 설정
SCEN_SETUP = os.environ.get('SCEN_SETUP', '예전 설정 1.2 m · 후보정 끔')
RUN = new_run('결과/상태기_ver02', os.environ.get('NAME', '전환기준_후보비교')); OUT = os.path.join(RUN, '결과_python'); print('결과 폴더', RUN)

# ---- 점수
_, _, tab = S2.table_ver02(); tab.to_csv(os.path.join(RUN, 'data/점수표_ver02.csv'), index=False, encoding='utf-8-sig')
Rs = pd.read_pickle(os.path.join(ROOT, SCEN))
ds, cs, ws = S2.score(Rs); ds['bad'] = (ds.e5 > 0.3) | ~np.isfinite(ds.e5); ds['신뢰도'] = cs; ds['정한'] = ws
Rr = S2.real_table(os.path.join(ROOT, SRC))
dr, cr, wr = S2.score(Rr); dr['신뢰도'] = cr; dr['정한'] = wr
ds.to_pickle(os.path.join(RUN, 'data/RGB시나리오_점수_ver02.pkl')); dr.to_pickle(os.path.join(RUN, 'data/표준데이터_점수_ver02.pkl'))
open(os.path.join(RUN, '설정.txt'), 'w').write(f'만든 시각 {os.path.basename(RUN)[:13]}\n점수 state_machine_ver02/score_ver02.py\n실차 입력 {SRC}\nRGB 입력 {SCEN} ({SCEN_SETUP})\n')


def metrics_rgb(d, st):
    ok = d.ref_ok.values; b = d.bad.values; sid = d.sid.values
    late = []
    for s_ in pd.unique(sid):
        ix = np.where(sid == s_)[0]; bb = b[ix] & ok[ix]; ss = st[ix]; k = 0
        while k < len(ix):
            if bb[k] and (k == 0 or not bb[k - 1]):
                j = k
                while j < len(ix) and ss[j] < 3 and bb[j]: j += 1
                late.append(j - k); k = j
            k += 1
    late = np.array(late or [0])
    return dict(RGB_위험=int(((st < 3) & b & ok).sum()), RGB_맞는데Bad=int(((st == 3) & ~b & ok).sum()),
                RGB_Good중틀림pct=round(b[(st == 1) & ok].mean() * 100, 2), RGB_Normal중틀림pct=round(b[(st == 2) & ok].mean() * 100, 1),
                RGB_Bad까지최대=int(late.max()), RGB_전환=int(((st[1:] != st[:-1]) & (sid[1:] == sid[:-1])).sum()),
                RGB_Bad_pct=round((st == 3).mean() * 100, 1))


def metrics_real(d, st):
    lost = ((d.path_state.fillna(0).values == 0) | ((d.l == 'X') & (d.r == 'X')).values)
    hh = ((d.l == 'H') & (d.r == 'H')).values; n = len(d)
    return dict(실차_Good_pct=round((st == 1).mean() * 100, 1), 실차_Normal_pct=round((st == 2).mean() * 100, 1), 실차_Bad_pct=round((st == 3).mean() * 100, 1),
                실차_경로없음인데카메라=int(((st < 3) & lost).sum()), 실차_HH인데Bad=int(((st == 3) & hh).sum()),
                실차_전환_분당=round((st[1:] != st[:-1]).sum() / (n / 5 / 60), 1))


GRID = dict(G_DN=(80, 85, 90), B_DN=(50, 60, 70), B_DN_N=(1, 2, 3), BU=((70, 3), (75, 3), (75, 5), (80, 3), (80, 5)),
            GU=((90, 2), (95, 2), (95, 3)), DU=(None, (95, 5)), ZERO_N=(None, 1))
rows = []; t0 = time.time()
for g_dn, b_dn, b_dn_n, bu, gu, du, zn in itertools.product(*GRID.values()):
    if bu[0] <= b_dn or gu[0] < g_dn: continue                         # 올라가는 기준은 내려가는 기준보다 높게
    p = dict(G_DN=g_dn, B_DN=b_dn, B_DN_N=b_dn_n, B_UP=bu[0], B_UP_N=bu[1], G_UP=gu[0], G_UP_N=gu[1],
             D_UP=du[0] if du else None, D_UP_N=du[1] if du else None, MISS_N=2, ZERO=1 if zn else None, ZERO_N=zn)
    a, _ = M2.run(ds.신뢰도.values, ds.valid.values == 1, ds.sid.values, **p)
    b, _ = M2.run(dr.신뢰도.values, dr.valid.values == 1, dr.sid.values, **p)
    rows.append(dict(**p, **metrics_rgb(ds, a), **metrics_real(dr, b)))
K = pd.DataFrame(rows); print('후보', len(K), f'{time.time() - t0:.0f} s')
for nm, p in (('ver01 기준값', M2.P01),):
    a, _ = M2.run(ds.신뢰도.values, ds.valid.values == 1, ds.sid.values, **p); b, _ = M2.run(dr.신뢰도.values, dr.valid.values == 1, dr.sid.values, **p)
    K.loc[len(K)] = dict(**p, **metrics_rgb(ds, a), **metrics_real(dr, b)); K.loc[len(K) - 1, '비고'] = nm + ' (점수는 ver02)'
K.to_csv(os.path.join(OUT, '후보비교.csv'), index=False, encoding='utf-8-sig')
print(K.iloc[-1:].T.to_string())
