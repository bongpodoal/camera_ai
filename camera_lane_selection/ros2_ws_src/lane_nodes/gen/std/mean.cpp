//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: mean.cpp
//
// MATLAB Coder version            : 26.1
// C/C++ source code generated on  : 2026-12-08 20:49:44
//

// Include Files
#include "mean.h"
#include "rt_nonfinite.h"

// Function Definitions
//
// Arguments    : const double x[10]
// Return Type  : double
//
namespace coder {
double b_mean(const double x[10])
{
  double y;
  y = x[0];
  for (int k{0}; k < 9; k++) {
    y += x[k + 1];
  }
  y /= 10.0;
  return y;
}

//
// Arguments    : const double x[5]
// Return Type  : double
//
double c_mean(const double x[5])
{
  return ((((x[0] + x[1]) + x[2]) + x[3]) + x[4]) / 5.0;
}

//
// Arguments    : const double x[12]
// Return Type  : double
//
double mean(const double x[12])
{
  double y;
  y = x[0];
  for (int k{0}; k < 11; k++) {
    y += x[k + 1];
  }
  y /= 12.0;
  return y;
}

} // namespace coder

//
// File trailer for mean.cpp
//
// [EOF]
//
