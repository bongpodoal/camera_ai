//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: mldivide.cpp
//
// MATLAB Coder version            : 26.1
// C/C++ source code generated on  : 2026-12-08 20:49:44
//

// Include Files
#include "mldivide.h"
#include "qrsolve.h"
#include "rt_nonfinite.h"
#include "xgeqp3.h"
#include <algorithm>
#include <cmath>

// Function Definitions
//
// Arguments    : const double A[120]
//                const double B[30]
//                double Y[4]
// Return Type  : void
//
namespace coder {
void mldivide(const double A[120], const double B[30], double Y[4])
{
  double b_A[120];
  double b_B[30];
  double tau[4];
  double tol;
  int jpvt[4];
  int rankA;
  std::copy(&A[0], &A[120], &b_A[0]);
  internal::lapack::xgeqp3(b_A, tau, jpvt);
  rankA = 0;
  tol = 6.661338147750939E-14 * std::abs(b_A[0]);
  while ((rankA < 4) && !(std::abs(b_A[rankA + 30 * rankA]) <= tol)) {
    rankA++;
  }
  std::copy(&B[0], &B[30], &b_B[0]);
  internal::LSQFromQR(b_A, tau, jpvt, b_B, rankA, Y);
}

} // namespace coder

//
// File trailer for mldivide.cpp
//
// [EOF]
//
