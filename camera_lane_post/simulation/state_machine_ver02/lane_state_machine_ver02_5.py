#!/usr/bin/env python3
"""차선 신뢰도 상태기 ver02 5차 수정 (2026-12-03). ver02_3 위에 새로 만듦 (ver02_3 · ver02_4 그대로).
사용자: "아직도 한쪽 차선이 H 또는 L 이라도 State 가 Bad 임" → 한쪽이라도 H 또는 L 이면 Bad 가 아님
  추가 규칙 (keep = 왼쪽 또는 오른쪽이 H(카메라) 또는 L(예측) 이고 경로가 있음(경로 상태 ≠ 0), H/H 는 ver02_3 대로 100·Good)
    - 신뢰도 하한 60 (60 밑이면 60 으로)
    - 상태가 Bad 이면 그 프레임에 Normal 로 (전환 이름 KEEP, 한 칸 위)
    - Normal → Bad (D2) 는 keep 프레임에서 일어나지 않음 (신뢰도가 60 밑으로 안 내려감)
  예외: 경로 없음(경로 상태 0) · 후처리 결과 끊김(T0) 은 그대로
  나머지 (H/H = 100·Good, 1점씩 하락, 100점이면 바로 100, 5점씩 상승, D1·D2·U1·U2) 는 ver02_3 과 같음"""
import numpy as np
import lane_state_machine_ver02_3 as M3
from lane_state_machine_ver02_3 import GOOD, NORMAL, BAD, NAME
P5 = dict(M3.P3, KEEP_FLOOR=60)


class LaneStateMachineV02_5(M3.LaneStateMachineV02_3):
    def __init__(self, **p):
        super().__init__(**dict(P5, **p))

    def step(self, score, valid=True, hh=False, keep=False):
        if keep and valid and not hh:
            f = self.p['KEEP_FLOOR']; score = max(float(score), f)
            if self.c < f: self.c = float(f)
            if self.state == BAD:
                self.state = NORMAL; self.dn = self.up = self.in_normal = 0; self.miss = 0
                st, tr, c = super().step(score, valid, hh)
                return st, (tr or 'KEEP'), c
        return super().step(score, valid, hh)


def run(scores, valid, sid, hh, keep, **p):
    m = LaneStateMachineV02_5(**p); n = len(scores)
    st = np.empty(n, int); cs = np.empty(n); trs = [''] * n
    for k in range(n):
        if k and sid[k] != sid[k - 1]: m.reset()
        st[k], trs[k], cs[k] = m.step(scores[k], bool(valid[k]), bool(hh[k]), bool(keep[k]))
    return st, trs, cs
