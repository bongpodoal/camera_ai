// 노드2 lane_state_node: 후보(/lane/candidates) + 속도·헤딩 → 스테이트머신 → /lane/state
// 핵심 계산은 lane_std_core.m (스테이트머신) 을 MATLAB Coder 로 생성한 C++ (gen/std).
// 속도·헤딩은 구독만 해 두고, 값이 없으면 스테이트머신 기본값(1.0 m/s, 헤딩 변화 0)으로 동작한다.
#include <chrono>
#include <cmath>
#include <limits>
#include "rclcpp/rclcpp.hpp"
#include "std_msgs/msg/float64.hpp"
#include "lane_msgs/msg/lane_candidates.hpp"
#include "lane_msgs/msg/lane_state.hpp"
#include "lane_std_core.h"

class LaneStateNode : public rclcpp::Node {
public:
  LaneStateNode() : Node("lane_state_node") {
    ego_timeout_s_ = declare_parameter("ego_timeout_s", 1.0);   // 이 시간 동안 갱신 없으면 기본값(NaN)으로 복귀. 0 이면 끄기
    dt_from_stamp_ = declare_parameter("dt_from_stamp", false); // true: 후보 header.stamp 차이로 dtIn 계산, false: 기본 0.2 s
    pub_ = create_publisher<lane_msgs::msg::LaneState>("/lane/state", 10);
    sub_cand_ = create_subscription<lane_msgs::msg::LaneCandidates>(
        "/lane/candidates", 10, std::bind(&LaneStateNode::onCand, this, std::placeholders::_1));
    sub_speed_ = create_subscription<std_msgs::msg::Float64>("/ego/speed", 10, [this](std_msgs::msg::Float64::SharedPtr m) { speed_ = m->data; t_speed_ = now(); });
    sub_yaw_ = create_subscription<std_msgs::msg::Float64>("/ego/yaw", 10, [this](std_msgs::msg::Float64::SharedPtr m) { yaw_ = m->data; t_yaw_ = now(); });
    RCLCPP_INFO(get_logger(), "lane_state_node 시작: 구독 /lane/candidates, /ego/speed, /ego/yaw  발행 /lane/state (ego_timeout_s=%.1f, dt_from_stamp=%d)", ego_timeout_s_, dt_from_stamp_);
  }

private:
  static constexpr double kNaN = std::numeric_limits<double>::quiet_NaN();

  double fresh(double v, const rclcpp::Time& t) const {  // 값이 없거나 오래됐으면 NaN (= 기본값)
    if (!std::isfinite(v)) return kNaN;
    if (ego_timeout_s_ > 0 && (now() - t).seconds() > ego_timeout_s_) return kNaN;
    return v;
  }

  void onCand(const lane_msgs::msg::LaneCandidates::SharedPtr msg) {
    const auto t0 = std::chrono::steady_clock::now();
    double candP[32], candXr[16];            // 열 우선 8x4, 8x2 (생성 코드 방식)
    for (int k = 0; k < 8; ++k) {
      for (int j = 0; j < 4; ++j) candP[j * 8 + k] = msg->cand_p[k * 4 + j];
      for (int j = 0; j < 2; ++j) candXr[j * 8 + k] = msg->cand_xr[k * 2 + j];
    }
    double dt = kNaN;
    const rclcpp::Time stamp(msg->header.stamp);
    if (dt_from_stamp_ && have_prev_) dt = (stamp - prev_stamp_).seconds();
    prev_stamp_ = stamp; have_prev_ = true;

    boolean_T valid = false; double frame = kNaN, srcL = 0, srcR = 0, tl[4], tr[4], W = kNaN;
    lane_std_core(static_cast<double>(msg->frame), static_cast<double>(msg->n_cand), candP, candXr, msg->cand_conf.data(),
                  dt, fresh(speed_, t_speed_), fresh(yaw_, t_yaw_), &valid, &frame, &srcL, &srcR, tl, tr, &W);

    lane_msgs::msg::LaneState out;
    out.header = msg->header;
    out.valid = valid;
    out.frame = valid ? static_cast<int32_t>(frame) : -1;
    out.src_l = static_cast<uint8_t>(srcL);
    out.src_r = static_cast<uint8_t>(srcR);
    for (int i = 0; i < 4; ++i) { out.tl[i] = tl[i]; out.tr[i] = tr[i]; }
    out.w = W;
    out.proc_ms = static_cast<float>(std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count());
    pub_->publish(out);
  }

  double ego_timeout_s_; bool dt_from_stamp_;
  double speed_ = kNaN, yaw_ = kNaN; rclcpp::Time t_speed_{0, 0, RCL_ROS_TIME}, t_yaw_{0, 0, RCL_ROS_TIME};
  rclcpp::Time prev_stamp_{0, 0, RCL_ROS_TIME}; bool have_prev_ = false;
  rclcpp::Publisher<lane_msgs::msg::LaneState>::SharedPtr pub_;
  rclcpp::Subscription<lane_msgs::msg::LaneCandidates>::SharedPtr sub_cand_;
  rclcpp::Subscription<std_msgs::msg::Float64>::SharedPtr sub_speed_, sub_yaw_;
};

int main(int argc, char** argv) {
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<LaneStateNode>());
  rclcpp::shutdown();
  return 0;
}
