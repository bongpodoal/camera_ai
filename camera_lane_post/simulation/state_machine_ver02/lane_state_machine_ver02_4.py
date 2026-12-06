#!/usr/bin/env python3
"""차선 신뢰도 상태기 ver02 4차 수정 (2026-12-03). ver02_3 (lane_state_machine_ver02_3.py) 에 한 줄 규칙 추가, ver02_3 은 그대로.
사용자: "한쪽 H 면 하한 60 으로 묶어서 새 버전"
  추가 규칙: 왼쪽·오른쪽 중 한쪽만 H (다른 쪽은 L · V_H · V_L · X) 이고 경로가 있으면 (경로 상태 ≠ 0) 신뢰도 하한 60
            → 신뢰도가 60 밑으로 내려가지 않으므로 Normal → Bad (D2, 60 미만 3프레임) 이 일어나지 않음
            이미 Bad 인 상태에서 한쪽 H 가 오면 신뢰도는 최소 60 부터 5점씩 올라가 U1 (75 이상 5프레임) 로 Normal
  예외: 경로 없음(경로 상태 0) 이면 하한 없음 · 후처리 결과 끊김(T0) 은 그대로 바로 Bad
  나머지 (H/H = 100·Good, 1점씩 하락, 100점이면 바로 100, 한 칸씩 전환) 는 ver02_3 과 같음"""
import numpy as np
import lane_state_machine_ver02_3 as M3
from lane_state_machine_ver02_3 import GOOD, NORMAL, BAD, NAME
P4 = dict(M3.P3, ONE_H_FLOOR=60)


class LaneStateMachineV02_4(M3.LaneStateMachineV02_3):
    def __init__(self, **p):
        super().__init__(**dict(P4, **p))

    def step(self, score, valid=True, hh=False, floor=False):
        if floor and valid and not hh:
            f = self.p['ONE_H_FLOOR']
            score = max(float(score), f)        # 목표 점수가 60 밑이면 60 을 목표로
            if self.c < f: self.c = float(f)    # 이미 60 밑이면 60 으로 올림
        return super().step(score, valid, hh)


def run(scores, valid, sid, hh, oneh, **p):
    m = LaneStateMachineV02_4(**p); n = len(scores)
    st = np.empty(n, int); cs = np.empty(n); trs = [''] * n
    for k in range(n):
        if k and sid[k] != sid[k - 1]: m.reset()
        st[k], trs[k], cs[k] = m.step(scores[k], bool(valid[k]), bool(hh[k]), bool(oneh[k]))
    return st, trs, cs
