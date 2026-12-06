#!/usr/bin/env python3
"""추가 조건 2개 (시나리오 원인 분석에서 나온 것) — 차선 상태만으로는 못 잡는 '자신 있게 틀린' 경우.
stale: 후보(개수·계수·conf)가 직전 프레임과 완전히 같은 프레임이 연속 n 장 → 영상 멈춤/같은 장 반복 의심
pose : 실측(T7 src 1) 차선이 하나라도 있을 때 차로 중앙 y(5 m) 가 장기 평균(τ 20 s)에서 벗어난 정도(m) → 카메라 틀어짐·반전·가짜 선 의심"""
import numpy as np, pandas as pd

def add(df, tau=20.0, warm=25):
    df = df.sort_values('frame').copy(); fr = df.frame.values; n = len(df)
    P = df[[f'p{k}_{j}' for k in range(8) for j in range(4)] + [f'conf{k}' for k in range(8)] + ['n_cand']].values
    same = np.r_[False, np.all(P[1:] == P[:-1], axis=1) & (df.n_cand.values[1:] > 0)]
    run = np.zeros(n, int)
    for i in range(1, n):
        if fr[i] - fr[i - 1] != 1: continue
        run[i] = run[i - 1] + 1 if same[i] else 0
    df['stale_n'] = run
    ev = lambda a, x: a[0] + a[1] * x + a[2] * x * x + a[3] * x ** 3
    tl = df[['tl0', 'tl1', 'tl2', 'tl3']].values; tr = df[['tr0', 'tr1', 'tr2', 'tr3']].values
    W = df.W.values; sl = df.srcL.values == 1; sr = df.srcR.values == 1; ok = df.valid.values == 1
    c5 = np.where(sl & sr, (ev(tl.T, 5.0) + ev(tr.T, 5.0)) / 2, np.where(sl, ev(tl.T, 5.0) - W / 2, ev(tr.T, 5.0) + W / 2))
    both = (sl | sr) & ok                                   # 한쪽만 실측이어도 그 선 ∓ 폭/2 로 중앙 추정
    a = 0.2 / tau; ema = np.nan; cnt = 0; dev = np.full(n, np.nan)
    for i in range(n):
        if i and fr[i] - fr[i - 1] != 1: ema = np.nan; cnt = 0
        if both[i] and np.isfinite(c5[i]):
            if cnt >= warm: dev[i] = abs(c5[i] - ema)
            ema = c5[i] if not np.isfinite(ema) else (ema + (c5[i] - ema) / (cnt + 1) if cnt < warm else ema + a * (c5[i] - ema)); cnt += 1
    df['pose_dev'] = dev; df['pose_both'] = sl & sr
    return df

TH = dict(both=(0.35, 0.6), one=(0.55, 0.8))


def factor(df, stale_frames=2):
    """추가 감점(정책값): 영상 멈춤 2장 이상 → 0 · 자세 벗어남(양쪽 실측 0.35 m / 한쪽 실측 0.55 m) 넘음 → ×0.55 (Normal 이하),
    (0.6 m / 0.8 m) 넘음 → ×0.3 (Bad)"""
    f = np.ones(len(df))
    f[df.stale_n.values >= stale_frames] = 0.0
    d = np.nan_to_num(df.pose_dev.values, nan=0.0); b = df.pose_both.values.astype(bool)
    d1 = np.where(b, TH['both'][0], TH['one'][0]); d2 = np.where(b, TH['both'][1], TH['one'][1])
    f = np.where(d > d2, f * 0.3, np.where(d > d1, f * 0.55, f))
    return f
