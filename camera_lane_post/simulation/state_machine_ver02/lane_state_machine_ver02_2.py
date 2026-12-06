#!/usr/bin/env python3
"""차선 신뢰도 상태기 ver02 2차 수정 (2026-12-03). ver02(lane_state_machine_ver02.py)는 그대로 두고 새로 만듦.
사용자 지적: "Good 이었다가 Normal 이 바로 뜰 수는 없음 · 신뢰도가 갑자기 100 → 80점 또는 Bad 로 뜨는 건 말이 안 됨"
바꾼 것
  1. 신뢰도 점수를 바로 쓰지 않고 천천히 따라가게 함 (표시·CAN Byte 26 신뢰도도 이 값)
       C(t) = C(t-1) + 바뀐 만큼, 단 한 프레임에 내려가는 폭 ≤ DN_RATE 점, 올라가는 폭 ≤ UP_RATE 점
       예) DN_RATE 15: 100 → 0 점 프레임이 와도 85 · 70 · 55 … 로 1프레임에 15점씩, 올라갈 때는 1프레임에 5점씩
  2. 상태는 한 칸씩만 (Good ↔ Normal ↔ Bad). Good → Bad · Bad → Good 바로 가는 길 없음
  3. 내려갈 때도 연속 확인: Good → Normal = C < G_DN 이 G_DN_N 프레임 연속 · Normal → Bad = C < B_DN 이 B_DN_N 프레임 연속
     그리고 Normal 에 들어오면 최소 MIN_NORMAL 프레임은 머문 뒤에 Bad 로 감
  4. 올라갈 때: Bad → Normal = C ≥ B_UP 이 B_UP_N 프레임 연속 · Normal → Good = C ≥ G_UP 이 G_UP_N 프레임 연속
  5. 안전장치 T0 (후처리 결과가 MISS_N 프레임 연속 안 옴) 만 예외로 바로 Bad (점수를 계산할 수 없음)
전환 이름: D1 Good→Normal · D2 Normal→Bad · U1 Bad→Normal · U2 Normal→Good · T0 결과 끊김→Bad"""
import numpy as np
GOOD, NORMAL, BAD = 1, 2, 3
NAME = {GOOD: 'Good', NORMAL: 'Normal', BAD: 'Bad'}
# 값: 원본 RGB 4,506장 + RGB 시나리오(위험 확인용) 에서 후보 256개 비교 후 고름 (2026-12-03)
P2 = dict(DN_RATE=15, UP_RATE=5, G_DN=85, G_DN_N=2, B_DN=60, B_DN_N=3, MIN_NORMAL=3, B_UP=75, B_UP_N=5, G_UP=95, G_UP_N=5, MISS_N=2)


class LaneStateMachineV02_2:
    def __init__(self, start=GOOD, **p):
        self.p = dict(P2, **p); self.reset(start)

    def reset(self, start=GOOD):
        self.state = start; self.c = 100.0; self.dn = self.up = self.miss = 0; self.in_normal = 0

    def smooth(self, score):
        d = float(score) - self.c
        d = max(-self.p['DN_RATE'], min(self.p['UP_RATE'], d))
        self.c = min(100.0, max(0.0, self.c + d)); return self.c

    def step(self, score, valid=True):
        p = self.p; tr = ''
        if not valid:
            self.miss += 1; self.dn = self.up = 0
            if self.miss >= p['MISS_N'] and self.state != BAD:
                self.state = BAD; tr = 'T0'; self.c = min(self.c, p['B_DN'] - 1)
            return self.state, tr, self.c
        self.miss = 0; c = self.smooth(score)
        s = self.state
        if s == NORMAL: self.in_normal += 1
        if s == GOOD:
            self.dn = self.dn + 1 if c < p['G_DN'] else 0
            if self.dn >= p['G_DN_N']: self.state = NORMAL; self.dn = self.up = 0; self.in_normal = 0; tr = 'D1'
        elif s == NORMAL:
            self.dn = self.dn + 1 if c < p['B_DN'] else 0
            self.up = self.up + 1 if c >= p['G_UP'] else 0
            if self.dn >= p['B_DN_N'] and self.in_normal >= p['MIN_NORMAL']: self.state = BAD; self.dn = self.up = 0; tr = 'D2'
            elif self.up >= p['G_UP_N']: self.state = GOOD; self.dn = self.up = 0; tr = 'U2'
        else:
            self.up = self.up + 1 if c >= p['B_UP'] else 0
            if self.up >= p['B_UP_N']: self.state = NORMAL; self.dn = self.up = 0; self.in_normal = 0; tr = 'U1'
        return self.state, tr, c


def run(scores, valid, sid, **p):
    m = LaneStateMachineV02_2(**p); n = len(scores)
    st = np.empty(n, int); cs = np.empty(n); trs = [''] * n
    for k in range(n):
        if k and sid[k] != sid[k - 1]: m.reset()
        st[k], trs[k], cs[k] = m.step(float(scores[k]), bool(valid[k]))
    return st, trs, cs
