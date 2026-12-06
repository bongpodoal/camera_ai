//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: qrsolve.h
//
// MATLAB Coder version            : 26.1
// C/C++ source code generated on  : 2026-11-26 20:36:32
//

#ifndef QRSOLVE_H
#define QRSOLVE_H

// Include Files
#include "rtwtypes.h"
#include <cstddef>
#include <cstdlib>

// Function Declarations
namespace coder {
namespace internal {
void LSQFromQR(const double A[120], const double tau[4], const int jpvt[4],
               double B[30], int rankA, double Y[4]);

}
} // namespace coder

#endif
//
// File trailer for qrsolve.h
//
// [EOF]
//
