//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: lane_post_entry_types.h
//
// MATLAB Coder version            : 26.1
// C/C++ source code generated on  : 26-Nov-2026 22:59:22
//

#ifndef LANE_POST_ENTRY_TYPES_H
#define LANE_POST_ENTRY_TYPES_H

// Include Files
#include "rtwtypes.h"

// Type Definitions
struct struct0_T {
  double left[4];
  double right[4];
  double statusL;
  double statusR;
  double scoreL;
  double scoreR;
  double dt;
  double center[4];
  double centerState;
  double centerScore;
  double centerValid;
  double path[4];
  double pathRaw[4];
  double pathState;
  double pathAge;
  double pathXMax;
  double pathValid;
  double pathCat;
  double slewed;
  double c0lim;
  double status;
};

#endif
//
// File trailer for lane_post_entry_types.h
//
// [EOF]
//
