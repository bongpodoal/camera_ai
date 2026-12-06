//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: hypot.cpp
//
// MATLAB Coder version            : 26.2
// C/C++ source code generated on  : 2026-11-12 22:44:20
//

// Include Files
#include "hypot.h"
#include "rt_nonfinite.h"
#include <cmath>

// Function Definitions
//
// Arguments    : double x
//                double y
// Return Type  : double
//
namespace coder {
double b_hypot(double x, double y)
{
  double b;
  double r;
  r = std::abs(x);
  b = std::abs(y);
  if (r < b) {
    r /= b;
    r = b * std::sqrt(r * r + 1.0);
  } else if (r > b) {
    b /= r;
    r *= std::sqrt(b * b + 1.0);
  } else if (std::isnan(b)) {
    r = rtNaN;
  } else {
    r *= 1.4142135623730951;
  }
  return r;
}

} // namespace coder

//
// File trailer for hypot.cpp
//
// [EOF]
//
