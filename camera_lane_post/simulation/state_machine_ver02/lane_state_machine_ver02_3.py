#!/usr/bin/env python3
"""차선 신뢰도 상태기 ver02 3차 수정 (2026-12-03). ver02 · ver02_2 는 그대로 두고 새로 만듦.
사용자 지적 (ver02_2 뒤)
  - 신뢰도가 깎여도 한 번에 하한을 찍는 일은 state 에서 있을 수 없음 → 계단식으로 1점씩 깎임
  - Good 중 원래 100점인 상황이 오면 100 으로 돌아옴
  - 왼쪽 H · 오른쪽 H (둘 다 카메라가 직접 본 차선) 이면 신뢰도 100, 상태 Good
규칙
  1. H/H 프레임: 신뢰도 = 100, 상태 = Good (어느 상태에서든 바로; 전환 이름 HH)
  2. 그 밖의 프레임: 조건 점수(가장 낮은 조건 점수)를 목표로 신뢰도가 움직임
       내려갈 때 한 프레임에 DN_RATE 점(1점)씩 · 올라갈 때 한 프레임에 UP_RATE 점(5점)씩 · 조건 점수가 100 이면 바로 100
  3. 상태 (한 칸씩): D1 Good→Normal 신뢰도 85 미만 2프레임 연속 · D2 Normal→Bad 60 미만 3프레임 연속(Normal 3프레임 뒤)
                   U1 Bad→Normal 75 이상 5프레임 연속 · U2 Normal→Good 95 이상 5프레임 연속
  4. 예외 T0: 후처리 결과가 2프레임 연속 안 옴 → Bad (점수를 계산할 수 없음)"""
import numpy as np
GOOD, NORMAL, BAD = 1, 2, 3
NAME = {GOOD: 'Good', NORMAL: 'Normal', BAD: 'Bad'}
P3 = dict(DN_RATE=1, UP_RATE=5, G_DN=85, G_DN_N=2, B_DN=60, B_DN_N=3, MIN_NORMAL=3, B_UP=75, B_UP_N=5, G_UP=95, G_UP_N=5, MISS_N=2)


class LaneStateMachineV02_3:
    def __init__(self, **p):
        self.p = dict(P3, **p); self.reset()

    def reset(self):
        self.state = GOOD; self.c = 100.0; self.dn = self.up = self.miss = self.in_normal = 0

    def step(self, score, valid=True, hh=False):
        p = self.p; tr = ''
        if not valid:
            self.miss += 1; self.dn = self.up = 0
            if self.miss >= p['MISS_N'] and self.state != BAD: self.state = BAD; tr = 'T0'
            return self.state, tr, self.c
        self.miss = 0
        if hh:
            self.c = 100.0; self.dn = self.up = 0
            if self.state != GOOD: self.state = GOOD; tr = 'HH'
            return self.state, tr, self.c
        sc = float(score)
        if sc >= 100: self.c = 100.0
        elif sc < self.c: self.c = max(sc, self.c - p['DN_RATE'])
        else: self.c = min(sc, self.c + p['UP_RATE'])
        c = self.c; s = self.state
        if s == NORMAL: self.in_normal += 1
        if s == GOOD:
            self.dn = self.dn + 1 if c < p['G_DN'] else 0
            if self.dn >= p['G_DN_N']: self.state = NORMAL; self.dn = self.up = self.in_normal = 0; tr = 'D1'
        elif s == NORMAL:
            self.dn = self.dn + 1 if c < p['B_DN'] else 0
            self.up = self.up + 1 if c >= p['G_UP'] else 0
            if self.dn >= p['B_DN_N'] and self.in_normal >= p['MIN_NORMAL']: self.state = BAD; self.dn = self.up = 0; tr = 'D2'
            elif self.up >= p['G_UP_N']: self.state = GOOD; self.dn = self.up = 0; tr = 'U2'
        else:
            self.up = self.up + 1 if c >= p['B_UP'] else 0
            if self.up >= p['B_UP_N']: self.state = NORMAL; self.dn = self.up = self.in_normal = 0; tr = 'U1'
        return self.state, tr, c


def run(scores, valid, sid, hh, **p):
    m = LaneStateMachineV02_3(**p); n = len(scores)
    st = np.empty(n, int); cs = np.empty(n); trs = [''] * n
    for k in range(n):
        if k and sid[k] != sid[k - 1]: m.reset()
        st[k], trs[k], cs[k] = m.step(scores[k], bool(valid[k]), bool(hh[k]))
    return st, trs, cs
