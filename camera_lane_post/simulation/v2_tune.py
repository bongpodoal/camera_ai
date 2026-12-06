#!/usr/bin/env python3
"""v2 점수(scen/confidence_v2.pkl)에 맞는 올라가는 문턱 고르기 → 인자로 받은 CSV"""
import sys, numpy as np, pandas as pd, itertools
d = pd.read_pickle('scen/confidence_v2.pkl'); C = d.신뢰도.values; sid = d.sid.values; ok = d.ref_ok.values; bad = d.bad.values
def run(b_up, bn, g_up, gn, d_up, dn):
    st = np.empty(len(d), int); s = 1; ub = ug = uz = 0
    for k in range(len(d)):
        if k == 0 or sid[k] != sid[k - 1]: s = 1; ub = ug = uz = 0
        c = C[k]; want = 1 if c >= 85 else (2 if c >= 60 else 3)
        if want > s: s = want; ub = ug = uz = 0
        elif s == 3:
            ub = ub + 1 if c >= b_up else 0; uz = uz + 1 if (d_up and c >= d_up) else 0
            if d_up and uz >= dn: s = 1; ub = ug = uz = 0
            elif ub >= bn: s = 2; ub = uz = 0; ug = 1 if c >= g_up else 0
        elif s == 2:
            ug = ug + 1 if c >= g_up else 0
            if ug >= gn: s = 1; ug = 0
        st[k] = s
    return st
rows = []
for (b_up, bn), (g_up, gn), (d_up, dn) in itertools.product(((60, 3), (65, 3), (65, 5), (70, 3), (70, 5), (75, 5), (80, 5)), ((85, 1), (85, 2), (85, 3), (90, 2), (90, 3), (95, 3)), ((None, 0), (90, 5), (95, 5))):
    st = run(b_up, bn, g_up, gn, d_up, dn)
    rows.append(dict(Bad에서Normal=f'{b_up}점 {bn}프레임', NormalGood=f'{g_up}점 {gn}프레임', BadGood='없음' if not d_up else f'{d_up}점 {dn}프레임',
                     b_up=b_up, bn=bn, g_up=g_up, gn=gn, d_up=d_up or 0, dn=dn,
                     위험=int(((st < 3) & bad & ok).sum()), 맞는데Bad=int(((st == 3) & ~bad & ok).sum()), 바뀜=int(((st[1:] != st[:-1]) & (sid[1:] == sid[:-1])).sum()),
                     Good중틀림=round(bad[(st == 1) & ok].mean() * 100, 2), Normal중틀림=round(bad[(st == 2) & ok].mean() * 100, 1),
                     Good=round((st == 1).mean() * 100, 1), Normal=round((st == 2).mean() * 100, 1), Bad=round((st == 3).mean() * 100, 1)))
K = pd.DataFrame(rows); K.to_csv(sys.argv[1], index=False, encoding='utf-8-sig')
k = K[K.위험 <= 70].copy(); k['점'] = k.맞는데Bad + 2 * k.바뀜
print(k.sort_values('점').head(8).drop(columns=['b_up', 'bn', 'g_up', 'gn', 'd_up', 'dn']).to_string(index=False))
