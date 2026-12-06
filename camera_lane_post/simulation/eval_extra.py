#!/usr/bin/env python3
"""새 신뢰도 C 에 추가 조건(영상 멈춤·카메라 자세)을 곱한 C2 평가: RGB 시나리오 위험 프레임·판정, 원본 데이터 오경보."""
import numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
import extra_checks as X
SN = {1: 'Good', 2: 'Normal', 3: 'Bad'}
out = open('결과/20261202_2208_RGB시나리오_평가/RGB_추가조건.txt', 'w')
def P(*a):
    s = ' '.join(str(x) for x in a); print(s); out.write(s + '\n')
R = pd.read_pickle('scen/analyzed.pkl'); parts = []
for sid, g in R.groupby('sid', sort=False):
    g = X.add(g); g['C2'] = g.C * X.factor(g); parts.append(g)
R = pd.concat(parts); R['req_new2'] = (R.valid == 1) & (R.C2 >= 50); R['danger_new2'] = R.req_new2 & (R.e5 > 0.3) & R.ref_ok
R['new3b'] = np.where(R.C2 >= 85, 1, np.where(R.C2 >= 50, 2, 3)); R.to_pickle('scen/analyzed2.pkl')
S = pd.read_csv('결과/20261202_2208_RGB시나리오_평가/RGB_시나리오_전체.csv'); add = []
for sid, g in R[~R.sid.str.startswith('REF_')].groupby('sid', sort=False):
    dur = int(g.dur.iloc[0]); win = g[(g.k >= 0) & (g.k < max(dur, 1) + 3)]
    add.append(dict(sid=sid, 새2_판정=SN[int(win.new3b.value_counts().idxmax())], 새2C_평균=win.C2.mean(), 위험_새2=int(win.danger_new2.sum()),
                    영상멈춤_프레임=int((win.stale_n >= 2).sum()), 자세벗어남_최대_m=np.nanmax(win.pose_dev) if win.pose_dev.notna().any() else np.nan))
S = S.merge(pd.DataFrame(add), on='sid').round(2); S.to_csv('결과/20261202_2208_RGB시나리오_평가/RGB_시나리오_전체.csv', index=False, encoding='utf-8-sig')
P('== 위험 프레임 합계 (Request 활성 + 원본 경로에서 0.3 m 넘게 벗어남): 기존 %d · 새 C %d · 새 C + 추가조건 %d' % (S.위험_기존.sum(), S.위험_새.sum(), S.위험_새2.sum()))
P('   위험 프레임 있는 시나리오: 기존 %d · 새 %d · 새+추가 %d' % ((S.위험_기존 > 0).sum(), (S.위험_새 > 0).sum(), (S.위험_새2 > 0).sum()))
P('== 기대(행) vs 새+추가 판정(열)'); P(pd.crosstab(S.기대, S.새2_판정).reindex(index=['Good', 'Normal', 'Bad'], columns=['Good', 'Normal', 'Bad'], fill_value=0).to_string())
P('== 남은 위험 시나리오'); P(S[S.위험_새2 > 0][['sid', '이름', '새_판정', '새2_판정', '새2C_평균', '오차_평균_m', '위험_기존', '위험_새', '위험_새2', '자세벗어남_최대_m', '주된_좌우']].to_string(index=False))
P('== 추가조건으로 바뀐 시나리오'); P(S[S.위험_새2 < S.위험_새][['sid', '이름', '새_판정', '새2_판정', '위험_새', '위험_새2', '영상멈춤_프레임', '자세벗어남_최대_m']].to_string(index=False))
# 원본 데이터(칩·PC) 오경보
import sys; sys.path.insert(0, 'simulator'); import sim_data
for src in ('chip', 'pc'):
    df, _ = sim_data.load(src)
    df = df.rename(columns={'C': 'C2', 'C1': 'C'})
    P(f'== 원본 {src}: 추가조건이 낮춘 프레임 %d / %d (영상멈춤 %d · 자세 벗어남 %d) · 새3단계 Good %d→%d' % (
        (df.C2 < df.C - 1e-9).sum(), len(df), (df.stale_n >= 2).sum(), (X.factor(df.assign(stale_n=0)) < 1).sum(), (df.C >= 85).sum(), (df.C2 >= 85).sum()))
out.close()
