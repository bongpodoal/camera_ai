//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: lane_post_entry_internal_types.h
//
// MATLAB Coder version            : 26.1
// C/C++ source code generated on  : 26-Nov-2026 22:59:22
//

#ifndef LANE_POST_ENTRY_INTERNAL_TYPES_H
#define LANE_POST_ENTRY_INTERNAL_TYPES_H

// Include Files
#include "lane_post_entry_types.h"
#include "rtwtypes.h"

// Type Definitions
struct struct_T {
  double xo[2];
  double st[2];
  double sig[2];
  double rawPrev[2];
  double measPrev[2];
  double v;
  double Wh[20];
  double nW;
  boolean_T seen;
  double fPrev;
  double rc[2];
  double cand[2];
  double rej[2];
  double u[2];
  double vr[2];
  double sS[6];
  double sSt[2];
  double sF;
  double sHold;
  double sUn[2];
  double sRc[2];
};

struct g_struct_T {
  double left[4];
  double right[4];
  double statusL;
  double statusR;
  double dt;
  double scoreL;
  double scoreR;
};

#endif
//
// File trailer for lane_post_entry_internal_types.h
//
// [EOF]
//
