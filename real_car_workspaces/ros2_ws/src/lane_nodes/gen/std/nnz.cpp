//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: nnz.cpp
//
// MATLAB Coder version            : 26.1
// C/C++ source code generated on  : 2026-11-26 20:36:32
//

// Include Files
#include "nnz.h"
#include "rt_nonfinite.h"

// Function Definitions
//
// Arguments    : const boolean_T s[30]
// Return Type  : int
//
namespace coder {
int intnnz(const boolean_T s[30])
{
  int n;
  n = 0;
  for (int k{0}; k < 30; k++) {
    if (s[k]) {
      n++;
    }
  }
  return n;
}

} // namespace coder

//
// File trailer for nnz.cpp
//
// [EOF]
//
