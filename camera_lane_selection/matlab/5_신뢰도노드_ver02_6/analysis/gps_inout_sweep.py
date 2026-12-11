# -*- coding: utf-8 -*-
"""곡선 진입 유지 프레임(1~15)과 직선 복귀 유지 프레임(1~30)을 따로 바꿔 시험한다.

정답: gps_frames.csv 의 truth100. gps_truth_sweep.py 를 먼저 실행.
규칙: 최근 M프레임 요레이트 평균의 크기 v. v >= on 이 Nin 프레임 이어지면 곡선,
      v < off 가 Nout 프레임 이어지면 직선, 그 밖은 직전 판정 유지 (처음은 직선).
M 은 1~15, on · off 는 0.1~5.0 (off <= on) 에서 (M, Nin, Nout)마다 정확도가 가장 높은 것.
지연: 정답 곡선 구간마다 시작부터 처음 곡선 판정까지의 프레임 (끝까지 못 하면 구간 길이), 10곳 평균.
"""
import csv, os
import numpy as np

H = os.path.dirname(os.path.abspath(__file__)); O = os.path.join(H, '결과')
F = list(csv.DictReader(open(os.path.join(O, 'gps_frames.csv'))))
t = np.array([int(r['truth100']) for r in F], bool)
first = np.array([int(r['frame']) <= 3750 for r in F])
Y = np.genfromtxt(os.path.join(O, 'yaw_video.csv'), delimiter=',', skip_header=1)
w = np.nan_to_num(Y[:, 1]); n = len(w)
assert n == len(t)
starts = np.flatnonzero(np.diff(np.r_[0, t.astype(int)]) == 1)
ends = np.flatnonzero(np.diff(np.r_[t.astype(int), 0]) == -1)

TH = np.arange(1, 51) / 10.0
idx = np.arange(n, dtype=np.int32)
cs = np.concatenate([[0], np.cumsum(w)])
valid = TH[None, :] <= TH[:, None]                       # [on, off]


def last_index(ev):
    return np.maximum.accumulate(np.where(ev, idx, -1), axis=1).astype(np.int32)


def vel(M):
    lo = np.maximum(0, idx - M + 1)
    return np.abs((cs[idx + 1] - cs[lo]) / (idx + 1 - lo))


def window(v, N):
    return np.lib.stride_tricks.sliding_window_view(np.concatenate([np.full(N - 1, np.nan), v]), N)


rows = []
best_half = [(-1.0,), (-1.0,)]
halves = [first, ~first]
for M in range(1, 16):
    v = vel(M)
    S = [last_index(window(v, N).min(1)[None, :] >= TH[:, None]) for N in range(1, 16)]
    R = [last_index(window(v, N).max(1)[None, :] < TH[:, None]) for N in range(1, 31)]
    for a in range(15):
        for b in range(30):
            hit = np.zeros((2, 2, 50, 50))               # [앞/뒤, 직선/곡선, on, off]
            sel = [(halves[h] & (t if c else ~t)) for h in range(2) for c in range(2)]
            for i in range(50):
                p = S[a][i][None, :] > R[b]              # [off, frame]
                for k, m in enumerate(sel):
                    q = p[:, m]                           # k % 2 == 0 은 직선: 곡선이 아니라고 해야 맞음
                    hit[k // 2, k % 2, i] = np.count_nonzero(q if k % 2 else ~q, axis=1)
            tot = hit.sum(0)
            s, c = tot[0] / (~t).sum(), tot[1] / t.sum()
            acc = np.where(valid, (s + c) / 2, -1)
            i, j = np.unravel_index(np.argmax(acc), acc.shape)
            p = S[a][i] > R[b][j]
            d, found = [], 0
            for x, e in zip(starts, ends):
                q = np.flatnonzero(p[x:e + 1])
                d.append(q[0] if len(q) else e - x + 1); found += len(q) > 0
            rows.append([M, a + 1, b + 1, TH[i], TH[j], acc[i, j], s[i, j], c[i, j], np.mean(d), found,
                         np.count_nonzero(p[1:] != p[:-1])])
            for h in range(2):                            # 절반만 보고 고르기 -> 나머지 절반에 적용
                ah = (hit[h, 0] / (halves[h] & ~t).sum() + hit[h, 1] / (halves[h] & t).sum()) / 2
                ah = np.where(valid, ah, -1)
                ii, jj = np.unravel_index(np.argmax(ah), ah.shape)
                if ah[ii, jj] > best_half[h][0]:
                    o = 1 - h
                    ao = (hit[o, 0, ii, jj] / (halves[o] & ~t).sum() + hit[o, 1, ii, jj] / (halves[o] & t).sum()) / 2
                    best_half[h] = (ah[ii, jj], ao, M, a + 1, b + 1, TH[ii], TH[jj])
    print('M', M, flush=True)

with open(os.path.join(O, 'gps_inout_sweep.csv'), 'w', newline='') as f:
    cw = csv.writer(f)
    cw.writerow(['M', 'Nin', 'Nout', 'on', 'off', 'acc', 'straight', 'curve', 'delay', 'found', 'switches'])
    cw.writerows(rows)

A = np.array(rows)
chk = A[(A[:, 0] == 15) & (A[:, 1] == 15) & (A[:, 2] == 15)][0]
print('check M=15 Nin=Nout=15: %.1f (on %.1f off %.1f)' % (100 * chk[5], chk[3], chk[4]))
for lim in (1, 3, 5, 10, 15):
    X = A[A[:, 1] <= lim]; r = X[np.argmax(X[:, 5])]
    Z = X[X[:, 1] == X[:, 2]]; z = Z[np.argmax(Z[:, 5])]
    print('Nin<=%2d: M=%d Nin=%d Nout=%d on %.1f off %.1f acc %.1f S %.1f C %.1f delay %.0f found %d | same Nin=Nout %.1f' % (
        lim, r[0], r[1], r[2], r[3], r[4], 100 * r[5], 100 * r[6], 100 * r[7], r[8], r[9], 100 * z[5]))
for h in range(2):
    b = best_half[h]
    print('half%d pick M=%d Nin=%d Nout=%d on %.1f off %.1f: %.1f -> other %.1f' % (h + 1, b[2], b[3], b[4], b[5], b[6], 100 * b[0], 100 * b[1]))
