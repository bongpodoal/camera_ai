//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: sortIdx.cpp
//
// MATLAB Coder version            : 26.1
// C/C++ source code generated on  : 2026-12-08 20:49:56
//

// Include Files
#include "sortIdx.h"
#include "rt_nonfinite.h"
#include <algorithm>

// Function Definitions
//
// Arguments    : int idx[512]
//                double x[512]
//                int iwork[512]
//                double xwork[512]
// Return Type  : void
//
namespace coder {
namespace internal {
void merge(int idx[512], double x[512], int iwork[512], double xwork[512])
{
  int iout;
  int p;
  int q;
  std::copy(&idx[0], &idx[512], &iwork[0]);
  std::copy(&x[0], &x[512], &xwork[0]);
  p = 0;
  q = 256;
  iout = -1;
  int exitg1;
  do {
    exitg1 = 0;
    iout++;
    if (xwork[p] <= xwork[q]) {
      idx[iout] = iwork[p];
      x[iout] = xwork[p];
      if (p + 1 < 256) {
        p++;
      } else {
        exitg1 = 1;
      }
    } else {
      idx[iout] = iwork[q];
      x[iout] = xwork[q];
      if (q + 1 < 512) {
        q++;
      } else {
        q = iout - p;
        for (int j{p + 1}; j < 257; j++) {
          iout = q + j;
          idx[iout] = iwork[j - 1];
          x[iout] = xwork[j - 1];
        }
        exitg1 = 1;
      }
    }
  } while (exitg1 == 0);
}

} // namespace internal
} // namespace coder

//
// File trailer for sortIdx.cpp
//
// [EOF]
//
