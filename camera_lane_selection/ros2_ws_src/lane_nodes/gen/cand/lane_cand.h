//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: lane_cand.h
//
// MATLAB Coder version            : 26.1
// C/C++ source code generated on  : 2026-12-08 20:49:56
//

#ifndef LANE_CAND_H
#define LANE_CAND_H

// Include Files
#include "rtwtypes.h"
#include <cstddef>
#include <cstdlib>

// Function Declarations
void bev__init();
void lane_cand_set_camera(double h_m, double pitch_deg);   // 손으로 추가 (patch_cand_camera.py): 카메라 높이 m · 피치 deg

extern void lane_cand(const double varargin_1[258048], double varargin_2,
                      double *varargout_1, double varargout_2[32],
                      double varargout_3[16], double varargout_4[8]);

#endif
//
// File trailer for lane_cand.h
//
// [EOF]
//
