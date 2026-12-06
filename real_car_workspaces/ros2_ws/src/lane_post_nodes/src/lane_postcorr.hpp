// 2026-12-02 스테이트머신 출력 후보정 (12-03 lane_state_node → lane_post_node 입구로 옮김: 후처리 lane_post_entry 호출 직전). MATLAB 참고본: lane_post_nodes/matlab/lane_road_mode_step.m · lane_c0_hold_step.m
//
// 1) 직선/곡선 판정 (RoadModeStep)
//   - 사용 값: 측정(src 1)된 L1·R1 의 C1 (계수 [a0 a1 a2 a3] 의 a1)
//       둘 다 측정: 두 C1 부호가 같을 때만 평균 · 하나만 측정: 그 선의 C1
//       측정 없음 또는 부호 반대: 판정 안 함 (연속 횟수 0, 모드 유지)
//   - |C1| >= c1_thresh(0.07) 이 n_mode(5) 프레임 연속 → 곡선, |C1| < c1_thresh 가 n_mode 프레임 연속 → 직선. 시작 모드: 직선.
// 2) 직선 구간 C0 안정화 (C0HoldStep, L1·R1 각각)
//   - 직선 모드: 유지 차선(C0~C3)을 계속 내보냄. 새 차선 C0 가 유지 차선과 c0_thresh(0.3 m) 이상 다른 프레임이
//     n_hold(3) 프레임 연속이면 그 프레임의 새 차선으로 갱신. 0.3 m 미만 변화·1~2 프레임만 튄 큰 변화는 무시.
//   - 곡선 모드: 적용 안 함 (입력 그대로 내보내고 유지 차선도 입력으로 맞춤 → 직선으로 바뀌는 순간 최신 차선부터 유지).
//   - 입력 차선 없음(NaN): 출력 NaN, 유지 차선은 기억. (명세에 없어 정한 것) NaN 프레임은 '연속'을 끊음 → 큰 변화 횟수 0.
//   - 유지 차선이 아직 없으면 첫 유효 입력을 유지 차선으로 삼음.
//   - 판정 순서: 같은 프레임에서 1) 모드를 먼저 갱신한 뒤 2) 그 모드로 C0 안정화.
#pragma once
#include <cmath>

namespace lane_postcorr {

struct RoadModeStep {
  double c1_thresh = 0.07; int n_mode = 5;
  int mode = 0;            // 0 직선 · 1 곡선 (시작: 직선)
  int n_curve = 0, n_straight = 0;
  double c1_used = NAN;    // 이번 프레임에 쓴 C1 (판정 안 함이면 NaN, 기록용)
  int step(bool measL, double c1L, bool measR, double c1R) {
    const bool okL = measL && std::isfinite(c1L), okR = measR && std::isfinite(c1R);
    c1_used = NAN;
    if (okL && okR) { if ((c1L > 0) == (c1R > 0) && c1L != 0 && c1R != 0) c1_used = 0.5 * (c1L + c1R); }
    else if (okL) c1_used = c1L;
    else if (okR) c1_used = c1R;
    if (!std::isfinite(c1_used)) { n_curve = n_straight = 0; return mode; }   // 판정 안 함: 연속 0, 모드 유지
    if (std::fabs(c1_used) >= c1_thresh) { n_curve++; n_straight = 0; if (n_curve >= n_mode) mode = 1; }
    else { n_straight++; n_curve = 0; if (n_straight >= n_mode) mode = 0; }
    return mode;
  }
};

struct C0HoldStep {
  double c0_thresh = 0.3; int n_hold = 3;
  bool have = false; double hold[4] = {NAN, NAN, NAN, NAN}; int n_big = 0;
  // in → out. 반환: 1 = 유지 차선을 내보냄(입력과 다름) · 0 = 입력 그대로 · 2 = 이번 프레임에 새 차선으로 갱신
  int step(int mode, const double in[4], double out[4]) {
    const bool ok = std::isfinite(in[0]) && std::isfinite(in[1]) && std::isfinite(in[2]) && std::isfinite(in[3]);
    if (!ok) { for (int k = 0; k < 4; ++k) out[k] = in[k]; n_big = 0; return 0; }               // 없음: 그대로 NaN, 유지 차선 기억
    if (mode != 0 || !have) { set(in); n_big = 0; for (int k = 0; k < 4; ++k) out[k] = in[k]; return 0; }   // 곡선 또는 첫 차선
    if (std::fabs(in[0] - hold[0]) >= c0_thresh) {
      if (++n_big >= n_hold) { set(in); n_big = 0; for (int k = 0; k < 4; ++k) out[k] = in[k]; return 2; }
    } else n_big = 0;
    for (int k = 0; k < 4; ++k) out[k] = hold[k];
    return 1;
  }
  void set(const double in[4]) { for (int k = 0; k < 4; ++k) hold[k] = in[k]; have = true; }
};

}  // namespace lane_postcorr
