#!/usr/bin/env python3
"""표를 학습용 시뮬(sim)으로 맞추고, 따로 만든 검증 시뮬(sim_val, 다른 seed)에서 평가. 기존 3단계·기존 CAN 신뢰도(center_score x10)와 비교."""
import pandas as pd, numpy as np, json, warnings; warnings.filterwarnings('ignore')
import conf_model as M
f = pd.read_pickle('sim/feat.pkl'); T = M.fit(f); M.save(T, 'tables.json')
v = pd.read_pickle('sim_val/feat.pkl')
v['C'] = M.apply(v, T); v['case'] = M.case_of(v)
v['old_conf'] = np.where(v.status <= 2, v.center_score * 10, 0)     # 지금 CAN byte26 (Good/Normal 일 때만)
v['ok'] = v.e5 <= M.TOL
v.to_pickle('sim_val/feat_C.pkl')
def auc(s, y):
    s = np.asarray(s, float); y = np.asarray(y, bool); r = pd.Series(s).rank().values
    return (r[y].sum() - y.sum() * (y.sum() + 1) / 2) / (y.sum() * (~y).sum())
print('검증 프레임', len(v), '· 0.2 m 이내 비율 %.1f%%' % (v.ok.mean() * 100))
for name, s in (('새 신뢰도 C', v.C / 100), ('기존 status (Good 1·Normal .5·Bad 0)', v.status.map({1: 1, 2: .5, 3: 0})), ('기존 CAN 신뢰도 center_score', v.old_conf / 100)):
    print('%-40s AUC %.3f  Brier %.4f' % (name, auc(s, v.ok), ((s - v.ok) ** 2).mean()))
v['Cb'] = pd.cut(v.C, [-0.1, 10, 20, 30, 40, 50, 60, 70, 80, 90, 95, 100.1])
cal = v.groupby('Cb').agg(n=('C', 'size'), 예측평균=('C', 'mean'), 실제_02m이내=('ok', lambda x: x.mean() * 100),
                          e5_중앙=('e5', 'median'), e5_90=('e5', lambda e: np.percentile(e, 90) if len(e) else np.nan), e_05초과=('e5', lambda e: (e > 0.5).mean() * 100))
print(cal.round(2).to_string())
