#!/usr/bin/env python3
"""ver02 · ver02_2 · ver02_3(내려가는 폭 1·2·3·5점) 비교: 원본 RGB 4,506장 + RGB 시나리오(위험 확인용)"""
import os, sys, numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); os.chdir(ROOT); sys.path.insert(0, HERE)
import lane_state_machine_ver02 as M1, lane_state_machine_ver02_2 as M2, lane_state_machine_ver02_3 as M3
O = pd.read_csv('결과/상태기_ver02/20261203_2312_표준데이터전체_ver02_2/data/표준데이터_전체_프레임별_ver02_2.csv')
F = pd.read_pickle('결과/상태기_ver02/20261203_2200_전환기준_후보비교_RGB실차설정/data/RGB시나리오_점수_ver02.pkl').sort_values(['sid', 'frame']).reset_index(drop=True)
hhO = ((O.status_l == 1) & (O.status_r == 1)).values; hhF = ((F.status_l == 1) & (F.status_r == 1)).values
z = np.zeros(len(O)); ok = F.ref_ok.values.astype(bool); bad = F.bad.values.astype(bool)
def runs(st): b = np.r_[0, np.flatnonzero(st[1:] != st[:-1]) + 1, len(st)]; return np.diff(b)
def late(st):
    sid = F.sid.values; L = []
    for s_ in pd.unique(sid):
        ix = np.where(sid == s_)[0]; bb = bad[ix] & ok[ix]; ss = st[ix]; k = 0
        while k < len(ix):
            if bb[k] and (k == 0 or not bb[k - 1]):
                j = k
                while j < len(ix) and ss[j] < 3 and bb[j]: j += 1
                L.append(j - k); k = j
            k += 1
    return L
def row(name, a, ca, b):
    L = late(b)
    return dict(이름=name, Good=round((a == 1).mean() * 100, 1), Normal=round((a == 2).mean() * 100, 1), Bad=round((a == 3).mean() * 100, 1),
                전환=int((a[1:] != a[:-1]).sum()), 머묾5프레임미만=int((runs(a)[1:-1] < 5).sum()), 한프레임_최대하락=float(np.max(-np.diff(ca))),
                HH인데_Good아님=int(((a != 1) & hhO).sum()),
                RGB_위험=int(((b < 3) & bad & ok).sum()), RGB_맞는데Bad=int(((b == 3) & ~bad & ok).sum()), RGB_틀린뒤_Bad까지_평균프레임=round(float(np.mean(L)), 2), RGB_틀린뒤_Bad까지_최대=int(max(L)))
R = []
a, _ = M1.run(O.score_raw.values, O.valid.values == 1, z, **M1.P02); b, _ = M1.run(F.신뢰도.values, F.valid.values == 1, F.sid.values, **M1.P02)
R.append(row('ver02', a, O.score_raw.values, b))
a, _, ca = M2.run(O.score_raw.values, O.valid.values == 1, z, **M2.P2); b, _, _ = M2.run(F.신뢰도.values, F.valid.values == 1, F.sid.values, **M2.P2)
R.append(row('ver02_2', a, ca, b))
for dn in (1, 2, 3, 5):
    a, _, ca = M3.run(O.score_raw.values, O.valid.values == 1, z, hhO, DN_RATE=dn); b, _, _ = M3.run(F.신뢰도.values, F.valid.values == 1, F.sid.values, hhF, DN_RATE=dn)
    R.append(row(f'ver02_3 (1프레임 {dn}점씩)', a, ca, b))
K = pd.DataFrame(R); pd.set_option('display.width', 300); print(K.to_string(index=False))
K.to_csv(os.environ.get('OUT', '/dev/null'), index=False, encoding='utf-8-sig')
