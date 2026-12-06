// 노드3 lane_post_node: T7 스테이트머신 출력(/lane/state) + 속도·헤딩 → 나의 후처리 → /lane/post
// 핵심 계산은 post/lane_post_entry.m (좌·우 차선 C0~C3 후처리 → 중앙선 → 진행 경로)을 MATLAB Coder 로 생성한 C++ (gen/post).
// 상태·설정은 생성 코드 안 static 이고 첫 호출 때 자동 초기화된다(lane_post_entry 의 persistent).
// valid=false 인 입력 프레임은 후처리를 부르지 않고 valid=false 로만 발행한다 (MATLAB run_t7_post_all 에서 ~out.valid 면 건너뛰는 것과 같음).
// 속도·헤딩은 구독만 해 두고, 값이 없거나 오래되면 NaN(= 후처리 기본값). 현재 설정(EgoComp=false)에서는 결과에 쓰이지 않는다.
#include <chrono>
#include <cmath>
#include <limits>
#include "rclcpp/rclcpp.hpp"
#include "std_msgs/msg/float64.hpp"
#include "lane_msgs/msg/lane_state.hpp"
#include "lane_post_msgs/msg/lane_post.hpp"
#include "lane_post_entry.h"
#include "lane_postcorr.hpp"   // 2026-12-03 후보정 (직선/곡선 판정 · 직선 C0 안정화), lane_state_node 에서 옮김

class LanePostNode : public rclcpp::Node {
public:
  LanePostNode() : Node("lane_post_node") {
    ego_timeout_s_ = declare_parameter("ego_timeout_s", 1.0);   // 이 시간 동안 갱신 없으면 기본값(NaN)으로 복귀. 0 이면 끄기
    dt_from_stamp_ = declare_parameter("dt_from_stamp", false); // true: 직전 처리 프레임과의 header.stamp 차이로 dtIn, false: NaN(= 프레임 번호 차이 x 0.2 s)
    postcorr_ = declare_parameter("postcorr", true);                     // 후보정 켬/끔 (false = 후보정 없이 예전과 같은 출력)
    mode_.c1_thresh = declare_parameter("road_c1_thresh", 0.07); mode_.n_mode = static_cast<int>(declare_parameter("road_n_frames", 5));
    holdL_.c0_thresh = holdR_.c0_thresh = declare_parameter("hold_c0_thresh_m", 0.3);
    holdL_.n_hold = holdR_.n_hold = static_cast<int>(declare_parameter("hold_n_frames", 3));
    pub_ = create_publisher<lane_post_msgs::msg::LanePost>("/lane/post", 10);
    sub_state_ = create_subscription<lane_msgs::msg::LaneState>(
        "/lane/state", 10, std::bind(&LanePostNode::onState, this, std::placeholders::_1));
    sub_speed_ = create_subscription<std_msgs::msg::Float64>("/ego/speed", 10, [this](std_msgs::msg::Float64::SharedPtr m) { speed_ = m->data; t_speed_ = now(); });
    sub_yaw_ = create_subscription<std_msgs::msg::Float64>("/ego/yaw", 10, [this](std_msgs::msg::Float64::SharedPtr m) { yaw_ = m->data; t_yaw_ = now(); });
    RCLCPP_INFO(get_logger(), "lane_post_node 시작: 구독 /lane/state, /ego/speed, /ego/yaw  발행 /lane/post (ego_timeout_s=%.2f, dt_from_stamp=%d)", ego_timeout_s_, dt_from_stamp_);
    RCLCPP_INFO(get_logger(), "후보정 postcorr = %d (직선/곡선: |C1| %.3f · %d 프레임 연속 · 직선 C0 안정화: %.2f m · %d 프레임 연속)", postcorr_ ? 1 : 0, mode_.c1_thresh, mode_.n_mode, holdL_.c0_thresh, holdL_.n_hold);
  }

private:
  static constexpr double kNaN = std::numeric_limits<double>::quiet_NaN();

  double fresh(double v, const rclcpp::Time& t) const {  // 값이 없거나 오래됐으면 NaN (= 기본값)
    if (!std::isfinite(v)) return kNaN;
    if (ego_timeout_s_ > 0 && (now() - t).seconds() > ego_timeout_s_) return kNaN;
    return v;
  }

  static void fillInvalid(lane_post_msgs::msg::LanePost& out) {  // valid=false 출력: 계수는 NaN, 상태는 0
    out.valid = false; out.frame = -1; out.status = "";
    for (int i = 0; i < 4; ++i) { out.left[i] = out.right[i] = out.center[i] = out.path[i] = out.path_raw[i] = kNaN; }
    out.status_l = out.status_r = out.center_state = out.path_state = out.path_cat = 0;
    out.score_l = out.score_r = out.dt = out.center_score = out.path_age = out.path_xmax = kNaN;
    out.center_valid = out.path_valid = out.slewed = out.c0lim = false;
    out.road_mode = out.hold_l = out.hold_r = 0; out.road_c1 = kNaN;
    for (int i = 0; i < 4; ++i) { out.tl_in[i] = out.tr_in[i] = kNaN; }
  }

  static const char* statusText(double code) {   // lane_post_entry.m 의 status 코드 → 발행 문자열
    if (code == 1.0) return "Good";
    if (code == 3.0) return "Bad";
    return "Normal";
  }

  void onState(const lane_msgs::msg::LaneState::SharedPtr msg) {
    const auto t0 = std::chrono::steady_clock::now();
    lane_post_msgs::msg::LanePost out;
    out.header = msg->header;
    if (!msg->valid) {                       // T7 출력이 아직 없음 → 후처리를 부르지 않음
      fillInvalid(out);
    } else {
      double dt = kNaN;                      // 직전 '처리한' 프레임과의 시간표 차이 (dt_from_stamp=true 일 때만)
      const rclcpp::Time stamp(msg->header.stamp);
      if (dt_from_stamp_ && have_prev_) dt = (stamp - prev_stamp_).seconds();
      prev_stamp_ = stamp; have_prev_ = true;

      double tl[4], tr[4];
      for (int i = 0; i < 4; ++i) { tl[i] = msg->tl[i]; tr[i] = msg->tr[i]; }
      out.road_mode = 0; out.road_c1 = kNaN; out.hold_l = out.hold_r = 0;
      if (postcorr_) {                                                   // 2026-12-03 후보정 (valid 프레임만): 1) 모드 갱신 → 2) 그 모드로 L1·R1 C0 안정화
        out.road_mode = static_cast<uint8_t>(mode_.step(msg->src_l == 1, tl[1], msg->src_r == 1, tr[1])); out.road_c1 = mode_.c1_used;
        double ol[4], orr[4];
        out.hold_l = static_cast<uint8_t>(holdL_.step(out.road_mode, tl, ol)); out.hold_r = static_cast<uint8_t>(holdR_.step(out.road_mode, tr, orr));
        for (int i = 0; i < 4; ++i) { tl[i] = ol[i]; tr[i] = orr[i]; }
      }
      for (int i = 0; i < 4; ++i) { out.tl_in[i] = tl[i]; out.tr_in[i] = tr[i]; }
      struct0_T o;
      lane_post_entry(static_cast<double>(msg->frame), dt, static_cast<double>(msg->src_l), static_cast<double>(msg->src_r),
                      tl, tr, msg->w, fresh(speed_, t_speed_), fresh(yaw_, t_yaw_), false, &o);

      out.valid = true;
      out.frame = msg->frame;
      for (int i = 0; i < 4; ++i) {
        out.left[i] = o.left[i]; out.right[i] = o.right[i]; out.center[i] = o.center[i];
        out.path[i] = o.path[i]; out.path_raw[i] = o.pathRaw[i];
      }
      out.status_l = static_cast<uint8_t>(o.statusL);   out.status_r = static_cast<uint8_t>(o.statusR);
      out.score_l = o.scoreL;  out.score_r = o.scoreR;  out.dt = o.dt;
      out.center_state = static_cast<uint8_t>(o.centerState);  out.center_score = o.centerScore;  out.center_valid = o.centerValid != 0.0;
      out.path_state = static_cast<uint8_t>(o.pathState);  out.path_age = o.pathAge;  out.path_xmax = o.pathXMax;
      out.path_valid = o.pathValid != 0.0;  out.path_cat = static_cast<uint8_t>(o.pathCat);
      out.slewed = o.slewed != 0.0;  out.c0lim = o.c0lim != 0.0;
      out.status = statusText(o.status);       // 생성 코드는 숫자 코드(1 Good · 2 Normal · 3 Bad) → 글자
    }
    out.proc_ms = static_cast<float>(std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count());
    pub_->publish(out);
  }

  double ego_timeout_s_; bool dt_from_stamp_;
  bool postcorr_ = true; lane_postcorr::RoadModeStep mode_; lane_postcorr::C0HoldStep holdL_, holdR_;   // 2026-12-03 후보정
  double speed_ = kNaN, yaw_ = kNaN; rclcpp::Time t_speed_{0, 0, RCL_ROS_TIME}, t_yaw_{0, 0, RCL_ROS_TIME};
  rclcpp::Time prev_stamp_{0, 0, RCL_ROS_TIME}; bool have_prev_ = false;
  rclcpp::Publisher<lane_post_msgs::msg::LanePost>::SharedPtr pub_;
  rclcpp::Subscription<lane_msgs::msg::LaneState>::SharedPtr sub_state_;
  rclcpp::Subscription<std_msgs::msg::Float64>::SharedPtr sub_speed_, sub_yaw_;
};

int main(int argc, char** argv) {
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<LanePostNode>());
  rclcpp::shutdown();
  return 0;
}
