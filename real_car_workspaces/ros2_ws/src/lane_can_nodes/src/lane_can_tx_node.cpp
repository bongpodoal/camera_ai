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
// heading_comp (2026-11-29 추가, 기본 false = 원래와 같은 바이트): GPS 헤딩 지연 보정.
//   ~/Desktop/GPS_Heading_Transfer 의 /heading/gps_only_pose (유효 헤딩일 때만 발행, ENU 반시계 +) 로 요레이트를 구하고,
//   /gps1/fix 위치 변화로 속도를 구해서, 카메라 장 시각(LanePost header.stamp) → 지금(0x320 송신 시각) 사이에
//   차가 돈 각 Δψ = 요레이트 × 지연, 간 거리 d = 속도 × 지연 만큼 경로를 현재 차량 좌표로 옮긴 뒤 C0~C3 를 다시 맞춤(3차 최소제곱, X 0~유효길이).
//   GPS 헤딩이 없거나 오래되면(heading_timeout_s) 보정 없이 원래 계수. Δψ 는 ±comp_max_dpsi_deg, 지연은 comp_max_age_s 넘으면 보정 안 함.
//   요레이트는 GPS 헤딩(2 s 기준선 이동 방향) 기울기라 실제보다 약 1 s 늦게 반응함. 기록: comp_csv 파일 (빈 문자열 = 안 씀) · /lane/heading_comp 토픽.
// 송신 기록용으로 /lane/can_tx (std_msgs/Int32MultiArray: [누적 송신 번호, 사용한 프레임 번호(없으면 -1), Request Status, 새 값 여부(1/0)]) 를 발행한다.
#include <chrono>
#include <cmath>
#include <cstring>
#include <cstdio>
#include <deque>
#include <limits>
#include <string>
#include <optional>
#include <net/if.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <unistd.h>
#include <linux/can.h>
#include <linux/can/raw.h>
#include "rclcpp/rclcpp.hpp"
#include "std_msgs/msg/int32_multi_array.hpp"
#include "std_msgs/msg/float64_multi_array.hpp"
#include "geometry_msgs/msg/pose_stamped.hpp"
#include "sensor_msgs/msg/nav_sat_fix.hpp"
#include "lane_post_msgs/msg/lane_post.hpp"

class LaneCanTxNode : public rclcpp::Node {
public:
  LaneCanTxNode() : Node("lane_can_tx_node") {
    ifname_ = declare_parameter("can_interface", std::string("vcan0"));   // 실제 장치면 can0 등
    can_id_ = static_cast<uint32_t>(declare_parameter("can_id", 0x320));
    send_on_new_ = declare_parameter("send_on_new", true);               // 2026-12-02 새 /lane/post 가 오면 50 ms 주기를 기다리지 않고 바로 1번 송신 (평균 약 25 ms 단축)
    min_gap_ms_ = declare_parameter("min_gap_ms", 10);                    // 2026-12-02 직전 송신과 이보다 가까우면 즉시 송신 생략 (주기 송신이 처리)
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
    heading_comp_ = declare_parameter("heading_comp", false);           // GPS 헤딩 지연 보정 (2026-11-29, 기본 끔)
    heading_topic_ = declare_parameter("heading_topic", std::string("/heading/gps_only_pose"));
    fix_topic_ = declare_parameter("fix_topic", std::string("/gps1/fix"));
    heading_window_s_ = declare_parameter("heading_window_s", 1.5);       // 요레이트 기울기 구하는 구간
    heading_timeout_s_ = declare_parameter("heading_timeout_s", 1.0);     // 최신 유효 헤딩이 이보다 오래되면 보정 안 함
    speed_window_s_ = declare_parameter("speed_window_s", 1.0);           // 속도 구하는 위치 구간
    comp_max_age_s_ = declare_parameter("comp_max_age_s", 1.0);           // 지연이 이보다 크거나 음수면 보정 안 함
    comp_max_dpsi_deg_ = declare_parameter("comp_max_dpsi_deg", 10.0);    // Δψ 한계
    comp_max_speed_mps_ = declare_parameter("comp_max_speed_mps", 4.0);   // 속도 추정 상한 (위치 튐 방지)
    comp_csv_ = declare_parameter("comp_csv", std::string(""));
    openSocket();
    if (heading_comp_) {
      sub_head_ = create_subscription<geometry_msgs::msg::PoseStamped>(heading_topic_, rclcpp::SensorDataQoS(), [this](geometry_msgs::msg::PoseStamped::SharedPtr m) { onHeading(*m); });
      sub_fix_ = create_subscription<sensor_msgs::msg::NavSatFix>(fix_topic_, rclcpp::SensorDataQoS(), [this](sensor_msgs::msg::NavSatFix::SharedPtr m) { onFix(*m); });
      if (!comp_csv_.empty()) { csv_ = std::fopen(comp_csv_.c_str(), "w"); if (csv_) std::fprintf(csv_, "t_send,frame,age_s,n_head,head_age_s,yaw_rate_dps,speed_mps,dpsi_deg,d_m,applied,c0_in,c1_in,c2_in,c3_in,c0_out,c1_out,c2_out,c3_out\n"); }
    }
    pub_comp_ = create_publisher<std_msgs::msg::Float64MultiArray>("/lane/heading_comp", 50);
    sub_ = create_subscription<lane_post_msgs::msg::LanePost>("/lane/post", 10, [this](lane_post_msgs::msg::LanePost::SharedPtr m) {
      last_ = m; t_rx_ = std::chrono::steady_clock::now(); fresh_count_++;
      if (send_on_new_ && t_last_send_) {
        const double since = std::chrono::duration<double, std::milli>(t_rx_ - *t_last_send_).count();
        if (since >= static_cast<double>(min_gap_ms_)) { sendNow(); }       // 2026-12-02 바로 송신
        else if (!oneshot_) {                                                // 직전 송신과 너무 가까우면 생략하지 않고 최소 간격이 되는 순간 송신
          const auto wait = std::chrono::microseconds(static_cast<int64_t>((static_cast<double>(min_gap_ms_) - since) * 1000.0) + 1);
          oneshot_ = create_wall_timer(wait, [this]() { if (oneshot_) { oneshot_->cancel(); oneshot_.reset(); } sendNow(); });
        }
      } });
    pub_dbg_ = create_publisher<std_msgs::msg::Int32MultiArray>("/lane/can_tx", 50);
    timer_ = create_wall_timer(std::chrono::milliseconds(period_ms_), std::bind(&LaneCanTxNode::onPeriodic, this));
    RCLCPP_INFO(get_logger(), "lane_can_tx_node 시작: 구독 /lane/post → %s 로 CAN FD 0x%03X (32 Byte, BRS %d) %d ms 마다 송신, CRC ID 순서 %s, 비활성 기준 %.2f s",
                ifname_.c_str(), can_id_, brs_, static_cast<int>(period_ms_), crc_id_order_.c_str(), stale_timeout_s_);
    RCLCPP_INFO(get_logger(), "새 /lane/post 즉시 송신 send_on_new = %d (최소 간격 %d ms)", send_on_new_ ? 1 : 0, static_cast<int>(min_gap_ms_));
    RCLCPP_INFO(get_logger(), "C0~C3 배율 coef_scale = %.3f (가드 한계로 자름: |C0|<=3 |C1|<=2 |C2|<=5 |C3|<=5)", coef_scale_);
    RCLCPP_INFO(get_logger(), "GPS 헤딩 지연 보정 heading_comp = %d (헤딩 %s · 위치 %s · 요레이트 구간 %.1f s · 헤딩 유효 %.1f s · 지연 한계 %.1f s · Δψ 한계 %.1f°)",
                heading_comp_, heading_topic_.c_str(), fix_topic_.c_str(), heading_window_s_, heading_timeout_s_, comp_max_age_s_, comp_max_dpsi_deg_);
  }
  ~LaneCanTxNode() override { if (sock_ >= 0) close(sock_); if (csv_) std::fclose(csv_); }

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

  // ---- GPS 헤딩 지연 보정 ----
  void onHeading(const geometry_msgs::msg::PoseStamped& m) {
    const auto& q = m.pose.orientation;
    double yaw = std::atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z));
    if (!std::isfinite(yaw)) return;
    const double t = rclcpp::Time(m.header.stamp).seconds();
    if (!head_.empty()) {
      if (t <= head_.back().first) return;                               // 시각 역전·중복은 버림
      const double prev = head_.back().second;                           // 언랩 (직전 값과 ±π 안으로)
      while (yaw - prev > M_PI) yaw -= 2.0 * M_PI;
      while (yaw - prev < -M_PI) yaw += 2.0 * M_PI;
    }
    head_.emplace_back(t, yaw);
    while (!head_.empty() && head_.front().first < t - heading_window_s_ - 0.5) head_.pop_front();
  }
  void onFix(const sensor_msgs::msg::NavSatFix& m) {
    if (m.status.status < 0 || !std::isfinite(m.latitude) || !std::isfinite(m.longitude)) return;
    const double t = rclcpp::Time(m.header.stamp).seconds();
    if (!fix_.empty() && t <= fix_.back().t) return;
    fix_.push_back({t, m.latitude, m.longitude});
    while (!fix_.empty() && fix_.front().t < t - speed_window_s_ - 0.5) fix_.pop_front();
  }
  // 요레이트 [rad/s]: 최근 heading_window_s 안 유효 헤딩의 최소제곱 기울기. 못 구하면 false
  bool yawRate(double now_s, double& rate, int& n, double& head_age) const {
    n = 0; head_age = head_.empty() ? NAN : now_s - head_.back().first;
    if (head_.empty() || head_age > heading_timeout_s_) return false;
    const double t1 = head_.back().first; double st = 0, sy = 0, stt = 0, sty = 0;
    for (const auto& h : head_) if (h.first >= t1 - heading_window_s_) { const double t = h.first - t1; st += t; sy += h.second; stt += t * t; sty += t * h.second; n++; }
    if (n < 3) return false;
    const double den = n * stt - st * st; if (den < 1e-6) return false;
    rate = (n * sty - st * sy) / den; return std::isfinite(rate);
  }
  // 속도 [m/s]: 최근 speed_window_s 안 첫 위치 → 마지막 위치 직선거리 / 시간. 못 구하면 0
  double speedMps(double now_s) const {
    if (fix_.size() < 2 || now_s - fix_.back().t > heading_timeout_s_) return 0.0;
    const Fix& b = fix_.back(); const Fix* a = nullptr;
    for (const auto& f : fix_) if (f.t >= b.t - speed_window_s_) { a = &f; break; }
    if (!a || b.t - a->t < 0.3) return 0.0;
    const double R = 6378137.0, lat0 = 0.5 * (a->lat + b.lat) * M_PI / 180.0;
    const double dn = (b.lat - a->lat) * M_PI / 180.0 * R, de = (b.lon - a->lon) * M_PI / 180.0 * R * std::cos(lat0);
    const double v = std::hypot(dn, de) / (b.t - a->t);
    return (std::isfinite(v) && v <= comp_max_speed_mps_) ? v : 0.0;
  }
  // 경로 y = c0 + c1 x + c2 x² + c3 x³ (장 시각 차량 좌표) → 지금 차량 좌표 (Δψ 회전, 원호 근사 이동 d) 로 옮겨 3차 다시 맞춤
  static bool movePoly(const double c[4], double xmax, double dpsi, double d, double out[4]) {
    const double tx = d * std::cos(0.5 * dpsi), ty = d * std::sin(0.5 * dpsi), cs = std::cos(dpsi), sn = std::sin(dpsi);
    double A[4][5] = {};                                                  // 정규방정식 [XᵀX | Xᵀy]
    const int N = 57; int used = 0;
    for (int i = 0; i < N; ++i) {
      const double x = xmax * i / (N - 1), y = c[0] + x * (c[1] + x * (c[2] + x * c[3]));
      const double xn = cs * (x - tx) + sn * (y - ty), yn = -sn * (x - tx) + cs * (y - ty);
      if (xn < 0.0) continue;
      const double p[4] = {1.0, xn, xn * xn, xn * xn * xn};
      for (int r = 0; r < 4; ++r) { for (int k = 0; k < 4; ++k) A[r][k] += p[r] * p[k]; A[r][4] += p[r] * yn; }
      used++;
    }
    if (used < 8) return false;
    for (int col = 0; col < 4; ++col) {                                   // 부분 피벗 가우스 소거
      int piv = col; for (int r = col + 1; r < 4; ++r) if (std::fabs(A[r][col]) > std::fabs(A[piv][col])) piv = r;
      if (std::fabs(A[piv][col]) < 1e-12) return false;
      if (piv != col) for (int k = 0; k < 5; ++k) std::swap(A[col][k], A[piv][k]);
      for (int r = 0; r < 4; ++r) if (r != col) { const double f = A[r][col] / A[col][col]; for (int k = col; k < 5; ++k) A[r][k] -= f * A[col][k]; }
    }
    for (int k = 0; k < 4; ++k) { out[k] = A[k][4] / A[k][k]; if (!std::isfinite(out[k])) return false; }
    return true;
  }
  // 보낼 계수 c 에 보정 적용 (못 하면 c 그대로). 기록도 여기서
  void compensate(double c[4], int frame) const {
    const double now_s = now().seconds();
    const double age = now_s - rclcpp::Time(last_->header.stamp).seconds();
    double rate = 0.0, head_age = NAN; int n = 0;
    const bool have = yawRate(now_s, rate, n, head_age);
    const double v = speedMps(now_s);
    double dpsi = rate * age; const double lim = comp_max_dpsi_deg_ * M_PI / 180.0;
    dpsi = dpsi > lim ? lim : (dpsi < -lim ? -lim : dpsi);
    const double d = v * age;
    double o[4] = {c[0], c[1], c[2], c[3]};
    const bool applied = have && age >= 0.0 && age <= comp_max_age_s_ && movePoly(c, valid_length_ / 100.0, dpsi, d, o);
    const double in[4] = {c[0], c[1], c[2], c[3]};
    if (applied) for (int k = 0; k < 4; ++k) c[k] = o[k];
    std_msgs::msg::Float64MultiArray mm;
    mm.data = {static_cast<double>(frame), age, have ? rate * 180.0 / M_PI : NAN, v, applied ? dpsi * 180.0 / M_PI : 0.0, applied ? d : 0.0, applied ? 1.0 : 0.0, static_cast<double>(n)};
    pub_comp_->publish(mm);
    if (csv_) std::fprintf(csv_, "%.6f,%d,%.4f,%d,%.3f,%.4f,%.4f,%.4f,%.4f,%d,%.6g,%.6g,%.6g,%.6g,%.6g,%.6g,%.6g,%.6g\n", now_s, frame, age, n, head_age,
                           have ? rate * 180.0 / M_PI : NAN, v, applied ? dpsi * 180.0 / M_PI : 0.0, applied ? d : 0.0, applied ? 1 : 0,
                           in[0], in[1], in[2], in[3], c[0], c[1], c[2], c[3]);
    if (applied) RCLCPP_INFO_THROTTLE(get_logger(), *log_clk_, 5000, "헤딩 보정: 지연 %.0f ms · 요레이트 %.2f °/s · 속도 %.2f m/s → Δψ %.2f° · d %.3f m", age * 1000, rate * 180 / M_PI, v, dpsi * 180 / M_PI, d);
    else RCLCPP_WARN_THROTTLE(get_logger(), *log_clk_, 5000, "헤딩 보정 안 함 (GPS 헤딩 %s, 샘플 %d, 지연 %.0f ms) → 원래 계수", have ? "있음" : "없음/오래됨", n, age * 1000);
  }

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
    const double* src = (ok && allFinite(last_->path)) ? last_->path.data() : ((good && allFinite(last_->center)) ? last_->center.data() : nullptr);
    if (src) {
      double c[4] = {src[0], src[1], src[2], src[3]};
      if (heading_comp_ && good) compensate(c, frame);                    // 활성 프레임만 보정 (비활성은 계수 상관없음)
      for (int k = 0; k < 4; ++k) putF32(out + 4 + 4 * k, scaleCoef(k, c[k]));
    }
    putU16(out + 20, good ? static_cast<int>(min_speed_) : 0); putU16(out + 22, good ? static_cast<int>(max_speed_) : 0);   // 비활성이면 속도 0 (AURIX 가드)
    putU16(out + 24, static_cast<int>(valid_length_));
    if (good) { long c = std::lround(last_->center_score * 10.0); out[26] = static_cast<uint8_t>(c < 0 ? 0 : (c > 100 ? 100 : c)); }
    uint8_t buf[34]; size_t n = 0;
    if (crc_id_order_ == "le") { buf[n++] = static_cast<uint8_t>(can_id_ & 0xFF); buf[n++] = static_cast<uint8_t>((can_id_ >> 8) & 0xFF); }
    else if (crc_id_order_ == "be") { buf[n++] = static_cast<uint8_t>((can_id_ >> 8) & 0xFF); buf[n++] = static_cast<uint8_t>(can_id_ & 0xFF); }
    std::memcpy(buf + n, out, 31); n += 31;
    out[31] = crc8(buf, n, crc_init_, crc_xorout_);
  }

  void onPeriodic() {                                                     // 2026-12-02 주기 송신: 즉시 송신 직후에 이미 대기 중이던 주기 호출이 겹치면 건너뜀 (최소 간격 보장)
    if (send_on_new_ && t_last_send_ && std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - *t_last_send_).count() < static_cast<double>(min_gap_ms_) - 1.0) return;
    onTimer();
  }

  void sendNow() { onTimer(); if (timer_) timer_->reset(); }              // 2026-12-02 즉시 송신 후 주기 타이머를 이 시점에 다시 맞춤 (다음 주기 송신 50 ms 뒤)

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
    count_++; t_last_send_ = std::chrono::steady_clock::now();
  }

  std::string ifname_, crc_id_order_; uint32_t can_id_; int64_t period_ms_; bool brs_;
  bool send_on_new_ = true; int64_t min_gap_ms_ = 10; std::optional<std::chrono::steady_clock::time_point> t_last_send_; rclcpp::TimerBase::SharedPtr oneshot_;   // 2026-12-02 즉시 송신
  int64_t min_speed_, max_speed_, valid_length_; double stale_timeout_s_, coef_scale_ = 1.0; uint8_t crc_init_, crc_xorout_;
  int sock_ = -1; uint64_t count_ = 0, fresh_count_ = 0;
  bool heading_comp_ = false; std::string heading_topic_, fix_topic_, comp_csv_;
  double heading_window_s_, heading_timeout_s_, speed_window_s_, comp_max_age_s_, comp_max_dpsi_deg_, comp_max_speed_mps_;
  struct Fix { double t, lat, lon; };
  std::deque<std::pair<double, double>> head_; std::deque<Fix> fix_; FILE* csv_ = nullptr;
  rclcpp::Clock::SharedPtr log_clk_ = std::make_shared<rclcpp::Clock>(RCL_STEADY_TIME);
  rclcpp::Subscription<geometry_msgs::msg::PoseStamped>::SharedPtr sub_head_;
  rclcpp::Subscription<sensor_msgs::msg::NavSatFix>::SharedPtr sub_fix_;
  rclcpp::Publisher<std_msgs::msg::Float64MultiArray>::SharedPtr pub_comp_;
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
