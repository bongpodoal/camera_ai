#!/usr/bin/env python3
"""정해 둔 v1 점수표(scen/cond_score.pkl)로 아무 프레임 표에나 신뢰도 점수를 매김 (점수를 다시 맞추지 않음).
confidence_score.py 와 같은 조건·같은 순서. 입력 = signals.add 까지 거친 표 (sid·frame 열 필요).
python3 state_machine/score_frames.py → 시나리오 11,340장에서 confidence.pkl 의 신뢰도와 같은지 확인"""
import os, sys, numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
import frame_cases as FC, detail_conditions as DC

CS = FC.CASES.set_index('ID')
DUP = lambda c: c['분류'].startswith(('F.', 'M.')) or c['신호'].startswith(('path_valid', 'center_state', 'center_score'))
OTHERS = [i for i, c in enumerate(DC.C) if not c.get('_case') and not DUP(c)]
AIDS = [i for i in CS.index if CS.loc[i, '직전'] in ('Good/Normal', 'any') and CS.loc[i, '조합'] != '무효']
KEYS = [('A', c) for c in AIDS] + [('O', j) for j in range(len(OTHERS))]


def a_class(d):
    C_ = FC.CASES; ids = []
    P = {k: C_[C_.조합 == k].ID.tolist() for k in ('경로유지', '경로없음', '직진보정')}
    for _, g in d.groupby('sid', sort=False):
        key = None; n = 0; hold = 0
        for r in g.itertuples():
            sc = min(r.score_l, r.score_r); ps = int(r.path_state) if np.isfinite(r.path_state) else 0
            k = FC.side_case(r.l, r.r, sc); n = n + 1 if k == key else 1; key = k
            hold = hold + 1 if ps == 2 else 0
            m = C_[(C_.직전 == 'Good/Normal') & (C_.조합 == k[0]) & (C_.쪽 == k[1]) & (C_.점수 == k[2]) & (C_.시작 <= n) & (C_.끝.isna() | (C_.끝 >= n))]
            x = [m.ID.iloc[0]] if len(m) else []
            if ps == 0: x.append(P['경로없음'][0])
            elif ps == 3: x.append(P['직진보정'][0])
            if hold: x.append(P['경로유지'][0] if hold <= 5 else P['경로유지'][1])
            ids.append(x)
    return ids


def score(R):
    """R → (frame 표 d, 신뢰도 배열, 점수를 정한 조건 쉬운 말)"""
    T = pd.read_pickle(os.path.join(ROOT, 'scen/cond_score.pkl'))
    V = np.array([float(x) for x in T.점수.values[:len(KEYS)]])
    easy = list(T.조건.values[:len(KEYS)])
    d = FC.apply(R.sort_values(['sid', 'frame']).reset_index(drop=True), 'sid')
    aid = a_class(d); S = DC.sel_matrix(d)[:, OTHERS]
    M = np.stack([np.array([c in x for x in aid]) for c in AIDS] + [S[:, j] for j in range(len(OTHERS))], 1)
    W = np.where(M, V[None, :], 101.0); dec = W.argmin(1); conf = W.min(1); conf[conf > 100] = 100
    return d, conf, [easy[q] for q in dec]


if __name__ == '__main__':
    R = pd.read_pickle(os.path.join(ROOT, 'scen/signals.pkl'))
    d, conf, why = score(R)
    ref = pd.read_pickle(os.path.join(ROOT, 'scen/confidence.pkl')).sort_values(['sid', 'frame']).reset_index(drop=True)
    print('점수 같음', int((conf == ref.신뢰도.values).sum()), '/', len(ref), '· 정한 조건 같음', int((np.array(why) == ref.신뢰도_정한조건_쉬운말.values).sum()))
