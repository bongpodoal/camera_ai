#!/usr/bin/env python3
"""차선 신뢰도 점수 ver02 (2026-12-03). ver01 점수표(scen/cond_score.pkl)와 ver01 코드는 그대로 읽기만 하고, 아래 네 가지만 바꿈.

  1. 한쪽 실측 (H + 반대쪽 가상 V_H): 시간 제한 없음. 가상 차선 점수 6 이상이면 계속 Normal 점수.
       V_H 점수 10 : 1프레임째 ver01 그대로(100/96, Good 유지) · 2프레임째부터 계속 80
       V_H 점수 6~9: 1프레임째부터 계속 75
       V_H 점수 6 미만: ver01 그대로 (가상 차선 자체가 나쁨 → 2프레임째부터 Bad 점수)
  2. L/L (양쪽 다 예측만 함) 1~2프레임째 88 → 75 (Normal 유지). 3프레임째부터는 ver01 그대로 59 (Bad 점수).
     경로 유지(경로 상태 2) 1~5프레임째 87 → 75 (L/L 과 같이 나오는 경우가 대부분이라 맞춤). 6프레임째부터는 ver01 그대로 59.
  3. 차로 폭: 실측 H/H 기준 (중앙 3.65 m · 10~90 % 3.44~4.24 m). ver01 폭 조건(3.0/3.4/4.3/4.8 m)은 빼고 새로:
       3.3 ~ 4.3 m          : 정상 (깎지 않음)
       3.0 ~ 3.3 · 4.3 ~ 4.8: 1프레임째 95 (Good 유지) · 2프레임째부터 계속 75 (Normal, 시간 제한 없음)
       3.0 미만 · 4.8 이상  : 1~2프레임째 75 · 3프레임째부터 30 (Bad 점수)
  4. 나머지 조건은 ver01 그대로.
프레임 점수 = 걸린 조건 점수 중 가장 낮은 값 (ver01 과 같음)."""
import os, sys, json, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'state_machine'))
import frame_cases as FC, detail_conditions as DC, score_frames as SF

# (ver01 점수표 행 번호, 그 행 조건에 들어 있어야 하는 글, ver02 점수)
OVERRIDE = [
    (9, 'V_H)이고 그 점수가 10, 2~10', 80), (10, 'V_H)이고 그 점수가 10, 2~10', 80),
    (11, 'V_H)이고 그 점수가 10, 11프레임째부터', 80), (12, 'V_H)이고 그 점수가 10, 11프레임째부터', 80),
    (13, 'V_H)이고 그 점수가 6~9, 1~5', 75), (14, 'V_H)이고 그 점수가 6~9, 1~5', 75),
    (15, 'V_H)이고 그 점수가 6~9, 6프레임째부터', 75), (16, 'V_H)이고 그 점수가 6~9, 6프레임째부터', 75),
    (29, '모두 앞 프레임으로 예측만 한 차선(L), 1~2', 75),
    (44, '경로 상태 2), 1~5', 75),
]
WIDTH_OLD = '차로 폭이'                       # ver01 폭 조건 (G. 차로 폭 · N. 1프레임 허용의 폭) → 끔. '차로 폭 변화' 는 남김
W_OK = (3.3, 4.3); W_SOFT = (3.0, 4.8)
W_NEW = [('차로 폭이 3.0~3.3 m 또는 4.3~4.8 m 인 상태가 처음 생긴 1프레임째 (ver02)', 95),
         ('차로 폭이 3.0~3.3 m 또는 4.3~4.8 m 인 상태가 2프레임째부터 계속 (ver02, 시간 제한 없음)', 75),
         ('차로 폭이 3.0 m 미만 또는 4.8 m 이상인 상태가 1~2프레임째 (ver02)', 75),
         ('차로 폭이 3.0 m 미만 또는 4.8 m 이상인 상태가 3프레임째부터 계속 (ver02)', 30)]


def _runs(m, sid):
    r = np.zeros(len(m), int)
    for j in range(len(m)):
        r[j] = (r[j - 1] + 1 if (j and m[j] and m[j - 1] and sid[j] == sid[j - 1]) else (1 if m[j] else 0))
    return r


def table_ver02():
    """ver02 점수표 (조건 글 · ver01 점수 · ver02 점수) — 결과 폴더에 같이 남김"""
    T = pd.read_pickle(os.path.join(ROOT, 'scen/cond_score.pkl')).iloc[:len(SF.KEYS)].reset_index(drop=True)
    V = T.점수.astype(float).values.copy(); easy = list(T.조건.values)
    for i, txt, v in OVERRIDE:
        assert txt in easy[i], (i, easy[i]); V[i] = v
    off = np.array([e.startswith(WIDTH_OLD) for e in easy]); V[off] = 101.0     # 101 = 점수에 안 씀
    t = pd.DataFrame(dict(조건=easy + [w for w, _ in W_NEW], ver01점수=list(T.점수.astype(float)) + [np.nan] * len(W_NEW),
                          ver02점수=list(np.where(V > 100, np.nan, V)) + [v for _, v in W_NEW]))
    t['바뀜'] = np.where(t.ver01점수.isna(), 'ver02 새 조건', np.where(t.ver02점수.isna(), 'ver02 에서 뺌', np.where(t.ver01점수 != t.ver02점수, '점수 바뀜', '')))
    return V, easy, t


def score(R):
    """R (signals.add 까지 거친 표) → (frame 표 d, 신뢰도, 점수를 정한 조건)"""
    V, easy, _ = table_ver02()
    d = FC.apply(R.sort_values(['sid', 'frame']).reset_index(drop=True), 'sid')
    aid = SF.a_class(d); S = DC.sel_matrix(d)[:, SF.OTHERS]
    M = np.stack([np.array([c in x for x in aid]) for c in SF.AIDS] + [S[:, j] for j in range(len(SF.OTHERS))], 1)
    W = d.W.values.astype(float); sid = d.sid.values; ok = np.isfinite(W)
    soft = ok & (((W >= W_SOFT[0]) & (W < W_OK[0])) | ((W >= W_OK[1]) & (W < W_SOFT[1])))
    hard = ok & ((W < W_SOFT[0]) | (W >= W_SOFT[1]))
    rs, rh = _runs(soft, sid), _runs(hard, sid)
    hh = ((d.l == 'H') & (d.r == 'H')).values
    NEW = np.stack([soft & (rs == 1) & hh, soft & (rs >= 2), hard & (rh <= 2), hard & (rh >= 3)], 1)   # Good 조건(95)은 ver01 처럼 H/H 에서만
    M = np.concatenate([M, NEW], 1); V = np.concatenate([V, [v for _, v in W_NEW]]); easy = easy + [w for w, _ in W_NEW]
    Wt = np.where(M, V[None, :], 101.0); dec = Wt.argmin(1); conf = Wt.min(1); conf[conf > 100] = 100
    return d, conf, [easy[q] for q in dec]


def real_table(src):
    """실차 표준데이터 기록 pkl → 점수 매길 표 R (ver01 draw_full_run.py 1번과 같은 순서)"""
    import pipeline as PL, conf_model as CM, extra_checks as X, signals as SG
    from features import build
    cwd = os.getcwd(); os.chdir(ROOT)
    try:
        R = pd.read_pickle(src).sort_values('frame').reset_index(drop=True); R['sid'] = 'BASE'
        c, s, p = PL.to_tables(R.to_dict('records')); v = p.valid == 1
        f = build(c[c.frame.isin(p.frame[v])], s, p[v]); T_ = json.load(open('tables.json'))['TABLES']
        R['C'] = R.frame.map(pd.Series(CM.apply(f, T_), index=f.frame.values)).fillna(0.0)
        for col in ('confL', 'confR', 'dW', 'n_extra', 'jump', 'tHH'): R[col] = R.frame.map(pd.Series(f[col].values, index=f.frame.values))
        R['status'] = R.status.fillna(3).astype(int)
        R = X.add(R); R = SG.add(R, 'sid')
    finally:
        os.chdir(cwd)
    return R
