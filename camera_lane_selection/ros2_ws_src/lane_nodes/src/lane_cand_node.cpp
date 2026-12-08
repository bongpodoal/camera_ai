// 노드1 lane_cand_node: 칩 확률맵(/lane/prob) → BEV → 후보 점 → 순차 RANSAC → 3차 다항식 → /lane/candidates
// 핵심 계산은 MATLAB Coder 가 lane_cand.m 에서 생성한 C++ (gen/cand) 를 그대로 호출한다.
#include <chrono>
#include <vector>
#include "rclcpp/rclcpp.hpp"
#include "lane_msgs/msg/lane_prob.hpp"
#include "lane_msgs/msg/lane_candidates.hpp"
#include "lane_cand.h"

class LaneCandNode : public rclcpp::Node {
public:
  LaneCandNode() : Node("lane_cand_node"), prob_cm_(kH * kW) {
    pub_ = create_publisher<lane_msgs::msg::LaneCandidates>("/lane/candidates", 10);
    sub_ = create_subscription<lane_msgs::msg::LaneProb>(
        "/lane/prob", 10, std::bind(&LaneCandNode::onProb, this, std::placeholders::_1));
    const double cam_h = declare_parameter("cam_height_m", 1.1), cam_pitch = declare_parameter("cam_pitch_deg", 0.6);   // 2026-11-29 · 2026-12-08 기본값 1.2 m · 2.4° → 1.1 m · 0.6° (lane_cand.m 과 같게)
    lane_cand_set_camera(cam_h, cam_pitch);
    RCLCPP_INFO(get_logger(), "lane_cand_node 시작: 구독 /lane/prob (%dx%d, 0~1), 발행 /lane/candidates · 카메라 높이 %.3f m · 피치 %.2f°", kH, kW, cam_h, cam_pitch);
  }

private:
  static constexpr int kH = 384, kW = 672;

  void onProb(const lane_msgs::msg::LaneProb::SharedPtr msg) {
    if (msg->height != kH || msg->width != kW || msg->prob.size() != static_cast<size_t>(kH) * kW) {
      RCLCPP_WARN(get_logger(), "확률맵 크기가 %dx%d 가 아님 (seq %u): %ux%u, %zu개 — 버림", kH, kW, msg->seq, msg->height, msg->width, msg->prob.size());
      return;
    }
    const auto t0 = std::chrono::steady_clock::now();
    // 메시지는 행 우선, 생성 코드는 MATLAB 방식(열 우선)이라 전치하면서 복사
    for (int r = 0; r < kH; ++r)
      for (int c = 0; c < kW; ++c) prob_cm_[static_cast<size_t>(c) * kH + r] = msg->prob[static_cast<size_t>(r) * kW + c];

    double nCand = 0, candP[32], candXr[16], candConf[8];
    lane_cand(prob_cm_.data(), static_cast<double>(msg->seq), &nCand, candP, candXr, candConf);

    lane_msgs::msg::LaneCandidates out;
    out.header = msg->header;
    out.frame = msg->seq;
    out.n_cand = static_cast<uint8_t>(nCand);
    for (int k = 0; k < 8; ++k) {            // 열 우선 8x4, 8x2 → 후보 k 별 연속 저장
      for (int j = 0; j < 4; ++j) out.cand_p[k * 4 + j] = candP[j * 8 + k];
      for (int j = 0; j < 2; ++j) out.cand_xr[k * 2 + j] = candXr[j * 8 + k];
      out.cand_conf[k] = candConf[k];
    }
    out.proc_ms = static_cast<float>(std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count());
    pub_->publish(out);
  }

  std::vector<double> prob_cm_;
  rclcpp::Publisher<lane_msgs::msg::LaneCandidates>::SharedPtr pub_;
  rclcpp::Subscription<lane_msgs::msg::LaneProb>::SharedPtr sub_;
};

int main(int argc, char** argv) {
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<LaneCandNode>());
  rclcpp::shutdown();
  return 0;
}
