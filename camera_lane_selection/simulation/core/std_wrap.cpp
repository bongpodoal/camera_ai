// 스테이트머신 lane_std_core (ROS2 lane_state_node 와 같은 생성 코드) 를 파이썬(ctypes)에서 부르기 위한 껍데기
#include "lane_std_core.h"
#include "lane_std_core_initialize.h"
extern "C" __attribute__((visibility("default"))) void std_reset() { lane_std_core_initialize(); }
extern "C" __attribute__((visibility("default"))) void std_step(double frameIn, double nCand, const double* candP, const double* candXr, const double* conf,
    double dt, double speed, double yaw, double* out /* valid frame srcL srcR tl[4] tr[4] W = 13 */) {
  boolean_T v = false; double fr, sl, sr, tl[4], tr[4], W;
  lane_std_core(frameIn, nCand, candP, candXr, conf, dt, speed, yaw, &v, &fr, &sl, &sr, tl, tr, &W);
  out[0] = v; out[1] = fr; out[2] = sl; out[3] = sr; for (int i = 0; i < 4; ++i) { out[4 + i] = tl[i]; out[8 + i] = tr[i]; } out[12] = W;
}
