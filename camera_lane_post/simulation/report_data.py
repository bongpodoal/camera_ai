#!/usr/bin/env python3
"""보고용 수치·그림: (1) 시뮬 검증 데이터의 케이스별 표 (2) 단계(레벨) 표·히스테리시스 (3) 실차 칩 기록(표준 데이터 4506장)에 적용.
결과: 결과/*.csv, 결과/*.png, 결과/20261202_2134_실차신뢰도_첫분석/요약.txt"""
import os, json, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import conf_model as M
from features import build
from matplotlib import font_manager as _fm; _fm.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc'); plt.rcParams['font.family'] = _fm.FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc').get_name(); plt.rcParams['axes.unicode_minus'] = False
O = '결과'; os.makedirs(O, exist_ok=True); out = open(O + '/요약.txt', 'w')
def P(*a):
    s = ' '.join(str(x) for x in a); print(s); out.write(s + '\n')
T = json.load(open('tables.json'))['TABLES']
NM = {0: 'X', 1: 'H', 2: 'L', 3: 'V_H', 4: 'V_L'}
LV = [(95, 'A 최상'), (85, 'B 양호'), (70, 'C 보통'), (50, 'D 주의'), (11, 'E 위험'), (-1, 'F 상실')]
def level(C): return np.select([C >= t for t, _ in LV], [n for _, n in LV], 'F 상실')
def new3(C): return np.where(C >= 85, 1, np.where(C >= 50, 2, 3))           # 새 3단계: Good ≥85 · Normal 50~85 · Bad <50
def hyst(st, fr, up_n=3):
    """내려갈 때는 즉시, 올라갈 때는 더 좋은 판정이 up_n 프레임 연속일 때"""
    o = np.empty(len(st), int); cur = st[0]; run = 0
    for i, s in enumerate(st):
        if i and fr[i] - fr[i - 1] != 1: cur = s; run = 0
        if s > cur: cur = s; run = 0                  # 숫자 클수록 나쁨 (1 Good, 3 Bad)
        elif s < cur:
            run += 1
            if run >= up_n: cur = s; run = 0
        else: run = 0
        o[i] = cur
    return o
def flips(st, fr):
    br = np.r_[True, np.diff(fr) != 1]
    return int(((np.r_[0, np.diff(st)] != 0) & ~br).sum())

# ---------------- (1) 시뮬 검증
v = pd.read_pickle('sim_val/feat_C.pkl')
v['pair'] = [NM[a] + '/' + NM[b] for a, b in zip(v.status_l, v.status_r)]
v['lv'] = level(v.C); v['new3'] = new3(v.C); v['new3h'] = hyst(v.new3.values, v.frame.values)
k = M.keys(v); v['base'] = k.base
pc = lambda e, q: np.percentile(e[np.isfinite(e)], q) if np.isfinite(e).any() else np.nan
agg = dict(프레임=('C', 'size'), 신뢰도평균=('C', 'mean'), 실제_02m이내=('ok', lambda x: x.mean() * 100),
           오차중앙_m=('e5', 'median'), 오차90_m=('e5', lambda e: pc(e, 90)), 위험_05m초과=('e5', lambda e: (e > 0.5).mean() * 100))
cs = v.groupby('base').agg(**agg).round(2).sort_values('신뢰도평균', ascending=False)
cs.to_csv(O + '/시뮬_케이스별.csv', encoding='utf-8-sig'); P('== 시뮬 검증: 케이스별 (기본값 칸)'); P(cs.to_string())
lv = v.groupby('lv').agg(**agg).round(2); lv.to_csv(O + '/시뮬_단계별.csv', encoding='utf-8-sig'); P('== 시뮬 검증: 단계별'); P(lv.to_string())
ol = v.groupby('status').agg(**agg).round(2); P('== 시뮬 검증: 기존 status 별 (1 Good 2 Normal 3 Bad)'); P(ol.to_string())
nl = v.groupby('new3').agg(**agg).round(2); P('== 시뮬 검증: 새 3단계 (Good≥85 Normal 50~85 Bad<50)'); P(nl.to_string())
P('== 시뮬 검증: 기존 vs 새 3단계 교차 (행 기존, 열 새)'); P(pd.crosstab(v.status, v.new3).to_string())
mins = len(v) / 5 / 60
P('상태 바뀜 횟수/분: 기존 %.1f · 새(즉시) %.1f · 새(히스테리시스 올라갈 때 3프레임) %.1f' % (
    flips(v.status.values, v.frame.values) / mins, flips(v.new3.values, v.frame.values) / mins, flips(v.new3h.values, v.frame.values) / mins))
for name, s in (('기존', v.status.values), ('새', v.new3h.values)):
    g = s == 1; P('%s Good 인데 실제 0.5 m 초과 %.2f%% · Good 인데 경로 없음 %d프레임' % (name, (v.e5[g] > 0.5).mean() * 100, int((v.path_state[g] == 0).sum())))
# 조건별 감점 예시: 단일 조건 사례 (실제 데이터 행에서)
ex = []
def pick(q, label):
    r = v.query(q)
    if len(r): ex.append(dict(사례=label, 프레임=len(r), 신뢰도평균=r.C.mean(), 실제_02m이내=r.ok.mean() * 100, 오차중앙=r.e5.median()))
pick("base=='HH|0' and confL>=0.25 and confR>=0.25 and dW<0.1 and n_extra==0 and jump<0.05", 'H/H · conf≥0.25 · 폭 일정 · 가짜 없음 · 안정')
pick("base=='HH|0' and (confL<0.15 or confR<0.15)", 'H/H 지만 한쪽 conf<0.15')
pick("base=='HH|0' and dW>0.8", 'H/H 지만 폭 잔차 >0.8 m')
pick("base=='HH|0' and n_extra>=1", 'H/H 지만 남는 후보(가짜선) 있음')
pick("base=='HH|0' and jump>0.1", 'H/H 지만 경로 튐 >0.1 m')
pick("base=='H+V_H|3' and tHH<=0.4", 'H+V_H · 점수 9~10 · 막 바뀜(≤0.4 s)')
pick("base=='H+V_H|3' and tHH>4", 'H+V_H · 점수 9~10 · H/H 끊긴 지 4 s 넘음')
pick("base=='H+V_H|0'", 'H+V_H · 점수 <4')
pick("base=='H+V_L|0'", 'H+V_L · 점수 <4')
pick("base=='HOLD|0'", '경로 유지 0~0.4 s')
pick("base=='HOLD|4'", '경로 유지 1.6~2 s')
pick("base=='V/V|0'", '유효 경로지만 양쪽 다 가상(V/V)')
pick("base=='직진|0'", '직진 보정 (차선 안 봄)')
pick("base=='없음|0'", '경로 없음')
ex = pd.DataFrame(ex).round(2); ex.to_csv(O + '/시뮬_조건사례.csv', encoding='utf-8-sig', index=False); P('== 조건 사례'); P(ex.to_string(index=False))

# 그림 1: 보정 (예측 신뢰도 vs 실제)
b = pd.cut(v.C, [-0.1, 10, 50, 60, 70, 80, 90, 95, 100.1]); g = v.groupby(b).agg(c=('C', 'mean'), a=('ok', 'mean'), n=('C', 'size')).dropna()
fig, ax = plt.subplots(figsize=(5.2, 4.6))
ax.plot([0, 100], [0, 100], color='#bbbbbb', lw=1, ls='--', label='완벽한 일치')
ax.plot(g.c.values, g.a.values * 100, '-o', color='#257de0', lw=2, ms=8, label='새 신뢰도 C')
for _, r in g.iterrows(): ax.annotate('%d' % r.n, (r.c, r.a * 100), textcoords='offset points', xytext=(6, -12), fontsize=8, color='#666666')
ax.set_xlabel('계산한 신뢰도 (%)'); ax.set_ylabel('실제로 오차 0.2 m 이내였던 비율 (%)'); ax.set_xlim(0, 102); ax.set_ylim(0, 102)
ax.set_title('검증 시뮬 72,000프레임: 신뢰도 = 실제 확률', fontsize=11); ax.grid(color='#eeeeee'); ax.legend(frameon=False, loc='upper left')
for s in ('top', 'right'): ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig(O + '/1_보정곡선.png', dpi=130); plt.close(fig)

# ---------------- (3) 실차 칩 기록
R = os.path.expanduser('~/Desktop/실차_표준데이터전체_SHAVE6_T2_NCE1_20261202/1_디버깅모드_2502-7007_중복시도2_정상종료였음_판정오류/seg01/')
po = pd.read_csv(R + 'post.csv'); po = po[po.valid == 1]
r = build(pd.read_csv(R + 'cand.csv'), pd.read_csv(R + 'state.csv'), po)
r['C'] = M.apply(r, T); r['lv'] = level(r.C); r['new3'] = new3(r.C); r['new3h'] = hyst(r.new3.values, r.frame.values)
r['base'] = M.keys(r).base; r['pair'] = [NM[a] + '/' + NM[b] for a, b in zip(r.status_l, r.status_r)]
r['old_can'] = np.where(r.status <= 2, r.center_score * 10, 0)
r[['frame', 'status_l', 'status_r', 'score_l', 'score_r', 'path_state', 'path_age', 'confL', 'confR', 'dW', 'n_extra', 'jump', 'tHH', 'base', 'C', 'lv', 'status', 'new3', 'new3h', 'old_can']].round(3).to_csv(O + '/실차_프레임별_신뢰도.csv', index=False, encoding='utf-8-sig')
P('== 실차 칩 기록 (표준 데이터 2502~7007, %d프레임)' % len(r))
P('단계 분포:', r.lv.value_counts().sort_index().to_dict())
P('기존 status:', r.status.value_counts().sort_index().to_dict(), '· 새 3단계(히스테리시스):', pd.Series(r.new3h).value_counts().sort_index().to_dict())
P('== 실차: 기존 vs 새 3단계 교차 (행 기존, 열 새·히스테리시스)'); P(pd.crosstab(r.status, r.new3h).to_string())
cr = r.groupby('pair').agg(프레임=('C', 'size'), 기존Good비율=('status', lambda s: (s == 1).mean() * 100), 새신뢰도평균=('C', 'mean'),
                           새신뢰도최소=('C', 'min'), 경로없음=('path_state', lambda s: (s == 0).sum())).round(1).sort_values('프레임', ascending=False)
P('== 실차: 좌우 조합별'); P(cr.to_string()); cr.to_csv(O + '/실차_조합별.csv', encoding='utf-8-sig')
mins = len(r) / 5 / 60
P('실차 상태 바뀜/분: 기존 %.1f · 새(즉시) %.1f · 새(히스테리시스) %.1f' % (flips(r.status.values, r.frame.values) / mins, flips(r.new3.values, r.frame.values) / mins, flips(r.new3h.values, r.frame.values) / mins))
P('실차: 기존 Good 인데 경로 없음(path_state 0) %d프레임, 그중 L/L %d' % (((r.status == 1) & (r.path_state == 0)).sum(), ((r.status == 1) & (r.path_state == 0) & (r.pair == 'L/L')).sum()))

# 그림 2: 실차 시간 구간 (L/L 이 많은 60 s 창 찾기)
ll = ((r.pair == 'L/L') | (r.pair == 'X/X')).astype(int).rolling(300).sum().values
i1 = int(np.nanargmax(ll)); i0 = max(0, i1 - 299); w = r.iloc[i0:i1 + 1]
fig, (a1, a2) = plt.subplots(2, 1, figsize=(10, 5.2), sharex=True, gridspec_kw=dict(height_ratios=[2.2, 1]))
t = (w.frame - w.frame.iloc[0]) * 0.2
a1.plot(t.values, w.C.values, color='#257de0', lw=2, label='새 신뢰도 C (%)')
a1.plot(t.values, w.old_can.values, color='#f47230', lw=1.5, alpha=0.9, label='기존 CAN 신뢰도 (center_score×10)')
for y in (85, 50): a1.axhline(y, color='#999999', lw=0.8, ls=':')
a1.text(t.iloc[-1], 86, ' Good≥85', fontsize=8, color='#666666', va='bottom', ha='right'); a1.text(t.iloc[-1], 51, ' Normal≥50', fontsize=8, color='#666666', va='bottom', ha='right')
a1.set_ylabel('%'); a1.set_ylim(-3, 105); a1.legend(frameon=False, loc='lower left', fontsize=9); a1.grid(color='#eeeeee')
a1.set_title('실차 칩 기록 frame %d~%d (60 s): 좌우 상태와 신뢰도' % (w.frame.iloc[0], w.frame.iloc[-1]), fontsize=11)
a2.step(t.values, 4 - w.status.values, where='post', color='#f47230', lw=1.5, label='기존 status')
a2.step(t.values, 4 - w.new3h.values + 0.08, where='post', color='#257de0', lw=1.5, label='새 3단계 (히스테리시스)')
a2.set_yticks([1, 2, 3]); a2.set_yticklabels(['Bad', 'Normal', 'Good']); a2.set_xlabel('시간 (s)'); a2.legend(frameon=False, fontsize=8, loc='lower left', ncol=2); a2.grid(color='#eeeeee')
for a in (a1, a2):
    for s in ('top', 'right'): a.spines[s].set_visible(False)
# 좌우 조합 띠
cols = {'H/H': '#ffffff', 'L/L': '#ffd9c7', 'X/X': '#ffb3b3'}
for j in range(len(w)):
    pr = w.pair.iloc[j]
    if pr in ('L/L', 'X/X'): a1.axvspan(t.iloc[j], t.iloc[j] + 0.2, color=cols[pr], lw=0, zorder=0)
a1.text(0.99, 0.02, '배경: 연주황 L/L(T7 예측만) · 분홍 X/X(차선 없음)', transform=a1.transAxes, ha='right', fontsize=8, color='#666666')
fig.tight_layout(); fig.savefig(O + '/2_실차_시간구간.png', dpi=130); plt.close(fig)
P('그림 2 구간 frame', int(w.frame.iloc[0]), '~', int(w.frame.iloc[-1]))
# 그림 3: 실차 조합별 기존 Good 비율 vs 새 신뢰도 평균
top = cr[cr.프레임 >= 20]
fig, ax = plt.subplots(figsize=(8, 4))
x = np.arange(len(top)); ax.bar(x - 0.2, top.기존Good비율, 0.38, color='#f47230', label='기존: Good 으로 보낸 비율 (%)')
ax.bar(x + 0.2, top.새신뢰도평균, 0.38, color='#257de0', label='새 신뢰도 평균 (%)')
ax.set_xticks(x); ax.set_xticklabels(['%s\n(%d)' % (i, n) for i, n in zip(top.index, top.프레임)], fontsize=9)
ax.set_ylim(0, 122); ax.legend(frameon=False, fontsize=9, loc='upper left', ncol=2); ax.grid(axis='y', color='#eeeeee')
ax.set_title('실차 칩 기록: 좌우 상태 조합별 (괄호 = 프레임 수)', fontsize=11)
for s in ('top', 'right'): ax.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig(O + '/3_실차_조합별.png', dpi=130); plt.close(fig)
out.close()
