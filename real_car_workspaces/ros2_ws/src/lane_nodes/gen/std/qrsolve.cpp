//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: qrsolve.cpp
//
// MATLAB Coder version            : 26.2
// C/C++ source code generated on  : 06-Dec-2026 21:22:50
//

// Include Files
#include "qrsolve.h"
#include "rt_nonfinite.h"
#include <emmintrin.h>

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
  int scalarLB;
  int vectorUB;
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
        scalarLB = ((((29 - j) / 2) << 1) + j) + 2;
        vectorUB = scalarLB - 2;
        for (int i{j + 2}; i <= vectorUB; i += 2) {
          _mm_storeu_pd(
              &B[i - 1],
              _mm_sub_pd(_mm_loadu_pd(&B[i - 1]),
                         _mm_mul_pd(_mm_loadu_pd(&A[(i + 30 * j) - 1]),
                                    _mm_set1_pd(wj))));
        }
        for (int i{scalarLB}; i < 31; i++) {
          B[i - 1] -= A[(i + 30 * j) - 1] * wj;
        }
      }
    }
  }
  for (int i{0}; i < rankA; i++) {
    Y[jpvt[i] - 1] = B[i];
  }
  for (int i{rankA}; i >= 1; i--) {
    scalarLB = jpvt[i - 1] - 1;
    vectorUB = 30 * (i - 1);
    Y[scalarLB] /= A[(i + vectorUB) - 1];
    for (int j{0}; j <= i - 2; j++) {
      int b_i;
      b_i = jpvt[j];
      Y[b_i - 1] -= Y[scalarLB] * A[j + vectorUB];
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
