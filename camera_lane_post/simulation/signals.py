#!/usr/bin/env python3
"""프레임마다 차선 신뢰도 판단에 쓸 신호(지금 후처리·T7·후보 출력만으로 계산) 만들기."""
import numpy as np, pandas as pd
NM = {0: 'X', 1: 'H', 2: 'L', 3: 'V_H', 4: 'V_L'}
def ev(df, p, x): return df[p + '0'] + df[p + '1'] * x + df[p + '2'] * x * x + df[p + '3'] * x ** 3
def add(R, by='sid'):
    R = R.sort_values([by, 'frame']).copy(); n = len(R)
    yL = ev(R, 'left', 5.0).values; yR = ev(R, 'right', 5.0).values
    nC = R.n_cand.fillna(0).astype(int).values
    cy = np.full((n, 8), np.nan); ln = np.full((n, 8), np.nan); nr = np.full((n, 8), np.nan)
    for k in range(8):
        on = nC > k
        y = (R[f'p{k}_0'] + R[f'p{k}_1'] * 5 + R[f'p{k}_2'] * 25 + R[f'p{k}_3'] * 125).values
        cy[on, k] = y[on]; ln[on, k] = (R[f'xr{k}_max'] - R[f'xr{k}_min']).values[on]; nr[on, k] = R[f'xr{k}_min'].values[on]
    for side, y, st in (('L', yL, R.status_l.values), ('R', yR, R.status_r.values)):
        d = np.abs(cy - y[:, None]); d[np.isnan(d)] = 9; k = np.argmin(d, 1); okm = (d[np.arange(n), k] < 0.4) & (st == 1)
        R['len' + side] = np.where(okm, ln[np.arange(n), k], np.nan); R['near' + side] = np.where(okm, nr[np.arange(n), k], np.nan)
    R['l'] = [NM.get(int(a), 'X') if v == 1 else '-' for a, v in zip(R.status_l.fillna(0), R.valid)]
    R['r'] = [NM.get(int(a), 'X') if v == 1 else '-' for a, v in zip(R.status_r.fillna(0), R.valid)]
    R['dC1'] = (R.left1 - R.right1).abs(); R['dC2'] = (R.left2 - R.right2).abs()
    R['aC0'] = R.path0.abs(); R['aC1'] = R.path1.abs(); R['kap'] = (2 * R.path2).abs()
    g = R.groupby(by)
    R['jumpL'] = (ev(R, 'left', 5.0) - g['left0'].shift(0) * 0 - pd.Series(np.r_[np.nan, yL[:-1]], index=R.index)).abs()
    R['jumpR'] = (pd.Series(yR, index=R.index) - pd.Series(np.r_[np.nan, yR[:-1]], index=R.index)).abs()
    first = R[by] != R[by].shift(1); R.loc[first, ['jumpL', 'jumpR']] = np.nan
    R.loc[R.l != 'H', ['jumpL']] = np.nan; R.loc[R.r != 'H', ['jumpR']] = np.nan
    return R
