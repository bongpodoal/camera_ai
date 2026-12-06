//
// Academic License - for use in teaching, academic research, and meeting
// course requirements at degree granting institutions only.  Not for
// government, commercial, or other organizational use.
// File: hfi_gps_step.h
//
// MATLAB Coder version            : 26.2
// C/C++ source code generated on  : 2026-11-12 22:44:20
//

#ifndef HFI_GPS_STEP_H
#define HFI_GPS_STEP_H

// Include Files
#include "rtwtypes.h"
#include <cstddef>
#include <cstdlib>

// Type Declarations
struct c_struct_T;

struct b_struct_T;

// Function Declarations
b_struct_T hfi_gps_step(c_struct_T &state, double stampSec, double latitudeDeg,
                        double longitudeDeg, double positionSigmaM,
                        bool fixValid, bool signedSpeedValid,
                        double signedSpeedMps);

#endif
//
// File trailer for hfi_gps_step.h
//
// [EOF]
//
