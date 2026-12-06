// 후보 생성 lane_cand (ROS2 lane_cand_node 와 같은 생성 코드) 를 파이썬(ctypes)에서 부르기 위한 껍데기
#include "lane_cand.h"
extern "C" __attribute__((visibility("default"))) void cand_set_camera(double h, double pitch) { lane_cand_set_camera(h, pitch); }
extern "C" __attribute__((visibility("default"))) double cand_step(const double* prob_cm, double frame, double* candP, double* candXr, double* conf) {
  double n = 0; lane_cand(prob_cm, frame, &n, candP, candXr, conf); return n;
}
