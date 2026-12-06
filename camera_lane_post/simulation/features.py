#!/usr/bin/env python3
"""cand/state/post 기록에서 신뢰도 계산에 쓰는 특징(온라인으로 계산 가능한 값만)을 만든다. 시뮬레이션·실차 공용.
특징: 좌우 상태·점수, 경로 상태·유지 시간, 선택된 후보의 NN conf, 좌우 폭 잔차, 경로 튐, 남는 후보 수, 마지막 H/H 뒤 경과 시간"""
import numpy as np, pandas as pd

X5 = 5.0


def poly(df, pre, x):
    return df[pre + '0'] + df[pre + '1'] * x + df[pre + '2'] * x * x + df[pre + '3'] * x ** 3


def build(cand, state, post):
    p = post.copy().reset_index(drop=True)
    c = cand.set_index('frame').reindex(p.frame).reset_index()
    n = len(p)
    yL = poly(p, 'left', X5).values; yR = poly(p, 'right', X5).values
    p['path5'] = poly(p, 'path', X5).values
    # 후보 y(5) 와 conf
    nC = c.n_cand.fillna(0).values.astype(int)
    cy = np.full((n, 8), np.nan); cc = np.zeros((n, 8))
    for k in range(8):
        on = nC > k
        y = c[f'p{k}_0'] + c[f'p{k}_1'] * X5 + c[f'p{k}_2'] * X5 ** 2 + c[f'p{k}_3'] * X5 ** 3
        cy[on, k] = y.values[on]; cc[on, k] = c[f'conf{k}'].values[on]
    used = np.zeros((n, 8), bool)
    for side, y, st in (('L', yL, p.status_l.values), ('R', yR, p.status_r.values)):
        d = np.abs(cy - y[:, None]); d[np.isnan(d)] = 9
        k = np.argmin(d, 1); ok = (d[np.arange(n), k] < 0.4) & (st == 1)
        p['conf' + side] = np.where(ok, cc[np.arange(n), k], 0.0)
        used[np.arange(n)[ok], k[ok]] = True
    p['n_extra'] = ((~np.isnan(cy)) & ~used).sum(1)            # 좌우 차선으로 쓰이지 않은 후보 수 (가짜·옆 차로 선 가능성)
    # 폭 잔차: H/H 일 때 (yL - yR) 와 최근 H/H 폭 중앙값의 차
    hh = (p.status_l.values == 1) & (p.status_r.values == 1)
    w = yL - yR; hist = []; dW = np.full(n, np.nan); Wref = np.full(n, np.nan)
    fr = p.frame.values
    for i in range(n):
        if i and fr[i] - fr[i - 1] != 1: hist = []          # 기록이 끊기면(에피소드 경계) 새로 시작
        if hist: Wref[i] = np.median(hist)
        if hh[i] and np.isfinite(w[i]):
            if hist: dW[i] = abs(w[i] - Wref[i])
            hist.append(w[i]); hist = hist[-20:]
    p['dW'] = dW
    # 경로 튐 (직전 프레임과 path(5 m) 차이)
    p['jump'] = np.abs(np.r_[np.nan, np.diff(p.path5.values)]); p.loc[np.r_[True, np.diff(fr) != 1], 'jump'] = np.nan
    # 마지막 H/H 뒤 경과(초)
    t = np.full(n, np.nan); last = None
    for i in range(n):
        if i and fr[i] - fr[i - 1] != 1: last = None
        if hh[i]: last = i
        if last is not None: t[i] = (i - last) * 0.2
    p['tHH'] = t
    p['n_cand'] = nC
    return p
