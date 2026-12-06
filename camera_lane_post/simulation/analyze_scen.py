#!/usr/bin/env python3
"""RGB 시나리오 결과 분석. 참값 대신 '같은 구간 원본(REF)' 의 경로와 비교: e5 = |경로(5 m) - 원본 경로(5 m)|.
위험 프레임 = 0x320 Request 활성인데 경로가 원본에서 0.3 m 넘게 벗어남(또는 경로 없음).
결과: 결과/20261202_2208_RGB시나리오_평가/RGB_시나리오_전체.csv · 결과/20261202_2208_RGB시나리오_평가/RGB_요약.txt · 그림 4~6"""
import json, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
import conf_model as M, pipeline as PL
from features import build
FP = '/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc'; fm.fontManager.addfont(FP); plt.rcParams['font.family'] = fm.FontProperties(fname=FP).get_name(); plt.rcParams['axes.unicode_minus'] = False
T = json.load(open('tables.json'))['TABLES']
R = pd.read_pickle('scen/recs.pkl'); meta = pd.read_csv('scen/meta.csv')
NM = {0: 'X', 1: 'H', 2: 'L', 3: 'V_H', 4: 'V_L'}; SN = {1: 'Good', 2: 'Normal', 3: 'Bad'}
out = open('결과/20261202_2208_RGB시나리오_평가/RGB_요약.txt', 'w')
def P(*a):
    s = ' '.join(str(x) for x in a); print(s); out.write(s + '\n')

# 시나리오별 신뢰도 C (시나리오마다 따로 계산: 연속 프레임)
parts = []
for sid, g in R.groupby('sid', sort=False):
    g = g.sort_values('frame'); c, s, p = PL.to_tables(g.to_dict('records')); v = p.valid == 1
    f = build(c[c.frame.isin(p.frame[v])], s, p[v]); Cm = pd.Series(M.apply(f, T), index=f.frame.values)
    g = g.copy(); g['C'] = g.frame.map(Cm).fillna(0.0)
    for col in ('confL', 'confR', 'dW', 'n_extra', 'jump', 'tHH'): g[col] = g.frame.map(pd.Series(f[col].values, index=f.frame.values))
    parts.append(g)
R = pd.concat(parts)
R['path5'] = R.path0 + R.path1 * 5 + R.path2 * 25 + R.path3 * 125
R['status'] = R.status.fillna(3).astype(int)
R['req_old'] = (R.valid == 1) & R.status.isin([1, 2]) & (R.center_score > 0)
R['req_new'] = (R.valid == 1) & (R.C >= 50)
R['new3'] = np.where(R.C >= 85, 1, np.where(R.C >= 50, 2, 3))
R['pair'] = [NM.get(int(a), '?') + '/' + NM.get(int(b), '?') if np.isfinite(a) and np.isfinite(b) else '-' for a, b in zip(R.status_l, R.status_r)]
ref = R[R.sid.str.startswith('REF_')].copy(); ref['w'] = ref.sid.str[4:].astype(int)
R = R.merge(meta[['sid', 'cls', 'name', 'kind', 'w', 'dur', 'unexpected']], on='sid')
R = R.merge(ref[['w', 'frame', 'path5', 'status_l', 'status_r']].rename(columns={'path5': 'ref5', 'status_l': 'ref_sl', 'status_r': 'ref_sr'}), on=['w', 'frame'], how='left')
R['e5'] = np.abs(R.path5 - R.ref5); R.loc[~np.isfinite(R.path5), 'e5'] = np.inf
R['ref_ok'] = (R.ref_sl == 1) & (R.ref_sr == 1)
R['danger_old'] = R.req_old & (R.e5 > 0.3) & R.ref_ok
R['danger_new'] = R.req_new & (R.e5 > 0.3) & R.ref_ok
R.to_pickle('scen/analyzed.pkl')

rows = []
for sid, g in R[~R.sid.str.startswith('REF_')].groupby('sid', sort=False):
    m = meta[meta.sid == sid].iloc[0]; dur = int(m.dur)
    win = g[(g.k >= 0) & (g.k < max(dur, 1) + 3)]                          # 변형 구간 + 3장(판정 지연)
    pert = g[(g.k >= 0) & (g.k < dur)]
    after = g[g.k >= dur].sort_values('k')
    mode = lambda s: int(s.value_counts().idxmax())
    rec_old = after.k[after.status == 1]; rec_new = after.k[after.C >= 85]
    rows.append(dict(
        sid=sid, 기대=m.cls, 이름=m['name'], 종류=m.kind, 예기치못함=bool(m.unexpected), 길이_s=dur * 0.2, 구간=int(m.w),
        기존_판정=SN[mode(win.status)], 기존_최악=SN[int(win.status.max())], 기존_Good비율=(win.status == 1).mean() * 100,
        새_판정=SN[mode(win.new3)], 새C_평균=win.C.mean(), 새C_최소=win.C.min(),
        오차_평균_m=pert.e5[np.isfinite(pert.e5) & pert.ref_ok].mean() if len(pert) else np.nan,
        오차_최대_m=pert.e5[pert.ref_ok].replace(np.inf, 9.99).max() if len(pert) else np.nan,
        경로없음=int((~np.isfinite(pert.path5)).sum()),
        위험_기존=int(win.danger_old.sum()), 위험_새=int(win.danger_new.sum()),
        회복_기존_s=(rec_old.iloc[0] - dur) * 0.2 if len(rec_old) else np.nan,
        회복_새_s=(rec_new.iloc[0] - dur) * 0.2 if len(rec_new) else np.nan,
        주된_좌우=win.pair.value_counts().idxmax(), 주된_경로=['없음', '유효', '유지', '직진', 'H확정'][int(win.path_state.fillna(0).value_counts().idxmax())]))
S = pd.DataFrame(rows).round(2); S.to_csv('결과/20261202_2208_RGB시나리오_평가/RGB_시나리오_전체.csv', index=False, encoding='utf-8-sig')

P('== 162개 RGB 시나리오 (Good %d · Normal %d · Bad %d, 예기치 못한 상황 %d)' % tuple([(S.기대 == c).sum() for c in ('Good', 'Normal', 'Bad')] + [S.예기치못함.sum()]))
for col in ('기존_판정', '새_판정'):
    P(f'== 기대(행) vs {col}(열)'); P(pd.crosstab(S.기대, S[col]).reindex(index=['Good', 'Normal', 'Bad'], columns=['Good', 'Normal', 'Bad'], fill_value=0).to_string())
    P('일치율 %.1f%%' % ((S.기대 == S[col]).mean() * 100))
P('== 위험 프레임(Request 활성인데 경로가 원본에서 0.3 m 넘게 벗어남) 합계: 기존 %d · 새 %d' % (S.위험_기존.sum(), S.위험_새.sum()))
P('위험 프레임 있는 시나리오: 기존 %d개 · 새 %d개' % ((S.위험_기존 > 0).sum(), (S.위험_새 > 0).sum()))
P('== 기대별 평균'); P(S.groupby('기대')[['기존_Good비율', '새C_평균', '새C_최소', '오차_평균_m', '위험_기존', '위험_새', '회복_기존_s', '회복_새_s']].mean().round(2).reindex(['Good', 'Normal', 'Bad']).to_string())
P('== 종류별 평균'); P(S.groupby('종류')[['새C_평균', '오차_평균_m', '위험_기존', '위험_새']].mean().round(2).sort_values('새C_평균').to_string())
P('== 기존 판정이 Good 인데 경로가 크게 틀린 시나리오 (오차_최대 > 0.5 m)')
P(S[(S.기존_판정 == 'Good') & (S.오차_최대_m > 0.5)][['sid', '이름', '기존_판정', '새_판정', '새C_평균', '오차_평균_m', '오차_최대_m', '위험_기존', '위험_새', '주된_좌우']].to_string(index=False))
P('== 위험 프레임 많은 시나리오 (기존 기준) 상위 15')
P(S.sort_values('위험_기존', ascending=False).head(15)[['sid', '이름', '기존_판정', '새_판정', '새C_평균', '오차_평균_m', '위험_기존', '위험_새', '주된_좌우', '주된_경로']].to_string(index=False))

# 프레임 단위 신뢰도 검증 (원본 경로가 H/H 인 프레임, 변형 구간)
F = R[~R.sid.str.startswith('REF_') & R.ref_ok & (R.k >= 0) & (R.k < R.dur + 3)].copy(); F['ok'] = F.e5 <= 0.2
def auc(s, y):
    s = np.asarray(s, float); y = np.asarray(y, bool); r = pd.Series(s).rank().values
    return (r[y].sum() - y.sum() * (y.sum() + 1) / 2) / (y.sum() * (~y).sum())
P('== 실제 RGB 변형 프레임 %d장: 원본 경로와 0.2 m 이내 비율 %.1f%%' % (len(F), F.ok.mean() * 100))
for name, s in (('새 신뢰도 C', F.C), ('기존 status', F.status.map({1: 1, 2: .5, 3: 0})), ('기존 CAN 신뢰도', np.where(F.status <= 2, F.center_score * 10, 0))):
    P('%-14s AUC %.3f' % (name, auc(s, F.ok)))
F['Cb'] = pd.cut(F.C, [-0.1, 10, 50, 70, 85, 95, 100.1])
cal = F.groupby('Cb').agg(프레임=('C', 'size'), 신뢰도평균=('C', 'mean'), 실제_02m이내=('ok', lambda x: x.mean() * 100), 오차_05m초과=('e5', lambda e: (e > 0.5).mean() * 100))
P(cal.round(1).to_string())
F['st'] = F.status.map(SN)
P(F.groupby('st').agg(프레임=('C', 'size'), 실제_02m이내=('ok', lambda x: x.mean() * 100), 오차_05m초과=('e5', lambda e: (e > 0.5).mean() * 100)).round(1).to_string())
out.close()

# 그림 4: 시나리오별 새 신뢰도 평균 (기대별 색) vs 기존 Good 비율
fig, ax = plt.subplots(figsize=(9, 5))
col = {'Good': '#008a17', 'Normal': '#f2a600', 'Bad': '#ec4647'}
for c in ('Good', 'Normal', 'Bad'):
    d = S[S.기대 == c]; ax.scatter(d.기존_Good비율, d.새C_평균, s=36, color=col[c], label=f'기대 {c} ({len(d)})', edgecolor='white', linewidth=0.8)
ax.axhline(85, color='#999', lw=0.8, ls=':'); ax.axhline(50, color='#999', lw=0.8, ls=':')
ax.set_xlabel('기존: 변형 구간에서 Good 으로 보낸 비율 (%)'); ax.set_ylabel('새 신뢰도 C 평균 (%)'); ax.set_title('162개 RGB 시나리오: 기존 판정 vs 새 신뢰도', fontsize=11)
ax.legend(frameon=False, loc='lower right'); ax.grid(color='#eee')
for s_ in ('top', 'right'): ax.spines[s_].set_visible(False)
for _, r in S[(S.기대 == 'Bad') & (S.기존_Good비율 > 50)].iterrows(): ax.annotate(r.sid, (r.기존_Good비율, r.새C_평균), fontsize=7, color='#666', xytext=(3, 3), textcoords='offset points')
fig.tight_layout(); fig.savefig('결과/20261202_2208_RGB시나리오_평가/4_RGB_시나리오_산점도.png', dpi=130); plt.close(fig)
# 그림 5: RGB 프레임 보정
g = F.groupby('Cb').agg(c=('C', 'mean'), a=('ok', 'mean'), n=('C', 'size')).dropna()
fig, ax = plt.subplots(figsize=(5.2, 4.6)); ax.plot([0, 100], [0, 100], color='#bbb', lw=1, ls='--', label='완벽한 일치')
ax.plot(g.c.values, g.a.values * 100, '-o', color='#257de0', lw=2, ms=8, label='새 신뢰도 C (실제 RGB)')
for _, r in g.iterrows(): ax.annotate('%d' % r.n, (r.c, r.a * 100), textcoords='offset points', xytext=(6, -12), fontsize=8, color='#666')
ax.set_xlabel('계산한 신뢰도 (%)'); ax.set_ylabel('원본 경로와 0.2 m 이내였던 비율 (%)'); ax.set_xlim(0, 102); ax.set_ylim(0, 102); ax.grid(color='#eee'); ax.legend(frameon=False, loc='upper left')
ax.set_title('RGB 변형 프레임: 신뢰도 vs 실제', fontsize=11)
for s_ in ('top', 'right'): ax.spines[s_].set_visible(False)
fig.tight_layout(); fig.savefig('결과/20261202_2208_RGB시나리오_평가/5_RGB_보정곡선.png', dpi=130); plt.close(fig)
