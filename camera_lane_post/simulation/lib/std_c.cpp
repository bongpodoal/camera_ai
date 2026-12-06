#include <limits>
#include "lane_std_core.h"
#include "lane_std_core_initialize.h"
extern "C" {
void c_std_reset() { lane_std_core_initialize(); }
// p: 후보 k 별 4개, xr: k 별 2개 → 생성 코드 열 우선. 노드와 같이 dt/speed/yaw = NaN. out: [valid, frame, srcL, srcR, tl0..3, tr0..3, W]
void c_std(double frame, double n, const double* p, const double* xr, const double* conf, double* out) {
  const double N = std::numeric_limits<double>::quiet_NaN();
  double P[32], X[16];
  for (int k = 0; k < 8; ++k) { for (int j = 0; j < 4; ++j) P[j * 8 + k] = p[k * 4 + j]; for (int j = 0; j < 2; ++j) X[j * 8 + k] = xr[k * 2 + j]; }
  boolean_T v = false; double f = N, sL = 0, sR = 0, tl[4], tr[4], W = N;
  lane_std_core(frame, n, P, X, conf, N, N, N, &v, &f, &sL, &sR, tl, tr, &W);
  out[0] = v; out[1] = f; out[2] = sL; out[3] = sR; for (int i = 0; i < 4; ++i) { out[4 + i] = tl[i]; out[8 + i] = tr[i]; } out[12] = W;
}
}
