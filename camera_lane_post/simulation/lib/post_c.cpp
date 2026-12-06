#include <limits>
#include "lane_post_entry.h"
#include "lane_post_entry_initialize.h"
extern "C" {
void c_post_reset() { lane_post_entry_initialize(); }
// out: left0-3 right0-3 statusL statusR scoreL scoreR center0-3 centerState centerScore path0-3 pathState pathAge pathValid pathCat slewed c0lim status  (31개)
void c_post(double frame, double srcL, double srcR, const double* tl, const double* tr, double W, double* out) {
  const double N = std::numeric_limits<double>::quiet_NaN();
  struct0_T q; double a[4], b[4]; for (int i = 0; i < 4; ++i) { a[i] = tl[i]; b[i] = tr[i]; }
  lane_post_entry(frame, N, srcL, srcR, a, b, W, N, N, false, &q);
  int k = 0;
  for (double x : q.left) out[k++] = x; for (double x : q.right) out[k++] = x;
  out[k++] = q.statusL; out[k++] = q.statusR; out[k++] = q.scoreL; out[k++] = q.scoreR;
  for (double x : q.center) out[k++] = x; out[k++] = q.centerState; out[k++] = q.centerScore;
  for (double x : q.path) out[k++] = x;
  out[k++] = q.pathState; out[k++] = q.pathAge; out[k++] = q.pathValid; out[k++] = q.pathCat; out[k++] = q.slewed; out[k++] = q.c0lim; out[k++] = q.status;
}
}
