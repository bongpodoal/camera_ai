#!/usr/bin/env python3
"""차선 신뢰도 점수표 (0~100 %) + 판정 전환 기준 (내려갈 때 · 올라갈 때)
1) 조건 점수: 세부조건(detail_conditions.C) 마다 실제 RGB 데이터에서 '경로가 0.3 m 넘게 틀리거나 경로 없음' 비율로 점수.
   등급 구간 안에서만 움직임:  Good 90~100 = 100 − 틀림%  ·  Normal 60~89 = 89 − 틀림%  ·  Bad 0~59 = 59 × (1 − 틀림%/100)
   데이터 없는 조건 = Good 95 · Normal 75 · Bad 30 (제안값)
2) 프레임 신뢰도 = 그 프레임에 걸린 조건 점수 중 가장 낮은 값 (가장 나쁜 조건이 신뢰도를 정함)
3) 판정 = 신뢰도 + 직전 판정 (내려갈 때는 즉시, 올라갈 때는 더 높은 점수를 몇 프레임 연속)
결과: 결과/20261203_1457_신뢰도점수_v1/ (조건별_점수표.csv · 전환기준.csv · 점수구간별_실제틀림.csv · 전환기준_후보비교.csv)"""
import os, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
import frame_cases as FC, detail_conditions as DC, easy_text as EZ
OUT = '결과/20261203_1457_신뢰도점수_v1'; os.makedirs(OUT, exist_ok=True)
BAND = {'Good': (90, 100), 'Normal': (60, 89), 'Bad': (0, 59)}
NODATA = {'Good': 95, 'Normal': 75, 'Bad': 30}


def cond_score(st, n, e):
    if n < 20: return NODATA[st], '데이터 없음·적음 → 제안값'
    if st == 'Good': v = 100 - e
    elif st == 'Normal': v = 89 - e
    else: v = 59 * (1 - e / 100)
    lo, hi = BAND[st]; return int(round(min(max(v, lo), hi))), f'실제 {n}장 중 {e:.1f}% 틀림'


# ---------- A 분류: 좌우 상태 × 이어진 프레임 (직전 판정과 무관한 '내려가는' 줄만 — 올라가는 줄은 전환 기준이 대신함)
def a_class(d):
    """프레임마다 A 조건 ID 목록 (조합 줄 1개 + 경로 줄 0~1개)"""
    CS = FC.CASES; ids = []
    P = {k: CS[CS.조합 == k].ID.tolist() for k in ('경로유지', '경로없음', '직진보정')}
    for _, g in d.groupby('sid', sort=False):
        key = None; n = 0; hold = 0
        for r in g.itertuples():
            l, rr = r.l, r.r; sc = min(r.score_l, r.score_r); ps = int(r.path_state) if np.isfinite(r.path_state) else 0
            k = FC.side_case(l, rr, sc); n = n + 1 if k == key else 1; key = k
            hold = hold + 1 if ps == 2 else 0
            m = CS[(CS.직전 == 'Good/Normal') & (CS.조합 == k[0]) & (CS.쪽 == k[1]) & (CS.점수 == k[2]) & (CS.시작 <= n) & (CS.끝.isna() | (CS.끝 >= n))]
            x = [m.ID.iloc[0]] if len(m) else []
            if ps == 0: x.append(P['경로없음'][0])
            elif ps == 3: x.append(P['직진보정'][0])
            if hold: x.append(P['경로유지'][0] if hold <= 5 else P['경로유지'][1])
            ids.append(x)
    return ids


R = pd.read_pickle('scen/signals.pkl').sort_values(['sid', 'frame']).reset_index(drop=True)
R['bad'] = (R.e5 > 0.3) | ~np.isfinite(R.e5)
d = FC.apply(R, 'sid')
CS = FC.CASES.set_index('ID')
aid = a_class(d)
DUP = lambda c: c['분류'].startswith(('F.', 'M.')) or c['신호'].startswith(('path_valid', 'center_state', 'center_score'))
# 좌우 상태(A)와 1:1 로 겹치는 신호 — T7 출처(1=H·2=L·0=V/X) · path_valid(L·X 있으면 0) · center_state(X 쪽) · center_score(V_H 점수·L 카운트) · H/H 뒤 경과 → 점수에서 뺌
others = [i for i, c in enumerate(DC.C) if not c.get('_case') and not DUP(c)]
dups = [i for i, c in enumerate(DC.C) if not c.get('_case') and DUP(c)]
S = DC.sel_matrix(d)[:, others]
ok = d.ref_ok.values; bad = d.bad.values

# ---------- 1) 조건별 점수 · 2) 프레임 신뢰도 = 걸린 조건 점수 최소
#  점수 맞추기: 처음엔 조건이 걸린 모든 프레임의 틀림 비율 → 그다음부터는 '그 조건이 신뢰도를 정한(가장 낮은) 프레임'의 틀림 비율로 6번 반복
aIDs = [i for i in CS.index if CS.loc[i, '직전'] in ('Good/Normal', 'any') and CS.loc[i, '조합'] != '무효']
keys = [('A', c) for c in aIDs] + [('O', j) for j in range(len(others))]
st_of = {k: (FC.SN[CS.loc[k[1], '판정']] if k[0] == 'A' else DC.C[others[k[1]]]['판정']) for k in keys}
Am = {c: np.array([c in x for x in aid]) for c in aIDs}
mask = {k: (Am[k[1]] if k[0] == 'A' else S[:, k[1]]) for k in keys}
score_of = {}; why_of = {}; stat_of = {}
for k in keys:
    m = mask[k] & ok; n = int(m.sum()); e = bad[m].mean() * 100 if n else 0
    score_of[k], why_of[k] = cond_score(st_of[k], n, e); stat_of[k] = (n, e, False)
M = np.stack([mask[k] for k in keys], 1)
for it in range(6):
    V = np.array([score_of[k] for k in keys], float)
    W = np.where(M, V[None, :], 101.0); dec = W.argmin(1); conf = W.min(1); conf[conf > 100] = 100
    for q, k in enumerate(keys):
        m = (dec == q) & M[:, q] & ok; n = int(m.sum())
        if n >= 20: e = bad[m].mean() * 100; score_of[k], why_of[k] = cond_score(st_of[k], n, e); why_of[k] = f'이 조건이 신뢰도를 정한 {n}장 중 {e:.1f}% 틀림'; stat_of[k] = (n, e, True)
d['신뢰도'] = conf
d['신뢰도_정한조건'] = [CS.loc[keys[q][1], '조건'] if keys[q][0] == 'A' else DC.C[others[keys[q][1]]]['조건'] for q in dec]
CAT = {'A': '좌우 차선 종류·이어진 프레임', 'B': '차선 확신도', 'C': '보이는 길이', 'D': '보이기 시작하는 거리', 'E': '차선 흔들림', 'F': 'T7 출처',
       'G': '차로 폭', 'H': '차로 폭 변화', 'I': '좌우 평행', 'J': '경로 모양', 'K': '선 개수', 'L': '후처리 표시', 'M': '양쪽 실측 끊긴 시간', 'N': '1프레임 봐주기'}
DUPWHY = {'src': '좌우 차선 종류와 같은 내용 (출처 1 = 항상 H, 2 = L, 0 = V 또는 X) → 점수에서 뺌 (두 번 깎지 않으려고)',
          'path_valid': '좌우 차선 종류와 같은 내용 (L 이나 X 가 있으면 항상 0) → 점수에서 뺌 (두 번 깎지 않으려고)',
          'center_state': '좌우 차선 종류와 같은 내용 (X 인 쪽이 어디인지만 알려줌) → 점수에서 뺌 (두 번 깎지 않으려고)',
          'center_score': '좌우 차선 종류와 같은 내용 (V_H 점수·L 남은 횟수를 그대로 옮긴 값) → 점수에서 뺌 (두 번 깎지 않으려고)',
          'tHH': '좌우 차선 종류의 "몇 프레임째" 와 같은 내용 → 점수에서 뺌 (두 번 깎지 않으려고)'}
easy_of = {}
def row_A(c, sc, stat, n_all, n_dec):
    return dict(판정=FC.SN[c.판정], 분류=CAT['A'], 조건=EZ.case_sentence(c.조건), 무엇을보나='왼쪽·오른쪽 차선이 각각 어떤 차선인지 (H 카메라로 봄 · L 예측 · V 가상 · X 없음)와 그 상태가 몇 프레임째인지',
                평소값='양쪽 다 카메라로 봄 (H/H)', 점수=sc, 왜=EZ.why_level(FC.SN[c.판정]), 바꾼점='', 계산=EZ.score_how(FC.SN[c.판정], *stat), 걸린=n_all, 정한=n_dec, 코드이름=c.조건)
def row_O(c, sc, stat, n_all, n_dec, dup=False):
    cond, what, usual, adj = EZ.cond_sentence(c)
    return dict(판정=c['판정'], 분류=CAT[c['분류'][0]], 조건=cond, 무엇을보나=what, 평소값=usual, 점수=sc,
                왜=DUPWHY[c['col']] if dup else EZ.why_level(c['판정']), 바꾼점=adj, 계산='' if dup else EZ.score_how(c['판정'], *stat), 걸린=n_all, 정한=n_dec, 코드이름=c['조건'])
rows = []
for q, k in enumerate(keys):
    na = int((mask[k] & ok).sum()); nd = int(((dec == q) & ok).sum())
    r = row_A(CS.loc[k[1]], score_of[k], stat_of[k], na, nd) if k[0] == 'A' else row_O(DC.C[others[k[1]]], score_of[k], stat_of[k], na, nd)
    rows.append(r); easy_of[q] = r['조건']
for i in dups:
    rows.append(row_O(DC.C[i], '', None, '', '', dup=True))
d['신뢰도_정한조건_쉬운말'] = [easy_of[q] for q in dec]
T = pd.DataFrame(rows)

# ---------- 3) 전환 기준
def run_states(d, g_dn, b_dn, b_up, b_up_n, g_up, g_up_n, d_up=None, d_up_n=None):
    """내려갈 때: 신뢰도 < g_dn → Normal · < b_dn → Bad (즉시)
       올라갈 때: Bad → Normal = 신뢰도 ≥ b_up 가 b_up_n 프레임 연속 · Normal → Good = 신뢰도 ≥ g_up 가 g_up_n 프레임 연속 (Bad → Good 은 Normal 을 거침)"""
    st = np.empty(len(d), int); C = d.신뢰도.values; sid = d.sid.values; s = 1; ub = ug = uz = 0
    for k in range(len(d)):
        if k == 0 or sid[k] != sid[k - 1]: s = 1; ub = ug = uz = 0
        c = C[k]
        want = 1 if c >= g_dn else (2 if c >= b_dn else 3)
        if want > s: s = want; ub = ug = uz = 0                             # 내려감: 즉시
        elif s == 3:
            ub = ub + 1 if c >= b_up else 0
            uz = uz + 1 if (d_up is not None and c >= d_up) else 0
            if d_up is not None and uz >= d_up_n: s = 1; ub = ug = uz = 0      # Bad → Good 바로
            elif ub >= b_up_n: s = 2; ub = uz = 0; ug = 1 if c >= g_up else 0
        elif s == 2:
            ug = ug + 1 if c >= g_up else 0
            if ug >= g_up_n: s = 1; ug = 0
        st[k] = s
    return st


def metrics(d, st):
    ok = d.ref_ok.values; b = d.bad.values; sid = d.sid.values
    sw = ((st[1:] != st[:-1]) & (sid[1:] == sid[:-1])).sum()
    danger = ((st < 3) & b & ok).sum()                                       # 카메라로 보내는데 틀린 경로
    lost = ((st == 3) & ~b & ok).sum()                                       # 맞는 경로인데 GPS 로 넘김
    gerr = b[(st == 1) & ok].mean() * 100; nerr = b[(st == 2) & ok].mean() * 100
    # 틀림이 시작된 뒤 Bad 까지 걸린 프레임 (틀림 구간마다)
    late = []
    for s_ in np.unique(sid):
        ix = np.where(sid == s_)[0]; bb = b[ix] & ok[ix]; ss = st[ix]
        k = 0
        while k < len(ix):
            if bb[k] and (k == 0 or not bb[k - 1]):
                j = k
                while j < len(ix) and ss[j] < 3 and bb[j]: j += 1
                late.append(j - k); k = j
            k += 1
    late = np.array(late) if late else np.array([0])
    return dict(위험프레임=int(danger), 맞는데_Bad=int(lost), Good중_틀림pct=round(gerr, 2), Normal중_틀림pct=round(nerr, 1),
                Bad까지_중앙프레임=float(np.median(late)), Bad까지_최대프레임=int(late.max()), 판정바뀜_횟수=int(sw),
                Good_pct=round((st == 1).mean() * 100, 1), Normal_pct=round((st == 2).mean() * 100, 1), Bad_pct=round((st == 3).mean() * 100, 1))


cand = []
for g_dn in (85, 90):
    for b_dn in (50, 60):
        for b_up, b_up_n in ((b_dn, 1), (70, 3), (70, 5), (75, 5), (80, 5), (75, 10)):
            for g_up, g_up_n in ((g_dn, 1), (95, 2), (95, 3), (98, 3), (95, 5)):
                st = run_states(d, g_dn, b_dn, b_up, b_up_n, g_up, g_up_n)
                cand.append(dict(Good_내려감_미만=g_dn, Bad_내려감_미만=b_dn, Bad에서_Normal_이상=b_up, Bad에서_Normal_프레임=b_up_n,
                                 Normal에서_Good_이상=g_up, Normal에서_Good_프레임=g_up_n, **metrics(d, st)))
K = pd.DataFrame(cand)
K.to_csv(f'{OUT}/전환기준_후보비교.csv', index=False, encoding='utf-8-sig')
old = d.status.values.astype(int); fc = d.new.values.astype(int)
print('기존 status', metrics(d, old)); print('프레임케이스(56)', metrics(d, fc))
print(K.sort_values('위험프레임').head(5).to_string(index=False)); print('--- 위험 ≤ 프레임케이스 중 맞는데 Bad 적은 순');
print(K[K.위험프레임 <= metrics(d, fc)['위험프레임']].sort_values(['맞는데_Bad', '판정바뀜_횟수']).head(15).to_string(index=False))

# 점수 구간별 실제 틀림
bins = [0, 10, 20, 30, 40, 50, 55, 60, 65, 70, 75, 80, 85, 90, 95, 98, 101]
d['구간'] = pd.cut(d.신뢰도, bins, right=False)
Z = d[d.ref_ok].groupby('구간').agg(프레임=('bad', 'size'), 틀림pct=('bad', lambda x: round(x.mean() * 100, 1)),
                                  주된조건=('신뢰도_정한조건_쉬운말', lambda s: s.value_counts().index[0] if len(s) else '')).reset_index()
Z['구간'] = Z.구간.astype(str); Z.to_csv(f'{OUT}/점수구간별_실제틀림.csv', index=False, encoding='utf-8-sig'); print(Z.to_string(index=False))
d.to_pickle('scen/confidence.pkl'); T.to_pickle('scen/cond_score.pkl')

# ---------- 4) 최종 기준 (위 후보 비교에서 고름) · 결과 파일
G_DN, B_DN, B_UP, B_UP_N, G_UP, G_UP_N, D_UP, D_UP_N = 85, 60, 80, 5, 95, 3, 95, 5
st = run_states(d, G_DN, B_DN, B_UP, B_UP_N, G_UP, G_UP_N, D_UP, D_UP_N); d['판정'] = st
def lv(v): return '' if v == '' else ('Good' if v >= G_DN else ('Normal' if v >= B_DN else 'Bad'))
SPEAK = {'Good': 'Good (카메라 · 정상 속도)', 'Normal': 'Normal (카메라 · 속도 그대로)', 'Bad': 'Bad (GPS 로 넘김)'}
T['_o'] = T.판정.map({'Good': 0, 'Normal': 1, 'Bad': 2}); T['_d'] = T.점수.eq('')
T = T.sort_values(['_d', '_o'], kind='stable').drop(columns=['_o', '_d'])
T.insert(0, 'ID', [f'{s[0]}{n:03d}' for s, n in zip(T.판정, T.groupby('판정').cumcount() + 1)])
T.insert(5, '이 점수면', [('점수 계산에서 뺌 (중복)' if v == '' else SPEAK[lv(v)]) for v in T.점수])
def data_txt(r):
    if r.점수 == '': return ''
    n, nd = r.걸린, r.정한
    return f'이 조건이 걸린 프레임 {n}장' + (f' (그중 {nd}장은 이 조건이 가장 낮은 점수라서 그 프레임 신뢰도가 됨)' if nd else '')
T['실제 데이터'] = T.apply(data_txt, axis=1)
T = T.rename(columns={'조건': '조건 (쉬운 말)', '평소값': '평소 값', '점수': '신뢰도 점수 (%)', '왜': '왜 이 판정인가',
                      '바꾼점': '처음 설계에서 바꾼 점', '계산': '점수는 어떻게 나왔나', '코드이름': '코드 속 조건 이름'})
T = T.rename(columns={'무엇을보나': '무엇을 보는가'}).drop(columns=['걸린', '정한'])
T = T[['ID', '판정', '분류', '조건 (쉬운 말)', '신뢰도 점수 (%)', '이 점수면', '왜 이 판정인가', '처음 설계에서 바꾼 점', '무엇을 보는가', '평소 값', '실제 데이터', '점수는 어떻게 나왔나', '코드 속 조건 이름']]
T.to_csv(f'{OUT}/조건별_점수표.csv', index=False, encoding='utf-8-sig')

RULES = pd.DataFrame([
    dict(순서=1, 방향='내려감', 바뀜='Good → Normal', 언제=f'신뢰도가 {G_DN}점 밑으로 떨어지는 순간 (1프레임만에 바로)',
         쉬운설명='점수가 85점 아래로 한 번만 떨어져도 바로 Normal 로 내려감 (속도는 그대로, 지켜보는 상태). 기다리지 않음.',
         왜=f'85~89점이었던 프레임은 실제로 1 %만 틀려서 Good 과 같은 수준. 처음엔 90점을 기준으로 했는데, 그러면 Good·Normal 이 1,000번 넘게 왔다 갔다 해서 85점으로 낮춤.'),
    dict(순서=2, 방향='내려감', 바뀜='Good·Normal → Bad', 언제=f'신뢰도가 {B_DN}점 밑으로 떨어지는 순간 (1프레임만에 바로)',
         쉬운설명='점수가 60점 아래로 한 번만 떨어져도 바로 Bad 로 내려가서 GPS 로 넘김 (GPS 준비 안 됐으면 정지). Good 에서도 Normal 을 거치지 않고 바로 감.',
         왜='Bad 를 늦게 주면 경로가 틀린 채로 차가 벗어나서, GPS 로 넘겨도 GPS 가 따라잡을 수 없는 거리까지 갈 수 있음. 그래서 기다리지 않음.'),
    dict(순서=3, 방향='올라감', 바뀜='Bad → Normal (카메라로 돌아옴)', 언제=f'신뢰도 {B_UP}점 이상이 {B_UP_N}프레임 연속 (1.0 s)',
         쉬운설명='Bad 로 떨어진 기준(60점)보다 20점 높은 80점을 1초 동안 계속 유지해야 카메라로 돌아옴. 중간에 한 번이라도 80점 밑이면 처음부터 다시 셈.',
         왜='60점만 넘으면 바로 돌아오게 하면 60점 근처에서 Bad·Normal 이 계속 바뀜. 80점 5프레임으로 하니 위험 프레임(카메라로 보내는데 틀린 경로)이 84장에서 70장으로 줄었음.'),
    dict(순서=4, 방향='올라감', 바뀜='Normal → Good', 언제=f'신뢰도 {G_UP}점 이상이 {G_UP_N}프레임 연속 (0.6 s)',
         쉬운설명='양쪽 차선을 카메라로 제대로 보는 수준(95점 이상)을 0.6초 계속 유지해야 Good 으로 올라감. 중간에 한 번이라도 95점 밑이면 처음부터 다시 셈.',
         왜='바로 올리면 Normal 판정 중 틀린 비율이 3.7 %, 3프레임 확인하면 1.9 %로 줄어듦.'),
    dict(순서=5, 방향='올라감', 바뀜='Bad → Good (바로)', 언제=f'신뢰도 {D_UP}점 이상이 {D_UP_N}프레임 연속 (1.0 s)',
         쉬운설명='Bad 에 있는 동안 양쪽 차선을 카메라로 제대로 보는 수준(95점 이상)이 1초 계속되면 Normal 을 거치지 않고 바로 Good 으로 올라감. 95점은 안 되지만 80점 이상이 1초 계속되면 Normal 로 올라감(위 3번). 둘 다 같은 프레임에 되면 Good 이 먼저.',
         왜='처음엔 Bad → Good 을 막고 Normal 을 꼭 거치게 했음(가장 빨라도 7프레임). 데이터로 보니 95점 이상 5프레임 연속으로 바로 올린 46번은 직후 1초 동안 2.2 %만 틀렸고, 위험 프레임은 70장 그대로, 판정 바뀜은 356 → 311번으로 줄어서 바로 올라가게 바꿈. 6프레임 이상으로 잡으면 3번(80점 5프레임)이 먼저 걸려 바로 올라가는 일이 없음.')])
RULES = RULES.rename(columns={'바뀜': '어떻게 바뀌나', '언제': '언제 바뀌나', '쉬운설명': '쉬운 설명', '왜': '왜 이렇게 정했나'})
RULES.to_csv(f'{OUT}/전환기준.csv', index=False, encoding='utf-8-sig')

# 점수 구간별 실제 틀림 (쉬운 말)
Z2 = d[d.ref_ok].groupby(pd.cut(d[d.ref_ok].신뢰도, [0, 10, 20, 30, 40, 50, 60, 70, 80, 85, 90, 95, 101], right=False)).agg(
    프레임=('bad', 'size'), 틀림=('bad', 'mean'), 주된=('신뢰도_정한조건_쉬운말', lambda s: s.value_counts().index[0] if len(s) else ''))
Z2 = Z2.reset_index()
Z2 = pd.DataFrame({'신뢰도 점수': [f'{int(i.left)}~{min(int(i.right) - 1, 100)}점' for i in Z2.구간 if True] if '구간' in Z2 else [f'{int(i.left)}~{min(int(i.right) - 1, 100)}점' for i in Z2.iloc[:, 0]],
                   '이 점수면': [SPEAK[lv(int(i.left))] for i in Z2.iloc[:, 0]],
                   '프레임 수': Z2.프레임.values, '경로가 0.3 m 넘게 틀린 비율 (%)': (Z2.틀림 * 100).round(1).values,
                   '쉬운 설명': [('해당 프레임 없음' if n == 0 else f'이 점수였던 {n}장 중 {int(round(t * n))}장에서 경로가 0.3 m 넘게 틀렸음') for n, t in zip(Z2.프레임, Z2.틀림.fillna(0))],
                   '이 점수를 주로 만든 조건': Z2.주된.values})
Z2.to_csv(f'{OUT}/점수구간별_실제틀림.csv', index=False, encoding='utf-8-sig')

# 기존과 비교 (항목을 줄로)
M3 = [metrics(d, old), metrics(d, fc), metrics(d, st)]
ITEMS = [('위험프레임', '위험 프레임 (장)', '카메라로 달리라고 보냈는데 실제 경로는 0.3 m 넘게 틀린 프레임. 적을수록 좋음 (가장 중요)'),
         ('맞는데_Bad', '맞는 경로인데 Bad (장)', '경로는 맞았는데 Bad 를 줘서 GPS 로 넘긴 프레임. 적을수록 좋음 (안전에는 문제 없고 카메라를 덜 쓰는 것)'),
         ('Good중_틀림pct', 'Good 판정 중 틀린 비율 (%)', 'Good 이라고 했는데 실제 경로가 틀린 비율'),
         ('Normal중_틀림pct', 'Normal 판정 중 틀린 비율 (%)', 'Normal 이라고 했는데 실제 경로가 틀린 비율'),
         ('Bad까지_최대프레임', '틀리기 시작해서 Bad 까지 가장 늦은 경우 (프레임)', '경로가 틀리기 시작한 뒤 Bad 가 나올 때까지 가장 오래 걸린 경우. 1프레임 = 0.2 s'),
         ('판정바뀜_횟수', '판정이 바뀐 횟수', 'Good·Normal·Bad 가 바뀐 횟수. 너무 많으면 상태 표시가 자주 깜빡임'),
         ('Good_pct', 'Good 비율 (%)', ''), ('Normal_pct', 'Normal 비율 (%)', ''), ('Bad_pct', 'Bad 비율 (%)', '')]
CMP = pd.DataFrame([{'항목': nm, '뜻': tx, '기존 후처리 status': M3[0][k], '프레임 케이스 56개 (이전 방식)': M3[1][k], '신뢰도 점수 + 상태기 (이번)': M3[2][k]} for k, nm, tx in ITEMS]).astype(object)
CMP.to_csv(f'{OUT}/기존과_비교.csv', index=False, encoding='utf-8-sig'); print(CMP.to_string(index=False))

# 후보 비교 (열 이름 쉬운 말 + 한 줄 요약)
K2 = K.copy()
K2.insert(0, '기준 요약', [f'{a}점 밑 Normal · {b}점 밑 Bad · Bad 에서 {c}점 {e}프레임 연속이면 Normal · Normal 에서 {f}점 {g}프레임 연속이면 Good'
                       for a, b, c, e, f, g in zip(K.Good_내려감_미만, K.Bad_내려감_미만, K.Bad에서_Normal_이상, K.Bad에서_Normal_프레임, K.Normal에서_Good_이상, K.Normal에서_Good_프레임)])
K2['고른 기준'] = ['← 이번에 고른 것' if (a, b, c, e, f, g) == (G_DN, B_DN, B_UP, B_UP_N, G_UP, G_UP_N) else ''
                for a, b, c, e, f, g in zip(K.Good_내려감_미만, K.Bad_내려감_미만, K.Bad에서_Normal_이상, K.Bad에서_Normal_프레임, K.Normal에서_Good_이상, K.Normal에서_Good_프레임)]
K2 = K2.rename(columns={'Good_내려감_미만': 'Good→Normal 점수 (미만)', 'Bad_내려감_미만': '→Bad 점수 (미만)', 'Bad에서_Normal_이상': 'Bad→Normal 점수 (이상)',
                        'Bad에서_Normal_프레임': 'Bad→Normal 연속 프레임', 'Normal에서_Good_이상': 'Normal→Good 점수 (이상)', 'Normal에서_Good_프레임': 'Normal→Good 연속 프레임',
                        '위험프레임': '위험 프레임 (장)', '맞는데_Bad': '맞는 경로인데 Bad (장)', 'Good중_틀림pct': 'Good 중 틀린 비율 (%)', 'Normal중_틀림pct': 'Normal 중 틀린 비율 (%)',
                        'Bad까지_중앙프레임': '틀린 뒤 Bad 까지 보통 (프레임)', 'Bad까지_최대프레임': '틀린 뒤 Bad 까지 가장 늦게 (프레임)', '판정바뀜_횟수': '판정 바뀐 횟수',
                        'Good_pct': 'Good 비율 (%)', 'Normal_pct': 'Normal 비율 (%)', 'Bad_pct': 'Bad 비율 (%)'})
K2 = K2.sort_values(['고른 기준', '위험 프레임 (장)'], ascending=[False, True])
K2.to_csv(f'{OUT}/전환기준_후보비교.csv', index=False, encoding='utf-8-sig')
d.to_pickle('scen/confidence.pkl')
