# -*- coding: utf-8 -*-
"""요레이트 직선/곡선 기준 두 개(곡선 진입 이상값 · 직선 복귀 이하값)를 전부 시험.
최근 M프레임 평균의 크기 v 에 대해: v >= on 이 N프레임 연속 -> 곡선, v < off 가 N프레임 연속 -> 직선 (그 사이는 이전 판정 유지)."""
import csv, os
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); O = os.path.join(H, '결과')
y = np.genfromtxt(os.path.join(O, 'yaw_video.csv'), delimiter=',', skip_header=1)
fr = y[:, 0].astype(int); w = np.nan_to_num(y[:, 1]); n_all = len(w)
L = [r for r in csv.DictReader(open(os.path.join(H, 'road_label.csv'))) if r['label'] != 'X']
li = np.array([int(r['frame']) - fr[0] for r in L]); isC = np.array([r['label'] == 'C' for r in L])
first = fr[li] <= 3750


def run(v, on, off, N):
    md = bytearray(n_all); m = a = b = 0
    for k, x in enumerate(v):
        if x >= on:
            a += 1; b = 0
            if a >= N: m = 1
        elif x < off:
            b += 1; a = 0
            if b >= N: m = 0
        else:
            a = b = 0
        md[k] = m
    return np.frombuffer(bytes(md), np.uint8)


def score(p, sel):
    s = np.mean(p[sel & ~isC] == 0); c = np.mean(p[sel & isC] == 1)
    return (s + c) / 2, s, c


rows = []
for M in (5, 10, 15, 25, 50):
    v = np.abs(np.array([w[max(0, i - M + 1):i + 1].mean() for i in range(n_all)])).tolist()
    for on10 in range(1, 51):
        for off10 in range(1, on10 + 1):
            for N in (1, 5, 10, 15, 25):
                md = run(v, on10 / 10, off10 / 10, N); p = md[li]
                acc, s, c = score(p, np.ones(len(li), bool))
                rows.append((M, on10 / 10, off10 / 10, N, acc, s, c, score(p, first)[0], score(p, ~first)[0],
                             int(np.count_nonzero(np.diff(md.astype(int))))))
with open(os.path.join(O, 'yaw_sweep_two.csv'), 'w', newline='') as f:
    c = csv.writer(f); c.writerow(['M', 'on', 'off', 'N', 'acc', 'straight_ok', 'curve_ok', 'acc_first', 'acc_second', 'switches']); c.writerows(rows)


def show(tag, r):
    print('%-26s M=%2d(%2.0f초) 곡선 %.1f 이상 · 직선 %.1f 미만 · %2d프레임 | 정확도 %.3f (직선 %.0f%% 곡선 %.0f%%) | 앞 %.3f 뒤 %.3f | 전환 %d | 지연 약 %.1f초'
          % (tag, r[0], r[0] / 5, r[1], r[2], r[3], r[4], 100 * r[5], 100 * r[6], r[7], r[8], r[9], ((r[0] - 1) / 2 + r[3] - 1) / 5))


print('조합', len(rows))
key = lambda r: r[4]
show('전체 최고(두 기준)', max(rows, key=key))
show('전체 최고(기준 하나)', max((r for r in rows if r[1] == r[2]), key=key))
for lim in (2, 3, 5):
    show('지연 %d초 이내 최고' % lim, max((r for r in rows if ((r[0] - 1) / 2 + r[3] - 1) / 5 <= lim and r[9] <= 100), key=key))
show('두 절반 모두 좋은 것', max(rows, key=lambda r: min(r[7], r[8])))
best = max(r[4] for r in rows)
near = [r for r in rows if r[4] >= best - 0.01]
print('최고-0.01 안 %d개: on %.1f~%.1f, off %.1f~%.1f, M %d~%d, N %d~%d' % (len(near),
      min(r[1] for r in near), max(r[1] for r in near), min(r[2] for r in near), max(r[2] for r in near),
      min(r[0] for r in near), max(r[0] for r in near), min(r[3] for r in near), max(r[3] for r in near)))
