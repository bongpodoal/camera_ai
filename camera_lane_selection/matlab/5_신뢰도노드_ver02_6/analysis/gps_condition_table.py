# -*- coding: utf-8 -*-
"""프레임 지도(gps_frame_sweep.csv)의 1,500개 설정을 조건 8가지로 다시 채점한다. 순위나 선정은 하지 않는다.

설정마다 요레이트 기준 on · off 는 지도에 쓴 값 그대로 (반경 100 m, anchor 맞춤에서 가장 높은 것).
그래서 r100_gps 열은 맞춰서 고른 값이라 다른 열보다 좋게 나온다.
"""
import csv, os
import numpy as np

H = os.path.dirname(os.path.abspath(__file__)); O = os.path.join(H, '결과')
g = {'__file__': os.path.join(H, 'gps_robust_pick.py')}   # 조건 8개를 만드는 앞부분만 사용
exec(open(os.path.join(H, 'gps_robust_pick.py'), encoding='utf-8').read().split('res = []')[0], g)
n, cs, idx, Pc, Ps, truth = g['n'], g['cs'], g['idx'], g['Pc'], g['Ps'], g['truth']
t = truth[('anchor', 100)]
starts = np.flatnonzero(np.diff(np.r_[0, t.astype(int)]) == 1)
ends = np.flatnonzero(np.diff(np.r_[t.astype(int), 0]) == -1)
COND = ['r50_gps', 'r100_gps', 'r150_gps', 'r50_const', 'r100_const', 'r150_const', 'front_half', 'back_half']


def score(p):
    q = p.astype(np.float32)
    acc = 100 * (q @ Pc + 1 - q @ Ps) / 2
    found = sum(p[a:b + 1].any() for a, b in zip(starts, ends))
    return [round(float(x), 1) for x in acc], int(found)


rows = []
for r in csv.DictReader(open(os.path.join(O, 'gps_frame_sweep.csv'))):
    M, N, on, off = int(float(r['M'])), int(float(r['N'])), float(r['on']), float(r['off'])
    lo = np.maximum(0, idx - M + 1)
    v = np.abs((cs[idx + 1] - cs[lo]) / (idx + 1 - lo))
    win = np.lib.stride_tricks.sliding_window_view(np.concatenate([np.full(N - 1, np.nan), v]), N)
    S = np.maximum.accumulate(np.where(win.min(1) >= on, idx, -1))
    R = np.maximum.accumulate(np.where(win.max(1) < off, idx, -1))
    acc, found = score(S > R)
    assert abs(acc[1] - 100 * float(r['acc'])) < 0.11, (M, N, acc[1], r['acc'])   # 지도와 같은 값인지 검산
    d = int(np.ceil(M * on / 3 - 1e-9)) + N - 1 if on <= 3 else ''
    rows.append([M, N, on, off, d, found] + acc)

c1 = np.genfromtxt(os.path.join(O, 'gps_frames.csv'), delimiter=',', names=True)['c1'] > 0.5
acc, found = score(c1)
head = ['M_avg', 'N_hold', 'on', 'off', 'delay_frames', 'curves_found'] + COND
with open(os.path.join(O, 'gps_condition_table.csv'), 'w', newline='', encoding='utf-8-sig') as f:
    w = csv.writer(f); w.writerow(head); w.writerows(rows)
    w.writerow(['C1', 5, '', '', '', found] + acc)
print('검산 통과: %d개 설정의 r100_gps 가 지도 값과 같음' % len(rows))
print('C1', found, acc)
for M, N in ((15, 15), (15, 17), (13, 15), (16, 21), (44, 12)):
    print([x for x in rows if x[0] == M and x[1] == N][0])
