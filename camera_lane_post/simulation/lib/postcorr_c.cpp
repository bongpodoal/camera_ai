// 2026-12-03 시뮬레이터용: 실차 lane_state_node 와 같은 후보정 (lane_postcorr.hpp 그대로 include)
#include <cmath>
#include "lane_postcorr.hpp"
static lane_postcorr::RoadModeStep g_mode; static lane_postcorr::C0HoldStep g_l, g_r;
extern "C" {
void c_pc_reset(double c1_thresh, int n_mode, double c0_thresh, int n_hold) {
  g_mode = lane_postcorr::RoadModeStep(); g_l = lane_postcorr::C0HoldStep(); g_r = lane_postcorr::C0HoldStep();
  g_mode.c1_thresh = c1_thresh; g_mode.n_mode = n_mode;
  g_l.c0_thresh = g_r.c0_thresh = c0_thresh; g_l.n_hold = g_r.n_hold = n_hold;
}
// 노드와 같은 호출: valid 일 때만. out: mode c1_used holdL holdR tl0-3 tr0-3 (12개)
void c_pc_step(double srcL, double srcR, const double* tl, const double* tr, double* out) {
  int m = g_mode.step(srcL == 1, tl[1], srcR == 1, tr[1]);
  double ol[4], orr[4];
  int hl = g_l.step(m, tl, ol), hr = g_r.step(m, tr, orr);
  out[0] = m; out[1] = g_mode.c1_used; out[2] = hl; out[3] = hr;
  for (int i = 0; i < 4; ++i) { out[4 + i] = ol[i]; out[8 + i] = orr[i]; }
}
}
