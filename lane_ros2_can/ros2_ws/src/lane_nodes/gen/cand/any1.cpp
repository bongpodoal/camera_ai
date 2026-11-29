//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: any1.cpp
//
// MATLAB Coder version            : 26.1
// C/C++ source code generated on  : 2026-11-16 15:15:14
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
  boolean_T exitg1;
  boolean_T y;
  y = false;
  k = 0;
  exitg1 = false;
  while (!exitg1 && (k < 4)) {
    if (x[k]) {
      y = true;
      exitg1 = true;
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
