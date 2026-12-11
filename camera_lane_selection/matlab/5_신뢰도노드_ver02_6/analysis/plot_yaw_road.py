# -*- coding: utf-8 -*-
"""요레이트 직선/곡선 시험의 요약 그림과 '급한 코너만' 판정 표. sweep_yaw_road.m 다음에 실행."""
import csv, os
import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams['font.family'] = 'Malgun Gothic'; plt.rcParams['axes.unicode_minus'] = False
H = os.path.dirname(os.path.abspath(__file__)); O = os.path.join(H, '결과')
y = np.genfromtxt(os.path.join(O, 'yaw_video.csv'), delimiter=',', skip_header=1)
fr = y[:, 0].astype(int); w = np.nan_to_num(y[:, 1]); N = len(w); t = (fr - fr[0]) / 5
L = list(csv.DictReader(open(os.path.join(H, 'road_label.csv'))))
li = np.array([int(r['frame']) - fr[0] for r in L]); lab = np.array([r['label'] for r in L]); idx = np.arange(len(L))
past = lambda M: np.array([w[max(0, i - M + 1):i + 1].mean() for i in range(N)])
sharp = (lab == 'C') & (((idx >= 146) & (idx <= 153)) | ((idx >= 280) & (idx <= 283)))
gentle = (lab == 'C') & ~sharp; st = lab == 'S'
print('급한 코너 장면 %d · 완만한 곡선 %d · 직선 %d' % (sharp.sum(), gentle.sum(), st.sum()))
print('과거 M프레임 평균 |요레이트| >= T 이면 곡선')
for M in (10, 25):
    s = np.abs(past(M))[li]
    for T in (0.8, 1.0, 1.2, 1.5, 2.0):
        h = s >= T
        print('  M=%2d(%2.0f초) T=%.1f | 급한 코너 맞힘 %3.0f%% · 완만한 곡선 맞힘 %3.0f%% · 직선을 곡선이라 함 %3.0f%%'
              % (M, M / 5, T, 100 * h[sharp].mean(), 100 * h[gentle].mean(), 100 * h[st].mean()))
s = np.abs(past(25))
fig, ax = plt.subplots(3, 1, figsize=(17, 11), gridspec_kw={'height_ratios': [3, 2, 2]})
for i in range(len(L)):
    if lab[i] != 'S':
        c = '#f5a54a' if lab[i] == 'C' else '#bbbbbb'
        for a in ax[:2]:
            a.axvspan(t[li[i]] - 2.5, t[li[i]] + 2.5, color=c, alpha=.45, lw=0)
ax[0].plot(t, s, 'k', lw=1); ax[0].axhline(0.8, color='r', ls='--', lw=1); ax[0].set_ylim(0, 6)
ax[0].set_ylabel('|요레이트| 5초 평균 (°/s)')
ax[0].set_title('주황 = 정답지 곡선 · 회색 = 애매(제외) · 흰 바탕 = 직선    빨간 점선 = 0.8°/s')
ax[1].plot(t, np.cumsum(w) / 5, lw=1.2); ax[1].set_ylabel('누적 회전각 (°)'); ax[1].set_xlabel('시간 (초)')
for a in ax[:2]:
    a.set_xlim(0, t[-1])
sv = np.abs(past(25))[li]
bins = np.arange(0, 4.01, 0.2)
ax[2].hist([np.clip(sv[st], 0, 3.99), np.clip(sv[gentle], 0, 3.99), np.clip(sv[sharp], 0, 3.99)], bins=bins, density=True,
           label=['직선', '완만한 곡선', '급한 코너'], color=['#4a78c8', '#f5a54a', '#c8322a'])
ax[2].set_xlabel('|요레이트| 5초 평균 (°/s)'); ax[2].set_ylabel('비율'); ax[2].legend()
plt.tight_layout(); plt.savefig(os.path.join(O, '요레이트_직선곡선.png'), dpi=90)
