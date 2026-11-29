// 노드4 lane_can_tx_node: 나의 후처리 출력(/lane/post) → CAN FD 0x320 (32 Byte) 를 20 Hz(50 ms) 로 송신 (SocketCAN)
// 바이트 배치 (2026-11-27 확정, Little-endian):
//   0 제어 헤더  : Request 2 → 0xD9 (버전1·enable·lateral·long·기능ID 1 카메라), 0 → 0x81 (버전1·enable 0·기능ID 1)   1 Sequence : 송신마다 +1 (0~255 반복)
//   2 Request Status : status 가 Good·Normal 이고 center_score > 0 → 2, 그 밖 0      3 Application Context : 0x00
//   4~19 C0~C3 (float32) : 진행 경로 path → 없으면 중앙선 center (Request 2 일 때) → 그 밖 0
//   20~21 Minimum Speed · 22~23 Maximum Speed (AURIX: s16 km/h×100) : Request 2 면 0 · 300 (3 km/h), 아니면 0 · 0
//   24~25 Valid Length (AURIX: u16 cm, 활성이면 50~1200) : 700 (7 m)      26 Confidence (uint8) : Request 2 면 center_score × 10, 아니면 0
//   (2026-11-27 AURIX 1113_fix 가드에 맞춤: 그 전 최대속도 3·유효길이 7·비활성 헤더 0x00 은 AURIX 가 전부 거부)
//   27 Trajectory Context 0x00 · 28~30 Reserved 00 · 31 CRC8 : CRC-8/SAE-J1850 (다항식 0x1D, 초기 0xFF, 최종 xor 0xFF) over [CAN ID 2바이트 빅엔디안 = 03 20] (2026-11-27 GPS 0x321 과 같게 변경) + Byte 0~30
// /lane/post 가 stale_timeout_s 넘게 안 오거나(처음 포함) valid=false 면 비활성 프레임(Request 0, 계수 0)을 보낸다.
// coef_scale (2026-11-29 추가, 기본 1.0 = 원래와 같음): C0~C3 에 곱해서 보냄 (경로 횡오프셋 y(x) 전체가 배율만큼 → AURIX 조향 약 배율배).
//   곱한 뒤 AURIX 1113_fix 가드 한계 |C0|≤3 · |C1|≤2 · |C2|≤5 · |C3|≤5 를 넘으면 그 한계로 자름 (넘으면 AURIX 가 프레임을 버림).
// 송신 기록용으로 /lane/can_tx (std_msgs/Int32MultiArray: [누적 송신 번호, 사용한 프레임 번호(없으면 -1), Request Status, 새 값 여부(1/0)]) 를 발행한다.
#include <chrono>
#include <cmath>
#include <cstring>
#include <limits>
#include <string>
#include <net/if.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <unistd.h>
#include <linux/can.h>
#include <linux/can/raw.h>
#include "rclcpp/rclcpp.hpp"
#include "std_msgs/msg/int32_multi_array.hpp"
#include "lane_post_msgs/msg/lane_post.hpp"

class LaneCanTxNode : public rclcpp::Node {
public:
  LaneCanTxNode() : Node("lane_can_tx_node") {
    ifname_ = declare_parameter("can_interface", std::string("vcan0"));   // 실제 장치면 can0 등
    can_id_ = static_cast<uint32_t>(declare_parameter("can_id", 0x320));
    period_ms_ = declare_parameter("period_ms", 50);                     // 송신 주기 (20 Hz)
    brs_ = declare_parameter("brs", true);                               // CAN FD Bit Rate Switch
    min_speed_ = declare_parameter("min_speed", 0);                      // Byte 20~21 (uint16)
    max_speed_ = declare_parameter("max_speed", 300);                    // Byte 22~23 (km/h×100, 300 = 3 km/h). 비활성 프레임은 0
    valid_length_ = declare_parameter("valid_length", 700);              // Byte 24~25 (cm, 700 = 7 m)
    coef_scale_ = declare_parameter("coef_scale", 1.0);                  // C0~C3 배율 (2026-11-29, 조향 x2 = 2.0)
    stale_timeout_s_ = declare_parameter("stale_timeout_s", 0.5);        // /lane/post 가 이보다 오래 안 오면 비활성 (후처리 5 fps = 0.2 s 간격)
    crc_init_ = static_cast<uint8_t>(declare_parameter("crc_init", 0xFF));
    crc_xorout_ = static_cast<uint8_t>(declare_parameter("crc_xorout", 0xFF));
    crc_id_order_ = declare_parameter("crc_id_order", std::string("be"));   // CRC 앞에 넣는 CAN ID: "le" = 20 03, "be" = 03 20, "none" = 넣지 않음
    openSocket();
    sub_ = create_subscription<lane_post_msgs::msg::LanePost>("/lane/post", 10, [this](lane_post_msgs::msg::LanePost::SharedPtr m) {
      last_ = m; t_rx_ = std::chrono::steady_clock::now(); fresh_count_++; });
    pub_dbg_ = create_publisher<std_msgs::msg::Int32MultiArray>("/lane/can_tx", 50);
    timer_ = create_wall_timer(std::chrono::milliseconds(period_ms_), std::bind(&LaneCanTxNode::onTimer, this));
    RCLCPP_INFO(get_logger(), "lane_can_tx_node 시작: 구독 /lane/post → %s 로 CAN FD 0x%03X (32 Byte, BRS %d) %d ms 마다 송신, CRC ID 순서 %s, 비활성 기준 %.2f s",
                ifname_.c_str(), can_id_, brs_, static_cast<int>(period_ms_), crc_id_order_.c_str(), stale_timeout_s_);
    RCLCPP_INFO(get_logger(), "C0~C3 배율 coef_scale = %.3f (가드 한계로 자름: |C0|<=3 |C1|<=2 |C2|<=5 |C3|<=5)", coef_scale_);
  }
  ~LaneCanTxNode() override { if (sock_ >= 0) close(sock_); }

  // CRC-8/SAE-J1850 (MSB first, 다항식 0x1D)
  static uint8_t crc8(const uint8_t* d, size_t n, uint8_t init, uint8_t xorout) {
    uint8_t c = init;
    for (size_t i = 0; i < n; ++i) { c ^= d[i]; for (int b = 0; b < 8; ++b) c = (c & 0x80) ? static_cast<uint8_t>((c << 1) ^ 0x1D) : static_cast<uint8_t>(c << 1); }
    return static_cast<uint8_t>(c ^ xorout);
  }

private:
  static void putF32(uint8_t* p, double v) { float f = static_cast<float>(v); uint32_t u; std::memcpy(&u, &f, 4); for (int i = 0; i < 4; ++i) p[i] = static_cast<uint8_t>(u >> (8 * i)); }
  double scaleCoef(int k, double v) const {                            // 배율 곱하고 AURIX 가드 한계로 자름
    static const double LIM[4] = {3.0, 2.0, 5.0, 5.0};
    const double s = v * coef_scale_;
    return s > LIM[k] ? LIM[k] : (s < -LIM[k] ? -LIM[k] : s);
  }
  static void putU16(uint8_t* p, int v) { const uint16_t u = static_cast<uint16_t>(v); p[0] = static_cast<uint8_t>(u & 0xFF); p[1] = static_cast<uint8_t>(u >> 8); }
  template <class A> static bool allFinite(const A& a) { for (double v : a) if (!std::isfinite(v)) return false; return true; }

  void openSocket() {
    sock_ = socket(PF_CAN, SOCK_RAW, CAN_RAW);
    if (sock_ < 0) { RCLCPP_ERROR(get_logger(), "CAN 소켓을 열 수 없음"); return; }
    int on = 1; setsockopt(sock_, SOL_CAN_RAW, CAN_RAW_FD_FRAMES, &on, sizeof(on));
    struct ifreq ifr; std::memset(&ifr, 0, sizeof(ifr)); std::strncpy(ifr.ifr_name, ifname_.c_str(), IFNAMSIZ - 1);
    if (ioctl(sock_, SIOCGIFINDEX, &ifr) < 0) { RCLCPP_ERROR(get_logger(), "CAN 인터페이스 '%s' 가 없음 (vcan0 이면: sudo modprobe vcan; sudo ip link add dev vcan0 type vcan; sudo ip link set vcan0 mtu 72; sudo ip link set up vcan0)", ifname_.c_str()); close(sock_); sock_ = -1; return; }
    struct sockaddr_can addr; std::memset(&addr, 0, sizeof(addr)); addr.can_family = AF_CAN; addr.can_ifindex = ifr.ifr_ifindex;
    if (bind(sock_, reinterpret_cast<struct sockaddr*>(&addr), sizeof(addr)) < 0) { RCLCPP_ERROR(get_logger(), "CAN 소켓 bind 실패 (%s)", ifname_.c_str()); close(sock_); sock_ = -1; }
  }

  // 32 바이트 만들기 (seq 는 Byte 1). req·frame 은 기록용으로 돌려준다.
  void pack(uint8_t seq, uint8_t out[32], int& req, int& frame, bool& fresh) const {
    std::memset(out, 0, 32);
    fresh = last_ && (std::chrono::duration<double>(std::chrono::steady_clock::now() - t_rx_).count() <= stale_timeout_s_);
    const bool ok = fresh && last_->valid;
    const bool good = ok && (last_->status == "Good" || last_->status == "Normal") && std::isfinite(last_->center_score) && last_->center_score > 0.0;
    req = good ? 2 : 0; frame = ok ? last_->frame : -1;
    out[0] = good ? 0xD9 : 0x81; out[1] = seq; out[2] = static_cast<uint8_t>(req); out[3] = 0x00;   // 비활성도 기능ID 1 (AURIX 가드)
    if (ok && allFinite(last_->path)) { for (int k = 0; k < 4; ++k) putF32(out + 4 + 4 * k, scaleCoef(k, last_->path[k])); }
    else if (good && allFinite(last_->center)) { for (int k = 0; k < 4; ++k) putF32(out + 4 + 4 * k, scaleCoef(k, last_->center[k])); }
    putU16(out + 20, good ? static_cast<int>(min_speed_) : 0); putU16(out + 22, good ? static_cast<int>(max_speed_) : 0);   // 비활성이면 속도 0 (AURIX 가드)
    putU16(out + 24, static_cast<int>(valid_length_));
    if (good) { long c = std::lround(last_->center_score * 10.0); out[26] = static_cast<uint8_t>(c < 0 ? 0 : (c > 100 ? 100 : c)); }
    uint8_t buf[34]; size_t n = 0;
    if (crc_id_order_ == "le") { buf[n++] = static_cast<uint8_t>(can_id_ & 0xFF); buf[n++] = static_cast<uint8_t>((can_id_ >> 8) & 0xFF); }
    else if (crc_id_order_ == "be") { buf[n++] = static_cast<uint8_t>((can_id_ >> 8) & 0xFF); buf[n++] = static_cast<uint8_t>(can_id_ & 0xFF); }
    std::memcpy(buf + n, out, 31); n += 31;
    out[31] = crc8(buf, n, crc_init_, crc_xorout_);
  }

  void onTimer() {
    uint8_t data[32]; int req = 0, frame = -1; bool fresh = false;
    pack(static_cast<uint8_t>(count_ & 0xFF), data, req, frame, fresh);
    if (sock_ >= 0) {
      struct canfd_frame cf; std::memset(&cf, 0, sizeof(cf));
      cf.can_id = can_id_ & CAN_SFF_MASK; cf.len = 32; cf.flags = brs_ ? CANFD_BRS : 0; std::memcpy(cf.data, data, 32);
      if (write(sock_, &cf, sizeof(cf)) != static_cast<ssize_t>(sizeof(cf))) RCLCPP_WARN_THROTTLE(get_logger(), *get_clock(), 2000, "CAN 송신 실패 (%s)", ifname_.c_str());
    } else {
      RCLCPP_WARN_THROTTLE(get_logger(), *get_clock(), 5000, "CAN 소켓 없음: 송신하지 않음 (%s)", ifname_.c_str());
    }
    std_msgs::msg::Int32MultiArray d; d.data = {static_cast<int32_t>(count_), frame, req, fresh ? 1 : 0}; pub_dbg_->publish(d);
    count_++;
  }

  std::string ifname_, crc_id_order_; uint32_t can_id_; int64_t period_ms_; bool brs_;
  int64_t min_speed_, max_speed_, valid_length_; double stale_timeout_s_, coef_scale_ = 1.0; uint8_t crc_init_, crc_xorout_;
  int sock_ = -1; uint64_t count_ = 0, fresh_count_ = 0;
  lane_post_msgs::msg::LanePost::SharedPtr last_; std::chrono::steady_clock::time_point t_rx_;
  rclcpp::Subscription<lane_post_msgs::msg::LanePost>::SharedPtr sub_;
  rclcpp::Publisher<std_msgs::msg::Int32MultiArray>::SharedPtr pub_dbg_;
  rclcpp::TimerBase::SharedPtr timer_;
};

int main(int argc, char** argv) {
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<LaneCanTxNode>());
  rclcpp::shutdown();
  return 0;
}
