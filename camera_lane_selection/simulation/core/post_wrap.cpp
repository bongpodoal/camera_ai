// 후처리 lane_post_entry (ROS2 lane_post_node 와 같은 생성 코드) 를 파이썬(ctypes)에서 부르기 위한 껍데기
#include "lane_post_entry.h"
#include "lane_post_entry_initialize.h"
extern "C" __attribute__((visibility("default"))) void post_reset() { lane_post_entry_initialize(); }
extern "C" __attribute__((visibility("default"))) void post_step(double frame, double dt, double srcL, double srcR, const double* tl, const double* tr,
    double W, double speed, double yaw, int reset, double* out /* struct0_T 를 double 로 그대로 (41개) */) {
  struct0_T o; lane_post_entry(frame, dt, srcL, srcR, tl, tr, W, speed, yaw, reset != 0, &o);
  const double* p = reinterpret_cast<const double*>(&o); for (unsigned i = 0; i < sizeof(o) / sizeof(double); ++i) out[i] = p[i];
}
