//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: mod.cpp
//
// MATLAB Coder version            : 26.2
// C/C++ source code generated on  : 2026-11-12 22:44:20
//

// Include Files
#include "mod.h"
#include "rt_nonfinite.h"
#include <cmath>

// Function Definitions
//
// Arguments    : double x
// Return Type  : double
//
namespace coder {
double b_mod(double x)
{
  double r;
  if (std::isnan(x) || std::isinf(x)) {
    r = rtNaN;
  } else {
    r = std::abs(x / 6.283185307179586);
    if (std::abs(r - std::floor(r + 0.5)) > 2.220446049250313E-16 * r) {
      r = std::fmod(x, 6.283185307179586);
    } else {
      r = 0.0;
    }
    if (r == 0.0) {
      r = 0.0;
    } else if (r < 0.0) {
      r += 6.283185307179586;
    }
  }
  return r;
}

} // namespace coder

//
// File trailer for mod.cpp
//
// [EOF]
//
