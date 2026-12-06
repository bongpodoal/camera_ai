//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: any1.cpp
//
// MATLAB Coder version            : 26.2
// C/C++ source code generated on  : 06-Dec-2026 21:22:39
//

// Include Files
#include "any1.h"
#include "rt_nonfinite.h"

// Function Definitions
//
// Arguments    : const boolean_T x[4]
// Return Type  : boolean_T
//
namespace coder {
boolean_T any(const boolean_T x[4])
{
  int k;
  boolean_T y;
  y = false;
  k = 0;
  while (k < 4) {
    if (x[k]) {
      y = true;
      break;
    } else {
      k++;
    }
  }
  return y;
}

} // namespace coder

//
// File trailer for any1.cpp
//
// [EOF]
//
