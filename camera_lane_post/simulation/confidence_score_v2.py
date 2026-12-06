#!/usr/bin/env python3
"""차선 신뢰도 점수 v2 — 프레임마다 깎는 방식 (v1 = confidence_score.py 결과는 그대로 둠)
v1 과 다른 점
 1) 점수 구간을 상태기 문턱에 맞춤:  Good 85~100 · Normal 60~84 · Bad 0~59   (v1: 90~100 · 60~89 · 0~59)
    → 조건표 판정 = 점수 구간 = 상태기 판정 이 항상 같음
 2) 왼쪽·오른쪽 같은 조건은 데이터를 합쳐 같은 점수
 3) 프레임 범위가 있는 Good·Normal 조건(예: 2~10프레임째)은 그 안에서 프레임마다 조금씩 깎아 마지막 프레임에 구간 바닥(Good 85 · Normal 60)에 닿음.
    구간 밖으로는 못 나감 → Normal 조건만으로는 절대 59점 이하가 안 됨. Bad 는 조건표의 Bad 조건이 걸릴 때만.
    끝이 없는 조건(예: 1프레임째부터 계속)과 Bad 조건은 깎지 않고 그대로.
상태기 문턱은 v1 과 같음 (85 / 60 · Bad→Normal 80×5 · Normal→Good 95×3 · Bad→Good 95×5)
결과: 결과/20261203_0201_신뢰도점수_v2_프레임감점/"""
import os, sys, shutil, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
import frame_cases as FC, detail_conditions as DC, easy_text as EZ
sys.path.insert(0, 'state_machine'); import lane_state_machine as SM
# 나눠 보기용 설정 (기본 = 제안한 v2 그대로)
BANDMODE = os.environ.get('V2_BAND', 'v2'); DECAY = os.environ.get('V2_DECAY', '1') == '1'; PROMOTE = os.environ.get('V2_PROMOTE', '1') == '1'
OUT = os.environ.get('V2_OUT', '결과/20261203_0201_신뢰도점수_v2_프레임감점'); os.makedirs(OUT, exist_ok=True)
BAND = {'Good': (85, 100), 'Normal': (60, 84), 'Bad': (0, 59)} if BANDMODE == 'v2' else {'Good': (90, 100), 'Normal': (60, 89), 'Bad': (0, 59)}
NODATA = {'Good': 95, 'Normal': 75, 'Bad': 30}
G_DN, B_DN, B_UP, B_UP_N, G_UP, G_UP_N, D_UP, D_UP_N = 85, 60, 80, 5, 95, 3, 95, 5


def base_score(st, n, e):
    if n < 20: return NODATA[st]
    v = {'Good': 100 - e, 'Normal': BAND['Normal'][1] - e, 'Bad': 59 * (1 - e / 100)}[st]
    lo, hi = BAND[st]; return int(round(min(max(v, lo), hi)))


def decayed(s0, st, a, b, n):
    """구간 안 n 프레임째 점수: a 프레임째 s0 → b 프레임째 구간 바닥 (직선). 끝 없는 조건·Bad·1프레임 구간은 그대로"""
    if not DECAY or st == 'Bad' or b is None or b <= a: return float(s0)
    floor = BAND[st][0]; s0 = max(s0, floor)
    return s0 - (s0 - floor) * (n - a) / (b - a)


# ---------- 데이터 (v1 이 만든 프레임 표를 그대로 씀: 신호·케이스·경로 틀림 포함)
d = pd.read_pickle('scen/confidence.pkl').sort_values(['sid', 'frame']).reset_index(drop=True)
d = d.rename(columns={'신뢰도': '신뢰도_v1', '판정': '판정_v1'})
ok = d.ref_ok.values; bad = d.bad.values; sid = d.sid.values; N = len(d)
CS = FC.CASES.set_index('ID')

# ---------- A 분류: 프레임마다 (조건 ID, 몇 프레임째)
P = {k: CS[CS.조합 == k].index.tolist() for k in ('경로유지', '경로없음', '직진보정')}
aIDs = [i for i in CS.index if CS.loc[i, '직전'] in ('Good/Normal', 'any') and CS.loc[i, '조합'] != '무효']
A_mask = {c: np.zeros(N, bool) for c in aIDs}; A_run = {c: np.zeros(N, int) for c in aIDs}
key = None; n = 0; hold = 0
for i, r in enumerate(d.itertuples()):
    if i == 0 or sid[i] != sid[i - 1]: key = None; n = 0; hold = 0
    sc = min(r.score_l, r.score_r); ps = int(r.path_state) if np.isfinite(r.path_state) else 0
    k = FC.side_case(r.l, r.r, sc); n = n + 1 if k == key else 1; key = k
    hold = hold + 1 if ps == 2 else 0
    m = FC.CASES[(FC.CASES.직전 == 'Good/Normal') & (FC.CASES.조합 == k[0]) & (FC.CASES.쪽 == k[1]) & (FC.CASES.점수 == k[2]) & (FC.CASES.시작 <= n) & (FC.CASES.끝.isna() | (FC.CASES.끝 >= n))]
    if len(m): A_mask[m.ID.iloc[0]][i] = True; A_run[m.ID.iloc[0]][i] = n
    if ps == 0: A_mask[P['경로없음'][0]][i] = True; A_run[P['경로없음'][0]][i] = 1
    elif ps == 3: A_mask[P['직진보정'][0]][i] = True; A_run[P['직진보정'][0]][i] = 1
    if hold:
        c = P['경로유지'][0] if hold <= 5 else P['경로유지'][1]; A_mask[c][i] = True; A_run[c][i] = hold

# ---------- 나머지 조건: 마스크 + 몇 프레임째 (detail_conditions.sel_matrix 와 같은 규칙, 이어진 횟수까지)
DUP = lambda c: c['분류'].startswith(('F.', 'M.')) or c['신호'].startswith(('path_valid', 'center_state', 'center_score'))
others = [i for i, c in enumerate(DC.C) if not c.get('_case') and not DUP(c)]
dups = [i for i, c in enumerate(DC.C) if not c.get('_case') and DUP(c)]
HH = ((d.l == 'H') & (d.r == 'H')).values
O_mask = {}; O_run = {}
for i in others:
    c = DC.C[i]; m = c['fn'](d).fillna(False).values.astype(bool); run = np.zeros(N, int)
    for j in range(N):
        run[j] = (run[j - 1] + 1 if (j and m[j] and m[j - 1] and sid[j] == sid[j - 1]) else (1 if m[j] else 0))
    sel = m & (run >= c['a']) & ((run <= c['b']) if c['b'] else True)
    if c['판정'] == 'Good': sel &= HH
    O_mask[i] = sel; O_run[i] = np.where(sel, run, 0)

# ---------- 조건 목록 + 왼쪽·오른쪽 묶음
conds = []   # dict(kind, id, st, a, b, group)
for c in aIDs:
    r = CS.loc[c]; st = FC.SN[r.판정]; b = None if pd.isna(r.끝) else int(r.끝)
    g = ('A', r.조합, r.점수, int(r.시작), b, st)
    conds.append(dict(kind='A', id=c, st=st, a=int(r.시작), b=b, group=g, side=r.쪽))
for i in others:
    c = DC.C[i]; side = c['쪽'] if c['쪽'] in ('왼쪽(L1)', '오른쪽(R1)') else ''
    g = ('O', c['분류'], c['신호'], c['col'], c['lo'], c['hi'], c['v'], c['a'], c['b'], c['판정'])
    conds.append(dict(kind='O', id=i, st=c['판정'], a=c['a'], b=c['b'], group=g, side=side))
groups = list(dict.fromkeys(c['group'] for c in conds)); gi = {g: k for k, g in enumerate(groups)}
Q = len(conds)
MASK = np.stack([A_mask[c['id']] if c['kind'] == 'A' else O_mask[c['id']] for c in conds], 1)
RUN = np.stack([A_run[c['id']] if c['kind'] == 'A' else O_run[c['id']] for c in conds], 1)
gst = {g: next(c['st'] for c in conds if c['group'] == g) for g in groups}

# ---------- 점수 맞추기 (v1 과 같은 방법: 처음엔 걸린 프레임 전체, 그다음 6번은 그 조건이 가장 낮았던 프레임의 틀림 비율 · 좌우 합쳐서)
S0 = {}; STAT = {}
for g in groups:
    cols = [q for q in range(Q) if conds[q]['group'] == g]; m = MASK[:, cols].any(1) & ok; n_ = int(m.sum()); e = bad[m].mean() * 100 if n_ else 0
    S0[g] = base_score(gst[g], n_, e); STAT[g] = (n_, e, False)
PROMOTED = []


def frame_scores():
    W = np.full((N, Q), 101.0)
    for q, c in enumerate(conds):
        m = MASK[:, q]
        if m.any():
            W[m, q] = [decayed(S0[c['group']], c['st'], c['a'], c['b'], n_) for n_ in RUN[m, q]]
    return W


for it in range(6):
    W = frame_scores(); dec = W.argmin(1)
    for g in groups:
        cols = [q for q in range(Q) if conds[q]['group'] == g]
        m = np.isin(dec, cols) & (W.min(1) <= 100) & ok; n_ = int(m.sum())
        if n_ >= 20: e = bad[m].mean() * 100; S0[g] = base_score(gst[g], n_, e); STAT[g] = (n_, e, True)
if PROMOTE:   # 점수를 정한 프레임 20장 이상 · 틀림 3 % 이하인 Normal 조건 = 데이터로는 Good 과 같은 수준 → Good 으로 옮기고 다시 맞춤
    for g in groups:
        n_, e, decd = STAT[g]
        if gst[g] == 'Normal' and n_ >= 20 and e <= 3.0:
            gst[g] = 'Good'; S0[g] = base_score('Good', n_, e); PROMOTED.append(g)
            for c in conds:
                if c['group'] == g: c['st'] = 'Good'
    for it in range(6):
        W = frame_scores(); dec = W.argmin(1)
        for g in groups:
            cols = [q for q in range(Q) if conds[q]['group'] == g]
            m = np.isin(dec, cols) & (W.min(1) <= 100) & ok; n_ = int(m.sum())
            if n_ >= 20: e = bad[m].mean() * 100; S0[g] = base_score(gst[g], n_, e); STAT[g] = (n_, e, True)
    print('Good 으로 옮긴 Normal 조건', len(PROMOTED))
W = frame_scores(); dec = W.argmin(1); conf = np.minimum(W.min(1), 100.0)
d['신뢰도'] = np.round(conf, 1)

# ---------- 상태기 (실제 lane_state_machine.py 로 돌림)
st = np.empty(N, int); trn = []
for k in range(N):
    if k == 0 or sid[k] != sid[k - 1]: m_ = SM.LaneStateMachine()
    o = m_.step(conf[k], True, False); st[k] = o['state']; trn.append(o['transition'][:2])
d['판정'] = st; d['전환'] = trn


def metrics(st):
    sw = ((st[1:] != st[:-1]) & (sid[1:] == sid[:-1])).sum()
    late = []
    for s_ in np.unique(sid):
        ix = np.where(sid == s_)[0]; bb = bad[ix] & ok[ix]; ss = st[ix]; k = 0
        while k < len(ix):
            if bb[k] and (k == 0 or not bb[k - 1]):
                j = k
                while j < len(ix) and ss[j] < 3 and bb[j]: j += 1
                late.append(j - k); k = j
            k += 1
    return dict(위험프레임=int(((st < 3) & bad & ok).sum()), 맞는데_Bad=int(((st == 3) & ~bad & ok).sum()),
                Good중_틀림pct=round(bad[(st == 1) & ok].mean() * 100, 2), Normal중_틀림pct=round(bad[(st == 2) & ok].mean() * 100, 1),
                Bad까지_최대프레임=int(max(late) if late else 0), 판정바뀜_횟수=int(sw),
                Good_pct=round((st == 1).mean() * 100, 1), Normal_pct=round((st == 2).mean() * 100, 1), Bad_pct=round((st == 3).mean() * 100, 1))


m_old, m_v1, m_v2 = metrics(d.status.values.astype(int)), metrics(d.판정_v1.values.astype(int)), metrics(st)
print('기존', m_old); print('v1', m_v1); print('v2', m_v2)

# ---------- 1) 조건별 점수표
CAT = {'A': '좌우 차선 종류·이어진 프레임', 'B': '차선 확신도', 'C': '보이는 길이', 'D': '보이기 시작하는 거리', 'E': '차선 흔들림',
       'G': '차로 폭', 'H': '차로 폭 변화', 'I': '좌우 평행', 'J': '경로 모양', 'K': '선 개수', 'L': '후처리 표시', 'N': '1프레임 봐주기', 'F': 'T7 출처', 'M': '양쪽 실측 끊긴 시간'}
SPEAK = {'Good': 'Good (카메라 · 정상 속도)', 'Normal': 'Normal (카메라 · 속도 그대로)', 'Bad': 'Bad (GPS 로 넘김)'}
rows = []; easy_q = {}
for g in groups:
    cols = [q for q in range(Q) if conds[q]['group'] == g]; c0 = conds[cols[0]]; two = len(cols) > 1; s = gst[g]
    if c0['kind'] == 'A':
        base = next((conds[q]['id'] for q in cols if conds[q]['side'] == '오른쪽'), c0['id']); r = CS.loc[base]; txt = r.조건
        if two: txt = txt.replace('왼쪽 ', '한쪽 ', 1).replace('오른쪽 ', '다른 쪽 ', 1)
        cond = EZ.case_sentence(txt); what = '왼쪽·오른쪽 차선이 각각 어떤 차선인지 (H 카메라로 봄 · L 예측 · V 가상 · X 없음)와 그 상태가 몇 프레임째인지'
        usual = '양쪽 다 카메라로 봄 (H/H)'; adj = ''; code = ' / '.join(CS.loc[conds[q]['id'], '조건'] for q in cols)
        cat = CAT['A']
    else:
        c = dict(DC.C[c0['id']]); cond, what, usual, adj = EZ.cond_sentence(c)
        if two: cond = cond.replace('왼쪽 차선', '왼쪽 또는 오른쪽 차선', 1) if cond.startswith('왼쪽 차선') else cond.replace('오른쪽 차선', '왼쪽 또는 오른쪽 차선', 1)
        code = ' / '.join(DC.C[conds[q]['id']]['조건'] for q in cols); cat = CAT[c['분류'][0]]
    a, b = c0['a'], c0['b']; s0 = S0[g]
    if s != 'Bad' and b is not None and b > a:
        end = BAND[s][0]; step = (s0 - end) / (b - a)
        how = f'{a}프레임째 {s0}점 → {b}프레임째 {end}점 (프레임마다 약 {step:.1f}점씩 깎임)' if s0 > end else f'{a}~{b}프레임째 {s0}점 (이미 바닥)'
        endsc = end
    else:
        how = f'{s0}점 그대로 (' + ('Bad 조건은 깎지 않음' if s == 'Bad' else ('1프레임짜리 구간' if b == a else '끝이 없는 조건이라 깎지 않음')) + ')'; endsc = s0
    n_, e, decd = STAT[g]
    calc = (f'실제 데이터가 {n_}장뿐이라 제안값' if n_ < 20 else
            {'Good': 'Good 구간(85~100) 안에서 100 − 틀린 비율', 'Normal': 'Normal 구간(60~84) 안에서 84 − 틀린 비율', 'Bad': 'Bad 구간(0~59) 안에서 59 × (1 − 틀린 비율)'}[s]
            + f' → 점수를 맞출 때 본 프레임({"이 조건이 가장 낮은 점수였던" if decd else "이 조건이 걸린"} {n_}장{", 왼쪽·오른쪽 합침" if two else ""}) 중 {e:.1f} %가 틀림')
    n_all = int((MASK[:, cols].any(1) & ok).sum()); n_dec = int((np.isin(dec, cols) & ok).sum())
    if g in PROMOTED: adj = (adj + ' ' if adj else '') + '[v2] 조건표에서는 Normal 이었지만, 이 조건이 점수를 정한 프레임에서 실제로 3 % 이하만 틀려 Good 과 같은 수준 → Good 으로 옮김.'
    rows.append({'판정': s, '분류': cat, '조건 (쉬운 말)': cond, '시작 점수': s0, '구간 끝 점수': endsc, '프레임마다 점수': how,
                 '이 점수면': SPEAK[s], '왼쪽·오른쪽': '합침 (같은 점수)' if two else '', '왜 이 판정인가': EZ.why_level(s), '처음 설계에서 바꾼 점': adj,
                 '무엇을 보는가': what, '평소 값': usual,
                 '실제 데이터': f'이 조건이 걸린 프레임 {n_all}장' + (f' (그중 {n_dec}장은 이 조건이 가장 낮은 점수라서 그 프레임 신뢰도가 됨)' if n_dec else ''),
                 '점수는 어떻게 나왔나': calc, '코드 속 조건 이름': code})
    for q in cols: easy_q[q] = cond
# 중복 조건 (점수에서 뺌)
DUPWHY = {'src': '좌우 차선 종류와 같은 내용 (출처 1 = 항상 H, 2 = L, 0 = V 또는 X)', 'path_valid': '좌우 차선 종류와 같은 내용 (L 이나 X 가 있으면 항상 0)',
          'center_state': '좌우 차선 종류와 같은 내용 (X 인 쪽이 어디인지만 알려줌)', 'center_score': '좌우 차선 종류와 같은 내용 (V_H 점수·L 남은 횟수를 그대로 옮긴 값)',
          'tHH': '좌우 차선 종류의 "몇 프레임째" 와 같은 내용'}
seen = set()
for i in dups:
    c = DC.C[i]; gk = (c['분류'], c['신호'].replace('왼쪽(L1)', '').replace('오른쪽(R1)', ''), c['col'], c['v'], c['lo'], c['hi'], c['a'], c['b'], c['판정'])
    two = c['쪽'] in ('왼쪽(L1)', '오른쪽(R1)')
    if gk in seen: continue
    seen.add(gk); cond, what, usual, adj = EZ.cond_sentence(c)
    if two: cond = cond.replace('왼쪽 차선', '왼쪽 또는 오른쪽 차선', 1) if cond.startswith('왼쪽 차선') else cond.replace('오른쪽 차선', '왼쪽 또는 오른쪽 차선', 1)
    rows.append({'판정': c['판정'], '분류': CAT[c['분류'][0]], '조건 (쉬운 말)': cond, '시작 점수': '', '구간 끝 점수': '', '프레임마다 점수': '',
                 '이 점수면': '점수 계산에서 뺌 (중복)', '왼쪽·오른쪽': '합침' if two else '', '왜 이 판정인가': DUPWHY[c['col']] + ' → 점수에서 뺌 (두 번 깎지 않으려고)',
                 '처음 설계에서 바꾼 점': adj, '무엇을 보는가': what, '평소 값': usual, '실제 데이터': '', '점수는 어떻게 나왔나': '', '코드 속 조건 이름': c['조건']})
T = pd.DataFrame(rows); T['_o'] = T.판정.map({'Good': 0, 'Normal': 1, 'Bad': 2}); T['_d'] = T['시작 점수'].eq('')
T = T.sort_values(['_d', '_o'], kind='stable').drop(columns=['_o', '_d'])
T.insert(0, 'ID', [f'{s[0]}{n:03d}' for s, n in zip(T.판정, T.groupby('판정').cumcount() + 1)])
T.to_csv(f'{OUT}/조건별_점수표.csv', index=False, encoding='utf-8-sig')
print('조건', T.판정.value_counts().to_dict(), len(T), '깎이는 조건', T['프레임마다 점수'].str.contains('깎임').sum())

# ---------- 2) 점수 구간별 실제 틀림
d['정한조건'] = [easy_q.get(q, '') for q in dec]
x = d[d.ref_ok]; bins = [0, 10, 20, 30, 40, 50, 60, 70, 80, 85, 90, 95, 101]
gz = x.groupby(pd.cut(x.신뢰도, bins, right=False)).agg(n=('bad', 'size'), e=('bad', 'mean'), c=('정한조건', lambda s: s.value_counts().index[0] if len(s) else ''))
lvl = lambda v: 'Good' if v >= 85 else ('Normal' if v >= 60 else 'Bad')
Z = pd.DataFrame({'신뢰도 점수': [f'{int(i.left)}~{min(int(i.right) - 1, 100)}점' for i in gz.index], '이 점수면': [SPEAK[lvl(i.left)] for i in gz.index],
                  '프레임 수': gz.n.values, '경로가 0.3 m 넘게 틀린 비율 (%)': (gz.e * 100).round(1).values,
                  '쉬운 설명': ['해당 프레임 없음' if n_ == 0 else f'이 점수였던 {n_}장 중 {int(round(e_ * n_))}장에서 경로가 0.3 m 넘게 틀렸음' for n_, e_ in zip(gz.n, gz.e.fillna(0))],
                  '이 점수를 주로 만든 조건': gz.c.values})
Z.to_csv(f'{OUT}/점수구간별_실제틀림.csv', index=False, encoding='utf-8-sig')

# ---------- 3) 비교
ITEMS = [('위험프레임', '위험 프레임 (장)', '카메라로 달리라고 보냈는데 실제 경로는 0.3 m 넘게 틀린 프레임. 적을수록 좋음 (가장 중요)'),
         ('맞는데_Bad', '맞는 경로인데 Bad (장)', '경로는 맞았는데 GPS 로 넘긴 프레임. 적을수록 좋음 (안전 문제는 아니고 카메라를 덜 쓰는 것)'),
         ('Good중_틀림pct', 'Good 판정 중 틀린 비율 (%)', ''), ('Normal중_틀림pct', 'Normal 판정 중 틀린 비율 (%)', ''),
         ('Bad까지_최대프레임', '틀리기 시작해서 Bad 까지 가장 늦은 경우 (프레임)', '1프레임 = 0.2 s'),
         ('판정바뀜_횟수', '판정이 바뀐 횟수', '너무 많으면 상태 표시가 자주 깜빡임'),
         ('Good_pct', 'Good 비율 (%)', ''), ('Normal_pct', 'Normal 비율 (%)', ''), ('Bad_pct', 'Bad 비율 (%)', '')]
CMP = pd.DataFrame([{'항목': nm, '뜻': tx, '기존 후처리 status': m_old[k], 'v1 (계단식)': m_v1[k], 'v2 (프레임마다 깎음)': m_v2[k]} for k, nm, tx in ITEMS]).astype(object)
CMP.to_csv(f'{OUT}/v1과_비교.csv', index=False, encoding='utf-8-sig'); print(CMP.iloc[:, [0, 2, 3, 4]].to_string(index=False))
# 판정이 달라진 프레임: 어떤 조건 때문에
v1s = d.판정_v1.values.astype(int); diff = (v1s != st)
nm = {1: 'Good', 2: 'Normal', 3: 'Bad'}
D = d[diff].assign(v1=[nm[v] for v in v1s[diff]], v2=[nm[v] for v in st[diff]])
DG = D.groupby(['v1', 'v2', '정한조건']).agg(프레임=('bad', 'size'), 틀림=('bad', lambda s: round(s.mean() * 100, 1))).reset_index().sort_values('프레임', ascending=False)
DG = DG.rename(columns={'v1': 'v1 판정', 'v2': 'v2 판정', '정한조건': 'v2 에서 점수를 정한 조건', '프레임': '프레임 수', '틀림': '그 프레임 중 경로 틀린 비율 (%)'})
DG.to_csv(f'{OUT}/v1과_판정이_달라진_프레임.csv', index=False, encoding='utf-8-sig')
print('판정 달라진 프레임', int(diff.sum())); print(DG.head(12).to_string(index=False))
shutil.copy('결과/20261203_1457_신뢰도점수_v1/전환기준.csv', f'{OUT}/전환기준.csv')
d.to_pickle('scen/confidence_v2.pkl')
