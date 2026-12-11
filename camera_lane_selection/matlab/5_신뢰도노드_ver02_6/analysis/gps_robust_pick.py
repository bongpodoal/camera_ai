# -*- coding: utf-8 -*-
"""조건을 바꿔도 가장 덜 나빠지는 설정을 고른다.

설정: 평균 프레임 M(1~30), 유지 프레임 N(1~30, 진입 = 복귀), 곡선 기준 on, 직선 기준 off (0.1~5.0, off <= on).
      설정 하나를 고정한 채 아래 8개 조건에 모두 적용한다.
조건: 곡선 반경 50 · 100 · 150 m x 영상-GPS 맞춤 2가지(anchor, const) = 6개, 반경 100 m 의 앞 절반 · 뒤 절반 = 2개.
규칙: 8개 중 가장 낮은 정확도가 가장 높은 설정 (같으면 평균이 높은 것).
"""
import os
import numpy as np

H = os.path.dirname(os.path.abspath(__file__))
g = {'__file__': os.path.join(H, 'gps_truth_sweep.py')}   # 정답지 만드는 앞부분만 다시 계산
exec(open(os.path.join(H, 'gps_truth_sweep.py'), encoding='utf-8').read().split('def run(')[0], g)
truth, w, n, fr = g['truth'], g['w'], g['n'], g['fr']

allf = np.ones(n, bool); first = fr <= 3750
names = ['anchor50', 'anchor100', 'anchor150', 'const50', 'const100', 'const150', 'front100', 'back100']
conds = [(truth[(m, r)], allf) for m in ('anchor', 'const') for r in (50, 100, 150)]
conds += [(truth[('anchor', 100)], first), (truth[('anchor', 100)], ~first)]
Pc = np.stack([(t & s) / (t & s).sum() for t, s in conds], 1).astype(np.float32)       # [frame, cond]
Ps = np.stack([(~t & s) / (~t & s).sum() for t, s in conds], 1).astype(np.float32)

TH = np.arange(1, 51) / 10.0
valid = (TH[None, :] <= TH[:, None]).ravel()                  # [on, off]
idx = np.arange(n, dtype=np.int32)
cs = np.concatenate([[0], np.cumsum(w)])


def last_index(ev):
    return np.maximum.accumulate(np.where(ev, idx, -1), axis=1)


res = []
for M in range(1, 31):
    lo = np.maximum(0, idx - M + 1)
    v = np.abs((cs[idx + 1] - cs[lo]) / (idx + 1 - lo))
    for N in range(1, 31):
        win = np.lib.stride_tricks.sliding_window_view(np.concatenate([np.full(N - 1, np.nan), v]), N)
        S = last_index(win.min(1)[None, :] >= TH[:, None])
        R = last_index(win.max(1)[None, :] < TH[:, None])
        p = (S[:, None, :] > R[None, :, :]).reshape(2500, n).astype(np.float32)
        acc = (p @ Pc + 1 - p @ Ps) / 2                       # [설정, 조건]
        worst = np.where(valid, acc.min(1), -1)
        k = np.argmax(worst + 1e-3 * acc.mean(1))
        res.append((float(worst[k]), float(acc[k].mean()), M, N, TH[k // 50], TH[k % 50], acc[k].copy()))
    if M % 5 == 0:
        print('M', M, flush=True)

res.sort(key=lambda r: (r[0], r[1]), reverse=True)
print('상위 8 (가장 낮은 조건 / 8개 평균)')
for r in res[:8]:
    print('  M=%2d N=%2d on %.1f off %.1f : 최저 %.1f 평균 %.1f' % (r[2], r[3], r[4], r[5], 100 * r[0], 100 * r[1]))
b = res[0]
print('1위의 조건별:', '  '.join('%s %.1f' % (nm, 100 * a) for nm, a in zip(names, b[6])))
F = np.genfromtxt(os.path.join(H, '결과', 'gps_frames.csv'), delimiter=',', names=True)
c1 = F['c1'].astype(np.float32)
a = (c1 @ Pc + 1 - c1 @ Ps) / 2
print('현재 C1  조건별:', '  '.join('%s %.1f' % (nm, 100 * x) for nm, x in zip(names, a)), ' 최저 %.1f 평균 %.1f' % (100 * a.min(), 100 * a.mean()))


def delay(r):                       # 직선에서 3 deg/s 로 돌기 시작 -> 곡선 판정까지 프레임 (계산값)
    return int(np.ceil(r[2] * r[4] / 3 - 1e-9)) + r[3] - 1


tie = [r for r in res if r[0] >= res[0][0] - 0.01 and r[4] <= 3]
f = min(tie, key=lambda r: (delay(r), -r[0], -r[1]))
print('1위 지연 %d 프레임 / 1위와 1%%p 이내 %d개' % (delay(res[0]), len(tie)))
print('선정 M=%d N=%d on %.1f off %.1f : 지연 %d 최저 %.1f 평균 %.1f' % (f[2], f[3], f[4], f[5], delay(f), 100 * f[0], 100 * f[1]))
print('선정의 조건별:', '  '.join('%s %.1f' % (nm, 100 * x) for nm, x in zip(names, f[6])))
for M, N in ((f[2] - 1, f[3]), (f[2] + 1, f[3]), (f[2], f[3] - 1), (f[2], f[3] + 1)):
    q = [r for r in res if r[2] == M and r[3] == N][0]
    print('  이웃 M=%d N=%d (on %.1f off %.1f) 최저 %.1f 평균 %.1f' % (M, N, q[4], q[5], 100 * q[0], 100 * q[1]))
