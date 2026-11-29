//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: mldivide.cpp
//
// MATLAB Coder version            : 26.1
// C/C++ source code generated on  : 26-Nov-2026 22:59:22
//

// Include Files
#include "mldivide.h"
#include "rt_nonfinite.h"
#include <algorithm>
#include <cmath>

// Function Definitions
//
// Arguments    : const double A[9]
//                const double B[3]
//                double Y[3]
// Return Type  : void
//
namespace coder {
void mldivide(const double A[9], const double B[3], double Y[3])
{
  double b_A[9];
  int r2;
  int r3;
  std::copy(&A[0], &A[9], &b_A[0]);
  r2 = 1;
  r3 = 0;
  b_A[1] = A[1] / A[2];
  b_A[0] = A[0] / A[2];
  b_A[4] = A[4] - b_A[1] * A[5];
  b_A[3] = A[3] - b_A[0] * A[5];
  b_A[7] = A[7] - b_A[1] * A[8];
  b_A[6] = A[6] - b_A[0] * A[8];
  if (std::abs(b_A[3]) > std::abs(b_A[4])) {
    r2 = 0;
    r3 = 1;
  }
  b_A[r3 + 3] /= b_A[r2 + 3];
  b_A[r3 + 6] -= b_A[r3 + 3] * b_A[r2 + 6];
  Y[1] = B[r2] - B[2] * b_A[r2];
  Y[2] = (B[r3] - B[2] * b_A[r3]) - Y[1] * b_A[r3 + 3];
  Y[2] /= b_A[r3 + 6];
  Y[0] = B[2] - Y[2] * b_A[8];
  Y[1] -= Y[2] * b_A[r2 + 6];
  Y[1] /= b_A[r2 + 3];
  Y[0] -= Y[1] * b_A[5];
  Y[0] /= b_A[2];
}

} // namespace coder

//
// File trailer for mldivide.cpp
//
// [EOF]
//
