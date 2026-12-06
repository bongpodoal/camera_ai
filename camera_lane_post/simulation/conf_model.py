#!/usr/bin/env python3
"""차선 신뢰도 0~100 % 규칙 (곱셈형 조건표).
  신뢰도 C = 100 x 기본값(경로 출처·유지시간/가상점수) x 감점(NN conf) x 감점(폭 잔차) x 감점(남는 후보) x 감점(경로 튐) x 감점(H/H 뒤 경과)
뜻: '이 조건에서 경로(5 m 앞)가 실제 차로 중앙에서 TOL(0.2 m) 안에 있을 확률' 을 시뮬레이션 참값으로 맞춘 값.
fit() 이 표를 시뮬레이션 데이터로 맞추고(반복 비례 맞춤), apply() 가 계산한다. 표는 tables.json 으로 저장."""
import json, numpy as np, pandas as pd

TOL = 0.2
POLICY_STRAIGHT = 0.10   # 직진 보정(state 3) 상한
POLICY_HCONF = 0.50      # H 차선 확정(state 4) — 시뮬에서 거의 안 나와 정책값
EDGES = {
    'age':   [0, 0.4, 0.8, 1.2, 1.6, 2.01],          # 경로 유지(state 2) 경과 초
    'vsc':   [0, 4, 7, 9, 10.01],                     # 가상 차선 점수 min (0~10)
    'conf':  [0, 0.1, 0.15, 0.2, 0.25, 1.0],           # 실제 검출(H) 차선의 NN conf 최소
    'dW':    [0, 0.1, 0.2, 0.3, 0.5, 0.8, 99],         # H/H 폭 잔차 (m)
    'extra': [0, 1, 2, 99],                           # 차선으로 안 쓰인 후보 수
    'jump':  [0, 0.05, 0.1, 0.2, 99],                 # 경로(5 m) 프레임 간 변화 (m)
    'tHH':   [0, 0.01, 0.4, 1.0, 2.0, 4.0, 1e9],       # 마지막 H/H 뒤 경과 초
}
CASES = ['HH', 'H+V_H', 'H+V_L', 'V/V', 'HOLD', 'H확정', '직진', '없음']


def case_of(f):
    ps = f.path_state.values; sl = f.status_l.values; sr = f.status_r.values
    c = np.full(len(f), '없음', object)
    v = ps == 1
    c[v & (sl == 1) & (sr == 1)] = 'HH'
    c[v & ((sl == 3) | (sr == 3))] = 'H+V_H'
    c[v & ((sl == 4) | (sr == 4))] = 'H+V_L'
    c[v & (sl != 1) & (sr != 1)] = 'V/V'                        # 유효 경로지만 실제 검출(H) 이 한쪽도 없음 (V_L/V_L 등)
    c[ps == 2] = 'HOLD'; c[ps == 4] = 'H확정'; c[ps == 3] = '직진'
    return c


def bin_idx(x, edges):
    x = np.nan_to_num(np.asarray(x, float), nan=-1)
    i = np.searchsorted(edges, x, side='right') - 1
    return np.where(x < 0, -1, np.clip(i, 0, len(edges) - 2))      # -1 = 해당 없음(감점 1)


def keys(f):
    k = pd.DataFrame(index=f.index)
    case = case_of(f); k['case'] = case
    sub = np.zeros(len(f), int)
    hold = case == 'HOLD'; sub[hold] = bin_idx(f.path_age.values[hold], EDGES['age'])
    vv = np.isin(case, ['H+V_H', 'H+V_L'])
    sub[vv] = bin_idx(np.minimum(f.score_l.values, f.score_r.values)[vv], EDGES['vsc'])
    k['base'] = [f'{a}|{b}' for a, b in zip(case, sub)]
    valid = case != '없음'
    hs = np.where(f.status_l.values == 1, f.confL.values, np.inf); hs = np.minimum(hs, np.where(f.status_r.values == 1, f.confR.values, np.inf))
    k['conf'] = np.where(np.isin(case, ['HH', 'H+V_H', 'H+V_L']) & np.isfinite(hs), bin_idx(np.where(np.isfinite(hs), hs, 0), EDGES['conf']), -1)
    k['dW'] = np.where(case == 'HH', bin_idx(f.dW.values, EDGES['dW']), -1)
    k['extra'] = np.where(valid, bin_idx(f.n_extra.values, EDGES['extra']), -1)
    k['jump'] = np.where(valid, bin_idx(f.jump.values, EDGES['jump']), -1)
    k['tHH'] = np.where(np.isin(case, ['H+V_H', 'H+V_L', 'V/V', 'HOLD']), bin_idx(f.tHH.values, EDGES['tHH']), -1)
    return k


FACT = ['conf', 'dW', 'extra', 'jump', 'tHH']


def fit(f, iters=30):
    y = (f.e5.values <= TOL).astype(float); k = keys(f)
    T = {'base': {}, **{a: {} for a in FACT}}
    for b in k.base.unique(): T['base'][b] = 0.5
    for a in FACT:
        for b in k[a].unique():
            if b >= 0: T[a][str(b)] = 1.0
    for _ in range(iters):
        for a in ['base'] + FACT:
            pred_wo = predict_tab(k, T, skip=a)
            for b in list(T[a]):
                m = (k[a].astype(str).values == b)
                if m.sum() == 0: continue
                v = y[m].sum() / max(pred_wo[m].sum(), 1e-9)
                T[a][b] = float(np.clip(v, 0, 1.0))
        # 감점표는 '좋은 칸 = 1' 로 정규화하고 기본값으로 넘김
        for a in FACT:
            if not T[a]: continue
            mx = max(T[a].values())
            for b in T[a]: T[a][b] /= mx
    # 나쁜 칸으로 갈수록 감점이 커지게(단조) 맞춤 — 표본이 적은 칸이 튀지 않게
    for a in FACT:
        cur = 1.0
        for b in sorted(T[a], key=int, reverse=(a == 'conf')):     # conf 는 큰 칸이 좋음
            cur = min(cur, T[a][b]); T[a][b] = cur
    for case, n in (('HOLD', 5), ('H+V_H', 4), ('H+V_L', 4)):
        order = range(n) if case == 'HOLD' else range(n - 1, -1, -1)   # HOLD: 유지 길수록 나쁨, 가상: 점수 낮을수록 나쁨
        cur = 1.0
        for i in order:
            b = f'{case}|{i}'
            if b in T['base']: cur = min(cur, T['base'][b]); T['base'][b] = cur
    T['base']['없음|0'] = 0.0
    T['base']['직진|0'] = POLICY_STRAIGHT        # 정책: 차선을 안 보고 직진 → 시뮬 값(도로가 직선일 때만 맞음)을 쓰지 않음
    T['base']['H확정|0'] = POLICY_HCONF
    for a in T:
        for b in T[a]: T[a][b] = round(T[a][b], 2)
    return T


def predict_tab(k, T, skip=None):
    p = np.ones(len(k))
    for a in ['base'] + FACT:
        if a == skip: continue
        col = k[a].astype(str).values
        if a == 'base':
            p *= np.array([T['base'].get(b, 0.0) for b in col])
        else:
            p *= np.array([1.0 if b == '-1' else T[a].get(b, 1.0) for b in col])
    return p


def apply(f, T):
    return 100.0 * predict_tab(keys(f), T)


def save(T, path):
    json.dump({'TOL_m': TOL, 'EDGES': EDGES, 'TABLES': T}, open(path, 'w'), ensure_ascii=False, indent=1)
