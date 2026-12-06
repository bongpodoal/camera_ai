//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: nnz.cpp
//
// MATLAB Coder version            : 26.1
// C/C++ source code generated on  : 2026-11-16 15:15:14
//

// Include Files
#include "nnz.h"
#include "rt_nonfinite.h"

// Function Definitions
//
// Arguments    : const double s[512]
// Return Type  : int
//
namespace coder {
int b_intnnz(const double s[512])
{
  int n;
  n = 0;
  for (int k{0}; k < 512; k++) {
    if (s[k] != 0.0) {
      n++;
    }
  }
  return n;
}

//
// Arguments    : const boolean_T s[512]
// Return Type  : int
//
int intnnz(const boolean_T s[512])
{
  int n;
  n = 0;
  for (int k{0}; k < 512; k++) {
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
