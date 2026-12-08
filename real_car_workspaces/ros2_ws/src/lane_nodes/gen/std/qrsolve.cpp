//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: qrsolve.cpp
//
// MATLAB Coder version            : 26.1
// C/C++ source code generated on  : 2026-12-08 20:49:44
//

// Include Files
#include "qrsolve.h"
#include "rt_nonfinite.h"

// Function Definitions
//
// Arguments    : const double A[120]
//                const double tau[4]
//                const int jpvt[4]
//                double B[30]
//                int rankA
//                double Y[4]
// Return Type  : void
//
namespace coder {
namespace internal {
void LSQFromQR(const double A[120], const double tau[4], const int jpvt[4],
               double B[30], int rankA, double Y[4])
{
  for (int j{0}; j < 4; j++) {
    Y[j] = 0.0;
    if (tau[j] != 0.0) {
      double wj;
      wj = B[j];
      for (int i{j + 2}; i < 31; i++) {
        wj += A[(i + 30 * j) - 1] * B[i - 1];
      }
      wj *= tau[j];
      if (wj != 0.0) {
        B[j] -= wj;
        for (int i{j + 2}; i < 31; i++) {
          B[i - 1] -= A[(i + 30 * j) - 1] * wj;
        }
      }
    }
  }
  for (int i{0}; i < rankA; i++) {
    Y[jpvt[i] - 1] = B[i];
  }
  for (int i{rankA}; i >= 1; i--) {
    int Y_tmp;
    int b_Y_tmp;
    Y_tmp = jpvt[i - 1] - 1;
    b_Y_tmp = 30 * (i - 1);
    Y[Y_tmp] /= A[(i + b_Y_tmp) - 1];
    for (int j{0}; j <= i - 2; j++) {
      int b_i;
      b_i = jpvt[j];
      Y[b_i - 1] -= Y[Y_tmp] * A[j + b_Y_tmp];
    }
  }
}

} // namespace internal
} // namespace coder

//
// File trailer for qrsolve.cpp
//
// [EOF]
//
