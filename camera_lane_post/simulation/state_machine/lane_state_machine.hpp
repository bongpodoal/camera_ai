// 차선 신뢰도 상태기 (Good · Normal · Bad) — lane_state_machine.py 와 같은 동작
// 근거: 결과/신뢰도점수/전환기준.csv (RGB 시나리오 162개)
// 프레임마다 (5 fps) step(score 0~100, valid, gps_ready) 호출.
// GPS 는 항상 준비된 것으로 가정 (gps_ready 기본값 true, 2026-12-03) → Bad = 항상 GPS 주행. STOP 은 gps_ready=false 를 넣을 때만.
//  T0 후처리 결과가 2프레임 연속(전혀) 안 옴 → Bad · T1 score<60 이 2프레임 연속 → Bad (12-03 변경, 예전 1프레임. 경로 없음도 점수 0 이라 여기로)
//  60 미만 1프레임만이면 Bad 아님 (Good 이면 T2 로 Normal) · T2 Good 에서 score<85 → Normal
//  T3 Bad 에서 score≥80 5프레임 연속 → Normal · T4 Normal 에서 score≥95 3프레임 연속 → Good
//  T5 Bad 에서 score≥95 5프레임 연속 → Good (바로, T3 보다 먼저 봄)
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>

namespace lane_conf {

enum State : uint8_t { GOOD = 1, NORMAL = 2, BAD = 3 };
enum Drive : uint8_t { CAMERA = 0, GPS = 1, STOP = 2 };
enum Transition : uint8_t { NONE = 0, T0_MISS = 10, T1_BAD = 1, T2_NORMAL = 2, T3_BAD_TO_NORMAL = 3, T4_NORMAL_TO_GOOD = 4, T5_BAD_TO_GOOD = 5 };

struct Params {
  double good_down = 85.0;  // 미만이면 Good → Normal
  double bad_down = 60.0;   // 미만이
  int bad_down_n = 2;       //   연속 프레임 → Bad (1 = 예전 방식)
  double bad_up = 80.0;     // Bad 에서 이 이상이
  int bad_up_n = 5;         //   연속 프레임 → Normal
  double good_up = 95.0;    // Normal 에서 이 이상이
  int good_up_n = 3;        //   연속 프레임 → Good
  int miss_n = 2;           // 후처리 출력이 연속 안 오면 → Bad
  double direct_up = 95.0;  // Bad 에서 이 이상이
  int direct_up_n = 5;      //   연속 프레임 → Good 바로
};

struct Output {
  State state;
  State prev;
  Transition transition;
  uint8_t request;  // 0x320 Request: 2 카메라 / 0 해제
  Drive drive;      // 카메라 · GPS · 정지
  uint8_t byte26;   // 0x320 Byte 26 신뢰도 %
};

class LaneStateMachine {
 public:
  explicit LaneStateMachine(const Params& p = Params()) : p_(p) { reset(); }
  void reset(State s = GOOD) { state_ = s; up_b_ = up_g_ = up_d_ = miss_ = low_ = 0; }
  State state() const { return state_; }

  Output step(double score, bool valid, bool gps_ready = true) {
    const State prev = state_;
    Transition tr = NONE;
    if (!valid) {
      ++miss_;
      up_b_ = up_g_ = up_d_ = 0;
      if (miss_ >= p_.miss_n) {
        score = 0.0;
        if (state_ != BAD) { state_ = BAD; tr = T0_MISS; }
      }
    } else {
      miss_ = 0;
      low_ = score < p_.bad_down ? low_ + 1 : 0;
      if (low_ >= p_.bad_down_n && state_ != BAD) {
        state_ = BAD; up_b_ = up_g_ = up_d_ = 0; tr = T1_BAD;
      } else if (score < p_.good_down && state_ == GOOD) {
        state_ = NORMAL; up_b_ = up_g_ = up_d_ = 0; tr = T2_NORMAL;
      } else if (state_ == BAD) {
        up_b_ = score >= p_.bad_up ? up_b_ + 1 : 0;
        up_d_ = score >= p_.direct_up ? up_d_ + 1 : 0;
        if (up_d_ >= p_.direct_up_n) {
          state_ = GOOD; up_b_ = up_g_ = up_d_ = 0; tr = T5_BAD_TO_GOOD;
        } else if (up_b_ >= p_.bad_up_n) {
          state_ = NORMAL; up_b_ = up_d_ = 0; up_g_ = score >= p_.good_up ? 1 : 0; tr = T3_BAD_TO_NORMAL;
        }
      } else if (state_ == NORMAL) {
        up_g_ = score >= p_.good_up ? up_g_ + 1 : 0;
        if (up_g_ >= p_.good_up_n) { state_ = GOOD; up_g_ = 0; tr = T4_NORMAL_TO_GOOD; }
      }
    }
    Output o;
    o.state = state_;
    o.prev = prev;
    o.transition = tr;
    o.request = state_ != BAD ? 2 : 0;
    o.drive = state_ != BAD ? CAMERA : (gps_ready ? GPS : STOP);
    o.byte26 = static_cast<uint8_t>(std::clamp(std::lround(score), 0L, 100L));
    return o;
  }

 private:
  Params p_;
  State state_;
  int up_b_, up_g_, up_d_, miss_, low_;
};

}  // namespace lane_conf
