#!/usr/bin/env python3
"""MIL 검증 4-3: 노드 출력(<out>/post.csv)을 MATLAB 기준(<ref>/ref_post.csv)과 비교한다. 사용: python3 verify_post.py <out 폴더> <ref 폴더>
두 CSV 는 같은 열 순서(재생 도구 post.csv 와 같음)이고, 행 = 보낸 순서. numpy 만 필요.
합격 = '기준과 일치': 정수 상태(valid·frame·status·state·cat·flag) 100%, 연속 값 최대 차이 1e-9 이하(부동소수 오차 수준), NaN 위치 불일치 0."""
import sys, csv, numpy as np
out, ref = sys.argv[1].rstrip('/') + '/', sys.argv[2].rstrip('/') + '/'
hdr = next(csv.reader(open(out + 'post.csv')))
P = np.atleast_2d(np.genfromtxt(out + 'post.csv', delimiter=',', skip_header=1))
R = np.atleast_2d(np.genfromtxt(ref + 'ref_post.csv', delimiter=',', skip_header=1))
c = {h: i for i, h in enumerate(hdr)}
print('프레임 수: 노드 %d, 기준 %d, 노드 출력 없음 %d' % (len(P), len(R), int(np.isnan(P[:, c['valid']]).sum())))
n = min(len(P), len(R)); P, R = P[:n], R[:n]
ints = ['valid', 'frame', 'status_l', 'status_r', 'center_state', 'center_valid', 'path_state', 'path_valid', 'path_cat', 'slewed', 'c0lim', 'status']
ok = True; s = []
for k in ints:
    r = float((P[:, c[k]] == R[:, c[k]]).mean()); ok &= r == 1.0; s.append('%s %.4f' % (k, r))
print('정수 일치율: ' + ' | '.join(s))
v = R[:, c['valid']] == 1
print('valid 프레임 %d / %d' % (int(v.sum()), n))
st = P[:, c['status']]
print('status (노드): Good %d · Normal %d · Bad %d · 빈 %d · 알 수 없음 %d' % tuple(int((st == k).sum()) for k in (1, 2, 3, 0, -1)))
groups = {'left': [f'left{k}' for k in range(4)], 'right': [f'right{k}' for k in range(4)], 'center': [f'center{k}' for k in range(4)],
          'path': [f'path{k}' for k in range(4)], 'path_raw': [f'path_raw{k}' for k in range(4)],
          'score': ['score_l', 'score_r', 'center_score'], 'dt': ['dt'], 'path_age': ['path_age'], 'path_xmax': ['path_xmax']}
s = []; worst = 0.0
for g, cols in groups.items():
    a = P[np.ix_(v, [c[x] for x in cols])]; b = R[np.ix_(v, [c[x] for x in cols])]
    nm = int((np.isfinite(a) != np.isfinite(b)).sum()); d = np.abs(a - b); d = float(np.nanmax(d)) if np.isfinite(d).any() else 0.0
    worst = max(worst, d); ok &= nm == 0 and d <= 1e-9; s.append('%s (%.2e, %d)' % (g, d, nm))
print('최대차/NaN불일치: ' + ' | '.join(s))
pm = P[:, c['proc_ms']]; pm = pm[np.isfinite(pm)]
print('처리시간 ms: 노드3 중앙값 %.4f 최대 %.3f' % (np.median(pm), pm.max()))
print('판정:', '기준과 일치' if ok else '불일치 있음 (위 수치 확인)')
