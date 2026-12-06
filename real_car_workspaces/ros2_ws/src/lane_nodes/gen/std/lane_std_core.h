//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: lane_std_core.h
//
// MATLAB Coder version            : 26.1
// C/C++ source code generated on  : 2026-11-26 20:36:32
//

#ifndef LANE_STD_CORE_H
#define LANE_STD_CORE_H

// Include Files
#include "rtwtypes.h"
#include <cstddef>
#include <cstdlib>

// Function Declarations
extern void lane_std_core(double frameIn, double nCand, const double candP[32],
                          const double candXr[16], const double candConf[8],
                          double dtIn, double speed, double yaw,
                          boolean_T *valid, double *frame, double *srcL,
                          double *srcR, double tl[4], double tr[4], double *W);

void lane_std_core_init();

#endif
//
// File trailer for lane_std_core.h
//
// [EOF]
//
