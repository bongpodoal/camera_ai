//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: lane_filter_step_cg.h
//
// MATLAB Coder version            : 26.1
// C/C++ source code generated on  : 26-Nov-2026 22:59:22
//

#ifndef LANE_FILTER_STEP_CG_H
#define LANE_FILTER_STEP_CG_H

// Include Files
#include "rtwtypes.h"
#include <cstddef>
#include <cstdlib>

// Type Declarations
struct struct_T;

struct g_struct_T;

// Function Declarations
void lane_filter_step_cg(struct_T &S, double in_frame, double in_dtIn,
                         double in_srcL, double in_srcR, const double in_tl[4],
                         const double in_tr[4], double in_W,
                         const double P_ShapePastVisible[3], g_struct_T &out);

#endif
//
// File trailer for lane_filter_step_cg.h
//
// [EOF]
//
