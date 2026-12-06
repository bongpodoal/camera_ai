"""lane_ego_node 계산부 (ROS 없이 시험 가능). 2026-12-03

/ego/yaw 규칙 (lane_std_core 가 받는 형식):
  - 도(deg), 왼쪽(반시계) +. 스테이트머신은 '직전 값과의 차이'만 씀 → 기준(0 이 어디인지)은 상관없음
  - 끊김 없이 이어져야 함: 스테이트머신이 마지막 yaw 를 기억하므로, 헤딩이 끊겼다 돌아올 때 값이 튀면 한 프레임에 그만큼 돈 것으로 계산
  → 여기서: 유효한 헤딩끼리의 차이(±180 접음)만 누적. 끊긴 뒤 첫 값·출처가 바뀐 첫 값은 '기준만 다시 잡고' 누적값은 그대로 (끊긴 동안 돈 각도는 버림)
  → 끊긴 동안에는 마지막 누적값을 그대로 냄 (= 회전 0, 헤딩 없을 때와 같음)
"""
import math


def wrap180(a):
    return (a + 180.0) % 360.0 - 180.0


def navpvt_left_deg(heading_1e5, head_acc_1e5, g_speed_mm_s, min_speed_mps, max_acc_deg):
    """u-blox NavPVT 이동 방향 (북쪽 0, 시계 +, 1e-5 deg) → 왼쪽 + 도. 느리거나 정확도 나쁘면 None (한라 트래커와 같은 기준)."""
    v = g_speed_mm_s * 1e-3; h = heading_1e5 * 1e-5; acc = head_acc_1e5 * 1e-5
    if not (math.isfinite(v) and math.isfinite(h) and math.isfinite(acc)): return None
    if v < min_speed_mps or acc < 0.0 or acc > max_acc_deg: return None
    return -h            # 시계 + → 반시계(왼쪽) +. 기준(북/동)은 상관없음


def quat_left_deg(qx, qy, qz, qw):
    """PoseStamped 방향 (ENU, 반시계 +) → 왼쪽 + 도 (lane_can_tx_node onHeading 과 같은 식)."""
    y = math.atan2(2.0 * (qw * qz + qx * qy), 1.0 - 2.0 * (qy * qy + qz * qz))
    return math.degrees(y) if math.isfinite(y) else None


class YawChain:
    """유효 헤딩 → 끊김 없는 누적 yaw (도, 왼쪽 +)."""
    def __init__(s, gap_s=0.6, max_rate_dps=90.0):
        s.gap_s = gap_s; s.max_rate = max_rate_dps
        s.out = None; s.prev = None; s.t_prev = None; s.src = None; s.n_anchor = 0; s.n_reject = 0

    def feed(s, t, left_deg, src):
        """유효 헤딩 하나 넣음. 반환: 누적 yaw (처음 값이 오기 전엔 None)."""
        if left_deg is None or not math.isfinite(left_deg): return s.out
        if s.out is None:                                    # 처음: 0 에서 시작
            s.out = 0.0; s.prev = left_deg; s.t_prev = t; s.src = src; s.n_anchor += 1; return s.out
        dt = t - s.t_prev
        if dt <= 0.0: return s.out                           # 시각 역전·중복
        if src != s.src or dt > s.gap_s:                     # 끊김 뒤 · 출처 바뀜 → 기준만 다시 잡음 (튐 방지)
            s.prev = left_deg; s.t_prev = t; s.src = src; s.n_anchor += 1; return s.out
        d = wrap180(left_deg - s.prev)
        if abs(d) > s.max_rate * dt + 5.0:                   # 물리적으로 너무 빠른 회전 = 이상값 → 버리고 다시 기준
            s.n_reject += 1; s.prev = left_deg; s.t_prev = t; return s.out
        s.out += d; s.prev = left_deg; s.t_prev = t
        return s.out
