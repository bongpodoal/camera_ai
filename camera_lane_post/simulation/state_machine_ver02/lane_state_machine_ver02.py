#!/usr/bin/env python3
"""차선 신뢰도 상태기 ver02 (Good · Normal · Bad). ver01 (state_machine/lane_state_machine.py) 과 같은 틀에 기준값을 인자로 받음.
ver02 기준값은 sweep_ver02.py 비교 결과로 정해서 P02 에 적음 (정하기 전에는 ver01 값).

전환 (우선순위 순, 프레임 = 0.2 s)
  T0  후처리 결과가 MISS_N 프레임 연속 안 옴             → Bad
  T6  점수 ≤ ZERO (경로 없음 · 양쪽 X) 이고 ZERO_N 프레임 연속 → Bad   (ver02 새로, ZERO_N=None 이면 안 씀 → T1 이 처리)
  T1  점수 < B_DN 이 B_DN_N 프레임 연속                  → Bad
  T2  Good 에서 점수 < G_DN                              → Normal (즉시)
  T5  Bad 에서 점수 ≥ D_UP 이 D_UP_N 프레임 연속         → Good (D_UP=None 이면 안 씀)
  T3  Bad 에서 점수 ≥ B_UP 이 B_UP_N 프레임 연속         → Normal
  T4  Normal 에서 점수 ≥ G_UP 이 G_UP_N 프레임 연속      → Good"""
GOOD, NORMAL, BAD = 1, 2, 3
NAME = {GOOD: 'Good', NORMAL: 'Normal', BAD: 'Bad'}
P01 = dict(G_DN=85, B_DN=60, B_DN_N=2, B_UP=80, B_UP_N=5, G_UP=95, G_UP_N=3, D_UP=95, D_UP_N=5, MISS_N=2, ZERO=None, ZERO_N=None)
# ver02 확정 후보 (2026-12-03, 결과/상태기_ver02/20261203_2133_전환기준_후보비교): ver01 에서 Bad→Normal 만 80점 5프레임 → 75점 5프레임
#   (ver02 점수표에서 한쪽 실측·폭 3.0~3.3/4.3~4.8 이 75~80점 = Normal 이라, 80점이면 Bad 에서 Normal 로 못 돌아옴)
P02 = dict(P01, B_UP=75)


class LaneStateMachineV02:
    def __init__(self, start=GOOD, **p):
        self.p = dict(P02, **p); self.reset(start)

    def reset(self, start=GOOD):
        self.state = start; self.up_b = self.up_g = self.up_d = self.miss = self.low = self.zero = 0

    def step(self, score, valid=True):
        p = self.p; prev = self.state; tr = ''
        if not valid:
            self.miss += 1; self.up_b = self.up_g = self.up_d = 0
            if self.miss >= p['MISS_N'] and self.state != BAD: self.state = BAD; tr = 'T0'
        else:
            self.miss = 0
            self.low = self.low + 1 if score < p['B_DN'] else 0
            self.zero = self.zero + 1 if (p['ZERO'] is not None and score <= p['ZERO']) else 0
            if p['ZERO_N'] and self.zero >= p['ZERO_N'] and self.state != BAD:
                self.state = BAD; self.up_b = self.up_g = self.up_d = 0; tr = 'T6'
            elif self.low >= p['B_DN_N'] and self.state != BAD:
                self.state = BAD; self.up_b = self.up_g = self.up_d = 0; tr = 'T1'
            elif score < p['G_DN'] and self.state == GOOD:
                self.state = NORMAL; self.up_b = self.up_g = self.up_d = 0; tr = 'T2'
            elif self.state == BAD:
                self.up_b = self.up_b + 1 if score >= p['B_UP'] else 0
                self.up_d = self.up_d + 1 if (p['D_UP'] is not None and score >= p['D_UP']) else 0
                if p['D_UP'] is not None and self.up_d >= p['D_UP_N']:
                    self.state = GOOD; self.up_b = self.up_g = self.up_d = 0; tr = 'T5'
                elif self.up_b >= p['B_UP_N']:
                    self.state = NORMAL; self.up_b = self.up_d = 0; self.up_g = 1 if score >= p['G_UP'] else 0; tr = 'T3'
            elif self.state == NORMAL:
                self.up_g = self.up_g + 1 if score >= p['G_UP'] else 0
                if self.up_g >= p['G_UP_N']: self.state = GOOD; self.up_g = 0; tr = 'T4'
        return self.state, tr


def run(scores, valid, sid, **p):
    """프레임 배열 → 상태 배열 (sid 가 바뀌면 Good 에서 다시 시작)"""
    import numpy as np
    m = LaneStateMachineV02(**p); st = np.empty(len(scores), int); trs = [''] * len(scores)
    for k in range(len(scores)):
        if k and sid[k] != sid[k - 1]: m.reset()
        st[k], trs[k] = m.step(float(scores[k]), bool(valid[k]))
    return st, trs
