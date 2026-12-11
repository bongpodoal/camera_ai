"""그리는 좌우 선만 '추정선 먼저' 를 따르고, 경로·상태·차선 변경은 지금 그대로 둔 경우의 비교 (pred_first_test.m 을 먼저 실행).

좌우 선 필터는 경로·판정과 서로 영향을 주지 않으므로, 두 계산에서 해당 출력만 골라 합침.
시험 선이 없고 지금 선은 있는 프레임은 지금 선을 씀. 결과: 결과/draw_only_cache.mat
"""
import numpy as np
import scipy.io as sio

T = np.genfromtxt('../out/inputs.csv', delimiter=',', names=True, encoding='utf-8-sig')
fr = T['frame'].astype(int)
src = np.stack([T['srcL'], T['srcR']], 1)
raw = [np.stack([T['%s%d' % (n, k)] for k in range(4)], 1) for n in ('tl', 'tr')]
at = lambda p, x: p[:, 0] + x * p[:, 1] + x * x * p[:, 2] + x ** 3 * p[:, 3]
Z = sio.loadmat('결과/pred_first_cache.mat')['Z']
out = {}
for q, name, key in ((0, '현재 판(0 m)', 'cur'), (1, '3.5 m 판', 'm35')):
    base, test = Z[q, 0].ravel(), Z[q, 1].ravel()
    base = [np.asarray(a, float) for a in base]
    draw, nfall = [], 0
    for s in range(2):
        t = np.asarray(test[s], float).copy()
        fall = ~np.isfinite(t[:, 0]) & np.isfinite(base[s][:, 0])
        t[fall] = base[s][fall]
        nfall += int(fall.sum())
        draw.append(t)
    out[key + '_left'], out[key + '_right'] = draw
    changed = np.zeros(len(fr), bool)
    for s in range(2):
        changed |= np.any(~np.isclose(draw[s], base[s], rtol=0, atol=1e-9, equal_nan=True), 1)
    print('\n=== %s ===' % name)
    print('선이 달라지는 프레임 %d · 지금 선으로 대신한 선 %d개' % (changed.sum(), nfall))
    for label, L, R in (('지금', base[0], base[1]), ('시험', draw[0], draw[1])):
        both = np.isfinite(L[:, 0]) & np.isfinite(R[:, 0])
        s = '%s | 좌우 모두 있음 %d' % (label, both.sum())
        for x in (0, 3.5, 8):
            j = sum(int(np.nansum(np.abs(np.diff(at(v, x))) > 0.3)) for v in (L, R))
            s += ' | 0.3 m 튐 %.1f m %d' % (x, j)
        print(s)
        for x in (3.5, 8):
            E = []
            for k, v in enumerate((L, R)):
                i = np.flatnonzero((src[1:, k] == 1) & (src[:-1, k] == 2)) + 1
                E += list(np.abs(at(v, x)[i - 1] - at(raw[k], x)[i]))
            E = np.array(E); E = E[np.isfinite(E)]
            print('   추정→실측 %d번 %.1f m 앞 오차: 중앙값 %.2f · 0.3 m 초과 %.0f%%' % (len(E), x, np.median(E), 100 * np.mean(E > 0.3)))
        w = at(L, 3.5) - at(R, 3.5)
        cdiff = np.abs((at(L, 3.5) + at(R, 3.5)) / 2 - at(base[2], 3.5))
        m = changed & both & np.isfinite(cdiff)
        print('   바뀐 프레임 중 폭 3.0 m 미만 %d · 4.3 m 초과 %d | 출력 중앙선과 좌우 선 가운데가 0.1 m 넘게 다름 %d · 0.3 m 넘게 %d (바뀐 프레임 %d)'
              % ((w[changed & both] < 3.0).sum(), (w[changed & both] > 4.3).sum(), (cdiff[m] > 0.1).sum(), (cdiff[m] > 0.3).sum(), m.sum()))
sio.savemat('결과/draw_only_cache.mat', out)
