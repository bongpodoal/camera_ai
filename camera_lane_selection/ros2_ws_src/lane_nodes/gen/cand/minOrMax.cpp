//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: minOrMax.cpp
//
// MATLAB Coder version            : 26.1
// C/C++ source code generated on  : 2026-12-08 20:49:56
//

// Include Files
#include "minOrMax.h"
#include "rt_nonfinite.h"

// Function Definitions
//
// Arguments    : const double x[4]
// Return Type  : double
//
namespace coder {
namespace internal {
double maximum(const double x[4])
{
  double ex;
  ex = x[0];
  if (x[0] < x[1]) {
    ex = x[1];
  }
  if (ex < x[2]) {
    ex = x[2];
  }
  if (ex < x[3]) {
    ex = x[3];
  }
  return ex;
}

//
// Arguments    : const double x[4]
// Return Type  : double
//
double minimum(const double x[4])
{
  double ex;
  ex = x[0];
  if (x[0] > x[1]) {
    ex = x[1];
  }
  if (ex > x[2]) {
    ex = x[2];
  }
  if (ex > x[3]) {
    ex = x[3];
  }
  return ex;
}

} // namespace internal
} // namespace coder

//
// File trailer for minOrMax.cpp
//
// [EOF]
//
