//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: lane_post_entry.h
//
// MATLAB Coder version            : 26.1
// C/C++ source code generated on  : 26-Nov-2026 22:59:22
//

#ifndef LANE_POST_ENTRY_H
#define LANE_POST_ENTRY_H

// Include Files
#include "lane_post_entry_types.h"
#include "rtwtypes.h"
#include <cstddef>
#include <cstdlib>

// Function Declarations
extern void lane_post_entry(double frame, double dtIn, double srcL, double srcR,
                            const double tl[4], const double tr[4], double W,
                            double speed, double yaw, boolean_T reset,
                            struct0_T *out);

void lane_post_entry_init();

#endif
//
// File trailer for lane_post_entry.h
//
// [EOF]
//
