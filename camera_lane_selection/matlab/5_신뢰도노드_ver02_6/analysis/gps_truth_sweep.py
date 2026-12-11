# -*- coding: utf-8 -*-
"""GPS 경로점의 도로 곡률로 직선/곡선 정답지를 만들고 요레이트 기준을 다시 시험한다.

정답: 경로 위 15 m 구간의 방향 변화 / 15 m = 곡률. 곡률 반경이 R 이하이면 곡선 (R = 50 · 100 · 150 m).
영상 시각 -> 경로 거리: 영상에 GPS 기록이 없어 두 가지로 맞춘다.
  anchor : 누적 회전각 45 · 170 · 250 · 330 도(큰 코너)가 처음 되는 곳 4개를 기준점으로, 사이는 움직인 시간에 비례
  const  : 기준점 없이 처음~끝을 움직인 시간에 비례 (요레이트를 쓰지 않음)
"""
import csv, os
import numpy as np

H = os.path.dirname(os.path.abspath(__file__)); O = os.path.join(H, '결과')
ROUTE = r'C:\camera_ai\gps\halla_ws\src\gps_waypoint_tracker_ros2\route_reference\Halla_FullRoute_3m_Waypoints.csv'
RADII = (50, 100, 150)
R = list(csv.DictReader(open(ROUTE, encoding='utf-8-sig')))
rs = np.array([float(r['ArcLength_m']) for r in R])
rh = np.degrees(np.unwrap([float(r['Yaw_rad']) for r in R])); rh -= rh[0]
rE = np.array([float(r['LocalEast_m']) for r in R]); rN = np.array([float(r['LocalNorth_m']) for r in R])

y = np.genfromtxt(os.path.join(O, 'yaw_video.csv'), delimiter=',', skip_header=1)
fr = y[:, 0].astype(int); w = np.nan_to_num(y[:, 1]); n = len(w)
moving = np.ones(n, bool)
# 정차: 최근 2초 동안 회전이 거의 정확히 0 (영상이 안 바뀜)
for i in range(n):
    moving[i] = np.max(np.abs(w[max(0, i - 5):i + 6])) > 0.15
mt = np.cumsum(moving) / 5.0
vh = np.cumsum(w) / 5.0
vs = np.array([np.median(vh[max(0, i - 12):i + 13]) for i in range(n)])

anchors = [(0.0, 0.0)]
for lv in (45, 170, 250, 330):
    anchors.append((mt[int(np.argmax(vs >= lv))], rs[int(np.argmax(rh >= lv))]))
anchors.append((mt[-1], rs[-1]))
ax, ay = np.array(anchors).T
assert np.all(np.diff(ax) > 0) and np.all(np.diff(ay) > 0), anchors
pos = {'anchor': np.interp(mt, ax, ay), 'const': mt / mt[-1] * rs[-1]}

grid = np.arange(0, rs[-1] + 0.5, 0.5); gh = np.interp(grid, rs, rh)
curv = np.abs(np.interp(grid + 7.5, grid, gh) - np.interp(grid - 7.5, grid, gh)) / 15.0     # deg/m
truth = {(m, rad): np.interp(pos[m], grid, curv) >= np.degrees(1.0 / rad) for m in pos for rad in RADII}


def run(v, on, off, N):
    md = bytearray(n); m = a = b = 0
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
    return np.frombuffer(bytes(md), np.uint8).astype(bool)


def score(p, c, sel=None):
    if sel is None: sel = np.ones(n, bool)
    s = np.mean(~p[sel & ~c]); u = np.mean(p[sel & c])
    return (s + u) / 2, s, u


key = ('anchor', 100)
first = fr <= 3750
rows = []
for M in (5, 10, 15, 25, 50):
    cs = np.concatenate([[0], np.cumsum(w)])
    v = [abs((cs[i + 1] - cs[max(0, i - M + 1)]) / (i + 1 - max(0, i - M + 1))) for i in range(n)]
    for on10 in range(1, 51):
        for off10 in range(1, on10 + 1):
            for N in (1, 5, 10, 15, 25):
                p = run(v, on10 / 10, off10 / 10, N)
                row = [M, on10 / 10, off10 / 10, N]
                for m in ('anchor', 'const'):
                    for rad in RADII:
                        row += list(score(p, truth[(m, rad)]))
                row += [score(p, truth[key], first)[0], score(p, truth[key], ~first)[0], int(np.count_nonzero(p[1:] != p[:-1]))]
                rows.append(row)
names = ['M', 'on', 'off', 'N'] + ['%s%d_%s' % (m, r, q) for m in ('anchor', 'const') for r in RADII for q in ('acc', 'straight', 'curve')] + ['first', 'second', 'switches']
with open(os.path.join(O, 'gps_sweep.csv'), 'w', newline='') as f:
    c = csv.writer(f); c.writerow(names); c.writerows(rows)

ix = {k: i for i, k in enumerate(names)}
res = list(csv.DictReader(open(os.path.join(os.path.dirname(H), 'out', 'result.csv'), encoding='utf-8')))
c1 = np.array([float(r['road_mode'] or 0) == 1 for r in res])
print('기준점(움직인 시간 s, 경로 거리 m):', [(round(float(a)), round(float(b))) for a, b in anchors])
print('정차로 본 시간 %.0f초' % (np.sum(~moving) / 5))
for m in ('anchor', 'const'):
    for rad in RADII:
        t = truth[(m, rad)]; col = '%s%d_acc' % (m, rad)
        best = max(rows, key=lambda r: r[ix[col]])
        old = [r for r in rows if r[0] == 15 and r[1] == 1.2 and r[2] == 0.5 and r[3] == 15][0]
        print('%-6s R<=%3dm 곡선비율 %2.0f%% | 최고 M=%2d on %.1f off %.1f N=%2d = %.3f | 1.2/0.5 = %.3f | 현재 C1 = %.3f' % (
            m, rad, 100 * t.mean(), best[0], best[1], best[2], best[3], best[ix[col]], old[ix[col]], score(c1, t)[0]))
a = max(rows, key=lambda r: r[ix['first']]); b = max(rows, key=lambda r: r[ix['second']])
print('앞 절반에서 고름 M=%d on %.1f off %.1f N=%d: %.3f -> %.3f' % (a[0], a[1], a[2], a[3], a[ix['first']], a[ix['second']]))
print('뒤 절반에서 고름 M=%d on %.1f off %.1f N=%d: %.3f -> %.3f' % (b[0], b[1], b[2], b[3], b[ix['second']], b[ix['first']]))

# 눈으로 만든 정답지와 비교
L = [r for r in csv.DictReader(open(os.path.join(H, 'road_label.csv'))) if r['label'] != 'X']
li = np.array([int(r['frame']) - fr[0] for r in L]); mine = np.array([r['label'] == 'C' for r in L])
for rad in RADII:
    g = truth[('anchor', rad)][li]
    print('눈 정답지 vs GPS(R<=%dm): 일치 %.0f%% (직선 %.0f%% · 곡선 %.0f%%)' % (rad, 100 * np.mean(g == mine), 100 * np.mean(~g[~mine]), 100 * np.mean(g[mine])))

best = max(rows, key=lambda r: r[ix['anchor100_acc']])
cs = np.concatenate([[0], np.cumsum(w)])
M = int(best[0]); v = [abs((cs[i + 1] - cs[max(0, i - M + 1)]) / (i + 1 - max(0, i - M + 1))) for i in range(n)]
pb = run(v, best[1], best[2], int(best[3]))
with open(os.path.join(O, 'gps_frames.csv'), 'w', newline='') as f:
    c = csv.writer(f); c.writerow(['frame', 't', 'pos_m', 'yaw_v', 'truth50', 'truth100', 'truth150', 'best', 'c1', 'video_head'])
    for i in range(n):
        c.writerow([fr[i], i / 5, pos['anchor'][i], v[i]] + [int(truth[('anchor', r)][i]) for r in RADII] + [int(pb[i]), int(c1[i]), vh[i]])
with open(os.path.join(O, 'gps_route.csv'), 'w', newline='') as f:
    c = csv.writer(f); c.writerow(['s', 'east', 'north', 'head', 'curv_deg_m'])
    for i in range(len(rs)):
        c.writerow([rs[i], rE[i], rN[i], rh[i], np.interp(rs[i], grid, curv)])
