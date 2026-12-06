#!/usr/bin/env python3
"""차선 신뢰도 상태기 (Good · Normal · Bad)
근거: 결과/20261203_1457_신뢰도점수_v1/전환기준.csv · 전환기준_후보비교.csv (RGB 시나리오 162개)

입력 (프레임마다, 5 fps = 0.2 s)
  score     : 프레임 신뢰도 0~100 % (조건별_점수표.csv 의 걸린 조건 중 최솟값)
  valid     : 이번 주기에 후처리 출력이 새로 왔는지
  gps_ready : GPS 인계 가능 (0x321 활성 · RTK fix · 헤딩 유효 · 경로 1 m 안)
              지금은 GPS 가 항상 준비된 것으로 가정 (기본값 True, 2026-12-03 결정) → Bad = 항상 GPS 주행
출력
  state (1 Good · 2 Normal · 3 Bad) · 전환 이름 · 0x320 Request (2 카메라 / 0 해제) · 주행 주체 (camera / gps / stop) · Byte 26 신뢰도

전환 (우선순위 순)
  T0  후처리 결과가 2프레임 연속(전혀) 안 옴 → Bad
  T1  score < 60 이 2프레임 연속          → Bad (Good·Normal 어디서든. 2026-12-03 변경: 예전은 1프레임)
      후처리 결과는 왔는데 차선 신뢰도가 나쁜 경우. 경로 없음(path_state 0)도 점수 0 이라 여기로 (따로 보지 않음)
      60 미만 1프레임만이면 Bad 아님: Good 이면 T2 로 Normal, Normal 이면 Normal 그대로 (95점 연속 횟수는 0)
  T2  Good 에서 score < 85                → Normal (즉시)
  T3  Bad 에서 score ≥ 80 이 5프레임 연속 → Normal (카메라 복귀)
  T4  Normal 에서 score ≥ 95 가 3프레임 연속 → Good
  T5  Bad 에서 score ≥ 95 가 5프레임 연속 → Good (Normal 을 거치지 않고 바로, T3 보다 먼저 봄)
"""
GOOD, NORMAL, BAD = 1, 2, 3
NAME = {GOOD: 'Good', NORMAL: 'Normal', BAD: 'Bad'}

# 전환기준.csv 값 (바꿀 때는 C++ 헤더 lane_state_machine.hpp 도 같이)
GOOD_DOWN = 85      # 이 미만이면 Good → Normal
BAD_DOWN = 60       # 이 미만이
BAD_DOWN_N = 2      #   이 프레임 연속이면 → Bad (1 이면 예전 방식: 1프레임에 바로)
BAD_UP = 80         # Bad 에서 이 이상이
BAD_UP_N = 5        #   이 프레임 연속이면 → Normal
GOOD_UP = 95        # Normal 에서 이 이상이
GOOD_UP_N = 3       #   이 프레임 연속이면 → Good
MISS_N = 2          # 후처리 출력이 이 프레임 연속 안 오면 → Bad
DIRECT_UP = 95      # Bad 에서 이 이상이
DIRECT_UP_N = 5     #   이 프레임 연속이면 → Good 바로


class LaneStateMachine:
    def __init__(self, start=GOOD):
        self.reset(start)

    def reset(self, start=GOOD):
        self.state = start; self.up_b = 0; self.up_g = 0; self.up_d = 0; self.miss = 0; self.low = 0

    def step(self, score, valid=True, gps_ready=True):
        prev = self.state; tr = ''
        if not valid:
            self.miss += 1
            if self.miss >= MISS_N and self.state != BAD:
                self.state = BAD; tr = 'T0 입력 끊김'
            self.up_b = self.up_g = self.up_d = 0
            if not valid and self.miss >= MISS_N: score = 0
        else:
            self.miss = 0
            self.low = self.low + 1 if score < BAD_DOWN else 0              # 60 미만 연속 횟수
            if self.low >= BAD_DOWN_N and self.state != BAD:               # T1 60 미만 2프레임 연속
                self.state = BAD; self.up_b = self.up_g = self.up_d = 0; tr = f'T1 {BAD_DOWN} 미만 {self.low}프레임 연속 → Bad'
            elif score < GOOD_DOWN and self.state == GOOD:                   # T2
                self.state = NORMAL; self.up_b = self.up_g = self.up_d = 0; tr = f'T2 {score:.0f} < {GOOD_DOWN} → Normal'
            elif self.state == BAD:                                          # T5 · T3
                self.up_b = self.up_b + 1 if score >= BAD_UP else 0
                self.up_d = self.up_d + 1 if score >= DIRECT_UP else 0
                if self.up_d >= DIRECT_UP_N:
                    self.state = GOOD; self.up_b = self.up_g = self.up_d = 0
                    tr = f'T5 {DIRECT_UP} 이상 {DIRECT_UP_N}프레임 → Good'
                elif self.up_b >= BAD_UP_N:
                    self.state = NORMAL; self.up_b = self.up_d = 0; self.up_g = 1 if score >= GOOD_UP else 0
                    tr = f'T3 {BAD_UP} 이상 {BAD_UP_N}프레임 → Normal'
            elif self.state == NORMAL:                                       # T4
                self.up_g = self.up_g + 1 if score >= GOOD_UP else 0
                if self.up_g >= GOOD_UP_N:
                    self.state = GOOD; self.up_g = 0; tr = f'T4 {GOOD_UP} 이상 {GOOD_UP_N}프레임 → Good'
        s = self.state
        return dict(state=s, name=NAME[s], prev=prev, transition=tr,
                    up_bad=self.up_b, up_good=self.up_g, up_direct=self.up_d, miss=self.miss, low=self.low,
                    request=2 if s != BAD else 0,                            # 0x320 Byte Request
                    drive='camera' if s != BAD else ('gps' if gps_ready else 'stop'),
                    byte26=int(max(0, min(100, round(score)))))              # 0x320 Byte 26 신뢰도 %
