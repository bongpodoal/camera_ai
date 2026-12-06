#include "lane_cand.h"
extern "C" {
void c_cand_set_camera(double h, double p) { lane_cand_set_camera(h, p); }
// prob: 행 우선 384x672 (0~1) → 열 우선으로 바꿔 lane_cand 호출. 출력은 후보 k 별 [p0..p3], [xr0 xr1], conf
int c_cand(const float* prob, double frame, double* p_out, double* xr_out, double* conf_out) {
  static double cm[384 * 672];
  for (int r = 0; r < 384; ++r) for (int c = 0; c < 672; ++c) cm[c * 384 + r] = prob[r * 672 + c];
  double n = 0, P[32], X[16], C[8];
  lane_cand(cm, frame, &n, P, X, C);
  for (int k = 0; k < 8; ++k) { for (int j = 0; j < 4; ++j) p_out[k * 4 + j] = P[j * 8 + k]; for (int j = 0; j < 2; ++j) xr_out[k * 2 + j] = X[j * 8 + k]; conf_out[k] = C[k]; }
  return (int)n;
}
}
