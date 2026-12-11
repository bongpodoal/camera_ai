# -*- coding: utf-8 -*-
"""평균 프레임 M(1~50)과 유지 프레임 N(1~30)을 1프레임 간격으로 모두 시험한다.

정답: gps_frames.csv 의 truth100 (GPS 경로, 반경 100 m 이하 = 곡선). gps_truth_sweep.py 를 먼저 실행.
규칙: 최근 M프레임 요레이트 평균의 크기 v. v >= on 이 N프레임 이어지면 곡선,
      v < off 가 N프레임 이어지면 직선, 그 밖은 직전 판정 유지 (처음은 직선).
기준값 on · off 는 0.1~5.0 (0.1 간격, off <= on) 에서 (M, N)마다 가장 좋은 것을 고른다.
"""
import csv, os
import numpy as np

H = os.path.dirname(os.path.abspath(__file__)); O = os.path.join(H, '결과')
F = list(csv.DictReader(open(os.path.join(O, 'gps_frames.csv'))))
truth = np.array([int(r['truth100']) for r in F], bool)
Y = np.genfromtxt(os.path.join(O, 'yaw_video.csv'), delimiter=',', skip_header=1)
w = np.nan_to_num(Y[:, 1]); n = len(w)
assert n == len(truth)

TH = np.arange(1, 51) / 10.0
idx = np.arange(n, dtype=np.int32)
cs = np.concatenate([[0], np.cumsum(w)])
nC, nS = truth.sum(), (~truth).sum()
valid = TH[None, :] <= TH[:, None]                       # [on, off]


def last_index(ev):
    return np.maximum.accumulate(np.where(ev, idx, -1), axis=1)


rows = []
for M in range(1, 51):
    lo = np.maximum(0, idx - M + 1)
    v = np.abs((cs[idx + 1] - cs[lo]) / (idx + 1 - lo))
    for N in range(1, 31):
        pad = np.concatenate([np.full(N - 1, np.nan), v])
        win = np.lib.stride_tricks.sliding_window_view(pad, N)
        mn, mx = win.min(1), win.max(1)                   # 앞쪽 N-1 프레임은 NaN -> 사건 없음
        S = last_index(mn[None, :] >= TH[:, None])
        R = last_index(mx[None, :] < TH[:, None])
        hitC = np.zeros((50, 50)); hitS = np.zeros((50, 50))
        for i in range(50):                               # on
            p = S[i][None, :] > R                         # [off, frame]
            hitC[i] = np.count_nonzero(p[:, truth], axis=1)
            hitS[i] = np.count_nonzero(~p[:, ~truth], axis=1)
        s, c = hitS / nS, hitC / nC
        acc = np.where(valid, (s + c) / 2, -1)
        i, j = np.unravel_index(np.argmax(acc), acc.shape)
        rows.append([M, N, TH[i], TH[j], acc[i, j], s[i, j], c[i, j], acc[14, 3], s[14, 3], c[14, 3]])
    print('M', M, flush=True) if M % 10 == 0 else None

with open(os.path.join(O, 'gps_frame_sweep.csv'), 'w', newline='') as f:
    cw = csv.writer(f)
    cw.writerow(['M', 'N', 'on', 'off', 'acc', 'straight', 'curve', 'fix_acc', 'fix_straight', 'fix_curve'])
    cw.writerows(rows)

A = np.array(rows)
b = A[np.argmax(A[:, 4])]
print('최고 M=%d N=%d on=%.1f off=%.1f 정확도 %.1f (직선 %.1f 곡선 %.1f)' % (b[0], b[1], b[2], b[3], 100 * b[4], 100 * b[5], 100 * b[6]))
r = A[(A[:, 0] == 15) & (A[:, 1] == 15)][0]
print('M=15 N=15 on=%.1f off=%.1f 정확도 %.1f / 1.5·0.4 고정 %.1f' % (r[2], r[3], 100 * r[4], 100 * r[7]))
print('상위 10')
for x in A[np.argsort(-A[:, 4])][:10]:
    print('  M=%2d N=%2d on %.1f off %.1f  %.1f' % (x[0], x[1], x[2], x[3], 100 * x[4]))
for N in range(11, 20):
    r = A[(A[:, 0] == 15) & (A[:, 1] == N)][0]
    print('M=15 N=%d: 다시 고름 %.1f (on %.1f off %.1f) / 1.5·0.4 고정 %.1f' % (N, 100 * r[4], r[2], r[3], 100 * r[7]))
for M in range(11, 20):
    r = A[(A[:, 1] == 15) & (A[:, 0] == M)][0]
    print('N=15 M=%d: 다시 고름 %.1f (on %.1f off %.1f) / 1.5·0.4 고정 %.1f' % (M, 100 * r[4], r[2], r[3], 100 * r[7]))
