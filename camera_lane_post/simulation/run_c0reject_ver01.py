#!/usr/bin/env python3
"""C0 튐 거절 (후보정 2 새 조건 후보, 2026-12-03) — 원래 후처리(lane_post_entry)와 부딪히지 않게 다시 세운 조건
  적용: 직선 모드(후보정 1 직선/곡선 판정 그대로)에서, 출처 1(카메라 실측) 차선만
  기준값 = 마지막으로 받아들인 실측 C0 (그 차선)
  a) |새 C0 - 기준| < 0.3 m            → 그대로 통과, 기준 갱신          (옛 값으로 고정하지 않음)
  b) 좌우 둘 다 같은 방향으로 움직임     → 그대로 통과 (차가 옆으로 움직인 것)   (두 차선 차이 변화 < 0.2 m)
  c) |새 C0 - 기준| >= 1.0 m           → 그대로 통과 (후처리 이상값 거절 1.0 m·2프레임이 맡음, 차로 변경 포함)
  d) 0.3 ~ 1.0 m 튐                   → 이 프레임은 출처 0(못 봄)으로 후처리에 넘김 (값을 옛 값으로 바꾸지 않음)
                                         같은 자리(서로 0.3 m 안)에 N프레임 연속이면 새 값 받아들임 (기본 N = 3)
  곡선 모드 · 출처 2/0 차선: 그대로 통과
입력 base_ver01/recs_후보정전.pkl + base_ver01/recs.pkl 의 road_mode → 출력 base_ver01/recs_C0튐거절_N{N}.pkl
python3 run_c0reject_ver01.py [N]"""
import sys, numpy as np, pandas as pd
import pipeline as PL
TH, BIG, SAME, N = 0.3, 1.0, 0.2, int(sys.argv[1]) if len(sys.argv) > 1 else 3
PL.set_camera(1.1, 2.4)
raw = pd.read_pickle('base_ver01/recs_후보정전.pkl'); c, s, p = PL.to_tables(raw.to_dict('records'))
mode = pd.read_pickle('base_ver01/recs.pkl').set_index('frame').road_mode
s = s.sort_values('frame').reset_index(drop=True)
TL, TR = ['tl0', 'tl1', 'tl2', 'tl3'], ['tr0', 'tr1', 'tr2', 'tr3']
ref = [np.nan, np.nan]; cand = [np.nan, np.nan]; cnt = [0, 0]
PL._post.c_post_reset(); q = np.zeros(31); rows = []; flags = []
for _, r in s.iterrows():
    if r.valid != 1:
        rows.append(dict(frame=r.frame, valid=0, **{k: np.nan for k in PL.POST_COLS})); flags.append((0, 0)); continue
    src = [float(r.srcL), float(r.srcR)]; c0 = [r.tl0, r.tr0]; fl = [0, 0]
    straight = mode.get(r.frame, 0) == 0
    d = [c0[k] - ref[k] if src[k] == 1 and np.isfinite(ref[k]) else np.nan for k in (0, 1)]
    both = all(np.isfinite(d)) and np.sign(d[0]) == np.sign(d[1]) and abs(d[0] - d[1]) < SAME
    for k in (0, 1):
        if src[k] != 1: cnt[k] = 0; continue
        if not straight or not np.isfinite(d[k]) or abs(d[k]) < TH or both or abs(d[k]) >= BIG:
            ref[k] = c0[k]; cnt[k] = 0; continue
        if cnt[k] > 0 and abs(c0[k] - cand[k]) < TH: cnt[k] += 1
        else: cnt[k] = 1
        cand[k] = c0[k]
        if cnt[k] >= N: ref[k] = c0[k]; cnt[k] = 0; fl[k] = 2          # 같은 자리 N프레임 → 받아들임
        else: src[k] = 0; fl[k] = 1                                     # 이번 프레임은 못 봄으로
    a = np.ascontiguousarray(r[TL].values, float); b = np.ascontiguousarray(r[TR].values, float)
    PL._post.c_post(float(r.frame), src[0], src[1], PL.ptr(a), PL.ptr(b), float(r.W), PL.ptr(q))
    rows.append(dict(frame=r.frame, valid=1, **dict(zip(PL.POST_COLS, q)))); flags.append(tuple(fl))
p2 = pd.DataFrame(rows)
rec = s.merge(p2.drop(columns=['valid']), on='frame').merge(c, on='frame', how='left')
rec['road_mode'] = rec.frame.map(mode).values
rec['rej_l'] = [f[0] for f in flags]; rec['rej_r'] = [f[1] for f in flags]
rec.to_pickle(f'base_ver01/recs_C0튐거절_N{N}.pkl')
print(f'N={N} 거절(못 봄으로 넘김) 좌 {int((rec.rej_l==1).sum())} 우 {int((rec.rej_r==1).sum())} · 받아들임 {int((rec.rej_l==2).sum()+(rec.rej_r==2).sum())}')
